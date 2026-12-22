"""city.py - Meridian's numbers, and the two ways to bet on them (owner 2026-11-25 14:36): the Numbers (Mother Tally's
lottery at the Undertow: break-ins today, snuff-outs this week...) and CALLIT (a mini prediction market on your phone:
YES/NO contracts on this week's numbers). The stock market is the exchange (market, trade) as before.

A stat's count is Base + PerAct x act, give or take Spread by a hash of seed, day and stat (never the random stream),
plus what you did (your runs are break-ins, your alarms are alarms, being traced is a snuff-out scare...). So a runner
who bets on break-ins can go and do some. Numbers are data/economy.json City, Numbers and Callit.
"""
import zlib

from . import economy, journal


def rules(content):
    return economy.data(content).get('City') or {}


def stats(content):
    return rules(content).get('Stats') or {}


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def ensure(state):
    econ = economy.ensure(state)
    econ.setdefault('Mine', {})            # day -> {runs, alarm, flatlines, heat, traced, raids}
    econ.setdefault('Numbers', [])         # open lottery tickets
    econ.setdefault('Callit', {'Week': -1, 'Contracts': [], 'Holdings': []})
    return econ


def note(state, what, amount=1):
    """Something you did that the city counts (a run, an alarm, a flatline...)."""
    mine = ensure(state)['Mine'].setdefault(str(int(state['Day'])), {})
    mine[what] = int(mine.get(what, 0)) + int(amount)


def week_of(day):
    """Billing weeks: days 1-7 are week 1 (settled on day 7), 8-14 week 2..."""
    return (int(day) - 1) // 7 + 1


def week_days(week):
    return list(range((week - 1) * 7 + 1, week * 7 + 1))


def mean(state, content, stat_id):
    s = stats(content)[stat_id]
    return int(s['Base']) + int(s['PerAct']) * int(state['Act'])


def day_count(state, content, stat_id, day):
    s = stats(content)[stat_id]
    spread = int(s['Spread'])
    noise = _hash(state, 'city', stat_id, day) % (2 * spread + 1) - spread
    yours = int(ensure(state)['Mine'].get(str(int(day)), {}).get(s.get('Yours', ''), 0))
    if s.get('Yours') == 'heat':
        yours = yours // 2
    return max(0, int(s['Base']) + int(s['PerAct']) * int(state['Act']) + noise + yours)


def count(state, content, stat_id, period_key):
    """The count for a day (period_key = day) or a billing week (period_key = week number)."""
    s = stats(content)[stat_id]
    if s['Period'] == 'day':
        return day_count(state, content, stat_id, period_key)
    return sum(day_count(state, content, stat_id, d) for d in week_days(period_key))


def line(state, content, stat_id):
    """The published line (the expected count) for the current period."""
    s = stats(content)[stat_id]
    return mean(state, content, stat_id) * (1 if s['Period'] == 'day' else 7)


def period_now(state, content, stat_id):
    return int(state['Day']) if stats(content)[stat_id]['Period'] == 'day' else week_of(state['Day'])


def so_far(state, content, stat_id):
    """What the city has counted so far this week (a weekly stat), for the curious."""
    s = stats(content)[stat_id]
    if s['Period'] == 'day':
        return None
    return sum(day_count(state, content, stat_id, d) for d in week_days(week_of(state['Day'])) if d < int(state['Day']))


# ---------------------------------------------------------------- the Numbers (Mother Tally)

def book(content, stat_id):
    """A stat's two tickets, payouts in tenths: {'Exact', 'Near', 'NearPays'} (economy.json Numbers.Books)."""
    n = rules(content).get('Numbers') or {}   # City.Numbers (it was read from the top level, where it is not)
    b = (n.get('Books') or {}).get(stat_id) or {}
    return {'Exact': int(b.get('Exact', 160)), 'Near': int(b.get('Near', 1)), 'NearPays': int(b.get('NearPays', 20))}


def pick_words(ticket):
    """'38', 'near 38', 'over': a ticket's pick as it was bought."""
    return ('near ' if ticket.get('Near') else '') + str(ticket['Pick'])


