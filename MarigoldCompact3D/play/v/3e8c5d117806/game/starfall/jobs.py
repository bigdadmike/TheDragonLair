"""jobs.py - THE ENDLESS BOARD (Doc SF-37; owner 14:16 "endless jobs out there ... a generator to keep it fresh";
Gandor GM-DESIGN section 9). A job is VERB x OBJECT x PLACE x GIVER x COMPLICATION, drawn from the port's seed and the
day with its own dice (the game's stream is untouched). 3 to 6 a board (a hub 6, a depot 3), redrawn daily; a port
never shows a job it showed in the last 28 days. Pay is Gandor 9.3: a good trader's day (950) for each day of the trip
there and back, x1.5 at danger 3+, x2 for illegal work, x1.25 when the complication is shown. One job in three shows
its complication; one in six hides one that turns on arrival.
v1 builds the verbs the engine can already carry (carry, deliver, fetch, run, smuggle, survey, rescue-by-passage);
escort and hunt stay on the commission board; salvage, find and settle wait for s7's sites. The words are Doc's
stand-ins until Shakespeare's templates and Dexter's data\\jobs.json.
PAY v2 (Gandor RULINGS 18:15 item 1, on Dexter's 18:10 measure: flat pay is +19% on a year's trade, 7 ships lost -> 3): a
FLAT price by verb, CARRY and DELIVER 1,000; FETCH, RUN and SURVEY 1,500; SMUGGLE 1,500 x2 (illegal) = 3,000; x1.5 at danger
3+. As Dexter measured it, there is no x1.25 for a shown complication any more (NetRunner's reading; Gandor to confirm).
OFF HER WAY (Gandor 19:00 (3)): a job ONE span from where she takes it is on her way. Past that, the flat price plus 950
a day for each span past the first: NetRunner reads it as 7 days a span, 6,650 a span (Gandor to confirm)."""
import random

from . import core, sector, trade

PER_DAY = 950
PRICE = {'carry': 1000, 'deliver': 1000, 'fetch': 1500, 'run': 1500, 'survey': 1500, 'smuggle': 1500}     # Gandor 18:15 1
MAX_HELD = 3
SIZE = {'hub': 6, 'market': 5, 'yard': 4, 'haven': 4, 'foundry': 4, 'mine': 3, 'farm': 4, 'depot': 3}

VERBS = {
    'carry':   {'Hold': (1, 3), 'Objects': ['crates of {good}', 'a consignment of {good}', 'seed stock', 'a pump assembly', 'a family\'s furniture'],
                'Line': '{giver} needs {object} carried to {place}.'},
    'deliver': {'Hold': (0, 0), 'Objects': ['a sealed letter', 'a court summons', 'a wedding ring', 'a ledger', 'a box of medicine'],
                'Line': '{giver} needs {object} put into the right hands at {place}.'},
    'fetch':   {'Hold': (1, 2), 'Objects': ['a crate left on the dock', 'a spare drive coil', 'a dead man\'s effects', 'an order of {good}'],
                'Line': '{giver} needs {object} fetched from {place} and brought back here.'},
    'run':     {'Hold': (0, 0), 'Objects': ['a passenger who will not give a name', 'a doctor on call', 'a runaway apprentice going home', 'a union organiser'],
                'Line': '{giver} needs {object} taken to {place}.'},
    'smuggle': {'Hold': (1, 1), 'Objects': ['a lot with no manifest', 'a crate that ticks', 'a sealed case of something cold'],
                'Line': '{giver} needs {object} got past customs at {place}. No questions.', 'Illegal': True},
    'survey':  {'Hold': (0, 0), 'Objects': ['a reading of the belt', 'a count of the lights', 'a plot of the lanes'],
                'Line': '{giver} needs {object} taken at {place} and brought back.', 'Skill': 'Sensors'},
}
GIVERS = ['a harbour clerk', 'a widow in good black', 'the Combine\'s agent', 'a nervous broker', 'a Charter pensioner', 'a farmer\'s co-op',
          'a man with soft hands', 'a ship\'s chandler', 'a schoolteacher', 'the port surgeon', 'a priest of the Long', 'a dockers\' steward']
COMPLICATIONS = [
    ('none', None),
    ('deadline', 'It must be there inside {days} days.'),
    ('customs', 'Customs at the far end are known to be thorough.'),
    ('pirates', 'Somebody has told the wrong people about it.'),
    ('fake', 'The goods may not be what the manifest says.'),
    ('dead', 'The one it is for has not answered in a while.'),
    ('test', 'The giver is watching how you do it.'),
]


def _rand(state, system, day, salt=0):
    return random.Random('%s:%s:%d:%d' % (state.get('Seed', 0), system['Id'], day, salt))


def _targets(state, system, r):
    span = state['Ship']['Span']
    near = sorted(sector.reach(state, max(1, span)).items())
    return [i for i, n in near if i != system['Id']]


