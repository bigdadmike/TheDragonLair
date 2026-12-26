"""echoes.py - THE ECHO CACHE, CARRIER STANDING, TELLER TRUST, sYn3rgy & SELF ECHOES (Gandor & NetRunner AH-07; completed Anvil v0.1.7).

RUMOUR: a watch of bar talk on THE STREET gives one, about the district's power (or the world when that power's are all heard;
  outside the home city, also about YOU). It sits in the Cache in GREY. One in three is wrong (marked in the data; F1 is true or
  false BY THE DEAL: false where a Carrier sits behind the Free Clinics in this city). Each rumour remembers its street TELLER;
  a broken rumour costs a step of trust with that teller, and a burned teller holds back rumours on the street.
WITNESS: a clean job (no misses) gives one about its power (or about YOU outside the home city), one time in three.
RECORD: a run against a power that comes out with the take gives one about that power, and CONFIRMS OR BREAKS every grey rumour you
  hold about it: a true one is HELD, a wrong one is BROKEN. A WORLD rumour is settled by any run out with the take (Gandor AH-07),
  and a grey rumour about YOU is settled by any run outside the home city.
ARRIVAL (sYn3rgy): stepping off the Gate into a new city brings one ping on your deck from sYn3rgy (S1..S4).
HOME RULE: echoes about YOU (Y1..Y6) are NEVER heard, witnessed, or pulled in the home city.
CARRIER STANDING: st['CarrierStanding'] tracks your file with the five Carriers (-5..+5) across the Line (unlike street Heat, which stays in its city).
THE LAST THREE: each of the last three restores before your horizon strikes one echo from the Cache, the player's pick.
"""
import json
import os
import random

_DATA = {}

TELLERS = (
    'the noodle seller',
    'the delivery kid',
    'the old men at the game board',
    'the clinic orderly',
    'the street preacher',
    'the doorway courier',
    'the busker',
    'the off-duty cop',
)


def _load_bundle():
    if not _DATA:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'echoes.json'), encoding='utf-8') as h:
            raw = json.load(h)
        _DATA['all'] = raw['Echoes']
        _DATA['arrival'] = raw.get('ArrivalEchoes', [])
        _DATA['self'] = raw.get('SelfEchoes', [])
        _DATA['by_id'] = {e['Id']: e for e in (_DATA['all'] + _DATA['arrival'] + _DATA['self'])}
    return _DATA


def data():
    """Shakespeare's 72 core power & world echoes."""
    return _load_bundle()['all']


def arrival_data():
    """sYn3rgy's arrival echoes (S1..S4) on stepping into a new city across the Gate."""
    return _load_bundle()['arrival']


def self_data():
    """Echoes about YOU (Y1..Y6), never found in the home city."""
    return _load_bundle()['self']


def all_data():
    b = _load_bundle()
    return b['all'] + b['arrival'] + b['self']


def cache(st):
    return st.setdefault('Echoes', {})


def by_id(eid):
    return _load_bundle()['by_id'][eid]


def home_city_name(st):
    """The starting city's name (recorded on st['FirstCity']; falls back to current city when no crossing has happened)."""
    if st.get('FirstCity'):
        return st['FirstCity']
    return st['City']['Name']


def in_home_city(st):
    """True when standing in the starting home city (even after travelling away and returning)."""
    if not st.get('FirstCity') and not st.get('Elsewhere'):
        return True
    return st['City']['Name'] == home_city_name(st)


def wrong(st, e):
    if e.get('ByDeal'):
        from . import city
        return bool(city.behind(st['City'], e['Power']))
    return bool(e.get('False'))


def _format_tokens(text, st=None):
    if not st or '{' not in text:
        return text
    city_name = (st.get('City') or {}).get('Name', 'the city')
    dists = (st.get('City') or {}).get('Districts') or []
    at = st.get('At', 0)
    dist_name = dists[at]['Name'] if 0 <= at < len(dists) else city_name
    handle = (st.get('C') or {}).get('Name') or 'runner'
    copies = str(max(1, int(st.get('Copies', 1) or 1)))
    return (text.replace('{city}', city_name)
                .replace('{district}', dist_name)
                .replace('{name}', handle)
                .replace('{copies}', copies))


def _say(e, st=None, text_override=None):
    txt = _format_tokens(text_override if text_override is not None else e['Text'], st)
    by = e.get('By') or ''
    if not by or by.startswith('any '):
        return txt
    head = by if by.startswith('sYn3rgy') else (by[0].upper() + by[1:])
    return '%s: %s' % (head, txt)


