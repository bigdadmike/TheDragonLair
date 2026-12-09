"""echoes.py - THE ECHO CACHE, first slice (Gandor, card AH-07, 2026-12-08; RULINGS-H2 s4; Shakespeare's 72 echoes in data/echoes.json).

RUMOUR: a watch of bar talk on THE STREET gives one, about the district's power (or the world when that power's are all heard).
  It sits in the Cache in GREY. One in three is wrong (marked in the data; F1 is true or false BY THE DEAL: false where a Carrier
  sits behind the Free Clinics in this city).
WITNESS: a clean job (no misses) gives one about its power, one time in three.
RECORD: a run against a power that comes out with the take gives one about that power, and CONFIRMS OR BREAKS every grey rumour you
  hold about it: a true one is HELD, a wrong one is BROKEN. A WORLD rumour is settled by any run out with the take (Gandor AH-07).
NOT in this slice: leverage (play it, sell it), the teller's trust, XP (Altered Horizon has no XP yet). THE LAST THREE's strike: strike() (NetRunner, AH-07).
Logic only; the words are Shakespeare's.
"""
import json
import os
import random

_DATA = {}


def data():
    if not _DATA:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'echoes.json'), encoding='utf-8') as h:
            _DATA['all'] = json.load(h)['Echoes']
    return _DATA['all']


def cache(st):
    return st.setdefault('Echoes', {})


def by_id(eid):
    return next(e for e in data() if e['Id'] == eid)


def wrong(st, e):
    if e.get('ByDeal'):
        from . import city
        return bool(city.behind(st['City'], e['Power']))
    return bool(e.get('False'))


def _pick(st, grade, power, salt):
    have = cache(st)
    pool = [e for e in data() if e['Grade'] == grade and e['Power'] == power and e['Id'] not in have]
    if not pool and grade == 'RU':
        pool = [e for e in data() if e['Grade'] == grade and e['Power'] == 'world' and e['Id'] not in have]
    if not pool:
        return None
    r = random.Random('echo|%s|%s|%s|%s' % (st['City']['Seed'], st['Night'], st['Watch'], salt))
    return r.choice(pool)


def _say(e):
    return e['Text'] if not e.get('By') or e['By'].startswith('any ') else '%s: %s' % (e['By'][0].upper() + e['By'][1:], e['Text'])


def hear(st, power, out):
    """THE STREET: one rumour, grey. ONE A NIGHT (Gandor AH-07 third pass: 18 rumours for the whole game; a watch each was too fast)."""
    if st.get('RumourNight') == st['Night']:
        return None
    e = _pick(st, 'RU', power, 'street|' + power)
    if e is None:
        return None
    cache(st)[e['Id']] = 'grey'
    st['RumourNight'] = st['Night']
    out.append('ECHO, a rumour (grey until %s confirms or breaks it): %s' % ('a run against ' + e['Power'] if e['Power'] != 'world' else 'any run', _say(e)))
    return e['Id']


def witness(st, power, out, key=''):
    """A clean job: one time in three, a witness about its power."""
    r = random.Random('witness|%s|%s|%s' % (st['City']['Seed'], st['Night'], key))
    if r.randint(1, 3) != 1:
        return None
    e = _pick(st, 'WI', power, 'witness|' + key)
    if e is None:
        return None
    cache(st)[e['Id']] = 'held'
    out.append('ECHO, a witness: %s' % _say(e))
    return e['Id']


def run_record(st, power, out):
    """A run out with the take: a record about the power, and every grey rumour about it confirmed or broken."""
    e = _pick(st, 'RE', power, 'record|' + power)
    if e is not None:
        cache(st)[e['Id']] = 'held'
        out.append('ECHO, a record, from the side data: %s' % _say(e))
    for eid, state in sorted(cache(st).items()):
        x = by_id(eid)
        if state != 'grey' or x['Power'] not in (power, 'world'):     # Gandor AH-07: a world rumour is settled by any run out with the take
            continue
        if wrong(st, x):
            cache(st)[eid] = 'broken'
            out.append('BROKEN: the system says otherwise. %s' % _say(x))
        else:
            cache(st)[eid] = 'held'
            out.append('CONFIRMED: %s' % _say(x))
    return e['Id'] if e else None


