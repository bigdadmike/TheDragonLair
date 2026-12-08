"""exchange.py - the Meridian 25 (owner 2026-11-25 14:52: a stock market like the old game Bulls and Bears: 25
companies with bios, an index, news events, buy and sell shares in text). Data: data/stocks.json.

The five faction tickers (AUR, BWA, HKF, CRV, TSL) keep their prices in state['Market'], where the world moves them;
the other twenty live here. Every day: a pull back toward the base, a wobble (a hash, never the random stream), and
the day's event if there is one. Sometimes the noodle stand hears tomorrow's news first: a tip by text, usually true.
"""
import json
import os
import zlib

from . import journal

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'stocks.json')


def rules(content):
    if 'Stocks' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['Stocks'] = json.load(handle)
        except (OSError, ValueError):
            content['Stocks'] = {}
    return content['Stocks']


def companies(content):
    return rules(content).get('Companies', [])


def company(content, ticker):
    return next((c for c in companies(content) if c['Ticker'] == str(ticker).upper()), None)


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def ensure(state, content):
    ex = state.setdefault('Exchange', {})
    ex.setdefault('Prices', {})
    ex.setdefault('Held', {})
    ex.setdefault('Cost', {})            # what you paid for what you hold, in all
    ex.setdefault('History', {})
    ex.setdefault('News', [])
    for c in companies(content):
        if not c.get('Faction'):
            ex['Prices'].setdefault(c['Ticker'], int(c['Base']))
        ex['Held'].setdefault(c['Ticker'], 0)
        ex['Cost'].setdefault(c['Ticker'], 0)
    return ex


def price(state, content, ticker):
    c = company(content, ticker)
    if c is None:
        return 0
    if c.get('Faction'):
        return int(state['Market'].get(c['Ticker'], c['Base']))
    return int(ensure(state, content)['Prices'].get(c['Ticker'], c['Base']))


def held(state, content, ticker):
    c = company(content, ticker)
    if c is None:
        return 0
    if c.get('Faction'):
        return int(state['Holdings'].get(c['Ticker'], 0))
    return int(ensure(state, content)['Held'].get(c['Ticker'], 0))


def _set(state, content, ticker, value):
    c = company(content, ticker)
    value = max(1, int(value))
    if c.get('Faction'):
        state['Market'][c['Ticker']] = value
    else:
        ensure(state, content)['Prices'][c['Ticker']] = value


def _hold(state, content, ticker, count):
    c = company(content, ticker)
    if c.get('Faction'):
        state['Holdings'][c['Ticker']] = int(state['Holdings'].get(c['Ticker'], 0)) + int(count)
    else:
        ex = ensure(state, content)
        ex['Held'][c['Ticker']] = int(ex['Held'][c['Ticker']]) + int(count)


def event_for(state, content, day):
    """The day's news, or None: a hash of seed and day (so tomorrow's is already decided, and can leak)."""
    r = rules(content)
    events = r.get('Events', [])
    if not events or _hash(state, 'exchange-event', day) % 100 >= int(r.get('EventChance', 40)):
        return None
    return events[_hash(state, 'exchange-which', day) % len(events)]


def _effect(content, event, c):
    pct = 0
    for key, value in event['Effects'].items():
        if key == c['Ticker'] or key == 'all' or key == 'sector:%s' % c['Sector']:
            pct += int(value)
    return pct


def index(state, content):
    """The Meridian 25: the average price against the base, x 1000."""
    cs = companies(content)
    if not cs:
        return 0
    return int(1000 * sum(price(state, content, c['Ticker']) / float(c['Base']) for c in cs) / len(cs))


