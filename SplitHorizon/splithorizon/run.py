"""The hacking run: moving through a system, running programs against ICE, the trace clock and the alarm, and the
handshake (Jedi's code-breaking puzzle, Mastermind rules).

A run is one dict; there is no hidden state, and all randomness goes through rng. Every action returns
{'Ok', 'Reason', 'Text', 'Ticks'}; Reason is '' when Ok is True.
Status: active, jackedout, traced, deckfail. Behaviour is the PowerShell reference's (SH.Run.ps1), with one
correction ruled by Gandor: Masking's cooldown counts from the clock after the push.

Perks: reflex (cheaper actions at high alarm), buffer (absorbs the first Black ICE hit), eyes (free scan on entry),
cooling (one free retry of a failed Breaker), friday (alarm penalty halved), rush (trace 10 shorter).
"""
from . import rng, system

BEATS = {'brute': 'logic', 'logic': 'phantom', 'phantom': 'brute'}


def _result(ok, reason='', text='', ticks=0):
    return {'Ok': ok, 'Reason': reason, 'Text': text, 'Ticks': ticks}


def new_run(live_system, loadout, trace_max=40, integrity=5, perks=(), handshake=False):
    """loadout: the program records the runner loaded. handshake: a Breaker opens the puzzle instead of rolling."""
    perks = list(perks)
    if 'rush' in perks:
        trace_max = max(15, trace_max - 10)
    if handshake:
        trace_max += 10      # the handshake takes guesses, and guesses take ticks
    entry = system.node(live_system, live_system['Entry'])
    entry['Revealed'] = True
    entry['Visited'] = True
    if entry['Access'] < 1:
        entry['Access'] = 1
    run = {'System': live_system, 'Position': str(live_system['Entry']), 'Ticks': 0, 'TraceMax': trace_max, 'Alarm': 0, 'AlarmMax': 10,
           'Integrity': integrity, 'IntegrityMax': integrity, 'Loadout': list(loadout), 'ReadyAt': {}, 'Scanned': [],
           'DecoyCharges': 0, 'ShieldPoints': 0, 'Loot': 0, 'Health': 3, 'Perks': perks,
           'RerollLeft': 1 if 'cooling' in perks else 0, 'BufferLeft': 1 if 'buffer' in perks else 0, 'Flatline': False,
           'Handshake': bool(handshake), 'Puzzle': None, 'ObjectiveDone': False, 'Status': 'active', 'Log': []}
    for neighbor_id in system.neighbors(live_system, run['Position']):
        system.node(live_system, neighbor_id)['Revealed'] = True
    return run


# ---------------------------------------------------------------- the numbers

def success_chance(program_strength, ice_strength):
    """Percent that a program beats ICE: 50, plus 20 for each point of strength above the ICE, inside 10..95."""
    return max(10, min(95, 50 + 20 * (int(program_strength) - int(ice_strength))))


def protocol_edge(attacker, defender):
    """The triangle: brute beats logic, logic beats phantom, phantom beats brute. 1 when the attacker has the edge,
    -1 when the defender has it, 0 otherwise (or when either side has no protocol)."""
    a, d = str(attacker or '').lower(), str(defender or '').lower()
    if a == '' or d == '' or a == d or a not in BEATS:
        return 0
    if BEATS[a] == d:
        return 1
    if BEATS.get(d) == a:
        return -1
    return 0


def _protocol(record):
    return str(record.get('Protocol', '') or '') if record else ''


def check_parts(program, ice, run=None):
    """The d20 break (owner 00:22): d20 + 4 a point of program strength + 4 for the protocol edge (or -4) + your Logic
    (Intuition for Stealth) against DC 11 + 4 a point of ICE strength. At equal strength and no edge: half the time,
    as before. Returns (parts, dc)."""
    edge = protocol_edge(_protocol(program), _protocol(ice))
    parts = [(4 * int(program['Strength']), '%s strength %d' % (program['Name'], int(program['Strength'])))]
    if edge:
        parts.append((4 * edge, 'protocol %s vs %s' % (_protocol(program), _protocol(ice))))
    mods = (run or {}).get('Mods') or {}
    if program.get('Category') == 'Stealth':
        if int(mods.get('Intuition', 0)):
            parts.append((int(mods['Intuition']), 'Intuition'))
    elif int(mods.get('Logic', 0)):
        parts.append((int(mods['Logic']), 'Logic'))
    combo = (run or {}).get('ComboNow')
    if combo:
        parts.append((int(combo[1]), 'combo %s' % combo[0]))
    return parts, 11 + 4 * int(ice['Strength']) + int((run or {}).get('DcShift', 0))     # the difficulty level (owner 00:53)


