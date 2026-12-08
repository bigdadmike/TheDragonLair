"""matrix.py - what the Lattice view draws (owner 2026-11-25 23:33: "we do want detailed netrunning, the real focus of
the game... impress me").

This module reads a run and says what is on the grid: every node with where it stands on the isometric floor, what
you know of it, its ICE (type, strength, protocol, your odds against it), what you can do there (the same moves the
move list offers, so the view can never do anything the game would not), the links, the hunter, a rival, your
cyberdeck's programs with their cooldowns, the clocks and the handshake. matrixview.py draws it; nothing here touches
Tk, so the tests read it directly.

Everything comes from the game's own state and moves.moves(); the view adds no rules of its own."""
import re

from . import hunter, moves as moves_module, run as run_module, system

SKINS = {'logic': 'digits', 'brute': 'colours', 'phantom': 'glyphs'}   # how a handshake looks, by the ICE's protocol (owner 23:37)
KIND_SHAPE = {'Gateway': 'gate', 'Junction': 'pylon', 'DataStore': 'vault', 'Security': 'tower'}
ICE_COLOR = {'Barrier': 'barrier', 'Sentry': 'sentry', 'Attack': 'attack', 'Black': 'black', 'Tracer': 'tracer'}
ICE_WORD = {'Barrier': 'a wall: you cannot pass until it is broken', 'Sentry': 'an eye: it raises the alarm when it sees you',
            'Attack': 'a weapon: it hurts the deck when you meet it', 'Black': 'black ICE: it hurts you, not just the deck',
            'Tracer': 'a tracer: it speeds the trace while it stands'}


def layout(live):
    """{node id: (gx, gy)} on the isometric floor. Columns are hops from the entry (they run into the screen to the right),
    rows spread the nodes of one column across it, centred."""
    depth, order = {live['Entry']: 0}, [live['Entry']]
    for node_id in order:
        for near in system.neighbors(live, node_id):
            if near not in depth:
                depth[near] = depth[node_id] + 1
                order.append(near)
    for node in live['Nodes']:
        if node['Id'] not in depth:
            depth[node['Id']] = max(depth.values()) + 1
            order.append(node['Id'])
    columns = {}
    for node_id in order:
        columns.setdefault(depth[node_id], []).append(node_id)
    out = {}
    for column, ids in columns.items():
        for i, node_id in enumerate(ids):
            out[node_id] = (column * 3, (i - (len(ids) - 1) / 2.0) * 3)
    return out


def _known(run, node):
    return bool(node['Revealed'] or node['Visited'] or node['Id'] in run['Scanned'])


def _node_actions(model_moves, node_id, here):
    """The moves that act on one node: connect to it, or run a program on it; at your own node also what you do there."""
    out = []
    for m in model_moves:
        command = m['Command']
        if command == 'connect %s' % node_id or (command.startswith('run ') and command.endswith(' %s' % node_id) and len(command.split()) == 3):
            out.append(m)
        elif here and command.split()[0] in ('escalate', 'copy', 'loot', 'download', 'read', 'files', 'wait', 'jackout', 'scan'):
            out.append(m)
    return out


def _odds(run, program, ice):
    """What a program does against an ICE, in a word and a number: 'roll 70%' or 'handshake: 4 digits, 6 guesses'."""
    if program['Category'] == 'Stealth':
        return 'DC %d, %d%% to slip past' % (run_module.check_parts(program, ice, run)[1], run_module.match_chance(program, ice, run))
    if not run['Handshake']:
        return 'DC %d, %d%% to break' % (run_module.check_parts(program, ice, run)[1], run_module.match_chance(program, ice, run))
    from . import puzzles
    kind = puzzles.kind_for(ice)
    if kind != 'code' and run.get('PuzzleMode', 'mixed') != 'code':      # the ICE's own puzzle, not the code handshake
        spare = max(-3, min(3, int(program['Strength']) - int(ice['Strength'])))
        edge = run_module.protocol_edge(run_module._protocol(program), run_module._protocol(ice))
        bonus = spare + 2 * edge + int((run.get('Mods') or {}).get('Guesses', 0))
        return '%s: %s' % (puzzles.TITLES[kind].lower(), ('%+d moves to spare' % bonus) if bonus else 'an even budget')
    strength = int(ice['Strength'])
    length, guesses = (3, 5) if strength < 4 else (4, 7) if strength < 7 else (5, 9)
    spare = int(program['Strength']) - strength
    edge = run_module.protocol_edge(run_module._protocol(program), run_module._protocol(ice))
    mods = run.get('Mods') or {}
    guesses = max(2, guesses + max(-3, min(3, spare)) + 2 * edge + int(mods.get('Guesses', 0)))
    shown = (1 if edge > 0 or spare >= 3 else 0) + int(mods.get('Reveal', 0))
    return 'handshake: %d digits, %d guesses%s' % (length, guesses, ', %d shown' % min(length - 1, shown) if shown else '')


