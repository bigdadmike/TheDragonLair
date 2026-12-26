"""The book's Paths (0.10.0; chapter 5; Gandor 12-23 04:40: "Yes, and your starred readings stand as first settings"), and what each class has at level 7.

One of two for each class, at level 3; its next step at 6 and at 10. Somebody the player makes picks theirs on a page of their own; the four of the
Chronicles have theirs from level 6 (Marcus a Relic Hunter, Flavia a Breachfire Adept, Jonah a Smuggler, Nyx an Artificer), so that the Prelude's
measured fights stand. This file says who has what, and does what happens in a city's fight (rules.Fight calls it); the Prelude's fights are game.py's,
a check round is rounds.py's, a dive metasphere.py's. Nothing here is drawn. Words are stand-ins (Duet) until Shakespeare has read them.

Once a day, and once between two rests: ready(h, key) and spend(h, key, 'rest'). They are kept on the row, and a rest clears them.
Gandor's limit: nothing that is once a day takes away a fight or a round that the story stands on. So the two ways out of a night are offered at a night's
trouble only (nights.py), a failed round is forgotten nowhere in a finale (rounds.roll final=True), one sentry turns only on a company's net."""
from . import grow, moves

ON = True
PATHS = {'Riftblade': ('Breachfire Adept', 'Mirror Edge'), 'Vaultbreaker': ('Relic Hunter', 'Vaultshadow'), 'Riftwalker': ('Breachwalker', 'Metasphere Oracle'),
         'Breacher': ('Demolitionist', 'Smuggler'), 'Null-Tech': ('Warden', 'Saboteur'), 'Technowarlock': ('Glyph Weaver', 'Corruption Embodied'),
         'Technomancer': ('Metasphere Oracle', 'Artificer'), 'Breach Medic': ('Field Surgeon', 'Purifier')}
FOUR = {'marcus': 'Relic Hunter', 'flavia': 'Breachfire Adept', 'jonah': 'Smuggler', 'nyx': 'Artificer'}
FROM = 6                                                             # the four, from this level

