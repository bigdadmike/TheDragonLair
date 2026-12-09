"""AF-40 (Dexter, 12-09): a LATE-GAME soak with the Seams on. tools\\soak.py's bot, but the party starts at level 7 on day 56,
the tuning's Seams.On is forced true, and every 60 steps the bot is set down at a Seam region's hub so it meets the buttons.
usage: python -m tools.soak_seams [games] [steps=1500]"""
import os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import game, rng, rules, seams
from tools import soak

_tune = rules.tune
rules.tune = lambda a, b, d=None: True if (a, b) == ('Seams', 'On') else _tune(a, b, d)
_new = game.new_game


def late(*a, **k):
    st, lines = _new(*a, **k)
    for c in st['Party']:
        c['Level'] = 7
    st['Day'] = 56
    return st, lines


game.new_game = late
_cmd = game.command
USED = {}


def cmd(st, c):
    if c.startswith('seam '):
        USED[c.split()[1]] = USED.get(c.split()[1], 0) + 1
    st['_n'] = st.get('_n', 0) + 1
    if st['_n'] % 60 == 0 and game.mode(st) == 'story':
        game.goto(st, 'seams:seams-hub' if st['_n'] % 120 else 'north:north-hub')
    return _cmd(st, c)


game.command = cmd

if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    steps = int(sys.argv[2]) if len(sys.argv) > 2 else 1500      # NetRunner 13:17: at 600 a short run seldom meets a Seam (the first is 6-10 weeks in)
    c = rules.content()
    errs, opened, comers, burned, weeks = 0, 0, 0, 0, []
    for g in range(n):
        o = c['Origins'][g % 5]['Id']; r = c['Roles'][(g // 5) % 5]['Id']; b = c['Backgrounds'][g % 8]['Id']
        try:
            st = soak.play(3000 + g, o, r, b, steps, ['easy', 'normal', 'hard', 'master'][g % 4])
            s = st.get('Seams') or {}
            opened += s.get('N', 0); comers += len(s.get('Comers', [])); burned += len(s.get('Burned', []))
            weeks.append(st['Day'] // 7)
            seams.effects(st); seams.ending(st)
        except Exception:
            errs += 1
            print('ERROR', o, r, b); traceback.print_exc(limit=8)
            if errs > 3:
                break
    print('games %d errors %d  weeks %s  Seams opened %d  Comers stayed %d  Knots burned %d  buttons used %s' % (
        n, errs, sorted(set(weeks)), opened, comers, burned, sorted(USED.items())))