def day(state, content):
    """A new day on the exchange. Returns lines (the headline if there is one), and maybe texts you a tip."""
    from . import phone
    if not companies(content):
        return []
    ex = ensure(state, content)
    today = int(state['Day'])
    event = event_for(state, content, today)
    for c in companies(content):
        now = price(state, content, c['Ticker'])
        pct = _effect(content, event, c) if event else 0
        if not c.get('Faction'):                     # the world already wobbled the faction tickers
            wobble = (_hash(state, 'wobble', today, c['Ticker']) % (2 * int(c['Vol']) + 1)) - int(c['Vol'])
            pull = (int(c['Base']) - now) * 100 // max(1, int(c['Base'])) // 10     # back toward the base, a tenth a day
            pct += wobble + pull
        if pct:
            _set(state, content, c['Ticker'], now + now * pct // 100 + (1 if pct > 0 and now * pct // 100 == 0 else 0))
        hist = ex['History'].setdefault(c['Ticker'], [])
        hist.append(price(state, content, c['Ticker']))
        del hist[:-int(rules(content).get('History', 30))]
    lines = []
    if event:
        ex['News'] = (ex['News'] + ['day %d: %s' % (today, event['Text'])])[-30:]
        from . import worldlog                            # on the feed, not the console: the news is the city's, not yours
        worldlog.add_feed(state, 'MARKETS: %s' % event['Text'])
    r = rules(content)
    nxt = event_for(state, content, today + 1)
    if _hash(state, 'tip', today) % 100 < int(r.get('TipChance', 30)):
        true = _hash(state, 'tip-true', today) % 100 < int(r.get('TipTrue', 75))
        if nxt and true:
            key, value = max(nxt['Effects'].items(), key=lambda kv: abs(kv[1]))
            what = key.replace('sector:', 'the ').replace('all', 'the whole market')
            phone.text(state, 'A voice at the noodle stand', 'Heard something. Tomorrow, %s goes %s. You did not hear it from me.' % (what, 'up' if value > 0 else 'down'))
        elif not nxt or not true:
            pick = companies(content)[_hash(state, 'tip-lie', today) % len(companies(content))]
            phone.text(state, 'A voice at the noodle stand', 'Heard something. Tomorrow, %s goes %s. You did not hear it from me.' % (pick['Ticker'], 'up' if _hash(state, 'tip-dir', today) % 2 else 'down'))
    return lines


def spark(values):
    marks = ' .:-=+*#'
    if not values:
        return ''
    low, high = min(values), max(values)
    return ''.join(marks[int((v - low) * (len(marks) - 1) / max(1, high - low))] for v in values[-20:])


def board_text(state, content):
    r = rules(content)
    lines = ['%s: %d   (1000 = every stock at its base)   %s' % (r.get('IndexName', 'Meridian 25'), index(state, content),
                                                               'broker: Osric, no fee' if 'osric-account' in state['Flags'] else 'broker: StreetTick, %d%% a trade' % int(r.get('FeePct', 3)))]
    hist = ensure(state, content)['History']
    for c in sorted(companies(content), key=lambda c: (c['Sector'], c['Ticker'])):
        values = hist.get(c['Ticker'], [])
        change = (values[-1] - values[-2]) if len(values) >= 2 else 0
        mine = held(state, content, c['Ticker'])
        lines.append('  %-4s %-26s %-13s %5d %+4d  %-20s%s' % (c['Ticker'], c['Name'], c['Sector'], price(state, content, c['Ticker']), change, spark(values),
                                                            '  you hold %d' % mine if mine else ''))
    news = ensure(state, content)['News'][-3:]
    if news:
        lines.append('Recent news: ' + ' | '.join(news))
    lines.append('stock <ticker> for the company; trade buy|sell <ticker> <shares>; portfolio for what you hold.')
    return lines


def info_text(state, content, ticker):
    c = company(content, ticker)
    if c is None:
        return ['? no ticker %s' % ticker]
    values = ensure(state, content)['History'].get(c['Ticker'], [])
    mine = held(state, content, c['Ticker'])
    lines = ['%s  %s  (%s)' % (c['Ticker'], c['Name'], c['Sector']), c['Bio'],
             'Price %d (base %d). Swings: %s. Last %d days: %s' % (price(state, content, c['Ticker']), int(c['Base']), ['calm', 'calm', 'calm', 'steady', 'lively', 'lively', 'wild', 'wild'][min(7, int(c['Vol']))], len(values[-20:]), spark(values))]
    if mine:
        cost = int(ensure(state, content)['Cost'].get(c['Ticker'], 0))
        value = mine * price(state, content, c['Ticker'])
        lines.append('You hold %d, worth %d; you paid %d (%+d).' % (mine, value, cost, value - cost))
    news = [n for n in ensure(state, content)['News'] if c['Name'].split()[0] in n or c['Ticker'] in n]
    if news:
        lines.append('In the news: ' + ' | '.join(news[-3:]))
    return lines


def portfolio(state, content):
    out, total, paid = [], 0, 0
    for c in companies(content):
        n = held(state, content, c['Ticker'])
        if n:
            value = n * price(state, content, c['Ticker'])
            cost = int(ensure(state, content)['Cost'].get(c['Ticker'], 0))
            total, paid = total + value, paid + cost
            out.append((c['Ticker'], c['Name'], n, price(state, content, c['Ticker']), value, cost))
    return out, total, paid


def portfolio_text(state, content):
    rows, total, paid = portfolio(state, content)
    if not rows:
        return ['PORTFOLIO: nothing held. market lists the Meridian 25.']
    return ['PORTFOLIO: worth %d, paid %d (%+d).' % (total, paid, total - paid)] + \
           ['  %-4s %-26s x%-4d at %5d = %6d   paid %6d  %+d' % (t, n, k, p, v, c, v - c) for t, n, k, p, v, c in rows]


def trade(state, content, side, ticker, count):
    c = company(content, ticker)
    if c is None:
        return ['No such ticker: %s' % ticker]
    if count <= 0:
        return ['trade buy|sell <ticker> <shares>']
    each = price(state, content, c['Ticker'])
    fee_pct = 0 if 'osric-account' in state['Flags'] else int(rules(content).get('FeePct', 3))
    ex = ensure(state, content)
    if side == 'buy':
        cost = each * count
        fee = cost * fee_pct // 100
        if cost + fee > int(state['Credits']):
            return ['! %d %s is %d%s; you have %d' % (count, c['Ticker'], cost, ' plus %d fee' % fee if fee else '', int(state['Credits']))]
        journal.add_credits(state, -(cost + fee), 'trade', 'bought %d %s at %d' % (count, c['Ticker'], each))
        _hold(state, content, c['Ticker'], count)
        ex['Cost'][c['Ticker']] = int(ex['Cost'].get(c['Ticker'], 0)) + cost + fee
        if cost > 2000:
            journal.add_heat(state, 1, 'a large trade was noticed')
        return ['Bought %d %s at %d%s. Credits %d.' % (count, c['Ticker'], each, ' (fee %d)' % fee if fee else '', int(state['Credits']))]
    have = held(state, content, c['Ticker'])
    if count > have:
        return ['! you hold %d %s' % (have, c['Ticker'])]
    value = each * count
    fee = value * fee_pct // 100
    basis = int(ex['Cost'].get(c['Ticker'], 0)) * count // max(1, have)
    _hold(state, content, c['Ticker'], -count)
    ex['Cost'][c['Ticker']] = int(ex['Cost'].get(c['Ticker'], 0)) - basis
    journal.add_credits(state, value - fee, 'trade', 'sold %d %s at %d' % (count, c['Ticker'], each))
    return ['Sold %d %s at %d%s: %+d on what you paid. Credits %d.' % (count, c['Ticker'], each, ' (fee %d)' % fee if fee else '', value - fee - basis, int(state['Credits']))]
