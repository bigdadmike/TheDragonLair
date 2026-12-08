"""deadends.py - SF-42 review (owner 16:14 "missing something, lets do a full feature and function review"): bots play,
and at every calm port the tool opens every door on the menu (on a copy) and counts the doors that lead nowhere:
a screen whose only replies go back. python -m tools.deadends [games] [turns]"""
import copy
import sys
from collections import Counter, defaultdict

from starfall import game, rng, trade
from tools.soak import pick
import random

BACK = ('sub:', 'sub:log', 'sub:hall', 'back', 'pick:end')


def doors(state):
    v = game.view(state)
    out = []
    for o in v['Options']:
        c = o['Cmd']
        if not (c.startswith('sub:') or c.startswith('scene:')) or c == 'sub:':
            continue
        st = copy.deepcopy(state)
        draws = rng.state()
        try:
            v2 = game.command(st, c)
        except Exception as e:  # noqa
            out.append((o['Text'], 'CRASH ' + repr(e), state))
            continue
        finally:
            rng.init(draws['Seed'], draws['Draws'])
        real = [x for x in v2['Options'] if x['Cmd'] not in BACK and not x['Cmd'].startswith('sub:')]
        if v2.get('Mode') == 'port' and not real and not v2.get('Input'):
            out.append((o['Text'], 'only back', st))
    return out


def main(games=6, turns=400):
    seen, ctx = Counter(), defaultdict(list)
    for g in range(games):
        bot = ['trader', 'merc', 'random'][g % 3]
        R = random.Random(g)
        st = game.new_game(100 + g)
        v = game.view(st)
        for t in range(turns):
            if st['Screen'] == 'over':
                break
            if st['Screen'] == 'port' and not st.get('Sub') and t % 3 == 0:
                for text, why, s2 in doors(st):
                    key = (text.split('(')[0].strip()[:60], why)
                    seen[key] += 1
                    if len(ctx[key]) < 3:
                        ctx[key].append('day %d at %s: hold %d/%d free, %s mk, fuel %d' % (
                            st['Day'], game.sector.here(st)['Name'], trade.free_holds(st), st['Ship']['Holds'], st['Marks'], st['Ship']['Fuel']))
            c = pick(st, v, bot, R)
            if c is None:
                break
            v = game.command(st, c)
    for k, n in seen.most_common():
        print('%4d  %-60s %s' % (n, k[0], k[1]))
        for c in ctx[k]:
            print('        ' + c)


if __name__ == '__main__':
    main(*(int(a) for a in sys.argv[1:3]))
