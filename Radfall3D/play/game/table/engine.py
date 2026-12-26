"""engine.py - Radfall 3D's table: welcome, party, town, road, cards and the fight board, with no picture in it.

The 3D view, the bots and the tests all drive the same three calls:
    g.options()  -> [{'id', 'label', 'tip', 'why' (the reason it is shut, or ''), 'pct', 'group'}]
    g.do(id)     -> [events] for the view to play out, in order; g.state is what a save holds
    g.page()     -> {'title', 'text', 'who'} for the side panel

Character math is never here: attacks, armour, checks, saves, death saves, wear, bill, barter and character creation are
Ashfall 1.9.65's own modules, imported. What is new sits in board.py (geometry) and below: Clock's GEM-87 section 4 numbers
for cover, height, flanking, Grit, weather, hex steps and difficulty.
"""
import copy

from ashfall import barter, bill, chargen, dice, fight, rng, rules, wear
from . import board as B
from . import own

from .common import *            # noqa: F401,F403  the numbers, the words, and opt()
from .common import ABILS, M, SKILLS, TENS, asks, opt, cap, item_line, plus, worn_line
from .fight3 import Fight3
from .act2 import TOWN_GROUND, Act2, upgrade
from .act3 import WORK_PAYS, Act3, SAFE_CAMP
from .act4 import Act4
from .compass import Compass

TREATS = ('Long gun of white plastic', 'Plates that click together', 'Fat pistol with a dial')       # Ashfall's own relics, by the names they go by before anybody knows
bill.FIRST = ('Jerky', 'Ration bar', 'Scrap', 'Water', 'Ammo')      # Ashfall takes water first. Here water is what tomorrow's walk runs on: 12 bought at noon were gone by breakfast
PAID_AT = {'glass': 'the Tin Exchange in Cinder Hollow', 'salt': 'the Bourse at Saltpan Depot', 'basin': "Hespa Lobb's barrow", 'crown': "the Quartermaster's cart"}


BIG = ('fence', 'spire', 'convoy', 'switchyard', 'pit')              # the big fights: once settled, off the board for good (NetRunner and Dexter, on 0.4.0)
CELL_NIGHTS = 3                                            # a machine burns one power cell every third night (Gandor, 2026-12-22 13:32)


