"""crew.py - roadmap phase 1 (owner approved 2026-11-25 10:21): the crew, the mages and the ley under the city.

The magic is buried (the owner's default, 2026-11-24): the corps hid it, and the runner finds it. From act 2 a scan can
find "a signal under it that is not code" on a node that sits on a ley crossing; the first time sets the flag
ley-seen, and from then (or from act 3 regardless) mages will work with you. A mage rides along on a job and acts
from the street while you are in the net: read the ley, lay a quiet ward, call a spirit, mend the deck, or burn a
crossing to drop the ICE on top of it, which kills the crossing for good. Every spell costs burnout; at the top
the mage drops for the rest of the job and spends days in the clinic.

The ley is NOT drawn from the game's random stream: it comes from a hash of the seed, the system and the node, so
a seeded game plays the same with or without this module (the campaign tests depend on that).

All numbers and words are in data/crew.json. Plain Python, no tkinter.
"""
import zlib

from . import dice, journal, run as run_module, system

SPELL_ORDER = ('look', 'ward', 'call', 'mend', 'burn')


def data(content):
    return content.get('Crew') or {'Members': [], 'Spells': [], 'Seats': 0, 'Unlock': {}, 'HumAct': 99, 'BurnoutMax': 10,
                                   'RestBurnout': 3, 'ClinicDays': 2}


def ensure(state):
    """The crew part of a save (old saves gain it)."""
    crew = state.setdefault('Crew', {})
    crew.setdefault('Roster', [])
    crew.setdefault('Seated', [])
    crew.setdefault('Members', {})
    crew.setdefault('Burned', [])
    return crew


def member_record(content, member_id):
    return next((m for m in data(content)['Members'] if m['Id'] == member_id), None)


def spell(content, spell_id):
    return next((s for s in data(content)['Spells'] if s['Id'] == spell_id), None)


def unlocked(state, content):
    rule = data(content).get('Unlock', {})
    return rule.get('Flag', '') in state['Flags'] or int(state['Act']) >= int(rule.get('Act', 99))


def member_unlocked(state, content, record):
    """A member's own Unlock (a fixer is not magic: she only needs the act), else the crew's."""
    rule = record.get('Unlock')
    if rule:
        return int(state['Act']) >= int(rule.get('Act', 99)) or rule.get('Flag', '-') in state['Flags']
    return unlocked(state, content)


def candidates(state, content):
    """Who the runner can hire now: ready classes only, unlocked, not already on the roster."""
    roster = ensure(state)['Roster']
    return [m for m in data(content)['Members'] if m.get('Ready') and m['Id'] not in roster and member_unlocked(state, content, m)
            and ('%s-left' % m['Id']) not in state['Flags']]


def leavers(state, content):
    """A member who will not stay past a number of burned crossings leaves. Returns what they say."""
    crew, lines = ensure(state), []
    for member_id in list(crew['Roster']):
        record = member_record(content, member_id)
        limit = int(record.get('LeavesAtBurns', 0)) if record else 0
        if limit and len(crew['Burned']) >= limit:
            lines.extend(leave(state, content, member_id))
    return lines


def condition(state, member_id):
    cond = ensure(state)['Members'].setdefault(member_id, {'Burnout': 0, 'OutUntil': 0})
    cond.setdefault('Loyalty', 5)
    return cond


def leave(state, content, member_id):
    """A member walks out for good. Returns what they say."""
    crew, record = ensure(state), member_record(content, member_id)
    if member_id not in crew['Roster']:
        return []
    crew['Roster'].remove(member_id)
    if member_id in crew['Seated']:
        crew['Seated'].remove(member_id)
    state['Flags'] = list(state['Flags']) + ['%s-left' % member_id]
    return [(record or {}).get('Leaves') or '%s leaves your crew.' % (record or {}).get('Name', member_id)]


def feel(state, content, what, who=None):
    """Something happened that the crew has a view on (Wasteland pass 3). who: only these member ids, else the whole
    roster. Loyalty moves by each member's Likes; crossing 8 or 3 says a line; at 0 they leave."""
    rules = data(content).get('Loyalty') or {}
    top, lines = int(rules.get('Max', 10)), []
    for member_id in list(ensure(state)['Roster']):
        if who is not None and member_id not in who:
            continue
        record = member_record(content, member_id)
        change = int((record or {}).get('Likes', {}).get(what, 0))
        if not change:
            continue
        cond = condition(state, member_id)
        before = int(cond['Loyalty'])
        cond['Loyalty'] = max(0, min(top, before + change))
        says = (record or {}).get('Says', {})
        if cond['Loyalty'] == 0:
            lines.extend(leave(state, content, member_id))
        elif before < 8 <= cond['Loyalty'] and says.get('up'):
            lines.append(says['up'])
        elif before > 3 >= cond['Loyalty'] and says.get('down'):
            lines.append(says['down'])
    return lines


def available(state, member_id):
    return int(condition(state, member_id)['OutUntil']) <= int(state['Day'])


