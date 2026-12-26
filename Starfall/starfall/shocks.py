"""shocks.py - WHAT NEWS MOVES A PRICE (owner 12-02 18:03 "a galactic new channel"; Gandor RULINGS 18:15 item 2: "The
paper does not move prices; the EVENT does, and the paper reports it"; Doc WORK PATHS 12-07, Block 2 "news and events on
the ticker"; NetRunner 2026-12-07). v1.

THE EVENTS, as ruled (one at a port at a time):
  SHORTAGE: that good +40% at that port, 28 days. (A good the port buys: it pays more for it.)
  GLUT: that good -30% at that port, and the port will not buy it, 14 days. (A good the port sells: cheap to load.)
  BOOM: everything +20% at that port, 28 days.
  STRIKE: the port's exchange is shut, 7 days. (She can land, refuel and repair; nothing is bought or sold.)
  PLAGUE: medicine pays double at that port, 21 days.
  RAID on a port: its stock -25% and its prices +10%, 7 days. Pirates she fights at a port's arrival start one too.
HOW OFTEN (RULED, G13 1): from day FROM_DAY, each day that passes there is a 1 in START_IN chance that
  one event starts somewhere in the Tail, and never more than MAX_RUNNING at once. Which, where and what good are picked
  by a hash of the seed and the day, so the dice stream is untouched (a game plays the same rolls with or without this).
THE PAPERS report it the day it starts: the Bell in plain words, and the port's own flag's paper and the Gazette each in its
  own voice (Shakespeare's papers-price-events.md). The ticker carries every event still running.
G13 (Gandor 12-07 16:31): HOW OFTEN, THE MIX and the rest are RULED as built. Two additions: (5) none starts at the port
  she stands in on the day she lands (it may the next day); (6) the plain line says how much: "SHORTAGE textiles at
  Hollowell, +40 %, wants about 30 lots, to day 47" (the port's own want figure, as it stands).
NOT BUILT: WAR (s16 is not in the game); the Exchange's house moves from these events (s22.2: it has its own shocks).
State: system['Shock'] = {'Kind', 'Good', 'From', 'Until'} on the port itself; gone when it ends."""
import zlib

from . import core, sector

FROM_DAY, START_IN, MAX_RUNNING = 14, 10, 3
KINDS = (('shortage', 3), ('glut', 3), ('boom', 2), ('raid', 2), ('strike', 1), ('plague', 1))
DAYS = {'shortage': 28, 'glut': 14, 'boom': 28, 'strike': 7, 'plague': 21, 'raid': 7}
PCT = {'shortage': 40, 'glut': -30, 'boom': 20, 'raid': 10}
PLAGUE_GOOD, PLAGUE_TIMES = 'medicine', 2
RAID_STOCK_PCT = 25
WORDS = {       # the plain line: the Bell, the NEWS line and the ticker (Gandor G13 6: it says how much). {where} {good} {lots} {day}
    'shortage': 'SHORTAGE {good} at {where}, +40 %, wants about {lots} lots, to day {day}',
    'glut': 'GLUT {good} at {where}, -30 %, about {lots} lots on the dock and nobody there buying more, to day {day}',
    'boom': 'BOOM at {where}, everything +20 %, to day {day}',
    'strike': 'STRIKE at {where}, the exchange is shut, to day {day}',
    'plague': 'FEVER at {where}, medicine pays double, to day {day}',
    'raid': 'RAID on {where}, a quarter of its stock gone, everything +10 %, to day {day}',
}


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state.get('Seed', 0))] + [str(p) for p in parts])).encode('utf-8'))


def at(system):
    return (system or {}).get('Shock')


def running(state):
    """[(system, shock)] for every event still on, oldest first."""
    if not state.get('Sector'):
        return []
    return sorted(((s, s['Shock']) for s in state['Sector']['Systems'] if s.get('Shock')), key=lambda x: (x[1]['From'], x[0]['Id']))


def factor(system, gid):
    """What the event at this port does to this good's price: 1.4, 0.7, 1.2, 1.1, 2.0 or 1."""
    k = at(system)
    if not k:
        return 1.0
    kind = k['Kind']
    if kind in ('shortage', 'glut'):
        return 1 + PCT[kind] / 100.0 if gid == k.get('Good') else 1.0
    if kind in ('boom', 'raid'):
        return 1 + PCT[kind] / 100.0
    if kind == 'plague':
        return float(PLAGUE_TIMES) if gid == PLAGUE_GOOD else 1.0
    return 1.0


def shut(system):
    """A strike: the exchange is closed."""
    k = at(system)
    return bool(k and k['Kind'] == 'strike')


def wont_buy(system, gid):
    """A glut: the port will not buy that good."""
    k = at(system)
    return bool(k and k['Kind'] == 'glut' and k.get('Good') == gid)


def lots(system, k):
    """G13 6: how much. A shortage: the lots the port will still take of that good (its own want figure). A glut: the
    lots of it on the dock. As it stands now, so the ticker falls as she (or a rival) fills it."""
    p = (system.get('Port') or {}).get(k.get('Good')) or {}
    return int(p.get('Room' if k['Kind'] == 'shortage' else 'Stock', 0)) if k['Kind'] in ('shortage', 'glut') else 0


