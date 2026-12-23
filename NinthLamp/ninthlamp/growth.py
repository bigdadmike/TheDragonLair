"""growth.py - what a hero of ours is asked, and what they get, besides hit points (Duet, 0.18.0; Michael: "very detailed skill lists, feats, abilities";
Gandor's and Doc's yes of 12-23 04:40). All of it from the SRD 5.2.1:

  - before the road: a background (two skills, and three points on its own abilities), and for an elf or a human one more skill;
  - a fighting style: a fighter's from the start, a paladin's and a ranger's at level 2;
  - at levels 4, 8 and 12 (a fighter's also at 6, a rogue's also at 10): two points on the abilities, or a feat.

A choice is a page of rows (Page). What a new player would do is lit when it opens, so Enter takes it. Nothing has to be answered now: what waits is asked
again after the next night's sleep. What was answered is kept on the hero (hero['Made']), and hero['Base'] keeps the abilities as they were before any of it.
What the classes and the peoples do in a fight is in powers.py and gifts.py. No window here. Words: stand-ins for Shakespeare."""
from . import rules

LONG = {'STR': 'Strength', 'DEX': 'Dexterity', 'CON': 'Constitution', 'INT': 'Intelligence', 'WIS': 'Wisdom', 'CHA': 'Charisma'}
USES = {'STR': 'heavy blows, doors, ropes', 'DEX': 'bows, light blades, quiet feet, who goes first', 'CON': 'hit points, at every level',
        'INT': 'what the books say', 'WIS': 'what the eyes and the gut say', 'CHA': 'what people do when you ask'}
BACKGROUNDS = {                                             # two skills; the three abilities its points go to; a line
    'Acolyte': (('Insight', 'Religion'), ('INT', 'WIS', 'CHA'), 'Swept a chapel, and still knows all the prayers.'),
    'Criminal': (('Sleight of Hand', 'Stealth'), ('DEX', 'CON', 'INT'), 'Has been in other people\'s houses, and was never seen there.'),
    'Sage': (('Arcana', 'History'), ('CON', 'INT', 'WIS'), 'Read the books, and what somebody wrote in the margins.'),
    'Soldier': (('Athletics', 'Intimidation'), ('STR', 'DEX', 'CON'), 'Has stood in a line, and knows what a line is for.')}
CAME_FROM = {'Barbarian': 'Soldier', 'Bard': 'Acolyte', 'Cleric': 'Acolyte', 'Druid': 'Acolyte', 'Fighter': 'Soldier', 'Monk': 'Soldier', 'Paladin': 'Soldier',
             'Ranger': 'Soldier', 'Rogue': 'Criminal', 'Sorcerer': 'Acolyte', 'Warlock': 'Acolyte', 'Wizard': 'Sage'}
KEEN = ('Insight', 'Perception', 'Survival')                # an elf's one more skill
STYLE_AT = {'Fighter': 1, 'Paladin': 2, 'Ranger': 2}
STYLES = {'Archery': '2 more to hit with a bow.', 'Defense': '1 more on the armour class, always.',
          'Great Weapon': 'A 1 or a 2 on the weapon\'s dice counts as a 3.'}
BOWS = ('Ranger',)                                          # whose weapon is a bow with a style to it (the rogue has none)
SPELLS = ('Druid', 'Sorcerer', 'Warlock', 'Wizard')         # whose blow is a cantrip: no weapon, so nothing a feat does to a weapon
NEAR = ('Barbarian', 'Bard', 'Cleric', 'Fighter', 'Monk', 'Paladin')      # who strikes on the next square
FEATS = {'Alert': 'Goes first more often: the training bonus goes on the roll for who starts.',
         'Savage Attacker': 'Once a turn, the weapon\'s dice are rolled twice, and the better roll counts.',
         'Skilled': 'Good at three more things, of your choice.',
         'Grappler': 'A blow that lands can take hold: the foe cannot walk while you stand by it, and your own blows at it get two dice. And 1 more Strength or Dexterity.'}
