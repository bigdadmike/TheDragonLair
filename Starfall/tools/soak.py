"""soak.py - bots play Starfall to shake out crashes and to measure the money. python -m tools.soak [games] [turns] [bot]
Bots: random (anything legal), trader (buys cheap, flies to where it sells, pays the bank), merc (takes commissions and fights)."""
import random
import sys

from starfall import game, sector, talents, trade


LETTERS = False                                         # SF-22: True = trader and merc take the paid letters (tools.soak ... letters)


def pick(state, view, bot, R):
    opts = view['Options']
    cmds = [o['Cmd'] for o in opts]
    if bot != 'random' and state['Screen'] == 'scene':
        return cmds[0]
    if bot == 'random' or state['Screen'] in ('create', 'scene'):
        if state['Screen'] == 'create' and bot != 'random':          # Gandor 20:05 1: measure In the thick of it, the game's dice, the charted Tail
            for want in ('style:thick', 'dice:game', 'tail:charted'):
                if want in cmds:
                    return want
        if state['Screen'] == 'create' and bot != 'random' and 'ready:0' in cmds:
            return {'trader': 'ready:0', 'merc': 'ready:1'}.get(bot, 'ready:2')
        if state['Screen'] == 'create' and 'term' in cmds and len(state['Pc']['Terms']) < 3:
            return 'term'
        return R.choice(cmds)
    if state['Screen'] == 'fight':
        ship = state['Ship']
        if 'launch' in cmds:
            return 'launch'
        if ship['Hp'] < ship['MaxHp'] * 0.5:
            return 'run' if 'run' in cmds else ('open' if 'open' in cmds else 'yield')
        if bot == 'trader':
            return 'run' if 'run' in cmds else ('open' if 'open' in cmds else 'evade')
        return 'close' if 'close' in cmds and state['Fight']['Band'] == 'long' else ('fire' if 'fire' in cmds else cmds[0])
    if state['Screen'] in ('arrive', 'boarding'):
        return cmds[0]
    if state['Screen'] == 'portcard':                  # Gandor 18:15 4: a port card; the bots take the first answer (catch, pay, drink, talk)
        return cmds[0]
    if state['Screen'] == 'shark':                     # Gandor 18:00 4: bargain the cut while it can, then take his hand
        return 'shark:cut' if 'shark:cut' in cmds else 'shark:yes'
    if state['Screen'] == 'over':
        return None
    # port
    here = sector.here(state)
    sub = state.get('Sub', '')
    ship = state['Ship']
    pc = state['Pc']
    if talents.pending_count(pc) > 0:
        if sub != 'train':
            return 'sub:train' if not sub else 'sub:'
        ab_cmds = [c for c in cmds if c.startswith('ability:')]
        if ab_cmds:
            want_ab = 'INT' if bot == 'trader' else 'DEX'
            return 'ability:' + want_ab if 'ability:' + want_ab in ab_cmds else ab_cmds[0]
        tr_cmds = [c for c in cmds if c.startswith('train:')]
        if tr_cmds:
            want = 'Broker' if bot == 'trader' else 'Gunnery'
            return 'train:' + want if 'train:' + want in tr_cmds else tr_cmds[0]
        tl_cmds = [c for c in cmds if c.startswith('talent:')]
        if tl_cmds:
            prefs = (('trim-the-margin', 'clean-manifest', 'ear-to-the-dock', 'shadow-bulkhead', 'cold-calculation',
                      'deep-range-plot', 'unshakeable-paper', 'name-on-the-hull') if bot == 'trader' else
                     ('quick-burn', 'first-through-the-hatch', 'jury-rig', 'target-the-turret', 'field-surgeon',
                      'wing-commander', 'fleet-tactician', 'name-on-the-hull'))
            for p in prefs:
                if 'talent:' + p in tl_cmds:
                    return 'talent:' + p
            return tl_cmds[0]
        ms_cmds = [c for c in cmds if c.startswith('ms:')]
        if ms_cmds:
            want_ms = 'ms:mastery:Broker' if bot == 'trader' else 'ms:mastery:Gunnery'
            return want_ms if want_ms in ms_cmds else ms_cmds[0]
    if sub == 'train':
        return 'sub:'
    step = state.setdefault('_bot', {'Port': None, 'Done': []})
    if step['Port'] != [state['At'], state['Day']]:
        step.update({'Port': [state['At'], state['Day']], 'Done': []})
    done = step['Done']
    if 'yard' not in done and here['Pattern']:                     # SF-23 (Gandor): no yard at a world with no port (the letter's road can pass one)
        if sub != 'yard':
            return 'sub:yard' if not sub else 'sub:'
        for c in ('repair', 'fuel', 'skim', 'advance'):
            if c in cmds and c not in done and not (c == 'skim' and 'fuel' in done):
                done.append(c)
                return c
        done.append('yard')
        return 'sub:'
    if 'trade' not in done and here['Pattern']:
        if sub != 'trade':
            return 'sub:trade' if not sub else 'sub:'
        for c in cmds:
            if c.startswith('sub:qty:sell:'):                     # SF-52: the how-many picker; the bot sells all it can
                g = c.split(':')[3]
                return 'sell:%s:%d' % (g, trade.can_sell(state, here, g))
            if c.startswith('sell:') or (c.startswith('haggle:') and c not in done and ship['Cargo'].get(c[7:])):
                if c.startswith('haggle:'):
                    done.append(c)
                return c
        for g in sorted(ship['Cargo']):                    # SF-52's how-many picker took the sell:g:n buttons away; the
            n = trade.can_sell(state, here, g) if ship['Cargo'].get(g) else 0   # command still works (NetRunner)
            if n > 0:
                return 'sell:%s:%d' % (g, n)
        done.append('trade')
    if bot == 'merc' and 'hall' not in done and here['Hall'] and not state.get('Job'):
        if sub == 'hall':
            done.append('hall')
            tix = [c for c in cmds if c.startswith('sub:job:')]
            if tix:
                return R.choice(tix)
        elif sub.startswith('job:'):
            done.append('hall')
            return 'sign:' + sub[4:]
        else:
            return 'sub:hall' if not sub else 'sub:'
    if sub.startswith('job:'):
        return 'sign:' + sub[4:] if not state.get('Job') else 'sub:'
    # SF-22 (Gandor): the story's paid letters (GM-E6). With LETTERS set (the default), trader and merc take one when offered and
    # steer for it like a commission; soak.LETTERS = False measures the old bots.
    if LETTERS and bot != 'random' and not state.get('Letter') and 'letter' not in done:
        lt = [c for c in cmds if c.startswith('letter:')]
        if lt:
            done.append('letter')
            return lt[0]
    # choose where to go, then buy for it
    reach = sector.reach(state, ship['Span'])
    t = state.get('Job')
    if LETTERS and state.get('Letter') and not t:
        t = {'Target': state['Letter']['To']}
    best, plan = None, None
    pot = potential(state)
    top = max(pot, key=pot.get)
    rich = state['Marks'] > 30000
    for i, n in reach.items():
        there = sector.get(state, i)
        gain, good, lots = 0, None, 0
        if here['Pattern'] and there['Pattern']:
            for g in trade.GOODS:
                if trade.sells(here, g) and trade.buys(there, g):
                    most = min(trade.can_buy(state, here, g), there['Port'][g]['Room'])
                    for k in range(1, most + 1):
                        if trade.cost_of(state, here, g, k) > state['Marks'] - 1500:
                            break
                        d = trade.take_of(state, there, g, k) - trade.cost_of(state, here, g, k)
                        if d > gain:
                            gain, good, lots = d, g, k
        score = gain + (300 if there['Pattern'] else -3000) - there['Danger'] * (400 if bot == 'trader' else 50) + R.randint(0, 200)
        score += 0.5 * pot[i]                                   # what the next leg out of there could earn
        if rich or gain < 800:
            score -= 1500 * sector.distance(state, i, top)       # with a stake, or nothing here, head for the good loop
        if t and i == t['Target']:
            score += 100000
        elif t:
            score -= 400 * sector.distance(state, i, t['Target'])
        if LETTERS and state.get('Letter') and not state.get('Job'):       # SF-22: a letter in hand outweighs the loop: there and back
            score -= 5000 * sector.distance(state, i, state['Letter']['To'])
        if best is None or score > best[0]:
            best, plan = (score, i), (good, lots)
    if ship['Fuel'] < 1 or best is None:
        return 'wait' if 'wait' in cmds else ('sub:' if sub else cmds[0])
    if plan and plan[0] and 'bought' not in done:
        if sub != 'trade':
            return 'sub:trade' if not sub else 'sub:'
        done.append('bought')
        return 'buy:%s:%d' % plan
    if sub != 'chart':
        return 'sub:chart' if not sub else 'sub:'
    return 'go:' + best[1]


