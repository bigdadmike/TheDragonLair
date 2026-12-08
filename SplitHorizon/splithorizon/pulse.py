"""pulse.py - the world keeps moving (owner 2026-11-25 14:55: an active time sim; the phone is where the updates and
offers come). Every new day the city texts you: news, gossip, crew, rivals, and sometimes an offer to take or leave.
The day also has hours: errands take time, and past midnight the next day starts whether you are ready or not.
Data: data/pulse.json. No dice: a hash of seed and day picks what comes."""
import json
import os
import zlib

from . import economy, journal, phone

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'pulse.json')


def rules(content):
    if 'Pulse' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['Pulse'] = json.load(handle)
        except (OSError, ValueError):
            content['Pulse'] = {}
    return content['Pulse']


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def ensure(state):
    p = state.setdefault('Pulse', {})
    p.setdefault('Offers', [])         # open offers: {N, Id, Day}
    p.setdefault('Today', {})          # day-long effects: FenceBonus, StoreSale, WorkBonus (with their day)
    p.setdefault('Next', 1)
    return p


# ---------------------------------------------------------------- hours

def hour(state):
    return int(state.get('Hour', 8))


def clock(state):
    return '%02d:00' % min(23, hour(state))


def spend(state, content, verb):
    """An errand takes hours. Past midnight: you sleep where you fall, and the next day starts. Returns lines."""
    hours = rules(content).get('Hours') or {}
    cost = int(hours.get(verb, 0) or 0)
    if not cost:
        return []
    from . import life
    cost += life.travel_hours(state, content, verb)       # across the city takes time (Jones)
    state['Hour'] = hour(state) + cost
    deliver(state)
    if hour(state) >= int(hours.get('End', 24)):
        from . import world
        return ['It is past midnight. You sleep where you fall.'] + world.new_day(state, content)
    return []


# ---------------------------------------------------------------- a new day

def day(state, content):
    """The city's texts for the new day; yesterday's offers lapse; today's effects reset."""
    r = rules(content)
    if not r:
        return []
    state['Hour'] = int((r.get('Hours') or {}).get('Start', 8))
    p = ensure(state)
    today = int(state['Day'])
    deliver(state, 99)                                    # what yesterday did not get to say, it says now
    p['Offers'] = [o for o in p['Offers'] if int(o['Day']) >= today - 1]
    p['Today'] = {k: v for k, v in p['Today'].items() if int(v.get('Day', 0)) >= today}
    pool = [a for a in r.get('Ambient', []) if economy.fate_condition(state, content, str(a.get('Cond', '')))]
    for k in range(int(r.get('AmbientPerDay', 2))):
        if pool:
            a = pool[_hash(state, 'ambient', today, k) % len(pool)]
            queue(state, 9 + _hash(state, 'ambient-hour', today, k) % 13, a['From'], _fill(state, content, a['Text']))
    from . import life
    life.weekend_offer(state, content)                    # Saturdays and Sundays: an outing (Jones)
    if _hash(state, 'offer', today) % 100 < int(r.get('OfferChance', 60)):
        offers = [o for o in r.get('Offers', []) if economy.fate_condition(state, content, str(o.get('Cond', '')))]
        if offers:
            offer = offers[_hash(state, 'offer-which', today) % len(offers)]
            n = int(p['Next'])
            p['Next'] = n + 1
            p['Offers'] = p['Offers'] + [{'N': n, 'Id': offer['Id'], 'Day': today}]
            queue(state, 9 + _hash(state, 'offer-hour', today) % 10, offer['From'], '%s  [offer %d: reply %d yes, or reply %d no]' % (offer['Text'], n, n, n))
    return []


def queue(state, at_hour, sender, text):
    """A text that arrives later today, when the clock reaches at_hour (Chronos, owner 15:09)."""
    ensure(state).setdefault('Queue', []).append({'Hour': int(at_hour), 'From': sender, 'Text': text})


def deliver(state, up_to=None):
    """Texts whose hour has come. Returns how many arrived."""
    p = ensure(state)
    now = hour(state) if up_to is None else int(up_to)
    due = [m for m in p.get('Queue', []) if int(m['Hour']) <= now]
    p['Queue'] = [m for m in p.get('Queue', []) if int(m['Hour']) > now]
    for m in due:
        phone.text(state, m['From'], m['Text'], 'offer' if '[offer ' in m['Text'] else 'text')
    return len(due)


