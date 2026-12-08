"""dicetray.py - every d20 lands on the screen (Doc, SH2-20; owner 2026-12-02 00:30: "Split Horizon 2 and Starfall need
this too": the dice Ashfall got that night, owner 2026-12-01 23:24 "Graphical dice rolls, we could render a special
colored twenty or could even let them custom that as well, so all of their dice show, can be in a dice window").

The rules do not change and nothing here rolls: the window reads the [ROLL] lines it was going to print anyway and
throws the same numbers as dice into a tray in the corner of the screen.
  - your dice are your colour (Settings: Your dice), everyone else's (a rival, a mugger, a guard, the house) are
    gunmetal; a natural 20 is your crit colour (Settings: A natural 20) and ringed; a natural 1 is cracked
  - under each die: who rolled and the total; green is good for you, red is bad for you
  - they tumble for a moment, land with a rattle (a natural 20 with a sparkle), and the tray slips away after a few
    seconds or at a click

faces() is pure (the tests read it); Tray draws on a Tk canvas."""
import math
import random
import re

DICE = {   # name: (body, ink)
    'Neon cyan': ((40, 200, 230), (6, 20, 30)), 'Magenta': ((230, 50, 200), (30, 4, 30)), 'Chrome': ((190, 196, 206), (20, 24, 30)),
    'Amber': ((255, 176, 0), (30, 18, 0)), 'Toxic': ((124, 255, 79), (10, 30, 6)), 'Blood': ((170, 26, 40), (255, 226, 226)),
    'Midnight': ((40, 44, 90), (200, 220, 255)), 'Bone': ((226, 214, 190), (40, 30, 20)),
}
CRITS = {'Gold': (255, 210, 80), 'White fire': (255, 250, 230), 'Magenta': (255, 60, 220), 'Cyan': (80, 240, 255), 'Toxic': (150, 255, 110)}
THEIRS = ((96, 100, 110), (225, 230, 236))           # anyone not on your side: gunmetal
DEFAULT_DICE, DEFAULT_CRIT = 'Neon cyan', 'Gold'

_LINE = re.compile(r'\[ROLL\] (.+?): d20 (\d+)')
_VS = re.compile(r'= (-?\d+) vs \D*?(\d+)')
_THEM = re.compile(r'^(A|An|The) |\bshoots at\b')


def faces(lines):
    """[(by, face, total, dc, mine, good)] for every d20 in these lines. good: the roll went your way (True), against
    you (False), or None when the line has no target to say."""
    out = []
    for line in lines or []:
        m = _LINE.search(str(line))
        if not m:
            continue
        by, face = m.group(1).strip(), int(m.group(2))
        v = _VS.search(str(line))
        total, dc = (int(v.group(1)), int(v.group(2))) if v else (None, None)
        mine = not _THEM.search(by) or by.startswith('You')
        passed = None
        if face == 20:
            passed = True
        elif face == 1:
            passed = False
        elif dc is not None:
            passed = total >= dc
        out.append((by, face, total, dc, mine, None if passed is None else (passed == mine)))
    return out


def short(by):
    """What fits under a die: 'RustKey vs Clay Tile' -> 'RustKey'; 'A rival on the same job tonight' -> 'A rival'."""
    by = re.split(r' vs | fires at | shoots at | for traps|, | \(|: ', by)[0]
    words = by.split()
    if words and words[0] in ('A', 'An', 'The') and len(words) > 1:
        by = ' '.join(words[:2])
    return by if len(by) <= 13 else by[:12] + '.'


ROLLS = re.compile(r'\b\d+%( to hit)?\)')


def rolls(label):
    """SH2-25: does this move's label carry the odds of a d20 roll ("(DC 12, 55%)", "(40%)", "(2 AP, 60% to hit)")?
    Only then can the die wait for a click (Settings: Roll my own dice)."""
    return bool(ROLLS.search(str(label or '')))


def colours(settings):
    body, ink = DICE.get((settings or {}).get('dice_set'), DICE[DEFAULT_DICE])
    return body, ink, CRITS.get((settings or {}).get('dice_crit'), CRITS[DEFAULT_CRIT])


def hexc(c):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v))) for v in c)


def draw_d20(cv, x, y, r, face, body, ink, crit, tag=()):
    """A d20 seen face on: the hexagon outline, the front triangle, the number. Natural 20: crit colour and a ring;
    natural 1: a darker body and a crack."""
    pts = []
    for k in range(6):
        a = math.radians(90 + 60 * k)
        pts += [x + r * math.cos(a), y - r * math.sin(a)]
    fill = crit if face == 20 else (tuple(v * 0.45 for v in body) if face == 1 else body)
    edge = tuple(v * 0.55 for v in (crit if face == 20 else body))
    if face == 20:
        cv.create_oval(x - r - 7, y - r - 7, x + r + 7, y + r + 7, outline=hexc(crit), width=2, tags=tag)
        cv.create_oval(x - r - 11, y - r - 11, x + r + 11, y + r + 11, outline=hexc(tuple(v * 0.5 for v in crit)), width=1, tags=tag)
    cv.create_polygon(*pts, fill=hexc(fill), outline=hexc(edge), width=2, tags=tag)
    tri = [x, y - r * 0.82, x - r * 0.72, y + r * 0.42, x + r * 0.72, y + r * 0.42]
    cv.create_polygon(*tri, fill='', outline=hexc(edge), tags=tag)
    for k, idx in enumerate((0, 4, 8)):
        cv.create_line(tri[2 * k], tri[2 * k + 1], pts[idx], pts[idx + 1], fill=hexc(edge), tags=tag)
    cv.create_text(x, y + 1, text=str(face), fill=hexc((20, 14, 6) if face == 20 else ink), font=('Consolas', max(8, int(r * 0.55)), 'bold'), tags=tag)
    if face == 1:
        cv.create_line(x - r * 0.5, y - r * 0.6, x - r * 0.1, y, x + r * 0.3, y + r * 0.6, fill='#0a0a0a', width=2, tags=tag)


