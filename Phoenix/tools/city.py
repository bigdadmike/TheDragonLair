"""Live in a city from the console (RIFT-00 step 2, NetRunner 12-14). No window needed.
  python tools/city.py [--seed 7] [--picks file] [--bot careful|loud|mercenary] [--days 16]
Type a number to pick; q to stop. --picks: one command or number a line (a hand-play that can be replayed).
"""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import city

a = argparse.ArgumentParser(); a.add_argument('--seed', default='7'); a.add_argument('--picks'); a.add_argument('--bot'); a.add_argument('--days', type=int, default=16)
a.add_argument('--tail', type=int, default=0)
A = a.parse_args()
c = city.new_city(seed=A.seed)
if A.bot:
    city.bot(c, A.bot, A.days); print('\n'.join(city.journal(c))); print(c['standing'], 'influence', c['influence'], 'credits', c['credits']); sys.exit()
picks = [l.strip() for l in open(A.picks, encoding='utf-8') if l.strip() and not l.startswith('#')] if A.picks else None
shown = 0
def show():
    global shown
    new = c['log'][shown:]; shown = len(c['log'])
    if not A.tail or picks is None or len(picks) < A.tail: print('\n'.join('  ' + l for l in new))
def menu():
    o = city.options(c)
    print('  [%s | day %d part %d | %d cr | influence %d r%d | %s]' % (city.district(c)['Name'], c['day'], c['part'], c['credits'], c['influence'], city.rank(c),
          ' '.join('%s %+d' % (f[:4], n) for f, n in c['standing'].items())))
    for i, x in enumerate(o, 1):
        print('   %d. %s%s' % (i, x['label'], '' if x.get('pct') is None else '   [%d%% Full%s]' % (x['pct'], ''.join(', %d%% %s' % (v, k) for k, v in x['odds'].items() if k != 'Full'))))
    return o
show()
while True:
    if picks is not None and not picks:
        menu(); break
    o = city.options(c)
    if picks is None:
        menu()
        p = input('> ').strip()
    else:
        p = picks.pop(0)
        if not A.tail or len(picks) < A.tail: print('> %s' % p)
    if p == 'q': break
    cmd = o[int(p) - 1]['cmd'] if p.isdigit() and 0 < int(p) <= len(o) else p
    city.act(c, cmd); show()
