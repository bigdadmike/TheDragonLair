"""gifts.py - what a class learns at level 3, and what each people brings along (Duet, 0.18.0; Gandor's and Doc's yes of 12-23 04:40). SRD 5.2.1:
its one subclass a class, that subclass's first feature; and one thing a people, the simplest it prints.

  - Most need no key: they happen when they can, and the log says so.
  - V (level 3): a druid's Land's Aid, a paladin's Sacred Weapon.   B: a dragonborn's breath, a goliath's blow, a human's second try.
  - What is kept by the day is on the hero (hero['Day']), as Lay on Hands is, and a night's sleep brings it back.
Settled for this board where the SRD speaks of things it does not have: the Open Hand only knocks down (a push means nothing to who walks five squares back),
a foe that gets up or is held loses its steps, and a tiefling's fire answers a blow from level 3 (nothing on this road burns, so half from fire alone was nothing)."""
from . import board as board_mod, dice, growth, rng, rules

LEVEL = 3                                                   # when a subclass begins
SUBCLASS = {                                                # its name, the feature's, V or '', and what it does here
    'Barbarian': ('Berserker', 'Frenzy', '', 'While you rage, the first blow that lands each turn does 2d6 more.'),
    'Bard': ('College of Lore', 'Cutting Words', '', 'Once a fight, when a foe\'s blow is about to land by a little, a %s comes off its roll.'),
    'Cleric': ('Life Domain', 'Disciple of Life', '', 'Whoever you heal with a spell gets 3 more back.'),
    'Druid': ('Circle of the Land', 'Land\'s Aid', 'V', 'Once a day, as your blow: %dd6 to a foe and all within two squares of it, or half. A friend among them gets %dd6 back.'),
    'Fighter': ('Champion', 'Improved Critical', '', 'A 19 counts the dice twice, as a 20 does.'),
    'Monk': ('Open Hand', 'Open Hand', '', 'The extra blow of your Flurry can knock a foe down: until it gets up, blows from the next square get two dice, and getting up takes its steps.'),
    'Paladin': ('Oath of Devotion', 'Sacred Weapon', 'V', 'Once a day, to the end of the fight: your Charisma goes on every roll to hit.'),
    'Ranger': ('Hunter', 'Colossus Slayer', '', 'Once a turn, 1d8 more on a foe that is hurt already.'),
    'Rogue': ('Thief', 'Fast Hands', '', 'Once a turn, a thing on the board (L) costs you nothing: the blow is still yours.'),
    'Sorcerer': ('Draconic Sorcery', 'Draconic Resilience', '', 'Scales where nobody looks: armour class 10 with Dexterity and Charisma on it, and 1 more hit point a level.'),
    'Warlock': ('Fiend Patron', 'Dark One\'s Blessing', '', 'When a foe falls to you, you get hit points for this fight that take the next blows: your Charisma and your level.'),
    'Wizard': ('Evoker', 'Potent Cantrip', '', 'A fire bolt that misses still does half.')}
CALLED = {'Barbarian': 'a Berserker', 'Bard': 'a bard of the College of Lore', 'Cleric': 'a cleric of Life', 'Druid': 'a druid of the Land', 'Fighter': 'a Champion', 'Monk': 'a monk of the Open Hand',
          'Paladin': 'a paladin of Devotion', 'Ranger': 'a Hunter', 'Rogue': 'a Thief', 'Sorcerer': 'a sorcerer of the dragon\'s blood', 'Warlock': 'a warlock with a fiend for a patron', 'Wizard': 'an Evoker'}
PEOPLE = {                                                  # the gift's name, B or '', and what it does here
    'Dragonborn': ('Breath', 'B', 'Once a day: %dd10 to every foe on one straight line of six squares, half for whoever jumps.'),
    'Dwarf': ('Dwarven Toughness', '', '1 more hit point at every level.'),
    'Elf': ('Keen Senses', '', 'One more skill: Insight, Perception or Survival.'),
    'Gnome': ('Gnomish Cunning', '', 'Two dice on every save by Intelligence, Wisdom or Charisma, and the better counts.'),
    'Goliath': ('Giant\'s Blow', 'B', 'Once a day, your next blow that lands does 1d10 more.'),
    'Halfling': ('Luck', '', 'A 1 on a d20 is rolled again.'),
    'Human': ('Second Try', 'B', 'Once a day, one of your own d20s that failed is rolled again. And one more skill.'),
    'Orc': ('Relentless Endurance', '', 'Once a day, a blow that would put you down leaves you standing with 1.'),
    'Tiefling': ('Hellish Rebuke', '', 'Half from fire. From level 3, once a day, the first foe to hurt you burns: 2d10, half if it jumps.')}