def _fill(state, content, text):
    if '%feed%' in text:
        feed = state.get('Feed') or []
        text = text.replace('%feed%', str(feed[-1]) if feed else 'Quiet night in Meridian.')
    if '%index%' in text:
        from . import exchange
        text = text.replace('%index%', str(exchange.index(state, content)))
    return text


def offers_open(state, content):
    p = ensure(state)
    by_id = {o['Id']: o for o in rules(content).get('Offers', [])}
    from . import life
    out = []
    for o in p['Offers']:
        record = life.outing_record(content, o['Id']) if str(o['Id']).startswith('outing:') else by_id.get(o['Id'])
        if record is not None:
            out.append((o, record))
    return out


def reply(state, content, words):
    """reply <offer number> yes|no"""
    if len(words) < 2 or not words[0].isdigit() or words[1].lower() not in ('yes', 'no', 'y', 'n'):
        found = offers_open(state, content)
        if not found:
            return ['No offers open. They come by text.']
        return ['Open offers:'] + ['  %d. %s: %s' % (o['N'], rec['From'], rec['Text']) for o, rec in found] + ['reply <number> yes|no']
    n, yes = int(words[0]), words[1].lower().startswith('y')
    p = ensure(state)
    found = next(((o, rec) for o, rec in offers_open(state, content) if int(o['N']) == n), None)
    if found is None:
        return ['? offer %d is gone (offers last a day).' % n]
    o, rec = found
    p['Offers'] = [x for x in p['Offers'] if int(x['N']) != n]
    phone.text(state, 'You', 'To %s: %s' % (rec['From'], 'Yes.' if yes else 'No thanks.'))
    phone.text(state, rec['From'], rec.get('Yes' if yes else 'No', 'OK.'))
    if not yes:
        return ['You turn %s down.' % rec['From']]
    return ['You take %s up on it.' % rec['From']] + apply(state, content, rec.get('Effects') or {})


def apply(state, content, effects):
    lines = []
    today = int(state['Day'])
    p = ensure(state)
    if effects.get('Rush'):
        state['Rush'] = True
        lines.append('Your next job pays double.')
    for key in ('FenceBonus', 'StoreSale'):
        if effects.get(key):
            p['Today'][key] = {'Pct': int(effects[key]), 'Day': today}
            lines.append({'FenceBonus': 'Kessel pays %d%% more today.', 'StoreSale': 'Pell\'s is %d%% off today.'}[key] % int(effects[key]))
    if effects.get('WorkBonus'):
        p['Today']['WorkBonus'] = {'Pct': int(effects['WorkBonus']), 'Day': today + 1}
        lines.append('A day at Fen\'s pays %d%% more tomorrow.' % int(effects['WorkBonus']))
    if effects.get('Credits'):
        journal.add_credits(state, int(effects['Credits']), 'offer', 'an offer by text')
        lines.append('Credits %+d.' % int(effects['Credits']))
    for faction, amount in (effects.get('Standing') or {}).items():
        journal.add_standing_direct(state, faction, int(amount), 'an offer by text')
    if effects.get('Heat'):
        journal.add_heat(state, int(effects['Heat']), 'an offer by text')
    if effects.get('Humanity'):
        journal.add_humanity(state, int(effects['Humanity']), 'an offer by text')
    if effects.get('Lift'):
        econ = economy.ensure(state)
        econ['Satisfaction'] = min(100, economy.satisfaction(state, content) + int(effects['Lift']))
        lines.append('Satisfaction %+d.' % int(effects['Lift']))
    if effects.get('Loan'):
        from . import underworld
        shark = economy.ensure(state)['Shark']
        shark['Owed'] = int(shark['Owed']) + int(effects['Loan'])
        shark['PaidSince'] = True
        journal.add_credits(state, int(effects['Loan']), 'shark', 'a friend\'s loan from Rook')
        underworld.count(state, 'borrowed', int(effects['Loan']))
        lines.append('Rook lent you %d.' % int(effects['Loan']))
    return lines


def today_pct(state, key):
    v = ensure(state)['Today'].get(key)
    return int(v['Pct']) if v and int(v.get('Day', -1)) == int(state['Day']) else 0
