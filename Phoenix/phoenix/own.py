"""Make your own crew (GEM-715, 0.8.2; the book, chapters 3 to 5). No drawing here.

A person is a recipe: plain data, the player's answers. sheet(recipe, level) makes from it the same row that rules.py has for the four
of the Chronicles, at any level from 3 to 10, by the book's class tables; hero(recipe, level) makes the Prelude's hero from that row.
The four are never touched: they play from their own rows, die for die.

The pages are a state too: st['Own'], on the screen 'own'. options(st) is what can be pressed; act(st, cmd) does it.
"""
import random

from . import dice, flaws, moves, paths

AB = ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA')
AB_NAME = {'STR': 'Strength', 'DEX': 'Dexterity', 'CON': 'Constitution', 'INT': 'Intelligence', 'WIS': 'Wisdom', 'CHA': 'Charisma'}
ARRAY = [15, 14, 13, 12, 10, 8]
ORIGINS = ('Human', 'Lazarus-born', 'Vaultborn', 'Synthetic', 'Riftborn')
SHOWN = {'Vaultborn': 'Deepborn'}                                  # 0.8.4: what a player reads. The key stays, so everybody made before still opens
AFFINITY = ('Low', 'Moderate', 'High')
CAN = {'Human': AFFINITY, 'Lazarus-born': ('Low', 'Moderate'), 'Vaultborn': ('Moderate', 'High'), 'Synthetic': ('Low', 'Moderate'), 'Riftborn': ('High',)}
FREE = ('Human', 'Lazarus-born')                                    # Skilled; the original's knack: one skill of any kind
KNOWS = {'Vaultborn': ('Metasphere',), 'Synthetic': ('Metasphere',)}
TRAITS = ('Annunaki Blood', 'Breach Affinity', 'Breachfire Conduit')  # of the book's twelve, the ones this game can keep its word on
SKILLS = {'Athletics': 'STR', 'Acrobatics': 'DEX', 'Sleight of Hand': 'DEX', 'Stealth': 'DEX',
          'Breachlore': 'INT', 'History': 'INT', 'Investigation': 'INT', 'Metasphere': 'INT', 'Nature': 'INT', 'Religion': 'INT', 'Tech': 'INT', 'Vaultlore': 'INT',
          'Animal Handling': 'WIS', 'Insight': 'WIS', 'Medicine': 'WIS', 'Perception': 'WIS', 'Survival': 'WIS',
          'Deception': 'CHA', 'Intimidation': 'CHA', 'Performance': 'CHA', 'Persuasion': 'CHA'}
# key: the ability the class works by. order: where the scores go when the game suggests. n of skills, and what it always has.
CLASSES = {
    'Riftblade': {'key': ('STR', 'DEX'), 'die': 10, 'saves': ('STR', 'DEX'), 'usual': 'Moderate', 'order': ('STR', 'DEX', 'CON', 'WIS', 'CHA', 'INT'),
                  'n': 2, 'skills': ('Acrobatics', 'Athletics', 'Breachlore', 'Insight', 'Intimidation', 'Perception'), 'has': ()},
    'Vaultbreaker': {'key': ('DEX',), 'die': 8, 'saves': ('DEX', 'INT'), 'usual': 'Low', 'order': ('DEX', 'INT', 'CON', 'WIS', 'CHA', 'STR'),
                     'n': 4, 'skills': ('Acrobatics', 'Athletics', 'Deception', 'History', 'Investigation', 'Perception', 'Sleight of Hand', 'Stealth', 'Vaultlore'), 'has': ()},
    'Riftwalker': {'key': ('DEX',), 'die': 8, 'saves': ('DEX', 'WIS'), 'usual': 'Moderate', 'order': ('DEX', 'WIS', 'CON', 'INT', 'CHA', 'STR'),
                   'n': 4, 'skills': ('Acrobatics', 'Deception', 'Insight', 'Investigation', 'Metasphere', 'Perception', 'Sleight of Hand', 'Stealth'), 'has': ()},
    'Breacher': {'key': ('STR', 'DEX'), 'die': 10, 'saves': ('STR', 'CON'), 'usual': 'Low', 'order': ('STR', 'DEX', 'CON', 'CHA', 'INT', 'WIS'),
                 'n': 2, 'skills': ('Athletics', 'Deception', 'Intimidation', 'Perception', 'Sleight of Hand', 'Tech'), 'has': ()},
    'Null-Tech': {'key': ('CON',), 'die': 10, 'saves': ('CON', 'INT'), 'usual': 'Low', 'order': ('CON', 'STR', 'DEX', 'INT', 'WIS', 'CHA'),
                  'n': 2, 'skills': ('Athletics', 'Breachlore', 'Investigation', 'Perception', 'Tech', 'Vaultlore'), 'has': ()},
    'Technowarlock': {'key': ('INT',), 'die': 6, 'saves': ('INT', 'WIS'), 'usual': 'High', 'order': ('INT', 'CON', 'DEX', 'WIS', 'CHA', 'STR'),
                      'n': 2, 'skills': ('Breachlore', 'History', 'Insight', 'Investigation', 'Religion', 'Vaultlore'), 'has': ()},
    'Technomancer': {'key': ('INT',), 'die': 8, 'saves': ('INT', 'DEX'), 'usual': 'Low', 'order': ('INT', 'DEX', 'CON', 'WIS', 'CHA', 'STR'),
                     'n': 2, 'skills': ('Investigation', 'Perception', 'Sleight of Hand', 'Stealth', 'Vaultlore'), 'has': ('Metasphere', 'Tech')},
    'Breach Medic': {'key': ('WIS',), 'die': 8, 'saves': ('WIS', 'CON'), 'usual': 'Low', 'order': ('WIS', 'DEX', 'CON', 'INT', 'CHA', 'STR'),
                     'n': 2, 'skills': ('Breachlore', 'Insight', 'Investigation', 'Perception', 'Persuasion', 'Survival'), 'has': ('Medicine',)},
}
AVG = {6: 4, 8: 5, 10: 6}
POWERS = {'The Resistance': 'Stealth', 'The Syndicate': 'Deception', 'The Riftguard': 'Perception', "Sekhet's Guard": 'Insight', 'The Vaultbreakers': 'Vaultlore'}
CHAIRS = ('marcus', 'flavia', 'jonah', 'nyx')
HUES = {'gold': (255, 214, 90), 'violet': (190, 150, 255), 'sand': (225, 205, 165), 'coral': (255, 140, 110), 'sky': (150, 190, 255), 'rose': (230, 170, 210)}   # Dexter, 15:41
SEAT = ('gold', 'sand', 'rose', 'sky')                               # what a chair suggests: nearest to the figure that stands there in every picture
PAGES = ('where', 'changed', 'taught', 'scores', 'owe', 'skills', 'programs', 'path', 'flaws', 'pockets', 'beside', 'here')
SIX = {'where': 0, 'changed': 1, 'taught': 2, 'owe': 3, 'pockets': 4, 'beside': 5}
TEXTS = {'where': 'Saw', 'changed': 'Feels', 'taught': 'Teacher', 'owe': 'Owe', 'pockets': 'Thing', 'beside': 'Bond', 'here': 'Name', 'last': 'Why'}
LONG = {'Teacher': 28, 'Name': 22, 'Thing': 48}


