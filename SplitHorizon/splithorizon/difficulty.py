"""difficulty.py - Easy, Normal, Hard, Master (owner 2026-11-26 00:53).

Picked when you make a runner, changed on the board with "difficulty <level>" (never in a run). What each level does
(DEFAULTS below; a content 'Difficulty' table, from a module, can override any of it):
  Trace     the trace limit of every run (+ or -)
  Dc        added to the DC of every d20 check you make in a run (breaks, slips, disarms; minus is easier)
  Budget    moves or guesses added to every puzzle (code, circuit, breach, wave, minefield)
  Hints     hints added to every puzzle (never below none)
  Hunter    added to the hunter's pace (+ is slower)
  Traps     percent of the usual trap chance on board jobs
  PushFrom  the lowest tier of board system that pushes back
  PayPct    job pay, percent added
  CostPct   rent, percent added
The level is shown on the board's status line and in the save list; state['Hardest'] keeps the hardest level the
runner has played at."""

ORDER = ('easy', 'normal', 'hard', 'master')
DEFAULTS = {
    'easy': {'Name': 'Easy', 'Line': 'A longer trace, softer ICE, more moves and hints, a slower hunter, fewer traps. For the story.',
             'Trace': 10, 'Dc': -2, 'Budget': 2, 'Hints': 1, 'Hunter': 1, 'Traps': 50, 'PushFrom': 9, 'PayPct': 0, 'CostPct': -10},
    'normal': {'Name': 'Normal', 'Line': 'The game as it was tuned.',
               'Trace': 0, 'Dc': 0, 'Budget': 0, 'Hints': 0, 'Hunter': 0, 'Traps': 100, 'PushFrom': 3, 'PayPct': 0, 'CostPct': 0},
    'hard': {'Name': 'Hard', 'Line': 'A shorter trace, harder ICE, fewer moves, more traps, systems push back from tier 2. Pays 15% more.',
             'Trace': -5, 'Dc': 2, 'Budget': -1, 'Hints': 0, 'Hunter': 0, 'Traps': 150, 'PushFrom': 2, 'PayPct': 15, 'CostPct': 10},
    'master': {'Name': 'Master', 'Line': 'The net as it really is: short traces, hard ICE, tight puzzles, no hints, a fast hunter, '
                                         'traps everywhere, every system pushes back. Pays 30% more. Rent is 25% more.',
               'Trace': -10, 'Dc': 4, 'Budget': -2, 'Hints': -9, 'Hunter': -1, 'Traps': 200, 'PushFrom': 1, 'PayPct': 30, 'CostPct': 25},
}


def level(state):
    found = str((state or {}).get('Difficulty', 'normal') or 'normal').lower()
    return found if found in ORDER else 'normal'


def rules(state, content=None):
    table = dict(DEFAULTS)
    table.update((content or {}).get('Difficulty') or {})
    out = dict(DEFAULTS['normal'])
    out.update(table.get(level(state), {}))
    return out


def value(state, key, content=None):
    return int(rules(state, content).get(key, 0))


def name(state, content=None):
    return str(rules(state, content).get('Name', level(state).title()))


def pct(state, amount, key, content=None):
    """amount with a percent rule (PayPct, CostPct) added."""
    p = value(state, key, content)
    return int(amount) + int(amount) * p // 100


def command(state, content, words):
    """difficulty [easy|normal|hard|master]: shows the levels, or sets one (on the board only)."""
    if words and words[0].lower() in ORDER:
        before = level(state)
        state['Difficulty'] = words[0].lower()
        hardest = state.setdefault('Hardest', before)
        if ORDER.index(state['Difficulty']) > ORDER.index(hardest if hardest in ORDER else 'normal'):
            state['Hardest'] = state['Difficulty']
        return ['Difficulty: %s. %s' % (name(state, content), rules(state, content)['Line'])]
    lines = ['Difficulty: %s. Change it with: difficulty easy|normal|hard|master' % name(state, content)]
    for key in ORDER:
        r = dict(DEFAULTS[key])
        r.update(((content or {}).get('Difficulty') or {}).get(key, {}))
        lines.append('  %-7s %s' % (r['Name'], r['Line']))
    return lines
