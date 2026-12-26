"""The markets (0.9.5; tables 1, the book's chapter 9; Gandor 12-23 00:54). Until now a district's "25 % under list" was in the data and there was nothing to buy.

Who sells what where: SHOPS. The price is the book's, cut as the district cuts it, and then 5 % a band by how the seller there who likes you best
stands to you (city.price). Buying takes no Part of the day. What is bought for the crew is in c['bag']; what is put into somebody or onto them is in
h['gear'], and is put on again whenever their row is made anew (rules.resheet). No drawing, no dice."""
from . import grow, moves, paths, rules

# id: what it is called, list price, the kind of shop, for one of them or for the bag, what it does (in a button)
GOODS = {
    'vial': ('a stabilizer vial', 50, 'breach', 'one', '1 Strain off, now; one a day each'),
    'grenade': ('a breach grenade', 25, 'gear', 'bag', '2d6 to two of them, first thing in your next fight with two or more; you can carry 3'),
    'dampener': ('a dampener', 200, 'breach', 'bag', "a Null-Tech's field in a box: once a day, when the breach breaks into a fight, it does half to all of you"),
    'plate': ('breachglass plate', 400, 'gear', 'one', '2 more armor, and what the breach does to them is halved'),
    'subdermal': ('subdermal armor', 400, 'ware', 'one', '1 more armor, for good'),
    'interface': ('a neural interface', 200, 'ware', 'one', '1 more on every Metasphere check, for good'),
    'socket': ('a data socket and a chip', 150, 'ware', 'one', 'one skill they were never taught, for good'),
}
SHOPS = {'the-upper-spires': ('gear', 'ware'), 'the-outer-districts': ('gear',), 'the-underveil': ('breach', 'ware'),
         'the-uplink-wards': ('gear',), 'the-circuit': ('ware',), 'the-dust-gate': ('gear', 'breach', 'ware'), 'the-karnak-field': ('gear',),
         'the-long-quay': ('gear', 'breach', 'ware'), 'the-works': ('breach',), 'the-below-water': ('gear', 'ware')}
SOLD_AS = {'gear': 'gear', 'ware': 'cyberware', 'breach': 'breach tech'}
WARE = ('subdermal', 'interface', 'socket')
MOST = 3                                                             # grenades in the bag
CHIPS = ('Perception', 'Insight', 'Investigation', 'Stealth', 'Tech', 'Persuasion', 'Deception', 'Athletics', 'Vaultlore', 'Breachlore', 'Medicine', 'Survival', 'Metasphere')
ON = {'gear': 'on', 'ware': 'into', 'breach': 'for'}


def _city():
    from . import city
    return city


# ------------------------------------------------------------------ what it does to a row
def has(h, gid):
    return any(g['id'] == gid for g in h.get('gear', ()))


def slots(h):
    """The book: as many as your Constitution modifier and 2, at least 1."""
    return max(1, 2 + rules.mod(h['con']))


def worn(h):
    return sum(1 for g in h.get('gear', ()) if g['id'] in WARE) + grow.slots(h)


def put_on(h, g):
    """One thing's work on the row. Called once when it is bought, and once for each thing whenever the row is made anew."""
    if g['id'] == 'subdermal':
        h['ac'] += 1
    elif g['id'] == 'plate':
        h['ac'] += 2
        h['plated'] = True
    elif g['id'] == 'interface':
        h['skills']['Metasphere'] = rules.skill_bonus(h, 'Metasphere') + 1
    elif g['id'] == 'socket':
        h['skills'][g['skill']] = rules.mod(h[rules.SKILL_ABILITY[g['skill']]]) + rules.prof(h['level']) + (1 if g['skill'] == 'Metasphere' and (has(h, 'interface') or grow.worn(h, 'interface')) else 0)


def again(h, gear):
    """The same things on a new row."""
    if gear:
        h['gear'] = []
        for g in gear:
            put_on(h, g)
            h['gear'].append(dict(g))


def carried(h):
    """What they wear and carry in them, for the crew's side."""
    return ['breachglass plate' if g['id'] == 'plate' else 'subdermal armor' if g['id'] == 'subdermal' else 'a neural interface' if g['id'] == 'interface' else 'a chip for %s' % g['skill'] for g in h.get('gear', ())]


def in_the_bag(c):
    """What the crew carries between them, in words, or ''."""
    b = c.get('bag') or {}
    n = b.get('grenade', 0)
    return ' and '.join(['%s breach grenade%s' % ({1: 'a', 2: 'two', 3: 'three'}.get(n, n), '' if n == 1 else 's')] * bool(n) + ['a dampener'] * bool(b.get('dampener')))


