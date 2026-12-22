"""moves.py - the YOUR MOVE list (RC2 gate D, owner 2026-11-23: "lets limit what needs to be typed"; 20:49-20:50: reply
lists "like Bioware had", the full-line kind).

moves(game, screen) says what the runner can do RIGHT NOW, as whole lines in the runner's plain voice, each with the exact
console command it sends. The window shows them as buttons and the reader reads them; the console is still the only door
into the game (console.command), so nothing here changes a rule. Gandor's rules for the lines (20:51): the runner does it,
present tense; the cost rides in brackets; two to six lines where it can be; the costly or final one is last; the same
action is always the same words; scene choices are the authors' text, number first, as written.

`screen` is the city screen the player opened last (shop, parts, implants, programs, skills, modules, insure, clinic,
market) - its rows become moves - or '' for the board. A screen that only shows things (feed, sheet, journal, standing,
deck, help) has the board's moves.

Plain Python, no tkinter: tested everywhere.
"""
from . import bar, briefing, console, economy, underworld, crew, files, hunter, jobs, meatside, rivalrun, journal, run as run_module, shop, story, system, world

SCREENS = ('shop', 'parts', 'implants', 'programs', 'skills', 'modules', 'insure', 'clinic', 'market', 'crew', 'bar',
           'home', 'fence', 'stores', 'pawn', 'den', 'studio', 'bank', 'school', 'trade', 'chrome', 'contracts', 'stash', 'dealers')  # the economy pass; the studio (owner 14:43); the dealers (N11b)
COVER_TIERS = ('none', 'basic', 'standard', 'platinum')
ORDINALS = ('first', 'second', 'third', 'fourth', 'fifth', 'sixth')
SELF_PROGRAMS = {'Decoy': 'a decoy for the next ICE', 'Masking': 'push the trace back', 'Shield': 'raise a shield'}


def _pays(job):
    """What a job on the board pays, in words: a side job that pays nothing in credits pays in standing and story (Dexter, E1)."""
    return ('pays %d' % int(job['Payout'])) if int(job['Payout']) else 'pays in standing, not credits'


def move(label, command, confirm='', kind='move'):
    """One line of the list. confirm: a one-line "this will ..." the window asks before sending (costly or final moves)."""
    return {'Label': label, 'Command': command, 'Confirm': confirm, 'Kind': kind}


def moves(game, screen=''):
    """{'Title': what the game waits for, in one line; 'Moves': [move, ...]; 'Keypad': None or the handshake's shape}."""
    state = game['State']
    if game.get('Ritual'):
        from . import ritual
        r = game['Ritual']
        return {'Title': ritual.title(r), 'Moves': [move(o['Label'], o['Command'], o['Confirm'], kind='final' if o['Command'] == 'leave' else 'move')
                                                   for o in ritual.options(game['State'], game['Content'], r)], 'Keypad': None}
    if game.get('Getaway'):
        from . import getaway
        g = game['Getaway']
        return {'Title': getaway.title(g), 'Moves': [move(o['Label'], o['Command'], o['Confirm']) for o in getaway.options(game['State'], game['Content'], g)], 'Keypad': None}
    if game.get('Desk'):
        return _desk_moves(game)
    if game.get('Fight'):
        return _fight_moves(game)
    if game['Run'] is not None:
        return _run_moves(game)
    if state['Pending'] != '' or state['PendingEvent'] != '':
        return _choice_moves(game)
    if screen.startswith('job:'):
        return _screen_job(game, screen[4:])
    name, _, page = screen.partition(':')
    if name in PAGED and page.isdigit():                            # a page of a long list: the dealers (N11d), the modules (N20)
        out = globals()['_screen_' + name](game, int(page))
        out['Moves'].append(move('Back to the board', 'board'))
        return out
    if screen in SCREENS:
        out = globals()['_screen_' + screen](game)
        out['Moves'].append(move('Back to the board', 'board'))
        return out
    return _board_moves(game)


# ---------------------------------------------------------------- a scene or an event waits

def _choices(game):
    state, content = game['State'], game['Content']
    if state['Pending'] != '':
        scene = story.scene_by_id(story.scene_set(state, content), state['Pending'])
        return [str(c.get('Text', '')) for c in (scene.get('Choices') or [])] if scene else []
    event = next((e for e in content['Events'] if e['Id'] == state['PendingEvent']), None)
    return [str(c.get('Text', '')) for c in event['Choices']] if event else []


def _choice_moves(game):
    texts = _choices(game)
    return {'Title': 'Pick one%s.' % (' (1-%d)' % len(texts) if len(texts) > 1 else ''), 'Keypad': None,
            'Moves': [move('%d. %s' % (n, text), str(n), kind='choice') for n, text in enumerate(texts, 1)]}


# ---------------------------------------------------------------- the board

def _board_moves(game):
    state = game['State']
    out = []
    for number, job in enumerate(jobs.board(game), 1):
        if console._needs_jack(state, job):
            continue                                            # not shown dead: the board text says why
        tag = '' if job.get('Generated') else ', story'
        if job.get('Special'):
            tag = ', SPECIAL from %s till day %d%s' % (job['Special']['From'], int(job['Special']['Due']),
                                                       ', needs a ' + job['Special']['Needs'] if job['Special'].get('Needs') else '')
        if 'Encounter' in job:
            tag = ', %s' % job['Encounter']
        hard = briefing.difficulty(game, job)
        if hard is not None:
            tag += ', %s' % hard['Word']                         # how hard, beside the pay (Kevin 17:09)
        if job.get('EncounterKind') == 'social':
            # a talking job is played by picking how: one line for each way, with the odds (roadmap phase 2)
            out.append(dict(move('Talk job %d: %s (tier %s; a talking job)' % (number, job['Name'], job['Tier']), 'screen:job:%d' % number, kind='job'), Job=number))
            continue
        if crew.obstacle_ways(state, game['Content'], job):
            # something in the way on the street: this line opens the ways past it (Wasteland pass 1)
            what = crew.obstacle(state, game['Content'], job)['Tag']
            out.append(dict(move('Take job %d: %s (tier %s, %s%s; %s)' % (number, job['Name'], job['Tier'], _pays(job), tag, what),
                            'screen:job:%d' % number, kind='job'), Job=number))
            continue
        out.append(dict(move('Take job %d: %s (tier %s, %s%s)' % (number, job['Name'], job['Tier'], _pays(job), tag), str(number), kind='job'), Job=number))
    for found in crew.item_moves(state, game['Content']):
        out.append(move(found['Label'], found['Command']))
    if int(state['Debt']) > 0 and int(state['Credits']) > 0:
        out.append(move('Go to the clinic (debt %d)' % int(state['Debt']), 'screen:clinic', kind='screen'))
    if economy.ensure(state)['Paydata']:
        out.append(move('Sell your data to Kessel (%d lot(s) in the bag)' % len(economy.ensure(state)['Paydata']), 'screen:fence', kind='screen'))
    out.append(move('Work a day at the repair counter (+%d cr, no heat)' % (int((economy.data(game['Content']).get('Work') or {}).get('Base', 50)) + int((economy.data(game['Content']).get('Work') or {}).get('PerAct', 15)) * int(state['Act'])), 'work', kind='time'))
    from . import contracts
    if any(contracts.negotiable(j) for j in jobs.board(game)):
        out.append(move('Negotiate a contract (your rating: %s)' % contracts.rating(state)[0], 'screen:contracts', kind='screen'))
    if state.get('Stash'):
        out.append(move('Your stash: %d piece(s) of tech loot' % len(state['Stash']), 'screen:stash', kind='screen'))
    out.append(move('Rest a day (heat -1, humanity +1)', 'rest', kind='time'))
    title = 'Pick a job, or rest.' if len(out) > 1 else 'Nothing on the board you can take. Rest a day.'
    return {'Title': title, 'Moves': out, 'Keypad': None}


