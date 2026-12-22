"""console.py - the game as typed lines. Port of the reference's SH.Console.ps1.

command(game, line) is the one entry point: it sends the line to the run or to the board, settles a finished run,
then lets the story speak. It returns the lines to print and never prints, so the window (step 7) and the tests
drive the same game. main() is the plain console.
"""
import os
import re
import sys

from . import VERSION, bar, crew, economy, underworld, files, fight as fight_module, hunter, meatside, rivalrun, content as content_module, deck, factions, jobs, journal, modules, rng, run as run_module, shell, shop, state as state_module, story, system, world, worldlog
from .tuning import tune as _tune

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')


def load_content(data_folder=DATA):
    """The content with the installed modules. A module with an ERROR is left out and named in ModuleProblems."""
    content = content_module.load_content(data_folder)
    content['ModuleProblems'] = modules.load_folder(content, os.path.join(data_folder, 'modules'))
    content['ModuleIndex'] = story.read_module_index(os.path.join(data_folder, 'module_index.json'))
    return content


def new_game(state, content, save_path=''):
    """The saved state plus the content and the run in progress (or None)."""
    if not state['Rivals']:
        state['Rivals'] = worldlog.new_rivals(content)
    deck.update(state, content)
    return {'State': state, 'Content': content, 'SavePath': save_path, 'Run': None, 'Job': None, 'Quit': False, 'Fight': None,
            'Board': None, 'BoardDay': -1, 'SudoTyped': False}


def find_program(programs, text):
    """By Id or by Name, ignoring case. None when there is none."""
    wanted = str(text).lower()
    wanted = wanted.replace(' (stale)', '')
    return next((p for p in programs if wanted in (str(p['Id']).lower(), str(p['Name']).lower(), str(p['Name']).lower().rstrip('+'))), None)


def _protocol(record):
    return str(record.get('Protocol', '') or '')


# ---------------------------------------------------------------- the run on screen

def ice_text(run, node):
    if not (node['Visited'] or node['Id'] in run['Scanned']):
        return 'ICE ?'
    ice = node['Ice']
    if ice is None:
        return 'no ICE'
    condition = 'broken' if ice['Broken'] else 'bypassed' if ice['Bypassed'] else 'ACTIVE'
    protocol = _protocol(ice)
    return '%s (%s %s%s) %s' % (ice['Name'], ice['Type'], ice['Strength'], ', ' + protocol if protocol else '', condition)


def _gauges(run):
    return '  trace %d/%d  alarm %d/%d  deck %d/%d' % (run['Ticks'], run['TraceMax'], run['Alarm'], run['AlarmMax'], run['Integrity'], run['IntegrityMax'])


def _link_line(run, near, scan=False):
    known = near['Visited'] or near['Id'] in run['Scanned']
    mark = ''
    if scan:
        mark = '   OBJECTIVE' if near['Objective'] else ('   data %d' % near['Loot'] if int(near['Loot']) > 0 else '')
    else:
        if near['Visited']:
            mark += '   visited'
        if known and near['Objective'] and not near['Looted']:
            mark += '   OBJECTIVE'
        if known and int(near['Loot']) > 0 and not near['Looted']:
            mark += '   data %d' % near['Loot']
    return '  %-4s %-10s %s%s' % (near['Id'], near['Kind'], ice_text(run, near), mark)


def run_status(run):
    live = run['System']
    lines = ['%s   trace %d/%d   alarm %d/%d   deck %d/%d   shield %d   decoy %d   loot %d' % (
        live['Name'], run['Ticks'], run['TraceMax'], run['Alarm'], run['AlarmMax'], run['Integrity'], run['IntegrityMax'],
        run['ShieldPoints'], run['DecoyCharges'], run['Loot'])]
    here = system.node(live, run['Position'])
    holds = ''
    if here['Looted']:
        holds = '   (copied)'
    elif here['Objective']:
        holds = '   THE OBJECTIVE IS HERE'
    elif int(here['Loot']) > 0:
        holds = '   data worth %d here' % here['Loot']
    lines.append('You are in %s (%s), access %s. %s%s' % (here['Id'], here['Kind'], 'user' if here['Access'] >= 2 else 'guest', ice_text(run, here), holds))
    lines.append('Links:')
    for near_id in system.neighbors(live, run['Position']):
        lines.append(_link_line(run, system.node(live, near_id)))
    lines.append('Loaded:')
    for program in run['Loadout']:
        ready_at = run['ReadyAt'].get(program['Id'])
        ready = 'cooling %d' % (ready_at - run['Ticks']) if ready_at is not None and run['Ticks'] < ready_at else 'ready'
        lines.append('  %-15s %-8s str %s  %-8s ticks %s  noise %s  %s' % (program['Name'], program['Category'], program['Strength'], _protocol(program), program['Ticks'], program['Noise'], ready))
    puzzle = run['Puzzle']
    if puzzle is not None and puzzle.get('Kind', 'code') != 'code':
        from . import puzzles
        lines.append(puzzles.title(puzzle))
    elif puzzle is not None:
        lines.append('HANDSHAKE open against %s on %s: %d guesses left, known %s' % (puzzle['IceName'], puzzle['NodeId'], puzzle['GuessesLeft'], ' '.join(puzzle['Known'])))
        lines.extend(puzzle['History'])
    return lines


RUN_HELP = (
    'scan             read the linked nodes (ls)',
    'connect <node>   move to a linked node (cd)',
    'run <program> [node]   run a loaded program; the program name by itself also works (RustKey n2)',
    '                 a Breaker opens a HANDSHAKE: guess the code, digits 1-6, one tick a guess; abort drops it',
    '                 protocols: brute beats logic, logic beats phantom, phantom beats brute (scan shows the ICE protocol)',
    'escalate         raise your access on this node to user',
    'copy             copy what this node holds (cp)',
    'status           where you are and what is loaded',
    'wait             let one tick pass (sleep); clears cooldowns, costs trace',
    'jackout          leave the system (exit)',
    'man <program>    the manual page',
    'look / ward / call / mend / burn <node>   with a mage on the job: read the ley, quiet the alarm, scout, mend, burn',
    'read [file]      read a file on this node (cat); one tick',
    'jam              jam a rival runner\'s link when they are in reach; once a run',
    'use <item>       use up a one-shot you carry: a coolant can, a trace flare, spare fuses, stay-awake',
)


def help_text(game, arguments, commands):
    """help: the command list and the topics; help <topic>: Scribe's page for it (the first letters are enough)."""
    topics = game['Content'].get('Help') or {}
    if arguments:
        word = arguments[0].lower()
        match = [t for t in topics if t.startswith(word)] or [t for t, v in topics.items() if word in v['Title'].lower()]
        if not match:
            return ['? no help on "%s". Topics: %s' % (arguments[0], ', '.join(topics) or 'none')]
        page = topics[match[0]]
        return [page['Title'].upper(), ''] + list(page['Lines'])
    lines = list(commands)
    if topics:
        lines += ['', 'Help topics (help <topic>): ' + ', '.join(topics)]
    return lines


def protocol_man(protocol):
    return {'brute': 'brute. Strong against logic ICE, weak against phantom ICE.',
            'logic': 'logic. Strong against phantom ICE, weak against brute ICE.',
            'phantom': 'phantom. Strong against brute ICE, weak against logic ICE.'}.get(protocol, 'none. Protocols only matter for Breakers and Stealth.')


def man_page(programs, text):
    program = find_program(programs, text)
    if program is None:
        return ['No manual entry for %s' % text]
    return ['%s(1)' % str(program['Name']).upper(),
            'NAME         %s - %s' % (program['Name'], str(program['Category']).lower()),
            'SYNOPSIS     run %s [node]' % program['Name'],
            'DESCRIPTION  %s' % program['Description'],
            '             strength %s, memory %s, %s tick(s), cooldown %s, noise %s, tier %s' % (program['Strength'], program['MemoryCost'], program['Ticks'], program['Cooldown'], program['Noise'], program['Tier']),
            'PROTOCOL     %s' % protocol_man(_protocol(program)),
            'BUGS         Report to the fence you bought it from. Good luck.']


PUZZLE_VERBS = ('rot', 'pick', 'tune', 'probe', 'flag', 'hint')


def puzzle_board(run, legend=True):
    """The open drawn puzzle as text lines (nothing for the code handshake or when none is open)."""
    puzzle = run['Puzzle'] if run is not None else None
    if puzzle is None or puzzle.get('Kind', 'code') == 'code':
        return []
    from . import puzzles
    return puzzles.board(puzzle, legend)


def run_command(game, line):
    """One typed line during a run. Around the run's own commands this adds what a player with no picture needs
    (Gandor 2026-11-30): B2 can be typed where the board says B2; grid prints the open puzzle's board; and when the
    game is being played as text (game['TextBoard'], set by the plain console) the board is printed whenever a
    puzzle opens, after every move on it, and with status."""
    run = game['Run']
    words = str(line).split()
    verb = words[0].lower() if words else ''
    if verb in ('rot', 'pick', 'probe', 'flag') and len(words) == 2:
        from . import puzzles
        line = ' '.join([verb] + puzzles.cell_words(words[1:]))
    if verb == 'grid':
        board = puzzle_board(run)
        if not board:
            return ['No drawn puzzle is open. A code handshake has no board: status shows what is known.']
        from . import puzzles
        return [puzzles.title(run['Puzzle'])] + board
    before = run['Puzzle']
    lines = _run_command(game, line)
    if game.get('TextBoard') and game['Run'] is run and run['Status'] == 'active' and run['Puzzle'] is not None:
        if run['Puzzle'] is not before or verb == 'status':
            lines = lines + puzzle_board(run)                  # a first look: with the two lines that explain the marks
        elif verb in PUZZLE_VERBS:
            lines = lines + puzzle_board(run, legend=False)
    return lines


def _gear_gives(state, content, implant_id):
    from . import gear
    return gear.implant_held(state, content, implant_id)


def _gear_in_run(game, arguments):
    from . import gear
    return gear.run_item(game['State'], game['Content'], ' '.join(arguments)) if arguments else None


