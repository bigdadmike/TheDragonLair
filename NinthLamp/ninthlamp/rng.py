"""Seeded random numbers. All game randomness goes through this module; nothing else imports `random`.

One draw is one 31-bit number from the stream. A save stores (Seed, Draws); init(seed, draws) replays that many
draws, so a loaded game continues the same sequence. Same seed, same game - within this Python version.
(The PowerShell reference used System.Random; the two versions do NOT give the same numbers for a seed. Ruled.)
"""
import random as _random

_MAX = 2147483647  # 2**31 - 1


class RngError(Exception):
    pass


class _Stream:
    def __init__(self, seed, draws=0):
        if draws < 0:
            raise RngError('draws is negative')
        self.seed = int(seed)
        self.draws = 0
        self._r = _random.Random(self.seed)
        for _ in range(int(draws)):
            self.raw()

    def raw(self):
        self.draws += 1
        return self._r.getrandbits(31)


_main = None   # the game's stream
_held = None   # the main stream, set aside while a side stream is pushed


def init(seed, draws=0):
    """Start (or restore) the game's stream. Drops any pushed side stream."""
    global _main, _held
    _held = None
    _main = _Stream(seed, draws)


def started():
    """True once init has been called."""
    return _main is not None


def _need():
    if _main is None:
        raise RngError('rng not initialized')
    return _main


def seed():
    return _need().seed


def state():
    """{'Seed': ..., 'Draws': ...} of the stream in front."""
    s = _need()
    return {'Seed': s.seed, 'Draws': s.draws}


def randint(minimum, maximum):
    """A whole number, both ends included. Exactly one draw."""
    s = _need()
    if maximum < minimum:
        raise RngError('maximum is less than minimum')
    span = maximum - minimum + 1
    if span > _MAX:
        raise RngError('range is too large')
    offset = (s.raw() * span) >> 31
    return minimum + offset


def chance(percent):
    """0 or less is never true and 100 or more is always true; neither uses a draw."""
    if percent <= 0:
        return False
    if percent >= 100:
        return True
    return randint(1, 100) <= percent


def choice(items):
    items = list(items)
    if not items:
        raise RngError('items is empty')
    return items[randint(0, len(items) - 1)]


def weighted(items, weight_key):
    """One item, with probability proportional to its whole-number weight. Weight 0 or less: never picked."""
    items = list(items)
    total = sum(int(i[weight_key]) for i in items if int(i[weight_key]) > 0)
    if total <= 0:
        raise RngError('total weight is 0')
    pick = randint(1, total)
    running = 0
    for item in items:
        weight = int(item[weight_key])
        if weight > 0:
            running += weight
            if pick <= running:
                return item
    raise RngError('no item selected')


def shuffled(items):
    """The items in a new random order (Fisher-Yates). The input is not changed."""
    result = list(items)
    for index in range(len(result) - 1, 0, -1):
        other = randint(0, index)
        result[index], result[other] = result[other], result[index]
    return result


def push(seed_value):
    """Put a separate stream in front of the main one until pop(). The main stream's place is kept untouched,
    so whatever draws meanwhile never moves the main sequence. One level only."""
    global _main, _held
    _need()
    if _held is not None:
        raise RngError('a stream is already pushed')
    _held = _main
    _main = _Stream(seed_value)


def pop():
    """Take the pushed stream away and put the main one back exactly where it was. Returns the draws it used."""
    global _main, _held
    if _held is None:
        raise RngError('no stream is pushed')
    used = _main.draws
    _main = _held
    _held = None
    return used


def mark():
    """The place of the stream in front, to come back to with back(): for trying something out (0.15.11)."""
    s = _need()
    return s, s.draws, s._r.getstate()


def back(place):
    s, s.draws, state = place
    s._r.setstate(state)


def aside(n, minimum, maximum):
    """The nth number beside the stream from where it stands: nothing is drawn, and asked again it is the same number."""
    s = _need()
    return minimum + ((_Stream(day_seed(s.seed, s.draws * 8 + n + 1)).raw() * (maximum - minimum + 1)) >> 31)


def is_pushed():
    return _held is not None


def day_seed(seed_value, day):
    """The seed of one world day: from the game's seed and the day number only, so day 40 is the same day 40
    whatever the player did before it."""
    return ((int(seed_value) * 1000003) + (int(day) * 7919) + 12345) % _MAX