# ---------------------------------------------------------------- a run

def _cooling(run, program):
    return int(run['ReadyAt'].get(program['Id'], 0)) - int(run['Ticks'])


def _run_moves(game):
    run = game['Run']
    live = run['System']
    puzzle = run['Puzzle']
    if puzzle is not None and puzzle.get('Kind', 'code') != 'code':
        from . import puzzles                              # circuit, breach, wave: every action a button (the Lattice draws them)
        return {'Title': puzzles.title(puzzle), 'Keypad': None,
                'Moves': [move(label, command) for label, command in puzzles.options(puzzle)] +
                         [move('Abort', 'abort', 'This drops it. The ICE stays up and saw you.')]}
    if puzzle is not None:
        known = ['The %s digit is %s.' % (ORDINALS[i] if i < len(ORDINALS) else '#%d' % (i + 1), c) for i, c in enumerate(puzzle['Known']) if c != '.']
        title = 'Handshake on %s: %d digits, each 1 to %d. %d guess%s left.%s' % (
            puzzle['NodeId'], puzzle['Length'], puzzle['Symbols'], puzzle['GuessesLeft'], '' if puzzle['GuessesLeft'] == 1 else 'es',
            ''.join(' ' + k for k in known))
        return {'Title': title, 'Keypad': {'Length': puzzle['Length'], 'Symbols': puzzle['Symbols'], 'Known': puzzle['Known']},
                'Moves': [move('Abort the handshake', 'abort', 'This drops the handshake. The ICE stays up and the guesses are spent.')]}
    out, waiting_for = [], False
    here = system.node(live, run['Position'])
    loaded = list(run['Loadout'])
    scanner = next((p for p in loaded if p['Category'] == 'Scanner'), None)
    if scanner is not None:
        if _cooling(run, scanner) > 0:
            waiting_for = True
        else:
            out.append(move('Scan the linked nodes (trace +%d)' % run_module.action_cost(run, int(scanner['Ticks'])), 'scan'))
    for node_id in [run['Position']] + system.neighbors(live, run['Position']):
        node = system.node(live, node_id)
        ice = node['Ice']
        if node_id != run['Position'] and not node['Revealed']:
            continue
        active = run_module.ice_active(ice)
        if active:
            for program in loaded:
                cat = program['Category']
                if cat not in ('Breaker', 'Stealth') or (cat == 'Stealth' and ice['Type'] != 'Sentry'):
                    continue
                left = _cooling(run, program)
                if left > 0:
                    waiting_for = True
                    continue
                cost = run_module.action_cost(run, 1 if (cat == 'Breaker' and run['Handshake']) else int(program['Ticks']))
                odds = ''
                from . import netdepth
                combo = netdepth.combo_for(run, program, node_id)
                if cat == 'Breaker' and netdepth.auto_breaks(run, ice):
                    odds = ', AUTO-BREAK: below your level'
                elif cat == 'Stealth' or not run['Handshake']:       # a roll: say its odds before you take it (owner 17:20)
                    odds = ', DC %d, %d%% to %s' % (run_module.check_parts(program, ice, run)[1], run_module.match_chance(program, ice, run),
                                                     'slip past' if cat == 'Stealth' else 'break')
                if combo:
                    odds += ', COMBO %s +%d' % combo
                seen = node_id in run['Scanned'] or node['Visited']     # SH-71 (Dexter hand-play 12-09): a button never names ICE the scan has not read
                out.append(move('Run %s on %s (%s, trace +%d%s)' % (program['Name'], node_id, ('%s %s' % (ice['Type'], ice['Name'])) if seen else 'ICE ?', cost, odds),
                                'run %s %s' % (program['Id'], node_id)))
        from . import netdepth
        wire = netdepth.trap(node, known_only=True) if node_id != run['Position'] else None
        if wire and wire['Kind'] == 'tripwire' and any(p['Category'] == 'Breaker' for p in loaded):
            out.append(move('Disarm the tripwire on %s (level %d, trace +%d)' % (node_id, int(wire['Level']), run_module.action_cost(run, 1)), 'disarm %s' % node_id))
        if node_id != run['Position'] and not (active and ice['Type'] == 'Barrier'):
            mark = ''
            if node['Visited']:
                mark = ', visited'
            elif node['Objective'] and (node['Visited'] or node_id in run['Scanned']):
                mark = ', the objective'
            from . import netdepth
            known = netdepth.trap(node, known_only=True)
            if known:
                mark += ', %s' % netdepth.WORDS[known['Kind']]
            cost = run_module.action_cost(run, 1)
            if hunter.threat(game['Content'], run, node_id, cost):      # say so before, not after (Kevin 17:09)
                out.append(move('Connect to %s (%s%s, trace +%d; the hunter will catch you there)' % (node_id, node['Kind'], mark, cost), 'connect %s' % node_id,
                                'The hunter is one link from %s and moves again before you arrive. It will catch you: trace +%d, deck -%d. Go anyway?'
                                % (node_id, int(hunter.rules(game['Content']).get('Trace', 5)), int(hunter.rules(game['Content']).get('Bite', 2)))))
            else:
                out.append(move('Connect to %s (%s%s, trace +%d)' % (node_id, node['Kind'], mark, cost), 'connect %s' % node_id))
    for program in loaded:
        what = SELF_PROGRAMS.get(program['Category'])
        if what is None:
            continue
        if _cooling(run, program) > 0:
            waiting_for = True
            continue
        if program['Category'] == 'Masking' and int(run['Ticks']) == 0:
            continue
        cost = run_module.action_cost(run, int(program['Ticks']))
        out.append(move('Run %s: %s (trace +%d)' % (program['Name'], what, cost), 'run %s' % program['Id']))
    if (here['Objective'] or int(here['Loot']) > 0) and not here['Looted']:
        if int(here['Access']) < 2:
            cost = run_module.action_cost(run, 3)
            out.append(move('Escalate to user access (trace +%d)' % cost, 'escalate', 'This costs %d ticks of trace.' % cost))
        else:
            base = 4 if here['Objective'] else 2 + int(here['Loot']) // 50
            if any(p['Category'] == 'Utility' for p in loaded):
                base = (base + 1) // 2
            what = 'the objective' if here['Objective'] else 'the data here (%d cr)' % int(here['Loot'])
            from . import netdepth
            bait = netdepth.trap(here, known_only=True)
            if bait and bait['Kind'] == 'honeypot':
                out.append(move('Copy the HONEYPOT anyway (trace +%d, and it springs)' % run_module.action_cost(run, base), 'copy',
                                'You found this is bait: the alarm and the trace jump, and most of the data is garbage. Copy anyway?'))
            else:
                out.append(move('Copy %s (trace +%d)' % (what, run_module.action_cost(run, base)), 'copy'))
    from . import gear
    for label, command in gear.run_moves(game['State'], game['Content'], run):     # a dealer's one-shots (the RunUse hook, N13)
        out.append(move(label, command, 'It is used up.'))
    if waiting_for:
        out.append(move('Wait one tick (trace +1)', 'wait', kind='time'))
    if rivalrun.can_jam(run):                                         # a rival in reach (the diehard pass)
        out.append(move("Jam %s's link: back to the entry (trace +2, once)" % run['Rival']['Name'], 'jam'))
    for record in files.unread(game['State'], run):                    # things to read here (the diehard pass)
        out.append(move('Read %s (trace +1)' % record['Name'], 'read %s' % record['Id']))
    for found in crew.item_moves(game['State'], game['Content'], run):   # what you carry (Wasteland pass 5)
        out.append(move(found['Label'], found['Command']))
    for spell in crew.spell_moves(run, game['Content']):       # the mage on the job, from the street (roadmap phase 1)
        out.append(move(spell['Label'], spell['Command'], spell['Confirm'], kind='spell'))
    from . import party
    for m in party.street_moves(game['State'], game['Content'], run):    # SH2: the Face and the Rigger on the street
        out.append(move(m['Label'], m['Command'], m['Confirm'], kind='spell'))
    done = run.get('ObjectiveDone')
    out.append(move('Jack out', 'jackout', '' if done else 'The objective is not done. Jack out anyway?', kind='final'))
    title = 'In %s at %s %s. Trace %d of %d.' % (live['Name'], here['Id'], here['Kind'], run['Ticks'], run['TraceMax'])
    if run.get('Rival') and not run['Rival']['Gone']:
        title += ' %s is at %s, racing you.' % (run['Rival']['Name'], run['Rival']['At'])
    if meatside.warning(run):
        title += ' ' + meatside.warning(run)
    if run.get('Hunter'):
        behind = len(hunter.path(live, run['Hunter']['At'], run['Position']))
        title += ' A hunter is at %s, %d link%s behind you; it moves a link every %d ticks, next in %d.' % (
            run['Hunter']['At'], behind, '' if behind == 1 else 's', int(hunter.rules(game['Content']).get('Every', 3)), hunter.next_in(run))
    return {'Title': title, 'Moves': out, 'Keypad': None}


