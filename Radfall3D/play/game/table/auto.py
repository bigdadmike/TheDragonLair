"""auto.py - bots at the table with no window: whole games, a shorthand journal for each, and the numbers at the end."""
import os
import time
import traceback

from . import VERSION
from .bots import Bot
from .common import HERE

WAYS = {'talk': 0, 'pay': 1, 'valve': 2, 'under': 3, 'fight': 4, 'any': None}


def one(job):
    seed, table, way, dice, lead = job
    b = Bot(seed, table, WAYS[way], None, lead, dice)
    try:
        b.play()
        return {'seed': seed, 'table': table, 'ok': b.done, 'j': b.j, 'fights': b.fights, 'n': b.n, 'err': ''}
    except Exception:
        return {'seed': seed, 'table': table, 'ok': False, 'j': b.j, 'fights': b.fights, 'n': b.n, 'err': traceback.format_exc()}


def jobs(games, seed=1, table='any', way='any', dice='app'):
    tables = ['story', 'thick', 'master'] if table == 'any' else [table]
    leads = [None, None, None, 'build']
    return [(seed + i, tables[i % len(tables)], way, dice, leads[i % 4]) for i in range(games)]


def tally(rows):
    out = []
    for t in ('story', 'thick', 'master'):
        g = [r for r in rows if r['table'] == t]
        if not g:
            continue
        line = '%-6s %d of %d games finished' % (t, sum(r['ok'] for r in g), len(g))
        for name, keys in (('Tollhouse', ('toll',)), ('Canopy', ('convoy', 'convoy-c')), ('Canopy, truce', ('convoy-some',)), ('Switchyard', ('switch',)), ('salt road', ('brines', 'patrol', 'riders')), ('Garden', ('garden',)), ('Fence', ('fence', 'fence-clean', 'fence-saltpan', 'fence-commons', 'fence-root')), ('Spire', ('spire',)), ('Pit', ('pit',)), ('basin road', ('folds', 'moths', 'cutters'))):
            f = [x for r in g for x in r['fights'] if x['key'] in keys]
            w = [x for x in f if x['res'] in ('won', 'talked') or x['res'] == 'fled' and x.get('valve')]
            if f:
                line += '; %s: %d of %d won (%d%%), %.1f rounds, %.1f down' % (name, len(w), len(f), round(100 * len(w) / len(f)), sum(x['rounds'] for x in f) / len(f), sum(x['downs'] for x in f) / len(f))
        out.append(line)
    return out


def run(games=6, seed=1, table='any', way='any', dice='app', where=None):
    t0 = time.time()
    todo = jobs(games, seed, table, way, dice)
    if games > 3:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor() as pool:
            rows = list(pool.map(one, todo))
    else:
        rows = [one(j) for j in todo]
    where = where or os.path.join(HERE, 'journals')
    os.makedirs(where, exist_ok=True)
    with open(os.path.join(where, 'bots_%s_%s_%s.txt' % (table, way, dice)), 'w', encoding='utf-8') as h:
        h.write('Radfall 3D %s bot journal. Shorthand: D day, wx weather, $ goods bv, L ledger bv, C card/choice, F fight result r rounds hp left dn downs, G Grit spent.\n' % VERSION)
        for r in rows:
            h.write('\n# seed %d %s, %d choices\n%s\n%s' % (r['seed'], r['table'], r['n'], '\n'.join(r['j']), r['err']))
        h.write('\n\n' + '\n'.join(tally(rows)) + '\n')
    print('\n'.join(tally(rows)))
    print('%.0f seconds. Journal: %s' % (time.time() - t0, os.path.join(where, 'bots_%s_%s_%s.txt' % (table, way, dice))))
    bad = [r for r in rows if not r['ok']]
    for r in bad[:3]:
        print('NOT FINISHED seed %d %s\n%s' % (r['seed'], r['table'], r['err'] or r['j'][-1:]))
    return 1 if bad else 0
