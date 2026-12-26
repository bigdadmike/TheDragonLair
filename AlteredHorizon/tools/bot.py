"""bot.py - a careful player for Altered Horizon (H1's "careful": best odds each beat, LOUD while cold, HURT while hot,
the clinic when hurt, lie low when WATCHED, work at home). Journals in shorthand. Run: python tools/bot.py [seeds] [nights]
0.1.11: play(..., roam=N) goes where the money is, up to danger N, and pays for its room there; runs=True takes the fixer's run when
the odds of its own trial are fair; buy=True buys the breakers on the way. python tools/bot.py 40 28 roam prints that table."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import career, game, skills, netrun, shop, system, run as run_mod  # noqa: E402


def person(seed, style='thick', edge='runner', root='street', known=('doors', 'small-talk')):
    c = career.new(seed)
    for v in ['go', style, 'game', 'Bot', root, 'keep', edge] + list(known):
        assert career.answer(c, v), v
    return c


def room_options(st):
    """What the room would offer here, without going in (AH-05)."""
    was = st['Screen']
    st['Screen'] = 'room'
    try:
        return game.options(st)
    finally:
        st['Screen'] = was


def pick(st):
    o = game.options(st)
    cmds = [c for _, c in o]
    scr = st['Screen']
    if skills.waiting(st):
        return cmds[0]
    if st.get('Fight'):                                   # H3 3 (NetRunner): the careful fighter takes the best odds dealt
        ways = [tc for tc in o if not tc[1].startswith('fight:off')]
        return max(ways, key=lambda tc: int(re.search(r'(\d+)%', tc[0]).group(1)))[1]
    if scr == 'job' and st['Job'].get('Run') and st['Job']['Beat'] == 1:
        if netrun.running(st):
            return run_pick(st)
        return 'run:start'
    if st.get('Strike'):
        return cmds[0]
    if scr == 'job' and st['Job'].get('PendingMiss'):
        mode = st.get('BotMarker', 'careful')
        if mode == 'never':
            return 'marker:no'
        if mode == 'always':
            return 'marker:use'
        j = st['Job']
        pm = j['PendingMiss']
        would_hunt = st['Heat'].get(j['Power'], 0) + game.loud(j) >= 8
        want = j['Misses'] >= 1 or (pm['Price'] == 'hurt' and st['Hurt'] >= 1) or pm['Price'] == 'short'
        return 'marker:use' if (want and not would_hunt) else 'marker:no'
    if scr == 'job':
        best = max([tc for tc in o if re.search(r'(\d+)%', tc[0])], key=lambda tc: int(re.search(r'(\d+)%', tc[0]).group(1)))   # AH-07: a lever (no roll) is not a way
        way = best[1].split(':')[1]
        j = st['Job']
        price = 'short' if j['Beat'] == 1 and st['Creds'] > 400 else ('loud' if st['Heat'].get(j['Power'], 0) < 3 else 'hurt')
        if price == 'hurt' and st['Hurt'] >= 2:
            price = 'loud'
        return 'beat:%s:%s' % (way, price)
    if scr == 'board':
        take = [c for c in cmds if c.startswith('take:') and not c.startswith('take:run:')]      # the careful bot leaves the fixer's run (NetRunner)
        if st.get('BotRuns') and game.left(st) >= 3:
            fix = [j for j in game.board(st) if j.get('Run')]
            if fix and worth_it(st, fix[0]):
                return 'take:%s' % fix[0]['Key']
        want = wants(st) if st.get('BotBuys') else ''
        if want and 'shop' in cmds:
            return 'shop'
        return take[0] if take else 'back'
    if scr == 'shop':
        want = wants(st)
        return ('buy:' if st.get('ShopLook') == want else 'look:') + want if want else 'back'
    if scr == 'deck':
        return 'back'
    if scr == 'room':
        if st['Hurt'] and 'mend' in cmds:
            return 'mend'
        if game.heat(st) >= 5 and 'low' in cmds:
            return 'low'
        if game.left(st) >= 2 and not bare(st):                # Gandor H1 16 2a: mended with the night still young: back to work, not to bed
            return 'back'
        return 'sleep' if 'sleep' in cmds else 'back'
    if scr == 'move' and st.get('BotRoam'):
        goal = best_place(st)
        return 'go:%d' % step_to(st, goal) if goal != st['At'] else 'back'
    if scr == 'move':
        return 'go:%d' % st['Home'] if 'go:%d' % st['Home'] in cmds else 'back'
    if st.get('BotRoam') and st['Watch'] == 0 and best_place(st) != st['At'] and not st['Hurt']:
        return 'move'
    if bare(st) or (st['Hurt'] and st['Creds'] >= game.CLINIC) or game.heat(st) >= 5 or game.left(st) < 2:
        if not any(c in ('sleep', 'low', 'mend') for _, c in room_options(st)) and 'street' in cmds:
            return 'street'                                   # AH-05: nothing in the room it can pay for: spend a watch, the night turns
        return 'room'
    return 'board'


def bare(st):
    """Nothing left on tonight's board (one job where it is too quiet, and a street fight can leave the night young)."""
    return not [j for j in game.board(st) if not j.get('Run')]


BUYS = ('brk-2', 'brk-3', 'brk-5')                             # the breakers, as she can pay for them
FLOOR = 450                                                    # what the buying bot keeps in hand (the bill, and a bad night)


def wants(st):
    have, d = netrun.owned(st), game.here(st)
    best = max([i for i, p in enumerate(BUYS) if p in have] or [-1])
    can = [p for i, p in enumerate(BUYS) if i > best and any(x['Id'] == p for x in shop.stock(st, d)) and st['Creds'] >= shop.PRICES[p] + FLOOR]
    return can[-1] if can else ''