SHORT = {'Alert': 'goes first more often', 'Savage Attacker': 'the weapon\'s dice twice, once a turn', 'Skilled': 'three more skills', 'Grappler': 'whom they hold goes nowhere',
         'Archery': '2 more to hit', 'Defense': '1 more on the armour class', 'Great Weapon': '1 and 2 count as 3'}
WORN = {'Barbarian': ('DEX', 'CON'), 'Monk': ('DEX', 'WIS'), 'Bard': ('DEX',), 'Druid': ('DEX',), 'Ranger': ('DEX',), 'Rogue': ('DEX',),
        'Sorcerer': ('DEX',), 'Warlock': ('DEX',), 'Wizard': ('DEX',)}      # whose armour class moves with an ability; mail and plate do not
MOST = 20                                                   # no ability goes over it
PLAINLY = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six'}


def made(hero):
    return hero.get('Made') or {}


def rises_at(cls):
    """The levels at which a class is asked: two points, or a feat."""
    return tuple(sorted((4, 8, 12) + {'Fighter': (6,), 'Rogue': (10,)}.get(cls, ())))


def feats(hero):
    return [r['Feat'] for r in made(hero).values() if isinstance(r, dict) and r.get('Feat')]


def style(hero):
    return (made(hero).get('style') or {}).get('Style', '')


def background(hero):
    return (made(hero).get('back') or {}).get('Name', '')


def due(hero):
    """The questions this hero has not been asked yet, or that wait, in the order they come."""
    m, lv, cls = made(hero), hero.get('Level', 1), hero.get('Class')
    out = [] if 'back' in m else ['back']
    if hero.get('Species') in ('Elf', 'Human') and 'people' not in m:
        out.append('people')
    if cls in STYLE_AT and lv >= STYLE_AT[cls] and 'style' not in m:
        out.append('style')
    for n in rises_at(cls):
        if n <= lv and str(n) not in m:
            out.append(str(n))
        elif (m.get(str(n)) or {}).get('Feat') == 'Skilled' and '%ds' % n not in m:
            out.append('%ds' % n)
    return out


# ---------------------------------------------------------------- the numbers that come of it
def max_hp(hero):
    """The class's hit points, and what a dwarf and a sorcerer of level 3 have besides: 1 more a level."""
    lv = hero['Level']
    more = (hero.get('Species') == 'Dwarf') + (hero.get('Class') == 'Sorcerer' and lv >= 3)
    return rules.max_hp(hero['Class'], lv, hero['Abilities']['CON']) + more * lv


def ac(hero, kit):
    """kit: the class's armour class with the abilities it started from. It moves with them where the armour lets it."""
    now, was = hero['Abilities'], hero.get('Base') or hero['Abilities']
    n = kit + sum(rules.mod(now[k]) - rules.mod(was[k]) for k in WORN.get(hero['Class'], ()))
    if hero['Class'] == 'Sorcerer' and hero.get('Level', 1) >= 3:              # Draconic Resilience
        n = max(n, 10 + rules.mod(now['DEX']) + rules.mod(now['CHA']))
    return n + (style(hero) == 'Defense')


def refresh(hero):
    """Hit points as they ought to be; whoever gets more of them has them now."""
    was, hero['MaxHp'] = hero.get('MaxHp', 0), max_hp(hero)
    hero['Hp'] = max(1, min(hero['MaxHp'], hero.get('Hp', 0) + hero['MaxHp'] - was))


def put(hero, key, got):
    """An answer goes on the hero."""
    hero.setdefault('Base', dict(hero['Abilities']))
    ab = dict(hero['Abilities'])
    for k in rules.ABILITIES:
        ab[k] = min(MOST, ab[k] + int(got.get(k, 0)))
    hero['Abilities'] = ab
    new = list(BACKGROUNDS[got['Name']][0]) if key == 'back' else list(got.get('Skills') or ())
    hero['Skills'] = tuple(hero['Skills']) + tuple(s for s in new if s not in hero['Skills'])
    hero['Made'] = dict(made(hero), **{key: got})
    refresh(hero)
    return hero


