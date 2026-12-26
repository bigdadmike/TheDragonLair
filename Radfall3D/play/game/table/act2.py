"""act2.py - what Milestone 2 adds to the table's rules: two maps, three towns, the arch at Limewash, growing stronger, the crates in the rain
and the wire. Mixed into Game. Numbers that are not Clock's or Ashfall's are named here in one place, for Clock to rule on."""
import json
import re

from ashfall import bill, chargen, rng, rules
from . import board as B
from .common import GROWS, M, opt

ACT2_LEVEL = 4                      # Quill's treatment puts Act 2 at levels 4 to 6: the road to Limewash makes up the difference
RAISE_AT = (4, 8)                      # Ashfall's own first ability increase (game.py ASI_LEVELS)
CRATE_HP, HAUL = 6, 2               # a crate in the acid rain loses 1d4 a round; one action moves it up to 2 squares toward the dry
WIRE = '1d6'                        # the trip-wire; twice the dice through anything that runs on current
TOWN_GROUND = 'HTLDYCWXQKEZ'            # no road trouble on these


def upgrade(st):
    """A Milestone 1 save sits down at this table: same party, same day, the new fields filled in."""
    st.setdefault('Map', 'glass')
    st.setdefault('Town', 'hollow')
    st.setdefault('Act', 1)
    st.setdefault('KnownOn', {})
    st.setdefault('Raise', [])
    st.setdefault('Crates', 0)
    if st.get('Job'):
        st['Job'].setdefault('Map', 'glass')
    if st.get('Version') == 1:
        st['Version'] = 2
        for j in st.get('Board', []):
            j.setdefault('Map', 'glass')
        if st['Mode'] == 'end' and st.get('Party'):              # it had reached the end of the road: the road goes on
            st['Mode'], st['Hex'] = 'hub', list(M['Maps']['glass']['End'])
            st['Upgraded'] = True
    st.setdefault('Cracks', {})                                     # and a 0.2 save, for Milestone 3
    st.setdefault('Sealant', 0)
    st['Version'] = 4
    for k in ('Board', 'Job', 'Say', 'Card', 'After'):              # two people have other names since the second copy of 0.3.0
        if st.get(k) and ('Tamsin Reed' in json.dumps(st[k]) or 'Osk' in json.dumps(st[k])):
            st[k] = json.loads(re.sub(r'Osk(?![a-z])', 'Peck', json.dumps(st[k]).replace('Tamsin Reed', 'Hespa Lobb')))
    return st