def _run_command(game, line):
    """One typed line during a run. Returns the lines to print."""
    run = game['Run']
    live = run['System']
    try:
        parsed = shell.parse(line)
    except shell.ShellError as error:
        return ['? %s' % error]
    verb, arguments = parsed['Verb'], list(parsed['Arguments'])
    if verb == '':
        return []
    # a loaded program's name by itself means "run" it: RustKey n2 is the same as run RustKey n2
    if not shell.is_verb(verb) and find_program(run['Loadout'], verb) is not None:
        arguments, verb = [verb] + arguments, 'run'
    if verb == 'status':
        return run_status(run)
    if verb in ('quit', 'save'):
        return ['You are jacked in. jackout (or exit) leaves the system; quit and save work from the board.']
    puzzle = run['Puzzle']
    if puzzle is not None and puzzle.get('Kind', 'code') != 'code' and verb in ('rot', 'pick', 'tune', 'probe', 'flag', 'hint'):
        from . import puzzles                             # circuit, breach, wave (owner 00:27-00:34)
        result = puzzles.act(run, [verb] + arguments)
        lines = [result['Text']] if result['Text'] else []
        if not result['Ok'] and result['Reason'] not in ('', 'failed'):
            lines.append('! %s' % result['Reason'])
        if run['Status'] == 'active':
            lines.append(_gauges(run))
        return lines
    if puzzle is not None:
        # a handshake is open: digits are a guess, abort drops it; help, man, uptime and jackout still work
        if re.match(r'^[0-9]+$', verb) and puzzle.get('Kind', 'code') == 'code':
            result = run_module.guess(run, verb)
            lines = [result['Text']] if result['Text'] else []
            if not result['Ok'] and result['Reason'] not in ('', 'failed'):
                lines.append('! %s' % result['Reason'])
            if run['Status'] == 'active':
                lines.append(_gauges(run))
            return lines
        if verb == 'abort':
            result = run_module.abort_handshake(run)
            lines = [result['Text']] if result['Text'] else []
            if run['Status'] == 'active':
                lines.append(_gauges(run))
            return lines
        if verb not in ('help', 'man', 'uptime', 'jackout'):
            if puzzle.get('Kind', 'code') != 'code':
                from . import puzzles
                kind = puzzle.get('Kind', '')
                accepts = {'circuit': 'rot <tile>, connect', 'breach': 'pick <tile>', 'wave': 'tune f|a|p +|-', 'mines': 'probe <tile>, flag <tile>'}.get(kind, '')
                return ['That is not a move this lock takes. It takes: %sgrid, hint, abort. %s' % ((accepts + ', ') if accepts else '', puzzles.title(puzzle))]
            return ['Finish the handshake first: %d digits (1-%d), or abort. %d guesses left, known %s.' % (puzzle['Length'], puzzle['Symbols'], puzzle['GuessesLeft'], ' '.join(puzzle['Known']))]
    if verb == 'sudo':
        run['Alarm'] = max(0, min(run['AlarmMax'], run['Alarm'] + 1))
        game['SudoTyped'] = True
        return ['%s is not in the sudoers file. This incident will be reported. (alarm +1)' % game['State']['Handle']]
    if verb == 'man' and arguments:
        return man_page(run['Loadout'], arguments[0])
    if verb == 'uptime':
        return ['  trace %d/%d, alarm %d, %d node(s) visited, 1 user' % (run['Ticks'], run['TraceMax'], run['Alarm'], len([n for n in live['Nodes'] if n['Visited']]))]
    if verb == 'help':
        return help_text(game, arguments, RUN_HELP)

    lines = []
    if verb == 'scan':
        scanner = find_program(run['Loadout'], arguments[0]) if arguments else next((p for p in run['Loadout'] if p['Category'] == 'Scanner'), None)
        if scanner is None:
            return ['? no scanner loaded']
        result = run_module.run_program(run, str(scanner['Id']))
    elif verb == 'connect':
        if not arguments:
            return ['? connect to which node: %s' % ', '.join(system.neighbors(live, run['Position']))]
        try:
            result = run_module.move(run, arguments[0])
        except system.SystemError_ as error:
            return ['? %s' % error]
    elif verb == 'run':
        if not arguments:
            return ['? run which program']
        program = find_program(run['Loadout'], arguments[0])
        if program is None:
            return ['? not loaded: %s' % arguments[0]]
        target = arguments[1] if len(arguments) >= 2 else ''
        if target == '' and program['Category'] in ('Breaker', 'Stealth'):
            # no target typed: if exactly one node in reach has ICE this program can work on, use it
            choices = []
            for reach_id in [run['Position']] + system.neighbors(live, run['Position']):
                ice = system.node(live, reach_id)['Ice']
                if run_module.ice_active(ice) and (program['Category'] == 'Breaker' or ice['Type'] == 'Sentry'):
                    choices.append(str(reach_id))
            if len(choices) == 1:
                target = choices[0]
            elif choices:
                return ['? which node: %s   (for example: run %s %s)' % (', '.join(choices), program['Name'], choices[0])]
            else:
                return ['? %s has nothing to work on from here. It needs active ICE on this node or a linked one.' % program['Name']]
        try:
            result = run_module.run_program(run, str(program['Id']), target)
        except system.SystemError_ as error:
            return ['? %s' % error]
    elif verb == 'disarm':
        from . import netdepth
        result = netdepth.disarm(run, arguments[0] if arguments else '')
    elif verb == 'escalate':
        result = run_module.escalate(run)
    elif verb == 'copy':
        result = run_module.copy(run)
    elif verb == 'jackout':
        result = run_module.jack_out(run)
    elif verb == 'wait':
        result = run_module.wait(run)
    elif verb == 'jam':
        lines = rivalrun.jam(game['Content'], run)
        if run.get('Rival') and run['Rival'].get('Jammed'):
            from . import rivals
            rivals.crossed(game['State'], run['Rival'].get('Id'), 1, 'you jammed their link')
        lines.extend(rivalrun.step(game['State'], game['Content'], run))
        lines.extend(hunter.step(game['State'], game['Content'], run))
        if run['Status'] == 'active':
            lines.append(_gauges(run))
        return lines
    elif verb == 'read':
        lines = files.read(game['State'], run, arguments[0] if arguments else '')
        lines.extend(hunter.step(game['State'], game['Content'], run))
        if run['Status'] == 'active':
            lines.append(_gauges(run))
        return lines
    elif verb == 'use' and _gear_in_run(game, arguments) is not None:      # a dealer's one-shot (the RunUse hook, N13)
        from . import gear
        result, said = gear.use_in_run(game['State'], game['Content'], run, _gear_in_run(game, arguments))
        if not int(result['Ticks']):                    # nothing on the clock: nothing in the system moves
            lines = said + ([str(result['Text'])] if result['Text'] else [])
            if run['Status'] == 'active':
                lines.append(_gauges(run))
            return lines
        lines = said
    elif verb == 'use':
        lines = crew.use_item(game['State'], game['Content'], arguments[0] if arguments else '', run)
        if run['Status'] == 'active':
            lines.append(_gauges(run))
        return lines
    elif verb in ('stall', 'drone'):                     # SH2: the street while the net runs
        from . import party
        lines = party.street_command(game['State'], game['Content'], run, verb, arguments)
        lines.extend(hunter.step(game['State'], game['Content'], run))
        lines.extend(meatside.step(game['State'], game['Content'], run))
        if run['Status'] == 'active':
            lines.append(_gauges(run))
        return lines
    elif verb in crew.SPELL_ORDER:
        lines = crew.cast(game['State'], game['Content'], run, verb, arguments[0] if arguments else '',
                          sure=[str(a).lower() for a in arguments[1:]] == ['yes'])
        if verb == 'ward' and lines and not lines[0].startswith('!') and hunter.hold(run, int(hunter.rules(game['Content']).get('WardHold', 4))):
            lines.append('  The ward holds the hunter where it is.')
        if verb == 'ward' and lines and not lines[0].startswith('!') and meatside.ward(run, int(meatside.rules(game['Content']).get('WardTicks', 5))):
            lines.append('  The ward settles on the stairwell door too. Whoever is out there slows down.')
        lines.extend(hunter.step(game['State'], game['Content'], run))
        lines.extend(meatside.step(game['State'], game['Content'], run))
        if run['Status'] == 'active':
            lines.append(_gauges(run))
        return lines
    else:
        return ['? unknown command: %s  (type help; to use a program, type its name)' % verb]

    if result['Text']:
        lines.append(str(result['Text']))
    lines.extend(run.pop('Rolls', []))                 # the roll behind the result (owner 17:20)
    if verb == 'scan' and result['Ok']:
        for near_id in system.neighbors(live, run['Position']):
            lines.append(_link_line(run, system.node(live, near_id), scan=True))
        lines.extend(crew.hum_lines(game['State'], game['Content'], run, [run['Position']] + system.neighbors(live, run['Position'])))
    if not result['Ok'] and result['Reason'] not in ('', 'failed'):
        lines.append('! %s' % result['Reason'])
    if verb == 'connect' and result['Ok']:
        lines.extend(files.listing(game['State'], run))
    lines.extend(rivalrun.step(game['State'], game['Content'], run))           # the rival walks (the diehard pass)
    lines.extend(hunter.step(game['State'], game['Content'], run, moving=(verb == 'connect' and result['Ok'])))   # ICE that hunts you
    lines.extend(meatside.step(game['State'], game['Content'], run))           # the body in the stairwell
    from . import netdepth
    lines.extend(netdepth.pushback(game['State'], game['Content'], run))       # the system fights back (owner 00:27)
    if run['Status'] == 'active':
        lines.append(_gauges(run))
    return lines


# ---------------------------------------------------------------- the board

BOARD_HELP = (
    'board                       the jobs; a job number connects',
    'party                       who plays what (SH2); party take <name>|me, party order <name> plan|judgement|ask,',
    '                            party role <role>, party watch on|off, party spotlight me|bots, party step',
    'case <job>                  a Face cases a job first: trace limit +5, the desk friendlier (50 cr)',
    'shop / buy <program>        programs for sale, buy one',
    'load <p> <p> ...            choose the loadout (memory is the limit)',
    'parts / buy <part>          deck parts: memory, integrity, trace, cooling',
    'implants / buy <implant>    cyberware. Costs humanity. Some systems need a jack.',
    'insure <none|basic|standard|platinum>   Brightwater cover, billed every 7th day',
    'pay <amount>                pay down clinic debt',
    'market / trade buy|sell <ticker> <n>    the exchange (needs the Osric account)',
    'feed                        the news. Rivals, markets, the city.',
    'sheet                       your character sheet; achievements lists what you have earned',
    'journal [what] [n]          why things moved: money, standing, heat, humanity, xp',
    'standing                    your rank with each faction and what it means',
    'skills / train <skill>      your skills; spend a skill point',
    'deck / unfit <part>         where the deck\'s numbers come from; take a part out',
    'man <program>               the manual page',
    'rest                        sleep a day: heat -1, humanity +1',
    'modules / start <id> / leave   side-campaigns; their jobs show on the board',
    'crew / hire <name> / seat <name> / bench <name>   who rides with you on the next job',
    'recap                       the story so far',
    'items / use <item>          what you found on jobs: a keycard, a cut stone, a chip to sell',
    'tune <program>              a tinker rewrites a breaker or stealth program: strength +1 (twice at most)',
    'bar / rumour / drink <rival>   the noodle stand: buy a round for a rumour; drink with a rival and they will not race you',
    'uptime                      you know what this does',
    'classic on|off              off (default): Breakers open the ICE\'s puzzle. on: the old dice roll.',
    'puzzles code|mixed          code: every ICE is a code handshake (play by ear). mixed: each ICE its own puzzle.',
    'save / quit',
)


def _needs_jack(state, job):
    if int(job['Tier']) < 3 or 'imp-jack' in state['Implants'] or job.get('Jackless') is True:
        return False
    from . import party                                   # SH2: a crew decker (Sable, Kit, Nyx) brings her own jack
    return party.primary(state) == 'decker' and party.ensure(state)['Control'] == 'you'