def model(game):
    """Everything the Lattice view draws, or None when you are not jacked in."""
    run = game['Run']
    if run is None:
        return None
    state, content = game['State'], game['Content']
    live = run['System']
    places = layout(live)
    offered = moves_module.moves(game)
    loaded = list(run['Loadout'])
    nodes = []
    for node in live['Nodes']:
        known = _known(run, node)
        ice = node['Ice']
        seen_ice = bool(ice and known)                     # the move list names it once the node is known; so does the view
        record = {'Id': node['Id'], 'Grid': places[node['Id']], 'Known': known, 'Kind': node['Kind'] if known else '',
                  'Shape': KIND_SHAPE.get(node['Kind'], 'pylon') if known else 'ghost', 'Here': node['Id'] == run['Position'],
                  'Visited': bool(node['Visited']), 'Objective': bool(node['Objective'] and (node['Visited'] or node['Id'] in run['Scanned'])),
                  'Done': bool(node['Objective'] and run.get('ObjectiveDone')), 'Looted': bool(node['Looted']),
                  'Loot': int(node['Loot']) if known and node['Id'] in run['Scanned'] + [run['Position']] else 0,
                  'Access': int(node.get('Access', 0)), 'Ley': int(node.get('Ley', 0)) if live.get('LeyKnown') else 0,
                  'Ice': None, 'Actions': _node_actions(offered['Moves'], node['Id'], node['Id'] == run['Position'])}
        if seen_ice:
            record['Ice'] = {'Name': ice['Name'], 'Type': ice['Type'], 'Strength': int(ice['Strength']), 'Protocol': run_module._protocol(ice),
                             'Up': run_module.ice_active(ice), 'Broken': bool(ice.get('Broken')), 'Bypassed': bool(ice.get('Bypassed')),
                             'Color': ICE_COLOR.get(ice['Type'], 'barrier'), 'What': ICE_WORD.get(ice['Type'], ''),
                             'Odds': [{'Program': p['Name'], 'Id': p['Id'], 'Odds': _odds(run, p, ice), 'Strength': int(p['Strength']),
                                       'Protocol': run_module._protocol(p)}
                                      for p in loaded if p['Category'] == 'Breaker' or (p['Category'] == 'Stealth' and ice['Type'] == 'Sentry')]}
        from . import netdepth
        found = netdepth.trap(node, known_only=True)
        record['Trap'] = found['Kind'] if found else ''
        nodes.append(record)
    links = [(l['A'], l['B']) for l in live['Links']]
    known_ids = {n['Id'] for n in nodes if n['Known']}
    hunt = run.get('Hunter')
    rival = run.get('Rival') or {}
    deck = []
    for p in loaded:
        left = max(0, int(run['ReadyAt'].get(p['Id'], 0)) - int(run['Ticks']))
        own = next((m for m in offered['Moves'] if m['Command'] == 'run %s' % p['Id']), None)
        deck.append({'Id': p['Id'], 'Name': p['Name'], 'Category': p['Category'], 'Strength': int(p['Strength']), 'Protocol': run_module._protocol(p),
                     'Cooling': left, 'Description': str(p.get('Description', '')), 'Self': own})
    puzzle = run.get('Puzzle')
    hand = None
    board = None
    if puzzle and puzzle.get('Kind', 'code') != 'code':
        from . import puzzles
        board = dict(puzzle, Title=puzzles.title(puzzle), Options=[c for _, c in puzzles.options(puzzle)], Node=puzzle['NodeId'],
                     Program=puzzle['ProgramName'], Ice=puzzle['IceName'], Left=int(puzzle['GuessesLeft']), Max=int(puzzle['GuessesMax']))
        for secret in ('Route', 'Path', 'Target') if puzzle['Kind'] == 'circuit' else ('Path',) if puzzle['Kind'] == 'breach' else ():
            board.pop(secret, None)
        if puzzle['Kind'] == 'circuit':
            board['Lit'] = sorted(list(x) for x in puzzles.powered(puzzle))
        elif puzzle['Kind'] == 'wave':
            board['Overlap'] = puzzles.closeness(puzzle)
        elif puzzle['Kind'] == 'mines':
            board['Near'] = {'%d,%d' % (r, c): puzzles.near(puzzle, r, c) for r, c in puzzle['Open']}
            board['Hit'] = list(puzzle.get('Boom', []))                              # switches you set off (the rest stay hidden)
            board['Count'] = len(puzzle['Mines'])
            for secret in ('Mines', 'Lane'):
                board.pop(secret, None)
    elif puzzle:
        rows = []
        for line in puzzle['History']:
            m = re.match(r'^\s*([\d ]+?)\s*->\s*(\d+) placed, (\d+) present', line)
            if m:
                rows.append({'Guess': m.group(1).replace(' ', ''), 'Placed': int(m.group(2)), 'Present': int(m.group(3))})
        ice_here = system.node(live, puzzle['NodeId'])['Ice'] or {}
        hand = {'Skin': SKINS.get(run_module._protocol(ice_here), 'digits'), 'Node': puzzle['NodeId'], 'Program': puzzle['ProgramName'], 'Ice': puzzle['IceName'], 'Length': puzzle['Length'],
                'Symbols': puzzle['Symbols'], 'Left': puzzle['GuessesLeft'], 'Max': puzzle['GuessesMax'], 'Known': puzzle['Known'], 'Rows': rows}
    general = [m for m in offered['Moves'] if m['Command'].split()[0] in ('jackout', 'wait', 'abort', 'scan')
               or (m['Command'].startswith('run ') and len(m['Command'].split()) == 2)]
    rules = hunter.rules(content) if hunt else {}
    from . import party                                  # SH2: the Decker in the net may be crew (Sable), played by her bot
    decker = party.holder(state, content, 'decker') or {'You': True, 'Name': state['Handle'], 'Id': 'you'}
    who = {'Id': decker['Id'], 'Name': decker['Name'], 'You': bool(decker['You']), 'Bot': bool(party.run_is_played_by_bot(state, content)),
           'Gender': '' if decker['You'] else ((party.crew.member_record(content, decker['Id']) or {}).get('Gender', ''))}
    mage_panel = None                                    # SH2: you play the mage (yours, or a crew mage you took): her spells
    rider = party.crew.mage(run)
    if rider is not None and (rider['Id'] == 'you' or party.controls(state, rider['Id'])) and not who['You']:
        spells = party.crew.spell_moves(run, content)
        mage_panel = {'Name': rider['Name'], 'You': rider['Id'] == 'you', 'Burnout': int(rider['Burnout']),
                      'Max': int(party.crew.data(content).get('BurnoutMax', 10)), 'Spells': spells}
    return {'System': live['Name'], 'Tier': int(live.get('Tier', 1)), 'Handle': who['Name'], 'Decker': who, 'Mage': mage_panel, 'Position': run['Position'],
            'Nodes': nodes, 'Links': [(a, b) for a, b in links if a in known_ids and b in known_ids],
            'Ghost': [(a, b) for a, b in links if (a in known_ids) != (b in known_ids)],
            'Trace': int(run['Ticks']), 'TraceMax': int(run['TraceMax']), 'Alarm': int(run['Alarm']), 'AlarmMax': int(run['AlarmMax']),
            'Integrity': int(run['Integrity']), 'IntegrityMax': int(run['IntegrityMax']), 'Status': run['Status'],
            'Hunter': {'At': hunt['At'], 'Next': hunter.next_in(run), 'Every': int(rules.get('Every', 3))} if hunt else None,
            'Rival': {'At': rival['At'], 'Name': rival.get('Name', '')} if rival and not rival.get('Gone', True) else None,
            'Deck': deck, 'Handshake': hand, 'Board': board, 'Title': offered['Title'], 'General': general, 'Moves': offered['Moves'],
            'Log': list(run.get('Log', []))[-6:], 'Crew': [c.get('Name', c.get('Id', '')) if isinstance(c, dict) else str(c) for c in run.get('Crew', []) if not (isinstance(c, dict) and c.get('Id') == who['Id'])]}


def iso(gx, gy, tile=38):
    """Floor grid to screen offset (2:1 isometric)."""
    return (gx - gy) * tile, (gx + gy) * tile / 2.0
