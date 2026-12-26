"""achieve.py - achievements (Doc SF-19; BACKLOG-Starfall #11; Dexter's thirty, track X5, data/achievements.json).

Each is for something the captain DID (Dexter's rules of the list: none for losing, being robbed, missing a payment or
dying; none that mocks; nothing gives the story away). check() runs after every move: it reads the state, the counts
in state['Stats'] and the move's own words, and announces anything newly earned once. Earned ones live in
state['Achieved'] as {Id: day}. The ones in LATER are shown in the list but cannot be earned yet (what they count is
not kept, or needs a ruling).
"""
import re

from . import core

LATER = {'the-loop', 'full-berths', 'mail', 'crew-3', 'no-one-left', 'spared', 'rival-friend', 'quirk'}
_ROLL = re.compile(r'Broker[^\n]*= (-?\d+) vs DC (\d+)\. SUCCESS')


def table():
    return core.by_file('achievements.json').get('Achievements', [])


def count(state, key, n=1):
    st = state.setdefault('Stats', {})
    st[key] = st.get(key, 0) + n


def note_sold_specialty(state, gid):
    got = state.setdefault('Stats', {}).setdefault('SpecSold', [])
    if gid not in got:
        got.append(gid)


def _earned(state, text):
    s, ship = state.get('Stats', {}), state.get('Ship') or {}
    seen = {x['Name'] for x in (state.get('Sector') or {}).get('Systems', []) if x['Id'] in state.get('Seen', [])}
    rating = ''
    if ship:
        from . import commissions
        rating = commissions.rating(state)
    last = state.get('LastFight')
    tests = {
        'keys': bool(ship),
        'first-span': s.get('Spans', 0) >= 1,
        'first-mark': s.get('Profits', 0) >= 1,
        'first-payment': s.get('Payments', 0) >= 1,
        'six-payments': s.get('PayBest', 0) >= 6,
        'haggle': any(int(a) - int(b) >= 5 for a, b in _ROLL.findall(text)),
        'specialty': len(s.get('SpecSold', [])) >= 6,
        'combine': s.get('MineMachinery', 0) >= 1,
        'skim': s.get('Skims', 0) >= 10,
        'chart-10': len(seen) >= 10,
        'chart-38': len(seen) >= 38,
        'lastlight': 'Lastlight' in seen,
        'two-span': ship.get('Span', 1) >= 2,
        'first-commission': s.get('Jobs', 0) >= 1,
        'rating-c': rating in ('C', 'B', 'A'),
        'first-fight': last == 'won' and bool(ship) and ship.get('Hp', 0) * 4 > ship.get('MaxHp', 1),
        'break-off': last == 'fled' and bool(ship) and ship.get('Hp', 0) * 2 < ship.get('MaxHp', 1),
        'struck': 'strikes her colours' in text,
        'wing': s.get('Launches', 0) >= 1,
        'standing-5': max(list(state.get('Rep', {}).values()) or [0]) >= 5,
        'trade-up': bool(ship) and ship.get('Hull') != 'tern',
        'paid-off': bool(ship) and ship.get('Balance', 1) <= 0,
    }
    return {k for k, v in tests.items() if v}


def check(state):
    """After a move: announce what was just earned (in the move's own words), once each."""
    if not state.get('Pc', {}).get('Name'):
        return []
    old = 'Achieved' not in state and state.get('Day', 0) > 1 and bool(state.get('Ship'))
    have = state.setdefault('Achieved', {})
    text = '\n'.join(str(x) for x in state.get('Out', []))
    new = []
    got = _earned(state, text)
    for a in table():
        if a['Id'] in have or a['Id'] in LATER:
            continue
        if a['Id'] in got:
            have[a['Id']] = int(state.get('Day', 0))
            new.append(a)
    if old:                                   # a save from before SF-19: what it had already done is kept, quietly
        if new:
            state['Out'] += ['', '(Achievements are kept now: %d already earned on this voyage. CAPTAIN > Achievements.)' % len(new)]
        return []
    for a in new:
        state['Out'] += ['', '*** ACHIEVEMENT: %s. %s ***' % (a['Name'], a['Text'])]
    return new


def board(state):
    """Every achievement, earned first: (name, text, day or None, can be earned now)."""
    have = state.get('Achieved', {}) if state else {}
    rows = [(a['Name'], a['Text'], have.get(a['Id']), a['Id'] not in LATER) for a in table()]
    return sorted(rows, key=lambda r: (r[2] is None, r[2] or 0))