def board_text(game):
    state = game['State']
    programs = game['Content']['Programs']
    lines = ['%s   level %d   day %d   credits %d   heat %d/20   cover %s%s%s' % (state['Handle'], state['Level'], state['Day'], state['Credits'], state['Heat'], state['Insurance'], '   DEBT %d' % state['Debt'] if int(state['Debt']) > 0 else '',
                                                                          '   [%s]' % str(state.get('Difficulty', 'normal')).upper() if str(state.get('Difficulty', 'normal')) != 'normal' else ''),
             'Deck: memory %d/%d, integrity %d. Loaded: %s' % (shop.loadout_memory(programs, state['Deck']['Loaded']), state['Deck']['MemoryMax'], state['Deck']['Integrity'], ', '.join(state['Deck']['Loaded'])),
             'Jobs:']
    for number, job in enumerate(jobs.board(game), 1):
        tag = '' if job.get('Generated') else '  [story]'
        if 'Encounter' in job:
            tag = '  [%s]' % job['Encounter']
        if _needs_jack(state, job):
            tag += '  (needs a broadband jack)'
        from . import briefing
        hard = briefing.difficulty(game, job)
        lines.append('  %d. %-34s tier %s   pays %5d   %-7s %s%s' % (number, job['Name'], job['Tier'], job['Payout'], hard['Word'] if hard else '', job['Brief'], tag))
        if job.get('Parts'):                              # SH2 crew job: who plays each part
            from . import crewjobs
            lines.append('       Crew job: %s.' % crewjobs.plan_text(state, game['Content'], job))
            need = jobs.special_needs(state, game['Content'], job)
            if need:
                lines.append('       Needs a %s on the crew (hire and seat one: crew).' % need)
        ways = [w['Id'] for w in crew.obstacle_ways(state, game['Content'], job) if w['Id'] != 'asis']
        if ways and not _needs_jack(state, job):
            lines.append('       In the way: %s. Get past it with %s, or type %d to go in anyway.' % (
                crew.obstacle(state, game['Content'], job)['Tag'], ', '.join('%d %s' % (number, w) for w in ways), number))
    lines.append('Type a job number to connect. Also: shop, buy, load, parts, implants, insure, market, feed, sheet, rest, save, quit, help.')
    return lines


def uptime_text(state):
    load = int(state['Heat']) / 20
    return ' up %d days since last flatline,  %d runs,  load average: %.2f, %.2f, %.2f' % (int(state['Day']) - int(state['LastFlatlineDay']), state['Runs'], load, load * 0.8, load * 0.6)


def save_game(game):
    if game['SavePath'] == '':
        return '? no save file set'
    state_module.save(game['State'], game['SavePath'])
    return 'Saved to %s' % game['SavePath']


def _take(game, number_text, approach=''):
    state, content = game['State'], game['Content']
    lines = []
    open_jobs = jobs.board(game)
    if not re.match(r'^\d+$', str(number_text)) or not (1 <= int(number_text) <= len(open_jobs)):
        return ['? no such job. Type a number from the board.']
    job = open_jobs[int(number_text) - 1]
    is_encounter = 'Encounter' in job
    if is_encounter and job['EncounterKind'] == 'social':
        return story.social_encounter(state, content, job, approach)
    if _needs_jack(state, job):
        return ['! that system needs a broadband jack. See implants.']
    from . import party
    if party.holder(state, content, 'decker') is None:      # SH2: somebody has to run the net
        out = next(('%s is in the clinic until day %d. Rest until then, or hire and seat another decker (crew).' % (crew.member_record(content, m)['Name'], int(crew.condition(state, m)['OutUntil']))
                    for m in crew.ensure(state)['Roster'] if crew.member_record(content, m) and crew.member_record(content, m)['Class'] == 'Decker'
                    and m in crew.ensure(state)['Seated'] and not crew.available(state, m)), 'Hire and seat a decker (crew).')
        return ['! nobody on the next job can run the net. %s' % out]
    if not approach and party.primary(state) != 'decker':   # SH2 spotlight: your role takes your part by default
        approach = {'gun': 'fight', 'mage': 'ward', 'face': 'talk', 'rigger': 'drone'}.get(party.primary(state), '')
    need = jobs.special_needs(state, content, job)
    if need:
        return ['! %s wants a %s on the crew for this one. Seat one (crew) and come back.' % (job['Special']['From'], need)]
    # a copy of each record: what this run adds to a program is this run's, not the program's (GEM-551)
    loadout = [dict(economy.as_run(state, content, crew.tuned_record(state, p))) for p in (find_program(content['Programs'], program_id) for program_id in state['Deck']['Loaded']) if p is not None]
    live = system.new_instance(job, content['Ice'])
    from . import perks
    harder = perks.value(state, 'TargetIce', str(job.get('Faction', '')), content)
    harder += int(job.get('IceBonus', 0))                 # a rival's own rig: their skill in their ICE
    if harder:                                            # a faction that hates you runs its ICE harder (factions pass)
        for node in live['Nodes']:
            if node['Ice'] is not None:
                node['Ice']['Strength'] = int(node['Ice']['Strength']) + harder
        lines.append('They know your handle in here. Every ICE is %d harder.' % harder)
    crew.lay_ley(state, content, live)
    files.place(state, content, live, job)
    trace_max = 40 + int(state['Deck']['TraceBonus']) + economy.performance(state, content)[1]     # satisfaction: focus
    if is_encounter and int(job['TraceMax']) > 0:
        trace_max = int(job['TraceMax']) + int(state['Deck']['TraceBonus'])       # a chase has a short trace
    perks = [perk for implant, perk in (('imp-reflex', 'reflex'), ('imp-buffer', 'buffer'), ('imp-eyes', 'eyes')) if implant in state['Implants']]
    from . import gear
    perks += [perk for perk in gear.run_perks(state, content) if perk not in perks]     # wetware that gives the same perk (the RunPerk hook, N18): never twice
    if int(state['Deck']['Cooling']) > 0:
        perks.append('cooling')
    if state['Rush'] is True:
        perks.append('rush')
    flags = list(state['Flags'])
    if 'friday-deploy' in flags:
        perks.append('friday')
        state['Flags'] = [f for f in state['Flags'] if f != 'friday-deploy']
    if 'legacy-day' in flags and int(job['Tier']) == 1:
        for node in live['Nodes']:
            if node['Ice'] is not None and node['Ice']['Type'] == 'Barrier':
                node['Ice']['Broken'] = True
        state['Flags'] = [f for f in state['Flags'] if f != 'legacy-day']
        lines.append('Every Barrier in here has the same default password. They are open.')
    if 'cert-day' in flags and job.get('Faction') == 'corvid':
        for node in live['Nodes']:
            if node['Ice'] is not None and node['Ice']['Type'] == 'Barrier':
                node['Ice']['Strength'] = max(1, int(node['Ice']['Strength']) - 2)
        state['Flags'] = [f for f in state['Flags'] if f != 'cert-day']
        lines.append('The expired certificate is still expired. Corvid Barriers are weaker tonight.')
    from . import chrome, difficulty                      # attributes, skills (modified), chrome, plugins (owner 00:14-00:22)
    mods = chrome.run_mods(state, content)
    level = difficulty.rules(state, content)               # Easy, Normal, Hard, Master (owner 00:53)
    mods['Trace'] = int(mods['Trace']) + int(level['Trace'])
    mods['Guesses'] = int(mods['Guesses']) + int(level['Budget'])
    from . import perks as perks_module
    mods['Reveal'] = max(0, int(mods['Reveal']) + int(level['Hints']) + perks_module.value(state, 'PuzzleHints', content=content))      # the deck tinker
    mods['Surveil'] = int(mods.get('Surveil', 0)) + perks_module.value(state, 'ScanBonus', content=content)                         # the dropout
    mods['Quick'] = int(mods['Quick']) + int(level['Hunter'])
    for program in loadout:
        if program['Category'] == 'Breaker' and mods['BreakerPlus']:
            program['Strength'] = int(program['Strength']) + int(mods['BreakerPlus'])
        if program['Category'] == 'Stealth' and mods['StealthPlus']:
            program['Strength'] = int(program['Strength']) + int(mods['StealthPlus'])
    game['Run'] = run_module.new_run(live, loadout, trace_max=trace_max + int(mods['Trace']), integrity=int(state['Deck']['Integrity']) + int(mods['Integrity']),
                                     perks=perks, handshake=state['Classic'] is not True)
    game['Run']['Mods'] = mods
    game['JobLevel'] = difficulty.level(state)             # the job pays by the level it was taken at (GEM-551)
    from . import party as party_module
    net_hand = party_module.holder(state, content, 'decker')
    if net_hand is not None and not net_hand['You'] and not net_hand.get('Freelance'):     # SH2: her skills on your deck
        from . import crewlife
        more = crewlife.bonus(state, content, net_hand['Id'], 'net')
        if more > 0:
            game['Run']['TraceMax'] = int(game['Run']['TraceMax']) + more
    if party_module.cased(state, job):                    # SH2: the Face cased it
        game['Run']['TraceMax'] = int(game['Run']['TraceMax']) + party_module.LEGWORK_TRACE
        game['Run']['Cased'] = True
        state['Cased'] = [c for c in state.get('Cased', []) if c != str(job['Id'])]
    game['Run']['DcShift'] = int(level['Dc'])
    game['Run']['PuzzleMode'] = str(state.get('Puzzles', 'mixed'))     # 'code': every ICE a code handshake (a read-aloud player's choice)
    from . import netdepth
    netdepth.lay(state, content, game['Run'], job)                     # traps, mirrors, auto-breaks, combos, pushback (owner 00:27-00:32)
    game['Run']['Health'] = int(game['Run']['Health']) + int(mods['Health'])
    game['Run']['RerollLeft'] = int(game['Run']['RerollLeft']) + int(mods['Rerolls'])
    lines.extend(chrome.burn_charges(state, content))
    from . import gear
    lines.extend(gear.job_taken(state, game['Run'], content))     # a patch used for this run is in its numbers now, and spent; a crash lands
    game['Job'] = job
    if job.get('Finale'):                                 # SH2: an act's finale opens with its brief (Shakespeare, batch 3)
        from . import crewjobs
        lines.extend(crewjobs.brief_lines(state, content, job))
    jobs.take_special(state, job)
    lines.extend(crew.start_job(state, content, game['Run']))
    rigger = next((r for r in game['Run'].get('Crew', []) if r.get('Class') == 'Rigger'), None)
    if rigger is not None:                            # SH2: the Rigger's drone maps the first nodes from outside
        from . import getaway
        lines.extend(getaway.scout(state, content, game['Run'], dict(rigger, You=rigger['Id'] == 'you')))
    if job.get('Parts'):                                  # SH2 crew job: its parts, in order, before the net
        game['Run']['PartsLeft'] = [p for p in job['Parts'] if p != 'run']
        # a bargain made is a bargain paid (Gandor 2026-11-30 21:18, N9b): the advance and the negotiation use are done
        # at the door of a crew job too. Its parts used to return from here before either. The rival and the stairs
        # are NOT added to a job whose parts pause it; they stay as they were.
        lines.extend(world.use_skill(state, content, 'negotiation', 'took ' + str(job['Name'])))
        from . import contracts
        lines.extend(contracts.taken(state, content, job))
        game['Run']['DoorDone'] = True
        lines.extend(_advance_parts(game, game['Run']))
        if game['Run'] is None:
            return lines                                  # the desk or the floor first; the run waits
    elif approach == 'fight' and 'fight' in [w['Id'] for w in crew.obstacle_ways(state, content, job)]:
        # the floor first; the run waits. What every other way in does at the door is done here and when the floor is
        # settled (Dexter 2026-11-30 19:19, Gandor G6: this return used to skip all four, so a Gun never met a rival,
        # never had the stairs, and never got an advance she had given up base pay for)
        lines.extend(world.use_skill(state, content, 'negotiation', 'took ' + str(job['Name'])))
        from . import contracts
        lines.extend(contracts.taken(state, content, job))
        game['Run']['FloorFirst'] = True
        return lines + _start_floor(game, job, game['Run'])
    mage_you = crew._seated(state, content, 'Mage')
    street_ritual = (approach == 'ward' and mage_you is not None and (crew.is_you(mage_you) or party.controls(state, mage_you['Id']))
                     and 'ward' in [w['Id'] for w in crew.obstacle_ways(state, content, job)])
    face = crew.fixer(state, content)
    street_desk = (approach == 'talk' and face is not None and (crew.is_you(face) or party.controls(state, face['Id']))
                   and 'talk' in [w['Id'] for w in crew.obstacle_ways(state, content, job)])
    if not street_desk and not street_ritual:          # SH2: a Face you play talks at the desk, a Mage reads the crossing
        lines.extend(crew.get_past(state, content, game['Run'], job, approach))       # the street first (Wasteland pass 1)
    lines.extend(rivalrun.enter(state, content, game['Run'], job))               # a rival in here too (the diehard pass)
    meatside.arm(state, content, game['Run'], job)                                # and maybe someone on the stairs
    if not game['Run'].pop('DoorDone', False):                                   # a crew job did these two at its door (N9b)
        lines.extend(world.use_skill(state, content, 'negotiation', 'took ' + str(job['Name'])))
        from . import contracts
        lines.extend(contracts.taken(state, content, job))                       # the advance on the terms (owner 00:09)
    lines.append('Connecting to %s. %s' % (job['Name'], job['Brief']))
    decker = party.holder(state, content, 'decker')
    if decker is not None and not decker['You']:
        if decker.get('Freelance'):
            lines.append('Nobody on your crew can run the net today. %s, a freelancer, takes it for %d%% of the pay.' % (decker['Name'], party.FREELANCE_CUT))
        lines.append('%s jacks in with your deck. %s' % (decker['Name'], 'Her bot plays the run; click her portrait (or party take %s) to play it yourself.' % decker['Id']
                                                         if party.run_is_played_by_bot(state, content) else 'You are playing her part.'))
    else:
        lines.append('You are in. Type help for the commands; ls scans the linked nodes.')
    lines.extend(run_status(game['Run']))
    if street_ritual:
        from . import ritual
        kind = crew.obstacle(state, content, job)
        game['Ritual'] = ritual.new_ritual(state, content, game['Run'], dict(mage_you, You=crew.is_you(mage_you)), kind)
        game['Run'] = None
        lines.append('')
        lines.append('THE CROSSING. Before the net: %s. %s' % (kind['Tag'], 'Your part: the ward.' if crew.is_you(mage_you) else 'You are playing %s\'s part: the ward.' % mage_you['Name']))
        lines.append(ritual.title(game['Ritual']))
    if street_desk:
        from . import desk as desk_module
        kind = crew.obstacle(state, content, job)
        game['Desk'] = desk_module.new_desk(state, content, job, dict(face, You=crew.is_you(face)), game['Run'])
        game['Desk']['Kind'] = kind
        game['Run'] = None
        lines.append('')
        lines.append('THE DESK. Before the net: %s. %s' % (kind['Tag'], 'Your part: the talk.' if crew.is_you(face) else 'You are playing %s\'s part: the talk.' % face['Name']))
        lines.append(desk_module.title(game['Desk']))
    return lines


