# Split Horizon 2 - browser build (pygbag): the game's own engine under a tablet-first window (web/textfront.py).
# Doc 12-08: the page scales the canvas, and clicks landed on the wrong tile. The mouse is read from the page here,
# in the canvas's own pixels, and handed to the game as if pygame had said it.
import asyncio, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'web'))
import pygame
import json, tempfile
import textfront
import websave
from splithorizon import console, moves, party, state as state_module

try:
    import platform
    WIN = platform.window
    WIN.eval("""(function(){
      function hook(){
        const c = document.querySelector('canvas');
        if (!c) { setTimeout(hook, 200); return; }
        function h(e){ const r = c.getBoundingClientRect();
          window.__nlm = [Math.round((e.clientX - r.left) * c.width / r.width), Math.round((e.clientY - r.top) * c.height / r.height)]; }
        ['mousedown','mousemove','mouseup'].forEach(function(t){ c.addEventListener(t, h, true); });
      }
      hook();
      window.__shift = false;
      ['keydown','keyup'].forEach(function(t){ window.addEventListener(t, function(e){ window.__shift = !!e.shiftKey; }, true); });
    })()""")
except Exception as e:                       # not in a browser: the game's own mouse
    WIN = None
    print('web mouse: off', e)

_get_pos = pygame.mouse.get_pos


def page_shift():
    try:
        return bool(WIN.__shift)
    except Exception:
        return False


def page_pos():
    try:
        p = WIN.__nlm
        return (int(p[0]), int(p[1]))
    except Exception:
        return None


def mouse_pos():
    return page_pos() or _get_pos()


pygame.mouse.get_pos = mouse_pos
SHOWN = [0]


PEND = []


def fix(ev):
    if WIN is not None and ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
        p = page_pos()
        if p:
            if ev.type == pygame.MOUSEBUTTONDOWN and SHOWN[0] < 5:
                SHOWN[0] += 1
                print('web mouse: pygame said %s, the page says %s' % (ev.pos, p))
            d = dict(ev.dict)
            d['pos'] = p
            return pygame.event.Event(ev.type, d)
    if ev.type == pygame.KEYDOWN and getattr(ev, 'unicode', '') and WIN is not None:
        ch = ev.unicode
        if ch.isalpha() and (getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT or pygame.key.get_mods() & pygame.KMOD_SHIFT or page_shift()):
            ch = ch.upper()                              # the browser hands the letter over lower-case even with Shift held
        PEND.append(ch.lower())                          # Doc 12-08: a KEYDOWN that already has its letter; its TEXTINPUT twin is dropped
        del PEND[:-8]
        if ch != ev.unicode:
            d = dict(ev.dict); d['unicode'] = ch
            return pygame.event.Event(pygame.KEYDOWN, d)
        return ev
    if ev.type == pygame.TEXTINPUT and ev.text and ev.text[0].lower() in PEND:
        PEND.remove(ev.text[0].lower())
        return pygame.event.Event(pygame.NOEVENT)
    if ev.type == pygame.TEXTINPUT and ev.text:          # Doc 12-08 (owner 16:18 "did not accept key presses"): in the browser a letter
        ch = ev.text[0]                                  # comes as TEXTINPUT, and its KEYDOWN carries no character: the game reads KEYDOWN
        try:
            k = pygame.key.key_code(ch.lower()) if ch.isalnum() else ord(ch)
        except Exception:
            k = ord(ch)
        return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0)
    if ev.type == pygame.KEYDOWN and not getattr(ev, 'unicode', '') and 32 <= getattr(ev, 'key', 0) < 127 and WIN is not None:
        return pygame.event.Event(pygame.NOEVENT)        # its TEXTINPUT twin brings it, with the character
    return ev