def words():
    from . import game
    return game.data('own_words')


# ------------------------------------------------------------------ the sheet, by the book

S_ = lambda *a: dict(zip(AB, a))
THE_FOUR = {                                                        # 0.10.0: the Chronicles' four as recipes: their own rows of the book, but for what grow.py has to add
    'marcus': dict(Chair=0, Name='Marcus Antonius', Origin='Human', Affinity='Low', Class='Vaultbreaker', Scores=S_(8, 15, 13, 14, 12, 10), Plus2='DEX', Plus1='CON',
                   Skills=['Investigation', 'Perception', 'Stealth', 'Vaultlore'], Free='Tech'),
    'flavia': dict(Chair=1, Name='Flavia Orsini', Origin='Human', Affinity='Moderate', Class='Riftblade', Scores=S_(15, 14, 13, 8, 13, 10), Plus2='STR', Plus1='CON',
                   Skills=['Acrobatics', 'Insight'], Free='Stealth'),
    'jonah': dict(Chair=2, Name='Jonah Cross', Origin='Human', Affinity='Low', Class='Breacher', Scores=S_(15, 14, 13, 10, 8, 13), Plus2='STR', Plus1='CON',
                  Skills=['Athletics', 'Sleight of Hand'], Free='Persuasion'),
    'nyx': dict(Chair=3, Name='Nyx', Origin='Synthetic', Affinity='Low', Class='Technomancer', Scores=S_(8, 14, 13, 15, 12, 10), Plus2='INT', Plus1='DEX', Skills=['Stealth', 'Sleight of Hand'])}


def kept(h):
    """The recipe of a hero or a row, one of the four as well."""
    r = h.get('Own') or h.get('own')
    return r or dict(THE_FOUR[(h.get('key') or h['Name'].split()[0]).lower()], Grow=h.get('grow') or {})


def shift(row, a, b):
    """What the sheet b has over the sheet a, put on a row that is nearly a."""
    for k, v in b.items():
        if k in ('own', 'Own', 'name', 'Name'):
            continue
        w = a.get(k)
        if v == w:
            continue
        if isinstance(v, dict) and isinstance(w, dict) and isinstance(row.get(k), dict):
            row[k] = dict(row[k])
            shift(row[k], w, v)
        elif isinstance(v, (int, float)) and isinstance(w, (int, float)) and k in row:
            row[k] += v - w
        elif isinstance(v, (list, tuple)) and isinstance(w, (list, tuple)) and len(v) == len(w) == len(row.get(k) or ()):
            row[k] = type(row[k])(x + y - z for x, y, z in zip(row[k], v, w))
        else:
            row[k] = v
    return row


def four(key, level, grow):
    """One of the four at a level, with what the player chose for them: (without it, with it), to shift their own row by."""
    r = THE_FOUR[key]
    return sheet(r, level), sheet(dict(r, Grow=grow), level)


def traits(r, level):
    """[(trait, pick)]: the one from the first night, and those of levels 4 and 8."""
    from . import grow
    return grow.picks({'own': r, 'level': level})


def shown(origin):
    return SHOWN.get(origin, origin)


def high(ab, keys):
    return max(keys, key=lambda k: ab[k])


def abilities(r, level=3):
    """The six scores with where you were standing in them, and what levels 4 and 8 add: 2 to the key ability, and what does not fit under
    20 to Constitution (or, for a Null-Tech, to the arm). At 8 the two are split, as the four split theirs."""
    ab = dict(r['Scores'])
    ab[r['Plus2']] += 2
    ab[r['Plus1']] += 1
    c = CLASSES[r['Class']]
    key = high(ab, c['key'])
    other = high(ab, ('STR', 'DEX')) if key == 'CON' else 'CON'
    for lv, n in ((4, 2), (8, 1)):
        got = (r.get('Grow') or {}).get(str(lv)) if level >= lv else None
        if got is not None:                                         # 0.10.0: what they said themselves
            for k in got.get('Up') or ():
                ab[k] = min(20, ab[k] + 1)
        elif level >= lv:
            up = min(n, 20 - ab[key])
            ab[key] += up
            ab[other] = min(20, ab[other] + 2 - up)
    return ab, key


def affinity(r, level=3):
    i = AFFINITY.index(r['Affinity']) + sum(t == 'Breach Affinity' for t, _ in traits(r, level))
    return AFFINITY[min(2, i)]


def trained(r):
    """Every skill this person has, in the order they came by them. The class's own picks first: a Vaultbreaker is best at the first two."""
    out = []
    for s in list(r.get('Skills') or []) + [r.get('Free')] + list(granted(r)):
        if s and s not in out:
            out.append(s)
    return out


def pages(r):
    """0.9.5: the pages this person is asked: programs only of a Technomancer."""
    return [p for p in PAGES if p != 'programs' or (r or {}).get('Class') == 'Technomancer']


