"""The class moves (0.9.5; the book, chapter 5; Gandor 12-23 00:54: "What to build first: the class moves, since a player meets them in every fight").

Uncanny Dodge (Vaultbreaker, 5), Ghost Step (Riftwalker, 2), Purge (Breach Medic, 2), the dampening field (Null-Tech, 1) and the Technomancer's
programs. Who has what, how often, and the numbers: for the Prelude's heroes (h['Class'], h['Prof']) and for the city's rows (p['cls'], p['level']).
What they do is where it happens: game.py for the Prelude's fights and checks, rules.Fight for the city's. No die is thrown here, no drawing."""

PROGRAMS = ('Ghost Loop', 'Lockbreak', 'Firewall', 'Scrambler', 'Data Scrape', 'Patch', 'Puppet')        # of the book's ten, those this game can keep its word on
NYX = ('Ghost Loop', 'Lockbreak', 'Firewall', 'Scrambler', 'Patch', 'Data Scrape', 'Puppet')            # the first three are the book's own, for her, at level 3
USUAL = ('Firewall', 'Scrambler', 'Ghost Loop')                                                          # whoever was made before there was a choice
GUNLESS = ('hollowback', 'construct', 'guardian', 'warped', 'echo', 'thing', 'hound', 'swarm', 'beast')   # they have to be near you to hurt you


def known(level):
    """How many programs, from the table: 2 at level 1, 3 at 3, 4 at 5, 5 at 7, 6 at 9."""
    return 2 + (level >= 3) + (level >= 5) + (level >= 7) + (level >= 9)


def cls(h):
    """The class, of a Prelude hero or a city row."""
    if h.get('Class') or h.get('cls'):
        return h.get('Class') or h['cls']
    from . import rules
    return rules.ICONICS.get((h.get('Name') or h.get('name') or '?').split()[0].lower(), {}).get('cls', '')


def level(h):
    return h.get('Level') or h.get('level') or 3


def prof(h):
    return 2 + (level(h) - 1) // 4


def programs(h):
    """The programs this one knows, in the order they came by them; () for anybody but a Technomancer."""
    if cls(h) != 'Technomancer':
        return ()
    r = h.get('Own') or h.get('own')
    first = tuple(x for x in (r.get('Programs') or USUAL) if x in PROGRAMS) if r else NYX
    return (first + tuple(x for x in NYX if x not in first))[:known(level(h))]


def learns(h):
    """0.9.6 (by hand): you choose a Technomancer's three programs, and at levels 5, 7 and 9 the next was chosen for you. How many are still yours to choose."""
    r = h.get('Own') or h.get('own') or {}
    return max(0, min(known(level(h)), len(PROGRAMS)) - len(r['Programs'])) if r.get('Class') == 'Technomancer' and r.get('Programs') else 0


def dodges(h):
    """Uncanny Dodge: when somebody they can see hits them, half of it, once a round (the reaction)."""
    return cls(h) == 'Vaultbreaker' and level(h) >= 5


def steps(h):
    return cls(h) == 'Riftwalker'


def gun(name):
    """Whether a foe can hurt somebody who has stepped away from them."""
    n = name.lower()
    return not any(w in n for w in GUNLESS) or 'turret' in n


def purges(h):
    return cls(h) == 'Breach Medic'


def fields(h):
    return cls(h) == 'Null-Tech'


def intelligence(h):
    return ((h.get('Abilities') or {}).get('INT', h.get('int', 10)) - 10) // 2


def save_dc(h):
    """8, proficiency and Intelligence: what a foe saves against."""
    return 8 + prof(h) + intelligence(h)


def synthetic(h):
    """Repaired, not healed: Nyx, and whoever was built."""
    r = h.get('Own') or h.get('own')
    return r.get('Origin') == 'Synthetic' if r else h.get('key') == 'nyx' or h.get('Name') == 'Nyx'


def can(p, prog):
    """A city row: whether they know it and have a run left."""
    return prog in programs(p) and p.get('runs', prof(p)) > 0


def run(p):
    p['runs'] = p.get('runs', prof(p)) - 1


# ------------------------------------------------------------------ what a hero can do, in a player's words (stand-ins, for Shakespeare)
PROG_WORDS = {'Ghost Loop': 'Ghost Loop: cameras see an empty place, and a check past them has advantage.',
              'Lockbreak': 'Lockbreak: a lock or a seal, with advantage.',
              'Firewall': 'Firewall: by itself, when it turns a hit from a gun, or in the net, into a miss.',
              'Scrambler': "Scrambler: a foe's next attack is at disadvantage.",
              'Data Scrape': 'Data Scrape: one true thing out of a machine, and that check has advantage.',
              'Patch': 'Patch: 2d8 hit points and Intelligence, for a synthetic.',
              'Puppet': 'Puppet: a turret or a drone is yours.'}


