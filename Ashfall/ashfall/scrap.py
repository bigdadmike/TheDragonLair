"""scrap.py - SCRAP PILE, the tavern game (Doc 1.9.56; Gandor GM-E6, Fun\\Starfall\\story\\RULES-buoys_a-card-game-for-the-
Long_v1.md, second half). The same engine as Starfall's Buoys on three six-sided dice.

The TARGET is 2d6 + 7, rolled by the tavern keeper and said first. Three dice each. You may REROLL one die, up to two
times. Closest to the target wins the stake; exactly on it, double; equal, a push. Every reroll says its odds first.
The other player rerolls while more than 2 off, the die that moves furthest toward the target, at most twice.
Stakes 1 to 5 bv against a dice player at the Last Lamp, one game a day; a companion plays for nothing (time together).
Dexter re-runs Gandor's simulation on d6 before the numbers are final [CHECK].
"""
from . import rng

REROLLS = 2


def d6():
    return rng.randint(1, 6)


def new_game(stake=0, against='the dice player'):
    a, b = d6(), d6()
    return {'Target': a + b + 7, 'Rolled': [a, b], 'Mine': [d6(), d6(), d6()], 'Theirs': [d6(), d6(), d6()], 'Rerolls': 0,
            'Stake': int(stake), 'With': against, 'Over': None}


def odds(g, i):
    """The chance (0-100) a reroll of die i gets you closer."""
    now = abs(g['Target'] - sum(g['Mine']))
    rest = sum(g['Mine']) - g['Mine'][i]
    return int(round(100.0 * sum(1 for v in range(1, 7) if abs(g['Target'] - rest - v) < now) / 6))


def said(dice, target):
    t = sum(dice)
    return '%s = %d%s' % (', '.join(str(v) for v in dice), t, ' (on the target)' if t == target else ', %d off' % abs(target - t))


def _cap(t):
    return t[:1].upper() + t[1:]


def reroll(g, i):
    if g['Over'] or g['Rerolls'] >= REROLLS or not 0 <= i < 3:
        return []
    old = g['Mine'][i]
    g['Mine'][i] = d6()
    g['Rerolls'] += 1
    return ['You roll the %d again: %d. Your dice: %s.' % (old, g['Mine'][i], said(g['Mine'], g['Target']))]


def show(g):
    out = []
    for _ in range(REROLLS):
        gap = g['Target'] - sum(g['Theirs'])
        if abs(gap) <= 2:
            break
        i = min(range(3), key=lambda k: g['Theirs'][k]) if gap > 0 else max(range(3), key=lambda k: g['Theirs'][k])
        g['Theirs'][i] = d6()
        out.append('%s rolls one again.' % _cap(g['With']))
    a, b = abs(g['Target'] - sum(g['Mine'])), abs(g['Target'] - sum(g['Theirs']))
    out.append('You show %s. %s shows %s.' % (said(g['Mine'], g['Target']), _cap(g['With']), said(g['Theirs'], g['Target'])))
    g['Over'] = ('double' if a == 0 else 'win') if a < b else (('lose-double' if b == 0 else 'lose') if a > b else 'push')
    return out


def won(g):
    return {'double': 2, 'win': 1, 'push': 0, 'lose': -1, 'lose-double': -2}.get(g['Over'], 0) * g['Stake']


def board(g):
    out = ['SCRAP PILE%s. The target is %d (the keeper rolled %d and %d, plus 7).' % (
        (' with %s' % g['With']) if g['With'] else '', g['Target'], g['Rolled'][0], g['Rolled'][1]),
        'Your dice: %s.  Rerolls left: %d.' % (said(g['Mine'], g['Target']), REROLLS - g['Rerolls'])]
    out.append(('The stake: %d bv. Closest wins it; on the target wins double; equal is a push.' % g['Stake']) if g['Stake']
               else 'No stakes. Closest wins; on the target, the other one buys the next round.')
    return out


def options(g):
    o = []
    if g['Rerolls'] < REROLLS:
        o += [('Roll the %d again. (gets you closer %d%% of the time)' % (v, odds(g, i)), 'scrap roll %d' % i) for i, v in enumerate(g['Mine'])]
    return o + [('Show your dice.', 'scrap show')]
