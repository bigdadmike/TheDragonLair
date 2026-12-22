"""trade.py - the trade network (owner 2026-11-25 23:41-23:46).

"Allow them to trade in commodities, and some like in Tradewars could be illegal and generate good or bad reputation...
instead of traveling to cities in a ship, they do it through the nets to get to different commodity markets... a trade
network of like 50 sites... the amount they can trade depends on how big the warehouse they rent, and like their flat
has expenses and potential upgrades... events in commodities should allow them to bribe or hack or some options that
pit skill to avoid consequence, and markets should have events that drive some down while driving up others... more
sources to sell information you have collected, with varying degrees of rarity."

  - 50 market sites: ten districts x five kinds (exchange, bazaar, freight depot, grey board, data broker). Connecting
    to one costs its fee and an hour or two. Each site wants some goods more than others (its demand is fixed per site).
  - 16 commodities. Prices move every day; a market event (one a day, from data/trade.json) pushes some goods up and
    others down for three days. Contraband trades only on the grey boards, pays well, and moves heat, street rep and
    standing; relief crates cost you and give back.
  - What you hold is limited by the warehouse you rent (pockets: 6; a locker: 20; ... a hangar: 400). Rent is weekly,
    on billing day. Upgrades: locks, a shielded hold, climate control, a freight dock.
  - Contraband draws interdictions: a pending stop you answer with bribe, hack (Intrusion), talk (Negotiation), dump the
    cargo, or take the fine. The checks are shown like every roll (dice.py).
  - Intel: a finished job leaves a file of some rarity (common to legendary) that brokers and grey boards buy, each at
    its own price.
No dice: prices, events and stops come from hashes of the seed, the day and a name (the no-dice rule), so a save plays
the same. trade.json holds the numbers (Gandor's to tune)."""
import json
import os
import zlib

from . import dice, journal

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'trade.json')


def rules(content):
    if 'Trade' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['Trade'] = json.load(handle)
        except (OSError, ValueError):
            content['Trade'] = {}
    return content['Trade']


def ensure(state):
    t = state.setdefault('Trade', {})
    t.setdefault('Site', '')
    t.setdefault('Warehouse', 'none')
    t.setdefault('Upgrades', [])
    t.setdefault('Cargo', {})            # commodity id -> {'Qty', 'Paid'} (Paid: what the stack cost in all)
    t.setdefault('Intel', [])            # [{'Id', 'Rarity', 'Topic', 'Faction', 'Value', 'Day'}]
    t.setdefault('Stop', None)           # a pending interdiction
    t.setdefault('Seq', 0)
    t.setdefault('Offer', None)          # a side quest someone just put to you (goods yes / goods no)
    t.setdefault('Quests', [])           # accepted: deliveries and couriers with a site and a due day
    t.setdefault('Tip', None)            # a paid look at the next market event
    t.setdefault('Dealt', {'Day': 0, 'Units': {}})       # what each market has dealt in with you today: '<site>|<good>' -> units
    return t


def _hash(state, *parts):
    seed = str((state.get('Rng') or {}).get('Seed', 0))
    return zlib.crc32(('|'.join([seed] + [str(p) for p in parts])).encode('utf-8'))


def goods(content):
    return {g['Id']: g for g in rules(content).get('Commodities', [])}


def sites(content):
    """The fifty sites, numbered 1..50: district x kind."""
    r = rules(content)
    out = []
    for district_id, district in r.get('Districts', []):
        for kind in r.get('SiteKinds', []):
            sid = '%s-%s' % (district_id, kind['Id'])
            out.append({'Number': len(out) + 1, 'Id': sid, 'Name': (r.get('Names') or {}).get(sid) or '%s %s' % (district, kind['Name']),
                        'District': district_id, 'Where': district, 'Kind': kind['Id'], 'Fee': int(kind['Fee']), 'Hours': int(kind['Hours']),
                        'Black': bool(kind['Black']), 'Broker': bool(kind['Broker']), 'Security': int(kind['Security']) + (2 if district_id == 'authority' else 0)})
    return out


def site(content, key):
    key = str(key or '').strip().lower()
    for s in sites(content):
        if key in (str(s['Number']), s['Id']) or (len(key) > 3 and key in s['Name'].lower()):
            return s
    return None


def limits(content):
    return rules(content).get('Limits') or {}


def demand(state, the_site, good_id, content=None):
    """How much a site wants a good: -15..+15 percent, fixed for the site (Gandor 2026-12-22; it was 35 each way)."""
    most = int((limits(content) if content is not None else {}).get('Demand', 15))
    return int(_hash(state, 'demand', the_site['Id'], good_id) % (2 * most + 1)) - most