def roll_line(program, ice, roll, need=None, extra='', run=None):
    from . import dice
    parts, dc = check_parts(program, ice, run)
    return dice.check_lines('%s vs %s%s' % (program['Name'], ice['Name'], extra), roll, parts, dc,
                            note=' (%s, strength %d)' % (ice['Type'], int(ice['Strength'])))


def broke(program, ice, roll, run=None):
    from . import dice
    parts, dc = check_parts(program, ice, run)
    return dice.passed(roll, parts, dc)


def match_chance(program, ice, run=None):
    """The chance of the d20 break, in percent (for the buttons and the target lock)."""
    from . import dice
    parts, dc = check_parts(program, ice, run)
    return dice.odds(parts, dc)


def action_cost(run, base_ticks):
    """Every action costs its base ticks plus one tick for each 3 points of alarm (6 with the friday perk)."""
    cost = base_ticks + run['Alarm'] // (6 if 'friday' in run['Perks'] else 3)
    if 'reflex' in run['Perks'] and run['Alarm'] >= 6:
        cost -= 1
    if run.get('FirstCut') and not run.get('FirstDone') and int(run['Ticks']) == 0:
        cost += int(run['FirstCut'])               # the first action of the run (gear.json wet-02, con-04: the FirstTicks hook)
    cost += int(run.get('GearTicks', 0))          # stay-awake: -1 this run; its crash: +1 the next (gear.json con-07)
    return max(1, cost)


def cooldown(run, program):
    """A program's cooldown in this run: its own, less a coolant can's (gear.json con-02), less the fan's for the one
    program it is tuned to (gad-05, the Cooldown hook, N26). Never below 0."""
    fan = int(run.get('GearFan', 0)) if run.get('GearTuned') == program['Id'] else 0
    return max(0, int(program['Cooldown']) + int(run.get('GearCool', 0)) + fan)


def use_gear(run, effect):
    """A one-shot used from inside a run (the RunUse hook). effect: the item's numbers from gear_ruled.json RunUse.
    Changes the run and charges effect['Ticks'] if any; whether it may be used now is the caller's to ask (gear.py). Returns a result; Text is what happened, in a line."""
    said = []
    if int(effect.get('Integrity', 0)):
        before = int(run['Integrity'])
        run['Integrity'] = min(int(run['IntegrityMax']), before + int(effect['Integrity']))
        said.append('Deck integrity %+d: %d of %d.' % (run['Integrity'] - before, run['Integrity'], run['IntegrityMax']))
    if int(effect.get('Cooldown', 0)):
        run['GearCool'] = int(run.get('GearCool', 0)) + int(effect['Cooldown'])
        for program_id in list(run['ReadyAt']):
            run['ReadyAt'][program_id] = int(run['ReadyAt'][program_id]) + int(effect['Cooldown'])
        said.append('Every cooldown is %d tick%s shorter for this run.' % (-int(effect['Cooldown']), '' if int(effect['Cooldown']) == -1 else 's'))
    if int(effect.get('Trace', 0)):
        run['TraceMax'] = int(run['TraceMax']) + int(effect['Trace'])
        said.append('Trace limit %+d: now %d.' % (int(effect['Trace']), run['TraceMax']))
    if int(effect.get('ActionTicks', 0)):
        run['GearTicks'] = int(run.get('GearTicks', 0)) + int(effect['ActionTicks'])
        said.append('Every action costs %d tick less for this run (never less than 1).' % -int(effect['ActionTicks']))
    ticks = int(effect.get('Ticks', 0))
    if ticks and not _tick(run, ticks):
        return _result(False, 'traced', ' '.join(said), ticks)
    return _result(True, text=' '.join(said), ticks=ticks)