# ---------------------------------------------------------------- the city screens

def _screen_shop(game):
    state, programs = game['State'], game['Content']['Programs']
    stock = [p for p in shop.stock(state, programs) if int(p['Tier']) <= int(state['Act']) + 1]
    out = [move('Buy %s (%s, %d cr)' % (p['Name'], p['Category'], int(p['Price'])), 'buy %s' % p['Id'])
           for p in stock if int(p['Price']) <= int(state['Credits'])]
    out += _tune_moves(game)                       # the tinker's bench (the diehard pass)
    title = 'The shop and the tinker. %d credits.' % int(state['Credits']) if out else 'Nothing here you can afford yet (%d credits).' % int(state['Credits'])
    out.append(move('Browse the catalogue (pictures, everything on sale)', 'open:catalogue:shop', kind='screen'))
    return {'Title': title, 'Moves': out, 'Keypad': None}


def _tune_moves(game):
    state, content = game['State'], game['Content']
    out = [move('Tune %s: strength +1 (%d cr)' % (p['Name'], cost), 'tune %s' % p['Id'])
           for p, cost in crew.tunable(state, content) if cost <= int(state['Credits'])]
    out += [move('Patch %s against this month\'s ICE (%d cr)' % (p['Name'], economy.patch_cost(state, content, p)), 'patch %s' % p['Id'])
            for p in economy.patchable(state, content, content['Programs']) if economy.patch_cost(state, content, p) <= int(state['Credits'])]
    return out


def _screen_parts(game):
    state, content = game['State'], game['Content']
    out = []
    from . import perks
    for part in content['Parts']:
        if not perks.vendor_open(state, part, content) and part['Id'] not in state['Deck']['Parts']:
            continue                                            # a faction's own stock: only for those it trusts
        if part['Id'] in state['Deck']['Parts']:
            out.append(move('Take out %s' % part['Name'], 'unfit %s' % part['Id'], 'The part comes out of the deck.'))
        elif int(part['Price']) <= int(state['Credits']):
            out.append(move('Fit %s (%d cr)' % (part['Name'], int(part['Price'])), 'buy %s' % part['Id']))
    out.append(move('Browse the catalogue (pictures, everything on sale)', 'open:catalogue:parts', kind='screen'))
    return {'Title': 'Deck parts. %d credits.' % int(state['Credits']), 'Moves': out, 'Keypad': None}


def _gear_has(state, content, implant_id):
    from . import gear
    return gear.implant_held(state, content, implant_id)


def _screen_implants(game):
    state, content = game['State'], game['Content']
    out = [move('Install %s (%d cr, humanity -%d, takes a day)' % (i['Name'], int(i['Price']), int(i.get('Humanity', 0))), 'buy %s' % i['Id'],
                'The ripperdoc takes a day and %d humanity.' % int(i.get('Humanity', 0)))
           for i in content['Implants'] if i['Id'] not in state['Implants'] and int(i['Price']) <= int(state['Credits']) and not _gear_has(state, content, i['Id'])]
    out.append(move('Browse the catalogue (pictures, everything on sale)', 'open:catalogue:implants', kind='screen'))
    return {'Title': 'Cyberware. Humanity %d of 100, %d credits.' % (int(state['Humanity']), int(state['Credits'])), 'Moves': out, 'Keypad': None}


def _screen_programs(game):
    state, programs = game['State'], game['Content']['Programs']
    deck_ = state['Deck']
    loaded = [p for p in deck_['Loaded'] if any(r['Id'] == p for r in programs)]
    names = {p['Id']: p for p in programs}
    out = []
    for pid in deck_['Owned']:
        if pid not in names:
            continue
        record = names[pid]
        if pid in loaded:
            rest = [p for p in loaded if p != pid]
            out.append(move('Unload %s' % record['Name'], 'load %s' % ' '.join(rest) if rest else 'load', kind='load'))
        elif shop.loadout_memory(programs, loaded + [pid]) <= int(deck_['MemoryMax']):
            out.append(move('Load %s (%s, memory %d)' % (record['Name'], record['Category'], int(record['MemoryCost'])), 'load %s' % ' '.join(loaded + [pid]), kind='load'))
    from . import gear
    if gear.fan_ticks(state, game['Content']):                # the fan's one program (the Cooldown hook, N26)
        for pid in loaded:
            if pid != state.get('GearTuned') and int(names[pid].get('Cooldown', 0)) > 0:
                out.append(move('Tune the fan to %s (cooldown %d, then %d)' % (names[pid]['Name'], int(names[pid]['Cooldown']),
                                                                            max(0, int(names[pid]['Cooldown']) + gear.fan_ticks(state, game['Content']))),
                                'gear tune %s' % pid))
    used = shop.loadout_memory(programs, loaded)
    return {'Title': 'Programs: memory %d of %d in use.' % (used, int(deck_['MemoryMax'])), 'Moves': out, 'Keypad': None}


