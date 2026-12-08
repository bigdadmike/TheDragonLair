"""puzzle.py - working out Old World tech (our own mechanic; Jedi's Mastermind idea from Split Horizon).

The thing has a hidden code: 4 symbols from 6. Six guesses. After each guess you learn how many symbols are right and in
the right place (LIT) and how many are right but in the wrong place (WARM). A Tech or Lore check first can reveal one
place. Crack it and the item is known. Miss with the last guess and it misfires (d20 on the Misfire table)."""
from . import dice, rng, rules, tuning

SYMBOLS = ['Gear', 'Bolt', 'Eye', 'Leaf', 'Star', 'Drop']
LENGTH = 4
GUESSES = 6
MISFIRE = [(1, 10, 'It hums, warms, and goes quiet. Nothing happens.', 0, 0),
           (11, 16, 'It snaps a blue spark up your arm.', '1d6', 0),
           (17, 19, 'It whines and drains: one charge is lost.', 0, 1),
           (20, 20, 'It glows white and BLOWS.', '2d6', 0)]


def new_puzzle(state, ch, item_id):
    """Opens the thing. One that was put away comes back as it was left: the same code, the guesses already spent,
    the one study already used (Dexter 2026-11-30: putting it away and taking it out again gave a new study and six new
    guesses every time). A new code only for a thing never tried, or tried and failed."""
    kept = (state.get('PuzzleKept') or {}).pop(item_id, None)
    if kept:
        p = dict(kept, Who=ch['Id'], Status='on', Picks=[], Back=True)
    else:
        code = [rng.choice(SYMBOLS) for _ in range(LENGTH)]
        p = {'Item': item_id, 'Who': ch['Id'], 'Code': code, 'Guesses': [], 'Shown': {}, 'Hinted': False, 'Status': 'on', 'Picks': []}
        if any(b.get('puzzle_hint') for b in rules.bonuses(ch)):
            p['Shown'][0] = code[0]
    state['Puzzle'] = p
    return p


def put_away(state):
    """Give up for now: the thing keeps its code and what has been spent on it."""
    p = state['Puzzle']
    p['Status'] = 'left'
    state.setdefault('PuzzleKept', {})[p['Item']] = dict(p, Picks=[])
    return ['You put it away for now. It will be as you left it: %s.' % left_words(p)]


def can_open(state, item_id):
    """False on the day a thing misfired: 'You can try again after a rest.'"""
    day = (state.get('PuzzleRest') or {}).get(item_id)
    return day is None or int(state.get('Day', 0)) > int(day)


def left_words(p):
    n = GUESSES - len(p['Guesses'])
    return '%d guess%s left' % (n, '' if n == 1 else 'es')


def board(p, intro=True):
    """The whole puzzle in words, for the log and the reading voice (Gandor Ashfall 3): nothing here needs the picture.
    intro=False leaves out the two lines that say how it works."""
    lines = []
    if intro:
        lines.append('THE %s wants a code of %d marks. The marks: %s. A mark can come more than once.' % (p['Item'].upper(), LENGTH, ', '.join(SYMBOLS)))
        lines.append('LIT is a right mark in the right place. WARM is a right mark in the wrong place.')
    for n, g in enumerate(p['Guesses']):
        lines.append('Try %d: %s. %d LIT, %d WARM.' % (n + 1, ', '.join(g['G']), g['Lit'], g['Warm']))
    shown = {int(k): v for k, v in p['Shown'].items()}
    lines.append('Known: %s.' % (', '.join('place %d is the %s' % (i + 1, shown[i]) for i in sorted(shown)) if shown else 'no place yet'))
    picks = p.get('Picks') or []
    if picks:
        lines.append('Your pick so far: %s. %s' % (', '.join(picks), '%d more.' % (LENGTH - len(picks)) if len(picks) < LENGTH else 'That is all %d: try it.' % LENGTH))
    lines.append('%s.' % left_words(p).capitalize())
    return lines


def pick(state, symbol):
    """One mark onto the pick, by name (any case)."""
    p = state['Puzzle']
    picks = p.setdefault('Picks', [])
    name = next((s for s in SYMBOLS if s.lower() == str(symbol).lower()), None)
    if name is None:
        return ['? the marks are %s' % ', '.join(SYMBOLS)]
    if len(picks) >= LENGTH:
        return ['You have picked all %d: %s. Try it, or take one back.' % (LENGTH, ', '.join(picks))]
    picks.append(name)
    return ['Place %d: %s. %s' % (len(picks), name, '%d more.' % (LENGTH - len(picks)) if len(picks) < LENGTH else 'Your pick: %s. Try it, or take one back.' % ', '.join(picks))]


def unpick(state, every=False):
    p = state['Puzzle']
    picks = p.setdefault('Picks', [])
    if not picks:
        return ['Nothing is picked yet.']
    if every:
        del picks[:]
        return ['The pick is cleared.']
    gone = picks.pop()
    return ['You take back the %s. %s' % (gone, ('Your pick so far: %s.' % ', '.join(picks)) if picks else 'Nothing is picked now.')]


def studies(p):
    """How many times this thing has been studied. A puzzle kept from before the count existed: one if it was studied."""
    return int(p.get('Studies', 1 if p.get('Hinted') else 0))


