"""act3.py - what Milestone 3 adds to the table's rules: the basin map, Wenna's Garden, the Seams and their clocks, floor with the Glow in it, foes
that come in waves, the tanks they come for, and the wheel in the Three-Tier Pit. Mixed into Game. Numbers that are not Clock's, Gandor's or
Ashfall's are named here in one place, for Gandor to rule on."""
from ashfall import bill, chargen, dice, fight, rng, rules
from . import board as B
from .common import M, opt

ACT3_LEVEL = 6                      # the treatment puts Act 3 at levels 7 to 8: 6 coming down off the salt, 7 for the garden, 8 at the end
SEAM_CLOCK, SEAM_DAYS = 6, 2        # Ashfall's clock of 6 (seams.py), but a tick every second morning, not every week: a table is days long
WORK_PAYS = 1.5                     # seams.py
SAFE_CAMP = 2                       # hexes from the Garden where the ground does not hum
TANK_HP = 26
FLOOR, FLOOR_RADS = '1d4', {'pit': 2}       # ending a turn on lit floor; rads on a failed save, 1 where not named
ASH_RISES, ASH_NEXT = '2d4', 3      # the crater floods: the floor at the next round, the terrace this many rounds later
KNOT_DC = 15
SHUTS = ('seam-shut', 'seam-drum', 'seam-burn', 'seam-rite', 'gs-shut', 'gs-drum', 'pit-capped')
WAGON = {'camp': {'garden': 2}, 'garden': {'saltpan': 2, 'hollow': 4, 'camp': 2}, 'saltpan': {'garden': 2}, 'limewash': {'garden': 3}, 'hollow': {'garden': 4}}      # days on the post wagon