RIBBON = (('RUN', (('Board', 'board'), ('Jack in', 'screen:jackin'), ('Scan', 'scan'), ('Copy', 'copy'), ('Jack out', 'jackout'))),
          ('DECK', (('Programs', 'screen:programs'), ('Parts', 'screen:parts'), ('Deck', 'screen:deck'), ('Studio', 'screen:studio'))),
          ('CITY', (('Shop', 'screen:shop'), ('Stores', 'screen:stores'), ('Dealers', 'screen:dealers'), ('Pawn', 'screen:pawn'), ('Fence', 'screen:fence'), ('Undertow', 'screen:den'),
                    ('Noodles', 'screen:bar'), ('Clinic', 'screen:clinic'), ('Market', 'screen:market'), ('Trade', 'screen:trade'), ('Contracts', 'screen:contracts'), ('Stash', 'screen:stash'),
                    ('Modules', 'screen:modules'))),
          ('RUNNER', (('Chrome', 'screen:chrome'), ('Sheet', 'screen:sheet'), ('Skills', 'screen:skills'), ('Implants', 'screen:implants'), ('Standing', 'screen:standing'),
                      ('Journal', 'screen:journal'), ('Insure', 'screen:insure'), ('Crew', 'screen:crew'), ('Home', 'screen:home'), ('Bank', 'screen:bank'), ('School', 'screen:school'))),
          ('SYSTEM', (('Recap', 'recap'), ('Help', 'help'), ('Rest', 'rest'))))
SCREEN_VERBS = {'jackin': 'board', 'programs': 'deck', 'parts': 'parts', 'deck': 'deck', 'shop': 'shop', 'clinic': 'pay', 'market': 'market',
                'feed': 'feed', 'modules': 'modules', 'dealers': 'dealers', 'sheet': 'sheet', 'skills': 'skills', 'implants': 'implants', 'standing': 'standing',
                'journal': 'journal', 'insure': 'insure', 'crew': 'crew', 'bar': 'bar',
                'home': 'home', 'fence': 'fence', 'stores': 'stores', 'pawn': 'pawn', 'den': 'den', 'studio': 'studio', 'bank': 'bank', 'school': 'school', 'trade': 'goods', 'chrome': 'chrome', 'contracts': 'terms', 'stash': 'stash'}
STYLES = (('For the story', 'easy', 'The city is kinder: you are here for the people and the tale.'),
          ('In the thick of it', 'normal', 'The city as the rules write it. Every roll shown.'),
          ('Hard', 'hard', 'The city plays rough.'),
          ('Master', 'master', 'You have run this grid before.'))
ROLES = (('decker', 'Decker: you run the net.'), ('gun', 'Gun: you hold the door.'), ('mage', 'Mage: the city has a second, older grid.'),
         ('face', 'Face: you talk the job into being.'), ('rigger', 'Rigger: drones and wheels.'))