def _spotlight(game, part, who_id, who_name):
    """SH2 spotlight: a crew job's spotlight part is yours to play whoever plays that role. Control comes to you as it
    starts (party.py), and goes back when it ends. Settings > 'Let the bots take spotlight parts' turns it off."""
    from . import party
    state = game['State']
    p = party.ensure(state)
    if (game['Job'] or {}).get('Spotlight') != part or who_id == 'you' or p.get('Watch') or p.get('SpotlightBots'):
        return []
    party.take_control(state, who_id)
    p['SpotTaken'] = True
    return ['SPOTLIGHT. This part is yours: you play %s. (Settings > Let the bots take spotlight parts.)' % who_name]


def _spot_back(game):
    from . import party
    p = party.ensure(game['State'])
    if p.get('SpotTaken'):
        p['SpotTaken'] = False
        party.take_control(game['State'], 'you')


def _start_floor(game, job, run):
    """The Gun goes in first: the run waits, paused, until the floor is settled (fight.py). Returns lines."""
    state, content = game['State'], game['Content']
    from . import party
    gun = crew._seated(state, content, 'Gun')
    if gun is None:                                       # your Gun walked: the wage is due as the job starts, and you did not have it
        game['Run'], run['Status'] = run, 'jackedout'
        return ['There is nobody left to go in first. You call it off.'] + _settle_after(game, run)
    game['Fight'] = fight_module.new_fight(state, content, job, gun, run)
    game['Run'] = None
    kind = crew.obstacle(state, content, job)
    floor_text = 'THE WAREHOUSE. Somebody\'s crew is sitting on the cargo.' if job.get('CrewJob') == 'warehouse' else 'THE FLOOR. Guards between the crew and the server room.'
    lines = [kind['Text'] if kind else floor_text]
    lines.extend(_spotlight(game, 'fight', gun['Id'], gun['Name']))
    if crew.is_you(gun):
        decker = party.holder(state, content, 'decker')
        lines.append('You go in first. %s waits in the stairwell with the deck.' % (decker['Name'] if decker else 'Your decker'))
    else:
        lines.append('%s goes in first. You wait in the stairwell with the deck.' % gun['Name'])
    lines.append('%d guards on the floor. %s has %d AP a turn.' % (len(game['Fight']['Guards']), gun['Name'], game['Fight']['Ap']))
    return lines


def _advance_parts(game, run):
    """SH2 crew jobs: the next parts of the job, in order. The ward is laid at once; the desk and the floor pause the
    run (game['Desk'], game['Fight']) and come back here when they are done. When no part is left the run is on."""
    state, content = game['State'], game['Content']
    from . import crewjobs, desk as desk_module, party
    lines = []
    while run.get('PartsLeft'):
        part = run['PartsLeft'].pop(0)
        if part == 'ward':                                # the crossing: the Mage anchors a ward (ritual.py), played or botted
            mage_ = crew._seated(state, content, 'Mage')
            if mage_ is None:
                continue
            from . import ritual
            game['Ritual'] = ritual.new_ritual(state, content, run, dict(mage_, You=crew.is_you(mage_)))
            game['Run'] = None
            spot = _spotlight(game, 'ward', mage_['Id'], mage_['Name'])
            plays = 'Your part: the ward.' if crew.is_you(mage_) else ('%s reads the ley (%s).' % (mage_['Name'], 'you are playing her part' if party.controls(state, mage_['Id'])
                                                                                                else 'her bot; click her face to read it yourself'))
            return lines + spot + ['THE CROSSING. The building sits on the old power. ' + plays, ritual.title(game['Ritual'])]
        elif part == 'talk':
            who = crew.fixer(state, content)
            if who is None:
                continue
            game['Desk'] = desk_module.new_desk(state, content, game['Job'] or {}, dict(who, You=crew.is_you(who)), run)
            game['Run'] = None
            lines.extend(_spotlight(game, 'talk', who['Id'], who['Name']))
            plays = 'Your part: the talk.' if crew.is_you(who) else ('%s talks (%s).' % (who['Name'], 'you are playing her part' if party.controls(state, who['Id'])
                                                                                              else 'her bot; click her face to talk yourself'))
            opener = 'THE GALA. The CFO has five minutes for you, between the speeches. ' if (game['Job'] or {}).get('CrewJob') == 'gala' else \
                'THE DESK. A front desk between the crew and the terminal. '
            return lines + [opener + plays, desk_module.title(game['Desk'])]
        elif part == 'fight':
            return lines + _start_floor(game, game['Job'] or {}, run)
    game['Run'] = run
    if 'run' not in ((game['Job'] or {}).get('Parts') or ['run']):     # SH2 spotlight job: no net; its part was the job
        run['ObjectiveDone'] = not run.get('PartFailed')
        run['Status'] = 'jackedout'
        lines.append('JOB %s.' % ('DONE: the part was the job' if run['ObjectiveDone'] else 'LOST: the part went wrong'))
        return lines + _run_over(game, run)
    decker = party.holder(state, content, 'decker')
    if decker is not None:
        lines.extend(_spotlight(game, 'run', decker['Id'], decker['Name']))
    return lines


EXIT_ALARM = _tune('Gun', 'ExitAlarm', 7)        # a run this loud brings company to the way out (SH2: the Gun's extraction)


def ritual_command(game, line):
    """The Mage at the crossing. When it is done, the crew go on to the next part, or into the net."""
    state, content = game['State'], game['Content']
    from . import ritual
    rt = game['Ritual']
    if line.strip().lower() in ('recap', 'previously'):
        return story.recap(state, content)
    lines = ritual.command(state, content, rt, line)
    if rt['Status'] == 'on':
        return lines
    run = rt['Run']
    game['Ritual'] = None
    from . import party
    lines.extend([] if rt['Who']['You'] or rt['Status'] != 'warded' else party.bark(content, rt['Who']['Id'], 'crossing'))
    party.note(run, 'you' if rt['Who']['You'] else rt['Who']['Name'], 'the crossing (%s)' % ('warded' if rt['Status'] == 'warded' else 'no ward'))
    _spot_back(game)
    if rt['Status'] == 'left' and rt.get('Kind'):
        lines.extend(crew._penalty(state, run, rt['Kind']))       # an ordinary job's street: no ward, its penalty
    lines.extend(_advance_parts(game, run))
    if game['Run'] is None:
        return lines
    lines.append('You jack in.')
    lines.extend(run_status(run))
    return lines


def getaway_command(game, line):
    """A leg of the getaway. After the last leg the job is settled as it would have been at the jack-out."""
    state, content = game['State'], game['Content']
    from . import getaway
    gw = game['Getaway']
    if line.strip().lower() in ('recap', 'previously'):
        return story.recap(state, content)
    lines = getaway.command(state, content, gw, line)
    if gw['Status'] == 'on':
        return lines
    game['Getaway'] = None
    _spot_back(game)
    from . import party
    lines.extend([] if gw['Who']['You'] else party.bark(content, gw['Who']['Id'], 'van' if gw.get('Result') == 'clean' else 'van-fail' if gw.get('Result') == 'caught' else ''))
    party.note(gw['Run'], 'you' if gw['Who']['You'] else gw['Who']['Name'], 'the van (%s)' % gw.get('Result', 'out'))
    if gw.get('Result') == 'clean':
        lines.extend(world.unlock_achievement(state, content, 'wheelman'))
    return lines + _settle_after(game, gw['Run'])


