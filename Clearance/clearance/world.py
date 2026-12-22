"""CLEARANCE v0.4.1 World engine (CLR-03 + CLR-15 full fixes).
Fixes:
1. Dynamic foe move label (never hardcodes 'The Hygiene Units move.' on non-Hygiene fights).
2. Level 1-3 class features across all 8 classes (Courier, Technician, Morale Officer, Hygienist,
   Archivist, Caterer, Lift Attendant, Safety Steward) + Clock GEM-28 guardrails (Pep Talk action/cap, Stand Clear Lv2+).
3. Teammate Star Reviews at debrief + 5-Smile + optional-extra Review spend choices for player.
4. Mission 4 Act Commendation & Mission 6 double-Gap Free Spare.
5. Expanded Quirk hooks, Mission 5 `_pick` retry flag fix, M4 s2 Express Lift dedup, Mop Up `is_const`/BodyStops, and deep-copy JSON saves.
"""
import copy, json, os
from . import rules, sheet

HERE = os.path.dirname(os.path.abspath(__file__))
TEAM = None


def team_words():
    global TEAM
    if TEAM is None:
        TEAM = data('team')
    return TEAM


ORDER = ('Str', 'Dex', 'Con', 'Int', 'Wis', 'Cha')
LEVEL_AT = {3: 2, 5: 3}
MISSIONS = ('mission01', 'mission02', 'mission03', 'mission04', 'mission05', 'mission06')


def data(name):
    with open(os.path.join(HERE, 'data', name + '.json'), encoding='utf-8') as f:
        return json.load(f)


def _cap(s):
    return (s[0].upper() + s[1:]) if s else s


def _fmt_down(tmpl, foe_name):
    who = _cap(foe_name) if tmpl.lstrip().startswith('{foe}') else foe_name
    return tmpl.format(foe=who)


_FLAG_REASON = {
    'stamped': 'Stamp Form 1-A In Transit first',
    'note': 'Requires the lost-property note',
    'invited': 'Requires Promenade lift invitation',
    'rook': 'Speak with Ms Rook first',
    'told': 'Hear the rule first',
    'moved': 'Move the motion first',
    'seconded': 'Needs a seconder first',
}

_SHORT_SKILL = {
    'Investigation': 'Investigate',
    'Sleight of Hand': 'Sleight',
    'Intimidation': 'Intimidate',
    'Animal Handling': 'Animals',
    'Performance': 'Perform',
}

_SUNNY_NOTES = {
    'Intake': 'SUNNY notes: Every legible box makes Gladhaven measurably warmer.',
    'Choice': 'SUNNY notes: Procedure is how we care for one another at scale.',
    'Check': 'SUNNY notes: One qualified Volunteer and one twenty-sided formality.',
    'Check Round': 'SUNNY notes: Everyone participates; the band records the consensus.',
    'Attack': 'SUNNY notes: Please keep property and Volunteers upright where practical.',
    'Talk': 'SUNNY notes: A calm voice saves paperwork on every level.',
    'Action': 'SUNNY notes: Authorized field adjustments remain on your file.',
    'Feature': 'SUNNY notes: Public class training applied within regulation.',
    'Quirk': 'SUNNY notes: Unregistered talent; free once before anyone files a report.',
    'Debrief': 'SUNNY notes: Level 38 thanks you for returning in countable order.',
}


def _foes_move_label(foes):
    up = [x['name'] for x in foes if not x['down']]
    if not up:
        return 'The foes move.'
    if len(up) == 1:
        return '%s moves.' % _cap(up[0])
    low = ' '.join(up).lower()
    if all('hygiene unit' in x.lower() for x in up):
        return 'The Hygiene Units move.'
    if all(any(k in x.lower() for k in ('wellness', 'coyle', 'pim', 'daventry', 'wilf')) for x in up):
        return 'Wellness moves.'
    if all('steward' in x.lower() for x in up):
        return 'The stewards move.'
    if 'press' in low:
        return 'The laundry press moves.'
    if 'hobb' in low or 'nolan' in low:
        return 'Usher Nolan and the Mr Hobbs move.'
    return '%s and the others move.' % _cap(up[0])


