"""board.py - the fight grid (Doc, frame 0.0.1). From Netrunner's K5 design and Gandor's rulings:

  - Boards are at most seven squares wide; tap only; every tap is also a sentence (the reader reads lines).
  - Distance on the grid is counted the 5.2 way: diagonals count as one square.
  - No flanking (K5 ruling 5).
  - Zero hit points is DOWN, never dead by dice; no death saves (K5 ruling 1, bible 4.8). At the fight's end the party
    carries the fallen.
  - Squares inside a lamp's reach are lit (lamps.py).
  - Stances (K5 ruling 4): hold the line, guard <ally>, skirmish, stand back, mend, bear the light.
"""
MAX_WIDTH = 7
STANCES = ('hold the line', 'guard', 'skirmish', 'stand back', 'mend', 'bear the light')


class Board(object):
    def __init__(self, width, height, lamps=()):
        if not 1 <= width <= MAX_WIDTH:
            raise ValueError('a board is at most %d squares wide' % MAX_WIDTH)
        self.w, self.h = width, height
        self.lamps = list(lamps)          # [(x, y, reach in squares)]
        self.tokens = {}                  # id -> {'X', 'Y', 'Side': 'party'|'foe', 'Hp', 'Down': False, ...}

    def lit(self, x, y):
        return any(max(abs(x - lx), abs(y - ly)) <= r for lx, ly, r in self.lamps)

    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    @staticmethod
    def distance(a, b):
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

    def place(self, tid, x, y, **kw):
        if not self.inside(x, y) or self.at(x, y):
            raise ValueError('square %d,%d is not free' % (x, y))
        tok = {'X': x, 'Y': y, 'Down': False}
        tok.update(kw)
        self.tokens[tid] = tok
        return tok

    still = False                         # 0.18.0: whoever moves now cannot: every free square reads as taken

    def at(self, x, y):
        return next((t for t, v in self.tokens.items() if v['X'] == x and v['Y'] == y and not v['Down']), 'nobody' if self.still else None)

    def move(self, tid, x, y, speed=6):
        t = self.tokens[tid]
        if t['Down'] or not self.inside(x, y) or self.at(x, y) or self.distance((t['X'], t['Y']), (x, y)) > speed:
            return False
        t['X'], t['Y'] = x, y
        return True

    def hurt(self, tid, amount):
        """Damage; at 0 a hero (or a foe) is down. Returns True if this blow put them down."""
        t = self.tokens[tid]
        t['Hp'] = max(0, t['Hp'] - int(amount))
        if t['Hp'] == 0 and not t['Down']:
            t['Down'] = True
            return True
        return False

    def sentence(self, tid):
        """Every tap is also a sentence: where someone stands, said aloud."""
        t = self.tokens[tid]
        return '%s stands %s, %s.' % (t.get('Name', tid), 'in the light' if self.lit(t['X'], t['Y']) else 'in the dark',
                                      'down' if t['Down'] else '%d hit points' % t.get('Hp', 0))
