"""Altered Horizon - the window (AH-2, Doc 12-07). The house rule opens it (welcome, how to play, who rolls, make your
person), then the city: a map of districts and routes, your token on it, the board of work, the journal.

Run:   python view/play.py  (add --random-city for a seed-picked start city)   keys: 1-9 pick, Up/Down and Enter on the start screens, J the journal, Esc goes back or asks before it quits
       The game saves itself after every move (saves/), and the first screen offers Go on.
       python view/play.py --shots DIR   (no window: makes a person, plays, and saves pictures of what it saw)
"""
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
if '--shots' in sys.argv:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame  # noqa: E402

from altered import career, city, dice, ending, game, looks, fight, netrun, rng, saves, skills  # noqa: E402
import figures  # noqa: E402
import fightmat  # noqa: E402
import jobscene  # noqa: E402
import netmap  # noqa: E402
import marks  # noqa: E402
import tiles  # noqa: E402

W, H = 1040, 760
SAVES = os.path.join(os.path.dirname(HERE), 'saves')            # GEM-540: this PC's lives
LIVES = 5                                                       # how many Go on lines the first screen shows at once
KEYS_LINE = '1-9, the arrows and Enter, or click   click a joined district to go there   J journal   L a life so far   F11 window or whole screen   Esc quit'   # the PC's (AH-23)
WEB_KEYS_LINE = '1-9 or tap   tap a joined district to go there   the Sheet and Journal buttons above   the game saves itself'
MAP = pygame.Rect(16, 56, 660, 420)
INK, DIM, BG, PANEL = (222, 226, 236), (130, 140, 160), (10, 10, 18), (20, 20, 34)
NEON, HOT, GOLD, ROLL = (60, 220, 230), (240, 80, 170), (240, 200, 90), (150, 200, 250)
DOES, MISS = (120, 230, 150), (170, 80, 90)                      # on your own die: the numbers that do it, and the ones that don't
MOOD_COL = {'curfewed': (110, 120, 160), 'festive': (240, 170, 70), 'starving': (150, 130, 100), 'booming': (90, 220, 150),
            'flooded': (70, 140, 220), 'watched': (200, 90, 90), 'feuding': (220, 110, 60), 'quiet - too quiet': (130, 130, 150)}