_POT = {}
_TAIL = [None]


def potential(state):
    """What a full, well-funded hold could earn leaving each system for its best neighbour (pattern prices only)."""
    tail = state['Sector'].get('Tail')
    if _POT and _TAIL[0] == tail:                          # SF-34: a new Tail has its own lanes
        return _POT
    _POT.clear()
    _TAIL[0] = tail
    from starfall import core
    for a in state['Sector']['Systems']:
        best = 0
        for j in a['Links']:
            b = sector.get(state, j)
            if not (a['Pattern'] and b['Pattern']):
                continue
            for g in trade.GOODS:
                if trade.sells(a, g) and trade.buys(b, g):
                    pa, pb = sector.pattern(a['Pattern']), sector.pattern(b['Pattern'])
                    spread = trade.good(g)['Base'] * (pb['Buys'][g] - pa['Sells'][g] - 28) / 100.0 * 8
                    best = max(best, spread - 400 * b['Danger'])
        _POT[a['Id']] = best
    return _POT


def play(seed, turns, bot):
    R = random.Random(seed)
    state = game.new_game(seed)
    lvl_days = {1: 1}
    for _ in range(turns):
        view = game.view(state)
        cmd = pick(state, view, bot, R)
        if cmd is None:
            break
        game.command(state, cmd)
        lv = int((state.get('Pc') or {}).get('Level', 1))
        for k in range(2, lv + 1):
            lvl_days.setdefault(k, int(state.get('Day', 1)))
    state.setdefault('_bot', {})['LevelDays'] = lvl_days
    return state