# ---------------------------------------------------------------- what happens to the runner

def _log(run, text):
    run['Log'].append('[%02d] %s' % (run['Ticks'], text))


def _tick(run, ticks):
    """Charges ticks. True while the run is still active, False when the trace completed."""
    run['Ticks'] += ticks
    if ticks > 0:
        run['FirstDone'] = True                    # whatever it was, the first action has been taken
    if run['Ticks'] >= run['TraceMax']:
        run['Ticks'] = run['TraceMax']
        run['Status'] = 'traced'
        _log(run, 'TRACE COMPLETE. Connection identified.')
        return False
    return True


def _alarm(run, amount):
    if amount > 0 and int((run.get('Mods') or {}).get('AlarmCut', 0)):
        amount = max(1, amount - int(run['Mods']['AlarmCut']))      # Intrusion: a node adds less alarm
    run['Alarm'] = max(0, min(run['AlarmMax'], run['Alarm'] + amount))


def _program_noise(run, program):
    """A program's noise; the first program of the run makes less with Quiet hands (gear.json cyb-09, the FirstNoise hook)."""
    noise = int(program['Noise'])
    if run.get('GearFirstNoise') and not run.get('FirstNoiseDone'):
        run['FirstNoiseDone'] = True
        noise = max(0, noise + int(run['GearFirstNoise']))
    return noise


def _damage(run, amount):
    """The shield soaks damage first. At 0 integrity the deck fails and the run ends. Returns what got through."""
    soaked = min(amount, run['ShieldPoints'])
    run['ShieldPoints'] -= soaked
    left = amount - soaked
    if left > 0 and int((run.get('Mods') or {}).get('IntegrityCut', 0)):
        left = max(1, left - int(run['Mods']['IntegrityCut']))       # Deckcraft: a hit takes less
    if left > 0:
        run['Integrity'] -= left
        if run.get('GearAutoJackOut') and run['Integrity'] <= 1 and run['Status'] == 'active':
            run['Integrity'] = max(1, run['Integrity'])      # the Dead-man relay (gear.json cyb-07, the AutoJackOut hook)
            run['GearAutoJackOut'] = 0
            run['Status'] = 'jackedout'
            _log(run, 'The dead-man relay fires: it pulls you out at %d integrity.' % run['Integrity'])
            return left
        if run['Integrity'] <= 0:
            run['Integrity'] = 0
            run['Status'] = 'deckfail'
            _log(run, 'DECK FAILURE. Connection dropped.')
    return left


def _health_damage(run, amount):
    """Black ICE hurts the runner, not the deck. At 0 health the runner flatlines. Returns what was taken."""
    if run['BufferLeft'] > 0:
        run['BufferLeft'] -= 1
        return 0
    run['Health'] -= amount
    if run['Health'] <= 0:
        run['Health'] = 0
        run['Status'] = 'deckfail'
        run['Flatline'] = True
        _log(run, 'FLATLINE. The last thing you see is the cursor.')
    return amount


def ice_active(ice):
    return ice is not None and not ice['Broken'] and not ice['Bypassed']


def loaded_program(run, program_id):
    for program in run['Loadout']:
        if program['Id'] == program_id:
            return program
    return None


# ---------------------------------------------------------------- the actions

