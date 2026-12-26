"""fight.py - the grid fight on a 7-wide board (Doc, NL 0.2; NetRunner's K5 design, Gandor's K5 rulings and his 12-02
09:54 LIGHT-THE-LAMP ruling; the board and the foes from Shakespeare's FIGHT block in the chapter file).

What is played, as ruled:
  - Boards at most seven wide (board.py); 5.2 distance (diagonals count one); no flanking; every roll shown.
  - Initiative d20 + DEX each; the party first if the chapter's flag says they saw it coming (fight-first-turn).
  - A hero's turn: move up to their speed (slow ground costs two), then one action: attack, or LIGHT THE LAMP when next
    to it ("Light the lamp: it will take a memory. [choose which]"), or wait. A monster is a player the engine plays.
  - Zero hit points is DOWN, never dead; no death saves (K5 1).
  - The dark (K5 2): +1 to the tally for each hero turn begun in the dark, +3 when a hero goes down in the dark; the
    owed dead attack OUT of the dark with advantage. At the end the dark takes one journal line per three points,
    rounded up, unchosen and unshown. Lit squares stop the tally for heroes in them.
  - The hand-lamp lights its bearer's square and the eight round it (K6 2.2). When the great lamp is lit every square
    within two of it is lit, and the owed dead in the light stop, remember something, and walk away: the fight ends,
    driven off, as fully won as by swords (Gandor 09:54).
  - The fourth owed dead joins on round 3 if the lamp is still out.
Every number marked [CHECK] is mine until Dexter and Gandor rule the record (the chapter says "about a match for one
level-1 hero each").
  - One class ability each, once a fight (0.16.0, Gandor 12-23): powers.py.
NOT YET: burning a memory to reroll (K5 3), stances (the ready party has theirs, unused), reactions, more spells.
"""
import re

from . import blows, board as board_mod, dice, gifts, growth, lamps, powers, rng, rules

SPEED = 6                                          # 30 feet in 5-foot squares (5.2)
# 0.16.0 (Gandor 12-23: "the foes' hit points go up, not the abilities down"): every foe has three tenths more than it had, so that a company with its class
# abilities comes out of each fight as hurt as one without them used to; the Third Gate's and the undercroft's one or two tenths. Counted in all fifteen fights.
def said(turn, lines, who, n):
    """0.18.4: one of several ways to say who comes, by the round, so that a fight does not say it five times. Each is a pair: for one, for more."""
    return lines[turn % len(lines)][n != 1].replace('{who}', who)


def full(kind):
    """0.16.1 (Gandor 12-23 02:29): on Story-heavy the foes keep the hit points they had before there were class abilities, so nobody has to learn a key to see the story."""
    return kind.get('Was', kind['Hp']) if rules.STYLE == 'story' else int(round(kind['Hp'] * late(kind)[0]))


# 0.18.1 (Gandor 12-23 06:21): what heroes get at levels 4 to 12 made every fight from chapter 5 on easy. The foes of those chapters have more hit points, and hit
# more often and harder; not hit points alone, "which makes long fights, not hard ones". Chapters 1 to 4 and Story-heavy are as they were.
# 'Late': (hit points times this, this much more to hit, this much more damage). Counted with three companies of all twelve classes; Gandor's marks, in the thick of
# it: the Third Gate and the Sixth Door 65 to 75 won in a hundred, the Eighth 93 to 97 with about one fall a fight, the others above 95. RING_MASTER: with the
# ring's own share on Master the Eighth was won 56 times in a hundred; with this one 84.
# 0.18.2 (Gandor 12-23 08:31): the Sixth Door: three times their hit points, one damage more, and a push goes three squares. Won in 180 fights a line: by blows only 91, by
# everybody pushing 65, by pushing out whoever stands near enough to the door and striking the rest 98; on Master 83, 63 and 94.
LATE, GATE, DOOR, RING, RING_MASTER = (1.4, 2, 2), (1.6, 2, 2), (3.0, 2, 3), (1.6, 1, 3), (1.4, 1, 2)


def late(kind):
    a = kind.get('Late') if rules.STYLE != 'story' else None
    return (RING_MASTER if a is RING and rules.STYLE == 'master' else a) or (1, 0, 0)


def atk(kind):
    return kind['Atk'] + late(kind)[1]


def dmg(kind):
    n, d, plus = kind['Dmg']
    return n, d, plus + late(kind)[2]


FOE = {'Hp': 12, 'Was': 9, 'Ac': 11, 'Atk': 3, 'Dmg': (1, 6, 1), 'Speed': 5, 'Dex': 0}      # [CHECK] Dexter/Gandor: one owed dead   ; 0.16.0: HP was 9
GUARDIAN = {'Hp': 52, 'Was': 40, 'Ac': 13, 'Atk': 5, 'Dmg': (2, 6, 3), 'Attacks': 1, 'Speed': 5, 'Dex': 0, 'Owed': True}   # Gandor K14 addendum: one attack (the board's own measure)   ; 0.16.0: HP was 40
RAT = {'Hp': 9, 'Was': 7, 'Ac': 12, 'Atk': 4, 'Dmg': (1, 4, 2), 'Attacks': 1, 'Speed': 6, 'Dex': 2, 'Owed': False}        # SRD giant rat (K14 s3)   ; 0.16.0: HP was 7
OWED = ('the shepherd', 'the woman in the wedding dress', 'the schoolmaster with the slate', 'the one out of the dark')
EXTRA_ATTACK = ('Fighter', 'Paladin', 'Ranger', 'Barbarian', 'Monk')     # NL-99 (Gandor 12-09): SRD 5.2, two attacks from level 5
CANTRIP = ('Wizard', 'Sorcerer', 'Warlock', 'Druid')                    # NL-99: their kit attack is a cantrip (dice x2 at 5, x3 at 11, x4 at 17)
KIT = {   # [CHECK] the ready party's one attack each and armour, the 5.2 starting kits in short
    'Fighter': {'Ac': 16, 'Attack': ('longsword', 'STR', 1, 8, 1)},
    'Cleric': {'Ac': 16, 'Attack': ('mace', 'STR', 1, 6, 1)},
    'Rogue': {'Ac': 14, 'Attack': ('shortbow', 'DEX', 1, 6, 8)},
    'Wizard': {'Ac': 12, 'Attack': ('fire bolt', 'INT', 1, 10, 8)},
    # NL 0.3.0: the other eight classes, so a hero you make can fight  [CHECK] Gandor
    'Barbarian': {'Ac': 14, 'Attack': ('greataxe', 'STR', 1, 12, 1)},
    'Bard': {'Ac': 13, 'Attack': ('rapier', 'DEX', 1, 8, 1)},
    'Druid': {'Ac': 13, 'Attack': ('thorn lash', 'WIS', 1, 8, 6)},
    'Monk': {'Ac': 14, 'Attack': ('open hand', 'DEX', 1, 6, 1)},
    'Paladin': {'Ac': 18, 'Attack': ('longsword', 'STR', 1, 8, 1)},
    'Ranger': {'Ac': 14, 'Attack': ('longbow', 'DEX', 1, 8, 8)},
    'Sorcerer': {'Ac': 12, 'Attack': ('fire bolt', 'CHA', 1, 10, 8)},
    'Warlock': {'Ac': 12, 'Attack': ('cold blast', 'CHA', 1, 10, 8)},
}


def parse_foes(text, fight_id):
    """Gandor 12-15 BAD 2: a FIGHT block may name its own owed dead: 'Foes named: a; b; c; d' (the fourth is the one out of the dark)."""
    i = text.index('## FIGHT %s' % fight_id)
    m = re.search(r'^\s*Foes named:\s*(.+)$', text[i:i + 2000], re.M)
    return [n.strip() for n in m.group(1).split(';') if n.strip()] if m else None


def parse_rows(text, fight_id):
    """The FIGHT block's Rows, from the chapter file."""
    i = text.index('## FIGHT %s' % fight_id)
    return re.findall(r'^\s+"([^"]{1,7})"\s*$', text[i:i + 1500], re.M)[:7]


