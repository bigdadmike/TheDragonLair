"""Saves for the browser copies (Doc, 12-08; owner 15:52 "please do that").

- The game saves itself into this browser's own storage after every move (localStorage, one slot a game).
- Opening the page again carries on from there.
- "Save file" downloads the save; "Load file" opens one, so a game moves from a tablet to a PC.
- "New game" clears the slot and starts again.
Outside a browser (the PC) every call here does nothing, and the game keeps its own saves.
"""
import json

try:
    import platform
    WIN = platform.window
    WIN.localStorage                              # noqa: B018  (raises outside a browser)
except Exception:
    WIN = None

PREFIX = 'dragonlair:'


def ok():
    return WIN is not None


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
    if WIN is None:
        return None
    try:
        v = WIN.localStorage.getItem(PREFIX + key)
        return json.loads(str(v)) if v not in (None, '') and str(v) not in ('null', 'undefined') else None
    except Exception as e:
        print('websave: could not read', e)
        return None


def unread(key):
    """The slot's text when there is some and it is no save at all (cut off, or not ours to read); else None."""
    if WIN is None:
        return None
    try:
        v = WIN.localStorage.getItem(PREFIX + key)
        if v is None or str(v) in ('', 'null', 'undefined'):
            return None
        json.loads(str(v))
        return None
    except ValueError:
        return str(v)
    except Exception:
        return None


def clear(key):
    if WIN is not None:
        try:
            WIN.localStorage.removeItem(PREFIX + key)
        except Exception:
            pass


def download(key, filename, obj=None):
    """The save as a file the player keeps. It is made from the save itself, not from the browser's storage, so it is good
    even when the browser refuses to store anything."""
    if WIN is None:
        return False
    text = json.dumps(obj if obj is not None else get(key))
    WIN.eval("""(function(){
      var t = %s;
      var a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([t], {type: 'application/json'}));
      a.download = %s;
      document.body.appendChild(a); a.click();
      setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    })()""" % (json.dumps(text), json.dumps(filename)))
    return True


def pick(key):
    """Opens the file chooser; the chosen file's text waits on the page for picked() to collect."""
    if WIN is None:
        return
    WIN.eval("""(function(){
      window.__picked = null;
      var i = document.createElement('input'); i.type = 'file'; i.accept = '.json,application/json';
      i.onchange = function(){ var f = i.files[0]; if (!f) return; var r = new FileReader();
        r.onload = function(){ window.__picked = String(r.result); }; r.readAsText(f); };
      i.click();
    })()""")


def picked(key):
    """The chosen file's text once it is there (it may be empty, cut short, or no save at all); None while there is none."""
    try:
        t = WIN.__picked
    except Exception:
        return None
    if t is None or str(t) in ('null', 'undefined'):
        return None
    WIN.eval('window.__picked = null')
    return str(t)


def reload_page():
    if WIN is not None:
        WIN.location.reload()


def out_of_kit(obj):
    """A PC save from the studio's save kit is an envelope with the game inside; a page's own save is the game itself.
    Either may be chosen with Load file. Whether it is this game's is for restore() to judge."""
    return obj['state'] if isinstance(obj, dict) and 'savekit' in obj and isinstance(obj.get('state'), dict) else obj