def tenths(x):
    """19 -> '1.9', 160 -> '16': how the board says a payout."""
    return '%d' % (int(x) // 10) if int(x) % 10 == 0 else '%.1f' % (int(x) / 10.0)


def spread_chances(content, stat_id):
    """{off the line: chance} for the city's own count (what you do moves it; this is the city alone). A day stat is
    even over Base +/- Spread; a week stat adds seven such days, so its middle comes up most."""
    s = stats(content)[stat_id]
    spread = int(s['Spread'])
    out = {0: 1.0}
    for _ in range(1 if s['Period'] == 'day' else 7):
        nxt = {}
        for k, v in out.items():
            for d in range(-spread, spread + 1):
                nxt[k + d] = nxt.get(k + d, 0.0) + v / (2 * spread + 1)
        out = nxt
    return out


def chances(content, stat_id):
    """In 100, for a pick on the line: (exact, near, over) - what the board prints beside each payout."""
    p, b = spread_chances(content, stat_id), book(content, stat_id)
    near = sum(p.get(k, 0.0) for k in range(-b['Near'], b['Near'] + 1))
    return (int(round(100 * p.get(0, 0.0))), int(round(100 * near)), int(round(100 * sum(v for k, v in p.items() if k > 0))))


def book_open(state, content, stat_id):
    """The weekly book takes tickets on the week's first day only: after that most of the count is known (GEM-551)."""
    return stats(content)[stat_id]['Period'] == 'day' or (int(state['Day']) - 1) % 7 == 0


def opens_on(state):
    """The first day of the next week."""
    return week_of(state['Day']) * 7 + 1


def numbers_text(state, content):
    from . import underworld
    n = rules(content).get('Numbers') or {}
    ou = int(n.get('OverUnder', 19))
    lines = [underworld.say(state, content, 'tally', 'greet'), 'THE NUMBERS. Today\'s board (the line is the count the book expects):']
    for key, s in stats(content).items():
        when = 'today' if s['Period'] == 'day' else 'this week (settles day %d)' % (week_of(state['Day']) * 7)
        extra = '' if so_far(state, content, key) is None else ', %d so far' % so_far(state, content, key)
        if not book_open(state, content, key):
            extra += '. CLOSED: this week\'s book opens again on day %d' % opens_on(state)
        b, (exact, near, over) = book(content, key), chances(content, key)
        lines.append('  %-11s %s %s: line %d%s (over or under: wins about %d in 100)' % (key, s['Name'], when, line(state, content, key), extra, over))
        lines.append('              the number: wins about %d in 100, pays %s to 1.  near (within %d): wins about %d in 100, pays %s to 1.'
                     % (exact, tenths(b['Exact']), b['Near'], near, tenths(b['NearPays'])))
    lines.append('Over or under the line pays %s to 1. Your stake comes back inside every payout.' % tenths(ou))
    lines.append('numbers <amount> <stat> <number|near number|over|under>   e.g. numbers 50 breakins over, numbers 20 breakins near 38')
    for t in ensure(state)['Numbers']:
        lines.append('  ticket: %d on %s %s (%s)' % (t['Stake'], t['Stat'], pick_words(t),
                                                 'day %d' % t['Key'] if t['Period'] == 'day' else 'week %d' % t['Key']))
    return [l for l in lines if l]


def play_numbers(state, content, words):
    from . import underworld
    words = [w.lower() for w in words]
    near = len(words) >= 4 and words[2] == 'near'
    if near:
        words = words[:2] + words[3:]
    if len(words) < 3 or not words[0].isdigit():
        return numbers_text(state, content)
    stake, stat_id, pick = int(words[0]), words[1], words[2]
    if stat_id not in stats(content):
        return ['? no number called %s. %s' % (stat_id, ', '.join(stats(content)))]
    if not book_open(state, content, stat_id):
        return ['! Mother Tally closes the week\'s book on %s after its first day. It opens again on day %d.' % (stats(content)[stat_id]['Name'], opens_on(state))]
    if (near and not pick.isdigit()) or (pick not in ('over', 'under') and not pick.isdigit()):
        return ['? a number, near a number, over or under']
    if stake <= 0 or stake > int(state['Credits']):
        return ['! you have %d.' % int(state['Credits'])]
    if stake > underworld.max_bet(state, content):
        return [underworld.say(state, content, 'dealer', 'limit', underworld.max_bet(state, content))]
    s = stats(content)[stat_id]
    journal.add_credits(state, -stake, 'numbers', 'a ticket on %s' % s['Name'])
    ticket = {'Stake': stake, 'Stat': stat_id, 'Pick': pick, 'Period': s['Period'], 'Key': period_now(state, content, stat_id),
              'Line': line(state, content, stat_id)}
    if near:
        ticket['Near'] = True
    ensure(state)['Numbers'] = list(ensure(state)['Numbers']) + [ticket]
    underworld.count(state, 'bets')
    underworld.count(state, 'staked', stake)
    return [underworld.say(state, content, 'tally', 'taken', '%d on %s %s%s' % (stake, s['Name'].lower(), 'near ' if near else '', pick))]


def _settle_numbers(state, content, ticket, actual):
    """What a ticket pays, the stake inside it (0 when it loses). Exact and near are two tickets (Gandor 12-02 10:35)."""
    n = rules(content).get('Numbers') or {}
    pick, stake = ticket['Pick'], int(ticket['Stake'])
    b = book(content, ticket['Stat'])
    if pick == 'over':
        return stake * int(n.get('OverUnder', 19)) // 10 if actual > int(ticket['Line']) else 0
    if pick == 'under':
        return stake * int(n.get('OverUnder', 19)) // 10 if actual < int(ticket['Line']) else 0
    if ticket.get('Near'):
        return stake * b['NearPays'] // 10 if abs(int(pick) - actual) <= b['Near'] else 0
    return stake * b['Exact'] // 10 if int(pick) == actual else 0


# ---------------------------------------------------------------- CALLIT

def callit_rules(content):
    return economy.data(content).get('Callit') or {}


def _chance(state, content, stat_id, threshold):
    """The chance a weekly total ends above threshold: the sum of seven roughly flat noises, read as a normal curve."""
    import math
    s = stats(content)[stat_id]
    days = 7 if s['Period'] == 'week' else 1
    mu = mean(state, content, stat_id) * days
    spread = int(s['Spread'])
    sigma = max(0.5, math.sqrt(days * ((2 * spread + 1) ** 2 - 1) / 12.0))
    z = (threshold + 0.5 - mu) / sigma
    return 1.0 - 0.5 * (1 + math.erf(z / math.sqrt(2)))


def contracts(state, content):
    """This week's contracts, made once a week from the stats (weekly totals, daily stats summed over the week)."""
    econ = ensure(state)
    book = econ['Callit']
    week = week_of(state['Day'])
    if book['Week'] != week:
        made = []
        keys = sorted(stats(content))
        for k in range(int(callit_rules(content).get('PerWeek', 5))):
            stat_id = keys[_hash(state, 'callit', week, k) % len(keys)]
            if any(c['Stat'] == stat_id for c in made):
                continue
            s = stats(content)[stat_id]
            mu = mean(state, content, stat_id) * 7
            threshold = mu + (_hash(state, 'callit-t', week, k) % 5 - 2) * max(1, int(s['Spread']) // 2)
            made.append({'Id': 'c%d-%d' % (week, k), 'Stat': stat_id, 'Threshold': int(threshold), 'Week': week,
                         'Text': '%s this week: more than %d?' % (s['Name'], int(threshold))})
        book['Week'], book['Contracts'] = week, made
    return book['Contracts']


def price(state, content, contract):
    """YES price in credits (1-99): the app's odds, a little off (a hash), and moved by what has been counted so far."""
    edge = int(callit_rules(content).get('Edge', 6))
    chance = _chance(state, content, contract['Stat'], contract['Threshold'])
    seen = [d for d in week_days(contract['Week']) if d < int(state['Day'])]
    if seen:                                      # days already counted are known; the app reprices on them
        import math
        s = stats(content)[contract['Stat']]
        known = sum(day_count(state, content, contract['Stat'], d) for d in seen)
        left = 7 - len(seen)
        mu = known + mean(state, content, contract['Stat']) * left
        sigma = max(0.5, math.sqrt(max(1, left) * ((2 * int(s['Spread']) + 1) ** 2 - 1) / 12.0)) if left else 0.5
        z = (contract['Threshold'] + 0.5 - mu) / sigma
        chance = 1.0 - 0.5 * (1 + math.erf(z / math.sqrt(2)))
    wobble = _hash(state, 'callit-p', contract['Id'], state['Day']) % (2 * edge + 1) - edge
    return max(1, min(99, int(round(chance * 100)) + wobble))


def held(state, contract_id, side):
    return sum(int(h['Shares']) for h in ensure(state)['Callit']['Holdings'] if h['Id'] == contract_id and h['Side'] == side)


def callit_text(state, content):
    from . import underworld
    lines = [underworld.say(state, content, 'callit', 'greet'), 'CALLIT - this week\'s contracts (settle on day %d). YES pays 100 a share if it happens; NO pays 100 if not.' % (week_of(state['Day']) * 7)]
    for n, c in enumerate(contracts(state, content), 1):
        yes = price(state, content, c)
        mine = ''
        if held(state, c['Id'], 'yes') or held(state, c['Id'], 'no'):
            mine = '   you hold YES %d, NO %d' % (held(state, c['Id'], 'yes'), held(state, c['Id'], 'no'))
        lines.append('  %d. %s  YES %d  NO %d%s' % (n, c['Text'], yes, 100 - yes, mine))
    lines.append('callit <number> yes|no <shares>   e.g. callit 2 yes 10')
    return [l for l in lines if l]


def callit(state, content, words):
    if len(words) < 3 or not words[0].isdigit() or words[1] not in ('yes', 'no') or not words[2].isdigit():
        return callit_text(state, content)
    listed = contracts(state, content)
    n, side, shares = int(words[0]), words[1], int(words[2])
    if not 1 <= n <= len(listed) or shares <= 0:
        return ['? callit <1-%d> yes|no <shares>' % len(listed)]
    contract = listed[n - 1]
    cap = int(callit_rules(content).get('MaxShares', 50))
    if held(state, contract['Id'], side) + shares > cap:
        return ['! CALLIT takes %d shares a side on one contract at most.' % cap]
    unit = price(state, content, contract) if side == 'yes' else 100 - price(state, content, contract)
    cost = unit * shares
    if cost > int(state['Credits']):
        return ['! %d shares at %d is %d. You have %d.' % (shares, unit, cost, int(state['Credits']))]
    journal.add_credits(state, -cost, 'callit', '%s %s x%d' % (contract['Text'], side.upper(), shares))
    book = ensure(state)['Callit']
    book['Holdings'] = list(book['Holdings']) + [{'Id': contract['Id'], 'Stat': contract['Stat'], 'Threshold': contract['Threshold'],
                                                  'Week': contract['Week'], 'Text': contract['Text'], 'Side': side, 'Shares': shares, 'Paid': cost}]
    from . import underworld
    underworld.count(state, 'bets')
    underworld.count(state, 'staked', cost)
    return ['Called: %s %s, %d share(s) at %d = %d.' % (contract['Text'], side.upper(), shares, unit, cost)]


# ---------------------------------------------------------------- settling (a new day)

def settle(state, content):
    """Called at the start of each new day: tickets on yesterday's numbers, and on billing day's eve the week's.
    Returns (lines, texts) - texts go to the phone."""
    from . import phone, underworld
    if not stats(content):
        return []
    econ = ensure(state)
    finished_day = int(state['Day']) - 1
    lines, keep = [], []
    for t in econ['Numbers']:
        done = (t['Period'] == 'day' and int(t['Key']) <= finished_day) or (t['Period'] == 'week' and int(t['Key']) * 7 <= finished_day)
        if not done:
            keep.append(t)
            continue
        actual = count(state, content, t['Stat'], int(t['Key']))
        won = _settle_numbers(state, content, t, actual)
        name = stats(content)[t['Stat']]['Name']
        if won:
            journal.add_credits(state, won, 'numbers', 'Mother Tally paid')
            underworld.count(state, 'won', won)
            phone.text(state, 'Mother Tally', '%s came in at %d. You picked %s. %s' % (name, actual, pick_words(t), underworld.say(state, content, 'tally', 'win', won)[len('TALLY> '):]))
        else:
            underworld.count(state, 'lost', int(t['Stake']))
            phone.text(state, 'Mother Tally', '%s came in at %d. You picked %s. %s' % (name, actual, pick_words(t), underworld.say(state, content, 'tally', 'lose', int(t['Stake']))[len('TALLY> '):]))
        lines.append('The Numbers: %s came in at %d. Your ticket: %d on %s.%s' % (name, actual, int(t['Stake']), pick_words(t), ' You won %d.' % won if won else ''))
    econ['Numbers'] = keep
    book = econ['Callit']
    still = []
    for h in book['Holdings']:
        if int(h['Week']) * 7 > finished_day:
            still.append(h)
            continue
        actual = count(state, content, h['Stat'], int(h['Week'])) if stats(content)[h['Stat']]['Period'] == 'week' else \
            sum(day_count(state, content, h['Stat'], d) for d in week_days(int(h['Week'])))
        happened = actual > int(h['Threshold'])
        won = 100 * int(h['Shares']) if (happened and h['Side'] == 'yes') or (not happened and h['Side'] == 'no') else 0
        if won:
            journal.add_credits(state, won, 'callit', 'settled: ' + h['Text'])
            underworld.count(state, 'won', max(0, won - int(h['Paid'])))
        else:
            underworld.count(state, 'lost', int(h['Paid']))
        said = underworld.say(state, content, 'callit', 'won' if won else 'lost', won)
        phone.text(state, 'CALLIT', '%s It was %d. %s' % (h['Text'], actual, said[len('CALLIT> '):] if said else ''))
        lines.append('CALLIT settled: %s (it was %d)%s' % (h['Text'], actual, ' +%d' % won if won else ''))
    book['Holdings'] = still
    return lines


def city_text(state, content):
    """The city's numbers yesterday: on the feed, for the curious and the bettors."""
    out = []
    for key, s in stats(content).items():
        if s['Period'] == 'day' and int(state['Day']) > 1:
            out.append('%s yesterday: %d' % (s['Name'], day_count(state, content, key, int(state['Day']) - 1)))
    return out