class Fight(powers.Powers, gifts.Gifts):
    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        return ('Tear the cloth from the lamp (stand next to it), or put the duns down.' if self.flicker else
                'Light the lamp, or put the owed dead down.' if self.lamp else
                'Say the lamp\'s words from a lit square, or put the king\'s servant down.' if self.words else
                'Put the rats down.' if any(' rat' in k for k in self.b.tokens) else 'Put %s down.' % next((k for k, t in self.b.tokens.items() if t['Side'] == 'foe'), 'the owed dead'))

    def __init__(self, heroes, rows, first=False, fewer=False, bearer=None, foes=None, fourth=True, oil=False, foe_first=False, flicker=False, stats=None, words=False, lit_squares='', owed=None):
        self.rows = rows
        self.b = board_mod.Board(len(rows[0]), len(rows))
        self.lamp = next(((x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'L'), None)   # NL 0.4.0: the cellar has no great lamp
        self.oil = bool(oil)                       # K10: lamp-oil, the hand-lamp lights two squares round its bearer, one fight
        self.lamp_lit = False
        self.stats = stats or FOE                  # NL-68 (K14): a foe's own numbers (the guardian, the rats); FOE otherwise
        self.words = bool(words)                   # K14 s3: the lamp words from a lit square, no price, and he steps aside
        self.lit_tiles = {(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if lit_squares and c in lit_squares}
        self.flicker = bool(flicker) and bool(self.lamp)   # K13 (ch03): a HALF-WRAPPED lamp: lit or dark by a d6 each round
        self.steady = False                        # K7 s1 / K13: the cloth torn away; the lamp burns steady, at no price
        self.tally = lamps.DarkCount()
        self.round = 1
        self.log = []
        self.spent = []                            # who has used their class ability in this fight (powers.py)
        self.once, self.cut, self.after = set(), [], []      # gifts.py: what was done once this turn; which bard has cut a foe short; lines that follow the blow
        self.breathed, self.landed = None, False
        self.touched = None                        # Lay on Hands: ((who, round), whom): one friend a turn
        self.over = None                           # 'won' | 'driven-off' | 'lost'
        self.price_owed = False                    # the lamp was lit: a memory is owed (paid in scene 11)
        self.heroes = heroes
        self.bearer = bearer or heroes[-1]['Name']
        ps = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'P']
        es = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'E']
        spots = ps + [(x + 1, y) for x, y in ps]
        ok = lambda q: 0 <= q[1] < len(rows) and 0 <= q[0] < len(rows[0]) and rows[q[1]][q[0]] not in '#L~E'
        for n, q in enumerate(spots):                          # NL-75 (Dexter): a spill square in a wall moves to the nearest open one
            if not ok(q):
                x, y = ps[n - len(ps)] if n >= len(ps) else q
                spots[n] = next((r for r in ((x - 1, y), (x, y - 1), (x + 1, y - 1), (x - 1, y - 1), (x, y + 1)) if ok(r) and r not in spots), q)
        for i, h in enumerate(heroes):
            kit = KIT.get(h['Class'], KIT['Fighter'])
            x, y = spots[i]
            self.b.place(h['Name'], x, y, Side='party', Name=h['Name'], Hp=max(0, h['Hp']), Max=h['MaxHp'], Ac=growth.ac(h, kit['Ac']),
                         Attack=kit['Attack'], Hero=h, Dex=rules.mod(h['Abilities']['DEX']), Alert=rules.proficiency(h['Level']) if 'Alert' in growth.feats(h) else 0)
        cast = (list(owed) + list(OWED[len(owed):]))[:4] if owed else list(OWED)   # BAD 2: the weir's own dead; same count, same numbers
        self.fourth_name = cast[3]
        names = list(foes) if foes else cast[:3]
        if fewer and not foes:
            names.remove(cast[1])
        for n, (x, y) in zip(names, es):
            self.b.place(n, x, y, Side='foe', Name=n, Hp=full(self.stats), Max=full(self.stats), Ac=self.stats['Ac'], Owed=self.stats.get('Owed', True), Dex=self.stats['Dex'])
        self.fourth_waiting = bool(fourth) and not foes        # K10: no fourth on the green if his watch was kept or he was fought
        self.foe_first = bool(foe_first)
        if self.flicker:
            self._flick()
        self.order = self._initiative(first)
        self.turn = 0
        self.moved = 0
        self.acted = False
        self._begin_turn()

    def company(self):
        """Viggo's four, by names no hero has: a hero called Mina keeps her square (GEM-522)."""
        return [n + OF_THE_COMPANY if n in self.b.tokens else n for n in COMPANY]

    def goal_squares(self):
        """0.15.9 (hand-play: "the bank end", and nothing on the board said which end): the squares the goal line speaks of."""
        if type(self) is Fight and self.lamp and not self.over and (self.flicker and not getattr(self, 'steady', False) or not self.flicker and not self.lamp_lit):
            return [(x, y) for y in range(self.b.h) for x in range(self.b.w) if self.walkable(x, y) and board_mod.Board.distance((x, y), self.lamp) <= 1]     # beside the lamp
        return []

    # ------------------------------------------------------------------ reading the board
    def walkable(self, x, y):
        return self.b.inside(x, y) and self.rows[y][x] not in '#L'

    def cost(self, x, y):
        return 2 if self.rows[y][x] == '~' else 1

    def lit(self, x, y):
        if (x, y) in getattr(self, 'lit_tiles', ()):
            return True
        if self.lamp and self.lamp_lit and board_mod.Board.distance((x, y), self.lamp) <= 2:
            return True
        t = self.b.tokens.get(self.bearer)
        return bool(t and not t['Down'] and board_mod.Board.distance((x, y), (t['X'], t['Y'])) <= (2 if self.oil else 1))

    def went_down(self):
        """The heroes who went down at any point in this fight."""
        return [k for k, t in self.b.tokens.items() if t['Side'] == 'party' and (t['Down'] or t.get('WentDown'))]

    def standing(self, side):
        return [k for k, t in self.b.tokens.items() if t['Side'] == side and not t['Down']]

    def current(self):
        # NL-104 (NetRunner): a fight that ends between rounds (the ford's 'bank') leaves turn past the order; nobody's turn then
        return self.order[self.turn] if self.order and 0 <= self.turn < len(self.order) else None

    def tok(self, k):
        return self.b.tokens[k]

    def hero_turn(self):
        c = self.current()
        return c is not None and self.tok(c)['Side'] == 'party' and not self.over

    # ------------------------------------------------------------------ the turn
    def _initiative(self, first):
        rolls = []
        for k, t in self.b.tokens.items():
            r = rng.randint(1, 20)
            two = getattr(self, 'ready', False) and t['Side'] == 'party'
            if two:                                              # 0.15.5: "over the rail together, ready" (ch06): the better of two (asked of Gandor)
                a, b = r, rng.randint(1, 20)
                r = max(a, b)
            quick = t.get('Alert', 0)
            rolls.append((r + t.get('Dex', 0) + quick + (100 if first and t['Side'] == 'party' else 0) + (100 if getattr(self, 'foe_first', False) and t['Side'] == 'foe' else 0), k))
            if two:
                self.log.append('[ROLL] %s is ready: d20 %d and %d, the better kept.' % (t['Name'], a, b))
            self.log.append('[ROLL] %s, initiative: d20 %d %+d DEX%s = %d' % (t['Name'], r, t.get('Dex', 0), ' %+d alert' % quick if quick else '', r + t.get('Dex', 0) + quick))
        if first:
            self.log.append(first if isinstance(first, str) else 'Your four saw them first, and act before the owed dead.')      # 0.15.11: who saw whom, and a run is not a watch
        return [k for _, k in sorted(rolls, reverse=True)]

    def _begin_turn(self):
        while not self.over:
            k = self.current()
            t = self.tok(k)
            if t['Down']:
                self._advance(skip_begin=True)
                continue
            self.moved, self.acted = 0, False
            if t['Side'] == 'party':
                if getattr(self, 'speaking', None) == k:          # Gandor 10:29: the glass catches at the start of the
                    self.speaking = None                          # speaker's next turn, if nobody struck them in between
                    if self.lamp and board_mod.Board.distance((t['X'], t['Y']), self.lamp) <= 1:
                        self._catch(k)
                        return
                lit = self.lit(t['X'], t['Y'])
                self.tally.turn_begins(lit)
                by_hand = lit and getattr(self, 'wrapped', False)       # NL-116: "The Eighth is DARK" then "in the light" (Gandor): say whose light
                self.log.append('%s\'s turn, %s.' % (t['Name'], ('in the hand-lamp\'s light' if by_hand else 'in the light') if lit else 'in the dark (the dark counts it)'))
                return
            self.b.still = t['Side'] == 'foe' and self.rooted(k)      # 0.18.0: held, or getting up: it strikes, and does not walk
            self._foe_turn(k)
            self.b.still = False
            if self.over:
                return
            self._advance(skip_begin=True)

    def _advance(self, skip_begin=False):
        self.turn += 1
        if self.turn >= len(self.order):
            self.turn = 0
            self.round += 1
            self.log.append('-- Round %d --' % self.round)
            if self.flicker and not self.steady:
                self._flick()
            if self.round == 3 and self.fourth_waiting and not self.lamp_lit:
                self._fourth()
        if not skip_begin:
            self._begin_turn()

    def _flick(self):
        """K13 s3: at the start of each round, a d6, shown: 4-6 the squares within two of the lamp are lit this round; 1-3 dark."""
        r = rng.randint(1, 6)
        self.lamp_lit = r >= 4
        self.log.append('[ROLL] The half-wrapped lamp flickers: d6 %d. %s' % (r, 'It is LIT this round.' if self.lamp_lit else 'It is DARK this round.'))

    def _fourth(self):
        self.fourth_waiting = False
        free = [(x, 6) for x in range(7) if self.walkable(x, 6) and not self.b.at(x, 6)] + \
               [(6, y) for y in range(7) if self.walkable(6, y) and not self.b.at(6, y)]
        if free:
            x, y = free[0]
            n = getattr(self, 'fourth_name', OWED[3])
            self.b.place(n, x, y, Side='foe', Name=n, Hp=full(FOE), Max=full(FOE), Ac=FOE['Ac'], Owed=True, Dex=0)
            self.order.append(n)
            self.log.append('Out of the dark, a fourth: it was waiting for the lamp to stay out.')

    def end_turn(self):
        if self.hero_turn():
            self._advance()
        return self._drain()

    # ------------------------------------------------------------------ a hero's moves
    def step(self, dx, dy):
        if not self.hero_turn():
            return []
        k = self.current()
        t = self.tok(k)
        to = self._landing(t['X'], t['Y'], dx, dy)
        if not to:
            return ['%s cannot go that way.' % t['Name']]
        nx, ny, c = to
        if self.moved + c > SPEED:
            return ['%s has no movement left this turn.' % t['Name']]
        t['X'], t['Y'] = nx, ny
        self.moved += c
        return []

    # A square at a slant costs the same as a straight one, in 5.2 and for the dead here; the bots that measured every fight always walked so.
    WAYS = ((0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (1, 1), (-1, 1), (-1, -1))
    THROUGH = True                                          # 5.2: you may move through a friend's space, and not stop there (0.15.8)

    def _landing(self, x, y, dx, dy):
        """Where a step that way ends, and its cost: the next square, or the first empty one behind the friends in the way. None if there is none."""
        c = 0
        while True:
            x, y = x + dx, y + dy
            if not self.walkable(x, y):
                return None
            c += self.cost(x, y)
            who = self.b.at(x, y)
            if not who:
                return x, y, c
            if not self.THROUGH or self.tok(who)['Side'] == 'foe':
                return None

    def path(self, x, y):
        """The fight by mouse (Doc 16:02, NetRunner): the steps, as (dx, dy), from the hero whose turn it is to an empty
        square, by the cheapest way round walls, tokens and the lamp. [] if there is no way or it is not a hero's turn.
        The steps are the arrow keys' steps: step() still counts the cost and stops her when her movement is spent."""
        if not self.hero_turn() or not self.walkable(x, y) or self.b.at(x, y):
            return []
        t = self.tok(self.current())
        start = (t['X'], t['Y'])
        best, came, todo = {start: 0}, {start: None}, [start]
        while todo:
            todo.sort(key=lambda p: best[p])
            at = todo.pop(0)
            if at == (x, y):
                break
            for dx, dy in self.WAYS:
                land = self._landing(at[0], at[1], dx, dy)
                if not land:
                    continue
                to, c = land[:2], best[at] + land[2]
                if to not in best or c < best[to]:
                    best[to], came[to] = c, (at, (dx, dy))
                    if to not in todo:
                        todo.append(to)
        if (x, y) not in came or came[(x, y)] is None:
            return []
        steps, at = [], (x, y)
        while came[at] is not None:
            at, d = came[at]
            steps.append(d)
        return steps[::-1]

    def far(self, x, y):
        """What walking to that square costs the hero whose turn it is, or None if there is no way (0.15.8)."""
        steps = self.path(x, y)
        if not steps:
            return None
        t, n = self.tok(self.current()), 0
        at = (t['X'], t['Y'])
        for dx, dy in steps:
            land = self._landing(at[0], at[1], dx, dy)
            at, n = land[:2], n + land[2]
        return n

    def reach(self):
        """The empty squares the hero whose turn it is can still get to this turn (0.15.8), by the arrow keys' steps."""
        if not self.hero_turn():
            return set()
        t = self.tok(self.current())
        best, todo = {(t['X'], t['Y']): self.moved}, [(t['X'], t['Y'])]
        while todo:
            at = todo.pop(0)
            for dx, dy in self.WAYS:
                land = self._landing(at[0], at[1], dx, dy)
                if not land:
                    continue
                to, c = land[:2], best[at] + land[2]
                if c <= SPEED and c < best.get(to, 99):
                    best[to] = c
                    todo.append(to)
        return set(best) - {(t['X'], t['Y'])}

    # ------------------------------------------------------------------ walls (0.15.8)
    HIDES = '#'                                             # a wall hides what is behind it; a lamp, a table and a shelf do not

    def sees(self, a, b):
        """Whether anything can fly from square a to square b: one clear line is enough, from the middle or a corner of one
        to the middle of the other, so if one sees the other, the other sees them. Two squares side by side always see each other."""
        return board_mod.Board.distance(a, b) <= 1 or self._line(a, b) or self._line(b, a)

    def _line(self, a, b):
        ends = [(0.0, 0.0), (-.4, -.4), (.4, -.4), (-.4, .4), (.4, .4)]
        n = 24 * board_mod.Board.distance(a, b)
        for ox, oy in ends:
            x0, y0 = a[0] + ox, a[1] + oy
            for i in range(1, n):
                q = (int(round(x0 + (b[0] - x0) * i / n)), int(round(y0 + (b[1] - y0) * i / n)))
                if q not in (a, b) and self.b.inside(*q) and self.rows[q[1]][q[0]] in self.HIDES:
                    break
            else:
                return True
        return False

    def near_enough(self):
        """Foes within the reach of the current hero's weapon, seen or not."""
        if not self.hero_turn():
            return []
        t = self.tok(self.current())
        reach = t['Attack'][4]
        return [k for k in self.standing('foe') if board_mod.Board.distance((t['X'], t['Y']), (self.tok(k)['X'], self.tok(k)['Y'])) <= reach]

    def targets(self):
        """Foes the current hero can hit now: next to them for a melee weapon, in range and in sight for a bow or a bolt."""
        return [k for k in self.near_enough() if self.sees(*[(self.tok(q)['X'], self.tok(q)['Y']) for q in (self.current(), k)])]

    def aim(self, ts):
        """Whom A strikes when nobody was clicked: the weakest in reach."""
        return min(ts, key=lambda f: (self.tok(f)['Hp'], self._near(f)))

    def _near(self, k):
        t, e = self.tok(self.current()), self.tok(k)
        return board_mod.Board.distance((t['X'], t['Y']), (e['X'], e['Y']))

    def walk_up(self, foe=None):
        """0.15.9 (hand-play): (foe, square) to strike from this turn when nobody is in reach yet: a lit square if there is one, then
        the shortest walk. Of all foes, or of the one asked for. None if she can get at nobody."""
        if not self.hero_turn() or self.acted:
            return None
        D, long = board_mod.Board.distance, self.tok(self.current())['Attack'][4]
        best = None
        for sq in self.reach():
            for k in ([foe] if foe else self.standing('foe')):
                at = (self.tok(k)['X'], self.tok(k)['Y'])
                if D(sq, at) <= long and self.sees(sq, at):
                    v = (not self.lit(*sq), self.far(*sq) or 0, self.tok(k)['Hp'], sq[1], sq[0], k)
                    best = min(best, v) if best else v
        return (best[5], (best[4], best[3])) if best else None

    def _walled_off(self, e, goal):
        """Whether going straight at goal, as a foe does, ends against a wall: on an empty board it would never arrive."""
        D, at = board_mod.Board.distance, (e['X'], e['Y'])
        while D(at, goal) > 1:
            to = min([q for q in ((at[0] + dx, at[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)) if q != at and self.walkable(*q)] or [at], key=lambda q: D(q, goal))
            if D(to, goal) >= D(at, goal):
                return True
            at = to
        return False

    def _go_round(self, e, goal, left):
        """The cheapest way round the walls to a square next to goal, as far as left goes. Somebody in the way is gone round as well, if there is a way."""
        D, start = board_mod.Board.distance, (e['X'], e['Y'])
        for through in (False, True):                       # the second time, as if nobody stood there: go as near as the crowd lets it
            best, came, todo, end = {start: 0}, {start: None}, [start], None
            while todo:
                at = min(todo, key=lambda q: (best[q], q))
                todo.remove(at)
                if D(at, goal) <= 1 and (at == start or not self.b.at(*at)):
                    end = at
                    break
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        to = (at[0] + dx, at[1] + dy)
                        if to == at or not self.walkable(*to) or (self.b.at(*to) and not through):
                            continue
                        c = best[at] + self.cost(*to)
                        if c < best.get(to, 10 ** 6):
                            best[to], came[to] = c, at
                            if to not in todo:
                                todo.append(to)
            if end:
                way = []
                while end != start:
                    way.append(end)
                    end = came[end]
                for to in way[::-1]:
                    if left < self.cost(*to) or self.b.at(*to):
                        break
                    left -= self.cost(*to)
                    e['X'], e['Y'] = to
                return

    def can_light(self):
        if getattr(self, 'words', False):                  # K14: the words, from a lit square
            if not self.hero_turn() or self.acted:
                return False
            t = self.tok(self.current())
            return self.lit(t['X'], t['Y'])
        if self.flicker:                                   # K13: tear away the cloth, lit this round or not
            if not self.hero_turn() or self.acted or self.steady:
                return False
            t = self.tok(self.current())
            return board_mod.Board.distance((t['X'], t['Y']), self.lamp) <= 1
        if not self.hero_turn() or self.acted or self.lamp_lit or getattr(self, 'speaking', None):
            return False
        t = self.tok(self.current())
        return bool(self.lamp) and board_mod.Board.distance((t['X'], t['Y']), self.lamp) <= 1 and getattr(self, 'speaking', None) != self.current()      # a thief who has begun the words does not begin them twice

    def attack(self, target=None):
        if not self.hero_turn() or self.acted:
            return []
        ts = self.targets()
        if not ts:
            return ['No clear way to hit anyone: there is a wall between.' if self.near_enough() else 'Nothing in reach.' if self.standing('foe') else 'Nobody is left to strike just now. Space ends the turn.']
        k = self.current()
        t = self.tok(k)
        target = target if target in ts else self.aim(ts)
        e = self.tok(target)
        name, ab, n, d, _ = t['Attack']
        plain = rules.attack_parts(t['Hero'], ab)
        if growth.style(t['Hero']) == 'Archery':                     # 0.18.0
            plain = plain + [(2, 'Archery')]
        if t.get('Sacred'):
            plain = plain + [(t['Sacred'], 'Sacred Weapon')]
        lvl, cls = t['Hero'].get('Level', 1), t['Hero'].get('Class')
        swings = self._swings(t['Hero'])                             # NL-99 (Gandor 12-09, SRD 5.2): Extra Attack at level 5
        if self.breathed == (k, self.round):
            swings -= 1
        flurry = t.get('Armed') == 'Flurry'
        if cls in CANTRIP:                                           # NL-99: a cantrip's dice grow at 5, 11 and 17
            n = n * (1 + (lvl >= 5) + (lvl >= 11) + (lvl >= 17))
        if t.get('Armed') == 'Flurry':
            swings += 1
            t.pop('Armed')
        for i in range(swings):
            if i:
                ts = [f for f in self.targets() if not self.tok(f)['Down']]
                if not ts:
                    break
                e = self.tok(target if target in ts else self.aim(ts))
            parts = self.lent(k, plain)
            self.log += self._swing(t['Name'], name, e, parts, (n, d, rules.mod(t['Hero']['Abilities'][ab])), adv=0)
            e['StruckBy'] = k
            if self.landed:
                self.after_blow(k, e, flurry and i == swings - 1)
            if self.over:
                break
        self.acted = True
        self._check_end()
        if not self.over:
            self._advance()
        return self._drain()

    def light(self):
        """Gandor 09:54 and 10:29 (Dexter's option 1): saying the words takes this hero's whole turn beside the lamp; the
        glass catches at the start of their NEXT turn if nobody struck them in between. The price is paid in scene 11."""
        if not self.can_light():
            return []
        if self.flicker:
            return self.tear()
        if getattr(self, 'words', False):
            k = self.current()
            self.acted = True
            self.lighter = self.tok(k)['Name']
            self.log.append('%s stands in the light and says the words, aloud, and means them: "%s" Nothing is lit. Nothing is asked.' % (self.tok(k)['Name'], lamps.LAMP_WORDS))
            self.steady = self.lamp_lit = True
            self.over = 'driven-off'
            return self._drain()
        k = self.current()
        self.acted = True
        self.speaking = k
        self.log.append('%s puts a hand on the cold stone and begins the words. Keep them off %s.' % (self.tok(k)['Name'], self.tok(k)['Name']))
        if not self.hand_done(k):
            self._advance()
        return self._drain()

    TEAR_DC = 12

    def tear(self):
        """K7 s1 / K13 s3: tear away the cloth: an action, Athletics DC 12. It costs NOTHING: the lamp was never out.
        Success: the lamp burns steady, the duns in its light stop and walk away (chapter 1's rule), the fight's dark is forgiven."""
        k = self.current()
        t = self.tok(k)
        self.acted = True
        parts = self.lent(t['Name'], rules.skill_parts(t['Hero'], 'Athletics'))
        roll = self._d20(t['Name'], 'Athletics, tearing the cloth from the lamp', parts, self.TEAR_DC)
        self.log += dice.check_lines('%s, tearing the cloth from the lamp (Athletics)' % t['Name'], roll, parts, self.TEAR_DC)
        if dice.passed(roll, parts, self.TEAR_DC):
            self.steady = self.lamp_lit = True
            self.lighter = t['Name']
            self.log.append('The grey cloth comes away in %s\'s hands. The lamp burns steady. It was never out, and it asks nothing.' % t['Name'])
            if self.standing('foe'):
                self.log.append('The duns in the light lower their candles, and walk back the way they came.')
            self.over = 'driven-off'
            return self._drain()
        self.log.append('The cloth holds. The light stutters on.')
        if not self.hand_done(k):
            self._advance()
        return self._drain()

    def _catch(self, k):
        self.lamp_lit = True
        self.price_owed = True
        self.lighter = self.tok(k)['Name']
        self.log.append('%s finishes the words: "%s" The glass catches.' % (self.tok(k)['Name'], lamps.LAMP_WORDS))
        gone = [f for f in self.standing('foe') if self.lit(self.tok(f)['X'], self.tok(f)['Y'])]
        if gone or self.standing('foe'):
            self.log.append('The owed dead in the light stop. Each of them remembers something, and walks away into the dark.')
        self.over = 'driven-off'

    # ------------------------------------------------------------------ the owed dead
    def _foe_turn(self, k):
        e = self.tok(k)
        heroes = self.standing('party')
        if not heroes:
            return
        if self.flicker and self.lamp_lit and self.lit(e['X'], e['Y']):     # K13: owed dead in the light stop (chapter 1's rule)
            self.log.append('%s stands still in the light, its candle held low.' % (e['Name'][0].upper() + e['Name'][1:]))
            return
        near = min(heroes, key=lambda h: board_mod.Board.distance((e['X'], e['Y']), (self.tok(h)['X'], self.tok(h)['Y'])))
        if getattr(self, 'TURN_ON_STRIKER', False) and e.get('StruckBy') in heroes:   # NL-116 (Gandor's hand-play, ch10 BAD 7): it turns on whoever last struck it
            near = e['StruckBy']
        h = self.tok(near)
        left = getattr(self, 'stats', FOE)['Speed']
        if self._walled_off(e, (h['X'], h['Y'])):
            self._go_round(e, (h['X'], h['Y']), left)
            left = 0
        while board_mod.Board.distance((e['X'], e['Y']), (h['X'], h['Y'])) > 1 and left > 0:
            best = None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = e['X'] + dx, e['Y'] + dy
                    if (dx or dy) and self.walkable(nx, ny) and not self.b.at(nx, ny) and self.cost(nx, ny) <= left:
                        d = board_mod.Board.distance((nx, ny), (h['X'], h['Y']))
                        if best is None or d < best[0]:
                            best = (d, nx, ny)
            if best is None or best[0] >= board_mod.Board.distance((e['X'], e['Y']), (h['X'], h['Y'])):
                break
            left -= self.cost(best[1], best[2])
            e['X'], e['Y'] = best[1], best[2]
        h = self._reach_somebody(e, h, left)
        if board_mod.Board.distance((e['X'], e['Y']), (h['X'], h['Y'])) <= 1:
            adv = 1 if lamps.foe_advantage(e, self.lit(e['X'], e['Y'])) else 0
            st = getattr(self, 'stats', FOE)
            n, d, plus = dmg(st)
            for _ in range(st.get('Attacks', 1)):              # NL-68 (K14): the guardian swings twice
                if h['Down']:
                    break
                self.log += self._swing(e['Name'], armed(e['Name']) if st.get('Owed', True) else 'teeth', h, [(atk(st), 'attack')] + ([(1, 'master setting')] if rules.STYLE == 'master' else []), (n, d, plus), adv=adv)
            self._check_end()

    def _reach_somebody(self, e, h, left):
        """0.16.0 (hand-play, the undercroft): one of the livery stood behind the others for two rounds, a step from Hafren, because Brogan was
        no further off and could not be got at. It goes round now, if it has steps left, and strikes whoever it ends up beside."""
        D = lambda t: board_mod.Board.distance((e['X'], e['Y']), (t['X'], t['Y']))
        if D(h) > 1 and left > 0:
            self._go_round(e, (h['X'], h['Y']), left)
        return h if D(h) <= 1 else next((self.tok(k) for k in self.standing('party') if D(self.tok(k)) <= 1), h)

    # ------------------------------------------------------------------ dice
    def _aimed_at(self, target):
        """A blow or a dart is on its way to target (the undercroft wakes to it)."""

    def _swing(self, who, what, target, parts, dmg, adv=0):
        self._aimed_at(target)
        self.landed = False
        ours = target['Side'] == 'foe' and who in self.b.tokens and self.tok(who)['Side'] == 'party'
        foe = self.b.tokens.get(self.current()) if not ours else None
        if foe is not None and foe['Side'] == 'foe' and foe['Down']:      # 0.18.0: a tiefling's fire put it down between two blows
            return []
        why = self.two_at(who, target) if ours else ''
        if ours and not adv:
            kept = self._d20(who, '%s at %s' % (what, target['Name']), parts, target['Ac'], against='AC', two=why)      # 0.15.11: the player's own die, if they roll the fights too
            both = self.both
        else:
            kept, both = rules.roll_d20(adv)
        note = '' if len(both) == 1 else ' (%s: %d and %d)' % ((why or 'advantage out of the dark',) + tuple(both))
        if foe is not None and foe['Side'] == 'foe' and target['Side'] == 'party' and kept not in (1, 20):
            parts = self.cut_short(foe, target, kept, parts)
        out = dice.check_lines('%s, %s at %s' % (who[:1].upper() + who[1:], what, target['Name']), kept, parts, target['Ac'], against='AC', win='HIT', lose='MISS', note=note)
        if dice.passed(kept, parts, target['Ac']):
            self.landed = True
            n, d, plus = dmg
            crit = kept >= (19 if ours and gifts.has(self.tok(who)['Hero'], 'Improved Critical') else 20)
            rolled = self.weapon_dice(who, n, d, 2 if crit else 1) if ours else sum(rng.randint(1, d) for _ in range(n * (2 if crit else 1)))
            self.looks_like = (blows.hit(self, who, what, target['Name'], crit) if ours else blows.struck(self, what, target['Name'], crit) if target['Side'] == 'party' else '')      # 0.18.3
            out += self._hurt(target, max(1, rolled + plus), self._more_dice(who, target, crit), twice=crit)
            if foe is not None and target['Side'] == 'party':
                self.log += out                                      # in the order it happens
                out = []
                self.burned_back(foe, target)
        elif ours and gifts.has(self.tok(who)['Hero'], 'Potent Cantrip'):
            n, d, plus = dmg
            self.looks_like = ''
            out += self._hurt(target, max(1, (sum(rng.randint(1, d) for _ in range(n)) + plus) // 2), said=' (half: it missed, and it still burns)')
        else:                                                      # 0.18.3: a miss is seen too; of theirs only a near one, or the news would be all misses
            by = target['Ac'] - kept - sum(p[0] for p in parts)
            line = blows.miss(self, who, what, target['Name'], kept) if ours else blows.near(self, target['Name']) if target['Side'] == 'party' and by <= 2 and kept > 1 else ''
            out += ['  ' + line] * bool(line)
        return out

    def _hurt(self, target, dmg_roll, more=(), twice=False, said=''):
        """Damage lands on target: more is [(points, why)] from a class ability. Returns the lines that say so."""
        seen, self.looks_like = getattr(self, 'looks_like', ''), ''      # 0.18.3: what this blow looked like, from _swing
        if more:                                                   # 0.16.0
            said = ' (%d, and %s)' % (dmg_roll, ', '.join('%d %s' % m for m in more))
            dmg_roll += sum(n for n, _ in more)
        if target.get('Rage'):
            said, dmg_roll = ' (half of %d: Rage)' % dmg_roll, max(1, dmg_roll // 2)
        out, whole = [], dmg_roll
        if target.get('Extra'):
            dmg_roll, lent = self.soak(target, dmg_roll)
            said += lent
        target['Hp'] = max(0, target['Hp'] - dmg_roll)
        dmg_roll = whole
        if target['Hp'] == 0 and not target['Down'] and self.stands(target):
            target['Hp'] = 1
            said += ', which ought to have been enough. %s is an orc, and stays up' % target['Name']
        broke = target['Side'] == 'party' and getattr(self, 'speaking', None) == target['Name']
        if broke:
            self.speaking = None
        if target['Hp'] == 0 and not target['Down']:
            target['Down'] = True
            target['WentDown'] = True                      # NL 0.5.3: a Life records a fight in which she went down
            if target['Side'] == 'party':
                lit = self.lit(target['X'], target['Y'])
                self.tally.hero_down(lit)
                out.append('  %d damage%s. %s is DOWN%s.' % (dmg_roll, said, target['Name'], '' if lit else ', in the dark (the dark counts it)'))
            else:
                out.append('  %d damage%s. %s' % (dmg_roll, said, blows.falls(self, target['Name'], self.lit(target['X'], target['Y']))))      # 0.18.3: not all of them sink down
                self.felled(target)
        else:
            out.append('  %d damage%s. %s%s has %d left.' % (dmg_roll, said, seen + ' ' * bool(seen), target['Name'][0].upper() + target['Name'][1:], target['Hp']))
        if twice:                                                  # 0.15.9: said, where it was only done
            out[-1] = '  The dice count twice.' + out[-1][1:]
        if broke:
            out.append('  The blow breaks %s off in the middle of the words. The lamp stays dark.' % target['Name'])
        if self.after:
            out += self.after
            self.after = []
        return out

    def _check_end(self):
        if not self.standing('foe') and not self.fourth_waiting or (not self.standing('foe') and self.round >= 3):
            self.over = 'won'
        elif not self.standing('foe') and self.fourth_waiting and not self.lamp_lit:
            self.over = 'won'                     # beaten before the fourth came: it never comes
        if not self.standing('party'):
            self.over = 'lost'

    def _drain(self):
        out, self.log = self.log, []
        return out

    # ------------------------------------------------------------------ the end
    def result(self, journal):
        """At the end: the dark takes its lines (unchosen, unshown); down heroes are carried, at 1 HP. Returns lines."""
        out = []
        if self.lamp_lit and (not self.flicker or self.steady) and self.tally.points:   # Gandor 10:27 (K13: a flicker forgives nothing)
            out.append('The lamp is lit: what the dark counted in this fight is forgiven.')
            self.tally.points = 0
        owed = self.tally.lines_owed()
        cap = getattr(self, 'DARK_CAP', None)                              # NL-110 (Gandor K19 addendum 2): in the square the dark takes three lines at most
        if cap is not None:
            owed = min(owed, cap)
        if owed:
            taken = journal.dark_takes(owed)
            out.append('The dark counted %d. It took %d line%s from the journal, and nobody saw it go.' % (self.tally.points, taken, '' if taken == 1 else 's'))
        else:
            if not any(l.startswith('The lamp is lit: what the dark') for l in out):          # 0.15.11: not the same thing twice
                out.append('The dark counted nothing it could keep.')
        for k in self.standing('party') + [k for k, t in self.b.tokens.items() if t['Side'] == 'party' and t['Down']]:
            t = self.tok(k)
            t['Hero']['Hp'] = max(1, t['Hp'])
        return out


# ---------------------------------------------------------------------- NL-71 (Gandor K15 s4): the DEFEND fight, chapter 5
def armed(name):
    """0.17.0: what they come at you with. The drowned crew "fight with belaying pins and boathooks", and every roll said cold hands."""
    n = name.lower()
    return ('a boathook' if ('second' in n or 'fourth' in n) else 'a belaying pin') if 'drowned sailor' in n else 'cold hands'


CLERK = {'Hp': 6, 'Was': 5, 'Late': GATE, 'Ac': 10, 'Atk': 2, 'Dmg': (1, 4, 0), 'Attacks': 1, 'Speed': 5, 'Dex': 0, 'Owed': False}   # K15 s4: living, weak, a pole   ; 0.16.0: HP was 5
GATE_DEAD = dict(FOE, Hp=10, Late=GATE)                         # 0.16.0: the Third Gate's owed dead come three at a time and the lamp sends them away: 12 was too many
ALLY = {'Hp': 30, 'Ac': 15, 'Atk': 5, 'Dmg': (1, 8, 3), 'Speed': 6, 'Dex': 2}        # Viggo's four, level-4 Lamplighters (K15 s4; Gandor YES 11:58)
COMPANY = ('Viggo', 'Bertil', 'Mina', 'Florian')
OF_THE_COMPANY = ' of the company'


OLDEST_LAMP_DARK_CAP = 3    # K19 addendum 2 and K20 addendum 3 (Gandor 12-14): in EVERY fight at the oldest lamp the dark takes three lines at most

class DefendFight(Fight):
    """K15 s4: keep the great lamp lit from dusk to dawn, eight rounds. Nobody has to be beaten.
    Clerks come up the stair 3,3,2,2,2,2 in rounds 1-6 and try to WRAP THE LAMP; the owed dead come 3 at a time in rounds
    1, 3, 5, 7. At the end of every round the lamp is lit, the owed dead on the roof remember something and leave (100 off
    the count each). A hero next to a wrapped lamp tears the cloth: an action, Athletics DC 12, no price (chapter 3).
    over: 'dawn-lit' | 'dawn-out' | 'lost' (everyone down)."""
    ROUNDS = 8
    CLERKS = (3, 3, 2, 2, 2, 2)
    DEAD_ROUNDS = (1, 3, 5, 7)
    DEAD_EACH = 3

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        if self.wrapped:                                             # 0.15.9 (hand-play): the one thing that matters now
            return 'The lamp is WRAPPED. Stand next to it and tear the cloth away (L), before dawn: the end of round %d.' % self.ROUNDS
        return 'Keep the lamp lit until dawn: the end of round %d. Nobody has to be beaten.' % self.ROUNDS

    def goal_squares(self):
        return [(x, y) for y in range(self.b.h) for x in range(self.b.w) if self.walkable(x, y) and board_mod.Board.distance((x, y), self.lamp) <= 1] if self.wrapped and self.lamp else []

    def __init__(self, heroes, rows, allies=False, bearer=None, clerks=None):
        rows = [r.replace('E', '.') if i < len(rows) - 1 else r for i, r in enumerate(rows)]
        self.stair = [(x, len(rows) - 1) for x, c in enumerate(rows[-1]) if c == 'E']
        rows[-1] = rows[-1].replace('E', '.')
        self.clerk_waves = tuple(clerks) if clerks else self.CLERKS
        self.wrapped = False
        self.left = 0                           # owed dead who remembered and left (the count, K15 s3)
        self.n_clerk = self.n_dead = 0
        Fight.__init__(self, heroes, rows, bearer=bearer, foes=['(none)'], fourth=False)
        self.b.tokens.pop('(none)', None)
        self.order = [k for k in self.order if k != '(none)']
        self.turn = 0
        self.log = [l for l in self.log if '(none)' not in l]
        self.lamp_lit = True
        self.steady = True
        if allies:
            for n in self.company():
                x, y = self._free_near(self.lamp)
                self.b.place(n, x, y, Side='ally', Name=n, Hp=ALLY['Hp'], Max=ALLY['Hp'], Ac=ALLY['Ac'], Dex=ALLY['Dex'], Kind='ally')
                self.order.append(n)
            self.log.append('Viggo\'s company comes over the parapet, all four, and takes the corners of the roof.')
        self.log.append('THE LAMP OVER THE THIRD GATE. Keep it lit until dawn: eight rounds. Round 1 of 8.')
        self._wave()
        self.log.append(self.round_line())
        self._ready = True
        self._begin_turn()

    def _begin_turn(self):
        if getattr(self, '_ready', False):
            Fight._begin_turn(self)

    def round_line(self):
        return 'Round %d of %d. The lamp is %s.' % (self.round, self.ROUNDS, 'LIT' if self.lamp_lit else 'WRAPPED: the roof is dark')

    def _free_near(self, at):
        free = [(x, y) for y in range(self.b.h) for x in range(self.b.w) if self.walkable(x, y) and not self.b.at(x, y)]
        return min(free, key=lambda p: (board_mod.Board.distance(p, at), p[1], p[0]))

    def _arrive(self, name, stats, kind):
        spots = [p for p in self.stair if not self.b.at(*p)]
        x, y = spots[0] if spots else self._free_near(self.stair[len(self.stair) // 2])
        self.b.place(name, x, y, Side='foe', Name=name, Hp=full(stats), Max=full(stats), Ac=stats['Ac'], Owed=stats.get('Owed', True),
                     Dex=stats['Dex'], Kind=kind, Came=self.round)
        self.order.append(name)

    def _wave(self):
        r = self.round
        n = self.clerk_waves[r - 1] if r <= len(self.clerk_waves) else 0
        for _ in range(n):
            self.n_clerk += 1
            self._arrive('clerk %d' % self.n_clerk, CLERK, 'clerk')
        d = self.DEAD_EACH if r in self.DEAD_ROUNDS else 0
        for _ in range(d):
            self.n_dead += 1
            self._arrive('owed dead %d' % self.n_dead, GATE_DEAD, 'dead')
        if n or d:
            bits = (['%d clerk%s with grey cloth and poles' % (n, '' if n == 1 else 's')] if n else []) + \
                   (['%d of the owed dead, quiet as snow' % d] if d else [])
            self.log.append('Up the stair: %s.' % ' and '.join(bits))

    def lit(self, x, y):
        return Fight.lit(self, x, y)

    def _advance(self, skip_begin=False):
        self.turn += 1
        if self.turn >= len(self.order):
            self._round_end()
            if self.over:
                return
            self.turn = 0
            self.round += 1
            self.log.append('-- Round %d --' % self.round)
            self._wave()
            self.log.append(self.round_line())
        if not skip_begin:
            self._begin_turn()

    def _round_end(self):
        if self.lamp_lit:
            gone = [k for k in self.standing('foe') if self.tok(k).get('Kind') == 'dead']
            for k in gone:
                self.tok(k)['Down'] = True
                self.tok(k)['Left'] = True
            if gone:
                self.left += len(gone)
                self.log.append('The lamp is still lit. %s in its light a moment, remember%s something, and leave%s. '
                                '(OWED DEAD -%d)' % (('One of the owed dead stands', 's', 's') + (100,) if len(gone) == 1 else ('%d of the owed dead stand' % len(gone), '', '', 100 * len(gone))))
        if self.round >= self.ROUNDS:
            self.over = 'dawn-lit' if self.lamp_lit else 'dawn-out'

    def _check_end(self):
        if not self.standing('party'):
            self.over = 'lost'

    def aim(self, ts):
        """0.15.9: a clerk at the lamp first, then any clerk: it is the cloth that loses this fight."""
        near = lambda e: board_mod.Board.distance((e['X'], e['Y']), self.lamp) <= 1
        return min(ts, key=lambda f: (not (self.tok(f).get('Kind') == 'clerk' and near(self.tok(f))), self.tok(f).get('Kind') != 'clerk', self.tok(f)['Hp'], self._near(f)))

    def targets(self):
        return Fight.targets(self)

    def can_light(self):
        """Tear the cloth from the wrapped lamp: a hero next to it, with an action."""
        if not self.hero_turn() or self.acted or not self.wrapped:
            return False
        t = self.tok(self.current())
        return board_mod.Board.distance((t['X'], t['Y']), self.lamp) <= 1

    def light(self):
        if not self.can_light():
            return []
        k = self.current()
        t = self.tok(k)
        self.acted = True
        parts = self.lent(t['Name'], rules.skill_parts(t['Hero'], 'Athletics'))
        roll = self._d20(t['Name'], 'Athletics, tearing the grey cloth from the lamp', parts, self.TEAR_DC)
        self.log += dice.check_lines('%s, tearing the grey cloth from the lamp (Athletics)' % t['Name'], roll, parts, self.TEAR_DC)
        if dice.passed(roll, parts, self.TEAR_DC):
            self.wrapped, self.lamp_lit = False, True
            self.log.append('The cloth comes away in %s\'s hands. The lamp over the Third Gate burns again, and asks nothing.' % t['Name'])
        else:
            self.log.append('The cloth holds. The roof stays dark.')
        if not self.hand_done(k):
            self._advance()
        return self._drain()

    def _defender(self):
        """The best hero or ally next to the lamp, to stop a clerk wrapping it."""
        near = [k for k in self.standing('party') + self.standing('ally')
                if board_mod.Board.distance((self.tok(k)['X'], self.tok(k)['Y']), self.lamp) <= 1]
        if not near:
            return None, None
        def score(k):
            t = self.tok(k)
            return sum(a for a, _ in rules.skill_parts(t['Hero'], 'Athletics')) if t['Side'] == 'party' else 5
        k = max(near, key=score)
        return k, score(k)

    def _wrap(self, k):
        e = self.tok(k)
        who, plus = self._defender()
        r = rng.randint(1, 20)
        if who is None:
            ok = True
            self.log.append('[ROLL] %s throws grey cloth over the lamp. Nobody is near enough to stop it.' % e['Name'].capitalize())
        else:
            plus = self._lent_to(who, plus)
            d = self._d20(who, 'Athletics, keeping the cloth off the lamp', [(plus, 'Athletics')], r + 2, own=False, against='') if self.tok(who)['Side'] == 'party' else rng.randint(1, 20)
            ok = r + 2 > d + plus
            self.log.append('[ROLL] %s tries to wrap the lamp: d20 %d +2 = %d, against %s (Athletics): d20 %d %+d = %d. %s' % (
                e['Name'].capitalize(), r, r + 2, self.tok(who)['Name'], d, plus, d + plus, 'WRAPPED' if ok else 'STOPPED'))
        if ok:
            self.wrapped, self.lamp_lit = True, False
            self.log.append('THE LAMP IS WRAPPED. The roof goes dark. Tear the cloth away: next to the lamp, Athletics DC 12, no price.')

    def _step_toward(self, e, goal, speed):
        left = speed
        if self._walled_off(e, goal):
            self._go_round(e, goal, left)
            left = 0
        while board_mod.Board.distance((e['X'], e['Y']), goal) > 1 and left > 0:
            best = None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = e['X'] + dx, e['Y'] + dy
                    if (dx or dy) and self.walkable(nx, ny) and not self.b.at(nx, ny):
                        d = board_mod.Board.distance((nx, ny), goal)
                        if best is None or d < best[0]:
                            best = (d, nx, ny)
            if best is None or best[0] >= board_mod.Board.distance((e['X'], e['Y']), goal):
                break
            left -= self.cost(best[1], best[2])
            e['X'], e['Y'] = best[1], best[2]

    def _foe_turn(self, k):
        e = self.tok(k)
        if e.get('Kind') == 'ally':
            return self._ally_turn(k)
        if e.get('Kind') == 'clerk':
            self._step_toward(e, self.lamp, CLERK['Speed'])
            if board_mod.Board.distance((e['X'], e['Y']), self.lamp) <= 1:
                if not self.wrapped and e.get('Came', self.round) < self.round:
                    self._wrap(k)
                return
            near = [h for h in self.standing('party') + self.standing('ally')
                    if board_mod.Board.distance((e['X'], e['Y']), (self.tok(h)['X'], self.tok(h)['Y'])) <= 1]
            if near:
                h = self.tok(near[0])
                self.log += self._swing(e['Name'].capitalize(), 'a pole', h, [(atk(CLERK), 'attack')], dmg(CLERK))
                self._check_end()
            return
        targets = self.standing('party') + self.standing('ally')
        if not targets:
            return
        near = min(targets, key=lambda h: board_mod.Board.distance((e['X'], e['Y']), (self.tok(h)['X'], self.tok(h)['Y'])))
        h = self.tok(near)
        self._step_toward(e, (h['X'], h['Y']), FOE['Speed'])
        h = self._reach_somebody(e, h, 0)
        if board_mod.Board.distance((e['X'], e['Y']), (h['X'], h['Y'])) <= 1:
            adv = 1 if lamps.foe_advantage(e, self.lit(e['X'], e['Y'])) else 0
            self.log += self._swing(e['Name'].capitalize(), armed(e['Name']), h, [(atk(GATE_DEAD), 'attack')] + ([(1, 'master setting')] if rules.STYLE == 'master' else []), dmg(GATE_DEAD), adv=adv)
            self._check_end()

    def _ally_turn(self, k):
        a = self.tok(k)
        foes = self.standing('foe')
        if not foes:
            return
        clerks = [f for f in foes if self.tok(f).get('Kind') == 'clerk']
        pool = clerks or foes
        f = min(pool, key=lambda q: (board_mod.Board.distance((self.tok(q)['X'], self.tok(q)['Y']), self.lamp),
                                     board_mod.Board.distance((a['X'], a['Y']), (self.tok(q)['X'], self.tok(q)['Y']))))
        e = self.tok(f)
        self._step_toward(a, (e['X'], e['Y']), ALLY['Speed'])
        if board_mod.Board.distance((a['X'], a['Y']), (e['X'], e['Y'])) <= 1:
            self.log += self._swing(a['Name'], 'a blade', e, [(ALLY['Atk'], 'attack')], ALLY['Dmg'])
        elif self.wrapped and board_mod.Board.distance((a['X'], a['Y']), self.lamp) <= 1:
            r = rng.randint(1, 20)
            if r + 3 >= self.TEAR_DC:
                self.wrapped, self.lamp_lit = False, True
                self.log.append('[ROLL] %s tears the cloth away: d20 %d +3 = %d vs DC %d. The lamp burns again.' % (a['Name'], r, r + 3, self.TEAR_DC))


# ---------------------------------------------------------------------- NL-80 (Gandor K16 s4): the deck of the Patience, chapter 6
DROWNED = {'Hp': 46, 'Was': 36, 'Late': LATE, 'Ac': 12, 'Atk': 5, 'Dmg': (1, 8, 3), 'Attacks': 1, 'Speed': 5, 'Dex': 0, 'Owed': True}   # K16 s4; Gandor 12:20 HP 22; NL-99 (Extra Attack, cantrips) 12:36: HP 36 (board bot: 22 at 2 %, 34 at 17.5 %, 40 at 37 %)   ; 0.16.0: HP was 36
SAILORS = ('a drowned sailor', 'a second drowned sailor', 'a third drowned sailor', 'a fourth drowned sailor')


RING_DEAD = {'Hp': 26, 'Was': 20, 'Late': RING, 'Ac': 14, 'Atk': 7, 'Dmg': (1, 10, 4), 'Attacks': 1, 'Speed': 5, 'Dex': 0, 'Owed': True}   # Gandor K21 s3   ; 0.16.0: HP was 20


class EighthFight(DefendFight):
    """NL-112 (Gandor K21 s3; his class Eighth in research/gandor_nl_ch11_board.py, lifted): chapter 11's DEFEND fight at the Eighth.
    Eight rounds, dusk to dawn. SIX of the ring's dead stand at the edges at dusk (EIGHT if the party stopped at Aldersford), TWO more
    come every round. The dead walk into the light; at the end of every round the lamp is lit, those in its light remember and leave.
    The ring closes on the lamp at the end of rounds 2 and 6 (d20 + half its dead standing, against the best hero next to the lamp,
    Athletics; nobody next to it: closed) and at the end of round 4 ALWAYS. Closed, the lamp is dark and CANNOT be torn open. A hero
    next to it says "Let me." (an action, and one memory of theirs, chosen after the fight): lit at once. If nobody does, Oswin pays
    at the end of the next round and it is lit. over: 'dawn-lit' | 'lost'. hero_paid: who said "Let me."; paid: how often Oswin did."""
    CLOSES, MIDNIGHT = (2, 4, 6), 4
    OLD = 'Oswin'                                             # 0.15.9: 'the old lamplighter' where his name was struck (world.py sets it)

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        if self.wrapped:
            return 'The Eighth is DARK. Somebody next to it can say "Let me." (L) and give a memory. If nobody does, %s pays.' % self.OLD
        if self.round in self.CLOSES:                          # 0.16.0 (hand-play): nobody had said that somebody should stand beside it
            return 'The ring closes on the lamp at the end of this round. ' + ('It is midnight, and nothing will hold it back.' if self.round == self.MIDNIGHT else 'Somebody next to it can hold them off (Athletics).')
        return 'Keep the Eighth lit until dawn: the end of round %d. Nobody has to be beaten.' % self.ROUNDS

    def __init__(self, heroes, rows, extra=0, bearer=None, late=2):
        self.edges = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'E']
        self.extra, self.late = extra, late
        self.paid, self.wraps, self.hero_paid = 0, 0, []
        self.wrapped_at = None
        DefendFight.__init__(self, heroes, [r.replace('E', '.') for r in rows] + ['#' * len(rows[0])], bearer=bearer, clerks=(0,))   # NL-116: the eighth row is the sim's padding: walled
        self.log = [l.replace('THE LAMP OVER THE THIRD GATE. Keep it lit until dawn: eight rounds.', 'THE EIGHTH. Keep it lit until dawn: eight rounds. The ring is coming in from every side.') for l in self.log]

    def round_line(self):
        return 'Round %d of %d. The Eighth is %s.' % (self.round, self.ROUNDS, 'LIT' if self.lamp_lit else 'DARK: the ring has closed on it')

    def _arrive(self, name, stats, kind):
        spots = [p for p in self.edges if not self.b.at(*p)]
        x, y = rng.choice(spots) if spots else self._free_near(rng.choice(self.edges))
        self.b.place(name, x, y, Side='foe', Name=name, Hp=full(stats), Max=full(stats), Ac=stats['Ac'], Owed=True, Dex=0, Kind='dead', Came=self.round)
        self.order.append(name)

    def _wave(self):
        n = (6 + self.extra) if self.round == 1 else self.late
        for _ in range(n):
            self.n_dead += 1
            self._arrive('ring dead %d' % self.n_dead, RING_DEAD, 'dead')
        self.log.append(('At dusk the ring stands up: %d of them, at the edge of the light.' % n) if self.round == 1 else
                        said(self.round, (('One more of the ring comes in from the edges.', '{who} more of the ring come in from the edges.'),
                                          ('One more walks in off the road, and looks for the light.', '{who} more walk in off the road, and look for the light.'),
                                          ('One more. It comes across the green the way people come home from work.', '{who} more. They come across the green the way people come home from work.'),
                                          ('One more, from behind the houses.', '{who} more, from behind the houses.')),
                             {1: 'One', 2: 'Two', 3: 'Three'}.get(n, str(n)), n))

    def _remember(self):
        gone = [k for k in self.standing('foe') if self.lit(self.tok(k)['X'], self.tok(k)['Y'])]   # standing in light (Gandor's Eighth, as measured)
        for k in gone:
            self.tok(k)['Down'] = True
            self.tok(k)['Left'] = True
        if gone:
            self.left += len(gone)
            self.log.append(('One of the ring stands' if len(gone) == 1 else '%d of the ring stand' % len(gone)) + ' in the light a moment, remember%s something, and walk%s away east.' % (('s', 's') if len(gone) == 1 else ('', '')))

    def _relit(self):
        self.wrapped, self.lamp_lit, self.wrapped_at = False, True, None
        self._light_cache = {}

    def _round_end(self):
        if self.lamp_lit:
            self._remember()                                   # chapter 5's rule: the dead in a lit lamp's light remember and leave
        if self.wrapped and self.wrapped_at is not None and self.wrapped_at < self.round:
            self.paid += 1                                     # nobody said "Let me.": Oswin pays
            self._relit()
            self.log.append(self.OLD.upper() + ' PAYS. He says the words, and the Eighth takes something of his own, and burns. He does not say what.')
            self._remember()
        if not self.wrapped and self.round in self.CLOSES and self.round < self.ROUNDS:
            who, plus = self._defender()
            n = len(self.standing('foe')) // 2
            if self.round == self.MIDNIGHT:
                ok = True
                self.log.append('MIDNIGHT. The ring closes on the Eighth, all of it, and no hand could have held it back.')
            elif who is None:
                ok = True
                self.log.append('[ROLL] The ring closes on the Eighth. Nobody is near enough to hold it back.')
            else:
                r = rng.randint(1, 20)
                plus = self._lent_to(who, plus)
                d = self._d20(who, 'Athletics, holding the ring back from the lamp', [(plus, 'Athletics')], r + n, own=False, against='') if self.tok(who)['Side'] == 'party' else rules.d20()
                ok = r + n > d + plus
                self.log.append('[ROLL] The ring closes on the lamp: d20 %d %+d (half its dead standing) = %d, against %s (Athletics): d20 %d %+d = %d. %s' % (
                    r, n, r + n, self.tok(who)['Name'], d, plus, d + plus, 'CLOSED' if ok else 'HELD BACK'))
            if ok:
                self.wrapped, self.lamp_lit, self.wrapped_at = True, False, self.round
                self._light_cache = {}
                self.wraps += 1
                self.log.append('THE EIGHTH IS DARK. It is not cloth and cannot be torn away. ' + self.OLD[0].upper() + self.OLD[1:] + ' begins the words: he is about to pay. '
                                'A hero next to the lamp can say "Let me." and pay instead: one memory.')
        if self.round >= self.ROUNDS:
            if self.wrapped:
                self.paid += 1
                self._relit()
                self.log.append(self.OLD.upper() + ' PAYS. He says the words, and the Eighth takes something of his own, and burns. He does not say what.')
            self.over = 'dawn-lit'

    def can_light(self):
        """ "Let me.": a hero next to the closed lamp, with an action."""
        return DefendFight.can_light(self)

    def end_turn(self):
        """K21 addendum 1 (Gandor 16:31): while "Let me." is offered, ending that hero's turn asks once."""
        k = self.current()
        if self.hero_turn() and self.can_light() and getattr(self, '_asked', None) != (self.round, k):
            self._asked = (self.round, k)
            self.log.append('The old man has stopped saying the words. He is looking at the lamp the way you look at a bill. End the turn again and he pays it. "Let me." is still yours to say.')
            return self._drain()
        return DefendFight.end_turn(self)

    def light(self):
        if not self.can_light():
            return []
        t = self.tok(self.current())
        self.acted = True
        self.hero_paid.append(t['Name'])
        self._relit()
        self.log.append('"Let me." %s puts a hand on the cold glass before the old man can finish. The Eighth takes it, and burns.' % t['Name'])
        self._remember()
        if not self.hand_done(t['Name']):
            self._advance()
        return self._drain()

    def _foe_turn(self, k):
        e = self.tok(k)
        targets = self.standing('party')
        if not targets:
            return
        B = board_mod.Board
        near = min(targets, key=lambda h: B.distance((e['X'], e['Y']), (self.tok(h)['X'], self.tok(h)['Y'])))
        h = self.tok(near)
        goal, left = (h['X'], h['Y']), RING_DEAD['Speed']
        if self._walled_off(e, goal):
            self._go_round(e, goal, left)
            left = 0
        while B.distance((e['X'], e['Y']), goal) > 1 and left > 0:
            best = None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = e['X'] + dx, e['Y'] + dy
                    if (dx or dy) and self.walkable(nx, ny) and not self.b.at(nx, ny):
                        d = B.distance((nx, ny), goal)
                        if best is None or d < best[0]:
                            best = (d, nx, ny)
            if best is None or best[0] >= B.distance((e['X'], e['Y']), goal):
                break
            left -= self.cost(best[1], best[2])
            e['X'], e['Y'] = best[1], best[2]
        h = self._reach_somebody(e, h, left)
        goal = (h['X'], h['Y'])
        if B.distance((e['X'], e['Y']), goal) <= 1:
            adv = 1 if lamps.foe_advantage(e, self.lit(e['X'], e['Y'])) else 0
            self.log += self._swing(e['Name'].capitalize(), armed(e['Name']), h, [(atk(RING_DEAD), 'attack')] + ([(1, 'master setting')] if rules.STYLE == 'master' else []),
                                    dmg(RING_DEAD), adv=adv)
            self._check_end()


CASTING = {'Wizard': 'INT', 'Sorcerer': 'CHA', 'Warlock': 'CHA', 'Bard': 'CHA', 'Paladin': 'CHA', 'Cleric': 'WIS', 'Druid': 'WIS', 'Ranger': 'WIS'}


def shelf_parts(hero):
    """K22 addendum 4 (Gandor 12-14 17:22): holding and righting a shelf use the hero's BEST of Athletics, Acrobatics, or the BARE
    casting-ability modifier (no proficiency). Returns (parts, what it is called)."""
    opts = [(rules.skill_parts(hero, 'Athletics'), 'Athletics'), (rules.skill_parts(hero, 'Acrobatics'), 'Acrobatics')]
    ab = CASTING.get(hero.get('Class'))
    if ab:
        opts.append(([(rules.mod(hero['Abilities'][ab]), ab)] + rules.style_parts(), 'by will, %s' % ab))
    return max(opts, key=lambda o: sum(a for a, _ in o[0]))


class ShelvesFight(DefendFight):
    """NL-114 (Gandor K22 s3; his class Arrears in research/gandor_nl_ch12_board.py, lifted): chapter 12's DEFEND fight for the shelves.
    Six rounds, twelve shelves. The hand-lamp is set down by the king's chair: two squares round it are light, and the owed dead pass
    through light but will not END a move in it. Six come down the slope at the start, three more every round (host-in-file: four and
    two; seal-held-the-front: nothing in rounds 1 and 2). They do not hunt the party: each walks to the nearest standing shelf outside
    the light; one that STARTS its turn next to a shelf strikes a hero standing next to that shelf, or, if nobody guards it, the shelf
    goes over. A hero next to a tipped shelf may RIGHT it: an action, Athletics DC 12 (master 15). over: 'held' | 'lost'.
    standing(): shelves still up; seven or more at the end is guarded-his-house."""
    ROUNDS = 6
    RIGHT_DC = 12
    KEEP = 7
    PUSH = 3                # K22 addendum 5 (Gandor 12-14 18:48): +3 (guard bot 94.5 % thick, 89.5 % master; fight bot 13.5 %). Was +2 (addendum 1) (Gandor 16:38): a dead by a GUARDED shelf rolls d20 + PUSH against the guard's Athletics. Measured: see research
    PUSH_ONCE = False       # an option measured for Gandor (NL-116): a dead held at a shelf does not try that shelf again
    HIDES = ''              # the wall in the board's rows is his shelves: you see over them and between them
    quiet = ''              # 0.16.1: how it ended, when it ended early; the page says it
    DARK_CAP = 0            # K22 addendum 1: the dark takes NOTHING in the Arrears. His house, honest books.

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        return 'Put somebody beside every shelf, or keep %d of the 12 standing to the end of round %d.' % (self.KEEP, self.ROUNDS)

    def __init__(self, heroes, rows, first=6, late=3, hold=0, lamp_at=(3, 3)):
        self.shelves = {(x, y): True for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'S'}
        self.king = next(((x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'K'), None)
        self.top = [(x, 0) for x in range(len(rows[0]))]
        self.first, self.late, self.hold = first, late, hold
        self.righted = self.tipped = 0
        clean = [r.replace('E', '.').replace('S', '#').replace('K', '#') for r in rows] + ['#' * len(rows[0])]   # NL-116: the padding row, walled
        DefendFight.__init__(self, heroes, clean, bearer='', clerks=(0,))
        self.lit_tiles = {(x, y) for y in range(len(rows)) for x in range(len(rows[0])) if board_mod.Board.distance((x, y), lamp_at) <= 2}
        self.lamp_lit = False
        self.RIGHT_DC = 15 if rules.STYLE == 'master' else 12
        self.log = [('THE ARREARS. Keep his shelves standing: six rounds, twelve shelves. The hand-lamp is set down by the king\'s chair.'
                     if l.startswith('THE LAMP OVER THE THIRD GATE') else l) for l in self.log]

    def shelves_up(self):
        return sum(1 for v in self.shelves.values() if v)

    def round_line(self):
        n = len(self.alone())
        return 'Round %d of %d. %d of 12 shelves stand.%s' % (self.round, self.ROUNDS, self.shelves_up(), ' %d with nobody beside %s.' % (n, 'it' if n == 1 else 'them') if n else '')

    def alone(self):
        """The standing shelves with nobody of the company beside them."""
        at = [(self.tok(h)['X'], self.tok(h)['Y']) for h in self.standing('party')]
        return [p for p, v in self.shelves.items() if v and not any(board_mod.Board.distance(q, p) <= 1 for q in at)]

    def _advance(self, skip_begin=False):
        """0.16.1 (Gandor 12-23 02:29): "a scene, not a fight. When the four stand in the right squares it ends there. No rounds to press through." """
        t = self.tok(self.current())
        if not self.over and t and t['Side'] == 'party' and not self.alone() and self.shelves_up() >= self.KEEP:
            self.over = 'held'
            self.quiet = ('There is somebody beside every shelf that stands. The owed dead come as far as your shoulders, and look past them at the books. '
                          'One takes its hand away, and then they all do.')
            return
        DefendFight._advance(self, skip_begin)

    def _arrive(self, name, stats, kind):
        spots = [p for p in self.top if not self.b.at(*p)]
        if not spots:
            return
        x, y = rng.choice(spots)
        self.b.place(name, x, y, Side='foe', Name=name, Hp=full(stats), Max=full(stats), Ac=stats['Ac'], Owed=True, Dex=0, Kind='dead', Came=self.round)
        self.order.append(name)

    def _wave(self):
        r = self.round
        n = 0 if r <= self.hold else (self.first if r == self.hold + 1 else self.late)
        for _ in range(n):
            self.n_dead += 1
            self._arrive('owed dead %d' % self.n_dead, RING_DEAD, 'dead')
        if n:
            self.log.append(said(r - self.hold - 1, (('One of the owed dead comes down the slope.', '{who} of the owed dead come down the slope.'),
                                                     ('One more comes down between the shelves, looking along the rows.', '{who} more come down between the shelves, looking along the rows.'),
                                                     ('One more on the slope. It does not hurry.', '{who} more on the slope. Nobody hurries.'),
                                                     ('One more. It is reading the names as it comes.', '{who} more. One of them is reading the names as it comes.'),
                                                     ('One more comes down, and stops, and comes on.', '{who} more come down, in step, as if somebody had counted for them.')),
                                 {1: 'One', 2: 'Two', 3: 'Three', 4: 'Four', 6: 'Six'}.get(n, str(n)), n))
        elif r <= self.hold:
            self.log.append('The front rank stands where the Seal stopped it. Nothing comes down the slope.')

    def _round_end(self):
        if self.round >= self.ROUNDS:
            self.over = 'held'

    def tipped_near(self):
        t = self.tok(self.current())
        return [p for p, v in self.shelves.items() if not v and board_mod.Board.distance((t['X'], t['Y']), p) <= 1]

    def can_light(self):
        """Right a tipped shelf: a hero next to it, with an action."""
        return bool(self.hero_turn() and not self.acted and self.tipped_near())

    def light(self):
        if not self.can_light():
            return []
        t = self.tok(self.current())
        p = self.tipped_near()[0]
        self.acted = True
        parts, how = shelf_parts(t['Hero'])
        parts = self.lent(t['Name'], parts)
        roll = self._d20(t['Name'], '%s, setting a shelf back on its feet' % how, parts, self.RIGHT_DC)
        self.log += dice.check_lines('%s, setting a shelf back on its feet (%s)' % (t['Name'], how), roll, parts, self.RIGHT_DC)
        if dice.passed(roll, parts, self.RIGHT_DC):
            self.shelves[p] = True
            self.righted += 1
            self.log.append('The shelf goes back up, and what was on it is still on it. %d of 12 stand.' % self.shelves_up())
        else:
            self.log.append('It is heavier than a shelf should be. It stays down.')
        if not self.hand_done(t['Name']):
            self._advance()
        return self._drain()

    def _foe_turn(self, k):
        B = board_mod.Board
        e = self.tok(k)
        here = (e['X'], e['Y'])
        s = e.get('Shelf')
        if s and self.shelves.get(s) and B.distance(here, s) <= 1:
            guards = [h for h in self.standing('party') if B.distance((self.tok(h)['X'], self.tok(h)['Y']), s) <= 1]
            if guards:
                B2 = board_mod.Board
                best = max(guards, key=lambda g: sum(a for a, _ in shelf_parts(self.tok(g)['Hero'])[0]))
                h = self.tok(best)
                hp, how = shelf_parts(h['Hero'])
                plus = sum(a for a, _ in hp)
                if self.PUSH_ONCE and e.get('Held') == s:          # it tried this shelf and was held: from then on it strikes the guard
                    self.log += self._swing(e['Name'].capitalize(), armed(e['Name']), h, [(atk(RING_DEAD), 'attack')] + ([(1, 'master setting')] if rules.STYLE == 'master' else []), dmg(RING_DEAD))
                    self._check_end()
                    return
                r = rng.randint(1, 20)
                plus = sum(a for a, _ in self.lent(h['Name'], [(plus, how)]))
                d = self._d20(h['Name'], '%s, holding the shelf up' % how, [(plus, how)], r + self.PUSH, own=False, against='')
                won = r + self.PUSH > d + plus
                if not won:
                    e['Held'] = s
                self.log.append('[ROLL] %s puts both hands to the shelf %s is standing by: d20 %d %+d = %d, against %s (%s): d20 %d %+d = %d. %s' % (
                    e['Name'].capitalize(), h['Name'], r, self.PUSH, r + self.PUSH, h['Name'], how, d, plus, d + plus, 'IT GOES OVER' if won else 'HELD'))
                if won:
                    self.shelves[s] = False
                    self.tipped += 1
                    self.log.append('A shelf goes over at %s\'s shoulder%s %d of 12 stand.' % (h['Name'], ', slowly, like a tree. Somebody\'s summers are on the floor.' if self.shelves_up() == 11 else '.', self.shelves_up()))
                    return
                self.log += self._swing(e['Name'].capitalize(), armed(e['Name']), h, [(atk(RING_DEAD), 'attack')] + ([(1, 'master setting')] if rules.STYLE == 'master' else []), dmg(RING_DEAD))
                self._check_end()
            else:
                self.shelves[s] = False
                self.tipped += 1
                self.log.append(('%s puts both hands to a shelf nobody is standing by, and it goes over.', '%s leans on a shelf that nobody is standing by, until it goes.', '%s pulls at a shelf nobody is standing by, as if for one book. All of it comes.',
                                 '%s walks into a shelf nobody is standing by, and walks on, and it is down.')[(self.tipped - 1) % 4] % e['Name'].capitalize() + ' %d of 12 stand.' % self.shelves_up())
            return
        up = [p for p, v in self.shelves.items() if v and any((p[0] + dx, p[1] + dy) not in self.lit_tiles and self.walkable(p[0] + dx, p[1] + dy)
                                                             for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)]
        if not up:
            return
        goal = min(up, key=lambda p: (B.distance(here, p), p))
        seen, frontier = {here: 0}, [here]                     # up to 5 squares; it may PASS through light but will not END a move in it
        for step in range(1, 6):
            nxt = []
            for (cx, cy) in frontier:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        q = (cx + dx, cy + dy)
                        if (dx or dy) and q not in seen and self.walkable(*q) and not self.b.at(*q):
                            seen[q] = step
                            nxt.append(q)
            frontier = nxt
        ends = [q for q in seen if q not in self.lit_tiles or q == here]
        best = min(ends, key=lambda q: (B.distance(q, goal), seen[q]))
        if B.distance(best, goal) < B.distance(here, goal):
            e['X'], e['Y'] = best
        e['Shelf'] = goal if B.distance((e['X'], e['Y']), goal) <= 1 else None


class DeckFight(Fight):
    """K16 s4: four drowned sailors (two on deck, two up from below at the start of round 2) on a deck seven by seven.
    The stern lamp is an ordinary lamp: two squares of real light, nothing to light, no words, no tear, and it forgives nothing.
    The sea is past the rail: a hero who drops on a square next to the rail goes OVER THE SIDE (hauled into the boat, 1 HP).
    ladder: the hero who missed the climb comes over the rail at the start of round 2. allies: Viggo's four, round 2, as room allows.
    WIN: every sailor down (after the two from below came), or at the end of a round every standing hero within one square of the
    cabin door (the L) - the crew stop at the master's door (Gandor 12:10: the L row has two squares; four heroes need the five round the door; 12:20: from the end of round 2, once the crew from below are up)."""

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        return 'Beat the drowned crew, or get everyone to the master\'s door under the stern lamp.'

    def __init__(self, heroes, rows, first=False, bearer=None, ladder=None, allies=False, ready=False):
        self.sea = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == '~']
        self.hatch = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'E']
        rows = [r.replace('~', '#') for r in rows]               # the sea is past the rail: nobody walks on it
        self.ladder = ladder
        self.ready = bool(ready)
        self.allies = bool(allies)
        self.from_below = 2
        self.overboard = []
        self._ready = False
        Fight.__init__(self, heroes, rows, first=first, bearer=bearer, foes=list(SAILORS[:2]), fourth=False, stats=DROWNED)
        self.lamp_lit, self.steady = True, True                  # the stern lamp burns; nothing about it can change
        if ladder and ladder in self.b.tokens:
            t = self.tok(ladder)
            t['Down'], t['Climbing'] = True, True
            self.log.append('%s is still on the ladder, hanging off the side of the Patience.' % t['Name'])
        self.log.append('THE DECK OF THE PATIENCE. Beat the drowned crew, or get everyone to the master\'s door under the stern lamp.')
        self._ready = True
        self._begin_turn()

    def _begin_turn(self):
        if self._ready:
            Fight._begin_turn(self)

    def can_light(self):
        return False                                             # an ordinary lamp: no words, nothing to light or tear

    def next_to_rail(self, x, y):
        return any(self.rows[y][x + dx] == '#' and (x + 2 * dx, y) in self.sea for dx in (-1, 1)
                   if 0 <= x + 2 * dx < len(self.rows[0]))

    def goal_squares(self):
        return [(x, y) for y in range(self.b.h) for x in range(self.b.w) if self.walkable(x, y) and board_mod.Board.distance((x, y), self.lamp) <= 1]

    def at_door(self, k):
        t = self.tok(k)
        return board_mod.Board.distance((t['X'], t['Y']), self.lamp) <= 1

    def _free(self, near):
        free = [(x, y) for y in range(self.b.h) for x in range(self.b.w) if self.walkable(x, y) and not self.b.at(x, y)]
        return min(free, key=lambda p: (board_mod.Board.distance(p, near), p[1], p[0])) if free else None

    def _round_two(self):
        for n in SAILORS[2:2 + self.from_below]:
            q = next((p for p in self.hatch if not self.b.at(*p)), None) or self._free(self.hatch[0])
            if q:
                self.b.place(n, q[0], q[1], Side='foe', Name=n, Hp=full(DROWNED), Max=full(DROWNED), Ac=DROWNED['Ac'], Owed=True, Dex=0)
                self.order.append(n)
        self.from_below = 0
        self.log.append('Up through the hatch, two more of the drowned crew, streaming water.')
        if self.ladder and self.tok(self.ladder).get('Climbing'):
            t = self.tok(self.ladder)
            q = self._free((t['X'], t['Y']))
            if q:
                t['X'], t['Y'] = q
                t['Down'], t['Climbing'] = t['Hp'] <= 0, False
                self.log.append('%s comes over the rail at last.' % t['Name'])
        if self.allies:
            came = 0
            for n in self.company():
                q = self._free(self.hatch[-1])
                if not q:
                    break
                self.b.place(n, q[0], q[1], Side='ally', Name=n, Hp=ALLY['Hp'], Max=ALLY['Hp'], Ac=ALLY['Ac'], Dex=ALLY['Dex'], Kind='ally')
                self.order.append(n)
                came += 1
            if came:
                self.log.append('Viggo\'s company comes over the far rail from their boat: %s.' % ', '.join(COMPANY[:came]))

    def _advance(self, skip_begin=False):
        self.turn += 1
        if self.turn >= len(self.order):
            self._round_end()
            if self.over:
                return
            self.turn = 0
            self.round += 1
            self.log.append('-- Round %d --' % self.round)
            if self.round == 2:
                self._round_two()
        if not skip_begin:
            self._begin_turn()

    def _round_end(self):
        up = self.standing('party')
        if self.round >= 2 and up and all(self.at_door(k) for k in up):
            self.over = 'door'
            self.log.append('Everyone standing is at the master\'s door. The drowned crew stop where they are, and wait, as crews do.')

    def _check_end(self):
        for k, t in self.b.tokens.items():
            if t['Side'] == 'party' and t['Down'] and not t.get('Climbing') and not t.get('Overboard') and self.next_to_rail(t['X'], t['Y']):
                t['Overboard'] = True
                self.overboard.append(k)
                self.log.append('%s goes OVER THE SIDE, into the black water, and is hauled into the boat. Out of the fight; down, not dead.' % t['Name'])
        if not self.standing('foe') and not self.from_below:
            self.over = 'won'
        if not self.standing('party') and not (self.ladder and self.tok(self.ladder).get('Climbing')):
            self.over = 'lost'

    def _foe_turn(self, k):
        if self.tok(k).get('Kind') == 'ally':
            a = self.tok(k)
            foes = self.standing('foe')
            if not foes:
                return
            f = min(foes, key=lambda q: board_mod.Board.distance((a['X'], a['Y']), (self.tok(q)['X'], self.tok(q)['Y'])))
            e = self.tok(f)
            DefendFight._step_toward(self, a, (e['X'], e['Y']), ALLY['Speed'])
            if board_mod.Board.distance((a['X'], a['Y']), (e['X'], e['Y'])) <= 1:
                self.log += self._swing(a['Name'], 'a blade', e, [(ALLY['Atk'], 'attack')], ALLY['Dmg'])
                self._check_end()
            return
        return Fight._foe_turn(self, k)

    def result(self, journal):
        for k, t in self.b.tokens.items():
            if t.get('Climbing'):
                t['Down'] = False
        lit, self.lamp_lit = self.lamp_lit, False               # an ordinary lamp forgives nothing (K16 s4)
        out = Fight.result(self, journal)
        self.lamp_lit = lit
        return out


# ---------------------------------------------------------------------- NL-92 (Gandor K17 s5): the House of Arrears, chapter 7
HOUSE_DEAD = dict(FOE, Late=LATE)                   # 0.18.1: whoever walks in the house of arrears
GUARD = {'Hp': 78, 'Was': 60, 'Late': LATE, 'Ac': 15, 'Atk': 5, 'Dmg': (1, 10, 3), 'Attacks': 1, 'Speed': 5, 'Dex': 0, 'Owed': True}   # K17 s5 + Gandor 12:19 (NL-92 board measure): ONE attack, +5   ; 0.16.0: HP was 60
WALKERS = ('a walker with a jar', 'a walker with a bundle', 'a walker with letters', 'a walker with a child\'s shoe')


class HouseFight(Fight):
    """K17 s5: the owed dead come through the black door (X) to put things back on shelves that are already full. The WALKERS do not
    attack: each walks 5 toward the bottom row (the queue outside), never through a hero; one that ends a turn there has passed, and
    the fisherwoman's minute is lost. Two at the start; two more with the DOOR GUARDIAN through X at the start of round 2.
    = the shelves: a wall a hero may climb onto or off as a move (Athletics DC 12; a miss ends the move, no harm).
    L the hand-lamp set down: two squares of light. rang: the Bell holds the door: the guardian alone, no walkers.
    WIN: the guardian down and no walker left in the room. LOSS: every hero down.  over: 'won' | 'lost'."""
    CLIMB_DC = 12
    WALK = 2          # K17's sim: a walker not cut down by the end of its SECOND round has reached the queue: two squares a round

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        return 'Put the door guardian down.' if self.rang else 'Put the door guardian down, and let no walker past you to the queue.'

    def __init__(self, heroes, rows, rang=False, bearer=None, guard=None, walkers_late=1):   # Gandor 12:19: walkers 2 + 1 (K17's fallback)
        self.door = next(((x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'X'), (3, 0))
        if rang:                                                 # the black door stays an X in the rows: Dexter's painted room (NL-94) reads it
            rows = [r.replace('E', '.') for r in rows]
        self.rang = bool(rang)
        self.guard = dict(guard or GUARD)
        self.late = 0 if rang else walkers_late
        self.passed = 0
        self.minute_lost = False
        self.guard_in = False
        self.n_walk = 0
        self._ready = False
        n_start = sum(r.count('E') for r in rows)
        Fight.__init__(self, heroes, rows, bearer=bearer, foes=list(WALKERS[:n_start]) or ['(none)'], fourth=False, stats=HOUSE_DEAD)
        self.b.tokens.pop('(none)', None)
        self.order = [k for k in self.order if k != '(none)']
        self.log = [l for l in self.log if '(none)' not in l]
        for k in WALKERS[:n_start]:
            if k in self.b.tokens:
                self.tok(k)['Kind'] = 'walker'
        self.n_walk = n_start
        self.lamp_lit, self.steady = True, True                  # the hand-lamp on the floor: two squares of real light
        self.log.append('THE HOUSE OF ARREARS. Hold the room: put the door guardian down, and let no walker past you to the queue.' if not rang else
                        'THE HOUSE OF ARREARS. The Bell holds the door: nothing walks through it now but the one that keeps it.')
        self._ready = True
        self._begin_turn()

    def _begin_turn(self):
        if self._ready:
            Fight._begin_turn(self)

    def walkable(self, x, y):
        return self.b.inside(x, y) and self.rows[y][x] not in '#L=X'

    def goal_squares(self):
        y = self.b.h - 1
        return [] if self.rang else [(x, y) for x in range(self.b.w) if self.walkable(x, y)]      # the queue is outside the last row

    def can_light(self):
        return False

    def result(self, journal):
        """The hand-lamp on the floor is an ordinary lamp: it forgives nothing the dark counted (as the Patience's stern lamp)."""
        was, self.lamp_lit = self.lamp_lit, False
        try:
            return Fight.result(self, journal)
        finally:
            self.lamp_lit = was

    def step(self, dx, dy):
        """A hero onto or off a shelf: Athletics DC 12 as the move (K17 s5); everything else as any fight."""
        if self.hero_turn():
            t = self.tok(self.current())
            nx, ny = t['X'] + dx, t['Y'] + dy
            onto = self.b.inside(nx, ny) and self.rows[ny][nx] == '=' and not self.b.at(nx, ny)
            off = self.rows[t['Y']][t['X']] == '=' and self.b.inside(nx, ny) and self.rows[ny][nx] not in '#L=X' and not self.b.at(nx, ny)
            if (onto or off) and self.moved < SPEED:
                parts = self.lent(t['Name'], rules.skill_parts(t['Hero'], 'Athletics'))
                roll = self._d20(t['Name'], 'Athletics, climbing %s the shelf' % ('onto' if onto else 'down off'), parts, self.CLIMB_DC)
                self.log += dice.check_lines('%s, climbing %s the shelf (Athletics)' % (t['Name'], 'onto' if onto else 'down off'), roll, parts, self.CLIMB_DC)
                if dice.passed(roll, parts, self.CLIMB_DC):
                    t['X'], t['Y'] = nx, ny
                    self.moved += 1
                else:
                    self.moved = SPEED
                return self._drain()
        return Fight.step(self, dx, dy)

    def _place_near(self, name, stats, kind):
        free = [(x, y) for y in range(self.b.h) for x in range(self.b.w) if self.walkable(x, y) and not self.b.at(x, y)]
        if not free:
            return False
        x, y = min(free, key=lambda p: (board_mod.Board.distance(p, self.door), p[0] != self.door[0], p))
        self.b.place(name, x, y, Side='foe', Name=name, Hp=full(stats), Max=full(stats), Ac=stats['Ac'], Owed=True, Dex=stats['Dex'], Kind=kind)
        self.order.append(name)
        return True

    def _round_two(self):
        self.guard_in = self._place_near('the door guardian', self.guard, 'guard')
        for _ in range(self.late):
            if self.n_walk < len(WALKERS) and self._place_near(WALKERS[self.n_walk], HOUSE_DEAD, 'walker'):
                self.n_walk += 1
        self.log.append('Through the black door, slow and larger than the rest, comes the thing that keeps it from the other side.' +
                        ((' %s more walker%s come%s with it.' % ('One' if self.late == 1 else 'Two', '' if self.late == 1 else 's', 's' if self.late == 1 else '')) if self.late else ' The Bell holds the rest back.'))

    def _advance(self, skip_begin=False):
        self.turn += 1
        if self.turn >= len(self.order):
            self.turn = 0
            self.round += 1
            self.log.append('-- Round %d --' % self.round)
            if self.round == 2:
                self._round_two()
        if not skip_begin:
            self._begin_turn()

    def _check_end(self):
        if not self.standing('party'):
            self.over = 'lost'
        elif self.guard_in and not self.standing('foe'):
            self.over = 'won'

    def _foe_turn(self, k):
        e = self.tok(k)
        if e.get('Kind') == 'walker':
            bottom = self.b.h - 1
            seen = {(e['X'], e['Y'])}
            for _ in range(self.WALK):                             # K17 s5: down toward the queue, round a hero, never through one
                if e['Y'] >= bottom:
                    break
                downs = [(e['X'] + dx, e['Y'] + 1) for dx in (0, -1, 1)]
                downs = [q for q in downs if self.walkable(*q) and not self.b.at(*q)]
                if downs:
                    q = min(downs, key=lambda q: (abs(q[0] - e['X']), abs(q[0] - 3)))
                else:
                    sides = [(e['X'] + dx, e['Y']) for dx in (-1, 1)]
                    sides = [q for q in sides if self.walkable(*q) and not self.b.at(*q) and q not in seen]
                    if not sides:
                        break
                    q = min(sides, key=lambda q: abs(q[0] - 3))
                e['X'], e['Y'] = q
                seen.add(q)
            if e['Y'] >= bottom:
                e['Down'], e['Passed'] = True, True
                self.passed += 1
                self.minute_lost = True
                self.log.append('%s walks out past you into the queue, quite content. The fisherwoman\'s minute is gone.' % (e['Name'][0].upper() + e['Name'][1:]))
                self._check_end()
            return
        heroes = self.standing('party')
        if not heroes:
            return
        near = min(heroes, key=lambda h: board_mod.Board.distance((e['X'], e['Y']), (self.tok(h)['X'], self.tok(h)['Y'])))
        h = self.tok(near)
        left = self.guard['Speed']
        if self._walled_off(e, (h['X'], h['Y'])):
            self._go_round(e, (h['X'], h['Y']), left)
            left = 0
        while board_mod.Board.distance((e['X'], e['Y']), (h['X'], h['Y'])) > 1 and left > 0:
            best = None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = e['X'] + dx, e['Y'] + dy
                    if (dx or dy) and self.walkable(nx, ny) and not self.b.at(nx, ny):
                        d = board_mod.Board.distance((nx, ny), (h['X'], h['Y']))
                        if best is None or d < best[0]:
                            best = (d, nx, ny)
            if best is None or best[0] >= board_mod.Board.distance((e['X'], e['Y']), (h['X'], h['Y'])):
                break
            left -= 1
            e['X'], e['Y'] = best[1], best[2]
        h = self._reach_somebody(e, h, left)
        if board_mod.Board.distance((e['X'], e['Y']), (h['X'], h['Y'])) <= 1:
            adv = 1 if lamps.foe_advantage(e, self.lit(e['X'], e['Y'])) else 0
            n, d, plus = dmg(self.guard)
            for _ in range(self.guard.get('Attacks', 1)):
                if h['Down']:
                    break
                self.log += self._swing('The door guardian', 'a hand like a closing door', h, [(atk(self.guard), 'attack')] + ([(1, 'master setting')] if rules.STYLE == 'master' else []), (n, d, plus), adv=adv)
            self._check_end()


# ---------------------------------------------------------------------- NL-96 (Gandor K18 s5, s6): Coldbrook, chapter 8
SOLDIER = {'Hp': 20, 'Was': 15, 'Late': LATE, 'Ac': 13, 'Atk': 4, 'Dmg': (1, 8, 2), 'Attacks': 1, 'Speed': 5, 'Dex': 0, 'Owed': True}    # K18 s5 + addendum 2 (12:39): HP 15, +4, 1d8+2   ; 0.16.0: HP was 15
LIVERY = {'Hp': 16, 'Was': 13, 'Late': LATE, 'Ac': 12, 'Atk': 4, 'Dmg': (1, 6, 2), 'Attacks': 1, 'Speed': 5, 'Dex': 0, 'Owed': True}     # K18 s6: the king's livery dead   ; 0.16.0: HP was 13
CROFT_GUARD = {'Hp': 64, 'Was': 60, 'Late': LATE, 'Ac': 15, 'Atk': 5, 'Dmg': (1, 10, 3), 'Attacks': 1, 'Speed': 5, 'Dex': 0, 'Owed': True}  # K18 s6 + addendum 2: ONE attack, +5   ; 0.16.0: HP was 60


class FordFight(Fight):
    """K18 s5: the ford at Coldbrook. Four soldiers of the Host in the front rank; two more from the north edge at the start of rounds 2, 3 and 4.
    WIN: every standing hero on the north bank (rows 0-1) at the end of a round; or every soldier down once the last rank has come; or SAY
    ENOUGH (K7 4, Parley: any hero, a free action, only with spoke-to-captain), which ends it and plays s05. No loss (K5): every hero down,
    the Host stops. over: 'bank' | 'won' | 'enough' | 'lost'."""

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        return 'Get everyone standing to the north bank%s.' % (', or say Enough (L)' if self.parley else ', or put the ranks down')

    def __init__(self, heroes, rows, parley=False, bearer=None, late=(1, 1, 1)):   # K18 addendum 2: ONE more at rounds 2, 3, 4
        self.parley = bool(parley)
        self.late = list(late)
        self.n_sold = 0
        self._ready = False
        n0 = sum(r.count('E') for r in rows)
        names = ['a soldier of the Host %d' % (i + 1) for i in range(n0)]
        self.n_sold = n0
        Fight.__init__(self, heroes, rows, bearer=bearer, foes=names, fourth=False, stats=SOLDIER)
        self.log.append('THE FORD AT COLDBROOK. Hold the ford: put the ranks down.' +    # NL-103, Gandor 13:58: crossing stays allowed and costly
                        (' Captain Amory calls across the water: say enough, and they stop.' if parley else ''))
        self._ready = True
        self._begin_turn()

    def goal_squares(self):
        return [(x, y) for y in (0, 1) for x in range(self.b.w) if self.walkable(x, y)]

    def _begin_turn(self):
        if self._ready:
            Fight._begin_turn(self)

    def can_light(self):
        return self.parley and self.hero_turn() and not self.over          # SAY ENOUGH: free, any hero, any time (K7 4)

    def light(self):
        if not self.can_light():
            return []
        self.log.append('%s calls across the water: "Enough." Captain Amory lifts a hand, and every rank on the field stops where it stands.' % self.tok(self.current())['Name'])
        self.over = 'enough'
        return self._drain()

    def _advance(self, skip_begin=False):
        self.turn += 1
        if self.turn >= len(self.order):
            standing = self.standing('party')
            if standing and all(self.tok(k)['Y'] <= 1 for k in standing):
                self.over = 'bank'
                self.log.append('Everyone standing is on the north bank. The ranks behind you stop, and turn, and wait.')
                return
            self.turn = 0
            self.round += 1
            self.log.append('-- Round %d --' % self.round)
            if 2 <= self.round <= 1 + len(self.late):
                n = self.late[self.round - 2]
                came = 0
                for _ in range(n):
                    free = [(x, 0) for x in range(self.b.w) if self.walkable(x, 0) and not self.b.at(x, 0)] or \
                           [(x, 1) for x in range(self.b.w) if self.walkable(x, 1) and not self.b.at(x, 1)]
                    if not free:
                        break
                    self.n_sold += 1
                    nm = 'a soldier of the Host %d' % self.n_sold
                    self.b.place(nm, free[0][0], free[0][1], Side='foe', Name=nm, Hp=full(SOLDIER), Max=full(SOLDIER), Ac=SOLDIER['Ac'], Owed=True, Dex=0)
                    self.order.append(nm)
                    came += 1
                if came:
                    self.log.append('Another rank comes down the north bank in good order: %d more.' % came)
        if not skip_begin:
            self._begin_turn()

    def _check_end(self):
        if not self.standing('party'):
            self.over = 'lost'
        elif not self.standing('foe') and self.round >= 1 + len(self.late):
            self.over = 'won'


class CroftFight(Fight):
    """K18 s6: the undercroft of Coldbrook. The guardian (K17's numbers) and six livery dead who GUARD: each holds its square and strikes
    only a hero next to it; they move only after the guardian is struck, and then toward the stair. T the stone table (a wall; the Seal).
    WIN: the guardian down (the livery kneel). NL-103 (Gandor 13:58): the touch is s08's check after the fight, not a way to win
    it; the 'touched' code stays but cannot happen while the guardian stands, and the fight ends when he falls.
    The lamp above, if lit in s07 (coldbrook-lit): the stair square and the two below it are lit. over: 'won' | 'touched' | 'lost'."""

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        return 'Put the guardian down. %s' % ('The livery dead are off the walls: it ends when he falls.' if getattr(self, 'roused', False) else 'The livery strike only whoever comes next to them, until he is struck.')

    def __init__(self, heroes, rows, lit_stair=False, bearer=None, livery=6):
        self.table = next(((x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'T'), (3, 2))
        g = next(((x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'G'), (3, 3))
        rows = [r.replace('G', '.') for r in rows]
        self.roused = False
        self._ready = False
        es = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'E']
        names = ['a livery dead %d' % (i + 1) for i in range(len(es))]
        Fight.__init__(self, heroes, rows, bearer=bearer, foes=names, fourth=False, stats=LIVERY, lit_squares='')
        self.b.place('the undercroft guardian', g[0], g[1], Side='foe', Name='the undercroft guardian', Hp=full(CROFT_GUARD), Max=full(CROFT_GUARD),
                     Ac=CROFT_GUARD['Ac'], Owed=True, Dex=0, Kind='guard')
        self.order.append('the undercroft guardian')
        extra = [(1, 4), (5, 4), (2, 1), (4, 1)]
        for i in range(max(0, livery - len(es))):
            q = next((p for p in extra if self.walkable(*p) and not self.b.at(*p)), None)
            if not q:
                break
            extra.remove(q)
            nm = 'a livery dead %d' % (len(es) + i + 1)
            self.b.place(nm, q[0], q[1], Side='foe', Name=nm, Hp=full(LIVERY), Max=full(LIVERY), Ac=LIVERY['Ac'], Owed=True, Dex=0)
            self.order.append(nm)
        stair = next(((x, 0) for x, c in enumerate(rows[0]) if c == '.'), (3, 0))
        if lit_stair:
            self.lit_tiles = {stair, (stair[0], 1), (stair[0], 2)}
        self.log.append('THE UNDERCROFT OF COLDBROOK. "Promise," says the one in front of the table. The Seal is under his hand. Put him down, or ask him to step aside before it comes to this.')
        self._ready = True
        self._begin_turn()

    def _begin_turn(self):
        if self._ready:
            Fight._begin_turn(self)

    def can_light(self):
        if not self.hero_turn() or self.acted:
            return False
        t = self.tok(self.current())
        g = self.b.tokens.get('the undercroft guardian')
        return bool(g and g['Down']) and board_mod.Board.distance((t['X'], t['Y']), self.table) <= 1   # K18 add. 2: only with the guardian down

    def light(self):
        if not self.can_light():
            return []
        self.log.append('%s puts a hand flat on the Seal. Every head in the undercroft turns. "Promise," says the guardian, and waits.' % self.tok(self.current())['Name'])
        self.over = 'touched'
        return self._drain()

    def walkable(self, x, y):
        return self.b.inside(x, y) and self.rows[y][x] not in '#LT'

    def _sleeps(self, k):
        return self.tok(k).get('Kind') == 'guard' and not self.roused

    def _aimed_at(self, target):
        if target.get('Kind') == 'guard' and not self.roused:
            self.roused = True
            self.log.append('The guardian is struck, and the livery dead come off the walls.')

    def aim(self, ts):
        """0.15.9 (hand-play): the guardian, whenever in reach: this fight ends with him, and not with six livery dead."""
        return next((k for k in ts if self.tok(k).get('Kind') == 'guard'), None) or Fight.aim(self, ts)

    def _check_end(self):
        if not self.standing('party'):
            self.over = 'lost'
        elif 'the undercroft guardian' in self.b.tokens and self.tok('the undercroft guardian')['Down']:
            self.over = 'won'
            self.log.append('The guardian goes down before the table. The livery dead kneel where they stand.')

    def _foe_turn(self, k):
        e = self.tok(k)
        heroes = self.standing('party')
        if not heroes:
            return
        guard = e.get('Kind') == 'guard'
        st = CROFT_GUARD if guard else LIVERY
        near = min(heroes, key=lambda h: board_mod.Board.distance((e['X'], e['Y']), (self.tok(h)['X'], self.tok(h)['Y'])))
        h, left = self.tok(near), 0
        if guard or self.roused:
            goal = (h['X'], h['Y'])
            left = st['Speed']
            if self._walled_off(e, goal):
                self._go_round(e, goal, left)
                left = 0
            while board_mod.Board.distance((e['X'], e['Y']), goal) > 1 and left > 0:
                best = None
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = e['X'] + dx, e['Y'] + dy
                        if (dx or dy) and self.walkable(nx, ny) and not self.b.at(nx, ny):
                            d = board_mod.Board.distance((nx, ny), goal)
                            if best is None or d < best[0]:
                                best = (d, nx, ny)
                if best is None or best[0] >= board_mod.Board.distance((e['X'], e['Y']), goal):
                    break
                left -= 1
                e['X'], e['Y'] = best[1], best[2]
        h = self._reach_somebody(e, h, left)
        if board_mod.Board.distance((e['X'], e['Y']), (h['X'], h['Y'])) <= 1:
            adv = 1 if lamps.foe_advantage(e, self.lit(e['X'], e['Y'])) else 0
            for _ in range(st.get('Attacks', 1)):
                if h['Down']:
                    break
                self.log += self._swing(e['Name'][0].upper() + e['Name'][1:], 'an old blade' if not guard else 'both hands', h,
                                        [(atk(st), 'attack')] + ([(1, 'master setting')] if rules.STYLE == 'master' else []), dmg(st), adv=adv)
            self._check_end()


# ---------------------------------------------------------------------- NL-105 (Gandor K19 s5): the square of the oldest lamp, chapter 9
class SquareFight(Fight):
    DARK_CAP = OLDEST_LAMP_DARK_CAP   # NL-110 (Gandor K19 addendum 2, 12-14): measured 6.2 lines a fight (most 8); three at most
    """K19 s5: the first-lamp square. Four soldiers of the Host at the start; then TWO at round 2 (one from each side street), ONE at round 3 and
    ONE at round 4 (K19 addendum 1, ruled from the board: research\\sim_nl_ch09_board_out.txt). The oldest lamp is dark and CANNOT be lit (put out, not wrapped): the hand-lamp's light only, the dark tally runs
    all fight. WIN: the end of round 6 with anyone standing ('stood': Ysmay lowers her hand), or every soldier down once the last have come
    ('won'). LOSS: everyone down ('lost'). over: 'stood' | 'won' | 'lost'."""
    SURVIVE = 6
    GATHERED = True

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        return 'Be on your feet at the end of round %d. Stay in the hand-lamp\'s light.' % self.SURVIVE

    def __init__(self, heroes, rows, bearer=None, late=(2, 1, 1)):   # K19 addendum 1 (Gandor 12-14 13:38): 2,2,2 measured 51 % on the board; RULED 2,1,1 (28.8 %)
        self.late = [2, 1, 0] if rules.STYLE == 'story' and tuple(late) == (2, 1, 1) else list(late)   # K19 addendum 5 (Gandor 17:07): story-heavy sends 2,1,0
        self._ready = False
        n0 = sum(r.count('E') for r in rows)
        self.n_sold = n0
        Fight.__init__(self, heroes, rows, bearer=bearer, foes=['a soldier of the Host %d' % (i + 1) for i in range(n0)], fourth=False, stats=SOLDIER)
        if self.GATHERED:                                          # K19 addendum 3 (Gandor 12-14 16:34): the four START within one square of the lamp-bearer
            bt = self.b.tokens.get(self.bearer)
            if bt:
                mid = (self.b.w // 2, self.b.h // 2)
                for k, t in list(self.b.tokens.items()):
                    if t['Side'] == 'party' and k != self.bearer and board_mod.Board.distance((t['X'], t['Y']), (bt['X'], bt['Y'])) > 1:
                        free = [(bt['X'] + dx, bt['Y'] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                                if (dx or dy) and self.walkable(bt['X'] + dx, bt['Y'] + dy) and not self.b.at(bt['X'] + dx, bt['Y'] + dy)]
                        if free:
                            t['X'], t['Y'] = min(free, key=lambda q: (board_mod.Board.distance(q, mid), q))
        self.log.append('THE SQUARE OF THE OLDEST LAMP. Ysmay lifts her hand. Stand six rounds, or put them all down. The lamp is out; it will not hear your words.')
        self.log.append('The oldest lamp is dark and will stay dark. The only light in the square is the hand-lamp, and it is small: whoever carries it, and the stones at their feet. Outside that, the dark is counting.')   # NL-116 (Gandor's ch9 hand-play): say where the light is
        self._ready = True
        self._begin_turn()

    def _begin_turn(self):
        if self._ready:
            Fight._begin_turn(self)

    def can_light(self):
        return False                                               # K19 s5: it lights only with a name (chapter 13)

    def _street(self, side):
        """A free square on the west (0) or east (1) edge: a side street's mouth, nearest the lamp first."""
        x = 0 if side == 0 else self.b.w - 1
        for xx in ((x, x + 1) if side == 0 else (x, x - 1)):
            for y in range(self.b.h):
                if self.walkable(xx, y) and not self.b.at(xx, y):
                    return (xx, y)
        return None

    def _advance(self, skip_begin=False):
        self.turn += 1
        if self.turn >= len(self.order):
            if self.round >= self.SURVIVE and self.standing('party'):
                self.over = 'stood'
                self.log.append('Six rounds.')
                return
            self.turn = 0
            self.round += 1
            self.log.append('-- Round %d of %d --' % (self.round, self.SURVIVE))
            if 2 <= self.round <= 1 + len(self.late):
                came = 0
                for n in range(self.late[self.round - 2]):
                    side = (n + self.round) % 2                      # two: one from each street; one: west, east, west by turns
                    q = self._street(side) or self._street(1 - side)
                    if not q:
                        break
                    self.n_sold += 1
                    nm = 'a soldier of the Host %d' % self.n_sold
                    self.b.place(nm, q[0], q[1], Side='foe', Name=nm, Hp=full(SOLDIER), Max=full(SOLDIER), Ac=SOLDIER['Ac'], Owed=True, Dex=0)
                    self.order.append(nm)
                    came += 1
                if came:
                    self.log.append('Out of the side streets: %d more.' % came)
        if not skip_begin:
            self._begin_turn()

    def _check_end(self):
        if not self.standing('party'):
            self.over = 'lost'
        elif not self.standing('foe') and self.round >= 1 + len(self.late):
            self.over = 'won'


# ---------------------------------------------------------------------- NL-106 (Gandor K20 s4): the sixth door, chapter 10
DOOR_GUARD = {'Hp': 31, 'Was': 24, 'Late': DOOR, 'Ac': 13, 'Atk': 5, 'Dmg': (1, 8, 2), 'Attacks': 1, 'Speed': 5, 'Dex': 0, 'Owed': True}    # K20 s4: the king's bound debtors   ; 0.16.0: HP was 24


class DoorFight(Fight):
    """K20 s4: the stair under the oldest lamp. SIX door guards (HP 24, AC 13, +5, 1d8+2). The lamp's base is dark and cannot be lit.
    SHOVE (the fight's L order): an action, Athletics against DC 13: a guard next to the hero is pushed one square back toward the door
    (the gap in the top wall); a guard pushed from the row under the door goes through it and is GONE. WIN: every guard beaten or
    pushed past the door ('won'). LOSS: everyone down ('lost'); they do not pursue past the door. over: 'won' | 'lost'."""
    SHOVE_DC = 13
    DARK_CAP = OLDEST_LAMP_DARK_CAP   # K20 addendum 3 (Gandor 16:27: four lines went in one fight at the door)
    SHOVE_SQUARES = 3                 # Gandor 12-23 08:31, this game's number now; it was two (K20 addendum 2). It loses its next turn too
    TURN_ON_STRIKER = False           # measured (NL-116): True takes someone-down from 31.5 % to 8.5 %, under K20's floor. Gandor's to rule.

    def _foe_turn(self, k):
        e = self.tok(k)
        if e.pop('Shoved', None):
            self.log.append('%s is getting up the way the dead do: all at once, and not yet sure which way is forward.' % (e['Name'][0].upper() + e['Name'][1:]))
            return
        Fight._foe_turn(self, k)

    def _reach_somebody(self, e, h, left):
        """0.16.0: they have been told to let nobody down the stair, so they do not run round the company. Counted: when they did, pushing them
        back through the door won 29 times in a hundred, not 67."""
        return Fight._reach_somebody(self, e, h, 0)

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        return 'Put the guards down, or push them back through their door: a push goes three squares.'

    def __init__(self, heroes, rows, bearer=None, guards=6, hp=None):
        self.door = next(((x, 0) for x, c in enumerate(rows[0]) if c == '.'), (3, 0))
        self.pushed = 0
        self._ready = False
        self.guard = dict(DOOR_GUARD, **({'Hp': hp, 'Was': hp} if hp else {}))
        es = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'E']
        Fight.__init__(self, heroes, rows, bearer=bearer, foes=['a door guard %d' % (i + 1) for i in range(len(es))], fourth=False, stats=self.guard)
        extra = [self.door, (self.door[0], 1)]                      # the sixth comes up the stair behind the five
        for i in range(max(0, guards - len(es))):
            q = next((p for p in extra if self.walkable(*p) and not self.b.at(*p)), None)
            if not q:
                break
            nm = 'a door guard %d' % (len(es) + i + 1)
            self.b.place(nm, q[0], q[1], Side='foe', Name=nm, Hp=full(self.guard), Max=full(self.guard), Ac=self.guard['Ac'], Owed=True, Dex=0)
            self.order.append(nm)
        self.log.append('THE SIXTH DOOR. Six of the owed dead, and they have been told one thing: nobody goes down. Five come up the room to say so. The sixth is on the stair behind them, and comes too. Put them down, or put them back through it.')   # NL-116 (Gandor): six on the board, and they did come
        self._ready = True
        self._begin_turn()

    def _begin_turn(self):
        if self._ready:
            Fight._begin_turn(self)

    def shovable(self):
        """The guards next to the hero whose turn it is, nearest the door first."""
        if not self.hero_turn() or self.acted:
            return []
        t = self.tok(self.current())
        near = [k for k in self.standing('foe') if board_mod.Board.distance((t['X'], t['Y']), (self.tok(k)['X'], self.tok(k)['Y'])) <= 1]
        return sorted(near, key=lambda k: (self.tok(k)['Y'], abs(self.tok(k)['X'] - self.door[0])))

    def out_with(self):
        """Whether the guard that L would push stands near enough to the door to go out of it (0.18.2: by hand, nothing said which one to push)."""
        ts = self.shovable()
        e = dict(self.tok(ts[0])) if ts else None
        for _ in range(self.SHOVE_SQUARES if e else 0):
            to = self._back(e)
            if to == 'gone' or not to:
                return to == 'gone'
            e['X'], e['Y'] = to
        return False

    def can_light(self):
        return bool(self.shovable())                                # the L order is SHOVE here; the lamp cannot be lit (K19 s5)

    def _back(self, e):
        """Where a shove sends a guard: one square nearer the door, or 'gone' from the row under it, or None (no room)."""
        if e['Y'] <= 1:
            return 'gone'
        opts = [(x, e['Y'] - 1) for x in (e['X'], e['X'] - 1, e['X'] + 1)
                if self.walkable(x, e['Y'] - 1) and not self.b.at(x, e['Y'] - 1)]
        opts.sort(key=lambda q: abs(q[0] - self.door[0]))
        return opts[0] if opts else None

    def light(self, target=None):
        ts = self.shovable()
        if not ts:
            return []
        k = self.current()
        t = self.tok(k)
        target = target if target in ts else ts[0]
        e = self.tok(target)
        self.acted = True
        parts = self.lent(t['Name'], rules.skill_parts(t['Hero'], 'Athletics'))
        roll = self._d20(t['Name'], 'Athletics, shoving %s back toward the door' % e['Name'], parts, self.SHOVE_DC)
        self.log += dice.check_lines('%s shoves %s back toward the door (Athletics)' % (t['Name'], e['Name']), roll, parts, self.SHOVE_DC)
        if dice.passed(roll, parts, self.SHOVE_DC):
            moved = 0
            for _ in range(self.SHOVE_SQUARES):
                to = self._back(e)
                if to == 'gone' or not to:
                    break
                e['X'], e['Y'] = to
                moved += 1
            cap = e['Name'][0].upper() + e['Name'][1:]
            if to == 'gone':
                self.pushed += 1
                self.log.append('%s goes back through the door and down the stair, and is not seen again.' % cap)
                i = self.order.index(target)
                self.order.remove(target)
                if i < self.turn:
                    self.turn -= 1
                del self.b.tokens[target]
            elif moved:
                e['Shoved'] = True
                self.log.append('%s goes back %s, and takes a moment to remember what it was told.' % (cap, {1: 'a square', 2: 'two squares'}.get(moved, 'three squares')))
            else:
                self.log.append('%s has nowhere to go: the stair behind it is full.' % cap)
        else:
            self.log.append(('%s does not move.', '%s has stood here longer than you have been alive, and goes on standing.', '%s gives a hand\'s breadth, and takes it back.', '%s leans into it, and stays.')[(self.round - 1) % 4] % (e['Name'][0].upper() + e['Name'][1:]))
        self._check_end()
        if not self.over and not self.hand_done(k):
            self._advance()
        return self._drain()

    def _check_end(self):
        if not self.standing('party'):
            self.over = 'lost'
        elif not self.standing('foe'):
            self.over = 'won'


# ---------------------------------------------------------------------- GEM-83 (Clock GM_Ruling_GEM-41 s2): chapter 2's drowned weir
class WeirFight(Fight):
    """K12 s3 / GEM-83: three of the river's dead on the weir walk; no great lamp, fourth=False (decoupled from chapter 1's lamp house).
    Heroes start on the stilt-house end of the weir walk; the river's dead rise between them and the bank (P).
    WIN: at the end of a round every standing hero occupies the bank end (on or beside P) -> over = 'fled';
    or all three drowned dead fall -> over = 'won'. LOSS: everyone down -> over = 'lost'."""
    START = ((4, 2), (5, 2), (5, 4), (5, 3))    # stilt-house end of the weir walk; bearer at (5, 3) lights all four

    def goal(self):
        """GEM-523: what this fight is for, in one line that stays on the screen."""
        return 'Get everyone standing to the bank end, or put the river\'s dead back in the water.'

    def __init__(self, heroes, rows, first=False, fewer=False, bearer=None, oil=False, owed=None):
        self.bank = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'P']
        self._ready = False
        Fight.__init__(self, heroes, rows, first=first, fewer=fewer, bearer=bearer, fourth=False, oil=oil, owed=owed)
        if self.bank and len(rows) == 7 and len(rows[0]) == 7:
            spots = [q for q in self.START if self.walkable(*q) and not (self.b.at(*q) and self.tok(self.b.at(*q))['Side'] == 'foe')]
            if len(spots) >= len(heroes):
                placed = [h['Name'] for h in heroes if h['Name'] in self.b.tokens]
                bt_name = self.bearer if self.bearer in placed else (placed[-1] if placed else None)
                ordered = [n for n in placed if n != bt_name] + ([bt_name] if bt_name else [])
                for n, (sx, sy) in zip(ordered, spots):
                    self.tok(n)['X'], self.tok(n)['Y'] = sx, sy
        self.log.append('THE DROWNED WEIR. Three of the river\'s dead on the planks. Reach the bank end together, or put them back in the water.')
        self._ready = True
        self._begin_turn()

    def _begin_turn(self):
        if self._ready:
            Fight._begin_turn(self)

    def can_light(self):
        return False

    def bank_squares(self):
        return [(x, y) for y in range(self.b.h) for x in range(self.b.w)
                if self.walkable(x, y) and any(board_mod.Board.distance((x, y), p) <= 1 for p in self.bank)]

    def goal_squares(self):
        return self.bank_squares()

    def at_bank(self, k):
        t = self.tok(k)
        return any(board_mod.Board.distance((t['X'], t['Y']), p) <= 1 for p in self.bank)

    def _round_end(self):
        up = self.standing('party')
        if up and all(self.at_bank(k) for k in up):
            self.over = 'fled'
            self.log.append('Everyone standing has made the bank. The river\'s dead stop on the planks, and go back down into the water.')

    def _advance(self, skip_begin=False):
        self.turn += 1
        if self.turn >= len(self.order):
            self._round_end()
            if self.over:
                return
            self.turn = 0
            self.round += 1
            self.log.append('-- Round %d --' % self.round)
        if not skip_begin:
            self._begin_turn()