def _screen_skills(game):
    state, content = game['State'], game['Content']
    points = int(state['SkillPoints'])
    out = []
    if points > 0:
        for skill in content['Skills']:
            rank = journal.skill_rank(state, skill['Id'])
            if rank < 6:
                out.append(move('Train %s (rank %d to %d)' % (skill['Name'], rank, rank + 1), 'train %s' % skill['Id']))
    return {'Title': '%d skill point%s to spend.' % (points, '' if points == 1 else 's'), 'Moves': out, 'Keypad': None}


def _module_rows(game):
    """Every move of the modules screen before it is cut into pages: 'Leave' when you are in one, else one 'Start' for
    each open module, by district as the modules list is (Dexter SH2 item 4)."""
    state, content = game['State'], game['Content']
    if state['Module'] != '':
        title = next((m['Title'] for m in content['Modules'] if m['Prefix'] == state['Module']), state['Module'])
        return [move('Leave %s' % title, 'leave', 'You drop this side-campaign. You can start it again later.')]
    out = []
    for heading, rows in story.module_groups(state, content):
        for row in rows:
            if row['Mark'] != 'open':
                continue
            where = ', '.join(part for part in (row['District'], 'from %s' % row['Giver'] if row['Giver'] else '') if part)
            out.append(move('Start %s%s' % (row['Title'], ' (%s)' % where if where else ''), 'start %s' % row['Prefix']))
    return out


def module_pages(game):
    """How many pages the modules screen has now (never fewer than one)."""
    return _page_count(_module_rows(game))


def _screen_modules(game, page=1):
    """One page of the modules screen (N20, Gandor 2026-12-01 08:13: it used to show twelve and drop the rest, so a
    new runner could never start seven of the nineteen open to them)."""
    return _paged(_module_rows(game), page, 'modules', 'Side-campaigns and side quests. One at a time.')


def _screen_insure(game):
    state = game['State']
    out = []
    for tier in COVER_TIERS:
        if tier == state['Insurance']:
            continue
        first = world.premium(state, tier)
        if tier == 'none':
            out.append(move('Drop cover', 'insure none', 'No cover: the next flatline is on you.'))
        elif first <= int(state['Credits']):
            out.append(move('%s cover (first premium %d, then weekly)' % (tier.capitalize(), first), 'insure %s' % tier))
    return {'Title': 'Brightwater cover. Now: %s.' % state['Insurance'], 'Moves': out, 'Keypad': None}


def _screen_clinic(game):
    state = game['State']
    debt, credits = int(state['Debt']), int(state['Credits'])
    out = []
    if debt > 0 and credits > 0:
        can = min(debt, credits)
        out.append(move('Pay %d (%s)' % (can, 'all of it' if can == debt else 'all you have'), 'pay %d' % can))
        if can > 100:
            out.insert(0, move('Pay 100', 'pay 100'))
    return {'Title': 'The clinic. Debt %d, credits %d.' % (debt, credits) if debt else 'The clinic. You owe nothing.', 'Moves': out, 'Keypad': None}


def _screen_market(game):
    from . import exchange
    state, content = game['State'], game['Content']
    out = []
    for c in sorted(exchange.companies(content), key=lambda c: c['Ticker']):
        each = exchange.price(state, content, c['Ticker'])
        if exchange.held(state, content, c['Ticker']):
            out.append(move('Sell %d %s at %d' % (exchange.held(state, content, c['Ticker']), c['Ticker'], each), 'trade sell %s %d' % (c['Ticker'], exchange.held(state, content, c['Ticker']))))
    for c in sorted(exchange.companies(content), key=lambda c: c['Ticker']):
        each = exchange.price(state, content, c['Ticker'])
        if each * 10 <= int(state['Credits']):
            out.append(move('Buy 10 %s (%s) at %d' % (c['Ticker'], c['Name'], each), 'trade buy %s 10' % c['Ticker']))
    title = '%s %d. %d credits.' % (exchange.rules(content).get('IndexName', 'Meridian 25'), exchange.index(state, content), int(state['Credits']))
    from . import city                                  # CALLIT, the prediction market (owner 14:36)
    for n, c in enumerate(city.contracts(state, content), 1):
        yes = city.price(state, content, c)
        for side, unit in (('yes', yes), ('no', 100 - yes)):
            if unit * 5 <= int(state['Credits']):
                out.append(move('CALLIT: %s %s x5 at %d' % (c['Text'], side.upper(), unit), 'callit %d %s 5' % (n, side)))
    return {'Title': title, 'Moves': out, 'Keypad': None}


def _desk_moves(game):
    from . import desk as desk_module
    d = game['Desk']
    out = [move(o['Label'], o['Command'], o['Confirm'], kind='final' if o['Command'] == 'walk' else 'move')
           for o in desk_module.options(game['State'], game['Content'], d)]
    return {'Title': desk_module.title(d), 'Moves': out, 'Keypad': None}


def _fight_moves(game):
    from . import fight as fight_module
    f = game['Fight']
    out = [move(o['Label'], o['Command'], o['Confirm'], kind='final' if o['Command'] == 'withdraw' else 'move') for o in fight_module.options(f)]
    title = '%s. Turn %d. %s %d of %d, %d AP. %d guard%s standing.' % (
        {'stairs': 'The stairs', 'exit': 'The way out'}.get(f.get('Where'), 'The floor'), f['Turn'], f['Gun']['Name'], max(0, f['Gun']['Hp']), f['Gun']['HpMax'], f['Ap'], len(fight_module.standing(f)), '' if len(fight_module.standing(f)) == 1 else 's')
    return {'Title': title, 'Moves': out, 'Keypad': None}


def _screen_job(game, number_text):
    """A job with something in the way: one line for each way past it, then back to the board."""
    state = game['State']
    open_jobs = jobs.board(game)
    number = int(number_text) if str(number_text).isdigit() else 0
    if not 1 <= number <= len(open_jobs):
        return _board_moves(game)
    job = open_jobs[number - 1]
    if console._needs_jack(state, job):
        return _board_moves(game)
    if job.get('EncounterKind') == 'social':
        base = story.talk_chance(state, job['Tier'])
        out = []
        for way in crew.talk_approaches(state, game['Content'], job['Tier']):
            cost = ', %d cr' % way['Cost'] if way['Cost'] else ''
            risk = ', heat +%d if it fails' % way['HeatOnFail'] if way['HeatOnFail'] else ''
            label = '%s (%d in 100%s%s)' % (way['Label'], min(95, base + way['Bonus']), cost, risk)
            out.append(move(label[0].upper() + label[1:], '%d %s' % (number, way['Id']), kind='job'))
        out.append(move('Back to the board', 'board'))
        return {'Title': '%s: %s How do you play it?' % (job['Name'], job['Brief']), 'Moves': out, 'Keypad': None}
    kind = crew.obstacle(state, game['Content'], job)
    out = [move(way['Label'][0].upper() + way['Label'][1:], '%d %s' % (number, way['Id']), kind='job')
           for way in crew.obstacle_ways(state, game['Content'], job)]
    from . import party
    if party.can_case(state, game['Content']) and not party.cased(state, job):
        out.append(move('Case it first: legwork (%d cr; trace limit +%d, the desk friendlier)' % (party.LEGWORK_COST, party.LEGWORK_TRACE), 'case %d' % number))
    out.append(move('Back to the board', 'board'))
    title = '%s: %s How do you get past it?' % (job['Name'], kind['Text']) if kind else 'Pick a job, or rest.'
    return {'Title': title, 'Moves': out, 'Keypad': None}


