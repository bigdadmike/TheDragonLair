"""What the breach gives and what it leaves (0.9.6). Gandor's table of gifts and marks (PX-08, data/mutations.json) was rolled, named and written on
the sheet, and nothing in the game read it: until now a gift was only words. Here is what each one does, in the Prelude and in the city alike.

A hero of the Prelude is game.py's (Abilities, MaxHp, Mutations); one of the city is rules.py's row (str, hp_max, mutation_list). An entry of either list:
{'Gift', 'GiftRule', 'Mark', 'MarkRule', ...}, and from 0.9.6 'Set' (what it does is on the sheet), 'Pick' (the ability or the sense they chose) and,
on Story, 'Marks2' (two marks, and one still to be kept). No drawing here, and no dice but the ones handed in."""
import copy

AB = ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA')
AB_NAME = {'STR': 'Strength', 'DEX': 'Dexterity', 'CON': 'Constitution', 'INT': 'Intelligence', 'WIS': 'Wisdom', 'CHA': 'Charisma'}
# The table says that you have the sense. What it is worth at a check is Duet's proposal to Gandor (12-23): advantage on the one or two skills it serves.
SENSES = {'darkvision-60': ('You see in the dark', ('Perception',), 'sight in the dark'),
          'heartbeats-30': ('You hear hearts beat, thirty feet off', ('Insight',), 'the heartbeats'),
          'taste-the-breach': ('You taste the breach on whatever it has touched', ('Breachlore', 'Vaultlore'), 'the taste of the breach')}
DARK_PARTS = ('p6', 'p7', 'p8', 'p10', 'p13', 'p14')                  # the Prelude's Parts that are played in the dark: by night, or under the ground
HEAVY = ('Breacher', 'Null-Tech')                                     # who wears more than light armor
NATIVE = 'the breach'


def pre(h):
    return 'Abilities' in h


def held(h):
    return [m for m in (h.get('Mutations') if pre(h) else h.get('mutation_list')) or [] if isinstance(m, dict)]


def cls(h):
    if not pre(h):
        return h.get('cls') or ''
    if h.get('Own'):
        return h['Own']['Class']
    return next((c for c in ('Riftblade', 'Vaultbreaker', 'Riftwalker', 'Breacher', 'Null-Tech', 'Technowarlock', 'Technomancer', 'Breach Medic') if ' %s ' % c in h.get('Line', '') + ' '), '')


def has(h, gift):
    return any(m.get('Gift') == gift for m in held(h))


def marked(h, mark):
    return any(m.get('Mark') == mark and not m.get('Marks2') for m in held(h))


def sense(h):
    return [m['Pick'] for m in held(h) if m.get('Gift') == 'A new sense' and m.get('Pick')]


def hurt(h):
    hp, most = (h['Hp'], h['MaxHp']) if pre(h) else (h['hp'], h['hp_max'])
    return hp * 2 < most


def lean(h, skill, dark=None):
    """(1, 0 or -1; why): whether a gift or a mark has them roll this check twice."""
    if not held(h):
        return 0, ''
    up, down = [], []
    if skill == 'Athletics' and has(h, 'Another limb'):
        up.append('another limb')
    for x in sense(h):
        if skill in SENSES[x][1]:
            up.append(SENSES[x][2])
    if skill == 'Persuasion' and marked(h, 'Disturbing'):
        down.append('the look of them')
    if skill == 'Stealth':
        if marked(h, 'Bioluminescence') and hurt(h):
            down.append('hurt, and their veins glow')
        elif marked(h, 'Glowing eyes') and (h.get('dark') if dark is None else dark):
            down.append('their eyes glow in the dark')
    n = bool(up) - bool(down)
    return n, (up[0] if n > 0 else down[0] if n < 0 else '')


def resists(h):
    """Breachfire blood: the breach does half to them."""
    return has(h, 'Breachfire blood')


def mends(h):
    return has(h, 'Regeneration')


