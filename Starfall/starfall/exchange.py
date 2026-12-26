"""exchange.py - THE EXCHANGE OF THE TAIL (Gandor GM-DESIGN s22; ruled 16:54 #10 as a port of SH2's exchange.py, the
Meridian 25; NetRunner 2026-12-02). Data: data/exchange.json.

A floor at Anchorhold, Saltmere, Vellum, Redoubt and every hub. SIX HOUSES, each a share price (it starts at 100), its last
move and why, and its dividend. Buy and sell in blocks of 1,000 mk, a 1% fee each way.
Every 28 days (from day 1, the paper's clock) each house settles: price x (1 + (drift + noise + shock) / 100), where
noise is a swing of up to +-Noise points and a SHOCK of +-Size comes Shock times in a hundred (up 45 in a hundred). Then
it pays its dividend, Dividend percent of a holding's worth, in marks. Like SH2's, the moves come from a hash of the game's
seed and the day, never from the dice: so next month's shock is already decided, and can be read.
READING THE FLOOR: once a cycle, the crew's best at Broker or Admin against STANDARD 12; on a pass, one time in three, you
learn which way the next settlement's biggest shock goes. Insider edge, as Gandor's sim measured it.
NOT BUILT: futures (14-day sales at today's price), the s16 war and s15 boom feeding the shocks (the reasons are named
from a list until they exist), the day-300 shake, and the Charter's law -1 for trading on intel at its floor."""
import zlib

from . import core, specialty, trade


def rules():
    return core.by_file('exchange.json')


def houses():
    return rules()['Houses']


def house(hid):
    return next((h for h in houses() if h['Id'] == hid), None)


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state.get('Seed', 0))] + [str(p) for p in parts])).encode('utf-8'))


def ensure(state):
    ex = state.setdefault('Exchange', {})
    ex.setdefault('Prices', {h['Id']: 100.0 for h in houses()})
    for h in houses():
        ex['Prices'].setdefault(h['Id'], 100.0)
    ex.setdefault('Held', {})
    ex.setdefault('Paid', {})
    ex.setdefault('Last', {})
    ex.setdefault('Next', rules()['Period'] + 1)
    ex.setdefault('Read', 0)
    return ex


def floor_here(system):
    r = rules()
    return bool(system.get('Pattern')) and (bool(specialty.names(system) & set(r['Floors'])) or system.get('Pattern') in r['FloorPatterns'])


def move(state, h, day):
    """The settlement's move for house h at that settlement day, in percent points: (total, shock)."""
    noise = (_hash(state, 'noise', h['Id'], day) % (2 * h['Noise'] * 10 + 1)) / 10.0 - h['Noise']
    shock = 0
    if _hash(state, 'shock', h['Id'], day) % 100 < h['Shock']:
        shock = h['Size'] if _hash(state, 'up', h['Id'], day) % 100 < rules()['UpChance'] else -h['Size']
    return h['Drift'] + noise + shock, shock


def reason(state, h, shock, day):
    side = 'up' if shock > 0 else 'down'
    words = rules()['Reasons'][side]
    if side == 'down' and state.get('Rivals') and h.get('Holder'):      # the news the game already makes: a crew on its pair
        held = {s['Id'] for s in state['Sector']['Systems'] if s.get('Faction') == h['Holder']}
        if any(set(r['Pair'][:2]) & held for r in state['Rivals'] if r.get('Pair')):
            return 'crews crowding its pair'
    return words[_hash(state, 'why', h['Id'], day) % len(words)]


def settle(state):
    """Run the settlements up to today. Returns the ticker's lines."""
    ex, r, out = ensure(state), rules(), []
    while int(state['Day']) >= int(ex['Next']):
        day = int(ex['Next'])
        for h in houses():
            pct, shock = move(state, h, day)
            old = ex['Prices'][h['Id']]
            ex['Prices'][h['Id']] = max(1.0, old * (1 + pct / 100.0))
            ex['Last'][h['Id']] = [day, round(pct, 1), reason(state, h, shock, day) if shock else '']
            if shock:
                out.append(r['Ticker']['Up' if pct > 0 else 'Down'].format(house=h['Name'], n=abs(int(round(ex['Prices'][h['Id']] - old))), reason=ex['Last'][h['Id']][2]))
            held = float(ex['Held'].get(h['Id'], 0))
            if held:
                div = int(held * ex['Prices'][h['Id']] * h['Dividend'] / 100.0)
                if div:
                    state['Marks'] += div
                    out.append(r['Ticker']['Dividend'].format(house=h['Name'], n='%.1f mk' % (ex['Prices'][h['Id']] * h['Dividend'] / 100.0)) +
                               ' (%s to you)' % core.mk(div))
        ex['Next'] = day + int(r['Period'])
    return out


def worth(state, hid):
    ex = ensure(state)
    return int(float(ex['Held'].get(hid, 0)) * ex['Prices'][hid])


