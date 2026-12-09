# Ashfall - browser build (pygbag): the game's own engine under a tablet-first window (web/textfront.py).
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
from ashfall import chargen, game, rng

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


STYLES = (('For the story', 'easy', 'You are here for the people, the places and the tale. The road is kinder.'),
          ('In the thick of it', 'normal', 'The fallen world as the rules write it. Hard, fair, every roll shown.'),
          ('I am a master', 'master', 'You have walked this road before. The ash does not forgive.'))


class Web(object):
    """The welcome (how you like to play), a ready wanderer, then the game's own view()/command()."""
    def __init__(self):
        self.st, self.diff, self.step = None, 'normal', 'welcome'
        if not rng.started():
            rng.init(int.from_bytes(os.urandom(3), 'big') + 1)
        self.who = [(p, chargen.finish(chargen.premade_draft(p), 'preview')) for p in chargen.PREMADES]

    def view(self):
        if self.step == 'welcome':
            return {'Title': 'Welcome, wanderer', 'Text': ['WELCOME, WANDERER.', '', 'Before we meet your character, one question, so the game fits the way you like to play.',
                                                           'Every roll is shown, whichever you choose. (In the browser the game rolls the dice.)'],
                    'Options': [{'Text': '%s: %s' % (t, line), 'Cmd': 'diff:' + d} for t, d, line in STYLES]}
        if self.step == 'who':
            text = ['PICK A WANDERER', '', 'One ready-made character for each role. (Making your own is in the PC version for now.)', '']
            opts = []
            for i, (p, ch) in enumerate(self.who):
                text += [chargen.summary(ch), '  ' + p['Plays'], '']
                opts.append({'Text': 'Play %s, the %s.' % (p['Name'], p['Role']), 'Cmd': 'who:%d' % i})
            return {'Title': 'Quick play', 'Text': text, 'Options': opts}
        v = game.view(self.st)
        lead = self.st['Party'][0]
        rib = [('Day', str(self.st['Day']))] + [(m['Name'], 'HP %d/%d' % (m['Hp']['cur'], m['Hp']['max'])) for m in self.st['Party']]
        return {'Title': v['Title'], 'Text': list(self.st.get('Log') or [])[-300:], 'Ribbon': rib,
                'Options': [{'Text': l, 'Cmd': c} for l, c in v['Options'] if c != 'bot']}

    def command(self, cmd):
        if cmd.startswith('diff:'):
            self.diff, self.step = cmd[5:], 'who'
        elif cmd.startswith('who:'):
            ch = chargen.finish(chargen.premade_draft(chargen.PREMADES[int(cmd[4:])]))
            self.st, lines = game.new_game(ch, self.diff, seed=rng.seed(), tutor=True)
            self.st['Log'] = list(lines)
            self.step = 'game'
        else:
            game.command(self.st, cmd)
        return self.view()


TMP = os.path.join(tempfile.gettempdir(), 'ashfall_web.json')


async def main():
    pygame.init()
    pygame.display.set_caption('Ashfall')
    screen = pygame.display.set_mode((textfront.W, textfront.H))
    w = Web()

    def snapshot():
        if w.st is None:
            return None
        game.save(w.st, TMP)
        with open(TMP, encoding='utf-8') as h:
            return {'State': json.load(h), 'Diff': w.diff}

    def restore(obj):
        with open(TMP, 'w', encoding='utf-8') as h:
            json.dump(obj['State'], h)
        w.st = game.load(TMP)
        w.diff, w.step = obj.get('Diff', 'normal'), 'game'
        w.st['Log'] = list(w.st.get('Log') or [])[-300:] + ['', 'Welcome back, wanderer. Day %d.' % w.st.get('Day', 1)]
        front.refresh()

    bar = websave.Bar(pygame, textfront.W)
    keeper = websave.Keeper('ashfall', 'Ashfall-save.json', snapshot, restore, bar)
    front = textfront.TextFront(screen, w.view, w.command, 'Ashfall', accent=(230, 120, 70), keeper=keeper)
    keeper.start()
    clock = pygame.time.Clock()
    while True:
        for ev in pygame.event.get():
            textfront.handle(front, fix(ev))
        front.draw()
        clock.tick(30)
        await asyncio.sleep(0)


asyncio.run(main())
