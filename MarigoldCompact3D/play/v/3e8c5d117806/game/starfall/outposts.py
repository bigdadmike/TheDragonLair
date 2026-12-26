"""outposts.py - OUTPOSTS, a base of your own (Doc SF-32; owner 13:38 "potential tradewars idea player bases...").
The old BBS trade game let a player seed a world, carry colonists out to it and draw goods from it, and build it up.
Starfall's own version: file a claim on a rock where nobody keeps a port, carry settlers out from the hubs, and the
outpost makes ore or provisions that pile up until you haul them; its depot holds cargo off the ship.
v1 numbers are Doc's STAND-INS, every one [CHECK] for Gandor's sim (mail 13:40). Levels 2-5 (pad and exchange, guns,
yard berth, the listening dish) come after his numbers. Words: Shakespeare's outposts-words.md (95cdb34d) O1-O3; O4-O6
(the raid, the Lowlane's tribute, the dish) wait for those systems."""
from . import core, sector, trade

# Gandor GM-DESIGN section 2 (13:59; sim research\sim_outposts.py): every number below is RULED.
CLAIM_PRICE = 40000          # pays back about day 98
SETTLER_COST = 150           # a head
PER_LOT = 10                 # settlers to a lot of hold
CAP_PER_SIZE = 50            # settler cap: 50 x the world's Size (x1.5 with Settler halls)
RATE_DAYS = 7
RATE = {'ore': 1.0, 'provisions': 0.75}   # lots a week per ten settlers
PILE_CAP = 30
DEPOT_CAP = 40
UPKEEP = 20                  # mk a settler every 28 days
TITHE = 10                   # percent a holder takes in a held system
RAID_PCT = 4                 # a week, x the system's danger; guns cut it to a quarter
SPOIL = 10                   # percent of a provisions pile a cycle, without the cold store
LEVELS = {2: ('pad', 30000, 'Pad and exchange'), 3: ('battery', 60000, 'Guns'), 4: ('berth', 100000, 'Yard berth'),
          5: ('dish', 150000, 'The listening dish')}
NO_CLAIM = ('S40', 'S13')    # the Shoal (wrecks) and Sorrow (Sarai's closed lane)


def mine(state):
    return state.get('Outpost')


def _air(sid):
    return next((x['Profile']['Air'] for x in sector.chart_data()['Systems'] if x['Id'] == sid), 'none')


def good_for(sid):
    """Air you can farm under makes provisions; a bare rock makes ore."""
    return 'provisions' if _air(sid) in ('good', 'wet') else 'ore'


def _profile(state, sid):
    return next((s for s in state['Sector']['Systems'] if s['Id'] == sid), None)


def claimable(state):
    """Gandor 2.1: a spare rock in any system you have charted except a hub, Law 4+, the Shoal and Sorrow."""
    return [s for s in state['Sector']['Systems'] if not s.get('Seat') and s['Law'] < 4 and s['Id'] not in NO_CLAIM and s['Id'] in state['Seen']]


def held(system):
    return system['Faction'] not in ('-', 'LL')


def _size(sid):
    return next((x['Profile']['Size'] for x in sector.chart_data()['Systems'] if x['Id'] == sid), 1)


def cap(state):
    from . import tech
    c = CAP_PER_SIZE * max(1, _size(mine(state)['At']))
    return c * 3 // 2 if tech.done(state, 'halls') else c


def settlers_aboard(state):
    return state['Ship'].get('Settlers', 0)


def lots_aboard(state):
    n = settlers_aboard(state)
    return (n + PER_LOT - 1) // PER_LOT


