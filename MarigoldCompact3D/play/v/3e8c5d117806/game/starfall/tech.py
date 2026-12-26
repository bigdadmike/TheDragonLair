"""tech.py - THE TECH TREE (Doc SF-36; owner 13:42 "a tech tree added for research for your ship tech and upgrades, as
well as your base tech"; Gandor GM-DESIGN section 3, every number his, data\\tech.json).
Research STARTS at a research world's office (Orrery, Pale, Lanternfall, or what a new Tail calls them): you pay there,
and the days run while you fly. One project at a time. A ship node is fitted at the next yard or hub; an outpost node
is at your outpost; a trade node is yours at once. Computers (the captain's, or a scientist's) and a scholar's rank
make it faster, never below half. Nodes marked Later are shown and cannot be started yet (futures, a second outpost,
the Trading House)."""
from . import core, sector, trade


def data():
    return core.by_file('tech.json')


def nodes():
    return data()['Nodes']


def node(nid):
    return next(n for n in nodes() if n['Id'] == nid)


def book(state):
    t = state.setdefault('Tech', {})
    t.setdefault('Done', [])
    t.setdefault('Fit', [])
    t.setdefault('Project', None)
    return t


def has(state, nid):
    t = state.get('Tech') or {}
    return nid in t.get('Done', []) and nid not in t.get('Fit', [])


def done(state, nid):
    return nid in (state.get('Tech') or {}).get('Done', [])


def here_ok(state, system, n=None):
    if not system.get('Pattern') or system.get('Type') not in data()['Where'] and system['Name'] != 'Orrery':
        return False
    return not (n and n['Id'] in data()['OrreryOnly'] and system['Name'] != 'Orrery')


def days(state, n):
    """Gandor 3.2: Computers -10% a level (the best aboard), a scientist -20% more, scholar rank 3+ halves; floor half."""
    d = data()
    best = trade.best(state, 'Computers')
    pct = 100 - d['ComputersPerLevel'] * max(0, core.rank(best, 'Computers'))
    if any(c['Role'] == 'Scientist' for c in state['Ship']['Crew']):
        pct -= d['ScientistPct']
    pc = state['Pc']
    if pc.get('Career') == 'scholar' and pc.get('Rank', 0) >= d['ScholarRank']:
        pct = min(pct, 50)
    return max(n['Days'] * d['Floor'] // 100, n['Days'] * max(pct, d['Floor']) // 100)


def can_start(state, n):
    t = book(state)
    if t['Project'] or done(state, n['Id']) or n.get('Later'):
        return False
    if n.get('Needs') and not done(state, n['Needs']):
        return False
    if n['Tier'] > 1 and not any(m['Branch'] == n['Branch'] and m['Tier'] == n['Tier'] - 1 and done(state, m['Id']) for m in nodes()):
        return False
    return state['Marks'] >= n['Cost']


def options(state, system):
    o = []
    for n in nodes():
        if can_start(state, n) and here_ok(state, system, n):
            o.append(('Start %s: %s; %d days. (%s)' % (n['Name'].lower(), n['Does'].rstrip('.'), days(state, n), core.mk(n['Cost'])), 'tech:start:' + n['Id']))
    return o + [('Back to the ship.', 'sub:')]


def lines(state, system):
    t = book(state)
    out = ['THE RESEARCH OFFICE. One project at a time; you pay here, and the days run while you fly.' if here_ok(state, system)
           else 'YOUR RESEARCH. Projects start at a research world\'s office (Orrery, Pale and the Sarai research depot).']
    if t['Project']:
        p = t['Project']
        out.append('  Under way: %s, ready on day %d.' % (node(p['Id'])['Name'], p['Ready']))
    for b in ('ship', 'outpost', 'trade'):
        out += ['', b.upper() + ':']
        for n in [n for n in nodes() if n['Branch'] == b]:
            mark = 'DONE' if has(state, n['Id']) else ('TO FIT at a yard or hub' if n['Id'] in t['Fit'] else
                                                      ('under way' if t['Project'] and t['Project']['Id'] == n['Id'] else ('not built yet' if n.get('Later') else '')))
            out.append('  T%d %-20s %8s mk %3d days  %s%s' % (n['Tier'], n['Name'], '{:,}'.format(n['Cost']), days(state, n), n['Does'],
                                                              ('  [%s]' % mark) if mark else ''))
    return out


def start(state, nid, system):
    n = node(nid)
    if not (can_start(state, n) and here_ok(state, system, n)):
        return
    state['Marks'] -= n['Cost']
    book(state)['Project'] = {'Id': nid, 'Ready': state['Day'] + days(state, n)}
    state['Out'].append('Research begins: %s. %s. Ready on day %d.' % (n['Name'], core.mk(n['Cost']), state['Day'] + days(state, n)))


def tick(state):
    """Called as days pass: a project done is yours (ship nodes wait to be fitted)."""
    t = state.get('Tech')
    if not t or not t.get('Project') or state['Day'] < t['Project']['Ready']:
        return
    nid = t['Project']['Id']
    t['Project'] = None
    t['Done'].append(nid)
    n = node(nid)
    from . import captlog
    captlog.note(state, 'Research done: %s.' % n['Name'])
    if n['Branch'] == 'ship':
        t['Fit'].append(nid)
        state['Out'].append('%s> The research is done: %s. It is fitted at the next yard or hub.' % (state['Ship']['Name'], n['Name']))
    else:
        state['Out'].append('%s> The research is done: %s.' % (state['Ship']['Name'], n['Name']))


def fit(state, system):
    """At a yard or hub, research waiting to be fitted goes into the ship."""
    t = state.get('Tech')
    if not t or not t.get('Fit') or not (system.get('Yard') or system.get('Seat')):
        return
    from . import ship as shipmod
    sh = state['Ship']
    h = shipmod.hull(sh['Hull'])
    for nid in list(t['Fit']):
        if nid == 'racks':
            sh['Holds'] += 1
        elif nid == 'racks2':
            sh['Holds'] += 2
        elif nid == 'drive':
            sh['Span'] = min(h['SpanMax'], sh['Span'] + 1)
        elif nid == 'drill':                                # Gandor 18:20 1: the drill and refinery take a lot of the hold
            sh['Holds'] = max(1, sh['Holds'] - 1)
            state['Out'].append('The drill and refinery are in. They take a lot of the hold and make a noise Prew calls music.')
        elif nid == 'lattice':
            sh['Shield'] = min(h['ShieldMax'] + 1, sh['Shield'] + 1)
            sh['Soak'] = shipmod.soak_of(min(sh['Shield'], max(int(k) for k in shipmod.files()['Fight']['shield_soak_by_generator'])))
        t['Fit'].remove(nid)
        state['Out'].append('The yard fits the %s.' % node(nid)['Name'].lower())


def refit_hull(state):
    """A new hull keeps what research put in the ship (racks, drive, lattice are refitted at once)."""
    t = state.get('Tech')
    if t:
        t['Fit'] = sorted(set(t['Fit']) | {n for n in t['Done'] if n in ('racks', 'racks2', 'drive', 'lattice', 'drill')})