def _screen_studio(game):
    from . import studio
    state, content = game['State'], game['Content']
    s = studio.ensure(state)
    r = studio.rules(content)
    out = []
    if s['Project'] is not None:
        p = studio.phase(content, s['Project'])
        for c in (p or {}).get('Choices', []):
            out.append(move('%s: %s' % (p['Name'], c['Label']), 'develop %s' % c['Id'], kind='time'))
        out.append(move('Scrap %s' % s['Project']['Title'], 'scrap', 'The work so far is lost.'))
        title = 'Building %s. %s day.' % (s['Project']['Title'], (p or {}).get('Name', ''))
    else:
        for n, o in enumerate(studio.commissions(state, content), 1):
            if not o['Taken']:
                out.append(move('Commission: %s %s for %s (reviews %d+, pays %d)' % (o['Category'].lower(), o['Kind'], o['FactionName'], o['MinScore'], o['Pay']), 'craft for %d' % n))
        for category, base in studio.table(r.get('Programs')).items():
            for protocol in base.get('Protocols') or ['']:
                out.append(move('Build a %s%s program' % (('%s ' % protocol) if protocol else '', category.lower()), ('craft program %s %s' % (category.lower(), protocol)).strip()))
        for item in s['Released']:
            if item.get('Cracked'):
                out.append(move('Update %s: it has been cracked' % item['Name'], 'update %s' % item['Name']))
            else:
                out.append(move('Update %s (reviews %d)' % (item['Name'], int(item['Score'])), 'update %s' % item['Name']))
            out.append(move('Make a sequel to %s%s' % (item['Name'], ' (its fans are waiting)' if int(item['Score']) >= 7 else ''), 'sequel %s' % item['Name']))
        hot = sorted(studio.table(r.get('Apps')), key=lambda g: -studio.demand(state, g, studio.week(state)))
        for genre in hot:
            out.append(move('Build a %s app (demand %d%%)' % (genre.lower(), studio.demand(state, genre, studio.week(state))), 'craft app %s' % genre.lower()))
        title = 'The studio. Three days a project. %d released.' % len(s['Released'])
    return {'Title': title, 'Moves': out, 'Keypad': None}


def _screen_bank(game):
    from . import life
    state, content = game['State'], game['Content']
    bank = int(life.ensure(state, content)['Bank'])
    out = []
    for amount in (100, 500, 1000):
        if amount <= int(state['Credits']):
            out.append(move('Deposit %d' % amount, 'deposit %d' % amount))
    if int(state['Credits']):
        out.append(move('Deposit everything in your pocket (%d)' % int(state['Credits']), 'deposit all'))
    for amount in (100, 500, 1000):
        if amount <= bank:
            out.append(move('Withdraw %d' % amount, 'withdraw %d' % amount))
    if bank:
        out.append(move('Withdraw everything (%d)' % bank, 'withdraw all'))
    return {'Title': '%s. Bank %d, pocket %d.' % ((life.rules(content).get('Bank') or {}).get('Name', 'The bank'), bank, int(state['Credits'])), 'Moves': out, 'Keypad': None}


def _screen_school(game):
    from . import life
    state, content = game['State'], game['Content']
    out = []
    for c in (life.rules(content).get('School') or {}).get('Courses', []):
        if int(c['Price']) <= int(state['Credits']):
            out.append(move('%s: %d cr, %d night(s), %s +%d%s' % (c['Name'], int(c['Price']), int(c['Days']), c['Skill'], int(c['Ranks']), (', ' + c['Degree']) if c['Degree'] else ''),
                            'enroll %s' % c['Id'], kind='time'))
    level = life.ensure(state, content)['Clothes']['Level']
    for wanted in ('smart', 'corp'):
        if life.clothes_rank(content, wanted) > life.clothes_rank(content, level):
            out.append(move('Buy %s clothes at Pell\'s' % wanted, 'clothes %s' % wanted))
    return {'Title': '%s. Degrees: %s. Clothes: %s.' % ((life.rules(content).get('School') or {}).get('Name', 'The Poly'), ', '.join(life.ensure(state, content)['Degrees']) or 'none', level),
            'Moves': out, 'Keypad': None}


def _screen_home(game):
    state, content = game['State'], game['Content']
    econ = economy.ensure(state)
    rules = economy.data(content)
    out = []
    loan = econ['Loan'] or {}
    if int(loan.get('Owed', 0)) > 0 and int(state['Credits']) > 0:
        out.append(move('Pay Marrow for the deck (owe %d)' % int(loan['Owed']), 'pay loan %d' % min(int(loan['Owed']), int(state['Credits']))))
    for key, place in (rules.get('Homes') or {}).items():
        if key != econ['Home'] and int(place.get('Deposit', 0)) <= int(state['Credits']):
            out.append(move('Move: %s (%d down, %d/wk)' % (place['Name'].lower(), int(place.get('Deposit', 0)), int(place['Rent']) + int(economy.data(content).get('RentPerAct', 20)) * int(state['Act'])),
                            'move %s' % key, 'You pay the deposit and move.'))
    for key, way in (rules.get('Life') or {}).items():
        if key != econ['Life']:
            out.append(move('Live %s (%d a week)' % (way['Name'].lower(), int(way['Cost'])), 'live %s' % key))
    out.append(move('Work a day (%s)' % __import__('splithorizon.life', fromlist=['x']).ladder(content)[int(__import__('splithorizon.life', fromlist=['x']).ensure(state, content)['Career']['Rung'])]['Name'], 'work', kind='time'))
    from . import life
    for good in economy.owned_goods(state, content):
        if good['Id'] in life.broken(state):
            out.append(move('Repair the %s' % good['Name'].lower(), 'repair %s' % good['Id']))
    if life.ensure(state, content)['DeckBroken']:
        out.append(move('Repair the deck at Fen\'s', 'repair deck'))
    from . import life as life_module
    for a in life_module.assets_catalog(content):
        if a['Id'] not in life_module.ensure(state, content).get('Assets', []) and int(state['Act']) >= int(a['Act']) and int(a['Price']) <= int(state['Credits']):
            out.append(move('Big purchase: %s (%d cr)' % (a['Name'], int(a['Price'])), 'acquire %s' % a['Id'], a['Text']))
    title = 'Home: the %s, living %s. A week costs %d.' % (economy.home(content, state)['Name'].lower(), economy.life(content, state)['Name'].lower(), economy.weekly_out(content, state))
    return {'Title': title, 'Moves': out, 'Keypad': None}