def move(run, node_id):
    if run['Status'] != 'active':
        return _result(False, 'run is over')
    live = run['System']
    if node_id not in system.neighbors(live, run['Position']):
        return _result(False, 'not linked: %s' % node_id)
    target = system.node(live, node_id)
    if not target['Revealed']:
        return _result(False, 'not revealed: %s' % node_id)
    active = ice_active(target['Ice'])
    ice = target['Ice']
    if active and ice['Type'] == 'Barrier':
        return _result(False, 'blocked by %s' % ice['Name'])
    cost = action_cost(run, 1)
    if not _tick(run, cost):
        return _result(False, 'traced', ticks=cost)
    came_from = run['Position']
    run['Position'] = node_id
    if target.get('Trap'):
        from . import netdepth                       # tripwires and mirrors (owner 00:31)
        sprung, bounced = netdepth.entered(run, target, came_from)
        if bounced:
            _log(run, sprung.strip())
            return _result(run['Status'] == 'active', '' if run['Status'] == 'active' else 'traced', sprung.strip(), cost)
    else:
        sprung = ''
    target['Visited'] = True
    if target['Access'] < 1:
        target['Access'] = 1
    for neighbor_id in system.neighbors(live, node_id):
        system.node(live, neighbor_id)['Revealed'] = True
    text = 'Moved to %s.' % node_id
    if active:
        if run['DecoyCharges'] > 0:
            run['DecoyCharges'] -= 1
            text = 'Moved to %s. %s chased the decoy.' % (node_id, ice['Name'])
        elif ice['Type'] == 'Sentry':
            _alarm(run, 3)
            text = 'Moved to %s. %s saw you: alarm +3.' % (node_id, ice['Name'])
        elif ice['Type'] == 'Attack':
            taken = _damage(run, int(ice['Damage']))
            text = 'Moved to %s. %s hit the deck for %d.' % (node_id, ice['Name'], taken)
        elif ice['Type'] == 'Tracer':
            _tick(run, 3)
            text = 'Moved to %s. %s is live: the trace jumped 3.' % (node_id, ice['Name'])
        elif ice['Type'] == 'Black':
            taken = _health_damage(run, int(ice['Damage']))
            if taken == 0:
                text = 'Moved to %s. %s reached for you and the neural buffer took it.' % (node_id, ice['Name'])
            else:
                text = 'Moved to %s. %s went through the deck and into you. Health %d/3.' % (node_id, ice['Name'], run['Health'])
    if 'eyes' in run['Perks']:
        for near_id in system.neighbors(live, node_id):
            if near_id not in run['Scanned']:
                run['Scanned'].append(near_id)
    text += sprung
    _log(run, text)
    if run['Status'] != 'active':
        return _result(False, run['Status'], text, cost)
    return _result(True, text=text, ticks=cost)


def _break_failure(run, program, target):
    """What ICE does to a Breaker that failed: Attack hits the deck, Black hits the runner. Returns the line."""
    ice = target['Ice']
    text = '%s failed against %s.' % (program['Name'], ice['Name'])
    if ice['Type'] == 'Attack':
        taken = _damage(run, int(ice['Damage']))
        text = '%s failed against %s, which hit the deck for %d.' % (program['Name'], ice['Name'], taken)
    if ice['Type'] == 'Black':
        _health_damage(run, int(ice['Damage']))
        text = '%s failed against %s, which came back through the wire. Health %d/3.' % (program['Name'], ice['Name'], run['Health'])
    return text