def _pick(st, grade, power, salt):
    have = cache(st)
    if not in_home_city(st):
        self_pool = [e for e in self_data() if e['Grade'] == grade and e['Id'] not in have]
        if self_pool:
            rs = random.Random('selfecho|%s|%s|%s|%s' % (st['City']['Seed'], st['Night'], st['Watch'], salt))
            if rs.randint(1, 3) == 1:
                return rs.choice(self_pool)
    pool = [e for e in data() if e['Grade'] == grade and e['Power'] == power and e['Id'] not in have]
    if not pool and grade == 'RU':
        pool = [e for e in data() if e['Grade'] == grade and e['Power'] == 'world' and e['Id'] not in have]
    if not pool and not in_home_city(st):
        pool = [e for e in self_data() if e['Grade'] == grade and e['Id'] not in have]
    if not pool:
        return None
    r = random.Random('echo|%s|%s|%s|%s' % (st['City']['Seed'], st['Night'], st['Watch'], salt))
    return r.choice(pool)


# ------------------------------------------------------------------ the teller's trust (AH-07)
def teller_trust(st, teller):
    return int((st.get('TellerTrust') or {}).get(teller, 0))


def teller_word(n):
    if n >= 1:
        return 'trusted'
    if n == 0:
        return 'open'
    if n == -1:
        return 'wary'
    return 'cold'


def hear(st, power, out, teller=None):
    """THE STREET: one rumour, grey. ONE A NIGHT (Gandor AH-07 third pass).
    A teller whose rumour was broken on a run loses a step of trust and holds back future rumours on the street."""
    if st.get('RumourNight') == st['Night']:
        return None
    if teller and teller_trust(st, teller) < 0:
        out.append('%s remembers the last bad rumour between you and keeps it strictly to street directions.' % (teller[0].upper() + teller[1:]))
        return None
    e = _pick(st, 'RU', power, 'street|' + power)
    if e is None:
        return None
    cache(st)[e['Id']] = 'grey'
    st['RumourNight'] = st['Night']
    if teller:
        st.setdefault('EchoTeller', {})[e['Id']] = teller
    where = 'a run against ' + e['Power'] if e['Power'] not in ('world', 'you') else ('any run outside home' if e['Power'] == 'you' else 'any run')
    out.append('ECHO, a rumour (grey until %s confirms or breaks it): %s' % (where, _say(e, st)))
    return e['Id']


def witness(st, power, out, key=''):
    """A clean job: one time in three, a witness about its power (or about YOU outside the home city)."""
    r = random.Random('witness|%s|%s|%s' % (st['City']['Seed'], st['Night'], key))
    if r.randint(1, 3) != 1:
        return None
    e = _pick(st, 'WI', power, 'witness|' + key)
    if e is None:
        return None
    cache(st)[e['Id']] = 'held'
    out.append('ECHO, a witness: %s' % _say(e, st))
    return e['Id']


def on_arrival(st, out, clean_paper=False):
    """AH-07 (H2 s4/s5): sYn3rgy's echo on arriving in a new city across the Gate."""
    have = cache(st)
    pool = [e for e in arrival_data() if e['Id'] not in have]
    if not pool:
        return None
    e = pool[0]
    have[e['Id']] = 'held'
    txt = None
    if clean_paper and e.get('TextClean'):
        txt = e['TextClean']
    elif int(st.get('Copies', 0) or 0) == 0 and e.get('TextZeroCopies'):
        txt = e['TextZeroCopies']
    out.append('ECHO, on your deck, %s' % _say(e, st, text_override=txt))
    return e['Id']


# ------------------------------------------------------------------ Carrier standing (crosses the Gate across every city)
def carrier_standing(st, carrier):
    return int((st.get('CarrierStanding') or {}).get(carrier, 0))


def carrier_word(n):
    if n >= 2:
        return 'favoured'
    if n == 1:
        return 'known'
    if n == 0:
        return 'neutral'
    if n == -1:
        return 'noted'
    return 'flagged'


def add_carrier_standing(st, carrier, delta):
    if not delta:
        return 0
    cs = st.setdefault('CarrierStanding', {})
    cs[carrier] = max(-5, min(5, cs.get(carrier, 0) + delta))
    return cs[carrier]


def move_carriers_behind(st, power, delta):
    """Adjust standing with every Carrier behind power in the current city. Standing lives on st and crosses the Line."""
    from . import city
    touched = []
    for c in city.behind(st['City'], power):
        now = add_carrier_standing(st, c, delta)
        touched.append((c, now))
    return touched


def carrier_parts_for(st, power, way=''):
    """Carrier file bonus/penalty on talk/bluff/deal beats in any city where a known Carrier stands behind power."""
    if way not in ('talk', 'bluff', 'deal') or not st.get('CarrierStanding'):
        return []
    from . import city
    vals = [carrier_standing(st, c) for c in city.behind(st['City'], power)]
    if not vals:
        return []
    parts = []                                # Tally 12-19 (NetRunner): a friend and a foe behind the same power both count
    if max(vals) >= 2:
        parts.append((1, 'a Carrier file in your favour'))
    if min(vals) <= -2:
        parts.append((-1, 'a Carrier flag on your file'))
    return parts


def carriers_active_here(st):
    """Carriers with non-zero standing on your file that stand behind at least one power in the current city."""
    if not st.get('CarrierStanding'):
        return []
    from . import city
    here_carriers = set(c for c, ps in (st['City'].get('Carriers') or {}).items() if ps)
    return sorted(c for c, v in st['CarrierStanding'].items() if v != 0 and c in here_carriers)