SAVES_WITH_TWO = ('INT', 'WIS', 'CHA')                      # a gnome's


def lore_die(hero):
    return 8 if hero.get('Level', 1) >= 5 else 6            # Gandor 12-23: d8 from level 5


def land_dice(hero):
    return 2 + (hero.get('Level', 1) >= 10)


def breath_dice(hero):
    lv = hero.get('Level', 1)
    return 1 + (lv >= 5) + (lv >= 11)


def has(hero, feature):
    """The hero has that feature of their subclass now."""
    s = SUBCLASS.get(hero.get('Class'))
    return bool(s) and s[1] == feature and hero.get('Level', 1) >= LEVEL


def subclass(hero):
    """(subclass, feature, key, words) in the hero's own numbers."""
    a, b, k, says = SUBCLASS.get(hero.get('Class'), SUBCLASS['Fighter'])
    if '%' in says:
        says = says % ('d%d' % lore_die(hero) if hero['Class'] == 'Bard' else (land_dice(hero),) * 2)
    return a, b, k, says


def people(hero):
    a, k, says = PEOPLE[hero['Species']]
    return a, k, (says % breath_dice(hero) if '%' in says else says)


def sheet_lines(hero):
    """For the sheet, and the pages where a hero is made."""
    a, b, _, says = subclass(hero)
    p = people(hero)
    return ['%s, as %s: %s' % (p[0], 'an elf' if hero['Species'] == 'Elf' else 'an orc' if hero['Species'] == 'Orc' else 'a %s' % hero['Species'].lower(), p[2]),
            '%s (%s%s): %s' % (b, a, '' if hero.get('Level', 1) >= LEVEL else ', from level %d' % LEVEL, says)]


def two_dice(hero, ab):
    return hero.get('Species') == 'Gnome' and ab in SAVES_WITH_TWO


def can_again(hero):
    """A human's second try is still there today."""
    return hero.get('Species') == 'Human' and not (hero.get('Day') or {}).get('Again')


def spend(hero, what):
    hero.setdefault('Day', {})[what] = 1


