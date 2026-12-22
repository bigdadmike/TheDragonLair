"""Saves for the browser copies (Doc, 12-08; P0_GEM-530 safety & Type fixes).

- The game saves itself into this browser's own storage after every move (localStorage, one slot a game).
- Opening the page again carries on from there; if a kept save cannot be read, it is kept aside under
  '<key>:bad' and the game starts fresh with a clear message.
- "Save file" downloads the save; "Load file" checks the chosen file (including empty/cut-off JSON)
  before touching the running game or overwriting the slot.
- "Type" sends letters only on choice screens, and appends Return only when `needs_enter()` is True.
"""
import json

try:
    import platform
    WIN = platform.window
    WIN.localStorage  # noqa: B018 (raises outside a browser)
except Exception:
    WIN = None

PREFIX = 'dragonlair:'
_MISSING = object()
NOT_KEPT = 'This browser is NOT keeping your game. Use Save file to keep it.'


def ok():
    return WIN is not None


def put_raw(key, raw_text):
    if WIN is None:
        return False
    try:
        WIN.localStorage.setItem(PREFIX + key, str(raw_text))
        return True
    except Exception as e:
        print('websave: could not save raw', e)
        return False


def get_raw(key):
    """Return raw localStorage string, or _MISSING if unset."""
    if WIN is None:
        return _MISSING
    try:
        v = WIN.localStorage.getItem(PREFIX + key)
        if v is None or str(v) in ('null', 'undefined'):
            return _MISSING
        return str(v)
    except Exception as e:
        print('websave: could not read raw', e)
        return _MISSING


def put(key, obj):
    if WIN is None:
        return False
    try:
        WIN.localStorage.setItem(PREFIX + key, json.dumps(obj))
        return True
    except Exception as e:
        print('websave: could not save', e)
        return False


def get(key):
    raw = get_raw(key)
    if raw is _MISSING or raw == '':
        return None
    try:
        return json.loads(raw)
    except Exception as e:
        print('websave: could not read', e)
        return None


def clear(key):
    if WIN is not None:
        try:
            WIN.localStorage.removeItem(PREFIX + key)
        except Exception:
            pass


def download(key, filename, obj=None):
    """The file is made from the save itself, not from the browser's storage: it is good even when the browser stores nothing."""
    if WIN is None:
        return
    text = json.dumps(obj if obj is not None else get(key))
    WIN.eval("""(function(){
        var t = %s;
        var a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob([t], {type: 'application/json'}));
        a.download = %s;
        document.body.appendChild(a); a.click();
        setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    })()""" % (json.dumps(text), json.dumps(filename)))


def pick(key):
    """The chosen file's text waits on the page (not in storage) for picked_raw() to collect."""
    if WIN is None:
        return
    WIN.eval("""(function(){
        window.__picked = null;
        var i = document.createElement('input'); i.type = 'file'; i.accept = '.json,application/json';
        i.onchange = function(){ var f = i.files[0]; if (!f) return; var r = new FileReader();
            r.onload = function(){ window.__picked = String(r.result); }; r.readAsText(f); };
        i.click();
    })()""")


def picked_raw(key):
    """C-02: Return raw picked file text (including empty or cut-off text) or _MISSING."""
    try:
        raw = WIN.__picked
    except Exception:
        return _MISSING
    if raw is None or str(raw) in ('null', 'undefined'):
        return _MISSING
    WIN.eval('window.__picked = null')
    return str(raw)


def picked(key):
    raw = picked_raw(key)
    if raw is _MISSING or raw == '':
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def reload_page():
    if WIN is not None:
        WIN.location.reload()


def out_of_kit(obj):
    """A PC save from the studio's save kit is an envelope with the game inside; a page's own save is the game itself.
    Either may be chosen with Load file. Whether it is this game's is for restore() to judge."""
    return obj['state'] if isinstance(obj, dict) and 'savekit' in obj and isinstance(obj.get('state'), dict) else obj


class Bar(object):
    """Small control buttons along top-right or bottom-right, plus a status toast."""
    LABELS = (('Menu', 'menu'), ('Save file', 'save'), ('Load file', 'load'), ('New game', 'new'))

    def __init__(self, pygame, width, font=None, keys=(), y=6):
        self.pg, self.w = pygame, width
        self.font = font or pygame.font.Font(None, 20)
        self.rects = []
        self.keys = dict(('key:%s' % label, k) for label, k in keys)
        x = width - 8
        for label, act in reversed(tuple(('%s' % l, 'key:%s' % l) for l, _ in keys) + self.LABELS):
            bw = self.font.size(label)[0] + 18
            x -= bw
            self.rects.insert(0, (pygame.Rect(x, y, bw, 24), act, label))
            x -= 6
        self.note, self.note_t = '', 0
        self.confirm_new = 0
        self.note_y = y + 28 if y < 100 else y - 26

    def say(self, text, frames=150):
        self.note, self.note_t = text, frames

    def hit(self, pos):
        for r, act, _ in self.rects:
            if r.collidepoint(pos):
                return act
        return None

    def draw(self, screen):
        pg = self.pg
        for r, act, label in self.rects:
            if act == 'new' and self.confirm_new:
                label = 'Sure? Tap again'
            pg.draw.rect(screen, (20, 22, 34), r, border_radius=6)
            pg.draw.rect(screen, (120, 130, 170), r, 1, border_radius=6)
            screen.blit(self.font.render(label, True, (230, 235, 245)), (r.x + 9, r.y + 5))
        if self.confirm_new:
            self.confirm_new -= 1
        if self.note_t > 0:
            self.note_t -= 1
            t = self.font.render(self.note, True, (255, 230, 150))
            bg = pg.Rect(self.w - t.get_width() - 24, self.note_y, t.get_width() + 16, 22)
            pg.draw.rect(screen, (20, 22, 34), bg, border_radius=6)
            screen.blit(t, (bg.x + 8, bg.y + 3))


