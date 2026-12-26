"""oddscheck.py - is the chance on the button the chance you really have? (GEM-505)   python -m tools.oddscheck [style] [seconds]
Bots play; at each screen every reply that shows one percentage is tried twenty times on a copy of the game, with the d20
held at each face in turn. The share of faces that pass is the true chance. Prints every reply where the two differ."""
import copy
import random
import re
import sys
import time

from starfall import game, rng
from tools import soak

PCT = re.compile(r'(\d+)%')
RES = re.compile(r'\[ROLL\].*?d20 (\d+).*? vs (?:DC|AC|Defence) (\d+).*?\b(SUCCESS|FAILED|HIT|MISS)\b')
NOT_A_ROLL = ('bswap:', 'pc:', 'yield', 'set:', 'sub:', 'buy:', 'sell:', 'refi', 'hull:', 'job', 'sign:', 'train:', 'talent:', 'op:', 'tech:', 'run')     # 'run' is a die against theirs: tests/test_fixes_0157.py counts all 400 pairs


def true_odds(state, cmd):
    """(percent, what the first roll said), or None when the reply does not roll a plain d20 at a fixed DC."""
    keep, seedling = rng.randint, rng.state()
    won, dcs, adv, line = 0, set(), 0, ''
    try:
        for face in range(1, 21):
            s = copy.deepcopy(state)
            rng.init(seedling['Seed'] ^ 77, 3)
            rng.randint = lambda a, b, face=face: face if (a, b) == (1, 20) else keep(a, b)
            game.command(s, cmd)
            want = 'plotting the span' if cmd.startswith('go:') else ''          # a thaw or a sleepy drive can roll first
            got = next((l for l in s.get('Out', []) if RES.search(str(l)) and want in l), None)
            if got is None:
                return None
            m = RES.search(got)
            dcs.add(m.group(2))
            line = got
            adv = 1 if '(advantage' in got else (-1 if '(disadvantage' in got else 0)
            won += m.group(3) in ('SUCCESS', 'HIT')
    finally:
        rng.randint = keep
        rng.init(seedling['Seed'], seedling['Draws'])
    if len(dcs) != 1:
        return None
    p = won / 20.0
    p = 1 - (1 - p) ** 2 if adv > 0 else (p * p if adv < 0 else p)
    return int(round(p * 100)), line


def sweep(style, seconds=40, each=12, first=1, bots=('random', 'merc', 'trader')):
    """(kinds tried: how often, [the ones that lied])"""
    end, seen, bad, seed = time.time() + seconds, {}, [], first
    while time.time() < end:
        bot = bots[seed % len(bots)]
        R = random.Random(seed)
        st = game.new_game(seed)
        for _ in range(260):
            if time.time() > end:
                break
            v = game.view(st)
            if not v['Options']:
                break
            for o in v['Options']:
                c, pcts = o['Cmd'], PCT.findall(o['Text'])
                kind = '%s/%s' % (st['Screen'], c.split(':')[0])
                if len(pcts) != 1 or c.startswith(NOT_A_ROLL) or seen.get(kind, 0) >= each:
                    continue
                got = true_odds(st, c)
                if got is None:
                    continue
                seen[kind] = seen.get(kind, 0) + 1
                if got[0] != int(pcts[0]):
                    bad.append((kind, o['Text'], got[0], got[1]))
            c = 'style:' + style if any(o['Cmd'] == 'style:' + style for o in v['Options']) else soak.pick(st, v, bot, R)
            if c is None:
                break
            game.command(st, c)
        seed += 1
    return seen, bad


if __name__ == '__main__':
    a = sys.argv[1:]
    seen, bad = sweep(a[0] if a else 'thick', float(a[1]) if len(a) > 1 else 40)
    print(a[0] if a else 'thick', 'tried', sum(seen.values()), 'replies of', len(seen), 'kinds:', ', '.join('%s %d' % k for k in sorted(seen.items())))
    for b in bad[:40]:
        print('  SHOWN %s   TRUE %d%%   %s' % (b[1], b[2], b[3]))
    print(len(bad), 'differ')