class View(object):
    def __init__(self, screen, seed=None):
        self.set_screen(screen)
        self.opt_top = 0
        self.c = career.new(seed)
        self.st = None
        self.sel, self.row, self.typed = 0, 0, ''
        self.at = None                                          # the option the arrows stand on, in the city (0.1.15)
        self.msgs = []
        self.journal_open = False
        self.back_by = 0                # how many lines back the journal is being read
        self.said_by, self.said_more = 0, False         # the first row shown of a page longer than the screen
        self.said, self.said_open = [], False           # 0.1.12: the words of the last move, and H, the page that shows them whole
        self.life_open = False          # L: a life so far (the face, the sheet, what she has done)
        self.ask = None                 # {'Cmd', 'Check'} while the player types their own d20
        self.t = 0
        self.hot = []                   # [(rect, command)] for the mouse
        self.shelf = getattr(self, 'shelf', None)       # GEM-540: this PC's saves (saves.Shelf), set by main(); None on a page
        self.slot = ''                  # the file this life is kept in
        self.lives, self.lives_top = [], 0              # what the first screen offers to go on with
        self.leaving = False            # Esc's question is up
        self.steps = []                 # the pages behind this one, while a person is made
        self.running = True
        self.notice = ''                # a word about the saves, on the first screen
        self.unsaved = ''               # why the last move could not be kept

    window = None                       # bigscreen.Window, set by main(); None in the tests and in the browser

    def set_screen(self, screen):
        """What to draw on, and the writing for it: a plain Surface, or a bigscreen.Canvas with its own sharp faces (0.1.14)."""
        self.screen = screen
        face = getattr(screen, 'face', None) or (lambda size: pygame.font.Font(None, size))
        self.font, self.small, self.big = face(24), face(20), face(34)
        self.tiny = face(18)                            # 0.1.8 (GEM-201): the option list's last size before it scrolls
        self.page_fonts = [face(29), face(26)]          # 0.1.11: the ending's page

    def mouse(self):
        at = pygame.mouse.get_pos()
        return self.window.spot(at) if self.window else at

    # ------------------------------------------------------------------ one save a life (GEM-540)
    def look_for_lives(self):
        """The first screen: Go on with every life kept here, the newest first."""
        if self.shelf is None:
            return
        try:
            self.lives = self.shelf.lives()
        except (saves.SaveRefused, OSError):
            self.lives, self.notice = [], 'The saves folder could not be read.'
            return
        n = self.shelf.unread
        if n:
            self.notice = '%s in the saves folder could not be read. Nothing was deleted.' % ('One file' if n == 1 else '%d files' % n)

    def setup_prompt(self):
        """career.prompt, with the lives kept here in front of it on the first screen."""
        lines, opts = career.prompt(self.c)
        if self.c['Step'] != 'welcome' or not self.lives:
            return lines, opts
        shown = self.lives[self.lives_top:self.lives_top + LIVES]
        on = [('Go on: %s' % name, 'on:%s' % slot) for slot, name, _ in shown]
        if len(self.lives) > LIVES:
            on.append(('Older lives (%d kept here)' % len(self.lives), 'older'))
        return lines, on + [('Begin with someone new', 'go')]

    def keep(self):
        """After every move. True when the life is on the disk (or there is nothing to keep)."""
        if self.shelf is None or self.st is None:
            return True
        try:
            self.slot = self.slot or self.shelf.new_slot(self.st['C']['Name'])
            self.shelf.keep(self.slot, self.st, self.msgs)
            self.unsaved = ''
            return True
        except (saves.SaveRefused, OSError) as no:
            if str(no) != self.unsaved:                         # said once, not after every move
                self.unsaved = str(no)
                self.msgs.append(self.unsaved)
            return False

    def go_on(self, slot):
        """Opens a life at the place it was left. If it cannot be read or drawn, the first screen stays, and says why."""
        was, dice_was = dict(self.__dict__), rng.state() if rng.started() else None
        try:
            st, msgs, (seed, draws), info = self.shelf.go_on(slot)
            self.st, self.c, self.slot = st, st['C'], slot
            self.msgs = msgs + ([info.why] if info.why else []) + [saves.WELCOME_BACK]
            self.ask, self.typed, self.opt_top, self.notice = None, '', 0, ''
            rng.init(seed, draws)
            self.paint()                                        # a life that cannot be shown is not opened
        except Exception as no:
            self.__dict__.clear()
            self.__dict__.update(was)
            if dice_was:
                rng.init(dice_was['Seed'], dice_was['Draws'])
            self.notice = str(no) if isinstance(no, saves.SaveRefused) else 'That save could not be read: it cannot be shown (%s).' % no.__class__.__name__

    def leave(self):
        """The window's X, or yes to Esc's question. The life is kept first; if it cannot be, the question says so once."""
        told = self.leaving and self.unsaved
        if (self.slot and not self.unsaved) or self.keep() or told:     # kept after the last move: not again, so .bak stays the move before
            self.running = False
        else:
            self.leaving = True

    def go_back(self):
        """Esc: closes what is open, takes the Back that is on the screen, and otherwise asks before it closes the window."""
        if self.leaving:
            self.leaving = False
        elif self.journal_open or self.ask or self.life_open or self.said_open:
            self.journal_open, self.ask, self.life_open, self.said_open = False, None, False, False
        elif self.st is not None and any(c in ('back', 'run:back') for _, c in game.options(self.st)):
            self.do(next(c for _, c in game.options(self.st) if c in ('back', 'run:back')))
        elif self.st is None and self.steps:                    # one page back while a person is made (0.1.17)
            self.step_back()
        elif self.shelf is not None:                            # a page keeps the game itself and has nothing to close
            self.leaving = True

    def answer(self, what):
        """One answer about the person being made. The page it was given on is kept, so Esc and Back can return to it."""
        was, at = copy.deepcopy(self.c), self.sel
        done = career.answer(self.c, what)
        if self.c != was:
            self.steps.append((was, at))
        return done

    def step_back(self):
        self.c, self.sel = self.steps.pop()
        self.typed, self.notice, self.row = '', '', 0

    def back_button(self):
        if self.steps:
            self.button('Back  (Esc)', W - 40 - self.font.size('Back  (Esc)')[0] - 24, 24, ('step', 'back'))

    def draw_leaving(self):
        s = pygame.Surface((W - 300, 200), pygame.SRCALPHA)
        s.fill((8, 8, 16, 255))
        self.screen.blit(s, (150, 270))
        pygame.draw.rect(self.screen, NEON, (150, 270, W - 300, 200), 2)
        self.text('Leave the city?', self.big, NEON, 170, 284)
        if self.unsaved:
            words = self.unsaved
        elif self.st is not None:
            words = '%s is kept: %s Go on, on the first screen, brings you back here.' % (self.st['C']['Name'], saves.place(self.st).rstrip('.') + '.')
        else:
            words = 'Nobody has stepped off the train yet, so there is nothing to keep.' if self.c['Step'] != 'welcome' else 'The city will be here.'
        self.text(words, self.font, INK, 170, 326, W - 340)
        self.hot = []                                           # nothing behind the question answers a click
        r = self.button('Stay  (Esc)', 170, 420, ('leave', False))
        self.button('Leave  (Enter)', r.right + 16, 420, ('leave', True))

    def after(self):
        """What every move ends with: no typed die is left for the next roll (GEM-541), and the life is kept (GEM-540)."""
        self.st['Own'] = []
        self.keep()

    # ------------------------------------------------------------------ helpers
    def wrap(self, text, font, width):
        words, lines, cur = text.split(), [], ''
        for wd in words:
            t = (cur + ' ' + wd).strip()
            if font.size(t)[0] > width and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = t
        return lines + ([cur] if cur else [])

    def text(self, s, font, col, x, y, width=None):
        for l in (self.wrap(s, font, width) if width else [s]):
            self.screen.blit(font.render(l, True, col), (x, y))
            y += font.get_height() + 2
        return y

    def rain(self):
        for i in range(70):
            x = (i * 97 + self.t * 3) % W
            y = (i * 53 + self.t * 9) % H
            pygame.draw.line(self.screen, (26, 30, 48), (x, y), (x - 2, y + 9))

    # ------------------------------------------------------------------ the start screens
    def look_rows(self):
        return ['Portrait'] + [k for k, _ in looks.LAYERS] + ['Go']

    def draw_setup(self):
        scr, c = self.screen, self.c
        self.rain()
        self.text('ALTERED HORIZON', self.big, NEON, 40, 28)
        self.draw_road(40, 66)
        y = 108
        self.hot = []
        self.back_button()
        if c['Step'] == 'look':
            self.text('Last thing: what the street sees. Your picture and your token.', self.font, INK, 40, y)
            scr.blit(figures.face(c, 224), (40, y + 40))
            pygame.draw.rect(scr, NEON, (40, y + 40, 224, 224), 2)
            fig = figures.figure(c['Look'], frame=(self.t // 12) % 2)
            scr.blit(pygame.transform.scale(fig, (16 * 8, 24 * 8)), (290, y + 60))
            self.text('your token', self.small, DIM, 312, y + 262)
            yy = y + 290
            for l in career.sheet(c):
                yy = self.text(l, self.small, DIM, 40, yy, 400)
            ry = y + 40
            for i, r in enumerate(self.look_rows()):
                on = i == self.row
                if r == 'Go':
                    label, val = 'Step off the train', ''
                elif r == 'Portrait':
                    label, val = 'Picture', os.path.splitext(c['Portrait'])[0].replace('tower-kid', 'tower-heir').replace('-', ' ').replace('_', ' ') or '(your token)'
                else:
                    label, val = looks.LAYER_NAMES[r], c['Look'][r]
                scr.blit(self.font.render(('> ' if on else '   ') + label, True, HOT if on else INK), (470, ry))
                self.hot.append((pygame.Rect(462, ry - 4, 170, 30), ('look', (i, 0))))      # AH-04: a tap picks the row (on Go: steps off)
                if val:
                    vw = 210
                    scr.blit(self.font.render('<', True, HOT if on else DIM), (640, ry))
                    v = self.font.render(val, True, HOT if on else INK)
                    scr.blit(v, (640 + 22 + (vw - v.get_width()) // 2, ry))
                    scr.blit(self.font.render('>', True, HOT if on else DIM), (640 + 22 + vw + 8, ry))
                    self.hot.append((pygame.Rect(632, ry - 4, 22 + vw // 2, 30), ('look', (i, -1))))
                    self.hot.append((pygame.Rect(654 + vw // 2, ry - 4, vw // 2 + 30, 30), ('look', (i, 1))))
                ry += 32
            self.text('Tap < or > to change a row (or the arrow keys); tap Step off the train when you are ready', self.small, DIM, 40, H - 56)
            self.text('Pictures: %d in the portraits folder. Drop in any picture of your own (png or jpg) and it is offered here.' % len(looks.portraits()), self.small, DIM, 40, H - 34)
            return
        if c['Step'] != 'skill':                         # eighteen skills want the room; the page has her numbers on it already
            self.draw_sheet()
        lines, opts = self.setup_prompt()
        for l in lines:
            if l == 'ALTERED HORIZON':
                continue
            y = self.text(l, self.font, INK, 40, y, W - 80) + 4
        y += 16
        if c['Step'] == 'name':
            self.text('> ' + self.typed + ('_' if (self.t // 15) % 2 else ''), self.big, HOT, 40, y)
            if self.typed.strip():
                self.button('That is my name', 40, y + 48, ('name', 'ok'))
            self.text('Then press Enter, or tap the button.' if self.typed.strip() else 'Type a name. A button comes with the first letter.', self.small, DIM, 40, H - 34)
            return
        if career.own_numbers(c):                        # her own dice, for her own six numbers (0.1.16)
            self.text('> ' + self.typed + ('_' if (self.t // 15) % 2 else ''), self.big, HOT, 40, y)
            x = 40
            for n in range(1, 7):
                x = self.button(' %d ' % n, x, y + 48, ('six', str(n))).right + 10
            if self.typed.strip():
                self.button('That is my roll', x + 14, y + 48, ('six', 'ok'))
            else:
                self.button('The game rolls this one', x + 14, y + 48, ('six', 'ok'))
            if self.notice:
                self.text(self.notice, self.small, GOLD, 40, y + 92, W - 80)
            self.text('Type or tap your dice, then Enter.   Enter with nothing typed and the game rolls this one.', self.small, DIM, 40, H - 34)
            return
        self.sel = min(self.sel, max(0, len(opts) - 1))
        if c['Step'] == 'skill':
            self.draw_skills(y, [cmd for _, cmd in opts])
            return
        for i, (t, cmd) in enumerate(opts):
            on = i == self.sel
            y0 = y
            y = self.text(('> ' if on else '   ') + '%d  %s' % (i + 1, t), self.font, HOT if on else INK, 40, y, W - 100) + 10
            self.hot.append((pygame.Rect(30, y0 - 2, W - 60, y - y0), ('opt', i)))
        if self.notice:
            self.text(self.notice, self.small, GOLD, 40, y + 6, W - 80)
        self.text('Up and Down choose   Enter go on   (or click)' + ('   F11 window or whole screen   Esc %s' % ('back' if self.steps else 'quit') if self.window else ''), self.small, DIM, 40, H - 34)

    def draw_ending(self):
        """THE CITY NOTICED (Shakespeare, 0.1.11): the ending as a page of its own, from ending.page. It reads the life and changes nothing."""
        self.rain()
        self.text(ending.title(), self.big, NEON, 100, 34)
        paid = next((m for m in reversed(self.msgs) if m.startswith('PAID')), '')       # what the last job paid: the page comes up straight after it
        top = self.text(paid, self.small, DIM, 100, 66, W - 200) + 12 if paid else 84
        words = ending.page(self.st)
        for f, gap in ((self.page_fonts[0], 15), (self.page_fonts[1], 12), (self.font, 12), (self.font, 7), (self.small, 8)):          # the longest is 291 words; it fits whatever she did
            rows = [self.wrap(p, f, W - 200) for p in words]
            step = f.get_height() + 4
            if top + sum(len(r) * step + gap for r in rows) < H - 90:
                break
        y = top
        for r in rows:
            for l in r:
                self.screen.blit(f.render(l, True, INK), (100, y))
                y += step
            y += gap
        x = 100
        for i, (t, cmd) in enumerate(game.options(self.st)):
            x = self.button('%d  %s' % (i + 1, t), x, H - 66, cmd).right + 16

    def draw_skills(self, y, free):
        """THE SKILLS (0.1.18): all eighteen on one page, under the ability each one rolls, with her number beside it."""
        c, known = self.c, self.c.get('Known', [])
        noted = []
        for i, ab in enumerate(career.ABILITIES):
            x, top = 40 + 330 * (i % 3), y + (0 if i < 3 else 214)
            self.text('%s %d (%+d)%s' % (ab, c['Scores'][ab], career.mod(c['Scores'][ab]), '   your work, +2' if career.EDGES[c['Edge']][1] == ab else ''), self.font, GOLD, x, top)
            yy = top + 28
            for s in skills.data()['Skills']:
                if s['Ability'] != ab:
                    continue
                on = s['Id'] in free and free.index(s['Id']) == self.sel
                have = s['Id'] in known
                if on:
                    pygame.draw.rect(self.screen, HOT, (x - 8, yy - 3, 322, 44), 1)
                mark = ' *' if s.get('Note') else ''
                if s.get('Note'):
                    noted.append(s['Name'])
                self.text(('+ ' if have else '') + s['Name'] + mark, self.font, HOT if on else NEON if have else INK, x, yy)
                what = '%s (ranks at %s)' % (s['What'], ' and '.join(map(str, s['Ranks']))) if s.get('Ranks') else s['What']
                self.text(what, self.small, DIM, x, yy + 21)
                if not have:
                    self.hot.append((pygame.Rect(x - 8, yy - 3, 322, 44), ('opt', free.index(s['Id']))))
                yy += 46
        if noted:
            note_text = next(s['Note'] for s in skills.data()['Skills'] if s.get('Note'))
            self.text('* %s: %s' % (', '.join(noted), note_text), self.small, GOLD, 40, H - 62, W - 80)
        self.text('The arrows choose   Enter takes it   (or click)' + ('   Esc back' if self.window else ''), self.small, DIM, 40, H - 34)

    def draw_road(self, x, y):
        """THE ROAD IS SHOWN (Doc 18:00): every step of making her, along the top. Done steps are ticked, this one is hot."""
        for name, state in career.step_bar(self.c):
            col = {'done': DIM, 'on': HOT, 'todo': (70, 76, 96)}[state]
            label = ('+ ' if state == 'done' else '') + name
            w = self.small.size(label)[0] + 18
            pygame.draw.rect(self.screen, col, (x, y, w, 24), 2 if state == 'on' else 1)
            self.screen.blit(self.small.render(label, True, GOLD if state == 'on' else col), (x + 9, y + 5))
            x += w + 6

    def draw_sheet(self):
        """THE SHEET AS YOU CHOOSE: what the choices so far have made, under the choices, growing a line at a time."""
        lines = career.sheet_so_far(self.c)
        if not lines:
            return
        y = H - 62 - 21 * len(lines) - 26
        pygame.draw.line(self.screen, (40, 44, 70), (40, y - 8), (W - 40, y - 8))
        self.text('YOUR SHEET SO FAR', self.small, NEON, 40, y)
        y += 24
        for l in lines:
            self.text(l, self.small, GOLD if l.startswith('Still to choose') else INK, 40, y)
            y += 21

    def draw_life(self):
        """A LIFE SO FAR (key L): her face, her sheet, and what she has done, from game.life_page."""
        scr, st = self.screen, self.st
        s = pygame.Surface((W - 160, H - 140), pygame.SRCALPHA)
        s.fill((8, 8, 16, 255))
        scr.blit(s, (80, 70))
        pygame.draw.rect(scr, NEON, (80, 70, W - 160, H - 140), 2)
        self.text('A LIFE SO FAR', self.big, NEON, 100, 84)
        scr.blit(figures.face(st['C'], 128), (100, 126))
        pygame.draw.rect(scr, NEON, (100, 126, 128, 128), 1)
        head, lines = game.life_page(st)
        yy = 126
        for i, l in enumerate(head):
            yy = self.text(l, self.font if i == 0 else self.small, GOLD if i == 0 else INK, 246, yy, W - 360) + (6 if i == 0 else 0)
        yy = max(yy, 262) + 10
        pygame.draw.line(scr, (40, 44, 70), (100, yy - 6), (W - 100, yy - 6))
        lines = [w for l in lines for w in self.wrap(l, self.small, W - 210)]
        room = (H - 106 - yy) // 19                       # 0.1.18: the first nights could not be read once the page was full; now it goes back, as the journal does
        self.back_by = max(0, min(self.back_by, len(lines) - room))
        end = len(lines) - self.back_by
        for i, l in enumerate(lines[max(0, end - room):end]):
            scr.blit(self.small.render(l, True, INK), (100, yy + 19 * i))
        more = 'Up and Down (or the wheel) read the rest.   ' if len(lines) > room else ''
        self.text(more + 'L or Esc closes it' + ('' if self.window else ' (in the browser: the Sheet button)'), self.small, DIM, 100, H - 96)

    def setup_key(self, ev):
        c = self.c
        if c['Step'] == 'look':
            rows = self.look_rows()
            r = rows[self.row]
            if ev.key == pygame.K_UP:
                self.row = (self.row - 1) % len(rows)
            elif ev.key == pygame.K_DOWN:
                self.row = (self.row + 1) % len(rows)
            elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT) and r != 'Go':
                step = -1 if ev.key == pygame.K_LEFT else 1
                if r == 'Portrait':
                    c['Portrait'] = looks.cycle([''] + looks.portraits(), c['Portrait'], step)
                else:
                    c['Look'][r] = looks.cycle(dict(looks.LAYERS)[r], c['Look'][r], step)
            elif ev.key == pygame.K_RETURN:
                if r == 'Go':
                    self.begin()
                else:
                    self.row = (self.row + 1) % len(rows)
            return
        lines, opts = self.setup_prompt()
        if c['Step'] == 'name':
            if ev.key == pygame.K_RETURN and self.typed.strip():
                self.answer(self.typed)
                self.typed = ''
            elif ev.key == pygame.K_BACKSPACE:
                self.typed = self.typed[:-1]
            elif ev.unicode and (ev.unicode.isalnum() or ev.unicode in " '-") and len(self.typed) < 16:
                self.typed += ev.unicode
            return
        if career.own_numbers(c):
            if ev.key == pygame.K_RETURN:
                self.own_number()
            elif ev.key == pygame.K_BACKSPACE:
                self.typed = self.typed[:-1]
            elif ev.unicode and ev.unicode in '0123456789 ,' and len(self.typed) < 7:
                self.typed += ev.unicode
            return
        if c['Step'] == 'skill' and ev.key in (pygame.K_LEFT, pygame.K_RIGHT):      # to the next ability along, at its first skill
            abs_ = [next(s['Ability'] for s in skills.data()['Skills'] if s['Id'] == v) for _, v in opts]
            here, step = career.ABILITIES.index(abs_[self.sel]), -1 if ev.key == pygame.K_LEFT else 1
            to = next(a for a in (career.ABILITIES[(here + step * n) % 6] for n in range(1, 7)) if a in abs_)
            self.sel = abs_.index(to)
        elif ev.key == pygame.K_UP:
            self.sel = (self.sel - 1) % len(opts)
        elif ev.key == pygame.K_DOWN:
            self.sel = (self.sel + 1) % len(opts)
        elif c['Step'] != 'skill' and pygame.K_1 <= ev.key < pygame.K_1 + min(9, len(opts)):
            self.sel = ev.key - pygame.K_1
            self.setup_pick()
        elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.setup_pick()

    def own_number(self, tapped='ok'):
        """One of her six numbers, typed or tapped die by die."""
        if tapped != 'ok':
            self.typed = (self.typed + tapped)[:7]
            return
        done = self.answer(self.typed)
        self.notice = '' if done else 'Four dice, each 1 to 6, or a total from 3 to 18. You typed %s.' % self.typed.strip()
        self.typed = ''

    def setup_pick(self):
        c = self.c
        lines, opts = self.setup_prompt()
        if opts:
            what, self.sel = opts[self.sel][1], 0
            if what.startswith('on:'):
                self.go_on(what[3:])
                return
            if what == 'older':
                self.lives_top = self.lives_top + LIVES if self.lives_top + LIVES < len(self.lives) else 0
                return
            self.answer(what)
            self.notice = ''
        if c['Step'] == 'done':                    # the choices are made: now the look, then the city
            c['Look'] = looks.default_look(c)
            c['Step'] = 'look'
            self.row = 0

    def begin(self):
        self.c['Step'] = 'done'
        self.st = game.new(self.c)
        self.msgs = list(self.st['Out'])
        self.said = list(self.msgs)
        if self.shelf is not None:
            try:
                self.shelf.clear_finished()                     # GEM-540: a finished life goes once a new person is made
            except (saves.SaveRefused, OSError):
                pass                                            # it only stays on the list
        self.keep()

    # ------------------------------------------------------------------ the city
    def pos(self, d):
        return (MAP.x + 40 + int(d['Pos'][0] * (MAP.w - 80)), MAP.y + 30 + int(d['Pos'][1] * (MAP.h - 60)))

    def draw_city(self):
        scr, st = self.screen, self.st
        town, d = st['City'], game.here(st)
        self.text(town['Name'].upper(), self.big, NEON, 16, 14)
        self.text(game.status(st), self.font, GOLD, 300, 22)
        pygame.draw.rect(scr, PANEL, MAP)
        tiles.ground(scr, MAP, [self.pos(a) + ((MOOD_COL[a['Mood']] if a['Id'] in st['Seen'] else None),) for a in town['Districts']],
                     [(self.pos(a), self.pos(town['Districts'][n])) for a in town['Districts'] for n in a['Links'] if n > a['Id']],
                     (town['Name'], tuple(sorted(st['Seen'])), tuple(a['Mood'] for a in town['Districts'])))          # Dexter: the city under the districts
        self.rain()
        pygame.draw.rect(scr, (40, 44, 70), MAP, 1)
        for a in town['Districts']:
            for n in a['Links']:
                if n > a['Id']:
                    b = town['Districts'][n]
                    live = st['At'] in (a['Id'], n)
                    if live:                                 # the roads are on the ground; only the ways out of here are lit
                        pygame.draw.line(scr, NEON, self.pos(a), self.pos(b), 2)
        gate = city.gate_id(town)
        for a in town['Districts']:
            x, y = self.pos(a)
            seen = a['Id'] in st['Seen']
            col = MOOD_COL[a['Mood']] if seen else (112, 120, 160)
            tiles.district(scr, a['Name'], x, y, col, a['Danger'], a['Id'], self.t / 30.0, seen)     # Dexter: a picture by its kind
            if not seen:
                marks.fog(scr, x, y - 12, 26, self.t / 30.0)
            name = a['Name'] if seen else '?'
            lab = (self.small if seen else self.font).render(name, True, INK if (a['Id'] == st['At'] or not seen) else DIM)
            scr.blit(lab, (x - lab.get_width() // 2, y + 4))
            if a['Id'] == gate:                                     # GEM-707: the way out of the city is on the map from the first night
                lab = self.small.render('THE GATE', True, GOLD)
                scr.blit(lab, (x - lab.get_width() // 2, max(MAP.y + 3, y - (72 if a['Id'] == st['At'] else 56))))      # over it: under it, she stood on the words one district down (0.1.17)
            if a['Id'] in d['Links'] and not game.on_a_job(st):
                self.hot.append((pygame.Rect(x - 30, y - 40, 60, 62), ('cmd', 'go:%d' % a['Id'])))
        x, y = self.pos(d)
        fig = figures.figure(figures.hero_look(st['C']), frame=(self.t // 14) % 2)
        off = tiles.size(d['Danger']) + 22                                        # Dexter: clear of the tile, whatever its size
        scr.blit(pygame.transform.scale(fig, (32, 48)), (x - off - 16, y - 46))
        top = y - tiles.size(d['Danger']) - 16 - (self.t // 10) % 2 * 2
        pygame.draw.polygon(scr, HOT, [(x - 6, top), (x + 6, top), (x, top + 8)])           # you are here: a mark that bobs
        if fight.on(st):                                          # H3 3: the fight mat takes the map's place (Dexter 12-07)
            self.hot = [h for h in self.hot if not (h[1][0] == 'cmd' and h[1][1].startswith('go:'))]
            m = fight.mat(st)
            for p_ in m['people']:
                p_['Look'] = p_.get('Look') or figures.hero_look(st['C'])
            cards = fightmat.draw(scr, MAP, m['people'], m['threat'], m['start'], m['dealt'], self.small, self.t / 30.0, foe=m.get('foe', 'heavies'))
            for r, (way, _) in zip(cards, m['dealt']):
                self.hot.append((r, ('cmd', 'fight:%s' % way)))
        elif netrun.running(st):                                  # Dexter 12-22: the run, seen. A click on a joined node moves there
            self.hot = [h for h in self.hot if not (h[1][0] == 'cmd' and h[1][1].startswith('go:'))]
            page = [c for _, c in netrun.options(st)]
            for r, nid in netmap.draw(scr, MAP, st['Run'], self.font, self.small, self.t / 30.0, self.tiny):
                if 'run:move:' + nid in page:
                    self.hot.append((r, ('cmd', 'run:move:' + nid)))
                    k = page.index('run:move:' + nid) + 1                 # the key that goes there, on the node itself: a door's key changes with where you stand
                    if k <= 9:
                        cap = pygame.Rect(r.x - 9, r.y - 3, 21, 21)
                        pygame.draw.rect(scr, (8, 8, 16), cap, 0, 5)
                        pygame.draw.rect(scr, GOLD, cap, 2, 5)
                        num = self.small.render(str(k), True, GOLD)
                        scr.blit(num, (cap.centerx - num.get_width() // 2, cap.centery - num.get_height() // 2))
        elif game.on_a_job(st):         # Dexter 12-07: the job, seen, where the map was
            j = st['Job']
            jobscene.draw(scr, MAP, figures.hero_look(st['C']), j['Beat'], game.beat_marks(st), MOOD_COL[d['Mood']], j['Text'], self.t / 30.0)
        # the right panel: who you are, where you are
        px = MAP.right + 16
        scr.blit(figures.face(st['C'], 128), (px, 56))
        pygame.draw.rect(scr, NEON, (px, 56, 128, 128), 1)
        c = st['C']
        yy = self.text(c['Name'], self.big, INK, px + 140, 56)
        yy = self.text('%s, %s' % (career.EDGES[c['Edge']][0], career.ROOTS[c['Root']][0].lower()), self.small, DIM, px + 140, yy, 190)
        yy = self.text('%s. %s' % (career.STYLES[c['Style']][0], 'Your own dice.' if c['Dice'] == 'mine' else 'The game rolls.'), self.small, DIM, px + 140, yy + 4, 190)
        yy = 196
        for i, a in enumerate(career.ABILITIES):
            self.text('%-6s %2d (%+d)' % (a, c['Scores'][a], career.mod(c['Scores'][a])), self.small, INK, px + (i % 2) * 160, yy + (i // 2) * 22)
        yy += 76
        yy = self.text(d['Name'], self.font, MOOD_COL[d['Mood']], px, yy)
        yy = self.text('%s. Run by %s.' % (d['Mood'].capitalize(), d['Power']), self.small, DIM, px, yy, 330)
        for i in range(5):                                        # five danger pips (H1 12)
            pygame.draw.rect(scr, HOT if i < d['Danger'] else (50, 54, 80), (px + 70 + i * 14, yy + 6, 10, 10))
        self.text('Danger', self.small, DIM, px, yy + 2)
        h = game.heat(st)
        self.text('Heat', self.small, DIM, px, yy + 24)
        hx = marks.heat(scr, px + 70, yy + 23, h, self.t / 30.0)                # Dexter: five flames, and the game's word
        self.text(game.heat_word(h), self.small, (HOT if h >= 5 else (GOLD if h >= 3 else DIM)), hx + 8, yy + 24)
        yy += 50
        hot_with = sorted(((n, p) for p, n in st['Heat'].items() if n and p != d['Power']), reverse=True)[:3]
        for n, p in hot_with:
            yy = self.text('%s: %s' % (p[0].upper() + p[1:], game.heat_word(n)), self.small, DIM, px, yy)
        if st['Job']:                                             # the three beat marks
            j = st['Job']
            yy = self.text('THE JOB: %s' % j['Text'], self.small, NEON, px, yy + 8, 330)
            got = game.beat_marks(st)
            for i, name in enumerate(game.BEATS):                # Dexter: drawn marks, joined left to right
                marks.beat(scr, px + i * 112, yy + 6, 104, name, got[i], (not got[i]) and i == j['Beat'], self.small, self.t / 30.0)
                if i:
                    marks.link(scr, px + i * 112 - 8, px + i * 112, yy + 28, bool(got[i - 1]))
        else:
            self.text('A night is three watches. A job takes two. The bill is %d every seventh night.' % game.bill_now(self.st), self.small, DIM, px, yy + 8, 330)
        # the words and the options. 0.1.8 (GEM-201): the options always fit above the keys line. The words give up lines
        # first, then the font shrinks, and a list that still does not fit scrolls (mouse wheel, Page Up / Page Down).
        opts = game.options(st)
        lay = self.fit_options(opts)
        y = MAP.bottom + 10
        lines = []
        for m in netmap.plain(self.msgs)[-6:]:
            lines += [(l, ROLL if dice.is_roll(m) else INK) for l in self.wrap(m, self.small, MAP.w)]
        lines = lines[-lay['msgs']:] if lay['msgs'] else []
        hidden = len(self.said_lines()) - lay['msgs']             # 0.1.12: the last move said more than there is room for
        if hidden > 0 and lines:
            lines[0] = ('%d more lines above. Press H, or click here, to read it all.' % (hidden + 1), GOLD)
            self.hot.append((pygame.Rect(12, y - 2, MAP.w, 21), ('said', '')))
        for l, col in lines:
            self.screen.blit(self.small.render(l, True, col), (16, y))
            y += 21
        y, f, step = lay['top'], lay['font'], lay['step']
        for i in lay['shown']:
            t, cmd = opts[i]
            rows = lay['rows'][i]
            r = pygame.Rect(12, y - 2, W - 24, step * len(rows))
            if cmd != 'no' and (r.collidepoint(self.mouse()) or i == self.at):
                pygame.draw.rect(scr, (30, 34, 60), r)
            if i == self.at:
                pygame.draw.rect(scr, HOT, r, 1)
            col = DIM if cmd == 'no' else (NEON if cmd.startswith(('take', 'beat', 'board')) else INK)
            for k, line in enumerate(rows):
                scr.blit(f.render(('    ' if k else '') + line, True, col), (16, y))
                y += step
            if cmd != 'no':
                self.hot.append((r, ('cmd', cmd)))
        if lay['above'] or lay['below']:                 # a list too long to show whole says so, and which way the rest is
            more = '%s%s  (mouse wheel or Page Up / Page Down)' % ('%d more above   ' % lay['above'] if lay['above'] else '',
                                                                 '%d more below' % lay['below'] if lay['below'] else '')
            scr.blit(self.small.render(more, True, GOLD), (16, y))
        if netrun.running(st):                                    # 0.1.12: in there they are nodes
            self.text(KEYS_LINE.replace('joined district', 'joined node'), self.small, DIM, 16, H - 17)
        else:
            self.text(KEYS_LINE, self.small, DIM, 16, H - 17)          # AH-23: the browser copy sets its own (web/main.py)
        if self.journal_open or self.life_open or self.said_open:     # 0.1.14: one page at a time, and nothing of the city round its edges
            scr.fill(BG)
            self.rain()
        if self.journal_open:
            self.draw_journal()
        if self.life_open:
            self.draw_life()
        if self.said_open:
            self.draw_said()
        if self.ask:
            ck = self.ask['Check']
            does = [n for n in range(1, 21) if dice.passed(n, ck['Parts'], ck['Dc'])]      # 0.1.17: the number it takes, before the die is rolled
            box = pygame.Rect(150, 486, W - 300, 264)            # over the moves, which wait: the picture above stays in sight
            pygame.draw.rect(scr, (8, 8, 16), box)
            pygame.draw.rect(scr, HOT, box, 2)
            self.text('YOUR ROLL', self.big, HOT, 170, box.y + 12)
            need = 'Only a 20 does it' if does == [20] else '%d or more does it' % does[0]
            self.text(need, self.big, DOES, box.right - 20 - self.big.size(need)[0], box.y + 12)
            self.text('%s, %s: d20 %s against DC %d.' % (ck['Who'], ck['What'], dice.bonus_text(ck['Parts']), ck['Dc']), self.font, INK, 170, box.y + 52)
            self.text('Roll a d20 and tap what it shows, or type it and press Enter:  %s%s' % (self.typed, '_' if (self.t // 15) % 2 else ''), self.font, GOLD, 170, box.y + 82)
            for n in range(1, 21):                               # AH-04: tap what the die shows
                bx, by = 170 + ((n - 1) % 10) * 52, box.y + 120 + ((n - 1) // 10) * 40
                self.button(str(n), bx, by, ('die', n), w=44, edge=DOES if n in does else MISS)
            r = self.button('Let the game roll', 170, box.y + 210, ('die', 0))
            self.text('Enter with nothing typed does the same.' + ('   Esc puts the die away.' if self.window else ''), self.small, DIM, r.right + 16, box.y + 218)

    JOURNAL_ROWS = 24

    def draw_journal(self):
        """J: every entry of this life, the newest at the foot; Up, Down, Page Up, Page Down and the wheel go back through it (0.1.14)."""
        pygame.draw.rect(self.screen, PANEL, (80, 70, W - 160, H - 140))
        pygame.draw.rect(self.screen, GOLD, (80, 70, W - 160, H - 140), 2)
        self.text('THE JOURNAL', self.big, GOLD, 100, 84)
        lines = [l for e in self.st['Journal'] for l in self.wrap(e, self.small, W - 210)]
        self.back_by = max(0, min(self.back_by, len(lines) - self.JOURNAL_ROWS))
        end = len(lines) - self.back_by
        for i, l in enumerate(lines[max(0, end - self.JOURNAL_ROWS):end]):
            self.screen.blit(self.small.render(l, True, INK), (100, 126 + 21 * i))
        more = 'Up and Down (or the wheel) read the rest.   ' if len(lines) > self.JOURNAL_ROWS else ''
        self.text(more + 'J or Esc closes it' + ('' if self.window else ' (in the browser: the Journal button)'), self.small, DIM, 100, H - 96)

    def said_page(self):
        """(font, step, lines) for the page of what was just said: the large writing when it all fits, the small when it doesn't (0.1.15)."""
        for f, step in ((self.font, 26), (self.small, 21)):
            lines = self.said_lines(W - 210, f)
            if 126 + step * len(lines) < H - 100:
                break
        rows = (H - 226) // step                         # 0.1.18: from the top, and Up and Down read the rest; a full Cache lost its first lines
        self.said_by = max(0, min(self.said_by, len(lines) - rows))
        self.said_more = len(lines) > rows
        return f, step, lines[self.said_by:self.said_by + rows]

    def said_lines(self, wide=MAP.w, font=None):
        """The words of the last move, wrapped: [(line, colour)]. A run's map is drawn, so its lines are not among them."""
        return [(l, ROLL if dice.is_roll(m) else INK) for m in netmap.plain(self.said) for l in self.wrap(m, font or self.small, wide)]

    def arrived(self):
        """The last move was a ticket on the Line: the first words of a city open on a page of their own. Five lines never held them."""
        return any('You step off the Line into' in str(m) for m in self.said)

    def draw_said(self):
        """H: everything the last move said, on a page (0.1.12). Stepping off the Line into a new city says eleven lines and five show."""
        s = pygame.Surface((W - 160, H - 140), pygame.SRCALPHA)
        s.fill((8, 8, 16, 255))
        self.screen.blit(s, (80, 70))
        pygame.draw.rect(self.screen, GOLD, (80, 70, W - 160, H - 140), 2)
        self.text(self.st['City']['Name'].upper() if self.arrived() else 'YOUR ECHOES' if self.said and str(self.said[0]).startswith('THE CACHE:') else 'WHAT YOU JUST HEARD', self.big, GOLD, 100, 84)
        f, step, lines = self.said_page()
        for i, (l, col) in enumerate(lines):
            self.screen.blit(f.render(l, True, col), (100, 126 + step * i))
        self.text(('Up and Down (or the wheel) read the rest.   ' if self.said_more else '') + 'Space, H, Esc or a click: go on', self.small, DIM, 100, H - 96)

    def fit_options(self, opts):
        """0.1.8 (GEM-201, NetScraper's GEM-110 catch): lay the options out between the words and the keys line so that none is
        drawn over the keys line. Tries, in order: the big font with five lines of words, the small font with five, four, three
        or two lines of words, the smallest font with two or one. If none fits, the list scrolls (self.opt_top)."""
        bottom = H - 20                                   # the keys line is drawn at H - 17
        n = len(opts)
        tries = [(self.font, 23, 5), (self.small, 21, 5), (self.small, 19, 4), (self.small, 19, 3), (self.small, 18, 2),
                 (self.tiny, 17, 2), (self.tiny, 16, 1)]
        for f, step, msgs in tries:
            if f is self.font and not all(f.size('9  ' + t)[0] < W - 30 for t, _ in opts):
                continue                                  # the big font only when every option is one line
            rows = [self.wrap('%s  %s' % (i + 1 if i < 9 else '-', t), f, W - 40) for i, (t, _) in enumerate(opts)]
            top = MAP.bottom + 13 + 21 * msgs
            if top + step * sum(len(r) for r in rows) <= bottom:
                self.opt_top = 0
                return {'font': f, 'step': step, 'msgs': msgs, 'top': top, 'rows': rows, 'shown': list(range(n)), 'above': 0, 'below': 0}
        f, step, msgs = tries[-1]                          # it scrolls: keep room for the "more" line
        top = MAP.bottom + 13 + 21 * msgs
        rows = [self.wrap('%s  %s' % (i + 1 if i < 9 else '-', t), f, W - 40) for i, (t, _) in enumerate(opts)]
        room = (bottom - top) // step - 1
        self.opt_top = max(0, min(getattr(self, 'opt_top', 0), n - 1))
        shown, used = [], 0
        for i in range(self.opt_top, n):
            if used + len(rows[i]) > room and shown:
                break
            shown.append(i)
            used += len(rows[i])
        while self.opt_top > 0 and used + len(rows[self.opt_top - 1]) <= room and shown[-1] == n - 1:
            self.opt_top -= 1                             # at the end of the list, fill the space back upwards
            shown.insert(0, self.opt_top)
            used += len(rows[self.opt_top])
        return {'font': f, 'step': step, 'msgs': msgs, 'top': top, 'rows': rows, 'shown': shown,
                'above': shown[0], 'below': n - 1 - shown[-1]}

    def scroll(self, by):
        """0.1.8 (GEM-201): scroll a long option list (mouse wheel, Page Up / Page Down)."""
        if self.journal_open or self.life_open:
            self.back_by = max(0, self.back_by - 3 * by)
        elif self.said_open:
            self.said_by += 3 * by
        elif self.st is not None:
            self.opt_top = max(0, getattr(self, 'opt_top', 0) + by)

    def move_on(self, by):
        """Up and Down in the city, as on the pages before it (0.1.15): the next option that can be picked, round the ends, kept in view."""
        opts = game.options(self.st)
        can = [i for i, (_, cmd) in enumerate(opts) if cmd != 'no']
        if not can:
            return
        if self.at in can:
            self.at = can[(can.index(self.at) + by) % len(can)]
        else:
            self.at = can[0] if by > 0 else can[-1]
        for _ in range(len(opts)):
            shown = self.fit_options(opts)['shown']
            if self.at in shown:
                break
            self.opt_top += -1 if self.at < shown[0] else 1

    def do(self, cmd):
        self.at = None
        st = self.st
        if cmd == 'new':
            self.__init__(self.screen)
            self.look_for_lives()
            self.sel = len(self.setup_prompt()[1]) - 1          # a new face was asked for: the cursor starts there
            return
        if cmd == 'life':                                       # 0.1.11: from the ending's page; L or Esc comes back to it
            self.life_open, self.back_by = True, 0
            return
        ck = game.needs_roll(st, cmd) if st['C']['Dice'] == 'mine' else None
        if ck and not self.ask:
            self.ask, self.typed = {'Cmd': cmd, 'Check': ck}, ''
            return
        self.said, self.said_open, self.said_by = list(game.command(st, cmd)), cmd.startswith('gate') or cmd == 'cache', 0      # 0.1.18: a page you asked to read opens as a page
        self.msgs += self.said
        self.msgs = self.msgs[-40:]
        self.after()

    # ------------------------------------------------------------------ in and out
    def draw(self):
        self.t += 1
        self.paint()
        if self.window:
            self.window.show()
        else:
            pygame.display.flip()

    def paint(self):
        self.screen.fill(BG)
        self.hot = []
        if self.st is None:
            self.draw_setup()
        elif self.st['Over'] and not self.journal_open:
            if self.life_open:                                  # one page at a time
                self.rain()
                self.draw_life()
            else:
                self.draw_ending()
        else:
            self.draw_city()
        if self.leaving:
            self.draw_leaving()

    def key(self, ev):
        if pygame.K_KP1 <= ev.key <= pygame.K_KP9 and (ev.unicode or '').isdigit():        # the number pad's keys are the same keys (0.1.14)
            ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1 + ev.key - pygame.K_KP1, unicode=ev.unicode)
        elif ev.key == pygame.K_KP_ENTER:
            ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode=ev.unicode)
        if ev.key == pygame.K_ESCAPE:
            self.go_back()
            return True
        if self.leaving:
            if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_y):
                self.leave()
            elif ev.key == pygame.K_n:
                self.leaving = False
            return True
        if self.st is None:
            self.setup_key(ev)
            return True
        if self.ask:
            if ev.key == pygame.K_RETURN:
                self.answer_die(int(self.typed) if self.typed.isdecimal() else 0)
            elif ev.key == pygame.K_BACKSPACE:
                self.typed = self.typed[:-1]
            elif ev.unicode and ev.unicode.isdecimal() and len(self.typed) < 2:
                self.typed += ev.unicode
            return True
        if (self.journal_open or self.life_open) and ev.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END):
            self.back_by = {pygame.K_UP: self.back_by + 1, pygame.K_DOWN: self.back_by - 1, pygame.K_PAGEUP: self.back_by + self.JOURNAL_ROWS - 1,
                            pygame.K_PAGEDOWN: self.back_by - self.JOURNAL_ROWS + 1, pygame.K_HOME: 10 ** 6, pygame.K_END: 0}[ev.key]
        elif self.said_open and ev.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END):
            self.said_by += {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -18, pygame.K_PAGEDOWN: 18, pygame.K_HOME: -10 ** 6, pygame.K_END: 10 ** 6}[ev.key]
        elif ev.key == pygame.K_j:
            self.back_by = 0
            self.journal_open, self.life_open, self.said_open = not self.journal_open, False, False
        elif ev.key == pygame.K_l:
            self.back_by = 0
            self.life_open, self.journal_open, self.said_open = not self.life_open, False, False
        elif self.said_open and ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
            self.said_open = False
        elif ev.key == pygame.K_h and self.said and not self.st['Over']:                             # 0.1.12: what the last move said, whole
            self.said_open, self.journal_open, self.life_open, self.said_by = not self.said_open, False, False, 0
        elif ev.key in (pygame.K_PAGEDOWN, pygame.K_PAGEUP):   # 0.1.8 (GEM-201): a long option list scrolls
            self.scroll(3 if ev.key == pygame.K_PAGEDOWN else -3)
        elif ev.key in (pygame.K_UP, pygame.K_DOWN) and not (self.life_open or self.said_open or self.st['Over']):
            self.move_on(-1 if ev.key == pygame.K_UP else 1)
        elif ev.key == pygame.K_RETURN and self.at is not None and not (self.journal_open or self.life_open or self.said_open):
            o = game.options(self.st)
            if self.at < len(o):
                self.do(o[self.at][1])
        elif pygame.K_1 <= ev.key <= pygame.K_9 and not (self.journal_open or self.life_open or self.said_open):      # 0.1.11: as clicks do, numbers wait while a page is open
            o = game.options(self.st)
            if ev.key - pygame.K_1 < len(o):
                self.do(o[ev.key - pygame.K_1][1])
        return True

    def answer_die(self, n):
        """The player's own d20 (typed or tapped); 0 or out of range: the game rolls it."""
        if 1 <= n <= 20:
            self.st['Own'].append(n)
        cmd, self.ask, self.typed = self.ask['Cmd'], None, ''
        self.said, self.said_open = list(game.command(self.st, cmd)), cmd.startswith('gate')
        self.said_by = 0
        self.msgs += self.said
        self.after()                                  # GEM-541: a die the move did not roll (the trace ran out first) is put away

    def button(self, label, x, y, what, w=None, edge=None):
        """A drawn button that a click or a tap presses (AH-04: nothing is keyboard-only)."""
        f = self.font
        w = w or f.size(label)[0] + 24
        r = pygame.Rect(x, y, w, 32)
        hover = r.collidepoint(self.mouse())
        pygame.draw.rect(self.screen, (40, 34, 70) if hover else PANEL, r)
        pygame.draw.rect(self.screen, edge or HOT, r, 1)
        t = f.render(label, True, INK)
        self.screen.blit(t, (x + (w - t.get_width()) // 2, y + (32 - t.get_height()) // 2))
        self.hot.append((r, what if isinstance(what, tuple) else ('cmd', what)))
        return r

    def click(self, pos):
        hit = next((what for r, what in reversed(self.hot) if r.collidepoint(pos)), None)
        if self.leaving:                              # GEM-540: only the question's own two buttons
            if hit and hit[0] == 'leave':
                if hit[1]:
                    self.leave()
                else:
                    self.leaving = False
            return
        if self.ask:                                  # AH-04: only the die buttons answer while the roll box is up
            if hit and hit[0] == 'die':
                self.answer_die(hit[1])
            return
        if self.said_open:                            # 0.1.12: any click closes it, so a finger can too
            self.said_open = False
            return
        if self.journal_open or self.life_open:       # clicks wait while a page is open (test_life); its own key or button closes it
            return
        if not hit:
            return
        kind, what = hit
        if kind == 'cmd':
            self.do(what)
        elif kind == 'said':
            self.said_open = True
        elif kind == 'look':
            row, step = what
            self.row = row
            if step:
                self.setup_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT if step < 0 else pygame.K_RIGHT, unicode=''))
            elif self.look_rows()[row] == 'Go':
                self.begin()
        elif kind == 'step':
            self.step_back()
        elif kind == 'six':
            self.own_number(what)
        elif kind == 'name':
            self.setup_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode=''))
        elif kind == 'opt':
            self.sel = what
            self.setup_pick()


def main():
    pygame.init()
    pygame.display.set_caption('Altered Horizon')
    import winicon                              # view/winicon.py: our icon, not the snake
    winicon.put_on('altered.ico')
    import bigscreen                            # the whole screen, with the writing set at its real size (0.1.14)
    window = bigscreen.Window((W, H), os.path.join(SAVES, 'window.txt'), BG)
    v = View(window.canvas)
    v.window = window
    v.shelf = saves.Shelf(SAVES)
    v.look_for_lives()                                      # GEM-540: Go on, when a life is kept here
    clock = pygame.time.Clock()
    while v.running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                v.leave()
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                v.set_screen(window.change())
            elif ev.type == pygame.VIDEORESIZE:
                v.set_screen(window.fit())
            elif ev.type == pygame.KEYDOWN:
                v.key(ev)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                v.click(window.spot(ev.pos))
            elif ev.type == pygame.MOUSEWHEEL:              # 0.1.8 (GEM-201): a long option list scrolls
                v.scroll(-ev.y)
        v.draw()
        clock.tick(30)
    pygame.quit()


def shots(folder, seed=7):
    """Makes a person by the window's own keys, plays to the end, and saves what it saw."""
    os.makedirs(folder, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    v = View(screen, seed)
    n = [0]

    def snap(name):
        v.draw()
        pygame.image.save(screen, os.path.join(folder, '%02d_%s.png' % (n[0], name)))
        n[0] += 1

    def key(k, u=''):
        v.key(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=u))
    K = pygame
    snap('welcome')
    key(K.K_RETURN)
    snap('style')
    key(K.K_RETURN)                      # story
    key(K.K_DOWN)
    snap('dice')
    key(K.K_RETURN)                      # my own dice
    for ch in 'Vex':
        key(K.K_v, ch)
    snap('name')
    key(K.K_RETURN)
    snap('root')
    key(K.K_RETURN)
    snap('roll')
    for _ in range(6):                   # her own six (0.1.16): nothing typed leaves one to the game
        key(K.K_RETURN)
    snap('rolled')
    key(K.K_RETURN)                      # keep them
    key(K.K_DOWN)
    key(K.K_DOWN)
    snap('work')
    key(K.K_RETURN)                      # splicer
    key(K.K_RIGHT)
    key(K.K_RIGHT)
    key(K.K_DOWN)
    key(K.K_DOWN)
    key(K.K_DOWN)
    key(K.K_RIGHT)
    key(K.K_RIGHT)
    key(K.K_RIGHT)
    key(K.K_RIGHT)
    snap('look')
    for _ in range(40):                  # never for ever: 0.1.16 moved the page before this one, and this waited on it
        if v.look_rows()[v.row] == 'Go':
            break
        key(K.K_DOWN)
    else:
        raise SystemExit('shots: this is not the look page')
    key(K.K_RETURN)
    snap('city')
    sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
    import bot
    asked, seen = 0, set()
    for i in range(3000):
        if v.st['Over'] or v.st['Night'] > 40:
            break
        if v.ask:
            if not asked:
                snap('your_roll')
            asked += 1
            key(K.K_1, '1')
            key(K.K_3, '3')
            key(K.K_RETURN)
            continue
        scr0 = v.st['Screen']
        if scr0 not in seen:
            seen.add(scr0)
            snap(scr0)
        cmd = bot.pick(v.st)
        o = [c for _, c in game.options(v.st)]
        key(K.K_1 + o.index(cmd), str(o.index(cmd) + 1))
    key(K.K_j, 'j')
    snap('journal')
    key(K.K_l, 'l')
    snap('life')
    pygame.quit()
    return n[0], v.st['Over'], v.st['Night'], v.st['Creds'], asked


if __name__ == '__main__':
    if '--random-city' in sys.argv:                 # 0.1.9 (Clock, GEM-204 s1): opt in to a seed-picked start city
        game.RANDOM_CITY = True
    if '--shots' in sys.argv:
        print('shots:', shots(sys.argv[sys.argv.index('--shots') + 1]))
    else:
        main()
