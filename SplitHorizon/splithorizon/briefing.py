"""briefing.py - what a job means for you before you take it (owner 2026-11-25 14:19: "jobs need a detail window, and
impact / risk to player ie rep, heat, etc... Faction issuing the job, or if city, like working at the repair shop
would get city rep not faction"). Pure reading: nothing here changes the game.

Who pays: a job hits a target faction; the client is the target's rival (the one who wants it hit). A story job
comes through Marrow, a module's encounter through its own people. A done job: the target -4 a tier, the client
+2 a tier. Work at Auntie Fen's counter is the city's work: City rep, no faction.
"""
from . import crew, economy, factions, jobs, journal


def faction_name(content, faction_id):
    return next((str(f['Name']) for f in content['Factions'] if str(f['Id']) == str(faction_id)), str(faction_id or 'nobody'))


def client_of(job):
    """The faction that pays for the job: the target's rival. '' when there is none."""
    return factions.rival_of(str(job.get('Faction', ''))) if job.get('Faction') else ''


def _ice(content, job):
    out = []
    for node in job.get('Nodes', []):
        ice = next((i for i in content['Ice'] if i['Id'] == node.get('IceId')), None)
        if ice is not None:
            out.append(ice)
    return out


def risk_word(score):
    return 'low' if score <= 2 else ('moderate' if score <= 4 else ('high' if score <= 6 else 'very high'))


DIFFICULTY_WORDS = ('easy', 'fair', 'hard', 'brutal')


def _route(job):
    """The shortest way from the entry to the objective in a job's map, as node records (entry first). [] if none."""
    nodes = {str(n['Id']): n for n in job.get('Nodes', [])}
    entry = str(job.get('Entry', 'n1'))
    goal = next((i for i, n in nodes.items() if n.get('Objective')), None)
    if entry not in nodes or goal is None:
        return []
    near = {}
    for link in job.get('Links', []):
        a, b = str(link['A']), str(link['B'])
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    back, queue = {entry: None}, [entry]
    for here in queue:
        for nxt in near.get(here, []):
            if nxt not in back:
                back[nxt] = here
                queue.append(nxt)
    if goal not in back:
        return []
    out, at = [], goal
    while at is not None:
        out.append(nodes[at])
        at = back[at]
    return list(reversed(out))


def difficulty(game, job):
    """How hard the job is to finish (Kevin, 2026-11-25 17:09: "an indication of the job's complexity/difficulty other
    than just the pay"). Read off the job's map and your deck, never the dice:
      the shortest way in (links), the ICE on that way, the strongest of it against your best loaded breaker, and a
      rough trace bill (a tick a link, about 4 to open each ICE, 3 to escalate and 4 to copy the objective) against
      the trace you go in with. {'Word', 'Links', 'Ice', 'Strongest', 'Breaker', 'Trace', 'TraceMax', 'Line'}
    or None for a job with no map (a talking job)."""
    state, content = game['State'], game['Content']
    route = _route(job)
    if not route:
        return None
    catalog = {str(i['Id']): i for i in content['Ice']}
    ice = [catalog[str(n['IceId'])] for n in route if n.get('IceId') and str(n['IceId']) in catalog]
    strongest = max((int(i.get('Strength', 0)) for i in ice), default=0)
    programs = {str(p['Id']): p for p in content['Programs']}
    breakers = [programs[p] for p in state['Deck']['Loaded'] if p in programs and programs[p]['Category'] == 'Breaker']
    if not breakers:
        breakers = [programs[p] for p in state['Deck']['Owned'] if p in programs and programs[p]['Category'] == 'Breaker']
    best = max((int(p.get('Strength', 0)) for p in breakers), default=0)
    links = len(route) - 1
    sentries = sum(1 for i in ice if i['Type'] == 'Sentry')
    bill = links + 4 * len(ice) + 3 + 4 + 2 * sentries          # sentries raise the alarm, and alarm makes every action dearer
    trace_max = 40 + int(state['Deck'].get('TraceBonus', 0))
    if 'Encounter' in job and int(job.get('TraceMax', 0) or 0) > 0:
        trace_max = int(job['TraceMax']) + int(state['Deck'].get('TraceBonus', 0))
    share = bill / float(max(1, trace_max))
    step = 0 if share <= 0.5 else 1 if share <= 0.7 else 2 if share <= 0.9 else 3
    if ice and best < strongest:
        step += 1                                               # your breaker is weaker than the worst of it
    if ice and (best == 0 or strongest >= best + 3):
        step += 1                                               # a long way weaker, or nothing to break with
    word = DIFFICULTY_WORDS[min(3, step)]
    parts = ['%d link%s in' % (links, '' if links == 1 else 's'), '%d ICE on the way' % len(ice)]
    if ice:
        parts.append('strongest %d vs your breaker %d' % (strongest, best) if best else 'strongest %d, and you have no breaker' % strongest)
    parts.append('about %d of your %d trace' % (bill, trace_max))
    return {'Word': word, 'Links': links, 'Ice': len(ice), 'Strongest': strongest, 'Breaker': best, 'Trace': bill, 'TraceMax': trace_max,
            'Line': '%s: %s' % (word, ', '.join(parts))}