class Act3:
    # ---------------------------------------------------------------- coming down
    def can_go_east(self):
        return self.flag('convoy-done') and self.state['Act'] < 3

    def open_act3(self):
        """Off the salt and down after the crack, two days of it. Any 0.2 game that had come to the end of Act 2 can do this."""
        st = self.state
        st['Act'] = 3
        st['Cracks'] = {k: {'Clock': s['Clock'], 'Shut': False, 'Held': False} for k, s in M['Seams'].items()}
        st['Card'], st['After'], st['Place'], st['Sel'] = None, None, None, None
        self.on_map('basin')
        st['Hex'] = list(self.mx()['Start'])
        self.emit('scene', id='act3')
        self.level_to(ACT3_LEVEL)
        self.rest_up(True)
        self.full_grit()
        st['Day'] += 2
        st['SeamDay'] = st['Day']
        st['Weather'], st['Night'], st['GlowToday'], st['Pushed'] = 'still', False, [], False
        for h in self.hexes():
            if self.town_at(h) or self.ground(h) == 'R':
                self._know(h)
        for k in ('first', 'low'):
            self._know(tuple(M['Seams'][k]['At']))
        self._look()
        st['Mode'], st['Back'] = 'travel', 'travel'
        st['Say'] = 'The old highway comes down off the salt here and goes on, more or less, east. There are green lights on a piece of overpass, about a day out, and somebody has hung them in rows.'
        self.emit('mode')
        self._start_march(False)

    # ---------------------------------------------------------------- the Seams on the map
    def seams(self):
        return self.state.get('Cracks') or {}

    def open_seams(self):
        return {k: s for k, s in self.seams().items() if not s['Shut']}

    def lit(self, h):
        """Ground that an open Seam has got into: one hex round it from clock 2, two at 6."""
        if self.state['Map'] != 'basin':
            return False
        for k, s in self.open_seams().items():
            far = 2 if s['Clock'] >= SEAM_CLOCK else (1 if s['Clock'] >= 2 else 0)
            if far and B.hex_dist(tuple(h), tuple(M['Seams'][k]['At'])) <= far:
                return True
        return False

    def seam_line(self):
        s = self.seams()
        if not s:
            return ''
        return 'Seam clocks, of %d: %s.' % (SEAM_CLOCK, ', '.join('%s %s' % (M['Seams'][k]['Name'], 'shut' if v['Shut'] else str(v['Clock']) + (' and held' if v['Held'] else '')) for k, v in s.items()))

    def _seam_dawn(self):
        """Every second morning each open Seam's clock moves. At 6 it breathes on everybody who is out in the basin."""
        st = self.state
        if not self.open_seams():
            return
        if st['Day'] - st.get('SeamDay', st['Day']) >= SEAM_DAYS:
            st['SeamDay'] = st['Day']
            for k, s in self.open_seams().items():
                if s['Clock'] < SEAM_CLOCK:
                    s['Clock'] += 1
                    name = M['Seams'][k]['Name']
                    name = name[:1].upper() + name[1:]
                    self.log('%s widens: clock %d of %d.%s' % (name, s['Clock'], SEAM_CLOCK, {2: ' The ground next to it has started to glow.', SEAM_CLOCK: ' It has got into the ground for two hexes round. Mornings in the open will cost you.'}.get(s['Clock'], '')))
                    self.emit('seam', id=k, n=s['Clock'])
        if st['Map'] == 'basin' and st['Mode'] == 'travel' and any(s['Clock'] >= SEAM_CLOCK for s in self.open_seams().values()):
            self.log('A Seam at %d breathes out over the basin.' % SEAM_CLOCK)
            for c in self.living():
                self._glow_field(c)

    def _shut_seam(self, k, how=''):
        s = self.seams().get(k)
        if s and not s['Shut']:
            s['Shut'], s['Held'] = True, False
            if how in ('rite', 'burn'):                          # the last pages remember which way it went (hand play, 0.4.7)
                s['How'] = how
            left = len(self.open_seams())
            self.log('%s is shut. %s' % (M['Seams'][k]['Name'][:1].upper() + M['Seams'][k]['Name'][1:], 'That was the last of them.' if not left else '%d still open.' % left))
            self.emit('seam', id=k, n=0)

    def _ways_to_shut(self, win, drum, lose, rite=True):
        """The price of shutting a Seam, on the button: 40 bv, a drum of the Gate's sealant, the Knot, or the song."""
        t, n = M['SeamCard'], M['Prices']['Seal']
        out = [{'Label': '%s: %d bv' % (t['Goods'], n), 'Cost': n, 'Do': win}]
        if self.state.get('Sealant', 0) > 0:
            out.append({'Label': t['Drum'] % self.state['Sealant'], 'Use': 'drum', 'Do': drum})
        out.append({'Label': t['Knot'], 'Check': ['Tech', KNOT_DC], 'Win': 'seam-burn' if win == 'seam-shut' else win, 'Lose': lose, 'Burn': win != 'seam-shut'})
        if rite and self.state['Standing']['root'] >= 3:
            out.append({'Label': t['Rite'], 'Check': ['Survival', 13], 'Win': 'seam-rite', 'Lose': 'seam-norite'})
        return out

    def _deal_card(self, ident):
        """The cards whose choices hang on what you have: the Seams, the morning after, the wheel. Runs after the card is on the table."""
        st, c, t = self.state, self.state['Card'], M['SeamCard']
        if ident in ('seam-first', 'seam-low'):
            k = ident[5:]
            s = self.seams().get(k, {'Clock': 0, 'Held': False})
            st['AtSeam'] = k
            c['Text'] = t[k]['Text'] + '\n\n' + (t['Held'] if s['Held'] else t['Open']) % s['Clock']
            c['Choices'] = self._ways_to_shut('seam-shut', 'seam-drum', 'seam-noburn')
            if not s['Held']:
                c['Choices'].append({'Label': t['Hold'], 'Do': 'seam-hold'})
            elif s.get('Worked') != st['Day']:
                c['Choices'].append({'Label': t['Work'], 'Check': ['Scavenge', 14], 'Win': 'seam-work', 'Lose': 'seam-slow'})
            c['Choices'].append({'Label': t['Leave'], 'Do': 'leave'})
        elif ident == 'gardenseam':
            st['AtSeam'] = 'low'
            if self.seams().get('low', {}).get('Shut'):
                c['Text'] = 'In the grey light you can see where they came from: a long way off, and all night. The ground under the lettuces is shut, and has grass on it.\n\nWenna counts you, and gets the number she wanted.'
                c['Choices'] = [{'Label': 'Go and find some breakfast', 'Do': 'leave'}]
            else:
                c['Choices'] = [x for x in self._ways_to_shut('gs-shut', 'gs-drum', 'seam-noburn', False) if not x.get('Check')] + [self._no_goods()]
        elif ident == 'valve':
            st['AtSeam'] = 'relay'
            c['Choices'] = self._ways_to_shut('pit-capped', 'pit-capped', 'valve-nohands', False) + [{'Label': 'Take the capacitor, and run', 'Do': 'pit-flooded'}]

    def _no_goods(self):
        """0.4.7 (hand play): a crew with 19 bv could only say that it could not spare 40. With nothing to give, that is what you say, and Wenna knows another way."""
        st = self.state
        if st.get('Sealant', 0) > 0 or self.wealth() >= M['Prices']['Seal']:
            return {'Label': 'Tell her that you cannot spare it', 'Do': 'gs-not'}
        return {'Label': 'Tell her that you have not got it', 'Do': 'gs-song' if st['Standing']['root'] >= 3 else 'gs-poor'}

    def _paid_with(self, ch):
        """A choice that spends something other than goods, before it is carried out."""
        if ch.get('Use') == 'drum':
            self.state['Sealant'] -= 1
        self.state['Burning'] = bool(ch.get('Burn'))

    def _outcome3(self, ident, o):
        """What Act 3's outcomes do besides the ordinary things."""
        st = self.state
        if ident in SHUTS:
            self._shut_seam(st.get('AtSeam') or 'relay', ident.partition('-')[2])
            if st.pop('Burning', None):
                self.stand('saltpan', -1)
                self.seams().get(st.get('AtSeam') or 'relay', {})['How'] = 'burn'
        elif ident == 'seam-hold':
            self.seams()[st['AtSeam']]['Held'] = True
        if o.get('Work'):
            self.seams()[st['AtSeam']]['Worked'] = st['Day']
            self.give_bv(int(M['Prices']['SeamWork'] * o['Work'] + .5))
        if o.get('Breath'):
            for c in self.living():
                self._glow_field(c)
        if o.get('Sealant'):
            st['Sealant'] = st.get('Sealant', 0) + o['Sealant']
            self.log("You have %d drums of the Gate's sealant." % st['Sealant'])
        if o.get('Dawn'):                                    # you were up all night
            self._dawn()
            self._town_bill()
        if o.get('Look'):
            self._look(o['Look'] - 2, tuple(st['Hex']))
        if o.get('Tanks'):
            n = st.get('Tanks', 0)
            self.log({3: 'All three tanks stood.', 2: 'Two tanks stood.', 1: 'One tank stood.', 0: 'They drank all three.'}[n])
            if n > 1:
                self.stand('root', n - 1)
            if n:
                self.give_bv(6 * n)
            if n == 3:
                self.all_grit(1)

    # ---------------------------------------------------------------- the Garden, and the wagon
    def _act3_opts(self, d):
        st, out = self.state, []
        if d == 'ashfall' and not self.flag('garden-done'):
            out.append(opt('card:garden', 'Take the night watch', 'A side story, and a fight. %s' % self.fight_note('garden')))
        if d == 'cistern' and st['Act'] >= 3 and not self.flag('wing-done'):
            out.append(opt('card:oldwing', 'Go through the door behind the shelves', 'A side story for Doc Sallow.'))
        if d == 'wagon' or st['Act'] >= 3 and d in ('depart', 'west') and st['Town'] not in ('garden', 'camp') and (d == 'depart'):
            for t, n in WAGON[st['Town']].items():
                if t == 'camp' and st['Act'] < 4:
                    continue
                n0, broke = M['Prices']['Wagon'], self.wealth() < M['Prices']['Wagon']
                out.append(opt('wagon:' + t, 'Ride the post wagon to %s: %s, %d days' % (M['Towns'][t]['Name'], 'work your passage' if broke else '%d bv' % n0, n + broke), ('You carry the bags, and it takes a day longer. ' if broke else 'You sleep on the mail. ') + 'HP and powers back. The Seams do not wait.' + ('' if broke else self.hand_over(n0))))
        if d == 'depart' and self.can_go_east():
            out.append(opt('east', 'Go after the crack, down off the salt', 'Act 3. Two days east, to where the ground is lit from underneath.'))
        return out

    def _act3_do(self, verb, rest):
        st = self.state
        if verb == 'east':
            self.open_act3()
        elif verb == 'wagon':
            broke = self.wealth() < M['Prices']['Wagon']
            if not broke:
                self.pay(M['Prices']['Wagon'])
            for _ in range(WAGON[st['Town']][rest] + broke):
                self._dawn()
            self.rest_up(True)
            self.on_map({'hollow': 'glass', 'garden': 'basin', 'camp': 'crown'}.get(rest, 'salt'))
            st['Hex'] = next([int(v) for v in k.split(',')] for k, t in self.mx()['Towns'].items() if t == rest)
            self._know(st['Hex'])
            self._look()
            self._arrive_town(rest)

    def _say3(self, p):
        st, s = self.state, M['Say2']
        if p == 'tanks':
            if self.flag('pit-done'):
                return s['wenna-done']
            if not self.flag('garden-done'):
                return s['wenna'] + '\n\n' + s['wenna-watch']
            low = not self.seams().get('low', {}).get('Shut')
            return s['wenna-kept'] + '\n\n' + (s['wenna-sung'] if self.flag('sung') else s['wenna-friend'] if st['Standing']['root'] >= 3 else (s['wenna-low'] if low else s['wenna'].split('\n\n')[1]))
        if p == 'watch':
            return s['watch-done' if self.flag('garden-done') else 'watch']
        if p == 'clinic' and st['Act'] >= 3:
            return s['wing-done' if self.flag('wing-done') else 'wing']
        return self._say4(p)

    def _garden_gate(self):
        """What the Circle does for its friends when they come up the stair."""
        st = self.state
        self._know(tuple(M['Seams']['relay']['At']))
        if st['Standing']['root'] >= 3 and not self._tarp():
            chargen.add_item(self.living()[0], 'Oilskin tarp', 1)
            self.log('Hespa Lobb puts an oilskin tarp over your arm and will not hear about money.')

    # ---------------------------------------------------------------- in a fight: waves, tanks, lit floor, the wheel, the ash
    def lit_floor(self, cell):
        f = self.state['Fight']
        return self.bd().at(*cell) == '*' and f.get('Valve') != 'shut'

    def ash_over(self, cell):
        """The crater is filling: is this square under it?"""
        return self.bd().tier(*cell) < self.state['Fight'].get('Ash', 0)

    def glow_proof(self, ident):
        c = self.hero(ident)
        if c is not None:
            return bool(rules.has(c, 'rad_immune'))
        return bool(M['Cast'][fight.foe(self.state['Fight'], ident)['Key']].get('Glow'))

    def bad_floor(self, ident, cell, size=1):
        body = B.body(cell, size)
        return any(self.ash_over(p) for p in body) or not self.glow_proof(ident) and any(self.lit_floor(p) for p in body)

    def _floor(self, u, hero):
        """The end of a turn on floor that the Glow has got into, or that the ash has reached."""
        f, i = self.state['Fight'], u['Id']
        if f is None or i not in f['Pos']:
            return
        body = B.body(self.pos(i), self.size(i))
        for test, d0, say in ((self.ash_over, ASH_RISES, 'The ash closes over %s: %d.'), (self.lit_floor, FLOOR, 'The floor burns %s: %d.')):
            if not any(test(p) for p in body) or test == self.lit_floor and self.glow_proof(i):
                continue
            d, _ = rules.roll_dice(d0)
            if hero:
                u['Hp']['cur'] = max(0, u['Hp']['cur'] - d)
            else:
                u['Hp'] -= d
            self.log(say % (u['Name'], d))
            self.emit('hp', who=i, n=-d)
            if hero and test == self.lit_floor:
                parts, dc, adv = self._glow_parts(u)
                roll, note = rules.d20(adv)
                self.log(*dice.check_lines('%s: CON save vs the Glow' % u['Name'], roll, parts, dc, note=note))
                if not dice.passed(roll, parts, dc):
                    self.take_rads(u, FLOOR_RADS.get(f['Board'], 1))
            if hero and u['Hp']['cur'] <= 0:
                return self._drop(u)
            if not hero and u['Hp'] <= 0:
                return self._tip(u)

    def tanks(self):
        return (self.state['Fight'] or {}).get('Tanks', [])

    def _drink(self, x, k):
        """A Dry Walker at a tank does not miss."""
        d, shown = fight._damage(x['Dmg'], False)
        k['Hp'] = max(0, k['Hp'] - d)
        k['Gone'] = k['Hp'] <= 0
        self.log('%s drinks: %d.%s' % (x['Name'], d, ' That tank is dry.' if k['Gone'] else ' %d of %d left in the tank.' % (k['Hp'], TANK_HP)))
        self.emit('tank', who=x['Id'], n=k['N'], d=d, hp=k['Hp'], gone=k['Gone'])

    def waves_left(self):
        """[(round, [[cast, spot]])] still to come."""
        f = self.state['Fight']
        return sorted((int(n), w) for n, w in M['Fights'][f['Key']].get('Waves', {}).items() if int(n) not in f.get('Came', [])) if f and f.get('Valve') != 'shut' else []

    def _wave(self, n, who):
        """More of them, on the board and at the end of the order."""
        f = self.state['Fight']
        f.setdefault('Came', []).append(n)
        gone, names = self._gone(f['Key']), []
        for key, spot in who:
            if spot in gone:
                continue
            x = self._foe(key, spot)
            like = sum(1 for y in f['Foes'] if y['Key'] == key)
            if like:
                x['Name'] = '%s %d' % (x['Name'], like + 1)
            want, taken = tuple(M['Boards'][f['Board']]['Foes'][spot]), set(self._bodies())
            free = [c for c in self.bd().cells() if self.bd().open(*c) and c not in taken]
            at = min(free, key=lambda c: (B.dist(c, want), c))
            f['Foes'].append(x)
            f['Pos'][x['Id']] = list(at)
            f['Order'].append(x['Id'])
            f['Totals'][x['Id']] = 0
            names.append(x['Name'])
            self.emit('arrive', foe=dict(x), at=list(at))
        if names:
            self.log('%s: %s.' % ('Something else climbs out' if f['Board'] == 'pit' or who[0][0] == 'fold' else 'More of them', ', '.join(names)))

    def _round3(self):
        """At the top of a round: whoever is due, and the ash."""
        f = self.state['Fight']
        for n, who in self.waves_left():
            if f['Round'] >= n:
                self._wave(n, who)
        if f.get('Valve') == 'taken':
            n = 1 if f['Round'] < f['Taken'] + 1 + ASH_NEXT else 2
            if n > f.get('Ash', 0):
                f['Ash'] = n
                self.log({1: 'The ash comes up over the floor of the crater. Whoever ends a turn down there takes %s.' % ASH_RISES, 2: 'The ash is over the terrace. Only the rim is clear.'}[n])
                self.emit('ash', n=n)

    def _next_wave_now(self):
        """The board is empty, but it is not over: the rest of them come early."""
        f = self.state['Fight']
        if not M['Fights'][f['Key']].get('Must'):
            return False
        while self.waves_left():
            n, who = self.waves_left()[0]
            before = len(f['Foes'])
            self._wave(n, who)
            if len(f['Foes']) > before:
                return True
        return False

    # ---------------------------------------------------------------- the wheel
    def valve_at(self):
        v = M['Boards'][self.state['Fight']['Board']].get('Valve') if self.state['Fight'] else None
        return tuple(v) if v else None

    def things_to_reach(self):
        at, f = self.valve_at(), self.state['Fight']
        return super().things_to_reach() + ([('the wheel', 'It shuts the Seam, or gives up its brass heart.', lambda cell: B.dist(cell, at) <= 1)] if at and not f.get('Valve') else [])

    def _valve_opts(self, c, spent):
        f, at, out = self.state['Fight'], self.valve_at(), []
        if not at:
            return out
        if f.get('Valve') == 'taken':
            low = [m['Name'] for m in self.standing() if self.bd().tier(*self.pos(m['Id'])) < 2]
            out.append(opt('out', 'Over the rim, all of you, with the capacitor', 'Everybody who can stand has to be on the rim, two tiers up. Whoever is down is carried.', '%s %s not on the rim yet.' % (' and '.join(low), 'is' if len(low) == 1 else 'are') if low else '', group='Talk'))
            return out
        if f.get('Valve') or B.dist(self.pos(c['Id']), at) > 1:
            return out
        n = M['Prices']['Seal']
        shut = ('' if self.flag('keeper-rests') else 'The big machine stops. ') + 'The Glow goes out of the floor, and nothing more climbs out.'
        if self.state.get('Sealant', 0) > 0:
            out.append(opt('valve:drum', "Shut the Seam: a drum of the Gate's sealant", '%s You have %d.' % (shut, self.state['Sealant']), spent, group='Skill'))
        out.append(opt('valve:goods', 'Shut the Seam: %d bv in goods' % n, shut + ' You carry %d bv.' % self.wealth() + self.hand_over(n), spent or self._need_bv(n), group='Skill'))
        out.append(opt('valve:knot', 'Shut the Seam: burn the Knot [Tech]', shut + ' A miss is 2d6 to %s. The Compact loses its line either way it works.' % c['Name'], spent, self.check_odds(c, 'Tech', self._knot_dc()), 'Skill'))
        out.append(opt('valve:take', 'Pull the Relay Capacitor', 'The Seam stays open, and the crater starts to fill with ash. Get everybody up to the rim, or finish the fight.', spent, group='Skill'))
        return out

    def _knot_dc(self):
        return KNOT_DC - (3 if self.flag('valve-read') else 0)

    def _valve(self, c, how):
        f, st = self.state['Fight'], self.state
        f['Acted'][c['Id']] = True
        if how == 'knot':
            return self.ask_check(c, 'Tech', self._knot_dc(), 'the Knot, at the wheel', ['knot', c['Id']])
        if how == 'take':
            f['Valve'], f['Taken'] = 'taken', f['Round']
            self.log('%s lifts the capacitor out of its cradle. It is as warm as a loaf. Under the floor, a very large tap comes on.' % c['Name'])
            return self.emit('valve', how='taken', who=c['Id'])
        if how == 'drum':
            st['Sealant'] -= 1
        else:
            self.pay(M['Prices']['Seal'])
        self._valve_shut(c)

    def _on_knot(self, me, ok, **k):
        c = self.hero(me)
        if ok:
            self.stand('saltpan', -1)
            return self._valve_shut(c)
        d, shown = rules.roll_dice('2d6')
        c['Hp']['cur'] = max(0, c['Hp']['cur'] - d)
        self.log('The line gives %s all of it, in the hands: %d.' % (c['Name'], d))
        self.emit('hp', who=me, n=-d)
        if c['Hp']['cur'] <= 0:
            self._drop(c)
        self._over()

    def _valve_shut(self, c):
        f = self.state['Fight']
        f['Valve'] = 'shut'
        self._shut_seam('relay')
        self.log('%s puts a shoulder to the wheel, and it goes home.' % c['Name'])
        for x in self.foes_up():
            if x['Key'] == 'keeper':
                x['Status']['fled'] = x['Sent'] = True
                f['Watch'].pop(x['Id'], None)
                self.log('The Relay Keeper looks at its empty hands. "SHIFT ENDS," it says, and sits down.')
                self.emit('down', who=x['Id'])
            else:
                x['Status']['shaken'] = 1
        self.emit('valve', how='shut', who=c['Id'])
        self._over()

    # ---------------------------------------------------------------- the end of it
    def _page_end3(self):
        st, e, t = self.state, M['End3'], self.state['Tally']
        tanks = 'tanks%d' % st.get('Tanks', 0) if self.flag('garden-done') else 'tanks-not'
        bits = [e[k] for k in (tanks, 'wing-quiet', 'wing-loud', 'copper-taken') if k.startswith('tanks') or self.flag(k)]
        s = self.seams()
        rows = ['Days on the road: %d' % st['Day'], 'Clinic ledger: %s' % ('clear' if st['Debt'] <= 0 else '%s bv owed' % bill._bv(st['Debt'])), self.seam_line(),
                'Fights: %d   Times somebody went down: %d' % (t['fights'], t['down']), 'Grit spent: %d   Field slips: %d of %d' % (t['grit'], len(st['Lore']), len(M['Lore'])),
                '   '.join('%s %+d' % (M['Factions'][k], n) for k, n in st['Standing'].items() if n) or 'No faction has an opinion of you yet']
        shut = sum(v['Shut'] for v in s.values())
        return {'title': e['Title'], 'text': '\n\n'.join([e['Text'], e['pit-shut' if self.flag('pit-shut') else 'capacitor'], ' '.join(bits), '\n'.join(rows), e['More'] if shut < len(s) else e['More'].replace(', and so is whatever you have not shut', '')])}