def desk_command(game, line):
    """A try at the desk. When it is over the crew go on to the next part, or into the net."""
    state, content = game['State'], game['Content']
    from . import desk as desk_module
    d = game['Desk']
    if line.strip().lower() in ('recap', 'previously'):
        return story.recap(state, content)
    lines = desk_module.command(state, content, d, line)
    if d['Status'] == 'on':
        return lines
    run = d['Run']
    game['Desk'] = None
    _spot_back(game)
    from . import party
    lines.extend([] if d['Who']['You'] else party.bark(content, d['Who']['Id'], 'desk' if d['Status'] == 'through' else 'desk-fail'))
    party.note(run, 'you' if d['Who']['You'] else d['Who']['Name'], 'the desk (%s)' % ('through' if d['Status'] == 'through' else 'called in'))
    if d['Status'] == 'through' and int(d['Tries']) == 1:
        lines.extend(world.unlock_achievement(state, content, 'smooth-talker'))
    if not d['Who']['You']:                               # pay by contribution: the Face who carried the desk grows by it
        from . import crewlife
        lines.extend(crewlife.rode(state, content, d['Who']['Id'], int(d['Tier']), d['Status'] == 'through'))
    if d['Status'] == 'called' and d.get('Kind'):
        lines.extend(crew._penalty(state, run, d['Kind']))     # an ordinary job's street: its own penalty
    elif d['Status'] == 'called':
        run['PartFailed'] = True
        run['Alarm'] = min(int(run['AlarmMax']), int(run['Alarm']) + desk_module.ALARM)
        lines.append('The desk called it in. Alarm +%d before you are even in.' % desk_module.ALARM)
    if d['Status'] == 'called' and desk_module.CALLED_TRACE:     # SH-09: the call reaches the net (street desks and crew desks alike)
        run['Ticks'] = int(run['Ticks']) + desk_module.CALLED_TRACE
        lines.append('Security is already watching the host. Trace +%d before you are in.' % desk_module.CALLED_TRACE)
    if d['Status'] == 'through' and d.get('Bribed') and desk_module.BRIBE_TRACE:     # SH-09: a bribe is a name in the visitors' log
        run['Ticks'] = int(run['Ticks']) + desk_module.BRIBE_TRACE
        lines.append('Your name is in the visitors\' log now. Trace +%d before you are in.' % desk_module.BRIBE_TRACE)
    lines.extend(_advance_parts(game, run))
    if game['Run'] is None:
        return lines
    lines.append('You jack in.')
    lines.extend(run_status(run))
    return lines


def board_command(game, line):
    state, content = game['State'], game['Content']
    programs = content['Programs']
    try:
        tokens = shell.split_line(line)
    except shell.ShellError as error:
        return ['? %s' % error]
    if not tokens:
        return []
    verb = tokens[0].lower()
    rest = ' '.join(tokens[1:])
    is_number = re.match(r'^[+-]?\d+$', tokens[0]) is not None

    # a pending scene or event takes the number first
    if state['Pending'] != '':
        if is_number:
            return story.resolve_scene_choice(state, content, story.scene_set(state, content), int(tokens[0]))
        if verb == 'recap':
            return story.recap(state, content)
        if verb in ('help', '?'):
            return help_text(game, tokens[1:], BOARD_HELP)
        if verb not in ('save', 'quit', 'exit'):
            return ['Answer the scene first: type the number of your choice.']
    if state['PendingEvent'] != '':
        if is_number:
            return story.resolve_event_choice(state, content, int(tokens[0]))
        if verb == 'recap':
            return story.recap(state, content)
        if verb in ('help', '?'):
            return help_text(game, tokens[1:], BOARD_HELP)
        if verb not in ('save', 'quit', 'exit'):
            return ['Answer first: type the number of your choice.']
    if is_number and len(tokens) <= 2:
        tokens, verb = ['take'] + tokens, 'take'         # "3" takes job 3; "3 press" plays talking job 3 that way

    if verb in ('board', 'jobs'):
        return board_text(game)
    if verb in ('help', '?'):
        return help_text(game, tokens[1:], BOARD_HELP)
    if verb == 'modules':
        return story.module_list_text(state, content)
    if verb == 'start':
        return story.start_module(state, content, tokens[1] if len(tokens) > 1 else '')
    if verb == 'leave':
        return story.leave_module(state)
    if verb in ('quit', 'exit'):
        game['Quit'] = True
        return ['Disconnected. The deck keeps the lights on.']
    if verb == 'save':
        try:
            return [save_game(game)]
        except state_module.StateError as error:
            return ['? %s' % error]
    if verb in ('standing', 'ledger'):
        lines = []
        for faction in content['Factions']:
            value = int(state['Standing'][faction['Id']])
            index = factions.rank_index(standing=value)
            means = str(content['Ranks'][index].get('Means', '')) if 0 <= index < len(content['Ranks']) else ''
            lines.append('  %-26s %-10s %4d   %s' % (faction['Name'], factions.rank_name(value), value, means))
        lines.append('A gain with one costs half as much with its rival. journal standing shows why each moved.')
        return lines
    if verb == 'skills':
        return jobs.skills_text(state, content)
    if verb == 'train':
        return journal.spend_skill_point(state, rest)
    if verb == 'deck':
        return deck.text(state, content)
    if verb == 'unfit':
        return deck.unfit(state, content, rest, shop.loadout_memory(programs, state['Deck']['Loaded']))
    if verb == 'journal':
        count, what = 10, ''
        for token in tokens[1:]:
            if re.match(r'^\d+$', token):
                count = int(token)
            else:
                what = token
        return journal.text(state, count, what)
    if verb == 'sheet':
        return jobs.sheet(state, content)
    if verb == 'uptime':
        return [uptime_text(state)]
    if verb == 'achievements':
        if not state['Achievements']:
            return ['None yet. The first one is easy.']
        return ['  %-42s %s' % (r['Name'], r['Text']) for a in state['Achievements'] for r in content['Achievements'] if r['Id'] == a]
    if verb == 'feed':
        return list(state['Feed']) or ['Nothing yet. Give the city a day.']
    if verb == 'man' and len(tokens) >= 2:
        return man_page(programs, tokens[1]) + world.unlock_achievement(state, content, 'rtfm')
    if verb == 'classic':
        if len(tokens) >= 2 and tokens[1] in ('on', 'off'):
            state['Classic'] = tokens[1] == 'on'
        if state['Classic'] is True:
            return ['Classic mode ON: Breakers roll dice (strength and protocol set the odds). classic off brings the handshake back.']
        return ['Classic mode OFF: Breakers open a code handshake. classic on brings the dice back.']
    if verb == 'use':
        return crew.use_item(state, content, rest)
    if verb == 'tune':
        return crew.tune(state, content, rest)
    if verb in ('bar', 'noodles'):
        return bar.text(state, content)
    if verb in ('rumour', 'rumor'):
        return bar.rumour(state, content)
    if verb == 'drink':
        return bar.drink(state, content, rest)
    if verb in ('items', 'pockets'):
        from . import gear
        mine = gear.text(state, content)
        finds = ', '.join(crew.item_record(content, i)['Name'] for i in crew.items(state) if crew.item_record(content, i))
        if mine[0] == 'YOUR GEAR':                        # Gandor 12-01 finding 2: never "You carry: nothing." above a list of what you carry
            return ['Finds from jobs: %s.' % (finds or 'none')] + mine
        return ['You carry: %s.' % (finds or 'nothing'), 'No gear installed or carried. dealers lists who sells it.']
    if verb == 'gear':                                    # SH2-17: what you have installed or carry (Dexter's items, Gandor G6)
        from . import gear
        return gear.command(state, content, tokens[1:])
    if verb in ('dealers', 'dealer'):
        from . import gear
        return gear.dealer_command(state, content, tokens[1:])
    if verb in ('recap', 'previously'):
        return story.recap(state, content)
    if verb == 'crew':
        return crew.crew_text(state, content)
    if verb == 'hire':
        return crew.hire(state, content, rest)
    if verb == 'seat':
        return crew.seat(state, content, rest)
    if verb == 'bench':
        return crew.bench(state, content, rest)
    if verb == 'rest':
        crew.rest(state, content)
        journal.add_heat(state, -1, 'a day of rest')
        journal.add_humanity(state, 1, 'a day of rest')
        home_lines = economy.rest_bonus(state, content)
        return ['You sleep. The tide comes in and goes out.'] + home_lines + world.new_day(state, content)
    if verb == 'shop':
        stock = [p for p in shop.stock(state, programs) if int(p['Tier']) <= int(state['Act']) + 1]
        lines = [] if stock else ['The shop has nothing you do not own.']
        for p in stock:
            lines.append('  %-15s %-8s str %s  mem %s  %-8s %5d cr   %s' % (p['Name'], p['Category'], p['Strength'], p['MemoryCost'], _protocol(p), p['Price'], p['Description']))
        lines.append('You have %d credits. Buy with: buy <name>' % state['Credits'])
        return lines
    if verb == 'parts':
        return ['  %-16s %5d cr   %s%s' % (p['Name'], p['Price'], p['Description'], '  (fitted)' if p['Id'] in state['Deck']['Parts'] else '') for p in content['Parts']] + ['Fit one with: buy <part name>']
    if verb == 'implants':
        return ['  %-16s %5d cr   %s%s' % (i['Name'], i['Price'], i['Description'], '  (installed)' if i['Id'] in state['Implants'] else ('  (you have this)' if _gear_gives(state, content, i['Id']) else '')) for i in content['Implants']] + [
            'Humanity %d/100. The ripperdoc takes a day. Install with: buy <implant name>' % state['Humanity']]
    if verb == 'buy':
        if len(tokens) < 2:
            return ['? buy what: a program, a part or an implant']
        program = find_program(programs, rest)
        if program is not None:
            if int(program['Tier']) > int(state['Act']) + 1:
                return ['! the fence will not sell you that yet']
            ok, reason = shop.purchase(state, programs, str(program['Id']))
            if ok:
                economy.bought(state, program['Id'])
            return ['Bought %s. Credits left: %d' % (program['Name'], state['Credits'])] if ok else ['! %s' % reason]
        good = economy.find_good(content, rest)
        if good is not None:
            return economy.buy_good(state, content, good)
        lines = deck.buy_part(state, content, rest)
        if lines is not None:
            return lines
        lines, installed = deck.buy_implant(state, content, rest)
        if lines is not None:
            return lines + (world.new_day(state, content) if installed else [])
        return ['? nothing for sale called %s' % rest]
    if verb == 'load':
        ids = []
        for token in tokens[1:]:
            program = find_program(programs, token)
            if program is None:
                return ['? no such program: %s' % token]
            ids.append(str(program['Id']))
        ok, reason = shop.set_loadout(state, programs, ids)
        return ['Loaded: %s' % ', '.join(state['Deck']['Loaded'])] if ok else ['! %s' % reason]
    if verb == 'insure':
        if len(tokens) < 2:
            return ['Cover: %s. Premiums per week: basic %d, standard %d, platinum %d. Type insure <tier>.' % (state['Insurance'], world.premium(state, 'basic'), world.premium(state, 'standard'), world.premium(state, 'platinum'))]
        tier = tokens[1].lower()
        first = world.premium(state, tier)
        if tier != 'none' and int(state['Credits']) < first:
            return ['! the first premium is %d; you have %d' % (first, state['Credits'])]
        text = world.set_insurance(state, tier)
        if tier != 'none' and not text.startswith('No such'):
            journal.add_credits(state, -first, 'insurance', 'first premium, %s cover' % tier)
            text += ' First premium %d paid.' % first
        return [text]
    if verb == 'pay' and len(tokens) >= 2 and tokens[1] == 'loan':
        return economy.pay_loan(state, content, tokens[2] if len(tokens) > 2 else 'all')
    if verb == 'home':
        return economy.home_text(state, content)
    if verb == 'move':
        return economy.move(state, content, rest) if rest else economy.home_text(state, content)
    if verb == 'live':
        return economy.live(state, content, rest) if rest else economy.home_text(state, content)
    if verb == 'work':
        return economy.work(state, content) + world.new_day(state, content)
    if verb == 'fence':
        return economy.fence(state, content, rest)
    if verb == 'pay' and len(tokens) >= 2 and tokens[1] in ('rook', 'shark'):
        return underworld.pay_rook(state, content, tokens[2] if len(tokens) > 2 else 'all')
    if verb in ('shark', 'rook'):
        return underworld.shark_text(state, content)
    if verb == 'borrow':
        return underworld.borrow(state, content, tokens[1] if len(tokens) > 1 else '')
    if verb in ('den', 'undertow'):
        return underworld.den_text(state, content)
    if verb == 'phone' and len(tokens) >= 2 and tokens[1].lower() in ('delete', 'del', 'clear'):
        from . import phone
        return phone.delete(state, ' '.join(tokens[2:]) or ('read' if tokens[1].lower() == 'clear' else ''))
    if verb == 'puzzles':                                 # mixed (circuit, breach, wave, code) or code only
        state['Puzzles'] = 'code' if (tokens[1:] or [''])[0].lower() == 'code' else 'mixed'
        return ['Puzzles: %s.' % ('every ICE is a code handshake (easiest to play by ear)' if state['Puzzles'] == 'code' else
                                  'Barriers are circuits, Sentries are breaches, Tracers are waves, Attack ICE is a minefield, Black ICE is a code')]
    if verb in ('terms', 'contracts', 'contract'):      # MechWarrior-style terms and the merc rating (owner 00:09)
        from . import contracts
        return contracts.command(state, content, game, tokens[1:])
    if verb in ('stash', 'loot'):                       # tech loot (owner 23:47)
        from . import loot
        return loot.command(state, content, [t.lower() for t in tokens[1:]])
    if verb == 'difficulty':                            # Easy, Normal, Hard, Master (owner 00:53)
        from . import difficulty
        return difficulty.command(state, content, tokens[1:])
    if verb in ('chrome', 'chips'):                     # attributes, the neural processor, sockets, chips (owner 00:14-00:22)
        from . import chrome
        return chrome.command(state, content, tokens[1:])
    if verb in ('goods', 'tradenet'):                   # the trade network (owner 23:41-23:46); 'trade' is the stock market's
        from . import trade
        return trade.command(state, content, tokens[1:])
    if verb in ('bet', 'gamble'):
        return underworld.bet(state, content, tokens[1:])
    if verb == 'pawn':
        return underworld.pawn(state, content, rest) if rest else underworld.pawn_text(state, content)
    if verb == 'sell':
        return underworld.sell(state, content, rest) if rest else underworld.pawn_text(state, content)
    if verb == 'redeem':
        return underworld.redeem(state, content, rest)
    if verb in ('secondhand', 'shelf'):
        return underworld.buy_secondhand(state, content, rest) if rest else underworld.pawn_text(state, content)
    if verb == 'tutorial':
        state['Tutor'] = (tokens[1] if len(tokens) > 1 else 'on') != 'off'
        if state['Tutor']:
            state['TutorSeen'] = []
        return ['Tutorial %s.' % ('on: tips come as you go. help tutorial reads the whole walk-through' if state['Tutor'] else 'off')]
    if verb in ('details', 'detail', 'info', 'job'):
        from . import briefing
        open_jobs = jobs.board(game)
        if len(tokens) < 2 or not tokens[1].isdigit() or not 1 <= int(tokens[1]) <= len(open_jobs):
            return ['? details <job number>, 1 to %d' % len(open_jobs)]
        return briefing.text(game, open_jobs[int(tokens[1]) - 1], int(tokens[1]))
    if verb in ('assets', 'acquire'):
        from . import life
        return life.acquire(state, content, rest) if verb == 'acquire' and rest else life.assets_text(state, content)
    if verb in ('blackmarket', 'bm'):
        words2 = tokens[1:]
        if words2[:1] == ['buy']:
            return economy.black_buy(state, content, ' '.join(words2[1:]))
        return economy.black_text(state, content)
    if verb in ('sequel', 'update'):
        from . import studio
        return (studio.sequel if verb == 'sequel' else studio.update)(state, content, rest)
    if verb in ('studio', 'craft', 'develop', 'scrap'):
        from . import studio                             # the crafting system (owner 14:43)
        if verb == 'studio':
            return studio.studio_text(state, content)
        if verb == 'craft':
            return studio.start(state, content, tokens[1:])
        if verb == 'develop':
            return studio.develop(state, content, tokens[1] if len(tokens) > 1 else '')
        return studio.scrap(state)
    if verb in ('goals', 'goal', 'bank', 'deposit', 'withdraw', 'school', 'enroll', 'career', 'clothes', 'repair'):
        from . import life                                # the Jones pass
        if verb in ('goals', 'goal'):
            return life.set_goals(state, content, tokens[1:])
        if verb == 'bank':
            return life.bank_text(state, content)
        if verb in ('deposit', 'withdraw'):
            return life.move_money(state, content, verb, tokens[1:])
        if verb == 'school':
            return life.school_text(state, content)
        if verb == 'enroll':
            return life.enroll(state, content, rest)
        if verb == 'career':
            return life.career_text(state, content)
        if verb == 'clothes':
            return life.buy_clothes(state, content, tokens[1].lower() if len(tokens) > 1 else '')
        return life.repair(state, content, rest.lower())
    if verb in ('news', 'papers', 'paper'):
        from . import news
        return news.paper_text(state, content, rest)
    if verb == 'fire':
        from . import teamlife
        return teamlife.fire(state, content, rest)
    if verb in ('numbers', 'lottery'):
        from . import city
        return city.play_numbers(state, content, tokens[1:])
    if verb == 'callit':
        from . import city
        return city.callit(state, content, tokens[1:])
    if verb in ('phone', 'texts'):
        from . import phone
        return phone.phone_text(state, rest)
    if verb in ('finance', 'wallet', 'money'):
        from . import finance
        return finance.text(state, content)
    if verb in ('stores', 'goods'):
        return economy.goods_text(state, content)
    if verb == 'patch':
        return economy.patch(state, content, find_program(programs, rest)) if rest else \
            ['Stale: %s. Type patch <program>.' % (', '.join('%s (%d cr)' % (p['Name'], economy.patch_cost(state, content, p)) for p in economy.patchable(state, content, programs)) or 'nothing')]
    if verb == 'hardcore':
        economy.ensure(state)['Harsh'] = (rest == 'on')
        return ['Hardcore %s.' % ('on: three missed deck payments and the collector strips the deck' if rest == 'on' else 'off')]
    if verb == 'pay':
        if len(tokens) < 2 or not re.match(r'^\d+$', tokens[1]) or int(tokens[1]) <= 0:
            return ['Debt %d. Type pay <amount>.' % state['Debt']]
        return deck.pay_debt(state, int(tokens[1]))
    if verb == 'market':                                # the Meridian 25 (owner 14:52); Osric's account only saves the fee now
        from . import exchange
        return exchange.board_text(state, content)
    if verb in ('stock', 'company'):
        from . import exchange
        return exchange.info_text(state, content, tokens[1] if len(tokens) > 1 else '')
    if verb == 'portfolio':
        from . import exchange
        return exchange.portfolio_text(state, content)
    if verb == 'trade':
        from . import exchange
        if len(tokens) < 4 or tokens[1].lower() not in ('buy', 'sell') or not re.match(r'^\d+$', tokens[3]) or int(tokens[3]) <= 0:
            return ['trade buy|sell <ticker> <shares>']
        return exchange.trade(state, content, tokens[1].lower(), tokens[2], int(tokens[3]))
    if verb == 'case':                                    # SH2: the Face's legwork on a job
        from . import party
        open_jobs = jobs.board(game)
        n = tokens[1] if len(tokens) > 1 else ''
        if not str(n).isdigit() or not 1 <= int(n) <= len(open_jobs):
            return ['? case <job number>']
        return party.case(state, game['Content'], open_jobs[int(n) - 1])
    if verb == 'take':
        return _take(game, tokens[1] if len(tokens) > 1 else '', tokens[2].lower() if len(tokens) > 2 else '')
    return ['? unknown command: %s  (type help)' % verb]