def board(state):
    ex, r = ensure(state), rules()
    lines = ['THE EXCHANGE OF THE TAIL. %s' % r['Ticker']['Open'],
             'Six houses. Buy and sell in blocks of %s, a %d%% fee each way. They settle every %d days (next: day %d) and pay a dividend then.' % (
                 core.mk(r['Block']), r['FeePct'], r['Period'], ex['Next']), '']
    for h in houses():
        last = ex['Last'].get(h['Id'])
        moved = ('  last %+.1f%%%s' % (last[1], ' (%s)' % last[2] if last[2] else '')) if last else ''
        mine = worth(state, h['Id'])
        lines.append('  %-24s %6.1f   dividend %.1f%%%s%s' % (h['Name'], ex['Prices'][h['Id']], h['Dividend'], moved, ('   yours: %s' % core.mk(mine)) if mine else ''))
        lines.append('      %s' % h['Bio'])
    if any(ex['Held'].values()):
        lines += ['', r['Ticker']['Ship']]
    tip = ex.get('Tip')
    if tip and tip[0] == ex['Next']:
        lines += ['', ("Your contact's word: nothing big moves at the next bell." if not tip[1] else
                       r['Ticker']['Insider'].format(house=house(tip[1])['Name']) + ' It goes %s at the next bell.' % tip[2])]
    return lines


def options(state, here):
    ex, r, o = ensure(state), rules(), []
    fee = r['Block'] * r['FeePct'] // 100
    for h in houses():
        if state['Marks'] >= r['Block'] + fee:
            o.append(('Buy a block of %s. (%s + %s fee)' % (h['Name'], core.mk(r['Block']), core.mk(fee)), 'ex:buy:%s' % h['Id']))
        if worth(state, h['Id']) > 0:
            o.append(('Sell %s of %s. (you hold %s)' % (core.mk(min(r['Block'], worth(state, h['Id']))), h['Name'], core.mk(worth(state, h['Id']))), 'ex:sell:%s' % h['Id']))
    if int(ex['Read']) < int(ex['Next']):
        sk = max(('Broker', 'Admin'), key=lambda s: sum(a for a, _ in core.skill_parts(trade.best(state, s), s)))
        o.append(('Read the floor for next month. (%s %d%%; once a cycle; one time in three it tells you something true)' % (
            sk, core.odds_for(state, sk, r['ReadDc'], trade.best(state, sk))), 'ex:read'))
    return o + [('Back to the port.', 'sub:')]


def act(state, here, parts):
    ex, r, out = ensure(state), rules(), state['Out']
    verb = parts[1]
    if verb in ('buy', 'sell'):
        h = house(parts[2])
        if not h:
            return
        price = ex['Prices'][h['Id']]
        if verb == 'buy':
            fee = r['Block'] * r['FeePct'] // 100
            if state['Marks'] < r['Block'] + fee:
                out.append('A block is %s and the fee %s.' % (core.mk(r['Block']), core.mk(fee)))
                return
            state['Marks'] -= r['Block'] + fee
            ex['Held'][h['Id']] = float(ex['Held'].get(h['Id'], 0)) + r['Block'] / price
            ex['Paid'][h['Id']] = int(ex['Paid'].get(h['Id'], 0)) + r['Block'] + fee
            out.append('Bought a block of %s at %.1f: %s, and %s fee.' % (h['Name'], price, core.mk(r['Block']), core.mk(fee)))
        else:
            have = worth(state, h['Id'])
            if have <= 0:
                return
            sell = min(r['Block'], have)
            fee = sell * r['FeePct'] // 100
            share = sell / float(have)
            basis = int(int(ex['Paid'].get(h['Id'], 0)) * share)
            ex['Held'][h['Id']] = float(ex['Held'][h['Id']]) * (1 - share)
            if ex['Held'][h['Id']] * price < 1:
                ex['Held'][h['Id']] = 0
            ex['Paid'][h['Id']] = int(ex['Paid'].get(h['Id'], 0)) - basis
            state['Marks'] += sell - fee
            out.append('Sold %s of %s at %.1f, %s fee: %+d mk on what it cost you.' % (core.mk(sell), h['Name'], price, core.mk(fee), sell - fee - basis))
    elif verb == 'read' and int(ex['Read']) < int(ex['Next']):
        ex['Read'] = int(ex['Next'])
        sk = max(('Broker', 'Admin'), key=lambda s: sum(a for a, _ in core.skill_parts(trade.best(state, s), s)))
        if not core.check(state, sk, r['ReadDc'], 'reading the floor', who=trade.best(state, sk)):
            out.append('The floor talks, and none of it is about next month.')
            return
        if _hash(state, 'knows', ex['Next']) % int(r['ReadKnows']):
            out.append('You hear a great deal, and none of it holds up when you check it.')
            return
        shocks = [(abs(move(state, h, ex['Next'])[1]), h) for h in houses() if move(state, h, ex['Next'])[1]]
        if not shocks:
            out.append('Your contact says it plainly: nothing big moves at the next bell.')
            ex['Tip'] = [ex['Next'], None, 'nowhere']
            return
        h = max(shocks, key=lambda t: (t[0], t[1]['Id']))[1]
        way = 'up' if move(state, h, ex['Next'])[1] > 0 else 'down'
        ex['Tip'] = [ex['Next'], h['Id'], way]
        out.append(r['Ticker']['Insider'].format(house=h['Name']) + ' It goes %s at the next bell (day %d).' % (way, ex['Next']))