# ------------------------------------------------------------------ the stalls
def seller(c):
    """Whoever here likes you best sells to you: the price goes by them. None: nobody here will."""
    there = [f for f in _city().district(c).get('Present', []) if f in c['standing']]
    best = max(there, key=lambda f: c['standing'][f], default=None)
    return None if best is None or _city().band(c['standing'][best]) in ('Hostile', 'Hunted') else best


def kinds(c):
    return SHOPS.get(c['at'], ()) if c['at'] not in c['closed'] else ()


def cost(c, gid):
    n = _city().price(c, GOODS[gid][1], seller(c))
    return max(1, round(n * .75)) if smuggler(c) else n


def smuggler(c):
    """0.10.0: somebody who knows somebody."""
    return next((h for h in c['crew'] if paths.on(h, 'Smuggler')), None)


def why_not(c, h, gid):
    """Why this one cannot have it, or ''."""
    if gid == 'vial':
        return 'has no Strain' if h['strain'] < 1 else 'has had one today' if h.get('vial_day') == c['day'] else ''
    if (has(h, gid) or grow.worn(h, gid)) and gid != 'socket':
        return 'has it already'
    if gid == 'plate':
        return '' if h['cls'] in ('Breacher', 'Null-Tech') else 'was never taught to move in it'
    return 'has no room for more (%d of %d)' % (worn(h), slots(h)) if worn(h) >= slots(h) else ''


def chips(h):
    return [s for s in CHIPS if s not in h['skills']]


def options(c):
    """What can be pressed while the crew stands at the stalls. c['market'] is {'item', 'who'} as far as they have got."""
    m, o = c['market'], []
    if m.get('who'):
        h = next(x for x in c['crew'] if x['name'] == m['who'])
        for s in chips(h):
            o.append({'cmd': 'market chip %s' % s, 'pct': None, 'label': 'A chip for %s: %s rolls %+d, and rolled %+d (%d cr)' % (
                s, h['name'], rules.mod(h[rules.SKILL_ABILITY[s]]) + rules.prof(h['level']), rules.skill_bonus(h, s), cost(c, 'socket'))})
        return o + [{'cmd': 'market back', 'label': 'Something else', 'pct': None}]
    if m.get('item'):
        gid = m['item']
        for h in c['crew']:
            no = why_not(c, h, gid)
            tail = {'vial': 'Strain %d' % h['strain'], 'plate': 'armor %d now' % h['ac'], 'subdermal': 'armor %d now' % h['ac'], 'interface': 'Metasphere %+d now' % rules.skill_bonus(h, 'Metasphere')}.get(gid, '')
            room = 'room for %d more' % (slots(h) - worn(h)) if gid in WARE else ''
            o.append({'cmd': None if no else 'market for %s' % h['name'], 'pct': None,
                      'label': '%s %s' % (h['name'], no) if no else 'For %s (%s)' % (h['name'], ', '.join(x for x in (tail, room, '%d cr' % cost(c, gid)) if x))})
        return o + [{'cmd': 'market back', 'label': 'Something else', 'pct': None}]
    for gid, (name, _, kind, whose, does) in GOODS.items():
        if kind not in kinds(c):
            continue
        n, label = cost(c, gid), '%s, %d cr: %s' % (name[:1].upper() + name[1:], cost(c, gid), does)
        full = gid == 'grenade' and c.get('bag', {}).get('grenade', 0) >= MOST or gid == 'dampener' and c.get('bag', {}).get('dampener')
        nobody = whose == 'one' and all(why_not(c, h, gid) for h in c['crew'])
        o.append({'cmd': None if full or nobody or n > c['credits'] else 'market buy %s' % gid, 'pct': None,
                  'label': label + ('. You have %s' % ('three' if gid == 'grenade' else 'one') if full else ('. Nobody needs one now' if gid == 'vial' else '. Nobody else here can use it' if any(has(h, gid) for h in c['crew']) else '. Nobody here can use it') if nobody else '. You have %d credits' % c['credits'] if n > c['credits'] else '')})
    return o + [{'cmd': 'market leave', 'label': 'Leave the stalls', 'pct': None}]


def door(c):
    """The button that leads here, or nothing."""
    ks = kinds(c)
    if not ks:
        return []
    if not seller(c):
        return [{'cmd': None, 'label': 'The market: nobody here will sell to you', 'pct': None}]
    cut = _city().district(c).get('Cut') or 0
    f = _city().price_factor(c, seller(c))
    said = [('%d %% under list' % cut) if cut > 0 else ('%d %% over list' % -cut) if cut < 0 else 'at list price']
    if f != 1:
        said.append('and %s %s you %d %% %s' % (_city()._the(seller(c)).replace('The ', 'the '), 'give' if f < 1 else 'charge', round(abs(1 - f) * 100), 'off' if f < 1 else 'more'))
    if smuggler(c):
        said.append('and another 25 % off for ' + smuggler(c)['name'])
    names = [SOLD_AS[k] for k in ks]
    return [{'cmd': 'market', 'label': 'The market: %s, %s' % (' and '.join([', '.join(names[:-1]), names[-1]] if len(names) > 1 else names), ', '.join(said)), 'pct': None}]


