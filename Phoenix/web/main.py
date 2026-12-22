# Children of the Rift - browser build (pygbag). The whole game: the Prelude, Elysium Drift and what comes after it.
# The PC game is the master and is not changed here. view/door.py runs both windows on a PC, one waiting loop inside another;
# a page may never wait, so run() below is that same way in and out with one `await` a frame. The rest is the page's own:
#   - the saves folder is the PC's, kept in this browser (webshelf.py), so every rule of saving is phoenix/saves.py's
#   - a strip of buttons under the game for what a tablet has no key for; F5 and F9 belong to the browser, so they are Keep and Back
#   - an older page kept one Prelude of its own: it goes on the shelf the first time this page opens
import asyncio
import json
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
sys.path.append(os.path.join(HERE, 'web'))               # the page's own files: the build puts only some of them beside this one
FOLDER = os.path.join(tempfile.gettempdir(), 'rift_saves')

import pygame
import websave
import webshelf
import webwrap

WIN = webwrap.WIN
STRIP = 36                                               # the page's buttons stand under the game, on nothing of it
FILE_KEY = 'phoenix'
FILE_NAME = 'ChildrenOfTheRift-save.json'

# The words of the PC's keys, as this page has them. Done where letters are drawn, so the game's files stay as they are.
KEYS = (('F5 save   F9 go back   Esc leave   ', ''), ('F5', '[Keep]'), ('F9', '[Back]'))
_Font = pygame.font.Font


def page_words(t):
    if isinstance(t, str) and 'F' in t:
        for a, b in KEYS:
            t = t.replace(a, b)
    return t


class Font(_Font):
    def render(self, text, *a, **k):
        return _Font.render(self, page_words(text), *a, **k)

    def size(self, text):
        return _Font.size(self, page_words(text))


pygame.font.Font = Font

import city as cityview                                  # view/city.py
import door
import play
from phoenix import city, game, saves

door.SAVES = os.path.join(os.path.dirname(os.path.abspath(door.__file__)), '..', 'data')      # it finds the first screen's picture from here
GONE = 'A new one takes its place. Press Save file first if you want to keep it.'
door.put_away = lambda kind, label: 'There is one kept: %s, %s. %s' % (door.TITLES[kind], label, GONE)


class Bar(websave.Bar):
    LABELS = (('Save file', 'save'), ('Load file', 'load'), ('The Dragon Lair', 'menu'))


class Page(object):
    """What the page adds round the game: the strip, the shelf in the browser, files in and out."""

    def __init__(self, screen):
        self.screen = screen
        self.table = screen.subsurface(pygame.Rect(0, 0, door.W, door.H))
        self.bar = Bar(pygame, door.W, keys=(('Type', 0), ('Log', pygame.K_l), ('Map', pygame.K_TAB), ('Sound', pygame.K_n), ('Keep', pygame.K_F5),
                                             ('Back', pygame.K_F9), ('Esc', pygame.K_ESCAPE)), y=door.H + 6)
        self.v, self.waiting, self.file, self.n = None, 0, None, 0

    # -------------------------------------------------------------- one frame
    def events(self):
        out = []
        for ev in pygame.event.get():
            ours = getattr(ev, 'page', False)
            if not ours:
                ev = webwrap.fix(ev)
            if ev.type in (pygame.QUIT, pygame.NOEVENT):
                continue
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_F5, pygame.K_F9) and not ours:
                continue                                 # the browser's own F5 reloads the page, and the game is kept
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.pos[1] >= door.H:
                if ev.button == 1:
                    self.press(self.bar.hit(ev.pos))
                continue
            out.append(ev)
        return out

    async def frame(self, clock):
        self.screen.fill((8, 8, 14), pygame.Rect(0, door.H, door.W, STRIP))
        self.bar.draw(self.screen)
        pygame.display.flip()
        self.n += 1
        if self.n % 10 == 0:
            self.keep()
        if self.waiting:
            self.waiting -= 1
            text = websave.picked_raw(FILE_KEY)
            if text is not websave._MISSING:
                self.waiting, self.file = 0, text
        clock.tick(30)
        await asyncio.sleep(0)

    def keep(self):
        word = SHELF.tick()
        if word:
            self.bar.say(word, 600)

    # -------------------------------------------------------------- the strip
    def key(self, k, ch=''):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0, page=True))

    def press(self, act):
        if act is None:
            return
        if act == 'key:Type':
            try:
                text = WIN.prompt('Type it, then OK') if WIN is not None else None
            except Exception:
                text = None
            text = '' if text is None or str(text) in ('null', 'undefined') else str(text)
            for ch in text:
                self.key(pygame.key.key_code(ch.lower()) if ch.isalnum() and ch.isascii() else ord(ch), ch)
            v = self.v
            if text and v is not None and (getattr(v, 'roll', None) or v.kind == 'prelude' and v.st.get('Screen') == 'roll'):
                self.key(pygame.K_RETURN, '\r')
        elif act.startswith('key:'):
            if act in ('key:Keep', 'key:Back') and self.v is None:
                self.bar.say('Go on with a game first.')
            else:
                k = self.bar.keys[act]
                self.key(k, chr(k) if 32 <= k < 127 else '')
        elif act == 'save':
            if not SHELF.names():
                self.bar.say('Nothing to save yet: start a game first.')
            elif websave.download(FILE_KEY, FILE_NAME, SHELF.whole()) is not False:
                self.bar.say('Saved to a file in your downloads.', 300)
            else:
                self.bar.say('That could not be saved to a file here.', 300)
        elif act == 'load':
            websave.pick(FILE_KEY)
            self.waiting = 30 * 180
            self.bar.say('Choose a save file...')
        elif act == 'menu':
            self.keep()
            go_home()