class Act2:
    # ---------------------------------------------------------------- which map, which town
    def mx(self):
        return M['Maps'][self.state['Map']]

    def town(self):
        return M['Towns'][self.state['Town']]

    def place_name(self, key):
        return self.mx()['Places'].get(key, '')

    def town_at(self, h):
        return self.mx()['Towns'].get('%d,%d' % tuple(h))

    def on_map(self, key):
        """Fold one board and open the other; what you had seen on each is kept."""
        st = self.state
        if st['Map'] == key:
            return
        st['KnownOn'][st['Map']] = st['Known']
        st['Map'], st['Known'] = key, st['KnownOn'].pop(key, [])
        st['Sel'] = None

    @property
    def PLACES(self):
        return list(self.town()['Places'])

    def does(self, what):
        """Can this be done in the place you are standing in?"""
        p = self.state['Place']
        return p is not None and what in self.town()['Places'].get(p, [])

    # ---------------------------------------------------------------- coming in to Limewash
    def arch_bill(self):
        """(bv, the lines on the clerk's sheet) by Quill's toll rule: papers, blood, Glow."""
        pr, n, out = M['Prices'], 0, []
        for c in self.living():
            who, o = c['Name'], c['Origin']
            if o in ('changed', 'beast', 'root'):
                n += pr['Arch']
                out.append('%s: the wrong parents, %d bv.' % (who, pr['Arch']))
            elif o == 'machine':
                n += pr['ArchGoods']
                out.append('%s: goods in transit, %d bv.' % (who, pr['ArchGoods']))
            else:
                out.append('%s: papers in order.' % who)
            if rules.sickness(c):
                n += pr['ArchGlow']
                out.append('%s: Glow, a wash-down, %d bv.' % (who, pr['ArchGlow']))
        return n, out

    def open_act2(self):
        st = self.state
        st['Act'] = 2
        st['Mode'], st['Town'], st['Place'] = 'hub', 'limewash', 'arch'
        self.on_map('salt')
        st['Hex'] = list(self.mx()['Start'])
        self.emit('scene', id='act2')
        self.level_to(ACT2_LEVEL)
        self.full_grit()
        for h in self.hexes():
            if self.town_at(h) or self.ground(h) == 'R':
                self._know(h)
        self._look()
        n, lines = self.arch_bill()
        ch = []
        if self.flag('ansel'):
            ch.append({'Label': "Hand over Ansel's sealed form", 'Do': 'arch-ansel'})
        if n and st['Standing']['clean'] < 3:
            ch += [{'Label': 'Pay the sheet: %d bv' % n, 'Cost': n, 'Do': 'arch-in'},
                   {'Label': 'Vouch for all of them', 'Check': ['Persuade', 13], 'Win': 'arch-vouched', 'Lose': 'arch-held'},
                   {'Label': 'Send the ones they will not like through with the laundry', 'Check': ['Stealth', 13], 'Win': 'arch-smuggled', 'Lose': 'arch-held'},
                   {'Label': 'Say no to all of it, and wait', 'Do': 'arch-held'}]
        else:
            ch.append({'Label': 'Walk through', 'Do': 'arch-in'})
        free = '\n\nThe clerk knows your faces. "No charge," says the clerk, and looks around to see who heard.' if n and st['Standing']['clean'] >= 3 else ''
        st['Card'] = {'Id': 'arch', 'Title': 'The First Arch', 'Choices': ch, 'Text':
                      'A white arch, a wet floor, a table. The clerk behind it is polite in the way of someone who has been told to be.\n\n"Names, and where your parents were born. It is only a form."\n\n' + ' '.join(lines) + free}
        st['Back'], st['Mode'], st['After'] = 'hub', 'card', None
        self.emit('mode')

    # ---------------------------------------------------------------- getting stronger
    def level_to(self, n):
        """A milestone: whoever is below this level is brought up to it, by Ashfall's own table."""
        got = []
        for c in self.state['Party'] + self.state['Bench']:
            if not c.get('Dead') and c['Level'] < n:
                c['Xp'] = max(c.get('Xp', 0), M['Xp'][n - 1])
                got += self.level_up(c)
        self.say_levels(got)

    def say_levels(self, got):
        """Said once for everybody: five people each told the same two lines buried the best page of the second act (hand play, 0.4.3)."""
        for n in sorted({lv for _, lv, _ in got}):
            who = [(c, hp) for c, lv, hp in got if lv == n]
            self.log('Level %d: %s.' % (n, ', '.join('%s HP %d' % (c['Name'], hp) for c, hp in who)))
            if n in GROWS:
                names = [c['Name'] for c, _ in who]
                all_ = len(names) > 1 and len(names) >= len(self.living())
                they = 'You have all' if all_ else (names[0] + ' has' if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1] + ' have')
                self.log('%s done this for a while now. Everything %s with does 1 more damage, from here on.' % (they, 'you hit' if all_ else '%s hits' % names[0] if len(names) == 1 else 'they hit'))

    def level_up(self, c):
        """[(hero, the level, HP at it)] for every level gained."""
        got = []
        while c['Level'] < len(M['Xp']) and c['Xp'] >= M['Xp'][c['Level']]:
            was = c['Hp']['max']
            c['Level'] += 1
            c['Hp']['max'] = rules.hp_max(c)
            c['Hp']['cur'] += c['Hp']['max'] - was
            if c['Role'] == 'psion':
                c['Psi'] = c['Level'] + rules.amod(c, 'WIS')
            got.append((c, c['Level'], c['Hp']['max']))
            self.emit('level', who=c['Id'], n=c['Level'])
            if c['Level'] in RAISE_AT:
                if c in self.state['Party']:
                    self.state['Raise'].append(c['Id'])
                else:
                    self._raised(c, rules.get('Roles', c['Role'])['Key'][0])
        return got

    def _raised(self, c, a):
        was = c['Hp']['max']
        b = c.setdefault('AbilBonus', {})
        b[a] = b.get(a, 0) + 2
        c['Hp']['max'] = rules.hp_max(c)
        c['Hp']['cur'] += c['Hp']['max'] - was
        self.log('%s: +2 %s, %d now.' % (c['Name'], a, rules.abilities(c)[a]))

    def _raise_opts(self):
        c = self.hero(self.state['Raise'][0])
        r = rules.get('Roles', c['Role'])
        what = {'STR': 'Melee, Athletics, hauling.', 'DEX': 'Shooting, armour, Stealth, who goes first.', 'CON': 'Hit points, and saves against the Glow.', 'INT': 'Tech, Lore, Scavenge.', 'WIS': 'Perception, Survival, Medicine, psi.', 'CHA': 'Persuade, Intimidate.'}
        out = []
        for a in sorted(rules.ABIL, key=lambda a: a not in r['Key']):
            m = rules.amod(c, a)
            out.append(opt('raise:' + a, '%s: %+d becomes %+d%s' % (a, m, m + 1, ', what a %s leans on' % r['Name'] if a in r['Key'] else ''), what[a]))
        out.append(opt('raise:all', 'Everybody chooses for themselves', 'Each takes what their role leans on: ' + ', '.join('%s %s' % (self.hero(i)['Name'], rules.get('Roles', self.hero(i)['Role'])['Key'][0]) for i in self.state['Raise'])))
        return out

    def _raise_page(self):
        c = self.hero(self.state['Raise'][0])
        return {'title': M['Raise']['Title'] % c['Name'], 'who': c['Standee'], 'text': M['Raise']['Text'] % (c['Level'], c['Name'], '   '.join('%s %+d' % (a, rules.amod(c, a)) for a in rules.ABIL))}

    def _raise_do(self, rest):
        st = self.state
        for i in list(st['Raise']) if rest == 'all' else st['Raise'][:1]:
            c = self.hero(i)
            self._raised(c, rules.get('Roles', c['Role'])['Key'][0] if rest == 'all' else rest)
            st['Raise'].remove(i)

    # ---------------------------------------------------------------- what the new places say and offer
    def _say_place(self, p):
        """The second paragraph of a place in Act 2, by what has happened so far."""
        st, s = self.state, M['Say2']
        if p == 'office':
            return '' if self.flag('convoy-done') else s['suttner-on' if st.get('Deal') == 'clean' else ('suttner-other' if st.get('Deal') == 'salt' else 'suttner')]
        if p == 'crane':
            return '' if self.flag('convoy-done') else s['crake-on' if st.get('Deal') == 'salt' else ('crake-other' if st.get('Deal') == 'clean' else 'crake')]
        if p == 'shed':
            return s['eleven-done' if self.flag('yard-done') else 'eleven']
        if p == 'shanty':
            return s['fever-done' if self.flag('fever-done') else 'fever']
        return self._say3(p)

    def _act2_opts(self, does):
        st, out = self.state, []
        if not self.flag('convoy-done'):
            for key, d, who in (('suttner', 'clean', 'Magistrate Suttner'), ('crake', 'salt', 'Idony Crake')):
                if does == key and st.get('Deal') != d:
                    out.append(opt('deal:' + d, 'Shake on it: the core for %s, %d bv' % (who, M['Prices']['Core']), 'You decide what happens to it when it is in your hands.' if not st.get('Deal') else 'You already shook on this with somebody else. Changing sides costs you 1 standing with them.'))
                    if st.get('Deal'):
                        out[-1]['note'] = out[-1]['tip']
        if does == 'eleven' and not self.flag('yard-done') and '6,1' not in [('%d,%d' % tuple(h)) for h in st['Known']]:
            out.append(opt('yardmap', 'Ask where the yard is', 'It goes on your map.'))
        if does == 'fever' and not self.flag('fever-done'):
            out.append(opt('card:fever', 'Do something about the fever', 'A side story for the people outside the line.'))
        if does == 'west':
            out.append(opt('west', 'Take the Glass Road west', 'Back toward Cinder Hollow, the way you came.'))
        return out

    def _act2_do(self, verb, rest):
        st = self.state
        if verb == 'deal':
            was = st.get('Deal')
            if was:
                self.stand({'clean': 'clean', 'salt': 'saltpan'}[was], -1)
            st['Deal'] = rest
            if 'gift' not in st['Flags']:                             # whoever you shake with first sees you out of the door with something
                st['Flags'].append('gift')
                for k, n in (('Stim', 2), ('Healing herbs', 2), ('Water', 8), ('Ammo', 16)):
                    chargen.add_item(self.living()[0], k, n)
                self.log('%s sees you off with 2 Stim, 2 Healing herbs, 8 water and 16 Ammo.' % ('Magistrate Suttner' if rest == 'clean' else 'Idony Crake'))
            self._know((11, 2)) if st['Map'] == 'salt' else None
            self.log('Shaken on: the filtration core, for %s.' % {'clean': 'Limewash Gate', 'salt': 'Saltpan Depot'}[rest])
        elif verb == 'yardmap':
            self._know((6, 1))
            st['Say'] = '"North," says Number Eleven. "You will see the rails shine."'
        elif verb == 'west':
            self.on_map('glass')
            st['Hex'] = list(self.mx()['End'])
            self._know(st['Hex'])
            self._leave_town()

    def _leave_town(self):
        st = self.state
        st['Mode'], st['Place'] = 'travel', None
        if st.get('MarchDay') != st['Day']:                          # one roll a day: the gate is not a way to roll it again
            self._start_march(False)
        self.emit('mode')

    # ---------------------------------------------------------------- the crates, and who is paid for them
    def crates(self):
        return (self.state['Fight'] or {}).get('Crates', [])

    def dry_square(self, k):
        """The nearest free square under the roof that a crate could be dragged to, and the way there."""
        bd = self.bd()
        taken = set(self._bodies()) | {tuple(x['At']) for x in self.crates() if x is not k and not x['Gone']}
        rch = B.reach(self.bd(but=k), tuple(k['At']), 30, taken)
        ok = [p for p in B.stops(rch) if bd.roofed(*p)]
        return B.path_to(rch, min(ok, key=lambda p: (rch[p][0], p))) if ok else None

    def _haul_opts(self, c, spent):
        out = []
        for k in self.crates():
            if k['Gone'] or self.bd().roofed(*k['At']) or B.dist(self.pos(c['Id']), k['At']) > 1:
                continue
            path = self.dry_square(k)
            n = min(HAUL, len(path) - 1) if path else 0
            out.append(opt('haul:%d' % k['N'], 'Haul %s toward the dry' % k['Name'], '%d of %d left in it. Your action moves it %d square%s, and you with it.%s' % (
                k['Hp'], CRATE_HP, n, '' if n == 1 else 's', ' That gets it under the roof.' if path and len(path) - 1 <= n else ''), spent or ('' if n else 'Something is in the way.'), group='Skill'))
        return out

    def _haul(self, c, n):
        f = self.state['Fight']
        k = next(k for k in f['Crates'] if k['N'] == int(n))
        path = self.dry_square(k)[:HAUL + 1]
        f['Acted'][c['Id']] = True
        f['Pos'][c['Id']] = list(path[-2])
        k['At'] = list(path[-1])
        self.emit('haul', who=c['Id'], n=k['N'], path=[list(p) for p in path])
        dry = self.bd().roofed(*k['At'])
        self.log('%s puts a shoulder to %s: %d square%s%s.' % (c['Name'], k['Name'], len(path) - 1, '' if len(path) == 2 else 's', ', and it is under the roof' if dry else ''))

    def _rain_on_crates(self):
        """At the top of a round: every crate still in the open loses 1d4. The long one is lined, and holds at 1."""
        if self.sky() != 'acid':
            return
        for k in self.crates():
            if k['Gone'] or self.bd().roofed(*k['At']):
                continue
            d, _ = rules.roll_dice('1d4')
            k['Hp'] = max(1 if k['Core'] else 0, k['Hp'] - d)
            k['Gone'] = k['Hp'] <= 0
            self.log('The rain gets into %s: %d.%s' % (k['Name'], d, ' There is nothing left worth hauling.' if k['Gone'] else ' %d of %d left.' % (k['Hp'], CRATE_HP)))
            self.emit('crate', n=k['N'], d=d, hp=k['Hp'], gone=k['Gone'])

    def _count_crates(self, f):
        left = [k for k in f.get('Crates', []) if not k['Gone']]
        self.state['Crates'] = len(left)
        self.state['CoreHurt'] = any(k['Core'] and k['Hp'] <= 1 for k in left)

    def _crates_in(self):
        """After the convoy: what came out of the rain, in bv, a crate at a time."""
        n = max(0, self.state['Crates'] - 1)
        if n:
            self.give_bv(n * M['Prices']['Crate'])
        self.log('%d of 4 crates came in out of the rain.' % self.state['Crates'])
        if self.state['Crates'] == 4:
            self.log('Not one of them lost.')
            self.all_grit(1)

    def _paid_for_core(self, who):
        st, n = self.state, M['Prices']['Core']
        if st.get('Deal') == who:
            if st.get('CoreHurt'):
                n -= 20
                self.log('The rain had got into the long crate. Twenty off.')
            self.give_bv(n)
        else:
            if st.get('Deal'):                                        # it said that nobody had shaken, to somebody who had (hand play, 0.4.5)
                self.log('You had shaken on it with %s. This is not that hand. They pay half, and word gets round.' % {'clean': 'Magistrate Suttner', 'salt': 'Idony Crake'}[st['Deal']])
                self.stand({'clean': 'clean', 'salt': 'saltpan'}[st['Deal']], -1)
            else:
                self.log('Nobody had shaken on a price. They pay what is on the table.')
            self.give_bv(n // 2)

    # ---------------------------------------------------------------- the wire
    def _wire(self, ident, at):
        """Whoever crosses it first sets it off, on either side. Then the whole run is dead. True when it went off."""
        f = self.state['Fight']
        if f.get('Cut') or self.bd().at(*at) != 'w':
            return False
        f['Cut'] = True
        c = self.hero(ident)
        x = None if c else next(z for z in f['Foes'] if z['Id'] == ident)
        live = c['Origin'] == 'machine' if c else bool(rules.get('Creatures', x['Cid']).get('Machine') or M['Cast'][x['Key']].get('Machine'))
        d, shown = rules.roll_dice('2d6' if live else WIRE)
        who = c or x
        self.emit('wire', who=ident, at=list(at))
        if c:
            c['Hp']['cur'] = max(0, c['Hp']['cur'] - d)
        else:
            x['Hp'] -= d
            x['Status']['shaken'] = 1
        self.log('The wire goes off under %s: %s = %d%s. The rest of it is only wire now.' % (who['Name'], shown, d, ', two dice, because it is a machine' if live else ''))
        self.emit('hp', who=ident, n=-d)
        if c and c['Hp']['cur'] <= 0:
            self._drop(c)
        elif x and x['Hp'] <= 0:
            self._tip(x)
        return True