# ------------------------------------------------------------------ on the sheet
def _mod(v):
    return (v - 10) // 2


def _hits_with(h, ab):
    """What an ability one better does to their attack: (their own blow better by, the save against their charge better by)."""
    c = cls(h)
    v = (lambda a: h['Abilities'][a]) if pre(h) else (lambda a: h[a.lower()])
    now = {a: _mod(v(a)) for a in AB}
    was = dict(now, **{ab: _mod(v(ab) - 1)})
    name = (h['Attack']['Name'] if pre(h) else h['attack']['name']).lower()
    if c == 'Breacher':
        if name == 'rifle':
            f = g = lambda m: m['DEX']
        else:
            f, g = (lambda m: max(m['DEX'], m['STR'] - 1)), (lambda m: m['STR'])
    elif c == 'Riftblade':
        f = g = (lambda m: m['DEX']) if name == 'twin blades' else (lambda m: m['STR'])
    elif c == 'Null-Tech':
        f = g = (lambda m: m['STR']) if name == 'maul' else (lambda m: m['DEX'])
    elif c in ('Technowarlock', 'Technomancer'):
        f = g = lambda m: m['INT']
    else:
        f = g = lambda m: m['DEX']
    return f(now) - f(was), g(now) - g(was)


def grow(h, ab):
    """One ability score 1 higher, and everything on the sheet that hangs on it. The same as if they had been made so (the tests hold it to own.sheet)."""
    from . import rules
    p = pre(h)
    old = h['Abilities'][ab] if p else h[ab.lower()]
    if old >= 20:
        return
    if p:
        h['Abilities'][ab] = old + 1
    else:
        h[ab.lower()] = old + 1
    if _mod(old + 1) == _mod(old):
        return
    c, level = cls(h), h.get('Level', 3) if p else h['level']
    to_hit, save = _hits_with(h, ab)
    a = h['Attack'] if p else h['attack']
    skills = h['Skills'] if p else h['skills']
    where = dict(rules.SKILL_ABILITY, **{'Constitution save': 'con'})
    for s in skills:
        if where.get(s, 'dex' if s.lower() == "thieves' tools" else '') == ab.lower():
            skills[s] += 1
    flat = c in ('Technowarlock', 'Technomancer')                      # a lance and a line of code add nothing to the damage
    if p:
        a['Bonus'] += to_hit
        a['Dmg'][2] += 0 if flat else to_hit
        for k in ('Drone', 'Second'):
            if h.get(k):
                h[k]['Bonus'] += to_hit
        if 'ChargeDc' in h:
            h['ChargeDc'] += save
        if ab in h.get('Saves', {}):
            h['Saves'][ab] += 1
        if ab == 'WIS' and h.get('Medkit'):
            h['Medkit']['Plus'] += 1
    else:
        a = h['attack'] = {k: dict(v) if isinstance(v, dict) else v for k, v in a.items()}      # an iconic's row is the book's own: never written in
        a['bonus'] += to_hit
        a['plus'] += 0 if flat else to_hit
        for k in ('drone', 'second'):
            if a.get(k):
                a[k]['bonus'] += to_hit
        if 'charge_dc' in a:
            a['charge_dc'] += save
        if ab == 'WIS' and 'medkit_plus' in a:
            a['medkit_plus'] += 1
    if ab == 'CON':
        for k in (('MaxHp', 'Hp') if p else ('hp_max', 'hp')):
            h[k] += level
        if not p:
            h['hdie'] += 1
    if ab == 'DEX':
        if p:
            h['Init'] += 1
        else:
            h['dex_save'] += 1
        if c not in HEAVY or _mod(old + 1) <= 2:
            h['Ac' if p else 'ac'] += 1


def _step(h):
    """The breach knows you: affinity one step up, and a Breach Point with it."""
    from . import rules
    k = 'Affinity' if pre(h) else 'affinity'
    order = ('Low', 'Moderate', 'High')
    if h.get(k) not in order[:2]:
        return
    h[k] = order[order.index(h[k]) + 1]
    for x in (('Bp', 'BpLeft') if pre(h) else ('bp_max', 'bp')):
        h[x] = h.get(x, 0) + 1