# ---------------------------------------------------------------- the one entry point

def prompt(game):
    if game.get('Ritual'):
        return '%s@crossing' % game['Ritual']['Who']['Name']
    if game.get('Getaway'):
        return '%s@van' % game['Getaway']['Who']['Name']
    if game.get('Desk'):
        return '%s@desk' % game['Desk']['Who']['Name']
    if game.get('Fight'):
        return '%s@floor' % game['Fight']['Gun']['Name']
    if game['Run'] is not None:
        from . import party
        decker = party.holder(game['State'], game['Content'], 'decker')
        return '%s@%s' % (game['State']['Handle'] if decker is None or decker['You'] else decker['Name'].lower(), game['Run']['Position'])
    if game['State']['Pending'] != '' or game['State']['PendingEvent'] != '':
        return 'choice'
    return 'board'


def story_update(game):
    """Anything the story or the world wants to say before the player acts: a due scene, then maybe an event."""
    state, content = game['State'], game['Content']
    if state['Pending'] != '' or state['PendingEvent'] != '':
        return []
    scenes = story.scene_set(state, content)
    scene = story.due_scene(state, scenes)
    if scene is not None:
        return story.scene_text(state, scene, scenes)
    card = economy.fate_card(state, content)                  # billing day's Fate card (the economy pass)
    if card is not None:
        event = next((e for e in content['Events'] if e['Id'] == card['Id']), None)
        if event is not None:
            return ['', 'FATE (billing day)'] + story.event_text(state, event)
    if int(state['Runs']) > 0:
        event = world.select_event(state, content['Events'])
        if event is not None:
            return story.event_text(state, event)
    return []


def fight_command(game, line):
    """A move on the floor. When the fight is over the paused run starts (or the job is dropped if he was pulled out
    and you still go in: the same as going in anyway)."""
    state, content = game['State'], game['Content']
    fight = game['Fight']
    if line.strip().lower() in ('recap', 'previously'):
        return story.recap(state, content)
    lines = fight_module.command(fight, line)
    if fight['Status'] == 'on':
        return lines
    run, job, gun = fight['Run'], fight['Job'], fight['Gun']
    _spot_back(game)
    from . import party
    lines.extend([] if gun['Id'] == 'you' else party.bark(content, gun['Id'], 'floor' if fight['Status'] == 'won' else 'floor-fail'))
    party.note(run, 'you' if gun['Id'] == 'you' else gun['Name'], '%s (%s)' % ({'stairs': 'the stairs', 'exit': 'the way out'}.get(fight.get('Where'), 'the floor'),
                                                                               {'won': 'cleared', 'out': 'fell back', 'down': 'went down'}.get(fight['Status'], fight['Status'])))
    if fight.get('Where') == 'stairs':                    # SH2: the stairwell, mid-run
        return lines + _stairs_over(game, fight)
    if fight.get('Where') == 'exit':                      # SH2: the way out, after the run
        game['Fight'] = None
        if fight['Status'] == 'won':
            lines.append('The way out is clear. The crew walk to the street like they work there.')
        else:
            run['HeatAfter'] = int(run.get('HeatAfter', 0)) + 3
            if fight['Status'] == 'down' and gun['Id'] != 'you':
                crew.condition(state, gun['Id'])['OutUntil'] = int(state['Day']) + int(fight['Rules'].get('ClinicDays', 3))
                lines.append('%s is in the clinic until day %d.' % (gun['Name'], crew.condition(state, gun['Id'])['OutUntil']))
            lines.append('You get out the back way with half the block watching. Heat +3.')
        return lines + _settle_after(game, run)
    kind = crew.obstacle(state, content, job)
    game['Fight'], game['Run'] = None, run
    rider = next((r for r in run.get('Crew', []) if r['Id'] == gun['Id']), None)
    if fight['Status'] != 'won':
        run['PartFailed'] = True
    if (run.get('PartsLeft') or 'run' not in (job.get('Parts') or ['run'])) and fight['Status'] in ('won', 'out', 'down'):
        lines.extend(_advance_parts(game, run))         # SH2 crew job: more parts before the net
        if game['Run'] is None:
            return lines
    if run.pop('FloorFirst', False):                      # the floor came first: now the run opens, as it does for everyone
        lines.extend(rivalrun.enter(state, content, run, job))
        meatside.arm(state, content, run, job)
    if fight['Status'] == 'won':
        lines.append('You jack in clean.')
    else:
        if fight['Status'] == 'down':
            crew.condition(state, gun['Id'])['OutUntil'] = int(state['Day']) + int(fight['Rules'].get('ClinicDays', 3))
            lines.append('%s is in the clinic until day %d.' % (gun['Name'], crew.condition(state, gun['Id'])['OutUntil']))
            if rider is not None:
                rider['Down'] = True
        lines.extend(crew._penalty(state, run, kind) if kind else [])
        if job.get('Parts'):                              # SH2 crew job: the floor was not cleared
            from . import crewjobs
            more = int(crewjobs.rules(content).get('FightLostAlarm', 3))
            run['Alarm'] = min(int(run['AlarmMax']), int(run['Alarm']) + more)
            lines.append('The floor is not clear. Somebody got to a phone. Alarm +%d.' % more)
    lines.extend(run_status(run))
    return lines