def as_lit(hero, keys=None, others=()):
    """Everything that waits, answered as it is lit: the four who came ready, and the bots."""
    for _ in range(12):
        left = [k for k in due(hero) if keys is None or k in keys]
        if not left:
            break
        put(hero, left[0], Page(hero, left[0], others=others).got())
    return hero


# ---------------------------------------------------------------- the pages
def leans(hero):
    """The abilities in the order this hero needs them: what their blow is rolled with, then hit points, then as they stand."""
    from . import fight
    by = fight.KIT.get(hero['Class'], fight.KIT['Fighter'])['Attack'][1]
    ab = hero['Abilities']
    main = {'Cleric': ['STR', 'WIS'], 'Paladin': ['STR', 'CHA'], 'Bard': ['DEX', 'CHA'], 'Monk': ['DEX', 'WIS']}.get(hero['Class'], [by])
    return main + [k for k in sorted(rules.ABILITIES, key=lambda k: (-ab[k], k)) if k not in main]


def best_points(hero, among, n):
    """Where a plain player puts n points: whatever lifts the most modifiers, the ones this hero leans on first."""
    ab, lean = hero['Abilities'], leans(hero)
    worth = {k: 12 - 2 * lean.index(k) if lean.index(k) < 2 else 7 if k == 'CON' else 4 - lean.index(k) * .5 for k in rules.ABILITIES}
    best = None
    for a in among:
        for b in among:
            for c in (among if n > 2 else ('',)):
                p = {}
                for k in (a, b, c):
                    if k:
                        p[k] = p.get(k, 0) + 1
                if any(v > 2 or ab[k] + v > MOST for k, v in p.items()):
                    continue
                s = sum(worth[k] * (rules.mod(ab[k] + v) - rules.mod(ab[k])) + .1 * worth[k] * v for k, v in p.items())
                if best is None or s > best[0] + 1e-9:
                    best = (s, p)
    return best[1] if best else {}