def _make(state, system, day, k):
    r = _rand(state, system, day, k)
    verb = r.choice(sorted(VERBS))
    v = VERBS[verb]
    places = _targets(state, system, r)
    if not places:
        return None
    if verb in ('carry', 'deliver', 'run', 'smuggle'):
        places = [p for p in places if sector.get(state, p)['Pattern']] or places
    if verb == 'survey':
        places = [p for p in places if not sector.get(state, p)['Pattern']] or places
    place = r.choice(places)
    dest = sector.get(state, place)
    good = r.choice(trade.GOODS)
    obj = r.choice(v['Objects']).replace('{good}', trade.name(good).lower())
    lots = r.randint(*v['Hold'])
    comp, cline = COMPLICATIONS[0] if r.random() < 0.35 else r.choice(COMPLICATIONS[1:])
    if comp == 'customs' and (not dest['Pattern'] or verb == 'survey'):     # SF-84 4: a survey brings back a reading, nothing to search
        comp, cline = COMPLICATIONS[0]
    shown = comp == 'none' or r.random() < 0.5
    pay = PRICE.get(verb, 1500)                                  # Gandor 18:15 1: flat, by the verb
    if dest['Danger'] >= 3:
        pay = pay * 3 // 2
    if v.get('Illegal'):
        pay *= 2
    extra = max(0, sector.distance(state, system['Id'], place) - 1)  # Gandor 19:00 (3): past one span is off her way
    pay += PER_DAY * 7 * extra                                   # 950 a day for each span past the first (a span is 7 days), not multiplied
    # Shakespeare 12-07 19:21 BAD 11: a fetch from one span off, "inside 11 days", is fourteen days of flying. The time
    # is now the trip (7 days a span; there AND back for a fetch or a survey) plus what it was over one span one way:
    # 2 to 5 days to spare on a deadline, 11 to 21 otherwise. A one-span carry is what it was. (NetRunner; Gandor to confirm.)
    trip = 7 * max(1, sector.distance(state, system['Id'], place)) * (2 if verb in ('fetch', 'survey') else 1)
    days = trip - 7 + (r.randint(9, 12) if comp == 'deadline' else r.randint(18, 28))
    key = '%s|%s|%s|%s' % (verb, obj, place, comp)
    return {'Key': key, 'Verb': verb, 'Object': obj, 'Place': place, 'From': system['Id'], 'Giver': r.choice(GIVERS), 'Lots': lots,
            'Comp': comp, 'Shown': shown, 'CompLine': (cline or '').replace('{days}', str(days)), 'Pay': (pay // 50) * 50,
            'Due': day + days, 'Phase': 'out'}


def board(state, system):
    """Today's jobs here: 3-6, never one this port showed in the last 28 days."""
    if not system.get('Pattern'):
        return []
    day = state['Day']
    cache = state.setdefault('Boards', {})
    got = cache.get(system['Id'])
    if got and got['Day'] == day:
        return got['Jobs']
    seen = state.setdefault('BoardSeen', {}).setdefault(system['Id'], {})
    for k in [k for k, d in seen.items() if day - d >= 28]:
        del seen[k]
    want = SIZE.get(system['Pattern'], 4)
    jobs, k = [], 0
    while len(jobs) < want and k < 40:
        j = _make(state, system, day, k)
        k += 1
        if j and j['Key'] not in seen and all(j['Key'] != x['Key'] and (j['Verb'], j['Place']) != (x['Verb'], x['Place']) for x in jobs):   # Gandor 18:18: no two of one verb to one port
            jobs.append(j)
    for j in jobs:
        seen[j['Key']] = day
    held = {g['Key'] for g in state.get('Gigs', [])}
    jobs = [j for j in jobs if j['Key'] not in held]
    cache.clear()
    cache[system['Id']] = {'Day': day, 'Jobs': jobs}
    return jobs


def describe(state, j):
    v = VERBS[j['Verb']]
    s = v['Line'].format(giver=j['Giver'][:1].upper() + j['Giver'][1:], object=j['Object'], place=sector.get(state, j['Place'])['Name'])
    if j['Shown'] and j['CompLine']:
        s += ' ' + j['CompLine']
    if j['Lots']:
        s += ' (%d lot%s of hold)' % (j['Lots'], '' if j['Lots'] == 1 else 's')
    return s + ' %s, by day %d.' % (core.mk(j['Pay']), j['Due'])


def lines(state, system):
    out = ['THE JOB BOARD. Chalk, pins and paper, and somebody always standing in front of it.', '']
    jobs = board(state, system)
    for i, j in enumerate(jobs):
        out.append('  %d. %s' % (i + 1, describe(state, j)))
    if not jobs:
        out.append('  Nothing today.')
    gigs = state.get('Gigs', [])
    if gigs:
        out += ['', 'YOUR JOBS:'] + ['  %s' % describe(state, g) + (' (bring it back here: %s)' % sector.get(state, g['From'])['Name'] if g['Phase'] == 'back' else '')
                                   for g in gigs]
    return out


def options(state, system):
    o = []
    if len(state.get('Gigs', [])) < MAX_HELD:
        for i, j in enumerate(board(state, system)):
            if j['Lots'] <= trade.free_holds(state):
                o.append(('Take job %d: %s to %s. (%s)' % (i + 1, j['Verb'], sector.get(state, j['Place'])['Name'], core.mk(j['Pay'])), 'job:take:%d' % i))
    return o + [('Back to the ship.', 'sub:')]


def take(state, i):
    jobs = board(state, sector.here(state))
    if not 0 <= i < len(jobs) or len(state.get('Gigs', [])) >= MAX_HELD or jobs[i]['Lots'] > trade.free_holds(state):
        return
    j = jobs.pop(i)
    state.setdefault('Gigs', []).append(j)
    if j['Verb'] != 'fetch':
        state['Ship']['Sealed'] = state['Ship'].get('Sealed', 0) + j['Lots']      # the hold room it takes, as a sealed lot
    state['Out'].append('You take it: %s' % describe(state, j))


def _finish(state, g, paid):
    state['Gigs'].remove(g)
    if g['Verb'] != 'fetch' or g['Phase'] == 'back':
        state['Ship']['Sealed'] = max(0, state['Ship'].get('Sealed', 0) - g['Lots'])
    from . import captlog
    captlog.note(state, 'Job %s: %s%s.' % ('done' if paid else 'lost', g['Object'], (', ' + core.mk(paid)) if paid else ''))
    from . import life                                        # a life so far: the first job done; every job lost
    if paid:
        life.once(state, 'first-job', 'Did a first job off a board: %s.' % g['Object'])
    else:
        life.add(state, 'Took a job and did not do it: %s.' % g['Object'])
    if paid:
        state['Marks'] += paid
        from . import selwood
        selwood.earned(state, paid)
        state['Stats']['Gigs'] = state['Stats'].get('Gigs', 0) + 1


def on_land(state):
    """At a port (or on station): jobs that end here pay, or turn."""
    out, here = state['Out'], sector.here(state)
    for g in list(state.get('Gigs', [])):
        late = state['Day'] > g['Due']
        if g['Phase'] == 'back' and g['From'] == here['Id']:
            pay = g['Pay'] // 2 if late else g['Pay']
            _finish(state, g, pay)
            out.append('  Job done: %s brought back. %s%s.' % (g['Object'], core.mk(pay), ' (late: half)' if late else ''))
            continue
        if g['Place'] != here['Id'] or g['Phase'] != 'out':
            continue
        if g['Verb'] in ('fetch', 'survey'):
            if g['Verb'] == 'fetch' and trade.free_holds(state) < g['Lots']:     # NetRunner (s13 soak): no room, it waits here
                out.append('  %s waits here: no room in the hold for %d lot%s. Clear room and land again.' % (
                    g['Object'][:1].upper() + g['Object'][1:], g['Lots'], '' if g['Lots'] == 1 else 's'))
                continue
            if g['Verb'] == 'survey' and not core.check(state, 'Sensors', 12, 'the survey', who=trade.best(state, 'Sensors')):
                out.append('  The readings will not settle. Try again on another visit.')
                continue
            g['Phase'] = 'back'
            if g['Verb'] == 'fetch':
                state['Ship']['Sealed'] = state['Ship'].get('Sealed', 0) + g['Lots']
            out.append('  %s aboard. Now back to %s.' % (g['Object'][:1].upper() + g['Object'][1:], sector.get(state, g['From'])['Name']))
            continue
        pay = g['Pay'] // 2 if late else g['Pay']
        note = ''
        if g['Comp'] == 'customs' or g['Verb'] == 'smuggle':
            if here['Law'] >= 2 and not core.check(state, 'Deceive', 10 + here['Law'], 'the customs shed', who=trade.best(state, 'Deceive')):
                _finish(state, g, 0)
                state['Marks'] -= 1000 * here['Law']
                out.append('  Customs open it. The job is lost, and the fine is %s.' % core.mk(1000 * here['Law']))
                continue
        if g['Comp'] == 'fake' and not core.check(state, 'Broker', 12, 'checking the goods before you hand them over', who=trade.best(state, 'Broker')):
            pay //= 2
            note = ' The goods were not what the manifest said; the client pays half.'
        if g['Comp'] == 'dead':
            note = ' The one it was for died last month. The family pays, and asks you to stay for the wake.'
        if g['Comp'] == 'test':
            pay = pay * 5 // 4 if not late else pay
            note = ' It was a test, and you passed it.' if not late else ''
        _finish(state, g, pay)
        out.append('  Job done at %s: %s. %s%s.%s' % (here['Name'], g['Object'], core.mk(pay), ' (late: half)' if late else '', note))


def on_arrive_danger(state, dest):
    """'Pirates were told': a job with that complication makes the arrival rougher (+3 on the arrival roll)."""
    return 3 if any(g['Comp'] == 'pirates' and g['Place'] == dest['Id'] and g['Phase'] == 'out' for g in state.get('Gigs', [])) else 0
