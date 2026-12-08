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
NOT YET: burning a memory to reroll (K5 3), stances (the ready party has theirs, unused), reactions, spells beyond one
cantrip each.
"""
import re

from . import board as board_mod, dice, lamps, rng, rules

SPEED = 6                                          # 30 feet in 5-foot squares (5.2)
FOE = {'Hp': 9, 'Ac': 11, 'Atk': 3, 'Dmg': (1, 6, 1), 'Speed': 5, 'Dex': 0}      # [CHECK] Dexter/Gandor: one owed dead
OWED = ('the shepherd', 'the woman in the wedding dress', 'the boy with the slate', 'a fourth, out of the dark')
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


def parse_rows(text, fight_id):
    """The FIGHT block's Rows, from the chapter file."""
    i = text.index('## FIGHT %s' % fight_id)
    return re.findall(r'^\s+"([^"]{1,7})"\s*$', text[i:i + 1500], re.M)[:7]


class Fight(object):
    def __init__(self, heroes, rows, first=False, fewer=False, bearer=None, foes=None, fourth=True, oil=False, foe_first=False):
        self.rows = rows
        self.b = board_mod.Board(len(rows[0]), len(rows))
        self.lamp = next(((x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'L'), None)   # NL 0.4.0: the cellar has no great lamp
        self.oil = bool(oil)                       # K10: lamp-oil, the hand-lamp lights two squares round its bearer, one fight
        self.lamp_lit = False
        self.tally = lamps.DarkCount()
        self.round = 1
        self.log = []
        self.over = None                           # 'won' | 'driven-off' | 'lost'
        self.price_owed = False                    # the lamp was lit: a memory is owed (paid in scene 11)
        self.heroes = heroes
        self.bearer = bearer or heroes[-1]['Name']
        ps = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'P']
        es = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == 'E']
        spots = ps + [(x + 1, y) for x, y in ps]
        for i, h in enumerate(heroes):
            kit = KIT.get(h['Class'], KIT['Fighter'])
            x, y = spots[i]
            self.b.place(h['Name'], x, y, Side='party', Name=h['Name'], Hp=max(0, h['Hp']), Max=h['MaxHp'], Ac=kit['Ac'],
                         Attack=kit['Attack'], Hero=h, Dex=rules.mod(h['Abilities']['DEX']))
        names = list(foes) if foes else list(OWED[:3])
        if fewer and not foes:
            names.remove('the woman in the wedding dress')
            self.log.append('The woman in the wedding dress stands apart, puzzled, and does not join the fight.')
        for n, (x, y) in zip(names, es):
            self.b.place(n, x, y, Side='foe', Name=n, Hp=FOE['Hp'], Max=FOE['Hp'], Ac=FOE['Ac'], Owed=True, Dex=FOE['Dex'])
        self.fourth_waiting = bool(fourth) and not foes        # K10: no fourth on the green if his watch was kept or he was fought
        self.foe_first = bool(foe_first)
        self.order = self._initiative(first)
        self.turn = 0
        self.moved = 0
        self.acted = False
        self._begin_turn()

    # ------------------------------------------------------------------ reading the board
    def walkable(self, x, y):
        return self.b.inside(x, y) and self.rows[y][x] not in '#L'

    def cost(self, x, y):
        return 2 if self.rows[y][x] == '~' else 1

    def lit(self, x, y):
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
        return self.order[self.turn] if self.order else None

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
            rolls.append((r + t.get('Dex', 0) + (100 if first and t['Side'] == 'party' else 0) + (100 if getattr(self, 'foe_first', False) and t['Side'] == 'foe' else 0), k))
            self.log.append('[ROLL] %s, initiative: d20 %d %+d DEX = %d' % (t['Name'], r, t.get('Dex', 0), r + t.get('Dex', 0)))
        if first:
            self.log.append('They saw them first: the party acts before the owed dead.')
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
                self.log.append('%s\'s turn, %s.' % (t['Name'], 'in the light' if lit else 'in the dark (the dark counts it)'))
                return
            self._foe_turn(k)
            if self.over:
                return
            self._advance(skip_begin=True)

    def _advance(self, skip_begin=False):
        self.turn += 1
        if self.turn >= len(self.order):
            self.turn = 0
            self.round += 1
            self.log.append('-- Round %d --' % self.round)
            if self.round == 3 and self.fourth_waiting and not self.lamp_lit:
                self._fourth()
        if not skip_begin:
            self._begin_turn()

    def _fourth(self):
        self.fourth_waiting = False
        free = [(x, 6) for x in range(7) if self.walkable(x, 6) and not self.b.at(x, 6)] + \
               [(6, y) for y in range(7) if self.walkable(6, y) and not self.b.at(6, y)]
        if free:
            x, y = free[0]
            n = OWED[3]
            self.b.place(n, x, y, Side='foe', Name=n, Hp=FOE['Hp'], Max=FOE['Hp'], Ac=FOE['Ac'], Owed=True, Dex=0)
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
        nx, ny = t['X'] + dx, t['Y'] + dy
        if not self.walkable(nx, ny) or self.b.at(nx, ny):
            return ['%s cannot go that way.' % t['Name']]
        c = self.cost(nx, ny)
        if self.moved + c > SPEED:
            return ['%s has no movement left this turn.' % t['Name']]
        t['X'], t['Y'] = nx, ny
        self.moved += c
        return []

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
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                to = (at[0] + dx, at[1] + dy)
                if not self.walkable(*to) or self.b.at(*to):
                    continue
                c = best[at] + self.cost(*to)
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

    def targets(self):
        """Foes the current hero can hit now: next to them for a melee weapon, in range for a bow or a bolt."""
        if not self.hero_turn():
            return []
        t = self.tok(self.current())
        reach = t['Attack'][4]
        return [k for k in self.standing('foe') if board_mod.Board.distance((t['X'], t['Y']), (self.tok(k)['X'], self.tok(k)['Y'])) <= reach]

    def can_light(self):
        if not self.hero_turn() or self.acted or self.lamp_lit or getattr(self, 'speaking', None):
            return False
        t = self.tok(self.current())
        return bool(self.lamp) and board_mod.Board.distance((t['X'], t['Y']), self.lamp) <= 1

    def attack(self, target=None):
        if not self.hero_turn() or self.acted:
            return []
        ts = self.targets()
        if not ts:
            return ['Nothing in reach.']
        k = self.current()
        t = self.tok(k)
        target = target if target in ts else min(ts, key=lambda f: self.tok(f)['Hp'])
        e = self.tok(target)
        name, ab, n, d, _ = t['Attack']
        parts = rules.attack_parts(t['Hero'], ab)
        out = self._swing(t['Name'], name, e, parts, (n, d, rules.mod(t['Hero']['Abilities'][ab])), adv=0)
        self.acted = True
        self.log += out
        self._check_end()
        if not self.over:
            self._advance()
        return self._drain()

    def light(self):
        """Gandor 09:54 and 10:29 (Dexter's option 1): saying the words takes this hero's whole turn beside the lamp; the
        glass catches at the start of their NEXT turn if nobody struck them in between. The price is paid in scene 11."""
        if not self.can_light():
            return []
        k = self.current()
        self.acted = True
        self.speaking = k
        self.log.append('%s puts a hand on the cold stone and begins the words. Keep them off %s.' % (self.tok(k)['Name'], self.tok(k)['Name']))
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
        near = min(heroes, key=lambda h: board_mod.Board.distance((e['X'], e['Y']), (self.tok(h)['X'], self.tok(h)['Y'])))
        h = self.tok(near)
        left = FOE['Speed']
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
        if board_mod.Board.distance((e['X'], e['Y']), (h['X'], h['Y'])) <= 1:
            adv = 1 if lamps.foe_advantage(e, self.lit(e['X'], e['Y'])) else 0
            n, d, plus = FOE['Dmg']
            self.log += self._swing(e['Name'], 'cold hands', h, [(FOE['Atk'], 'attack')] + ([(1, 'master setting')] if rules.STYLE == 'master' else []), (n, d, plus), adv=adv)
            self._check_end()

    # ------------------------------------------------------------------ dice
    def _swing(self, who, what, target, parts, dmg, adv=0):
        kept, both = rules.roll_d20(adv)
        note = '' if len(both) == 1 else ' (advantage out of the dark: %d and %d)' % both
        out = dice.check_lines('%s, %s at %s' % (who, what, target['Name']), kept, parts, target['Ac'], against='AC', win='HIT', lose='MISS', note=note)
        if dice.passed(kept, parts, target['Ac']):
            n, d, plus = dmg
            dmg_roll = sum(rng.randint(1, d) for _ in range(n * (2 if kept == 20 else 1))) + plus
            dmg_roll = max(1, dmg_roll)
            target['Hp'] = max(0, target['Hp'] - dmg_roll)
            broke = target['Side'] == 'party' and getattr(self, 'speaking', None) == target['Name']
            if broke:
                self.speaking = None
            if target['Hp'] == 0 and not target['Down']:
                target['Down'] = True
                target['WentDown'] = True                  # NL 0.5.3: a Life records a fight in which she went down
                if target['Side'] == 'party':
                    lit = self.lit(target['X'], target['Y'])
                    self.tally.hero_down(lit)
                    out.append('  %d damage. %s is DOWN%s.' % (dmg_roll, target['Name'], '' if lit else ', in the dark (the dark counts it)'))
                else:
                    out.append('  %d damage. %s sinks down and is still.' % (dmg_roll, target['Name'].capitalize()))
            else:
                out.append('  %d damage. %s has %d left.' % (dmg_roll, target['Name'][0].upper() + target['Name'][1:], target['Hp']))
            if broke:
                out.append('  The blow breaks %s off in the middle of the words. The lamp stays dark.' % target['Name'])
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
        if self.lamp_lit and self.tally.points:              # Gandor 10:27: lighting a great lamp forgives the fight's tally
            out.append('The lamp is lit: what the dark counted in this fight is forgiven.')
            self.tally.points = 0
        owed = self.tally.lines_owed()
        if owed:
            taken = journal.dark_takes(owed)
            out.append('The dark counted %d. It took %d line%s from the journal, and nobody saw it go.' % (self.tally.points, taken, '' if taken == 1 else 's'))
        else:
            out.append('The dark counted nothing it could keep.')
        for k in self.standing('party') + [k for k, t in self.b.tokens.items() if t['Side'] == 'party' and t['Down']]:
            t = self.tok(k)
            t['Hero']['Hp'] = max(1, t['Hp'])
        return out
