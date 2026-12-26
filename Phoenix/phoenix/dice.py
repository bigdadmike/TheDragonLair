"""Dice that show themselves (lesson 9: show every roll). One seeded stream per game, so a seed replays."""
import random
import re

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


class Faces(list):
    """What the dice showed. In a sentence it reads "3 and 4" (0.9.4: it read "[3, 4]", as a program writes it)."""
    def __str__(self):
        w = [str(x) for x in self]
        return ' and '.join([', '.join(w[:-1]), w[-1]] if len(w) > 1 else w)


def roll(spec):
    """spec = [count, sides, plus]; returns (total, [faces])."""
    n, s, p = spec
    faces = Faces(d(s) for _ in range(n))
    return sum(faces) + p, faces


# ------------------------------------------------------------------ the player's own dice (0.8.5)
class YourRoll(Exception):
    """The player rolls their own, and this one is not typed yet. ask: Who, What, N dice of Sides, Plus, Vs, Why, and for two d20s Which, Of, Keep."""
    def __init__(self, **ask):
        Exception.__init__(self, '%s, %s' % (ask['Who'], ask['What']))
        self.ask = ask


class Hand(object):
    """What the player has typed for one choice, in order. The choice is played on the game as it was; when a die is missing it stops there
    (YourRoll), the player rolls, and it is played again from its start with one die more. None in the list: the game rolls that one."""
    def __init__(self, typed=()):
        self.typed, self.i = list(typed), 0

    def take(self, **ask):
        if self.i >= len(self.typed):
            raise YourRoll(**ask)
        self.i += 1
        return self.typed[self.i - 1]


hand = None            # a Hand while the player rolls their own; the foes' dice and the world's are never in it


def mine(who, what, plus=None, vs='', why='', which=1, of=1, keep='', sides=20):
    """One die of the crew's: the player's own when they roll, or d(sides)."""
    if hand is None:
        return d(sides)
    got = hand.take(Who=who, What=what, N=1, Sides=sides, Plus=plus, Vs=vs, Why=why, Which=which, Of=of, Keep=keep)
    return d(sides) if got is None else got


def my_roll(spec, who, what, why=''):
    """roll(spec) for the crew's own damage and healing. The player types what the dice add up to, before the plus."""
    n, s, p = spec
    if hand is None or n < 1:
        return roll(spec)
    got = hand.take(Who=who, What=what, N=n, Sides=s, Plus=p, Vs='', Why=why, Which=1, Of=1, Keep='')
    return roll(spec) if got is None else (got + p, 'you rolled %d' % got)


def spec_words(spec):
    n, s, p = spec
    return '%dd%d%s' % (n, s, ('+%d' % p) if p > 0 else ('%d' % p if p < 0 else ''))


def mod(score):
    return (score - 10) // 2


def signed(n):
    return '+%d' % n if n >= 0 else '%d' % n


# Master: "DCs are never shown", as the welcome says
_DC = [(re.compile(x), y) for x, y in ((r' DC \d+; \d+ if [^.)]*\.', ''), (r'the round is DC \d+', 'the round is easier'), (r'\bDC \d+ (?=[A-Z])', ''), (r' DC \d+\.(?=\)|$)', ''), (r',? ?\bDC \d+ and DC \d+', ''), (r' vs DC \d+', ''), (r' \(DC \d+\)', ''), (r'\(DC \d+; ', '('), (r',? ?\bDC \d+(?=[,);])', ''))]


def plain(text):
    for x, y in _DC:
        text = x.sub(y, text)
    return text


def no_odds(text):
    for x, y in ((r'\d+% that it takes, and then', 'if it takes,'), (r'[,;] \d+%', ''), (r'\(\d+%[;,] ', '('), (r' \(\d+%\)', ''), (r'(?<=\w) \d+%\)', ')')):
        text = re.sub(x, y, text)
    return text