# (class, path): what the choice is in a line, then what it does at 3, 6 and 10
WORDS = {
    ('Riftblade', 'Breachfire Adept'): ('The edge burns, and shows them to everybody.',
        'After your Breach Edge, the next blow at that foe has advantage, whoever strikes it.',
        'And while it burns, that foe\'s next attack is at disadvantage.',
        'Once a day, your Breach Edge burns every other foe as well. A Dexterity save halves it.'),
    ('Riftblade', 'Mirror Edge'): ('You have met the other one, and you are on speaking terms.',
        'Whoever misses you is cut by your reflection: 1d6.',
        'Advantage on Wisdom saves, and on whatever comes at you out of a mirror.',
        'Once a day, against more than one of them, your reflection fights beside you until something hits it.'),
    ('Vaultbreaker', 'Relic Hunter'): ('You know what a thing is when you pick it up.',
        'Advantage on Vaultlore, and no relic burns you or eats at you when you lift it.',
        'Once a day, you use what a giver gave you, and it is not used up.',
        'Whatever a giver gave you can be used twice.'),
    ('Vaultbreaker', 'Vaultshadow'): ('Below ground, you are the thing in the dark.',
        'Advantage on Stealth below ground and at night, and in the first round of a fight you always find the gap.',
        'Advantage on Athletics and Acrobatics below ground and at night.',
        'Once a day, a check round that went wrong did not happen: everybody rolls again.'),
    ('Riftwalker', 'Breachwalker'): ('Walls are a matter of opinion.',
        'Once a fight, somebody hits you, and you are ten feet from there. In the Prelude: out of reach is out of reach of guns too.',
        'Once a day, a shut door is no check for you: in a check round, your failed die counts as made.',
        'Once a day, you open a door in the air, and all of you step out of a night\'s trouble.'),
    ('Riftwalker', 'Metasphere Oracle'): ('You hear the net the way other people hear rain.',
        'In a dive, your Wisdom goes on your Integrity.',
        'Between two rests, once: you ask, and an Investigation or an Insight check has advantage.',
        'Once a day, in a check round, the die that matters most is rolled again. You saw it coming.'),
    ('Breacher', 'Demolitionist'): ('You know where to put it.',
        'Your charges do double to anything built.',
        'Once a fight, you throw a charge and strike as well.',
        'Once a day, against three or more, the floor goes: every foe takes 4d6. A Dexterity save halves it.'),
    ('Breacher', 'Smuggler'): ('You know somebody who sells it cheaper.',
        'A quarter off at every stall, once you are in the city.',
        'Once a day, there is a breach grenade in your coat after all.',
        'Once a day, you know a way out of a night\'s trouble.'),
    ('Null-Tech', 'Warden'): ('Nobody goes down in here.',
        'While your field is up, everybody in it has 1 more armor, and it goes up at the start of a fight.',
        'Once a day, whoever would go down in it stays up with 1 hit point, and the field goes out.',
        'The breach does not break in where your field is.'),
    ('Null-Tech', 'Saboteur'): ('Everything with a motor has an off switch.',
        '1d6 more against anything built.',
        'In place of a blow, you make something built lose its turn. (Tech, DC 13, and 3 harder for each time it has worked on the same one)',
        'Once a day, where there are two or more of them, everything with a motor stops for a round.'),
    ('Technowarlock', 'Glyph Weaver'): ('You wrote it on the doorframe an hour ago.',
        'A rite waits for them, if there is more than one: in the first round it goes off by itself, and then you have your turn. It is one of the day\'s.',
        'It is 1 harder to stand against your rites.',
        'Once a day, you speak to it, and the breach does not break in.'),
    ('Technowarlock', 'Corruption Embodied'): ('It is not eating you. You are eating it.',
        'When you spend a Breach Point that you do not have, half the time it adds no Strain.',
        'One rite more a day for each thing the breach has changed in you.',
        'Once a day, on a night when it comes to a fight: with 3 Strain or more you may let all of it go. Your first rite does 5 more for each, and you change.'),
    ('Technomancer', 'Metasphere Oracle'): ('The net remembers, and it tells you.',
        'In the cities\' nets, you see from the door what every node is.',
        'In a dive, your Shock Code strikes with advantage.',
        'Once a day, one of a company\'s sentries is on your side.'),
    ('Technomancer', 'Artificer'): ('It does not need to be pretty.',
        'Your drone carries a medkit: once a fight, 1d6 to whoever is under half.',
        'You have a second drone.',
        'Once a day, a grenade that was thrown is built again out of what lies around.'),
    ('Breach Medic', 'Field Surgeon'): ('Hold still. This is the easy part.',
        'A 1 on your medkit dice is rolled again.',
        'Whoever you see to in a fight can take your level in damage more, until it is over.',
        'Once a day, you take the mark of a mutation off somebody. The gift stays.'),
    ('Breach Medic', 'Purifier'): ('What the breach put there, you can ask to leave.',
        'When you take Strain off somebody, you take 2.',
        'When the mutation die goes against somebody beside you, it is rolled again, and the second one counts.',
        'Once a day, somebody loses one mutation, the gift and the mark. They say which.')}
SEVEN = {'Riftblade': ('Flow of the Rift', 'when a blow would put you down, or take a fifth of what you have, 1 Breach Point takes half of it, once a round.'),
         'Vaultbreaker': ('Evasion', 'when the breach breaks in, a save made is no damage at all, and one missed is half.'),
         'Riftwalker': ('Unseen', 'cameras and sensors do not see you: advantage on Stealth.'),
         'Breacher': ('Shaped Charge', 'a charge takes three of them, and none of you.'),
         'Null-Tech': ('Hardened', 'once a day, Strain that would come to you does not.'),
         'Technowarlock': ('Steady the Distortion', 'once a fight, a foe that stood against your rite has to do it again.'),
         'Technomancer': ('Overclock', 'with 1 Breach Point, Patch runs, and your code strikes as well.'),
         'Breach Medic': ('Steady Hands', 'when somebody goes down, your medkit is there at once, once a round.')}
