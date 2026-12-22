"""jobs.py - the job board, the generated contracts and what a finished run pays. Port of the reference's
New-SHGeneratedSystem, Get-SHJobBoard, Complete-SHJob and Get-SHCharacterSheet (SH.World.ps1).

A game is {'State', 'Content', 'SavePath', 'Run', 'Job', 'Quit', 'Board', 'BoardDay', 'SudoTyped'} (console.new_game).
"""
from . import factions, journal, rng, story, synergy, world

PLACES = ('Records Annex', 'Night Desk', 'Dockside Node', 'Billing Host', 'Staging Cluster', 'Archive Shard', 'Tide Office',
          'Payroll Mirror', 'Dispatch Hub', 'Backup Vault')
BRIEFS = ('Copy the quarterly ledger.', 'Copy the access roster.', 'Copy the shipping manifest.', 'Copy the claims file.',
          'Copy the maintenance log. Yes, really.', 'Copy the vendor contracts.', 'Copy the change calendar.')


def generated_system(tier, faction, ice_catalog):
    """A random system of a tier, owned by a faction: entry, 2 to 2+tier junctions in a chain (with shortcuts),
    the objective store at the end, 1 or 2 side stores with data to sell."""
    of_tier = {}
    for ice in ice_catalog:
        if int(ice['Tier']) == tier:
            of_tier[str(ice['Type'])] = str(ice['Id'])
    pick = lambda kind: of_tier.get(kind, '')                                               # noqa: E731
    nodes = [{'Id': 'n1', 'Kind': 'Gateway', 'IceId': pick('Sentry') if tier >= 2 else '', 'Loot': 0, 'Objective': False}]
    links = []
    previous, index = 'n1', 1
    for j in range(rng.randint(2, 2 + tier)):
        index += 1
        node_id = 'n%d' % index
        kinds = ['Barrier', 'Barrier', 'Sentry', 'Tracer'] + (['Black'] if tier >= 3 else [])
        ice_id = pick(rng.choice(kinds)) if rng.chance(55 + 10 * tier) else ''
        nodes.append({'Id': node_id, 'Kind': 'Security' if ice_id.startswith('sen-') else 'Junction', 'IceId': ice_id, 'Loot': 0, 'Objective': False})
        links.append({'A': previous, 'B': node_id})
        if j > 0 and rng.chance(40):
            links.append({'A': 'n1', 'B': node_id})
        previous = node_id
    index += 1
    objective = 'n%d' % index
    nodes.append({'Id': objective, 'Kind': 'DataStore', 'IceId': pick(rng.choice(['Attack', 'Black'] if tier >= 3 else ['Attack', 'Sentry'])), 'Loot': 0, 'Objective': True})
    links.append({'A': previous, 'B': objective})
    for _ in range(rng.randint(1, 2)):
        index += 1
        node_id = 'n%d' % index
        start = rng.choice([n for n in nodes if n['Kind'] != 'DataStore'])['Id']
        nodes.append({'Id': node_id, 'Kind': 'DataStore', 'IceId': pick('Sentry') if rng.chance(50) else '',
                      'Loot': 40 * tier + 10 * rng.randint(1, 6), 'Objective': False})
        links.append({'A': str(start), 'B': node_id})
    return {'Id': 'gen-%s-%d' % (faction['Id'], rng.randint(1000, 9999)), 'Name': '%s %s' % (faction['Name'], rng.choice(PLACES)),
            'Tier': tier, 'Faction': str(faction['Id']), 'Payout': 250 * tier * tier + 50 * rng.randint(0, 6),
            'Brief': rng.choice(BRIEFS), 'Entry': 'n1', 'Nodes': nodes, 'Links': links, 'Generated': True}