def _wear(h, m):
    """What needs no choice, once for each entry."""
    if m.get('Gift') == 'Hide like breachglass' and cls(h) not in HEAVY and not h.get('plated'):
        h['Ac' if pre(h) else 'ac'] += 1
    if m.get('Mark') == 'The breach knows you' and not m.get('Marks2'):
        _step(h)
    if m.get('Gift') == 'Enhanced' and m.get('Pick'):
        grow(h, m['Pick'])


def settle(h):
    """Whatever is new on them goes on the sheet. Safe to call at any time: an entry is put on once."""
    for m in held(h):
        if not m.get('Set') and not m.get('Marks2'):
            m['Set'] = True
            _wear(h, m)


def again(h, entries):
    """The same gifts and marks on a row made anew (a new level, or the way into the city)."""
    new = [dict(m) if isinstance(m, dict) else m for m in entries or []]
    for m in new:
        if isinstance(m, dict):
            m.pop('Set', None)
    h['Mutations' if pre(h) else 'mutation_list'] = new
    settle(h)


# ------------------------------------------------------------------ what is theirs to choose
def wants(h):
    """The first thing on them that waits for a choice: ('mark' | 'ability' | 'sense', the entry), or None."""
    for m in held(h):
        if m.get('Marks2'):
            return 'mark', m
        if m.get('Gift') == 'Enhanced' and not m.get('Pick') and _open(h):
            return 'ability', m
        if m.get('Gift') == 'A new sense' and not m.get('Pick'):
            return 'sense', m
    return None


def _open(h):
    done = [m.get('Pick') for m in held(h) if m.get('Gift') == 'Enhanced']
    left = [ab for ab in AB if ab not in done and (h['Abilities'][ab] if pre(h) else h[ab.lower()]) < 20]
    return left


def asks(h):
    """The page's words: (heading, what is asked)."""
    name = h['Name'] if pre(h) else h['name']
    kind = wants(h)[0]
    return {'mark': ('TWO MARKS, AND ONE STAYS', 'The breach has left two marks on %s, and one of them is already going. Which one stays?' % name),
            'ability': ('ENHANCED', 'The breach has made %s more than they were, by one. In what?' % name),
            'sense': ('A NEW SENSE', 'The world has one thing more in it for %s than it had this morning. What is it?' % name)}[kind]


def choices(h):
    """[(label, key)] for what waits."""
    kind, m = wants(h)
    if kind == 'mark':
        return [('%s. %s' % (k['Mark'], says(k['Mark'], k.get('MarkRule', ''))), 'mark%d' % i) for i, k in enumerate(m['Marks2'])]
    if kind == 'sense':
        return [('%s: advantage on %s.' % (w, ' and '.join(sk)), k) for k, (w, sk, _) in SENSES.items()]
    out = []
    for ab in _open(h):
        n = copy.deepcopy(h)
        v = h['Abilities'][ab] if pre(h) else h[ab.lower()]
        grow(n, ab)
        out.append(('%s, %d to %d: %s.' % (AB_NAME[ab], v, v + 1, brings(h, n) or 'nothing by itself: it is the even numbers that count'), ab))
    return out