def study_dc(p):
    """Gandor G5 section 4: the first study is DC 13; each one after is 2 harder (15, 17, 19)."""
    return tuning.tune('Puzzle', 'StudyDc', 13) + tuning.tune('Puzzle', 'StudyStep', 2) * studies(p)


def can_study(p):
    """There is a place still hidden and a study still to be had (four in all: 13, 15, 17, 19)."""
    return studies(p) < tuning.tune('Puzzle', 'Studies', 4) and len(p['Shown']) < LENGTH


def study_costs_an_hour(p):
    """The first study of a thing is free; every one after costs an hour (G5 section 4). The game spends the hour."""
    return studies(p) >= 1


def hint(state, ch):
    """One Tech (or Lore, whichever is better) check; a pass shows one hidden place. Free and DC 13 the first time; after
    that the game charges an hour and the DC climbs by 2 each time. The count belongs to the thing: putting it away, or
    handing it to someone else, does not start it again."""
    p = state['Puzzle']
    if not can_study(p):
        return ['Every place is known already.' if len(p['Shown']) >= LENGTH else 'There is nothing more to learn by looking at it.']
    dc = study_dc(p)
    p['Studies'] = studies(p) + 1
    p['Hinted'] = True
    skill = 'Tech' if dice.total(0, rules.skill_parts(ch, 'Tech')) >= dice.total(0, rules.skill_parts(ch, 'Lore')) else 'Lore'
    adv = 1 if (ch['Role'] == 'tinker' or any(b.get('hint_adv') for b in rules.bonuses(ch))) else 0
    ok, lines = rules.check(state, ch, skill, dc, adv=adv, what='study the thing')
    if ok:
        hidden = [i for i in range(LENGTH) if i not in p['Shown']]
        if hidden:
            i = hidden[rng.randint(0, len(hidden) - 1)]
            p['Shown'][i] = p['Code'][i]
            lines.append('You work out place %d: it is the %s.' % (i + 1, p['Code'][i]))
    else:
        lines.append('The markings make no sense to you yet.')
    return lines


def score(code, guess):
    lit = sum(1 for a, b in zip(code, guess) if a == b)
    common = sum(min(code.count(s), guess.count(s)) for s in SYMBOLS)
    return lit, common - lit


def guess(state, ch, symbols):
    """symbols: 4 names. Returns lines; sets Status 'solved' or 'failed' at the end."""
    p = state['Puzzle']
    g = [s for s in symbols if s in SYMBOLS]
    if len(g) != LENGTH:
        return ['Pick %d symbols.' % LENGTH]
    p['Picks'] = []
    lit, warm = score(p['Code'], g)
    p['Guesses'].append({'G': g, 'Lit': lit, 'Warm': warm})
    lines = ['You press %s: %d LIT, %d WARM.' % (' '.join(g), lit, warm)]
    if lit == LENGTH:
        p['Status'] = 'solved'
        lines += solve(state, ch)
    elif len(p['Guesses']) >= GUESSES:
        p['Status'] = 'failed'
        lines += misfire(state, ch)
    else:
        lines.append('%d guess%s left.' % (GUESSES - len(p['Guesses']), '' if GUESSES - len(p['Guesses']) == 1 else 'es'))
    return lines


def solve(state, ch):
    p = state['Puzzle']
    old = rules.item(p['Item'])
    new = old.get('Becomes', p['Item'])
    inv = ch['Inventory']
    inv[p['Item']] = inv.get(p['Item'], 1) - 1
    if inv[p['Item']] <= 0:
        inv.pop(p['Item'], None)
    inv[new] = inv.get(new, 0) + 1
    it = rules.item(new)
    if it and it.get('Charges'):
        ch.setdefault('Charges', {})[new] = it['Charges']
    ch.setdefault('Known', []).append(new)
    ch['Xp'] = ch.get('Xp', 0) + 50
    return ['It wakes with a sound like a sigh. The %s is a %s. (+50 XP)' % (p['Item'].lower(), new)]


def misfire(state, ch):
    r = rng.randint(1, 20)
    for lo, hi, text, dmg, drain in MISFIRE:
        if lo <= r <= hi:
            out = ['[ROLL] Misfire: d20 %d. %s' % (r, text)]
            if dmg:
                d, shown = rules.roll_dice(dmg)
                ch['Hp']['cur'] = max(0, ch['Hp']['cur'] - d)
                out.append('%s takes %d (%s). HP %d.' % (ch['Name'], d, shown, ch['Hp']['cur']))
            if r == 20:
                ch['Inventory'].pop(state['Puzzle']['Item'], None)
                out.append('The thing is gone. Smoke, and a smell like hot pennies.')
            else:
                state.setdefault('PuzzleRest', {})[state['Puzzle']['Item']] = int(state.get('Day', 0))
                out.append('You can try again after a rest.')
            return out
    return []


def bot_guess(state):
    """A simple solver for the bots and the soak: the first code still consistent with every answer so far."""
    p = state['Puzzle']
    import itertools
    for cand in itertools.product(SYMBOLS, repeat=LENGTH):
        if any(cand[i] != s for i, s in p['Shown'].items()):
            continue
        if all(score(list(cand), g['G']) == (g['Lit'], g['Warm']) for g in p['Guesses']):
            return list(cand)
    return [SYMBOLS[0]] * LENGTH