def load_best(st):
    """The strongest breaker it owns, and TideGauge or DockMule beside it if there is room."""
    have = [p for p in BUYS if p in netrun.owned(st)] or ['brk-1']
    st['Loaded'] = [have[-1]]
    for p in ('scn-1', 'utl-1'):
        shop.load(st, p) if p in netrun.owned(st) and p not in st['Loaded'] else None


def worth_it(st, j):
    load_best(st)
    need = {2: 3, 3: 7, 4: 9, 5: 9}[j['Tier']]
    return netrun.best_breaker(st) >= need and st['Hurt'] == 0


def best_place(st):
    """The seen district, up to the danger it will take, that pays the most tonight (where it is WATCHED it does not work)."""
    can = [d for d in st['City']['Districts'] if d['Id'] in st['Seen'] and game.tier(st, d) <= max(st['BotRoam'], 1) and game.heat(st, d) < 5]
    here = game.here(st)
    if not can:
        return st['At']
    pay = lambda d: game.pay_for(d, game.tier(st, d)) - (0 if d['Id'] == st['Home'] else game.ROOM)      # noqa: E731
    fresh = [d for d in st['City']['Districts'] if d['Id'] in here['Links'] and d['Id'] not in st['Seen']]
    if fresh and st['Night'] % 3 == 2:                           # it goes and looks at a new street now and then
        return fresh[0]['Id']
    top = max(can, key=lambda d: (pay(d), d['Id'] == st['At'], -d['Id']))
    return here['Id'] if here in can and pay(here) >= pay(top) else top['Id']


def step_to(st, goal):
    town, prev, todo = st['City']['Districts'], {st['At']: None}, [st['At']]
    while todo:
        at = todo.pop(0)
        for n in town[at]['Links']:
            if n not in prev:
                prev[n] = at
                todo.append(n)
    while prev[goal] != st['At']:
        goal = prev[goal]
    return goal


def run_pick(st):
    """A plain runner: the shortest way that nothing blocks, or through the Barrier; the objective; out."""
    run, o = st['Run'], [c for _, c in netrun.options(st)]
    live, at = run['System'], run['Position']
    if run['ObjectiveDone']:
        return 'run:out'
    for c in ('run:copy', 'run:esc'):
        if c in o and system.node(live, at)['Objective']:
            return c
    goal = next(n['Id'] for n in live['Nodes'] if n['Objective'])

    def way(shut):
        prev, todo = {at: None}, [at]
        while todo:
            h = todo.pop(0)
            for n in system.neighbors(live, h):
                i = system.node(live, n)['Ice']
                if n not in prev and not (shut and i and i['Type'] == 'Barrier' and run_mod.ice_active(i)):
                    prev[n] = h
                    todo.append(n)
        if goal not in prev:
            return []
        out, h = [], goal
        while h != at:
            out.append(h)
            h = prev[h]
        return out[::-1]
    path = way(True) or way(False)
    if st.get('RunSub'):                                         # the program page, or the page that asks which ICE
        hits = [c for c in o if c.startswith('run:use:brk') and c.endswith(':' + path[0])]
        there = system.node(live, path[0])
        if not hits and run_mod.ice_active(there['Ice']) and not netrun.is_read(run, there):      # GEM-707: read it first
            hits = [c for c in o if c.startswith('run:use:scn') or c == 'run:read']
        return hits[0] if hits else next((c for c in o if c.startswith('run:aim:brk') or c == 'run:wait'), 'run:back')
    go = 'run:move:%s' % path[0]
    if go in o:
        ice = system.node(live, path[0])['Ice']                  # Black ICE hits on the way in and again on the way out: twice is a flatline
        if not (ice and ice['Type'] == 'Black' and run_mod.ice_active(ice) and any(p['Category'] == 'Breaker' for p in run['Loadout'])):
            return go
    there = system.node(live, path[0])
    if any(p['Category'] == 'Breaker' and n == path[0] for p, n, _ in netrun.uses(st)) or (
            run_mod.ice_active(there['Ice']) and not netrun.is_read(run, there) and any(p['Category'] == 'Breaker' for p in run['Loadout'])):
        return 'run:prog'
    if go in o and run['TraceMax'] - run['Ticks'] < 12:
        return go
    return 'run:prog' if netrun.cooling(run) else 'run:out'      # the breaker is cooling: wait for it


def play(seed, nights=28, style='thick', edge='runner', roam=0, runs=False, buy=False):
    st = game.new(person(seed, style, edge))
    st.update({k: v for k, v in (('BotRoam', roam), ('BotRuns', runs), ('BotBuys', buy)) if v})
    n = 0
    while not st['Over'] and st['Night'] <= nights + 1 and n < 4000:        # to the dusk after the last billing night
        game.command(st, pick(st))
        n += 1
    return st


if __name__ == '__main__':
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    nights = int(sys.argv[2]) if len(sys.argv) > 2 else 28
    roam = [2, 3, 4, 5] if 'roam' in sys.argv else [0]
    for style, far in [(s, n) for s in ('story', 'thick', 'master') for n in roam]:
        if far:
            print('up to danger %d, with runs and the seller:' % far, end=' ')
        rs = [play(s, nights, style, roam=far, runs=bool(far), buy=bool(far)) for s in range(seeds)]
        print('%-6s %d people x %d nights: avg creds %d; bills met %.1f of %d; blown %.1f; all bills met %d%%; journal %d lines' % (
            style, seeds, nights, sum(r['Creds'] for r in rs) / seeds, sum(r['Paid'] for r in rs) / seeds, nights // 7,
            sum(r['Blown'] for r in rs) / seeds, 100 * sum(1 for r in rs if r['Over'] or r['Paid'] >= nights // 7) // seeds, sum(len(r['Journal']) for r in rs) // seeds))