def _screen_fence(game):
    state, content = game['State'], game['Content']
    lots = economy.ensure(state)['Paydata']
    out = []
    if lots:
        out.append(move('Sell everything (%d cr today)' % sum(economy.price(state, content, l) for l in lots), 'fence all'))
        for n, lot in enumerate(lots, 1):
            out.append(move('Sell %s data from %s (%d cr)' % (economy.faction_name(content, lot['Faction']), lot['From'], economy.price(state, content, lot)), 'fence %d' % n))
    for b in economy.black_market(content):
        price = int(b['Price']) * economy.standing_factor(state, content, 'fence') // 100
        if price <= int(state['Credits']):
            out.append(move('Other shelf: %s (%d cr, heat +%d)' % (b['Name'], price, int(b.get('Heat', 0))), 'blackmarket buy %s' % b['Id'], 'The corps would rather you did not have it: heat +%d.' % int(b.get('Heat', 0))))
    return {'Title': 'Kessel, the back room of Delta Pawn. %d lot(s) in the bag.' % len(lots), 'Moves': out, 'Keypad': None}


def _screen_stores(game):
    state, content = game['State'], game['Content']
    mine = economy.ensure(state)['Goods']
    out = [move('%s: %s (%d cr, %s%s)' % (g.get('Category', 'Other'), g['Name'][0].lower() + g['Name'][1:], economy.good_price(state, content, g),
                                          ('+%d now' % int(g['Boost'])) if g['Kind'] == 'consumable' else '+%d a week' % int(g['Sat']),
                                          ('; ' + economy.rest_words(g)) if economy.rest_words(g) else ''), 'buy %s' % g['Id'])
           for g in sorted(economy.goods_catalog(content), key=lambda g: (str(g.get('Category', 'Other')), int(g['Price'])))
           if (g['Kind'] == 'consumable' or g['Id'] not in mine) and economy.good_price(state, content, g) <= int(state['Credits']) and economy._room(state, content, g)]
    return {'Title': 'Pell\'s, the night market. Satisfaction %d (%s).' % (economy.satisfaction(state, content), economy.tier(content, economy.satisfaction(state, content)).get('Name', '')),
            'Moves': out, 'Keypad': None}


def _screen_chrome(game):
    """The chip den: socket what you own, buy a processor, chips (cheapest of each quality you can afford), plugins."""
    from . import chrome, perks
    state, content = game['State'], game['Content']
    c = chrome.ensure(state, content)
    out = []
    for a in chrome.ATTRS[:-1]:
        if chrome.points_open(state, content):
            out.append(move('Raise %s (%d now)' % (a, chrome.attr(state, content, a)), 'chrome raise %s' % a))
    for e in c['Chips'] + c['Plugins']:
        rec = chrome.chip(content, e['Id']) or next((p for p in chrome.plugins(content) if p['Id'] == e['Id']), None)
        if rec is None:
            continue
        if int(e.get('Socket', -1)) >= 0:
            out.append(move('Pull %s out of its socket' % rec['Name'], 'chrome unsocket %s' % e['Id']))
        else:
            out.append(move('Socket %s (%s)' % (rec['Name'], rec['Colour']), 'chrome socket %s' % e['Id']))
    cur = chrome.processor(state, content)
    for p in chrome.processors(content):
        if (cur is None or int(p['Price']) > int(cur['Price'])) and perks.vendor_open(state, p, content) and int(p['Price']) <= int(state['Credits']):
            out.append(move('Install %s (%d cr, humanity -%d): %s' % (p['Name'], int(p['Price']), int(p['Humanity']), p['What']), 'chrome buy %s' % p['Id'],
                            'The ripperdoc takes %d humanity.' % int(p['Humanity'])))
            break
    if cur is not None:
        seen = set()
        for ch in sorted(chrome.skill_chips(content), key=lambda x: int(x['Price'])):
            key = (ch['Kind'], ch.get('Skill', ch['Id']))
            if key in seen or int(ch['Price']) > int(state['Credits']):
                continue
            seen.add(key)
            out.append(move('Buy %s (%d cr): %s' % (ch['Name'], int(ch['Price']), ch['What']), 'chrome buy %s' % ch['Id']))
    for p in chrome.plugins(content):
        if int(p['Price']) <= int(state['Credits']):
            out.append(move('Buy %s plugin (%s, %d cr): %s' % (p['Name'], p['Colour'], int(p['Price']), p['What']), 'chrome buy %s' % p['Id']))
    title = 'THE CHIP DEN. %s. %d credits.' % (cur['Name'] if cur else 'No neural processor yet', int(state['Credits']))
    return {'Title': title, 'Moves': out, 'Keypad': None}


def _screen_contracts(game):
    """MechWarrior-style terms (owner 00:09): for each board job, the four presets and a push."""
    from . import contracts
    state, content = game['State'], game['Content']
    name, _ = contracts.rating(state)
    out = []
    for n, job in enumerate(jobs.board(game), 1):
        if not contracts.negotiable(job):
            continue
        t = contracts.terms(state, content, job)
        total, _ = contracts.points(state, content, job)
        head = 'Job %d %s (%d pts: base %d bonus %d salvage %d advance %d)' % (n, job['Name'][:26], total, t['Base'], t['Bonus'], t['Salvage'], t['Advance'])
        for preset, what in contracts.PRESETS.items():
            out.append(move('%s: %s' % (head if preset == 'standard' else '   job %d' % n, 'terms %s (%s)' % (preset, what)), 'terms %d %s' % (n, preset)))
        out.append(move('   job %d: push the client for a point (a d20 roll; it can cost you)' % n, 'terms %d push' % n))
    title = 'Contracts. Your rating: %s. Share your points out: base pay, a clean-run bonus, salvage, an advance.' % name
    return {'Title': title if out else 'No board job takes terms today (the story pays what it pays).', 'Moves': out, 'Keypad': None}


def _screen_stash(game):
    """Tech loot (owner 23:47): use it or sell it."""
    state = game['State']
    out = []
    for n, item in enumerate(state.get('Stash') or [], 1):
        out.append(move('Use %s (%s, %s)' % (item['Name'], item['Kind'], item['Rarity']), 'stash use %d' % n))
        out.append(move('Sell %s (worth %d)' % (item['Name'], int(item['Value'])), 'stash sell %d' % n))
    return {'Title': 'Your stash: tech the jobs left behind.' if out else 'Your stash is empty. Salvage in the contract terms makes loot likelier.', 'Moves': out, 'Keypad': None}