class Game(Compass, Act4, Act3, Act2, Fight3):
    said = 0                                                    # lines logged since this game was opened: the log itself is trimmed

    def __init__(self, seed=1, state=None):
        self.ev = []
        if state is not None:
            self.state = upgrade(state)
            rng.init(state['Seed'], state['Draws'])
            if state.pop('Upgraded', None):
                self.open_act2()
        else:
            rng.init(int(seed))
            self.state = {'Version': 4, 'Seed': int(seed), 'Draws': 0, 'Mode': 'welcome', 'Step': 'difficulty', 'Table': 'thick', 'Dice': 'app',
                          'Ironman': False, 'Difficulty': 'normal', 'Party': [], 'Bench': [], 'Draft': None, 'Day': 1, 'Night': False, 'Flags': [],
                          'Fight': None, 'Shop': None, 'Told': [], 'Pend': None, 'Card': None, 'Say': '', 'Log': [], 'Module': '', 'Scene': '',
                          'Hex': list(M['Maps']['glass']['Start']), 'Known': [], 'Steps': 0, 'MarchDay': 0, 'Weather': 'still', 'Sel': None, 'Debt': 0.0,
                          'Standing': {k: 0 for k in M['Factions']}, 'Grit': {}, 'Job': None, 'Board': [], 'BoardDay': 0, 'Lore': [], 'Done': [], 'Map': 'glass', 'Town': 'hollow', 'Act': 1, 'KnownOn': {}, 'Raise': [], 'Crates': 0, 'Cracks': {}, 'Sealant': 0,
                          'Filters': 0, 'GlowToday': [], 'Acid': 0, 'Place': None, 'Met': [], 'Tally': {'fights': 0, 'down': 0, 'grit': 0, 'nights': 0, 'paid': 0.0}}

    # ---------------------------------------------------------------- small things
    def log(self, *lines):
        for l in lines:
            if l:
                if self.state.get('Map') in ('salt', 'basin', 'crown'):
                    l = str(l).replace('TIP: The Hollow feeds nobody for free.', 'TIP: Nobody out here feeds you for free either.')
                l = str(l).replace('CRITICAL! ', 'Critical. ').replace('Back up with 1 HP!', 'Back up with 1 HP.')
                self.state['Log'].append(l)
                self.said += 1
                self.ev.append({'t': 'log', 'text': l})
        del self.state['Log'][:-300]

    def since(self, mark):
        """What the log has gained since then. Counted, because after 300 lines the log is always 300 long."""
        n = self.said - mark
        return self.state['Log'][-n:] if n else []

    def emit(self, t, **k):
        self.ev.append(dict(k, t=t))

    def flag(self, f):
        return f in self.state['Flags']

    def hero(self, ident):
        return next((c for c in self.state['Party'] if c['Id'] == ident), None)

    def living(self):
        return [c for c in self.state['Party'] if not c.get('Dead')]

    def standing(self):
        return [c for c in self.state['Party'] if fight.up(c)]

    def grit(self, c):
        return int(self.state['Grit'].get(c['Id'], 0))

    def add_grit(self, c, n):
        t = self.state['Table']
        self.state['Grit'][c['Id']] = max(0, min(GRIT_MAX[t], self.grit(c) + n))

    def all_grit(self, n):
        was = {c['Id']: self.grit(c) for c in self.living()}
        for c in self.living():
            self.add_grit(c, n)
        up = [c['Name'] for c in self.living() if self.grit(c) > was[c['Id']]]
        self.log('+%d Grit each.' % n if len(up) == len(was) else ('+%d Grit: %s. The others are full.' % (n, ', '.join(up)) if up else 'Everybody\'s Grit is already full.'))

    def full_grit(self):
        for c in self.state['Party']:
            self.state['Grit'][c['Id']] = GRIT_MAX[self.state['Table']]

    def bed_grit(self):
        """Gandor, 2026-12-22: a bed gives 2 each. Story-heavy keeps the old rule, all of it back."""
        if self.state['Table'] == 'story':
            self.full_grit()
        else:
            self.all_grit(BED_GRIT)

    def hard_day(self):
        """Somebody pushed the pace today, so tonight's camp gives nobody Grit. Story-heavy never minds."""
        return bool(self.state.get('Pushed')) and self.state['Table'] != 'story'

    def dc(self, n):
        """The number to beat, as the table's difficulty has it."""
        d = int(n) + rules.difficulty_dc(self.state)
        return min(DC_CAP, d + MASTER_DC) if self.state['Table'] == 'master' else d

    def stand(self, who, n):
        s = self.state['Standing']
        was, s[who] = s[who], max(-5, min(5, s[who] + n))
        self.log('%s: standing %+d (now %+d).' % (M['Factions'][who], s[who] - was, s[who]) if s[who] != was else '%s: standing %+d, and it goes no further.' % (M['Factions'][who], was))

    def give_bv(self, n, who=None):
        c = who or (self.living() or self.state['Party'])[0]
        chargen.add_item(c, 'Scrap', int(n))
        self.log('%d bv in scrap goes in %s\'s pack.' % (n, c['Name']))

    def wealth(self):
        return barter.wealth(self.state)

    def hand_over(self, n):
        """' You would hand over ...' when the price comes out of what you fight, drink or run on; '' when it is only goods."""
        if self.wealth() < n:
            return ''
        took = barter._pay({'Party': [dict(c, Inventory=dict(c['Inventory'])) for c in self.state['Party']]}, n)
        keep = ['%d %s' % (took[k], k.lower() + ('s' if k == 'Power cell' and took[k] > 1 else '')) for k in ('Ammo', 'Power cell', 'Water') if took.get(k)]
        over = sum(q * float(rules.item(k)['Bv']) for k, q in took.items()) - float(n)
        if over >= 2:                                           # six bv of water for a sack of seeds and a bolt of cloth: say it before, not after (hand play, 0.4.3)
            all_ = [k if q == 1 and k.endswith('s') else '%d %s' % (q, k) for k, q in took.items()]      # Seeds, not '1 Seeds'
            return ' Nobody gives change: %s would go, %s bv too much.' % (' and '.join([', '.join(all_[:-1]), all_[-1]] if len(all_) > 1 else all_), bill._bv(over))
        return ' You would hand over %s for it.' % ' and '.join(keep) if keep else ''

    def pay(self, n):
        """Goods handed over, the trader's way (barter._pay: cheapest first, water last, no change given)."""
        had = self.wealth()
        took = barter._pay(self.state, n)
        over = had - self.wealth() - float(n)
        self.state['Tally']['paid'] += float(n)
        self.log('Paid %s bv: %s.' % (bill._bv(n), ', '.join('%d %s' % (q, k) for k, q in took.items()) or 'nothing'))
        if over >= 2:
            self.log('Nobody out here gives change. That was %s bv over.' % bill._bv(over))

    # ---------------------------------------------------------------- checks, with the odds up front
    def check_parts(self, ch, skill):
        """(parts, advantage) as rules.check works them out."""
        if skill in rules.ABIL:
            parts = [(rules.amod(ch, skill), skill)]
            if rules.sickness(ch):
                parts.append((-rules.sickness(ch), 'Sick %d' % rules.sickness(ch)))
            return parts + rules.hungry_parts(ch), 0
        adv = 1 if rules.has_adv(ch, skill) else 0
        if skill == 'Stealth' and rules.overloaded(ch):
            adv = 0 if adv > 0 else -1
        return rules.skill_parts(ch, skill), adv

    def best(self, skill):
        def score(c):
            p, a = self.check_parts(c, skill)
            return plus(p) + 4 * a
        return max(self.standing() or self.living(), key=score)

    def check_odds(self, ch, skill, dc):
        p, a = self.check_parts(ch, skill)
        return dice.odds_adv(p, self.dc(dc), a)

    def ask_check(self, ch, skill, dc, what, then):
        parts, adv = self.check_parts(ch, skill)
        self.ask({'Kind': 'check', 'Who': ch['Id'], 'Label': '%s: %s (%s)' % (ch['Name'], skill, what), 'Parts': parts, 'Dc': self.dc(dc), 'Against': 'DC',
                  'Adv': adv, 'Then': then, 'Stage': True})

    # ---------------------------------------------------------------- a roll in hand
    def ask(self, p):
        """Every d20 the party throws goes through here: thrown at once when the table rolls, held for a click or a typed
        number when the player rolls their own; then the offer of Grit, after the die is seen."""
        p.setdefault('Die', 20)
        p.setdefault('Adv', 0)
        p['Phase'] = 'throw'
        self.state['Pend'] = p
        if self.state['Dice'] == 'app':
            self.throw()

    def throw(self, face=None):
        p = self.state['Pend']
        if p['Kind'] == 'damage':
            return self._damage_in(face)
        note = ''
        if p.get('Many'):                                      # initiative: one throw for the whole party, or your own dice one at a time
            faces = p.setdefault('Faces', {})
            left = [i for i in p['Many'] if i not in faces]
            if face is not None:
                faces[left.pop(0)] = int(face)
            else:
                faces.update({i: rng.randint(1, 20) for i in left})
                left = []
            if left:
                return None
            self.state['Pend'] = None
            return self._then(p['Then'], faces=faces)
        if p['Die'] != 20:
            face = int(face) if face else rng.randint(1, p['Die'])
            self.state['Pend'] = None
            self.emit('die', who=p.get('Who', ''), sides=p['Die'], face=face, total=face + p.get('Plus', 0), label=p['Label'], ok=None)
            return self._then(p['Then'], face=face)
        if face is None:
            face, note = rules.d20(p['Adv'])
        p['Face'], p['Note'] = int(face), note
        ok = dice.passed(p['Face'], p['Parts'], p['Dc'])
        self.emit('die', who=p['Who'], sides=20, face=p['Face'], total=dice.total(p['Face'], p['Parts']), need=p['Dc'], label=p['Label'], ok=ok, stage=p.get('Stage', False))
        c = self.hero(p['Who'])
        if not ok and p['Face'] != 1 and c and self.grit(c) > 0 and dice.total(p['Face'], p['Parts']) + STEADY >= p['Dc']:
            p['Phase'] = 'grit'
            return None
        return self.settle(False)

    def settle(self, steady):
        p = self.state['Pend']
        self.state['Pend'] = None
        parts = [tuple(x) for x in p['Parts']]
        if steady:
            c = self.hero(p['Who'])
            self.state['Grit'][c['Id']] = self.grit(c) - 1
            self.state['Tally']['grit'] += 1
            parts.append((STEADY, 'Steady Hand'))
            self.emit('grit', who=c['Id'], left=self.grit(c))
        ok = dice.passed(p['Face'], parts, p['Dc'])
        if p['Kind'] != 'death' or steady:                      # Ashfall's death save writes its own line
            self.log(*dice.check_lines(p['Label'], p['Face'], parts, p['Dc'], against=p.get('Against', 'DC'), win='HIT' if p['Kind'] == 'attack' else 'SUCCESS',
                                   lose='MISS' if p['Kind'] == 'attack' else 'FAILED', note=p.get('Note', '')))
        return self._then(p['Then'], ok=ok, face=p['Face'], steady=steady)

    def _then(self, then, **k):
        name, args = then[0], then[1:]
        return getattr(self, '_on_' + name)(*args, **k)

    # ================================================================ options and do
    def options(self):
        p = self.state['Pend']
        if p:
            return self._pend_options(p)
        if self.raising():
            return self._raise_opts()
        return getattr(self, '_opt_' + self.state['Mode'])()

    def raising(self):
        """Somebody has grown and nobody has said how yet: asked as soon as the table is quiet."""
        return bool(self.state['Raise']) and self.state['Mode'] in ('hub', 'travel', 'card') and not self.state['Shop']

    def do(self, cmd):
        """One choice. Returns the events it made."""
        self.ev = []
        opts = {o['id']: o for o in self.options()}
        verb, _, rest = str(cmd).partition(':')
        o = opts.get(cmd)
        if o is not None and o.get('why'):
            self.log(o['why'])
            return self.ev
        if self.state['Pend']:
            self._pend_do(verb, rest)
        elif verb == 'raise' and self.raising():
            self._raise_do(rest)
        elif o is None and verb not in ('go', 'move', 'atk', 'pow', 'name', 'item'):
            raise ValueError('not a choice now: %s (mode %s)' % (cmd, self.state['Mode']))
        else:
            getattr(self, '_do_' + self.state['Mode'])(verb, rest)
        if self.state['Mode'] in ('hub', 'travel', 'card') and not self.state['Pend']:
            self.cells()
        self.state['Draws'] = rng.state()['Draws']
        return self.ev

    def _pend_options(self, p):
        if p['Phase'] == 'grit':
            c = self.hero(p['Who'])
            t = dice.total(p['Face'], p['Parts'])
            return [opt('steady', 'Steady Hand: spend 1 Grit, %d becomes %d' % (t, t + STEADY), 'It needs %d. %s has %d Grit.' % (p['Dc'], c['Name'], self.grit(c)), group='Roll'),
                    opt('leave', 'Let it stand', 'Keep the Grit.', group='Roll')]
        if p.get('Many'):
            left = [i for i in p['Many'] if i not in p.get('Faces', {})]
            out = [opt('roll', 'Throw for the party' if len(left) == len(p['Many']) else 'Throw for the rest', 'One d20 each, for who acts when.', group='Roll')]
            who = self.hero(left[0])['Name']
            return out + [opt('roll:%d' % n, str(n), '%s: your own die came up %d.' % (who, n), group='Number') for n in range(1, 21)]
        lo, hi = p.get('Lo', 1), p.get('Hi', p['Die'])
        out = [opt('roll', 'Throw the %s' % (p.get('Expr') or 'd%d' % p['Die']), p['Label'], group='Roll')]
        two = '' if not p.get('Adv') else (' Roll two and keep the %s.' % ('higher' if p['Adv'] > 0 else 'lower'))
        for n in range(lo, hi + 1):
            out.append(opt('roll:%d' % n, str(n), 'Your own die came up %d.%s' % (n, two), group='Number'))
        return out

    def _pend_do(self, verb, rest):
        p = self.state['Pend']
        if p['Phase'] == 'grit':
            return self.settle(verb == 'steady')
        return self.throw(int(rest) if rest else None)

    def page(self):
        if self.raising() and not self.state['Pend']:
            return self._raise_page()
        return getattr(self, '_page_' + self.state['Mode'])()

    # ================================================================ the welcome
    def _page_welcome(self):
        w, s = M['Welcome'], self.state['Step']
        ask = {'difficulty': 'How would you like the story?', 'ironman': 'Ironman? With it on, a hero who fails three death saves is gone for good. With it off, the scouts bring everybody back.',
               'dice': 'And who rolls the dice?'}[s]
        return {'title': w['Title'], 'text': (w['Hello'] + '\n\n' if s == 'difficulty' else '') + ask}

    def _opt_welcome(self):
        w, s = M['Welcome'], self.state['Step']
        if s == 'difficulty':
            return [opt('diff:' + k, v[0], v[1]) for k, v in w['Difficulty'].items()]
        if s == 'ironman':
            return [opt('iron:no', 'Off: everyone comes back', 'The usual table.'), opt('iron:yes', 'On: the dead stay dead', 'Only Master offers this.')]
        return [opt('dice:' + k, v[0], v[1]) for k, v in w['Dice'].items()]

    def _do_welcome(self, verb, rest):
        st = self.state
        if verb == 'diff':
            st['Table'] = rest
            st['Difficulty'] = 'easy' if rest == 'story' else 'normal'
            st['Step'] = 'ironman' if rest == 'master' else 'dice'
        elif verb == 'iron':
            st['Ironman'] = rest == 'yes'
            st['Step'] = 'dice'
        elif verb == 'dice':
            st['Dice'] = rest
            st['Mode'], st['Step'] = 'party', 'lead'
            for i, p in enumerate(chargen.PREMADES):
                c = chargen.finish(chargen.premade_draft(p), p['Name'].lower())
                c['Standee'] = p['Name'].lower()
                st['Bench'].append(c)

    # ================================================================ the party
    def _page_party(self):
        st = self.state
        if st['Step'] == 'lead':
            return {'title': 'Who leads?', 'text': 'Five wanderers owe Doc Sallow money together. Take one of them as your own, or build somebody new. The others can still come.'}
        lines = ['%s, %s %s. HP %d, AC %d.%s' % (c['Name'], rules.get('Origins', c['Origin'])['Name'], rules.get('Roles', c['Role'])['Name'], c['Hp']['max'], rules.armor_class(c)[0], ' Leads.' if i == 0 else '') for i, c in enumerate(st['Party'])]
        return {'title': 'Around the table (%d of %d)' % (len(st['Party']), PARTY_MAX), 'text': '\n'.join(lines) + '\n\nEverybody\'s skills, feats and packs are on the Sheets.'}

    def _opt_party(self):
        st = self.state
        if st['Step'] == 'lead':
            plays = {p['Name'].lower(): p for p in chargen.PREMADES}
            out = [opt('lead:' + c['Id'], '%s, %s %s' % (c['Name'], rules.get('Origins', c['Origin'])['Name'], rules.get('Roles', c['Role'])['Name']),
                       plays[c['Id']]['Plays'] + '\n' + chargen.summary(c)) for c in st['Bench']]
            return out + [opt('build', 'Build your own, step by step', 'Origin, role, background, abilities, mutations, skills, look and name: Radfall\'s own character maker.')]
        out = [opt('go:start', 'Deal us in', 'Doc Sallow is waiting with the bill.')]
        for c in st['Party'][1:]:
            out.append(opt('home:' + c['Id'], 'Send %s home' % c['Name'], chargen.summary(c)))
        full = len(st['Party']) >= PARTY_MAX
        for c in st['Bench']:
            out.append(opt('call:' + c['Id'], 'Call %s over' % c['Name'], chargen.summary(c), 'The table seats %d.' % PARTY_MAX if full else ''))
        return out

    def _seat(self, lead):
        st = self.state
        st['Bench'] = [c for c in st['Bench'] if c is not lead]
        st['Party'] = [lead] + st['Bench'][:PARTY_MAX - 1]
        st['Bench'] = st['Bench'][PARTY_MAX - 1:]
        lead['Bot'] = False
        for c in st['Party'] + st['Bench']:
            st['Grit'][c['Id']] = GRIT_START[st['Table']]
        st['Step'] = 'seats'

    def _do_party(self, verb, rest):
        st = self.state
        if verb == 'lead':
            self._seat(next(c for c in st['Bench'] if c['Id'] == rest))
        elif verb == 'build':
            st['Draft'] = chargen.new_draft()
            st['Mode'], st['Step'] = 'create', 'origin'
        elif verb == 'home':
            c = self.hero(rest)
            st['Party'].remove(c)
            st['Bench'].append(c)
        elif verb == 'call':
            c = next(x for x in st['Bench'] if x['Id'] == rest)
            st['Bench'].remove(c)
            st['Party'].append(c)
        elif verb == 'go':
            for c in st['Party'] + st['Bench']:
                st['Grit'][c['Id']] = GRIT_START[st['Table']]
            bill.book(st)
            st['Debt'] = float(M['Prices']['Debt'])
            st['Known'] = []
            self._look(1)
            self._roll_weather(False)
            st['Mode'], st['Place'] = 'hub', 'clinic'
            st['Say'] = M['Hub']['First']
            self.log('Day 1. The Clinic\'s ledger: %s bv owed.' % bill._bv(st['Debt']))
            self._new_board()

    # ================================================================ building your own (chargen's seven steps)
    STEPS = ['origin', 'stock', 'modules', 'role', 'background', 'abilities', 'free', 'mutations', 'skills', 'look', 'name']

    def _wants(self, step):
        d = self.state['Draft']
        o = rules.get('Origins', d['Origin']) if d['Origin'] else {}
        if step == 'stock':
            return bool(o.get('Stocks'))
        if step == 'modules':
            return d['Origin'] == 'machine'
        if step == 'free':
            return d['Origin'] == 'pure'
        if step == 'mutations':
            c = chargen.mutation_counts(d)
            return bool(c['physical'] + c['mental']) or d['Role'] == 'psion'
        return True

    def _move_step(self, by):
        st = self.state
        i = self.STEPS.index(st['Step']) + by
        while 0 <= i < len(self.STEPS) and not self._wants(self.STEPS[i]):
            i += by
        if i < 0:
            st['Mode'], st['Step'], st['Draft'] = 'party', 'lead', None
            return
        st['Step'] = self.STEPS[min(i, len(self.STEPS) - 1)]
        d = st['Draft']
        if by > 0 and st['Step'] == 'abilities':
            chargen.use_array(d)
        if by > 0 and st['Step'] == 'skills' and not d['Skills']:
            _, n, frm = chargen.skill_rules(d)
            seen = asks(M)
            d['Skills'] = sorted(frm, key=lambda k: -seen[k])[:n]     # what this road asks for most, not the first on Ashfall's list: Driving is asked for once
            chargen.auto_skills(d)
        if st['Step'] == 'look' and not d['Form']:
            from ashfall import form
            d['Form'] = form.default(d['Origin'], d['Role'], '', d['Stock'])        # what you see on the table is what you get, touched or not

    @staticmethod
    def skill_word(k):
        n = asks(M)[k]
        return '%s This road asks for it %s.' % (SKILLS[k], 'often' if n >= 10 else 'now and then' if n >= 4 else 'hardly ever')

    def _page_create(self):
        d, s = self.state['Draft'], self.state['Step']
        tips = {'origin': 'Who were your people? Pick the one you would like to play, not the strongest.', 'stock': 'What kind of beast were they, once?', 'modules': 'Two system modules came with the body. Which two?',
                'role': 'What do you do when it goes wrong?', 'background': 'Where were you before the road?', 'abilities': 'Six numbers. Your role leans on %s.' % ' and '.join(rules.get('Roles', d['Role'])['Key'] if d['Role'] else ['one']),
                'free': 'Old blood: +1 to two abilities. Which two?', 'mutations': 'The Glow wrote on you. ' + ('Roll, and read. At the master\'s table you keep what comes.' if self.state['Table'] == 'master' else 'Roll, read, and change one if you must.'), 'skills': 'What are you good at? A trained skill is +%d at level 1, and more as you go.' % rules.prof(1),
                'look': 'How does the world see you? This is you on the table. ' + ('Only the goggles change a rule: dust spoils your aim half as much.' if d['Role'] == 'tinker' else 'None of it changes a rule.'), 'name': 'And what do they call you? Type a name, or take one of these.'}
        text = tips[s]
        if s == 'abilities':
            text += '\n\n' + '   '.join('%s %d' % (a, d['Base'][a]) for a in rules.ABIL)
            if d['Method'] == 'pointbuy':
                text += '\n%d of %d points spent.' % (chargen.cost(d['Base']), chargen.BUDGET)
            elif d['Method'] == 'oldschool':
                text += '\nThe dice gave you %s, laid out for your role.' % ', '.join(str(n) for n in sorted(d['Pool'], reverse=True))
        if s == 'mutations':
            for m in d['Mutations']:
                x = rules.get('Mutations', m)
                text += '\n\n%s. %s\nQuirk: %s' % (x['Name'], x['Power'], x['Quirk'])
        if s == 'skills':
            fixed, n, _ = chargen.skill_rules(d)
            text += '\n\nFrom your background: %s.\nPicked %d of %d.' % (', '.join(fixed), len(d['Skills']), n)
        n = [x for x in self.STEPS if self._wants(x)]
        return {'title': 'Build your own: ' + (s if s == 'origin' else '%s (%d of %d)' % (s, n.index(s) + 1, len(n))), 'text': text}     # how many steps there are hangs on the origin

    NAMES = ['Wren', 'Harrow', 'Odd', 'Marlo', 'Teasel', 'Corvane', 'Pike', 'Ives']

    def _opt_create(self):
        d, s, c = self.state['Draft'], self.state['Step'], rules.content()
        out = []
        nxt = opt('next', 'Next', '')
        if s == 'origin':
            out = [opt('set:' + o['Id'], o['Name'], o['Pitch'] + '\n' + '\n'.join(o['Traits'])) for o in c['Origins']]
        elif s == 'stock':
            out = [opt('set:' + x['Id'], x['Name'], x['Gift']) for x in rules.get('Origins', 'beast')['Stocks']]
        elif s == 'modules':
            out = [opt('mod:' + x['Id'], ('[x] ' if x['Id'] in d['Modules'] else '[  ] ') + x['Name'], x['Text']) for x in c['Modules']]
            out.append(dict(nxt, why='' if len(d['Modules']) == 2 else 'Pick two modules.'))
        elif s == 'role':
            out = [opt('set:' + x['Id'], x['Name'], x['Pitch'] + '\n' + x['Feature'] + '\nHit die d%d. Saves: %s. Starts with: %s.' % (x['HitDie'], ', '.join(x['Saves']), ', '.join(x['Gear']))) for x in c['Roles']]
        elif s == 'background':
            out = [opt('set:' + x['Id'], x['Name'], x['Pitch'] + '\nSkills: %s. Goods: %s.' % (', '.join(x['Skills']), ', '.join('%d %s' % (q, k) for k, q in x['Goods'].items()))) for x in c['Backgrounds']]
        elif s == 'abilities':
            out = [opt('array', 'Standard array', '15, 14, 13, 12, 10, 8, laid out for your role.'), opt('buy', 'Point buy', '27 points, 8 to 15.'),
                   opt('old', 'Old School', '4d6, drop the lowest, six times. Press it again for six new ones.')]
            if d['Method'] == 'pointbuy':
                for a in rules.ABIL:
                    out += [opt('up:' + a, a + ' +', ABILS[a], group='Points'), opt('down:' + a, a + ' -', ABILS[a], group='Points')]
            else:
                pick = self.state.get('Swap')
                out += [opt('swap:' + a, ('Swap %s %d' if pick is None else ('%s %d, for which?' if pick == a else 'For %s %d')) % (a, d['Base'][a]), ABILS[a] + ' Pick two to trade places.', group='Swap') for a in rules.ABIL]
            out.append(nxt)
        elif s == 'free':
            out = [opt('free:' + a, ('[x] ' if a in d['FreeAbil'] else '[  ] ') + a, ABILS[a]) for a in rules.ABIL]
            out.append(dict(nxt, why='' if len(d['FreeAbil']) == 2 else 'Pick two abilities.'))
        elif s == 'mutations':
            if not d['Mutations']:
                out = [opt('mutate', 'Roll your mutations', 'One d40 for each.')]
            else:
                if chargen.can_reroll(d, {'Difficulty': 'master' if self.state['Table'] == 'master' else ''}):
                    out = [opt('again:' + m, 'Second Chance: reroll %s' % rules.get('Mutations', m)['Name'], 'Once per character. You take what comes.') for m in d['Mutations']]
                out.append(nxt)
        elif s == 'skills':
            fixed, n, frm = chargen.skill_rules(d)
            out = [opt('skill:' + k, ('[x] ' if k in d['Skills'] else '[  ] ') + '%s (%s)' % (k, c['Skills'][k]), self.skill_word(k)) for k in frm]
            out.append(dict(nxt, why='' if len(d['Skills']) == n else 'Pick %d skills.' % n))
        elif s == 'look':
            from ashfall import form
            f = d['Form'] or form.default(d['Origin'], d['Role'], '', d['Stock'])
            out = [opt('look:' + k, '%s: %s' % (form.WORDS.get(k, k), f.get(k, v[0])), 'Click for the next one: ' + ', '.join(v)) for k, v in form.parts(d['Origin'], d['Role'])] + [nxt]
        elif s == 'name':
            out = [opt('name:' + n, n, '') for n in self.NAMES]
        out.append(opt('prev', 'Back', '', group='Nav'))
        return out

    def _do_create(self, verb, rest):
        st, d = self.state, self.state['Draft']
        s = st['Step']
        if verb == 'prev':
            return self._move_step(-1)
        if verb == 'next':
            return self._move_step(1)
        if verb == 'set':
            if s == 'origin':
                chargen.set_origin(d, rest)
                d['Form'] = None
            elif s == 'stock':
                chargen.set_origin(d, 'beast', rest)
            elif s == 'role':
                chargen.set_role(d, rest)
                d['Form'] = None
            elif s == 'background':
                chargen.set_background(d, rest)
            return self._move_step(1)
        if verb in ('mod', 'free'):
            have, key = (d['Modules'], 'Modules') if verb == 'mod' else (d['FreeAbil'], 'FreeAbil')
            d[key] = [m for m in have if m != rest] if rest in have else (have + [rest])[-2:]
        elif verb == 'array':
            chargen.use_array(d)
        elif verb == 'buy':
            chargen.use_point_buy(d)
        elif verb == 'old':
            self.log(*chargen.roll_old_school(d))
        elif verb in ('up', 'down'):
            self.log(chargen.bump(d, rest, 1 if verb == 'up' else -1))
        elif verb == 'swap':
            a = st.pop('Swap', None)
            if a is None:
                st['Swap'] = rest
            elif a != rest:
                chargen.swap(d, a, rest)
        elif verb == 'mutate':
            self.log(*chargen.roll_mutations(d))
        elif verb == 'again':
            self.log(*chargen.reroll(d, rest))
        elif verb == 'skill':
            self.log(chargen.toggle_skill(d, rest))
        elif verb == 'look':
            from ashfall import form
            f = d['Form'] or form.default(d['Origin'], d['Role'], '', d['Stock'])
            v = dict(form.parts(d['Origin'], d['Role']))[rest]
            f[rest] = v[(v.index(f[rest]) + 1) % len(v)] if f.get(rest) in v else v[0]
            d['Form'] = f
        elif verb == 'name' and rest.strip():
            d['Name'] = rest.strip()[:18]
            c = chargen.finish(d, 'you')
            c['Standee'] = own.name(c['Form'])                      # their own look on the table: a rootfolk Rover used to be Tally, and Tally twice
            st['Bench'].insert(0, c)
            st['Mode'], st['Draft'] = 'party', None
            self._seat(c)

    # ================================================================ Cinder Hollow
    def _page_hub(self):
        st = self.state
        if st['Shop']:
            sh = barter.shops()[st['Shop']['Id']]
            here = M['Hub']['cart'] if st['Town'] == 'camp' else [sh['Name'], sh['Text']]       # at Halfway Fire it is a cart, and not a counter in the Hollow
            return {'title': here[0], 'text': '%s\n\nYou carry %d bv in goods. Prices are %d%% in your favour.' % (st['Shop'].get('Last') or here[1], self.wealth(), st['Shop']['Deal']), 'who': ''}
        p = st['Place']
        if not p:
            return {'title': '%s, day %d' % (self.town()['Name'], st['Day']), 'text': '\n\n'.join(x for x in (st['Say'] or M['Arrive'][st['Town']], self.next_line()) if x)}
        t = M['Hub'][p]
        text = st['Say'] or t[1]
        if p == 'clinic' and not st['Say']:
            text += '\n\nThe ledger says %s.' % ('%s bv' % bill._bv(st['Debt']) if st['Debt'] > 0 else 'nothing, in a careful hand')
            text += '\n\n' + (M['Hub']['PellAfter'] if self.flag('pell-home') else M['Hub']['Pell'].replace('Bix', next((c['Name'] for c in st['Party'] if c['Origin'] == 'machine'), 'Bix')))
        if p == 'yard' and not st['Say']:
            paid = '\n\n"That is a road again," he says. "The Gate is the other half of it. It will keep until you have slept."'
            text += '\n\n' + M['Hub']['Bardon'] if not self.flag('contract') else paid if self.flag('contract-paid') else '\n\n"The Tollhouse," he says. "Then the Gate. In that order, if you like living."'
        more = '' if st['Say'] else self._say_place(p)
        return {'title': t[0], 'text': text + ('\n\n' + more if more else ''), 'who': {'clinic': 'doc_sallow', 'yard': 'bardon', 'scope': 'bardon', 'office': 'suttner', 'crane': 'crake', 'shed': 'eleven'}.get(p, '')}

    def _friends(self):
        """Who owns the beds here: the Circle in the Garden, the Commons' arrangement everywhere else."""
        return self.state['Standing']['root' if self.state['Town'] == 'garden' else 'commons'] >= 3

    def _bed(self):
        return 0 if self._friends() else M['Prices']['Bed'] * len([c for c in self.living()])

    def _clinic(self, n):
        return n * 0.75 if self._friends() else n

    def _need_bv(self, n):
        return '' if self.wealth() >= n else 'That is %s bv and you carry %d.' % (bill._bv(n), self.wealth())

    def _opt_hub(self):
        st, pr = self.state, M['Prices']
        if st['Shop']:
            return self._opt_shop()
        p = st['Place']
        if not p:
            return [opt('place:' + k, M['Hub'][k][0], M['Hub'][k][1]) for k in self.PLACES]
        out = []
        owed = bill.book(st)['Owed']
        if self.does('bed'):
            b = self._bed()
            shut = 'The tarps are not for you tonight, says Peck. Ask again when it is dry.' if st['Town'] == 'garden' and st['Standing']['root'] <= -3 and st['Weather'] == 'acid' else ''
            out.append(opt('bed', 'Sleep here (%s)' % (('free: you are friends of the house' if st['Town'] in ('hollow', 'garden') else 'free: the Commons have an arrangement here') if not b else '%s bv' % bill._bv(b)), 'A night. All HP and powers back, %s. Day %d becomes day %d.' % ('all Grit back' if st['Table'] == 'story' else '%d Grit each' % BED_GRIT, st['Day'], st['Day'] + 1) + (self.hand_over(b) if b else ''), shut or self._need_bv(b)))
        if self.does('bench'):
            for c in st['Bench']:
                out.append(opt('call:' + c['Id'], 'Ask %s along' % c['Name'], chargen.summary(c), 'The table seats %d.' % PARTY_MAX if len(st['Party']) >= PARTY_MAX else ''))
            for c in st['Party'][1:]:
                if len(st['Party']) > 1:
                    out.append(opt('home:' + c['Id'], '%s stays here for now' % c['Name'], 'They will be here when you come back.'))
        if self.does('debt'):
            if st['Debt'] > 0:
                d = st['Debt']
                out.append(opt('debt:all', 'Pay the ledger: %s bv' % bill._bv(d), 'You carry %d bv in goods. Paying it off is +1 with the Commons.' % self.wealth() + self.hand_over(d), self._need_bv(d)))
                if d > 6:
                    out.append(opt('debt:6', 'Pay 6 bv of it', 'Every bit gets written down.' + self.hand_over(6), self._need_bv(6)))
        if self.does('flush'):
            for c in self.living():
                s = rules.sickness(c)
                if c.get('Rads') and not rules.has(c, 'rad_immune'):
                    cost = self._clinic(pr['Flush2'] if s >= 2 else pr['Flush1'])
                    out.append(opt('flush:' + c['Id'], 'Flush the Glow out of %s: %s bv%s' % (c['Name'], bill._bv(cost), ', and a day' if s >= 2 else ''), 'Rads %d. Sick at %d.' % (c['Rads'], rules.tune('Glow', 'Sick1', 10)) + self.hand_over(cost), self._need_bv(cost)))
            hurt = [c for c in self.living() if c['Hp']['cur'] < c['Hp']['max']]
            if hurt:
                cost = self._clinic(2 * len(hurt))
                out.append(opt('patch', 'Get everyone patched up: %s bv' % bill._bv(cost), 'Full HP, no night lost.' + self.hand_over(cost), self._need_bv(cost)))
        if self.does('cistern'):
            if 'cistern-done' not in st['Flags']:
                out.append(opt('card:cistern', 'Ask about the humming tank', 'A side job for the Commons. It comes off your bill.'))
            if 'ledger' not in st['Lore']:
                out.append(opt('ledger', 'Read the first page of the ledger', 'It is on a chain, but it is not locked.'))
        for d in self.town()['Places'][p]:
            if d.startswith('shop:'):
                out.append(opt(d, 'Trade', '%s. Goods for goods. A Speaker haggles, once a day.' % barter.shops()[d[5:]]['Name']))
        if self.does('settle'):
            if owed > 0:
                have = sum(bill.worth(k) * c['Inventory'].get(k, 0) for k in bill.FIRST for c in self.living())
                if have > 0:                                           # wages paid out in town: the gate only takes the bill as you come in
                    out.append(opt('settle:packs', 'Pay the food bill: %s of %s bv' % (bill._bv(min(have, owed)), bill._bv(owed)) if have < owed else 'Pay the food bill: %s bv' % bill._bv(owed), 'Out of the scrap and food in your packs.'))
                for it, worth, c in bill.can_pay_with(st)[:4]:
                    out.append(opt('settle:' + it, 'Settle the food bill with %s (%s bv)' % (it, bill._bv(worth)), 'Still owed: %s bv.' % bill._bv(owed)))
        if self.does('jobs'):
            shut = 'The board is shut to you until the food bill is paid.' if bill.board_shut(st) else ''
            if st['Job'] and st['Job']['Map'] != self._town_map():
                j = st['Job']                                              # done, and paid somewhere else: giving it back is giving the pay away, so it says so
                out.append(opt('drop', 'Let the %s pay go: %d bv' % (j['Name'], j['Due']) if j.get('Ready') else 'Give the %s job back' % j['Name'], j['Text'] + (' You carry one job at a time.' if j.get('Ready') else '')))
            elif st['Job']:
                j = st['Job']
                if j.get('Ready'):
                    out.append(opt('turnin', 'Turn in the %s job: %d bv' % (j['Name'], j['Due']), j['Text']))
                else:
                    out.append(opt('drop', 'Give the %s job back' % j['Name'], j['Text']))
            else:
                for i, j in enumerate(st['Board']):
                    if j['Map'] == self._town_map():
                        out.append(opt('job:%d' % i, '%s: pays %d bv' % (j['Name'], j['Pay']), j['Text'], shut))
        if self.does('filter'):
            breath = [c for c in self.living() if c['Origin'] != 'machine']
            n = len(breath) - st['Filters']
            if n > 0:
                out.append(opt('filter', 'Filter scrubbers for %d: %s bv' % (n, bill._bv(n * pr['Filter'])), 'Ash-Fall will not slow you down.' + self.hand_over(n * pr['Filter']), self._need_bv(n * pr['Filter'])))
        if self.does('bottles'):
            out.append(opt('bottles', 'Fill the bottles: %d water, %d bv' % (BOTTLES, BOTTLES), self.dry_line() + self.hand_over(BOTTLES), self._need_bv(BOTTLES)))
        if self.does('cakes'):
            out.append(opt('cakes', 'Squash-cakes and jerky, six for 3 bv', 'They count toward the food bill.' + self.hand_over(3), self._need_bv(3)))
        if self.does('mend'):
            for c in self.living():
                for it in sorted((c.get('Wear') or {})):
                    if c['Inventory'].get(it, 0) > 0:
                        who, sk, pct = wear.odds(st, c, it)
                        out.append(opt('mend:%s:%s' % (c['Id'], it), 'Mend %s\'s %s%s (%s %d%%)' % (c['Name'], it, wear.tag(c, it), who['Name'], pct), 'Two scrap on the anvil. A natural 1 breaks it.', '' if wear.can_mend(st, c, it) else 'It takes 2 scrap.', pct))
        if self.does('bardon'):
            if not self.flag('contract'):
                out.append(opt('contract', 'Take the Glass Road contract: it pays 30 bv', 'Open the road, any way you like. Paid when you come back to say so.'))
            elif self.flag('toll-clear') and not self.flag('contract-paid'):
                out.append(opt('collect', 'The road is open: collect 30 bv', 'He counts it out before you finish the sentence.'))
            if not self.flag('map'):
                c = M['Prices']['Map']
                out.append(opt('map', 'Buy his map of the Glass Road: %d bv' % c, 'Shows the road and everything beside it.' + self.hand_over(c), self._need_bv(c)))
        for d in self.town()['Places'][p]:
            out += self._act2_opts(d) + self._act3_opts(d) + self._act4_opts(d)
        if self.does('depart'):
            out.append(opt('depart', {'hollow': 'Take the road east', 'limewash': 'Go east, onto the salt', 'saltpan': 'Go out onto the salt', 'garden': 'Go down onto the basin floor', 'camp': 'Go up the hill'}[st['Town']], 'Today: %s. %s %s' % (M['Weather'][st['Weather']]['Name'], M['Weather'][st['Weather']]['Map'], self.dry_line())))
        out.sort(key=lambda o: o['id'].startswith(('call:', 'home:')))          # who comes along goes under what the place does: the Flush was below the fold (hand play, 0.4.5)
        out.append(opt('street', 'Back to the camp' if self.state['Town'] == 'camp' else 'Back to the street', '', group='Nav'))
        return out

    def _opt_shop(self):
        st = self.state
        out = []
        for it in self._treats():                                    # three good things, one of each: Clem does not know what they are, and prices them like it
            x = rules.item(rules.item(it)['Becomes'])
            who, was = self._treat_for(x)
            p = barter.price_buy(st, it)
            shots = ' %d shots in it, and nothing here that fills it again.' % x['Charges'] if x.get('Charges') else ''
            out.append(opt('buy:' + it, 'Buy %s: %d bv' % (it, p), '%s %s: %s%s %s would have it%s There is only the one.%s' % ('They are' if x['Kind'] == 'armor' else 'It is a', x['Id'].lower() if x['Kind'] == 'armor' else x['Id'], item_line(x), shots, who['Name'], was, self.hand_over(p)), self._need_bv(p)))
        extra = ['Ammo'] if st['Town'] == 'garden' else []             # nothing in the basin sold a cartridge, and the big fight there takes thirty (hand play, 0.4.5)
        for it in barter.shops()[st['Shop']['Id']]['Stock'] + extra:
            p = barter.price_buy(st, it)
            x = rules.item(it)
            other = self.wealth() - int(sum(c['Inventory'].get(it, 0) for c in st['Party']) * float(x['Bv']) if x['Kind'] == 'goods' else 0)
            out.append(opt('buy:' + it, 'Buy %s: %d bv' % (it, p), item_line(x) + self.hand_over(p), self._need_bv(p) or ('' if other >= p else 'You would be paying for it with itself.')))
            if it in TENS:
                out.append(opt('buy:%s:10' % it, 'Buy 10 %s: %d bv' % (it, 10 * p), item_line(x) + self.hand_over(10 * p), self._need_bv(10 * p) or ('' if other >= 10 * p else 'You would be paying for it with itself.')))
        seen = set()
        for c in self.living():
            for it, q in sorted(c['Inventory'].items()):
                if q > 0 and it not in seen and it not in set((c.get('Equipped') or {}).values()) and it != 'Scrap' and barter.price_sell(st, it) > 0:
                    seen.add(it)
                    out.append(opt('sell:%s:%s' % (c['Id'], it), 'Sell %s: %d scrap' % (it, barter.price_sell(st, it)), '%s has %d.' % (c['Name'], q), group='Sell'))
        out.append(opt('unshop', 'Done trading', '', group='Nav'))
        return out

    def _treats(self):
        """What Clem carried north to Halfway Fire and has not sold yet (Dexter's wish, Gandor's yes)."""
        st = self.state
        return [t for t in TREATS if t not in st.get('Treats', [])] if st['Town'] == 'camp' and st['Mode'] == 'hub' else []

    def _treat_for(self, x):
        """(who gets the most out of it, what they have now)."""
        up = self.living()
        if x['Kind'] == 'armor':
            def worn(c):
                return rules.armor_class(dict(c, Equipped=dict(c['Equipped'], armor=x['Id']), Inventory=dict(c['Inventory'], **{x['Id']: 1})))[0]
            who = max(up, key=lambda c: worn(c) - rules.armor_class(c)[0])
            return who, ': AC %d now, and %d in it.' % (rules.armor_class(who)[0], worn(who))
        best = lambda c: max(fight.dice_average(a['Dice']) for a in self.attacks(c) if not a.get('Power'))
        taken = {k for t in self.state.get('Treats', []) for k in [rules.item(t)['Becomes']]}
        who = max(up, key=lambda c: (not any(k in c['Inventory'] for k in taken if rules.item(k)['Kind'] == 'weapon'), rules.amod(c, x['Abil']) * 2 - best(c)))
        a = max((a for a in self.attacks(who) if not a.get('Power')), key=lambda a: fight.dice_average(a['Dice']))
        return who, ', beside the %s, %s.' % (a['Name'].lower(), a['Dice'])

    def _do_shop(self, verb, rest):
        st = self.state
        if verb == 'unshop':
            st['Shop'] = None
            if st['Mode'] == 'card':
                self._leave_card()
        elif verb == 'buy':
            rest, _, many = rest.partition(':')
            x = rules.item(rest)
            who = st['Party'][0]
            if many:
                n, p = int(many), barter.price_buy(st, rest)        # one armful, paid once: ten times over would round up ten times
                if self._need_bv(n * p):
                    return
                paid = barter._pay(st, n * p)
                chargen.add_item(who, rest, n)
                st['Shop']['Last'] = 'You have %d more %s.' % (n, rest.lower())
                return self.log('Bought %d %s for %d bv (paid: %s).' % (n, rest, n * p, ', '.join('%d %s' % (q, k) for k, q in paid.items())))
            if rest in self._treats():
                st['Treats'] = st.get('Treats', []) + [rest]
                x = rules.item(x['Becomes'])
                who, _ = self._treat_for(x)
                self.log(*barter.buy(st, who, rest))
                del who['Inventory'][rest]
                chargen.add_item(who, x['Id'], 1)
                rest = x['Id']
                if x['Kind'] == 'weapon':
                    st['Shop']['Last'] = 'It is a %s. %s has it, and taking it up in a fight is free.' % (rest, who['Name'])
                    return self.log(st['Shop']['Last'])
                who['Equipped']['armor'] = rest
                st['Shop']['Last'] = 'They are %s, and %s puts them on. AC %d.' % (rest.lower(), who['Name'], rules.armor_class(who)[0])
                return self.log(st['Shop']['Last'])
            st['Shop']['Last'] = 'You have the %s.' % rest.lower()
            if x['Kind'] == 'armor':
                who = min(self.living(), key=lambda c: rules.armor_class(c)[0])
            self.log(*barter.buy(st, who, rest))
            if x['Kind'] == 'armor' and who['Inventory'].get(rest):
                was = rules.armor_class(who)[0]
                old = who['Equipped'].get('armor')
                who['Equipped']['armor'] = rest
                if rules.armor_class(who)[0] <= was:
                    who['Equipped']['armor'] = old
                else:
                    st['Shop']['Last'] = '%s puts it on. AC %d.' % (who['Name'], rules.armor_class(who)[0])
                    self.log(st['Shop']['Last'])
        elif verb == 'sell':
            c, _, it = rest.partition(':')
            self.log(*barter.sell(st, self.hero(c), it))

    def _on_mended(self, me, it, ok, face, **k):
        """wear.mend, for whoever throws their own (Dexter, by hand on 0.4.0: it rolled for you, and a 1 breaks the thing)."""
        c = self.hero(me)
        wear._pay_scrap(self.state)
        if ok:
            wear._set(c, it, wear.STEPS[wear.STEPS.index(wear.cond(c, it)) - 1])
            self.log('The %s is %s again. Two scrap used.' % (it, wear.cond(c, it).lower()))
        elif face == 1:
            wear._set(c, it, 'BROKEN')
            self.log('The %s comes apart in the mending. Broken.' % it)
        else:
            self.log('It does not take. Two scrap gone, and the %s is no better.' % it)

    def _do_hub(self, verb, rest):
        st, pr = self.state, M['Prices']
        if st['Shop']:
            return self._do_shop(verb, rest)
        st['Say'] = ''
        if verb == 'place':
            st['Place'] = rest
            side = {'office': 'heard-clean', 'crane': 'heard-salt'}.get(rest)
            if side and not self.flag(side):
                st['Flags'].append(side)
            self.emit('place', id=rest)
        elif verb == 'street':
            st['Place'] = None
        elif verb == 'bed':
            b = self._bed()
            if b:
                self.pay(b)
            self.rest_up(True)
            self.bed_grit()
            self._dawn()
            st['Say'] = 'Morning, day %d. Somebody has already burned the coffee. %s' % (st['Day'], M['Weather'][st['Weather']]['Say'])
            self._gate_bill()
        elif verb == 'call':
            c = next(x for x in st['Bench'] if x['Id'] == rest)
            st['Bench'].remove(c)
            st['Party'].append(c)
        elif verb == 'home':
            c = self.hero(rest)
            st['Party'].remove(c)
            st['Bench'].append(c)
        elif verb == 'debt':
            n = st['Debt'] if rest == 'all' else float(rest)
            self.pay(n)
            st['Debt'] = max(0.0, st['Debt'] - n)
            if st['Debt'] <= 0:
                self.stand('commons', 1)
                st['Say'] = 'Doc Sallow rules a line under your name, and then another line under that, to be sure. "There," says the Doc. "Now you can get hurt again."'
        elif verb == 'flush':
            c = self.hero(rest)
            sick2 = rules.sickness(c) >= 2
            self.pay(self._clinic(pr['Flush2'] if sick2 else pr['Flush1']))
            rules.rads_down(c, c['Rads'])
            self.log('%s: rads 0.' % c['Name'])
            if sick2:
                self.rest_up(True)
                self._dawn()
                self._gate_bill()
        elif verb == 'patch':
            hurt = [c for c in self.living() if c['Hp']['cur'] < c['Hp']['max']]
            self.pay(self._clinic(2 * len(hurt)))
            for c in hurt:
                c['Hp']['cur'] = c['Hp']['max']
            self.log('Patched up, all of you. Doc Sallow does not say anything about it, twice.')
        elif verb == 'card':
            self._open_card('cistern2' if rest == 'cistern' and self.flag('cist-found') else rest)
        elif verb == 'ledger':
            self._lore('ledger')
            st['Say'] = '%s\n\n%s' % tuple(M['Lore']['ledger'])
        elif verb == 'shop':
            self.log(*barter.open_shop(st, rest))
            s = st['Standing']['commons']
            if st['Town'] == 'saltpan':                          # Quill: +3 with the Compact buys 15%, -3 costs 25%
                s = st['Standing']['saltpan']
                st['Shop']['Deal'] += 15 if s >= 3 else (-25 if s <= -3 else 0)
            elif st['Town'] == 'hollow' and s <= -3:
                st['Shop']['Deal'] -= 20
        elif verb == 'settle':
            self.log(*(bill.at_gate(st) if rest == 'packs' else bill.pay_with(st, rest)))
        elif verb == 'job':
            j = st['Board'].pop(int(rest))
            st['Job'] = j
            self.log('Job taken: %s' % j['Text'])
        elif verb == 'drop':
            st['Job'] = None
        elif verb == 'turnin':
            self._pay_job()
        elif verb == 'filter':
            n = len([c for c in self.living() if c['Origin'] != 'machine']) - st['Filters']
            self.pay(n * pr['Filter'])
            st['Filters'] += n
        elif verb == 'bottles':
            self.pay(BOTTLES)
            chargen.add_item(self.living()[0], 'Water', BOTTLES)
            self.log('%d bottles filled. %s' % (BOTTLES, self.dry_line()))
        elif verb == 'cakes':
            self.pay(3)
            chargen.add_item(st['Party'][0], 'Jerky', 6)
        elif verb == 'mend':
            c, _, it = rest.partition(':')
            if st['Dice'] == 'app':
                return self.log(*[l.replace('the %s is no better' % it, 'the %s %s no better' % (it, 'are' if it.endswith('s') else 'is')).replace('The %s is ' % it, 'The %s %s ' % (it, 'are' if it.endswith('s') else 'is')) for l in wear.mend(st, self.hero(c), it)])
            who, sk, _ = wear.odds(st, self.hero(c), it)
            self.ask({'Kind': 'check', 'Who': who['Id'], 'Label': '%s: %s (mending the %s. A 1 breaks it)' % (who['Name'], sk, it), 'Parts': rules.skill_parts(who, sk), 'Dc': wear.STANDARD + rules.difficulty_dc(st), 'Against': 'DC',
                      'Adv': 1 if rules.has_adv(who, sk) else 0, 'Then': ['mended', c, it], 'Stage': True})
        elif verb == 'contract':
            st['Flags'].append('contract')
            st['Say'] = '"Good," says Bardon Oakes, and gives you a pencil, because he has seen people get lost with a perfectly good map and nothing to write on it with.'
        elif verb == 'collect':
            st['Flags'].append('contract-paid')
            self.give_bv(pr['Contract'])
            self.stand('commons', 1)
        elif verb == 'map':
            self.pay(pr['Map'])
            st['Flags'].append('map')
            for h in self.hexes():
                if self.ground(h) in self.mx()['Known'] or tuple(h) in self.cards():
                    self._know(h)
        elif verb == 'depart':
            self._leave_town()
        elif verb in ('east', 'wagon'):
            self._act3_do(verb, rest)
        elif verb == 'north':
            self.open_act4()
        else:
            self._act2_do(verb, rest)

    def _pay_job(self):
        st, j = self.state, self.state['Job']
        self.give_bv(j['Due'])
        for k, n in M['Jobs'][j['Kind']].get('Stand', {}).items():
            self.stand(k, n)
        if M['Jobs'][j['Kind']].get('DebtHalf') and st['Debt'] > 0:
            st['Debt'] = float(int(st['Debt'] / 2.0 + 0.5))
            self.log('Doc Sallow halves your page: %s bv owed.' % bill._bv(st['Debt']))
        st['Job'] = None
        st['Done'].append(j['Kind'])

    def _new_board(self):
        """One to three seeded contracts, a fresh set every third day."""
        st = self.state
        if st['Town'] == 'limewash':                                  # nobody posts work at the Gate; it is assigned
            return
        if st['Board'] and st['Day'] - st['BoardDay'] < 3 and st['Board'][0]['Map'] == self._town_map():
            return
        st['BoardDay'] = st['Day']
        here = self._town_map()
        kinds = [k for k in rng.shuffled(M['Jobs']) if k not in st['Done'] and M['Jobs'][k].get('Map', 'glass') == here][:rng.randint(1, 3)]
        st['Board'] = []
        for k in kinds:
            j = M['Jobs'][k]
            at = rng.choice(j['At'])
            pay = rng.randint(*j['Pay'])
            if here == 'basin' and any(s['Held'] for s in self.open_seams().values()):
                pay = int(pay * WORK_PAYS + .5)                       # the treatment: a Seam held open pays half again on what is near it
            st['Board'].append({'Map': here, 'Kind': k, 'Name': j['Name'], 'At': at, 'Pay': pay, 'Due': pay,
                                'Text': '%s, for %s. %s %d bv.' % (j['Name'], j['Who'], j['Ask'] % M['Maps'][here]['Places'][at], pay)})

    def _gate_bill(self):
        """Ashfall's weekly bill, paid at the gate, by Ashfall's own code."""
        roster = {}
        self.log(*bill.at_gate(self.state, roster))
        self.state['Bench'] += list(roster.values())

    def _town_bill(self):
        """A night that a story takes inside the walls: the day box said 'due at the next gate' to people who had not left the last one (hand play, 0.4.6)."""
        if self.state['Back'] == 'hub':
            self._gate_bill()

    def _town_map(self):
        return {'hollow': 'glass', 'garden': 'basin', 'camp': 'crown'}.get(self.state['Town'], 'salt')

    def _arrive_town(self, town=None):
        st = self.state
        st['Town'] = town or self.town_at(st['Hex'])
        if st['Town'] == 'limewash':
            if st['Act'] == 1:
                return self.open_act2()
            self.on_map('salt')
            st['Hex'] = list(self.mx()['Start'])
        st['Mode'], st['Place'], st['Sel'], st['Night'] = 'hub', None, None, False
        st['Say'] = M['Arrive'][st['Town']]
        if st['Town'] == 'hollow' and self.flag('pell-well') and not self.flag('pell-home'):
            st['Flags'].append('pell-home')
            st['Place'], st['Say'] = 'clinic', 'The crate got here before you did. Doc Sallow has the seals in a row on the windowsill, like medals.\n\n' + M['Hub']['PellAfter']
        if st['Town'] == 'garden':
            self._garden_gate()
        if st['Table'] == 'story':                               # a gate is not a bed: walking in gives nothing any more
            self.full_grit()
        self._gate_bill()
        self._new_board()
        self.emit('mode')

    def rest_up(self, full):
        """A night's sleep, as Ashfall's long rest has it: HP, powers, Second Wind, psi; a machine burns a cell every third night."""
        for c in self.living():
            self.dress(c)
            c['Hp']['cur'] = c['Hp']['max'] if full else min(c['Hp']['max'], max(1, c['Hp']['cur']) + c['Hp']['max'] // 2)
            c['Uses'], c['DeathSaves'] = {}, {'s': 0, 'f': 0}
            c.pop('WindUsed', None)
            c.pop('Stable', None)
            if c['Role'] == 'psion':
                c['Psi'] = c['Level'] + rules.amod(c, 'WIS')
            if c['Origin'] == 'machine':
                if c.get('CellLeft', 0) > 0:                      # the one it has in is still good
                    c['CellLeft'] -= 1
                elif self._cell(c):
                    c.pop('NoCell', None)
                else:
                    c['NoCell'] = True
                    self.log('%s has no power cell: Sick 1 until one is found.' % c['Name'])

    def _cell(self, c):
        """One power cell for a machine: its own first, then anybody's. True when there was one. It does tonight and two nights more."""
        m = next((m for m in [c] + self.living() if m['Inventory'].get('Power cell', 0) > 0), None)
        if m is None:
            return False
        m['Inventory']['Power cell'] -= 1
        if m['Inventory']['Power cell'] <= 0:
            del m['Inventory']['Power cell']
        c['CellLeft'] = CELL_NIGHTS - 1
        return True

    def cell_line(self, c):
        left = c.get('CellLeft', 0)
        return '%s uses up one power cell every third night, and is Sick without one. %s' % (c['Name'], 'It has none in now.' if c.get('NoCell') else 'It needs the next one tonight.' if not left else 'The one it has in is good for %s.' % ('tonight' if left == 1 else '%d more nights' % left))

    def cells(self):
        """A machine that has gone short takes the first cell anybody buys or finds."""
        for c in self.living():
            if c.get('NoCell') and self._cell(c):
                c.pop('NoCell', None)
                self.log('%s clicks a new power cell in, and stands up straighter.' % c['Name'])

    # ================================================================ the hex board
    def hexes(self):
        return [(q, r) for r, row in enumerate(self.mx()['Rows']) for q, k in enumerate(row) if k != '.']

    def ground(self, h):
        q, r = h
        rows = self.mx()['Rows']
        k = rows[r][q] if 0 <= r < len(rows) and 0 <= q < len(rows[r]) else '.'
        return 'G' if k in 'MRUS' and self.lit(h) else k

    def cards(self):
        """{hex: card} still face down on the board."""
        out = {}
        for k, v in self.mx()['Cards'].items():
            if v not in self.state['Done'] and not (v in BIG and self._card_spent(v)):
                out[tuple(int(x) for x in k.split(','))] = v
        return out

    def _know(self, h):
        if list(h) not in self.state['Known'] and self.ground(h) != '.':
            self.state['Known'].append(list(h))

    def _look(self, more=0, at=None):
        far = 2 + more - (1 if self.state['Weather'] == 'dust' and at is None else 0)
        for h in self.hexes():
            if B.hex_dist(h, tuple(at or self.state['Hex'])) <= far:
                self._know(h)

    def _roll_weather(self, say=True):
        n = rng.randint(1, 6)
        w = next(k for k, v in M['Weather'].items() if v['Roll'][0] <= n <= v['Roll'][1])
        self.state['Weather'] = w
        self.emit('weather', kind=w, face=n)
        if say:
            self.log('Weather, d6: %d. %s. %s' % (n, M['Weather'][w]['Name'], M['Weather'][w]['Say']))
        j = self.state['Job']
        if w == 'acid' and j and M['Jobs'][j['Kind']].get('Rain') and not j.get('Ready'):
            j['Due'] = j['Pay'] // 2
            self.log('Acid rain on open electronics: the %s job is worth half now.' % j['Name'])

    def hex_cost(self, h):
        """Clock 4.3: road 1, open ground 2, ruins 2, Glow field 3; the weather's step; one more at night."""
        st = self.state
        k = self.ground(h)
        if k == '.':
            return None
        n = M['Ground'][k]
        if st['Weather'] in ('ash', 'acid') or (st['Weather'] == 'dust' and k in 'RFHTLSADYCMWXQNKEZ'):
            n += 1
        if st['Night']:
            n += 1
        if k == 'G' and st['Standing']['root'] >= 3:                   # the Circle's friends know the ways between
            n -= 1
        if st['Job'] and st['Job']['Kind'] == 'escort' and st['Job']['Map'] == st['Map'] and not st['Job'].get('Ready') and k not in 'RHTL':
            n += 1
        return n

    def paths(self):
        st = self.state
        known = {tuple(h) for h in st['Known']}
        shut = set()
        glass = st['Map'] == 'glass'
        if glass and not self.flag('toll-clear'):
            shut = {tuple(self.mx()['End'])}
        if st['Map'] == 'crown' and not self.flag('fence-done'):              # nobody gets to the door without going through the fence
            shut = {next(h for h in self.hexes() if self.ground(h) == 'Z')}
        toll = tuple(self.mx().get('Toll', (-1, -1)))

        def cost(h):
            return None if h in shut else self.hex_cost(h)
        out = B.hex_paths(tuple(self.state['Hex']), cost, known)
        if glass and not self.flag('toll-clear') and toll in out:             # nobody walks through a shut Tollhouse
            out = {h: v for h, v in out.items() if h == toll or toll not in B.path_to(out, h)}
        return out

    def _start_march(self, night):
        """Dawn, or lamps lit: 1d4 + 2 steps to spend."""
        st = self.state
        st['Night'], st['MarchDay'], st['Rolled'] = night, st['Day'], False
        extra = 2 + (1 if st['Table'] == 'story' else 0)
        self.ask({'Kind': 'travel', 'Label': 'Travel: 1d4 + %d steps' % extra, 'Die': 4, 'Plus': extra, 'Then': ['march', extra]})

    def _on_march(self, extra, face):
        st = self.state
        st['Steps'] = face + extra
        self.log('%s, %s: d4 %d + %d = %d steps.' % ('Night march' if st['Night'] else 'Day %d' % st['Day'], M['Weather'][st['Weather']]['Name'], face, extra, st['Steps']))
        self._look()

    def _page_travel(self):
        st = self.state
        w = M['Weather'][st['Weather']]
        t = 'Day %d%s. %s: %s\n\n%s' % (st['Day'], ', after dark' if st['Night'] else '', w['Name'], w['Map'], st['Say'] or w['Say'])
        s = st['Sel']
        if st['Map'] == 'basin':
            t += '\n\n' + self.seam_line()
        if s:
            pr = self.preview(tuple(s))
            t += '\n\n' + pr['text']
        elif self.next_line():
            t += '\n\n' + self.next_line()
        return {'title': 'The road: %d step%s left' % (st['Steps'], '' if st['Steps'] == 1 else 's'), 'text': t}

    def preview(self, h):
        """What a hex costs, said before it is paid."""
        st, ps = self.state, self.paths()
        k = self.ground(h)
        name = self.place_name('%d,%d' % h) or self.mx()['Names'].get(k, '')
        name = name[:1].upper() + name[1:]
        if h not in ps:
            why = 'Fog. Nobody has told you what is there.' if list(h) not in st['Known'] else ('The Tollhouse stands across the road.' if st['Map'] == 'glass' else 'The fence stands between you and it.' if k == 'Z' else 'No way there from here that you know of.')
            return {'text': '%s: %s' % (name if list(h) in st['Known'] else 'Unknown', why), 'cost': None, 'path': [], 'ok': False}
        path = B.path_to(ps, h)
        cost = ps[h][0]
        fields = [p for p in path[1:] if self.ground(p) == 'G']
        short = cost - st['Steps']
        t = '%s: %d step%s of your %d.' % (name, cost, '' if cost == 1 else 's', st['Steps'])
        if fields:
            c = [(x, dice.odds_adv(*self._glow_parts(x))) for x in self.living() if not rules.has(x, 'rad_immune')]
            t += ' %sCON DC %d%s, or 1 rad. %s.' % ('' if k == 'G' else 'Glow field on the way: ', self.dc(12), ' each time' if len(fields) > 1 else '', ', '.join('%s %d%%' % (x['Name'], o) for x, o in c))
        if short > 0:
            t += ' %d short.' % short
        if st['Weather'] == 'acid' and not self._tarp():
            t += ' No tarp: the rain will eat something every 2 hexes.'
        return {'text': t, 'cost': cost, 'path': path, 'ok': short <= 0 and len(path) > 1, 'short': short}

    def part_way(self, pr):
        """A hex further off than today's steps: (the part of the way they do take you, what it costs), or None. Dexter: the hill was a lot of single clicks."""
        if pr['ok'] or len(pr['path']) < 2 or not pr['cost']:
            return None
        left, go = self.state['Steps'], [pr['path'][0]]
        for h in pr['path'][1:]:
            if self.hex_cost(h) > left:
                break
            left -= self.hex_cost(h)
            go.append(h)
        return (go, self.state['Steps'] - left) if len(go) > 1 else None

    def at_console(self):
        st = self.state
        return self.flag('hall-left') and not self.ending() and self.mx()['Cards'].get('%d,%d' % tuple(st['Hex'])) == 'spire'

    def _glow_parts(self, c):
        """A CON save against radiation, as rules.save_throw builds it: (parts, dc, advantage)."""
        r = rules.get('Roles', c['Role'])
        parts = [(rules.amod(c, 'CON'), 'CON')]
        if 'CON' in r['Saves']:
            parts.append((rules.prof(rules.level(c)), 'proficient'))
        parts += rules.hungry_parts(c)
        rs = sum(int(b.get('rad_save', 0)) for b in rules.bonuses(c))
        if rs:
            parts.append((rs, 'Glow sense'))
        adv = 1 if any('CON' in (b.get('save_adv') or []) for b in rules.bonuses(c)) or rules.has(c, 'rad_adv') or (c.get('Equipped') or {}).get('armor') == 'Hazard suit' else 0
        return parts, self.dc(12), adv

    def _tarp(self):
        return any(c['Inventory'].get('Oilskin tarp', 0) > 0 or (c.get('Equipped') or {}).get('armor') == 'Hazard suit' for c in self.living())

    def _opt_travel(self):
        st = self.state
        out = []
        here = tuple(st['Hex'])
        if self.town_at(here):
            t = M['Towns'][self.town_at(here)]['Name']
            out.append(opt('town', 'Go in: %s' % t if here != tuple(M['Maps']['glass']['Start']) or st['Map'] != 'glass' else 'Back through the gate', '%s is right here.' % t))
        j = st['Job']
        if j and not j.get('Ready') and j['Map'] == st['Map'] and j['At'] == '%d,%d' % here:
            out.append(opt('jobhere', 'Do the %s job' % j['Name'], 'This is the place.'))
        if here in self.cards():
            out.append(opt('card', 'Turn the card on this hex', 'Something is here.'))
        if self.at_console():
            out.append(opt('console', 'Go back in, to the console', 'It is quiet in there. The levers will wait as long as you like.'))
        if st['Sel']:
            pr = self.preview(tuple(st['Sel']))
            far = self.part_way(pr)
            out.append(opt('walk', 'Walk toward it: %d step%s of the %d' % (far[1], '' if far[1] == 1 else 's', pr['cost']) if far else 'Go there: %s step%s' % (pr['cost'], '' if pr['cost'] == 1 else 's') if pr['cost'] else 'Go there', pr['text'] + (' You go as far as today takes you, and it stays marked.' if far else ''),
                           '' if pr['ok'] or far else (pr['text'] if not pr['path'] or len(pr['path']) < 2 else 'That is %d step%s more than you have. Push the pace, or make camp.' % (pr['short'], '' if pr['short'] == 1 else 's'))))
        near = [n for n in (self.hex_cost(h) for h in B.hex_near(here)) if n]
        need = (min(near) - st['Steps']) if near else 0                      # the cheapest hex beside you, and how far short you are
        for c in self.living():
            if self.grit(c) > 0:
                tip = '%d Grit left.' % self.grit(c) + (' The nearest hex needs %d more steps, so one will not move you.' % need if need > 1 else '')
                out.append(opt('push:' + c['Id'], 'Push the pace: +1 step. Costs %s 1 Grit%s' % (c['Name'], '.' if st['Table'] == 'story' or st.get('Pushed') else ', and nobody gets Grit at camp tonight.'), tip, group='Grit'))
        lit, tabs = max(self.living(), key=lambda c: c.get('Rads') or 0), self.purges()
        if tabs and lit.get('Rads'):                                     # bought, found and handed out since 0.1, and nothing at the table could swallow one (hand play, 0.4.5)
            off = -rules.item('Purge tab')['Rads']
            out.append(opt('purge', 'Give %s a Purge tab: Glow %d becomes %d' % (lit['Name'], lit['Rads'], max(0, lit['Rads'] - off)), 'You have %d. Sick at %d.' % (tabs, rules.tune('Glow', 'Sick1', 10))))
        if st['Night']:
            out.append(opt('dawn', 'Meet the dawn', 'You marched all night: no rest, no Grit, new weather and new steps.'))
        else:
            out.append(opt('camp', 'Make camp', 'A night\'s rest: HP and powers back, %s. %s' % ('no Grit: you walked hard today' if self.hard_day() else ('no Grit: somebody took Glow today' if st['GlowToday'] else '+1 Grit each'), self._camp_note() + ('' if self.quiet_ground() else ' The ground hums here: a CON save each, or 1 rad and no Grit.'))))
        if not st['Night']:
            out.append(opt('night', 'March on by lamplight', 'Roll steps again. Every hex costs 1 more, trouble is twice as likely (2 in 6), and nobody sleeps.'))
        return out

    def _camp_note(self):
        if self.state['Weather'] == 'ash':
            c = self.best('Survival')
            return 'In the ash a fire is Survival DC %d (%s, %d%%). No fire, half a rest.' % (self.dc(10), c['Name'], self.check_odds(c, 'Survival', 10))
        n, w = len([c for c in self.living() if c['Origin'] != 'machine']), self.water()
        short = '' if w >= n else ' %s, 1d4 each' % ('One of you goes thirsty' if n - w == 1 else '%s of you go thirsty' % ('All' if not w and n == len(self.living()) else 'All %s' % ('two', 'three', 'four')[n - 2] if not w else ('Two', 'Three', 'Four')[n - w - 2]))
        return 'Water: %d for %d of you.%s %s.' % (w, n, short + '.' if short else '', cap(bill.status(self.state)))

    def _do_travel(self, verb, rest):
        st = self.state
        if verb == 'go':
            q, r = (int(x) for x in rest.split(','))
            st['Sel'] = None if st['Sel'] == [q, r] else [q, r]
        elif verb == 'town':                                         # you never left, or you slept outside the gate
            t = self.town_at(st['Hex'])
            if t != st['Town'] or st['Act'] == 1 and t == 'limewash':
                return self._arrive_town(t)
            if t == 'limewash':
                self.on_map('salt')
                st['Hex'] = list(self.mx()['Start'])
            st['Mode'], st['Place'], st['Sel'] = 'hub', None, None
            self.emit('mode')
        elif verb == 'jobhere':
            self._job_here(tuple(st['Hex']))
        elif verb == 'card':
            self._open_card(self.cards()[tuple(st['Hex'])])
        elif verb == 'push':
            c = self.hero(rest)
            st['Grit'][rest] = self.grit(c) - 1
            st['Tally']['grit'] += 1
            st['Steps'] += 1
            st['Pushed'] = True
            self.emit('grit', who=rest, left=self.grit(c))
            self.log('%s pushes the pace: %d step%s left.' % (c['Name'], st['Steps'], '' if st['Steps'] == 1 else 's'))
        elif verb == 'walk':
            self._walk(tuple(st['Sel']))
        elif verb == 'console':
            self._open_card('console')
        elif verb == 'purge':
            c = max(self.living(), key=lambda c: c.get('Rads') or 0)
            m = next((m for m in [c] + self.living() if m['Inventory'].get('Purge tab', 0) > 0), None)
            if m and c.get('Rads'):
                m['Inventory']['Purge tab'] -= 1
                if m['Inventory']['Purge tab'] <= 0:
                    del m['Inventory']['Purge tab']
                rules.rads_down(c, -rules.item('Purge tab')['Rads'])
                self.log('%s swallows a Purge tab and makes a face. Glow %d.' % (c['Name'], c.get('Rads') or 0))
                self.emit('rads', who=c['Id'], n=0)
        elif verb == 'camp':
            if st['Weather'] == 'ash':
                return self.ask_check(self.best('Survival'), 'Survival', 10, 'a fire in the ash', ['fire'])
            self._camp(True)
        elif verb == 'night':
            st['Say'] = 'Lamps lit. The dark has opinions about that.'
            self._thirst()
            self._start_march(True)
        elif verb == 'dawn':
            self._dawn()
            st['Say'] = 'You walk into the morning on yesterday\'s legs.'
            self._start_march(False)

    def _on_fire(self, ok, **k):
        self._camp(ok)

    def quiet_ground(self):
        """Down in the basin only the Garden's own ground is safe to sleep on (Quill's treatment, hub 4), until every Seam is shut."""
        st = self.state
        return st['Map'] != 'basin' or not self.open_seams() or any(B.hex_dist(tuple(st['Hex']), tuple(int(v) for v in k.split(','))) <= SAFE_CAMP for k in self.mx()['Towns'])

    def _camp(self, warm):
        st = self.state
        if not self.quiet_ground():
            self.log('The ground hums all night.')
            for c in self.living():
                self._glow_field(c)
        st['Tally']['nights'] += 1
        self.rest_up(warm)
        if warm and self.hard_day():
            self.log('You walked hard today. HP and powers back, no Grit.')
        elif warm and not st['GlowToday']:
            self.log('A quiet camp.')
            self.all_grit(1)
        elif not warm:
            self.log('No fire. You sleep in turns and none of them are good. Half a rest.')
        else:
            self.log('You camp with the Glow still in your teeth. HP and powers back, no Grit.')
        self._thirst()
        self._dawn()
        st['Say'] = ''
        self._start_march(False)

    def purges(self):
        return sum(c['Inventory'].get('Purge tab', 0) for c in self.living())

    def water(self):
        return sum(c['Inventory'].get('Water', 0) for c in self.living())

    def dry_line(self):
        n = len([c for c in self.living() if c['Origin'] != 'machine'])
        return 'You carry %d water, and %d of you drink one each a day.' % (self.water(), n)

    def _thirst(self):
        """One water each a day; machines drink none; without it, 1d4 (Ashfall's road day)."""
        for c in self.living():
            if c['Origin'] == 'machine':
                continue
            m = next((m for m in self.living() if m['Inventory'].get('Water', 0) > 0), None)
            if m:
                m['Inventory']['Water'] -= 1
                if m['Inventory']['Water'] <= 0:
                    del m['Inventory']['Water']
            else:
                d, shown = rules.roll_dice('1d4')
                c['Hp']['cur'] = max(1, c['Hp']['cur'] - d)
                self.log('%s has no water: %d (%s). HP %d.' % (c['Name'], d, shown, c['Hp']['cur']))

    def _dawn(self):
        st = self.state
        st['Day'] += 1
        st['Night'] = False
        st['GlowToday'], st['Pushed'] = [], False
        self._roll_weather()
        self._look()
        self._seam_dawn()

    def _walk(self, goal):
        st = self.state
        pr = self.preview(goal)
        far = self.part_way(pr)
        if not pr['ok'] and not far:
            return
        path = far[0] if far else pr['path']
        st['Say'], st['Sel'] = '', list(goal) if far else None
        goal = path[-1]
        for i, h in enumerate(path[1:], 1):
            st['Steps'] -= self.hex_cost(h)
            st['Hex'] = list(h)
            self.emit('march', to=list(h))
            self._look()
            if st['Weather'] == 'acid' and not self._tarp():
                st['Acid'] += 1
                if st['Acid'] % 2 == 0:
                    self._corrode()
            if self.ground(h) == 'G':
                for c in self.living():
                    self._glow_field(c)
            if not st.get('Rolled'):                               # one roll a march: 1 in 6 by day, 2 in 6 by night
                st['Rolled'] = True
                n = rng.randint(1, 6)
                if n <= (2 if st['Night'] else 1) and h not in self.cards() and self.ground(h) not in TOWN_GROUND:
                    deck = [k for k in self.mx()['Road'] if k not in st['Done']]
                    if deck:
                        k = rng.choice(deck)
                        st['Done'].append(k)
                        return self._open_card(k)
            if st['Map'] == 'glass' and h == tuple(self.mx()['Toll']) and not self.flag('toll-clear'):
                return self._open_card('toll')
            if self._job_here(h):
                return None
            if h in self.cards() and (h == goal or not (self.seams().get(self.cards()[h][5:]) or {}).get('Held')):       # one you hold open does not stop you every time you pass
                return self._open_card(self.cards()[h])
        if self.town_at(st['Hex']):
            self._arrive_town()

    def _corrode(self):
        worn = [(c, k) for c in self.living() for k in set((c.get('Equipped') or {}).values()) if k and wear.cond(c, k) != 'BROKEN']
        if worn:
            c, k = rng.choice(worn)
            wear._set(c, k, wear.STEPS[wear.STEPS.index(wear.cond(c, k)) + 1])
            self.log('The rain gets in. %s A tarp would have stopped it.' % worn_line(c['Name'], k, wear.cond(c, k)))
            self.dress(c)

    def _glow_field(self, c):
        if rules.has(c, 'rad_immune'):
            return
        parts, dc, adv = self._glow_parts(c)
        roll, note = rules.d20(adv)
        ok = dice.passed(roll, parts, dc)
        self.log(*dice.check_lines('%s: CON save vs the Glow' % c['Name'], roll, parts, dc, note=note))
        if not ok:
            self.take_rads(c, 1)

    def take_rads(self, c, n):
        n = n * 2 if self.state['Table'] == 'master' else n          # master: the Glow ticks one step faster
        self.log(*rules.add_rads(self.state, c, n))
        self.state['GlowToday'].append(c['Id'])
        self.emit('rads', who=c['Id'], n=n)

    def _job_here(self, h):
        j = self.state['Job']
        if not j or j.get('Ready') or j['Map'] != self.state['Map'] or j['At'] != '%d,%d' % h:
            return False
        k = M['Jobs'][j['Kind']]
        self.state['Card'] = {'Id': 'job', 'Title': k['Name'], 'Text': 'This is the place. %s' % (k['Ask'] % self.place_name(j['At'])),
                              'Choices': [{'Label': 'Do the job', 'Check': k['Check'], 'Win': 'job-ok', 'Lose': 'job-bad'}, {'Label': 'Not today', 'Do': 'leave'}]}
        self.state['Mode'], self.state['Back'], self.state['After'] = 'card', 'travel', None      # you go on from where the job was, not from the last door you went through in town
        self.emit('mode')
        return True

    # ================================================================ cards
    def _open_card(self, ident):
        st = self.state
        card = ident
        if ident == 'convoy':                                         # whose hands you shook decides who is on the ridge
            card = {'clean': 'convoy-c', 'salt': 'convoy'}.get(st.get('Deal'), 'canopy-none')
            if card != 'canopy-none' and st['Weather'] != 'acid':
                st['Weather'] = 'acid'
                self.emit('weather', kind='acid', face=0)
        st['Card'] = dict(copy.deepcopy(M['Cards'][card]), Id=ident)
        st['Back'] = st['Mode'] if st['Mode'] in ('hub', 'travel') else st.get('Back', 'travel')
        st['Mode'], st['After'] = 'card', None
        self._deal_card(ident)
        if ident == 'core' and st['Weather'] == 'acid':                # "the rain stops the way a tap stops": so it does on the table (Dexter)
            st['Weather'] = 'still'
            self.emit('weather', kind='still', face=0)
        self.emit('card', id=ident)
        if ident == 'pit' and self.seams().get('relay', {}).get('Shut'):          # shut on an earlier try, and paid for
            self._outcome('pit-capped')

    def _page_card(self):
        st = self.state
        if st['Shop']:
            return self._page_hub()
        c = st['Card']
        return {'title': c['Title'], 'text': st['After']['Text'] if st.get('After') else c['Text'], 'who': c.get('Who', '')}

    def _at_big(self):
        """A big fight's own card, before it is turned over: the places where walking in hurt is most of the odds."""
        c = self.state['Card']
        return c.get('Id') in M['Hurt']['Tip'] and not self.state.get('After') and any(ch.get('Fight') for ch in c['Choices'])

    def hurt_line(self, where):
        """One line when the crew is under three quarters (data: Hurt), and what closes it. '' when nobody needs telling."""
        who, H = self.living(), M['Hurt']
        hp, most = sum(max(0, c['Hp']['cur']) for c in who), sum(c['Hp']['max'] for c in who)
        return H[where] % (hp, most) if hp < H['Under'] * most else ''

    def ammo_line(self):
        """One line when the guns are nearly empty, on the button that walks away from a big fight (hand play, 0.4.5: the last door in the game, with
        two guns and nothing in either)."""
        guns = [c['Name'] for c in self.living() if (rules.item((c.get('Equipped') or {}).get('weapon') or '') or {}).get('Ammo')]
        n = sum(c['Inventory'].get('Ammo', 0) for c in self.living())
        if not guns or n >= 5 * len(guns):
            return ''
        who = guns[0] if len(guns) == 1 else ', '.join(guns[:-1]) + ' and ' + guns[-1]
        return '%s %s %s.' % (who, 'has a gun and' if len(guns) == 1 else 'have guns and', '%d ammo' % n + ('' if len(guns) == 1 else ' between them') if n else 'no ammo')

    def _opt_card(self):
        st = self.state
        if st['Shop']:
            return self._opt_shop()
        if st.get('After'):
            return [opt('on', st['After'].get('Label', 'Go on'), '')]
        out = []
        for i, ch in enumerate(st['Card']['Choices']):
            label, tip, why, pct = ch['Label'], '', '', None
            if ch.get('Check'):
                sk, dc = self._eased(ch['Check'])
                who = self.best(sk)
                pct = self.check_odds(who, sk, dc)
                need = self.dc(dc) - plus(self.check_parts(who, sk)[0])
                label += ' [%s, %d%%]' % (sk, pct)
                tip = '%s rolls %s: d20 %s against DC %d, so %d or better.' % (who['Name'], sk, dice.bonus_text(self.check_parts(who, sk)[0]) or '+0', self.dc(dc), max(2, min(20, need)))
                if self.check_parts(who, sk)[1] > 0:
                    tip += ' Two dice, keep the higher.'
            if ch.get('Cost'):
                tip, why = 'You carry %d bv in goods.' % self.wealth() + self.hand_over(ch['Cost']), self._need_bv(ch['Cost'])
            if ch.get('Fight'):
                tip = self.fight_note(ch['Fight'])
            if 'Why' in ch:
                tip, why = ch['Tip'], ch['Why']
            out.append(opt('c:%d' % i, label, tip, why, pct))
            if ch.get('Note') and not why:                                         # what must be read before it is pressed is printed on the button, not only under the pointer
                out[-1].update(note=ch['Note'], plain=bool(ch.get('Plain')))
            if ch.get('Do') == 'leave' and self._at_big() and (self.hurt_line('Road') or self.ammo_line()):       # printed on the button itself
                out[-1].update(tip=M['Hurt']['Tip'][st['Card']['Id']], note=' '.join(x for x in (self.hurt_line('Road'), self.ammo_line()) if x))
        return out

    def _do_card(self, verb, rest):
        st = self.state
        if st['Shop']:
            return self._do_shop(verb, rest)
        if verb == 'on':
            a, st['After'] = st['After'], None
            return self._go_on(a)
        ch = st['Card']['Choices'][int(rest)]
        if ch.get('Cost'):
            self.pay(ch['Cost'])
        self._paid_with(ch)
        if ch.get('Check'):
            sk, dc = self._eased(ch['Check'])
            return self.ask_check(self.best(sk), sk, dc, st['Card']['Title'], ['card', ch['Win'], ch['Lose']])
        if ch.get('Fight'):
            return self.start_fight(ch['Fight'], bool(ch.get('Ambush')))
        if ch.get('Shop'):
            self.log(*barter.open_shop(st, ch['Shop']))
            return None
        if ch['Do'] == 'not-tonight':
            if not self.flag('hall-left'):
                st['Flags'].append('hall-left')
            return self._leave_card()
        self._outcome(ch['Do'])

    def _eased(self, check):
        """What you found out earlier makes a later thing easier: the manual, at the winch."""
        sk, dc = check
        ident = self.state['Card'].get('Id')
        if ident == 'spire' and sk == 'Persuade' and (self.flag('shift-known') or self.flag('desk-signed')):      # you know who it is waiting for
            return sk, dc - 2
        return sk, dc - (3 if self.flag('manual') and ident == 'convoy' and sk == 'Tech' else 0)

    def _on_card(self, win, lose, ok, **k):
        self._outcome(win if ok else lose, ok)

    def _outcome(self, ident, ok=True):
        st = self.state
        if ident in ('job-ok', 'job-bad'):
            return self._job_done(ident == 'job-ok')
        o = M['Out'][ident]
        say = [self._words(o['Say'])]
        st['WasStanding'] = dict(st['Standing'])
        mark = self.said
        for f in o.get('Flag', []):
            if f not in st['Flags']:
                st['Flags'].append(f)
        if ident in ('cist-found', 'nest-won') and not self.flag('cist-found'):      # the nest is gone for good: next time the ladder leads to the valve
            st['Flags'].append('cist-found')
        if o.get('Xp'):
            self._xp(sum(rules.get('Creatures', M['Cast'][k]['Cid'])['Xp'] for k, _ in M['Fights']['toll']['Foes']))
        for k, n in o.get('Stand', {}).items():
            self.stand(k, n)
        if o.get('XpN'):
            self._xp(o['XpN'])
        if o.get('Crates'):
            self._crates_in()
        if o.get('Pay'):
            self._paid_for_core({'clean': 'clean', 'salt': 'salt'}[o['Pay']])
        if o.get('Bv'):
            self.give_bv(o['Bv'])
        lead = self.living()[0]
        for k, n in o.get('Item', {}).items():
            chargen.add_item(lead, k, n)
            self.log('%s takes %d %s.' % (lead['Name'], n, k))
        if o.get('Grit'):
            self.all_grit(o['Grit'])
        if o.get('Steps'):
            st['Steps'] = max(0, st['Steps'] + o['Steps'])
            n = abs(o['Steps'])
            self.log('It %s you %d step%s of the day.' % ('gives' if o['Steps'] > 0 else 'costs', n, '' if n == 1 else 's'))
        if o.get('Night'):
            self.rest_up(True)
            self._dawn()
            self._town_bill()
        if o.get('DebtCut') and st['Debt'] > 0:
            cut = min(st['Debt'], o['DebtCut'])
            st['Debt'] -= cut
            self.log('The Clinic ledger drops by %s bv: %s owed.' % (bill._bv(cut), bill._bv(st['Debt'])))
        if o.get('Hurt'):
            c = self.standing()[0]
            d, shown = rules.roll_dice(o['Hurt'])
            c['Hp']['cur'] = max(1, c['Hp']['cur'] - d)
            self.log('%s takes %d (%s). HP %d.' % (c['Name'], d, shown, c['Hp']['cur']))
        if o.get('Heal'):
            for c in self.living():
                d, shown = rules.roll_dice(o['Heal'])
                c['Hp']['cur'] = min(c['Hp']['max'], c['Hp']['cur'] + d)
            self.log('Everyone gets a little back.')
        if o.get('Glow'):
            c = next((c for c in self.living() if not rules.has(c, 'rad_immune')), None)
            if c:
                self.take_rads(c, o['Glow'] * 3)
        if o.get('Lore'):
            self._lore(o['Lore'])
            say.append('%s\n%s' % tuple(M['Lore'][o['Lore']]))
        if o.get('Level'):
            self.level_to(o['Level'])
        if o.get('Scene') and not o.get('End'):
            self.emit('scene', id=o['Scene'])
        self._outcome3(ident, o)
        self._outcome4(ident, o)
        fight_ = o.get('Fight') or (self.fence_fight() if o.get('FightNow') else None)
        news = [l for l in self.since(mark) if not dice.is_roll(l) and not (say and l == 'Everybody\'s Grit is already full.')]      # nothing happened: the log can say so
        text = '\n\n'.join(s for s in say if s) + ('\n\n' + '\n'.join(news) if news else '')
        st['After'] = {'Text': text, 'Fight': fight_, 'Card': o.get('Card'), 'Next': o.get('Next'), 'Choice': o.get('Choice'), 'Back': o.get('Back'), 'Edge': o.get('Edge'), 'Ambush': o.get('Ambush'), 'End': o.get('End'),
                       'Scene': o.get('Scene') if o.get('End') else None,      # Dexter, by hand on 0.3.0: the crack had run past the graves before the card said the ground made a noise
                       'Label': 'To arms' if fight_ else 'Go on'}
        st['Mode'] = 'card'
        if st['Card'] is None:
            st['Card'] = {'Id': 'after', 'Title': 'After', 'Text': '', 'Choices': []}

    def _go_on(self, a):
        st = self.state
        if a.get('Fight'):
            return self.start_fight(a['Fight'], bool(a.get('Ambush')), a.get('Edge') or '')
        if a.get('Next'):
            return self._outcome(a['Next'])
        if a.get('End'):
            if a.get('Scene'):
                self.emit('scene', id=a['Scene'])
            return self._finish()
        if a.get('Choice'):
            if a['Choice'] == 'behind':
                return self._open_card('behind')
            st['Card'] = dict(copy.deepcopy(M['Under']), Id='under')
            return None
        if a.get('Card'):
            return self._open_card(a['Card'])
        if a.get('Back'):
            self._step_back()
        self._leave_card()

    def _step_back(self):
        """Off the glass: the hex you came from."""
        st = self.state
        toll = M['Maps']['glass']['Toll']
        if st['Map'] == 'glass' and st['Hex'] == toll and not self.flag('toll-clear'):
            st['Hex'] = [toll[0] - 1, toll[1]]

    def _leave_card(self):
        st = self.state
        c = st['Card']
        if c and c['Id'] in self.mx()['Cards'].values() and self._card_spent(c['Id']) and c['Id'] not in st['Done']:
            st['Done'].append(c['Id'])
        st['Card'], st['After'] = None, None
        if st.get('Back') == 'hub':
            st['Mode'], st['Place'] = 'hub', st['Place'] or self.town()['Wake']
        else:
            st['Mode'] = 'travel'
        self.emit('mode')

    def _card_spent(self, ident):
        """Most cards are turned once. The set pieces stay on the board until they are settled."""
        if ident in ('seam-first', 'seam-low'):
            return self.seams().get(ident[5:], {}).get('Shut', False)
        return {'fence': self.flag('fence-done'), 'spire': self.flag('spire-done'), 'convoy': self.flag('convoy-done'), 'switchyard': self.flag('yard-done'), 'pit': self.flag('pit-done')}.get(ident, True)

    def _lore(self, k):
        if k not in self.state['Lore']:
            self.state['Lore'].append(k)
            self.log('Field slip found: %s (%d of %d in the whole campaign).' % (M['Lore'][k][0], len(self.state['Lore']), len(M['Lore'])))

    def _job_done(self, ok):
        st, j = self.state, self.state['Job']
        k = M['Jobs'][j['Kind']]
        if not ok:
            j['Due'] = j['Due'] // 2
        j['Ready'] = True
        j['Text'] = '%s: done%s. %d bv waiting at %s.' % (j['Name'], '' if ok else ', more or less', j['Due'], PAID_AT[j['Map']])
        if k.get('Reveal') and ok:
            self._look(k['Reveal'], tuple(st['Hex']))
        text = k['Win'] if ok else k['Lose']
        if k.get('Paid') == 'there':
            mark = self.said
            self._pay_job()
            text += '\n\n' + '\n'.join(self.since(mark))
        else:
            text += '\n\n%d bv waits for you at %s.' % (j['Due'], PAID_AT[j['Map']])
        st['After'] = {'Text': text}

    def _xp(self, n):
        """Shared out; levels as Ashfall's table has them, hp_max by Ashfall's rules."""
        who = self.living()
        each = n // max(1, len(who))
        self.log('%d XP, %d each.' % (n, each))
        got = []
        for c in who:
            c['Xp'] = c.get('Xp', 0) + each
            got += self.level_up(c)
        self.say_levels(got)

    # ================================================================ the end of the slice
    def _finish(self):
        st = self.state
        st['Mode'] = 'end'
        self.emit('mode')

    def _page_end(self):
        st, e = self.state, M['End']
        if self.ending() and st['Party']:
            return self._page_end4()
        if self.flag('pit-done') and st['Party']:
            return self._page_end3()
        if self.flag('convoy-done') and st['Party']:
            return self._page_end2()
        way = next((f[4:] for f in st['Flags'] if f.startswith('way-')), 'fight')
        heart = 'pell-well' if self.flag('pell-well') else ('crate-sold' if self.flag('crate-sold') else 'none')
        t = st['Tally']
        rows = ['Days on the road: %d' % st['Day'], 'Clinic ledger: %s' % ('clear' if st['Debt'] <= 0 else '%s bv owed' % bill._bv(st['Debt'])),
                'Fights: %d   Times somebody went down: %d' % (t['fights'], t['down']), 'Grit spent: %d   Field slips: %d of %d' % (t['grit'], len(st['Lore']), len(M['Lore'])),
                '   '.join('%s %+d' % (M['Factions'][k], n) for k, n in st['Standing'].items() if n) or 'No faction has an opinion of you yet']
        if not st['Party']:                                     # Ironman, and nobody left to carry home
            return {'title': e['LostTitle'], 'text': '\n\n'.join([e['Lost'], '\n'.join(rows)])}
        return {'title': e['Title'], 'text': '\n\n'.join([e['Text'], e[way] + ' ' + e[heart], '\n'.join(rows), e['More']])}

    def _page_end2(self):
        st, e = self.state, M['End2']
        t = st['Tally']
        core = next(f for f in st['Flags'] if f.startswith('core-'))
        way = next((f for f in st['Flags'] if f.startswith('way2-')), 'way2-fight')
        bits = [e[way], e['fever-done' if self.flag('fever-done') else 'fever-not']] + ([e['yard-done']] if self.flag('yard-done') else [])
        rows = ['Days on the road: %d' % st['Day'], 'Clinic ledger: %s' % ('clear' if st['Debt'] <= 0 else '%s bv owed' % bill._bv(st['Debt'])), 'Crates out of the rain: %d of 4' % st['Crates'],
                'Fights: %d   Times somebody went down: %d' % (t['fights'], t['down']), 'Grit spent: %d   Field slips: %d of %d' % (t['grit'], len(st['Lore']), len(M['Lore'])),
                '   '.join('%s %+d' % (M['Factions'][k], n) for k, n in st['Standing'].items() if n) or 'No faction has an opinion of you yet']
        return {'title': e['Title'], 'text': '\n\n'.join([e['Text'], e[core], ' '.join(bits), '\n'.join(rows), e['More']])}

    def _opt_end(self):
        if self.ending() and self.state['Party']:
            return self._opt_end4()
        out = [opt('again', 'Deal a new table', 'Back to the welcome.')]
        if self.can_go_east() and self.state['Party']:
            out.insert(0, opt('east', 'Go after the crack', 'Act 3, The Seams Open. Two days east and down, to where the ground is lit from underneath.'))
        if self.flag('pit-done') and self.state['Party']:
            out.insert(0, opt('stay', 'Stay at the table', 'The basin is open. The Seams, the garden, the old wing and the job board are where you left them.'))
            if self.can_go_north():
                out.insert(0, opt('north', 'Go north, to the lamp', 'Act 4, The Ash Crown. Three days, uphill.'))
        elif self.flag('convoy-done') and self.state['Party']:
            out.insert(1, opt('stay', 'Stay at the table', 'The map is open. The yard, the fever, the job boards and the Hollow are where you left them.'))
        return out

    def _do_end(self, verb, rest):
        if verb == 'east':
            return self.open_act3()
        if verb == 'north':
            return self.open_act4()
        if verb == 'leaf':
            self.state['Leaf'] = int(rest)
            return self.emit('leaf')
        if verb == 'lever':
            return self._back_to_console()
        if verb == 'stay':
            st, home = self.state, next(f[5:] for f in self.state['Flags'] if f.startswith('core-'))
            town = 'garden' if self.flag('pit-done') else {'clean': 'limewash', 'salt': 'saltpan', 'home': 'hollow'}[home]
            self.on_map({'hollow': 'glass', 'garden': 'basin'}.get(town, 'salt'))
            st['Hex'] = next([int(v) for v in k.split(',')] for k, t in self.mx()['Towns'].items() if t == town)
            self._know(st['Hex'])
            st['Card'], st['After'], st['Weather'] = None, None, 'still'
            return self._arrive_town(town)
        seed = rng.randint(1, 2000000000)
        ev = self.ev
        self.__init__(seed)
        self.ev = ev
        self.emit('mode')