class World(object):
    def __init__(self, seed=1):
        self.seed = seed
        self.dice = rules.Dice(seed)
        self.screen = 'welcome'
        self.style = 'thick'
        self.own_dice = False
        self.team = []
        self.form = {}
        self.missions = MISSIONS
        self.mi = 0
        self.mission = data(self.missions[0])
        self.scene = None
        self.done = set()
        self.flags = set()
        self.fight = None
        self.day = 1
        self.log = []

    def _feat_avail(self, v, key):
        return key not in v.setdefault('feat_used', [])

    def _use_feat(self, v, key):
        fu = v.setdefault('feat_used', [])
        if key not in fu:
            fu.append(key)

    def _award_smile(self, target_v, n, why=''):
        out = rules.smile(target_v, n, why)
        # Morale Officer L3 Smile Quota: witness an ally earning a Smile -> gain +1 Smile (once/mission)
        for mo in self.team:
            if mo is not target_v and not mo.get('retired') and mo['class'] == 'Morale Officer' and mo['level'] >= 3:
                if self._feat_avail(mo, 'smile_quota'):
                    self._use_feat(mo, 'smile_quota')
                    out += rules.smile(mo, 1, 'Smile Quota: witnessed a teammate earn a Smile')
        return out

    def options(self):
        W = data('welcome')
        s = self.screen
        if s == 'welcome':
            return [('Ring the bell.', 'ring')]
        if s == 'style':
            return [(W['Styles'][k], 'style %s' % k) for k in rules.STYLES]
        if s == 'dice':
            return [(W['DiceOwn'], 'dice own'), (W['DiceSunny'], 'dice sunny')]
        if s == 'name':
            return [('(type your name)', 'name ?')]
        if s == 'class':
            return [('%s (hit die d%d; saves %s). %s' % (c['Name'], c['HitDie'], ', '.join(c['Saves']), c['Features']['1']), 'class %s' % c['Name'])
                    for c in sheet.book()['Classes']]
        if s == 'scores':
            left = [v for v in rules.STANDARD_ARRAY if v not in self.form['placed'].values()]
            nxt = left[0]
            return [('Put %d in %s' % (nxt, a), 'score %s %d' % (a, nxt)) for a in ORDER if a not in self.form['placed']] + \
                   [('Lay them out the usual way for a %s' % self.form['class'], 'score auto')]
        if s == 'skills':
            cls = sheet.klass(self.form['class'])
            return [('%s (%s)' % (k, sheet.book()['Skills'].get(k, '?')), 'skill %s' % k) for k in cls['Skills'] if k not in self.form['skills']]
        if s == 'sign':
            return [('Sign the form.', 'sign')]
        if s == 'envelope':
            return [('Open the plain envelope.', 'envelope')]
        if s == 'orders':
            return [('Go down to the briefing room on level 38.', 'begin')]
        if s == 'scene':
            return self._scene_options()
        if s == 'fight':
            return self._fight_options()
        if s == 'debrief':
            if 'order-said' not in self.flags:
                return [('Say you did it.', 'order done'), ('Say you did not.', 'order not')]
            me = self.team[0]
            rv = []
            if me['smiles'] >= rules.REVIEW_SMILES and 'reviewed' not in self.flags and me['stars'] < rules.STAR_MAX:
                rv.append(('Ask SUNNY for a standard Review (spend 5 Smiles; d20 of 10 or more: up a star; keep %d).' % (
                    me['smiles'] - rules.REVIEW_SMILES), 'review 5'))
                for extra in range(1, me['smiles'] - rules.REVIEW_SMILES + 1):
                    sp = rules.REVIEW_SMILES + extra
                    rv.append(('Ask SUNNY for a bolstered Review (spend %d Smiles; d20 + %d vs 10: up a star).' % (sp, extra), 'review %d' % sp))
            if self.mi + 1 < len(self.missions):
                nxt = data(self.missions[self.mi + 1])
                return rv + [('Next: Mission %d, %s.' % (self.mi + 2, nxt['Title']), 'next'), ('Go home. (Stop here for today.)', 'end')]
            return rv + [('Go home. (The end of the missions so far.)', 'end')]
        return []

    def act(self, cmd):
        out = []
        verb, _, rest = cmd.partition(' ')
        W = data('welcome')
        if verb == 'ring':
            out += W['Open'] + [W['Style']]
            self.screen = 'style'
        elif verb == 'style':
            self.style = rest
            out += ['You choose %s.' % rules.STYLE_NAME[rest], W['Dice']]
            self.screen = 'dice'
        elif verb == 'dice':
            self.own_dice = rest == 'own'
            out += [W['Form'], 'Box 1: your name.']
            self.screen = 'name'
        elif verb == 'name':
            nm = rest.strip() or 'Volunteer'
            self.form = {'name': nm, 'placed': {}, 'skills': []}
            out += ['%s.' % nm, W['Name'], 'Box 2: your public class.']
            self.screen = 'class'
        elif verb == 'class':
            self.form['class'] = rest
            out += ['%s.' % rest, W['Class'], 'Box 3: your six abilities. The standard array: %s.' % ', '.join(map(str, rules.STANDARD_ARRAY))]
            self.screen = 'scores'
        elif verb == 'score':
            if rest == 'auto':
                self.form['placed'] = dict(zip(sheet.best_order(sheet.klass(self.form['class'])), rules.STANDARD_ARRAY))
            else:
                a, v = rest.split()
                self.form['placed'][a] = int(v)
            if len(self.form['placed']) == 6:
                p = self.form['placed']
                hi, lo = max(p, key=p.get), min(p, key=p.get)
                out.append('SUNNY admires your %s (%d), warmly, and your %s (%d), more warmly.' % (hi, p[hi], lo, p[lo]))
                out.append('Box 4: two skills your class knows.')
                self.screen = 'skills'
        elif verb == 'skill':
            self.form['skills'].append(rest)
            if len(self.form['skills']) == 2:
                out += ['Box 5: your stars. ' + W['Stars'], 'Box 6: your Spares. ' + W['Spares'], 'Box 7: ' + W['Sign']]
                self.screen = 'sign'
        elif verb == 'sign':
            me = sheet.make(self.form['name'], self.form['class'], self.form['placed'], self.form['skills'])
            me['player'] = True
            self.team = [me]
            T = team_words()
            for t in T['Teammates']:
                v = sheet.make(t['Name'], t['Class'])
                v['bark'] = t.get('Bark')
                self.team.append(v)
            out += [W['Close'], T['IssuedLead']] + [t['Issued'] for t in T['Teammates']] + [W['Envelope']]
            self.screen = 'envelope'
        elif verb == 'envelope':
            B = sheet.book()
            qs, cs = list(B['Quirks']), list(B['Clubs'])
            for v in self.team:
                v['quirk'] = qs.pop(self.dice.d(len(qs), 'deal a Quirk') - 1)['Name']
                v['club'] = cs.pop(self.dice.d(len(cs), 'deal a Club') - 1)['Name']
            me = self.team[0]
            q = next(x for x in B['Quirks'] if x['Name'] == me['quirk'])
            c = next(x for x in B['Clubs'] if x['Name'] == me['club'])
            out += ['Your Quirk: %s: %s (Free once a mission. After that, anyone who could see it may report it.)' % (q['Name'], q['Rule']),
                    'Your Club: %s (%s). It gives: %s. It will ask you to %s. You are found out by %s.' % (c['Name'], c['Hobby'], c['Benefit'], c['Asks'], c['FoundBy'])]
            out += self.deal_order()
            self.screen = 'orders'
        elif verb == 'begin':
            out += self.goto('s1')
        elif verb == 'pick':
            out += self._pick(rest)
        elif verb == 'fight':
            out += self._fight_act(rest)
        elif verb == 'order':
            self.flags.add('order-said')
            me = self.team[0]
            D = team_words()['Debrief']
            if rest == 'done':
                out += self._award_smile(me, 1, 'a secret order done')
                out.append(D['SayDone'][self.dice.d(len(D['SayDone']), 'SUNNY') - 1])
            else:
                out.append(D['SayNotDone'][self.dice.d(len(D['SayNotDone']), 'SUNNY') - 1])
            # CLR-15 #2: Issued teammates automatically file a 5-Smile Review (+1 bonus Smile if >=6) when eligible!
            for mate in self.team[1:]:
                if not mate.get('retired') and mate['smiles'] >= rules.REVIEW_SMILES and mate['stars'] < rules.STAR_MAX:
                    sp = min(mate['smiles'], rules.REVIEW_SMILES + (1 if mate['smiles'] >= 6 else 0))
                    out.append('SUNNY reviews %s\'s file (%d Smiles).' % (mate['name'], sp))
                    out += rules.review(mate, self.dice, sp)
            out.append('%s %s, %s, %d star%s, Spares %d, Frowns %d, Smiles %d.' % (
                D['Sheet'], me['name'], me['class'], me['stars'], '' if me['stars'] == 1 else 's', me['spares'], me['frowns'], me['smiles']))
        elif verb == 'review':
            self.flags.add('reviewed')
            me = self.team[0]
            spend = int(rest) if rest.strip().isdigit() else rules.REVIEW_SMILES
            spend = max(rules.REVIEW_SMILES, min(me['smiles'], spend))
            out.append('SUNNY opens a file with your name on it. It is thicker than you expected.')
            out += rules.review(me, self.dice, spend)
        elif verb == 'next':
            out += self.next_mission()
        elif verb == 'end':
            self.screen = 'over'
        self.log += out
        return out

    def deal_order(self):
        me = self.team[0]
        orders = self.mission['Orders']
        me['order'] = orders[self.dice.d(len(orders), 'your secret order') - 1]
        return ['A folded slip, face down: your secret order. "%s"' % me['order']]

    def next_mission(self):
        self.mi += 1
        self.mission = data(self.missions[self.mi])
        self.done, self.flags, self.scene = set(), set(), None
        ups = []
        new_lv = LEVEL_AT.get(self.mi)
        for v in self.team:
            if new_lv and v['level'] < new_lv:
                k = sheet.klass(v['class'])
                gain = max(1, k['HitDie'] // 2 + 1 + rules.mod(v['scores']['Con']))
                v['level'], v['max_hp'] = new_lv, v['max_hp'] + gain
                feat = k['Features'].get(str(new_lv), '')
                ups.append('%s reaches level %d: +%d hit points (%d). %s' % (
                    v['name'], new_lv, gain, v['max_hp'], feat.split('. ')[0].rstrip('.') + '.' if feat else ''))
            v['hp'], v['down'], v['quirk_uses'], v['spares_used'] = v['max_hp'], False, 0, 0
            v['temp_hp'] = 0
            v['feat_used'] = []
            v['wellness'] = False
        out = ['', 'MISSION %d: %s' % (self.mi + 1, self.mission['Title'].upper()),
               'A night in the bunks. Everyone is mended, as far as mending goes.'] + ups
        out += self.deal_order()
        return out + self.goto('s1')

    def plate_key(self):
        if self.screen in ('scene', 'fight') and self.scene:
            sc = self.mission.get('Plates', {}).get(self.scene, self.scene)
            return self.mission.get('Plate', 's').replace('s', '') + sc if self.mi else sc
        return {'envelope': 'envelope', 'orders': 'envelope', 'debrief': 'debrief', 'over': None}.get(self.screen, 'desk')

    def goto(self, sid):
        if sid == 'end':
            return self._end()
        sc = self.mission['Scenes'][sid]
        self.scene = sid
        out = ['', sc['Title'].upper()] + sc['Text']
        # Caterer L1 Second Helpings / Tea Ring between scenes
        for cat in self.up():
            if cat['class'] == 'Caterer' and self._feat_avail(cat, 'second_helpings'):
                injured = [x for x in self.up() if x['hp'] < x['max_hp']]
                if injured:
                    self._use_feat(cat, 'second_helpings')
                    for al in injured:
                        hd = sheet.klass(al['class'])['HitDie']
                        heal = max(1, self.dice.d(hd, 'Second Helpings'))
                        al['hp'] = min(al['max_hp'], al['hp'] + heal)
                    out.append('%s shares Second Helpings from a warm tin (+HP to injured teammates).' % cat['name'])
        if sc.get('Fight'):
            out += self._fight_start(sc['Fight'])
        else:
            self.screen = 'scene'
        return out

    def _ok_if(self, ch):
        cond = ch.get('If')
        if not cond:
            return True
        for c in cond.split(' and '):
            neg = c.startswith('not ')
            f = c[4:] if neg else c
            if ((f in self.flags) if neg else (f not in self.flags)):
                return False
        return True

    def _scene_options(self):
        sc = self.mission['Scenes'][self.scene]
        o = []
        express_added = False
        for ch in sc['Choices']:
            if ch.get('Once') and (self.scene, ch['Id']) in self.done:
                continue
            if not self._ok_if(ch):
                continue
            label = ch['Text']
            d = ch['Do']
            if d.get('check'):
                k = d['check']
                who = max(self.up(), key=lambda v: sheet.skill_bonus(v, sheet.best_skill(v, k['skills'])))
                sk = sheet.best_skill(who, k['skills'])
                label += ' [%s, %s DC %d]' % (who['name'], sk, k['dc'])
            if d.get('round'):
                k = d['round']
                label += ' [check round, %s, DC %d]' % (' or '.join(k['skills']), k['dc'])
            o.append((label, 'pick %s' % ch['Id']))
            # Courier L2 Short Cut: skip one travel check round
            if d.get('round') and any(s in ('Athletics', 'Stealth', 'Survival', 'Queueing') for s in d['round']['skills']):
                for cr in self.up():
                    if cr['class'] == 'Courier' and cr['level'] >= 2 and self._feat_avail(cr, 'short_cut'):
                        o.append(('%s: Short Cut (skip travel check round -> Full success, once a mission)' % cr['name'], 'pick %s__shortcut' % ch['Id']))
                        break
            # Archivist L2 Lost in the Files: auto-pass one Forms/Etiquette check
            if d.get('check') and any(s in ('Forms', 'Etiquette', 'History') for s in d['check']['skills']):
                for ar in self.up():
                    if ar['class'] == 'Archivist' and ar['level'] >= 2 and self._feat_avail(ar, 'lost_in_files'):
                        o.append(('%s: Lost in the Files (produce the right form, one revision out of date, once a mission)' % ar['name'], 'pick %s__files' % ch['Id']))
                        break
            # Lift Attendant L2 Express: auto-pass one lift trip choice (never non-lift options like Ms Thrupp)
            if not express_added and 'lift' in ch['Text'].lower() and (d.get('check') or d.get('round')):
                for la in self.up():
                    if la['class'] == 'Lift Attendant' and la['level'] >= 2 and self._feat_avail(la, 'express'):
                        o.append(('%s: Express Lift (take a lift one star above grade, once a mission)' % la['name'], 'pick %s__express' % ch['Id']))
                        express_added = True
                        break
        return o

    def up(self):
        return [v for v in self.team if not v['down'] and not v['retired']]

    def _skill_adv(self, v, sk):
        adv = 0
        sc_txt = ((self.mission['Scenes'].get(self.scene, {}).get('Title', '')) + ' ' +
                  ' '.join(self.mission['Scenes'].get(self.scene, {}).get('Text', []))).lower()
        if v['class'] == 'Lift Attendant' and any(w in sc_txt for w in ('lift', 'stair', 'door')):
            adv = 1
        if v['class'] == 'Courier' and 'form' in sc_txt and sk in ('Etiquette', 'Athletics', 'Stealth'):
            adv = 1
        if v['class'] == 'Morale Officer' and sk in ('Persuasion', 'Etiquette', 'Performance') and not self.fight:
            adv = 1
        q = v.get('quirk')
        if q == 'Lift Sense' and any(w in sc_txt for w in ('lift', 'stair', 'chute')):
            adv = 1
        elif q == 'Echo' and sk in ('Deception', 'Performance', 'Persuasion'):
            adv = 1
        elif q == 'Too Calm' and sk in ('Etiquette', 'Queueing', 'Stealth'):
            adv = 1
        return adv

    def _check(self, skills, dc, out):
        who = max(self.up(), key=lambda v: sheet.skill_bonus(v, sheet.best_skill(v, skills)))
        sk = sheet.best_skill(who, skills)
        # Quirk auto-passes (free first use!)
        if who.get('quirk') == 'Quick Hands' and sk == 'Sleight of Hand' and who.get('quirk_uses', 0) == 0:
            _, ql = rules.quirk_use(who, self.dice)
            out += ql + ['Quick Hands: %s succeeds without a roll.' % who['name']]
            return True, who
        if who.get('quirk') == 'Paper Sight' and sk in ('Forms', 'Investigation', 'History') and who.get('quirk_uses', 0) == 0:
            _, ql = rules.quirk_use(who, self.dice)
            out += ql + ['Paper Sight: %s reads every layer of ink on the page.' % who['name']]
            return True, who
        b = sheet.skill_bonus(who, sk)
        adv = self._skill_adv(who, sk)
        r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s' % (who['name'], sk))
        # Lucky Quirk reroll on failure
        if not r['ok'] and who.get('quirk') == 'Lucky' and who.get('quirk_uses', 0) == 0:
            _, ql = rules.quirk_use(who, self.dice)
            out += ql
            r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s (Lucky reroll)' % (who['name'], sk))
        # Archivist L1 Cross-Reference: up to 3x/mission add 1d6 to Int/Wis check after seeing roll
        ab = sheet.book()['Skills'].get(sheet.ALIAS.get(sk, sk), 'Int')
        if not r['ok'] and ab in ('Int', 'Wis'):
            for ar in self.up():
                used_n = sum(1 for k in ar.get('feat_used', []) if k.startswith('xref_'))
                if ar['class'] == 'Archivist' and used_n < 3 and (dc - r['total']) <= 6:
                    self._use_feat(ar, 'xref_%d' % (used_n + 1))
                    d6 = self.dice.d(6, 'Cross-Reference')
                    r['total'] += d6
                    r['ok'] = r['total'] >= dc
                    out.append('[ROLL] %s cites Cross-Reference (+1d6 = +%d -> %d).' % (ar['name'], d6, r['total']))
                    break
        out.append('[ROLL] %s, %s: d20 %d %+d = %d vs DC %d. %s.' % (
            who['name'], sk, r['d20'], b, r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
        return r['ok'], who

    def _round(self, skills, dc, out):
        def _roll_once(tag=''):
            n_ok, lines = 0, []
            for v in self.up():
                sk = sheet.best_skill(v, skills)
                b = sheet.skill_bonus(v, sk)
                adv = self._skill_adv(v, sk)
                r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s%s' % (v['name'], sk, tag))
                n_ok += r['ok']
                lines.append('[ROLL] %s, %s: d20 %d %+d = %d vs DC %d. %s.' % (
                    v['name'], sk, r['d20'], b, r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
            return n_ok, lines

        n_ok, lines = _roll_once()
        out += lines
        b_res = rules.band(n_ok, len(self.up()))
        # Morale Officer L2 Team Spirit: once a mission reroll a 'Fewer' check round and keep better!
        if b_res == 'Fewer':
            for mo in self.up():
                if mo['class'] == 'Morale Officer' and mo['level'] >= 2 and self._feat_avail(mo, 'team_spirit'):
                    self._use_feat(mo, 'team_spirit')
                    out.append('%s rallies Team Spirit! Rerolling the check round:' % mo['name'])
                    n_ok2, lines2 = _roll_once(' (Team Spirit)')
                    out += lines2
                    if n_ok2 > n_ok:
                        b_res = rules.band(n_ok2, len(self.up()))
                    break
        return b_res

    def _pick(self, cid):
        feat_mode = None
        if '__' in cid:
            cid, feat_mode = cid.split('__', 1)
        sc = self.mission['Scenes'][self.scene]
        ch = next(c for c in sc['Choices'] if c['Id'] == cid)
        d = ch['Do']
        out = ['> ' + ch['Text']]
        self.done.add((self.scene, cid))
        me = self.team[0]

        if feat_mode == 'shortcut':
            cr = next(v for v in self.up() if v['class'] == 'Courier' and v['level'] >= 2 and self._feat_avail(v, 'short_cut'))
            self._use_feat(cr, 'short_cut')
            out.append('%s takes a Courier Short Cut through an unnumbered service corridor!' % cr['name'])
            b = 'Full'
            out.append(ch[b])
            if ch.get('Flag', {}).get(b):
                self.flags.add(ch['Flag'][b])
            for k in ('flag', 'flag2'):
                if d.get(k):
                    self.flags.add(d[k])
            if ch.get('Go', {}).get(b):
                out += self.goto(ch['Go'][b])
            elif d.get('go'):
                out += self.goto(d['go'])
            return out

        if feat_mode in ('files', 'express'):
            cls_want = 'Archivist' if feat_mode == 'files' else 'Lift Attendant'
            fkey = 'lost_in_files' if feat_mode == 'files' else 'express'
            who = next(v for v in self.up() if v['class'] == cls_want and v['level'] >= 2 and self._feat_avail(v, fkey))
            self._use_feat(who, fkey)
            out.append('%s uses %s!' % (who['name'], 'Lost in the Files (the right form, one revision out of date)' if feat_mode == 'files' else 'Express (the lift apologises the whole way up)'))
            if d.get('round'):
                out.append(ch['Full'])
                if ch.get('Flag', {}).get('Full'):
                    self.flags.add(ch['Flag']['Full'])
                if d.get('go'):
                    out += self.goto(d['go'])
                return out
            out.append(ch.get('Pass', ch.get('Say', 'It works.')))
            for k in ('flag_pass', 'flag_pass2', 'flag', 'flag2'):
                if d.get(k):
                    self.flags.add(d[k])
            if d.get('pass_go'):
                out += self.goto(d['pass_go'])
            elif d.get('go'):
                out += self.goto(d['go'])
            return out

        if d.get('check'):
            ok, who = self._check(d['check']['skills'], d['check']['dc'], out)
            if ok and d.get('then'):
                ok, who = self._check(d['then']['skills'], d['then']['dc'], out)
            out.append(ch['Pass'] if ok else ch['Fail'])
            if ok and who.get('bark') and ('bark', self.scene) not in self.done:
                self.done.add(('bark', self.scene))
                out.append(who['bark'])
            # Always apply unconditional attempt flags (fixes Mission 5 tried-penny / tried-crane / tried-chair!)
            for k in ('flag', 'flag2'):
                if d.get(k):
                    self.flags.add(d[k])
            if ok:
                for k in ('flag_pass', 'flag_pass2'):
                    if d.get(k):
                        self.flags.add(d[k])
                if d.get('unflag_pass'):
                    self.flags.discard(d['unflag_pass'])
                for f, line in (ch.get('SayIf') or {}).items():
                    if f in self.flags:
                        out.append(line)
            elif d.get('fail_frown'):
                if who.get('quirk') == 'Forgettable Face' and who.get('quirk_uses', 0) == 0:
                    _, ql = rules.quirk_use(who, self.dice)
                    out += ql + ['Forgettable Face: whoever saw %s forgets they were there.' % who['name']]
                else:
                    out += rules.frown(who, 1, self.style, d['fail_frown'])
            if ok and d.get('pass_go'):
                out += self.goto(d['pass_go'])
            elif d.get('go'):
                out += self.goto(d['go'])
            return out

        if d.get('round'):
            b = self._round(d['round']['skills'], d['round']['dc'], out)
            out.append(ch[b])
            if ch.get('Flag', {}).get(b):
                self.flags.add(ch['Flag'][b])
            for k in ('flag', 'flag2'):
                if d.get(k):
                    self.flags.add(d[k])
            if ch.get('Go', {}).get(b):
                out += self.goto(ch['Go'][b])
                return out
            if d.get('go'):
                out += self.goto(d['go'])
                return out

        if d.get('quirk'):
            seen, lines = rules.quirk_use(me, self.dice)
            out += lines
            if seen:
                out += rules.frown(me, 1, self.style, 'a Quirk, seen')
        if d.get('seen_frown'):
            if me.get('quirk') == 'Forgettable Face' and me.get('quirk_uses', 0) == 0:
                _, ql = rules.quirk_use(me, self.dice)
                out += ql + ['Forgettable Face: nobody remembers seeing you do it.']
            else:
                r = self.dice.d(20, 'was it seen')
                seen = r <= 10
                out.append('[ROLL] Was anyone looking? d20 %d (seen on 10 or less): %s.' % (r, 'SEEN' if seen else 'not seen'))
                if seen:
                    out += rules.frown(me, 1, self.style, d['seen_frown'])
        for k in ('flag', 'flag2'):
            if d.get(k):
                self.flags.add(d[k])
        if d.get('day'):
            self.day += d['day']
        if d.get('spare'):
            for v in self.team:
                v['spares'] += d['spare']
                v['free_spare'] = v.get('free_spare', 0) + d['spare']
        if ch.get('Say'):
            out.append(ch['Say'])
        for f, line in (ch.get('SayIf') or {}).items():
            if f in self.flags:
                out.append(line)
        if d.get('go'):
            out += self.goto(d['go'])
        return out

    def _fight_start(self, F):
        self.screen = 'fight'
        names = [x['name'] for x in F['Foes']]
        nth = ('first', 'second', 'third', 'fourth')

        def tell(i, nm):
            if names.count(nm) < 2:
                return nm
            k = [j for j, x in enumerate(names) if x == nm].index(i)
            return 'the %s %s' % (nth[k], nm.split(' ', 1)[1] if nm.split(' ', 1)[0].lower() in ('a', 'an', 'the') else nm)

        self.fight = {
            'foes': [dict(rules.foe(x['rank'], self.style, tell(i, x['name'])), body=x.get('body', False)) for i, x in enumerate(F['Foes'])],
            'round': 1, 'turn': 0, 'F': F, 'acted': set(),
            'spares_before': sum(v.get('spares_used', 0) for v in self.team),
        }
        out = ['A FIGHT: %s. Each of you acts in turn; then they do.' % ', '.join('%s (rank %d, HP %d)' % (f['name'], f['rank'], f['hp']) for f in self.fight['foes'])]
        for v in self.team:
            v['down'] = False
        return out

    def _hero(self):
        up = self.up()
        left = [v for v in up if v['name'] not in self.fight['acted']]
        return left[0] if left else None

    def _fight_options(self):
        f = self.fight
        h = self._hero()
        if h is None:
            return [(_foes_move_label(f['foes']), 'fight foes')]
        o = []
        for i, foe in enumerate(f['foes']):
            if not foe['down']:
                ab, _ = sheet.attack_bonus(h)
                pct = max(5, min(95, (21 - (foe['ac'] - ab)) * 5))
                o.append(('%s: hit %s with %s (%d%%; it has %d of %d)' % (h['name'], foe['name'], h['weapon']['name'], pct, foe['hp'], foe['max']), 'fight hit %d' % i))
        T = f['F'].get('Talk')
        if T:
            o.append(('%s: talk them down (%s DC %d)' % (h['name'], '/'.join(T['skills']), T['dc']), 'fight talk'))
        for i, A in enumerate(f['F'].get('Actions', [])):
            sk = sheet.best_skill(h, A['skills'])
            o.append(('%s: %s (%s DC %d)' % (h['name'], A['Text'], sk, A['dc']), 'fight act %d' % i))
            # Technician L2 Off Switch: once a mission auto-turn off a machine
            if h['class'] == 'Technician' and h['level'] >= 2 and self._feat_avail(h, 'off_switch') and 'off' in A['Text'].lower():
                o.append(('%s: Off Switch (simply turn it off, once a mission)' % h['name'], 'fight offswitch %d' % i))
        # Class active fight features:
        if h['class'] == 'Morale Officer':
            cha_m = max(1, rules.mod(h['scores']['Cha']))
            used_p = sum(1 for k in h.get('feat_used', []) if k.startswith('pep_'))
            if used_p < cha_m:
                o.append(('%s: Pep Talk (lowest-HP ally gains 1d6%+d temp HP, %d/%d left)' % (
                    h['name'], rules.mod(h['scores']['Cha']), cha_m - used_p, cha_m), 'fight peptalk'))
        if h['class'] == 'Technician' and self._feat_avail(h, 'have_you_tried_%d' % f['round']):
            if any(any(k in x['name'].lower() for k in ('unit', 'press', 'arm')) and not x['down'] for x in f['foes']):
                dc_t = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Int'])
                o.append(('%s: Have You Tried (machine Wis save DC %d or loses next turn)' % (h['name'], dc_t), 'fight haveyoutried'))
        if h['class'] == 'Caterer' and h['level'] >= 2 and self._feat_avail(h, 'hot_plate'):
            o.append(('%s: Hot Plate (throw something hot: 1d6%+d fire)' % (h['name'], rules.mod(h['scores']['Con'])), 'fight hotplate'))
        if h['class'] == 'Lift Attendant' and h['level'] >= 3 and self._feat_avail(h, 'doors_closing'):
            dc_d = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Cha'])
            o.append(('%s: Doors Closing (shut door on a foe, Dex save DC %d or held 1 round)' % (h['name'], dc_d), 'fight doors'))
        # Expanded Quirk fight actions (free first use per mission!):
        q = h.get('quirk')
        if h.get('quirk_uses', 0) == 0:
            if q == 'Machine Whisperer' and any(any(k in x['name'].lower() for k in ('unit', 'press', 'arm')) and not x['down'] for x in f['foes']):
                o.append(('%s: Machine Whisperer (a construct does nothing next turn)' % h['name'], 'fight quirk'))
            elif q == 'Soothing Voice':
                o.append(('%s: Soothing Voice (one officer, clerk or unit stops for one round to listen)' % h['name'], 'fight quirk'))
            elif q == 'Small Fire':
                o.append(('%s: Small Fire (startle a foe with a candle-flame distraction)' % h['name'], 'fight quirk'))
        if f['F'].get('Run'):
            o.append(('Everyone: run for the stairs', 'fight run'))
        return o

    def _fight_act(self, rest):
        f = self.fight
        F = f['F']
        out = []
        verb, _, arg = rest.partition(' ')
        if verb == 'run':
            out.append(F['Run'])
            return out + self._fight_end(ran=True)
        if verb == 'foes':
            return out + self._foes_turn()
        h = self._hero()
        f['acted'].add(h['name'])

        if verb == 'hit':
            foe = f['foes'][int(arg)]
            ab, dm = sheet.attack_bonus(h)
            adv = 0
            if F.get('Wool') and not f.get('wool'):
                f['wool'] = True
                adv = 1
                out.append('Granny Pruitt throws a ball of wool, for luck. (Advantage.)')
            r = rules.check(self.dice, ab, foe['ac'], adv=adv, what='%s attacks' % h['name'])
            if not r['ok'] and h.get('quirk') == 'Lucky' and h.get('quirk_uses', 0) == 0:
                _, ql = rules.quirk_use(h, self.dice)
                out += ql
                r = rules.check(self.dice, ab, foe['ac'], adv=adv, what='%s attacks (Lucky)' % h['name'])
            out.append('[ROLL] %s at %s: d20 %d %+d = %d vs AC %d. %s.' % (
                h['name'], foe['name'], r['d20'], ab, r['total'], foe['ac'], 'HIT' if r['ok'] else 'MISS'))
            if r['ok']:
                n, s = h['weapon']['dmg']
                is_const = any(k in foe['name'].lower() for k in ('unit', 'press', 'arm'))
                dmg = rules.roll_dmg(self.dice, (n, s, dm), 'damage') + (2 if (h['class'] == 'Hygienist' and is_const) else 0)
                if r['d20'] == 20:
                    dmg += rules.roll_dmg(self.dice, (n, s, 0), 'critical')
                foe['hp'] = max(0, foe['hp'] - max(1, dmg))
                out.append(' %d damage. %s' % (
                    max(1, dmg),
                    _fmt_down(F['Down'], foe['name']) if foe['hp'] == 0 else '%s has %d left.' % (_cap(foe['name']), foe['hp'])))
                if foe['hp'] == 0:
                    foe['down'] = True
                    if F.get('BodyStops') and foe.get('body'):
                        for x in f['foes']:
                            if not x['down']:
                                x['down'] = True
                                out.append(' %s goes still.' % _cap(x['name']))
                    # Hygienist L2 Mop Up: cleave attack once/turn when dropping a foe!
                    if h['class'] == 'Hygienist' and h['level'] >= 2:
                        nxt_foe = next((x for x in f['foes'] if not x['down']), None)
                        if nxt_foe:
                            r2 = rules.check(self.dice, ab, nxt_foe['ac'], what='%s Mop Up' % h['name'])
                            out.append('[ROLL] %s Mop Up at %s: d20 %d %+d = %d vs AC %d. %s.' % (
                                h['name'], nxt_foe['name'], r2['d20'], ab, r2['total'], nxt_foe['ac'], 'HIT' if r2['ok'] else 'MISS'))
                            if r2['ok']:
                                is_const2 = any(k in nxt_foe['name'].lower() for k in ('unit', 'press', 'arm'))
                                d2 = max(1, rules.roll_dmg(self.dice, (n, s, dm), 'Mop Up') + (2 if is_const2 else 0))
                                nxt_foe['hp'] = max(0, nxt_foe['hp'] - d2)
                                out.append(' %d Mop Up damage. %s' % (
                                    d2,
                                    _fmt_down(F['Down'], nxt_foe['name']) if nxt_foe['hp'] == 0 else '%s has %d left.' % (_cap(nxt_foe['name']), nxt_foe['hp'])))
                                if nxt_foe['hp'] == 0:
                                    nxt_foe['down'] = True
                                    if F.get('BodyStops') and nxt_foe.get('body'):
                                        for x in f['foes']:
                                            if not x['down']:
                                                x['down'] = True
                                                out.append(' %s goes still.' % _cap(x['name']))
        elif verb == 'peptalk':
            cha_m = max(1, rules.mod(h['scores']['Cha']))
            used_p = sum(1 for k in h.get('feat_used', []) if k.startswith('pep_'))
            if used_p < cha_m:
                self._use_feat(h, 'pep_%d' % (used_p + 1))
                tgt = min(self.up(), key=lambda x: x['hp'])
                thp = max(1, self.dice.d(6, 'Pep Talk') + rules.mod(h['scores']['Cha']))
                tgt['temp_hp'] = max(tgt.get('temp_hp', 0), thp)
                who_tgt = 'themselves' if tgt is h else tgt['name']
                out.append('%s gives %s a Pep Talk (+%d temp HP).' % (h['name'], who_tgt, thp))
        elif verb == 'talk':
            T = F['Talk']
            ok, _ = self._check_one(h, T['skills'], T['dc'], out)
            if ok:
                out.append(T['Pass'])
                for fl, line in (T.get('PassIf') or {}).items():
                    if fl in self.flags:
                        out.append(line)
                return out + self._fight_end()
            out.append(T['Fail'])
        elif verb == 'act':
            A = F['Actions'][int(arg)]
            ok, _ = self._check_one(h, A['skills'], A['dc'], out)
            out.append(A['Pass'] if ok else A['Fail'])
            if ok:
                return out + self._fight_end()
        elif verb == 'offswitch':
            self._use_feat(h, 'off_switch')
            A = F['Actions'][int(arg)]
            out.append('%s flips the Off Switch without hesitation.' % h['name'])
            out.append(A['Pass'])
            return out + self._fight_end()
        elif verb == 'haveyoutried':
            self._use_feat(h, 'have_you_tried_%d' % f['round'])
            tgt = next((x for x in f['foes'] if not x['down'] and any(k in x['name'].lower() for k in ('unit', 'press', 'arm'))),
                       next(x for x in f['foes'] if not x['down']))
            dc_t = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Int'])
            sv = rules.check(self.dice, 0, dc_t, what='%s Wis save' % tgt['name'])
            out.append('[ROLL] %s asks Have You Tried Turning It Off (%s Wis save d20 %d vs DC %d): %s.' % (
                h['name'], tgt['name'], sv['d20'], dc_t, 'resisted' if sv['ok'] else 'STALLED'))
            if not sv['ok']:
                tgt['skip'] = True
        elif verb == 'hotplate':
            self._use_feat(h, 'hot_plate')
            tgt = next(x for x in f['foes'] if not x['down'])
            dmg = max(1, self.dice.d(6, 'Hot Plate') + rules.mod(h['scores']['Con']))
            tgt['hp'] = max(0, tgt['hp'] - dmg)
            out.append('%s hurls a Hot Plate at %s for %d fire damage (%d left).' % (h['name'], tgt['name'], dmg, tgt['hp']))
            if tgt['hp'] == 0:
                tgt['down'] = True
        elif verb == 'doors':
            self._use_feat(h, 'doors_closing')
            tgt = next(x for x in f['foes'] if not x['down'])
            dc_d = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Cha'])
            sv = rules.check(self.dice, 1, dc_d, what='%s Dex save' % tgt['name'])
            out.append('[ROLL] %s calls Doors Closing on %s (Dex save %d vs DC %d): %s.' % (
                h['name'], tgt['name'], sv['total'], dc_d, 'slips free' if sv['ok'] else 'HELD 1 round'))
            if not sv['ok']:
                tgt['skip'] = True
        elif verb == 'quirk':
            seen, lines = rules.quirk_use(h, self.dice)
            out += lines
            if seen:
                out += rules.frown(h, 1, self.style, 'a Quirk, seen')
            tgt = next(x for x in f['foes'] if not x['down'])
            tgt['skip'] = True
            if h.get('quirk') == 'Small Fire':
                tgt['hp'] = max(1, tgt['hp'] - 2)
                out.append('A candle-sized flame startles %s (-2 HP, skips turn).' % tgt['name'])
            else:
                out.append('%s pauses politely, and does nothing next turn.' % _cap(tgt['name']))

        if all(x['down'] for x in f['foes']):
            return out + self._fight_end()
        if self._hero() is None:
            out += self._foes_turn()
        return out

    def _check_one(self, v, skills, dc, out):
        sk = sheet.best_skill(v, skills)
        b = sheet.skill_bonus(v, sk)
        adv = 1 if ((sk == 'Systems' and v['class'] == 'Technician') or
                    (v['class'] == 'Technician' and v['level'] >= 2 and sk in ('Systems', 'Arcana')) or
                    (v['class'] == 'Morale Officer' and sk in ('Persuasion', 'Etiquette'))) else 0
        r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s' % (v['name'], sk))
        out.append('[ROLL] %s, %s: d20 %d %+d = %d vs DC %d. %s.' % (
            v['name'], sk, r['d20'], b, r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
        return r['ok'], v

    def _foes_turn(self):
        f = self.fight
        F = f['F']
        out = []
        stewards = [x for x in self.up() if x['class'] == 'Safety Steward']
        stewards_l2 = [x for x in stewards if x['level'] >= 2]
        archivists_l3 = [x for x in self.up() if x['class'] == 'Archivist' and x['level'] >= 3]
        footnote_used = False
        stand_clear_used = False

        for foe in f['foes']:
            if foe['down']:
                continue
            if foe.pop('skip', False):
                continue
            up = self.up()
            if not up:
                break
            v = up[self.dice.d(len(up), 'who it picks') - 1]
            # Safety Steward L2 Stand Clear: intercept hit aimed at low-HP ally once/round
            if stewards_l2 and not stand_clear_used and v['class'] != 'Safety Steward' and v['hp'] <= v['max_hp'] // 2:
                st = stewards_l2[0]
                if st['hp'] > st['max_hp'] // 2:
                    stand_clear_used = True
                    out.append('%s steps in ("Stand Clear!") to take the blow for %s.' % (st['name'], v['name']))
                    v = st
            # Safety Steward L1 Hi-Vis + Archivist L3 Footnote impose disadvantage on foe attack!
            adv_foe = 0
            if stewards and v['class'] != 'Safety Steward':
                adv_foe = -1
            elif archivists_l3 and not footnote_used:
                footnote_used = True
                adv_foe = -1
                out.append('%s cites a Footnote sub-clause (disadvantage on %s).' % (archivists_l3[0]['name'], foe['name']))

            ac_eff = v['ac'] + v.pop('dodge_ac', 0)
            r = rules.check(self.dice, foe['hit'], ac_eff, adv=adv_foe, what='%s attacks' % foe['name'])
            out.append('[ROLL] %s at %s: d20 %d %+d = %d vs AC %d. %s.' % (
                foe['name'], v['name'], r['d20'], foe['hit'], r['total'], ac_eff, 'HIT' if r['ok'] else 'MISS'))
            if not r['ok'] and v['class'] == 'Courier' and v['level'] >= 3:
                v['dodge_ac'] = 1
                out.append(' %s steps clear (Return to Sender).' % v['name'])
            if r['ok']:
                dmg = rules.roll_dmg(self.dice, foe['dmg'], 'damage')
                thp = v.get('temp_hp', 0)
                if thp > 0:
                    absorb = min(thp, dmg)
                    v['temp_hp'] -= absorb
                    dmg -= absorb
                v['hp'] = max(0, v['hp'] - dmg)
                out.append(' ' + F['Hit'].format(foe=_cap(foe['name']), who=v['name']) + ' %d damage; %s has %d.' % (dmg, v['name'], v['hp']))
                if v['hp'] == 0:
                    if F.get('Hold'):
                        # Caterer L3 Comfort Food cancels one 'held' condition per mission!
                        cat3 = next((c for c in self.up() if c is not v and c['class'] == 'Caterer' and c['level'] >= 3 and self._feat_avail(c, 'comfort_food')), None)
                        if cat3:
                            self._use_feat(cat3, 'comfort_food')
                            v['hp'] = 2
                            out.append(' %s offers Comfort Food; %s shakes off the hold at 2 HP!' % (cat3['name'], v['name']))
                        else:
                            v['down'] = True
                            v['held'] = True
                            out.append(' %s is held, and walked politely to the lift.' % v['name'])
                    else:
                        v['down'] = True
                        out.append(' %s is out of the fight.' % v['name'])

        wf = F.get('WetFloor')
        if wf and f['round'] % 2 == 1 and self.up():
            v = self.up()[self.dice.d(len(self.up()), 'who is on the wet floor') - 1]
            if v.get('quirk') == 'Damp Lungs' and v.get('quirk_uses', 0) == 0:
                _, ql = rules.quirk_use(v, self.dice)
                out += ql + ['%s ignores the damp trail completely.' % v['name']]
            elif any(la['class'] == 'Lift Attendant' for la in self.up()):
                la = next(la for la in self.up() if la['class'] == 'Lift Attendant')
                out.append('%s calls "Mind the Gap!" and steadies %s on the wet floor.' % (la['name'], v['name']))
            else:
                b = rules.mod(v['scores'][wf['save']]) + (rules.prof(v['level']) if wf['save'] in v['saves'] else 0)
                adv_wf = 1 if ((v['class'] == 'Hygienist' and v['level'] >= 3) or v.get('quirk') == 'Too Calm') else 0
                r = rules.check(self.dice, b, wf['dc'], adv=adv_wf, what='wet floor')
                out.append('[ROLL] %s on the wet floor, Dexterity save: d20 %d %+d = %d vs DC %d. %s.' % (
                    v['name'], r['d20'], b, r['total'], wf['dc'], 'steady' if r['ok'] else 'PRONE (a slip; no harm but dignity)'))

        f['round'] += 1
        f['acted'] = set()
        if not self.up():
            out.append(F.get('Lost', 'Everyone is down. The corridor is very clean.'))
            return out + self._fight_end(lost=True)
        out.append('ROUND %d.' % f['round'])
        return out

    def _fight_end(self, ran=False, lost=False):
        F = self.fight['F']
        sp_before = self.fight.get('spares_before', 0)
        out = []
        for v in self.team:
            v['temp_hp'] = 0
            v.pop('dodge_ac', 0)
            if v['down'] and v.pop('held', False):
                v['hp'], v['down'] = max(1, v['hp']), False
                out.append('%s is let go at the lift, with an apology and a leaflet.' % v['name'])
                continue
            if v['down']:
                out += rules.spare(v, self.dice, self.style)
                if self.style != 'story' and not v['retired']:
                    if F.get('SpareSay'):
                        out.append(F['SpareSay'])
                    v['spares_used'] = v.get('spares_used', 0) + 1
                v['down'] = False
        # Technician L3 Spare Parts post-fight mend!
        for tc in self.up():
            if tc['class'] == 'Technician' and tc['level'] >= 3 and self._feat_avail(tc, 'spare_parts'):
                inj = [x for x in self.up() if x['hp'] < x['max_hp']]
                if inj:
                    self._use_feat(tc, 'spare_parts')
                    tgt = min(inj, key=lambda x: x['hp'])
                    heal = max(1, self.dice.d(8, 'Spare Parts') + rules.mod(tc['scores']['Int']))
                    tgt['hp'] = min(tgt['max_hp'], tgt['hp'] + heal)
                    who_tgt = 'themselves' if tgt is tc else tgt['name']
                    out.append('%s mends %s with Spare Parts (+%d HP -> %d/%d).' % (tc['name'], who_tgt, heal, tgt['hp'], tgt['max_hp']))
        # Safety Steward L3 Incident Report: if 0 Spares used in fight, team gains +1 Smile!
        sp_after = sum(v.get('spares_used', 0) for v in self.team)
        if not lost and not ran and sp_after == sp_before:
            for st in self.up():
                if st['class'] == 'Safety Steward' and st['level'] >= 3 and self._feat_avail(st, 'incident_report'):
                    self._use_feat(st, 'incident_report')
                    out.append('%s files a spotless Incident Report (zero Spares used)!' % st['name'])
                    for al in self.team:
                        if not al.get('retired'):
                            out += rules.smile(al, 1, 'Incident Report')
                    break
        self.fight = None
        return out + self.goto(F['After'])

    def _end(self):
        M = self.mission
        out = ['']
        ends = M.get('EndIf')
        if ends:
            hit = next((k for k in ends if k != 'else' and k in self.flags), 'else')
            out += ends.get(hit, [])
        out += M.get('End', [])
        out += ['', 'THE DEBRIEF (level 38)']
        me = self.team[0]
        out.append('You read your secret order aloud: "%s"' % me.get('order', ''))
        used = sum(v.get('spares_used', 0) for v in self.team)
        TW = team_words()['Debrief']
        if used:
            out.append(TW['SpareUsed'] % used)
        D = M.get('Debrief', {})
        for f, n in (D.get('SmileIf') or {}).items():
            if (f[4:] not in self.flags) if f.startswith('not ') else (f in self.flags):
                for v in self.team:
                    out += self._award_smile(v, n, (D.get('SmileWhy') or {}).get(f, 'mission %d' % (self.mi + 1)))
        for f, n in (D.get('SmileMe') or {}).items():
            if f in self.flags:
                out += self._award_smile(me, n, (D.get('SmileWhy') or {}).get(f, 'mission %d' % (self.mi + 1)))
        for f, n in (D.get('FrownIf') or {}).items():
            if f in self.flags:
                for v in self.team:
                    out += rules.frown(v, n, self.style, (D.get('FrownWhy') or {}).get(f, 'mission %d' % (self.mi + 1)))
        # CLR-15 #4 + Clock GEM-28 §1.1: M4 Act Commendation = +1 Smile & 2-Star floor; Acts 2-4 (M8/M12/M16) = +1 Smile & +1 Star
        if self.mi == 3:
            out.append('SUNNY issues an Act Commendation for bringing Form 1-A before the Countersigning Office!')
            for v in self.team:
                if not v.get('retired'):
                    out += rules.smile(v, 1, 'Act Commendation')
                    if v['stars'] < 2:
                        v['stars'] = 2
                        out.append(' %s is promoted to 2 stars by Act Commendation.' % v['name'])
        elif self.mi in (7, 11, 15):
            out.append('SUNNY issues an Act Commendation for completing Act %d!' % ((self.mi + 1) // 4))
            for v in self.team:
                if not v.get('retired'):
                    out += rules.smile(v, 1, 'Act Commendation')
                    if v['stars'] < rules.STAR_MAX:
                        v['stars'] += 1
                        out.append(' %s is promoted to %d stars by Act Commendation.' % (v['name'], v['stars']))
        out += D.get('Say', [])
        if D.get('KeepTheForm'):
            out.append(TW['KeepTheForm'])
        out.append(TW['Ask'])
        self.screen = 'debrief'
        return out

    def _make_card(self, cmd, label, form_code, kind, title, who, badge, detail, body, playable=True, reason='', sunny_note=''):
        return {
            'cmd': cmd,
            'label': label,
            'playable': bool(playable),
            'reason': reason if not playable else '',
            'form_code': form_code,
            'kind': kind,
            'title': title,
            'who': who,
            'badge': badge,
            'detail': detail,
            'body': body,
            'sunny_note': sunny_note or _SUNNY_NOTES.get(kind, _SUNNY_NOTES['Choice']),
        }

    def _missing_if_reason(self, ch):
        cid = ch.get('Id', '')
        if cid in ('penny2', 'crane2', 'chair2', 'lapse', 'vote2', 'leg2'):
            return None
        cond = ch.get('If', '')
        if not cond:
            return None
        missing_pos = []
        failed_neg = []
        for c in cond.split(' and '):
            neg = c.startswith('not ')
            f = c[4:] if neg else c
            if neg and f in self.flags:
                failed_neg.append(f)
            elif not neg and f not in self.flags:
                missing_pos.append(f)
        if failed_neg and not missing_pos:
            return None
        if missing_pos:
            f0 = missing_pos[0]
            return _FLAG_REASON.get(f0, 'Requires prior step (%s)' % f0.replace('-', ' '))
        return None

    def _scene_card_entry(self, ch, idx, playable=True, reason=''):
        d = ch['Do']
        base_text = ch['Text'].strip()
        short_title = base_text.split(' (')[0].rstrip('.')
        if len(short_title) > 46:
            short_title = short_title[:43].rsplit(' ', 1)[0] + '...'
        label = ch['Text']
        who = 'Team'
        kind = 'Choice'
        badge = 'Proceed'
        detail = 'Direct choice — no d20 check required.'
        if d.get('check') and self.up():
            k = d['check']
            actor = max(self.up(), key=lambda v: sheet.skill_bonus(v, sheet.best_skill(v, k['skills'])))
            sk = sheet.best_skill(actor, k['skills'])
            bonus = sheet.skill_bonus(actor, sk)
            adv = self._skill_adv(actor, sk)
            pct = max(5, min(95, (21 - (k['dc'] - bonus)) * 5))
            label += ' [%s, %s DC %d]' % (actor['name'], sk, k['dc'])
            kind = 'Check'
            who = actor['name']
            badge = '%s DC %d' % (_SHORT_SKILL.get(sk, sk), k['dc'])
            adv_tag = ' (Advantage)' if adv > 0 else ''
            detail = '%s rolls d20 %+d vs DC %d (%s, ~%d%%%s).' % (actor['name'], bonus, k['dc'], sk, pct, adv_tag)
            if d.get('fail_frown'):
                detail += ' Failure risks +1 Frown.'
        elif d.get('round'):
            k = d['round']
            sk_join = ' or '.join(k['skills'])
            label += ' [check round, %s, DC %d]' % (sk_join, k['dc'])
            kind = 'Check Round'
            who = 'All Volunteers'
            badge = 'Round DC %d' % k['dc']
            detail = 'Every standing Volunteer rolls %s vs DC %d (Full 4/4, Half 2+/4, Fewer 0-1/4).' % (sk_join, k['dc'])
        elif d.get('quirk'):
            kind = 'Quirk'
            me = self.team[0] if self.team else {'name': 'You', 'quirk': 'Quirk', 'quirk_uses': 0}
            who = me['name']
            free = me.get('quirk_uses', 0) == 0
            badge = 'Free 1st Use' if free else 'Seen <= 10'
            detail = '%s uses %s (%s).' % (me['name'], me.get('quirk') or 'Quirk', 'free first use this mission' if free else 'd20 <= 10 risks +1 Frown')
        elif d.get('day'):
            badge = '+%d Day' % d['day']
            detail = 'Advances mission clock by %d day; no d20 check.' % d['day']
        elif d.get('seen_frown'):
            badge = 'Stealth Risk'
            detail = 'SUNNY checks if anyone notices (d20 <= 10 adds +1 Frown).'
        code = 'FORM M%d-%02d' % (self.mi + 1, idx)
        return self._make_card(
            'pick %s' % ch['Id'], label, code, kind, short_title, who, badge, detail, base_text,
            playable=playable, reason=reason)

    def _scene_card_options(self):
        sc = self.mission['Scenes'][self.scene]
        playable_cards = []
        dimmed_cards = []
        express_added = False
        express_dim_added = False
        shortcut_dim_added = False
        files_dim_added = False

        for idx, ch in enumerate(sc['Choices'], 1):
            done_here = ch.get('Once') and (self.scene, ch['Id']) in self.done
            ok_cond = self._ok_if(ch)
            if done_here:
                if ok_cond:
                    dimmed_cards.append(self._scene_card_entry(ch, idx, playable=False, reason='Completed in this scene'))
                continue
            if not ok_cond:
                why = self._missing_if_reason(ch)
                if why:
                    dimmed_cards.append(self._scene_card_entry(ch, idx, playable=False, reason=why))
                continue

            playable_cards.append(self._scene_card_entry(ch, idx, playable=True))
            d = ch['Do']

            if d.get('round') and any(s in ('Athletics', 'Stealth', 'Survival', 'Queueing') for s in d['round']['skills']):
                added_sc = False
                for cr in self.up():
                    if cr['class'] == 'Courier' and cr['level'] >= 2 and self._feat_avail(cr, 'short_cut'):
                        lbl = '%s: Short Cut (skip travel check round -> Full success, once a mission)' % cr['name']
                        playable_cards.append(self._make_card(
                            'pick %s__shortcut' % ch['Id'], lbl, 'FEAT CR-L2', 'Feature',
                            'Short Cut: %s' % ch['Text'].split(' (')[0].rstrip('.'), cr['name'], '1/Mission',
                            'Courier Lv 2 feature: bypasses the travel check round with automatic Full success.',
                            lbl, playable=True))
                        added_sc = True
                        break
                if not added_sc and not shortcut_dim_added:
                    for cr in self.up():
                        if cr['class'] == 'Courier':
                            why = 'Unlocks at Level 2 (currently Lv %d)' % cr['level'] if cr['level'] < 2 else 'Spent for this mission (1/mission)'
                            lbl = '%s: Short Cut (skip travel check round -> Full success, once a mission)' % cr['name']
                            dimmed_cards.append(self._make_card(
                                'pick %s__shortcut' % ch['Id'], lbl, 'FEAT CR-L2', 'Feature',
                                'Courier Short Cut', cr['name'], 'Lv 2 · 1/Msn',
                                'Courier Lv 2 feature: bypasses one travel check round per mission with Full success.',
                                lbl, playable=False, reason=why))
                            shortcut_dim_added = True
                            break

            if d.get('check') and any(s in ('Forms', 'Etiquette', 'History') for s in d['check']['skills']):
                added_ar = False
                for ar in self.up():
                    if ar['class'] == 'Archivist' and ar['level'] >= 2 and self._feat_avail(ar, 'lost_in_files'):
                        lbl = '%s: Lost in the Files (produce the right form, one revision out of date, once a mission)' % ar['name']
                        playable_cards.append(self._make_card(
                            'pick %s__files' % ch['Id'], lbl, 'FEAT AR-L2', 'Feature',
                            'Lost in the Files', ar['name'], 'Auto-Pass · 1/Msn',
                            'Archivist Lv 2 feature: produces the required form and passes automatically (once a mission).',
                            lbl, playable=True))
                        added_ar = True
                        break
                if not added_ar and not files_dim_added:
                    for ar in self.up():
                        if ar['class'] == 'Archivist':
                            why = 'Unlocks at Level 2 (currently Lv %d)' % ar['level'] if ar['level'] < 2 else 'Spent for this mission (1/mission)'
                            lbl = '%s: Lost in the Files (produce the right form, one revision out of date, once a mission)' % ar['name']
                            dimmed_cards.append(self._make_card(
                                'pick %s__files' % ch['Id'], lbl, 'FEAT AR-L2', 'Feature',
                                'Lost in the Files', ar['name'], 'Lv 2 · 1/Msn',
                                'Archivist Lv 2 feature: auto-passes one Forms, Etiquette, or History check per mission.',
                                lbl, playable=False, reason=why))
                            files_dim_added = True
                            break

            if not express_added and 'lift' in ch['Text'].lower() and (d.get('check') or d.get('round')):
                for la in self.up():
                    if la['class'] == 'Lift Attendant' and la['level'] >= 2 and self._feat_avail(la, 'express'):
                        lbl = '%s: Express Lift (take a lift one star above grade, once a mission)' % la['name']
                        playable_cards.append(self._make_card(
                            'pick %s__express' % ch['Id'], lbl, 'FEAT LA-L2', 'Feature',
                            'Express Lift Pass', la['name'], 'Auto-Pass · 1/Msn',
                            'Lift Attendant Lv 2 feature: commands the lift straight through without rolling (once a mission).',
                            lbl, playable=True))
                        express_added = True
                        break
                if not express_added and not express_dim_added:
                    for la in self.up():
                        if la['class'] == 'Lift Attendant':
                            why = 'Unlocks at Level 2 (currently Lv %d)' % la['level'] if la['level'] < 2 else 'Spent for this mission (1/mission)'
                            lbl = '%s: Express Lift (take a lift one star above grade, once a mission)' % la['name']
                            dimmed_cards.append(self._make_card(
                                'pick %s__express' % ch['Id'], lbl, 'FEAT LA-L2', 'Feature',
                                'Express Lift Pass', la['name'], 'Lv 2 · 1/Msn',
                                'Lift Attendant Lv 2 feature: commands a lift trip one star above grade once per mission.',
                                lbl, playable=False, reason=why))
                            express_dim_added = True
                            break

        return playable_cards + dimmed_cards

    def _fight_card_options(self):
        f = self.fight
        h = self._hero()
        if h is None:
            lbl = _foes_move_label(f['foes'])
            return [self._make_card(
                'fight foes', lbl, 'ROUND-%02d' % f['round'], 'Action',
                lbl.rstrip('.'), 'Opposing Side', 'Enemy Turn',
                'All standing Volunteers have acted this round; resolve enemy actions and hazards.',
                lbl, playable=True)]

        playable_cards = []
        dimmed_cards = []
        ab, dm = sheet.attack_bonus(h)
        wn, ws = h['weapon']['dmg']
        has_construct = any(any(k in x['name'].lower() for k in ('unit', 'press', 'arm')) and not x['down'] for x in f['foes'])

        for i, foe in enumerate(f['foes']):
            pct = max(5, min(95, (21 - (foe['ac'] - ab)) * 5))
            is_const = any(k in foe['name'].lower() for k in ('unit', 'press', 'arm'))
            plus = dm + (2 if (h['class'] == 'Hygienist' and is_const) else 0)
            dmg_str = '%dd%d%s' % (wn, ws, ('%+d' % plus) if plus else '')
            lbl = '%s: hit %s with %s (%d%%; it has %d of %d)' % (h['name'], foe['name'], h['weapon']['name'], pct, foe['hp'], foe['max'])
            title = 'Strike %s' % foe['name']
            if len(title) > 42:
                title = title[:39].rsplit(' ', 1)[0] + '...'
            detail = '%s attacks %s (%s): d20 %+d vs AC %d (%d%%, %s dmg; HP %d/%d).' % (
                h['name'], foe['name'], h['weapon']['name'], ab, foe['ac'], pct, dmg_str, foe['hp'], foe['max'])
            if not foe['down']:
                playable_cards.append(self._make_card(
                    'fight hit %d' % i, lbl, 'ACT-HIT-%d' % (i + 1), 'Attack',
                    title, h['name'], '%d%% · %s' % (pct, dmg_str), detail, lbl, playable=True))
            else:
                dimmed_cards.append(self._make_card(
                    'fight hit %d' % i, lbl, 'ACT-HIT-%d' % (i + 1), 'Attack',
                    title, h['name'], '0/%d HP' % foe['max'], detail, lbl,
                    playable=False, reason='Target already down (0/%d HP)' % foe['max']))

        T = f['F'].get('Talk')
        if T:
            sk = sheet.best_skill(h, T['skills'])
            bonus = sheet.skill_bonus(h, sk)
            pct = max(5, min(95, (21 - (T['dc'] - bonus)) * 5))
            lbl = '%s: talk them down (%s DC %d)' % (h['name'], '/'.join(T['skills']), T['dc'])
            playable_cards.append(self._make_card(
                'fight talk', lbl, 'ACT-TALK', 'Talk',
                'Talk Them Down', h['name'], '%s DC %d' % (_SHORT_SKILL.get(sk, sk), T['dc']),
                '%s rolls %s (d20 %+d vs DC %d, ~%d%%) to end the encounter peacefully.' % (h['name'], sk, bonus, T['dc'], pct),
                lbl, playable=True))

        for i, A in enumerate(f['F'].get('Actions', [])):
            sk = sheet.best_skill(h, A['skills'])
            bonus = sheet.skill_bonus(h, sk)
            pct = max(5, min(95, (21 - (A['dc'] - bonus)) * 5))
            lbl = '%s: %s (%s DC %d)' % (h['name'], A['Text'], sk, A['dc'])
            playable_cards.append(self._make_card(
                'fight act %d' % i, lbl, 'ACT-OBJ-%d' % (i + 1), 'Action',
                _cap(A['Text'].rstrip('.')), h['name'], '%s DC %d' % (_SHORT_SKILL.get(sk, sk), A['dc']),
                '%s attempts "%s" using %s (d20 %+d vs DC %d, ~%d%%).' % (h['name'], A['Text'], sk, bonus, A['dc'], pct),
                lbl, playable=True))
            if h['class'] == 'Technician' and 'off' in A['Text'].lower():
                lbl_os = '%s: Off Switch (simply turn it off, once a mission)' % h['name']
                if h['level'] >= 2 and self._feat_avail(h, 'off_switch'):
                    playable_cards.append(self._make_card(
                        'fight offswitch %d' % i, lbl_os, 'FEAT TC-L2', 'Feature',
                        'Off Switch', h['name'], 'Auto · 1/Msn',
                        'Technician Lv 2 feature: powers down the machine immediately with no check required.',
                        lbl_os, playable=True))
                else:
                    why = 'Unlocks at Level 2 (currently Lv %d)' % h['level'] if h['level'] < 2 else 'Spent for this mission (1/mission)'
                    dimmed_cards.append(self._make_card(
                        'fight offswitch %d' % i, lbl_os, 'FEAT TC-L2', 'Feature',
                        'Off Switch', h['name'], 'Lv 2 · 1/Msn',
                        'Technician Lv 2 feature: turns off one machine automatically once per mission.',
                        lbl_os, playable=False, reason=why))

        if h['class'] == 'Morale Officer':
            cha_m = max(1, rules.mod(h['scores']['Cha']))
            used_p = sum(1 for k in h.get('feat_used', []) if k.startswith('pep_'))
            left_p = max(0, cha_m - used_p)
            lbl_p = '%s: Pep Talk (lowest-HP ally gains 1d6%+d temp HP, %d/%d left)' % (
                h['name'], rules.mod(h['scores']['Cha']), left_p, cha_m)
            det_p = 'Morale Officer Lv 1 action: grants 1d6%+d temporary HP to the most injured standing Volunteer (%d/%d remaining).' % (
                rules.mod(h['scores']['Cha']), left_p, cha_m)
            if used_p < cha_m:
                playable_cards.append(self._make_card(
                    'fight peptalk', lbl_p, 'FEAT MO-L1', 'Feature',
                    'Pep Talk', h['name'], '%d/%d Left' % (left_p, cha_m), det_p, lbl_p, playable=True))
            else:
                dimmed_cards.append(self._make_card(
                    'fight peptalk', lbl_p, 'FEAT MO-L1', 'Feature',
                    'Pep Talk', h['name'], '0/%d Left' % cha_m, det_p, lbl_p,
                    playable=False, reason='All Pep Talks spent (%d/%d this mission)' % (cha_m, cha_m)))

        if h['class'] == 'Technician':
            dc_t = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Int'])
            lbl_t = '%s: Have You Tried (machine Wis save DC %d or loses next turn)' % (h['name'], dc_t)
            det_t = 'Technician Lv 1 action: target machine rolls Wisdom save vs DC %d or stalls for 1 round.' % dc_t
            avail_round = self._feat_avail(h, 'have_you_tried_%d' % f['round'])
            if avail_round and has_construct:
                playable_cards.append(self._make_card(
                    'fight haveyoutried', lbl_t, 'FEAT TC-L1', 'Feature',
                    'Have You Tried', h['name'], 'Wis DC %d' % dc_t, det_t, lbl_t, playable=True))
            else:
                why = 'Already used in Round %d' % f['round'] if not avail_round else 'Requires an active machine or unit'
                dimmed_cards.append(self._make_card(
                    'fight haveyoutried', lbl_t, 'FEAT TC-L1', 'Feature',
                    'Have You Tried', h['name'], 'Wis DC %d' % dc_t, det_t, lbl_t,
                    playable=False, reason=why))

        if h['class'] == 'Caterer':
            lbl_c = '%s: Hot Plate (throw something hot: 1d6%+d fire)' % (h['name'], rules.mod(h['scores']['Con']))
            det_c = 'Caterer Lv 2 feature: hurls a hot plate at the lead foe for 1d6%+d fire damage (once a mission).' % rules.mod(h['scores']['Con'])
            if h['level'] >= 2 and self._feat_avail(h, 'hot_plate'):
                playable_cards.append(self._make_card(
                    'fight hotplate', lbl_c, 'FEAT CT-L2', 'Feature',
                    'Hot Plate', h['name'], '1d6%+d Fire' % rules.mod(h['scores']['Con']), det_c, lbl_c, playable=True))
            else:
                why = 'Unlocks at Level 2 (currently Lv %d)' % h['level'] if h['level'] < 2 else 'Spent for this mission (1/mission)'
                dimmed_cards.append(self._make_card(
                    'fight hotplate', lbl_c, 'FEAT CT-L2', 'Feature',
                    'Hot Plate', h['name'], 'Lv 2 · 1/Msn', det_c, lbl_c, playable=False, reason=why))

        if h['class'] == 'Lift Attendant':
            dc_d = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Cha'])
            lbl_d = '%s: Doors Closing (shut door on a foe, Dex save DC %d or held 1 round)' % (h['name'], dc_d)
            det_d = 'Lift Attendant Lv 3 feature: target foe rolls Dexterity save vs DC %d or is held 1 round (once a mission).' % dc_d
            if h['level'] >= 3 and self._feat_avail(h, 'doors_closing'):
                playable_cards.append(self._make_card(
                    'fight doors', lbl_d, 'FEAT LA-L3', 'Feature',
                    'Doors Closing', h['name'], 'Dex DC %d' % dc_d, det_d, lbl_d, playable=True))
            else:
                why = 'Unlocks at Level 3 (currently Lv %d)' % h['level'] if h['level'] < 3 else 'Spent for this mission (1/mission)'
                dimmed_cards.append(self._make_card(
                    'fight doors', lbl_d, 'FEAT LA-L3', 'Feature',
                    'Doors Closing', h['name'], 'Lv 3 · 1/Msn', det_d, lbl_d, playable=False, reason=why))

        q = h.get('quirk')
        if q in ('Machine Whisperer', 'Soothing Voice', 'Small Fire'):
            q_desc = {
                'Machine Whisperer': 'a construct does nothing next turn',
                'Soothing Voice': 'one officer, clerk or unit stops for one round to listen',
                'Small Fire': 'startle a foe with a candle-flame distraction',
            }[q]
            lbl_q = '%s: %s (%s)' % (h['name'], q, q_desc)
            det_q = 'Quirk action (%s): %s. Free once per mission.' % (q, q_desc)
            if h.get('quirk_uses', 0) == 0 and (q != 'Machine Whisperer' or has_construct):
                playable_cards.append(self._make_card(
                    'fight quirk', lbl_q, 'QUIRK-ACT', 'Quirk',
                    q, h['name'], 'Free 1/Msn', det_q, lbl_q, playable=True))
            else:
                why = 'Free mission Quirk already spent' if h.get('quirk_uses', 0) > 0 else 'Requires an active construct target'
                dimmed_cards.append(self._make_card(
                    'fight quirk', lbl_q, 'QUIRK-ACT', 'Quirk',
                    q, h['name'], 'Quirk', det_q, lbl_q, playable=False, reason=why))

        if f['F'].get('Run'):
            lbl_r = 'Everyone: run for the stairs'
            playable_cards.append(self._make_card(
                'fight run', lbl_r, 'ACT-EXIT', 'Action',
                'Run for the Stairs', 'All Volunteers', 'Retreat',
                'Withdraws the entire Volunteer team from the encounter immediately.',
                lbl_r, playable=True))

        return playable_cards + dimmed_cards

    def card_options(self):
        """GEM-32: Shared structured card model for both pygame view and text console.
        Playable entries always match self.options() 1-for-1 in order; consumes zero RNG."""
        W = data('welcome')
        s = self.screen
        if s == 'welcome':
            return [self._make_card(
                'ring', 'Ring the bell.', 'INTAKE-00', 'Intake',
                'Ring the Desk Bell', 'Applicant', 'Begin Intake',
                'Wakes the speaker in the desk lamp on Level 39 to begin Volunteer intake.',
                'Ring the bell on SUNNY\'s intake desk (PLEASE RING ONCE).')]
        if s == 'style':
            notes = {
                'story': 'Foes step down 1 rank; downed Volunteers stand back up at 1 HP without burning a Spare.',
                'thick': 'Standard Gladhaven rules: 5 Spares, Gap rolls on reprint, and full enemy ranks.',
                'master': 'Foes hit harder (+1 hit, +10% HP) and every Frown incident adds +1 extra Frown.',
            }
            titles = {'story': 'Story-Heavy Pace', 'thick': 'In the Thick of It', 'master': 'Master Clearance'}
            return [self._make_card(
                'style %s' % k, W['Styles'][k], 'STYLE-%02d' % (i + 1), 'Intake',
                titles.get(k, k.title()), 'Campaign Rule', rules.STYLE_NAME[k],
                notes.get(k, W['Styles'][k]), W['Styles'][k]) for i, k in enumerate(rules.STYLES)]
        if s == 'dice':
            return [
                self._make_card(
                    'dice own', W['DiceOwn'], 'DICE-OWN', 'Intake',
                    'Roll My Own Physical d20', 'Tabletop Mode', 'Manual d20',
                    'Prompts you to type your physical d20 face (1-20) on checks and attacks, or press Enter to let SUNNY roll.',
                    W['DiceOwn']),
                self._make_card(
                    'dice sunny', W['DiceSunny'], 'DICE-SUN', 'Intake',
                    'Let SUNNY Roll Automatically', 'Standard Mode', 'Auto d20',
                    'SUNNY rolls every d20 deterministically from the campaign seed and logs the full math.',
                    W['DiceSunny']),
            ]
        if s == 'name':
            return [self._make_card(
                'name ?', '(type your name)', 'BOX-01', 'Intake',
                'Box 1: Volunteer Name', 'Regulation Pen', 'Type + Enter',
                'Type your Volunteer\'s name (up to 24 characters) and press Enter to file Box 1.',
                'Enter your public Volunteer name on Form 1-A, Box 1.')]
        if s == 'class':
            cards = []
            for i, c in enumerate(sheet.book()['Classes'], 1):
                lbl = '%s (hit die d%d; saves %s). %s' % (c['Name'], c['HitDie'], ', '.join(c['Saves']), c['Features']['1'])
                cards.append(self._make_card(
                    'class %s' % c['Name'], lbl, 'CLASS-%02d' % i, 'Intake',
                    c['Name'], 'Box 2 · Public Class', 'd%d · %s' % (c['HitDie'], '/'.join(c['Saves'])),
                    'Hit Die d%d · Saves: %s · Skills: %s.' % (c['HitDie'], ', '.join(c['Saves']), ', '.join(c['Skills'])),
                    c['Features']['1']))
            return cards
        if s == 'scores':
            placed = self.form.get('placed', {})
            left = [v for v in rules.STANDARD_ARRAY if v not in placed.values()]
            nxt = left[0]
            mod_s = '%+d' % rules.mod(nxt)
            cls_nm = self.form.get('class', 'Volunteer')
            playable = [
                self._make_card(
                    'score %s %d' % (a, nxt), 'Put %d in %s' % (nxt, a), 'SCORE-%s' % a.upper(), 'Intake',
                    'Assign %d to %s' % (nxt, a), 'Box 3 · Standard Array', '%s (%s)' % (a, mod_s),
                    'Places score %d (modifier %s) into %s. Remaining array values: %s.' % (
                        nxt, mod_s, a, ', '.join(map(str, left))),
                    'Put %d in %s on your intake sheet.' % (nxt, a))
                for a in ORDER if a not in placed
            ]
            auto_lbl = 'Lay them out the usual way for a %s' % cls_nm
            order_preview = ', '.join('%s %d' % (a, v) for a, v in zip(sheet.best_order(sheet.klass(cls_nm)), rules.STANDARD_ARRAY))
            playable.append(self._make_card(
                'score auto', auto_lbl, 'SCORE-AUTO', 'Intake',
                'Recommended %s Array' % cls_nm, 'Box 3 · Auto-Fill', 'Auto-Assign',
                'Recommended class spread: %s.' % order_preview, auto_lbl))
            dimmed = [
                self._make_card(
                    'score %s %d' % (a, placed[a]), 'Put %d in %s' % (placed[a], a), 'SCORE-%s' % a.upper(), 'Intake',
                    '%s: %d (%+d)' % (a, placed[a], rules.mod(placed[a])), 'Box 3 · Filed', 'Filed %d' % placed[a],
                    '%s is already recorded at %d (modifier %+d).' % (a, placed[a], rules.mod(placed[a])),
                    'Ability box %s has already been filled in.' % a,
                    playable=False, reason='Already assigned %d in Box 3' % placed[a])
                for a in ORDER if a in placed
            ]
            return playable + dimmed
        if s == 'skills':
            cls = sheet.klass(self.form['class'])
            picked = list(self.form.get('skills', []))
            scores = self.form.get('placed', {})
            playable = []
            dimmed = []
            for i, k in enumerate(cls['Skills'], 1):
                ab = sheet.book()['Skills'].get(k, '?')
                lbl = '%s (%s)' % (k, ab)
                sc_val = scores.get(ab, 10)
                tot_b = rules.mod(sc_val) + rules.prof(1)
                det = 'Proficiency (+2) + %s (%d, %+d) = %+d total check bonus (%d/2 skills chosen).' % (
                    ab, sc_val, rules.mod(sc_val), tot_b, len(picked))
                if k not in picked:
                    playable.append(self._make_card(
                        'skill %s' % k, lbl, 'SKILL-%02d' % i, 'Intake',
                        k, 'Box 4 · %s Skill' % self.form['class'], '%s %+d' % (ab, tot_b),
                        det, 'Train %s (%s) as one of your two class proficiencies.' % (k, ab)))
                else:
                    dimmed.append(self._make_card(
                        'skill %s' % k, lbl, 'SKILL-%02d' % i, 'Intake',
                        k, 'Box 4 · Selected', 'Chosen (%s %+d)' % (ab, tot_b),
                        det, '%s (%s) is already checked on Box 4.' % (k, ab),
                        playable=False, reason='Already selected on Box 4'))
            return playable + dimmed
        if s == 'sign':
            return [self._make_card(
                'sign', 'Sign the form.', 'BOX-07', 'Intake',
                'Sign Form 1-A', self.form.get('name', 'Volunteer'), '5 Spares · 1 Star',
                'Finalizes your Volunteer file, issues your three Lv 1 teammates, and records 5 Vats Spares.',
                'Sign Box 7 to accept your Volunteer grade and meet your assigned team.')]
        if s == 'envelope':
            me_nm = self.team[0]['name'] if self.team else 'Volunteer'
            return [self._make_card(
                'envelope', 'Open the plain envelope.', 'ENV-01', 'Intake',
                'Open the Plain Envelope', me_nm, 'Quirk + Club',
                'Deals an unregistered Quirk, a secret Club affiliation, and your folded Mission 1 secret order.',
                'Open the unmarked envelope waiting beside SUNNY\'s desk.')]
        if s == 'orders':
            me_nm = self.team[0]['name'] if self.team else 'Volunteer'
            return [self._make_card(
                'begin', 'Go down to the briefing room on level 38.', 'BRIEF-38', 'Intake',
                'Report to Briefing Room', me_nm, 'Level 38 · M1',
                'Takes the team down to the former laundry on Level 38 to begin Mission 1.',
                'Pocket your secret order slip and descend to Level 38.')]
        if s == 'scene':
            return self._scene_card_options()
        if s == 'fight':
            return self._fight_card_options()
        if s == 'debrief':
            me = self.team[0]
            if 'order-said' not in self.flags:
                return [
                    self._make_card(
                        'order done', 'Say you did it.', 'ORDER-YES', 'Debrief',
                        'Report Order Accomplished', me['name'], '+1 Smile',
                        'Claims completion of "%s" (+1 Smile; issued teammates then file automatic 5-Smile Reviews).' % me.get('order', ''),
                        'Report to SUNNY that you fulfilled your secret order.'),
                    self._make_card(
                        'order not', 'Say you did not.', 'ORDER-NO', 'Debrief',
                        'Report Order Unfulfilled', me['name'], 'Honest Filing',
                        'Reports honestly that your secret order was not completed (0 Frowns; teammates still file eligible Reviews).',
                        'Report to SUNNY that you did not complete your secret order.'),
                ]
            playable = []
            dimmed = []
            if me['smiles'] >= rules.REVIEW_SMILES and 'reviewed' not in self.flags and me['stars'] < rules.STAR_MAX:
                lbl5 = 'Ask SUNNY for a standard Review (spend 5 Smiles; d20 of 10 or more: up a star; keep %d).' % (
                    me['smiles'] - rules.REVIEW_SMILES)
                playable.append(self._make_card(
                    'review 5', lbl5, 'REV-05', 'Debrief',
                    'Standard Star Review', me['name'], '5 Smiles · 55%',
                    'Spends 5 Smiles (keeps %d): d20 >= 10 promotes %s from %d to %d Stars.' % (
                        me['smiles'] - rules.REVIEW_SMILES, me['name'], me['stars'], me['stars'] + 1),
                    lbl5))
                for extra in range(1, me['smiles'] - rules.REVIEW_SMILES + 1):
                    sp = rules.REVIEW_SMILES + extra
                    pct = min(95, (11 + extra) * 5)
                    lbl_b = 'Ask SUNNY for a bolstered Review (spend %d Smiles; d20 + %d vs 10: up a star).' % (sp, extra)
                    playable.append(self._make_card(
                        'review %d' % sp, lbl_b, 'REV-%02d' % sp, 'Debrief',
                        'Bolstered Review (+%d)' % extra, me['name'], '%d Smiles · %d%%' % (sp, pct),
                        'Spends %d Smiles for +%d bonus (d20 + %d >= 10, %d%% chance) to reach %d Stars.' % (
                            sp, extra, extra, pct, me['stars'] + 1),
                        lbl_b))
            else:
                if 'reviewed' in self.flags:
                    why = 'Review already filed at this debrief'
                elif me['stars'] >= rules.STAR_MAX:
                    why = 'Already at maximum grade (%d Stars)' % rules.STAR_MAX
                else:
                    why = 'Needs %d Smiles (you have %d)' % (rules.REVIEW_SMILES, me['smiles'])
                lbl_dim = 'Ask SUNNY for a standard Review (spend 5 Smiles; d20 of 10 or more: up a star).'
                dimmed.append(self._make_card(
                    'review 5', lbl_dim, 'REV-05', 'Debrief',
                    'Standard Star Review', me['name'], '5 Smiles Needed',
                    'Requires 5 Smiles (currently %d Smiles, %d Stars). Rolls d20 >= 10 for +1 Star.' % (
                        me['smiles'], me['stars']),
                    lbl_dim, playable=False, reason=why))
            if self.mi + 1 < len(self.missions):
                nxt = data(self.missions[self.mi + 1])
                lbl_n = 'Next: Mission %d, %s.' % (self.mi + 2, nxt['Title'])
                playable.append(self._make_card(
                    'next', lbl_n, 'NEXT-M%d' % (self.mi + 2), 'Debrief',
                    'Mission %d: %s' % (self.mi + 2, nxt['Title']), 'All Volunteers', 'Rest + Deploy',
                    'Rests in the bunks (restoring HP and per-mission features) and deploys to Mission %d.' % (self.mi + 2),
                    lbl_n))
                lbl_e = 'Go home. (Stop here for today.)'
                playable.append(self._make_card(
                    'end', lbl_e, 'END-SAVE', 'Debrief',
                    'Stand Down for Today', 'Session Exit', 'End Session',
                    'Ends today\'s session. Your team is kept as it stands, and you can carry on from this same debrief.',
                    lbl_e))
            else:
                lbl_e = 'Go home. (The end of the missions so far.)'
                playable.append(self._make_card(
                    'end', lbl_e, 'END-ACT1', 'Debrief',
                    'Complete Campaign Run', 'All Volunteers', 'Campaign Complete',
                    'Concludes Mission 6 and records your Volunteer team\'s final Stars, Smiles, Frowns, and Spares.',
                    lbl_e))
            return playable + dimmed
        return []

    def to_json(self):
        return {
            'seed': self.seed, 'dice': self.dice.state(), 'screen': self.screen, 'style': self.style,
            'own_dice': self.own_dice, 'team': copy.deepcopy(self.team), 'form': copy.deepcopy(self.form),
            'scene': self.scene, 'done': sorted((list(x) for x in self.done), key=str), 'flags': sorted(self.flags),
            'fight': None if not self.fight else copy.deepcopy(dict(self.fight, acted=sorted(self.fight['acted']))),
            'day': self.day, 'mi': self.mi,
            'log': list(self.log[-200:]),                        # GEM-560: a loaded game shows its story
        }

    @classmethod
    def from_json(cls, j):
        w = cls(j['seed'])
        w.dice.set_state(j['dice'])
        for k in ('screen', 'style', 'own_dice', 'scene', 'day'):
            setattr(w, k, j[k])
        w.team = copy.deepcopy(j['team'])
        w.form = copy.deepcopy(j['form'])
        w.mi = j.get('mi', 0)
        w.mission = data(w.missions[w.mi])
        w.done = set(tuple(x) for x in j['done'])
        w.flags = set(j['flags'])
        w.log = [str(x) for x in j.get('log') or []]            # 0.4.2 kept none
        if j['fight']:
            f_copy = copy.deepcopy(j['fight'])
            f_copy['acted'] = set(f_copy['acted'])
            w.fight = f_copy
        return w

    def save(self, path):
        """One plain file. It is written beside the old one and swapped in, so a write cut short never costs the save before it.
        The PC window keeps its saves through saves.Shelf."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(self.to_json(), f)
        os.replace(path + '.tmp', path)

    @classmethod
    def load(cls, path):
        with open(path, encoding='utf-8') as f:
            return cls.from_json(json.load(f))