def board(game):
    """The open encounters of the active module, then the unlocked story systems not yet done, then three generated
    contracts for the day (made once a day, on the day's own random stream, and kept on the game)."""
    state, content = game['State'], game['Content']
    if game.get('Board') is None or game.get('BoardDay') != int(state['Day']):
        made = [t for t in content['Systems'] if t['Id'] in state['Unlocked'] and ('done:' + str(t['Id'])) not in state['Flags']]
        max_tier = min(3, int(state['Act']))
        corps = [f for f in content['Factions'] if f.get('Kind') == 'corp']
        # the day's contracts come from the day's own stream: the same board whether or not the game was saved and
        # loaded in between, and looking at the board never moves the player's dice
        rng.push(rng.day_seed(int(state['Rng']['Seed']) + 303, int(state['Day'])))
        try:
            for _ in range(3):
                tier = rng.randint(1, max_tier)
                made.append(generated_system(tier, rng.choice(corps), content['Ice']))
        finally:
            rng.pop()
        game['Board'], game['BoardDay'] = made, int(state['Day'])
    from . import rivals
    return rivals.snipe(game, story.open_encounter_jobs(state, content) + specials(state) + list(game['Board']))


# ---------------------------------------------------------------- special jobs, by text (owner 2026-11-25 23:53-23:59)

def fixers(content):
    if 'Fixers' not in content:
        import json
        import os
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'fixers.json')
        try:
            with open(path, encoding='utf-8') as handle:
                content['Fixers'] = json.load(handle)
        except (OSError, ValueError):
            content['Fixers'] = {}
    return content['Fixers']


def specials(state):
    """Special jobs a fixer texted you, still open today."""
    day = int(state['Day'])
    return [s['Job'] for s in state.get('Specials', []) if int(s['Due']) >= day]


def special_offer(state, content):
    """Maybe a fixer texts a special job today: a generated system of your act's tier, paying more, open a few days,
    sometimes needing a crew member of a class. Made on the day's own stream (the board's rule), so looking never
    moves the dice."""
    f = fixers(content)
    if not f.get('Fixers'):
        return None
    day = int(state['Day'])
    state['Specials'] = [s for s in state.get('Specials', []) if int(s['Due']) >= day]
    rng.push(rng.day_seed(int(state['Rng']['Seed']) + 909, day))
    try:
        from . import perks
        if rng.randint(1, 100) > int(f.get('Chance', 35)) + perks.value(state, 'SpecialChance', content=content):
            return None
        fixer = rng.choice(f['Fixers'])
        tier = rng.randint(1, min(3, int(state['Act'])))
        corps = [x for x in content['Factions'] if x.get('Kind') == 'corp']
        job = generated_system(tier, rng.choice(corps), content['Ice'])
        pool = []
        for need in f.get('Needs', [{'Class': ''}]):
            pool += [need] * int(need.get('Weight', 1))
        need = rng.choice(pool)
        line = rng.choice(fixer['Lines'])
    finally:
        rng.pop()
    bonus = int(f.get('Bonus', 40)) + int(need.get('Bonus', 0))
    due = day + int(f.get('Days', 3))
    job['Payout'] = int(job['Payout']) * (100 + bonus) // 100
    job['Id'] = 'special-%d-%s' % (day, job['Id'])
    job['Special'] = {'From': fixer['Name'], 'Due': due, 'Needs': need.get('Class', '')}
    job['Brief'] = '%s (special, from %s%s)' % (job['Brief'], fixer['Name'], ', needs a ' + need['Class'] if need.get('Class') else '')
    state['Specials'] = state.get('Specials', []) + [{'Job': job, 'Due': due}]
    from . import phone
    said = line % {'name': job['Name'], 'tier': tier, 'pay': int(job['Payout']), 'due': due}
    if need.get('Line'):
        said += ' ' + need['Line']
    phone.text(state, fixer['Name'], said + ' It is on your board now.', 'job', {'Job': job['Id'], 'Due': due})
    return job


def special_needs(state, content, job):
    """'' when the job can be taken; else the class it needs that is not on the crew today."""
    if job.get('Parts'):                                  # SH2 crew job: every part needs its role filled
        from . import crewjobs, party
        gone = crewjobs.missing(state, content, job)
        return ' and a '.join(party.ROLE_NAMES[r] for r in gone)
    need = (job.get('Special') or {}).get('Needs', '')
    if not need:
        return ''
    from . import party
    if party.ROLE_CLASS[party.primary(state)] == need:     # SH2: you are that class yourself
        return ''
    roster = {m['Id']: m for m in (content.get('Crew') or {}).get('Members', [])}
    day = int(state['Day'])
    for member_id in (state.get('Crew') or {}).get('Seated', []):
        member = roster.get(member_id)
        life = (state['Crew'].get('Members') or {}).get(member_id, {})
        if member and member.get('Class') == need and int(life.get('OutUntil', 0)) <= day:
            return ''
    return need