# 0.9.6 (by hand): at level 7 there was a fifth program to come, and in a city five of the seven did nothing at all. In a check round there, one of these runs by
# itself, for one of the crew, out of the same few runs. BUILT AND OFF: it makes a round that has a place for it 6 to 12 in a hundred likelier to be a Full, for the
# ready-made four too, and that is Gandor's to say (asked 12-23). While it is off a new program in a city is the next of the book's, as it was, and the crew is told which.
CITY_RUNS = False
FOR = {'Stealth': 'Ghost Loop', 'Tech': 'Lockbreak', 'Investigation': 'Data Scrape'}
RAN = {'Ghost Loop': '{by} runs Ghost Loop: whatever was watching for {name} sees an empty place.', 'Lockbreak': '{by} runs Lockbreak: it is half open before {name} gets to it.',
       'Data Scrape': '{by} runs Data Scrape: one true thing, for {name} to start from.'}
CITY_WORDS = {'Ghost Loop': 'Ghost Loop: by itself, for one of you who goes by Stealth: advantage.', 'Lockbreak': 'Lockbreak: by itself, for one of you who goes by Tech: advantage.',
              'Data Scrape': 'Data Scrape: by itself, for one of you who goes by Investigation: advantage.',
              'Scrambler': "Scrambler: a foe's next attack is at disadvantage. (Not in a city's fights: they fight those by themselves.)",
              'Puppet': 'Puppet: a turret or a drone is yours. (There is nothing in a city for it to take.)'}


TIMES = {1: 'once', 2: 'twice', 3: 'three times', 4: 'four times'}


def arms(h, city):
    """What rides on their blows, and what they have a few of in a day."""
    a = h.get('attack') or {}
    spec = lambda k, K: (tuple(a[k]) + (0,))[:2] if k in a else tuple(h[K]['Dmg'][:2]) if h.get(K) else None
    o, x = [], h.get('Extra') or {}
    ex = spec('exploit', 'Extra') if not x.get('Vs') else None
    if ex:
        o.append('%s: %dd%d more, %s.' % ((a.get('exploit_name') or x.get('Name') or 'Exploit',) + ex + (('on the first blow that lands in a fight, and again whenever they have stepped out of sight' if steps(h) else 'on the first blow that lands in a fight') if not city else 'once a turn, when nobody sees them come' if steps(h) else 'once a turn, when they find the gap',)))
    vs = spec('vs_construct', 'Extra') if 'vs_construct' in a or x.get('Vs') else None
    if vs:
        o.append('%dd%d more against anything built.' % vs)
    e = spec('edge', 'Edge')
    if e:
        o.append('Breach Edge: a Breach Point, and a blow that lands does %dd%d more.' % e)
    n = a.get('charges') or h.get('Charges')
    if n:
        d = tuple(a.get('charge_dice') or h.get('ChargeDice') or (2, 6))[:2]
        rite = (a.get('charge_word') or h.get('ChargeWord')) == 'rite'
        o.append('%s, %d a day: %dd%d to two of them.' % (('Rites' if rite else 'Charges', n) + d))
    if a.get('medkit') or h.get('Medkit'):
        o.append('Medkit dice, %d a day: in a fight they go, unasked, to whoever is under half.' % (a.get('medkit') or h['Medkit']['Dice']))
    if a.get('drone') or h.get('Drone'):
        o.append('A drone, that strikes after they do.')
    return o


def words(h, city=False):
    """What this one's class does besides a blow, a line each. city: the crew there fights by itself, so what is a button in the Prelude is a habit."""
    n, o = prof(h), arms(h, city)
    if dodges(h):
        o.append('Uncanny Dodge: the first blow that lands on them in a round does half.')
    if steps(h):
        o.append('Ghost Step: one step before every blow, and nobody knows where it will come from.' if city else 'Ghost Step, before your turn: out of sight for advantage, or out of reach of whoever has no gun.')
    if purges(h):
        o.append('Purge: every morning, %s, 1 Strain off whoever has the most.' % TIMES[n] if city else 'Purge, between two rooms: 1 Strain off somebody, %s a day.' % TIMES[n])
    if fields(h):
        o.append('The dampening field, %s a day: when the breach breaks into a fight it does half to all of you, and you save with advantage.' % TIMES[n])
    if programs(h):
        o.append('Programs, %d runs until a rest.' % n)
        o += [CITY_WORDS.get(p, PROG_WORDS[p]) if city else PROG_WORDS[p] for p in programs(h) if not city or p in ('Firewall', 'Patch') or CITY_RUNS and p in CITY_WORDS and p not in ('Scrambler', 'Puppet')]
    return o