AT = (3, 6, 10)


def recipe(h):
    return h.get('Own') or h.get('own')


def path(h):
    """The Path of a Prelude hero or a city row, or None."""
    r = recipe(h)
    if r:
        return r.get('Path') if r.get('Path') in PATHS.get(moves.cls(h), ()) else None
    return FOUR.get(h.get('key') or h.get('Name', '').split(' ')[0].lower()) if moves.level(h) >= FROM else None


def on(h, name, lv=3):
    return ON and moves.level(h) >= lv and path(h) == name


def oracle(h, cls, lv=3):
    """The two Oracles share a name."""
    return on(h, 'Metasphere Oracle', lv) and moves.cls(h) == cls


def seven(h, cls):
    return ON and moves.level(h) >= 7 and moves.cls(h) == cls


def asks(h):
    """Somebody made before there were Paths, who has still to say."""
    r = recipe(h)
    return bool(ON and r and r.get('Class') in PATHS and not r.get('Path'))


def steps(cls, name, level=10):
    """[(level, what it does)], as far as this level."""
    return [(lv, WORDS[cls, name][i + 1]) for i, lv in enumerate(AT) if level >= lv]


def lines(h):
    """For the card and the crew's side: the Path, a line for each step they have, and level 7."""
    cls, p, o = moves.cls(h), path(h), []
    if ON and p:
        got = [w for _, w in steps(cls, p, moves.level(h))]
        o = ['%s: %s' % (p, got[0])] + got[1:]
    if ON and cls in SEVEN and seven(h, cls):
        o.append('%s: %s' % SEVEN[cls])
    return o


def brought(a, b):
    """What a new level brought: a line each, small letter first."""
    was = lines(a)
    return [x[:1].lower() + x[1:].rstrip('.') if ': ' not in x[:24] else x.rstrip('.') for x in lines(b) if x not in was]


# ------------------------------------------------------------------ once a day, and once between two rests
def ready(h, key):
    return key not in (h.get('once') or {})


def spend(h, key, until='day'):
    h.setdefault('once', {})[key] = until


def rested(h, long_=False):
    if long_:
        h.pop('once', None)
    elif h.get('once'):
        h['once'] = {k: v for k, v in h['once'].items() if v != 'rest'}
        if not h['once']:
            h.pop('once')


# ------------------------------------------------------------------ a check
def lean(h, skill, dark=False):
    """(1, why) where a Path or level 7 has them roll it twice; (0, '')."""
    if grow.has(h, 'Reflected Resilience') and skill in ('Perception', 'Wisdom save'):
        return 1, 'Reflected Resilience'
    if dark and skill == 'Stealth' and grow.has(h, 'Vaultshadow'):
        return 1, 'below ground'
    if not ON:
        return 0, ''
    if skill == 'Vaultlore' and on(h, 'Relic Hunter'):
        return 1, 'Relic Hunter'
    if dark and (skill == 'Stealth' and on(h, 'Vaultshadow') or skill in ('Athletics', 'Acrobatics') and on(h, 'Vaultshadow', 6)):
        return 1, 'Vaultshadow'
    if skill == 'Stealth' and seven(h, 'Riftwalker'):
        return 1, 'Unseen'
    if skill == 'Wisdom save' and on(h, 'Mirror Edge', 6):
        return 1, 'Mirror Edge'
    return 0, ''


DOORS = ('Stealth', 'Athletics', 'Acrobatics', 'Sleight of Hand', 'Tech')   # a shut door is one of these


# ------------------------------------------------------------------ a city's fight. f: rules.Fight
def live(f):
    return sorted([x for x in f.foes if x['hp'] > 0], key=lambda x: x['hp'])


