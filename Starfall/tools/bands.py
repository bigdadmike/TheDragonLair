"""bands.py - the balance table Gandor asked for (G3 section 8): what each bot holds on days 28, 56, 84 and 168.
python -m tools.bands [games]"""
import random
import sys

from starfall import commissions, game, rivals
from tools import soak

DAYS = (28, 56, 84, 168)


def run(seed, bot):
    R = random.Random(seed)
    state = game.new_game(seed)
    snaps, n = {}, 0
    while n < 1500 and state['Screen'] != 'over' and len(snaps) < len(DAYS):
        cmd = soak.pick(state, game.view(state), bot, R)
        if cmd is None:
            break
        game.command(state, cmd)
        n += 1
        for d in DAYS:
            if d not in snaps and state.get('Ship') and state['Day'] >= d and state['Screen'] == 'port':
                snaps[d] = {'Marks': state['Marks'], 'Paid': 'first-payment' in state['Flags'], 'Missed': state['Ship']['Missed'], 'Crew': len(state['Ship']['Crew']),
                            'Rating': commissions.rating(state), 'Wins': state['Stats'].get('Wins', 0), 'Jobs': state['Stats'].get('Jobs', 0),
                            'Hull': state['Ship']['Hull'], 'Level': state['Pc']['Level']}
    return snaps, state['Screen'] == 'over'


def main():
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    for bot in ('trader', 'merc'):
        rows = [run(seed, bot) for seed in range(1, games + 1)]
        print('%s, %d seeds; lost the ship before day 168: %d' % (bot, games, sum(1 for s, over in rows if over and 168 not in s)))
        for d in DAYS:
            got = [s[d] for s, _ in rows if d in s]
            if not got:
                continue
            m = sorted(g['Marks'] for g in got)
            print('  day %3d (%2d alive): marks low %s, middle %s, high %s; first payment made %d; in arrears %d; levels %d-%d; ratings %s; fights won %.1f; commissions %.1f' % (
                d, len(got), '{:,}'.format(m[0]), '{:,}'.format(m[len(m) // 2]), '{:,}'.format(m[-1]), sum(g['Paid'] for g in got), sum(1 for g in got if g['Missed']),
                min(g['Level'] for g in got), max(g['Level'] for g in got), ''.join(sorted(g['Rating'] for g in got)),
                sum(g['Wins'] for g in got) / len(got), sum(g['Jobs'] for g in got) / len(got)))


if __name__ == '__main__':
    main()