def run_program(run, program_id, target_node_id=''):
    """target_node_id is needed for a Breaker and for Stealth: the current node or a linked one."""
    if run['Status'] != 'active':
        return _result(False, 'run is over')
    program = loaded_program(run, program_id)
    if program is None:
        return _result(False, 'not loaded: %s' % program_id)
    if program_id in run['ReadyAt'] and run['Ticks'] < run['ReadyAt'][program_id]:
        return _result(False, 'cooling down: %d more ticks' % (run['ReadyAt'][program_id] - run['Ticks']))
    category = str(program['Category'])
    if category == 'Utility':
        return _result(False, 'works by itself while loaded')
    live = run['System']
    target = None
    if category in ('Breaker', 'Stealth'):
        if target_node_id == '':
            return _result(False, 'needs a target node')
        if target_node_id != run['Position'] and target_node_id not in system.neighbors(live, run['Position']):
            return _result(False, 'out of reach: %s' % target_node_id)
        target = system.node(live, target_node_id)
        if not ice_active(target['Ice']):
            return _result(False, 'no active ICE there')
        if category == 'Stealth' and target['Ice']['Type'] != 'Sentry':
            return _result(False, 'stealth only works on a Sentry')
    cost = action_cost(run, int(program['Ticks']))
    if category == 'Breaker' and run['Handshake']:
        cost = action_cost(run, 1)       # opening a handshake costs one tick; the guesses are where the time goes
    if not _tick(run, cost):
        return _result(False, 'traced', ticks=cost)
    run['ReadyAt'][program_id] = run['Ticks'] + cooldown(run, program)
    ok, reason, text = True, '', ''
    from . import netdepth                             # auto-breaks, combos, traps (owner 00:27-00:32); a no-op off the console
    combo = netdepth.combo_for(run, program, target_node_id)
    broke_now = False
    if combo and category in ('Breaker', 'Stealth'):
        run['ComboNow'] = combo
    if category == 'Scanner':
        found = []
        for near_id in system.neighbors(live, run['Position']):
            if near_id not in found:
                found.append(near_id)
            if int(program['Strength']) >= 4:
                for far_id in system.neighbors(live, near_id):
                    if far_id != run['Position'] and far_id not in found:
                        found.append(far_id)
        for found_id in found:
            system.node(live, found_id)['Revealed'] = True
            if found_id not in run['Scanned']:
                run['Scanned'].append(found_id)
        text = '%s scanned %d node(s).' % (program['Name'], len(found))
        run['Rolls'] = run.get('Rolls', []) + netdepth.scan(run, program, found)
        netdepth.remember(run, program, found)
    elif category == 'Breaker' and netdepth.auto_breaks(run, target['Ice']):
        target['Ice']['Broken'] = True                 # it is beneath you now: no roll, no puzzle
        broke_now = True
        text = 'AUTO-BREAK: %s folds %s (strength %d) on %s without a fight. (Your auto level is %d.)' % (
            program['Name'], target['Ice']['Name'], int(target['Ice']['Strength']), target_node_id, netdepth.auto_level(run))
    elif category == 'Breaker':
        _alarm(run, _program_noise(run, program))
        if run['Handshake']:
            from . import puzzles                      # the ICE's own puzzle (owner 00:27-00:34): circuit, breach, wave, or the code
            mods = run.get('Mods') or {}
            if puzzles.kind_for(target['Ice']) != 'code' and run.get('PuzzleMode', 'mixed') != 'code':
                run['Puzzle'] = puzzles.new(program, target['Ice'], target_node_id, int(mods.get('Guesses', 0)), int(mods.get('Reveal', 0)) + (1 if combo else 0))
                text = puzzles.intro(run['Puzzle'])
            else:
                run['Puzzle'] = new_puzzle(program, target['Ice'], target_node_id, int(mods.get('Guesses', 0)) + int(run.get('GearGuesses', 0)),
                                           int(mods.get('Reveal', 0)) + (1 if combo else 0))      # GearGuesses: the Handshake Primer (chip-09)
                text = puzzle_intro(run['Puzzle'])
                run['Rolls'] = run.get('Rolls', []) + puzzle_why(program, target['Ice'], run['Puzzle'])
        else:
            roll = rng.randint(1, 20)                  # the d20 (owner 00:22)
            hit = broke(program, target['Ice'], roll, run)
            rolls = roll_line(program, target['Ice'], roll, run=run)
            if not hit and run['RerollLeft'] > 0:
                run['RerollLeft'] -= 1
                roll = rng.randint(1, 20)
                hit = broke(program, target['Ice'], roll, run)
                rolls += roll_line(program, target['Ice'], roll, extra=', the free retry', run=run)
                _log(run, 'A free retry (the box fan, or your Edge).')
            run['Rolls'] = run.get('Rolls', []) + rolls
            if hit:
                target['Ice']['Broken'] = True
                broke_now = True
                text = '%s broke %s on %s.' % (program['Name'], target['Ice']['Name'], target_node_id)
            else:
                ok, reason = False, 'failed'
                text = _break_failure(run, program, target)
    elif category == 'Stealth':
        roll = rng.randint(1, 20)
        run['Rolls'] = run.get('Rolls', []) + roll_line(program, target['Ice'], roll, run=run)
        if broke(program, target['Ice'], roll, run):
            target['Ice']['Bypassed'] = True
            text = '%s slipped past %s on %s.' % (program['Name'], target['Ice']['Name'], target_node_id)
        else:
            ok, reason = False, 'failed'
            _alarm(run, 2)
            text = '%s was noticed by %s: alarm +2.' % (program['Name'], target['Ice']['Name'])
    elif category == 'Decoy':
        _alarm(run, _program_noise(run, program))
        run['DecoyCharges'] += 1
        text = '%s is running. The next Sentry or Attack ICE will chase it.' % program['Name']
    elif category == 'Masking':
        back = min(int(program['Strength']) + (int(combo[1]) if combo else 0), run['Ticks'])
        run['Ticks'] -= back
        # Differs from the reference on purpose (Gandor's ruling 2026-11-23 16:11): the cooldown counts from the clock
        # as it stands AFTER the push. The reference counted from before it, a hidden rule that made the wait longer.
        run['ReadyAt'][program_id] = run['Ticks'] + cooldown(run, program)
        text = '%s pushed the trace back %d tick(s).' % (program['Name'], back)
    elif category == 'Shield':
        run['ShieldPoints'] += int(program['Strength'])
        text = '%s is up: shield %d.' % (program['Name'], run['ShieldPoints'])
    else:
        ok, reason = False, 'unknown category: %s' % category
    run.pop('ComboNow', None)
    if combo:
        text = 'COMBO %s (+%d). %s' % (combo[0], combo[1], text)
    if category != 'Scanner':
        netdepth.remember(run, program, [target_node_id] if target_node_id else [], broke_now)
    if text != '':
        _log(run, text)
    return _result(ok, reason, text, cost)