def go_home():
    if WIN is not None:
        WIN.location.href = '../../'


# ------------------------------------------------------------------ door.py's own loops, one frame at a time

async def show(pg, page):
    """door.show"""
    clock, pg.v = pygame.time.Clock(), None
    while True:
        for ev in pg.events():
            a = page.handle(ev)
            if a:
                return a
        if pg.file is not None:
            return 'file'
        page.draw(pg.table)
        await pg.frame(clock)


async def loop(pg, v, keep):
    """play.loop and city.loop"""
    v.keep, pg.v = keep, v
    if v.kind == 'city' and keep.fresh:
        keep.moved(v)
    clock = pygame.time.Clock()
    while True:
        for ev in pg.events():
            left = door.event(v, ev)
            if left is None:
                (cityview if v.kind == 'city' else play).handle(v, ev)
            elif not left:
                return keep.leave
        if pg.file is not None:
            keep.moved(v)
            return 'file'
        if v.kind == 'prelude':
            if v.st.get('Screen') == 'tocity' and not v.reading:
                v.st['Screen'] = 'end'
                keep.moved(v)
                play.CARRY[:] = [v.st]
                return 'carry'
            v.tick(clock.get_time() / 1000.0)
        else:
            v.t += clock.get_time() / 1000.0
        v.draw()
        await pg.frame(clock)


# ------------------------------------------------------------------ games that come from somewhere else

def old_page(obj):
    """A Prelude as the page kept it before this one: {St, Log}. The game's own check, or SaveRefused."""
    st = json.loads(json.dumps(obj['St'] if isinstance(obj, dict) and 'St' in obj else obj))
    if isinstance(st, dict) and st.get('Screen') == 'tocity':
        st['Screen'] = 'end'
    st = saves.built('prelude', {'Kind': 'prelude', 'St': st})
    s = saves.prelude_old(st)
    if isinstance(obj, dict) and isinstance(obj.get('Log'), list):
        s['Log'] = [str(x) for x in obj['Log']][-saves.SAID:]
    return s


def games_in(text):
    """{kind: [(state, label, own)]} of a file: this page's, one PC save, or an older page's. The newest is last. A game can have two:
    the one kept after every move, and the player's own [Keep]."""
    obj, found = json.loads(text), []
    if isinstance(obj, dict) and obj.get('format') == webshelf.FORMAT and isinstance(obj.get('files'), dict):
        found = [(json.loads(t), not n.startswith('auto-')) for n, t in obj['files'].items() if isinstance(t, str) and n.endswith('.json')]
    elif isinstance(obj, dict) and 'savekit' in obj:
        found = [(obj, False)]
    if not found:
        s = old_page(obj)
        return {'prelude': [(s, saves.label_of('prelude', saves.built('prelude', s)), False)]}
    out = {}
    for env, own in sorted([e for e in found if isinstance(e[0], dict)], key=lambda e: float(e[0].get('saved_at') or 0)):
        s = env.get('state')
        kind = s.get('Kind') if isinstance(s, dict) else None
        if kind in saves.KINDS and not any(x[2] == own for x in out.get(kind, [])):
            try:
                out.setdefault(kind, []).append((s, saves.label_of(kind, saves.built(kind, s)), own))
            except saves.SaveRefused as no:
                print('that one does not open:', no)
    out = dict((k, g) for k, g in out.items() if g)
    if not out:
        raise saves.SaveRefused('That file holds no game that opens here')
    return out


