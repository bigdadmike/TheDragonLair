"""fight3.py - the fight on squares. Ashfall's d20 fight (fight.py, rules.py) with a board under it.

Turn order is d20 + DEX, shown on the strip. Heroes who stand next to each other on the strip act in any order, then the
next foe goes. A turn is your squares and one action. What a square does to a roll is a named part of that roll, so the sum
on the log is the sum on the button.
"""
from ashfall import dice, fight, rng, rules, wear
from . import board as B
from .act2 import CRATE_HP
from .act3 import TANK_HP
from .common import ASH_COUGH, FOE_HIT, FOE_HP, M, REPAIR, TALK_DC, grown, loaded, opt, plus, worn_line


_BOARDS = {}
EMPTY_GUN = True                                            # out of ammo and nothing else in hand: Ashfall's Fists, not a turn with nothing in it
STRIKE2 = 5                                                 # Ashfall: a warden strikes twice from this level


class Fight3:
    # ---------------------------------------------------------------- set up
    def fight_note(self, key):
        F = M['Fights'][key]
        gone = self._gone(key)
        foes = [self._foe(k, s) for k, s in F['Foes'] if s not in gone]
        up = self.standing()
        return '%d of them, %d HP between them. %d of you, %d HP.%s' % (len(foes), sum(x['Hp'] for x in foes), len(up), sum(c['Hp']['cur'] for c in up), (' More of them come later.' if F.get('Waves') else '') + (' Some of them have gone home since last time.' if gone else ''))

    def _gone(self, key):
        """A set piece remembers: whoever you put down on the last try has gone home, and stays there."""
        if key == 'toll':
            return self.state.get('Gone', [])
        gone, F = self.state.get('GoneFrom', {}).get(key, []), M['Fights'][key]
        spots = [s for w in [F['Foes']] + list(F.get('Waves', {}).values()) for k, s in w if k not in ('keeper', 'governor')]
        spare = max(0, len(spots) - F.get('Least', 0))                      # there is always somebody left to fight
        return [s for s in spots if s in gone][:spare] if F.get('Least') else gone

    def _foe(self, key, spot):
        cast = M['Cast'][key]
        x = fight.foes_of({'Difficulty': 'normal'}, [(cast['Cid'], 1, cast['Name'])])[0]
        hp = max(1, int(round(x['Hp'] * cast.get('HpX', 1.0) * FOE_HP[self.state['Table']])))
        x.update(Key=key, Id=spot if not spot.isdigit() else 'foe' + spot, Name=cast['Name'], Hp=hp, Max=hp, Standee=cast['Standee'], Speed=cast['Speed'], Size=cast.get('Size', 1),
                 Range=cast.get('Range', 1), Arm=cast.get('Arm', ''))
        if cast.get('Wis') is not None:
            x['Wis'] = cast['Wis']
        return x

    def share_packs(self):
        """Before a fight: whoever leads does the shopping, so the ammo goes round to the people with guns, and nobody stands there without a Stim
        while somebody else carries three. (Played by hand, 0.4.0: 24 rounds in Sable's pack, and Bix punching a road boss.)"""
        up = self.living()
        guns = [c for c in up if any(n > 0 and (rules.item(k) or {}).get('Ammo') for k, n in c['Inventory'].items())]
        had = {c['Id']: c['Inventory'].get('Ammo', 0) for c in up}
        n = sum(had.values())
        if guns and n:
            for c in up:
                c['Inventory'].pop('Ammo', None)
            for i, c in enumerate(guns):
                k = n // len(guns) + (i < n % len(guns))
                if k:
                    c['Inventory']['Ammo'] = k
            if any(c['Inventory'].get('Ammo', 0) > had[c['Id']] for c in guns):
                self.log('The ammo goes round: %s.' % ', '.join('%s %d' % (c['Name'], c['Inventory'].get('Ammo', 0)) for c in guns))
        for c in up:
            rich = max(up, key=lambda x: x['Inventory'].get('Stim', 0))
            if not c['Inventory'].get('Stim') and rich['Inventory'].get('Stim', 0) > 1:
                rich['Inventory']['Stim'] -= 1
                c['Inventory']['Stim'] = 1
                self.log('%s hands %s a Stim.' % (rich['Name'], c['Name']))

    def start_fight(self, key, ambush, edge=''):
        st, F = self.state, M['Fights'][key]
        bd = M['Boards'][F['Board']]
        foes, pos, seen = [], {}, {}
        gone = self._gone(key)
        for k, spot in F['Foes']:
            if spot in gone or edge == 'nokeeper' and k == 'keeper' or edge == 'salted' and spot in ('w3', 'e3'):
                continue
            x = self._foe(k, spot)
            seen[x['Name']] = seen.get(x['Name'], 0) + 1
            foes.append(x)
            pos[x['Id']] = list(bd['Foes'][spot])
        for n, c in seen.items():
            if c > 1:
                for i, x in enumerate([x for x in foes if x['Name'] == n], 1):
                    x['Name'] = '%s %d' % (n, i)
        spots = bd['Ramp'] if ambush else bd['Party']
        up = self.living()
        self.share_packs()
        for c in up:
            c['Hp']['cur'] = max(1, c['Hp']['cur'])
            c.pop('Stable', None)
        order = sorted(up, key=lambda c: (-rules.armor_class(c)[0], any(a['Range'] > 5 for a in rules.attacks(c))))
        for c, p in zip(order, spots):
            pos[c['Id']] = list(p)
        st['Fight'] = {'Key': key, 'Board': F['Board'], 'Round': 1, 'Foes': foes, 'Order': [], 'Turn': 0, 'FleeOk': F.get('FleeOk', True), 'Talked': False, 'Status': 'on', 'Pos': pos,
                       'Run': [], 'Done': [], 'Active': '', 'Pool': {}, 'Acted': {}, 'Swapped': {}, 'Watch': {}, 'Ambush': bool(ambush), 'Init': {}, 'Totals': {}, 'Extra': {},
                       'Cut': edge == 'nowire', 'Crates': [{'N': i, 'Name': 'the long crate' if core else 'a crate', 'At': [x, y], 'Core': bool(core), 'Hp': CRATE_HP, 'Gone': False} for i, (x, y, core) in enumerate(bd.get('Crates', []))]}
        st['Fight']['Tanks'] = [{'N': i, 'At': list(p), 'Hp': TANK_HP, 'Gone': False} for i, p in enumerate(bd.get('Tanks', []))]
        self._open_hall(edge)
        if edge == 'winch':                                     # the hauler's winch brings the two nearest in by itself
            for k in sorted(st['Fight']['Crates'], key=lambda k: len(self.dry_square(k)))[:2]:
                k['At'] = list(self.dry_square(k)[-1])
        st['Fight']['From'] = (st['Card'] or {}).get('Id', '')               # whose card this fight came off
        st['Mode'], st['Card'], st['After'] = 'fight', None, None
        st['Tally']['fights'] += 1
        if not ambush:
            for who, ((x0, y0), (x1, y1)) in F.get('Watch', {}).items():
                if who not in pos:
                    continue
                x = fight.foe(st['Fight'], who)
                cells = [c for c in self.bd().cells() if x0 <= c[0] <= x1 and y0 <= c[1] <= y1 and self.bd().open(*c) and B.sees(self.bd(), tuple(pos[who]), c)]
                st['Fight']['Watch'][x['Id']] = [list(c) for c in cells]
        self.log('%s. %s' % (bd['Name'], bd['Text']))
        self._tell_hall()
        self.log('Weather on the board: %s. %s' % (M['Weather'][F.get('Sky') or st['Weather']]['Name'], 'You are under a roof here.' if bd.get('Roof') else M['Weather'][self.sky()]['Fight']))
        self.emit('mode', fight={'Key': key, 'Board': F['Board'], 'Pos': {k: list(v) for k, v in pos.items()}, 'Foes': [dict(x) for x in foes],
                                 'Hp': {c['Id']: [c['Hp']['cur'], c['Hp']['max']] for c in up}, 'Watch': dict(st['Fight']['Watch']), 'Crates': [dict(k) for k in st['Fight']['Crates']], 'Cut': st['Fight']['Cut'], 'Tanks': [dict(k) for k in st['Fight']['Tanks']], 'Allies': [dict(a) for a in st['Fight'].get('Allies', [])], 'Doors': list(st['Fight'].get('Doors', [])), 'Hiss': list(st['Fight'].get('Hiss', []))})
        self.ask({'Kind': 'init', 'Label': 'Initiative: d20 + DEX for everyone', 'Many': [c['Id'] for c in up], 'Then': ['init']})

    def bd(self, but=None):
        """The board as it stands: the printed squares, with any crate still in the open drawn over them. but: a crate to leave out."""
        f = self.state['Fight']
        rows = M['Boards'][f['Board']]['Rows']
        at = tuple(tuple(k['At']) for k in f.get('Crates', []) if not k['Gone'] and k is not but and rows[k['At'][1]][k['At'][0]] != 'r') + tuple(tuple(k['At']) for k in f.get('Tanks', []) if not k['Gone'])
        doors = tuple(sorted(tuple(c) for c in f.get('Doors', [])))              # a bulkhead is a pier that walks
        key = (f['Board'], at, doors)
        if key not in _BOARDS:
            if len(_BOARDS) > 400:
                _BOARDS.clear()
            _BOARDS[key] = B.Board([''.join('k' if (x, y) in at else 'P' if (x, y) in doors else ch for x, ch in enumerate(row)) for y, row in enumerate(rows)] if at or doors else rows)
        return _BOARDS[key]

    def sky(self):
        """The weather that matters on this board: none under the Hollow, and always rain at the canopy."""
        f = self.state['Fight']
        if f and M['Boards'][f['Board']].get('Roof'):
            return 'still'
        return (M['Fights'][f['Key']].get('Sky') if f else None) or self.state['Weather']

    def _on_init(self, faces):
        st, f = self.state, self.state['Fight']
        order = []
        link = sum(int(b.get('party_init', 0)) for p in self.living() for b in rules.bonuses(p))
        for c in self.living():
            face, note = faces[c['Id']], ''
            if rules.has(c, 'init_adv'):
                other = rng.randint(1, 20)
                face, note = max(face, other), ' (advantage %d,%d)' % (face, other)
            parts = rules.init_parts(c) + ([(link, 'mind link')] if link else [])
            t = dice.total(face, parts)
            order.append((t, 1, c['Id']))
            self.log(*dice.note('%s initiative: d20 %d%s %s = %d' % (c['Name'], face, note, dice.bonus_text(parts), t)))
        for x in f['Foes']:
            r = rng.randint(1, 20)
            order.append((r + x['Dex'], 0, x['Id']))
            self.log(*dice.note('%s initiative: d20 %d %+d DEX = %d' % (x['Name'], r, x['Dex'], r + x['Dex'])))
        order.sort(key=lambda o: (-o[0], -o[1]))
        f['Order'], f['Totals'], f['Turn'] = [o[2] for o in order], {o[2]: o[0] for o in order}, 0
        if f['Ambush']:
            self.log('They are all facing the wrong way: no foe acts in round 1.')
        self.emit('round', n=1)
        self._turn()

    # ---------------------------------------------------------------- whose turn
    def _turn(self):
        """From f['Turn'] on: run foes until some hero can act, or it is over."""
        st, f = self.state, self.state['Fight']
        for _ in range(400):
            if self._over():
                return
            if f['Turn'] >= len(f['Order']):
                f['Turn'] = 0
                f['Round'] += 1
                f['Aimed'] = {}
                self.emit('round', n=f['Round'])
                self.log('Round %d.' % f['Round'])
                self._rain_on_crates()
                self._round3()
                if self._over():                                # the steam, or a friend's rifle, can finish it between turns
                    return
                for c in self.living():
                    regen = sum(int(b.get('regen', 0)) for b in rules.bonuses(c))
                    if regen and fight.up(c) and c['Hp']['cur'] < c['Hp']['max']:
                        c['Hp']['cur'] = min(c['Hp']['max'], c['Hp']['cur'] + regen)
                        self.emit('hp', who=c['Id'], n=regen)
            who = f['Order'][f['Turn']]
            x = fight.foe(f, who)
            if x is not None:
                f['Turn'] += 1
                if x['Hp'] > 0 and not x['Status'].get('fled') and not (f['Ambush'] and f['Round'] == 1):
                    self._foe_acts(x)
                continue
            run = []
            i = f['Turn']
            while i < len(f['Order']) and self.hero(f['Order'][i]) is not None or (i < len(f['Order']) and fight.foe(f, f['Order'][i]) is None):
                c = self.hero(f['Order'][i])
                if c is not None and not c.get('Dead') and not c.get('Stable'):
                    run.append(c['Id'])
                i += 1
            f['Turn'] = i
            if not run:
                continue
            f['Run'], f['Done'] = run, []
            for ident in run:
                c = self.hero(ident)
                f['Pool'][ident] = self.squares(c)
                f['Acted'][ident] = f['Swapped'][ident] = f.setdefault('Extra', {})[ident] = False
                f['Watch'].pop(ident, None)
            self._activate(run[0])
            return

    def _activate(self, ident):
        f = self.state['Fight']
        f['Active'] = ident
        self.emit('turn', who=ident)
        c = self.hero(ident)
        if not fight.up(c) and self.state['Dice'] == 'app':
            self._death()

    def _next(self):
        """The active hero is finished: the next one in the run, or on down the strip."""
        f = self.state['Fight']
        if self._over():
            return
        left = [i for i in f['Run'] if i not in f['Done'] and not self.hero(i).get('Dead') and not self.hero(i).get('Stable')]
        if left:
            self._activate(left[0])
        else:
            f['Run'], f['Active'] = [], ''
            self._turn()

    def squares(self, c):
        n = rules.speed(c) // 5
        if self.sky() == 'ash' and c['Origin'] != 'machine':
            breath = [m['Id'] for m in self.living() if m['Origin'] != 'machine']
            if breath.index(c['Id']) >= self.state['Filters']:
                n -= ASH_COUGH
        return max(1, n)

    # ---------------------------------------------------------------- where everybody is
    def pos(self, ident):
        return tuple(self.state['Fight']['Pos'][ident])

    def size(self, ident):
        x = fight.foe(self.state['Fight'], ident)
        return x['Size'] if x else 1

    def foes_up(self):
        return fight.standing_foes(self.state['Fight'])

    def _bodies(self, but=None):
        f = self.state['Fight']
        out = []
        for c in self.living():
            if c['Id'] != but and c['Id'] in f['Pos'] and fight.up(c):
                out += B.body(self.pos(c['Id']))
        for x in self.foes_up():
            if x['Id'] != but:
                out += B.body(self.pos(x['Id']), x['Size'])
        out += [tuple(a['At']) for a in f.get('Allies', [])]
        return out + [tuple(k['At']) for k in f.get('Crates', []) if not k['Gone'] and self.bd().roofed(*k['At'])]

    def reach_of(self, c, dash=False):
        """{square: cost} for a hero, blue first; with dash the amber ones too."""
        f = self.state['Fight']
        steps = f['Pool'].get(c['Id'], 0) + (self.squares(c) if dash and not f['Acted'].get(c['Id']) else 0)
        mates = [p for m in self.standing() if m is not c for p in B.body(self.pos(m['Id']))]
        return B.reach(self.bd(), self.pos(c['Id']), steps, self._bodies(c['Id']), 1, mates)

    # ---------------------------------------------------------------- one honest number
    def _goggles(self, c):
        return (c.get('Form') or {}).get('Kit') == 'Goggles' or (c.get('Equipped') or {}).get('armor') == 'Hazard suit'

    def placing(self, a, b, sa, sb, ranged, friends):
        """What the board does to a roll from square a at a unit on square b: (hit parts, cover AC, flanked how)."""
        bd = self.bd()
        parts = []
        how = B.flanked(bd, a, b, friends, sa, sb)
        cov = 0 if how else B.cover(bd, a, b, sa, sb)[0]
        if how:
            parts.append((B.FLANK, 'flanked'))
        if ranged:
            d = max(bd.tier(*p) for p in B.body(a, sa)) - max(bd.tier(*p) for p in B.body(b, sb))
            if d:
                parts.append((B.HIGH if d > 0 else -B.HIGH, 'high ground' if d > 0 else 'uphill'))
        return parts, cov, how

    def attacks(self, c):
        """rules.attacks, and each power that hurts, as things to do to a foe."""
        out = [{'Key': str(i), 'Name': a['Name'], 'Dice': a['Dice'], 'Abil': a['Abil'], 'Range': int(a.get('Range') or 5), 'Item': a['Item'], 'Parts': a['Parts'], 'Mod': rules.amod(c, a['Abil'])} for i, a in enumerate(rules.attacks(c))]
        if EMPTY_GUN and not any(a['Range'] <= 5 for a in out) and c['Inventory'].get('Ammo', 0) <= 0 and any((rules.item(a['Item']) or {}).get('Ammo') for a in out if a['Item']):
            out.append({'Key': 'fists', 'Name': 'Fists', 'Dice': '1d2', 'Abil': 'STR', 'Range': 5, 'Item': '', 'Mod': rules.amod(c, 'STR'),       # Ashfall's, for whoever has nothing else: an empty gun is nothing
                        'Parts': [(rules.amod(c, 'STR'), 'STR'), (rules.prof(c['Level']), 'proficiency')]})
        for p in rules.powers(c):
            if p.get('Dice') and not p.get('Heal'):
                q = {'Key': p['Name'], 'Name': p['Name'], 'Dice': p['Dice'], 'Abil': p['Abil'], 'Range': int(p.get('Range') or 30), 'Item': '', 'Mod': 0, 'Power': p, 'Left': p['Left'], 'Save': p.get('Save'),
                     'Parts': [(rules.amod(c, p['Abil']), p['Abil'])] + ([] if p.get('NoProf') else [(rules.prof(c['Level']), 'proficiency')])}
                out.append(q)
        for a in out:                                        # the longer you have done this, the harder it lands
            a['Mod'] += grown(c)
        return out

    def odds(self, c, a, x, frm=None, watch=False):
        """Everything on the button: {'pct', 'need', 'parts', 'ac', 'cover', 'flank', 'why'}. why: the reason it cannot be done."""
        f = self.state['Fight']
        p, q = tuple(frm or self.pos(c['Id'])), self.pos(x['Id'])
        d = B.dist(p, q, 1, x['Size'])
        rng_sq = max(1, a['Range'] // 5)
        ranged = a['Range'] > 5
        out = {'dist': d, 'why': '', 'ranged': ranged}
        if d > rng_sq:
            out['why'] = '%s is %d squares away; %s reaches %d.' % (x['Name'], d, a['Name'], rng_sq)
        elif ranged and not B.sees_unit(self.bd(), p, q, 1, x['Size']):
            out['why'] = 'A wall is in the way.'
        elif a.get('Power') and a['Left'] <= 0:
            out['why'] = '%s is spent until you rest.' % a['Name']
        elif a['Item'] and (rules.item(a['Item']) or {}).get('Ammo') and c['Inventory'].get('Ammo', 0) <= 0:
            out['why'] = 'Out of ammo.'
        mates = [(self.pos(m['Id']), 1) for m in self.standing() if m is not c]
        where, cov, how = self.placing(p, q, 1, x['Size'], ranged, mates)
        if a.get('Save'):
            dc = 8 + rules.prof(c['Level']) + rules.amod(c, a['Power']['Abil'])
            save = [(int(x['Wis']), 'nerve')]
            out.update(pct=100 - dice.odds(save, dc), need=dc, parts=save, ac=dc, cover=0, flank='', save=True)
            return out
        parts = [tuple(z) for z in a['Parts']] + where
        if ranged and self.sky() == 'dust' and d > B.DUST_FAR:
            parts.append((B.DUST_HIT // 2 if self._goggles(c) else B.DUST_HIT, 'dust'))
        if watch:
            parts.append((B.WATCH, 'held shot'))
        ac = x['Ac'] + cov
        out.update(pct=dice.odds_adv(parts, ac, 0), need=max(2, min(20, ac - plus(parts))), parts=parts, ac=ac, cover=cov, flank=how)
        return out

    def foe_odds(self, x, c, frm=None, watch=False):
        p, q = tuple(frm or self.pos(x['Id'])), self.pos(c['Id'])
        d = B.dist(p, q, x['Size'], 1)
        ranged = x['Range'] > 1
        out = {'dist': d, 'why': ''}
        if d > x['Range'] or (ranged and not B.sees_unit(self.bd(), p, q, x['Size'], 1)):
            out['why'] = 'no line'
        mates = [(self.pos(m['Id']), m['Size']) for m in self.foes_up() if m is not x]
        where, cov, how = self.placing(p, q, x['Size'], 1, ranged, mates)
        if self.sky() == 'ash' and d >= B.ASH_FAR and not how:
            cov = max(cov, B.HALF)
        parts = [(x['Atk'], 'attack')] + where
        if FOE_HIT[self.state['Table']]:
            parts.append((FOE_HIT[self.state['Table']], self.state['Table']))
        if ranged and self.sky() == 'dust' and d > B.DUST_FAR:
            parts.append((B.DUST_HIT, 'dust'))
        if x['Status'].get('jabbed'):
            parts.append((-int(x['Status']['jabbed']), 'mind-jab'))
        if watch:
            parts.append((B.WATCH, 'held shot'))
        ac = rules.armor_class(c)[0] + cov
        out.update(pct=dice.odds_adv(parts, ac, -1 if x['Status'].get('shaken') else 0), parts=parts, ac=ac, cover=cov, flank=how)
        return out

    def watchers(self, cell, foes=True):
        """Who has a held shot on this square."""
        f = self.state['Fight']
        out = []
        for who, cells in f['Watch'].items():
            is_foe = fight.foe(f, who) is not None
            if is_foe == foes and list(cell) in cells:
                out.append(who)
        return out

    def look_at(self, cell):
        """Hovering a square: what it costs, what it gives, who watches it, and who could be hit from there."""
        f = self.state['Fight']
        c = self.hero(f['Active'])
        if c is None or not fight.up(c):
            return None
        cell = tuple(cell)
        blue, amber = B.stops(self.reach_of(c)), B.stops(self.reach_of(c, True))
        if cell not in amber or cell == self.pos(c['Id']):
            return None
        path = B.path_to(self.reach_of(c, cell not in blue), cell)
        seen = []
        for p in path[1:]:
            for w in self.watchers(p):
                if w not in seen:
                    seen.append(w)
        hits = []
        for x in [] if f['Acted'].get(c['Id']) or cell not in blue else self.foes_up():          # a dash is the action: nothing left to hit with
            got = [(o['pct'], a['Name']) for a in self.attacks(c) for o in [self.odds(c, a, x, cell)] if not o['why']]
            if got:
                hits.append((x['Id'],) + max(got))
        return {'cost': amber[cell], 'dash': cell not in blue, 'path': path, 'watched': seen, 'hits': hits, 'cover': B.best_cover(self.bd(), cell), 'high': self.bd().tier(*cell), 'roof': self.bd().roofed(*cell)}

    def step_up(self, c, ident):
        """The nearest good square to hit this foe from: (square, cost, odds, weapon), or None. Dry and unwatched ones first."""
        x = next((x for x in self.foes_up() if x['Id'] == ident), None)
        f = self.state['Fight']
        if x is None or f['Acted'].get(c['Id']) or not fight.up(c):
            return None
        rch, best = self.reach_of(c), None
        for cell, cost in B.stops(rch).items():
            if cell == self.pos(c['Id']) or self.bd().at(*cell) == 'w' and not f.get('Cut'):
                continue
            got = [(o['pct'], a['Name']) for a in self.attacks(c) for o in [self.odds(c, a, x, cell)] if not o['why']]
            if not got:
                continue
            pct, name = max(got)
            path = B.path_to(rch, cell)
            eyes = sum(1 for p in path[1:] for w in self.watchers(p))
            wire = 0 if f.get('Cut') else sum(1 for p in path if self.bd().at(*p) == 'w')
            v = pct - 2 * cost - 25 * bool(eyes) - 40 * wire - (8 if self.sky() == 'acid' and not self.bd().roofed(*cell) else 0) + B.best_cover(self.bd(), cell)
            if best is None or v > best[0]:
                best = (v, cell, cost, pct, name)
        return best and best[1:]

    def step_beside(self, c, ident):
        """The nearest square within arm's reach of a friend: (square, cost), or None. Dry and unwatched ones first."""
        if ident not in self.state['Fight']['Pos'] or not self._touch(c, self.hero(ident)):
            return None
        return self._step_where(c, lambda cell: B.dist(cell, self.pos(ident)) <= 1)

    def things_to_reach(self):
        """[(its name, what is done there, a test: is this square beside it?)]: the wheel in the crater, the console in the hall."""
        return []

    def _step_where(self, c, good):
        f = self.state['Fight']
        if not fight.up(c):
            return None
        rch, best = self.reach_of(c), None
        for cell, cost in B.stops(rch).items():
            if not good(cell) or self.bd().at(*cell) == 'w' and not f.get('Cut'):
                continue
            path = B.path_to(rch, cell)
            v = cost + 12 * any(self.watchers(p) for p in path[1:]) + 3 * bool(self.sky() == 'acid' and not self.bd().roofed(*cell)) + (0 if f.get('Cut') else 20 * any(self.bd().at(*p) == 'w' for p in path))
            if best is None or (v, cell) < best:
                best = (v, cell)
                n = cost
        return best and (best[1], n)

    def walks(self, c, group):
        """The friends an item or a power would help if somebody walked over first: [option]. The worst off first. (Hand play, 0.4.3: a Stim in Bix's hand,
        Juniper on the floor four squares away, and the button said Not now.)"""
        far = {}
        for o in self.options():
            if o['group'] == group and o['id'].split(':')[0] in ('item', 'heal') and o['why'].endswith("is out of arm's reach."):
                far.setdefault(o['id'].split(':')[2], []).append(o['id'].split(':')[1])
        out = []
        for i in sorted(far, key=lambda i: self.hero(i)['Hp']['cur'] / self.hero(i)['Hp']['max']):
            s = self.step_beside(c, i)
            if s:
                m = self.hero(i)
                out.append(opt('move:%d,%d' % s[0], 'Walk up to %s: %d square%s (%s)' % (m['Name'], s[1], '' if s[1] == 1 else 's', ' or '.join(far[i])),
                               '%s has HP %d of %d. Your action is still yours.' % (m['Name'], max(0, m['Hp']['cur']), m['Hp']['max'])))
        if group == 'Skill' and not self.state['Fight']['Acted'].get(c['Id']):
            for name, what, good in self.things_to_reach():
                s = None if good(self.pos(c['Id'])) else self._step_where(c, good)
                if s:
                    out.append(opt('move:%d,%d' % s[0], 'Walk up to %s: %d square%s' % (name, s[1], '' if s[1] == 1 else 's'), what + ' Your action is still yours.'))
        return out

    # ---------------------------------------------------------------- the bar
    def _page_fight(self):
        st, f = self.state, self.state['Fight']
        c = self.hero(f['Active'])
        b = M['Boards'][f['Board']]
        t = b['Text'] if c is None else self.unit_line(c)
        if c is not None and not fight.up(c):
            t = '%s is down. A d20: 10 or better holds on. Three and three.' % c['Name']
        return {'title': '%s, round %d' % (b['Name'], f['Round']), 'text': t, 'who': ''}

    def unit_line(self, c):
        ac, how = rules.armor_class(c)
        f = self.state['Fight']
        w = (c.get('Equipped') or {}).get('weapon', 'bare hands')
        if (rules.item(w) or {}).get('Ammo'):
            n = c['Inventory'].get('Ammo', 0)
            w += ' (%s)' % ('%d ammo' % n if n else 'empty')
        return '%s: HP %d of %d, AC %d, Grit %d. %d square%s left. %s in hand%s.' % (c['Name'], c['Hp']['cur'], c['Hp']['max'], ac, self.grit(c), f['Pool'].get(c['Id'], 0), '' if f['Pool'].get(c['Id']) == 1 else 's',
                                                                              w, ', action used' if f['Acted'].get(c['Id']) else '')

    def _opt_fight(self):
        st, f = self.state, self.state['Fight']
        c = self.hero(f['Active'])
        if c is None:
            return []
        out = []
        for i in f['Run']:
            m = self.hero(i)
            if i != f['Active'] and i not in f['Done'] and not m.get('Dead') and not m.get('Stable'):
                out.append(opt('pick:' + i, '%s first' % m['Name'], 'Your side acts in any order until the next foe.', group='Pick'))
        if not fight.up(c):
            return [opt('death', 'Death save', '10 or better is a success. A natural 20 is back up.', pct=55, group='Fight')] + out
        used = f['Acted'][c['Id']]
        spent = '%s has already acted this turn.' % c['Name'] if used else ''
        struck = spent
        if f.get('Extra', {}).get(c['Id']) and not used:
            spent = '%s has one more strike this turn, and only a strike.' % c['Name']
        for a in self.attacks(c):
            for x in self.foes_up():
                o = self.odds(c, a, x)
                sums = '%s against %s %d' % (dice.bonus_text(o['parts']) or '+0', 'DC' if o.get('save') else 'AC', o['ac'])
                tip = ('It fails its save %d%% of the time (half if it saves). %s, %s. %d left.' % (o['pct'], a['Dice'], sums, a['Left'])) if o.get('save') else 'd20 %s: %d or better. %s%s.' % (sums, o['need'], a['Dice'], ' %+d' % a['Mod'] if a['Mod'] else '')
                if o['flank']:
                    tip += ' Flanked %s: its cover is worth nothing.' % o['flank']
                elif o['cover']:
                    tip += ' %s cover, +%d AC.' % ('Full' if o['cover'] == B.FULL else 'Half', o['cover'])
                out.append(opt('%s:%s:%s' % ('pow' if a.get('Power') else 'atk', a['Key'], x['Id']), '%s with %s' % (x['Name'], a['Name']), tip, (spent if a.get('Power') else struck) or o['why'], o['pct'], 'Skill' if a.get('Power') else 'Fight'))
        for p in rules.powers(c):
            if p.get('Heal'):
                for m in self.living():
                    why = spent or ('' if p['Left'] > 0 else 'Spent until you rest.') or ('' if m['Hp']['cur'] < m['Hp']['max'] else '%s is not hurt.' % m['Name']) or self._touch(c, m)
                    out.append(opt('heal:%s:%s' % (p['Name'], m['Id']), '%s on %s' % (p['Name'], m['Name']), 'Heals %s %+d. %d left.' % (p['Heal'], rules.amod(c, p['Abil']), p['Left']), why, group='Skill'))
            elif not p.get('Dice'):
                near = self._near(c)
                dc = 8 + rules.prof(c['Level']) + rules.amod(c, p['Abil'])
                out.append(opt('area:' + p['Name'], p['Name'], '%s Foes in 6 squares: %d. They save against DC %d. %d left.' % (p.get('Text', ''), len(near), dc, p['Left']),
                               spent or ('' if p['Left'] > 0 else 'Spent until you rest.') or ('' if near else 'No foe is within 6 squares.'), group='Skill'))
        if c['Role'] == 'warden':
            out.append(opt('wind', 'Second Wind', 'Heal 1d10 + %d. Once a rest.' % c['Level'], spent or ('Used until you rest.' if c.get('WindUsed') else ('Not hurt.' if c['Hp']['cur'] >= c['Hp']['max'] else '')), group='Skill'))
        for it in sorted(k for k, q in c['Inventory'].items() if q > 0 and (rules.item(k) or {}).get('Kind') == 'heal'):
            for m in self.living():
                why = spent or ('A machine needs Tech, not medicine.' if m['Origin'] == 'machine' else '') or ('' if m['Hp']['cur'] < m['Hp']['max'] else '%s is not hurt.' % m['Name']) or self._touch(c, m)
                out.append(opt('item:%s:%s' % (it, m['Id']), '%s on %s' % (it, m['Name']), 'Heals %s. You have %d.' % (rules.item(it)['Heal'], c['Inventory'][it]), why, group='Item'))
        if self.scrap():                                              # a machine is mended, not healed (0.4.5; the numbers are Ashfall 1.9.68's)
            for m in [m for m in self.living() if m['Origin'] == 'machine']:
                why = spent or ('' if m['Hp']['cur'] < m['Hp']['max'] else '%s is not hurt.' % m['Name']) or ('' if self.scrap() >= wear.SCRAP else 'It takes %d scrap.' % wear.SCRAP) or self._touch(c, m)
                out.append(opt('item:repair:' + m['Id'], 'Repair %s' % (m['Name'] if m is not c else 'yourself'), 'Two scrap and Tech: %s HP back. You have %d scrap between you.' % (REPAIR.replace('+', ' +'), self.scrap()), why, self.check_odds(c, 'Tech', wear.STANDARD), 'Item'))
        out += self._haul_opts(c, spent) + self._valve_opts(c, spent)
        held = (c.get('Equipped') or {}).get('weapon')
        for it in sorted(k for k, q in c['Inventory'].items() if q > 0 and (rules.item(k) or {}).get('Kind') == 'weapon' and k != held):
            x = rules.item(it)
            out.append(opt('swap:' + it, 'Take up the %s' % it, '%s %s%s. Free, once a turn.' % (x['Dice'], x['Abil'], ', range %d squares' % (x['Range'] // 5) if x.get('Range') else ', arm\'s length'),
                           'Already changed hands this turn.' if f['Swapped'][c['Id']] else '', group='Item'))
        shot = self._best_shot(c)
        out.append(opt('watch', 'Overwatch', 'Hold your shot. The first foe to move where you can see it takes it, at %d to hit.' % B.WATCH, spent or ('' if shot else 'Out of ammo.' if (rules.item(held or '') or {}).get('Ammo') and c['Inventory'].get('Ammo', 0) <= 0 else '%s has nothing that shoots.' % c['Name']), group='Watch'))
        out.append(opt('dash', 'Dash: +%d squares' % self.squares(c), 'Your action, for more ground.', spent, group='Move'))
        if c['Role'] == 'speaker':
            lead = self._leader()
            why = spent or ('You have said your piece.' if f['Talked'] else '') or ('' if lead else 'Nobody left here talks.')
            pct, tip = None, 'Once a fight.'
            if lead:
                dc = self.dc(TALK_DC + lead['Wis'] + 2 * len(self.foes_up()))
                ps, adv = self.check_parts(c, 'Persuade')
                pct = dice.odds_adv(ps, dc, adv)
                tip = 'Persuade %s against DC %d: 10, %s\'s nerve, and 2 for each foe standing. Once a fight.' % (dice.bonus_text(ps), dc, lead['Name'])
            out.append(opt('talk', 'Talk them down', tip, why, pct, 'Talk'))
        slow = min(self.standing(), key=lambda m: rules.amod(m, 'DEX'))
        out.append(opt('flee', 'Run for it', 'Everyone goes, or nobody does: %s rolls DEX against DC %d.' % (slow['Name'], self.dc(12)), spent or ('' if f['FleeOk'] else 'There is nowhere to run.'), self.check_odds(slow, 'DEX', 12), 'Talk'))
        out.append(opt('end', 'End %s\'s turn' % c['Name'], 'Squares and actions do not carry over.' + (' Open ground burns tonight: 1d4 acid.' if self.sky() == 'acid' and not self._dry(c['Id']) else ''), group='End'))
        return out

    def _touch(self, c, m):
        return '' if B.dist(self.pos(c['Id']), self.pos(m['Id'])) <= 1 else '%s is out of arm\'s reach.' % m['Name']

    def _near(self, c):
        return [x for x in self.foes_up() if B.dist(self.pos(c['Id']), self.pos(x['Id']), 1, x['Size']) <= 6]

    def _best_shot(self, c):
        got = [a for a in self.attacks(c) if a['Range'] > 5 and not a.get('Power') and not ((rules.item(a['Item']) or {}).get('Ammo') and c['Inventory'].get('Ammo', 0) <= 0)]
        return max(got, key=lambda a: fight.dice_average(a['Dice']) + a['Mod']) if got else None

    def _leader(self):
        who = [x for x in self.foes_up() if 'Wis' in rules.get('Creatures', x['Cid']) or M['Cast'].get(x.get('Key'), {}).get('Wis') is not None]
        return max(who, key=lambda x: x['Max']) if who else None

    # ---------------------------------------------------------------- doing it
    def _do_fight(self, verb, rest):
        st, f = self.state, self.state['Fight']
        c = self.hero(f['Active'])
        me = c['Id']
        if verb == 'pick':
            return self._activate(rest)
        if verb == 'death':
            return self._death()
        if verb == 'go' or verb == 'move':
            return self._walk_to(c, tuple(int(v) for v in rest.split(',')))
        if verb == 'end':
            return self._end_turn(c)
        if verb == 'dash':
            f['Acted'][me] = True
            f['Pool'][me] += self.squares(c)
            self.log('%s runs.' % c['Name'])
            return None
        if verb == 'swap':
            f['Swapped'][me] = True
            c['Equipped']['weapon'] = rest
            self.log('%s takes up the %s.' % (c['Name'], rest))
            return None
        if verb in ('atk', 'pow'):
            key, _, tid = rest.rpartition(':')
            a = next(a for a in self.attacks(c) if a['Key'] == key)
            x = fight.foe(f, tid)
            if f['Acted'][me] or x is None or x['Hp'] <= 0:
                return self.log('Not now.')
            o = self.odds(c, a, x)
            if o['why']:
                return self.log(o['why'])
            if c['Role'] == 'warden' and c['Level'] >= STRIKE2 and not a.get('Power') and not f['Extra'].get(me):
                f['Extra'][me] = True
            else:
                f['Acted'][me] = True
            return self._strike(c, a, x, o)
        if verb == 'heal':
            name, _, tid = rest.rpartition(':')
            p = next(p for p in rules.powers(c) if p['Name'] == name)
            c.setdefault('Uses', {})[name] = p['Left'] - 1
            h, shown = rules.roll_dice(p['Heal'])
            m = rules.amod(c, p['Abil'])
            f['Acted'][me] = True
            return self._mend(self.hero(tid), max(1, h + m), '%s: %s %+d' % (name, shown, m))
        if verb == 'item':
            it, _, tid = rest.rpartition(':')
            o = next((o for o in self._opt_fight() if o['id'] == 'item:' + rest), None)
            if o is None or o['why']:
                return self.log(o['why'] if o else 'Not now.')
            if it == 'repair':
                wear._pay_scrap(self.state)
                f['Acted'][me] = True
                return self.ask_check(c, 'Tech', wear.STANDARD, 'repairing %s' % ('the damage' if tid == me else self.hero(tid)['Name']), ['repair', tid])
            h, shown = rules.roll_dice(rules.item(it)['Heal'])
            c['Inventory'][it] -= 1
            if c['Inventory'][it] <= 0:
                del c['Inventory'][it]
            f['Acted'][me] = True
            return self._mend(self.hero(tid), h, '%s: %s' % (it, shown))
        if verb == 'wind':
            c['WindUsed'], f['Acted'][me] = True, True
            h, shown = rules.roll_dice('1d10')
            return self._mend(c, h + c['Level'], 'Second Wind: %s + %d' % (shown, c['Level']))
        if verb == 'haul':
            return self._haul(c, rest)
        if verb == 'valve':
            return self._valve(c, rest)
        if verb == 'book':
            return self._book(c, rest)
        if verb == 'out':
            f['Status'] = 'fled'
            self.log('Up and over, with the brass heart in the middle of you.')
            return self._over()
        if verb == 'area':
            return self._area(c, next(p for p in rules.powers(c) if p['Name'] == rest))
        if verb == 'watch':
            a = self._best_shot(c)
            bd, p = self.bd(), self.pos(me)
            f['Watch'][me] = [list(q) for q in bd.cells() if bd.open(*q) and q != p and B.dist(p, q) <= a['Range'] // 5 and B.sees(bd, p, q)]
            f['Acted'][me] = True
            self.log('%s holds the shot and waits for something to move.' % c['Name'])
            self.emit('watch', who=me)
            return self._end_turn(c)
        if verb == 'talk':
            f['Talked'], f['Acted'][me] = True, True
            lead = self._leader()
            ps, adv = self.check_parts(c, 'Persuade')
            return self.ask({'Kind': 'check', 'Who': me, 'Label': '%s talks to %s' % (c['Name'], lead['Name']), 'Parts': ps, 'Adv': adv, 'Stage': True,
                             'Dc': self.dc(TALK_DC + lead['Wis'] + 2 * len(self.foes_up())), 'Then': ['talk', lead['Name']]})
        if verb == 'flee':
            f['Acted'][me] = True
            slow = min(self.standing(), key=lambda m: rules.amod(m, 'DEX'))
            return self.ask_check(slow, 'DEX', 12, 'the party runs', ['flee', slow['Name']])

    def _on_talk(self, lead, ok, **k):
        f = self.state['Fight']
        if ok:
            f['Status'] = 'talked'
            self.log('%s lowers the weapon. "Fine. Walk on."' % lead)
            return self._over()
        self.log('%s laughs. "Nice try."' % lead)

    def _on_flee(self, slow, ok, **k):
        f = self.state['Fight']
        if ok:
            f['Status'] = 'fled'
            self.log('You break away and run until the shouting stops.')
            return self._over()
        self.log('%s stumbles, and nobody leaves without them.' % slow)

    def _mend(self, m, n, how):
        was = fight.up(m)
        self.log(*fight._heal(m, n, how))
        m.pop('Stable', None)
        self.emit('hp', who=m['Id'], n=n)
        if not was and fight.up(m):
            self._get_up(m)

    def scrap(self):
        return wear.scrap_of(self.state)

    def _on_repair(self, tid, ok, **k):
        if not ok:
            return self.log('It does not take. Two scrap gone, and the dents stay.')
        h, shown = rules.roll_dice(REPAIR)
        self._mend(self.hero(tid), h, 'Repair: %s' % shown)

    def _get_up(self, c):
        """Whoever gets up where somebody else is standing by now gets up beside them (NetRunner, on 0.3.0): one square, one piece."""
        at, taken = self.pos(c['Id']), set(self._bodies(c['Id']))
        if at not in taken:
            return
        bd = self.bd()
        free = [p for p in bd.cells() if bd.open(*p) and p not in taken]
        to = min(free, key=lambda p: (B.dist(p, at), abs(bd.tier(*p) - bd.tier(*at)), self.bad_floor(c['Id'], p), p))
        self.state['Fight']['Pos'][c['Id']] = list(to)
        self.log('%s rolls clear and gets up beside them.' % c['Name'])
        self.emit('step', who=c['Id'], to=list(to))

    def _area(self, c, p):
        f = self.state['Fight']
        f['Acted'][c['Id']] = True
        c.setdefault('Uses', {})[p['Name']] = p['Left'] - 1
        dc = 8 + rules.prof(c['Level']) + rules.amod(c, p['Abil'])
        self.log('%s: %s' % (c['Name'], p['Name']))
        for x in self._near(c):
            parts = [(int(x['Wis']), 'nerve')]
            if p.get('Save') == 'DEX':
                parts = [(int(x['Dex']), 'DEX')]
                cov = B.cover(self.bd(), self.pos(c['Id']), self.pos(x['Id']), 1, x['Size'])[0]
                if cov:
                    parts.append((cov, 'cover'))
            r = rng.randint(1, 20)
            saved = dice.passed(r, parts, dc)
            self.log(*dice.check_lines('%s resists %s' % (x['Name'], p['Name']), r, parts, dc, win='RESISTS', lose='AFFECTED'))
            if not saved:
                x['Status']['shaken'] = 1
        self.emit('area', who=c['Id'], name=p['Name'])

    def _strike(self, c, a, x, o):
        """One attack or one hurting power, on its way to a die."""
        f = self.state['Fight']
        if a['Item']:
            self._use(c, a['Item'])
        if a.get('Power'):
            p = a['Power']
            if p.get('Psi'):
                c['Psi'] = max(0, int(c.get('Psi', 0)) - int(p['Psi']))
            else:
                c.setdefault('Uses', {})[p['Name']] = p['Left'] - 1
            if a.get('Save'):
                r = rng.randint(1, 20)
                saved = dice.passed(r, o['parts'], o['need'])
                self.log(*dice.check_lines('%s saves against %s' % (x['Name'], a['Name']), r, o['parts'], o['need'], win='HALF', lose='FULL'))
                return self._ask_damage(c, a, x, False, saved)
        self.ask({'Kind': 'attack', 'Who': c['Id'], 'Label': '%s attacks %s with %s' % (c['Name'], x['Name'], a['Name']), 'Parts': o['parts'], 'Dc': o['ac'], 'Against': 'AC', 'Then': ['hit', c['Id'], a['Key'], x['Id']]})

    def _on_hit(self, me, key, tid, ok, face, **k):
        c, x = self.hero(me), fight.foe(self.state['Fight'], tid)
        a = next(a for a in self.attacks(c) if a['Key'] == key)
        it = rules.item(a['Item']) or {} if a['Item'] else {}
        if it.get('Ammo'):
            c['Inventory']['Ammo'] = max(0, c['Inventory'].get('Ammo', 0) - 1)
        if it.get('Charges'):
            left = c.setdefault('Charges', {}).get(a['Item'], it['Charges']) - 1
            c['Charges'][a['Item']] = max(0, left)
            if left <= 0:
                self.log('The %s whines and goes dark: out of charge.' % a['Item'])
        if face == 1 and self.sky() == 'ash' and a['Item'] and rng.randint(1, wear.DROP_IN) == 1 and wear.cond(c, a['Item']) != 'BROKEN':
            wear._set(c, a['Item'], wear.STEPS[wear.STEPS.index(wear.cond(c, a['Item'])) + 1])
            self.log('Ash in the works: the %s is %s.' % (a['Item'], wear.cond(c, a['Item']).lower()))
        if not ok:
            self.emit('attack', who=me, target=tid, hit=False, n=0, crit=False, face=face, ranged=a['Range'] > 5)
            return
        self._ask_damage(c, a, x, face == 20, False)

    def _ask_damage(self, c, a, x, crit, half):
        n, d = 0, 0
        for part in str(a['Dice']).replace('-', '+-').split('+'):
            if 'd' in part:
                k, s = part.split('d')
                n += int(k or 1) * (2 if crit else 1)
                d += int(k or 1) * int(s) * (2 if crit else 1)
        p = {'Kind': 'damage', 'Who': c['Id'], 'Label': '%s damage%s%s' % (a['Name'], ', critical: twice the dice' if crit else '', ', and %d %s' % (abs(a['Mod']), 'more' if a['Mod'] > 0 else 'less') if a['Mod'] else ''), 'Expr': a['Dice'] if not crit else '%s twice' % a['Dice'], 'Dice': a['Dice'], 'Crit': crit, 'Lo': n, 'Hi': d,
             'Phase': 'throw', 'Then': ['dmg', c['Id'], a['Key'], x['Id'], crit, half], 'Die': d}
        self.state['Pend'] = p
        if self.state['Dice'] == 'app':
            self._damage_in(None)

    def _damage_in(self, face):
        p = self.state['Pend']
        self.state['Pend'] = None
        if face is None:
            n, shown = fight._damage(p['Dice'], p['Crit'])
        else:
            n, shown = int(face), 'your dice, %d' % int(face)
        self._then(p['Then'], n=n, shown=shown)

    def _on_dmg(self, me, key, tid, crit, half, n, shown):
        c, x = self.hero(me), fight.foe(self.state['Fight'], tid)
        a = next(a for a in self.attacks(c) if a['Key'] == key)
        n = max(1, n + a['Mod']) // 2 if half else max(1, n + a['Mod'])
        x['Hp'] -= n
        self._sting(x, c)
        self.log('%s%s: %s%s%s = %d. %s %s.' % ('Critical. ' if crit else '', a['Name'], shown, ' %+d' % a['Mod'] if a['Mod'] else '', ', half' if half else '', n, x['Name'], 'goes down' if x['Hp'] <= 0 else 'has %d of %d HP' % (x['Hp'], x['Max'])))
        if a.get('Power') and a['Power'].get('Jab') and x['Hp'] > 0:
            x['Status']['jabbed'] = int(a['Power']['Jab'])
            self.log('%s reels: -%d on its next attack.' % (x['Name'], int(a['Power']['Jab'])))
        self.emit('attack', who=me, target=tid, hit=True, n=n, crit=crit, ranged=a['Range'] > 5)
        if x['Hp'] <= 0:
            self._tip(x)
        self._over()

    def _sting(self, x, c):
        """Who hurt this foe last. It would rather have that one."""
        self.state['Fight'].setdefault('Sore', {})[x['Id']] = c['Id']

    def _tip(self, x):
        self.state['Fight']['Watch'].pop(x['Id'], None)
        self.emit('down', who=x['Id'])

    # ---------------------------------------------------------------- moving, and being watched
    def _walk_to(self, c, goal):
        f = self.state['Fight']
        me = c['Id']
        blue = self.reach_of(c)
        far = self.reach_of(c, True)
        if goal not in B.stops(far):
            return self.log('%s cannot get there this turn.' % c['Name'])
        use = blue
        if goal not in B.stops(blue):
            use = far
            f['Acted'][me] = True
            f['Pool'][me] += self.squares(c)
            self.log('%s dashes.' % c['Name'])
        path = B.path_to(use, goal)
        for a, b in zip(path, path[1:]):
            f['Pool'][me] -= B.step_cost(self.bd(), a, b)
            f['Pos'][me] = list(b)
            self.emit('step', who=me, to=list(b))
            if self._wire(me, b) and not fight.up(c):
                if not self._over():
                    self._end_turn(c)
                return
            for w in self.watchers(b):
                x = fight.foe(f, w)
                if x['Hp'] <= 0:
                    continue
                f['Watch'].pop(w)
                self.log('%s crosses watched ground.' % c['Name'])
                self._foe_attack(x, c, watch=True)
                if self._over() or not fight.up(c):
                    if f is self.state['Fight'] and not fight.up(c):
                        self._end_turn(c)
                    return

    def _dry(self, ident):
        bd = self.bd()
        c = self.hero(ident)
        if c is not None and (c.get('Equipped') or {}).get('armor') == 'Hazard suit':
            return True
        return all(bd.roofed(*p) for p in B.body(self.pos(ident), self.size(ident)))

    def _burn(self, u, hero):
        """Acid rain on an open square, at the end of a turn."""
        if self.sky() != 'acid' or self._dry(u['Id']):
            return self._floor(u, hero)
        d, shown = rules.roll_dice('1d4')
        if hero:
            u['Hp']['cur'] = max(0, u['Hp']['cur'] - d)
            self.log('The rain burns %s: %d. HP %d.' % (u['Name'], d, u['Hp']['cur']))
        else:
            u['Hp'] -= d
            self.log('The rain burns %s: %d.' % (u['Name'], d))
        self.emit('hp', who=u['Id'], n=-d)
        if hero and u['Hp']['cur'] <= 0:
            self._drop(u)
        elif not hero and u['Hp'] <= 0:
            self._tip(u)

    def _end_turn(self, c):
        f = self.state['Fight']
        if fight.up(c):
            self._burn(c, True)
        f['Done'].append(c['Id'])
        self._next()

    def _drop(self, c):
        c['Hp']['cur'] = 0
        c['DeathSaves'] = {'s': 0, 'f': 0}
        c.pop('Stable', None)
        self.state['Tally']['down'] += 1
        self.state['Fight']['Watch'].pop(c['Id'], None)
        self.log('%s is down.' % c['Name'])
        self.emit('down', who=c['Id'])

    def _death(self):
        f = self.state['Fight']
        self.ask({'Kind': 'death', 'Who': f['Active'], 'Label': '%s: death save' % self.hero(f['Active'])['Name'], 'Parts': [], 'Dc': 10, 'Then': ['death', f['Active']]})

    def _on_death(self, me, ok, face, steady=False, **k):
        """fight.death_save judges it; a Steady Hand has already moved the number it is shown (never a natural 1)."""
        c = self.hero(me)
        with loaded(min(19, face + 5) if steady else face):
            self.log(*fight.death_save(self.state, c))
        if fight.up(c):
            self.emit('stand', who=me)
            self._get_up(c)
        if c.get('Dead') and not self.state['Ironman']:
            self.log('The scouts are already on their way for %s.' % c['Name'])
        self.state['Fight']['Done'].append(me)
        self._next()

    # ---------------------------------------------------------------- the other side
    def _foe_attack(self, x, c, watch=False):
        o = self.foe_odds(x, c, watch=watch)
        aimed = self.state['Fight'].setdefault('Aimed', {})
        aimed[c['Id']] = aimed.get(c['Id'], 0) + 1
        self._use(c)
        adv = -1 if x['Status'].pop('shaken', 0) else 0
        x['Status'].pop('jabbed', None)
        roll, note = rules.d20(adv)
        ok = dice.passed(roll, o['parts'], o['ac'])
        self.log(*dice.check_lines('%s %s %s' % (x['Name'], 'takes the held shot at' if watch else 'attacks', c['Name']), roll, o['parts'], o['ac'], against='AC', win='HIT', lose='MISS', note=note))
        dmg = 0
        if ok:
            dmg, shown = fight._damage(x['Dmg'], roll == 20)
            c['Hp']['cur'] -= dmg
            self.log('%s takes %d (%s). HP %d of %d.' % (c['Name'], dmg, shown, max(0, c['Hp']['cur']), c['Hp']['max']))
        self.emit('attack', who=x['Id'], target=c['Id'], hit=ok, n=dmg, crit=roll == 20, ranged=x['Range'] > 1)
        if ok:
            th = next((b['thorns'] for b in rules.bonuses(c) if b.get('thorns')), None)
            if th and x['Range'] <= 1:
                d2, s2 = rules.roll_dice(th)
                x['Hp'] -= d2
                self._sting(x, c)
                self.log('%s is hurt by %s\'s body: %s = %d.' % (x['Name'], c['Name'], s2, d2))
                self.emit('hp', who=x['Id'], n=-d2)
                if x['Hp'] <= 0:
                    self._tip(x)
            if c['Hp']['cur'] <= 0:
                self._drop(c)

    def _foe_acts(self, x):
        """They know where their own wire is: over it only when there is no other way at anybody."""
        rows = M['Boards'][self.state['Fight']['Board']]['Rows']
        live = [] if self.state['Fight'].get('Cut') else [(i, j) for j, r in enumerate(rows) for i, k in enumerate(r) if k == 'w']
        self.emit('turn', who=x['Id'])
        self._foe_turn(x, live)

    def _foe_turn(self, x, wire):
        st, f = self.state, self.state['Fight']
        bd = self.bd()
        here = self.pos(x['Id'])
        held = x['Id'] in f['Watch']
        noise = {'story': 6, 'thick': 3, 'master': 0}[st['Table']]
        heroes = self.standing()
        avg = fight.dice_average(x['Dmg'])
        mates = [p for m in self.foes_up() if m is not x for p in B.body(self.pos(m['Id']), m['Size'])]
        rch = B.reach(bd, here, 0 if held else x['Speed'], self._bodies(x['Id']) + wire, x['Size'], mates)
        lean = {c['Id']: rng.randint(0, noise) for c in heroes}
        aimed, sore = f.get('Aimed', {}), f.get('Sore', {}).get(x['Id'])       # .get: a fight saved by 0.2.0 has neither
        best = None
        for cell, cost in sorted(B.stops(rch).items()):
            for c in heroes:
                o = self.foe_odds(x, c, cell)
                if o['why']:
                    continue
                v = o['pct'] / 100.0 * avg + (3 if avg >= c['Hp']['cur'] else 0) + lean[c['Id']] * 0.5 - cost * 0.05
                v += (M['Aim']['Grudge'] if sore == c['Id'] else 0) - M['Aim']['Spread'] * aimed.get(c['Id'], 0)
                if x['Range'] > 1:
                    v += B.best_cover(bd, cell) * 0.3
                    if o['dist'] <= 2:
                        v -= 1.5
                if self.sky() == 'acid' and x['Size'] == 1 and bd.roofed(*cell):
                    v += 1.0
                if self.bad_floor(x['Id'], cell, x['Size']):
                    v -= 4.0
                if best is None or v > best[0] + 1e-9:
                    best = (v, cell, c, o['pct'])
            for k in self.tanks() if M['Cast'][x['Key']].get('Thirst') else []:       # what it came for
                if not k['Gone'] and B.dist(cell, k['At'], x['Size'], 1) <= 1:
                    v = avg * 0.95 - cost * 0.05 + (M['Aim']['Grudge'] if k['Hp'] <= avg else 0) - (M['Aim']['Grudge'] if sore else 0)
                    if best is None or v > best[0] + 1e-9:
                        best = (v, cell, k, 100)
        if held and (best is None or best[3] < 35):
            self.log('%s keeps the lane covered.' % x['Name'])
            return self._burn(x, False)
        if best is not None:
            f['Watch'].pop(x['Id'], None)
            if not self._foe_walks(x, B.path_to(rch, best[1])):
                return None
            if 'At' in best[2]:
                self._drink(x, best[2])
            else:
                self._foe_attack(x, best[2])
        else:
            far = B.reach(bd, here, 60, [p for p in self._bodies(x['Id']) if p in mates] + wire, x['Size'], mates)
            goal = [p for p in far if len(far[p]) == 2 and any(B.dist(p, self.pos(c['Id']), x['Size'], 1) <= max(1, min(x['Range'], 8)) for c in heroes)]
            if M['Cast'][x['Key']].get('Thirst'):
                near = [p for p in far if len(far[p]) == 2 and any(not k['Gone'] and B.dist(p, k['At'], x['Size'], 1) <= 1 for k in self.tanks())]
                goal = near or goal
            if not goal and wire:
                return self._foe_turn(x, [])
            if not goal:                                        # too wide for the gap you are standing behind: it comes as near as it fits, and is there when you step out
                gap = {p: min(B.dist(p, self.pos(c['Id']), x['Size'], 1) for c in heroes) for p in far if len(far[p]) == 2}
                near = min(gap.values())
                goal = [p for p in gap if gap[p] == near and near < gap[here]]
            if goal:
                path = B.path_to(far, min(goal, key=lambda p: (far[p][0], p)))
                ok = B.stops(rch)
                stop = max((i for i, p in enumerate(path) if p in ok), default=0)
                if not self._foe_walks(x, path[:stop + 1]):
                    return None
            if self.pos(x['Id']) == here:                       # hemmed in by its own side or by the walls: say so, or it looks like a skipped turn
                self.log('%s cannot get at anybody, and waits.' % x['Name'])
        if x['Hp'] > 0:
            self._burn(x, False)

    def _foe_walks(self, x, path):
        """Step by step; a hero's held shot goes off at the first step it can see. False when the walk ends there."""
        f = self.state['Fight']
        for p in path[1:]:
            f['Pos'][x['Id']] = list(p)
            self.emit('step', who=x['Id'], to=list(p))
            for q in B.body(p, x['Size']):
                if self._wire(x['Id'], q) and x['Hp'] <= 0:
                    return False
            for w in self.watchers(p, foes=False):
                c = self.hero(w)
                a = self._best_shot(c)
                if not fight.up(c) or a is None:
                    continue
                o = self.odds(c, a, x, watch=True)
                if o['why']:
                    continue
                f['Watch'].pop(w)
                if a['Item']:
                    self._use(c, a['Item'])
                self.log('%s moves, and %s was waiting.' % (x['Name'], c['Name']))
                face, note = rules.d20()                       # a reaction: thrown at once, whoever owns the dice
                ok = dice.passed(face, o['parts'], o['ac'])
                self.log(*dice.check_lines('%s takes the held shot at %s with %s' % (c['Name'], x['Name'], a['Name']), face, o['parts'], o['ac'], against='AC', win='HIT', lose='MISS', note=note))
                if (rules.item(a['Item']) or {}).get('Ammo'):
                    c['Inventory']['Ammo'] = max(0, c['Inventory'].get('Ammo', 0) - 1)
                n = 0
                if ok:
                    n, shown = fight._damage(a['Dice'], face == 20)
                    n = max(1, n + a['Mod'])
                    x['Hp'] -= n
                    self._sting(x, c)
                    self.log('%s: %s %+d = %d. %s %s.' % (a['Name'], shown, a['Mod'], n, x['Name'], 'goes down' if x['Hp'] <= 0 else 'has %d of %d HP' % (x['Hp'], x['Max'])))
                self.emit('attack', who=w, target=x['Id'], hit=ok, n=n, crit=face == 20, ranged=True)
                if x['Hp'] <= 0:
                    self._tip(x)
                    return False
        return True

    # ---------------------------------------------------------------- how it ends
    def _over(self):
        st, f = self.state, self.state['Fight']
        if f is None:
            return True
        res = fight.over(st)
        if not res or res == 'won' and self._next_wave_now():
            return False
        F = M['Fights'][f['Key']]
        self.log({'won': 'The board is yours.', 'talked': 'Weapons down.', 'fled': 'Away.', 'lost': 'Everything goes dark.'}[res])
        self._count_crates(f)
        if f.get('Tanks'):
            st['Tanks'], st['TanksUp'] = sum(not k['Gone'] for k in f['Tanks']), [k['N'] for k in f['Tanks'] if not k['Gone']]
        if f['Key'] == 'spire' and res in ('won', 'talked'):          # the room as it was left, for the pages that are read in it
            st['Hall'] = {'Key': f['Key'], 'Board': f['Board'], 'Pos': {k: list(v) for k, v in f['Pos'].items()}, 'Relieved': bool(f.get('Off')), 'Doors': [list(d) for d in f.get('Doors', [])],
                          'Foes': [{k: x.get(k) for k in ('Id', 'Name', 'Standee', 'Size', 'Hp', 'Max', 'Status')} for x in f['Foes']], 'Allies': [dict(a) for a in f.get('Allies', [])],
                          'Hp': {c['Id']: [c['Hp']['cur'], c['Hp']['max']] for c in st['Party']}}
        st['Fight'], st['Pend'] = None, None
        if res in ('won', 'talked'):
            self._xp(sum(x['Xp'] for x in f['Foes'] if res == 'talked' or x['Hp'] <= 0 or x.get('Sent')))
        elif res == 'fled' and f.get('Valve'):                       # out over the rim: what you put down still counts
            self._xp(sum(x['Xp'] for x in f['Foes'] if x['Hp'] <= 0 or x.get('Sent')))
        came = f.get('From')
        if res in ('won', 'talked') and came in self.mx()['Cards'].values() and self._card_spent(came) and came not in st['Done']:
            st['Done'].append(came)                              # won, so the card is turned: the vines and the bus paid again on the same hex, as the fence did
        self._wear(f)
        if res == 'lost' and st['Ironman'] and len(self.living()) <= 2:
            for c in self.living():
                self._alone(c)
        buried = self._after_down(res)
        if f['Key'] == 'toll' and res in ('lost', 'fled'):
            st['Gone'] = sorted(set(st.get('Gone', [])) | {x['Id'] for x in f['Foes'] if x['Hp'] <= 0 and x['Id'] != 'gristle'})
        elif F.get('Big') and res in ('lost', 'fled'):
            st.setdefault('GoneFrom', {})[f['Key']] = sorted(set(self._gone(f['Key'])) | {x['Id'] for x in f['Foes'] if x['Hp'] <= 0 and x['Id'] not in ('cap', 'walker', 'crawl1', 'keeper', 'w3', 'e3', 'gov', 'lead')})
        self.emit('fight_end', result=res)
        st['Card'] = {'Id': 'after', 'Title': M['Boards'][f['Board']]['Name'], 'Text': '', 'Choices': []}
        if res == 'lost':
            self._carried_home()
            if buried and st['Mode'] == 'hub':
                st['Say'] = '\n'.join(buried) + '\n\n' + st['Say']
        else:
            if res == 'talked' and f['Key'] == 'toll' and not any(x['Hp'] <= 0 for x in f['Foes']):
                self._outcome('toll-listened')
            else:
                how = {'won': 'Won', 'talked': 'Talked', 'fled': 'Fled'}[res]
                if f.get('Valve'):
                    how = 'Capped' if f['Valve'] == 'shut' else ('Out' if res == 'fled' else 'Flooded')
                elif f.get('Off'):
                    how = 'Relieved'
                key = F.get(how) or 'fled'
                if key == 'toll-talked':                        # Gristle stood there and dropped the chain with his face on the glass, and a rifle came down by itself with nobody left to hold it (hand play, 0.4.4)
                    out = {x['Id'] for x in f['Foes'] if x['Hp'] <= 0}
                    key += '-down' if 'gristle' in out else '-quiet' if 'raider3' in out else ''
                if self.flag('keeper-rests') and key + '-rests' in M['Out']:      # the Keeper went off shift before anybody came down the steps
                    key += '-rests'
                self._outcome(key)
            if buried:                                          # Ironman: the page says who is not coming, not only the log
                st['After']['Text'] += '\n\n' + '\n'.join(buried)
            if res == 'fled' and F.get('Big') and self.hurt_line('Road'):
                st['After']['Text'] += '\n\n' + self.hurt_line('Road')
        return True

    def _use(self, c, item=None):
        """Something was used: a weapon when it attacks, armour when its wearer is attacked, hit or miss."""
        u = self.state['Fight'].setdefault('Used', [])
        k = item or (c.get('Equipped') or {}).get('armor')
        if k and [c['Id'], k] not in u:
            u.append([c['Id'], k])

    def _wear(self, f):
        """Ashfall's 1 in 20 to drop a step, for what was used in this fight and nothing else. A talk wears nothing."""
        for who, k in f.get('Used', []):
            c = self.hero(who)
            if c is None or c.get('Dead') or c['Inventory'].get(k, 0) <= 0 or wear.cond(c, k) == 'BROKEN':
                continue
            if rng.randint(1, wear.DROP_IN) == 1:
                step = wear.STEPS[wear.STEPS.index(wear.cond(c, k)) + 1]
                wear._set(c, k, step)
                self.log(worn_line(c['Name'], k, step))
                self.dress(c)

    def dress(self, c):
        """Whose armour is broken puts on the best whole one that nobody is wearing (hand play, 0.4.5: Teasel walked on in broken leather with a good
        coat in the pack, and nothing at the table could change it)."""
        eq = c.setdefault('Equipped', {})
        now = eq.get('armor')
        if now and wear.cond(c, now) != 'BROKEN' and c['Inventory'].get(now, 0) > 0:
            return
        best = (rules.armor_class(c)[0], None, None)
        for m in self.living():
            for k, q in m['Inventory'].items():
                x = rules.item(k)
                if not x or x.get('Kind') != 'armor' or q <= (1 if m is not c and (m.get('Equipped') or {}).get('armor') == k else 0) or wear.cond(m, k) == 'BROKEN' or wear.cond(c, k) == 'BROKEN':
                    continue
                eq['armor'] = k
                ac = rules.armor_class(c)[0]
                if ac > best[0]:
                    best = (ac, k, m)
        eq['armor'] = best[1] or now
        if best[1]:
            k, m = best[1], best[2]
            if m is not c:
                m['Inventory'][k] -= 1
                if m['Inventory'][k] <= 0:
                    del m['Inventory'][k]
                c['Inventory'][k] = c['Inventory'].get(k, 0) + 1
            self.log('%s puts on the %s%s. AC %d.' % (c['Name'], k, '' if m is c else ' from %s\'s pack' % m['Name'], best[0]))

    def _alone(self, c):
        """Ironman, and only one or two were left: with nobody to go for help: the death saves are played out to the end."""
        self.log('Nobody is left to go for the scouts.')
        d = c['DeathSaves']
        while d['s'] < 3 and d['f'] < 3 and c['Hp']['cur'] <= 0:
            n = rng.randint(1, 20)
            d['s' if n >= 10 else 'f'] += 1
            self.log('[ROLL] %s death save: d20 %d. %d success, %d failure.' % (c['Name'], n, d['s'], d['f']))
        if d['f'] >= 3:
            c['Dead'] = True

    def _after_down(self, res):
        """Nobody is left on the ground. Story: 1 HP and no bill. Otherwise the clinic writes it down (4 bv, 12 for three failed saves)."""
        st, cost, buried = self.state, 0, []
        for c in list(st['Party']):
            if c['Hp']['cur'] > 0 and not c.get('Dead'):
                continue
            if c.get('Dead') and st['Ironman']:
                st['Party'].remove(c)
                buried.append('%s stays here. You pile the glass yourselves.' % c['Name'])
                st.setdefault('Buried', []).append(c['Name'])
                self.log(buried[-1])
                continue
            bad = c.pop('Dead', None)
            c['Hp']['cur'] = 1
            c.pop('Stable', None)
            c['DeathSaves'] = {'s': 0, 'f': 0}
            cost += M['Prices']['CarryDead' if bad else 'CarryDown']
            self.log('%s comes round with 1 HP.' % c['Name'])
        if cost and st['Table'] != 'story':
            cost = self._clinic(cost)
            st['Debt'] += cost
            self.log('The Clinic writes it down: +%g bv, %g owed.' % (cost, st['Debt']))
        return buried

    def _carried_home(self):
        st = self.state
        if not st['Party']:                                     # Ironman, and everybody: the table is dealt again
            if st['Bench']:
                st['Party'] = [st['Bench'].pop(0)]
            else:
                st['Mode'] = 'end'
                return
        home = 'camp' if st['Map'] == 'crown' else 'garden' if st['Map'] == 'basin' else 'hollow' if st['Map'] == 'glass' else ('saltpan' if st.get('Deal') == 'salt' else 'limewash')
        st['Town'], st['Place'] = home, M['Towns'][home]['Wake']
        st['Hex'] = next([int(v) for v in k.split(',')] for k, t in self.mx()['Towns'].items() if t == home)
        for c in self.living():
            c['Hp']['cur'] = max(1, c['Hp']['max'] // 2)
        self._dawn()
        st['Mode'], st['Card'], st['After'] = 'hub', None, None
        owed = 'No charge' if st['Table'] == 'story' else 'That is %g on the page' % st['Debt']
        if home != 'hollow':
            st['Say'] = {'camp': 'You wake in a wagon, under four different blankets, with the lamp turned down. The stretcher is leaning on the wheel outside. Bardon Oakes went up for you himself, on that leg.\n\n"%s," says Doc Sallow, and does not say the other thing. The Doc sits there for a while instead.',
                         'limewash': 'You wake in a white bed with a number on it. Somebody has washed your hands.\n\n"%s," says the orderly, reading it off a card in a hand that you know. "Your Doctor Sallow has an arrangement with us. We do not discuss it."',
                         'garden': 'You wake in a hammock with a vine across your chest, and it is taking your pulse. Peck found you, and borrowed the barrow.\n\n"%s," says Hespa Lobb, off a card from Doc Sallow, who has never been here and has written to all of them. "You are getting to be regulars."',
                         'saltpan': 'You wake on your side, which is how the beds go here. Two outriders found you by the birds.\n\n"%s," says Number Eleven, who has a card from Doc Sallow, and holds it by the edges. "I am to tell you that you are getting to be regulars."'}[home] % owed + '\n\n' + self.hurt_line('Town')
            self._gate_bill()
            self._new_board()
            self.full_grit()
            self.emit('mode')
            return
        st['Say'] = 'You wake to a lamp and a smell of vinegar. Recovery scouts, two of them, on a cart with one good wheel.\n\n"%s," says Doc Sallow, writing. "You are getting to be regulars."' % owed + '\n\n' + self.hurt_line('Town')
        self._gate_bill()
        self._new_board()
        self.full_grit()
        self.emit('mode')
