"""Children of the Rift, P-1: the window (Doc, 12-08). Draws the state from phoenix/game.py and listens.

Run:  python view/play.py          mouse or keys: click a choice or press its key; Space goes on; Page Up or the wheel reads back;
                                   it saves itself after every move; F5 keeps a moment, F9 goes back to it, Esc asks before it leaves
      python view/play.py --shots DIR   (no window: plays P-1 by itself and saves a picture of each screen)
All drawing is our own, in code, until Dexter's art lands in art/ (a portrait art/<Name>.png is used when it is there).
"""
import copy
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
if '--shots' in sys.argv:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame  # noqa: E402

from phoenix import BUILD, VERSION, dice, flaws, game, gifts, grow, moves, paths, saves, tally  # noqa: E402
sys.path.insert(0, HERE)
import letters  # noqa: E402  0.8.4: a key that comes as a letter only
import typeface  # noqa: E402  0.10.0: the game's own letters
import door  # noqa: E402  GEM-532: the first screen, the saves and the way out (the PC game only)
import growpage  # noqa: E402  0.10.0
import own as ownview  # noqa: E402  GEM-715: the pages of making your own crew
from fx import FX, bars  # noqa: E402  POP-03: the motion; PX-93: the crew's bar
from sfx import Sfx  # noqa: E402  POP-05: the sound

W, H = 1024, 720
SIDE = 250                       # the crew down the right
PANELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'panels')   # ART-33: comic panels, when made
PANEL_RECT = (48, 58, 928, 522)   # 16:9 on the 1024 x 720 screen, room for the caption under it
INK = (236, 240, 245)           # Dexter's ART-DIRECTION_v1 (15:14): WHITE #ECF0F5
DIM = (130, 136, 154)            # DIM #82889A
NEON = (255, 70, 170)            # NEON #FF46AA
CYAN = (70, 210, 255)            # CYAN #46D2FF
AMBER = (255, 170, 70)           # AMBER #FFAA46
GREEN = (110, 255, 165)          # GREEN #6EFFA5: the Breach ONLY (Strain, BP, mutation, breachfire); Gandor's light rule, canon 15:08
BG = (10, 10, 18)                # BG #0A0A12
PANEL = (11, 11, 16)             # PANEL #0B0B10
RULE = (60, 58, 78)              # panel rule #3C3A4E
SAVE = os.path.join(HERE, '..', 'saves', 'quick.json')
BROWSER_MODE = False      # GEM-530: web/main.py sets this True; the PC game never does
CHOICE_BOTTOM = H - 10    # GEM-530: web/main.py lifts this above the page's button bar
CUT_SECONDS = 6.0
KEYS = '1234567890-='      # GEM-531: a choice's own key; the tenth is 0, then - and =
OLDER = (170, 176, 192)    # what was said before the last thing you did
CARRY = []                 # GEM-532: the Prelude whose crew goes on to the city

LOOKS = {                        # a cutscene frame's backdrop, until Dexter's frames: two colours and a shape
    'black': ((0, 0, 0), (8, 8, 12), None), 'city': ((10, 14, 30), (30, 40, 70), 'city'), 'green': ((6, 30, 14), (60, 200, 90), 'city'),
    'neon': ((20, 8, 30), (120, 30, 110), 'city'), 'spire': ((14, 10, 30), (90, 40, 120), 'spire'), 'lamp': ((10, 8, 6), (70, 50, 20), 'lamp'),
    'pad': ((6, 12, 20), (20, 80, 110), 'pad'), 'static': ((20, 20, 24), (90, 90, 100), 'static'), 'market': ((18, 8, 24), (110, 40, 90), 'city'),
    'rigs': ((8, 10, 18), (30, 40, 70), 'lamp'), 'net': ((4, 10, 24), (40, 120, 200), 'net'),
}