def brings(a, b):
    """What the second sheet has over the first, in a few words."""
    p, o = pre(a), []
    g = lambda h, big, small: h.get(big if p else small) or 0
    at = lambda h: h['Attack']['Bonus'] if p else h['attack']['bonus']
    plus = lambda h: h['Attack']['Dmg'][2] if p else h['attack']['plus']
    if g(b, 'MaxHp', 'hp_max') > g(a, 'MaxHp', 'hp_max'):
        o.append('%d hit points more' % (g(b, 'MaxHp', 'hp_max') - g(a, 'MaxHp', 'hp_max')))
    if g(b, 'Ac', 'ac') > g(a, 'Ac', 'ac'):
        o.append('armor %d' % g(b, 'Ac', 'ac'))
    if at(b) > at(a):
        o.append('hits better' + (', and harder' if plus(b) > plus(a) else ''))
    sa, sb = (a['Skills'], b['Skills']) if p else (a['skills'], b['skills'])
    more = [k for k in sb if sb[k] > sa.get(k, 0) and k[:1].isupper() and k != 'Constitution save']
    if more:
        o.append('1 better at ' + (more[0] if len(more) == 1 else ', '.join(more[:-1]) + ' and ' + more[-1]))
    if not o and (b['Abilities'] if p else b) and _changed(a, b):
        o.append('1 better at whatever goes by it')
    return '; '.join(o)


def _changed(a, b):
    v = lambda h, ab: _mod(h['Abilities'][ab] if pre(h) else h[ab.lower()])
    return any(v(a, ab) != v(b, ab) for ab in AB)


def pick(h, key):
    """Their choice. Returns what is said of it, or None if that is not one of the choices."""
    w = wants(h)
    if not w or key not in [k for _, k in choices(h)]:
        return None
    kind, m = w
    name = h['Name'] if pre(h) else h['name']
    if kind == 'mark':
        k = m['Marks2'][int(key[4:])]
        m.pop('Marks2')
        m.update(k)
        settle(h)
        return '%s keeps the one mark: %s. The other fades.' % (name, k['Mark'])
    m['Pick'] = key
    if kind == 'sense':
        return '%s. %s has advantage on %s from now on.' % (SENSES[key][0].replace('You see', '%s sees' % name).replace('You hear', '%s hears' % name).replace('You taste', '%s tastes' % name), name.split()[0], ' and '.join(SENSES[key][1]))
    if m.get('Set'):
        grow(h, key)
    else:
        settle(h)
    v = h['Abilities'][key] if pre(h) else h[key.lower()]
    return '%s: %s %d.' % (name, AB_NAME[key], v)


# ------------------------------------------------------------------ in words
SAYS = {'Enhanced': '1 more in one ability.',
        'Another limb': 'Advantage on Athletics.',
        'A new sense': 'One more thing in the world than other people have.',
        'Hide like breachglass': '1 more armor, unless what they wear is heavier than light.',
        'Breachfire blood': 'Whatever the breach does to them is halved, and the first in a day to wound them hand to hand takes 2d6 of it.',
        'Regeneration': '1 hit point back each turn while they stand, and all of them soon after a fight.',
        'Glowing eyes': 'Disadvantage on Stealth in the dark.',
        'Disturbing': 'Disadvantage on Persuasion.',
        'Bioluminescence': 'Under half their hit points their veins glow: disadvantage on Stealth, and no stepping out of sight.',
        'Toxic': 'Nobody but a Breach Medic can heal them by touch.',
        'The breach knows you': 'Affinity one step up, and 1 more Breach Point.'}
HIGH = 'High affinity: 2 more Breach Points, and the breach knows them. When it breaks into a fight, it hits them with one die more than the others.'


def says(name, rule=''):
    return SAYS.get(name, rule)


def lines(h):
    """One line for each gift and each mark, for the plate that says who somebody is."""
    out = [HIGH] if (h.get('Affinity') if pre(h) else h.get('affinity')) == 'High' else []
    for m in held(h):
        g = m.get('Gift')
        if g:
            p = m.get('Pick')
            what = '1 more %s.' % AB_NAME[p] if g == 'Enhanced' and p else '%s: advantage on %s.' % (SENSES[p][0], ' and '.join(SENSES[p][1])) if g == 'A new sense' and p else says(g, m.get('GiftRule', ''))
            out.append('Gift, %s. %s' % (g[:1].lower() + g[1:], what))
        if m.get('Mark') and not m.get('Marks2'):
            out.append('Mark, %s. %s' % (m['Mark'][:1].lower() + m['Mark'][1:], says(m['Mark'], m.get('MarkRule', ''))))
    return out
