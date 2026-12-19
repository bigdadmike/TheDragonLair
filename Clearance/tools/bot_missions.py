"""CLR-04 MORE STRETCH: a bot plays missions 1-6 N times (seeded) and keeps a shorthand journal.
python tools/bot_missions.py 20 > review/BOT_missions-1-3_<date>.txt
Shorthand per game: seed style class | M1 path/fight/spares | M2 path | M3 path | end stars,spares,frowns,smiles"""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from clearance import rules, sheet
from clearance.world import World


def game(seed, style):
    w, r = World(seed), random.Random(seed)
    cls = r.choice([c['Name'] for c in sheet.book()['Classes']])
    for c in ('ring', 'style ' + style, 'dice sunny', 'name Bot', 'class ' + cls, 'score auto'):
        w.act(c)
    for k in sheet.klass(cls)['Skills'][:2]:
        w.act('skill ' + k)
    for c in ('sign', 'envelope', 'begin'):
        w.act(c)
    J, path, fights = [], [], 0
    for _ in range(900):
        if w.screen == 'over':
            break
        o = w.options()
        if not o:
            J.append('DEAD@%s' % w.screen); break
        c = [x for _, x in o]
        if w.screen == 'fight':
            pick = next((x for x in c if x.startswith('fight hit')), c[0]) if r.random() < 0.8 else r.choice(c)
            fights += 1
        elif w.screen == 'debrief':
            pick = next((x for x in c if x in ('order done', 'next')), c[0])
            if pick == 'next':
                J.append('M%d:%s f%d' % (w.mi + 1, '/'.join(path), fights)); path, fights = [], 0
        else:
            pick = r.choice(c)
            if pick.startswith('pick '):
                path.append(pick[5:])
        w.act(pick)
    J.append('M%d:%s f%d' % (w.mi + 1, '/'.join(path), fights))
    me = w.team[0]
    sp = sum(5 - v['spares'] for v in w.team)
    return '%3d %-6s %-15s | %s | end st%d sp-used%d fr%d sm%d mi%d' % (seed, style, cls, ' | '.join(J), me['stars'], sp, me['frowns'], me['smiles'], w.mi + 1)


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    done = 0
    for i in range(n):
        line = game(i + 1, rules.STYLES[i % 3])
        done += line.endswith('mi6')
        print(line)
    print('# %d/%d reached mission 6\'s end' % (done, n))