def details(game, job):
    """{'Title', 'Lines': [(label, text)], 'Risk': word, 'Short': one line for a hover}."""
    state, content = game['State'], game['Content']
    tier = int(job.get('Tier', 1))
    target = str(job.get('Faction', ''))
    client = client_of(job)
    story = not job.get('Generated') and 'Encounter' not in job
    lines = []
    if 'Encounter' in job:
        lines.append(('Issued by', 'a side campaign (%s)' % job.get('Module', 'module')))
    elif story:
        lines.append(('Issued by', 'Marrow, your fixer (a story job); the money is %s\'s' % faction_name(content, client) if client else 'Marrow, your fixer (a story job)'))
    else:
        lines.append(('Issued by', '%s, through the board' % faction_name(content, client) if client else 'an anonymous client'))
    if target:
        lines.append(('Target', '%s (now %+d, %s)' % (faction_name(content, target), int(state['Standing'].get(target, 0)), factions.rank_name(int(state['Standing'].get(target, 0))) or 'Unknown')))
    lines.append(('The job', str(job.get('Brief', ''))))
    hard = difficulty(game, job)
    if hard is not None:
        lines.append(('Difficulty', hard['Line']))
    base = int(job.get('Payout', 0))
    from . import contracts
    pay = economy.perform_pay(state, content, jobs.pay_for(state, content, job, contracts.pay(state, content, job, base))) if base else 0
    clean = economy.data(content).get('Clean') or {}
    loot = sum(int(n.get('Loot', 0)) for n in job.get('Nodes', []))
    money = '%d (board %d, with your negotiation and satisfaction)' % (pay, base) if pay != base else '%d' % pay
    if clean:
        money += '; +%d%% if the alarm stays at 0, -%d%% if it reaches %d' % (int(clean.get('BonusPct', 15)), int(clean.get('DirtyPct', 15)), int(clean.get('DirtyAlarm', 8)))
    lines.append(('Pay', money))
    if loot:
        lines.append(('Data on the side', 'about %d for Kessel, if you copy it' % loot))
    wages = sum(int((crew.member_record(content, m) or {}).get('Wage', 0)) for m in crew.ensure(state)['Seated'])
    if wages:
        lines.append(('Crew wages', '%d, paid when you go in' % wages))
    standing = []
    if target:
        standing.append('%s %d' % (faction_name(content, target), -4 * tier))
    if client:
        standing.append('%s +%d' % (faction_name(content, client), 2 * tier))
    if standing:
        lines.append(('Standing if done', ', '.join(standing)))
    lines.append(('Reputation if done', 'street +%d, reliability +3; out early: reliability -2; traced: reliability -5' % (5 * tier)))
    lines.append(('Experience', '%d if done' % (60 * tier)))
    extra = economy.prep_days(content, job)
    lines.append(('Time', 'tonight%s' % (' and %d more day(s) casing it' % extra if extra else '')))
    ice = _ice(content, job)
    score = tier + (1 if any(i['Type'] in ('Black', 'Attack') for i in ice) else 0)
    if ice:
        kinds = {}
        for i in ice:
            kinds[i['Type']] = max(kinds.get(i['Type'], 0), int(i.get('Strength', 0)))
        lines.append(('ICE', '%d node(s) guarded: %s' % (len(ice), ', '.join('%s %d' % (k, v) for k, v in sorted(kinds.items())))))
    else:
        lines.append(('ICE', 'none known'))
    heat = ['about 1 heat for every 3 alarm', 'traced: heat +4']
    act = int(state['Act'])
    hunter = (content.get('Crew') or {}).get('Hunter') or {}
    if hunter and act >= int(hunter.get('Act', 99)):
        heat.append('alarm %d brings a hunter' % int(hunter.get('Alarm', 5)))
        score += 1
    rival = (content.get('Crew') or {}).get('RivalRun') or {}
    if rival and act >= int(rival.get('Act', 99)):
        heat.append('a rival may race you (%d in 10)' % int(rival.get('OutOfTen', 0)))
    meat = (content.get('Crew') or {}).get('Meatside') or {}
    if meat and act >= int(meat.get('Act', 99)):
        heat.append('someone may come up the stairs (%d in 10)' % int(meat.get('OutOfTen', 0)))
        score += 1
    lines.append(('Risks', '; '.join(heat)))
    obstacle = crew.obstacle(state, content, job)
    if obstacle:
        lines.append(('On the street', '%s (click the job for the ways past it)' % obstacle.get('Tag', obstacle.get('Text', ''))))
        score += 1
    if int(tier) >= 3 and 'imp-jack' not in state['Implants'] and job.get('Jackless') is not True:
        lines.append(('Needs', 'a broadband jack (implants). You cannot take this yet.'))
    if int(state['Heat']) >= 10:
        score += 1
    from . import crew as crew_module, party            # SH2: who plays what on this job
    if job.get('Parts'):
        from . import crewjobs
        lines.append(('The crew', crewjobs.plan_text(state, content, job) + '.'))
        if job.get('Spotlight'):
            lines.append(('Spotlight', 'the %s is yours to play.' % {'talk': 'desk', 'fight': 'floor', 'getaway': 'van', 'run': 'net', 'ward': 'ward'}.get(job['Spotlight'], job['Spotlight'])))
    else:
        decker = party.holder(state, content, 'decker')
        if decker is not None and not decker['You']:
            lines.append(('The net', '%s runs it%s.' % (decker['Name'], ' (freelance, 40%% of the pay)' if decker.get('Freelance') else ' (her bot; click her face to play it)')))
        kind = crew_module.obstacle(state, content, job)
        mine = {'gun': 'fight', 'mage': 'ward', 'face': 'talk', 'rigger': 'drone'}.get(party.primary(state))
        if kind is not None and mine in [w['Id'] for w in crew_module.obstacle_ways(state, content, job)]:
            lines.append(('Your part', {'gun': 'the floor', 'mage': 'the ward', 'face': 'the desk', 'rigger': 'a drone on it'}[party.primary(state)] + ' (%s).' % kind['Tag']))
        if party.cased(state, job):
            lines.append(('Legwork', 'cased: trace limit +%d, the desk friendlier.' % party.LEGWORK_TRACE))
    word = risk_word(score)
    lines.append(('Overall risk', word))
    title = '%s (tier %d%s)' % (job.get('Name', 'job'), tier, ', story' if story else '')
    short = '%s. Pays %d. Client: %s.%s Risk %s. %s' % (job.get('Name', ''), pay, faction_name(content, client) if client else 'Marrow' if story else 'unknown',
                                                      ' Difficulty %s (about %d of %d trace).' % (hard['Word'], hard['Trace'], hard['TraceMax']) if hard else '',
                                                      word, 'Takes %d more day(s).' % extra if extra else 'One night.')
    who = ('Marrow' if story else (faction_name(content, client) if client else ('a side campaign' if 'Encounter' in job else 'anonymous')))
    return {'Title': title, 'Lines': lines, 'Risk': word, 'Short': short, 'Difficulty': hard['Word'] if hard else '', 'Pay': pay, 'Client': who,
            'Story': story, 'Tier': tier}


def text(game, job, number=None):
    model = details(game, job)
    head = ('JOB %d: ' % number if number else 'JOB: ') + model['Title']
    return [head] + ['  %-19s %s' % (label + ':', words) for label, words in model['Lines']]


def client_paid(state, content, job):
    """A job done: the client remembers (+2 a tier). Returns lines."""
    client = client_of(job)
    if not client or client not in state['Standing']:
        return []
    moved = journal.add_standing_direct(state, client, 2 * int(job.get('Tier', 1)), 'you did their job: ' + str(job.get('Name', '')))
    return ['%s noted the job. Standing %+d.' % (faction_name(content, client), moved)] if moved else []


def city_rep(state, amount, why):
    rep = state['Rep']
    rep['City'] = int(rep.get('City', 0)) + int(amount)
    return int(rep['City'])