def granted(r):
    """The skills nobody had to pick."""
    out = []
    for s in tuple(CLASSES.get(r.get('Class'), {}).get('has', ())) + KNOWS.get(r.get('Origin'), ()) + ((POWERS[r['Power']],) if r.get('Power') else ()) \
            + (('Vaultlore',) if r.get('Trait') == 'Annunaki Blood' else ()):
        if s not in out:
            out.append(s)
    return out


def bp_extra(r, level=3):
    return (1 if r['Origin'] == 'Riftborn' else 0) + sum(t == 'Breachfire Conduit' for t, _ in traits(r, level))


def sheet(r, level=3):
    """The row rules.py keeps for one of the four, for this person."""
    from . import rules
    c, cls, pb = CLASSES[r['Class']], r['Class'], rules.prof(level)
    ab, key = abilities(r, level)
    m = {k: dice.mod(v) for k, v in ab.items()}
    arm = high(ab, ('STR', 'DEX'))
    step = 1 if level < 5 else 2 if level < 9 else 3
    twin = {'name': 'Twin blades', 'bonus': pb + m['DEX'], 'dice': (1, 6), 'plus': m['DEX'],
            'second': {'name': 'second blade', 'bonus': pb + m['DEX'], 'dice': (1, 6), 'plus': 0}}
    extra = {'attacks': 2} if level >= 5 else {}
    ac = 11 + m['DEX']
    if cls == 'Riftblade':
        a = dict({'name': 'Breach blade', 'bonus': pb + m['STR'], 'dice': (1, 10), 'plus': m['STR']} if key == 'STR' else twin,
                 edge=(1, 8), **extra)                                        # Gandor, 16:14: 1d8 at every level, one hit point a level less, and armour as the others'
    elif cls == 'Vaultbreaker':
        a = {'name': 'Rapier', 'bonus': pb + m['DEX'], 'dice': (1, 8), 'plus': m['DEX'], 'exploit': ((level + 1) // 2, 6), 'exploit_chance': .7, 'exploit_name': 'Exploit'}
    elif cls == 'Riftwalker':
        a = dict({'name': 'Rapier', 'bonus': pb + m['DEX'], 'dice': (1, 8), 'plus': m['DEX'], 'exploit': (step, 6), 'exploit_chance': .7,
                  'exploit_name': 'Shadow Strike'}, **extra)             # the other hand is busy: Ghost Step hides them again
    elif cls == 'Breacher':
        gun = {'name': 'Rifle', 'dice': (1, 10)} if key == 'DEX' else {'name': 'Shotgun', 'dice': (2, 4)}
        by = m['DEX'] if key == 'DEX' else max(m['DEX'], m['STR'] - 1)      # as Jonah's shotgun grows on his own row
        a = dict(gun, bonus=pb + by, plus=by, charges=pb + level // 2, charge_dc=8 + pb + m[key], charge_dice=(step + 1, 6), charge_chance=.4,
                 charge_word='charge', **extra)
        ac = 14 + min(2, m['DEX'])
    elif cls == 'Null-Tech':
        a = dict({'name': 'Maul', 'dice': (2, 6)} if arm == 'STR' else {'name': 'Hardened rifle', 'dice': (1, 10)}, bonus=pb + m[arm], plus=m[arm], vs_construct=(2 if r.get('Path') == 'Saboteur' else 1, 6), **extra)
        ac = 14 + min(2, m['DEX'])
    elif cls == 'Technowarlock':
        a = {'name': 'Breachfire lance', 'bonus': pb + m['INT'], 'dice': (2 if level >= 5 else 1, 10), 'plus': 0,
             'charges': pb + level // 2 + 1, 'charge_dc': 8 + pb + m['INT'], 'charge_dice': (step + 2, 6), 'charge_chance': .6, 'charge_word': 'rite', 'channel': pb}
        ac = 13 + m['DEX']                                          # one slot a day goes on the ward (the SRD's Mage Armor)
    elif cls == 'Technomancer':
        a = {'name': 'Shock Code', 'bonus': pb + m['INT'], 'dice': (2 if level >= 5 else 1, 8), 'plus': 0, 'adv_vs_construct': True,
             'drone': {'bonus': pb + m['INT'], 'dice': (2 if level >= 9 else 1, 6 if level < 5 else 8), 'plus': pb}}
    else:
        a = {'name': 'Pistol', 'bonus': pb + m['DEX'], 'dice': (1, 8), 'plus': m['DEX'],
             'medkit': 2 * level, 'medkit_dice': (pb, 8 if level >= 9 else 6), 'medkit_plus': m['WIS']}
        ac = 12 + m['DEX']
    if r['Origin'] == 'Synthetic':
        a['fix'] = (1, 8, 3)                                        # Repaired, not healed: as Nyx's
    sk = {}
    have = trained(r)
    best = list(r.get('Skills') or [])[:3 if level >= 6 else 1] if cls == 'Vaultbreaker' else []      # Expertise: the first they picked, and the tools; two more at 6
    for s in have:
        sk[s] = pb * (2 if s in best or (cls == 'Technomancer' and s == 'Metasphere') else 1) + m[SKILLS[s]]
    for t, p in traits(r, level):                                   # 0.10.0: a Trait at level 4 or 8 that is a number
        if t == 'Annunaki Blood' and t != r.get('Trait'):
            sk['Vaultlore'] = pb * (min(2, 1 + round((sk['Vaultlore'] - m['INT']) / pb)) if 'Vaultlore' in sk else 1) + m['INT']
        elif t == 'Cybernetic Veteran' and p == 'subdermal':
            ac += 1
        elif t == 'Cybernetic Veteran' and p == 'interface':
            sk['Metasphere'] = sk.get('Metasphere', m['INT']) + 1
        elif t == 'Cybernetic Veteran' and p:
            sk[p[5:]] = pb + m[SKILLS[p[5:]]]
    if cls == 'Vaultbreaker':
        sk["thieves' tools"] = 2 * pb + m['DEX']
    per = AVG[c['die']] - (1 if cls == 'Riftblade' else 0)
    s = {'name': r['Name'], 'cls': cls, 'level': level, 'hp_max': max(1, c['die'] - AVG[c['die']] + per + m['CON'] + (level - 1) * max(1, per + m['CON'])), 'ac': ac, 'affinity': affinity(r, level)}
    s.update({k.lower(): v for k, v in ab.items()})
    s.update(dex_save=m['DEX'] + (pb if 'DEX' in c['saves'] else 0), hdie=AVG[c['die']] + m['CON'], hdie_sides=c['die'], skills=sk, attack=a, own=r, bp_extra=bp_extra(r, level))
    rest = {k: a[k] for k in ('charges', 'medkit') if k in a}
    if rest:
        s['per_long_rest'] = rest
    if cls == 'Null-Tech':
        s['field'] = True                                           # Dampening Field: breach surges are halved for everybody beside them
    if r['Origin'] == 'Vaultborn':
        s['forged'] = True                                          # Breach-forged
    return s


def hero(r, level=3):
    """The Prelude's hero, in the shape of data/iconics.json."""
    from . import rules
    s = sheet(r, level)
    a, pb = s['attack'], rules.prof(level)
    ab = {k: s[k.lower()] for k in AB}
    flat = lambda t, plus=0: [t[0], t[1], plus]
    h = {'Name': r['Name'], 'Line': '%s %s.' % (shown(r['Origin']), r['Class']), 'Quote': r.get('Bond') or '', 'Abilities': ab, 'Hp': s['hp_max'], 'Ac': s['ac'], 'Prof': pb,
         'Init': dice.mod(ab['DEX']), 'Affinity': s['affinity'], 'Bp': rules.bp_pool(level, s['affinity']) + s['bp_extra'],
         'Saves': {k: pb + dice.mod(ab[k]) for k in CLASSES[r['Class']]['saves']},
         'Skills': {("Thieves' tools" if k == "thieves' tools" else k): v for k, v in s['skills'].items()},
         'Attack': {'Name': a['name'][0].lower() + a['name'][1:] if a['name'] != 'Shock Code' else a['name'], 'Bonus': a['bonus'], 'Dmg': flat(a['dice'], a['plus'])},
         'Colour': list(HUES[hue(r)]), 'Key': 'own%d' % r['Chair'], 'Class': r['Class'], 'Level': level, 'Thing': r.get('Thing') or '', 'Own': r}
    if a.get('attacks', 1) > 1:
        h['Blows'] = a['attacks']
    if a.get('adv_vs_construct'):
        h['Attack']['AdvVs'] = 'construct'
        h['NetNative'] = True
    if 'exploit' in a:
        h['Extra'] = {'Name': a['exploit_name'], 'Dmg': flat(a['exploit']), 'Once': True}
    if 'vs_construct' in a:
        h['Extra'] = {'Name': 'against anything built', 'Dmg': flat(a['vs_construct']), 'Vs': 'Construct'}
    if 'edge' in a:
        h['Edge'] = {'Name': 'Breach Edge', 'Dmg': flat(a['edge']), 'Bp': 1}
    for k in ('drone', 'second'):
        if k in a:
            h[k.capitalize()] = {'Bonus': a[k]['bonus'], 'Dmg': flat(a[k]['dice'], a[k]['plus'])}
    if 'charges' in a:
        h.update(Charges=a['charges'], ChargeDc=a['charge_dc'], ChargeDice=flat(a['charge_dice']), ChargeWord=a['charge_word'])
        if a.get('channel'):
            h['Channel'] = a['channel']
    if 'medkit' in a:
        h['Medkit'] = {'Dice': a['medkit'], 'Most': a['medkit_dice'][0], 'Sides': a['medkit_dice'][1], 'Plus': a['medkit_plus']}
    for k in ('field', 'forged'):
        if s.get(k):
            h[k.capitalize()] = True
    return h


# ------------------------------------------------------------------ the pages

def start(st):
    st['Own'] = {'Page': 'many', 'N': None, 'Chairs': [], 'Who': 0, 'People': {}, 'Fix': False, 'Why': '', 'Mind': (st.get('Seed') or 1) % 1000003}
    st['Screen'] = 'own'


def person(o):
    return o['People'].get(str(o['Who'])) if o['Page'] in PAGES else None


def hue(r):
    return r.get('Hue') or SEAT[r['Chair']]


def hues_taken(o, r):
    return [hue(x) for x in o['People'].values() if x is not r]


OFFER = {('where', 'Origin'): ORIGINS, ('changed', 'Affinity'): AFFINITY, ('taught', 'Class'): tuple(CLASSES), ('taught', 'Fate'): ('Alive', 'Dead', 'Missing'),
         ('owe', 'Power'): tuple(POWERS), ('skills', 'Trait'): TRAITS, ('path', 'Path'): tuple(k for two in paths.PATHS.values() for k in two)}


def blank(chair):
    return {'Chair': chair, 'Name': '', 'Skills': []}


def rng(o):
    """The suggestions have a mind of their own: the game's dice are not touched by them."""
    o['Mind'] = (o['Mind'] * 48271 + 11) % 2147483647
    return random.Random(o['Mind'])


def first(name):
    return name.split()[0] if name.split() else ''


def chair_name(o, chair):
    """Who sits there, as far as anybody knows yet."""
    from . import game
    if chair in o['Chairs']:
        p = o['People'].get(str(o['Chairs'].index(chair))) or {}
        return p.get('Name') or ''
    return game.data('iconics')['Crew'][chair]['Name']


def beside(o):
    """The next one round the table, or None while nobody has met them."""
    return chair_name(o, (o['Chairs'][o['Who']] + 1) % 4) or None


BEHIND = ('Breach Medic', 'Technowarlock', 'Technomancer')


def nobody_in_front(o):
    """Gandor, 16:14: three or four of the four fight from behind. The hard fights are long then, and it is fair to say so before the lift.
    The two lines to say, or None. With three, the fourth does stand in front, and the line says who."""
    from . import game
    crew = game.data('iconics')['Crew']
    cls = [(o['People'].get(str(o['Chairs'].index(k))) or {}).get('Class') if k in o['Chairs'] else crew[k]['Line'].split(' (')[0] for k in range(4)]
    front = [k for k in range(4) if not any(b in (cls[k] or '') for b in BEHIND)]
    M = words()['More']
    return None if len(front) > 1 else [M['one_in_front'].format(name=chair_name(o, front[0])), M['nobody_in_front'][1]] if front else M['nobody_in_front']


def nobody_knows(o):
    """0.9.4: the skills this game asks for often that nobody in these four chairs is trained in, as one line to say; '' when there are none."""
    M = words()['More']['skills']
    have = {s for h in crew(o) for s in h['Skills']}
    gone = [s for s in SKILLS if M['what'][s][1] == 'often' and s not in have]
    if not gone:
        return ''
    return M['gone_one'].format(skill=gone[0]) if len(gone) == 1 else M['gone'].format(skills=', '.join(gone[:-1]) + ' or ' + gone[-1])


def clash(o, r):
    """Somebody in this crew has that name already, or that first name: turns, pockets and lines go by it."""
    me = first(r['Name']).lower()
    return bool(me) and any(first(chair_name(o, k)).lower() == me for k in range(4) if k != r['Chair'])


def needs(r):
    """How many skills are still to be picked: (from the class's list, of any kind)."""
    c = CLASSES[r['Class']]
    left = [s for s in c['skills'] if s not in granted(r)]
    return min(c['n'], len(left)) - len(r.get('Skills') or []), (1 if r['Origin'] in FREE and not r.get('Free') else 0)


def done(o, page=None):
    p = page or o['Page']
    if p == 'many':
        return bool(o['N'])
    if p == 'chairs':
        return len(o['Chairs']) == o['N']
    if p == 'last':
        return bool(o['Why'])
    r = person(o) if page is None else o['People'][str(o['Who'])]
    if p == 'where':
        return bool(r.get('Origin') and r.get('Saw'))
    if p == 'changed':
        return bool(r.get('Affinity') and r.get('Feels'))
    if p == 'taught':
        return bool(r.get('Class') and r.get('Teacher') and r.get('Fate'))
    if p == 'scores':
        return bool(r.get('Scores'))
    if p == 'owe':
        return bool(r.get('Power') and r.get('Owe'))
    if p == 'skills':
        return needs(r) == (0, 0) and bool(r.get('Trait') or r['Origin'] != 'Human')
    if p == 'programs':
        return r.get('Class') != 'Technomancer' or len(r.get('Programs') or ()) == moves.known(3)
    if p == 'path':                                                 # 0.10.0
        return r.get('Path') in paths.PATHS.get(r.get('Class'), ())
    if p == 'flaws':                                                # 0.10.0: none is an answer too, once it has been given
        return r.get('Flaws') is not None
    if p == 'pockets':
        return bool(r.get('Thing'))
    if p == 'beside':
        return bool(r.get('Bond'))
    return bool(r['Name'].strip()) and not clash(o, r)


def place(r, pool):
    """The scores where the class's work is, best first, and the 2 and the 1 where they do most."""
    c = CLASSES[r['Class']]
    r['Pool'] = sorted(pool, reverse=True)
    r['Scores'] = dict(zip(c['order'], r['Pool']))
    r['Plus2'] = c['order'][0]
    odd = [k for k in c['order'][1:3] if r['Scores'][k] % 2]
    r['Plus1'] = odd[0] if odd else 'CON' if r['Plus2'] != 'CON' else c['order'][1]


def tidy(r):
    """An answer that an earlier one has shut is given back to be asked again."""
    if r.get('Affinity') and r['Affinity'] not in CAN[r['Origin']]:
        r.pop('Affinity')
    if r.get('Origin') not in FREE:
        r.pop('Free', None)
    if r.get('Origin') != 'Human':
        r.pop('Trait', None)
    if r.get('Class') != 'Technomancer':
        r.pop('Programs', None)
    if r.get('Path') and r['Path'] not in paths.PATHS.get(r.get('Class'), ()):
        r.pop('Path')
    if r.get('Class'):
        have = granted(r)
        r['Skills'] = [s for s in r['Skills'] if s in CLASSES[r['Class']]['skills'] and s not in have][:CLASSES[r['Class']]['n']]
        if r.get('Free') in have + r['Skills']:
            r.pop('Free')


def clean(text, most=70):
    """What a player types: no marks the game reads as its own, and no more than the page can hold."""
    return ' '.join(''.join(ch for ch in text if ch.isprintable() and ch not in '{}[]|<>\\').split())[:most].strip()


def picks(o, page=None):
    """The sentences to pick from on this page."""
    W, p = words(), page or o['Page']
    if p in SIX:
        six = W['six'][SIX[p]]
        if p == 'beside':                                            # 0.9.4: a teacher who is alive did not die that night
            said = six['bond']['teacher']
            return [said.get((person(o) or {}).get('Fate'), q) if q == said['Dead'] else q for q in six['bond']['picks']]
        return next(six[k]['picks'] for k in ('saw', 'feels', 'teacher', 'owe', 'thing', 'bond') if k in six)
    return W['last']['picks'] if p == 'last' else [n for n in W['names'] if n not in taken(o)] if p == 'here' else []


def taken(o):
    return [chair_name(o, k) for k in range(4)]


def suggest(o, page=None):
    """One page answered for the player, by somebody who has looked at the rest of the crew. What the player has said on it stands; a page
    that is all said already is answered afresh."""
    from . import game
    R, p = rng(o), page or o['Page']
    if p == 'many':
        o['N'] = o['N'] or 1
        return
    if p == 'chairs':
        had = [] if done(o) else o['Chairs']
        o['Chairs'] = sorted(had + R.sample([k for k in range(4) if k not in had], o['N'] - len(had)))
        return
    if p == 'last':
        o['Why'] = R.choice([x for x in picks(o, 'last') if x != o['Why']])
        return
    r = o['People'][str(o['Who'])]
    others = [x for x in o['People'].values() if x is not r]
    fresh = done(o, p)
    want = lambda k: fresh or not r.get(k)

    def new(k, xs):
        """One that nobody else in the crew has said, and not the same again."""
        xs = list(xs)
        r[k] = R.choice([x for x in xs if x != r.get(k) and x not in [y.get(k) for y in others]] or xs)

    if p == 'where':
        if want('Origin'):
            new('Origin', ORIGINS)
            tidy(r)
        if want('Saw'):
            new('Saw', picks(o, p))
    elif p == 'changed':
        if not r.get('Affinity'):
            usual = CLASSES[r['Class']]['usual'] if r.get('Class') else 'Moderate'
            r['Affinity'] = usual if usual in CAN[r['Origin']] else CAN[r['Origin']][0]
        elif fresh:
            new('Affinity', CAN[r['Origin']])
        if want('Feels'):
            new('Feels', picks(o, p))
    elif p == 'taught':
        if want('Class'):
            there = [y.get('Class') for y in others] + [h['Line'].split()[1] for i, h in enumerate(game.data('iconics')['Crew']) if i not in o['Chairs']]
            sit = ('Vaultbreaker', 'Riftblade', 'Breacher', 'Technomancer')[r['Chair']]          # who is missed most when that chair is empty
            free = [c for c in CLASSES if c not in there and c != r.get('Class')]
            r['Class'] = sit if sit in free and R.random() < .4 else R.choice(free)
            if r.get('Pool'):
                place(r, r['Pool'])
            tidy(r)
        if want('Teacher'):
            new('Teacher', picks(o, p))
        if want('Fate'):
            new('Fate', words()['six'][2]['teacher']['fate'])
    elif p == 'scores':
        place(r, r.get('Pool') or ARRAY)
        r.setdefault('How', 'array')
    elif p == 'owe':
        if want('Power'):
            new('Power', [x for x in POWERS if POWERS[x] not in granted(dict(r, Power=None))] or POWERS)
            tidy(r)
        if want('Owe'):
            new('Owe', picks(o, p))
    elif p == 'skills':
        if fresh:
            r['Skills'] = []
            r.pop('Free', None)
            r.pop('Trait', None)
        if r['Origin'] == 'Human' and not r.get('Trait'):
            r['Trait'] = 'Annunaki Blood' if 'Vaultlore' not in trained(r) and R.random() < .5 else 'Breachfire Conduit'
            tidy(r)
        ab, _ = abilities(r)
        crew = [s for y in others if y.get('Class') for s in trained(y)] + [s for i, h in enumerate(game.data('iconics')['Crew']) if i not in o['Chairs'] for s in h['Skills']]
        score = {s: (dice.mod(ab[SKILLS[s]]) * 2 - crew.count(s) * 2 + (3 if s in USED else 0) + R.random() * 2) for s in SKILLS}
        n, any_ = needs(r)
        r['Skills'] += sorted([s for s in CLASSES[r['Class']]['skills'] if s not in trained(r)], key=score.get, reverse=True)[:n]
        if any_:
            r['Free'] = max([s for s in SKILLS if s not in trained(r)], key=score.get)
    elif p == 'programs':
        had = [] if fresh else list(r.get('Programs') or [])
        left = [x for x in moves.PROGRAMS if x not in had]
        r['Programs'] = had + sorted(left, key=lambda x: (x == 'Firewall') * 2 + (x == 'Scrambler') + R.random() * 2, reverse=True)[:moves.known(3) - len(had)]
    elif p == 'path':
        new('Path', paths.PATHS[r['Class']])
    elif p == 'flaws':
        r['Flaws'] = [] if page else [R.choice([x for x in flaws.FLAWS if [x] != r.get('Flaws')])]      # filled in for you, it is none; asked for, it is one
    elif p == 'pockets':
        new('Thing', picks(o, p))
    elif p == 'beside':
        new('Bond', picks(o, p))
    elif p == 'here' and not fresh:
        roll_name(o, r)


def roll_name(o, r):
    had = [first(x).lower() for x in taken(o)]
    r['Name'] = rng(o).choice([x for x in words()['names'] if first(x).lower() not in had])


USED = ('Stealth', 'Tech', 'Perception', 'Insight', 'Investigation', 'Persuasion', 'Deception', 'Athletics', 'Vaultlore', 'Survival', 'Medicine')   # what the days ask for most


def fill(o):
    """Suggest the rest: every page of this person that has no answer yet."""
    for p in PAGES:
        if not done(o, p):
            suggest(o, p)
    o['Page'], o['Fix'] = 'here', False


def made(o, i):
    """Whether the i-th of yours has every answer, the name too."""
    r = o['People'].get(str(i))
    at = dict(o, Who=i)
    return bool(r) and all(r.get(k) for k in ('Origin', 'Class', 'Skills')) and all(done(at, x) for x in PAGES)


def onward(o):
    """From 'here you are': the next one who still wants an answer, or None when the crew is whole. (0.9.4: it asked all nine pages of the next one again.)"""
    return next((i for i in range(o['N']) if i != o['Who'] and not made(o, i)), None)


def next_(o):
    p = o['Page']
    if p == 'many':
        o['Chairs'] = list(range(4)) if o['N'] == 4 else [k for k in o['Chairs']][:o['N']]
        o['Page'] = 'where' if o['N'] == 4 else 'chairs'
    elif p == 'chairs':
        o['Chairs'].sort()
        o['Page'] = 'where'
    elif p in PAGES and o['Fix'] and all(done(o, x) for x in PAGES[:-1]):
        o['Page'], o['Fix'] = 'here', False
    elif p == 'here':
        i = onward(o)
        if i is None:
            o['Page'] = 'last'
        else:
            o['Who'], o['Page'] = i, 'where'
    else:
        if o['Fix']:                                                # what was changed has opened another question
            o['Page'] = next(x for x in PAGES if not done(o, x))
        else:
            mine = pages(person(o))
            o['Page'] = mine[mine.index(p) + 1]
    if o['Page'] in PAGES:
        k = str(o['Who'])
        r = o['People'].setdefault(k, blank(o['Chairs'][o['Who']]))
        if not r.get('Hue'):
            had = hues_taken(o, r)
            r['Hue'] = next(c for c in [hue(r)] + list(HUES) if c not in had)
        r['Chair'] = o['Chairs'][o['Who']]


def back(st):
    o = st['Own']
    p = o['Page']
    if p == 'many':
        st['Screen'] = 'crew'
    elif p == 'chairs':
        o['Page'] = 'many'
    elif p == 'last':
        o['Page'], o['Who'] = 'here', o['N'] - 1
    elif o['Fix'] and all(done(o, x) for x in PAGES[:-1]):
        o['Page'], o['Fix'] = 'here', False
    elif p == 'where':
        if o['Who']:
            o['Who'], o['Page'] = o['Who'] - 1, 'here'
        else:
            o['Page'] = 'many' if o['N'] == 4 else 'chairs'
    else:
        mine = pages(person(o))
        o['Page'] = mine[mine.index(p) - 1]
    if o['Page'] != 'here':
        o['Fix'] = False


def line(r):
    """Here you are, in Shakespeare's sentence."""
    W = words()
    H = W['here_you_are']
    t = H['text']
    if r['Teacher'] == W['six'][2]['teacher']['picks'][-1]:
        t = t.replace('Taught by {teacher}, who is {fate}.', H['teacher_unknown'])
    pw = r['Power']
    return t.format(name=r['Name'].strip() or 'You', origin=shown(r['Origin']), affinity_line=W['six'][1]['affinity'][affinity(r)], teacher=r['Teacher'], fate=H['fate_word'][r['Fate']],
                    power=pw[0].lower() + pw[1:] if pw.startswith('The ') else pw, thing=r['Thing'], **{'class': r['Class']})


def rolled(four):
    return sum(sorted(four)[1:])


def options(st):
    """[(words, cmd)]: what the page can do, the way on first. The window draws its own page from the same commands."""
    o, W = st['Own'], words()
    E, p, out = W['on_every_page'], o['Page'], []
    r = person(o)
    if done(o):
        out.append((W['last']['button'] if p == 'last' else 'Next', 'own:next'))
    out.append((E['suggest'], 'own:suggest'))
    if r and p != 'here':
        out.append((E['suggest_all'], 'own:all'))
    out.append((E['back'], 'own:back'))
    if p == 'many':
        out += [(b, 'own:n|%d' % (i + 1)) for i, b in enumerate(W['two_doors']['how_many']['buttons'])]
    elif p == 'chairs':
        out += [(chair_name(dict(o, Chairs=[]), k), 'own:chair|%d' % k) for k in range(4)]
    elif p == 'where':
        out += [(shown(k), 'own:pick|Origin|' + k) for k in ORIGINS]
    elif p == 'changed':
        out += [(k, 'own:pick|Affinity|' + k) for k in CAN[r['Origin']]]
    elif p == 'taught':
        out += [(k, 'own:pick|Class|' + k) for k in CLASSES] + [(k, 'own:pick|Fate|' + k) for k in W['six'][2]['teacher']['fate']]
    elif p == 'scores':
        out.append((W['scores']['array']['name'], 'own:array'))
        if not r.get('Dice'):
            out.append((W['scores']['roll']['name'], 'own:roll'))
        if r.get('Scores'):
            out += [('%s: 2 more' % AB_NAME[k], 'own:plus|2|' + k) for k in AB] + [('%s: 1 more' % AB_NAME[k], 'own:plus|1|' + k) for k in AB]
            out += [('%s and %s' % (AB_NAME[a], AB_NAME[b]), 'own:swap|%s|%s' % (a, b)) for i, a in enumerate(AB) for b in AB[i + 1:]]
    elif p == 'owe':
        out += [(k, 'own:pick|Power|' + k) for k in POWERS]
    elif p == 'skills':
        out += [(s, 'own:skill|' + s) for s in SKILLS if can_skill(r, s)]
        if r['Origin'] == 'Human':
            out += [(k, 'own:pick|Trait|' + k) for k in TRAITS]
    elif p == 'programs':
        out += [(k, 'own:prog|' + k) for k in moves.PROGRAMS if k in (r.get('Programs') or ()) or not done(o)]
    elif p == 'path':
        out += [(k, 'own:pick|Path|' + k) for k in paths.PATHS[r['Class']]]
    elif p == 'flaws':
        out += [(k, 'own:flaw|' + k) for k in flaws.FLAWS] + [(W['More']['flaws']['none'], 'own:flaw|none')]
    elif p == 'here':
        out += [('%s: %s' % (W['here_you_are']['change'], x), 'own:fix|' + x) for x in pages(r)[:-1]]
        out.append((W['here_you_are']['name']['roll'], 'own:name'))
    if p == 'last' or p == 'here' and done(o):
        out += [('%s: %s' % (W['here_you_are']['change'], o['People'][str(i)]['Name']), 'own:see|%d' % i) for i in range(o['N']) if made(o, i) and (p == 'last' or i != o['Who'])]
    if p in TEXTS and p != 'here':
        out += [(t, 'own:text|%s|%s' % (TEXTS[p], t)) for t in picks(o)]
    return out


def can_skill(r, s):
    """Whether a press on this skill does something: takes it, or gives it back."""
    if s in (r.get('Skills') or []) or s == r.get('Free'):
        return True
    n, any_ = needs(r)
    return s not in granted(r) and bool((n > 0 and s in CLASSES[r['Class']]['skills']) or any_)


def act(st, arg):
    o = st['Own']
    p, r = o['Page'], person(o)
    a = arg.split('|')
    v = a[0]
    if v == 'back':
        return back(st)
    if v == 'next':
        if not done(o):
            return
        if p == 'last':
            return finish(st)
        return next_(o)
    if v == 'suggest':
        return suggest(o)
    if v == 'n' and p == 'many':
        o['N'] = max(1, min(4, int(a[1])))
        if len(o['Chairs']) > o['N'] or o['N'] == 4:
            o['Chairs'] = []
    elif v == 'chair' and p == 'chairs':
        k = int(a[1]) if a[1] in ('0', '1', '2', '3') else None
        if k is None:
            return
        if k in o['Chairs']:
            o['Chairs'].remove(k)
        elif len(o['Chairs']) < o['N']:
            o['Chairs'].append(k)
        elif o['N'] == 1:
            o['Chairs'] = [k]
    elif v == 'text' and p in TEXTS and a[1] == TEXTS[p]:
        t = clean('|'.join(a[2:]), LONG.get(a[1], 70))
        if p == 'last':
            o['Why'] = t
        elif p == 'pockets':
            t = t.rstrip('.')
            r['Thing'] = t[:1].lower() + t[1:] if t[:2] in ('A ', 'My', 'Th', 'Ha', 'So', 'An') else t
        else:
            r[a[1]] = ' '.join(w[:1].upper() + w[1:] for w in t.split()) if a[1] == 'Name' and t.islower() else t    # all small letters: the log would mend half of it
    elif v == 'see' and p in ('here', 'last') and a[1].isdigit() and made(o, int(a[1])) and (p == 'last' or done(o)):     # 0.9.4: press a face to go back to them
        o['Who'], o['Page'], o['Fix'] = int(a[1]), 'here', False
    elif not r:
        return
    elif v == 'all':
        fill(o)
    elif v == 'pick':
        k, x = a[1], a[2]
        if x not in OFFER.get((p, k), ()) or k == 'Affinity' and x not in CAN[r['Origin']] or k == 'Trait' and r['Origin'] != 'Human' or k == 'Path' and x not in paths.PATHS.get(r.get('Class'), ()):
            return                                                  # NetRunner, 16:09: only what the page offers
        if k == 'Class' and r.get('Class') != x:
            r['Class'] = x
            if r.get('Pool'):
                place(r, r['Pool'])
        r[k] = x
        tidy(r)
    elif v == 'array' and p == 'scores':
        r['How'] = 'array'
        place(r, ARRAY)
    elif v == 'roll' and p == 'scores' and not (r.get('Dice') and len(r['Dice']) == 6):
        r['How'] = 'roll'
        r['Dice'] = [[dice.d(6) for _ in range(4)] for _ in range(6)]
        place(r, [rolled(x) for x in r['Dice']])
    elif v == 'mine' and p == 'scores':                             # back to the ones that were rolled
        if r.get('Dice') and len(r['Dice']) == 6:
            r['How'] = 'roll'
            place(r, [rolled(x) for x in r['Dice']])
    elif v == 'typed' and p == 'scores':
        four = [int(x) for x in a[1] if x in '123456'][:4]
        if len(four) == 4 and len(r.get('Dice') or []) < 6:
            r.setdefault('Dice', []).append(four)
            if len(r['Dice']) == 6:
                r['How'] = 'roll'
                place(r, [rolled(x) for x in r['Dice']])
    elif v == 'untyped' and p == 'scores' and st.get('OwnDice') and r.get('Dice'):      # a set typed wrong is typed again
        r['Dice'].pop()
        r.pop('How', None)
        r.pop('Scores', None)
        r.pop('Pool', None)
    elif v == 'swap' and r.get('Scores') and a[1] in AB and a[2] in AB:
        s = r['Scores']
        s[a[1]], s[a[2]] = s[a[2]], s[a[1]]
    elif v == 'plus' and r.get('Scores') and a[2] in AB:
        me, it = ('Plus2', 'Plus1') if a[1] == '2' else ('Plus1', 'Plus2')
        if r[it] == a[2]:
            r[it] = r[me]
        r[me] = a[2]
    elif v == 'skill' and p == 'skills' and a[1] in SKILLS and can_skill(r, a[1]):
        s = a[1]
        if s == r.get('Free'):
            r.pop('Free')
        elif s in r['Skills']:
            r['Skills'].remove(s)
        elif needs(r)[0] > 0 and s in CLASSES[r['Class']]['skills']:
            r['Skills'].append(s)
        else:
            r['Free'] = s
    elif v == 'flaw' and p == 'flaws':
        had = list(r.get('Flaws') or [])
        if a[1] == 'none':
            r['Flaws'] = []
        elif a[1] in had:
            r['Flaws'] = [x for x in had if x != a[1]]
        elif a[1] in flaws.FLAWS:
            r['Flaws'] = (had + [a[1]])[-flaws.MOST:]                # a third puts the first of them back
    elif v == 'prog' and p == 'programs' and a[1] in moves.PROGRAMS:
        had = r.setdefault('Programs', [])
        if a[1] in had:
            had.remove(a[1])
        elif not done(o):
            had.append(a[1])
    elif v == 'fix' and p == 'here' and a[1] in pages(r):
        o['Page'], o['Fix'] = a[1], True
    elif v == 'hue' and p == 'here' and a[1] in HUES and a[1] not in hues_taken(o, r):
        r['Hue'] = a[1]
    elif v == 'name' and p == 'here':
        roll_name(o, r)


def crew(o):
    """The four chairs, filled."""
    from . import game
    out = []
    for k in range(4):
        if k in o['Chairs']:
            r = dict(o['People'][str(o['Chairs'].index(k))])
            r['Name'] = r['Name'].strip()
            out.append(game.make_hero(hero(r)))
        else:
            out.append(game.make_hero(game.data('iconics')['Crew'][k]))
    return out


def finish(st):
    from . import game
    o = st.pop('Own')
    st['Crew'] = crew(o)
    st['Why'] = o['Why']
    for i, k in enumerate(o['Chairs']):
        r = o['People'][str(i)]
        other = chair_name(o, (k + 1) % 4)
        game.journal(st, line(r))
        game.journal(st, '%s, two years ago: "%s" And now, when the breach is near: "%s"' % (first(r['Name']), r['Saw'], r['Feels']))
        game.journal(st, '%s to %s: "%s"' % (first(r['Name']), first(other), r['Bond']))
    game.journal(st, 'Why we go back down: "%s"' % o['Why'])
    game.start_cut(st, 'cs1', 'part')