class Page(object):
    """One question: rows to press, and what each of them would do. kind of row: 'one' (this or another of its kind), 'point' (0, 1 or 2), 'many' (some of a list)."""
    first, note = False, ''                                 # on the first pages; what the last press said

    def __init__(self, hero, key, with_=(), others=()):
        from . import skills
        self.hero, self.key = hero, key
        self.pts, self.pick, self.many, self.at = {}, '', [], 0
        self.with_ = tuple(with_)                           # skills this hero is getting elsewhere on the first pages
        has = set(hero['Skills']) | set(self.with_)
        asked = skills.asked()
        self.free = [s for s in sorted(rules.SKILLS) if s not in has]
        need = lambda s: (s in others, -asked[s], s)        # what the road asks for most and nobody of the four is good at
        by_need = sorted(self.free, key=need)
        if key == 'back':
            self.rows = [('one', b) for b in sorted(BACKGROUNDS)]
            self.pick, self.n = CAME_FROM.get(hero['Class'], 'Soldier'), 3
            self._points()
        elif key == 'people':
            self.free = [s for s in (KEEN if hero['Species'] == 'Elf' else sorted(rules.SKILLS)) if s not in has] or by_need[:3]
            self.rows, self.n = [('one', s) for s in self.free], 0
            self.pick = min(self.free, key=need)
        elif key == 'style':
            self.rows, self.n = [('one', s) for s in sorted(STYLES)], 0
            self.pick = 'Archery' if hero['Class'] in BOWS else 'Defense'
        elif key.endswith('s'):
            self.rows, self.n = [('many', s) for s in self.free], 3
            self.many = by_need[:3]
        else:
            self.n = 2
            self.pts = best_points(hero, rules.ABILITIES, 2)
            self.rows = [('point', k) for k in rules.ABILITIES] + [('one', f) for f in sorted(FEATS) if f not in feats(hero)]
        self.at = next((i for i, (_, k) in enumerate(self.rows) if k == self.pick or k in self.pts or k in self.many), 0)

    def _points(self):
        among = BACKGROUNDS[self.pick][1]
        self.pts = best_points(self.hero, among, 3)
        self.rows = [('one', b) for b in sorted(BACKGROUNDS)] + [('point', k) for k in among]

    # ---- what the window shows
    def title(self):
        n, k = self.hero['Name'].strip() or 'this hero', self.key
        return ('What did %s do before the road?' % n if k == 'back' else 'And what else is %s good at?' % n if k == 'people' else 'How does %s fight?' % n if k == 'style'
                else 'Three more things %s is good at' % n if k.endswith('s') else '%s, level %s: what has the road made of them?' % (n, k))

    def lead(self):
        k = self.key
        if k == 'back':
            return 'Two skills, and three points on its own three abilities: 2 and 1, or 1 on each.'
        if k == 'people':
            return 'An elf notices things: one of these is theirs.' if self.hero['Species'] == 'Elf' else 'A human learns quickly: one more skill, any.'
        if k == 'style':
            return 'One way of fighting, learned for good.'
        if k.endswith('s'):
            return self.left() or 'Three are picked. Pressing another puts the first of them back.'
        return 'Two points, on one ability or on two. Or one of the feats, and no points.%s' % ('' if self.pick or not self.left() else ' ' + self.left())

    def left(self):
        """What is still to be picked, or ''."""
        n = self.n - (len(self.many) if self.key.endswith('s') else sum(self.pts.values()))
        if self.key != 'back' and self.pick:
            return ''
        return '' if n <= 0 else '%s point%s left.' % (PLAINLY[n].capitalize(), '' if n == 1 else 's') if not self.key.endswith('s') else '%s to go.' % PLAINLY[n].capitalize()

    def on(self, i):
        kind, k = self.rows[i]
        return self.pts.get(k, 0) if kind == 'point' else int(k == self.pick) if kind == 'one' else int(k in self.many)

    def why_not(self, i):
        """'' or why this row does nothing for this hero."""
        kind, k = self.rows[i]
        cls, ab = self.hero['Class'], self.hero['Abilities']
        if kind == 'point' and ab[k] >= MOST:
            return 'It is %d already, and nobody goes higher.' % MOST
        if k == 'Archery' and cls not in BOWS:
            return 'It is for a bow, and theirs is a sword.'
        if k == 'Great Weapon' and cls in BOWS:
            return 'It is for a blade in both hands, and theirs is a bow.'
        if k == 'Savage Attacker' and cls in SPELLS:
            return 'It is for a weapon, and theirs is a spell.'
        if k == 'Grappler' and cls not in NEAR:
            return 'It takes a hand on somebody, and they strike from far away.'
        if k == 'Grappler' and max(ab['STR'], ab['DEX']) < 13:
            return 'It wants 13 Strength or Dexterity.'
        return ''

    def right(self, i):
        """The number at the end of a row."""
        kind, k = self.rows[i]
        ab = self.hero['Abilities']
        if kind == 'point':
            n = self.pts.get(k, 0)
            if self.pick and self.key != 'back':
                n = 0
            return '%d, %+d' % (ab[k], rules.mod(ab[k])) if not n else '%d, %+d   was %d, %+d' % (ab[k] + n, rules.mod(ab[k] + n), ab[k], rules.mod(ab[k]))
        if k in BACKGROUNDS:
            return ', '.join(BACKGROUNDS[k][0])
        return 'd20%+d  %s' % (rules.mod(ab[rules.SKILLS[k]]) + rules.proficiency(self.hero.get('Level', 1)), rules.SKILLS[k]) if k in rules.SKILLS else SHORT.get(k, '')

    def name(self, i):
        kind, k = self.rows[i]
        return LONG[k] if kind == 'point' else k

    def says(self, i):
        """The row the player is on, in full."""
        from . import skills
        kind, k = self.rows[i]
        if kind == 'point':
            out = [USES[k][:1].upper() + USES[k][1:] + '.'] + self.would(k)
        elif k in BACKGROUNDS:
            sk, among, line = BACKGROUNDS[k]
            both = [s for s in sk if s in self.hero['Skills'] or s in self.with_]
            out = [line, 'Good at %s and %s. Its points go to %s, %s and %s.' % (sk + tuple(LONG[a] for a in among))]
            out += [('A %s learns %s anyway, so another of theirs takes its place.' % (self.hero['Class'].lower(), ' and '.join(both))) if self.first else 'They are good at %s already, so this gives them less.' % ' and '.join(both)] if both else []
        elif k in rules.SKILLS:
            out = [skills.SAYS[k], skills.often(k)]
        else:
            out = [STYLES.get(k) or FEATS[k]]
            if k == 'Grappler' and not self.why_not(i):
                a = self.grip()
                out.append('%s goes from %d to %d.' % (LONG[a], self.hero['Abilities'][a], self.hero['Abilities'][a] + 1))
        return out + [self.why_not(i)] * bool(self.why_not(i))

    def would(self, k):
        """What one more point, or two, on an ability does for this hero, said plainly."""
        from . import fight
        ab = self.hero['Abilities']
        n = self.pts.get(k, 0) if not self.pick or self.key == 'back' else 0
        up = rules.mod(ab[k] + n) - rules.mod(ab[k])
        if not n:
            return ['An even number counts, an odd one waits: %d gives %+d, and %d would give %+d.' % (ab[k], rules.mod(ab[k]), ab[k] + 1, rules.mod(ab[k] + 1))] if ab[k] < MOST else []
        if not up:
            return ['%d counts as much as %d did. The next point is the one that counts.' % (ab[k] + n, ab[k])]
        lv, cls = self.hero.get('Level', 1), self.hero['Class']
        kit = fight.KIT.get(cls, fight.KIT['Fighter'])
        out = ['%d more to hit and %d more damage with the %s' % (up, up, kit['Attack'][0])] if kit['Attack'][1] == k else []
        if k == 'CON':
            out.append('%d more hit points' % (up * lv))
        if k in WORN.get(cls, ()):
            out.append('%d more on the armour class' % up)
        sk = [s for s in self.hero['Skills'] if rules.SKILLS[s] == k]
        if sk:
            out.append('%d more on %s' % (up, ' and '.join(sk) if len(sk) < 3 else ', '.join(sk[:-1]) + ' and ' + sk[-1]))
        return [('For %s: ' % (self.hero['Name'].strip() or 'them')) + ', '.join(out) + '.'] if out else ['%+d on every roll with it, from %+d.' % (rules.mod(ab[k] + n), rules.mod(ab[k]))]

    def grip(self):
        """The ability a Grappler gets a point on: the one that is odd, else the higher."""
        ab = self.hero['Abilities']
        return max((a for a in ('STR', 'DEX')), key=lambda a: (ab[a] < MOST, ab[a] >= 13, ab[a] % 2, ab[a]))

    # ---- what the player does
    def press(self, i):
        """One press on a row. Returns a line to say, or ''."""
        self.at = i
        kind, k = self.rows[i]
        no = self.why_not(i)
        if no:
            return no
        if kind == 'many':
            if k in self.many:
                self.many.remove(k)
                return ''
            gone = self.many.pop(0) if len(self.many) >= self.n else ''
            self.many.append(k)
            return '%s made room for it.' % gone if gone else ''
        if kind == 'one':
            if self.key == 'back':
                if self.pick != k:                          # the one that is lit already keeps the points as they were put
                    self.pick = k
                    self._points()
            elif self.pick == k and self.key not in ('people', 'style'):      # a feat put down again: the points come back
                self.pick = ''
            else:
                self.pick = k
            return ''
        if self.key != 'back' and self.pick:
            self.pick, self.pts = '', {}
        n = self.pts.get(k, 0)
        room = min(2, MOST - self.hero['Abilities'][k])
        if n >= room:
            self.pts.pop(k, None)
            return ''
        said = ''
        if sum(self.pts.values()) >= self.n:                # it comes from another
            frm = max((q for q in self.pts if q != k), key=lambda q: self.pts[q], default='')
            if not frm:
                self.pts.pop(k, None)
                return ''
            self.pts[frm] -= 1
            said = 'The point came from %s.' % LONG[frm]
            if not self.pts[frm]:
                self.pts.pop(frm)
        self.pts[k] = n + 1
        return said

    def ready(self):
        return not self.left()

    def got(self):
        """The answer, for put()."""
        if self.key == 'back':
            return dict({'Name': self.pick}, **self.pts)
        if self.key == 'people':
            return {'Skills': [self.pick]}
        if self.key == 'style':
            return {'Style': self.pick}
        if self.key.endswith('s'):
            return {'Skills': list(self.many)}
        if self.pick:
            return dict({'Feat': self.pick}, **({self.grip(): 1} if self.pick == 'Grappler' else {}))
        return dict(self.pts)

    def set(self, got):
        """The page as it was answered before (the first pages can be opened again)."""
        got = got or {}
        if self.key == 'back' and got.get('Name') in BACKGROUNDS:
            self.pick = got['Name']
            self._points()
            self.pts = {k: got[k] for k in rules.ABILITIES if got.get(k)}
        elif self.key == 'people' and (got.get('Skills') or [''])[0] in self.free:
            self.pick = got['Skills'][0]
        elif self.key == 'style' and got.get('Style'):
            self.pick = got['Style']
        self.at = next((i for i, (_, k) in enumerate(self.rows) if k == self.pick), self.at)
        return self