# ---------------------------------------------------------------- the ley

def ley_value(seed, system_id, node_id):
    """0 nothing, 1 a line, 2 a crossing. A hash, never the random stream."""
    roll = zlib.crc32(('%s:%s:%s' % (seed, system_id, node_id)).encode('utf-8')) % 10
    return 2 if roll == 9 else (1 if roll >= 6 else 0)


def lay_ley(state, content, live):
    """Puts the ley under a system's nodes when a run starts. From the hum act on, the objective sits on a
    crossing: whatever the corps keep, they keep it on top of the old power. Crossings burned before stay dead."""
    burned = set(ensure(state)['Burned'])
    hum = int(state['Act']) >= int(data(content).get('HumAct', 99))
    for node in live['Nodes']:
        value = ley_value(state['Rng']['Seed'], live.get('Id', live.get('Name', '')), node['Id'])
        if hum and node.get('Objective'):
            value = 2
        if '%s:%s' % (live.get('Id', live.get('Name', '')), node['Id']) in burned:
            value = 0
        node['Ley'] = value
    live['LeyKnown'] = False


def hum_lines(state, content, run, node_ids):
    """What a scan says about crossings, from the hum act on. The first one sets the flag ley-seen."""
    if int(state['Act']) < int(data(content).get('HumAct', 99)):
        return []
    lines = []
    for node_id in node_ids:
        node = system.node(run['System'], node_id)
        if int(node.get('Ley', 0)) == 2:
            lines.append('%s has a signal under it that is not code.' % node_id)
            if 'ley-seen' not in state['Flags']:
                state['Flags'] = list(state['Flags']) + ['ley-seen']
                lines.extend(data(content).get('HumFirst', []))
    return lines


# ---------------------------------------------------------------- the board: hire, seat, bench

def crew_text(state, content):
    crew = ensure(state)
    lines = ['CREW (%d of %d seats)' % (len(crew['Seated']), int(data(content)['Seats']))]
    if not crew['Roster']:
        lines.append('  Nobody yet. You work alone.')
    for member_id in crew['Roster']:
        record = member_record(content, member_id)
        if record is None:
            continue
        cond = condition(state, member_id)
        where = 'on the next job' if member_id in crew['Seated'] else 'on the bench'
        if not available(state, member_id):
            where = 'in the clinic until day %d' % int(cond['OutUntil'])
        what = ('%s mage' % record['School']) if record['School'] else str(record['Class']).capitalize()
        tired = (' Burnout %d of %d.' % (int(cond['Burnout']), int(data(content)['BurnoutMax']))) if record['School'] else ''
        lines.append('  %-6s %s. %s.%s Loyalty %d of 10. %s.' % (
            record['Name'], what, ('%d cr a job' % int(record['Wage'])) if int(record['Wage']) else 'a cut of the pay', tired, int(cond['Loyalty']), where[0].upper() + where[1:]))
    hires = candidates(state, content)
    if hires:
        lines.append('Will work with you:')
        for record in hires:
            lines.append('  %s (hire %s)' % (record['Line'], record['Id']))
    elif not crew['Roster']:
        lines.append('Nobody in the city will run with you yet.')
    return lines


def hire(state, content, member_id):
    member_id = str(member_id).lower()
    record = next((m for m in candidates(state, content) if m['Id'] == member_id or m['Name'].lower() == member_id), None)
    if record is None:
        return ['? nobody of that name will work with you. Type crew to see who will.']
    crew = ensure(state)
    crew['Roster'].append(record['Id'])
    condition(state, record['Id'])
    lines = ['%s joins your crew. %s.' % (record['Name'], ('%d cr for each job on the crew' % int(record['Wage'])) if int(record['Wage']) else 'She works for a cut of the pay')]
    lines.extend(seat(state, content, record['Id']))
    if record.get('Hired'):
        lines.append(record['Hired'])
    return lines


def seat(state, content, member_id):
    crew = ensure(state)
    record = member_record(content, str(member_id).lower())
    if record is None or record['Id'] not in crew['Roster']:
        return ['? not on your crew: %s' % member_id]
    if record['Id'] in crew['Seated']:
        return ['%s is already on the next job.' % record['Name']]
    if len(crew['Seated']) >= int(data(content)['Seats']):
        return ['! all %d seats are full. Bench someone first.' % int(data(content)['Seats'])]
    crew['Seated'].append(record['Id'])
    return ['%s rides on the next job.' % record['Name']]


def bench(state, content, member_id):
    crew = ensure(state)
    record = member_record(content, str(member_id).lower())
    if record is None or record['Id'] not in crew['Seated']:
        return ['? not on the next job: %s' % member_id]
    crew['Seated'].remove(record['Id'])
    return ['%s sits this one out.' % record['Name']]