def key_mod(p):
    """What a class works by, for a save against it."""
    from . import own, rules
    return max(rules.mod(p[k.lower()]) for k in own.CLASSES[p['cls']]['key'])


def save_dc(p):
    return 8 + moves.prof(p) + key_mod(p)


def before(f, p):
    """At the start of somebody's turn: what goes off by itself, or first. How many blows it costs them."""
    from . import rules
    D, L, cost = f.dice, live(f), 0
    if not L or not ON:
        return 0
    if on(p, 'Warden') and not f.warden() and p.get('fields_left', moves.prof(p)) > 0 and f.rnd == 1:
        f._field(p)
    if on(p, 'Glyph Weaver') and f.rnd == 1 and len(L) > 1 and p.get('charges', 0) > 0 and ready(p, 'glyph'):
        spend(p, 'glyph', 'rest')
        f._throw(p, 'waiting rite')
    if on(p, 'Mirror Edge', 10) and f.rnd == 1 and len(L) > 1 and ready(p, 'reflection'):
        spend(p, 'reflection')
        p['mirror'] = True
        f.log.append("%s's reflection steps out beside them" % p['name'])
    if on(p, 'Artificer') and ready(p, 'dronekit'):
        low = min(f.crew, key=lambda q: q['hp'] / float(q['hp_max']))
        if low['hp'] < low['hp_max'] / 2.0:
            spend(p, 'dronekit', 'rest')
            got = min(low['hp_max'] - low['hp'], D.randint(1, 6))
            low['hp'] += got
            f.log.append("%s's drone lands beside %s: %d back" % (p['name'], low['name'] if low is not p else 'them', got))
    if on(p, 'Saboteur', 6):
        built = [x for x in L if x.get('construct') and not x.get('stopped')]
        if built and on(p, 'Saboteur', 10) and len(built) > 1 and ready(p, 'motors'):
            spend(p, 'motors')
            for x in built:
                x['stopped'] = True
            f.log.append('%s holds up a hand, and everything with a motor stops' % p['name'])
            cost = 1
        elif built:
            t = max(built, key=lambda x: x['dmg'])
            n = D.randint(1, 20)
            cost = 1
            if n + rules.skill_bonus(p, 'Tech') >= 13 + LEARNS * t.get('was_stopped', 0):
                t['stopped'] = True
                t['was_stopped'] = t.get('was_stopped', 0) + 1
                f.log.append('%s finds the switch: %s stops' % (p['name'], t['n']))
            else:
                m = f.missed_switch = getattr(f, 'missed_switch', 0) + 1                # 0.10.2 (by hand): the same nine words, seven rounds out of eight
                f.log.append(NO_SWITCH[(m - 1) % len(NO_SWITCH)] % {'p': p['name'], 't': t['n']})
    return cost


LEARNS = 3                                             # 0.10.2 (Gandor 12-23 10:02): each stop makes the next one on the same thing 3 harder with counts
NO_SWITCH = ('%(p)s does not find the switch on %(t)s', '%(p)s has two fingers on the switch, and %(t)s turns away', '%(p)s finds a panel on %(t)s, and nothing behind it',
             '%(p)s goes in for the switch again, and comes away with nothing', '%(p)s was sure that it was on the left')      # STAND-INS (Duet)


def floor(f, p):
    """Demolitionist, level 10: True when that was the turn."""
    L = live(f)
    if not on(p, 'Demolitionist', 10) or len(L) < 3 or not ready(p, 'floor'):
        return False
    from . import rules
    spend(p, 'floor')
    f.log.append('%s brings the floor down under them' % p['name'])
    dm = rules._dd(f.dice, 4, 6)
    for x in L:
        got = dm if f.dice.randint(1, 20) + x['sv'] < save_dc(p) else dm // 2
        x['hp'] -= got
        f.log.append("%s's floor: %s takes %d" % (p['name'], x['n'], got))
    return True


