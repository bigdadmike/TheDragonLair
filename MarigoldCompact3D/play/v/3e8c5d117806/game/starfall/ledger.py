"""ledger.py - THE CAPTAIN'S LEDGER (Doc SF-31; owner 13:12 "look at Tradewars"). TradeWars players kept notebooks and
built tools to find their best trading pairs and to measure what a loop earns per turn. Starfall keeps that notebook
for you: every pair you have traded, marks per day on it, and the prices you saw at each port and when.
Our own design and words; no numbers of theirs. Nothing here changes a price or a rule."""
from . import core, sector, trade


def book(state):
    lg = state.setdefault('Ledger', {})
    lg.setdefault('Bought', {})
    lg.setdefault('Pairs', {})
    lg.setdefault('Ports', {})
    return lg


def on_buy(state, system, gid, n):
    """The lot remembers where and when it was bought (the latest buy wins if you mix)."""
    book(state)['Bought'][gid] = {'At': system['Id'], 'Day': state['Day']}


def on_sell(state, system, gid, n, gain):
    lg = book(state)
    b = lg['Bought'].get(gid)
    if not b or b['At'] == system['Id']:
        return
    key = '%s>%s:%s' % (b['At'], system['Id'], gid)
    p = lg['Pairs'].setdefault(key, {'Trips': 0, 'Lots': 0, 'Gain': 0, 'Days': 0, 'Last': 0})
    p['Trips'] += 1
    p['Lots'] += n
    p['Gain'] += int(gain)
    p['Days'] += max(1, state['Day'] - b['Day'])
    p['Last'] = state['Day']
    if not state['Ship']['Cargo'].get(gid):
        lg['Bought'].pop(gid, None)


def note_port(state, system):
    """What the exchange showed today: for each bulk good, (it sells at, it pays, lots on the dock)."""
    if not system.get('Pattern') or not system.get('Port'):
        return
    seen = {}
    for gid in trade.GOODS:
        s = trade.buy_price(state, system, gid) if trade.sells(system, gid) else None
        b = trade.sell_price(state, system, gid) if trade.buys(system, gid) else None
        if s is not None or b is not None:
            seen[gid] = [s, b, system['Port'][gid]['Stock']]
    book(state)['Ports'][system['Id']] = {'Day': state['Day'], 'Goods': seen}


def per_day(p):
    return p['Gain'] // max(1, p['Days'])


def best_seen(state, top=5):
    """From the prices you have seen: buy at X, sell at Y, the margin a lot. Old prices may have moved."""
    ports = book(state)['Ports']
    out = []
    for a, pa in ports.items():
        for b, pb in ports.items():
            if a == b:
                continue
            for gid, (sell_at, _, stock) in pa['Goods'].items():
                pays = (pb['Goods'].get(gid) or [None, None])[1]
                if sell_at and pays and pays > sell_at:
                    out.append((pays - sell_at, a, b, gid, min(pa['Day'], pb['Day'])))
    out.sort(reverse=True)
    return out[:top]


def lines(state):
    lg = book(state)
    name = lambda i: sector.get(state, i)['Name']
    out = ["THE CAPTAIN'S LEDGER. Day %d." % state['Day'], '', 'YOUR LOOPS (what each pair has earned you, best per day first):']
    pairs = sorted(lg['Pairs'].items(), key=lambda kv: -per_day(kv[1]))
    if not pairs:
        out.append('  None yet. Buy at one port and sell at another, and the pair is written here.')
    for key, p in pairs:
        route, gid = key.split(':')
        a, b = route.split('>')
        out.append('  %s to %s, %s: %d trip%s, %d lots, %s in all, %s a day%s.' % (
            name(a), name(b), trade.name(gid).lower(), p['Trips'], '' if p['Trips'] == 1 else 's', p['Lots'], core.mk(p['Gain']),
            core.mk(per_day(p)), '' if state['Day'] - p['Last'] < 28 else ' (not run for %d days)' % (state['Day'] - p['Last'])))
    out += ['', 'BEST PAIRS FROM PRICES YOU HAVE SEEN (a lot bought at the first, sold at the second):']
    best = best_seen(state)
    if not best:
        out.append('  Not enough yet. Every exchange you look at is noted here.')
    for margin, a, b, gid, day in best:
        out.append('  %s: buy at %s, sell at %s: %s a lot (prices from day %d%s).' % (
            trade.name(gid), name(a), name(b), core.mk(margin), day, '' if state['Day'] - day < 14 else '; they will have moved'))
    out += ['', 'PRICES YOU HAVE SEEN:']
    for i, p in sorted(lg['Ports'].items(), key=lambda kv: -kv[1]['Day']):
        bits = []
        for gid, (s, b, stock) in sorted(p['Goods'].items()):
            bits.append('%s %s' % (trade.name(gid).lower(), ', '.join(x for x in (('sells %s (%d on the dock)' % (core.mk(s), stock)) if s else '',
                                                                              ('pays %s' % core.mk(b)) if b else '') if x)))
        out.append('  %s, day %d: %s.' % (name(i), p['Day'], '; '.join(bits)))
    if not lg['Ports']:
        out.append('  None yet.')
    return out


def analyze(state, here, gid, buy_at=None, top=6):
    """SF-53 (owner 19:17, the market analyzer): the ports you have seen that pay for this good - what they paid, how many
    reaches away, how old the price is, and the margin a lot against buying here now. Only what you have seen; old prices move."""
    rows = []
    for sid, p in book(state)['Ports'].items():
        if sid == here['Id']:
            continue
        pays = (p['Goods'].get(gid) or [None, None])[1]
        if not pays:
            continue
        rows.append((pays - (buy_at or 0), sid, pays, p['Day'], p.get('Sheet')))
    rows.sort(reverse=True)
    out = []
    for margin, sid, pays, day, sheet in rows[:top]:
        s = sector.get(state, sid)
        age = state['Day'] - day
        out.append('  %-14s pays %8s  %d reach%s away  seen %s%s' % (
            s['Name'], core.mk(pays), sector.distance(state, here['Id'], sid), '' if sector.distance(state, here['Id'], sid) == 1 else 'es',
            'on the broker\'s sheets' if sheet else 'today' if age == 0 else '%d day%s ago' % (age, '' if age == 1 else 's'),
            ('   margin %s a lot' % core.mk(margin) if margin >= 0 else '   a LOSS of %s a lot' % core.mk(-margin)) if buy_at else ''))
    return out


def ticker(state):
    """SF-53 (owner 18:03/18:06, Gandor 18:15 option B): the best price you have seen for each good and the port that paid it."""
    best = {}
    for sid, p in book(state)['Ports'].items():
        for gid, (sell_at, pays, _) in p['Goods'].items():
            if pays and (gid not in best or pays > best[gid][0]):
                best[gid] = (pays, sid, p['Day'])
    out = []
    for gid in trade.GOODS:
        if gid in best:
            pays, sid, day = best[gid]
            out.append('%s %s at %s (seen, day %d)' % (trade.name(gid).upper(), core.mk(pays), sector.get(state, sid)['Name'], day))
    from . import news                            # NetRunner (owner 18:03/18:05, Gandor 18:15 3): the papers' items around these
    return news.ticker_items(state, out)
