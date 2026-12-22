"""Dice that show themselves (lesson 9: show every roll). One seeded stream per game, so a seed replays."""
import random

_R = random.Random()


def seed(n):
    _R.seed(n)


def state():
    """Where the dice stand, as plain data for a save (GEM-532): the same roll waits after a load."""
    v, words, g = _R.getstate()
    return [v, list(words), g]


def set_state(s):
    _R.setstate((s[0], tuple(s[1]), s[2]))


def d(sides):
    return _R.randint(1, sides)


def roll(spec):
    """spec = [count, sides, plus]; returns (total, [faces])."""
    n, s, p = spec
    faces = [d(s) for _ in range(n)]
    return sum(faces) + p, faces


def spec_words(spec):
    n, s, p = spec
    return '%dd%d%s' % (n, s, ('+%d' % p) if p > 0 else ('%d' % p if p < 0 else ''))


def mod(score):
    return (score - 10) // 2


def signed(n):
    return '+%d' % n if n >= 0 else '%d' % n