class Bar(object):
    """Three small buttons along the top right, drawn over any game, and a line that says what happened."""
    LABELS = (('Menu', 'menu'), ('Save file', 'save'), ('Load file', 'load'), ('New game', 'new'))

    def __init__(self, pygame, width, font=None, keys=(), y=6):
        """keys: [(label, pygame key)] - the game's keyboard-only screens as buttons, for a tablet (owner 16:16: no sheet in Altered)."""
        self.pg, self.w = pygame, width
        self.font = font or pygame.font.Font(None, 20)
        self.rects = []
        self.keys = dict(('key:%s' % label, k) for label, k in keys)
        x = width - 8
        for label, act in reversed(tuple(('%s' % l, 'key:%s' % l) for l, _ in keys) + self.LABELS):
            bw = self.font.size(label)[0] + 18
            x -= bw
            self.rects.insert(0, (pygame.Rect(x, y, bw, 24), act, label))   # y: a game whose own buttons sit top right puts the bar elsewhere
            x -= 6
        self.note, self.note_t = '', 0
        self.confirm_new = 0
        self.note_y = y + 28 if y < 100 else y - 26        # the note sits below a top bar, above a bottom one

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
    """Wires a game's snapshot/restore to the slot and the bar.
    snapshot() -> a JSON-able dict, or None when there is nothing worth keeping yet; restore(obj) puts it back."""
    def __init__(self, key, filename, snapshot, restore, bar):
        self.key, self.filename, self.snapshot, self.restore, self.bar = key, filename, snapshot, restore, bar
        self.dirty, self.wait, self.waiting_pick, self.refused = False, 0, 0, False

    def store(self, obj):
        """Puts the game in the slot. When the browser will not keep it, the page says so, and says what to do."""
        if WIN is None or put(self.key, obj):
            self.refused = False
            return True
        self.refused = True
        self.bar.say('This browser is NOT keeping your game. Use Save file to keep it.', 600)
        return False

    def start(self):
        torn = unread(self.key)
        obj = get(self.key) if torn is None else None
        if torn is not None:                                # NetRunner 12-22: kept aside as it is, and said, like any save that will not open
            try:
                WIN.localStorage.setItem(PREFIX + self.key + ':bad', torn)
            except Exception as e:
                print('websave: could not set it aside', e)
            clear(self.key)
            self.bar.say('The old save could not be read. A copy is kept; here is a new game.', 300)
        elif obj is not None:
            try:
                self.restore(obj)
                self.bar.say('Welcome back: your game is where you left it.')
            except Exception as e:
                print('websave: the old save did not load', e)
                put(self.key + ':bad', obj)                 # set aside, so the next visit does not trip on it
                clear(self.key)
                self.bar.say('The old save could not be read. A copy is kept; here is a new game.', 300)
        elif WIN is not None and not put(self.key + ':test', 1):
            self.refused = True
            self.bar.say('This browser is NOT keeping your game. Use Save file to keep it.', 600)
        else:
            clear(self.key + ':test')

    def moved(self):
        self.dirty = True

    def tick(self):
        if self.waiting_pick:
            self.waiting_pick -= 1
            obj = picked(self.key)
            if obj is not None:
                self.waiting_pick = 0
                try:
                    self.restore(out_of_kit(json.loads(obj)))           # restore() leaves the running game alone when it refuses
                    self.moved()
                    self.bar.say('Loaded.')
                except Exception as e:
                    print('websave: that file did not load', e)
                    self.bar.say('That file is not a save for this game.')
        if self.wait:
            self.wait -= 1
            return
        if self.dirty:
            self.dirty = False
            self.wait = 15                          # at most twice a second
            try:
                obj = self.snapshot()
            except Exception as e:
                print('websave: snapshot failed', e)
                obj = None
            if obj is not None:
                self.store(obj)

    def click(self, pos):
        """True when the bar took the click."""
        act = self.bar.hit(pos)
        if act is None:
            return False
        if act == 'key:Type':                       # a tablet has no keyboard: the browser's own box opens the phone's keyboard
            try:
                text = WIN.prompt('Type it, then OK') if WIN is not None else None
            except Exception:
                text = None
            pg = self.bar.pg
            for ch in str(text or '') if text not in (None,) and str(text) not in ('null', 'undefined') else '':
                try:
                    k = pg.key.key_code(ch.lower()) if ch.isalnum() else ord(ch)
                except Exception:
                    k = ord(ch)
                pg.event.post(pg.event.Event(pg.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0))
            if text not in (None,) and str(text) not in ('null', 'undefined'):
                pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_RETURN, mod=0, unicode='\r', scancode=0))
            return True
        if act.startswith('key:'):                  # a keyboard-only screen, sent as its key
            k = self.bar.keys[act]
            self.bar.pg.event.post(self.bar.pg.event.Event(self.bar.pg.KEYDOWN, key=k, mod=0, unicode=chr(k) if 32 <= k < 127 else '', scancode=0))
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
            self.waiting_pick = 30 * 120             # two minutes to choose the file
            self.bar.say('Choose a save file...')
        elif act == 'menu':
            self.tick()                              # keep the move just made
            if True:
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