def rest(state, content):
    """A day of rest takes burnout down: the crew's, and yours when you are the Mage (GEM-552)."""
    lines = []
    for member_id in list(ensure(state)['Roster']) + ['you']:
        cond = condition(state, member_id)
        if int(cond['Burnout']) > 0:
            cond['Burnout'] = max(0, int(cond['Burnout']) - int(data(content).get('RestBurnout', 3)))
    return lines


# ---------------------------------------------------------------- a job

def start_job(state, content, run):
    """The seated crew who are fit and paid ride along. Wages are paid as the job starts."""
    run['Crew'] = []
    lines = []
    for cls in ('Gun', 'Mage', 'Rigger'):                # SH2: you ride as your own role (no wage)
        you = _you_as(state, content, cls)
        if you is not None:
            run['Crew'].append({'Id': 'you', 'Name': you['Name'], 'Class': cls, 'Burns': False,
                                'Burnout': int(condition(state, 'you')['Burnout']), 'Down': False, 'You': True})
    for member_id in list(ensure(state)['Seated']):
        record = member_record(content, member_id)
        if record is None:
            continue
        if not available(state, member_id):
            lines.append('%s is still in the clinic.' % record['Name'])
            continue
        if record['Class'] == 'Fixer':
            continue                         # a fixer works the talking jobs, not the runs (her screen is phase 2)
        if int(state['Credits']) < int(record['Wage']):
            lines.append('! %s wants %d cr up front. You have %d. %s sits this one out.' % (record['Name'], int(record['Wage']), int(state['Credits']), record['Name']))
            lines.extend(feel(state, content, 'unpaid', [member_id]))
            continue
        from . import crewlife
        if int(record['Wage']):
            journal.add_credits(state, -int(record['Wage']), 'crew', '%s rode on the job' % record['Name'])
            crewlife.paid(state, content, member_id, int(record['Wage']))          # into their own wallet (owner 00:02)
        run['Crew'].append({'Id': member_id, 'Name': record['Name'], 'Class': record['Class'], 'Burns': bool(record.get('Burns')),
                            'Burnout': int(condition(state, member_id)['Burnout']), 'Down': False})
        lines.append('%s is on the street outside, %s.' % (record['Name'], '%d cr paid' % int(record['Wage']) if int(record['Wage']) else 'working for %s cut' % ('his' if record.get('Gender') == 'm' else 'her')))
    return lines


def _you_as(state, content, cls):
    """SH2 (Every Role Playable): the player character as a crew record when their primary role is this class (not
    the Decker: the run is always the player's own screen). None otherwise."""
    from . import party
    role = party.primary(state)
    if role == 'decker' or party.ROLE_CLASS[role] != cls:
        return None
    from . import chrome, crewlife
    rec = dict(party.you_record(state), Wage=0, Burns=False, Ready=True, School='')
    rec['Talk'] = 10 + 5 * max(0, chrome.attr_mod(state, content, 'PRESENCE'))
    rec['Talks'] = 'You do the talking: +{bonus} to the odds.'
    condition(state, 'you')
    return rec


def is_you(record):
    return bool(record) and record.get('Id') == 'you'


def fixer(state, content):
    """The first seated, fit Fixer, or None."""
    you = _you_as(state, content, 'Fixer')
    if you is not None:
        return you
    for member_id in ensure(state)['Seated']:
        record = member_record(content, member_id)
        if record is not None and record['Class'] == 'Fixer' and available(state, member_id):
            return record
    return None


def talk_approaches(state, content, tier):
    """How a talking job can be played: [{Id, Label, Bonus, Cost, HeatOnFail}]. Only what the runner can afford."""
    out = []
    for record in data(content).get('Talk', {}).get('Approaches', []):
        bonus, cost, label = int(record.get('Bonus', 0)), int(record.get('CostPerTier', 0)) * int(tier), record['Move']
        if record.get('Fixer'):
            who = fixer(state, content)
            if who is None:
                continue
            bonus, cost, label = int(who.get('Talk', 0)), int(who['Wage']), label.replace('{name}', who['Name'])
        if cost > int(state['Credits']):
            continue
        out.append({'Id': record['Id'], 'Label': label, 'Bonus': bonus, 'Cost': cost, 'HeatOnFail': int(record.get('HeatOnFail', 0)),
                    'Says': record.get('Says', '')})
    return out


def talk_bonus(state, content, approach_id, tier):
    """Pays for the approach and says it. Returns (bonus, heat on a failure, lines). Unknown or unaffordable: straight."""
    choice = next((a for a in talk_approaches(state, content, tier) if a['Id'] == approach_id), None)
    if choice is None:
        return 0, 0, []
    lines = []
    if choice['Cost'] > 0:
        why = '%s did the talking' % fixer(state, content)['Name'] if choice['Id'] == 'fixer' else 'a cut on a talking job'
        journal.add_credits(state, -choice['Cost'], 'crew' if choice['Id'] == 'fixer' else 'talk', why)
    if choice['Id'] == 'fixer':
        who = fixer(state, content)
        said = who.get('Talks') or '{name} does the talking.'
        lines.append(said.replace('{name}', who['Name']).replace('{wage}', str(int(who['Wage']))).replace('{bonus}', str(choice['Bonus'])))
    elif choice['Says']:
        lines.append(choice['Says'].replace('{cost}', str(choice['Cost'])))
    return choice['Bonus'], choice['HeatOnFail'], lines