def said(hero, key, got):
    """One line on what was chosen, for the news and the hero's life."""
    n = hero['Name']
    if key == 'back':
        b = got['Name']
        return '%s was %s %s before the road: good at %s and %s. %s' % (n, 'an' if b[0] in 'AEIOU' else 'a', b.lower(), *BACKGROUNDS[b][0], points_said(hero, got))
    if key == 'style':
        return '%s fights with a style now: %s. %s' % (n, got['Style'], STYLES[got['Style']])
    if key == 'people' or key.endswith('s'):
        s = got['Skills']
        return '%s is good at %s now.' % (n, s[0] if len(s) == 1 else ', '.join(s[:-1]) + ' and ' + s[-1])
    if got.get('Feat'):
        return '%s: %s. %s' % (n, got['Feat'], FEATS[got['Feat']])
    return '%s: %s' % (n, points_said(hero, got))


def life_said(hero, key, got):
    """The same, for the hero's life so far: no numbers there."""
    if key == 'back':
        return 'Had been %s %s, before the road.' % ('an' if got['Name'][0] in 'AEIOU' else 'a', got['Name'].lower())
    if key == 'style':
        return {'Archery': 'Learned to wait half a breath longer before letting go.', 'Defense': 'Learned to be where the blow is not.', 'Great Weapon': 'Learned to put both hands to it.'}[got['Style']]
    if got.get('Skills'):
        s = got['Skills']
        return 'Got good at %s.' % (s[0] if len(s) == 1 else ', '.join(s[:-1]) + ' and ' + s[-1]).lower()
    if got.get('Feat'):
        return {'Alert': 'Sleeps with one eye open now, and says it is the other one.', 'Savage Attacker': 'Has stopped being careful with the second half of a blow.',
                'Skilled': 'Asked a great many questions, and wrote down the answers.', 'Grappler': 'Found out that a hand on the collar settles most things.'}[got['Feat']]
    two = [LONG[k].lower() for k in rules.ABILITIES if got.get(k)]
    return 'Grew in %s.' % ' and '.join(two)


def points_said(hero, got):
    P = [k for k in rules.ABILITIES if got.get(k)]
    if not P:
        return ''
    out = ['%s %d' % (LONG[k], hero['Abilities'][k]) for k in P]
    return (out[0] if len(out) == 1 else ', '.join(out[:-1]) + ' and ' + out[-1]) + ' now.'


def points_short(got):
    """'+2 STR, +1 CON' for a row."""
    return ', '.join('+%d %s' % (got[k], k) for k in sorted(rules.ABILITIES, key=lambda k: -int(got.get(k, 0))) if got.get(k))