def weekly(state, o):
    """Lots a week: by the world's air, ten settlers at a time; Leadership +10% a level; less the holder's tithe."""
    lead = max(0, core.rank(trade.best(state, 'Leadership'), 'Leadership'))
    n = RATE[o['Good']] * (o['Settlers'] // PER_LOT) * (100 + 10 * lead) / 100.0
    n = n * (100 - TITHE) / 100.0 if o.get('Tithe') else n
    return n * 0.8 if o.get('Tribute') else n            # the Lowlane's 20%


def tick(state):
    """Gandor 2.2-2.5: the outpost works while you are away, week by week: it makes, it may be raided, the exchange
    (level 2) sells from the pile; every 28 days the settlers' upkeep and, without a cold store, provisions spoil."""
    from . import rng, tech
    o = mine(state)
    if not o:
        return
    here = sector.get(state, o['At'])
    while state['Day'] - o['Since'] >= RATE_DAYS:
        o['Since'] += RATE_DAYS
        o['Frac'] = o.get('Frac', 0.0) + weekly(state, o)
        whole = int(o['Frac'])
        o['Frac'] -= whole
        o['Pile'] = min(PILE_CAP, o['Pile'] + whole)
        odds = RAID_PCT * here['Danger'] // (4 if o.get('Level', 1) >= 3 else 1)
        if not o.get('Tribute') and o['Pile'] and rng.randint(1, 100) <= odds:
            o['Raided'] = {'Day': o['Since'], 'Lots': o['Pile'], 'Lost': o['Settlers'] // 10}
            o['Pile'] = 0
            o['Settlers'] -= o['Settlers'] // 10
        if o.get('Level', 1) >= 2 and o['Pile']:
            k = min(2, o['Pile'])                        # passing traders buy 2 lots a week at 70% of base
            o['Pile'] -= k
            pay = k * trade.good(o['Good'])['Base'] * 70 // 100
            o['Sold'] = o.get('Sold', 0) + pay
        if (o['Since'] - o['Day']) % 28 < RATE_DAYS and o['Since'] - o['Day'] >= 28:
            fee = UPKEEP * o['Settlers']
            o['Owed'] = o.get('Owed', 0) + fee
            if o['Good'] == 'provisions' and not tech.done(state, 'cold'):
                o['Pile'] -= o['Pile'] * SPOIL // 100


def _name(state, sid):
    return sector.get(state, sid)['Name']


def rock(state):
    o = mine(state)
    return (o or {}).get('Rock') or (_name(state, o['At']) if o else '')


def port_options(state, here):
    """What the main port screen offers: file a claim at a hub; take settlers at a hub; see to it where it is."""
    o, out = [], []
    owned = mine(state)
    if here['Pattern'] and here.get('Seat') and not owned and claimable(state):
        o.append(('File an outpost claim at the office. (%s)' % core.mk(CLAIM_PRICE), 'sub:claim'))
    if owned and here['Pattern'] and here.get('Seat'):
        room = min(trade.free_holds(state) * PER_LOT, cap(state) - owned['Settlers'] - settlers_aboard(state))
        if room >= PER_LOT and state['Marks'] >= SETTLER_COST * PER_LOT:
            n = min(room, state['Marks'] // SETTLER_COST) // PER_LOT * PER_LOT
            o.append(('Sign on %d settlers for %s. (%s; %d lot%s of hold)' % (n, _name(state, owned['At']), core.mk(n * SETTLER_COST),
                                                                             n // PER_LOT, '' if n == PER_LOT else 's'), 'op:settle:%d' % n))
    if owned and owned['At'] == here['Id']:
        o.append(('See to your outpost.', 'sub:outpost'))
    return o


def settle(state):
    """What the outpost earned and owes since you last heard, settled as you land anywhere (Gandor 2.3, 2.5)."""
    o = mine(state)
    if not o:
        return
    tick(state)
    sold, owed = o.pop('Sold', 0), o.pop('Owed', 0)
    if sold or owed:
        state['Marks'] += sold - owed
        state['Out'].append('  %s: %s%s.' % (rock(state), ('the pad sold %s from the pile' % core.mk(sold)) if sold else '',
                                              ('%supkeep %s' % ('; ' if sold else '', core.mk(owed))) if owed else ''))


def claim_options(state):
    return [('Claim %s (%s). It would make %s.' % (s['Name'], core.group(s['Faction'])['Name'] if s['Faction'] != '-' else 'nobody',
                                                    good_for(s['Id'])),
             'op:claim:' + s['Id']) for s in claimable(state)] + [('Back to the ship.', 'sub:')]


def name_options(state):
    sysname = _name(state, mine(state)['At'])
    return [('Name it %s.' % n, 'op:name:' + n) for n in (sysname + ' Rock', 'Second Chance', 'Fair Warning', 'Home')]


def firstland_options(state):
    return [('Help them carry the first crates in.', 'sub:outpost'), ('Leave them the crates and go back to the ship.', 'sub:')]


def options(state):
    o = mine(state)
    tick(state)
    ship = state['Ship']
    out = []
    if settlers_aboard(state):
        out.append(('Land the %d settlers.' % settlers_aboard(state), 'op:land'))
    take = min(o['Pile'], trade.free_holds(state))
    if take:
        out.append(('Load %d lot%s of %s from the pile.' % (take, '' if take == 1 else 's', o['Good']), 'op:load:%d' % take))
    room = DEPOT_CAP - sum(o['Depot'].values())
    for gid, n in sorted(ship['Cargo'].items()):
        k = min(n, room)
        if k:
            out.append(('Put %d lot%s of %s in the depot.' % (k, '' if k == 1 else 's', trade.name(gid).lower()), 'op:store:%s:%d' % (gid, k)))
    for gid, n in sorted(o['Depot'].items()):
        k = min(n, trade.free_holds(state))
        if k:
            out.append(('Take %d lot%s of %s out of the depot.' % (k, '' if k == 1 else 's', trade.name(gid).lower()), 'op:fetch:%s:%d' % (gid, k)))
    from . import tech
    lvl = o.get('Level', 1)
    if lvl < 5:
        node, cost, what = LEVELS[lvl + 1]
        if tech.done(state, node) and state['Marks'] >= cost:
            out.append(('Build level %d, %s. (%s)' % (lvl + 1, what.lower(), core.mk(cost)), 'op:level'))
    if lvl >= 3 and tech.done(state, 'shop') and o['Good'] == 'ore' and _shop_lots(o):
        out.append(('Run the machine shop: %d lots of ore into %d of machinery, into the depot.' % (_shop_lots(o) * 2, _shop_lots(o)), 'op:shop'))
    if lvl >= 4:
        if ship['Fuel'] < ship['MaxFuel']:
            out.append(('Fuel at cost. (%s)' % core.mk(_fuel_cost(state)), 'op:fuel'))
        if ship['Hp'] < ship['MaxHp']:
            out.append(('Repair the hull. (%s)' % core.mk((ship['MaxHp'] - ship['Hp']) * 400), 'op:repair'))
    return out + [('Back to the ship.', 'sub:')]


def _shop_lots(o):
    """Machinery the shop can make now: two of ore each, and no more than the depot has room for (it said 'holds 40' and took any number)."""
    return max(0, min(o['Pile'] // 2, DEPOT_CAP - sum((o.get('Depot') or {}).values())))


def _fuel_cost(state):
    from . import ship as shipmod
    return (state['Ship']['MaxFuel'] - state['Ship']['Fuel']) * shipmod.span_fuel_cost(state['Ship']) // 2


def tribute_options(state):
    o = [('Pay.', 'op:tribute:pay'), ('"No."', 'op:tribute:no')]
    if (mine(state) or {}).get('Level', 1) >= 3:
        o.append(('"Look up."', 'op:tribute:guns'))
    return o


def lines(state, sub):
    if sub == 'claim':
        return ['THE CLAIMS OFFICE. A window at the back of the office, with a brass grille and a clerk who has done this before.',
                'A claim on a rock where nobody keeps a port is %s, filed today. Settlers sign on at any hub, %s a head.' % (
                    core.mk(CLAIM_PRICE), core.mk(SETTLER_COST)), 'Rocks you have charted that nobody has a port on:']
    if sub == 'claimname':
        o = mine(state)
        return ['"A rock in %s," she says, reading your form. "No port, no holder, nobody\'s ever filed on it. That is either a' % _name(state, o['At']),
                'bargain or a warning." She stamps it. "The claim is yours while you keep a beacon lit on it. Name it something',
                'you\'ll want to say out loud."', '',
                '%s> The log has the claim, %s. The log has the fee at forty thousand marks and the upkeep at twenty marks a' % (
                    state['Ship']['Name'], 'Captain' if 'first-payment' in state['Flags'] else 'Acting-Captain'),
                'settler every twenty-eight days.',
                '', '(Type its name, or choose one.)']
    if sub == 'tribute':
        return ['A hull in no colours comes in over %s while you are loading, lands on the far side of the pad, and a man walks' % rock(state),
                'across with his hands open and a slate under his arm. He is polite. "Nice rock," he says. "Lot of empty sky round',
                'it. Lot of people pass through that sky. Some of them aren\'t friendly." He holds out the slate. "A small regular',
                'amount, and none of them will ever stop here. That is a promise, from people who keep theirs."', '',
                '%s> The log has the tribute at a fifth of what %s makes. The log has the hull\'s drive at two spans.' % (state['Ship']['Name'], rock(state))]
    if sub == 'firstland':
        o = mine(state)
        return ['You bring them out on ice, wake them in the hold, and watch them walk down the ramp onto %s: %s, a beacon' % (
                    rock(state), 'a green dark under a low sky' if o['Good'] == 'provisions' else 'a grey plain under a black sky'),
                'blinking, one prefab hut. Nobody says anything for a while. Then a woman with two children kneels down, picks up a',
                'handful of grit, and lets it run through her fingers. "Well," she says. "It\'s ours." One of the children asks where',
                'the trees are. Nobody answers.', '',
                '%s> The log has %d settlers landed at %s, day %d. The log has the depot empty. The log has the beacon lit.' % (
                    state['Ship']['Name'], o['Settlers'], rock(state), state['Day'])]
    o = mine(state)
    tick(state)
    raid = []
    if o.get('Raided'):
        rd = o.pop('Raided')
        raid = ['You come in to %s and the beacon is dark. The hut door is open. The pile is gone, the settlers are in the one' % rock(state),
                'room that locks, and there are scorch marks on the pad from a hull that did not care where it landed. "They took the',
                'lot," says the woman with two children. "They said we should get guns, if we wanted to keep anything."', '',
                '%s> The log has the pile at zero: %d lots taken, day %d. The log has %d settlers gone with them.' % (
                    state['Ship']['Name'], rd['Lots'], rd['Day'], rd['Lost']), '']
    board = raid + ['Somebody has nailed a board to the side of the hut. At the bottom, in a child\'s hand, the weather.', '',
             '  %s // settlers: %d // waiting: %d lots %s // in the depot: %d lots' % (rock(state), o['Settlers'], o['Pile'], o['Good'], sum(o['Depot'].values())),
             '  weather: %s' % ('grey, no rain (again)' if o['Good'] == 'ore' else 'wet, the domes fogged (again)'), '']
    return board + ['YOUR OUTPOST, %s at %s, claimed on day %d.' % (rock(state), _name(state, o['At']), o['Day']),
            '  %d settlers. They make %s: %d lot%s a week (one for every %d settlers), up to %d waiting.' % (
                o['Settlers'], o['Good'], o['Settlers'] // PER_LOT, '' if o['Settlers'] // PER_LOT == 1 else 's', PER_LOT, PILE_CAP),
            '  The pile: %d lot%s of %s.' % (o['Pile'], '' if o['Pile'] == 1 else 's', o['Good']),
            '  Level %d. Settler cap %d. Upkeep %s a settler every 28 days%s%s.' % (o.get('Level', 1), cap(state), core.mk(UPKEEP),
                '; the holder takes a tenth' if o.get('Tithe') else '', '; the Lowlane take a fifth' if o.get('Tribute') else ''),
            '  The depot: %s (holds %d).' % (', '.join('%d %s' % (n, trade.name(g).lower()) for g, n in sorted(o['Depot'].items()) if n) or 'empty', DEPOT_CAP)]


def act(state, parts):
    out, ship = state['Out'], state['Ship']
    what = parts[1]
    if what == 'claim' and not mine(state) and state['Marks'] >= CLAIM_PRICE:
        sid = parts[2]
        s = _profile(state, sid)
        if not s or sid not in [x['Id'] for x in claimable(state)]:
            return
        tithe = held(s)
        if tithe and state['Rep'].get(s['Faction'], 0) < 2 and not core.check(state, 'Admin', 12, 'the holder\'s office (standing +2 needs no roll)'):
            out.append('The office of %s will not stamp it today.' % core.group(s['Faction'])['Name'])
            state['Sub'] = ''
            return
        state['Marks'] -= CLAIM_PRICE
        state['Outpost'] = {'At': sid, 'Day': state['Day'], 'Since': state['Day'], 'Good': good_for(sid), 'Settlers': 0, 'Pile': 0, 'Depot': {},
                            'Level': 1, 'Tithe': tithe}
        state['Sub'] = 'claimname'
        out.append('Claim filed on %s: %s.' % (_name(state, sid), core.mk(CLAIM_PRICE)))
    elif what == 'level' and mine(state):
        from . import tech
        o = mine(state)
        lvl = o.get('Level', 1)
        if lvl < 5:
            node, cost, what_ = LEVELS[lvl + 1]
            if tech.done(state, node) and state['Marks'] >= cost:
                state['Marks'] -= cost
                o['Level'] = lvl + 1
                out.append('%s is level %d now: %s. %s.' % (rock(state), lvl + 1, what_.lower(), core.mk(cost)))
    elif what == 'shop' and mine(state):
        o = mine(state)
        k = _shop_lots(o)
        if k:
            o['Pile'] -= 2 * k
            o['Depot']['machinery'] = o['Depot'].get('machinery', 0) + k
            out.append('The machine shop runs all night: %d lot%s of machinery into the depot.' % (k, '' if k == 1 else 's'))
    elif what == 'fuel' and mine(state) and mine(state).get('Level', 1) >= 4:
        c = _fuel_cost(state)
        if state['Marks'] >= c:
            state['Marks'] -= c
            ship['Fuel'] = ship['MaxFuel']
            out.append('Fuel at cost from your own berth: %s.' % core.mk(c))
    elif what == 'repair' and mine(state) and mine(state).get('Level', 1) >= 4:
        c = (ship['MaxHp'] - ship['Hp']) * 400
        if state['Marks'] >= c:
            state['Marks'] -= c
            ship['Hp'] = ship['MaxHp']
            out.append('Your own berth patches her up: %s.' % core.mk(c))
    elif what == 'tribute' and mine(state):
        o = mine(state)
        o['TributeAsked'] = True
        state['Sub'] = 'outpost'
        if parts[2] == 'pay':
            o['Tribute'] = True
            out.append('He nods, as if you have done something sensible.')
        elif parts[2] == 'guns' and o.get('Level', 1) >= 3:
            state['Rep']['LL'] = state['Rep'].get('LL', 0) + 1
            out.append('He looks at the turrets for a long moment. "Fair," he says. "Another time."')
        else:
            out.append('"Your rock," he says, and walks back across the pad without hurrying.')
    elif what == 'name' and mine(state):
        nm = ':'.join(parts[2:]).strip()[:24] or _name(state, mine(state)['At'])
        mine(state)['Rock'] = nm
        state['Sub'] = ''
        out.append('The clerk writes "%s" in the book in a good round hand. Now it needs people.' % nm)
    elif what == 'settle' and mine(state):
        n = int(parts[2])
        cost = n * SETTLER_COST
        if n <= 0 or state['Marks'] < cost or (lots_aboard(state) + n // PER_LOT) > lots_aboard(state) + trade.free_holds(state):
            return
        state['Marks'] -= cost
        ship['Settlers'] = settlers_aboard(state) + n
        out.append('%d settlers come aboard with their kit, bound for %s: %s.' % (n, rock(state), core.mk(cost)))
    elif what == 'land' and mine(state) and mine(state)['At'] == state['At']:
        o = mine(state)
        tick(state)
        n = settlers_aboard(state)
        o['Settlers'] = min(cap(state), o['Settlers'] + n)
        ship['Settlers'] = 0
        if not o.get('Landed'):
            o['Landed'] = True
            state['Sub'] = 'firstland'                     # Shakespeare O2, the first time
        else:
            out.append('%d settlers go down to %s. The outpost has %d now.' % (n, rock(state), o['Settlers']))
    elif what == 'load' and mine(state):
        o = mine(state)
        k = min(int(parts[2]), o['Pile'], trade.free_holds(state))
        if k > 0:
            o['Pile'] -= k
            ship['Cargo'][o['Good']] = ship['Cargo'].get(o['Good'], 0) + k
            state['Paid'][o['Good']] = (state['Paid'].get(o['Good'], 0) * (ship['Cargo'][o['Good']] - k)) // ship['Cargo'][o['Good']]
            from . import ledger
            ledger.on_buy(state, sector.here(state), o['Good'], k)
            out.append('%d lot%s of %s from your own pile. They cost you nothing at the dock.' % (k, '' if k == 1 else 's', o['Good']))
    elif what in ('store', 'fetch') and mine(state):
        o, gid, k = mine(state), parts[2], int(parts[3])
        if gid not in trade.GOODS:
            return
        if what == 'store':
            k = min(k, ship['Cargo'].get(gid, 0), DEPOT_CAP - sum(o['Depot'].values()))
            if k > 0:
                ship['Cargo'][gid] -= k
                if not ship['Cargo'][gid]:
                    del ship['Cargo'][gid]
                o['Depot'][gid] = o['Depot'].get(gid, 0) + k
                out.append('%d lot%s of %s into the depot.' % (k, '' if k == 1 else 's', trade.name(gid).lower()))
        else:
            k = min(k, o['Depot'].get(gid, 0), trade.free_holds(state))
            if k > 0:
                o['Depot'][gid] -= k
                ship['Cargo'][gid] = ship['Cargo'].get(gid, 0) + k
                out.append('%d lot%s of %s out of the depot.' % (k, '' if k == 1 else 's', trade.name(gid).lower()))