def mage(run):
    """The first mage on the job who is still standing, or None."""
    return next((m for m in run.get('Crew', []) if m['Class'] == 'Mage' and not m['Down']), None)


def can_cast(run, content, spell_id, target=''):
    """'' when the spell can be cast now, else why not (plain words)."""
    who = mage(run)
    if who is None:
        return 'No mage is with you on this job.'
    record = spell(content, spell_id)
    if record is None:
        return 'No such spell.'
    live = run['System']
    if spell_id == 'look' and live.get('LeyKnown'):
        return '%s has already read the ley here.' % who['Name']
    if spell_id == 'ward' and int(run['Alarm']) == 0 and not run.get('Hunter') and not ((run.get('Meat') or {}).get('Stage', 0) and not run['Meat']['Held']):
        return 'The alarm is already quiet.'
    if spell_id == 'call' and all(n['Revealed'] for n in live['Nodes']):
        return 'The whole system is already known.'
    if spell_id == 'mend' and int(run['Integrity']) >= int(run['IntegrityMax']):
        return 'The deck is whole.'
    if spell_id == 'burn':
        if not (who['Burns'] or who.get('You')):          # Gandor 2026-12-22: a Mage you play may, and is asked once
            return 'refuses'
        if target not in [run['Position']] + system.neighbors(live, run['Position']):
            return 'Burn a crossing here or on a linked node.'
        node = system.node(live, target)
        if int(node.get('Ley', 0)) != 2:
            return '%s is not on a crossing.' % target
        if not run_module.ice_active(node['Ice']):
            return 'There is no ICE up on %s to drop.' % target
    return ''


def burnable(run, content):
    """Nodes in reach where a burn would drop ICE (only once the ley is read)."""
    live = run['System']
    who = mage(run)
    if who is None or not live.get('LeyKnown'):
        return []
    return [n for n in [run['Position']] + system.neighbors(live, run['Position']) if can_cast(run, content, 'burn', n) == '']


def alone(run):
    """Nobody but you is on the job."""
    return not any(m['Id'] != 'you' for m in run.get('Crew', []))


def burn_question(run, content):
    """What you are asked before you burn a crossing: a Mage who went in alone is not told about a crew (Shakespeare, GEM-709)."""
    words = data(content)['BurnWords']
    return words['ask_alone'] if alone(run) else words['ask']


def cast(state, content, run, spell_id, target='', sure=False):
    """Casts a spell. Returns the lines to print. Costs ticks like any action and burnout on the mage. sure: you, the Mage, were asked
    whether to burn the crossing, and said yes."""
    why = can_cast(run, content, spell_id, target)
    who = mage(run)
    if why == 'refuses':
        return [member_record(content, who['Id']).get('Refuses') or '%s will not do that.' % who['Name']]
    if why:
        return ['! %s' % why]
    record = spell(content, spell_id)
    own_burn = spell_id == 'burn' and bool(who.get('You'))
    if own_burn and not sure:
        w = data(content)['BurnWords']
        return ['! ' + burn_question(run, content), '  burn %s yes: %s. Anything else: %s.' % (target, w['yes'].lower(), w['no'].lower())]
    live = run['System']
    cost = run_module.action_cost(run, int(record.get('Ticks', 1)))
    run['Ticks'] += cost
    lines = [record['Text'].replace('{who}', who['Name']).replace('{system}', str(live.get('Name', 'the system'))).replace('{node}', target)]
    if own_burn:
        lines = [data(content)['BurnWords']['done']]
    if spell_id == 'look':
        live['LeyKnown'] = True
        if 'ley-seen' not in state['Flags']:
            state['Flags'] = list(state['Flags']) + ['ley-seen']
        for node in live['Nodes']:
            if int(node.get('Ley', 0)) > 0:
                lines.append('  %-4s %s' % (node['Id'], 'a crossing' if int(node['Ley']) == 2 else 'a ley line'))
        if not any(int(n.get('Ley', 0)) for n in live['Nodes']):
            lines.append('  Nothing. This one is only code.')
    elif spell_id == 'ward':
        run['Alarm'] = max(0, int(run['Alarm']) + int(record.get('Alarm', -2)))
    elif spell_id == 'call':
        for node in live['Nodes']:
            node['Revealed'] = True
            if node['Id'] not in run['Scanned']:
                run['Scanned'].append(node['Id'])
        objective = next((n['Id'] for n in live['Nodes'] if n['Objective']), '')
        if objective:
            lines.append('  The objective is on %s.' % objective)
    elif spell_id == 'mend':
        run['Integrity'] = min(int(run['IntegrityMax']), int(run['Integrity']) + int(record.get('Integrity', 2)))
    elif spell_id == 'burn':
        node = system.node(live, target)
        node['Ice']['Broken'] = True
        node['Ley'] = 0
        ensure(state)['Burned'].append('%s:%s' % (live.get('Id', live.get('Name', '')), target))
        if own_burn and not alone(run):
            lines.append(data(content)['BurnWords']['crew'])
        lines.extend(feel(state, content, 'burned'))
        lines.extend(leavers(state, content))
    who['Burnout'] = min(int(data(content)['BurnoutMax']), who['Burnout'] + int(record['Burnout']))
    lines.append('  %s: burnout %d of %d.' % (who['Name'], who['Burnout'], int(data(content)['BurnoutMax'])))
    if who['Burnout'] >= int(data(content)['BurnoutMax']):
        who['Down'] = True
        lines.append('  %s goes down in the street, and is out for the rest of this job.' % who['Name'])
    if run['Ticks'] >= run['TraceMax']:
        run['Ticks'] = run['TraceMax']
        run['Status'] = 'traced'
        lines.append('TRACE COMPLETE. Connection identified.')
    return lines