# ---------------------------------------------------------------- the handshake (Jedi's design)

def new_puzzle(program, ice, node_id, extra=0, reveal=0):
    """A hidden code of symbols 1-6. Its length comes from the ICE, the guesses from the match-up.
      ICE strength 1-3: 3 symbols, 5 guesses.  4-6: 4 symbols, 7 guesses.  7+: 5 symbols, 9 guesses.
      Plus the strength difference (inside -3..+3) and 2 for a protocol edge either way. Never fewer than 2 guesses.
      A protocol edge, or 3 points of strength to spare, shows one symbol of the code before the first guess."""
    ice_strength = int(ice['Strength'])
    length, guesses = 3, 5
    if ice_strength >= 4:
        length, guesses = 4, 7
    if ice_strength >= 7:
        length, guesses = 5, 9
    spare = int(program['Strength']) - ice_strength
    edge = protocol_edge(_protocol(program), _protocol(ice))
    guesses = max(2, guesses + max(-3, min(3, spare)) + 2 * edge + int(extra))     # Lockwork and Logic: more tries
    code = [str(rng.randint(1, 6)) for _ in range(length)]
    known = ['.'] * length
    if edge > 0 or spare >= 3:
        show = rng.randint(0, length - 1)
        known[show] = code[show]
    for _ in range(int(reveal)):                       # your deck and chrome read part of the code (owner 00:25); never all of it
        hidden = [i for i, k in enumerate(known) if k == '.']
        if len(hidden) <= 1:
            break
        show = hidden[rng.randint(0, len(hidden) - 1)]
        known[show] = code[show]
    return {'ProgramId': str(program['Id']), 'ProgramName': str(program['Name']), 'NodeId': node_id, 'IceName': str(ice['Name']),
            'Code': ''.join(code), 'Length': length, 'Symbols': 6, 'GuessesLeft': guesses, 'GuessesMax': guesses, 'Edge': edge,
            'Known': ''.join(known), 'History': [], 'Extra': int(extra)}


def puzzle_why(program, ice, puzzle):
    """How the handshake's guesses were made (no dice in a handshake; the numbers are shown all the same)."""
    from . import dice
    strength = int(ice['Strength'])
    base = 5 if strength < 4 else 7 if strength < 7 else 9
    spare = max(-3, min(3, int(program['Strength']) - strength))
    parts = [(spare, 'strength %d vs %d' % (int(program['Strength']), strength))]
    if puzzle['Edge']:
        parts.append((2 * puzzle['Edge'], 'protocol %s vs %s' % (_protocol(program), _protocol(ice))))
    if int(puzzle.get('Extra', 0)):
        parts.append((int(puzzle['Extra']), 'Lockwork and Logic'))
    return dice.note('%s vs %s: %d guesses = %s for a %d-symbol code (ICE strength %d)%s.' % (
        program['Name'], ice['Name'], puzzle['GuessesMax'], dice.parts_text(base, parts), puzzle['Length'], strength,
        ', never fewer than 2' if base + sum(a for a, _ in parts) < 2 else ''))


