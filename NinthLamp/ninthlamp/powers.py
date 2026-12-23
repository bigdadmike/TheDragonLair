"""powers.py - what each class can do in a fight besides the blow (Duet, 0.16.0; Michael: "very detailed skill lists, feats, abilities";
Gandor's ruling of 12-23 00:54: one class ability each, once a fight, from the SRD 5.2.1, with his two changes).

  - One order (C) for every class. Most cost nothing: the hero still has the walk and the blow. Magic Missile IS the blow.
  - Once a fight. Two are kept by the day instead, on the hero (hero['Day'], cleared by a night's sleep):
      Lay on Hands is a pool of 5 a level for the day, spent as the player likes, five points at a time (Gandor);
      Rage lasts the fight, and until level 3 it is once a day (Gandor).
  - Dice: a d20 a hero throws is still asked of a player who rolls their own; every other die here is the game's, and is said.
A friend is another of the four, not Viggo's company and not the hero alone.
"""
from . import board as board_mod, dice, gifts, rng, rules

ONCE = 'once a fight'
POWERS = {       # name; who it is for: a friend, a foe, or nobody to pick; what it says when you ask
    'Barbarian': ('Rage', None, '+2 damage and half from every blow you take, to the end of the fight.'),
    'Bard': ('Inspiration', 'friend', 'A friend you can see adds a d6 to their next d20.'),
    'Cleric': ('Healing Word', 'friend', 'A friend you can see gets 1d4 + WIS hit points back, and stands up if they were down.'),
    'Druid': ('Healing Word', 'friend', 'A friend you can see gets 1d4 + WIS hit points back, and stands up if they were down.'),
    'Fighter': ('Second Wind', None, 'You get 1d10 + your level hit points back.'),
    'Monk': ('Flurry', None, 'One more blow, the next time you strike.'),
    'Paladin': ('Lay on Hands', 'friend', 'A friend beside you gets 5 back, and 5 more if you ask again. They stand up if they were down.'),
    'Ranger': ("Hunter's Mark", 'foe', 'Your blows do 1d6 more to one foe you can see, until it falls.'),
    'Rogue': ('Sneak Attack', None, '1d6 more damage on your next blow that lands on a foe with a friend of yours beside it.'),
    'Sorcerer': ('Magic Missile', 'foe', 'Three darts of 1d4 + 1 at a foe you can see, as your blow. They do not miss.'),
    'Warlock': ('Hex', 'foe', 'Your blows do 1d6 more to one foe you can see, until it falls.'),
    'Wizard': ('Magic Missile', 'foe', 'Three darts of 1d4 + 1 at a foe you can see, as your blow. They do not miss.'),
}
RAGE_OFTEN = 3                                              # the level from which Rage is once a fight (Gandor)
HANDS = 5                                                   # Lay on Hands: hit points a level for the day, and the most in one touch


def sneak_dice(hero):
    """Gandor 12-23 04:40: 1d6 once a fight, and from level 5 what the SRD has, once a turn: 3d6, and one more at 7, 9 and 11."""
    lv = hero.get('Level', 1)
    return (lv + 1) // 2 if lv >= 5 else 1


def by_itself(hero):
    return hero.get('Class') == 'Rogue' and hero.get('Level', 1) >= 5


def lent_die(hero):
    return gifts.lore_die(hero)


def uses(hero):
    """How many times in a fight: a bard's Inspiration twice from level 5 (Gandor)."""
    return 2 if hero.get('Class') == 'Bard' and hero.get('Level', 1) >= 5 else 1


def of(hero):
    name, whom, says = POWERS.get(hero.get('Class'), POWERS['Fighter'])
    if by_itself(hero):
        says = '%dd6 more, once a turn, on a blow that lands on a foe with a friend of yours beside it. It needs no key.' % sneak_dice(hero)
    elif name == 'Inspiration':
        says = says.replace('d6', 'd%d' % lent_die(hero))
    return name, whom, says


def how_often(hero):
    """'once a fight', in the hero's own case."""
    name, lv = of(hero)[0], hero.get('Level', 1)
    if name == 'Lay on Hands':
        return '%d hit points a day' % (HANDS * lv)
    return 'once a day (from level %d, once a fight)' % RAGE_OFTEN if name == 'Rage' and lv < RAGE_OFTEN else 'every turn' if by_itself(hero) else 'twice a fight' if uses(hero) > 1 else ONCE