def _stairs_over(game, fight):
    """The stairwell fight is over: won, the door is held and the run goes on; lost or pulled back, they come in and pull
    the cable (meatside's last stage)."""
    state, content = game['State'], game['Content']
    run = fight['Run']
    game['Fight'], game['Run'] = None, run
    meat = run.get('Meat') or {}
    meat['Stairs'] = 'done'
    lines = []
    if fight['Status'] == 'won':
        meat['Held'] = True
        lines.extend(world.unlock_achievement(state, content, 'door-held'))
        lines.append('The stairwell is quiet. You sit back down on the top step. Under the wire, the run goes on.')
    else:
        r = meatside.rules(content)
        if fight['Status'] == 'down':
            crew.condition(state, 'you')['OutUntil'] = int(state['Day']) + 1
        meat['Stage'] = 3
        run['Integrity'] = max(0, int(run['Integrity']) - int(r.get('Damage', 2)))
        run['Status'] = 'deckfail'
        run['HeatAfter'] = int(run.get('HeatAfter', 0)) + int(r.get('Heat', 2))
        lines.append(r.get('In', 'The door opens. Someone pulls the cable out.'))
        return lines + _settle_after(game, run)
    lines.extend(run_status(run))
    return lines


def on_a_job(game):
    """True from the moment a job is taken until it is settled."""
    return any(game.get(part) for part in ('Run', 'Fight', 'Desk', 'Ritual', 'Getaway'))


def _command_setting(game, words):
    state = game['State']
    # a run keeps the lock it was opened with: said, so nobody thinks the setting did not take (Gandor 2026-11-30)
    later = ' This run keeps what it started with; the change is from your next run.' if game['Run'] is not None else ''
    if words[0] == 'puzzles':
        state['Puzzles'] = 'code' if (words[1:] or [''])[0] == 'code' else 'mixed'
        return ['Puzzles: %s.%s' % ('every ICE is a code handshake (easiest to play by ear)' if state['Puzzles'] == 'code' else
                                    'Barriers are circuits, Sentries are breaches, Tracers are waves, Attack ICE is a minefield, Black ICE is a code', later)]
    if words[0] == 'classic':
        if words[1:2] in (['on'], ['off']):
            state['Classic'] = words[1] == 'on'
        if state.get('Classic') is True:
            return ['Classic mode ON: Breakers roll dice (strength and protocol set the odds). classic off brings the puzzles back.' + later]
        return ['Classic mode OFF: Breakers open the ICE\'s puzzle. classic on brings the dice back.' + later]
    from . import difficulty
    if words[1:2] and words[1] in difficulty.ORDER and on_a_job(game):
        return ['! The difficulty changes on the board, not in the middle of a job. This job is on %s.' % difficulty.name(state, game['Content'])]
    return difficulty.command(state, game['Content'], words[1:])


def run_numbers(state):
    """(credits, xp, heat, level): the four numbers the window's debrief card is drawn from."""
    return (int(state['Credits']), int(state.get('Xp', 0)), int(state['Heat']), int(state['Level']))


def debrief_line(before, after):
    """The debrief card's numbers as one line, for the console and the reading voice (Gandor 2026-11-30 16:49 item 3:
    a reader-only player hears the console). Same sums as window.run_card: now less what it was before the move."""
    words = 'Debrief: credits %s, XP %s, heat %s.' % tuple('%+d' % (now - was) if now != was else '0' for now, was in zip(after[:3], before[:3]))
    return words + (' LEVEL %d!' % after[3] if after[3] > before[3] else '')


def command(game, line):
    """One line to the game. When the move ends a run, the debrief card's numbers follow the Credits line."""
    before, was_run = run_numbers(game['State']), game['Run'] is not None
    lines = _command_whole(game, line)
    paused = any(game.get(k) for k in ('Fight', 'Desk', 'Ritual'))   # SH2-22 (Doc's play): the stairs pause a run; no
    if was_run and game['Run'] is None and not paused and not any(str(l).startswith('Debrief: ') for l in lines):   # zero debrief
        at = max([i for i, l in enumerate(lines) if str(l).startswith('Credits: ')] or [len(lines) - 1])
        lines = lines[:at + 1] + [debrief_line(before, run_numbers(game['State']))] + lines[at + 1:]
    return lines


def _command_whole(game, line):
    """Sends the line to the run or to the board, settles a finished run, then lets the story speak, then the
    tutorial coach when it is on."""
    from . import dice, tutorial
    words = str(line).strip().lower().split()
    dice.set_from(game['State'])
    from . import perks
    perks.bind(game['Content'])
    if words[:1] == ['dice']:                             # show the rolls, or not (owner 17:20); works anywhere
        state = game['State']
        state['ShowDice'] = (words[1] if len(words) > 1 else ('off' if state.get('ShowDice', True) is not False else 'on')) != 'off'
        dice.set_from(state)
        return ['Dice %s.' % ('shown: every roll says what was rolled, what it needed and why (dice off hides them)' if state['ShowDice'] else 'hidden (dice on shows them)')]
    if words[:1] == ['tutorial']:                         # works on the board and in a run alike
        state = game['State']
        state['Tutor'] = (words[1] if len(words) > 1 else 'on') != 'off'
        if state['Tutor']:
            state['TutorSeen'] = []
        return ['Tutorial %s.' % ('on: tips come as you go. help tutorial reads the whole walk-through' if state['Tutor'] else 'off')]
    if words[:1] in (['puzzles'], ['difficulty'], ['classic']):        # settings: they answer anywhere (mid-scene, in a run), as dice does
        return _command_setting(game, words)
    if words[:1] in (['party'], ['role']):                # SH2: the party, who plays which part (works anywhere)
        from . import party
        if words[1:2] == ['role'] and (game['Run'] is not None or game.get('Fight') or game.get('Desk')):
            return ['! change roles on the board, not in the middle of a job.']
        if words[1:2] == ['step']:
            who, bot = party.bot_line(game)
            return command(game, bot) if bot else ['Nobody\'s bot has a move to make.']
        out = party.command(game['State'], game['Content'], words[1:])
        return out + (party.stepped_in(game) if words[1:2] == ['take'] else [])
    if words[:1] == ['reply']:                            # an offer by text (owner 14:55)
        from . import pulse
        return pulse.reply(game['State'], game['Content'], words[1:])
    lines = _command(game, line)
    if words and lines and not str(lines[0]).startswith(('?', '!', 'Answer')) and not words[0].isdigit() and words[0] not in ('save', 'quit', 'board'):
        if did(game['State'], shell.ALIASES.get(words[0], words[0]) + (':' + words[1] if words[0] in DID_TWO and len(words) > 1 else '')) \
                and game['Run'] is None and not game.get('Fight') and not game.get('Desk') and not game.get('Getaway') and not game.get('Ritual') and not game['Quit']:
            lines = lines + story_update(game)           # a scene waiting on what you just did comes now, not a move later
    if words and game['Run'] is None and not game.get('Fight') and not game.get('Desk') and not game.get('Getaway') and not game.get('Ritual') and lines and not str(lines[0]).startswith(('?', '!', 'Answer')):
        from . import pulse                               # errands take hours; past midnight the next day starts
        lines = lines + pulse.spend(game['State'], game['Content'], words[0])
    return lines + world.milestones(game['State'], game['Content']) + tutorial.coach(game)


DID_TWO = ('goods', 'chrome', 'crew', 'trade', 'phone', 'shop')       # 'goods buy' is did:goods and did:goods:buy


def did(state, what):
    """Remembers that the runner has used a part of the game (did:<what> in a module trigger: the tutorial module)."""
    seen = list(state.get('Did') or [])
    new = False
    for key in (what.split(':')[0], what):
        if key and key not in seen:
            seen.append(key)
            new = True
    state['Did'] = seen[-120:]
    return new