def puzzle_intro(puzzle):
    edge_text = ''
    if puzzle['Edge'] > 0:
        edge_text = ' Your protocol has the edge: more guesses, one symbol shown.'
    if puzzle['Edge'] < 0:
        edge_text = ' Wrong protocol for this ICE: fewer guesses.'
    known_text = ''
    if puzzle['Known'] != '.' * puzzle['Length']:
        known_text = ' Known so far: %s' % ' '.join(puzzle['Known'])
    return ('HANDSHAKE  %s against %s: a code of %d symbols, each 1-%d. %d guesses, one tick each. Type the digits (like %s) or abort.%s%s'
            % (puzzle['ProgramName'], puzzle['IceName'], puzzle['Length'], puzzle['Symbols'], puzzle['GuessesLeft'], '123456'[:puzzle['Length']], edge_text, known_text))


def puzzle_score(code, guess):
    """Mastermind scoring: (placed, present). Placed = right symbol, right place; present = right symbol, wrong
    place; no symbol is counted twice."""
    placed, code_left, guess_left = 0, [], []
    for c, g in zip(code, guess):
        if c == g:
            placed += 1
        else:
            code_left.append(c)
            guess_left.append(g)
    present = 0
    for symbol in guess_left:
        if symbol in code_left:
            present += 1
            code_left.remove(symbol)
    return placed, present


def guess(run, digits):
    """One guess at the open handshake. Costs a tick. Solving it breaks the ICE; running out fails like a failed Breaker."""
    if run['Status'] != 'active':
        return _result(False, 'run is over')
    puzzle = run['Puzzle']
    if puzzle is None:
        return _result(False, 'no handshake open')
    if len(digits) != puzzle['Length']:
        return _result(False, 'a guess is %d digits' % puzzle['Length'])
    if any(not ('1' <= symbol <= str(puzzle['Symbols'])) for symbol in digits):
        return _result(False, 'digits 1-%d only' % puzzle['Symbols'])
    if not _tick(run, 1):
        run['Puzzle'] = None
        return _result(False, 'traced', ticks=1)
    target = system.node(run['System'], puzzle['NodeId'])
    program = loaded_program(run, puzzle['ProgramId'])
    placed, present = puzzle_score(puzzle['Code'], digits)
    puzzle['GuessesLeft'] -= 1
    puzzle['Known'] = ''.join(g if g == c else k for g, c, k in zip(digits, puzzle['Code'], puzzle['Known']))
    line = '  %s  ->  %d placed, %d present' % (' '.join(digits), placed, present)
    puzzle['History'].append(line)
    if placed == puzzle['Length']:
        target['Ice']['Broken'] = True
        from . import netdepth
        netdepth.remember(run, program, [puzzle['NodeId']], True)
        run.setdefault('Solved', []).append('code')
        run['Puzzle'] = None
        used = puzzle['GuessesMax'] - puzzle['GuessesLeft']
        text = '%s  HANDSHAKE ACCEPTED in %d. %s broke %s on %s.' % (line, used, program['Name'], target['Ice']['Name'], puzzle['NodeId'])
        _log(run, text)
        return _result(True, text=text, ticks=1)
    if puzzle['GuessesLeft'] <= 0:
        if run['RerollLeft'] > 0:
            run['RerollLeft'] -= 1
            puzzle['GuessesLeft'] = 2
            text = '%s\n  The box fan kicked in. Two more guesses, free.' % line
            _log(run, text)
            return _result(True, text=text, ticks=1)
        run['Puzzle'] = None
        text = '%s\n  HANDSHAKE REFUSED. The code was %s. %s' % (line, puzzle['Code'], _break_failure(run, program, target))
        _log(run, text)
        return _result(False, 'failed', text, 1)
    text = '%s   (%d left, known %s)' % (line, puzzle['GuessesLeft'], ' '.join(puzzle['Known']))
    return _result(True, text=text, ticks=1)