def daily(state, content, good_id):
    """How many of a good one market deals in with you in a day (Gandor 2026-12-22): about 500 credits' worth at the base price, at
    least one; twice that for contraband; more with a bigger warehouse."""
    g = goods(content)[good_id]
    house = next((w for w in rules(content).get('Warehouses', []) if w['Id'] == ensure(state)['Warehouse']), {})
    worth = int(house.get('Daily', 500)) * (int(limits(content).get('ContrabandPct', 200)) if g.get('Illegal') else 100) // 100
    return max(1, worth // int(g['Base']))


def left(state, content, the_site, good_id):
    """How many of a good this market will still buy from you or sell to you today."""
    dealt = ensure(state)['Dealt']
    done = int(dealt['Units'].get('%s|%s' % (the_site['Id'], good_id), 0)) if int(dealt['Day']) == int(state['Day']) else 0
    return max(0, daily(state, content, good_id) - done)


def _deal(state, the_site, good_id, qty):
    dealt = ensure(state)['Dealt']
    if int(dealt['Day']) != int(state['Day']):
        dealt['Day'], dealt['Units'] = int(state['Day']), {}
    key = '%s|%s' % (the_site['Id'], good_id)
    dealt['Units'][key] = int(dealt['Units'].get(key, 0)) + int(qty)


def left_text(state, content, the_site, good_id, buying):
    """What they will still do today, in a sentence."""
    n, w = left(state, content, the_site, good_id), rules(content)['Words']
    if n <= 0:
        return w['none_buy' if buying else 'none_sell']
    if goods(content)[good_id].get('Illegal'):
        return w['contraband'].format(n=n)
    return w['buy' if buying else 'sell'].format(n=n)


def event(state, content, day=None):
    """Today's market event (each lasts three days; the newest wins where they overlap)."""
    events = rules(content).get('Events', [])
    if not events:
        return None
    day = int(state['Day'] if day is None else day)
    start = day - day % 3
    return events[_hash(state, 'event', start) % len(events)]


def price(state, content, the_site, good_id, day=None, hour=None):
    """Today's price of a good at a site. The base, the site's demand, a daily swing, and the event."""
    g = goods(content)[good_id]
    day = int(state['Day'] if day is None else day)
    swing = int(g.get('Swing', 30))
    wave = int(_hash(state, 'swing', good_id, day) % (2 * swing + 1)) - swing
    ev = event(state, content, day) or {}
    shift = int((ev.get('Up') or {}).get(good_id, 0)) + int((ev.get('Down') or {}).get(good_id, 0))
    value = int(g['Base']) * (100 + demand(state, the_site, good_id, content)) * (100 + wave // 2) * (100 + shift) // 1000000
    if hour is None and day == int(state['Day']):
        from . import pulse
        hour = pulse.hour(state)
    if hour is not None:                                # the market never sleeps (owner 23:51): a drift every two hours
        drift = int(_hash(state, 'tick', good_id, the_site['District'], day, int(hour) // 2) % 13) - 6
        value = value * (100 + drift) // 100
    return max(1, value)


def space(state, content):
    t = ensure(state)
    house = next((w for w in rules(content).get('Warehouses', []) if w['Id'] == t['Warehouse']), {'Space': 6})
    room = int(house['Space'])
    if 'dock' in t['Upgrades']:
        room = room * 3 // 2
    return room


def used(state, content):
    g = goods(content)
    return sum(int(stack['Qty']) * int(g.get(gid, {}).get('Size', 1)) for gid, stack in ensure(state)['Cargo'].items())


def weekly(state, content):
    """Rent and upgrades, a week (billing day adds it)."""
    t = ensure(state)
    house = next((w for w in rules(content).get('Warehouses', []) if w['Id'] == t['Warehouse']), {'Rent': 0})
    from . import perks
    return perks.pct(int(house.get('Rent', 0)) + sum(int(u.get('Rent', 0)) for u in rules(content).get('Upgrades', []) if u['Id'] in t['Upgrades']),
                     perks.value(state, 'WarehousePct', content=content))


def week(state, content):
    """Billing day: rent, then spoilage without climate control, break-ins without locks. Returns lines."""
    t = ensure(state)
    lines = []
    due = weekly(state, content)
    if due:
        from . import economy
        economy.charge(state, due, 'warehouse', 'the warehouse, a week')
        lines.append('Warehouse %d.' % due)
    g = goods(content)
    if 'climate' not in t['Upgrades']:
        for gid, stack in list(t['Cargo'].items()):
            if g.get(gid, {}).get('Kind') in ('Food', 'Medical') and int(stack['Qty']) >= 5:
                lost = max(1, int(stack['Qty']) // 10)
                _remove(t, gid, lost)
                lines.append('%d %s went off in the heat. Climate control stops that.' % (lost, g[gid]['Name'].lower()))
    if 'locks' not in t['Upgrades'] and t['Cargo'] and _hash(state, 'breakin', state['Day']) % 100 < 12:
        gid = sorted(t['Cargo'])[_hash(state, 'breakin-what', state['Day']) % len(t['Cargo'])]
        lost = max(1, int(t['Cargo'][gid]['Qty']) // 10)
        _remove(t, gid, lost)
        lines.append('Someone got into the warehouse: %d %s gone. Better locks stop that.' % (lost, g[gid]['Name'].lower()))
    return lines


def _remove(t, gid, qty):
    stack = t['Cargo'][gid]
    have = int(stack['Qty'])
    qty = min(have, int(qty))
    paid = int(stack['Paid']) * qty // max(1, have)
    stack['Qty'] = have - qty
    stack['Paid'] = int(stack['Paid']) - paid
    if stack['Qty'] <= 0:
        del t['Cargo'][gid]
    return qty, paid


# ---------------------------------------------------------------- the commands

def here(state, content):
    return site(content, ensure(state)['Site'])


def text(state, content):
    """trade: where you are, the warehouse, the cargo, today's event, and what the site pays."""
    t = ensure(state)
    g = goods(content)
    lines = ['---- THE TRADE NET ----']
    ev = event(state, content)
    if ev:
        lines.append('Market news: %s' % ev['Text'])
    house = next((w for w in rules(content).get('Warehouses', []) if w['Id'] == t['Warehouse']), {'Name': 'pockets'})
    lines.append('Storage: %s, %d of %d used, rent %d a week.%s' % (house['Name'], used(state, content), space(state, content), weekly(state, content),
                 (' Upgrades: ' + ', '.join(t['Upgrades']) + '.') if t['Upgrades'] else ''))
    if t['Cargo']:
        lines.append('Cargo: ' + ', '.join('%d %s (paid %d each)' % (int(s['Qty']), g[gid]['Name'].lower(), int(s['Paid']) // max(1, int(s['Qty'])))
                                            for gid, s in sorted(t['Cargo'].items()) if gid in g))
    if t['Intel']:
        lines.append('Intel to sell: ' + ', '.join('%s (%s, %s)' % (i['Topic'], i['Rarity'], i['Faction']) for i in t['Intel']))
    if t['Stop']:
        lines.extend(stop_text(state, content))
        return lines
    s = here(state, content)
    if s is None:
        lines.append('You are not connected to a market. goods sites lists the fifty; goods go <number> connects (a fee and an hour or two).')
        return lines
    lines.append('Connected to %s (site %d)%s%s.' % (s['Name'], s['Number'], ', a grey board: contraband trades here' if s['Black'] else '',
                                                    ', a broker: intel sells here' if s['Broker'] else ''))
    for gid, good in g.items():
        if good.get('Illegal') and not s['Black']:
            continue
        mark = '  (contraband)' if good.get('Illegal') else ''
        lines.append('  %-26s %5d   size %d   you hold %d   %d more today%s' % (good['Name'], price(state, content, s, gid), int(good.get('Size', 1)),
                                                                             int(t['Cargo'].get(gid, {}).get('Qty', 0)), left(state, content, s, gid), mark))
    lines.append('They keep %d%% of what you sell.' % int(limits(content).get('Keeps', 10)))
    lines.append('goods buy <good> <how many>, goods sell <good> <how many|all>, goods intel, goods rent <storage>, goods upgrade <name>.')
    return lines


def sites_text(state, content, district=''):
    s = here(state, content)
    lines = ['THE FIFTY MARKETS (fee, hours, security)%s' % (' - you are at %d' % s['Number'] if s else '')]
    for one in sites(content):
        if district and district not in one['District'] and district not in one['Name'].lower() and district not in one['Where'].lower():
            continue
        tags = (' GREY' if one['Black'] else '') + (' BROKER' if one['Broker'] else '')
        lines.append('  %2d. %-34s %3d cr  %dh  sec %d%s' % (one['Number'], one['Name'], one['Fee'], one['Hours'], one['Security'], tags))
    lines.append('goods sites <district> narrows the list; goods best <good> says where it sells highest today.')
    return lines


def go(state, content, key):
    t = ensure(state)
    if t['Stop']:
        return stop_text(state, content)
    s = site(content, key)
    if s is None:
        return ['! no such market (goods sites lists them)']
    if int(state['Credits']) < s['Fee']:
        return ['! the connection fee is %d' % s['Fee']]
    journal.add_credits(state, -s['Fee'], 'trade', 'connection to ' + s['Name'])
    t['Site'] = s['Id']
    out = ['You route through the Lattice to %s. Fee %d.' % (s['Name'], s['Fee'])]
    from . import pulse
    for _ in range(s['Hours']):
        out += pulse.spend(state, content, 'tradego')      # an hour on the wire for each hop
    out += _arrive(state, content, s)
    return out + text(state, content)[1:]


def best(state, content, good_key):
    g = _good(content, good_key)
    if g is None:
        return ['! no such good']
    ranked = sorted(((price(state, content, s, g['Id']), s) for s in sites(content) if s['Black'] or not g.get('Illegal')), key=lambda x: -x[0])
    return ['Where %s sells highest today (what you are paid):' % g['Name'].lower()] + \
           ['  %d at %s (site %d)' % (sell_price(state, content, s, g), s['Name'], s['Number']) for p, s in ranked[:5]] + \
           ['and lowest (to buy):'] + ['  %d at %s (site %d)' % (p, s['Name'], s['Number']) for p, s in ranked[-3:]]


def _good(content, key):
    key = str(key or '').strip().lower()
    for g in goods(content).values():
        if key in (g['Id'], g['Name'].lower()) or (len(key) > 2 and g['Name'].lower().startswith(key)):
            return g
    return None


def buy(state, content, good_key, qty):
    t = ensure(state)
    if t['Stop']:
        return stop_text(state, content)
    s = here(state, content)
    if s is None:
        return ['! connect to a market first (goods go <number>)']
    g = _good(content, good_key)
    if g is None:
        return ['! no such good here']
    if g.get('Illegal') and not s['Black']:
        return ['! %s only trades on the grey boards' % g['Name'].lower()]
    each = price(state, content, s, g['Id'])
    if left(state, content, s, g['Id']) <= 0:
        return ['! ' + left_text(state, content, s, g['Id'], True)]
    room = (space(state, content) - used(state, content)) // int(g.get('Size', 1))
    qty = int(qty) if str(qty).isdigit() else min(room, int(state['Credits']) // max(1, each))
    qty = min(qty, room, int(state['Credits']) // max(1, each), left(state, content, s, g['Id']))
    if qty <= 0:
        return ['! no room or no money: %d space free, %d each' % (space(state, content) - used(state, content), each)]
    journal.add_credits(state, -each * qty, 'trade', 'bought %d %s' % (qty, g['Name'].lower()))
    _deal(state, s, g['Id'], qty)
    stack = t['Cargo'].setdefault(g['Id'], {'Qty': 0, 'Paid': 0})
    stack['Qty'] = int(stack['Qty']) + qty
    stack['Paid'] = int(stack['Paid']) + each * qty
    lines = ['Bought %d %s at %d. %d of %d space used.' % (qty, g['Name'].lower(), each, used(state, content), space(state, content)),
             '  ' + left_text(state, content, s, g['Id'], True)]
    if g.get('Illegal'):
        lines += _maybe_stop(state, content, s, g, qty, each)
    return lines


def sell(state, content, good_key, qty):
    t = ensure(state)
    if t['Stop']:
        return stop_text(state, content)
    s = here(state, content)
    if s is None:
        return ['! connect to a market first (goods go <number>)']
    g = _good(content, good_key)
    if g is None or g['Id'] not in t['Cargo']:
        return ['! you hold none of that']
    if g.get('Illegal') and not s['Black']:
        return ['! %s only trades on the grey boards' % g['Name'].lower()]
    have = int(t['Cargo'][g['Id']]['Qty'])
    if left(state, content, s, g['Id']) <= 0:
        return ['! ' + left_text(state, content, s, g['Id'], False)]
    qty = have if str(qty) in ('all', '') else min(have, int(qty) if str(qty).isdigit() else have)
    each = sell_price(state, content, s, g)
    sold, paid = _remove(t, g['Id'], min(qty, left(state, content, s, g['Id'])))
    _deal(state, s, g['Id'], sold)
    journal.add_credits(state, each * sold, 'trade', 'sold %d %s' % (sold, g['Name'].lower()))
    gain = each * sold - paid
    lines = ['Sold %d %s at %d: %d. %s %d on what you paid.' % (sold, g['Name'].lower(), each, each * sold, 'Up' if gain >= 0 else 'Down', abs(gain)),
             '  ' + left_text(state, content, s, g['Id'], False)]
    lines += _consequences(state, content, g, sold)
    if g.get('Illegal'):
        lines += _maybe_stop(state, content, s, g, sold, each, each * sold)
    return lines


def sell_price(state, content, the_site, g):
    """What the site pays you: its price, then your life path (contraband and your old trade's goods sell higher), less the tenth the
    market keeps (Gandor 2026-12-22)."""
    from . import perks
    bonus = perks.value(state, 'GoodsPct', g['Id'], content) + (perks.value(state, 'GreyPct', content=content) if g.get('Illegal') else 0)
    return max(1, perks.pct(price(state, content, the_site, g['Id']), bonus) * (100 - int(limits(content).get('Keeps', 10))) // 100)


def _consequences(state, content, g, qty):
    """Contraband moves heat, street rep and standing; relief moves humanity and the Commons (per 10 units, at least once)."""
    lines = []
    lots = max(1, int(qty) // 10)
    if g.get('Heat'):
        journal.add_heat(state, int(g['Heat']) * lots, 'trading ' + g['Name'].lower())
        lines.append('Heat +%d.' % (int(g['Heat']) * lots))
    if g.get('Street'):
        rep = state['Rep']
        rep['Street'] = int(rep.get('Street', 0)) + int(g['Street']) * lots
        rep['Notoriety'] = int(rep.get('Notoriety', 0)) + lots
        lines.append('Street rep +%d. Notoriety +%d.' % (int(g['Street']) * lots, lots))
    for faction, amount in (g.get('Standing') or {}).items():
        journal.add_standing(state, faction, int(amount) * lots, 'trading ' + g['Name'].lower())
    if g.get('Humanity'):
        journal.add_humanity(state, int(g['Humanity']) * lots, 'relief crates')
        lines.append('Humanity +%d.' % (int(g['Humanity']) * lots))
    return lines


# ---------------------------------------------------------------- side quests and encounters (owner 23:49)

def encounters(content):
    return [e for e in (rules(content).get('Encounters') or {}).get('List', [])]


def _fill(state, content, e, the_site):
    """The numbers in an encounter's line: the target site, quantity, days, reward, cost."""
    t = ensure(state)
    targets = [s for s in sites(content) if s['Id'] != the_site['Id']]
    target = targets[_hash(state, 'target', e['Id'], t['Seq']) % len(targets)]
    g = goods(content).get(e.get('Good', ''), {})
    best = max((price(state, content, s, g['Id']) for s in sites(content)), default=0) if g else 0
    return {'site': target['Name'], 'site_id': target['Id'], 'qty': int(e.get('Qty', 0)), 'days': int(e.get('Days', 0)), 'reward': int(e.get('Reward', 0)),
            'cost': int(e.get('Cost', 0)), 'good': g.get('Name', '').lower(), 'pct': int(e.get('Pct', 100)), 'best': best}


def _arrive(state, content, s):
    """Connecting to a site: couriers that were bound here deliver, overdue quests lapse, and someone may approach you."""
    t = ensure(state)
    lines = []
    keep = []
    for q in t['Quests']:
        if int(state['Day']) > int(q['Due']):
            lines.append('Too late for %s. %s has found someone else.' % (q['What'], q['Who']))
            continue
        if q['Kind'] == 'courier' and q['Site'] == s['Id']:
            lines += _reward(state, content, q, 'The package changes hands.')
            continue
        keep.append(q)
    t['Quests'] = keep
    t['Seq'] = int(t['Seq']) + 1
    chance = int((rules(content).get('Encounters') or {}).get('Chance', 22))
    if t['Offer'] is None and encounters(content) and _hash(state, 'meet', s['Id'], state['Day'], t['Seq']) % 100 < chance:
        e = encounters(content)[_hash(state, 'who', s['Id'], t['Seq']) % len(encounters(content))]
        if e['Kind'] == 'buyer' and e['Good'] not in t['Cargo']:
            return lines
        f = _fill(state, content, e, s)
        t['Offer'] = {'Id': e['Id'], 'Fill': f, 'Seq': t['Seq']}
        lines += offer_text(state, content)
    return lines


def offer_text(state, content):
    t = ensure(state)
    o = t['Offer']
    e = next(x for x in encounters(content) if x['Id'] == o['Id'])
    said = e['Line'] % o['Fill']
    yes = {'deliver': 'take the job', 'courier': 'take the package', 'tip': 'pay %d' % o['Fill']['cost'], 'scam': 'buy',
           'gift': 'open it', 'buyer': 'sell'}[e['Kind']]
    return ['%s approaches you.' % e['Who'][0].upper() + e['Who'][1:] if False else 'Someone approaches you: %s.' % e['Who'], '  "%s"' % said,
            '  goods yes (%s) or goods no.' % yes]


def respond(state, content, yes):
    t = ensure(state)
    o = t['Offer']
    if not o:
        return ['! nobody is waiting on an answer']
    t['Offer'] = None
    e = next(x for x in encounters(content) if x['Id'] == o['Id'])
    f = o['Fill']
    if not yes:
        return ['You shake your head. %s melts back into the net.' % e['Who'].split(',')[0]]
    kind = e['Kind']
    if kind in ('deliver', 'courier'):
        if kind == 'courier' and used(state, content) + 1 > space(state, content):
            return ['! no room for the package']
        q = {'Kind': kind, 'Who': e['Who'].split(',')[0], 'What': ('%d %s' % (f['qty'], f['good'])) if kind == 'deliver' else 'the package',
             'Good': e.get('Good', ''), 'Qty': f['qty'], 'Site': f['site_id'], 'SiteName': f['site'], 'Due': int(state['Day']) + f['days'],
             'Reward': f['reward'], 'Standing': e.get('Standing', {}), 'Humanity': int(e.get('Humanity', 0)), 'Street': int(e.get('Street', 0)), 'Risk': int(e.get('Risk', 0))}
        t['Quests'] = list(t['Quests']) + [q]
        lines = ['Deal. %s to %s by day %d. %d on delivery.' % (q['What'][0].upper() + q['What'][1:], f['site'], q['Due'], q['Reward'])]
        if kind == 'courier' and q['Risk'] and _hash(state, 'courier-stop', o['Seq']) % 100 < q['Risk']:
            here_ = here(state, content)
            t['Stop'] = {'Site': here_['Id'] if here_ else '', 'Good': 'chips', 'Qty': 1, 'Worth': q['Reward'] * 2, 'Security': here_['Security'] if here_ else 2,
                         'Seq': o['Seq'], 'Package': True}
            lines += ['A sniffer pings the package before you are off the board.'] + stop_text(state, content)
        return lines
    if kind == 'tip':
        if int(state['Credits']) < f['cost']:
            return ['! the tip is %d' % f['cost']]
        journal.add_credits(state, -f['cost'], 'trade', 'a market tip')
        nxt = event(state, content, int(state['Day']) - int(state['Day']) % 3 + 3)
        up = ', '.join('%s +%d%%' % (goods(content)[k]['Name'].lower(), v) for k, v in (nxt.get('Up') or {}).items())
        down = ', '.join('%s %d%%' % (goods(content)[k]['Name'].lower(), v) for k, v in (nxt.get('Down') or {}).items())
        return ['Ozzie leans in. "In a few days: %s"' % nxt['Text'], '  Up: %s. Down: %s.' % (up or 'nothing', down or 'nothing')]
    if kind == 'scam':
        from . import chrome
        rank = chrome.skill(state, content, e['Skill'])
        parts = [p for p in ((rank, 'Streetwise %d' % rank), (chrome.attr_mod(state, content, 'INTUITION'), 'Intuition')) if p[0]]
        roll = _hash(state, 'scam', o['Seq']) % 20 + 1
        lines = dice.check_lines('You size up the seller', roll, parts, 14, 'DC', 'SPOTTED', 'FOOLED')
        if dice.passed(roll, parts, 14):
            return lines + ['The lenses are printed plastic. You walk away with your money.']
        journal.add_credits(state, -min(int(state['Credits']), f['cost']), 'trade', 'a scam on the trade net')
        return lines + ['You pay %d for a box of printed plastic. Somebody is laughing.' % f['cost']]
    if kind == 'gift':
        return ['The file opens clean.'] + intel_from_job(state, content, {'Name': 'a drop', 'Faction': sites(content)[o['Seq'] % 50]['District']}, 1 + o['Seq'] % 3)
    if kind == 'buyer':
        g = goods(content)[e['Good']]
        stack = t['Cargo'].get(g['Id'])
        if not stack:
            return ['! you hold none']
        each = f['best'] * f['pct'] // 100
        qty, paid = _remove(t, g['Id'], int(stack['Qty']))
        journal.add_credits(state, each * qty, 'trade', 'sold %d %s to a buyer' % (qty, g['Name'].lower()))
        lines = ['Sold %d %s at %d: %d (%+d on what you paid).' % (qty, g['Name'].lower(), each, each * qty, each * qty - paid)]
        return lines + _consequences(state, content, g, qty)
    return []


def _reward(state, content, q, how):
    lines = ['%s %s pays %d.' % (how, q['Who'], q['Reward'])]
    journal.add_credits(state, q['Reward'], 'trade', 'side job: %s' % q['What'])
    for faction, amount in (q.get('Standing') or {}).items():
        journal.add_standing(state, faction, int(amount), 'side job: %s' % q['What'])
    if q.get('Humanity'):
        journal.add_humanity(state, int(q['Humanity']), 'side job: %s' % q['What'])
    if q.get('Street'):
        state['Rep']['Street'] = int(state['Rep'].get('Street', 0)) + int(q['Street'])
    lines += journal.add_xp(state, 20 + q['Reward'] // 20, 'side job: %s' % q['What'])
    return lines


def deliver(state, content):
    """goods deliver: hand over goods for a delivery quest bound to this site."""
    t = ensure(state)
    s = here(state, content)
    if s is None:
        return ['! connect to the site first']
    for q in t['Quests']:
        if q['Kind'] == 'deliver' and q['Site'] == s['Id']:
            have = int(t['Cargo'].get(q['Good'], {}).get('Qty', 0))
            if have < q['Qty']:
                return ['! %s wants %d; you hold %d' % (q['Who'], q['Qty'], have)]
            _remove(t, q['Good'], q['Qty'])
            t['Quests'] = [x for x in t['Quests'] if x is not q]
            return _reward(state, content, q, 'Delivered.')
    return ['! no delivery is due here']


def quests_text(state, content):
    t = ensure(state)
    if not t['Quests']:
        return ['No side jobs. Fixers find you on the trade net.']
    return ['SIDE JOBS'] + ['  %s for %s: to %s by day %d, pays %d' % (q['What'], q['Who'], q['SiteName'], q['Due'], q['Reward']) for q in t['Quests']]


# ---------------------------------------------------------------- interdiction

def _maybe_stop(state, content, s, g, qty, each, sold=0):
    t = ensure(state)
    r = rules(content).get('Interdiction', {})
    t['Seq'] = int(t['Seq']) + 1
    from . import perks
    # the sniffer's d20 (owner 00:22): d20 + half your heat + the site's security (+2 after a rival's tip-off) against your
    # cover, DC 18: +5 with a shielded hold, and your life path and standing move it (StopPct, a point per 3).
    parts = [(int(state['Heat']) // 2, 'your heat %d' % int(state['Heat'])), (int(s['Security']), 'security %d' % s['Security'])]
    if int(state.get('TipOffUntil', 0)) >= int(state['Day']):
        parts.append((2, 'a rival\'s tip-off'))
    from . import gear                                  # SH2-29, HotScan: +3 StopPct (a point) for each hot item, the bag hides one
    hot, hidden = gear.hot_count(state, content)
    if hot - hidden > 0:
        parts.append((hot - hidden, 'hot gear you carry (%d%s)' % (hot, ', %d in the Faraday bag' % min(hot, hidden) if hidden else '')))
    dc = 18 + (5 if 'shielded' in t['Upgrades'] else 0) - perks.value(state, 'StopPct', content=content) // 3
    roll = _hash(state, 'stop', state['Day'], t['Seq']) % 20 + 1
    shown = dice.check_lines('A Port Authority sniffer on %s' % s['Name'], roll, [p for p in parts if p[0]], dc, 'your cover DC', 'STOPPED', 'clear')
    if not dice.passed(roll, [p for p in parts if p[0]], dc):
        return shown
    card = next((it for it in gear.counting(state, content) + [gear.item(content, k) for k in gear.have(state)]
                 if it and any(r['Kind'] == 'H' and r['Key'] == 'StopPass' for r in gear.live_rows(content, it))), None)
    if card is not None and gear.count(state, card['Id']) > 0:     # SH2-30: the Blank ID card (con-08, the StopPass hook)
        gear.have(state)[card['Id']] = gear.count(state, card['Id']) - 1
        if gear.have(state)[card['Id']] <= 0:
            del gear.have(state)[card['Id']]
        return shown + ['The %s goes through the reader, and the reader likes it. The officer waves you on. (The card is spent.)' % card['Name']]
    worth = each * qty
    t['Stop'] = {'Site': s['Id'], 'Good': g['Id'], 'Qty': int(qty), 'Worth': int(worth), 'Security': s['Security'], 'Seq': t['Seq']}
    if sold:
        t['Stop']['Sold'] = int(sold)                     # stopped over a sale: the goods are gone, so the money is what they take (GEM-551)
    return shown + stop_text(state, content)


CREW_HELP = {'Gun': ('talk', 3, '%s stands behind you'), 'Mage': ('hack', 2, '%s clouds the sniffer'), 'Fixer': ('bribe', 3, '%s knows the price')}   # d20 modifiers


def crew_help(state, content):
    """{option: (bonus, why)} from the crew you have seated (owner 23:53: the team has real impacts): a Gun makes
    talking easier, a Mage hides you from the sniffer, a Fixer knows what a bribe should be."""
    roster = {m['Id']: m for m in (content.get('Crew') or {}).get('Members', [])}
    out = {}
    day = int(state['Day'])
    for member_id in (state.get('Crew') or {}).get('Seated', []):
        member = roster.get(member_id)
        life = (state['Crew'].get('Members') or {}).get(member_id, {})
        if not member or int(life.get('OutUntil', 0)) > day or member.get('Class') not in CREW_HELP:
            continue
        option, bonus, why = CREW_HELP[member['Class']]
        from . import crewlife
        bonus += crewlife.bonus(state, content, member_id, 'help')     # their skill and their gear (owner 00:02)
        if option not in out:
            out[option] = (bonus, why % member['Name'])
    return out


def stop_check(state, content, how):
    """The d20 way out of a stop (owner 00:22). Returns (parts, dc).
      bribe  d20 + 1 + Presence + a Fixer's help          vs DC 10 + 2 a point of security
      hack   d20 + Intrusion (modified) + Nerve + a Mage's help  vs DC 13 + security
      talk   d20 + Negotiation (modified) + Presence + a Gun's help  vs DC 14 + security"""
    from . import chrome
    stop = ensure(state)['Stop']
    sec = int(stop['Security'])
    if how == 'bribe':
        parts, dc = [(1, 'money talks'), (chrome.attr_mod(state, content, 'PRESENCE'), 'Presence')], 10 + 2 * sec
    elif how == 'hack':
        rank = chrome.skill(state, content, 'intrusion')
        parts, dc = [(rank, 'Intrusion %d' % rank), (chrome.attr_mod(state, content, 'NERVE'), 'Nerve')], 13 + sec
    else:
        rank = chrome.skill(state, content, 'negotiation')
        parts, dc = [(rank, 'Negotiation %d' % rank), (chrome.attr_mod(state, content, 'PRESENCE'), 'Presence')], 14 + sec
    helped = crew_help(state, content).get(how)
    if helped:
        parts.append(helped)
    return [p for p in parts if int(p[0])], dc


def stop_options(state, content):
    t = ensure(state)
    stop = t['Stop']
    r = rules(content).get('Interdiction', {})
    bribe_cost = max(50, int(stop['Worth']) * int(r['Bribe'].get('CostPct', 15)) // 100)
    fine = max(50, int(stop['Worth']) * int(r.get('Fine', 25)) // 100)
    out = {'dump': (100, 0), 'fine': (100, fine)}
    for how in ('bribe', 'hack', 'talk'):
        parts, dc = stop_check(state, content, how)
        out[how] = (dice.odds(parts, dc), bribe_cost if how == 'bribe' else 0)
    return out


def stop_text(state, content):
    t = ensure(state)
    stop = t['Stop']
    g = goods(content)[stop['Good']]
    o = stop_options(state, content)
    what = 'the package you are carrying' if stop.get('Package') else ('the sale of ' if stop.get('Sold') else 'your ') + '%d %s' % (stop['Qty'], g['Name'].lower())
    return ['STOPPED. A Port Authority sniffer has flagged %s (worth about %d). What do you do?' % (what, stop['Worth']),
            '  goods bribe   pay %d to look away (%d%% it takes it)%s' % (o['bribe'][1], o['bribe'][0], _crew_note(state, content, 'bribe')),
            '  goods hack    wipe the flag from the log, Intrusion (%d%%)%s' % (o['hack'][0], _crew_note(state, content, 'hack')),
            '  goods talk    talk your way out, Negotiation (%d%%)%s' % (o['talk'][0], _crew_note(state, content, 'talk')),
            '  goods dump    %s, keep your name' % ('hand back the %d' % int(stop['Sold']) if stop.get('Sold') else 'lose the cargo'),
            '  goods fine    pay the fine of %d and take the heat' % o['fine'][1]]


def _crew_note(state, content, option):
    helped = crew_help(state, content).get(option)
    return '  [%s: %+d]' % (helped[1], helped[0]) if helped else ''


def answer(state, content, how):
    t = ensure(state)
    stop = t['Stop']
    if not stop:
        return ['! nobody has stopped you']
    o = stop_options(state, content)
    how = how if how in o else ''
    if not how:
        return stop_text(state, content)
    g = goods(content)[stop['Good']]
    r = rules(content).get('Interdiction', {})
    chance, cost = o[how]
    lines = []
    if how == 'dump':
        t['Stop'] = None
        if stop.get('Package'):
            _drop_package(t)
            return ['You drop the package down a dead drop. The sniffer finds nothing. Whoever was waiting for it will not be pleased.']
        if stop.get('Sold'):
            return ['You call the sale off. %s Your name stays clean.' % _hand_back(state, stop, 'the sale is off')]
        held = int(t['Cargo'].get(g['Id'], {}).get('Qty', 0))
        if held:
            _remove(t, g['Id'], min(held, stop['Qty']))
        return ['You dump the %s down a dead drop. The sniffer finds nothing. Your name stays clean.' % g['Name'].lower()]
    if how == 'fine':
        from . import economy
        if stop.get('Package'):
            _drop_package(t)
        economy.charge(state, cost, 'fine', 'Port Authority fine')
        journal.add_heat(state, int(r.get('Heat', 3)), 'a contraband fine')
        t['Stop'] = None
        return ['You pay the fine, %d. Heat +%d. They keep your face on file.' % (cost, int(r.get('Heat', 3)))]
    if how == 'bribe':
        if int(state['Credits']) < cost:
            return ['! the bribe is %d and you have %d' % (cost, int(state['Credits']))]
        journal.add_credits(state, -cost, 'bribe', 'a Port Authority sniffer')
        lines.append('You slide %d across.' % cost)
    roll = _hash(state, 'answer', how, stop['Seq']) % 20 + 1
    who = {'bribe': 'The sniffer takes the money', 'hack': 'You wipe the flag (Intrusion)', 'talk': 'You talk (Negotiation)'}[how]
    skill = {'hack': r['Hack']['Skill'], 'talk': r['Talk']['Skill']}.get(how)
    parts, dc = stop_check(state, content, how)
    lines += dice.check_lines(who, roll, parts, dc, note=' (security %d)' % int(stop['Security']))
    t['Stop'] = None
    if dice.passed(roll, parts, dc):
        if skill:
            from . import world
            lines += world.use_skill(state, content, skill, 'beat an interdiction')
        return lines + ['Clear. The flag is gone and so are you.']
    if stop.get('Sold'):
        journal.add_heat(state, int(r.get('Heat', 3)) + 1, 'caught with contraband')
        return lines + ['It does not work. They seize the money from the sale and log your face. %s Heat +%d.' % (_hand_back(state, stop, 'seized: a contraband sale'), int(r.get('Heat', 3)) + 1)]
    if stop.get('Package'):
        _drop_package(t)
    else:
        held = int(t['Cargo'].get(g['Id'], {}).get('Qty', 0))
        if held:
            _remove(t, g['Id'], min(held, stop['Qty']))
    journal.add_heat(state, int(r.get('Heat', 3)) + 1, 'caught with contraband')
    return lines + ['It does not work. They seize %s and log your face. Heat +%d.' % ('the package' if stop.get('Package') else 'the ' + g['Name'].lower(), int(r.get('Heat', 3)) + 1)]


def _hand_back(state, stop, why):
    """The money of a stopped sale leaves your account; what is already spent goes on the debt. Returns the line."""
    from . import economy
    short = economy.charge(state, int(stop['Sold']), 'trade', why)
    return '%d goes back%s.' % (int(stop['Sold']), ', %d of it on your debt' % short if short > 0 else '')


def _drop_package(t):
    couriers = [q for q in t['Quests'] if q['Kind'] == 'courier']
    if couriers:
        t['Quests'] = [q for q in t['Quests'] if q is not couriers[-1]]


# ---------------------------------------------------------------- warehouses and upgrades

def rent(state, content, key):
    t = ensure(state)
    house = next((w for w in rules(content).get('Warehouses', []) if key and (w['Id'] == key or key in w['Name'].lower())), None)
    if house is None:
        return ['Storage you can rent:'] + ['  %-8s %-30s space %3d   rent %3d a week   deposit %4d   deals %4d' % (w['Id'], w['Name'], int(w['Space']), int(w.get('Rent', 0)), int(w.get('Deposit', 0)), int(w.get('Daily', 500)))
                                             for w in rules(content).get('Warehouses', [])] + ['deals: how many credits\' worth of one good a market does with you in a day. goods rent <id> moves your goods there.']
    room = int(house['Space']) * (3 if 'dock' in t['Upgrades'] else 2) // 2
    if used(state, content) > room:
        return ['! %s holds %d; you have %d in stock' % (house['Name'], room, used(state, content))]
    deposit = int(house.get('Deposit', 0))
    if int(state['Credits']) < deposit:
        return ['! the deposit is %d' % deposit]
    if deposit:
        journal.add_credits(state, -deposit, 'warehouse', 'deposit on ' + house['Name'])
    t['Warehouse'] = house['Id']
    return ['You rent %s: room for %d. Rent %d a week from billing day.%s' % (house['Name'], space(state, content), int(house.get('Rent', 0)),
                                                                             (' Deposit %d.' % deposit) if deposit else '')] + \
        ([rules(content)['Words']['warehouse'].format(n=int(house['Daily']))] if int(house.get('Daily', 500)) > 500 else [])


def upgrade(state, content, key):
    t = ensure(state)
    up = next((u for u in rules(content).get('Upgrades', []) if key and (u['Id'] == key or key in u['Name'].lower())), None)
    if up is None or t['Warehouse'] == 'none':
        return (['! rent a warehouse first (goods rent)'] if t['Warehouse'] == 'none' else []) + ['Upgrades:'] + \
               ['  %-9s %-18s %4d cr, +%d rent a week. %s%s' % (u['Id'], u['Name'], int(u['Price']), int(u['Rent']), u['What'], '  (have it)' if u['Id'] in t['Upgrades'] else '')
                for u in rules(content).get('Upgrades', [])]
    if up['Id'] in t['Upgrades']:
        return ['! you have it']
    if int(state['Credits']) < int(up['Price']):
        return ['! it costs %d' % int(up['Price'])]
    journal.add_credits(state, -int(up['Price']), 'warehouse', up['Name'])
    t['Upgrades'] = list(t['Upgrades']) + [up['Id']]
    return ['%s fitted. %s' % (up['Name'], up['What'])]


# ---------------------------------------------------------------- intel

def intel_from_job(state, content, job, tier):
    """A finished job leaves a file: its rarity by a hash, better odds on harder jobs."""
    t = ensure(state)
    r = rules(content).get('Intel', {})
    rarities = r.get('Rarities', [])
    if not rarities:
        return []
    t['Seq'] = int(t['Seq']) + 1
    roll = _hash(state, 'intel', state['Day'], t['Seq'], job.get('Name', '')) % 100
    roll = max(0, roll - 6 * (int(tier) - 1))          # harder jobs reach the rare files
    pick = rarities[0]
    edge = 100
    for rarity in rarities:                              # common 60, uncommon 25, rare 12, legendary 3, counted from the top
        edge -= int(rarity[1])
        if roll >= edge:
            pick = rarity
            break
    topic = r['Topics'][_hash(state, 'topic', t['Seq']) % len(r['Topics'])]
    value = int(pick[2]) * (100 + 25 * (int(tier) - 1)) // 100
    item = {'Id': 'intel-%d' % t['Seq'], 'Rarity': pick[0], 'Topic': topic, 'Faction': str(job.get('Faction', '') or 'commons'), 'Value': value, 'Day': int(state['Day'])}
    t['Intel'] = list(t['Intel']) + [item]
    return ['Intel: %s, %s (%s). The brokers and grey boards pay for this (goods intel).' % (topic, item['Faction'], pick[0].upper())]


def intel_price(state, content, the_site, item):
    swing = int(rules(content).get('Intel', {}).get('BrokerSwing', 40))
    mood = int(_hash(state, 'broker', the_site['Id'], item['Faction'], state['Day']) % (2 * swing + 1)) - swing
    rival_bonus = 25 if the_site['District'] != item['Faction'] else -30      # nobody pays a faction for its own secrets
    from . import perks
    return max(10, int(item['Value']) * (100 + mood + rival_bonus + perks.value(state, 'IntelPct', content=content)) // 100)


def intel(state, content, which=''):
    t = ensure(state)
    s = here(state, content)
    if not t['Intel']:
        return ['No intel to sell. Finished jobs leave files; the rarer ones come off harder jobs.']
    if s is None or not s['Broker']:
        return ['Intel sells to the data brokers and grey boards (goods sites lists them: BROKER).'] + \
               ['  %d. %s (%s, %s), worth about %d' % (i + 1, x['Topic'], x['Rarity'], x['Faction'], x['Value']) for i, x in enumerate(t['Intel'])]
    if not which:
        return ['%s offers:' % s['Name']] + ['  %d. %s (%s, %s): %d' % (i + 1, x['Topic'], x['Rarity'], x['Faction'], intel_price(state, content, s, x))
                                             for i, x in enumerate(t['Intel'])] + ['goods intel <number> sells one, goods intel all sells everything.']
    picked = range(len(t['Intel'])) if which == 'all' else [int(which) - 1] if which.isdigit() and 0 < int(which) <= len(t['Intel']) else []
    if not picked:
        return ['! no such file']
    total, lines = 0, []
    for i in picked:
        x = t['Intel'][i]
        p = intel_price(state, content, s, x)
        total += p
        lines.append('Sold %s (%s) for %d.' % (x['Topic'], x['Rarity'], p))
    journal.add_credits(state, total, 'intel', 'intel sold at ' + s['Name'])
    t['Intel'] = [x for i, x in enumerate(t['Intel']) if i not in picked]
    return lines


def command(state, content, words):
    """goods [sites|go|buy|sell|best|intel|rent|upgrade|bribe|hack|talk|dump|fine] ..."""
    if not words:
        return text(state, content)
    verb, rest = words[0], words[1:]
    if verb in ('bribe', 'hack', 'talk', 'dump', 'fine'):
        return answer(state, content, verb)
    if verb in ('yes', 'no'):
        return respond(state, content, verb == 'yes')
    if verb == 'deliver':
        return deliver(state, content)
    if verb in ('quests', 'jobs'):
        return quests_text(state, content)
    if ensure(state)['Stop'] and verb not in ('sites',):
        return stop_text(state, content)
    if verb == 'sites':
        return sites_text(state, content, ' '.join(rest).lower())
    if verb in ('go', 'connect'):
        return go(state, content, ' '.join(rest))
    if verb in ('buy', 'sell'):
        qty = rest[-1] if rest and (rest[-1].isdigit() or rest[-1] == 'all') else ''
        name = ' '.join(rest[:-1] if qty else rest)
        return (buy if verb == 'buy' else sell)(state, content, name, qty or ('all' if verb == 'sell' else ''))
    if verb == 'best':
        return best(state, content, ' '.join(rest))
    if verb == 'intel':
        return intel(state, content, rest[0] if rest else '')
    if verb == 'rent':
        return rent(state, content, ' '.join(rest).lower())
    if verb == 'upgrade':
        return upgrade(state, content, ' '.join(rest).lower())
    return ['! goods %s? (goods, goods sites, goods go, goods buy, goods sell, goods best, goods intel, goods rent, goods upgrade)' % verb]