def sheet_line(hero):
    """For the sheet and the pages where a hero is made."""
    name, _, says = of(hero)
    return '%s, %s: %s' % (name, how_often(hero), says[:1].lower() + says[1:] if not says.startswith(('+', '1')) else says)


def pool(hero):
    """What is left today of a paladin's Lay on Hands."""
    return max(0, HANDS * hero.get('Level', 1) - int((hero.get('Day') or {}).get('Hands', 0)))


def new_day(party):
    """A night's sleep gives back what is kept by the day."""
    for h in party:
        h.pop('Day', None)


class Powers(object):
    """What Fight gets from here."""

    # ------------------------------------------------------------------ may they?
    def power(self):
        """The class ability of the hero whose turn it is: {'Name', 'Of', 'Says', 'Often', 'Who': whom it can be used on now, 'Why': '' or why not now}."""
        if not self.hero_turn():
            return None
        k = self.current()
        t = self.tok(k)
        h = t['Hero']
        name, whom, says = of(h)
        out = {'Name': name, 'Of': whom, 'Says': says, 'Often': how_often(h), 'Who': [], 'Why': ''}
        day = h.get('Day') or {}
        if name == 'Lay on Hands':
            out['Often'] = '%d of %d left today' % (pool(h), HANDS * h.get('Level', 1))
            if not pool(h):
                out['Why'] = 'Nothing is left in %s\'s hands today. A night\'s sleep brings it back.' % k
            elif self.touched and self.touched[0] == (k, self.round):
                out['Who'] = [f for f in self._friends(k, 1) if f == self.touched[1]]
                out['Why'] = '' if out['Who'] else 'One friend a turn.'
                return out
        elif by_itself(h):
            out['Why'] = 'It goes on by itself, every turn, when a friend stands beside the foe %s hits.' % k
        elif self.spent.count(k) >= uses(h):
            out['Why'] = ('%s is ready for it already: strike.' % k) if t.get('Armed') else '%s has done that %s in this fight.' % (k, 'already' if uses(h) < 2 else 'twice')
        elif name == 'Rage' and h.get('Level', 1) < RAGE_OFTEN and day.get('Rage'):
            out['Why'] = '%s has raged today. It comes back with a night\'s sleep, and from level %d with every fight.' % (k, RAGE_OFTEN)
        if out['Why']:
            return out
        if name == 'Second Wind' and t['Hp'] >= t['Max']:
            out['Why'] = '%s is not hurt.' % k
        elif name == 'Magic Missile' and self.acted:
            out['Why'] = '%s has struck already this turn.' % k
        elif whom == 'friend':
            out['Who'] = self._friends(k, 1) if name == 'Lay on Hands' else self._friends(k)
            if name == 'Inspiration':
                out['Who'] = [f for f in self.standing('party') if f != k and not self.tok(f).get('Lent') and self._in_sight(k, f)]
            if not out['Who']:
                out['Why'] = 'No friend in sight.' if name == 'Inspiration' else 'No hurt friend %s.' % ('beside %s' % k if name == 'Lay on Hands' else 'in sight')
        elif whom == 'foe':
            out['Who'] = [f for f in self.standing('foe') if self._in_sight(k, f)]
            out['Why'] = '' if out['Who'] else 'No foe in sight.'
        else:
            out['Who'] = [k]
        return out

    def _in_sight(self, a, b):
        a, b = self.tok(a), self.tok(b)
        return self.sees((a['X'], a['Y']), (b['X'], b['Y']))

    def _friends(self, k, reach=None):
        """The other three who are hurt, in sight (or that near), standing or down; not one who is over the side or off the board."""
        me = self.tok(k)
        out = []
        for f, t in self.b.tokens.items():
            if f == k or t['Side'] != 'party' or t['Hp'] >= t['Max'] or t.get('Climbing') or t.get('Overboard'):
                continue
            if (board_mod.Board.distance((me['X'], me['Y']), (t['X'], t['Y'])) <= reach) if reach else self._in_sight(k, f):
                out.append(f)
        return out

    def best_for(self, who):
        """Whom it goes to when nobody was pointed at: a friend who is down, then the worst hurt; the foe with the most left in it; a friend whose turn comes next."""
        name = of(self.tok(self.current())['Hero'])[0]
        if name == 'Inspiration':
            n = len(self.order)
            return min(who, key=lambda f: (self.order.index(f) - self.turn) % n)
        if name == 'Magic Missile':
            return self.aim(who)
        if name in ("Hunter's Mark", 'Hex'):
            return max(who, key=lambda f: (f in self.targets(), self.tok(f)['Hp'], -self._near(f)))
        return min(who, key=lambda f: (not self.tok(f)['Down'], self.tok(f)['Hp'] / float(self.tok(f)['Max'])))

    # ------------------------------------------------------------------ they do
    def use(self, target=None):
        """The class ability, on target if it can be. Returns lines. Only Magic Missile ends the turn."""
        p = self.power()
        if not p:
            return []
        if p['Why']:
            return [p['Why']]
        k = self.current()
        t = self.tok(k)
        h, name = t['Hero'], p['Name']
        who = target if target in p['Who'] else self.best_for(p['Who']) if p['Of'] else k
        e = self.tok(who)
        if name != 'Lay on Hands':
            self.spent.append(k)
        if name == 'Rage':
            t['Rage'] = True
            if h.get('Level', 1) < RAGE_OFTEN:
                h.setdefault('Day', {})['Rage'] = 1
            self.log.append('%s lets go. RAGE: +2 damage, and half from every blow, until this is over.' % k)
        elif name == 'Inspiration':
            e['Lent'], e['LentDie'] = k, lent_die(h)
            self.log.append('%s finds the right words for %s. A d%d goes on %s\'s next d20.' % (k, who, e['LentDie'], who))
        elif name == 'Healing Word':
            n, w = rng.randint(1, 4), rules.mod(h['Abilities']['WIS'])
            life = 3 if gifts.has(h, 'Disciple of Life') else 0            # 2 and the spell's level, which is 1
            self._mend(k, who, max(1, n + w) + life, '1d4 %d %+d WIS%s' % (n, w, ' +3 Disciple of Life' if life else ''))
        elif name == 'Second Wind':
            n, lv = rng.randint(1, 10), h.get('Level', 1)
            self._mend(k, k, n + lv, '1d10 %d +%d level' % (n, lv))
        elif name == 'Lay on Hands':
            n = min(HANDS, pool(h), e['Max'] - e['Hp'])
            day = h.setdefault('Day', {})
            day['Hands'] = int(day.get('Hands', 0)) + n
            self.touched = ((k, self.round), who)
            self._mend(k, who, n, '%d left today' % pool(h))
        elif name in ('Flurry', 'Sneak Attack'):
            t['Armed'] = name
            self.log.append('%s is ready: one more blow, the next time %s strikes.' % (k, k) if name == 'Flurry' else
                            '%s waits for an opening: 1d6 more on the next blow that lands on a foe with a friend beside it.' % k)
        elif name in ("Hunter's Mark", 'Hex'):
            e['Mark'] = k
            self.log.append('%s %s %s: 1d6 more on every blow of %s\'s, until it falls.' % (k, 'hexes' if name == 'Hex' else 'marks', e['Name'], k))
        elif name == 'Magic Missile':
            return self._missile(k, who)
        return self._drain()

    def _mend(self, k, who, n, how, name=''):
        e = self.tok(who)
        n = min(n, e['Max'] - e['Hp'])
        e['Hp'] += n
        up = ''
        if e['Down']:
            e['Down'] = False
            up = ' %s is on their feet again.' % who
            if any(q != who and v['X'] == e['X'] and v['Y'] == e['Y'] and not v['Down'] for q, v in self.b.tokens.items()):
                e['X'], e['Y'] = self._beside(e['X'], e['Y'])           # somebody stands where they fell
        name = name or of(self.tok(k)['Hero'])[0]
        self.log.append('[ROLL] %s, %s%s: %d hit point%s back (%s). %s has %d of %d.%s' % (
            k, name, '' if who == k else ' for %s' % who, n, '' if n == 1 else 's', how, who, e['Hp'], e['Max'], up))

    def _beside(self, x, y):
        free = [(a, b) for b in range(self.b.h) for a in range(self.b.w) if self.walkable(a, b) and not self.b.at(a, b)]
        return min(free, key=lambda q: (board_mod.Board.distance(q, (x, y)), q[1], q[0])) if free else (x, y)

    def _sleeps(self, k):
        """A foe better not woken by a dart that was meant for another (the undercroft)."""
        return False

    def _missile(self, k, target):
        for i in range(3):
            if target is None or self.tok(target)['Down']:
                left = [f for f in self.standing('foe') if self._in_sight(k, f)]
                if not left:
                    break
                target = self.aim([f for f in left if not self._sleeps(f)] or left)
            e = self.tok(target)
            self._aimed_at(e)
            n = rng.randint(1, 4)
            self.log.append('[ROLL] %s, Magic Missile, dart %d at %s: 1d4 %d + 1. It does not miss.' % (k, i + 1, e['Name'], n))
            self.log += self._hurt(e, n + 1)
            e['StruckBy'] = k
        self.acted = True
        self._check_end()
        if not self.over:
            self._advance()
        return self._drain()

    # ------------------------------------------------------------------ what Fight asks while the dice fall
    def lent(self, k, parts):
        """A d20 is about to be thrown by k: the d6 a bard lent goes on it, once."""
        t = self.b.tokens.get(k) or {}
        if not t.get('Lent'):
            return parts
        die = t.pop('LentDie', 6)
        by, n = t.pop('Lent'), rng.randint(1, die)
        self.log.append('[ROLL] %s\'s Inspiration for %s: d%d %d.' % (by, k, die, n))
        return list(parts) + [(n, 'inspired')]

    def _lent_to(self, k, plus):
        """The same, where a fight only keeps the sum."""
        return sum(n for n, _ in self.lent(k, [(plus, '')]))

    def _more_dice(self, who, target, twice):
        """[(points, why)] a hero's landed blow does besides its own dice."""
        t = self.b.tokens.get(who)
        if not t or t['Side'] != 'party' or target['Side'] != 'foe':
            return []
        six = lambda: sum(rng.randint(1, 6) for _ in range(2 if twice else 1))
        out = []
        if t.get('Rage'):
            out.append((2, 'Rage'))
        if target.get('Mark') == who:
            out.append((six(), of(t['Hero'])[0]))
        if t.get('Armed') == 'Sneak Attack' and self.flanked(who, target):
            t.pop('Armed')
            out.append((six(), 'Sneak Attack'))
        h = t['Hero']
        times = 2 if twice else 1
        dice_ = lambda n, d: sum(rng.randint(1, d) for _ in range(n * times))
        if by_itself(h) and self.flanked(who, target) and self._first(who, 'sneak'):
            out.append((dice_(sneak_dice(h), 6), 'Sneak Attack'))
        if t.get('Rage') and gifts.has(h, 'Frenzy') and self._first(who, 'frenzy'):
            out.append((dice_(2, 6), 'Frenzy'))
        if gifts.has(h, 'Colossus Slayer') and target['Hp'] < target['Max'] and self._first(who, 'hunter'):
            out.append((dice_(1, 8), 'Colossus Slayer'))
        if t.pop('Giant', None):
            gifts.spend(h, 'Giant')
            out.append((dice_(1, 10), 'Giant\'s Blow'))
        return out

    def flanked(self, who, target):
        """A friend of who's, one of the four or of the company, stands beside that foe."""
        return any(q != who and v['Side'] in ('party', 'ally') and not v['Down'] and board_mod.Board.distance((v['X'], v['Y']), (target['X'], target['Y'])) <= 1
                   for q, v in self.b.tokens.items())

    # ------------------------------------------------------------------ the bot's own sense of when (World.auto, the counts)
    def bot_power(self):
        """Used as a plain player would: healing when somebody needs it, the rest as soon as there is a blow to strike. Returns lines."""
        k = self.current()
        out = self.bot_gifts()
        if self.over or self.current() != k:
            return out
        return out + self._bot_c()

    def _bot_c(self):
        p = self.power()
        if not p or p['Why']:
            return []
        k = self.current()
        t, name = self.tok(k), p['Name']
        half = lambda e: e['Down'] or e['Hp'] * 2 <= e['Max']
        if name == 'Second Wind':
            return self.use() if half(t) else []
        if name in ('Healing Word', 'Lay on Hands'):
            who = self.best_for(p['Who'])
            if not half(self.tok(who)):
                return []
            out = self.use(who)
            while name == 'Lay on Hands' and not self.power()['Why'] and half(self.tok(who)):
                out += self.use(who)
            return out
        if name == 'Inspiration':
            return self.use()
        if name == 'Magic Missile':
            return self.use() if t['Hero'].get('Level', 1) < 11 else []           # from level 11 the bolt's own dice do more
        return self.use() if self.targets() else []