def pay(c, gid):
    n = cost(c, gid)
    c['credits'] -= n
    _city()._note(c, 'BUY %s %d' % (gid, n))
    return n


def act(c, cmd, out):
    w = cmd.split(' ', 2)
    m = c.get('market')
    if len(w) == 1:
        c['market'] = {}
        out.append(SAY['door'].get(c['at'], SAY['door']['']))
        return
    if w[1] == 'leave':
        c.pop('market')
    elif w[1] == 'back':
        c['market'] = {}
        out.append(SAY['door'].get(c['at'], SAY['door']['']))
    elif w[1] == 'buy':
        gid = w[2]
        if GOODS[gid][3] == 'one':
            m['item'] = gid
            out.append('%s, %d credits: %s. For whom?' % (GOODS[gid][0][:1].upper() + GOODS[gid][0][1:], cost(c, gid), GOODS[gid][4]))
            return
        n, bag = pay(c, gid), c.setdefault('bag', {})
        if gid == 'grenade':
            bag['grenade'] = bag.get('grenade', 0) + 1
            out.append('%d credits. %s' % (n, SAY['grenade'][bag['grenade'] - 1]))
        else:
            bag['dampener'] = {'day': 0}
            out.append('%d credits. %s' % (n, SAY['dampener']))
    elif w[1] == 'for':
        h = next(x for x in c['crew'] if x['name'] == w[2])
        gid = m['item']
        if gid == 'socket':
            m['who'] = h['name']
            out.append('A tray of chips the size of a fingernail, each with one word on it. Which one for %s?' % h['name'])
            return
        n = pay(c, gid)
        if gid == 'vial':
            h['strain'] -= 1
            h['vial_day'] = c['day']
            out.append('%d credits. %s' % (n, SAY['vial'].format(name=h['name'], n=h['strain'])))
        else:
            g = {'id': gid}
            put_on(h, g)
            h.setdefault('gear', []).append(g)
            out.append('%d credits. %s' % (n, SAY[gid].format(name=h['name'], ac=h['ac'], n=h['skills'].get('Metasphere', 0))))
        c['market'] = {}
    elif w[1] == 'chip':
        h = next(x for x in c['crew'] if x['name'] == m['who'])
        n, g = pay(c, 'socket'), {'id': 'socket', 'skill': w[2]}
        put_on(h, g)
        h.setdefault('gear', []).append(g)
        out.append('%d credits. %s' % (n, SAY['socket'].format(name=h['name'], skill=w[2], n=h['skills'][w[2]])))
        c['market'] = {}


SAY = {                                                               # stand-in words, for Shakespeare
    'door': {'': 'Stalls, and behind every stall somebody who watched you come.',
             'the-upper-spires': 'Glass counters, one thing to a counter, and a clerk who asks whether you have an appointment before asking what you want.',
             'the-outer-districts': 'Blankets on the pavement, and on the blankets everything that came off something else.',
             'the-underveil': 'Nobody calls out what they sell down here. You look at a thing until somebody names a number.',
             'the-uplink-wards': 'Everything has a label, and every label has a stamp, and every stamp has a fee.',
             'the-circuit': 'Racks of rigs with their lids off, warm from the last owner.',
             'the-dust-gate': 'Ninety seconds between two patrols, and forty people who can sell you anything in sixty.',
             'the-karnak-field': 'One truck, one tarpaulin, and prices that know how far it is to the next truck.',
             'the-long-quay': 'If it has ever been on a boat, it is on the Long Quay, and somebody is leaning on it.',
             'the-works': 'They make it at one end of the hall and sell it at the other, and it is still warm.',
             'the-below-water': 'Used, says the board, and does not say by whom.'},
    'grenade': ['It goes in the bag, wrapped in a sock.', 'Two in the bag now. You walk a little more carefully.', 'Three. That is as many as anybody sane carries.'],
    'dampener': 'A box the size of a loaf, with a switch on it and a hum you feel in your teeth.',
    'vial': '{name} drinks it standing, and holds on to the counter until it has gone down. Strain {n}.',
    'plate': '{name} has armor {ac} now, and it throws back a green that is not in the room.',
    'subdermal': 'An hour under a lamp, and {name} has armor {ac} and a stiff neck.',
    'interface': 'A small cold thing behind the ear. {name} closes both eyes and still sees the room. Metasphere {n:+d}.',
    'socket': 'The chip clicks in, and {name} remembers learning something that nobody ever taught them. {skill} {n:+d}.'}