def take_special(state, job):
    """A special is taken once: it leaves the board when you go in."""
    if job.get('Special'):
        state['Specials'] = [s for s in state.get('Specials', []) if s['Job']['Id'] != job['Id']]


def pay_for(state, content, job, base, taken_at=''):
    """What a job pays you: Negotiation, then your life path and the client's regard (perks.py), then the difficulty:
    the one the job was taken at, when it is one you are on."""
    from . import briefing, perks
    pay = pay_with_negotiation(state, base)
    client = briefing.client_of(job)
    bonus = perks.value(state, 'JobPayPct', content=content) + (perks.value(state, 'ClientPct', client, content) if client else 0)
    from . import difficulty
    return difficulty.pct({'Difficulty': taken_at or difficulty.level(state)}, perks.pct(pay, bonus), 'PayPct', content)      # harder levels pay more (owner 00:53)


def pay_with_negotiation(state, payout):
    """Job pay +3 percent a rank of Negotiation, 30 at most."""
    return int(payout) + int(payout) * min(30, 3 * journal.skill_rank(state, 'negotiation')) // 100


ACT4_FALLBACK = 8    # Gandor 12-09 11:51 (SH-53): Act 4 waits for a3-nemesis, or 8 days; SH-74 (Gandor 14:27): the 8 days count from JUNO SEEN


def act4_ready(state):
    """SH-53/SH-74: Act 3's last scene, the copy (a3-nemesis), has been seen, or Juno was seen 8 days ago. The copy waits
    for Juno (SH-73), so before Juno Act 4 waits too. A save that saw Juno before JunoDay existed counts from the first look."""
    if 'a3-nemesis' in state['Scenes']:
        return True
    if 'a3-juno' not in state['Scenes']:
        return False
    start = state.get('JunoDay')
    if start is None:
        start = state['JunoDay'] = int(state['Day'])
    return int(state['Day']) - int(start) >= ACT4_FALLBACK


def act_for(state):
    act = 1
    if int(state['Wins']) >= 2:
        act = 2
    if 'knows-clause19' in state['Flags']:
        act = 3
    if int(state['Wins']) >= 7 and int(state['Act']) >= 3 and (int(state['Act']) >= 4 or act4_ready(state)):
        act = 4
    if int(state['Wins']) >= 10 and int(state['Act']) >= 4:
        act = 5
    if 'ending' in state['Flags'] or 'done:sys-vault' in state['Flags']:
        act = 6
    return act