class Tray(object):
    """The dice window in the corner. show(rolls) throws them; it hides itself after `stay` ms or at a click."""
    W_EACH, H = 96, 92

    def __init__(self, root, tk, settings, sfx=None, font=None):
        self.root, self.tk, self.settings, self.sfx = root, tk, settings, sfx or (lambda name: None)
        self.font = font or (lambda n: ('Consolas', n))
        self.cv = None
        self.gen = 0
        self.stay = 6500

    def _canvas(self, n):
        if self.cv is None or not self.cv.winfo_exists():
            self.cv = self.tk.Canvas(self.root, bg='#06080e', highlightthickness=1, highlightbackground='#28E0FF', bd=0, cursor='hand2')
            self.cv.bind('<Button-1>', lambda e: self.hide())
        self.cv.configure(width=self.W_EACH * n + 16, height=self.H)
        self.cv.place(relx=1.0, rely=1.0, x=-14, y=-52, anchor='se')
        self.tk.Misc.tkraise(self.cv)            # a Canvas's own lift() raises its items, not the widget
        return self.cv

    def wait(self, who, go, cancel):
        """SH2-25, roll my own dice: one die glows in the tray until it is clicked (or Space); Esc puts it down.
        The numbers are still the game's: the click only says when."""
        cv = self._canvas(3)
        self.gen += 1
        gen = self.gen
        body, ink, crit = colours(self.settings)
        cv.delete('all')
        cv.create_text(8, 8, anchor='nw', text='YOUR ROLL', fill='#28E0FF', font=self.font(8))
        draw_d20(cv, 50, 52, 21, 20, body, ink, crit, tag=('die',))
        cv.create_text(92, 36, anchor='w', text='%s: click the die' % (short(who) or 'You'), fill='#FFC56A', font=self.font(9))
        cv.create_text(92, 56, anchor='w', text='Space rolls, Esc puts it down', fill='#9aa4b4', font=self.font(8))
        done = []

        def fire(fn):
            if done or gen != self.gen:
                return 'break'
            done.append(1)
            self.cv.bind('<Button-1>', lambda e: self.hide())
            self.hide()
            fn()
            return 'break'
        cv.bind('<Button-1>', lambda e: fire(go))
        cv.bind('<space>', lambda e: fire(go))
        cv.bind('<Escape>', lambda e: fire(cancel))
        cv.focus_set()

        def pulse(k=0):
            if done or gen != self.gen or not cv.winfo_exists():
                return
            cv.move('die', 0, -2 if k % 2 == 0 else 2)
            self.root.after(260, lambda: pulse(k + 1))
        pulse()

    def hide(self):
        self.gen += 1
        if self.cv is not None and self.cv.winfo_exists():
            self.cv.place_forget()

    def show(self, rolls):
        rolls = list(rolls)[-5:]
        if not rolls:
            return
        cv = self._canvas(len(rolls))
        cv.bind('<Button-1>', lambda e: self.hide())     # a die left waiting (SH2-25) gives the tray back to the throws
        cv.unbind('<space>')
        cv.unbind('<Escape>')
        self.gen += 1
        gen = self.gen
        body, ink, crit = colours(self.settings)
        tumble = random.Random()            # the tumble is only a picture; the numbers are the game's
        xs = [16 + self.W_EACH // 2 + i * self.W_EACH - 8 for i in range(len(rolls))]

        def frame(k):
            if gen != self.gen or not cv.winfo_exists():
                return
            cv.delete('all')
            cv.create_text(8, 8, anchor='nw', text='DICE', fill='#28E0FF', font=self.font(8))
            for x, (by, face, total, dc, mine, good) in zip(xs, rolls):
                b, i = (body, ink) if mine else THEIRS
                settled = k >= 7
                y = 40 + (0 if settled else tumble.randint(-5, 5))
                draw_d20(cv, x + (0 if settled else tumble.randint(-3, 3)), y, 23, face if settled else tumble.randint(2, 19), b, i, crit)
                if settled:
                    col = '#7CFF4F' if good else ('#FF4040' if good is False else '#9aa4b4')
                    label = short(by) + ('  %d' % total if total is not None else '')
                    cv.create_text(x, 78, text=label, fill=col, font=self.font(8))
            if k == 7:
                self.sfx('crit' if any(r[1] == 20 for r in rolls) else 'dice')
            if k < 7:
                self.root.after(50, lambda: frame(k + 1))
            else:
                self.root.after(self.stay, lambda: gen == self.gen and self.hide())
        frame(0)