async def take_file(pg, shelf):
    """What the player chose with Load file. A game that is kept is never put away without a yes."""
    text, pg.file = pg.file, None
    try:
        got = games_in(text)
    except Exception as no:
        print('that file did not load', repr(no))
        return 'That is not a Children of the Rift save. Your games are as they were.'
    said = []
    for kind, two in got.items():
        label = two[-1][1]
        old = next((k for k in shelf.look()[0] if k.kind == kind), None)
        if old is not None:
            a = await show(pg, door.Page('OPEN THE GAME IN THIS FILE?', [('It is %s, %s.' % (door.TITLES[kind], label), door.INK),
                                                                         ('The one kept here, %s, gives up its place to it.' % old.label, door.AMBER)],
                                         [('No. Keep the one I have.', 'no'), ('Yes. Open the one in the file.', 'yes')], esc='no'))
            if a != 'yes':
                continue
        shelf.clear(kind)
        now = shelf.kit.clock
        try:
            for i, (state, word, own) in enumerate(two):
                shelf.kit.clock = lambda at=now() - len(two) + 1 + i: at      # the newer of the two stays the newer
                shelf.keep(kind, state, word, own=own)
        finally:
            shelf.kit.clock = now
        said.append(label)
    pg.bar.say('Loaded.' if said else 'Nothing was changed.')
    return None


def move_in(shelf):
    """The Prelude an older page kept in this browser goes on the shelf. The old text stays, under another name."""
    raw = websave.get_raw(FILE_KEY)
    if raw is websave._MISSING:
        return None
    try:
        s = old_page(json.loads(raw))
        if not any(k.kind == 'prelude' for k in shelf.look()[0]):
            shelf.keep('prelude', s, saves.label_of('prelude', saves.built('prelude', s)))
        word = None
    except Exception as no:
        print('the older save did not open', repr(no))
        word = 'The game this page kept before could not be read.'
    if websave.put_raw(FILE_KEY + ':old', raw):
        websave.clear(FILE_KEY)
        return word and word + ' A copy is set aside.'
    return word and word + ' It is left where it is.'


# ------------------------------------------------------------------ door.run

async def run(pg, first='prelude'):
    shelf = saves.Shelf(FOLDER)
    word = move_in(shelf)
    bad = [word] if word else []
    go = 'front'
    while True:
        try:
            if go == 'front':
                page = door.front(first, shelf, bad)
                bad = []
                if page is None:
                    go = 'new:' + first
                    continue
                if not any(a == 'new:city' for _, a in page.options):
                    page.options.insert(-1, ('Start in Elysium Drift, with a new crew.', 'new:city'))
                go = await show(pg, page)
            elif go == 'quit':
                pg.keep()
                go_home()
                go = 'front'
            elif go == 'file':
                word = await take_file(pg, shelf)
                bad, go = [word] if word else [], 'front'
            elif go.startswith('new:'):
                kind = go[4:]
                old = next((k for k in shelf.look()[0] if k.kind == kind), None)
                if old:
                    a = await show(pg, door.Page('START AGAIN?', [(door.put_away(kind, old.label), door.INK)],
                                                 [('No. Keep the one I have.', 'no'), ('Yes. Start a new one.', 'yes')], esc='no'))
                    if a != 'yes':
                        go = 'file' if a == 'file' else 'front'
                        continue
                if kind == 'prelude':
                    go = await loop(pg, play.View(pg.table, game.new_game()), door.Keeper(shelf, fresh=True))
                    continue
                who = 'back'
                while who == 'back':
                    style = await show(pg, door.welcome_city())
                    who = await show(pg, door.who_rolls()) if style.startswith('style:') else style
                if who in ('quit', 'file'):
                    go = 'front' if who == 'quit' else 'file'
                    continue
                c = city.new_city(seed=door.new_seed(), credits=city.COLD_CREDITS, difficulty=style.split(':')[1])
                c['own_dice'] = who == 'dice:own'
                go = await loop(pg, cityview.View(pg.table, c=c), door.Keeper(shelf, fresh=True))
            elif go.startswith('open:'):
                slot = go[5:]
                kind = 'city' if 'city' in slot else 'prelude'
                try:
                    g, state, why = shelf.open(slot, kind)
                except saves.SaveRefused as no:
                    bad, go = [str(no)], 'front'
                    continue
                v = cityview.View(pg.table, c=g) if kind == 'city' else play.View(pg.table, g)
                v.back(g, state)
                v.tell(why or 'Welcome back.')
                go = await loop(pg, v, door.Keeper(shelf))
            elif go == 'carry':
                c = city.from_prelude(play.CARRY.pop())
                go = await loop(pg, cityview.View(pg.table, c=c), door.Keeper(shelf, fresh=True))
            else:
                go = 'front'
        except Exception:                                # a step that cannot be shown does not stop the page: the last kept move is on the first screen
            traceback.print_exc()
            bad, go = ['Something went wrong there. Your game is kept as it was before that step.'], 'front'
            await asyncio.sleep(0)                       # were the first screen itself to fail, the tab would still answer


async def main():
    pygame.init()
    pygame.display.set_caption('Children of the Rift')
    pg = Page(pygame.display.set_mode((door.W, door.H + STRIP)))
    if SHELF.lost:
        pg.bar.say(SHELF.lost, 600)
    elif SHELF.refused:
        pg.bar.say(websave.NOT_KEPT, 600)
    await run(pg)


SHELF = webshelf.Shelf(FOLDER)
asyncio.run(main())
