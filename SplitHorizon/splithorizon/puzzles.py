"""puzzles.py - ICE you have to solve, not just roll against (owner 2026-11-26 00:27-00:29: "not all attacks and programs
should be mastermind... I want puzzles and opponents, I want graphical puzzles... we are going to be primarily mouse
driven").

When a Breaker meets ICE in handshake mode, the ICE's type sets the puzzle:
  Barrier  CIRCUIT   a grid of conduit tiles; rotate them (click) until power runs from the source on the left to
                     the sink on the right. The tiles are the solution, scrambled: only rotation stands in the way.
  Sentry   BREACH    a grid of codes and a target sequence. The first pick is from the top row; after that you
                     alternate: the column of the last pick, then its row, and so on. Get the sequence into your
                     buffer, in order, before the buffer is full.
  Tracer   WAVE      the tracer's carrier wave: tune frequency, amplitude and phase until your wave lies on theirs.
                     Each nudge is a move; the closer you are, the brighter the overlap.
  Attack   MINEFIELD the ICE's kill-switches are buried in a grid. Probe cells (each shows how many switches touch
                     it; zeros open up around them) and clear a lane of probed cells from the left edge to the right.
                     Probing a switch costs two moves and the ICE hits the deck. Flags are free.
  Black              the CODE handshake (the Mastermind one, run.py).
Every puzzle has a move budget from the ICE's strength against your program, the protocol edge, Lockwork and Logic
(the same sources as the code's guesses), and costs a tick every second move as you work: a solved puzzle breaks the ICE; running out is a
failed break (the ICE gets its hit in). The puzzle is made from the run's own dice when it opens, so a save replays it.
Commands (the Lattice view's clicks send these): rot <row> <col>, pick <row> <col>, tune <f|a|p> <+|->, probe <row> <col>, flag <row> <col>, hint, abort."""
import re

from . import rng

DIRS = 'NESW'
OPP = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}
STEP = {'N': (-1, 0), 'S': (1, 0), 'E': (0, 1), 'W': (0, -1)}
CODES = ['1C', '55', 'BD', 'E9', '7A', 'FF']
KIND_FOR = {'Barrier': 'circuit', 'Sentry': 'breach', 'Tracer': 'wave', 'Attack': 'mines'}
TITLES = {'circuit': 'CIRCUIT', 'breach': 'BREACH', 'wave': 'WAVE', 'mines': 'MINEFIELD', 'code': 'HANDSHAKE'}


def kind_for(ice):
    return KIND_FOR.get(str(ice.get('Type', '')), 'code')


def _rotate(openings, turns=1):
    return ''.join(sorted((DIRS[(DIRS.index(d) + turns) % 4] for d in openings), key=DIRS.index))


def _budget(program, ice, extra, base):
    from . import run as run_module
    spare = max(-3, min(3, int(program['Strength']) - int(ice['Strength'])))
    edge = run_module.protocol_edge(run_module._protocol(program), run_module._protocol(ice))
    return max(2, base + spare + 2 * edge + int(extra)), edge


def new(program, ice, node_id, extra=0, reveal=0):
    """A puzzle for this ICE (not the code: run.new_puzzle makes that one). The move budget never drops below the
    shortest solution, so a clean solve is always possible; a weak program only leaves no room for mistakes."""
    p = _new(program, ice, node_id, extra, reveal)
    if p is not None:
        floor = len(solve_steps(p))
        if p['GuessesMax'] < floor:
            p['GuessesMax'] = p['GuessesLeft'] = floor
    return p