def burned(f, p, t, n):
    """A Breach Edge has landed for n."""
    if not on(p, 'Breachfire Adept'):
        return
    t['lit'] = True
    if on(p, 'Breachfire Adept', 6):
        t['singed'] = True
    rest = [x for x in live(f) if x is not t]
    if on(p, 'Breachfire Adept', 10) and rest and ready(p, 'burn all'):
        spend(p, 'burn all')
        for x in rest:
            got = n if f.dice.randint(1, 20) + x['sv'] < save_dc(p) else n // 2
            x['hp'] -= got
            f.log.append("%s's edge burns wider: %s takes %d" % (p['name'], x['n'], got))


def catches(p):
    """How many a charge takes."""
    return 3 if seven(p, 'Breacher') else 2


def chance(f, p, n):
    """How often Exploit finds its gap."""
    return 1.0 if f.rnd == 1 and on(p, 'Vaultshadow') else n


def extra_rites(p):
    """Corruption Embodied, from level 6: one for each mutation."""
    return len(p.get('mutation_list') or ()) if on(p, 'Corruption Embodied', 6) else 0


# ------------------------------------------------------------------ the city, outside a fight
BELOW = ('the-underveil', 'the-below-water', 'the-old-city-archive')       # where a Vaultshadow is at home in daylight as well


def ground(c, down=None):
    """What is over their heads, by where the city says they are. down: True on a shaft or a stair (played: at the bottom of Deep 43 a Vaultshadow climbed like anybody else),
    False where the day has taken them out into the open (and the walls came with Bex Harrow to a folding table in a field)."""
    from . import city, flaws
    deep = bool(c['at'] in BELOW or c.get('delve')) if down is None else down
    for h in c['crew']:
        for k, v in (('below', deep or city.night(c)), ('under', deep and flaws.has(h, 'Claustrophobia'))):
            if v:
                h[k] = True
            else:
                h.pop(k, None)                                     # asking changes nothing in an old game


def _able(c, name, lv, key):
    return next((h for h in c['crew'] if h['hp'] > 0 and on(h, name, lv) and ready(h, key)), None)


def keeps(crew, t):
    """A Relic Hunter, and what a giver gave you: once a day it is not used up (6), and each of them has two uses (10). Whose doing it is, or None."""
    h = next((h for h in crew if on(h, 'Relic Hunter', 6)), None)
    if h and ready(h, 'not used up'):
        spend(h, 'not used up')
        return h['name']
    if h and on(h, 'Relic Hunter', 10) and not t.get('once'):
        t['once'] = True
        return h['name']
    return None


def ways(c):
    """Out of a night's trouble, once a day each; and a Technowarlock who would let all of it go, on a night when it comes to a fight."""
    o = []
    h = _able(c, 'Breachwalker', 10, 'a door')
    if h:
        o.append({'cmd': 'night door', 'label': '%s opens a door in the air, and you are not here (once a day)' % h['name'], 'pct': None})
    h = _able(c, 'Smuggler', 10, 'a way out')
    if h:
        o.append({'cmd': 'night way', 'label': '%s knows a way out of here (once a day)' % h['name'], 'pct': None})
    h = burner(c)
    if h:
        o.append({'cmd': 'night burn', 'label': 'Fight, and %s lets all of it go: the first rite does %d more, the %d Strain is gone, and a mutation comes (once a day)' % (h['name'], 5 * h['strain'], h['strain']), 'pct': None})
    return o


def burner(c):
    h = _able(c, 'Corruption Embodied', 10, 'let go')
    return h if h and h['strain'] >= 3 and h.get('charges', 0) > 0 else None


def gone(c, way):
    if way == 'door':
        h = _able(c, 'Breachwalker', 10, 'a door')
        spend(h, 'a door')
        return '%s puts a hand flat on nothing, and pushes. On the other side of it is a street two streets from here. The last of you pulls it to.' % h['name']
    h = _able(c, 'Smuggler', 10, 'a way out')
    spend(h, 'a way out')
    return '%s says "this way", in the voice of somebody who has paid for it. A yard, a ladder, a kitchen where nobody looks up. Then a street with nobody in it.' % h['name']


