"""Bot soak: plays Ashfall from a fresh character, picking replies by a simple policy, many times. No window.
usage: python -m tools.soak [games] [steps]"""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import game, chargen, rng, rules, puzzle

def play(seed, origin, role, bg, steps=400, difficulty='normal'):
    rng.init(seed)
    ch = chargen.quick(origin, role, bg, 'Bot')
    st, _ = game.new_game(ch, difficulty, seed=seed, tutor=False)
    seen_q = set()
    for i in range(steps):
        m = game.mode(st)
        if m == 'puzzle':
            p = st['Puzzle']
            if not p['Hinted'] and rng.randint(1, 2) == 1:
                game.command(st, 'hint'); continue
            game.command(st, 'guess ' + ' '.join(puzzle.bot_guess(st))); continue
        opts = game.options(st)
        if not opts:
            raise RuntimeError('no options in %s %s:%s' % (m, st['Module'], st['Scene']))
        if m == 'fight':
            who = st['Party'][0]
            from ashfall import fight
            cur = fight.member(st, fight.current(st))
            cmd = 'bot' if (cur and cur.get('Bot')) else fight.bot_command(st)
            game.command(st, cmd); continue
        if m == 'shop':
            game.command(st, opts[-1][1]); continue
        if rng.randint(1, 4) == 1:
            acts = [a for c in game.alive(st) for a in game.pack_actions(st, c)]
            if acts:
                game.command(st, acts[rng.randint(0, len(acts) - 1)][1]); continue
        # story: prefer replies that lead somewhere new; take quests; avoid leaving the Hollow loop forever
        idx = rng.randint(0, len(opts) - 1)
        game.command(st, opts[idx][1])
    return st

if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    steps = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    c = rules.content()
    errs, done, quests, lvl, deaths = 0, 0, {}, [], 0
    for g in range(n):
        o = c['Origins'][g % 5]['Id']; r = c['Roles'][(g // 5) % 5]['Id']; b = c['Backgrounds'][g % 8]['Id']
        diff = ['easy', 'normal', 'hard', 'master'][g % 4]
        try:
            st = play(int(os.environ.get("SOAK_BASE", 1000)) + g, o, r, b, steps, diff)
            done += 'tutorial-done' in st['Flags']
            for q, s in st['Quests'].items():
                quests[(q, s)] = quests.get((q, s), 0) + 1
            lvl.append(st['Party'][0]['Level'])
            deaths += sum(1 for x in st['Party'] if x.get('Dead'))
            complete = locals().get('complete', 0) + ('campaign-complete' in st['Flags'])
        except Exception:
            errs += 1
            print('ERROR', o, r, b, diff); traceback.print_exc(limit=6)
            if errs > 3: break
    print('games %d errors %d tutorial finished %d  campaign complete %d  levels %s  party deaths %d' % (n, errs, done, locals().get('complete', 0), sorted(set(lvl)), deaths))
    print('quests', sorted(quests.items()))