class Gifts(object):
    """What Fight gets from here."""

    # ------------------------------------------------------------------ V and B
    def gift(self, key):
        """What V or B is for the hero whose turn it is, as power() gives C; None when they have nothing on that key."""
        if not self.hero_turn():
            return None
        k = self.current()
        t = self.tok(k)
        h = t['Hero']
        name, says = subclass(h)[1::2] if key == 'V' else people(h)[::2]
        if key != ((SUBCLASS[h['Class']][2] if h['Class'] in SUBCLASS and h.get('Level', 1) >= LEVEL else '') if key == 'V' else PEOPLE[h['Species']][1]):
            return None
        day = h.get('Day') or {}
        out = {'Name': name, 'Says': says, 'Often': 'once a day', 'Of': None, 'Who': [k], 'Why': '', 'Key': key, 'Fresh': {}}
        kept = {'Land\'s Aid': 'Land', 'Sacred Weapon': 'Sacred', 'Breath': 'Breath', 'Giant\'s Blow': 'Giant', 'Second Try': 'Again'}[name]
        if t.get(kept):
            out['Why'] = '%s is ready for it already: strike.' % k if kept != 'Sacred' else 'It is on %s\'s weapon to the end of this fight.' % k
        elif day.get(kept):
            out['Why'] = '%s has done that today. A night\'s sleep brings it back.' % k
        elif name in ('Land\'s Aid', 'Breath'):
            if self.acted:
                out['Why'] = '%s has struck already this turn.' % k
                return out
            out['Of'] = 'foe'
            out['Who'] = [f for f in self.standing('foe') if self._in_sight(k, f) and (name != 'Breath' or board_mod.Board.distance((t['X'], t['Y']), (self.tok(f)['X'], self.tok(f)['Y'])) <= 6)]
            out['Why'] = '' if out['Who'] else 'No foe in sight.'
        return out

    def best_of(self, p):
        """Whom a page's order goes to when nobody was pointed at."""
        if p.get('Key') not in ('V', 'B'):
            return self.best_for(p['Who'])
        reach = self._in_breath if p['Name'] == 'Breath' else self._round_about
        return max(p['Who'], key=lambda f: (len(reach(f)), self.tok(f)['Hp'], -self._near(f)))

    def takes_in(self, p, f):
        """Everybody an ability that is not for one alone would reach, at f."""
        return self._in_breath(f) if p['Name'] == 'Breath' else self._round_about(f) if p['Name'] == 'Land\'s Aid' else [f]

    def _in_breath(self, f):
        """The foes on the line from the hero through that foe, six squares long; a wall ends it."""
        me, e = self.tok(self.current()), self.tok(f)
        dx, dy = e['X'] - me['X'], e['Y'] - me['Y']
        far = max(abs(dx), abs(dy)) or 1
        out = []
        for i in range(1, 7):
            x, y = me['X'] + int(round(i * dx / float(far))), me['Y'] + int(round(i * dy / float(far)))
            if not self.b.inside(x, y) or self.rows[y][x] == '#':
                break
            out += [k for k in self.standing('foe') if (self.tok(k)['X'], self.tok(k)['Y']) == (x, y)]
        return out or [f]

    def _round_about(self, f):
        e = self.tok(f)
        return [k for k in self.standing('foe') if board_mod.Board.distance((self.tok(k)['X'], self.tok(k)['Y']), (e['X'], e['Y'])) <= 2]

    def gift_use(self, key, target=None):
        """V or B, on target if it can be. Land's Aid is the turn's blow, and so is the breath but for whoever strikes twice."""
        p = self.gift(key)
        if not p:
            return []
        if p['Why']:
            return [p['Why']]
        k = self.current()
        t = self.tok(k)
        h = t['Hero']
        if p['Name'] == 'Sacred Weapon':
            t['Sacred'] = max(1, rules.mod(h['Abilities']['CHA']))
            spend(h, 'Sacred')
            self.log.append('%s says a promise over the blade, and the blade seems to hear it. %+d on every roll to hit, to the end of this fight.' % (k, t['Sacred']))
            return self._drain()
        if p['Name'] in ('Giant\'s Blow', 'Second Try'):
            t['Giant' if p['Name'][0] == 'G' else 'Again'] = True      # it is spent when it happens
            self.log.append('%s puts both feet down: 1d10 more on the next blow that lands.' % k if p['Name'][0] == 'G' else ('%s is not going to leave it at one try', '%s has decided that once will not be enough', '%s takes a breath, and means to do it twice if it comes to that', '%s rolls both shoulders')[(self.round + h['Level']) % 4] % k + ': the next roll of theirs that fails is thrown again.')
            return self._drain()
        who = target if target in p['Who'] else self.best_of(p)
        if p['Name'] == 'Breath':
            spend(h, 'Breath')
            n, hit, dc = breath_dice(h), self._in_breath(who), 8 + rules.proficiency(h['Level']) + rules.mod(h['Abilities']['CON'])
            dmg = sum(rng.randint(1, 10) for _ in range(n))
            self.log.append('%s breathes in, and breathes out fire: %dd10, %d, along the line. A jump (DC %d) halves it.' % (k, n, dmg, dc))
        else:
            spend(h, 'Land')
            n, hit, dc = land_dice(h), self._round_about(who), 8 + rules.proficiency(h['Level']) + rules.mod(h['Abilities']['WIS'])
            dmg = sum(rng.randint(1, 6) for _ in range(n))
            self.log.append('%s speaks to what grows here, and it answers: %dd6, %d, round %s. Standing firm (DC %d) halves it.' % (k, n, dmg, self.tok(who)['Name'], dc))
        for f in hit:
            e = self.tok(f)
            ok = self._saves(e, dc, 'DEX' if p['Name'] == 'Breath' else 'CON')
            self._aimed_at(e)
            self.log += self._hurt(e, max(1, dmg // 2) if ok else dmg)
            e['StruckBy'] = k
        if p['Name'] == 'Land\'s Aid':
            c = self.tok(who)
            near = [q for q, v in self.b.tokens.items() if v['Side'] == 'party' and v['Hp'] < v['Max'] and not v.get('Climbing') and not v.get('Overboard') and board_mod.Board.distance((v['X'], v['Y']), (c['X'], c['Y'])) <= 2]
            if near:
                q = min(near, key=lambda q: (not self.tok(q)['Down'], self.tok(q)['Hp'] / float(self.tok(q)['Max'])))
                back = [rng.randint(1, 6) for _ in range(n)]
                self._mend(k, q, sum(back), '%dd6 %s' % (n, ' and '.join(map(str, back))), p['Name'])
        self._check_end()
        if p['Name'] == 'Breath' and not self.over and self._swings(h) > 1:
            self.breathed = (k, self.round)                 # in place of one of the two
            self.log.append('%s still has a blow left.' % k)
            return self._drain()
        self.acted = True
        if not self.over:
            self._advance()
        return self._drain()

    def _saves(self, e, dc, by):
        """A foe's save: a d20 and what it has. Shown."""
        plus = e.get('Dex', 0) if by == 'DEX' else 1
        r = rng.randint(1, 20)
        ok = r + plus >= dc
        self.log.append('[ROLL] %s, %s save: d20 %d %+d = %d vs DC %d. %s' % (e['Name'][:1].upper() + e['Name'][1:], {'DEX': 'Dexterity', 'CON': 'Constitution', 'STR': 'Strength'}[by], r, plus, r + plus, dc, 'SUCCESS' if ok else 'FAILED'))
        return ok

    # ------------------------------------------------------------------ a hero's d20
    def _d20(self, k, what, parts, dc=None, own=True, against='DC', two=''):
        """One d20 of a hero's, with what they are born with: a halfling's 1 again, two dice where two are due, and a human's second try once B has been pressed."""
        t = self.b.tokens.get(k) or {}
        h = t.get('Hero') or {}

        def one(says):
            n = rules.hero_d20(k, says, parts, dc, own, against)
            if n == 1 and h.get('Species') == 'Halfling':
                self.log.append('[ROLL] %s: a 1, and a halfling throws it again.' % k)
                n = rules.hero_d20(k, says + ', again', parts, dc, own, against)
            return n
        n = one(what)
        self.both = (n,)
        if two:
            m = one(what + ', the second die')
            self.both = (n, m)
            n = max(n, m)
        if t.get('Again') and own and dc is not None and not dice.passed(n, parts, dc):
            t.pop('Again')
            spend(h, 'Again')
            self.log.append('[ROLL] %s, %s: d20 %d. Not good enough, so once more.' % (k, what, n))
            n = one(what + ', once more')
            self.both = (n,)
        return n

    def _first(self, k, what):
        """True once a turn."""
        if (k, what, self.round) in self.once:
            return False
        self.once.add((k, what, self.round))
        return True

    def _swings(self, h):
        from . import fight
        return 2 if h.get('Level', 1) >= 5 and h.get('Class') in fight.EXTRA_ATTACK else 1

    def two_at(self, k, e):
        """Why a hero's blow at that foe gets two dice, or ''."""
        me = self.tok(k)
        if e.get('Held') and e['Held'] == k and e.get('HeldBy'):
            return 'held'
        if e.get('Prone') and board_mod.Board.distance((me['X'], me['Y']), (e['X'], e['Y'])) <= 1:
            return 'it is down'
        return ''

    def weapon_dice(self, k, n, d, times):
        """The dice of a weapon or a cantrip, and what a style or a feat does to them. times: 2 when the dice count twice."""
        h = self.tok(k)['Hero']
        great = growth.style(h) == 'Great Weapon'
        roll = lambda: sum(max(3, r) if great else r for r in (rng.randint(1, d) for _ in range(n * times)))
        got = roll()
        if 'Savage Attacker' in growth.feats(h) and h['Class'] not in growth.SPELLS and self._first(k, 'savage'):
            got = max(got, roll())
        return got

    def after_blow(self, k, e, flurry):
        """A blow of k's has landed on e: a hold, or the Open Hand."""
        h = self.tok(k)['Hero']
        if e['Down'] or self.over:
            return
        cap = e['Name'][:1].upper() + e['Name'][1:]
        if flurry and has(h, 'Open Hand'):
            if not self._saves(e, 8 + rules.proficiency(h['Level']) + rules.mod(h['Abilities']['WIS']), 'DEX'):
                e['Prone'] = True
                self.log.append('%s goes down flat. Blows from the next square get two dice until it is up.' % cap)
        elif 'Grappler' in growth.feats(h) and not e.get('HeldBy') and self._first(k, 'hold'):
            if not self._saves(e, 8 + rules.proficiency(h['Level']) + max(rules.mod(h['Abilities']['STR']), rules.mod(h['Abilities']['DEX'])), 'STR'):
                e['Held'], e['HeldBy'] = k, True
                self.log.append('%s has hold of %s: it goes nowhere while %s stands by it.' % (k, e['Name'], k))

    def rooted(self, k):
        """At the start of a foe's turn: may it walk? One that was knocked down gets up; one that is held stays."""
        e = self.tok(k)
        cap = e['Name'][:1].upper() + e['Name'][1:]
        if e.get('HeldBy'):
            g = self.b.tokens.get(e['Held'])
            if not g or g['Down'] or board_mod.Board.distance((g['X'], g['Y']), (e['X'], e['Y'])) > 1:
                e.pop('HeldBy')
                e.pop('Held')
        if e.pop('Prone', None):
            self.log.append('%s gets up, and that is all the walking it does.' % cap)
            return True
        if e.get('HeldBy'):
            self.log.append('%s pulls, and %s does not let go.' % (cap, e['Held']))
            return True
        return False

    # ------------------------------------------------------------------ a blow at one of the four
    def cut_short(self, e, target, kept, parts):
        """A bard of Lore, when a foe's blow would land by a little: the die comes off its roll."""
        over = dice.total(kept, parts) - target['Ac']
        for k in self.standing('party'):
            h = self.tok(k)['Hero']
            if not has(h, 'Cutting Words') or k in self.cut or not self._in_sight(k, self.current()):
                continue
            die = lore_die(h)
            if over < 0 or over + 1 > die // 2 + 1:          # as good a chance as not, or it is kept
                continue
            self.cut.append(k)
            n = rng.randint(1, die)
            self.log.append('[ROLL] %s has a word for %s: d%d %d off its roll.%s' % (k, e['Name'], die, n, ' That is enough.' if n > over else ' It is not enough.'))
            return list(parts) + [(-n, 'cut short')]
        return parts

    def soak(self, target, dmg):
        """Hit points for this fight take a blow first. Returns what is left of it, and what to say."""
        n = min(target.get('Extra', 0), dmg)
        if n:
            target['Extra'] -= n
        return dmg - n, (' (%d of it on what the fiend lent)' % n if n else '')

    def stands(self, target):
        """An orc who would be down is not, once a day."""
        h = target.get('Hero') or {}
        if h.get('Species') != 'Orc' or (h.get('Day') or {}).get('Orc'):
            return False
        spend(h, 'Orc')
        return True

    def burned_back(self, e, target):
        """A tiefling who was hurt answers, once a day."""
        h = target.get('Hero') or {}
        if h.get('Species') != 'Tiefling' or h.get('Level', 1) < LEVEL or (h.get('Day') or {}).get('Rebuke') or target['Down'] or e['Down'] or e['Side'] != 'foe':
            return
        spend(h, 'Rebuke')
        dc = 8 + rules.proficiency(h['Level']) + rules.mod(h['Abilities']['CHA'])
        dmg = rng.randint(1, 10) + rng.randint(1, 10)
        self.log.append('%s looks at %s, and it burns: 2d10, %d. A jump (DC %d) halves it.' % (target['Name'], e['Name'], dmg, dc))
        ok = self._saves(e, dc, 'DEX')
        self.log += self._hurt(e, max(1, dmg // 2) if ok else dmg)
        e['StruckBy'] = target['Name']

    def felled(self, target):
        """A foe has gone down on a hero's turn."""
        k = self.current()
        t = self.b.tokens.get(k) or {}
        h = t.get('Hero')
        if h and has(h, 'Dark One\'s Blessing') and not t['Down']:
            n = max(1, rules.mod(h['Abilities']['CHA']) + h['Level'])
            if n > t.get('Extra', 0):
                t['Extra'] = n
                self.after.append('  Something is pleased with %s: %d hit points that are not theirs, for this fight.' % (k, n))

    # ------------------------------------------------------------------ a thief's hands
    def hand_done(self, k):
        """A thing on the board is done. True when it cost a thief nothing, and the turn goes on."""
        t = self.b.tokens.get(k) or {}
        if self.over or not t.get('Hero') or not has(t['Hero'], 'Fast Hands') or not self._first(k, 'hands'):
            return False
        self.acted = False
        self.log.append('%s had a hand free for it: the blow is still theirs.' % k)
        return True

    # ------------------------------------------------------------------ the bot's own sense of when
    def bot_gifts(self):
        """V and B as a plain player would. Returns lines; the turn may be over after."""
        out = []
        for key in 'VB':
            p = self.gift(key)
            if not p or p['Why']:
                continue
            k = self.current()
            if p['Of']:
                f = self.best_of(p)
                n = len((self._in_breath if p['Name'] == 'Breath' else self._round_about)(f))
                if n < 2 and (self.targets() or p['Name'] != 'Breath'):
                    continue
                out += self.gift_use(key, f)
                if self.over or self.current() != k:
                    return out
            elif self.targets():
                out += self.gift_use(key)
        return out
