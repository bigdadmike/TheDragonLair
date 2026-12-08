"""netdepth.py - the dungeon in the net (owner 2026-11-26 00:27-00:32: "not all attacks and programs should be
mastermind... inherent actions, like auto hacks x lev and below, and application chaining or combo moves, and watch
out the more advanced the system the more it will have to push back"; "maybe in a node map there is honeypots, false
nodes, and other traps, all good dungeons have them"; "we make scanning and information gathering important").

Everything here is laid on a run by the console when you take a job (run['Depth'] = True); a run built any other way
(the unit tests of run.py) has none of it.

TRAPS, laid by a hash of the seed, the job and the node, more likely in a higher tier (at most one, two from tier 3), on the board's own jobs (the story's systems are
set pieces):
  tripwire   on a Junction or Security node. Walk in blind and it springs: alarm +1, trace +3. A known one can be
             disarmed (disarm <node>: the minefield puzzle, or a d20 roll in classic mode) or walked into anyway.
  honeypot   on a side DataStore: the loot looks three times as big. Copy it and it springs: alarm +5, trace +4,
             and the hunter (if the system has one) knows where you are. Copying a known honeypot is your choice.
  mirror     a false node hung off a junction, dressed as a fat DataStore. Connect and the echo bounces you back
             where you came from: trace +4, and the mirror is gone.
SCANNING finds them: every node a Scanner reveals gets a d20 check, d20 + 2 x scanner strength + Surveillance +
Intuition against DC 10 + 2 x the trap's level. A trap you found shows on the map and in the move list. Scanning
twice from the same node is a deeper look (+3).
AUTO-BREAK: ICE at or below your auto level (Icebreaking + Intrusion over 4, plus chrome) falls as you work at it:
no roll, no puzzle, one tick. Black ICE never does.
COMBOS (a program run straight after another, inside 4 ticks):
  LOCK-ON    Scanner, then a Breaker on a node it scanned: +2 to the break (or one more hint in a puzzle).
  SMOKE      Decoy, then Stealth: +4 to slip past.
  CLEAN EXIT a Breaker that broke ICE, then Masking: the trace drops 2 more.
PUSHBACK: a tier 3+ board system (not the story's set pieces) fights back when the alarm is high (once a run at tier 3, twice at tier 4): it re-arms one broken ICE behind you
(REBOOT), or runs a security sweep (SWEEP: trace +2), or, tier 4, shortens the trace (BACKTRACE: limit -2). Data in
data/netdepth.json would override the numbers; the defaults are here.
"""
import zlib

from . import system

DEFAULTS = {'TrapChance': {'1': 10, '2': 18, '3': 26, '4': 34}, 'Tripwire': {'Alarm': 1, 'Trace': 3}, 'Honeypot': {'Alarm': 5, 'Trace': 4, 'Show': 3},
            'Mirror': {'Trace': 4}, 'ScanDc': 10, 'DeepScan': 3, 'ComboTicks': 4, 'LockOn': 2, 'Smoke': 4, 'CleanExit': 2,
            'Push': {'From': 3, 'Alarm': 8, 'Every': 8}}


def rules(content):
    out = dict(DEFAULTS)
    out.update((content or {}).get('NetDepth') or {})
    return out


def _h(*parts):
    return zlib.crc32(':'.join(str(p) for p in parts).encode('utf-8'))


# ---------------------------------------------------------------- laying the dungeon