class Web(object):
    """The welcome (how you like to play, who you are), then the console game with the window's own move list."""
    def __init__(self):
        self.game, self.step, self.diff, self.role, self.screen, self.log, self.menu = None, 'welcome', 'normal', 'decker', '', [], None

    def view(self):
        if self.step == 'welcome':
            return {'Title': 'Welcome', 'Text': ['SPLIT HORIZON', '', 'Before you jack in, two questions so the city fits the way you like to play.',
                                                 'Every roll is shown. (In the browser the game rolls the dice.)', '', 'How do you like to play?'],
                    'Options': [{'Text': '%s: %s' % (t, w), 'Cmd': 'diff:' + d} for t, d, w in STYLES]}
        if self.step == 'role':
            return {'Title': 'Who are you?', 'Text': ['WHO ARE YOU IN THIS CITY?', '', 'Your primary role. A crew fills the others later.'],
                    'Options': [{'Text': w, 'Cmd': 'role:' + r} for r, w in ROLES]}
        g, st = self.game, self.game['State']
        rib = [('Day', str(st['Day'])), ('Credits', str(st['Credits'])), ('Heat', str(st['Heat'])), ('Level', str(st['Level']))]
        if self.menu:
            plates = dict(RIBBON)[self.menu]
            return {'Title': self.menu, 'Text': self.log[-300:], 'Ribbon': rib,
                    'Options': [{'Text': n, 'Cmd': c} for n, c in plates] + [{'Text': 'Back', 'Cmd': 'menu:'}]}
        m = moves.moves(g, self.screen)
        opts = [{'Text': mv['Label'], 'Cmd': mv['Command']} for mv in m['Moves'] if not str(mv['Command']).startswith('open:')]
        if g['Run'] is None and not st['Pending'] and not st['PendingEvent'] and not g.get('Fight') and not g.get('Desk'):
            opts += [{'Text': 'Menu: %s' % name.title(), 'Cmd': 'menu:' + name} for name, _ in RIBBON if name != 'RUN']
        return {'Title': '%s   %s' % (console.prompt(g), m.get('Title') or ''), 'Text': self.log[-300:], 'Ribbon': rib, 'Options': opts}

    def send(self, line):
        self.log.append('> ' + line)
        self.log += [str(x) for x in console.command(self.game, line)]
        self.log = self.log[-1500:]

    def command(self, cmd):
        if cmd.startswith('diff:'):
            self.diff, self.step = cmd[5:], 'role'
        elif cmd.startswith('role:'):
            self.role = cmd[5:]
            self.game, lines = console.start('runner', int.from_bytes(os.urandom(3), 'big'), '', difficulty_level=self.diff, tutorial=True, role=self.role)
            self.log = [str(x) for x in lines]
            self.step = 'game'
        elif cmd.startswith('menu:'):
            self.menu = cmd[5:] or None
        else:
            self.menu = None
            if cmd.startswith('screen:job:') or (cmd.count(':') == 2 and cmd.startswith('screen:')):
                self.screen = cmd[7:]
            elif cmd.startswith('screen:'):
                name = cmd[7:]
                self.screen = '' if name == 'jackin' else name
                self.send(SCREEN_VERBS.get(name, 'board'))
            else:
                if cmd.split()[:1] in (['board'], ['jobs'], ['rest']) or self.screen.startswith('job:'):
                    self.screen = ''
                was_run = self.game['Run'] is not None
                self.send(cmd)
                st = self.game['State']
                if was_run != (self.game['Run'] is not None) or st['Pending'] or st['PendingEvent']:
                    self.screen = ''
        return self.view()


TMP = os.path.join(tempfile.gettempdir(), 'splithorizon_web.json')


async def main():
    pygame.init()
    pygame.display.set_caption('Split Horizon')
    screen = pygame.display.set_mode((textfront.W, textfront.H))
    w = Web()

    def snapshot():
        if w.game is None or w.game['Run'] is not None or w.game.get('Fight') or w.game.get('Desk'):
            return None                                   # mid-run or mid-fight: the last calm moment stays the save
        state_module.save(w.game['State'], TMP)
        with open(TMP, encoding='utf-8') as h:
            return {'State': json.load(h), 'Log': w.log[-200:], 'Diff': w.diff, 'Role': w.role}

    def restore(obj):
        with open(TMP, 'w', encoding='utf-8') as h:
            json.dump(obj['State'], h)
        state = state_module.load(TMP)
        w.game = console.new_game(state, console.load_content(), '')
        w.log = list(obj.get('Log') or []) + ['', 'Welcome back, %s. Day %d.' % (state.get('Handle', 'runner'), int(state.get('Day', 1)))]
        w.diff, w.role, w.step, w.screen, w.menu = obj.get('Diff', 'normal'), obj.get('Role', 'decker'), 'game', '', None
        front.refresh()

    bar = websave.Bar(pygame, textfront.W)
    keeper = websave.Keeper('splithorizon', 'SplitHorizon-save.json', snapshot, restore, bar)
    front = textfront.TextFront(screen, w.view, w.command, 'Split Horizon', accent=(90, 220, 255), keeper=keeper)
    keeper.start()
    clock = pygame.time.Clock()
    while True:
        for ev in pygame.event.get():
            textfront.handle(front, fix(ev))
        front.draw()
        clock.tick(30)
        await asyncio.sleep(0)


asyncio.run(main())
