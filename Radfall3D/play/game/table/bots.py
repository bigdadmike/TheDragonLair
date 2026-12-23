"""bots.py - a bot that plays whole tables through the same options a player gets, and keeps a shorthand journal.

Shorthand: D day.night  WX weather  hex  $ bv  L ledger  F fight key r rounds hp% dn downs  result  C card check pct ok/no  G grit spent
"""
import random

from ashfall import bill, fight
from . import board as B
from .common import M
from .engine import TREATS, Game


class Bot:
    def __init__(self, seed, table='thick', way=None, home=None, lead=None, dice='app', party=5, iron=False, canopy=None, acts=4):
        self.g, self.iron = Game(seed), iron
        self.r = random.Random(seed * 7 + 1)                # the bot's own whims, never the game's dice
        self.table, self.way, self.dice, self.lead, self.party = table, way, dice, lead, party
        self.home = self.r.random() < 0.7 if home is None else home
        self.j, self.n, self.fights, self.start = [], 0, [], None
        self.checks, self.canopy = [0, 0, 0.0], canopy
        self.pushday, self.pushed = 0, 0
        self.yard = self.r.random() < 0.6
        self.side, self.pays = None, 0
        self.acts = acts
        w = random.Random(seed * 13 + 7)                    # and its whims in the basin
        self.guard, self.wing, self.wheel, self.hold = w.random() < .8, w.random() < .4, w.choice(['fight', 'shut', 'shut', 'take', 'take']), w.random() < .3
        self.tried = set()
        w = random.Random(seed * 17 + 3)                    # and up the hill
        self.book, self.lever = w.random() < .6, w.random()
        self.push = random.Random(seed * 11 + 5).choice([0, 0, 2, 4])    # how many times a day it will push the pace

    def note(self, s):
        self.j.append(s)

    def pick(self):
        g, st = self.g, self.g.state
        opts = g.options()
        ok = [o for o in opts if not o['why']]
        ids = [o['id'] for o in ok]
        if not ok:
            raise RuntimeError('no way on: %s %s' % (st['Mode'], opts))
        p = st['Pend']
        if p:
            if p['Phase'] == 'grit':
                return 'steady'
            if self.dice == 'own' and not p.get('Many') and self.r.random() < 0.7:
                return self.r.choice([i for i in ids if i.startswith('roll:')])
            return 'roll'
        return getattr(self, 'm_' + st['Mode'])(ids, {o['id']: o for o in ok})

    def m_welcome(self, ids, o):
        want = {'diff': 'diff:' + self.table, 'iron': 'iron:yes' if self.iron else 'iron:no', 'dice': 'dice:' + self.dice}[ids[0].split(':')[0]]
        return want

    def m_party(self, ids, o):
        if self.g.state['Step'] == 'lead':
            if self.lead == 'build':
                return 'build'
            return 'lead:%s' % self.lead if self.lead else self.r.choice([i for i in ids if i.startswith('lead')])
        if len(self.g.state['Party']) > self.party:
            return [i for i in ids if i.startswith('home:')][-1]
        return 'go:start'

    def m_create(self, ids, o):
        ids = [i for i in ids if i != 'prev']
        if 'next' in ids and (len(ids) == 1 or self.r.random() < 0.5):
            return 'next'
        return self.r.choice(ids)

    def m_hub(self, ids, o):
        g, st = self.g, self.g.state
        if st['Shop']:
            water = sum(c['Inventory'].get('Water', 0) for c in g.living())
            tarp = any(c['Inventory'].get('Oilskin tarp') for c in g.living())
            if water < 14 and 'buy:Water' in ids:
                return 'buy:Water'
            if not tarp and 'buy:Oilskin tarp' in ids and g.wealth() > 20:
                return 'buy:Oilskin tarp'
            for i in ids:
                if i[4:] in TREATS and not o[i]['why'] and g.wealth() > 70:
                    return i
            return 'unshop'
        if any(i.startswith('raise:') for i in ids):
            return self.r.choice(ids)
        for a in ('contract', 'collect', 'turnin'):
            if a in ids:
                return a
        if st['Job'] and st['Job'].get('Ready') and st['Job']['Map'] == g._town_map():
            for i in ('place:tin', 'place:bourse', 'place:barrow', 'place:cart'):
                if i in ids:
                    return i
        if st['Town'] == 'saltpan' and 'saltpan' not in st.setdefault('BotDone2', []):
            st['BotDone2'].append('saltpan')
        if self.side is None:
            self.side = self.r.choice(['clean', 'salt'])
        if st['Act'] >= 3:
            i = self._hub3(ids, o)
            if i:
                return i
        deal = [i for i in ids if i.startswith('deal:')]
        if deal and not st.get('Deal') and (deal[0] == 'deal:' + self.side or st['Town'] == 'saltpan'):
            return deal[0]
        d = st.setdefault('BotDone', [])
        if st.get('BotDay') != st['Day']:
            st['BotDay'], d[:] = st['Day'], []

        def once(tag, cmd):
            if tag not in d and cmd in ids:
                d.append(tag)
                return cmd
        p = st['Place']
        if len(st['Party']) < self.party and any(i.startswith('call:') for i in ids):
            return next(i for i in ids if i.startswith('call:'))
        if p == 'clinic':
            for i in ids:
                if i.startswith('flush') and o[i]:
                    c = g.hero(i.split(':')[1])
                    if c['Rads'] >= 5:
                        return i
            if self.home:
                x = once('cist', 'card:cistern')
                if x:
                    return x
            if 'debt:all' in ids and g.wealth() > st['Debt'] + 25:
                return 'debt:all'
        if p == 'lamp' and 'bed' in ids and any(c['Hp']['cur'] < c['Hp']['max'] * 0.8 for c in g.living()):
            return 'bed'
        if p == 'tin':
            x = once('shop', 'shop:hollow-market') or once('filter', 'filter')
            if x:
                return x
            js = [i for i in ids if i.startswith('job:')]
            if js and self.home and 'job' not in d:
                d.append('job')
                return js[0]
        if p == 'shed' and 'yardmap' in ids:
            return 'yardmap'
        if p in ('cots', 'bunk', 'beds', 'wagons') and 'bed' in ids and any(c['Hp']['cur'] < c['Hp']['max'] * 0.8 for c in g.living()):
            return 'bed'
        if p == 'shanty' and self.home:
            x = once('fever', 'card:fever')
            if x:
                return x
        if p in ('stores', 'shed', 'bourse', 'barrow', 'tanks', 'cart'):
            if 'bottles' in ids and g.water() < 6 and g.wealth() >= 8:
                return 'bottles'
            x = once('shop-' + p, next((i for i in ids if i.startswith('shop:')), 'none')) or once('filter', 'filter')
            if x:
                return x
            js = [i for i in ids if i.startswith('job:')]
            if js and self.home and 'job' not in d:
                d.append('job')
                return js[0]
        for q in ('yard', 'clinic', 'tin', 'lamp', 'office', 'crane', 'cots', 'shanty', 'stores', 'bunk', 'bourse', 'shed', 'beds', 'tanks', 'barrow', 'watch', 'fire', 'wagons', 'cart', 'scope'):
            if 'at-' + q not in d and 'place:' + q in ids:
                d.append('at-' + q)
                return 'place:' + q
        left = [q for q in g.town()['Places'] if 'at-' + q not in d and q not in ('gate', 'arch', 'flats', 'stair', 'rise')]
        if 'depart' in ids and not left:
            return 'depart'
        if p and 'street' in ids:
            return 'street'
        return 'place:' + {'hollow': 'gate', 'limewash': 'arch', 'saltpan': 'flats', 'garden': 'stair', 'camp': 'rise'}[st['Town']]

    def m_travel(self, ids, o):
        g, st = self.g, self.g.state
        if any(i.startswith('raise:') for i in ids):
            return self.r.choice(ids)
        glass, salt = M['Maps']['glass'], M['Maps']['salt']
        j = st['Job']
        if st['Map'] == 'glass':
            goal = tuple(glass['End'] if g.flag('toll-clear') else glass['Toll'])
            if g.flag('toll-clear') and self.home and not g.flag('contract-paid'):
                goal = tuple(glass['Start'])
            if j and j['Map'] == 'glass' and self.home:
                goal = tuple(int(x) for x in j['At'].split(',')) if not j.get('Ready') else tuple(glass['Start'])
        elif st['Map'] == 'basin':
            goal = self._goal3()
        elif st['Map'] == 'crown':
            goal = self._goal4()
        else:
            depot = next(tuple(int(v) for v in k.split(',')) for k, t in salt['Towns'].items() if t == 'saltpan')
            goal = (11, 2) if st.get('Deal') else depot
            if self.yard and not g.flag('yard-done') and self.pays < 2:
                goal = (6, 1)
            if goal == (11, 2) and j and j['Map'] == 'salt' and self.home:
                goal = tuple(int(x) for x in j['At'].split(',')) if not j.get('Ready') else depot
            if 'saltpan' not in st.setdefault('BotDone2', []) and goal == (11, 2):
                goal = depot
        if tuple(st['Hex']) == goal:
            if 'town' in ids:
                if st['Map'] == 'salt' and goal != tuple(salt['Start']):
                    st['BotDone2'].append('saltpan')
                return 'town'
            if 'card' in ids:
                return 'card'
        if 'jobhere' in ids:
            return 'jobhere'
        hurt = sum(c['Hp']['cur'] for c in g.living()) < 0.6 * sum(c['Hp']['max'] for c in g.living())
        if 'purge' in ids and max(c.get('Rads') or 0 for c in g.living()) >= 7:
            return 'purge'
        if hurt and 'camp' in ids:
            return 'camp'
        ps = g.paths()
        can = [(h, v[0]) for h, v in ps.items() if 0 < v[0] <= st['Steps']]
        here = B.hex_dist(tuple(st['Hex']), goal)
        cards = [h for h, _ in can if h in g.cards()]
        step = [(B.hex_dist(h, goal), c, h) for h, c in can if B.hex_dist(h, goal) < here or h == goal]
        if cards and self.r.random() < 0.6:
            h = cards[0]
        elif step:
            h = min(step)[2]
        else:
            i = self._push(ids, ps, goal, here)
            if i:
                return i
            return 'camp' if 'camp' in ids else 'dawn'
        if st['Sel'] == list(h) and 'walk' in ids:
            return 'walk'
        return 'go:%d,%d' % h

    def _push(self, ids, ps, goal, here):
        """One more step for a Grit, when that is what the next hex is short of."""
        g, st = self.g, self.g.state
        if self.pushday != st['Day']:
            self.pushday, self.pushed = st['Day'], 0
        short = [v[0] - st['Steps'] for h, v in ps.items() if v[0] > st['Steps'] and (B.hex_dist(h, goal) < here or h == goal)]
        who = [i for i in ids if i.startswith('push:')]
        if not short or not who or self.pushed + min(short) > self.push or min(short) > sum(g.grit(c) for c in g.living()):
            return None
        self.pushed += 1
        return max(who, key=lambda i: g.grit(g.hero(i[5:])))

    def m_card(self, ids, o):
        g, st = self.g, self.g.state
        if st['Shop']:
            return self.m_hub(ids, o)
        if 'on' in ids:
            return 'on'
        c = st['Card']
        if c['Id'] == 'console':                             # a bot has nowhere else to be tonight
            ids = [i for i in ids if o[i]['label'] != 'Leave the levers alone for now']
        if c['Id'] == 'toll' and self.way is not None:
            i = 'c:%d' % self.way
            return i if i in ids else 'c:4'
        if any(i.startswith('raise:') for i in ids):
            return self.r.choice(ids)
        if c['Id'] in ('seam-first', 'seam-low', 'gardenseam', 'valve'):
            return self._seam(ids, o, c)
        if c['Id'] == 'switchyard':
            self.pays += 1
        if c['Id'] == 'convoy':
            return 'c:%d' % (self.canopy if self.canopy is not None else self.r.randint(0, 3)) if len(ids) > 1 else ids[0]
        if c['Id'] == 'under':
            return self.r.choice(ids)
        if c['Id'] == 'toll':
            return self.r.choice([i for i in ids if i != 'c:5'])
        if c['Id'] == 'job':
            return 'c:0'
        return self.r.choice(ids)

    def m_fight(self, ids, o):
        g, st, f = self.g, self.g.state, self.g.state['Fight']
        c = g.hero(f['Active'])
        me = c['Id']
        if 'death' in ids:
            return 'death'
        used = f['Acted'][me]
        hurt = [m for m in g.living() if m['Hp']['cur'] <= 0.35 * m['Hp']['max']]
        if not used:
            for i in ids:
                if (i.startswith('item') or i.startswith('heal')) and i.rsplit(':', 1)[1] in [h['Id'] for h in hurt]:
                    return i
            if 'wind' in ids and c['Hp']['cur'] <= 0.5 * c['Hp']['max']:
                return 'wind'
            if 'talk' in ids and o['talk']['pct'] >= 45:
                return 'talk'
        i = self._pit(ids, o, c, used) or self._console(ids, o, c, used)
        if i:
            return i
        foes = g.foes_up()

        def worth(a, x, odd):
            v = odd['pct'] / 100.0 * (fight.dice_average(a['Dice']) + a['Mod'])
            return v + (2 if v >= x['Hp'] * 0.8 else 0) - 0.03 * x['Hp']
        here, best = g.pos(me), None
        cells = dict(B.stops(g.reach_of(c)))
        if not used:
            for cell, cost in cells.items():
                shots = [(worth(a, x, od), a, x) for a in g.attacks(c) if not (a.get('Power') and f.get('Extra', {}).get(me)) for x in foes for od in [g.odds(c, a, x, cell)] if not od['why']]
                if not shots:
                    continue
                v, a, x = max(shots, key=lambda s: s[0])
                if a['Range'] > 5:
                    v += 0.25 * B.best_cover(g.bd(), cell) - (1.0 if min(B.dist(cell, g.pos(y['Id']), 1, y['Size']) for y in foes) <= 1 else 0)
                v -= 1.2 * len([w for p in [cell] for w in g.watchers(p)]) + 0.02 * cost
                if g.sky() == 'acid' and g.bd().roofed(*cell):
                    v += 1.5
                if g.bad_floor(me, cell):
                    v -= 3
                if best is None or v > best[0]:
                    best = (v, cell, a, x)
        if not used:                                             # two of the crew see to the crates while the fight is on
            carry = [i for i in ids if i.startswith('haul:')]
            wet = [k for k in g.crates() if not k['Gone'] and not g.bd().roofed(*k['At'])]
            busy = sum(1 for m in g.living() if f['Acted'].get(m['Id']) and m['Id'] in getattr(self, 'haulers', []))
            if wet and f['Round'] <= 4 and c['Hp']['cur'] > 0.4 * c['Hp']['max'] and busy < 3 and (carry or c['Role'] != 'speaker'):
                if carry:
                    self.haulers = getattr(self, 'haulers', []) + [me]
                    return carry[0]
                near = [(cost, cell) for cell, cost in cells.items() for k in wet if B.dist(cell, k['At']) <= 1]
                if near:
                    return 'move:%d,%d' % min(near)[1]
        if best:
            if best[1] != here:
                return 'move:%d,%d' % best[1]
            return '%s:%s:%s' % ('pow' if best[2].get('Power') else 'atk', best[2]['Key'], best[3]['Id'])
        if not used and 'swapped' not in f and not f['Swapped'][me]:
            for i in ids:
                if i.startswith('swap') and 'range' in o[i]['tip'] and min(B.dist(here, g.pos(x['Id']), 1, x['Size']) for x in foes) > 1:
                    return i
        if not used and 'watch' in ids:
            return 'watch'
        if not used and f['Pool'][me] > 0:
            near = min(foes, key=lambda x: B.dist(here, g.pos(x['Id']), 1, x['Size']))
            step = min(cells, key=lambda p: (B.dist(p, g.pos(near['Id']), 1, near['Size']), cells[p]))
            if step != here and B.dist(step, g.pos(near['Id']), 1, near['Size']) < B.dist(here, g.pos(near['Id']), 1, near['Size']):
                return 'move:%d,%d' % step
        return 'end'

    # ------------------------------------------------ Act 3
    def _hub3(self, ids, o):
        g, st = self.g, self.g.state
        ask = [i for i in ids if i.startswith('card:ask-')]
        if ask:
            return self.r.choice(ask)
        if st['Town'] == 'camp':
            return None
        if 'card:oldwing' in ids and self.wing:
            return 'card:oldwing'
        home = [i for i in ids if i.startswith('wagon:')]
        if home and st['Town'] != 'garden' and (g.flag('wing-done') or not self.wing or st['Town'] != 'hollow'):
            return 'wagon:garden'
        if 'wagon:hollow' in ids and self.wing and not g.flag('wing-done'):
            return 'wagon:hollow'
        well = sum(c['Hp']['cur'] for c in g.living()) >= 0.8 * sum(c['Hp']['max'] for c in g.living())
        if 'card:garden' in ids and self.guard and well and self.pays < 3:
            self.pays += 1
            return 'card:garden'
        return None

    def _goal3(self):
        g, st = self.g, self.g.state
        garden = next(tuple(int(v) for v in k.split(',')) for k in M['Maps']['basin']['Towns'])
        if 'garden' not in self.tried:
            if tuple(st['Hex']) == garden:
                self.tried.add('garden')
            return garden
        if self.guard and not g.flag('garden-done') and self.pays < 3:
            return garden
        j = st['Job']
        if j and j['Map'] == 'basin':
            return tuple(int(x) for x in j['At'].split(',')) if not j.get('Ready') else garden
        for k in ('low', 'first'):
            if not st['Cracks'][k]['Shut'] and k not in self.tried:
                return tuple(M['Seams'][k]['At'])
        return tuple(M['Seams']['relay']['At'])

    def _seam(self, ids, o, c):
        self.tried.add(c['Id'][5:])
        ch = c['Choices']
        for i in ids:
            x = ch[int(i[2:])] if i.startswith('c:') else {}
            if x.get('Use') or x.get('Cost') and self.g.wealth() >= x['Cost'] + 6 or x.get('Check') and x['Check'][0] in ('Tech', 'Survival') and o[i]['pct'] >= 45:
                return i
            if x.get('Do') == 'seam-hold' and self.hold:
                return i
        return ids[-1]

    def _pit(self, ids, o, c, used):
        """The wheel: one of the crew goes to it from the second round, if that is the plan; then everybody goes up."""
        g, f = self.g, self.g.state['Fight']
        at = g.valve_at()
        if not at:
            return None
        if 'out' in ids:
            return 'out'
        cells, here = dict(B.stops(g.reach_of(c))), g.pos(c['Id'])
        if f.get('Valve') == 'taken':
            if g.bd().tier(*here) == 2:
                return None if g.bd().tier(*here) != 2 or used else self._stay(ids, o, c)
            far = B.reach(g.bd(), here, 40, g._bodies(c['Id']))
            up = [p for p in B.stops(far) if g.bd().tier(*p) == 2]
            if not up:
                return None
            path = B.path_to(far, min(up, key=lambda p: far[p][0]))
            ok = [p for p in path if p in cells]
            if ok and ok[-1] != here:
                return 'move:%d,%d' % ok[-1]
            return 'dash' if 'dash' in ids and not used else None
        if f.get('Valve') or self.wheel == 'fight' or f['Round'] < 2 or used:
            return None
        for i in {'shut': ('valve:drum', 'valve:goods', 'valve:knot', 'valve:take'), 'take': ('valve:take',)}[self.wheel]:
            if i in ids and (i != 'valve:knot' or o[i]['pct'] >= 40):
                return i
        near = min(g.standing(), key=lambda m: (B.dist(g.pos(m['Id']), at), m['Id']))
        if near is not c:
            return None
        far = B.reach(g.bd(), here, 40, g._bodies(c['Id']))
        by = [p for p in B.stops(far) if B.dist(p, at) <= 1]
        if not by:
            return None
        path = B.path_to(far, min(by, key=lambda p: (far[p][0], p)))
        ok = [p for p in path if p in cells]
        return 'move:%d,%d' % ok[-1] if ok and ok[-1] != here else None

    def _stay(self, ids, o, c):
        got = [i for i in ids if i.split(':')[0] in ('atk', 'pow')]
        return max(got, key=lambda i: o[i]['pct'] or 0) if got else 'end'

    def _goal4(self):
        g, st = self.g, self.g.state
        hexes = {v: tuple(int(x) for x in k.split(',')) for k, v in M['Maps']['crown']['Cards'].items()}
        j = st['Job']
        if j and j['Map'] == 'crown' and self.home:
            return tuple(int(x) for x in j['At'].split(',')) if not j.get('Ready') else tuple(M['Maps']['crown']['Start'])
        return hexes['spire' if g.flag('fence-done') else 'fence']

    def _console(self, ids, o, c, used):
        """The shift book: whoever is best at it goes to the console, if that is the plan."""
        g, f = self.g, self.g.state['Fight']
        at = g.console_at()
        if not at or not self.book or f.get('Off') or used or f['Round'] < 2 or f.get('Extra', {}).get(c['Id']):
            return None
        got = [i for i in ids if i.startswith('book:')]
        if got and max(o[i]['pct'] for i in got) >= 40:
            return max(got, key=lambda i: o[i]['pct'])
        best = lambda m: max(g.check_odds(m, s, g.book_dc()) for s in ('Lore', 'Tech', 'Persuade'))
        two = sorted(g.standing(), key=lambda m: -best(m))[:2]
        if c not in two or best(c) < 40:
            return None
        cells, here = dict(B.stops(g.reach_of(c))), g.pos(c['Id'])
        far = B.reach(g.bd(), here, 40, g._bodies(c['Id']))
        by = [p for p in B.stops(far) if B.dist(p, at, 1, 2) <= 1]
        if not by:
            return None
        path = B.path_to(far, min(by, key=lambda p: (far[p][0], p)))
        ok = [p for p in path if p in cells]
        return 'move:%d,%d' % ok[-1] if ok and ok[-1] != here else None

    def m_end(self, ids, o):
        return None

    def play(self, limit=6000):
        g = self.g
        for _ in range(limit):
            st = g.state
            if st['Mode'] == 'end':
                if self.acts >= 3 and st['Party'] and g.can_go_east():
                    g.do('east')
                    self.note('ACT3 day%d $%d' % (st['Day'], g.wealth()))
                    continue
                if self.acts >= 4 and st['Party'] and g.can_go_north():
                    g.do('north')
                    self.note('ACT4 day%d $%d st%s' % (st['Day'], g.wealth(), st['Standing']))
                    continue
                break
            cmd = self.pick()
            before = (st['Mode'], st['Day'], (st['Fight'] or {}).get('Key'))
            f = st['Fight']
            hp = sum(max(0, c['Hp']['cur']) for c in st['Party'])
            mx = sum(c['Hp']['max'] for c in st['Party']) or 1
            down = st['Tally']['down']
            if st['Mode'] == 'fight' and self.start is None:
                self.start = (hp, down)
            pend = st['Pend']
            if st['Mode'] == 'card' and cmd.startswith('c:') and not st.get('After'):
                ch = st['Card']['Choices'][int(cmd[2:])]
                self.note('C %s/%s' % (st['Card']['Id'], cmd[2:]) + (' %s' % ch['Check'][0] if ch.get('Check') else ''))
            ev = g.do(cmd)
            self.n += 1
            st = g.state
            for e in ev:
                if e['t'] == 'die' and e.get('ok') is not None and pend is None:
                    self.checks[0] += 1
                if e['t'] == 'fight_end' and f:
                    left = sum(max(0, c['Hp']['cur']) for c in st['Party'])
                    row = {'key': before[2], 'res': e['result'], 'rounds': f['Round'], 'hp': left / mx, 'downs': st['Tally']['down'] - (self.start or (0, 0))[1], 'wx': st['Weather'], 'valve': f.get('Valve', '')}
                    self.fights.append(row)
                    self.start = None
                    self.note('F %(key)s %(res)s r%(rounds)d hp%(hp).2f dn%(downs)d wx-%(wx)s' % row)
            if st['Day'] != before[1]:
                self.note('D%d wx-%s hex%s $%d L%g %s' % (st['Day'], st['Weather'], tuple(st['Hex']), g.wealth(), st['Debt'], bill.status(st)))
        else:
            self.note('STUCK after %d' % limit)
        st = g.state
        self.done = st['Mode'] == 'end'
        way = next((x[4:] for x in st['Flags'] if x.startswith('way-')), '-')
        self.note('END %s way-%s day%d L%g st%s G%d dn%d lore%d %s' % ('ok' if self.done else 'NO', way, st['Day'], st['Debt'], st['Standing'], st['Tally']['grit'], st['Tally']['down'], len(st['Lore']), 'crates%d %s ' % (st['Crates'], next((x for x in st['Flags'] if x.startswith('core-')), 'nocore')) + 'pell' if g.flag('pell-well') else ('sold' if g.flag('crate-sold') else 'nobox')))
        return self