def lay(state, content, run, job):
    """Traps and mirrors for this run, and the depth rules switched on. Returns nothing: you find out by scanning."""
    r = rules(content)
    run['Depth'] = True
    run['SetPiece'] = not job.get('Generated')
    run['Combo'] = None
    run['Pushed'] = 0
    live = run['System']
    tier = max(1, int(live.get('Tier', 1)))
    from . import difficulty
    chance = int(r['TrapChance'].get(str(min(tier, 4)), 30)) * difficulty.value(state, 'Traps', content) // 100
    run['PushFrom'] = difficulty.value(state, 'PushFrom', content)
    seed = (state['Rng']['Seed'], job.get('Id', job.get('Name', '')), state['Day'])
    most = (1 + tier // 3) if job.get('Generated') else 0              # one trap in a small system, two from tier 3; the
                                                                       # story's own systems are set pieces and get none
    if job.get('Traps'):                                               # a module encounter that asks for one (the tutorial)
        most, chance = max(most, 1), 100
    for node in live['Nodes']:
        if sum(1 for n in live['Nodes'] if n.get('Trap')) >= most:
            break
        if node['Id'] == live['Entry'] or node['Objective'] or node.get('Trap'):
            continue
        roll = _h(*(seed + (node['Id'], 'trap'))) % 100
        if roll >= chance:
            continue
        level = tier + _h(*(seed + (node['Id'], 'lvl'))) % 2
        if node['Kind'] == 'DataStore' and int(node.get('Loot', 0)) > 0:
            node['Trap'] = {'Kind': 'honeypot', 'Level': level, 'Known': False}
            node['Loot'] = int(node['Loot']) * int(r['Honeypot']['Show'])
        elif node['Kind'] in ('Junction', 'Security'):
            node['Trap'] = {'Kind': 'tripwire', 'Level': level, 'Known': False}
    junctions = [n for n in live['Nodes'] if n['Kind'] == 'Junction']
    if junctions and most and _h(*(seed + ('mirror',))) % 100 < chance + 10:
        host = junctions[_h(*(seed + ('mirror-host',))) % len(junctions)]
        mid = 'm%d' % (len(live['Nodes']) + 1)
        live['Nodes'].append({'Id': mid, 'Kind': 'DataStore', 'Loot': 300 * tier, 'Objective': False, 'Ice': None, 'Access': 0,
                              'Revealed': False, 'Visited': False, 'Looted': False, 'Trap': {'Kind': 'mirror', 'Level': tier + 1, 'Known': False}})
        live['Links'].append({'A': host['Id'], 'B': mid})


def trap(node, known_only=False):
    t = node.get('Trap')
    if not t or t.get('Gone'):
        return None
    if known_only and not t.get('Known'):
        return None
    return t


WORDS = {'tripwire': 'TRIPWIRE', 'honeypot': 'HONEYPOT', 'mirror': 'MIRROR (a false node)'}


# ---------------------------------------------------------------- what scanning finds

def scan(run, program, found, content=None):
    """After a Scanner revealed `found`: a d20 for each node with a trap. Returns the roll lines (and the finds)."""
    if not run.get('Depth'):
        return []
    from . import dice, rng
    r = rules(content)
    mods = run.get('Mods') or {}
    deep = run.get('LastScanAt') == run['Position']
    run['LastScanAt'] = run['Position']
    lines = []
    for node_id in found:
        node = system.node(run['System'], node_id)
        t = trap(node)
        if t is None or t.get('Known'):
            continue
        parts = [(2 * int(program['Strength']), '%s strength %d' % (program['Name'], int(program['Strength'])))]
        if int(mods.get('Surveil', 0)):
            parts.append((int(mods['Surveil']), 'Surveillance'))
        if int(mods.get('Intuition', 0)):
            parts.append((int(mods['Intuition']), 'Intuition'))
        if deep:
            parts.append((int(r['DeepScan']), 'a second, deeper look'))
        dc = int(r['ScanDc']) + 2 * int(t['Level']) + int(run.get('DcShift', 0))
        roll = rng.randint(1, 20)
        lines += dice.check_lines('Scan %s for traps' % node_id, roll, parts, dc, 'DC', 'FOUND', 'MISSED')
        if dice.passed(roll, parts, dc):
            t['Known'] = True
            run.setdefault('Solved', []).append('found-trap')
            lines.append('  %s on %s. %s' % (WORDS[t['Kind']], node_id, {
                'tripwire': 'Disarm it (disarm %s) or go round.' % node_id,
                'honeypot': 'The data is bait. Copy it and the system knows.',
                'mirror': 'It is an echo. Connecting bounces you back.'}[t['Kind']]))
    return lines


# ---------------------------------------------------------------- springing them

def entered(run, node, came_from, content=None):
    """You connected to `node`. Returns (text, bounced): a trap's line, and True when a mirror threw you back."""
    t = trap(node)
    if not run.get('Depth') or t is None:
        return '', False
    from . import run as run_module
    r = rules(content)
    if t['Kind'] == 'tripwire':
        t['Gone'] = True
        run_module._alarm(run, int(r['Tripwire']['Alarm']))
        run_module._tick(run, int(r['Tripwire']['Trace']))
        return ' TRIPWIRE on %s: alarm +%d, trace +%d.%s' % (node['Id'], int(r['Tripwire']['Alarm']), int(r['Tripwire']['Trace']),
                                                         ' You knew it was there.' if t.get('Known') else ' A scan would have found it.'), False
    if t['Kind'] == 'mirror':
        t['Gone'] = True
        run_module._tick(run, int(r['Mirror']['Trace']))
        run['Position'] = came_from
        node['Revealed'] = False
        run['System']['Links'] = [l for l in run['System']['Links'] if node['Id'] not in (l['A'], l['B'])]
        return ' %s was a MIRROR: an echo of a node. It throws you back to %s. Trace +%d.' % (node['Id'], came_from, int(r['Mirror']['Trace'])), True
    return '', False


def copied(run, node, content=None):
    """You copied a node's data. A honeypot springs. Returns the line."""
    t = trap(node)
    if not run.get('Depth') or t is None or t['Kind'] != 'honeypot':
        return ''
    from . import run as run_module
    r = rules(content)
    t['Gone'] = True
    run_module._alarm(run, int(r['Honeypot']['Alarm']))
    run_module._tick(run, int(r['Honeypot']['Trace']))
    node['Loot'] = max(1, int(node['Loot']) // int(r['Honeypot']['Show']))
    run['Loot'] = max(0, int(run['Loot']) - int(node['Loot']) * (int(r['Honeypot']['Show']) - 1))
    if run.get('Hunter'):
        run['Hunter']['Next'] = int(run['Ticks'])                # it moves on your next action
    return ' It was a HONEYPOT: most of that data is garbage. Alarm +%d, trace +%d%s.' % (
        int(r['Honeypot']['Alarm']), int(r['Honeypot']['Trace']), ', and the hunter has your scent' if run.get('Hunter') else '')


def disarm_options(run):
    """Known tripwires in reach: [(node_id, level)]."""
    if not run.get('Depth'):
        return []
    out = []
    for node_id in system.neighbors(run['System'], run['Position']):
        node = system.node(run['System'], node_id)
        t = trap(node, known_only=True)
        if t and t['Kind'] == 'tripwire':
            out.append((node_id, int(t['Level'])))
    return out


def disarm(run, node_id, content=None):
    """disarm <node>: the minefield (handshake mode) or a d20 (classic). Returns a run._result."""
    from . import dice, puzzles, rng, run as run_module
    if node_id not in [n for n, _ in disarm_options(run)]:
        return run_module._result(False, 'no known tripwire on %s' % (node_id or 'that node'))
    breaker = max((p for p in run['Loadout'] if p['Category'] == 'Breaker'), key=lambda p: int(p['Strength']), default=None)
    if breaker is None:
        return run_module._result(False, 'disarming needs a Breaker loaded')
    t = system.node(run['System'], node_id)['Trap']
    cost = run_module.action_cost(run, 1)
    if not run_module._tick(run, cost):
        return run_module._result(False, 'traced', ticks=cost)
    if run['Handshake'] and run.get('PuzzleMode', 'mixed') != 'code':
        mods = run.get('Mods') or {}
        p = puzzles.new(breaker, {'Name': 'Tripwire', 'Type': 'Attack', 'Strength': int(t['Level']), 'Protocol': '', 'Damage': 2}, node_id,
                        int(mods.get('Guesses', 0)), int(mods.get('Reveal', 0)))
        p['Trap'] = True
        run['Puzzle'] = p
        return run_module._result(True, text='DISARM: the tripwire on %s is a minefield of its own. %s' % (node_id, puzzles.title(p)), ticks=cost)
    parts = [(4 * int(breaker['Strength']), '%s strength %d' % (breaker['Name'], int(breaker['Strength'])))]
    if int((run.get('Mods') or {}).get('Logic', 0)):
        parts.append((int(run['Mods']['Logic']), 'Logic'))
    dc = 11 + 4 * int(t['Level']) + int(run.get('DcShift', 0))
    roll = rng.randint(1, 20)
    run['Rolls'] = run.get('Rolls', []) + dice.check_lines('Disarm the tripwire on %s' % node_id, roll, parts, dc)
    if dice.passed(roll, parts, dc):
        t['Gone'] = True
        run.setdefault('Solved', []).append('disarm')       # the rolled cut counts as the puzzled one does
        return run_module._result(True, text='The tripwire on %s is cut.' % node_id, ticks=cost)
    run_module._alarm(run, 2)
    return run_module._result(False, 'failed', 'The tripwire on %s twitches: alarm +2. It is still there.' % node_id, cost)


def puzzle_done(run, p, won):
    """A trap's minefield ended: won cuts the wire; lost springs it. Returns the text."""
    from . import run as run_module
    node = system.node(run['System'], p['NodeId'])
    t = node.get('Trap') or {}
    t['Gone'] = True
    if won:
        return 'The tripwire on %s is cut.' % p['NodeId']
    r = rules(None)
    run_module._alarm(run, int(r['Tripwire']['Alarm']))
    return 'The tripwire on %s fires anyway: alarm +%d.' % (p['NodeId'], int(r['Tripwire']['Alarm']))


# ---------------------------------------------------------------- what better runners do without thinking

def auto_level(run):
    return int((run.get('Mods') or {}).get('Auto', 0)) if run.get('Depth') else 0


def auto_breaks(run, ice):
    return bool(ice) and ice['Type'] != 'Black' and int(ice['Strength']) <= auto_level(run)


def combo_for(run, program, target_id):
    """The combo this program makes after the last one, or None: (name, bonus)."""
    if not run.get('Depth'):
        return None
    last = run.get('Combo')
    if not last or int(run['Ticks']) - int(last['At']) > int(rules(None)['ComboTicks']):
        return None
    r = rules(None)
    cat = program['Category']
    if last['Cat'] == 'Scanner' and cat == 'Breaker' and target_id in last.get('Nodes', []):
        return ('LOCK-ON', int(r['LockOn']))
    if last['Cat'] == 'Decoy' and cat == 'Stealth':
        return ('SMOKE', int(r['Smoke']))
    if last['Cat'] == 'Breaker' and last.get('Broke') and cat == 'Masking':
        return ('CLEAN EXIT', int(r['CleanExit']))
    return None


def remember(run, program, nodes=(), broke=False):
    if run.get('Depth'):
        run['Combo'] = {'Cat': program['Category'], 'At': int(run['Ticks']), 'Nodes': list(nodes), 'Broke': bool(broke)}


# ---------------------------------------------------------------- the system pushes back

def pushback(state, content, run):
    """Tier 3+ with the alarm high: every few ticks the system does something, a few times a run. Returns the lines."""
    if not run.get('Depth') or run['Status'] != 'active':
        return []
    r = rules(content)['Push']
    tier = int(run['System'].get('Tier', 1))
    start = int(run.get('PushFrom', r['From']))
    if tier < start or int(run['Alarm']) < int(r['Alarm']):
        return []
    tier -= start - 2                                      # pushes a run: one at the first tier that pushes, then one more a tier
    if run.get('SetPiece'):
        return []                                                   # the story's set pieces keep the balance their author gave them
    beat = int(run['Ticks']) // int(r['Every'])
    if beat <= int(run.get('PushBeat', 0)) or int(run.get('Pushed', 0)) >= tier - 1:
        return []                                                  # a tier 2 system pushes once a run, a tier 3 twice...
    run['PushBeat'] = beat
    run['Pushed'] = int(run.get('Pushed', 0)) + 1
    from . import run as run_module
    live = run['System']
    pick = _h(state['Rng']['Seed'], live['Id'], beat) % (3 if int(live.get('Tier', 1)) >= 4 else 2)
    broken = [n for n in live['Nodes'] if n['Ice'] and n['Ice'].get('Broken') and n['Id'] != run['Position']]
    if pick == 0 and broken:
        node = broken[_h(live['Id'], beat, 'reboot') % len(broken)]
        node['Ice']['Broken'] = False
        text = 'PUSHBACK - REBOOT: the system restarts %s on %s. It is up again behind you.' % (node['Ice']['Name'], node['Id'])
    elif pick == 2:
        run['TraceMax'] = max(int(run['Ticks']) + 4, int(run['TraceMax']) - 2)
        text = 'PUSHBACK - BACKTRACE: their trace routine switches to a faster path. Trace limit -2.'
    else:
        run_module._tick(run, 2)
        text = 'PUSHBACK - SWEEP: a security sweep runs through the system. Trace +2.'
    run_module._log(run, text)
    return [text]