def _fill(text, system, k):
    from . import trade
    good = ''
    if k.get('Good'):
        good = trade.name(k['Good']).lower() if k['Good'] in trade.GOODS else k['Good']
    cap = good[:1].upper() + good[1:]
    text = text.replace('. {good}', '. ' + cap)             # a good that opens a sentence takes its capital
    if text.startswith('{good}'):
        text = cap + text[len('{good}'):]
    return (text.replace('{where}', system['Name']).replace('{good}', good).replace('{lots}', str(lots(system, k)))
            .replace('{day}', str(int(k['Until']))))


def words(system, k):
    """The plain line, as it stands today. Gandor 12-07 18:19 (after the trace of a chaser led into Kindling): it ends
    with the port's law and danger, so she knows what she is flying into before she lifts."""
    return '%s. Law %d, danger %d' % (_fill(WORDS[k['Kind']], system, k), int(system.get('Law', 0)), int(system.get('Danger', 0)))


def voiced(system, k, paper):
    """The event in a paper's own voice (Shakespeare's papers-price-events.md), or '' if that paper has no line for it."""
    from . import news
    text = ((news.rules().get('Events') or {}).get(paper) or {}).get(k['Kind'])
    if not text:
        return ''
    line = _fill(text, system, k)
    return line[0].upper() + line[1:] if line else line


def _goods(system, kind):
    from . import trade
    if kind == 'shortage':
        return [g for g in trade.GOODS if trade.buys(system, g)]
    if kind == 'glut':
        return [g for g in trade.GOODS if trade.sells(system, g)]
    return []


def start(state, system, kind, day=None, pick=0, report=True):
    """Start an event at a port (None if it cannot: no port, one already on, nothing to be short of). report=False when
    the papers have already printed it (a raid she fought: the Gazette, the port's paper and the Low Word carry it)."""
    if not system or not system.get('Pattern') or not system.get('Port') or system.get('Shock') or kind not in DAYS:
        return None
    day = int(state.get('Day', 0)) if day is None else int(day)
    k = {'Kind': kind, 'Good': None, 'From': day, 'Until': day + DAYS[kind]}
    if kind in ('shortage', 'glut'):
        goods = _goods(system, kind)
        if not goods:
            return None
        k['Good'] = goods[pick % len(goods)]
    if kind == 'plague':
        k['Good'] = PLAGUE_GOOD
    if kind == 'raid':
        for p in system['Port'].values():
            p['Stock'] = int(p.get('Stock', 0)) * (100 - RAID_STOCK_PCT) // 100
    system['Shock'] = k
    if not report:
        return k
    from . import news
    news.post(state, 'bell', words(system, k))             # the Bell: the plain line, with how much (G13 6)
    own = news.paper_of(system.get('Faction'))
    for paper in dict.fromkeys([own, 'gazette']):          # the port's own flag's paper and the Gazette, each in its voice
        if paper and paper != 'bell':
            news.post(state, paper, voiced(system, k, paper) or words(system, k))
    return k


def tick(state, days):
    """The days pass: old events end, and each day one may start (see HOW OFTEN). Returns the heads of what started."""
    if not state.get('Sector'):
        return []
    today, out = int(state.get('Day', 0)), []
    for s in state['Sector']['Systems']:
        k = s.get('Shock')
        if k and today > int(k['Until']):
            del s['Shock']
    ports = [s for s in state['Sector']['Systems'] if s.get('Pattern') and s.get('Port')]
    total = sum(w for _, w in KINDS)
    for day in range(today - int(days) + 1, today + 1):
        if day < FROM_DAY or state.get('ShockDay', 0) >= day:
            continue
        state['ShockDay'] = day
        if _hash(state, 'shock', day) % START_IN or len(running(state)) >= MAX_RUNNING:
            continue
        roll, kind = _hash(state, 'kind', day) % total, None
        for name, w in KINDS:
            roll -= w
            if roll < 0:
                kind = name
                break
        free = [s for s in ports if not s.get('Shock')]
        if day == int(state.get('LandDay', -1)):            # G13 5: none at the port she stands in on the day she lands
            free = [s for s in free if s['Id'] != state.get('At')]
        if not free:
            continue
        k = start(state, free[_hash(state, 'where', day) % len(free)], kind, day, _hash(state, 'good', day))
        if k and today <= int(k['Until']):
            s = next(x for x in ports if x.get('Shock') is k)
            out.append(words(s, k))
        elif k:
            del next(x for x in ports if x.get('Shock') is k)['Shock']
    return out


def port_lines(state, system):
    """What the dock says about the event here, for the port screen and WHY NOT."""
    k = at(system)
    return [words(system, k)] if k else []


def ticker_items(state):
    """Every event still running, for the ticker: the plain line as it stands now (G13 6: with how many lots)."""
    return [words(s, k) for s, k in running(state)]