def level_timeline(rows):
    """Summary of levels by day across a bot campaign cohort."""
    live = [s for s in rows if s.get('Ship')]
    if not live:
        return 'levels: none'
    avg_lv = sum(int(s['Pc']['Level']) for s in live) / float(len(live))
    max_lv = max(int(s['Pc']['Level']) for s in live)
    reached = []
    for lv in range(2, max_lv + 1):
        days = [s.get('_bot', {}).get('LevelDays', {}).get(lv) for s in live]
        days = [d for d in days if d is not None]
        if days:
            reached.append('L%d@d%d(%d/%d)' % (lv, sum(days) // len(days), len(days), len(live)))
    return 'avg level %.1f (max L%d); levels by day: %s' % (avg_lv, max_lv, ', '.join(reached) if reached else 'L1')


def main():
    global LETTERS
    LETTERS = 'letters' in sys.argv                     # SF-22: python -m tools.soak 20 600 trader letters
    args = [a for a in sys.argv[1:] if a not in ('letters', '--levels')]
    games = int(args[0]) if len(args) > 0 else 50
    turns = int(args[1]) if len(args) > 1 else 600
    for bot in ([args[2]] if len(args) > 2 else ['random', 'trader', 'merc']):
        rows = [play(seed, turns, bot) for seed in range(1, games + 1)]
        live = [s for s in rows if s.get('Ship')]
        n = float(len(live) or 1)
        print('%-7s %d games x %d turns: Trust took the ship %d (Selwood saved %d); avg day %d; avg marks %s; paper paid off %s avg; won %.1f, commissions %.1f, towed %.1f, rating %s' % (
            bot, games, turns, sum(s['Screen'] == 'over' for s in rows), sum('selwood-bailout' in s.get('Flags', []) for s in rows), sum(s['Day'] for s in rows) // games, '{:,}'.format(int(sum(s['Marks'] for s in live) / n)),
            '{:,}'.format(int(sum(400000 - s['Ship']['Balance'] for s in live) / n)), sum(s['Stats'].get('Wins', 0) for s in live) / n,
            sum(s['Stats'].get('Jobs', 0) for s in live) / n, sum(s['Stats'].get('Towed', 0) for s in live) / n,
            ''.join(sorted(__import__('starfall.commissions').commissions.rating(s) for s in live))[:40]))
        print('        ' + level_timeline(rows))


if __name__ == '__main__':
    main()