def _new(program, ice, node_id, extra=0, reveal=0):
    kind = kind_for(ice)
    strength = int(ice['Strength'])
    common = {'Kind': kind, 'ProgramId': str(program['Id']), 'ProgramName': str(program['Name']), 'NodeId': node_id, 'IceName': str(ice['Name']),
              'History': [], 'Extra': int(extra), 'Moves': 0}
    hints = max(0, int(reveal) + (1 if int(program['Strength']) >= strength + 2 else 0) - (1 if strength >= 7 else 0))   # owner 00:34
    if kind == 'circuit':
        size = 4 if strength < 4 else 5 if strength < 7 else 6
        grid, path = _circuit(size)
        scrambled = [[{'Open': t} for t in row] for row in grid]
        wrong = 0
        for r in range(size):
            for c in range(size):
                cell = scrambled[r][c]
                cell['Open'] = _rotate(cell['Open'], rng.randint(0, 3))
                if (r, c) in path and cell['Open'] != grid[r][c]:
                    wrong += 1
        if wrong == 0:                                   # straight tiles turned twice look the same: never hand over a solved board
            r0, c0 = path[rng.randint(0, len(path) - 1)]
            scrambled[r0][c0]['Open'] = _rotate(scrambled[r0][c0]['Open'])
            wrong = 1
        budget, edge = _budget(program, ice, extra, 2 * wrong + 3)
        return dict(common, Size=size, Grid=scrambled, Source=path[0][0], Sink=path[-1][0], Route=[[r, c, grid[r][c]] for r, c in path],
                    GuessesLeft=budget, GuessesMax=budget, Edge=edge, Hints=hints)
    if kind == 'breach':
        size = 5 if strength < 5 else 6
        length = 3 if strength < 4 else 4 if strength < 7 else 5
        grid = [[CODES[rng.randint(0, len(CODES) - 1)] for _ in range(size)] for _ in range(size)]
        target = [CODES[rng.randint(0, len(CODES) - 1)] for _ in range(length)]
        r, c, horizontal = 0, rng.randint(0, size - 1), True       # a path that carries the sequence, so it can be done (row, then column, then row...)
        used = set()
        _breach_path = []
        for i, code in enumerate(target):
            if i > 0:
                if horizontal:
                    options = [x for x in range(size) if (r, x) not in used and x != c]
                    c = options[rng.randint(0, len(options) - 1)]
                else:
                    options = [y for y in range(size) if (y, c) not in used and y != r]
                    r = options[rng.randint(0, len(options) - 1)]
            grid[r][c] = code
            used.add((r, c))
            _breach_path.append((r, c))
            horizontal = not horizontal
        budget, edge = _budget(program, ice, extra, length + 2)
        return dict(common, Size=size, Grid=grid, Target=target, Buffer=[], Picked=[], Line=('row', 0), GuessesLeft=budget, GuessesMax=budget,
                    Edge=edge, Hints=hints, Path=[list(x) for x in _breach_path], Glow=[])
    if kind == 'wave':
        target = {'f': rng.randint(1, 8), 'a': rng.randint(1, 5), 'p': rng.randint(0, 7)}
        mine = {'f': rng.randint(1, 8), 'a': rng.randint(1, 5), 'p': rng.randint(0, 7)}
        while mine == target:
            mine['p'] = (mine['p'] + 3) % 8
        need = abs(mine['f'] - target['f']) + abs(mine['a'] - target['a']) + min(abs(mine['p'] - target['p']), 8 - abs(mine['p'] - target['p']))
        budget, edge = _budget(program, ice, extra, need + 2)
        return dict(common, Target=target, Mine=mine, GuessesLeft=budget, GuessesMax=budget, Edge=edge, Hints=hints, Locked=[])
    if kind == 'mines':
        rows, cols = (5, 6) if strength < 4 else (6, 7) if strength < 7 else (7, 8)
        lane = _lane(rows, cols)
        free = [(r, c) for r in range(rows) for c in range(cols) if (r, c) not in lane]
        count = min(len(free) - 1, rows * cols // 5 + strength)
        mines = []
        for _ in range(count):
            mines.append(list(free.pop(rng.randint(0, len(free) - 1))))
        p = dict(common, Rows=rows, Cols=cols, Mines=mines, Lane=[list(x) for x in lane], Open=[], Flags=[], Hits=0,
                 Edge=0, Hints=hints)
        _open_cell(p, lane[0][0], lane[0][1])                        # the way in is always probed for you
        if lane_done(p):                                              # the flood did it all: only the way in, then
            p['Open'] = [list(lane[0])]
        steps = len(solve_steps(p))
        budget, edge = _budget(program, ice, extra, steps + 3)
        p.update(GuessesLeft=budget, GuessesMax=budget, Edge=edge)
        return p
    return None


def _lane(rows, cols):
    """A safe lane from the left edge to the right edge (the mines are laid around it)."""
    r = rng.randint(0, rows - 1)
    lane = [(r, 0)]
    c = 0
    while c < cols - 1:
        if rng.randint(0, 2) == 0 and len(lane) > 1:
            nr = max(0, min(rows - 1, r + (1 if rng.randint(0, 1) else -1)))
            if (nr, c) not in lane:
                r = nr
                lane.append((r, c))
                continue
        c += 1
        lane.append((r, c))
    return lane


def near(p, r, c):
    """How many kill-switches touch a cell (the eight around it)."""
    mines = {tuple(m) for m in p['Mines']}
    return sum((r + dr, c + dc) in mines for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc)


def _open_cell(p, r, c):
    """Opens a cell; a zero opens its neighbours too (the classic flood)."""
    mines = {tuple(m) for m in p['Mines']}
    todo, opened = [(r, c)], {tuple(x) for x in p['Open']}
    while todo:
        y, x = todo.pop()
        if (y, x) in opened or (y, x) in mines or not (0 <= y < p['Rows'] and 0 <= x < p['Cols']):
            continue
        opened.add((y, x))
        p['Open'].append([y, x])
        if near(p, y, x) == 0:
            todo += [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]


def lane_done(p):
    """True when probed cells join the left edge to the right edge (4-way)."""
    opened = {tuple(x) for x in p['Open']}
    todo = [(r, 0) for r in range(p['Rows']) if (r, 0) in opened]
    seen = set(todo)
    while todo:
        r, c = todo.pop()
        if c == p['Cols'] - 1:
            return True
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (r + dr, c + dc)
            if n in opened and n not in seen:
                seen.add(n)
                todo.append(n)
    return False


def _circuit(size):
    """A route from the left edge to the right edge, as tiles; the other cells get decoy tiles. Returns (grid, path)."""
    r = rng.randint(0, size - 1)
    path = [(r, 0)]
    seen = {(r, 0)}
    c = 0
    while c < size - 1:
        options = []
        for d in ('E', 'N', 'S'):
            dr, dc = STEP[d]
            nr, nc = r + dr, c + dc
            if 0 <= nr < size and 0 <= nc < size and (nr, nc) not in seen:
                options.append(d)
        d = options[rng.randint(0, len(options) - 1)] if len(options) > 1 and rng.randint(0, 2) == 0 else ('E' if 'E' in options else options[0])
        dr, dc = STEP[d]
        r, c = r + dr, c + dc
        path.append((r, c))
        seen.add((r, c))
    grid = [[None] * size for _ in range(size)]
    for i, (pr, pc) in enumerate(path):
        ins = 'W' if i == 0 else _dir(path[i - 1], (pr, pc), into=True)
        outs = 'E' if i == len(path) - 1 else _dir((pr, pc), path[i + 1])
        grid[pr][pc] = ''.join(sorted({ins, outs}, key=DIRS.index))
    shapes = ['NS', 'EW', 'NE', 'ES', 'SW', 'NW', 'NES', 'ESW']
    for y in range(size):
        for x in range(size):
            if grid[y][x] is None:
                grid[y][x] = shapes[rng.randint(0, len(shapes) - 1)]
    return grid, path


def _dir(a, b, into=False):
    dr, dc = b[0] - a[0], b[1] - a[1]
    d = next(k for k, v in STEP.items() if v == (dr, dc))
    return OPP[d] if into else d


def powered(p):
    """The cells power reaches from the source (left edge, the source row), following open, matching sides."""
    size, grid = p['Size'], p['Grid']
    start = (p['Source'], 0)
    if 'W' not in grid[start[0]][0]['Open']:
        return set()
    lit, todo = {start}, [start]
    while todo:
        r, c = todo.pop()
        for d in grid[r][c]['Open']:
            dr, dc = STEP[d]
            nr, nc = r + dr, c + dc
            if 0 <= nr < size and 0 <= nc < size and (nr, nc) not in lit and OPP[d] in grid[nr][nc]['Open']:
                lit.add((nr, nc))
                todo.append((nr, nc))
    return lit


def solved(p):
    if p['Kind'] == 'circuit':
        sink = (p['Sink'], p['Size'] - 1)
        return sink in powered(p) and 'E' in p['Grid'][sink[0]][sink[1]]['Open']
    if p['Kind'] == 'breach':
        t, b = p['Target'], p['Buffer']
        return any(b[i:i + len(t)] == t for i in range(len(b) - len(t) + 1))
    if p['Kind'] == 'wave':
        return p['Mine'] == p['Target']
    if p['Kind'] == 'mines':
        return lane_done(p)
    return False


def closeness(p):
    """0..100: how near the wave is (the view brightens with it)."""
    t, m = p['Target'], p['Mine']
    off = abs(t['f'] - m['f']) * 12 + abs(t['a'] - m['a']) * 10 + min(abs(t['p'] - m['p']), 8 - abs(t['p'] - m['p'])) * 8
    return max(0, 100 - off)


def options(p):
    """The legal actions, as commands with labels (the move list; the view draws them as clicks)."""
    out = []
    if p['Kind'] == 'circuit':
        for r in range(p['Size']):
            for c in range(p['Size']):
                if not p['Grid'][r][c].get('Locked'):
                    out.append(('Rotate %s%d' % ('ABCDEF'[r], c + 1), 'rot %d %d' % (r, c)))
    elif p['Kind'] == 'breach':
        axis, index = p['Line']
        for k in range(p['Size']):
            r, c = (index, k) if axis == 'row' else (k, index)
            if (r, c) not in [tuple(x) for x in p['Picked']]:
                out.append(('Pick %s at %s%d' % (p['Grid'][r][c], 'ABCDEF'[r], c + 1), 'pick %d %d' % (r, c)))
    elif p['Kind'] == 'wave':
        for key, word in (('f', 'frequency'), ('a', 'amplitude'), ('p', 'phase')):
            if key in p.get('Locked', []):
                continue
            out.append(('%s up' % word.capitalize(), 'tune %s +' % key))
            out.append(('%s down' % word.capitalize(), 'tune %s -' % key))
    elif p['Kind'] == 'mines':
        opened = {tuple(x) for x in p['Open']}
        flags = {tuple(x) for x in p['Flags']}
        for r in range(p['Rows']):
            for c in range(p['Cols']):
                if (r, c) not in opened and (r, c) not in flags:
                    out.append(('Probe %s%d' % ('ABCDEFGH'[r], c + 1), 'probe %d %d' % (r, c)))
    if int(p.get('Hints', 0)) > 0:
        out.append(('Use a hint (%d left)' % int(p['Hints']), 'hint'))
    return out


def title(p):
    left = '%d move%s left' % (p['GuessesLeft'], '' if p['GuessesLeft'] == 1 else 's')
    if p['Kind'] == 'circuit':
        return 'CIRCUIT on %s: rotate the tiles until power runs from the left edge (row %s) to the right (row %s). %s.' % (
            p['NodeId'], 'ABCDEF'[p['Source']], 'ABCDEF'[p['Sink']], left)
    if p['Kind'] == 'breach':
        axis, index = p['Line']
        return 'BREACH on %s: get %s into the buffer, in order. Pick from %s %s. Buffer: %s. %s.' % (
            p['NodeId'], ' '.join(p['Target']), axis, 'ABCDEF'[index] if axis == 'row' else index + 1, ' '.join(p['Buffer']) or 'empty', left)
    if p['Kind'] == 'wave':
        return 'WAVE on %s: tune your carrier onto the tracer\'s. Overlap %d%%. %s.' % (p['NodeId'], closeness(p), left)
    if p['Kind'] == 'mines':
        return 'MINEFIELD on %s: probe a lane of cells from the left edge to the right. %d switch(es) buried, %d hit. %s.' % (
            p['NodeId'], len(p['Mines']), int(p['Hits']), left)
    return ''


ROWS = 'ABCDEFGH'


def cell_words(words):
    """'B2' as the two numbers the commands take: ['1', '1']. Anything else comes back as it was, so 'rot 1 1' still
    works. A text player reads B2 on the board and should be able to type B2."""
    if len(words) == 1 and len(words[0]) == 2 and words[0][0].upper() in ROWS and words[0][1].isdigit() and words[0][1] != '0':
        return [str(ROWS.index(words[0][0].upper())), str(int(words[0][1]) - 1)]
    return list(words)


def board(p, legend=True):
    """The open puzzle as text, one screen, so it can be played with no picture at all: on the console, or by ear
    (Gandor 2026-11-30: a CIRCUIT cannot be played by text). ASCII only. The code handshake has no board: its line
    already says what is known. legend=False leaves out the two lines that explain the marks (after the first look)."""
    lines = _board(p)
    return lines if legend else [line for line in lines if not line.startswith('  ' + LEGEND)]


LEGEND = '| '


def _board(p):
    kind = p.get('Kind', 'code')
    if kind == 'circuit':
        size = p['Size']
        lines = ['       ' + ''.join('%-6d' % (c + 1) for c in range(size)).rstrip()]
        for r in range(size):
            cells = ''.join('%-6s' % ((p['Grid'][r][c]['Open'] or '-') + ('*' if p['Grid'][r][c].get('Locked') else '')) for c in range(size)).rstrip()
            lines.append('  %s %s  %s%s' % (ROWS[r], '>' if r == p['Source'] else ' ', cells.ljust(6 * size - 2), '  >' if r == p['Sink'] else ''))
        lines = [line.rstrip() for line in lines]
        lines.append('  | Each tile lists the sides it opens: N up, E right, S down, W left. * is locked in place.')
        lines.append('  | Power comes in at the > on the left and must leave at the > on the right. rot B2 turns B2 a quarter turn.')
        return lines
    if kind == 'breach':
        size = p['Size']
        picked = [tuple(x) for x in p['Picked']]
        axis, index = p['Line']
        lines = ['       ' + ''.join('%-4d' % (c + 1) for c in range(size)).rstrip()]
        for r in range(size):
            cells = ''.join('%-4s' % ('--' if (r, c) in picked else p['Grid'][r][c]) for c in range(size)).rstrip()
            lines.append(('  %s    %s%s' % (ROWS[r], cells, '   <' if axis == 'row' and r == index else '')).rstrip())
        if axis == 'col':
            lines.append('       ' + ''.join('%-4s' % ('^' if c == index else '') for c in range(size)).rstrip())
        lines.append('  Wanted, in order: %s. In the buffer: %s. -- is used.' % (' '.join(p['Target']), ' '.join(p['Buffer']) or 'nothing'))
        lines.append('  | Pick from %s now: pick and a cell on it, like pick %s. After a row you pick from that column, then that row.' % (
            'row %s' % ROWS[index] if axis == 'row' else 'column %d' % (index + 1), '%s1' % ROWS[index] if axis == 'row' else 'A%d' % (index + 1)))
        return lines
    if kind == 'wave':
        lines = []
        for key, word, top in (('f', 'frequency', 8), ('a', 'amplitude', 5), ('p', 'phase', 7)):
            mine, theirs = p['Mine'][key], p['Target'][key]
            if key in p.get('Locked', []) or mine == theirs:
                where = 'on theirs'
            elif key == 'p':
                up = (theirs - mine) % 8
                where = 'theirs is %d step%s up' % (up, '' if up == 1 else 's') if up <= 4 else 'theirs is %d step%s down' % (8 - up, '' if 8 - up == 1 else 's')
            else:
                where = 'theirs is higher' if theirs > mine else 'theirs is lower'
            lines.append('  %-10s %d of %d   %s   (tune %s + or tune %s -)' % (word, mine, top, where, key, key))
        lines.append('  Overlap %d percent.' % closeness(p))
        lines.append('  | Phase goes round: one up from 7 is 0.')
        return lines
    if kind == 'mines':
        rows, cols = p['Rows'], p['Cols']
        opened = {tuple(x) for x in p['Open']}
        flags = {tuple(x) for x in p['Flags']}
        mines = {tuple(x) for x in p['Mines']}
        lines = ['       ' + ''.join('%-3d' % (c + 1) for c in range(cols)).rstrip()]
        for r in range(rows):
            cells = []
            for c in range(cols):
                if (r, c) in opened:
                    cells.append('X' if (r, c) in mines else (str(near(p, r, c)) if near(p, r, c) else '.'))
                else:
                    cells.append('F' if (r, c) in flags else '#')
            lines.append('  %s    %s' % (ROWS[r], '  '.join(cells)))
        lines.append('  | # not probed, F your flag, . probed and nothing touches it, a number counts the switches touching it, X one you hit.')
        lines.append('  | Open a lane of probed cells from column 1 to column %d. probe B2 opens B2; flag B2 marks it.' % cols)
        return lines
    return []


def act(run, words):
    """One action on the open puzzle. Returns a run._result."""
    from . import run as run_module, system
    p = run['Puzzle']
    if p is None or p.get('Kind', 'code') == 'code':
        return run_module._result(False, 'no puzzle open')
    verb = words[0] if words else ''
    nums = [w for w in words[1:]]
    if verb in ('rot', 'pick', 'probe', 'flag') and not all(re.fullmatch(r'[0-9]{1,3}', n) for n in nums):
        return run_module._result(False, 'type the cell as the board says it, like %s B2' % verb)
    note = ''
    if p['Kind'] == 'circuit' and verb == 'rot' and len(nums) == 2 and all(n.isdigit() for n in nums):
        r, c = int(nums[0]), int(nums[1])
        if not (0 <= r < p['Size'] and 0 <= c < p['Size']) or p['Grid'][r][c].get('Locked'):
            return run_module._result(False, 'not a tile you can turn')
        p['Grid'][r][c]['Open'] = _rotate(p['Grid'][r][c]['Open'])
        note = 'rotated %s%d' % ('ABCDEF'[r], c + 1)
        cost = 1 if p['Moves'] % 2 == 1 else 0          # a tick every second turn of a tile
    elif p['Kind'] == 'breach' and verb == 'pick' and len(nums) == 2 and all(n.isdigit() for n in nums):
        r, c = int(nums[0]), int(nums[1])
        axis, index = p['Line']
        if (axis == 'row' and r != index) or (axis == 'col' and c != index) or [r, c] in p['Picked'] or not (0 <= r < p['Size'] and 0 <= c < p['Size']):
            return run_module._result(False, 'pick from the highlighted %s' % axis)
        p['Picked'].append([r, c])
        p['Buffer'].append(p['Grid'][r][c])
        p['Line'] = ('col', c) if axis == 'row' else ('row', r)
        note = 'picked %s' % p['Grid'][r][c]
        cost = 1 if p['Moves'] % 2 == 1 else 0          # a tick every second pick (a code guess is a tick, and takes longer to think)
    elif p['Kind'] == 'wave' and verb == 'tune' and len(nums) == 2 and nums[0] in ('f', 'a', 'p') and nums[1] in ('+', '-'):
        key, way = nums[0], 1 if nums[1] == '+' else -1
        if key in p.get('Locked', []):
            return run_module._result(False, 'that dial is locked on')
        top = {'f': 8, 'a': 5, 'p': 7}[key]
        low = 0 if key == 'p' else 1
        value = p['Mine'][key] + way
        if key == 'p':
            value %= 8
        p['Mine'][key] = max(low, min(top, value))
        note = '%s %s' % ({'f': 'frequency', 'a': 'amplitude', 'p': 'phase'}[key], 'up' if way > 0 else 'down')
        cost = 1 if p['Moves'] % 2 == 1 else 0          # a tick every second nudge
    elif p['Kind'] == 'mines' and verb == 'flag' and len(nums) == 2 and all(n.isdigit() for n in nums):
        cell = [int(nums[0]), int(nums[1])]
        if not (0 <= cell[0] < p['Rows'] and 0 <= cell[1] < p['Cols']):
            return run_module._result(False, 'not a cell on this board')
        if cell in p['Open']:
            return run_module._result(False, 'that cell is already probed')
        if cell in p['Flags']:
            p['Flags'].remove(cell)
        else:
            p['Flags'].append(cell)
        return run_module._result(True, text='MINEFIELD: %s %s%d. %s' % ('flagged' if cell in p['Flags'] else 'unflagged', 'ABCDEFGH'[cell[0]], cell[1] + 1, title(p)))
    elif p['Kind'] == 'mines' and verb == 'probe' and len(nums) == 2 and all(n.isdigit() for n in nums):
        r, c = int(nums[0]), int(nums[1])
        if not (0 <= r < p['Rows'] and 0 <= c < p['Cols']) or [r, c] in p['Open']:
            return run_module._result(False, 'not a cell you can probe')
        if [r, c] in p['Flags']:
            p['Flags'].remove([r, c])
        cost = 1 if p['Moves'] % 2 == 1 else 0          # a tick every second probe
        if [r, c] in p['Mines']:
            p['Hits'] = int(p['Hits']) + 1
            p['GuessesLeft'] = int(p['GuessesLeft']) - 1                 # a switch costs two moves in all
            p['Flags'].append([r, c])
            p['Boom'] = list(p.get('Boom', [])) + [[r, c]]
            ice = system.node(run['System'], p['NodeId'])['Ice'] or {'Damage': 2}
            taken = run_module._damage(run, max(1, int(ice.get('Damage', 2)) // 2))
            note = 'probed %s%d - a KILL-SWITCH. The ICE hits the deck for %d' % ('ABCDEFGH'[r], c + 1, taken)
            if run['Status'] != 'active':
                run['Puzzle'] = None
                return run_module._result(False, 'deck failure', note + '.', cost)
        else:
            _open_cell(p, r, c)
            note = 'probed %s%d: %d' % ('ABCDEFGH'[r], c + 1, near(p, r, c))
    elif verb == 'hint':
        return use_hint(run)
    else:
        return run_module._result(False, 'that is not a move here (%s)' % ', '.join(c for _, c in options(p)[:3]))
    p['Moves'] = int(p['Moves']) + 1
    p['GuessesLeft'] = int(p['GuessesLeft']) - 1
    p['History'].append('  %s' % note)
    if cost and not run_module._tick(run, cost):
        run['Puzzle'] = None
        return run_module._result(False, 'traced', ticks=cost)
    target = system.node(run['System'], p['NodeId'])
    program = run_module.loaded_program(run, p['ProgramId'])
    if solved(p):
        run['Puzzle'] = None
        text = '%s: %s. %s %s in %d moves. %s' % (TITLES[p['Kind']], note, TITLES[p['Kind']], 'ROUTED' if p['Kind'] == 'circuit' else
                                                  'COMPLETE' if p['Kind'] in ('breach', 'mines') else 'LOCKED ON', p['Moves'], _won(run, p, program, target))
        run_module._log(run, text)
        return run_module._result(True, text=text, ticks=cost)
    if p['GuessesLeft'] <= 0:
        if run['RerollLeft'] > 0:
            run['RerollLeft'] -= 1
            p['GuessesLeft'] = 2
            text = '%s: %s. Out of moves - a free retry gives you two more.' % (TITLES[p['Kind']], note)
            run_module._log(run, text)
            return run_module._result(True, text=text, ticks=cost)
        run['Puzzle'] = None
        if p.get('Trap'):
            from . import netdepth
            text = '%s: %s. Out of moves. %s' % (TITLES[p['Kind']], note, netdepth.puzzle_done(run, p, False))
        else:
            text = '%s: %s. Out of moves. %s' % (TITLES[p['Kind']], note, run_module._break_failure(run, program, target))
        run_module._log(run, text)
        return run_module._result(False, 'failed', text, cost)
    return run_module._result(True, text='%s: %s. %s' % (TITLES[p['Kind']], note, title(p)), ticks=cost)


def _won(run, p, program, target):
    """A solved puzzle: the ICE breaks (or the trap is cut). Returns the line."""
    from . import netdepth
    if p.get('Trap'):
        run.setdefault('Solved', []).append('disarm')
        return netdepth.puzzle_done(run, p, True)
    target['Ice']['Broken'] = True
    netdepth.remember(run, program, [p['NodeId']], True)
    run.setdefault('Solved', []).append(p['Kind'])
    return '%s broke %s on %s.' % (program['Name'], target['Ice']['Name'], p['NodeId'])


def use_hint(run):
    """Spend a hint (owner 00:34: hints by difficulty, your bonuses and apps): the circuit sets one tile of the route
    right and locks it; the breach lights the cell to pick next; the wave locks one dial onto the carrier. Free of ticks."""
    from . import run as run_module
    p = run['Puzzle']
    if int(p.get('Hints', 0)) <= 0:
        return run_module._result(False, 'no hints left (better chrome, plugins and a stronger program give more)')
    p['Hints'] = int(p['Hints']) - 1
    if p['Kind'] == 'circuit':
        for r, c, want in p['Route']:
            if p['Grid'][r][c]['Open'] != want:
                p['Grid'][r][c]['Open'] = want
                p['Grid'][r][c]['Locked'] = True
                text = 'HINT: %s%d is set on the route and locked.' % ('ABCDEF'[r], c + 1)
                break
        else:
            text = 'HINT: the route is already right; finish the ends.'
    elif p['Kind'] == 'breach':
        done = len(p['Buffer'])
        nxt = next((pos for pos in p['Path'] if list(pos) not in p['Picked']), None)
        if nxt is None or done > 0 and p['Buffer'] != [p['Grid'][r][c] for r, c in p['Path'][:done]]:
            text = 'HINT: your buffer has left the route. Find %s in the highlighted line.' % p['Target'][0]
        else:
            p['Glow'] = [list(nxt)]
            text = 'HINT: pick %s at %s%d next.' % (p['Grid'][nxt[0]][nxt[1]], 'ABCDEF'[nxt[0]], nxt[1] + 1)
    elif p['Kind'] == 'mines':
        nxt = next((x for x in p['Lane'] if x not in p['Open']), None)
        if nxt is None:
            text = 'HINT: the lane is open.'
        else:
            _open_cell(p, nxt[0], nxt[1])
            text = 'HINT: %s%d is safe, and probed for you.' % ('ABCDEFGH'[nxt[0]], nxt[1] + 1)
    else:
        key = next((k for k in ('f', 'a', 'p') if p['Mine'][k] != p['Target'][k]), None)
        if key is None:
            text = 'HINT: you are on it.'
        else:
            p['Mine'][key] = p['Target'][key]
            p['Locked'] = list(p['Locked']) + [key]
            text = 'HINT: the %s dial locks onto the carrier.' % {'f': 'frequency', 'a': 'amplitude', 'p': 'phase'}[key]
    p['History'].append('  ' + text)
    if solved(p):
        from . import system
        target = system.node(run['System'], p['NodeId'])
        program = run_module.loaded_program(run, p['ProgramId'])
        run['Puzzle'] = None
        text += ' %s solved. %s' % (TITLES[p['Kind']], _won(run, p, program, target))
        run_module._log(run, text)
    return run_module._result(True, text=text)


def intro(p):
    return '%s  %s against %s. %s' % (TITLES[p['Kind']], p['ProgramName'], p['IceName'], title(p))


def solve_steps(p):
    """The commands that solve an open puzzle (the bots and the tests use this; a player never sees it)."""
    if p.get('Kind', 'code') == 'code':
        return [p['Code']]
    out = []
    if p['Kind'] == 'circuit':
        for r, c, want in p['Route']:
            have = p['Grid'][r][c]['Open']
            for turns in range(4):
                if _rotate(have, turns) == want:
                    out += ['rot %d %d' % (r, c)] * turns
                    break
    elif p['Kind'] == 'breach':
        out = ['pick %d %d' % (r, c) for r, c in p['Path']]
    elif p['Kind'] == 'wave':
        for key in ('f', 'a', 'p'):
            diff = p['Target'][key] - p['Mine'][key]
            if key == 'p':
                diff = diff % 8
                if diff > 4:
                    diff -= 8
            out += ['tune %s %s' % (key, '+' if diff > 0 else '-')] * abs(diff)
    elif p['Kind'] == 'mines':
        q = {'Rows': p['Rows'], 'Cols': p['Cols'], 'Mines': p['Mines'], 'Open': [list(x) for x in p['Open']]}
        for r, c in p['Lane']:
            if lane_done(q):
                break
            if [r, c] not in q['Open']:
                out.append('probe %d %d' % (r, c))
                _open_cell(q, r, c)
    return out