def end_job(state, content, run, success=False):
    """Burnout carries home. A mage who went down spends days in the clinic. A win is liked by who rode on it."""
    lines = []
    if success and run.get('Crew'):
        lines.extend(feel(state, content, 'won', [r['Id'] for r in run['Crew'] if r['Id'] != 'you']))
    from . import crewlife
    for rider in run.get('Crew', []):                    # they grow on the jobs they ride (owner 00:02)
        if rider['Id'] == 'you':
            continue                                     # SH2: you grow by your own levels
        lines.extend(crewlife.rode(state, content, rider['Id'], int(run['System'].get('Tier', 1)), bool(success)))
    if int(run.get('HeatAfter', 0)):
        journal.add_heat(state, int(run['HeatAfter']), 'they saw you on that job')
        lines.append('They got a good look at you on that job. Heat +%d.' % int(run['HeatAfter']))
    for rider in run.get('Crew', []):
        cond = condition(state, rider['Id'])
        cond['Burnout'] = int(rider['Burnout'])
        if rider['Down']:
            from . import perks
            cond['OutUntil'] = int(state['Day']) + max(1, int(data(content).get('ClinicDays', 2)) - perks.value(state, 'CrewHeal', content=content))
            cond['Burnout'] = max(0, int(rider['Burnout']) - int(data(content).get('RestBurnout', 3)))
            lines.append('%s is in the clinic until day %d.' % (rider['Name'], cond['OutUntil']))
    return lines


def spell_moves(run, content):
    """The YOUR MOVE lines for the mage on the job (moves.py adds them before Jack out)."""
    who = mage(run)
    if who is None:
        return []
    out = []
    for spell_id in SPELL_ORDER:
        record = spell(content, spell_id)
        if record is None:
            continue
        cost = run_module.action_cost(run, int(record.get('Ticks', 1)))
        if spell_id == 'burn':
            for node_id in burnable(run, content):
                label = '%s: %s (forever; burnout +%d, trace +%d)' % (who['Name'], record['Move'].replace('{node}', node_id), int(record['Burnout']), cost)
                out.append({'Label': label, 'Command': 'burn %s%s' % (node_id, ' yes' if who.get('You') else ''), 'Kind': 'spell',
                            'Confirm': burn_question(run, content) if who.get('You') else 'This kills the crossing under %s for good. The ICE drops. Burn it?' % node_id})
            continue
        if can_cast(run, content, spell_id) != '':
            continue
        out.append({'Label': '%s: %s (burnout +%d, trace +%d)' % (who['Name'], record['Move'], int(record['Burnout']), cost),
                    'Command': spell_id, 'Kind': 'spell', 'Confirm': ''})
    return out


# ---------------------------------------------------------------- obstacles: several ways past (Wasteland pass 1)