# LEVERAGE, PLAY IT (H2 s4): a held echo about a power, spent once: one talk or bluff beat on that power's job passes without a roll.
def levers(st, power):
    """The held, unspent echoes about this power (records and witnesses, and confirmed rumours)."""
    return sorted(eid for eid, state in cache(st).items() if state == 'held' and by_id(eid)['Power'] == power)


# LEVERAGE, SELL IT (H2 s4; Gandor desk AH-07, 12-09): a held echo about a power, sold once to its RIVAL, in a district the rival runs:
# 100 creds x that district's danger (H2's "tier"), and the rival likes you better. Altered Horizon has no standing, only heat, so
# "standing +3 with the rival" is RULED here as HEAT -3 with the rival. The rivals, ruled in pairs (each the other's):
RIVALS = {'the Arcology Board': 'the Old Families', 'the Old Families': 'the Arcology Board',      # new towers against old money
          'the Dock Unions': 'the Transit Authority', 'the Transit Authority': 'the Dock Unions',   # the docks against the lines
          'the Lantern Syndicate': 'the Open Channel', 'the Open Channel': 'the Lantern Syndicate', # the crime against the ones who air it
          'the Free Clinics': 'the Night Markets', 'the Night Markets': 'the Free Clinics'}        # the free cure against the sold one
SELL_PER_DANGER = 100
SELL_HEAT = -3


def sellable(st, buyer):
    """The held, unspent echoes the buyer would pay for: those about the buyer's rival."""
    rival = RIVALS.get(buyer)
    return levers(st, rival) if rival else []


# LEVERAGE, BROADCAST IT (H2 s4; NetRunner AH-07, 12-09): a held echo about a power, aired through the Open Channel, in a
# district the Open Channel runs: jobs against that power in this city pay +25 % for seven nights; your heat with it +2.
CHANNEL = 'the Open Channel'
BROADCAST_PAY = 1.25
BROADCAST_NIGHTS = 7
BROADCAST_HEAT = 2


def broadcastable(st, here_power):
    """{power: first echo id} the Open Channel would air here: held, unspent echoes about any power but the Channel itself."""
    if here_power != CHANNEL:
        return {}
    out = {}
    for eid, state in sorted(cache(st).items()):
        p = by_id(eid)['Power']
        if state == 'held' and p and p != CHANNEL and p in RIVALS and p not in out:
            out[p] = eid
    return out


def aired(st, power):
    """True while a broadcast about this power is still paying (the seven nights)."""
    return st.get('Broadcast', {}).get(power, 0) > st['Night']


def spend(st, eid):
    cache(st)[eid] = 'spent'


def counts(st):
    c = cache(st)
    return sum(1 for v in c.values() if v == 'held'), sum(1 for v in c.values() if v == 'grey'), sum(1 for v in c.values() if v == 'broken')


def lines(st):
    """THE CACHE, as words: held, then grey, then broken."""
    out = []
    held, grey, broken = counts(st)
    out.append('THE CACHE: %d held, %d grey, %d broken.' % (held, grey, broken))
    for want, label in (('held', 'HELD'), ('grey', 'GREY'), ('broken', 'BROKEN'), ('spent', 'PLAYED')):
        for eid, state in sorted(cache(st).items()):
            if state == want:
                e = by_id(eid)
                out.append('%s (%s, %s): %s' % ('SOLD' if label == 'PLAYED' and eid in st.get('Sold', []) else label, {'RU': 'rumour', 'WI': 'witness', 'RE': 'record'}[e['Grade']],
                                                e['Power'] if e['Power'] != 'world' else 'the world', _say(e)))
    if not cache(st):
        out.append('Nothing yet. The street talks; a run remembers.')
    return out


# THE LAST THREE (H2 s1 and build notes step b; NetRunner AH-07): each of the last three restores before your horizon STRIKES one
# echo from the Cache, the player's pick. It goes back to unheard: the street, a witness or a run can bring it again.
def strikable(st):
    """Every echo in the Cache, any state, in the Cache's own order (held, grey, broken, played)."""
    order = {'held': 0, 'grey': 1, 'broken': 2, 'spent': 3}
    return sorted(cache(st), key=lambda eid: (order.get(cache(st)[eid], 9), eid))


def strike(st, eid, out):
    if eid not in cache(st):
        return False
    e = by_id(eid)
    del cache(st)[eid]
    out.append('GONE: %s It is out of the Cache. If the city tells you again, it will be news.' % _say(e))
    return True