def abort_handshake(run):
    """Walking away from a half-done handshake counts as a failed break: the ICE saw you."""
    puzzle = run['Puzzle']
    if puzzle is None:
        return _result(False, 'no handshake open')
    run['Puzzle'] = None
    if not _tick(run, 1):
        return _result(False, 'traced', ticks=1)
    if puzzle.get('Trap'):
        text = 'You leave the tripwire on %s alone. It is still there.' % puzzle['NodeId']
        _log(run, text)
        return _result(True, text=text, ticks=1)
    target = system.node(run['System'], puzzle['NodeId'])
    program = loaded_program(run, puzzle['ProgramId'])
    text = '%s dropped. ' % {'circuit': 'Circuit', 'breach': 'Breach', 'wave': 'Wave', 'mines': 'Minefield'}.get(puzzle.get('Kind', 'code'), 'Handshake') + _break_failure(run, program, target)
    _log(run, text)
    return _result(False, 'failed', text, 1)


# ---------------------------------------------------------------- access, data, the way out

def escalate(run):
    """Raises access on the current node from guest (1) to user (2)."""
    if run['Status'] != 'active':
        return _result(False, 'run is over')
    here = system.node(run['System'], run['Position'])
    if here['Access'] >= 2:
        return _result(False, 'already at user access')
    cost = action_cost(run, 3)
    if not _tick(run, cost):
        return _result(False, 'traced', ticks=cost)
    here['Access'] = 2
    text = 'User access on %s.' % run['Position']
    _log(run, text)
    return _result(True, text=text, ticks=cost)


def copy(run):
    """Copies what the current node holds. Needs user access. A loaded Utility program halves the time."""
    if run['Status'] != 'active':
        return _result(False, 'run is over')
    here = system.node(run['System'], run['Position'])
    loot = int(here['Loot'])
    if not here['Objective'] and loot <= 0:
        return _result(False, 'nothing to copy here')
    if here['Looted']:
        return _result(False, 'already copied')
    if here['Access'] < 2:
        return _result(False, 'needs user access')
    base = 4 if here['Objective'] else 2 + loot // 50
    if any(program['Category'] == 'Utility' for program in run['Loadout']):
        base = (base + 1) // 2
    cost = action_cost(run, base)
    if not _tick(run, cost):
        return _result(False, 'traced', ticks=cost)
    here['Looted'] = True
    run['Loot'] += loot
    text = 'Copied data worth %d from %s.' % (loot, run['Position'])
    if here.get('Trap'):
        from . import netdepth                       # honeypots (owner 00:31)
        text += netdepth.copied(run, here)
    if here['Objective']:
        run['ObjectiveDone'] = True
        text = 'Objective copied from %s.' % run['Position']
    _log(run, text)
    return _result(True, text=text, ticks=cost)


def jack_out(run):
    """Always works. Active Attack or Black ICE on the current node gets one hit in first."""
    if run['Status'] != 'active':
        return _result(False, 'run is over')
    here = system.node(run['System'], run['Position'])
    text = 'Jacked out.'
    ice = here['Ice']
    if ice_active(ice) and ice['Type'] in ('Attack', 'Black'):
        if ice['Type'] == 'Attack':
            _damage(run, int(ice['Damage']))
        else:
            _health_damage(run, int(ice['Damage']))
        text = 'Jacked out. %s got one more hit in on the way.' % ice['Name']
        if run['Status'] != 'active':
            return _result(False, 'deck failed', text)
    run['Status'] = 'jackedout'
    _log(run, text)
    return _result(True, text=text)


def wait(run):
    """One tick passes: cooldowns run down, the trace does not stop."""
    if _tick(run, 1):
        return _result(True, text='You wait. The clock does not.', ticks=1)
    return _result(False, 'traced', 'You waited one tick too long.', 1)


def summary(run):
    """Success means the runner got out with the objective."""
    return {'Status': run['Status'], 'Success': run['Status'] == 'jackedout' and run['ObjectiveDone'], 'Ticks': run['Ticks'],
            'Alarm': run['Alarm'], 'Integrity': run['Integrity'], 'Loot': run['Loot'], 'ObjectiveDone': run['ObjectiveDone'],
            'Health': run['Health'], 'Flatline': run['Flatline']}
