"""news.py - Meridian's papers (owner 2026-11-25 15:03): Meridian Byte (jobs done, markets, the city's numbers), the
Underground Report (runners, raids, debts, losses) and the Deckers' Journal (new tech, ICE, the Grid). Stories are
written from what happened: your jobs, the exchange, the city stats, your crew, your heat. Data: data/news.json.
Picked by a hash of seed and day; never the random stream."""
import json
import os
import zlib

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'news.json')
KEEP = 240


def rules(content):
    if 'News' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['News'] = json.load(handle)
        except (OSError, ValueError):
            content['News'] = {}
    return content['News']


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def stories(state):
    return state.setdefault('Papers', [])


def post(state, outlet, head, day=None):
    box = stories(state)
    box.append({'Day': int(state['Day'] if day is None else day), 'Outlet': outlet, 'Head': str(head)})
    if len(box) > KEEP:
        del box[:len(box) - KEEP]


def _pick(state, content, section, key, salt, **fields):
    pool = (rules(content).get(section) or {}).get(key) or []
    if not pool:
        return ''
    text = pool[_hash(state, 'news', section, key, salt, state['Day']) % len(pool)]
    for k, v in fields.items():
        text = text.replace('{%s}' % k, str(v))
    return text


def job(state, content, job, summary):
    """A job you did makes tomorrow's paper (posted the day it happened)."""
    from . import briefing, exchange
    target = str(job.get('Faction', ''))
    fname = briefing.faction_name(content, target) if target else 'a private client'
    ticker = next((c['Ticker'] for c in exchange.companies(content) if c.get('Faction') and c['Name'] == fname), 'its parent')
    fields = dict(target=str(job.get('Name', '')).upper(), name=job.get('Name', 'a system'), faction=fname, ticker=ticker,
                  brief=job.get('Brief', ''), brief_lower=str(job.get('Brief', '')).lower(), alarm=int(summary.get('Alarm', 0)))
    if summary.get('Status') == 'traced':
        key = 'job_traced'
    elif summary.get('Success'):
        key = 'job_loud' if int(summary.get('Alarm', 0)) >= 6 else 'job_done'
    else:
        return
    post(state, 'byte', _pick(state, content, 'Byte', key, job.get('Name', ''), **fields))
    if summary.get('Success') and ticker != 'its parent':
        c = exchange.company(content, ticker)
        if c is not None:                                   # a breach hurts the target's stock (the old promise, kept)
            exchange._set(state, content, ticker, exchange.price(state, content, ticker) * (97 - int(job.get('Tier', 1))) // 100)


def day(state, content):
    """The morning papers."""
    from . import city, exchange, studio
    if not rules(content):
        return []
    today = int(state['Day'])
    # Meridian Byte: the numbers and the index
    nums = city.city_text(state, content)[:3]
    if nums:
        post(state, 'byte', _pick(state, content, 'Byte', 'numbers', 'n', numbers='; '.join(nums)))
    hist = exchange.ensure(state, content)['History']
    moves = []
    for c in exchange.companies(content):
        h = hist.get(c['Ticker'], [])
        if len(h) >= 2 and h[-2]:
            moves.append(((h[-1] - h[-2]) * 100 // h[-2], c['Name']))
    if moves:
        moves.sort()
        key = 'index_up' if sum(m for m, _ in moves) >= 0 else 'index_down'
        post(state, 'byte', _pick(state, content, 'Byte', key, 'i', index=exchange.index(state, content), best=moves[-1][1], worst=moves[0][1]))
    for news in exchange.ensure(state, content)['News'][-1:]:
        if news.startswith('day %d:' % today):
            post(state, 'byte', 'MARKETS: ' + news.split(': ', 1)[1])
    # The Underground Report: the rivals from the world log, your heat, your debts, the quiet
    for record in [r for r in state.get('WorldLog', []) if int(r['Day']) == today and r['Kind'] in ('rival_win', 'rival_fail', 'rival_jailed')][:2]:
        from . import worldlog
        line = worldlog.feed_line(record, content['Feed'])
        if line:
            post(state, 'underground', line)
    if int(state['Heat']) >= 10:
        post(state, 'underground', _pick(state, content, 'Underground', 'heat_high', 'h'))
    shark = (state.get('Econ') or {}).get('Shark') or {}
    if int(shark.get('Missed', 0)) > 0 or any(t['Id'] == 'deadbeat' for t in __import__('splithorizon.underworld', fromlist=['x']).tags(state, content)):
        post(state, 'underground', _pick(state, content, 'Underground', 'debt', 'd'))
    if _hash(state, 'quiet', today) % 3 == 0:
        corps = [f['Name'] for f in content['Factions'] if f.get('Kind') == 'corp']
        post(state, 'underground', _pick(state, content, 'Underground', 'quiet', 'q', faction=corps[_hash(state, 'qf', today) % len(corps)]))
    # The Deckers' Journal: tech
    if today % 7 == 2:
        post(state, 'journal', _pick(state, content, 'Journal', 'patch', 'p'))
    if today % 7 == 4:
        apps = studio.table(studio.rules(content).get('Apps'))
        hot = sorted(apps, key=lambda g: -studio.demand(state, g, studio.week(state)))[:3]
        if hot:
            post(state, 'journal', _pick(state, content, 'Journal', 'hot', 'g', genres=', '.join(hot)))
    if _hash(state, 'chrome', today) % 4 == 0:
        post(state, 'journal', _pick(state, content, 'Journal', 'chrome', 'c', company='Chromeworks'))
    if _hash(state, 'tip', today) % 5 == 0:
        post(state, 'journal', _pick(state, content, 'Journal', 'tip', 't'))
    return []


def act(state, content, act_number):
    post(state, 'journal', _pick(state, content, 'Journal', 'new_tier', 'a%d' % act_number, tier=min(3, int(act_number))))


def release(state, content, name, what, score):
    verdicts = {True: ['A quiet little gem.', 'Fast, sharp, and it does not phone home.', 'Buy it before the corps do.'],
                False: ['It runs. Mostly.', 'Promising, buggy, cheap.', 'The dev should sleep, then patch.']}
    pool = verdicts[int(score) >= 7]
    post(state, 'journal', _pick(state, content, 'Journal', 'release', name, name=name, what=what, score=score,
                                 verdict=pool[_hash(state, 'verdict', name) % len(pool)]))


def event(state, content, key, **fields):
    """For the rest of the game: a crew loss, a raid, a lottery quit... (Underground Report)."""
    post(state, 'underground', _pick(state, content, 'Underground', key, key, **fields))


def paper_text(state, content, outlet='', days=3):
    outlets = rules(content).get('Outlets') or {}
    keys = [outlet] if outlet in outlets else list(outlets)
    today = int(state['Day'])
    lines = []
    for key in keys:
        lines.append('%s - %s' % (outlets[key]['Name'].upper(), outlets[key]['About']))
        got = [s for s in stories(state) if s['Outlet'] == key and int(s['Day']) > today - days]
        for s in reversed(got[-12:]):
            lines.append('  day %d  %s' % (int(s['Day']), s['Head']))
        if not got:
            lines.append('  (nothing yet)')
    return lines