def complete_job(game, summary, job):
    """Settles a finished run: credits, experience, heat, standing, achievements, the companion, a new day, the act.
    Returns the lines to print."""
    state, content = game['State'], game['Content']
    lines = []
    state['Runs'] = int(state['Runs']) + 1
    from . import gear                                   # the marrow heals the working days (Gandor 12-02 09:54, N27)
    lines.extend(gear.run_day(state, content))
    from . import news                                   # the papers pick it up (owner 15:03)
    news.job(state, content, job, summary)
    from . import city                                   # the city counts what you do (owner 14:36)
    city.note(state, 'runs')
    city.note(state, 'alarm', int(summary.get('Alarm', 0)))
    if summary['Status'] == 'traced':
        city.note(state, 'traced')
    if summary.get('Flatline') is True:
        city.note(state, 'flatlines')
    city.note(state, 'heat', -(-int(summary.get('Alarm', 0)) // 3))
    if job.get('Showdown'):                              # a rival's own rig (rivals.py)
        from . import rivals
        lines.extend(rivals.settle(state, content, job, summary.get('Success') is True))
    earned, outcome = 0, summary['Status']
    from . import economy
    from . import contracts                              # the terms you bargained for (owner 00:09)
    payout = economy.perform_pay(state, content, pay_for(state, content, job, contracts.pay(state, content, job, int(job['Payout'])), game.pop('JobLevel', '')))     # satisfaction (the economy pass)
    salvage = contracts.salvage(state, content, job)
    payout, terms_lines = contracts.settle(state, content, job, payout, int(summary.get('Alarm', 0)), summary.get('Success') is True and summary['Status'] == 'jackedout')
    if state['Rush'] is True:
        payout *= 2
        state['Rush'] = False
    name, tier, rep = str(job['Name']), int(job['Tier']), state['Rep']
    if summary['Status'] == 'jackedout':
        earned = 0                                       # copied data goes in the bag for the fence (the economy pass)
        if summary['Success'] is True:
            clean, said = economy.clean_adjust(state, content, payout, int(summary['Alarm']))
            payout += clean
            earned += payout
            outcome = 'success'
            if 'Encounter' not in job:               # a module encounter is not a win of the main story
                state['Wins'] = int(state['Wins']) + 1
            rep['Street'] = int(rep['Street']) + 5 * tier
            rep['Reliability'] = int(rep['Reliability']) + 3
            if job.get('Faction'):
                journal.add_standing(state, str(job['Faction']), -4 * tier, 'you ran ' + name)
                from . import briefing                   # the client who paid for it remembers (owner 14:19)
                lines.extend(briefing.client_paid(state, content, job))
            from . import perks
            lines.extend(journal.add_xp(state, perks.pct(60 * tier + 10 * int(summary['Loot']) // 50, perks.value(state, 'XpPct', content=content)), 'job done: ' + name))
            lines.extend(world.unlock_achievement(state, content, 'first-blood'))
            if int(summary['Alarm']) == 0:
                state['CleanRuns'] = int(state['CleanRuns']) + 1
                lines.extend(world.unlock_achievement(state, content, 'clean-ten'))
            if tier >= 3:
                lines.extend(world.unlock_achievement(state, content, 'tier3'))
            lines.append('JOB DONE. Payout %d.' % payout)
            lines.extend(terms_lines)
            from . import loot, trade
            lines.extend(trade.intel_from_job(state, content, job, tier))          # a file to sell (owner 23:46)
            lines.extend(loot.drop(state, content, job, salvage))                  # tech loot (owner 23:47)
            if said:
                lines.append(said)
        else:
            outcome = 'early'
            rep['Reliability'] = max(-50, int(rep['Reliability']) - 2)
            lines.extend(journal.add_xp(state, 10, 'out early: ' + name))
            lines.append('Out without the objective. No payout.')
        lines.extend(economy.bag(state, content, job, int(summary['Loot']) * (100 + 10 * salvage) // 100))     # SALVAGE: more of the data is yours
        heat = -(-int(summary['Alarm']) // 3)
        if 'utl-2' in state['Deck']['Loaded']:
            heat = max(0, heat - 1)
        journal.add_heat(state, heat, 'alarms on ' + name)
        if outcome == 'early':
            lines.append('Leaving cost you: the day, and Heat +%d.' % heat if heat else 'Leaving cost you the day. No heat: you left no alarms ringing.')
        rep['Notoriety'] = int(rep['Notoriety']) + int(summary['Alarm'])
    elif summary['Status'] == 'traced':
        journal.add_heat(state, 4, 'traced on ' + name)
        rep['Reliability'] = max(-50, int(rep['Reliability']) - 5)
        lines.extend(journal.add_xp(state, 15, 'a bad end: ' + name))
        lines.append('TRACED. You pulled the plug with nothing. The client is not pleased. Heat +4.')
    else:
        outcome = 'flatline' if summary.get('Flatline') is True else 'deckfail'
        lines.extend(journal.add_xp(state, 15, 'a bad end: ' + name))
        if outcome == 'flatline':
            lines.extend(world.clinic(state, content))
        else:
            lines.append('DECK FAILURE. Everything in the buffer is gone. The tech charges 200 to bring it back.')
            journal.add_credits(state, -200, 'repair', 'deck brought back after a failure')
    journal.add_credits(state, earned, 'job', name)
    said = synergy.after_run(state, content.get('Synergy') or {}, outcome, ticks=int(summary['Ticks']), alarm=int(summary['Alarm']))
    if said != '':
        lines.append(said)
    lines.extend(world.new_day(state, content))
    extra = economy.prep_days(content, job) if summary['Status'] != 'flatline' else 0     # bigger jobs take longer (the economy pass)
    if extra:
        lines.append(((economy.data(content).get('Prep') or {}).get('Text') or '%d more day(s).') % extra)
        for _ in range(extra):
            lines.extend(world.new_day(state, content))
    if act_for(state) > int(state['Act']):
        state['Act'] = act_for(state)
        if int(state['Act']) == 3:
            state['Act3Day'] = int(state['Day'])                # SH-53: Act 4's fallback counts from here
        if int(state['Act']) == 4:
            state['Act4Day'] = int(state['Day'])                # SH-73: an old save's a4-raid clock counts from here
        news.act(state, content, state['Act'])
    return lines


def sheet(state, content):
    """The board's `sheet` command."""
    level = int(state['Level'])
    lines = ['%s   level %d (%s)   xp %d / %d   act %d   day %d' % (state['Handle'], level, journal.rank_title(level), state['Xp'], 100 * (level + 1) * level // 2, state['Act'], state['Day']),
             'credits %d   debt %d   heat %d/20   humanity %d/100   cover %s (%d/week)' % (state['Credits'], state['Debt'], state['Heat'], state['Humanity'], state['Insurance'], world.premium(state)),
             'deck %s: memory %d, integrity %d, trace bonus +%d, parts %s' % (state['Deck']['Chassis'], state['Deck']['MemoryMax'], state['Deck']['Integrity'], state['Deck']['TraceBonus'], ', '.join(state['Deck']['Parts']) or 'none'),
             'implants: %s' % (', '.join(state['Implants']) or 'none'),
             'reputation: street %d   reliability %d   notoriety %d   city %d' % (state['Rep']['Street'], state['Rep']['Reliability'], state['Rep']['Notoriety'], int(state['Rep'].get('City', 0)))]
    from . import economy, underworld                    # the economy pass: how you live and how the city sees it
    if economy.data(content):
        pay, trace = economy.performance(state, content)
        value = economy.satisfaction(state, content)
        lines.append('satisfaction %d/100 (%s): pay %+d%%, trace limit %+d on a run. Your life supports %d.' % (value, economy.tier(content, value).get('Name', ''), pay, trace, economy.target(state, content)))
        known = underworld.known_as(state, content)
        if known:
            lines.append('the city knows you as %s' % known)
    standing = []
    for faction in content['Factions']:
        value = int(state['Standing'][faction['Id']])
        rank = factions.rank_name(value)
        standing.append('%s %s%d' % (faction['Name'], rank + ' ' if rank else '', value))
    lines.append('standing: ' + ', '.join(standing))
    moves = journal.text(state, 3, 'standing')
    if moves and moves[0].startswith('  day'):
        lines.append('standing moved, the last three:')
        lines.extend(moves)
    lines.append('record: runs %d, wins %d, clean %d, flatlines %d   achievements %d' % (state['Runs'], state['Wins'], state['CleanRuns'], state['Flatlines'], len(state['Achievements'])))
    have = ['%s %d' % (s['Name'], journal.skill_rank(state, s['Id'])) for s in content['Skills'] if journal.skill_rank(state, s['Id']) > 0]
    lines.append('skills: %s   points %d' % (', '.join(have) or 'none yet', int(state['SkillPoints'])))
    if state['Journal']:
        lines.append('money, the last three (journal shows more):')
        lines.extend(journal.text(state, 3, 'money'))
    return lines


def skills_text(state, content):
    """The board's `skills` command."""
    if not content['Skills']:
        return ['No skill list is loaded.']
    lines, family = [], ''
    for skill in content['Skills']:
        if str(skill['Family']) != family:
            family = str(skill['Family'])
            lines.append(family.upper())
        lines.append('  %-13s %2d   %-5s %s' % (skill['Name'], journal.skill_rank(state, skill['Id']), skill['Attribute'], skill['Changes']))
    lines.append('Skill points: %d. train <skill> spends one (to rank 6; higher needs a trainer). Skills also rise by use.' % int(state['SkillPoints']))
    lines.append('In play so far: Negotiation (job pay, talking). The other effects are written, not built.')
    return lines