class Keeper(object):
    """Wires a game's snapshot/restore to localStorage and the bar."""

    def __init__(self, key, filename, snapshot, restore, bar, needs_enter=None):
        self.key, self.filename, self.snapshot, self.restore, self.bar = key, filename, snapshot, restore, bar
        self.needs_enter = needs_enter
        self.dirty, self.wait, self.waiting_pick = False, 0, 0

    def store(self, obj):
        """Puts the game in the slot. When the browser will not keep it, the page says so, and says what to do."""
        if not put(self.key, obj) and WIN is not None:
            self.bar.say(NOT_KEPT, 600)

    def start(self):
        """C-02: Load kept save; if unreadable or invalid, quarantine to '<key>:bad' and start fresh."""
        raw = get_raw(self.key)
        if raw is _MISSING:
            if WIN is not None and not put(self.key + ':test', 1):
                self.bar.say(NOT_KEPT, 600)
            else:
                clear(self.key + ':test')
            return
        try:
            if not raw.strip():
                raise ValueError('Empty save')
            obj = json.loads(raw)
            self.restore(obj)
            self.bar.say('Welcome back: your game is where you left it.')
        except Exception as e:
            print('websave: the old save did not load', e)
            put_raw(self.key + ':bad', raw)
            clear(self.key)
            self.bar.say('Saved game could not be read; kept aside and started fresh.')

    def moved(self):
        self.dirty = True

    def tick(self):
        if self.waiting_pick:
            self.waiting_pick -= 1
            raw = picked_raw(self.key)
            if raw is not _MISSING:
                self.waiting_pick = 0
                try:
                    if not raw.strip():
                        raise ValueError('That is not a Children of the Rift save')
                    obj = json.loads(raw)
                    self.restore(out_of_kit(obj))
                    self.moved()
                    self.bar.say('Loaded.')
                except Exception as e:
                    print('websave: that file did not load', e)
                    msg = str(e) if (isinstance(e, ValueError) and not isinstance(e, json.JSONDecodeError) and str(e)) else 'That is not a Children of the Rift save'
                    self.bar.say(msg)
        if self.wait:
            self.wait -= 1
            return
        if self.dirty:
            self.dirty = False
            self.wait = 15
            try:
                obj = self.snapshot()
            except Exception as e:
                print('websave: snapshot failed', e)
                obj = None
            if obj is not None:
                self.store(obj)

    def _should_send_enter(self):
        if callable(self.needs_enter):
            try:
                return bool(self.needs_enter())
            except Exception:
                return False
        return False

    def click(self, pos):
        """True when the bar took the click."""
        act = self.bar.hit(pos)
        if act is None:
            return False
        if act == 'key:Type':
            try:
                text = WIN.prompt('Type it, then OK') if WIN is not None else None
            except Exception:
                text = None
            pg = self.bar.pg
            if text not in (None,) and str(text) not in ('null', 'undefined'):
                s = str(text)
                for ch in s:
                    try:
                        k = pg.key.key_code(ch.lower()) if ch.isalnum() else ord(ch)
                    except Exception:
                        k = ord(ch)
                    pg.event.post(pg.event.Event(pg.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0))
                # C-19: Only send Return on text/roll screens; never on choice screens!
                if self._should_send_enter():
                    pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_RETURN, mod=0, unicode='\r', scancode=0))
            return True
        if act.startswith('key:'):
            k = self.bar.keys[act]
            self.bar.pg.event.post(
                self.bar.pg.event.Event(
                    self.bar.pg.KEYDOWN,
                    key=k,
                    mod=0,
                    unicode=chr(k) if 32 <= k < 127 else '',
                    scancode=0,
                )
            )
            return True
        if act == 'save':
            try:
                obj = self.snapshot()
            except Exception:
                obj = None
            if obj is None:
                self.bar.say('Nothing to save yet: start a game first.')
            else:
                kept = put(self.key, obj)
                download(self.key, self.filename, obj)
                self.bar.say('Saved to a file in your downloads.' + ('' if kept or WIN is None else ' (This browser is not keeping the game itself.)'), 300)
        elif act == 'load':
            pick(self.key)
            self.waiting_pick = 30 * 120
            self.bar.say('Choose a save file...')
        elif act == 'menu':
            self.tick()
            try:
                obj = self.snapshot()
                if obj is not None:
                    put(self.key, obj)
            except Exception:
                pass
            if WIN is not None:
                WIN.location.href = '../../'
        elif act == 'new':
            if self.bar.confirm_new:
                clear(self.key)
                reload_page()
            else:
                self.bar.confirm_new = 90
        return True