def obstacle(state, content, job):
    """What stands in the way on the street for this job today, or None. A hash, never the random stream."""
    rules = data(content).get('Obstacles') or {}
    if not rules or job.get('EncounterKind') in ('social', 'chase') or job.get('Parts'):
        return None                                       # a crew job's parts are its street (crewjobs.py)
    roll = zlib.crc32(('%s:%s:%s:street' % (state['Rng']['Seed'], job.get('Id', job.get('Name', '')), state['Day'])).encode('utf-8'))
    from . import party
    role = party.primary(state)
    if role in ('gun', 'mage', 'face') and rules.get('Kinds'):   # SH2 spotlight: every job has your part on the street
        kinds = rules['Kinds']
        want = {'gun': ['guard']}.get(role) or [k['Id'] for k in kinds]
        pick = [k for k in kinds if k['Id'] in want] or kinds
        return pick[(roll // 10) % len(pick)]
    if int(state['Act']) < int(rules.get('Act', 99)):
        return None
    if roll % 10 >= int(rules.get('OutOfTen', 0)):
        return None
    kinds = rules.get('Kinds') or []
    return kinds[(roll // 10) % len(kinds)] if kinds else None


def _seated(state, content, cls):
    you = _you_as(state, content, cls)
    if you is not None:
        return you                       # SH2: your primary role fills its own part (party.py)
    for member_id in ensure(state)['Seated']:
        record = member_record(content, member_id)
        if record is not None and record['Class'] == cls and available(state, member_id):
            return record
    return None


def obstacle_ways(state, content, job):
    """The ways past this job's obstacle that the runner has now: [{Id, Label, Cost, ...}]. Empty when there is none."""
    kind = obstacle(state, content, job)
    if kind is None:
        return []
    mage_, fixer_ = _seated(state, content, 'Mage'), _seated(state, content, 'Fixer')
    gun_, rigger_ = _seated(state, content, 'Gun'), _seated(state, content, 'Rigger')
    out = []
    if 'keycard' in items(state):
        out.append({'Id': 'key', 'Label': item_record(content, 'keycard')['Move'], 'Cost': 0})
    for way in data(content)['Obstacles']['Ways']:
        if way['Needs'] == 'mage' and (mage_ is None or int(condition(state, mage_['Id'])['Burnout']) + int(way.get('Burnout', 0)) >= int(data(content)['BurnoutMax'])):
            continue
        if way['Needs'] == 'fixer' and fixer_ is None:
            continue
        if way['Needs'] == 'gun' and gun_ is None:
            continue
        if way['Needs'] == 'rigger' and rigger_ is None:
            continue
        if way.get('Kinds') and kind['Id'] not in way['Kinds']:
            continue
        cost = int(way.get('CostPerTier', 0)) * int(job['Tier'])
        if cost > int(state['Credits']):
            continue
        mine = way['Needs'] and is_you({'mage': mage_, 'fixer': fixer_, 'gun': gun_, 'rigger': rigger_}.get(way['Needs']))
        label = way.get('YouMove', way['Move']) if mine else way['Move']
        label = label.replace('{mage}', mage_['Name'] if mage_ else '').replace('{fixer}', fixer_['Name'] if fixer_ else '').replace('{gun}', gun_['Name'] if gun_ else '').replace('{rigger}', rigger_['Name'] if rigger_ else '')
        if way['Id'] == 'loop':
            label += ' (trace +%d)' % int(way['Ticks'])
        elif way['Id'] == 'ward':
            label += ' (burnout +%d)' % int(way['Burnout'])
        elif way['Id'] == 'talk':
            from . import story
            from . import dice
            parts, dc = story.talk_check(state, job['Tier'], _talk_past_extra(state, content, way, fixer_))
            crew_bits = ['%s %+d' % (n, int(v)) for v, n in _talk_past_extra(state, content, way, fixer_) if int(v)]
            label += ' (DC %d, %d%%%s)' % (dc, dice.odds(parts, dc), ('; ' + ', '.join(crew_bits)) if crew_bits else '')   # SH-03 / GM-SH2 #6: the crew's bonus shows BEFORE the roll
        elif way['Id'] == 'bribe':
            label += ' (%d cr)' % cost
        elif way['Id'] == 'asis':
            label += ' (%s)' % _penalty_words(kind)
        out.append({'Id': way['Id'], 'Label': label, 'Cost': cost})
    return out


def _penalty_words(kind):
    if kind.get('Alarm'):
        return 'alarm +%d' % int(kind['Alarm'])
    if kind.get('TraceMax'):
        return 'trace limit %d' % int(kind['TraceMax'])
    return 'heat +%d after' % int(kind.get('Heat', 0))


def _penalty(state, run, kind):
    if kind.get('Alarm'):
        run['Alarm'] = min(int(run['AlarmMax']), int(run['Alarm']) + int(kind['Alarm']))
    if kind.get('TraceMax'):
        run['TraceMax'] = max(10, int(run['TraceMax']) + int(kind['TraceMax']))
    if kind.get('Heat'):
        run['HeatAfter'] = int(run.get('HeatAfter', 0)) + int(kind['Heat'])
    return [kind['AsIs']]


def _talk_past_extra(state, content, way, fixer_):
    """What the seated Fixer brings to 'talk past' the obstacle: the way's own bonus and the Fixer's contacts. ONE place, so the
    button's odds and the roll are the same numbers (SH-03: the button used to leave the contacts out; Gandor GM-SH2 #6)."""
    from . import crewlife
    return [(int(way.get('Bonus', 0)) // 5, fixer_['Name']),
            (crewlife.bonus(state, content, fixer_['Id'], 'talk'), '%s\'s contacts' % fixer_['Name'])]


def get_past(state, content, run, job, way_id):
    """Deals with the job's obstacle the chosen way (none chosen, or one not open now: go in anyway). Returns lines."""
    kind = obstacle(state, content, job)
    if kind is None:
        return []
    lines = [kind['Text']]
    ways = {w['Id']: w for w in obstacle_ways(state, content, job)}
    if way_id not in ways:
        way_id = 'asis'
    if way_id == 'key':
        items(state).remove('keycard')
        return lines + ['You badge in with the corp keycard. Nobody looks twice. The card goes in a bin on the way out.']
    record = next(w for w in data(content)['Obstacles']['Ways'] if w['Id'] == way_id)
    mage_, fixer_ = _seated(state, content, 'Mage'), _seated(state, content, 'Fixer')
    rigger_ = _seated(state, content, 'Rigger')
    mine = record['Needs'] and is_you({'mage': mage_, 'fixer': fixer_, 'gun': _seated(state, content, 'Gun'), 'rigger': rigger_}.get(record['Needs']))
    said = (record.get('YouSays') if mine and record.get('YouSays') else record.get('Says', '')).replace('{mage}', mage_['Name'] if mage_ else '').replace('{fixer}', fixer_['Name'] if fixer_ else '').replace('{rigger}', rigger_['Name'] if rigger_ else '')
    if way_id == 'asis':
        return lines + _penalty(state, run, kind)
    if way_id == 'loop':
        run['Ticks'] += int(record['Ticks'])
    elif way_id == 'ward':
        rider = next((r for r in run.get('Crew', []) if r['Id'] == mage_['Id']), None)
        if rider is not None:
            rider['Burnout'] += int(record['Burnout'])
        else:
            condition(state, mage_['Id'])['Burnout'] += int(record['Burnout'])
    elif way_id == 'talk':
        from . import rng, story
        from . import crewlife
        roll = rng.randint(1, 20)
        parts, dc = story.talk_check(state, job['Tier'], _talk_past_extra(state, content, record, fixer_))
        shown = dice.check_lines(('You talk your way past %s' if is_you(fixer_) else '%s talks you past %%s' % fixer_['Name']) % kind['Tag'], roll, parts, dc)
        if not dice.passed(roll, parts, dc):
            fails = record.get('YouFails', 'You get nowhere.') if is_you(fixer_) else record['Fails'].replace('{fixer}', fixer_['Name'])
            return lines + shown + [fails] + _penalty(state, run, kind)
        lines = lines + shown
    elif way_id == 'bribe':
        journal.add_credits(state, -ways['bribe']['Cost'], 'job', 'paid off %s' % kind['Tag'])
    return lines + [said]


# ---------------------------------------------------------------- things you find (Wasteland pass 5)

def items(state):
    return state.setdefault('Items', [])


def item_record(content, item_id):
    return next((i for i in (data(content).get('Finds') or {}).get('Items', []) if i['Id'] == item_id), None)


def find_after(state, content, job, success):
    """A job that succeeded may leave something worth keeping. A hash of seed, job and day, never the random stream."""
    rules = data(content).get('Finds') or {}
    if not success or not rules or int(state['Act']) < int(rules.get('Act', 99)):
        return []
    roll = zlib.crc32(('%s:%s:%s:find' % (state['Rng']['Seed'], job.get('Id', job.get('Name', '')), state['Day'])).encode('utf-8'))
    if roll % 10 >= int(rules.get('OutOfTen', 0)) or not rules.get('Items'):
        return []
    record = rules['Items'][(roll // 10) % len(rules['Items'])]
    items(state).append(record['Id'])
    return [record['Found'], 'You keep %s.' % record['Name']]


def use_item(state, content, item_id, run=None):
    """Uses (and spends) an item. Returns the lines; '!' lines when it cannot be used here."""
    record = item_record(content, item_id)
    if record is None or item_id not in items(state):
        return ['? you do not have that. You carry: %s.' % (', '.join(item_record(content, i)['Name'] for i in items(state) if item_record(content, i)) or 'nothing')]
    if record['Use'] == 'sell':
        if run is not None:
            return ['! sell it on the board, not in a run.']
        items(state).remove(item_id)
        journal.add_credits(state, int(record['Value']), 'fence', 'sold %s' % record['Name'])
        return ['A fence on the Commons takes %s for %d cr.' % (record['Name'], int(record['Value']))]
    if record['Use'] == 'burnout':
        who = mage(run) if run is not None else None
        if who is None:
            return ['! the stone is for a mage on a job.']
        items(state).remove(item_id)
        who['Burnout'] = max(0, int(who['Burnout']) + int(record['Burnout']))
        return ['%s draws on the cut stone. Burnout %d of %d. The stone goes cold.' % (who['Name'], who['Burnout'], int(data(content)['BurnoutMax']))]
    return ['! the keycard is used on the street, when something is in the way of a job.']


def item_moves(state, content, run=None):
    """YOUR MOVE lines for what the runner carries: the stone in a run (with a mage), the chip on the board."""
    out = []
    for item_id in sorted(set(items(state))):
        record = item_record(content, item_id)
        if record is None:
            continue
        if record['Use'] == 'burnout' and run is not None and mage(run) is not None and int(mage(run)['Burnout']) > 0:
            out.append({'Label': '%s: %s' % (mage(run)['Name'], record['Move']), 'Command': 'use %s' % item_id})
        if record['Use'] == 'sell' and run is None:
            out.append({'Label': record['Move'][0].upper() + record['Move'][1:], 'Command': 'use %s' % item_id})
    return out


# ---------------------------------------------------------------- heat with teeth (the diehard pass)

def raid(state, content):
    """On a new day at high heat, sometimes a corp team kicks in the capsule door. A hash of seed and day decides,
    never the random stream. A Gun on the crew holds the door. Returns lines."""
    r = data(content).get('Raid') or {}
    if not r or int(state['Heat']) < int(r.get('Heat', 99)):
        return []
    roll = zlib.crc32(('%s:%s:raid' % (state['Rng']['Seed'], state['Day'])).encode('utf-8'))
    from . import economy
    if roll % 10 >= int(r.get('OutOfTen', 0)) - economy.raid_less(state, content):
        return []
    lines = [r.get('Text', 'A corp team kicks in the capsule door.')]
    from . import city, news
    city.note(state, 'raids')
    news.event(state, content, 'raid')
    journal.add_heat(state, -int(r.get('Cools', 6)), 'a raid on the capsule')
    gun = next((member_record(content, m) for m in ensure(state)['Roster'] if (member_record(content, m) or {}).get('Class') == 'Gun'), None)
    if gun is not None:
        lines.append(r.get('Held', '%s holds the door.') % gun['Name'])
        return lines
    taken = int(state['Credits']) * int(r.get('Share', 20)) // 100
    if economy.raid_safe(state, content):
        taken //= 2                                       # the loft's safe
    if taken:
        journal.add_credits(state, -taken, 'raid', 'a corp team took it from the capsule')
    from .world import STARTER_PROGRAMS
    spare = [p for p in state['Deck']['Owned'] if p not in state['Deck']['Loaded'] and p not in STARTER_PROGRAMS]      # never what is loaded, nor a starter: a raid hurts, it does not end the game
    lost = ''
    if spare:
        lost = spare[(roll // 10) % len(spare)]
        state['Deck']['Owned'] = [p for p in state['Deck']['Owned'] if p != lost]
    luxury = economy.steal_luxury(state, content)
    lines.append('They take %d credits%s%s. Heat is down: they know where you live now.' % (taken, ', and %s from the shelf' % lost if lost else '', ', and your %s' % luxury if luxury else ''))
    return lines


# ---------------------------------------------------------------- tuning your programs (the diehard pass: the deck is the character)

def tune_cost(content, program, state):
    r = data(content).get('Tune') or {}
    done = int((state.get('Tuned') or {}).get(program['Id'], 0))
    from . import perks
    return perks.pct(int(program['Price']) * int(r.get('PricePct', 50)) // 100 * (done + 1), perks.value(state, 'TunePct', content=content))


def tunable(state, content):
    """Owned breakers and stealth programs you can still tune, with the price. [(program, cost)]"""
    r = data(content).get('Tune') or {}
    out = []
    for pid in state['Deck']['Owned']:
        program = next((p for p in content['Programs'] if p['Id'] == pid), None)
        if program is None or program['Category'] not in r.get('Categories', ['Breaker', 'Stealth']):
            continue
        if int((state.get('Tuned') or {}).get(pid, 0)) >= int(r.get('Max', 2)):
            continue
        out.append((program, tune_cost(content, program, state)))
    return out


def tune(state, content, text):
    """Tunes an owned program: strength +1, for a price that rises each time. Returns lines."""
    wanted = str(text).strip().lower()
    choice = next(((p, c) for p, c in tunable(state, content) if wanted in (p['Id'].lower(), p['Name'].lower())), None)
    if choice is None:
        return ['? nothing of that name to tune. Tune a breaker or a stealth program you own (twice at most).']
    program, cost = choice
    if cost > int(state['Credits']):
        return ['! tuning %s costs %d. You have %d.' % (program['Name'], cost, int(state['Credits']))]
    journal.add_credits(state, -cost, 'shop', 'tuned %s' % program['Name'])
    tuned = state.setdefault('Tuned', {})
    tuned[program['Id']] = int(tuned.get(program['Id'], 0)) + 1
    return ['A Washline tinker opens %s up and rewrites the inner loop. Strength %d now (tuned %d of %d).' % (
        program['Name'], int(program['Strength']) + tuned[program['Id']], tuned[program['Id']], int((data(content).get('Tune') or {}).get('Max', 2)))]


def tuned_record(state, program):
    """The program as it runs: its record with the tuning added."""
    level = int((state.get('Tuned') or {}).get(program['Id'], 0))
    if not level:
        return program
    out = dict(program)
    out['Strength'] = int(program['Strength']) + level
    out['Name'] = program['Name'] + '+' * level
    return out
