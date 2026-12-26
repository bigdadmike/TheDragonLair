"""act4.py - what Milestone 4 adds to the table's rules: the northern rise, Halfway Fire, the fence that somebody may be holding against you, the
Spire Floor (bulkheads that turn, grates that hiss a round before they blow, friends of yours on the board, the shift book), the console and the
ways it can end. Mixed into Game. Numbers that are not Clock's, Gandor's or Ashfall's are named here in one place, for Gandor to rule on."""
from ashfall import bill, dice, fight, rng, rules
from . import board as B
from .common import M, opt

ACT4_LEVEL = 9                      # the treatment puts Act 4 at levels 9 to 10: 9 coming north, 10 past the fence
NORTH_DAYS = 3
FRIEND, FOE = 3, -3                 # Quill's treatment, section 5: what +3 and -3 with a faction does up here
STEAM = '3d6'                       # what a grate does to everybody within a square of it, a round after it hisses
BOOK, BOOK_DC, BOOK_KNOWN = 4, 17, 2      # marks in the shift book, one a round; the check for one; how much easier it is when you know who it is waiting for
TURN_EVERY = 2                      # rounds between turns of the bulkheads
BY_FORCE = 'governor-broken'
ENDS = {'end-roots': 'roots', 'end-iron': 'iron', 'end-chalk': 'chalk', 'end-cold': 'cold'}
PROMISED = {'end-roots': 'promise-root', 'end-iron': 'promise-salt', 'end-chalk': 'promise-clean'}
SHAKES = {'ask-clean': 'Magistrate Suttner', 'ask-salt': 'Idony Crake', 'ask-root': 'Wenna'}
ASKS = ('ask-clean', 'ask-salt', 'ask-root', 'ask-home')