def run_record(st, power, out):
    """A run out with the take: a record about the power, Carrier standing -1 behind that power, and grey rumours settled."""
    e = _pick(st, 'RE', power, 'record|' + power)
    if e is not None:
        cache(st)[e['Id']] = 'held'
        out.append('ECHO, a record, from the system: %s' % _say(e, st))
    move_carriers_behind(st, power, -1)
    for eid, state in sorted(cache(st).items()):
        x = by_id(eid)
        can_settle = x['Power'] in (power, 'world') or (x['Power'] == 'you' and not in_home_city(st))
        if state != 'grey' or not can_settle:
            continue
        if wrong(st, x):
            cache(st)[eid] = 'broken'
            teller = (st.get('EchoTeller') or {}).get(eid)
            if teller:
                tr = st.setdefault('TellerTrust', {})
                tr[teller] = tr.get(teller, 0) - 1
                out.append('BROKEN: the system says otherwise. %s (%s %s a step of your trust: %s.)' % (
                    _say(x, st), teller[0].upper() + teller[1:], 'lose' if teller.startswith('the old men') else 'loses', teller_word(tr[teller])))
            else:
                out.append('BROKEN: the system says otherwise. %s' % _say(x, st))
        else:
            cache(st)[eid] = 'held'
            teller = (st.get('EchoTeller') or {}).get(eid)
            if teller and teller_trust(st, teller) < 1:
                tr = st.setdefault('TellerTrust', {})
                tr[teller] = min(1, tr.get(teller, 0) + 1)
            out.append('CONFIRMED: %s' % _say(x, st))
    return e['Id'] if e else None


# LEVERAGE, PLAY IT (H2 s4): a held echo about a power, spent once: one talk or bluff beat on that power's job passes without a roll.
def levers(st, power):
    """The held, unspent echoes about this power (records and witnesses, and confirmed rumours)."""
    return sorted(eid for eid, state in cache(st).items() if state == 'held' and by_id(eid)['Power'] == power)


# LEVERAGE, SELL IT (H2 s4; Gandor desk AH-07, 12-09): a held echo about a power, sold once to its RIVAL, in a district the rival runs:
# 100 creds x that district's danger (H2's "tier"), and the rival likes you better (heat -3, plus Carrier standing +1 behind the buyer).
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


def _power_label(p):
    if p == 'world':
        return 'the world'
    if p == 'you':
        return 'about you'
    return p


def worth(st, p):
    """0.1.18 (Duet, by hand: three echoes held on night 24, and nothing on the page said what one is for). Stand-in words, for Shakespeare."""
    buyer = next(k for k, v in RIVALS.items() if v == p)
    known = [d['Name'] for d in st['City']['Districts'] if d['Power'] == buyer and d['Id'] in st.get('Seen', [])]
    return 'ABOUT %s, spent once: %s will pay for it%s. Or, on a job for %s, or a run against them, a talk or a bluff passes with no roll.%s' % (
        p.upper(), buyer, ' (%s)' % ', '.join(known) if known else '', p,
        '' if p == CHANNEL else ' Or the Open Channel airs it.')


def lines(st):
    """THE CACHE, as words: held, then grey, then broken, plus any Carrier file or street-teller trust marks."""
    out = []
    held, grey, broken = counts(st)
    out.append('THE CACHE: %d held, %d grey, %d broken.' % (held, grey, broken))
    for want, label in (('held', 'HELD'), ('grey', 'GREY'), ('broken', 'BROKEN'), ('spent', 'PLAYED')):
        for eid, state in sorted(cache(st).items()):
            if state == want:
                e = by_id(eid)
                tag = 'SOLD' if label == 'PLAYED' and eid in st.get('Sold', []) else label
                out.append('%s (%s, %s): %s' % (tag, {'RU': 'rumour', 'WI': 'witness', 'RE': 'record'}[e['Grade']],
                                                _power_label(e['Power']), _say(e, st)))
    for p in sorted({by_id(eid)['Power'] for eid, state in cache(st).items() if state == 'held'} & set(RIVALS)):
        out.append(worth(st, p))
    if not cache(st):
        out.append('Nothing yet. The street talks; a run remembers.')
    cs = {k: v for k, v in (st.get('CarrierStanding') or {}).items() if v}
    if cs:
        bits = ['%s %+d (%s)' % (k, v, carrier_word(v)) for k, v in sorted(cs.items())]
        out.append('CARRIER FILES (crosses the Line): %s.' % ', '.join(bits))
    tt = {k: v for k, v in (st.get('TellerTrust') or {}).items() if v}
    if tt:
        bits = ['%s %+d (%s)' % (k, v, teller_word(v)) for k, v in sorted(tt.items())]
        out.append('STREET TELLERS: %s.' % ', '.join(bits))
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
    (st.get('EchoTeller') or {}).pop(eid, None)
    out.append('GONE: %s It is out of the Cache. If the city tells you again, it will be news.' % _say(e, st))
    return True