def _screen_trade(game):
    """The trade net (owner 23:41): answer a stop; sell what you hold here; buy what is cheap here; go where your cargo
    sells best; brokers for intel; the warehouse."""
    from . import trade
    state, content = game['State'], game['Content']
    t = trade.ensure(state)
    out = []
    if t['Stop']:
        o = trade.stop_options(state, content)
        out.append(move('Bribe the sniffer (%d cr, %d%%)' % (o['bribe'][1], o['bribe'][0]), 'goods bribe'))
        out.append(move('Hack the flag out of the log (Intrusion, %d%%)' % o['hack'][0], 'goods hack'))
        out.append(move('Talk your way out (Negotiation, %d%%)' % o['talk'][0], 'goods talk'))
        if trade.ensure(state)['Stop'].get('Sold'):
            out.append(move('Hand the money back', 'goods dump', 'The sale is off: %d goes back, and you keep your name.' % int(trade.ensure(state)['Stop']['Sold'])))
        else:
            out.append(move('Dump the cargo', 'goods dump', 'You lose the goods but keep your name.'))
        out.append(move('Pay the fine (%d cr, heat)' % o['fine'][1], 'goods fine'))
        return {'Title': 'STOPPED. A Port Authority sniffer has %s.' % ('flagged your sale' if t['Stop'].get('Sold') else 'your cargo'), 'Moves': out, 'Keypad': None}
    if t['Offer']:
        said = trade.offer_text(state, content)
        out.append(move('Yes: %s' % said[2].split('(')[1].split(')')[0], 'goods yes'))
        out.append(move('No thanks', 'goods no'))
        return {'Title': '%s %s' % (said[0], said[1].strip()), 'Moves': out, 'Keypad': None}
    here, full = trade.here(state, content), []
    goods = trade.goods(content)
    room = trade.space(state, content) - trade.used(state, content)
    for q in t['Quests']:
        if here is not None and q['Kind'] == 'deliver' and q['Site'] == here['Id']:
            out.append(move('Deliver %s to %s (%d)' % (q['What'], q['Who'], q['Reward']), 'goods deliver'))
        elif here is None or q['Site'] != here['Id']:
            target = trade.site(content, q['Site'])
            out.append(move('Side job: take %s to %s by day %d (fee %d)' % (q['What'], target['Name'], q['Due'], target['Fee']), 'goods go %d' % target['Number']))
    if here is not None:
        for gid, stack in sorted(t['Cargo'].items()):
            g = goods[gid]
            if g.get('Illegal') and not here['Black']:
                continue
            each, have, n = trade.sell_price(state, content, here, g), int(stack['Qty']), trade.left(state, content, here, gid)
            if n <= 0:                                   # said, not found out by a refusal (Gandor 2026-12-22)
                full.append('%s: %s' % (g['Name'], trade.left_text(state, content, here, gid, False)))
                continue
            q = min(have, n)
            gain = each * q - int(stack['Paid']) * q // max(1, have)
            out.append(move('Sell %s %s at %d (%+d).%s' % ('all %d' % q if q == have else '%d of your %d' % (q, have), g['Name'].lower(), each, gain,
                                                           '' if q == have else ' ' + trade.left_text(state, content, here, gid, False)), 'goods sell %s %d' % (gid, q)))
        if here['Broker'] and t['Intel']:
            out.append(move('Sell your intel here (%d file%s)' % (len(t['Intel']), '' if len(t['Intel']) == 1 else 's'), 'goods intel all'))
        cheap = []
        for gid, g in goods.items():
            if g.get('Illegal') and not here['Black']:
                continue
            each = trade.price(state, content, here, gid)
            top = max(trade.sell_price(state, content, s, g) for s in trade.sites(content) if s['Black'] or not g.get('Illegal'))
            if top * 94 > each * 100:                    # worth the trip even if the price slips 6% on the way (it drifts every two hours)
                cheap.append((each * 100 // max(1, top), gid, each, top))
        for share, gid, each, top in sorted(cheap)[:4]:
            g = goods[gid]
            qty = min(room // int(g.get('Size', 1)), int(state['Credits']) // max(1, each), trade.left(state, content, here, gid))
            if qty > 0:
                out.append(move('Buy %d %s at %d (sells up to %d now)%s. %s' % (qty, g['Name'].lower(), each, top, ' CONTRABAND' if g.get('Illegal') else '',
                                                                                                    trade.left_text(state, content, here, gid, True)),
                                'goods buy %s %d' % (gid, qty)))
    for gid in sorted(t['Cargo']):
        g = goods[gid]
        best = max((s for s in trade.sites(content) if s['Black'] or not g.get('Illegal')),
                   key=lambda s: (trade.left(state, content, s, gid) > 0, trade.price(state, content, s, gid)))
        if here is None or best['Id'] != here['Id']:
            out.append(move('Go to %s: %s sells at %d now (fee %d)' % (best['Name'], g['Name'].lower(), trade.sell_price(state, content, best, g), best['Fee']),
                            'goods go %d' % best['Number']))
    if here is None or not t['Cargo']:
        for s in (trade.site(content, '17'), trade.site(content, '49'), trade.site(content, '20')):
            if s and (here is None or s['Id'] != here['Id']):
                out.append(move('Connect to %s (fee %d)' % (s['Name'], s['Fee']), 'goods go %d' % s['Number']))
    if t['Intel'] and (here is None or not here['Broker']):
        broker = trade.site(content, '20')
        out.append(move('Go to a data broker with your %d file%s' % (len(t['Intel']), '' if len(t['Intel']) == 1 else 's'), 'goods go %d' % broker['Number']))
    out.append(move('All fifty markets', 'goods sites'))
    out.append(move('Storage: rent a bigger place', 'goods rent'))
    if t['Warehouse'] != 'none':
        out.append(move('Warehouse upgrades', 'goods upgrade'))
    ev = trade.event(state, content)
    title = 'THE TRADE NET. %s%s Space %d of %d.%s' % (('At %s. ' % here['Name']) if here else 'Not connected. ', (ev['Text'] + ' ') if ev else '',
                                                      trade.used(state, content), trade.space(state, content), ''.join(' ' + x for x in full[:2]))
    return {'Title': title, 'Moves': out, 'Keypad': None}


DEALER_PAGE = 12            # things to a page on the dealers screen (Gandor 2026-11-30 21:18: click-first, not a 26-line list)
DEALER_KINDS = ('cyberware', 'wetware', 'skill chips', 'gadgets', 'consumables')    # the order they are shown in, after what you carry


def _dealer_rows(game):
    """Every line of the dealers screen before it is cut into pages (N11b, regrouped N11d): first what you carry that
    can be used, then every thing some dealer will sell you now, at the cheapest seller open to you, by kind in
    DEALER_KINDS' order (any other kind after), cheapest first within a kind. What you cannot afford is left off."""
    from . import gear
    state, content = game['State'], game['Content']
    out = []
    for item_id, n in sorted(gear.have(state).items()):
        it = gear.item(content, item_id)
        if it is not None and n > 0 and any(r['Kind'] == 'U' for r in gear.live_rows(content, it)):
            out.append(move('Use %s (%s)' % (it['Name'], it['Reads']), 'gear use %s' % it['Id'], 'It is used up.'))
    offers = []
    for it in gear.book(content)['Items'].values():
        if not gear.for_you(content, it) or gear.perk_held(state, content, it) or gear.does_nothing_for(state, content, it):
            continue
        rows = [s for s in gear.sellers(state, content, it) if s['Open'] and s['Price'] <= int(state['Credits'])]
        if rows:
            s = min(rows, key=lambda r: (r['Price'], r['Id']))
            kind = DEALER_KINDS.index(it['Kind']) if it['Kind'] in DEALER_KINDS else len(DEALER_KINDS)
            offers.append((kind, s['Price'], it['Id'], it, s))
    for _, _, _, it, s in sorted(offers, key=lambda o: o[:3]):
        cost = int(it.get('Humanity', 0))
        out.append(move('%s: %s, %d cr%s. %s' % (s['Name'], it['Name'], s['Price'], ', humanity -%d' % cost if cost else '', it['Reads']),
                        'dealer %s buy %s' % (s['Id'].split('-', 1)[-1], it['Id']),
                        'It costs %d humanity and is not taken out again.' % cost if it['Kind'] in gear.BODY else ''))
    return out


def _page_count(rows):
    return max(1, -(-len(rows) // DEALER_PAGE))


def dealer_pages(game):
    """How many pages the dealers screen has now (never fewer than one)."""
    return _page_count(_dealer_rows(game))


def _paged(rows, page, name, title):
    """One page of a long list: DEALER_PAGE moves, then 'More (page n of N)' and 'Back to page n', which open the
    screen '<name>:<n>'. A page past the end (you bought or started something, the list got shorter) is the last page.
    The title says the page only when there is more than one."""
    pages = _page_count(rows)
    page = min(max(1, int(page)), pages)
    out = rows[(page - 1) * DEALER_PAGE:page * DEALER_PAGE]
    if page < pages:
        out.append(move('More (page %d of %d)' % (page + 1, pages), 'screen:%s:%d' % (name, page + 1)))
    if page > 1:
        out.append(move('Back to page %d' % (page - 1), 'screen:%s:%d' % (name, page - 1)))
    if pages > 1:
        title += ' Page %d of %d.' % (page, pages)
    return {'Title': title, 'Moves': out, 'Keypad': None}


PAGED = ('dealers', 'modules')     # the screens whose list is paged; '<name>:<n>' is page n


def _screen_dealers(game, page=1):
    """One page of the dealers screen (N11d)."""
    return _paged(_dealer_rows(game), page, 'dealers', 'The dealers, by kind. %d credits in hand.' % int(game['State']['Credits']))


def _screen_pawn(game):
    state, content = game['State'], game['Content']
    rules = underworld.pawn_rules(content)
    out = []
    for kind, thing_id, name, worth in underworld._sellables(state, content):
        out.append(move('Sell %s (%d cr)' % (name, worth * int(rules['SellPct']) // 100), 'sell %s' % thing_id, 'Dacey keeps it.'))
        out.append(move('Pawn %s (%d cr now)' % (name, worth * int(rules['PawnPct']) // 100), 'pawn %s' % thing_id))
    for ticket in economy.ensure(state).get('Tickets', []):
        if int(ticket['Redeem']) <= int(state['Credits']):
            out.append(move('Redeem %s (%d cr)' % (ticket['Name'], int(ticket['Redeem'])), 'redeem %s' % ticket['Name'].lower()))
    for kind, thing_id, name, worth in underworld.shelf(state, content):
        price = worth * int(rules['ShelfPct']) // 100
        if price <= int(state['Credits']):
            out.append(move('Second-hand %s (%d cr)' % (name.lower(), price), 'secondhand %s' % name.lower()))
    return {'Title': 'Delta Pawn and Loan. Mr. Dacey is watching you over his glasses.', 'Moves': out, 'Keypad': None}


def _screen_den(game):
    state, content = game['State'], game['Content']
    out = []
    stake = min(underworld.max_bet(state, content), max(10, int(state['Credits']) // 10 // 10 * 10))
    if int(state['Credits']) >= 10:
        for key, rules in underworld.den_rules(content).get('Games', {}).items():
            out.append(move('Bet %d on %s (%d%%, pays %dx)' % (stake, key, int(rules['Win']), int(rules['Pays'])), 'bet %d %s' % (stake, key)))
    from . import city
    small = min(50, int(state['Credits']))
    if small >= 10:
        for stat_id in ('breakins', 'snuffouts'):
            if stat_id in city.stats(game['Content']) and city.book_open(state, game['Content'], stat_id):
                s = city.stats(game['Content'])[stat_id]
                for side in ('over', 'under'):
                    out.append(move('Numbers: %d on %s %s %d' % (small, s['Name'].lower(), side, city.line(state, game['Content'], stat_id)), 'numbers %d %s %s' % (small, stat_id, side)))
    shark = underworld.ledger(state) and economy.ensure(state)['Shark']
    if int(shark['Owed']) > 0 and int(state['Credits']) > 0:
        out.append(move('Pay Rook (owe %d)' % int(shark['Owed']), 'pay rook %d' % min(int(shark['Owed']), int(state['Credits']))))
    room = underworld.limit(state, content) - int(shark['Owed'])
    for amount in (200, 500, 1000):
        if amount <= room:
            out.append(move('Borrow %d from Rook (10%% a week)' % amount, 'borrow %d' % amount, 'Rook\'s goons visit if a week goes by unpaid.'))
    return {'Title': 'The Undertow, under the fish market. Coin deals; Rook keeps the back table.', 'Moves': out, 'Keypad': None}


def _screen_bar(game):
    out = [move(label, command) for label, command in bar.moves(game['State'], game['Content'])]
    return {'Title': 'The noodle stand on Neon Row.', 'Moves': out, 'Keypad': None}


def _screen_crew(game):
    state, content = game['State'], game['Content']
    roster = crew.ensure(state)
    out = []
    for record in crew.candidates(state, content):
        out.append(move('Hire %s (%s, %s school, %d cr a job)' % (record['Name'], record['Class'], record['School'] or '-', int(record['Wage'])),
                        'hire %s' % record['Id']))
    for member_id in roster['Roster']:
        record = crew.member_record(content, member_id)
        if record is None:
            continue
        out.append(move('Fire %s (severance)' % record['Name'], 'fire %s' % member_id, '%s leaves for good, and the others will remember it.' % record['Name']))
        if member_id in roster['Seated']:
            out.append(move('Bench %s for the next job' % record['Name'], 'bench %s' % member_id))
        elif len(roster['Seated']) < int(crew.data(content)['Seats']):
            out.append(move('Take %s on the next job (%d cr)' % (record['Name'], int(record['Wage'])), 'seat %s' % member_id))
    if roster['Roster']:
        title = 'Your crew: %d of %d seats on the next job.' % (len(roster['Seated']), int(crew.data(content)['Seats']))
    elif out:
        title = 'Someone will run with you now.'
    else:
        title = 'Nobody in the city will run with you yet.'
    return {'Title': title, 'Moves': out, 'Keypad': None}


def commands(model):
    """The console commands a model offers (the tests check every command a playthrough needs is one of these)."""
    return [m['Command'] for m in model['Moves']]