class Act4:
    # ---------------------------------------------------------------- going north
    def can_go_north(self):
        return self.flag('pit-done') and self.state['Act'] < 4

    def open_act4(self):
        """North, three days of it, and every town's wagons there before you. Any 0.3 game that had come to the end of Act 3 can do this."""
        st = self.state
        st['Act'] = 4
        st['Card'], st['After'], st['Place'], st['Sel'] = None, None, None, None
        self.on_map('crown')
        st['Hex'] = list(self.mx()['Start'])
        self.emit('scene', id='act4')
        self.level_to(ACT4_LEVEL)
        self.rest_up(True)
        self.full_grit()
        st['Day'] += NORTH_DAYS
        st['SeamDay'] = st['Day']
        st['Weather'], st['Night'], st['GlowToday'], st['Pushed'] = 'still', False, [], False
        for h in self.hexes():
            if self.ground(h) in self.mx()['Known']:
                self._know(h)
        self._look()
        self._arrive_town('camp')

    # ---------------------------------------------------------------- who is with you, and who is not
    def friends_up(self):
        return [k for k in ('commons', 'clean', 'saltpan', 'root') if self.state['Standing'][k] >= FRIEND]

    def fence_foe(self):
        """The faction that holds the fence against you: whoever likes you least, at -3 or worse; else 'none', and the machines do."""
        s = self.state['Standing']
        k = min(s, key=lambda k: (s[k], k))
        return k if s[k] <= FOE else 'none'

    def fence_fight(self):
        return M['Fence'][self.fence_foe()][1]

    def _act4_opts(self, d):
        st, out = self.state, []
        if d == 'council' and not self.flag('spire-done'):
            who = {'ask-clean': 'Magistrate Suttner', 'ask-salt': 'Idony Crake', 'ask-root': 'Wenna', 'ask-home': 'Doc Sallow'}
            for k in ASKS:
                if not self.flag(k):
                    out.append(opt('card:' + k, 'Sit down next to %s' % who[k], 'What they want done up there, and what they would give for it.'))
        if d == 'depart' and st['Town'] == 'garden' and self.can_go_north():
            out.append(opt('north', 'Go north, to the lamp', 'Act 4. Three days, uphill, to the Ash Crown.'))
        return out

    def _say4(self, p):
        s = M['Say2']
        if p == 'fire':
            return s['council-done' if self.flag('spire-done') or all(self.flag(k) for k in ASKS) else 'council']
        if p == 'scope':
            if self.flag('spire-done'):
                return s['scope-done']
            out = [s['scope'], ' '.join(s['friend-' + k] for k in self.friends_up()) or s['friend-none']]
            if self.fence_foe() != 'none' and not self.flag('fence-done'):
                out.append(s['foe-' + self.fence_foe()])
            left = [M['Seams'][k]['Name'] for k in self.open_seams()]
            if left:
                out.append(s['open-seams'] % ' and '.join(left))
            return '\n\n'.join(out)
        return ''

    # ---------------------------------------------------------------- the cards
    def _deal_card(self, ident):
        super()._deal_card(ident)
        st, c = self.state, self.state['Card']
        if ident in SHAKES:                                     # a hand given twice: said before, not first on the last page (hand play, 0.4.4)
            had = [n for k, n in SHAKES.items() if k != ident and self.flag('promise-' + k[4:])]
            if had:
                line = 'You have shaken on it with %s already. Only one of these can happen up there.' % ' and '.join(had)
                c['Choices'] = [dict(ch, Tip=line, Note=line, Why='') if ch.get('Do', '').endswith('-yes') else ch for ch in c['Choices']]
        if ident == 'fence':
            who = self.fence_foe()
            text, key, talk = M['Fence'][who]
            c['Text'] += '\n\n' + text
            c['Choices'] = [{'Label': 'Along the culvert, on your elbows', 'Check': ['Stealth', 17], 'Win': 'fence-quiet', 'Lose': 'fence-noquiet'}]
            if who == 'none':
                c['Choices'].append({'Label': 'Tell the box on the gatepost that you are Maintenance', 'Check': ['Tech', 17], 'Win': 'fence-gate', 'Lose': 'fence-nogate'})
            if talk:
                c['Choices'].append({'Label': talk, 'Check': ['Persuade', 17], 'Win': 'fence-talk', 'Lose': 'fence-notalk'})
            c['Choices'] += [{'Label': 'Through the gap, all of you, now', 'Fight': key}, {'Label': 'Not yet. Back to the road', 'Do': 'leave'}]
        elif ident == 'n-letter':
            dog = any(x['Standee'] == 'tally' for x in self.living())             # the drawing is of who is here, and Tally is a dog
            n = len(self.living()) - dog
            who = ('nobody', 'one person', 'two people', 'three people', 'four people', 'five people', 'six people')[min(n, 6)]
            c['Text'] = c['Text'].replace('%DRAWN%', 'It is a drawing of all of you. It was made before.' if st.get('Buried') else
                                          'It is a drawing of a dog. It is quite a good likeness.' if dog and not n else 'It is a drawing of %s and a dog. It is quite a good likeness of the dog.' % who if dog else
                                          'It is a drawing of %s. It is quite a good likeness.' % who)
        elif ident == 'behind':
            c['Choices'] = [{'Label': 'Leave them to it, and go on up the road', 'Do': 'fence-past'}, {'Label': 'Take them from behind: high ground, and they lose the first round', 'Fight': self.fence_fight(), 'Ambush': True}]
        elif ident == 'console':
            t, s = M['Console'], st['Standing']
            shut = sum(v['Shut'] for v in self.seams().values())
            c['Text'] = t['Broken' if self.flag(BY_FORCE) else 'Relieved'] + '\n\n' + t['Text']
            ok = {'Roots': shut >= 2 and s['commons'] >= FRIEND and s['root'] >= FRIEND, 'Iron': bool(self.open_seams()) and s['saltpan'] >= FRIEND, 'Chalk': s['clean'] >= FRIEND, 'Cold': True}
            now = {'Roots': '%d shut, the Hollow %+d, the Circle %+d.' % (shut, s['commons'], s['root']), 'Iron': '%d open, the Compact %+d.' % (len(self.open_seams()), s['saltpan']), 'Chalk': 'They are at %+d.' % s['clean'], 'Cold': ''}
            c['Choices'] = [{'Label': t[k], 'Tip': t['Tip'][k], 'Why': '' if ok[k] else 'It needs: %s Now: %s' % (t['Need'][k], now[k]), 'Note': t['Tip'][k], 'Plain': True, 'Do': 'end-' + k.lower()} for k in ('Roots', 'Iron', 'Chalk', 'Cold')]
            c['Choices'].append({'Label': 'Leave the levers alone for now', 'Tip': 'Let it run, and go back down the hill. A Seam to shut, a friend to make: it all still counts, and the console waits.', 'Why': '', 'Do': 'not-tonight'})

    def _outcome4(self, ident, o):
        st = self.state
        if ident in ENDS:
            st['Before'] = {'Standing': st.get('WasStanding') or {}, 'End': ident}

    def _words(self, s):
        """The one line in the pack that depends on what became of somebody."""
        return s.replace('%PELL%', M['Letter']['well' if self.flag('pell-well') else 'none'])

    # ---------------------------------------------------------------- the Spire Floor
    def _hall(self):
        """The board of this fight, when it is one with grates and bulkheads in it."""
        f = self.state['Fight']
        b = M['Boards'][f['Board']] if f else {}
        return b if b.get('Vents') else None

    def _open_hall(self, edge):
        """At the start of the fight: friends on the board, the first two grates hissing, and what the shift book already says."""
        f, b = self.state['Fight'], self._hall()
        if not b:
            return
        f['Allies'] = [{'Key': k, 'Id': 'friend-' + k, 'Name': M['Allies'][k]['Name'], 'Standee': M['Allies'][k]['Standee'], 'At': list(b['Allies'][k]), 'Left': M['Allies'][k].get('Up', 0)} for k in self.friends_up()]
        f['Phase'], f['Doors'] = 0, []
        f['Hiss'] = self._pair(1)
        f['Book'] = min(BOOK - 2, sum((self.flag('capacitor'), self.flag('keeper-rests'), edge == 'rang')))
        self._shut_doors()

    def _tell_hall(self):
        f = self.state['Fight']
        if not self._hall():
            return
        for a in f['Allies']:
            self.log('%s is with you: %s.' % (a['Name'], M['Allies'][a['Key']]['Note']))
        if f['Book']:
            why = [s for s, ok in (('the brass heart from the relay crater', self.flag('capacitor')), ('the Keeper, who went off shift when you told it to', self.flag('keeper-rests'))) if ok]
            self.log('The shift book has %d of %d marks in it already%s.' % (f['Book'], BOOK, ': ' + ' and '.join(why) if why else ''))
        self.log('Two grates are hissing.' if len(f['Hiss']) > 1 else 'A grate is hissing.')

    def _pair(self, n):
        """The grates that hiss in round n: one pair, then the other. Number Eleven keeps one of each pair quiet."""
        v = self._hall()['Vents']
        two = [list(p) for p in v[(n - 1) % len(v)]]
        return two[:1] if any(a['Key'] == 'saltpan' for a in self.state['Fight'].get('Allies', [])) else two

    def _shut_doors(self):
        """The bulkheads where they now stand. One does not close on anybody: it waits, open, until the next turn."""
        f = self.state['Fight']
        f['Doors'] = []
        taken = set(self._bodies())
        for c in self.living():                                 # the fallen too: got up again, they would stand inside the steel (NetRunner's crew 308)
            if c['Id'] in f['Pos']:
                taken |= set(B.body(self.pos(c['Id'])))
        f['Doors'] = [list(c) for c in self._hall()['Doors'][f['Phase']] if tuple(c) not in taken]

    def steamed(self, cell):
        """Will this square be steamed at the top of the next round? One square round a hissing grate, and never up on the catwalk."""
        f = self.state['Fight']
        return bool(f) and self.bd().tier(*cell) == 0 and any(B.dist(cell, h) <= 1 for h in f.get('Hiss', []))

    def bad_floor(self, ident, cell, size=1):
        if super().bad_floor(ident, cell, size):
            return True
        x = fight.foe(self.state['Fight'], ident)
        return not (x and x['Key'] == 'governor') and any(self.steamed(p) for p in B.body(cell, size))

    def waves_left(self):
        f = self.state['Fight']
        out = super().waves_left()
        if f and not f.get('Off'):
            out = out + [(n, [['fold', spot]]) for k, (n, spot) in M['Fights'][f['Key']].get('Seams', {}).items() if k in self.open_seams() and n not in f.get('Came', [])]
        return sorted(out)

    def _round3(self):
        super()._round3()
        f = self.state['Fight']
        if f is None or not self._hall():
            return
        self._blow()
        if f['Round'] % TURN_EVERY == 0:
            f['Phase'] = (f['Phase'] + 1) % len(self._hall()['Doors'])
            self._shut_doors()
            self.log('The bulkheads go round.')
            self.emit('doors', cells=[list(c) for c in f['Doors']])
        f['Hiss'] = self._pair(f['Round'])
        self.emit('hiss', cells=[list(c) for c in f['Hiss']])
        for a in f.get('Allies', []):
            self._friend(a)

    def _blow(self):
        """What hissed last round goes up now, on both sides alike. It is the Governor's own steam, and does nothing to the Governor."""
        f = self.state['Fight']
        hit = [c for c in self.standing() if self.steamed(self.pos(c['Id']))]
        foes = [x for x in self.foes_up() if x['Key'] != 'governor' and any(self.steamed(p) for p in B.body(self.pos(x['Id']), x['Size']))]
        if f.get('Hiss'):
            self.emit('steam', cells=[list(c) for c in f['Hiss']])
            if not hit and not foes:
                self.log('The grates blow, and there is nobody there.')
        for u in hit + foes:
            d, _ = rules.roll_dice(STEAM)
            self.log('Steam catches %s: %d.' % (u['Name'], d))
            self.emit('hp', who=u['Id'], n=-d)
            if u in hit:
                u['Hp']['cur'] = max(0, u['Hp']['cur'] - d)
                if u['Hp']['cur'] <= 0:
                    self._drop(u)
            else:
                u['Hp'] -= d
                if u['Hp'] <= 0:
                    self._tip(u)

    def _friend(self, a):
        """One of the people who came up the hill with you, at the top of a round. Nobody aims at them, and they hold no square you need."""
        w, f = M['Allies'][a['Key']], self.state['Fight']
        if a['Key'] == 'clean' and self.foes_up():
            x = min(self.foes_up(), key=lambda x: (x['Hp'], x['Id']))
            r = rng.randint(1, 20)
            ok = dice.passed(r, [(w['Atk'], 'attack')], x['Ac'])
            n = fight._damage(w['Dice'], r == 20)[0] if ok else 0
            x['Hp'] -= n
            self.log('%s fires at %s: d20 %d +%d against AC %d. %s' % (a['Name'], x['Name'], r, w['Atk'], x['Ac'], 'HIT, %d. %s %s.' % (n, x['Name'], 'goes down' if x['Hp'] <= 0 else 'has %d of %d HP' % (x['Hp'], x['Max'])) if ok else 'MISS.'))
            self.emit('attack', who=a['Id'], target=x['Id'], hit=ok, n=n, crit=r == 20, ranged=True)
            if x['Hp'] <= 0:
                self._tip(x)
        elif a['Key'] == 'commons' and a['Left'] > 0:
            c = next((c for c in self.living() if not fight.up(c)), None)
            if c:
                a['Left'] -= 1
                self._mend(c, w['Hp'], '%s gets %s up' % (a['Name'], c['Name']))
                self.log('%s can do that %s.' % (a['Name'], '%d more time%s' % (a['Left'], '' if a['Left'] == 1 else 's') if a['Left'] else 'no more today'))
        elif a['Key'] == 'root':
            hurt = [c for c in self.standing() if c['Origin'] != 'machine' and c['Hp']['cur'] < c['Hp']['max']]
            if hurt:
                c = min(hurt, key=lambda c: c['Hp']['cur'] / c['Hp']['max'])
                n, shown = rules.roll_dice(w['Heal'])
                self._mend(c, n, "%s's ladle, for %s" % (a['Name'], c['Name']))

    # ---------------------------------------------------------------- the shift book
    def console_at(self):
        b = self._hall()
        return tuple(b['Console']) if b and b.get('Console') else None

    def by_console(self, ident):
        at = self.console_at()
        return at is not None and B.dist(self.pos(ident), at, 1, 2) <= 1

    def things_to_reach(self):
        at, f = self.console_at(), self.state['Fight']
        return super().things_to_reach() + ([('the console', 'A mark in the shift book: %d of %d so far.' % (f.get('Book', 0), BOOK), lambda cell: B.dist(cell, at, 1, 2) <= 1)] if at and not f.get('Off') else [])

    def book_dc(self):
        return BOOK_DC - (BOOK_KNOWN if self.flag('shift-known') else 0)

    def _valve_opts(self, c, spent):
        out = super()._valve_opts(c, spent)
        f = self.state['Fight']
        if self.console_at() is None or not self.by_console(c['Id']) or f.get('Off'):
            return out
        for sk, label in (('Lore', 'Fill in the shift book, and sign it'), ('Tech', 'Read the pressures back to it'), ('Persuade', 'Tell it what day it is')):
            out.append(opt('book:' + sk, '%s [%s]' % (label, sk), 'A mark in the shift book, one a round: %d of %d so far. At %d the Governor goes off shift, and so does everything that answers to it.%s' % (f.get('Book', 0), BOOK, BOOK, ' You know who it is waiting for: %d easier.' % BOOK_KNOWN if self.flag('shift-known') else ''),
                           spent or ('It is reading the last mark back to you. One a round.' if f.get('Signed') == f['Round'] else ''), self.check_odds(c, sk, self.book_dc()), 'Skill'))
        return out

    def _book(self, c, skill):
        self.state['Fight']['Acted'][c['Id']] = True
        self.ask_check(c, skill, self.book_dc(), 'the shift book', ['book', c['Id']])

    def _on_book(self, me, ok, **k):
        f, c = self.state['Fight'], self.hero(me)
        if not ok:
            return self.log('"THAT IS NOT TODAY," says the Governor.')
        f['Book'], f['Signed'] = f.get('Book', 0) + 1, f['Round']
        self.log('%s makes a mark in the shift book: %d of %d.%s' % (c['Name'], f['Book'], BOOK, {1: ' The Governor turns its head.', 2: ' "GO ON," says the Governor.', 3: ' "THAT IS NEARLY THE TIME," says the Governor.'}.get(f['Book'], '')))
        self.emit('book', who=me, n=f['Book'])
        if f['Book'] >= BOOK:
            f['Off'] = True
            for x in self.foes_up():
                x['Status']['fled'] = x['Sent'] = True
                f['Watch'].pop(x['Id'], None)
                self.emit('rest', who=x['Id'])
            self.log('Every lamp in the hall goes down to a glow.')
            self._over()

    # ---------------------------------------------------------------- the last pages
    def ending(self):
        return next((k for k in ENDS if self.flag(k)), None)

    def _page_end4(self):
        st, e, end = self.state, M['End4'], self.ending()
        n = st.get('Leaf', 0)
        if n == 0:
            t = e[ENDS[end]]
            gov = 'broken' if self.flag(BY_FORCE) else 'relieved'
            bits = [t['Text'], e['GovernorIn'].get(ENDS[end], {}).get(gov, e['Governor'][gov])]
            for k, f in PROMISED.items():
                if k != end and self.flag(f):
                    bits.append(e['Promise'][f[8:]])
            return {'title': t['Title'], 'text': '\n\n'.join(bits)}
        if n == 1:
            here = e['DidIn'].get(ENDS[end], {})
            got = [(h, [here.get(f, s) for f, s in rows if self.flag(f)]) for h, rows in e['Did']]
            return {'title': 'Who you helped', 'text': '\n\n'.join('%s.\n%s' % (h, '\n'.join(s)) for h, s in got if s) or 'You kept to the road, mostly. The road remembers it.'}
        if n == 2:
            return {'title': 'What you shut, and what you took', 'text': '\n\n'.join(self._water_lines())}
        return {'title': e['Pages'][2], 'text': '\n\n'.join(self._crew_lines() + ['\n'.join(self._sums()), e['Thanks']])}

    def _water_lines(self):
        st, e = self.state, M['End4']
        name = lambda k: M['Seams'][k]['Name'][:1].upper() + M['Seams'][k]['Name'][1:]
        said = []
        for k, s in self.seams().items():
            way = s.get('How', 'shut') if s['Shut'] else 'held' if s['Held'] else 'open'
            said.append(e['Seam']['too' if way == 'shut' and any(w == 'shut' for w, _ in said) else way] % name(k))
            said[-1] = (way, said[-1])
        out = ['\n'.join(t for _, t in said)]
        out.append(e['Capacitor' if self.flag('capacitor') else 'Crater'])
        out += [t for f, t in e['Core'].items() if self.flag(f)]
        t, up, n = e['Tanks'], st.get('TanksUp'), st.get('Tanks', 0)
        if not self.flag('garden-done'):
            out.append(t['not'])
        elif n in (0, 3):
            out.append(t['all' if n else 'none'])
        elif up is None:                                        # a save from before 0.4.0 knows how many, not which
            out.append(t['count'] % n)
        else:
            who = lambda q: ' and '.join(e['Tank'][i] for i in q)
            cap = lambda s: s[:1].upper() + s[1:]
            out.append(t['some'] % (who(up), cap(who([i for i in range(3) if i not in up]))))
        return out

    def _crew_lines(self):
        e, out = dict(M['End4']['Crew'], **M['End4']['CrewIn'].get(ENDS[self.ending()], {})), []
        for i, c in enumerate(self.state['Party'] + self.state['Bench']):
            k = c['Standee'] if c['Name'].lower() == c['Standee'] else ('you' if not i else 'other')
            line = e.get(k, e['other'])
            out.append(line % ((c['Name'],) * line.count('%s')))
        return ['\n'.join(out)] + (['\n'.join(M['End4']['Grave'] % n for n in self.state['Buried'])] if self.state.get('Buried') else [])

    def _sums(self):
        st, t = self.state, self.state['Tally']
        return ['Days on the road: %d.   Clinic ledger: %s.' % (st['Day'], 'clear' if st['Debt'] <= 0 else '%s bv owed' % bill._bv(st['Debt'])),
                'Fights: %d.   Times somebody went down: %d.   Grit spent: %d.   Field slips: %d of %d.' % (t['fights'], t['down'], t['grit'], len(st['Lore']), len(M['Lore'])),
                '   '.join('%s %+d' % (M['Factions'][k], n) for k, n in st['Standing'].items() if n) or 'No faction has an opinion of you']

    def _opt_end4(self):
        n, names = self.state.get('Leaf', 0), ['How it came out', 'Who you helped', 'What you shut, and what you took', 'Who came home']
        out = []
        if n < 3:
            out.append(opt('leaf:%d' % (n + 1), 'Turn the page: %s' % names[n + 1][:1].lower() + names[n + 1][1:], ''))
        if n:
            out.append(opt('leaf:%d' % (n - 1), 'Back a page', ''))
        if n == 3:
            if not self.state['Ironman']:
                out.append(opt('lever', 'Go back to the console, and try another lever', 'Everything as it was when you stood in front of it.'))
            out.append(opt('again', 'Deal a new table', 'Back to the welcome.'))
        return out

    def _back_to_console(self):
        """The same crew in front of the same three levers: every way it can end, without playing the hill again."""
        st = self.state
        b = st.pop('Before')
        st['Flags'] = [x for x in st['Flags'] if x not in ENDS]
        st['Standing'] = dict(b['Standing'])
        st['Leaf'], st['Back'], st['Mode'] = 0, 'travel', 'travel'
        self._open_card('console')
        self.emit('mode')
