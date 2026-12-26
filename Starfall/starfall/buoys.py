"""buoys.py - BUOYS, a card game for the Long (Doc SF-28; Gandor GM-E3, Fun\\Starfall\\story\\RULES-buoys_a-card-game-for-
the-Long_v1.md, simulated 200,000 games). One engine for two games: Starfall's Buoys (a 21-card deck) and Ashfall's
Scrap Pile (three d6); only the words and where the numbers come from differ.

THE DECK: three cargo suits, 1 to 7 (21 cards). THE BUOY: two cards turned up, added, plus 7 (9 to 21), said first.
A HAND: three cards each; in turn each may SWAP up to two times (one card under the deck, the top card taken). Both
show. Closest to the buoy wins the stake; exactly on it, double; equal, a push.
THE OTHER PLAYER: swaps while more than 2 from the buoy, always the card that moves furthest toward it; at most two.
The odds on the screen count the cards still unseen (the buoy's two and your three are seen).
"""
from . import rng

SUITS = ('Ore', 'Provisions', 'Machinery')
SWAPS = 2


def deck():
    return [(v, s) for s in SUITS for v in range(1, 8)]


def total(hand):
    return sum(v for v, _ in hand)


def new_hand(stake=0, against='', source='cards'):
    """A fresh hand: {'Buoy', 'Up', 'Mine', 'Theirs', 'Deck', 'Swaps', 'Stake', 'With', 'Over'}."""
    d = rng.shuffled(deck())
    up = [d.pop(), d.pop()]
    mine = [d.pop(), d.pop(), d.pop()]
    theirs = [d.pop(), d.pop(), d.pop()]
    return {'Buoy': total(up) + 7, 'Up': up, 'Mine': mine, 'Theirs': theirs, 'Deck': d, 'Swaps': 0, 'Stake': int(stake),
            'With': against, 'Over': None, 'Source': source}


def odds_swap(h, i):
    """The chance (0-100) that swapping card i gets you closer to the buoy, counting the cards you cannot see."""
    seen = set(map(tuple, h['Up'] + h['Mine']))
    unseen = [c for c in deck() if tuple(c) not in seen]
    now = abs(h['Buoy'] - total(h['Mine']))
    rest = total(h['Mine']) - h['Mine'][i][0]
    better = sum(1 for v, _ in unseen if abs(h['Buoy'] - (rest + v)) < now)
    return int(round(100.0 * better / len(unseen))) if unseen else 0


def swap(h, i):
    """You swap card i. Returns a line."""
    if h['Over'] or h['Swaps'] >= SWAPS or not 0 <= i < 3:
        return ''
    old = h['Mine'][i]
    new = h['Deck'].pop()
    h['Deck'].insert(0, old)
    h['Mine'][i] = new
    h['Swaps'] += 1
    return 'You put the %d under the deck and take a %d. Your hand: %s.' % (old[0], new[0], said(h['Mine'], h['Buoy']))


def _their_turn(h):
    out = []
    for _ in range(SWAPS):
        gap = h['Buoy'] - total(h['Theirs'])
        if abs(gap) <= 2:
            break
        # the card that moves furthest toward the buoy: too low, give up the smallest; too high, the largest
        i = min(range(3), key=lambda k: h['Theirs'][k][0]) if gap > 0 else max(range(3), key=lambda k: h['Theirs'][k][0])
        old = h['Theirs'][i]
        h['Theirs'][i] = h['Deck'].pop()
        h['Deck'].insert(0, old)
        out.append('%s swaps a card.' % _cap(h['With']))
    return out


def show(h):
    """Both show. Returns (lines, result) with result 'double' | 'win' | 'push' | 'lose' | 'lose-double'."""
    if h['Over']:
        return [], h['Over']
    out = _their_turn(h)
    a, b = abs(h['Buoy'] - total(h['Mine'])), abs(h['Buoy'] - total(h['Theirs']))
    out.append('You show %s. %s shows %s.' % (said(h['Mine'], h['Buoy']), _cap(h['With']), said(h['Theirs'], h['Buoy'])))
    if a < b:
        res = 'double' if a == 0 else 'win'
    elif a > b:
        res = 'lose-double' if b == 0 else 'lose'
    else:
        res = 'push'
    h['Over'] = res
    return out, res


def _cap(t):
    return t[:1].upper() + t[1:]


def said(hand, buoy):
    t = total(hand)
    return '%s = %d%s' % (', '.join(str(v) for v, _ in hand), t, ' (on the buoy)' if t == buoy else (', %d off' % abs(buoy - t)))


def won(h):
    """Marks to you (negative: to them) for a finished hand."""
    return {'double': 2, 'win': 1, 'push': 0, 'lose': -1, 'lose-double': -2}.get(h['Over'], 0) * h['Stake']


def board(h):
    """The lines a screen shows for a hand in play."""
    lines = ['BUOYS%s. The buoy is %d (%d and %d turned up, plus 7).' % ((' with %s' % h['With']) if h['With'] else '', h['Buoy'],
                                                                        h['Up'][0][0], h['Up'][1][0])]
    lines.append('Your hand: %s.  Swaps left: %d.' % (said(h['Mine'], h['Buoy']), SWAPS - h['Swaps']))
    if h['Stake']:
        lines.append('The stake: %s mk. Closest wins it; on the buoy wins double; equal is a push.' % '{:,}'.format(h['Stake']))
    else:
        lines.append('No stakes. Closest wins; on the buoy, the other one buys the coffee.')
    return lines


def options(h):
    if h['Over']:
        return []
    o = []
    if h['Swaps'] < SWAPS:
        for i, (v, s) in enumerate(h['Mine']):
            o.append(('Swap the %d. (gets you closer %d%% of the time)' % (v, odds_swap(h, i)), 'bswap:%d' % i))
    o.append(('Show your hand.', 'bshow'))
    return o