class View(object):
    kind = 'prelude'
    NOT_YET = 'Nothing to save yet: the crew comes first.'
    LEAVE = 'Your game is kept as it stands. Go on opens it here again.'
    LEAVE_NOW = 'Nothing is kept yet: the crew comes first.'
    LEAVE_ROLL = 'You are in the middle of a roll. Go on opens the game just before this choice, with nothing rolled.'

    def __init__(self, screen, st):
        self.screen, self.st = screen, st
        self.font = typeface.font(26)
        self.small = typeface.font(21)
        self.big = typeface.font(40)
        self.huge = typeface.font(56)
        self.buttons = []                  # (rect, cmd)
        self.log = []                      # what happened, newest last
        self.part_at, self.in_part = 0, None      # 0.9.6: where in it this Part began
        self.typed = ''
        self.keep, self.ask, self.note = None, None, None      # GEM-532: door.Keeper on a PC (None in a browser and in tests), a question, a word
        self.fresh = 0                     # GEM-531: how many of the newest lines came from the last thing done
        self.back_up = 0                   # how far the player has read back in the words, in lines
        self.page = 8                      # the lines on show without the two marks: no step back goes further (Webz, 0.7.4 r2)
        self.wrapped = {}
        self.reading = []                  # words the next screen would not show: read first, then Go on
        self.t = 0.0
        self.cut_t = 0.0
        self.pics = {}
        self.lights = {}
        self.die_t = 99.0
        self.fx = FX(os.path.join(HERE, '..', 'saves'))   # POP-03
        self.sfx = Sfx(os.path.join(HERE, '..', 'sound'), os.path.join(HERE, '..', 'saves'))   # POP-05
        self.own = ownview.Pages(self)
        self.roll = None                   # 0.8.5: {'cmd', 'typed', 'ask', 'told', 'was'} while a die of the player's own is asked for inside a choice
        self.deaf = 0.0                    # a moment after the last die in which a number chooses nothing: it was meant for a die

    # -------------------------------------------------------------- input
    def do(self, cmd):
        if cmd == 'noop':
            return
        if self.st['Screen'] == 'own' and self.own.cmd(cmd):
            return
        if cmd.startswith('log:'):                               # a press on "more lines above" or "below"
            return self.read_back(5 if cmd == 'log:up' else -5)
        if cmd.startswith('die:'):
            if self.asked():
                self.rolled(cmd[4:])
            return
        if self.roll:                                            # nothing else until the die has fallen, or the choice is taken back
            return
        if self.reading:
            self.reading, self.back_up, self.cut_t = [], 0, 0.0
            if self.keep:
                self.keep.moved(self)
            return
        if self.keep and cmd == 'restart':
            return self.keep.ask_again(self)
        if self.keep and cmd == 'tocity' and self.keep.ask_city(self):
            return
        self.really(cmd)

    def really(self, cmd, typed=()):
        """The choice, done. With the player's own dice (0.8.5) it is played with the ones typed so far. If one more is needed it stops there: the
        screen shows the game as far as it got, the die is asked for, and the choice is played again from its start. The game's own dice
        fall the same each time. Until the last die has fallen it is the game before the choice that is kept."""
        if cmd == 'restart':
            self.log, self.part_at, self.in_part = [], 0, None
        snap, heard = self.fx.snap(self.st), self.sfx.snap(self.st)   # POP-03, POP-05: what is on the screen now
        told, again = 0, self.st.get('LastRoll') if self.roll else None
        was = None
        if self.st.get('OwnDice'):
            if self.roll:                                            # back to before the choice
                was, told = self.roll['was'], self.roll['told']
                self.put_back(was)
            else:
                was = (copy.deepcopy(self.st), dice.state(), list(self.log), self.fresh)
            dice.hand = dice.Hand(typed)
        before, ask = self.st.get('LastRoll'), None
        try:
            game.act(self.st, cmd)
        except dice.YourRoll as need:
            ask = need.ask
        finally:
            dice.hand = None
        if again and again == self.st.get('LastRoll'):             # played again: the same roll is not heard or shown twice
            heard = heard[:4] + (self.st['LastRoll'],) + heard[5:]
        elif self.st.get('LastRoll') and self.st.get('LastRoll') is not before:
            self.die_t = 0.0                                  # Gandor's gate 2: the roll is a moment, seen, not a number in a log
        self.fx.changes(snap, self.st)   # POP-03
        if not cmd.startswith('grow:'):                       # 0.10.0: four hit points that go elsewhere are no blow
            self.sfx.events(heard, self.st)   # POP-05
        if self.st.get('Approach') and self.st['Part'] != self.in_part:      # 0.9.6 (by hand): a new Part opened under the last one's rolls
            self.part_at, self.in_part = len(self.log), self.st['Part']
        if self.st['Out']:
            self.log += self.st['Out']
            self.part_at = max(0, self.part_at - max(0, len(self.log) - 400))
            self.log = self.log[-400:]
        self.fresh, self.back_up, self.typed = len(self.st['Out']) - told, 0, ''
        if ask:
            self.roll = {'cmd': cmd, 'typed': list(typed), 'ask': ask, 'told': len(self.st['Out']), 'was': was}
            self.cut_t = 0.0
            return
        self.roll, self.deaf = None, 0.6 if typed else 0.0
        if self.st['Screen'] not in ('assign', 'roll', 'outcome', 'fight', 'own') and not self.resting() and any(x.strip() for x in self.st['Out']):
            self.reading = list(self.st['Out'])                  # GEM-531: what "Go on" says; the next screen has no room for it
            while not self.reading[0].strip():
                self.reading.pop(0)
        self.cut_t = 0.0
        if self.keep:
            self.keep.moved(self)

    def put_back(self, was):
        """The game as it was before a choice whose dice are being asked for. was is kept whole, for the next die."""
        self.st.clear()
        self.st.update(copy.deepcopy(was[0]))
        dice.set_state(was[1])
        self.log, self.fresh = list(was[2]), was[3]

    def asked(self):
        """The die the screen is asking for, or None: one inside a choice (self.roll), or a check round's own."""
        if self.roll:
            return self.roll['ask']
        st = self.st
        if st['Screen'] != 'roll' or self.reading:
            return None
        h, p = game.hero(st, st['RollFor']), game.part(st)
        sk = st['Assign'][h['Name']]
        why = p['CheckWhat'][sk]
        return {'Who': h['Name'], 'What': sk, 'N': 1, 'Sides': 20, 'Plus': game.skill_bonus(h, sk)[0] + game.style_bonus(st), 'Vs': game.vs(st, game.dc_of(st, p)),
                'Why': why, 'Which': 1, 'Of': 1, 'Keep': '', 'Helped': game.helped(st, h['Name'])}

    def rolled(self, n):
        """The player's dice show n; or 'game': the game rolls this one; or 'back': not yet."""
        a = self.asked()
        if not self.roll:                                            # a check round's die: a move of its own
            if n == 'back':
                self.really('unpick')
            elif n == 'game' or 1 <= int(n) <= 20:
                self.really('typed:%s' % n)
            return
        if n == 'back':
            return self.not_yet()
        if n == 'game':
            return self.really(self.roll['cmd'], self.roll['typed'] + [None])
        if str(n).isdigit() and a['N'] <= int(n) <= a['N'] * a['Sides']:
            self.really(self.roll['cmd'], self.roll['typed'] + [int(n)])

    def not_yet(self):
        """Esc before the first die: the choice is taken back."""
        was, self.roll, self.typed = self.roll['was'], None, ''
        self.put_back(was)
        self.fresh, self.back_up = was[3], 0

    def roll_key(self, ev):
        a = self.asked()
        most, ch = a['N'] * a['Sides'], ev.unicode or ''
        if ch and ch in '0123456789':
            if 1 <= int(self.typed + ch) <= most:                    # nothing the dice cannot show
                self.typed += ch
        elif ev.key == pygame.K_BACKSPACE:
            self.typed = self.typed[:-1]
        elif ev.key == pygame.K_g:
            self.rolled('game')
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.typed:
            self.rolled(self.typed)
            self.typed = ''

    def between(self):
        """A die is asked for on a screen that has no log: what was told before it is shown where the scene's words were."""
        return bool(self.roll) and self.st['Screen'] not in ('fight', 'outcome', 'assign', 'roll') and not self.resting()

    def resting(self):
        """The Intermission, once something has been done in it: its rolls are shown where its words were (GEM-531)."""
        st = self.st
        return st['Screen'] == 'part' and bool(game.part(st).get('Downtime')) and bool(st.get('Rested') or st.get('Downtime'))

    # -------------------------------------------------------------- GEM-532: what the keeper asks of this window
    def now(self):
        if self.roll:                                              # in the middle of a choice: the game before it is what is kept
            st, stand, log, _ = self.roll['was']
            state = saves.prelude_state(st, log, [])
            state['Dice'] = stand
            return state, saves.prelude_place(st)
        return (saves.prelude_state(self.st, self.log, self.reading), saves.prelude_place(self.st)) if self.st['Crew'] or self.st.get('Own') else None

    def back(self, st, state):
        st = dict(st)
        self.st.clear()
        self.st.update(st)
        self.roll = None
        if state.get('Dice'):
            dice.set_state(state['Dice'])
        self.log, self.reading = list(state.get('Log') or []), list(state.get('Page') or [])
        self.part_at, self.in_part = 0, self.st.get('Part') if self.st.get('Approach') else None
        self.typed, self.cut_t, self.die_t, self.back_up, self.fresh = '', 0.0, 99.0, 0, len(st.get('Out') or [])

    def tell(self, words):
        door.note(self, words)

    def shut(self):
        if self.st['Screen'] == 'fight' and getattr(self, 'show_log', False):
            self.show_log, self.back_up = False, 0
            return True
        if self.asked() and not (self.roll and self.roll['typed']):
            self.rolled('back')
            return True
        return False

    def read_back(self, n):
        n = max(-self.page, min(self.page, n))
        self.back_up = max(0, self.back_up + n)                  # the drawing holds it to what there is

    def options(self):
        """The choices on screen. In a browser there is no city to go on to, so the Prelude ends on its own last page (GEM-530)."""
        if self.asked():
            return []                                                # the die's own page (draw_roll)
        if self.reading:
            return [('Go on.', 'read:on')]
        if BROWSER_MODE and self.st.get('Screen') in ('end', 'tocity'):
            return [('Play the Prelude again.', 'restart')]
        return game.options(self.st)

    def key(self, ev):
        st = self.st
        self.sfx.wake()   # POP-05: a browser lets sound start on the first key or click
        if st['Screen'] in ('crew', 'own') and not self.reading and self.own.key(ev):
            return
        if st['Screen'] == 'grow' and not self.reading:           # 0.10.0
            k = growpage.key(ev, game.growing(st), game.grow_sel(st))
            if k:
                return self.do('grow:' + k)
            if ev.key == pygame.K_SPACE:
                return door.note(self, growpage.SPACE)
        if ev.key == pygame.K_n and not getattr(self, 'typed', ''):   # POP-05: the Sound setting
            self.log.append(self.sfx.toggle())
            return
        if ev.key == pygame.K_l and not getattr(self, 'typed', ''):            # Dexter PX-12: L shows the whole fight log (Gandor 17:26, 4)
            self.show_log, self.back_up = not getattr(self, 'show_log', False), 0
            return
        if ev.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):       # GEM-531
            self.read_back(8 if ev.key == pygame.K_PAGEUP else -8)
            return
        if ev.key == pygame.K_m and not getattr(self, 'typed', ''):   # POP-03: the one Motion setting
            self.log.append(self.fx.toggle())
            return
        if self.roll:                                             # F5 and F9 wait too: a half-played choice is never saved
            return self.roll_key(ev)
        if ev.key == pygame.K_F5:
            game.save(st, SAVE)
            self.log.append('Saved.')
            return
        if ev.key == pygame.K_F9:
            if os.path.exists(SAVE):
                try:
                    new = game.load(SAVE)                        # GEM-532: read whole before the running game is touched
                except (ValueError, OSError):
                    self.log.append('That save could not be read.')
                    return
                self.st.clear()
                self.st.update(new)
                self.log.append('Loaded.')
            return
        if self.asked():
            return self.roll_key(ev)
        opts = self.options()
        if ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER) and opts:
            if len(opts) == 1 or opts[0][0] in ('Go on.', 'Begin.') or ev.key != pygame.K_SPACE and self.st['Screen'] in ('welcome', 'style', 'dice', 'crew'):
                self.do(opts[0][1])
            else:                                                    # 0.10.0, played: a page read with Space, one Space too many, and it had chosen for them
                door.note(self, 'There is more than one way from here. Press a number.')
            return
        n = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3, pygame.K_5: 4, pygame.K_6: 5, pygame.K_7: 6, pygame.K_8: 7, pygame.K_9: 8,
             pygame.K_0: 9, pygame.K_MINUS: 10, pygame.K_EQUALS: 11}.get(ev.key)
        if n is not None and n < len(opts) and self.deaf <= 0:
            self.do(opts[n][1])

    def click(self, pos):
        self.sfx.wake()   # POP-05
        for r, cmd in self.buttons:
            if r.collidepoint(pos):
                return self.do(cmd)
        if self.st['Screen'] == 'cut' and not self.reading and not self.roll:
            self.do('cut:next')

    def tick(self, dt):
        self.t += dt
        self.die_t += dt
        self.deaf = max(0.0, self.deaf - dt)
        self.fx.update(dt)   # POP-03
        self.sfx.update(dt)   # POP-05
        if self.st['Screen'] == 'cut' and not self.reading and not self.ask and not self.roll:
            self.cut_t += dt
            if self.cut_t >= max(2.5, float(game.cut_frame(self.st).get('Dur') or CUT_SECONDS)):
                self.do('cut:next')

    # -------------------------------------------------------------- drawing helpers
    def wrap(self, text, font, width):
        out, line = [], ''
        for w in text.split(' '):
            t = (line + ' ' + w).strip()
            if font.size(t)[0] > width and line:
                out.append(line)
                line = w
            else:
                line = t
        if line:
            out.append(line)
        return out

    def text(self, lines, font, colour, x, y, width, gap=4, maxy=None):
        for raw in lines:
            col = colour
            if raw.startswith('[ROLL]') and ('mutation die' in raw or 'Strain' in raw.split(':')[0]):
                col = GREEN                                   # Dexter PX-23: a Breach roll is green, and only a Breach roll (Gandor 15:41)
            elif raw.startswith('[ROLL]'):
                col = CYAN
            elif raw.startswith('CLOCK') or raw.startswith('THE ROUND') or raw.startswith('FIGHT'):
                col = AMBER                                   # Dexter PX-23: the UI speaks in white and amber; neon pink is the Underveil's
            for ln in self.wrap(raw, font, width) if raw else ['']:
                if maxy and y > maxy:
                    return y
                self.screen.blit(font.render(ln, True, col), (x, y))
                y += font.get_height() + gap
        return y

    def look_pic(self, look, size):
        key = ('look', look, size)
        if key not in self.pics:
            path = os.path.join(HERE, '..', 'art', 'look_%s.png' % look)
            pic = pygame.image.load(path).convert() if os.path.exists(path) else None
            if pic is not None:                              # Dexter, 0.8.2: cut to the frame's shape, not squeezed into it. What matters stands a little below the middle
                w, h = pic.get_size()
                cw, ch = (w, min(h, w * size[1] // size[0])) if w * size[1] <= h * size[0] else (h * size[0] // size[1], h)
                pic = pygame.transform.smoothscale(pic.subsurface(((w - cw) // 2, max(0, min(h - ch, 386 - ch // 2)), cw, ch)), size)
            self.pics[key] = pic
        return self.pics[key]

    def panel_pic(self, cid, n, size):
        """ART-33 (Dexter): a comic panel for frame n (1 = the cut's first frame as written) of cut cid, if one has been made.
        art\\panels\\panels.json maps {cut: {frame number: file stem}}; the picture is <stem>.webp, .png or .jpg beside it.
        None when there is no map, no entry or no file: the cut then draws its look, as before. Loaded when first asked for."""
        key = ('panel', cid, n, size)
        if key not in self.pics:
            pic = None
            try:
                if not hasattr(self, '_panel_map'):
                    with open(os.path.join(PANELS, 'panels.json'), encoding='utf-8') as fh:
                        self._panel_map = json.load(fh)
                stem = self._panel_map.get(cid, {}).get(str(n))
                for ext in ('.webp', '.png', '.jpg') if stem else ():
                    path = os.path.join(PANELS, stem + ext)
                    if os.path.exists(path):
                        pic = pygame.transform.smoothscale(pygame.image.load(path).convert(), size)
                        break
            except Exception:
                self._panel_map = getattr(self, '_panel_map', {})
                pic = None
            self.pics[key] = pic
        return self.pics[key]

    def backdrop(self, look, rect):
        pic = self.look_pic(look, (rect[2], rect[3]))
        if pic is not None:                                  # Dexter's plate for this look
            self.screen.blit(pic, (rect[0], rect[1]))
            return
        a, b, shape = LOOKS.get(look, LOOKS['neon'])
        x0, y0, w, h = rect
        for i in range(h):
            k = i / max(1, h - 1)
            c = tuple(int(a[j] + (b[j] - a[j]) * k) for j in range(3))
            pygame.draw.line(self.screen, c, (x0, y0 + i), (x0 + w, y0 + i))
        s = self.screen
        if shape == 'city':
            for i in range(14):
                bw = 30 + (i * 37) % 50
                bh = 80 + (i * 53) % 180
                bx = x0 + i * (w // 14)
                pygame.draw.rect(s, (8, 6, 14), (bx, y0 + h - bh, bw, bh))
                for wy in range(y0 + h - bh + 8, y0 + h - 10, 14):
                    if (wy + bx) % 3:
                        pygame.draw.rect(s, (b[0] // 2 + 60, b[1] // 2 + 40, b[2] // 2 + 60), (bx + 6, wy, 4, 5))
        elif shape == 'spire':
            pygame.draw.polygon(s, (4, 2, 8), [(x0 + w * 0.62, y0 + h), (x0 + w * 0.645, y0 + h * 0.18), (x0 + w * 0.67, y0 + h)])
            r = 4 + 2 * math.sin(self.t * 3)
            pygame.draw.circle(s, (255, 240, 200), (int(x0 + w * 0.645), int(y0 + h * 0.18)), int(r))
        elif shape == 'lamp':
            pygame.draw.circle(s, (255, 210, 120), (x0 + w // 2, y0 + 40), 10)
            pygame.draw.polygon(s, (60, 45, 20), [(x0 + w // 2 - 10, y0 + 46), (x0 + w // 2 + 10, y0 + 46), (x0 + w // 2 + 180, y0 + h), (x0 + w // 2 - 180, y0 + h)])
        elif shape == 'pad':
            pygame.draw.rect(s, (10, 20, 30), (x0 + w // 2 - 150, y0 + 40, 300, h - 80), border_radius=12)
            for i in range(8):
                pygame.draw.line(s, (40, 160, 200), (x0 + w // 2 - 130, y0 + 70 + i * 22), (x0 + w // 2 + 60 + (i * 37) % 70, y0 + 70 + i * 22), 2)
        elif shape == 'static':
            for i in range(900):
                xx = x0 + (i * 7919 + int(self.t * 997)) % w
                yy = y0 + (i * 104729 + int(self.t * 389)) % h
                g = 60 + (i * 31) % 150
                s.set_at((xx, yy), (g, g, g))
        elif shape == 'net':
            for i in range(12):
                px = x0 + (i * 89 + int(self.t * 40)) % w
                pygame.draw.line(s, (40, 140, 220), (px, y0), (px - 120, y0 + h), 1)
            for i in range(6):
                pygame.draw.rect(s, (90, 200, 255), (x0 + 60 + i * 120, y0 + 60 + (i * 41) % (h - 120), 18, 26), 1)

    def mark_layers(self, h, size):
        """Dexter PX-25: every mark a crew member carries, drawn over the portrait (art\\marks\\mark_<crew>_<n>_<slug>.png)."""
        out = []
        crew = 'own' if h.get('Own') else h['Name'].split()[0].lower()      # a Marcus of your own has not that Marcus's face
        for m in h.get('Mutations', []):
            if not isinstance(m, dict) or not m.get('MarkN'):
                continue
            key = ('mark', crew, m['MarkN'], size)
            if key not in self.pics:
                path = os.path.join(HERE, '..', 'art', 'marks', 'mark_%s_%d_%s.png' % (crew, m['MarkN'], m.get('MarkId', '')))
                self.pics[key] = pygame.transform.smoothscale(pygame.image.load(path).convert_alpha(), (size, size)) if os.path.exists(path) else None
            if self.pics[key] is not None:
                out.append(self.pics[key])
        return out

    def portrait(self, h, size):
        pic = self.portrait_base(h, size)
        marks = self.mark_layers(h, size) if h.get('Mutations') else []
        if not marks:
            return pic
        pic = pic.copy()
        for m in marks:
            pic.blit(m, (0, 0))
        return pic

    def portrait_base(self, h, size):
        if h.get('Own'):                                         # GEM-715: somebody the player made
            return ownview.face(h['Own'], size)
        key = (h['Name'], size)
        if key not in self.pics:
            path = os.path.join(HERE, '..', 'art', h['Name'].replace(' ', '_') + '.png')
            if os.path.exists(path):
                self.pics[key] = pygame.transform.smoothscale(pygame.image.load(path), (size, size))
            else:                                    # a silhouette in the crew member's colour, ours, until Dexter's portrait
                p = pygame.Surface((size, size))
                c = tuple(h.get('Colour', (200, 200, 200)))
                p.fill((18, 14, 28))
                pygame.draw.circle(p, c, (size // 2, size // 3 + 2), size // 5)
                pygame.draw.ellipse(p, c, (size // 5, size // 2 + 4, size * 3 // 5, size // 2))
                pygame.draw.rect(p, NEON, (0, 0, size, size), 1)
                self.pics[key] = p
        return self.pics[key]

    # -------------------------------------------------------------- the screen
    def draw(self):   # POP-03: the frame, then the motion over it
        self.fx.begin()
        self.draw_screen()
        self.fx.finish(self.screen)
        door.toast(self.screen, self, W - SIDE, 50)
        if self.ask:
            self.ask.draw(self.screen, over=True)

    def draw_screen(self):
        st, s = self.st, self.screen
        s.fill(BG)
        self.buttons = []
        if st['Screen'] == 'cut' and not self.reading and not self.roll:
            return self.draw_cut()
        main_w = W - SIDE
        self.draw_top(main_w)
        if st['Screen'] in ('crew', 'own') and not self.reading:
            return self.own.draw()
        if st['Screen'] == 'grow' and not self.reading:           # 0.10.0
            self.draw_side(main_w)
            h = game.growing(st)
            for r, k in growpage.draw(s, pygame.Rect(16, 58, main_w - 32, H - 66), h, game.grow_sel(st), pygame.mouse.get_pos(), [x['Name'] for x in st['Crew'] if x is not h and x.get('owed')]):
                self.buttons.append((r, 'grow:' + k))
            return
        self.draw_side(main_w)
        body = pygame.Rect(16, 64, main_w - 32, self.body_height(main_w - 32))
        pygame.draw.rect(s, PANEL, body, border_radius=8)
        bg_look = (({0: 'underveil', 1: 'tower', 2: 'net'}.get(st['Part']) or game.part(st).get('Look'))
                   if st['Screen'] in ('part', 'assign', 'roll', 'outcome') and st['Crew'] and st['Part'] < len(game.data('parts')['Parts']) else None)   # Dexter PX-07: Part 2 the tower, Part 3 the Riftnet corridor; PX-43: P-2 Parts carry their Look
        if st['Screen'] in ('welcome', 'style', 'dice', 'crew'):
            bg_look = 'spire'                                # Dexter PX-31: CS-0 "HOLD. The welcome (style, dice, creation) begins over this frame." 
        pic = self.look_pic(bg_look, (body.w, body.h)) if bg_look else None
        if pic is not None:
            dim = pic.copy()
            dim.set_alpha(self.far_back(bg_look, pic))
            s.blit(dim, body.topleft)
        pygame.draw.rect(s, RULE, body, 1, border_radius=8)
        y = body.y + 14
        x, wd = body.x + 16, body.w - 32
        sc = st['Screen']
        if self.reading:                                         # GEM-531: what "Go on" said, before the next screen
            s.blit(self.big.render('BEFORE YOU GO ON', True, INK), (x, y))
            self.draw_words(self.reading, len(self.reading), x, y + 44, wd, body.bottom - 14)
        elif self.between():
            s.blit(self.big.render(game.part(st)['Title'].upper(), True, INK), (x, y))
            self.draw_words(self.log, self.fresh, x, y + 44, wd, body.bottom - 14)
        elif sc == 'welcome':
            s.blit(self.huge.render('CHILDREN OF THE RIFT', True, INK), (x, y))
            y += 64
            y = self.text(game.data('cutscenes').get('Welcome', {}).get('Text', []) + ['', 'Click a choice or press its number.'], self.font, INK, x, y, wd, 8)
            if self.keep:
                y = self.text(['It saves itself after every move. F5 keeps a moment of your own, F9 goes back to it, and Esc leaves.'], self.small, DIM, x, y + 4, wd, 3)
            door.draw_foot(s, door.CREDIT, x, y + 4, body.bottom - 8, wd)      # GEM-723: the credit the licence asks for, on the first page
        elif sc == 'style':
            y = self.text([game.data('cutscenes').get('Welcome', {}).get('Difficulty', {}).get('Ask', 'How do you want tonight to feel?').upper()], self.font, INK, x, y, wd, 8)
        elif sc == 'dice':
            dw = game.data('cutscenes').get('Welcome', {}).get('Dice', {})
            y = self.text([dw.get('Ask', 'Who rolls the dice?').upper(), '', dw.get('After', '')], self.font, INK, x, y, wd, 8)
        elif BROWSER_MODE and sc in ('end', 'tocity'):          # GEM-530: the page stopped for good here
            y = self.text(['THE END OF THE PRELUDE', '', 'Greta is still in the Iron Spire, and the Spire is still listening.', '',
                           'Elysium Drift, the city and Act 1, is in the PC game. It is free on The Dragon Lair, under PC downloads.', ''], self.font, INK, x, y, wd, 6)
            y = self.text(['What you carry forward:'] + self.carried(), self.small, INK, x, y, wd, 3)
        elif sc == 'end' and st.get('Look') == 'deeds':           # 0.9.6: what each of them did
            n = (st.get('Deeds') or {}).get('From', 0)
            y = self.text(['WHAT EACH OF YOU DID', ''], self.big, INK, x, y, wd, 4)
            if n:
                y = self.text(['(Counted from Part %d on.)' % (n + 1), ''], self.small, DIM, x, y, wd, 3)
            for ln in tally.lines(st):
                y = self.text([ln, ''], self.font, INK, x, y, wd, 5)
        elif sc == 'gift':                                       # 0.9.6
            head, ask = gifts.asks(game.changed(st))
            y = self.text([head, ''], self.big, INK, x, y, wd, 4)
            y = self.text([ask, ''], self.font, INK, x, y, wd, 4)
            y = self.text(gifts.lines(game.changed(st)), self.small, GREEN, x, y, wd, 4)
        elif sc == 'path':                                       # 0.10.0
            h = game.pathless(st)
            y = self.text(['WHICH WAY DID YOU GO?', ''], self.big, INK, x, y, wd, 4)
            y = self.text(['Every %s goes one of two ways. Which way did %s go? It is for good.' % (moves.cls(h), h['Name'])], self.font, INK, x, y, wd, 6)
        elif sc == 'learn':
            h = game.learner(st)
            y = self.text(['ONE MORE PROGRAM', ''], self.big, INK, x, y, wd, 4)
            y = self.text(['%s is level %d, and there is room on the deck for one more. Which is it?' % (h['Name'], h['Level']), '', '%s has: %s.' % (h['Name'].split()[0], ', '.join(h['Own']['Programs']))], self.font, INK, x, y, wd, 6)
        elif sc == 'end':
            from phoenix import BUILD                         # Dexter SHIP2-PX 12-09: the end screen still said P-1's "That is the next build" after P-4
            last = BUILD == 'P-4'
            y = self.text((['THE END, FOR NOW', '', 'Greta is still in the Iron Spire, and the Spire is still listening. The rest is the campaign.', '']   # PX-92, Shakespeare 14:22
                           if last else ['END OF PROTOTYPE %s' % BUILD, '', 'The story goes on in the next build.', ''])
                          + ['What you carry forward:'] + self.carried(), self.font, INK, x, y, wd, 6)
            door.draw_foot(s, door.CREDIT, x, y + 4, body.bottom - 8, wd)
        else:
            p = game.part(st)
            s.blit(self.big.render(p['Title'].upper(), True, INK), (x, y))
            s.blit(self.small.render(p['Time'], True, DIM), (x + self.big.size(p['Title'].upper())[0] + 14, y + 10))
            y += 44
            if self.resting():                                   # GEM-531: the Intermission shows its rolls
                y = self.text(['GOAL: ' + p['Goal']], self.small, AMBER, x, y, wd, 4) + 8
                self.draw_words(self.log, self.fresh, x, y, wd, body.bottom - 14)
            elif sc == 'part':
                y = self.text(game.part_text(st), self.small, INK, x, y, wd, 3) + 8
                y = self.text(['GOAL: ' + p['Goal'], 'How do you go at it?' if len(p.get('Approaches') or [0, 0]) > 1 else 'There is one way at it.'], self.font, AMBER, x, y, wd, 4)
            elif sc in ('assign', 'roll'):
                who = next((h['Name'] for h in st['Crew'] if h['Name'] not in st['Assign']), None) if sc == 'assign' else st.get('RollFor')
                head = ['THE CHECK ROUND%s%s. Each of you names a check.' % ('' if st['Style'] == 'master' else ', DC %d' % game.dc_of(st, p),
                                                                              ' (+2 story on every roll)' if st['Style'] == 'story' else '')]
                die_w = 190 if st.get('LastRoll') and self.die_t < 6 else 0     # PX-93: the header wraps short of the die box
                y = self.text(head, self.font, INK, x, y, wd - die_w, 6)
                if sc == 'assign' and st.get('Part') == 0:                      # 0.10.6 (P1_GEM-735): Part 1 Check Round 1-line cue
                    y = self.text(['Check Round: pick one task for each runner (spread them out, or pick Help to give a teammate two dice). A bad round costs time or Strain, never your game.'],
                                  self.small, AMBER, x, y + 4, wd - die_w, 4)
                if sc == 'assign' and who and not self.roll:
                    tag = self.ROLE_TAGS.get(who)
                    ask_who = '%s (%s), what do you do?' % (who, tag) if tag else '%s, what do you do?' % who
                    y = self.text([ask_who], self.font, INK, x, y + 8, wd - die_w, 6)
                self.draw_words(self.log, self.fresh, x, y + 10, wd - 190, body.bottom - 14)
            elif sc == 'outcome':
                self.draw_words(self.log, self.fresh, x, y, wd - (190 if st.get('LastRoll') else 0), body.bottom - 14)
            if sc in ('assign', 'roll', 'outcome') and st.get('LastRoll') and self.die_t < 6:
                self.draw_die(pygame.Rect(body.right - 186, body.y + 60, 170, 200))
            elif sc == 'fight':
                self.draw_fight(x, y, wd, body)
        self.draw_choices(16, body.bottom + 12, main_w - 32)
        self.draw_notes(main_w)

    def draw_notes(self, main_w):
        """0.9.4: point at one of the crew, or at the three rows on top, and a plate says what stands there. Nothing said what Strain is, or what a row was for."""
        st, s = self.st, self.screen
        if not st['Crew'] or not pygame.mouse.get_focused():
            return
        m = pygame.mouse.get_pos()
        rows, y = [], 0
        if m[0] >= main_w:
            i = (m[1] - 12) // 172
            if not (0 <= i < len(st['Crew']) and m[1] - 12 - i * 172 < 104):
                return
            h, y = st['Crew'][i], 12 + i * 172
            a = h['Attack']
            n = min(20, h['Strain'] + 1)
            rows = [('%s. %s' % (h['Name'], h['Line'].split('. ')[0].rstrip('.') + '.'), AMBER),
                    ('%s %s, %s.' % (a['Name'][:1].upper() + a['Name'][1:], dice.signed(a['Bonus']), dice.spec_words(a['Dmg'])), INK)] + [(w, INK) for w in moves.words(h) + paths.lines(h) + grow.lines(h) + ([dice.plain(x) for x in flaws.lines(h)] if self.st['Style'] == 'master' else flaws.lines(h))] + [(w, GREEN) for w in gifts.lines(h)] + [
                    (', '.join('%s %s' % (k, dice.signed(b)) for k, b in sorted(h['Skills'].items(), key=lambda z: -z[1])) + '.', INK),
                    ('Breach Points: what the breach will lend. %d of %d left. A long rest brings them back.' % (h['BpLeft'], h['Bp']), GREEN),
                    ('Strain: what it leaves behind, %d now. Each time it rises a d20 is rolled: on %s the breach changes them.' % (h['Strain'], 'a 1' if n == 1 else '%d or less' % n), GREEN)]
        elif m[1] < 50 and m[0] >= 296:
            y = 54
            rows = [('Three powers, and what each of them is building.', AMBER)]
            rows += [('%s, %d of %d.' % (c['Name'], st['Clocks'][k], c['Size']), INK) for k, c in game.data('parts')['Clocks'].items()]
            rows += [('What you do fills a row or empties it. A row that is full when the Prelude ends has happened, and the city knows it.', INK)]
        if not rows:
            return
        wd = 430
        lines = [(ln, col) for t, col in rows for ln in self.wrap(t, self.small, wd - 28)]
        lh = self.small.get_height() + 4
        r = pygame.Rect(main_w - wd - 8 if m[0] >= main_w else 296, y, wd, len(lines) * lh + 20)
        r.bottom = min(r.bottom, H - 8)
        pygame.draw.rect(s, (18, 15, 28), r, border_radius=8)
        pygame.draw.rect(s, AMBER, r, 1, border_radius=8)
        for i, (ln, col) in enumerate(lines):
            s.blit(self.small.render(ln, True, col), (r.x + 14, r.y + 11 + i * lh))

    # -------------------------------------------------------------- GEM-531: the newest words, always, and all of them within reach
    def ink(self, raw, plain=INK):
        if raw.startswith('[ROLL]') and ('mutation die' in raw or 'Strain' in raw.split(':')[0]):
            return GREEN
        if raw.startswith('[ROLL]'):
            return CYAN
        return AMBER if raw.startswith(('CLOCK', 'THE ROUND', 'FIGHT', 'LEVEL')) else plain

    def words(self, lines, new, width):
        """[(line, colour, new?)], wrapped. The lines from before the last thing done are in a softer white."""
        out, first = [], len(lines) - new
        for i, raw in enumerate(lines):
            if not raw and (not out or not out[-1][0]):
                continue
            key = (raw, width)
            if key not in self.wrapped:                          # measured once, not on every frame
                if len(self.wrapped) > 3000:
                    self.wrapped = {}
                self.wrapped[key] = self.wrap(raw, self.small, width) if raw else ['']
            for ln in self.wrapped[key]:
                out.append((ln, self.ink(raw, INK if i >= first else OLDER), i >= first))
        return out

    def draw_words(self, lines, new, x, y, width, bottom, marks=True):
        """The newest lines that fit. Page Up, the wheel or a press on the mark reads back. Returns how many new ones are above."""
        lh = self.small.get_height() + 3
        rows = self.words(lines[-400:], new, width)
        fit = max(1, (bottom - y) // lh)
        self.page = max(1, fit - 2)
        self.back_up = min(self.back_up, max(0, len(rows) - fit))
        end = len(rows) - self.back_up
        at = max(0, end - fit)
        if lines is self.log and not self.back_up and self.part_at:      # 0.9.6: from where this Part began; Page Up still reads further back
            at = max(at, min(end, len(self.words(lines[:self.part_at], 0, width))))
        show = rows[at:end]
        hidden = sum(1 for r in rows[:at] if r[2] and r[0])
        self.seen, self.new_rows = (at, end, len(rows)), sum(1 for r in rows if r[2])      # for the test that walks every line
        for i, (ln, col, _) in enumerate(show):
            mark = None
            if marks and i == 0 and (hidden or self.back_up) and at > 0:
                mark, cmd = 'more lines above: Page Up, or the wheel', 'log:up'
            elif marks and i == len(show) - 1 and self.back_up:
                mark, cmd = 'more lines below: Page Down, or the wheel', 'log:down'
            if mark:
                self.screen.blit(self.small.render('... ' + mark, True, AMBER), (x, y))
                self.buttons.append((pygame.Rect(x, y - 2, width, lh), cmd))
            else:
                self.screen.blit(self.small.render(ln, True, col), (x, y))
            y += lh
        return hidden

    def body_height(self, wd):
        """The words have 380 pixels and the choices the rest; whichever needs more takes what the other leaves."""
        st, sc = self.st, self.st['Screen']
        tall = CHOICE_BOTTOM - 64 - 12
        choices = sum(10 + 20 * len(self.wrap('%s  %s' % ('0', label), self.small, wd - 24)) + 6 for label, _ in self.options()) - 6
        if self.asked():
            choices = self.roll_height(wd)
        if sc == 'welcome':
            return 460                                               # GEM-723: room for the credit under the welcome
        if self.reading or sc == 'outcome' or (sc == 'part' and self.resting()) or self.between():
            lines, new = (self.reading, len(self.reading)) if self.reading else (self.log, self.fresh)
            rows = [r for r in self.words(lines[-400:], new, wd - 32 - (190 if st.get('LastRoll') and not self.reading and sc == 'outcome' else 0)) if r[2]]
            need = 14 + 44 + (70 if sc == 'part' and not self.reading else 0) + (len(rows) + 1) * (self.small.get_height() + 3) + 14
            steps = min(-(-(need - 380) // 40), (tall - choices - 380) // 40)      # in steps, so that a picture is not made again for every height
            return 380 + 40 * max(0, steps)
        if sc in ('assign', 'roll') and choices > tall - 380 and self.asked():
            return tall - choices
        if sc in ('assign', 'roll') and not BROWSER_MODE and choices > tall - 380:
            return max(280, 380 - 20 * -(-(380 - (tall - choices)) // 20))
        if sc == 'fight' and not BROWSER_MODE and len(self.options()) > 8:      # two columns of the usual letters; the board gives up a little
            hs = [6 + 17 * len(self.wrap('0  %s' % label, self.small, (wd - 8) // 2 - 24)) + 3 for label, _ in self.options()]
            per = -(-len(hs) // 2)
            two = max(sum(hs[:per]), sum(hs[per:])) - 3
            return max(300, 380 - 20 * max(0, -(-(two - (tall - 380)) // 20)))
        if sc == 'fight' and not BROWSER_MODE and st['Fight']['Id'] in self.BOARDS:      # few choices: the room goes to what just happened, not to the board
            rows = [r for r in self.words(self.log, self.fresh, wd - 32 - 150) if r[2]]
            return 380 + 20 * max(0, min(len(rows) - 4, (tall - choices - 380) // 20))
        return 380

    def carried(self):
        st = self.st
        names = {'sq-syndicate': "The Syndicate's job still stands: breach amplifiers through the Outer Districts, 400 credits.",
                 'sq-resistance': "The Resistance job in the transit tunnels: their codes opened the gate at Deep 42.",
                 'cache': 'A hidden tech cache behind a false wall.', 'scarred-guard': 'A scarred Syndicate guard who remembers a face.',
                 'shard': "GridCorp's shard on Project Abyss.", 'gridcorp-card': 'A GridCorp access card.', 'sensor-logged': 'A logged sensor: they know your way in.',
                 'alarm': 'The tower woke behind you.'}
        out = ['  ' + names[f] for f in st['Flags'] if f in names]
        out += ['  %s: %d of %d.' % (c['Name'], st['Clocks'][k], c['Size']) for k, c in game.data('parts')['Clocks'].items()]
        return out

    def far_back(self, look, pic):
        """0.9.4: how strong a picture stands behind the words. One made in daylight stands further back, so that they can be read. Measured once."""
        if look not in self.lights:
            r, g, b = pygame.transform.average_color(pic)[:3]
            self.lights[look] = max(56, min(104, int(34 * 255 / max(1, .3 * r + .59 * g + .11 * b))))
        return self.lights[look]

    def draw_top(self, main_w):
        st, s = self.st, self.screen
        s.blit(self.font.render('CHILDREN OF THE RIFT', True, INK), (16, 14))
        said = [dict((k, n) for k, n, _ in game.styles()).get(st['Style']), 'your dice' if st['OwnDice'] else 'game dice']
        if not st['Crew'] and st['Screen'] not in ('crew', 'own'):   # 0.9.4: what nobody has chosen yet is not up there as if they had
            said = said[:1] if st['Screen'] == 'dice' else []
        s.blit(self.small.render('  '.join(['v' + VERSION] + said), True, DIM), (16, 38))
        if not st['Crew']:                                           # and three rows of empty boxes say nothing before there is a crew
            return
        x = 300
        for k, c in game.data('parts')['Clocks'].items():
            s.blit(self.small.render(c['Name'].split(': ')[1], True, DIM), (x, 14))
            for i in range(c['Size']):
                r = pygame.Rect(x + i * 14, 34, 11, 11)
                pygame.draw.rect(s, AMBER if i < st['Clocks'][k] else (60, 58, 78), r, 0 if i < st['Clocks'][k] else 1)
            x += max(self.small.size(c['Name'].split(': ')[1])[0], c['Size'] * 14) + 24

    def draw_side(self, main_w):
        st, s = self.st, self.screen
        x0 = main_w
        pygame.draw.rect(s, (16, 12, 26), (x0, 0, SIDE, H))
        pygame.draw.line(s, RULE, (x0, 0), (x0, H), 2)
        fight = st.get('Fight')
        dive, bar = bars(st)   # PX-93: a dive Part's check round shows Integrity too, full for whoever is not hurt yet
        for i, h in enumerate(st['Crew']):
            y = 16 + i * 172
            s.blit(self.portrait(h, 72), (x0 + 12, y))
            self.fx.mark(h['Name'], (x0 + 8, y - 4, SIDE - 16, 104))   # POP-03
            s.blit(self.font.render(h['Name'], True, INK), (x0 + 92, y))
            hp, top = (bar[h['Name']], game.integrity_max(h)) if dive else (h['Hp'], h['MaxHp'])
            label = 'Integrity' if dive else 'HP'
            s.blit(self.small.render('%s %d/%d%sAC %d' % (label, hp, top, ' ' if dive else '  ', h['Ac']), True, INK), (x0 + 92, y + 24))      # 0.9.6: it ran over the edge in the net
            bw = SIDE - 104
            pygame.draw.rect(s, (60, 20, 30), (x0 + 92, y + 44, bw, 8))
            pygame.draw.rect(s, CYAN if dive else AMBER, (x0 + 92, y + 44, int(bw * max(0, hp) / max(1, top)), 8))
            s.blit(self.small.render('Breach %d/%d  Strain %d' % (h['BpLeft'], h['Bp'], h['Strain']), True, GREEN), (x0 + 92, y + 58))
            s.blit(self.small.render('next rise: %d in 20' % (h['Strain'] + 1), True, GREEN), (x0 + 92, y + 76))
            tag = self.ROLE_TAGS.get(h['Name'])
            if tag:                                                     # 0.10.6 (P1_GEM-735): two-word role tag during Prelude
                s.blit(self.small.render(tag, True, CYAN), (x0 + 92, y + 96))
            if fight and not fight['Over'] and game.current(st)['Name'] == h['Name']:
                pygame.draw.rect(s, INK, (x0 + 8, y - 4, SIDE - 16, 104), 2, border_radius=6)
            if h.get('Down'):
                s.blit(self.small.render('DOWN', True, AMBER), (x0 + 16, y + 76))
            elif fight and not fight['Over'] and (h.get('Unseen') or h.get('Away')):      # 0.9.5: Ghost Step
                s.blit(self.small.render('UNSEEN' if h.get('Unseen') else 'AWAY', True, CYAN), (x0 + 16, y + 76))
        if not st['Crew']:
            self.text(['Your crew will stand here.'], self.small, DIM, x0 + 16, 20, SIDE - 32)

    TOKENS = {'echo': 'echo', 'tower guard': 'security', 'guard': 'security', 'security': 'security', 'enforcer': 'enforcer', 'node': 'node',
              # Dexter PX-43: P-2's foes (PX-42 tokens)
              'cell': 'cellfighter', 'operative': 'operative', 'riftstalker': 'riftstalker', 'turret': 'turret', 'construct': 'construct',
              'syndicate guard': 'reinforcement', 'guardian': 'guardian',
              'breach construct': 'shard', 'riftveil construct': 'construct',   # Dexter 12-09: wave 2's are green (Breach), the gate's violet (Gandor 19:22)
              # Dexter PX-63: P-3's foes. Full names first: the word fallback would make an Abyss operative P-2's Syndicate operative
              'abyss operative': 'abyssop', 'abyss technician': 'abysstech', 'technician': 'abysstech', 'abyss': 'abyssop',
              'gridcorp security': 'gcsecurity', 'gridcorp': 'gcsecurity',
              # Dexter PX-73: P-4's foes (full names first: 'Spire echo' must not fall back to P-1's echo)
              'spire echo': 'spireecho', 'spire': 'spireecho', 'abyss lead': 'abysslead', 'lead': 'abysslead'}

    def token(self, name):
        """A foe's 48 px token from art (Dexter's, art\for-game), or None: then the plain box as before."""
        k = name.lower().strip()
        if len(k) > 2 and k[-2] == ' ' and k[-1] in 'abcdefg':          # Dexter 12-09: 'Syndicate guard A' is a syndicate guard, not a tower guard
            k = k[:-2]
        k = self.TOKENS.get(k) or next((self.TOKENS[w] for w in k.split() if w in self.TOKENS), None)     # 'Echo A' -> echo
        if not k:
            return None
        key = ('token', k)
        if key not in self.pics:
            path = os.path.join(HERE, '..', 'art', 'token_%s_48.png' % k)
            self.pics[key] = pygame.image.load(path).convert_alpha() if os.path.exists(path) else None
        return self.pics[key]

    # Dexter PX-12 (Gandor 17:26, ruling 4): Part 3's node fight on THE BOARD (art\\board_node.png, 15 x 7 squares of 48),
    # the fight log cut to its last four lines under it, the whole log on L. Squares are a picture of where everyone stands, by role:
    # the crew on the left, the Echoes between them and the node, a crew member working the node beside it. Nobody moves square to
    # square yet (that is Doc's call). A down figure is dimmed; Strain is a green arc on the ring (the Breach only).
    BOARD_NODE_SIDE = [(11, 2), (12, 4), (11, 4), (12, 2)]
    CREW_KEY = {'Marcus Antonius': (255, 176, 90), 'Flavia Orsini': (235, 240, 255), 'Jonah Cross': (255, 96, 160), 'Nyx': (90, 220, 255)}
    ROLE_TAGS = {'Marcus Antonius': 'Locks/Quiet', 'Flavia Orsini': 'Blade/Breach', 'Jonah Cross': 'Heavy/Talk', 'Nyx': 'Tech/Dive'}

    def crew_token(self, h, size):
        key = ('crewtok', h['Name'], size)
        if key not in self.pics:
            col = self.CREW_KEY.get(h['Name'], tuple(h.get('Colour', (200, 200, 200))))
            face = pygame.transform.smoothscale(self.portrait(h, 112), (size, size)).convert_alpha()
            face.fill((70, 70, 70), special_flags=pygame.BLEND_RGB_ADD)          # small and dark reads as empty: lift it
            p = pygame.Surface((size, size), pygame.SRCALPHA)
            pygame.draw.circle(p, col + (255,), (size // 2, size // 2), size // 2 - 1)
            mask = pygame.Surface((size, size), pygame.SRCALPHA)
            pygame.draw.circle(mask, (255, 255, 255, 255), (size // 2, size // 2), size // 2 - 4)
            face.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            p.blit(face, (0, 0))
            initial = self.small.render(h['Name'][0], True, (10, 10, 16))
            pygame.draw.circle(p, col + (255,), (size - 7, 7), 7)
            p.blit(initial, (size - 7 - initial.get_width() // 2, 7 - initial.get_height() // 2))
            self.pics[key] = p
        return self.pics[key]

    # Dexter PX-24: each fight names its board and where everyone stands on it (squares by role; nobody moves square to square yet)
    BOARDS = {'echoes': ('board_node.png', [(3, 2), (2, 3), (3, 4), (4, 3)], [(8, 2), (8, 4), (9, 3), (7, 3)]),
              'corridor': ('board_corridor.png', [(2, 2), (1, 3), (2, 4), (3, 3)], [(11, 2), (11, 4), (12, 3), (10, 3)]),
              # Dexter PX-43: P-2's boards (PX-42, art\\p2\\README-P2-ART.md); squares on floor in each walk mask
              'p4-brawl': ('board_plaza.png', [(2, 2), (1, 3), (2, 4), (3, 3)], [(11, 2), (11, 4), (12, 3), (10, 3), (12, 5)]),
              'p5-container': ('board_pier.png', [(2, 3), (1, 3), (3, 2), (3, 4)], [(12, 2), (12, 4), (13, 3), (9, 4)]),
              'p6-stalkers': ('board_tunnel.png', [(2, 1), (2, 3), (2, 5), (3, 3)], [(10, 1), (12, 2), (12, 4), (10, 5)]),
              'p7-gate': ('board_gate.png', [(5, 5), (7, 5), (9, 5), (7, 2)], [(6, 3), (7, 3), (8, 3), (6, 4), (8, 4)]),
              'p8-chamber': ('board_chamber.png', [(1, 3), (2, 2), (2, 4), (3, 3)], [(5, 1), (9, 1), (5, 5), (9, 5), (6, 2), (8, 2), (6, 4)]),
              # Dexter PX-63: P-3's boards (art\\p3\\README-P3-ART.md): the technician beside the stabilizer (7,3)
              'p10-security': ('board_shafthead.png', [(1, 3), (2, 2), (2, 4), (3, 3)], [(11, 2), (12, 4), (10, 5)]),
              'p12-abyss': ('board_gallery.png', [(1, 3), (2, 2), (2, 4), (3, 3)], [(9, 2), (9, 4), (8, 3)]),
              # Dexter PX-73: P-4's boards (art\\p4\\README-P4-ART.md), by the table's fight ids
              'p16-listening': ('board_listening.png', [(3, 2), (2, 3), (3, 4), (4, 3)], [(8, 2), (8, 4), (9, 3)]),
              'p17-channel': ('board_relay.png', [(1, 3), (2, 2), (2, 4), (3, 3)], [(9, 2), (9, 4), (8, 3)])}

    def board_pic(self, scale, name='board_node.png'):
        key = ('board', name, scale)
        if key not in self.pics:
            path = os.path.join(HERE, '..', 'art', name)
            self.pics[key] = pygame.transform.smoothscale(pygame.image.load(path), (int(720 * scale), int(336 * scale))) if os.path.exists(path) else None
        return self.pics[key]

    def draw_board(self, x, y, wd, room):
        st, s, f = self.st, self.screen, self.st['Fight']
        name, crew_at, foes_at = self.BOARDS.get(f['Id'], self.BOARDS['echoes'])
        scale = min(wd / 720.0, room / 336.0, 1.0)
        pic = self.board_pic(round(scale, 3), name)
        if pic is None:
            return None
        s.blit(pic, (x, y))
        sq = 48 * pic.get_width() / 720.0
        tsz = int(sq * 0.92)
        at = lambda c, r: (int(x + c * sq + (sq - tsz) / 2), int(y + r * sq + (sq - tsz) / 2))
        for i, foe in enumerate(f['Foes']):
            c, r = foes_at[i % len(foes_at)]
            tok = self.token(foe['Name'])
            if tok is None:
                continue
            t = pygame.transform.smoothscale(tok, (tsz, tsz))
            if foe['Hp'] <= 0:
                t.set_alpha(55)
            s.blit(t, at(c, r))
            self.fx.mark(foe['Name'], (at(c, r)[0], at(c, r)[1], tsz, tsz))   # POP-03
            s.blit(self.small.render(foe['Name'].split()[-1] + (' yours' if foe.get('Turned') else ''), True, GREEN if foe.get('Turned') else INK if foe['Hp'] > 0 else DIM), (at(c, r)[0] + tsz - 8, at(c, r)[1] - 4))
        now = game.current(st)['Name'] if not f.get('Over') else None
        ci = ni = 0
        for h in st['Crew']:
            if h.get('AtNode'):
                c, r = self.BOARD_NODE_SIDE[ni % len(self.BOARD_NODE_SIDE)]
                ni += 1
            else:
                c, r = crew_at[ci % len(crew_at)]
                ci += 1
            t = self.crew_token(h, tsz).copy()
            if h.get('Down'):
                t.set_alpha(90)
            px, py = at(c, r)
            s.blit(t, (px, py))
            if h.get('AtNode'):
                self.fx.mark('node', (px, py, tsz, tsz))   # POP-03
            if h.get('Strain'):
                ang = math.radians(min(8, h['Strain']) * 45)
                pygame.draw.arc(s, GREEN, (px - 1, py - 1, tsz + 2, tsz + 2), math.pi / 2 - ang, math.pi / 2, 3)
            if h['Name'] == now:
                pygame.draw.rect(s, INK, (int(x + c * sq) + 1, int(y + r * sq) + 1, int(sq) - 2, int(sq) - 2), 2)
        return y + pic.get_height()

    def draw_fight(self, x, y, wd, body):
        st, s = self.st, self.screen
        f = st['Fight']
        fd = game.data('parts')['Fights'][f['Id']]
        also = '   the node: %d of %d pulled' % (f['Pulls'], fd['Node']['Need']) if fd.get('Node') else ''
        if fd.get('Integrity'):                                  # 0.8.5: the number the fight is about, always in sight
            also = '   %s: %d of 100' % (fd['Integrity'].get('Name', 'THE STABILIZER').lower(), f.get('Integrity', 100))
        if game.field_up(st):                                   # 0.9.5
            also += '   the field is up'
        s.blit(self.font.render('%s, round %d%s' % (fd['Title'], f['Round'], also),
                                True, CYAN), (x, y))
        y += 30
        if getattr(self, 'show_log', False):
            s.blit(self.small.render('L: back to the fight', True, DIM), (x + wd - 150, y - 26))
            self.draw_words(self.log, self.fresh, x, y, wd, body.bottom - 8)
            return
        if f['Id'] in self.BOARDS and os.path.exists(os.path.join(HERE, '..', 'art', self.BOARDS[f['Id']][0])):
            y -= 8
            lines = 4 * (self.small.get_linesize() + 1) + 2 + max(0, body.height - 380)
            by = self.draw_board(x, y, wd, body.bottom - 12 - lines - y)
            more = self.draw_words(self.log, self.fresh, x, by + 4, wd - 150, body.bottom - 2, marks=False)
            hint = 'L: the whole log' if not more else 'L: %d more line%s' % (more, '' if more == 1 else 's')
            s.blit(self.small.render(hint, True, AMBER if more else DIM), (x + wd - 134, by + 8))
            return
        for i, foe in enumerate(f['Foes']):
            fx = x + i * 150
            alive = foe['Hp'] > 0
            tok = self.token(foe['Name'])                    # Dexter PX-11: the foe's token on the box's left (art\token_*_48.png)
            pygame.draw.rect(s, (40, 120, 200) if alive else (40, 40, 50), (fx, y, 145, 60), 0 if alive else 1, border_radius=6)
            tx = fx + 8
            if tok is not None:
                if alive:
                    s.blit(tok, (fx + 6, y + 6))
                else:
                    ghost = tok.copy()
                    ghost.set_alpha(60)
                    s.blit(ghost, (fx + 6, y + 6))
                tx = fx + 57
            s.blit(self.small.render(foe['Name'], True, BG if alive else DIM), (tx, y + 8))
            self.fx.mark(foe['Name'], (fx, y, 145, 60))   # POP-03
            s.blit(self.small.render('%d/%d  AC %d' % (foe['Hp'], foe['MaxHp'], foe['Ac']) if alive else 'gone', True, BG if alive else DIM), (tx, y + 32))
        if fd.get('Node'):
            nx = x + len(f['Foes']) * 150 + 20
            pulse = 30 + int(8 * math.sin(self.t * 4))
            pygame.draw.circle(s, CYAN, (nx + 30, y + 30), pulse // 2 + 14, 2)
            node = self.token('node')
            self.fx.mark('node', (nx + 6, y + 6, 48, 48))   # POP-03
            if node is not None:
                s.blit(node, (nx + 6, y + 6))
            s.blit(self.small.render('the node', True, CYAN), (nx + 4, y + 64))
            at = [h['Name'].split()[0] for h in st['Crew'] if h.get('AtNode')]
            if at:
                s.blit(self.small.render(', '.join(at), True, CYAN), (nx + 4, y + 82))
        y += 100
        self.draw_words(self.log, self.fresh, x, y, wd, body.bottom - 14)

    def draw_die(self, r):
        s, lr = self.screen, self.st['LastRoll']
        r = self.fx.die_rect(r, self.die_t)   # POP-03: it shakes while it rolls
        spin = self.die_t < 0.7
        face = 1 + int(self.t * 37) % 20 if spin else lr['Face']
        pygame.draw.rect(s, (10, 8, 18), r, border_radius=10)
        close = (not lr['Ok']) and self.st['Style'] != 'master' and lr.get('Dc') is not None and 0 < lr['Dc'] - lr['Total'] <= 3   # master hides the DC, so no CLOSE there
        tone = CYAN if spin else (INK if lr['Ok'] else (AMBER if close else DIM))        # Dexter PX-23 (Gandor 15:41): pass white, close amber, miss dim
        pygame.draw.rect(s, tone, r, 2, border_radius=10)
        cx, cy = r.centerx, r.y + 70
        pts = [(cx + 46 * math.cos(math.pi / 3 * i + (self.t * 6 if spin else 0)), cy + 46 * math.sin(math.pi / 3 * i + (self.t * 6 if spin else 0))) for i in range(6)]
        pygame.draw.polygon(s, (40, 30, 70), pts)
        pygame.draw.polygon(s, CYAN, pts, 2)
        t = self.huge.render(str(face), True, (255, 255, 255))
        s.blit(t, (cx - t.get_width() // 2, cy - t.get_height() // 2))
        t = '%s, %s' % (lr['Name'].split()[0], lr['Skill'])
        s.blit(self.small.render(t if self.small.size(t)[0] <= r.w - 16 else lr['Skill'], True, DIM), (r.x + 10, r.y + 128))      # 0.9.5: "Brannoch, Thieves' tools" ran out of the box
        if not spin:
            dc = '' if self.st['Style'] == 'master' else ' vs %d' % lr['Dc']
            s.blit(self.font.render('= %d%s' % (lr['Total'], dc), True, INK), (r.x + 10, r.y + 148))
            s.blit(self.font.render('SUCCESS' if lr['Ok'] else ('CLOSE' if close else 'FAILED'), True, tone), (r.x + 10, r.y + 172))
        self.fx.die_flash(s, r, self.die_t, lr)   # POP-03: a natural 20 or 1 flashes

    # -------------------------------------------------------------- 0.8.5: a die of the player's own, asked for where the choices were
    def roll_words(self):
        a = self.asked()
        head = '%s, %s' % (a['Who'], a['What'])
        if a['Plus'] is not None and a['Sides'] == 20:
            head += ' ' + dice.signed(a['Plus'])
        head += ' vs %s' % a['Vs'] if a['Vs'] else ''
        what = 'Roll your d%d' % a['Sides'] if a['N'] == 1 else 'Roll %dd%d and add them up' % (a['N'], a['Sides'])
        if a['Of'] == 2:
            first = self.roll['typed'][-1] if a['Which'] == 2 else None
            what = 'Two d20s, and the %s is kept. %s' % (a['Keep'], 'Roll the first' if a['Which'] == 1 else 'You rolled %d. Roll the second' % first if first else 'Roll the second')
        elif a.get('Helped'):
            what = 'Roll two d20s and give the higher: advantage'
        elif a['Sides'] != 20 and a['Plus']:
            what += ' (the %s is added for you)' % dice.signed(a['Plus'])
        why = a['Why'][:1].upper() + a['Why'][1:]
        return head, what + '.' + (' ' + why + '.' if why else '')

    def roll_rows(self, wd):
        """The numbers the dice can show, in rows."""
        a = self.asked()
        ns = list(range(a['N'], a['N'] * a['Sides'] + 1))
        per = max(1, wd // 36)
        per = -(-len(ns) // -(-len(ns) // per))                  # rows of the same length
        return [ns[i:i + per] for i in range(0, len(ns), per)]

    def roll_height(self, wd):
        head, what = self.roll_words()
        return 26 * len(self.wrap(head, self.font, wd - 24)) + 18 * len(self.wrap(what, self.small, wd - 24)) + 6 + 38 * len(self.roll_rows(wd - 24)) + 36

    def draw_roll(self, x, y, wd):
        s = self.screen
        mouse = pygame.mouse.get_pos() if pygame.mouse.get_focused() else (-1, -1)
        head, what = self.roll_words()
        box = pygame.Rect(x, y, wd, self.roll_height(wd))
        pygame.draw.rect(s, PANEL, box, border_radius=8)
        pygame.draw.rect(s, AMBER, box, 1, border_radius=8)
        x, y = x + 12, y + 8
        for ln in self.wrap(head, self.font, wd - 24):
            s.blit(self.font.render(ln, True, INK), (x, y))
            y += 26
        for ln in self.wrap(what, self.small, wd - 24):
            s.blit(self.small.render(ln, True, AMBER), (x, y))
            y += 18
        y += 6
        rows = self.roll_rows(wd - 24)
        w = min(60, (wd - 24) // len(rows[0]))
        for row in rows:
            for i, n in enumerate(row):
                r = pygame.Rect(x + w * i, y, w - 4, 34)
                hot = r.collidepoint(mouse) or self.typed == str(n)
                pygame.draw.rect(s, (60, 24, 70) if hot else BG, r, border_radius=5)
                pygame.draw.rect(s, INK if hot else RULE, r, 1, border_radius=5)
                t = self.small.render(str(n), True, INK)
                s.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
                self.buttons.append((r, 'die:%d' % n))
            y += 38
        right = x + wd - 24
        for g, cmd in [('G: the game rolls this one', 'die:game')] + [('Esc: not yet', 'die:back')] * (not (self.roll and self.roll['typed'])):
            r = pygame.Rect(right - self.small.size(g)[0] - 16, y, self.small.size(g)[0] + 16, 22)
            right = r.x - 8
            hot = r.collidepoint(mouse)
            pygame.draw.rect(s, (60, 24, 70) if hot else BG, r, border_radius=5)
            pygame.draw.rect(s, INK if hot else RULE, r, 1, border_radius=5)
            s.blit(self.small.render(g, True, INK), (r.x + 8, r.y + 4))
            self.buttons.append((r, cmd))
        hint = 'Press the number, or type it and Enter: %s_' % self.typed
        s.blit(self.small.render(hint, True, DIM), (x, y + 4))

    def draw_choices(self, x, y, wd):
        if self.asked():
            return self.draw_roll(x, y, wd)
        st, s = self.st, self.screen
        mouse = pygame.mouse.get_pos() if pygame.mouse.get_focused() else (-1, -1)
        # GEM-530 for the browser, GEM-531 for the PC: a long list closes up, then goes to two columns, so that every choice is on
        # screen with no words cut. The smallest letters are the last resort.
        opts = self.options()
        tiny = getattr(self, 'tiny', None) or typeface.font(18)
        tinier = getattr(self, 'tinier', None) or typeface.font(17)
        self.tiny, self.tinier = tiny, tinier                    # made once, not on every frame
        layouts = [(10, 20, 6, 1, self.small), (6, 17, 3, 1, self.small), (6, 17, 3, 2, self.small), (5, 15, 3, 2, tiny), (4, 14, 2, 3, tiny), (3, 13, 1, 3, tinier)]
        for pad, lead, gap, cols, face in layouts:
            cw = (wd - 8 * (cols - 1)) // cols
            rows = [(self.wrap('%s  %s' % (KEYS[i] if i < len(KEYS) else '*', label), face, cw - 24), cmd) for i, (label, cmd) in enumerate(opts)]
            per = -(-len(rows) // cols)
            chunks = [rows[k:k + per] for k in range(0, len(rows), per)] if rows else []
            if all(y + sum(pad + len(ls) * lead + gap for ls, _c in ch) - gap <= CHOICE_BOTTOM for ch in chunks):
                break
        self.layout = (cols, face)
        for c, chunk in enumerate(chunks):
            cx, cy = x + c * (cw + 8), y
            for lines, cmd in chunk:
                hgt = pad + len(lines) * lead
                r = pygame.Rect(cx, cy, cw, hgt)
                if cy + hgt > CHOICE_BOTTOM:
                    break
                hot = r.collidepoint(mouse)
                pygame.draw.rect(s, (60, 24, 70) if hot else PANEL, r, border_radius=6)
                pygame.draw.rect(s, INK if hot else RULE, r, 1, border_radius=6)
                yy = cy + pad // 2 + 1
                for ln in lines:
                    s.blit(face.render(ln, True, INK), (cx + 12, yy))
                    yy += lead
                self.buttons.append((r, cmd))
                cy += hgt + gap

    def draw_breach(self, f):
        """Dexter PX-25, the Breach Cut: black except the character; a green line runs across the portrait from where the mark
        will be; a held beat; then the mark appears and stays, and the name and the gift's name sit low on the left in small white
        type. The world comes back with the next screen (no black frame of its own)."""
        st, s = self.st, self.screen
        b = st.get('BreachNow') or {}
        h = next((x for x in st['Crew'] if x['Name'] == b.get('Hero')), None)
        s.fill((0, 0, 0))
        if h is None:
            return
        size = 420
        x0, y0 = (W - size) // 2, (H - size) // 2 - 30
        held = [m for m in h.get('Mutations', []) if not (isinstance(m, dict) and m.get('MarkN') == b.get('MarkN'))]
        s.blit(self.portrait(dict(h, Mutations=held), size), (x0, y0))   # PX-36 BAD: the marks already held stay on; only the new one fades in
        t = self.cut_t
        if f.get('Stage') == 'line':
            grow = min(1.0, max(0.0, (t - 0.4) / 2.0))
            beat = 1.0 if t < 2.6 else (0.55 + 0.45 * math.cos((t - 2.6) * 7.85)) if t < 3.4 else 1.0
            pts = [(x0 + size * 0.58, y0 + size * 0.98), (x0 + size * 0.56, y0 + size * 0.80), (x0 + size * 0.50, y0 + size * 0.62), (x0 + size * 0.42, y0 + size * 0.47)]
            seg = [pts[0]]
            for a, c in zip(pts, pts[1:]):
                for k in range(1, 11):
                    u = k / 10.0
                    seg.append((a[0] + (c[0] - a[0]) * u, a[1] + (c[1] - a[1]) * u))
            seg = seg[:max(2, int(len(seg) * grow))]
            glow = pygame.Surface((W, H), pygame.SRCALPHA)
            col = tuple(int(c * beat) for c in GREEN)
            pygame.draw.lines(glow, col + (90,), False, seg, 9)
            pygame.draw.lines(glow, col + (255,), False, seg, 3)
            s.blit(glow, (0, 0))
        else:
            k = next((m for m in reversed(h.get('Mutations', [])) if isinstance(m, dict) and m.get('MarkN') == b.get('MarkN')), None)
            self.draw_gift(b.get('Gift', ''), x0, y0, size, t)     # Dexter PX-33: the gift shows itself as the mark appears
            if k:
                lay = self.mark_layers(dict(h, Mutations=[k]), size)
                if lay:
                    m = lay[0].copy()
                    m.set_alpha(int(255 * min(1.0, t / 1.2)))
                    s.blit(m, (x0, y0))
            if t > 1.6:
                a = int(255 * min(1.0, (t - 1.6) / 0.8))
                nm = self.font.render(f['Text'].split('   ')[0], True, (255, 255, 255))
                gf = self.small.render(f['Text'].split('   ')[-1], True, (235, 255, 240))
                nm.set_alpha(a); gf.set_alpha(a)
                s.blit(nm, (64, H - 120))
                pygame.draw.line(s, GREEN, (64, H - 92), (100, H - 92), 1)
                s.blit(gf, (64, H - 84))
        if f.get('Stage') == 'line' and f.get('Text'):
            s.blit(self.small.render(f['Text'], True, DIM), (64, H - 60))

    def draw_gift(self, gift, x0, y0, size, t):
        """Dexter PX-33: one light for each of the six gifts (story\\mutations_v1.json), on the Breach Cut's mark frame.
        Green is the Breach's: every gift light is green or white; Breachfire carries a little gold in it."""
        s = self.screen
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        cx, cy = x0 + int(size * 0.47), y0 + int(size * 0.36)
        a = max(0.0, min(1.0, t / 0.8))
        if gift == 'A new sense':                                  # heartbeat rings: lub-dub, then a rest
            for k in range(4):
                for dbl, amp in ((0.0, 1.0), (0.18, 0.55)):
                    age = t - k * 0.9 - dbl
                    if 0 <= age < 2.2:
                        r = int(40 + age * 260)
                        al = int(200 * (1 - age / 2.2) * amp)
                        pygame.draw.circle(lay, (215, 255, 230, al), (cx, cy), r, 2)
        elif gift == 'Breachfire blood':                           # a burn along the line, green with gold in it
            pulse = 0.6 + 0.4 * math.sin(t * 9)
            for w, al in ((22, 40), (12, 90), (4, 220)):
                pygame.draw.lines(lay, (150, 255, 120, int(al * a * pulse)), False,
                                  [(x0 + size * 0.58, y0 + size * 0.98), (x0 + size * 0.56, y0 + size * 0.80), (x0 + size * 0.50, y0 + size * 0.62), (x0 + size * 0.42, y0 + size * 0.47)], w)
        elif gift == 'Hide like breachglass':                      # a glass sheen sweeping across the skin
            sx = x0 + int((t * 0.6 % 1.4 - 0.2) * size)
            pygame.draw.polygon(lay, (225, 255, 240, int(70 * a)), [(sx, y0), (sx + 60, y0), (sx + 10, y0 + size), (sx - 50, y0 + size)])
        elif gift == 'Regeneration':                               # a slow pulse that closes in
            r = int(size * 0.5 * (1 - (t % 1.6) / 1.6)) + 10
            pygame.draw.circle(lay, (110, 255, 165, int(160 * a)), (cx, cy + 60), r, 3)
        elif gift == 'Another limb':                               # a second arm traced in light, rising behind the shoulder
            g = min(1.0, t / 1.6)
            pts = [(x0 + size * 0.80, y0 + size * 0.95), (x0 + size * 0.86, y0 + size * 0.70), (x0 + size * 0.80, y0 + size * 0.50), (x0 + size * 0.70, y0 + size * 0.40)]
            n = max(2, int(len(pts) * g + 0.5))
            pygame.draw.lines(lay, (110, 255, 165, 220), False, pts[:n], 4)
        elif gift == 'Enhanced':                                   # the rim brightens once
            al = int(200 * max(0.0, 1 - abs(t - 1.0)))
            pygame.draw.rect(lay, (215, 255, 230, al), (x0 - 6, y0 - 6, size + 12, size + 12), 3)
        keep = s.get_clip()                                        # PX-34 hand-play BAD: the sheen and rings spilled past the portrait
        s.set_clip(pygame.Rect(x0 - 8, y0 - 8, size + 16, size + 16))
        s.blit(lay, (0, 0))
        s.set_clip(keep)

    def draw_cut(self):
        st, s = self.st, self.screen
        f = game.cut_frame(st)
        if f.get('Look') == 'breach':
            self.draw_breach(f)
            r1, r2 = pygame.Rect(W - 380, 16, 170, 30), pygame.Rect(W - 200, 16, 170, 30)
            for r, label, cmd in ((r1, 'Go on  (Space)', 'cut:next'), (r2, 'Skip the scene', 'cut:skip')):
                pygame.draw.rect(s, (0, 0, 0), r, border_radius=6)
                pygame.draw.rect(s, (60, 58, 78), r, 1, border_radius=6)
                s.blit(self.small.render(label, True, DIM), (r.x + 12, r.y + 8))
                self.buttons.append((r, cmd))
            return
        raw = game.cut_frames(st, st['Cut']['Id'])[f['N'] - 1]
        allf = game.data('cutscenes')['Cuts'].get(st['Cut']['Id'], {}).get('Frames', [])
        num = next((i + 1 for i, x in enumerate(allf) if x is raw), 0)
        panel = self.panel_pic(st['Cut']['Id'], num, PANEL_RECT[2:]) if num else None
        if panel is not None:                                # ART-33: one look for play, one for story. A panel on black, a thin
            s.fill((2, 3, 7))                                # rule round it, the words in a caption box under it in the game's own type
            px, py, pw, ph = PANEL_RECT
            s.blit(panel, (px, py))
            pygame.draw.rect(s, (200, 206, 220), (px - 2, py - 2, pw + 4, ph + 4), 2)
            cap = pygame.Rect(px - 2, py + ph + 12, pw + 4, H - (py + ph + 12) - 30)
            pygame.draw.rect(s, (8, 8, 14), cap)
            pygame.draw.rect(s, (60, 58, 78), cap, 1)
            ty = cap.y + 12
            if f.get('Super'):                               # the white super leads the caption
                s.blit(self.font.render(f['Super'], True, (255, 255, 255)), (cap.x + 18, ty))
                ty += self.font.get_height() + 8
            self.text([self.fx.typed(f['Text'], self.cut_t)], self.font, INK, cap.x + 18, ty, cap.w - 36, 6, maxy=cap.bottom - 24)
        else:
            self.backdrop(f.get('Look', 'neon'), (0, 0, W, H))
            band = pygame.Surface((W, 170), pygame.SRCALPHA)
            band.fill((0, 0, 0, 170))
            s.blit(band, (0, H - 190))
            self.text([self.fx.typed(f['Text'], self.cut_t)], self.font, INK, 60, H - 170, W - 120, 6)   # POP-03: types in
        if f.get('Super') and panel is None:                 # Dexter PX-29: the super in its own thin band, not across the figures
            t = self.font.render(f['Super'], True, (255, 255, 255))
            sb = pygame.Surface((W, t.get_height() + 16), pygame.SRCALPHA)
            sb.fill((0, 0, 0, 150))
            s.blit(sb, (0, H - 190 - sb.get_height()))
            s.blit(t, ((W - t.get_width()) // 2, H - 190 - sb.get_height() + 8))
        tt = self.small.render('%s   %d / %d' % (f['Title'].upper(), f['N'], f['Of']), True, INK)
        tp = pygame.Surface((tt.get_width() + 16, tt.get_height() + 10), pygame.SRCALPHA)   # Dexter PX-29: a small dark plate under the title
        tp.fill((0, 0, 0, 150))
        s.blit(tp, (52, 19))
        s.blit(tt, (60, 24))
        bar = int((W - 120) * min(1.0, self.cut_t / max(2.5, float(f.get('Dur') or CUT_SECONDS))))
        pygame.draw.rect(s, DIM, (60, H - 18, bar, 3))
        r1 = pygame.Rect(W - 380, 16, 170, 30)
        r2 = pygame.Rect(W - 200, 16, 170, 30)
        for r, label, cmd in ((r1, 'Go on  (Space)', 'cut:next'), (r2, 'Skip the scene', 'cut:skip')):
            pygame.draw.rect(s, (0, 0, 0), r, border_radius=6)
            pygame.draw.rect(s, INK, r, 1, border_radius=6)
            s.blit(self.small.render(label, True, INK), (r.x + 12, r.y + 8))
            self.buttons.append((r, cmd))


def handle(v, ev):
    """The browser copy hands every event here, and Esc is False there as it always was. On a PC door.event has Esc, F5 and F9."""
    if ev.type == pygame.KEYDOWN:
        if ev.key == pygame.K_ESCAPE:
            return False
        v.key(ev)
    elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        v.click(ev.pos)
    elif ev.type == pygame.MOUSEWHEEL:
        v.read_back(3 if ev.y > 0 else -3)
    return True


def loop(screen, v, keep):
    """The Prelude's window, until the player leaves. Returns where to: 'quit', 'front', 'carry' (on to the city) or 'open:<save>'."""
    pygame.display.set_caption('Children of the Rift')
    v.keep = keep
    clock = pygame.time.Clock()
    while True:
        for ev in letters.events():
            left = door.event(v, ev)
            if left is None:
                handle(v, ev)
            elif not left:
                return keep.leave
        if v.st.get('Screen') == 'tocity' and not v.reading:       # RIFT-23: the prelude is done; the same window opens the city with this crew
            v.st['Screen'] = 'end'
            keep.moved(v)                                          # the prelude's last page stays on the first screen
            CARRY[:] = [v.st]
            return 'carry'
        v.tick(clock.get_time() / 1000.0)
        v.draw()
        pygame.display.flip()
        clock.tick(30)


def main():
    door.run('prelude')


def shots(folder, seed=7):
    os.makedirs(folder, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    v = View(screen, game.new_game(seed))
    n, seen = 0, {}
    for _ in range(600):
        st = v.st
        key = st['Screen'] + (':' + st['Cut']['Id'] if st['Screen'] == 'cut' else '') + (':' + str(st['Part']) if st['Screen'] not in ('cut',) else '')
        if seen.get(key, 0) < (3 if st['Screen'] == 'fight' else 1):
            seen[key] = seen.get(key, 0) + 1
            v.die_t = 1.0
            v.draw()
            pygame.image.save(screen, os.path.join(folder, '%02d_%s.png' % (n, key.replace(':', '_'))))
            n += 1
        if st['Screen'] == 'end' and not v.reading:
            break
        opts = v.options()
        if st['Screen'] == 'roll' and not v.reading:
            v.do('typed:12')
        else:
            v.do(opts[0][1])
    pygame.quit()
    return n


if __name__ == '__main__':
    if '--shots' in sys.argv:
        print('shots:', shots(sys.argv[sys.argv.index('--shots') + 1]))
    else:
        main()