def _command(game, line):
    state, content = game['State'], game['Content']
    if game.get('Ritual'):
        return ritual_command(game, line)
    if game.get('Getaway'):
        return getaway_command(game, line)
    if game.get('Desk'):
        return desk_command(game, line)
    if game.get('Fight'):
        return fight_command(game, line)
    if game['Run'] is None:
        lines = board_command(game, line)
        if not game['Quit'] and game['Run'] is None:
            lines = lines + story_update(game)
        return lines
    lines = run_command(game, line)
    run = game['Run']
    from . import party
    if run['Status'] == 'active' and party.stairs_fight_due(game):       # SH2: you are the Gun: the stairwell is yours
        run['Meat']['Stairs'] = 'on'
        gun = crew._seated(state, content, 'Gun')
        game['Fight'] = fight_module.new_fight(state, content, game['Job'] or {}, gun, run, guards_count=1 + int((game['Job'] or {}).get('Tier', 1)) // 2, where='stairs')
        game['Run'] = None
        decker = party.holder(state, content, 'decker')
        lines.append('THE STAIRS. %d on the stairwell, coming up. %s stays under; the run waits until the stairs are quiet.' % (
            len(game['Fight']['Guards']), decker['Name'] if decker else 'Your decker'))
        return lines
    return lines + _run_over(game, run)


def _run_over(game, run):
    """A run is over: the Rigger's van or the Gun's way out first, when they are due; else the settling. Returns lines."""
    state, content = game['State'], game['Content']
    lines = []
    if run['Status'] != 'active' and not run.get('GotAway'):              # SH2: the Rigger drives the crew out
        from . import getaway
        driver = next((r for r in run.get('Crew', []) if r.get('Class') == 'Rigger' and not r.get('Down')), None)
        if driver is not None:
            run['GotAway'] = True
            game['Getaway'] = getaway.new_getaway(state, content, run, dict(driver, You=driver['Id'] == 'you'))
            game['Run'] = None
            _spot_back(game)
            lines = lines + _spotlight(game, 'getaway', driver['Id'], driver['Name'])
            return lines + ['', 'THE GETAWAY. Out of the building and into the van. %s.' % ('You drive' if driver['Id'] == 'you' else driver['Name'] + ' drives (his bot; click his face to drive yourself)'),
                            getaway.title(game['Getaway'])]
        gun = next((r for r in run.get('Crew', []) if r.get('Class') == 'Gun' and not r.get('Down')), None)
        if gun is not None and int(run.get('Alarm', 0)) >= EXIT_ALARM and (gun['Id'] == 'you' or (game['Job'] or {}).get('Parts')):
            # SH2: a loud run, no van: the Gun fights the crew out (your moment as a Gun, or on a crew job)
            run['GotAway'] = True
            game['Fight'] = fight_module.new_fight(state, content, game['Job'] or {}, dict(gun, You=gun['Id'] == 'you'), run, guards_count=2, where='exit')
            game['Run'] = None
            return lines + ['', 'THE WAY OUT. The alarm brought company: two of them between the crew and the street. %s.' % (
                'You go first' if gun['Id'] == 'you' else gun['Name'] + ' goes first (his bot; click his face to fight yourself)')]
    return lines + _settle_after(game, run)


def _settle_after(game, run):
    """A run that has ended (any way): the debrief, the pay, the crew, the autosave, the board. Returns lines."""
    state, content = game['State'], game['Content']
    lines = []
    _spot_back(game)
    if run['Status'] != 'active':
        summary, job = run_module.summary(run), game['Job']
        lines.append('')
        for kind in run.get('Solved', []):              # what the runner has done in a run (did:solved-circuit ...)
            did(state, 'solved-' + kind)
            if kind not in (state.get('PuzzleKinds') or []):
                state['PuzzleKinds'] = list(state.get('PuzzleKinds') or []) + [kind]     # kept for good (Did forgets)
        if summary['Success']:
            from . import difficulty
            if difficulty.level(state) == 'master':
                lines.extend(world.unlock_achievement(state, content, 'master-class'))
        if summary['Success'] and not job.get('Generated') and 'Encounter' not in job and ('done:' + str(job['Id'])) not in state['Flags']:
            state['Flags'] = list(state['Flags']) + ['done:' + str(job['Id'])]
        if game['SudoTyped']:
            lines.extend(world.unlock_achievement(state, content, 'sudo'))
            game['SudoTyped'] = False
        lines.extend(crew.end_job(state, content, run, summary['Success'] is True))
        from . import teamlife                            # a bad end can cost a life (owner 14:57)
        lines.extend(teamlife.casualties(state, content, run, str(job.get('Name', 'the job'))))
        lines.extend(crew.find_after(state, content, job, summary['Success'] is True))
        if 'Encounter' in job:
            lines.extend(story.complete_encounter(state, content, job, summary['Success'] is True))
        if summary['Success']:                                   # SH2: a job done in your role
            from . import party as party_roles
            role = party_roles.primary(state)
            done_roles = party_roles.ensure(state).setdefault('Done', [])
            if role not in done_roles:
                done_roles.append(role)
            if role != 'decker':
                lines.extend(world.unlock_achievement(state, content, 'role-%s' % role))
            if len(set(done_roles)) >= len(party_roles.ROLES):
                lines.extend(world.unlock_achievement(state, content, 'every-hat'))
        if summary['Success'] and job.get('Parts'):              # SH2 crew jobs
            lines.extend(world.unlock_achievement(state, content, 'the-crew'))
            if job.get('CrewJob') == 'heist':
                lines.extend(world.unlock_achievement(state, content, 'heist'))
        paid_before = int(state['Credits'])
        lines.extend(jobs.complete_job(game, summary, job))
        from . import party                                # SH2: the crew Decker who ran the net takes a cut of the pay
        lines.extend(party.face_terms(state, content, int(state['Credits']) - paid_before, summary['Success'] is True, int(job.get('Tier', 1))))
        lines.extend(party.net_cut(state, content, int(state['Credits']) - paid_before, summary['Success'] is True))
        if job.get('Finale'):                              # SH2: what the act's finale came to (Shakespeare, batch 3)
            from . import crewjobs
            lines.extend(crewjobs.after_lines(state, content, job, summary['Success'] is True))
        if 'run' not in (job.get('Parts') or ['run']):
            run['NoNet'] = True
        said = party.crew_line(state, content, run)
        if said:
            lines.append(said)
        net_hand = party.holder(state, content, 'decker')
        if summary['Success'] and net_hand is not None and not net_hand['You'] and not run.get('NoNet'):
            lines.extend(party.bark(content, net_hand['Id'], 'net'))
        game['Run'], game['Job'] = None, None
        if game['SavePath'] != '':
            try:
                save_game(game)
                lines.append('(autosaved)')
            except (state_module.StateError, OSError) as error:
                lines.append('(autosave failed: %s)' % error)
        lines.append('Credits: %d' % state['Credits'])
        lines.append('')
        lines.extend(story_update(game))
        if state['Pending'] == '' and state['PendingEvent'] == '':
            lines.extend(board_text(game))
    return lines


def first_feed(state, content):
    """Day 1 leads the feed with a city line: a stranger can read that cold (Gandor, 2026-11-23). It is a world log
    record like any other, drawn on its own stream."""
    lines = content['Feed'].get('city', [])
    if not lines or state['Feed'] or state['WorldLog']:
        return
    rng.push(rng.day_seed(int(state['Rng']['Seed']) + 505, int(state['Day'])))
    try:
        record = worldlog.add_record(state, 'city', template=rng.randint(0, len(lines) - 1))
    finally:
        rng.pop()
    worldlog.add_feed(state, worldlog.feed_line(record, content['Feed']))


def backgrounds(content):
    return (content.get('Backgrounds') or {}).get('Backgrounds', [])


def apply_background(state, content, background_id):
    """Who the runner was before the deck (Wasteland pass 2): skills, money, standing, deck. Sets the flag bg-<id>.
    Unknown or empty: the default. Returns the line that says it."""
    choices = backgrounds(content)
    if not choices:
        return []
    record = next((b for b in choices if b['Id'] == background_id), None) or next(b for b in choices if b['Id'] == content['Backgrounds'].get('Default'))
    why = 'background: %s' % record['Name']
    for skill, ranks in record.get('Skills', {}).items():
        journal.add_skill(state, skill, int(ranks), why)
    if int(record.get('Credits', 0)):
        journal.add_credits(state, int(record['Credits']), 'start', why)
    for faction, amount in record.get('Standing', {}).items():
        journal.add_standing(state, faction, int(amount), why)
    if int(record.get('Integrity', 0)):
        journal.add_deck_base(state, 'integrity', int(record['Integrity']), why)
    if int(record.get('Debt', 0)):
        journal.add_debt(state, int(record['Debt']), why)
    if int(record.get('Heat', 0)):
        journal.add_heat(state, int(record['Heat']), why)
    state['Flags'] = list(state['Flags']) + ['bg-%s' % record['Id']]
    perks_ = record.get('Perks') or {}
    if int(perks_.get('StreetStart', 0)):
        state['Rep']['Street'] = int(state['Rep'].get('Street', 0)) + int(perks_['StreetStart'])
    if perks_.get('StartWarehouse'):
        from . import trade
        trade.ensure(state)['Warehouse'] = str(perks_['StartWarehouse'])
    if record.get('Contact'):                             # someone from your old life keeps in touch (life paths pass)
        from . import phone
        phone.text(state, record['Contact'], 'Heard you got yourself a deck. %s Call if you need me.' % ' '.join(record.get('PerkText', [])[:1]))
    return ['%s. %s' % (record['Name'], record['Line'])] + ['  %s' % t for t in record.get('PerkText', [])]


def start(handle, seed, save_path='', data_folder=DATA, background='', difficulty_level='', tutorial=False, attributes=None, role=''):
    """A new game, or the saved one when save_path is an existing file. Returns (game, the first lines).
    background: who the new runner was before (data/backgrounds.json); empty is the default.
    difficulty_level: easy, normal, hard or master (empty is normal).
    tutorial: start FIRST LIGHT, the tutorial module (owner 00:55), before the story's first scene."""
    content = load_content(data_folder)
    if save_path and os.path.isfile(save_path):
        state = state_module.load(save_path)
        first = ['Loaded %s, day %d.' % (state['Handle'], state['Day'])]
    else:
        rng.init(int(seed))
        state = state_module.new_state(handle, int(seed), start_skills=content['SkillStart'])
        first = apply_background(state, content, background) if background else []
        if not background:
            apply_background(state, content, '')
        if difficulty_level:
            state['Difficulty'] = state['Hardest'] = str(difficulty_level).lower()
        if attributes:                                  # the point buy from the new-runner screen (owner 12:36)
            from . import chrome
            chrome.apply_buy(state, content, attributes)
        from . import party
        first = first + party.start(state, content, role)     # SH2: your primary role (owner 13:36, Every Role Playable)
        economy.start(state, content)                       # the deck came on credit (the economy pass)
        if party.ROLE_HELLO.get(party.primary(state)):
            from . import phone
            phone.text(state, 'Marrow', party.ROLE_HELLO[party.primary(state)])
        first_feed(state, content)
        if tutorial and modules.get_module(content, 'tut') is not None:
            first = first + story.start_module(state, content, 'tut')
    from . import studio
    studio.merge(state, content)                        # your own programs are programs too (owner 14:43)
    game = new_game(state, content, save_path)
    first = ['SPLIT HORIZON %s' % VERSION] + ['module left out: %s' % p for p in content['ModuleProblems'] if ' ERROR ' in p] + first
    return game, first + story_update(game)


def wrap(lines, width=118):
    """The lines as the plain console prints them: none wider than `width`; a wrapped line keeps its indent and
    the rest hangs two further in. Table rows (two leading spaces) are left alone when they fit."""
    import textwrap
    out = []
    for line in lines:
        for part in str(line).split('\n'):
            if len(part) <= width:
                out.append(part)
                continue
            indent = part[:len(part) - len(part.lstrip(' '))]
            out.extend(textwrap.wrap(part, width=width, initial_indent='', subsequent_indent=indent + '  ', break_long_words=False, break_on_hyphens=False))
    return out


def plain_console(game, fresh):
    """The plain console has no picture, so: every drawn puzzle prints its board as text, and a NEW runner starts on
    code handshakes, the lock that reads well in words (Gandor 2026-11-30). A saved runner keeps their own setting.
    Returns the line that says so."""
    game['TextBoard'] = True
    if not fresh:
        return []
    game['State']['Puzzles'] = 'code'
    return ['', 'The console starts you on code handshakes: every lock is digits to guess. "puzzles mixed" gives each ICE its own',
            'puzzle, printed as a text board (grid prints it again).']


def main(argv=None):
    """python -m splithorizon [handle] [--seed N] [--save FILE]   or   python -m splithorizon --window"""
    import argparse
    import time
    if '--window' in (sys.argv[1:] if argv is None else argv):
        from . import window
        return window.main()
    parser = argparse.ArgumentParser(prog='splithorizon', description='Split Horizon, the console.')
    parser.add_argument('handle', nargs='?', default='runner', help='your runner name: letters, digits, - and _, 20 at most')
    parser.add_argument('--seed', type=int, default=None, help='the same seed is the same game')
    parser.add_argument('--save', default='', help='a save file: loaded when it exists, written by save and after each run')
    parser.add_argument('--window', action='store_true', help='open the deck window instead of the console')
    args = parser.parse_args(argv)
    seed = args.seed if args.seed is not None else int(time.time()) % 1000000
    fresh = not (args.save and os.path.isfile(args.save))
    try:
        game, lines = start(args.handle, seed, args.save)
    except (state_module.StateError, content_module.ContentError) as error:
        print('Cannot start: %s' % error)
        return 1
    lines = lines + plain_console(game, fresh)
    print('\n'.join(wrap(lines)))
    while not game['Quit']:
        try:
            line = input('%s> ' % prompt(game))
        except (EOFError, KeyboardInterrupt):
            print()
            break
        print('\n'.join(wrap(command(game, line))))
    return 0