def lets_go(c, out):
    h = burner(c)
    spend(h, 'let go')
    h['burn'] = True
    out.append('%s stops holding it.' % h['name'])


def held(h):
    return [m for m in h.get('mutation_list') or () if isinstance(m, dict)]


def takers(c):
    """A Field Surgeon and a Purifier, from level 10: once a day each, while nothing else is going on."""
    o, all_ = [], [m for h in c['crew'] for m in held(h)]
    h = _able(c, 'Field Surgeon', 10, 'a mark')
    if h and any(m.get('Mark') for m in all_):
        o.append({'cmd': 'taking mark', 'label': '%s takes a mark off somebody, and leaves the gift (once a day)' % h['name'], 'pct': None})
    h = _able(c, 'Purifier', 10, 'a mutation')
    if h and all_:
        o.append({'cmd': 'taking both', 'label': '%s asks a mutation to leave, the gift and the mark (once a day)' % h['name'], 'pct': None})
    return o


def taking(c):
    mark = c['taking'] == 'mark'
    o = [{'cmd': None, 'head': True, 'label': 'Whose mark goes? What the breach gave with it stays.' if mark else 'What goes? The gift and the mark go together, and they say which.', 'pct': None}]
    for i, h in enumerate(c['crew']):
        for j, m in enumerate(h.get('mutation_list') or ()):
            if isinstance(m, dict) and (m.get('Mark') or not mark):
                low = lambda w: w[:1].lower() + w[1:]
                o.append({'cmd': 'taking %d %d' % (i, j), 'label': '%s: %s%s' % (h['name'], low(m['Mark']) if mark else low(m['Gift']), ' (it came with: %s)' % low(m['Gift']) if mark else ', and %s' % low(m['Mark']) if m.get('Mark') else ''), 'pct': None})
    return o + [{'cmd': 'taking back', 'label': 'Leave everybody as they are', 'pct': None}]


def take(c, cmd, out):
    v = cmd.split()
    if v[1] in ('mark', 'both'):
        c['taking'] = v[1]
        return
    kind = c.pop('taking')
    if v[1] == 'back':
        return
    h = c['crew'][int(v[1])]
    m = h['mutation_list'][int(v[2])]
    if kind == 'mark':
        by = _able(c, 'Field Surgeon', 10, 'a mark')
        spend(by, 'a mark')
        gone_ = m['Mark']
        left = [dict(x, Mark='', MarkRule='') if x is m else x for x in h['mutation_list']]
    else:
        by = _able(c, 'Purifier', 10, 'a mutation')
        spend(by, 'a mutation')
        gone_ = m['Gift']
        left = [x for x in h['mutation_list'] if x is not m]
    anew(h, left)
    who = 'themselves' if by is h else h['name']
    out.append(('%s works on %s for an hour with the door shut. The mark is gone: %s. The rest of it stays.' if kind == 'mark' else
                '%s sits with %s until it is dark, and talks to it. In the end it goes: %s, and what came with it.') % (by['name'], who, gone_[:1].lower() + gone_[1:]))
    from . import city
    city._note(c, 'TAKEN %s %s' % (h['name'], gone_))


def anew(h, entries):
    """The same row with other gifts and marks on it, and everything spent still spent."""
    from . import rules
    n = rules.resheet([dict(h, mutation_list=[dict(m) for m in entries])], h['level'])[0]
    n.setdefault('mutation_list', [])
    worn = {'hp': 'hp_max', 'bp': 'bp_max'}
    for k, v in h.items():
        if k in ('hp', 'bp', 'charges', 'medkit', 'hd', 'once', 'fields_left', 'runs_left', 'integrity', 'bled') or k not in n:
            n[k] = v
    for k, most in worn.items():
        if k in n and most in n:
            n[k] = min(n[k], n[most])
    n['mutations'] = len(entries)
    h.clear()
    h.update(n)
