"""AF-03 (board, 12-08): make your own wanderer in the Ashfall browser copy, step by step as the PC does it (chargen.py's
steps), every choice saying what it does before you pick it (house rule 1: creation as play). NetRunner.
It drives chargen's own draft functions; the rules and the dice are the game's. Point buy stays a PC thing here (a tablet
cannot nudge six numbers well): the standard array, or Old School 4d6 rolled in front of you.

Maker(draft) has view() and command(cmd) like the web front; command returns 'done' when the wanderer is finished."""
from ashfall import chargen, rules

ABIL = list(rules.ABIL)
NAMES = ('Brannoc', 'Ilse', 'Tarrow', 'Mird', 'Quillon', 'Sefa', 'Odd Hollis', 'Vey')       # our own; or keep typing your own on a PC


def _items(kind):
    c = rules.content()[kind]
    return list(c.values()) if isinstance(c, dict) else list(c)


class Maker(object):
    def __init__(self):
        self.d = chargen.new_draft()
        self.step, self.said = 'origin', []

    # ------------------------------------------------------------------ what the player sees
    def view(self):
        d, s = self.d, self.step
        top = ['MAKE YOUR WANDERER', 'Step %d of %d: %s' % (self.order().index(s) + 1, len(self.order()), s.upper()), '']
        sofar = self.sofar()
        back = [{'Text': 'Back a step', 'Cmd': 'mk:back'}] if self.order().index(s) else [{'Text': 'Back to the ready-made wanderers', 'Cmd': 'mk:quit'}]
        if s == 'origin':
            opts = [{'Text': '%s: %s' % (o['Name'], o.get('Pitch', '') or '; '.join(o.get('Traits', []))), 'Cmd': 'mk:origin:' + o['Id']} for o in _items('Origins')]
            text = ['Where you come from. It decides your mutations and what the Glow left on you.', '']
            text += ['%s - %s' % (o['Name'], ' '.join(o.get('Traits', []))) for o in _items('Origins')]
        elif s == 'stock':
            o = rules.get('Origins', d['Origin'])
            opts = [{'Text': '%s: %s' % (x['Name'], x.get('Gift', '')), 'Cmd': 'mk:stock:' + x['Id']} for x in o['Stocks']]
            text = ['What kind of beast you were, before you were you.']
        elif s == 'modules':
            text = ['Two system modules, built in. Picked: %s.' % (', '.join(rules.get('Modules', m)['Name'] for m in d['Modules']) or 'none yet')]
            opts = [{'Text': '%s%s: %s' % ('[x] ' if m['Id'] in d['Modules'] else '', m['Name'], m.get('Text', '')), 'Cmd': 'mk:module:' + m['Id']} for m in _items('Modules')]
            if len(d['Modules']) == 2:
                opts = [{'Text': 'These two. Go on.', 'Cmd': 'mk:next'}] + opts
        elif s == 'free':
            text = ['Old blood: +1 to two different abilities. Picked: %s.' % (', '.join(d['FreeAbil']) or 'none yet')]
            opts = [{'Text': '%s%s +1' % ('[x] ' if a in d['FreeAbil'] else '', a), 'Cmd': 'mk:free:' + a} for a in ABIL]
            if len(d['FreeAbil']) == 2:
                opts = [{'Text': 'These two. Go on.', 'Cmd': 'mk:next'}] + opts
        elif s == 'role':
            text = ['What you do when it goes wrong.', '']
            for r in _items('Roles'):
                text += ['%s (d%d hit die; best in %s): %s' % (r['Name'], r['HitDie'], ' and '.join(r['Key']), r.get('Feature', '')), '  ' + r.get('Pitch', ''), '']
            opts = [{'Text': '%s: %s' % (r['Name'], r.get('Pitch', '')), 'Cmd': 'mk:role:' + r['Id']} for r in _items('Roles')]
        elif s == 'background':
            text = ['What you did before the road.', '']
            for b in _items('Backgrounds'):
                goods = ', '.join('%s %d' % (k, v) if v > 1 else k for k, v in b.get('Goods', {}).items())
                text += ['%s: skills %s; you carry %s.' % (b['Name'], ' and '.join(b.get('Skills', [])), goods or 'nothing'), '  ' + b.get('Pitch', ''), '']
            opts = [{'Text': '%s: %s' % (b['Name'], ' and '.join(b.get('Skills', []))), 'Cmd': 'mk:bg:' + b['Id']} for b in _items('Backgrounds')]
        elif s == 'abilities':
            text = ['Your six abilities. The standard array puts 15 14 13 12 10 8 where your role wants them;',
                    'Old School rolls 4d6 six times, drops the lowest of each, and you see every die.', '',
                    '   '.join('%s %d' % (a, d['Base'][a]) for a in ABIL)] + ([''] + self.said if self.said else [])
            opts = [{'Text': 'The standard array (steady)', 'Cmd': 'mk:array'}, {'Text': 'Old School: roll 4d6 six times (it can go either way)', 'Cmd': 'mk:roll'}]
            opts = [{'Text': 'Keep these. Go on.', 'Cmd': 'mk:next'}] + opts
            order = chargen.suggested_order(d['Role'])
            opts += [{'Text': 'Swap %s and %s' % (order[i], order[i + 1]), 'Cmd': 'mk:swap:%s:%s' % (order[i], order[i + 1])} for i in range(5)]
        elif s == 'mutations':
            want = chargen.mutation_counts(d)
            text = ['What the Glow wrote on you: %d physical, %d mental.' % (want.get('physical', 0), want.get('mental', 0)), ''] + self.said
            for m in d['Mutations']:
                mm = rules.get('Mutations', m)
                text += ['%s (%s)' % (mm['Name'], mm['Kind']), '  Power: %s' % mm['Power'].replace('Power: ', '', 1), '  Quirk: %s' % mm['Quirk'], '']   # GEM-511
            if d['Mutations']:
                opts = [{'Text': 'Keep them. Go on.', 'Cmd': 'mk:next'}]
                if chargen.can_reroll(d):
                    opts += [{'Text': 'Second Chance: reroll %s (once)' % rules.get('Mutations', m)['Name'], 'Cmd': 'mk:reroll:' + m} for m in d['Mutations']]
            elif want.get('physical', 0) + want.get('mental', 0) or d['Role'] == 'psion':
                opts = [{'Text': 'Roll your mutations (d40 each, shown)', 'Cmd': 'mk:mutate'}]
            else:
                text.append('None: your origin carries no mutations.')
                opts = [{'Text': 'Go on.', 'Cmd': 'mk:next'}]
        elif s == 'skills':
            fixed, n, pick_from = chargen.skill_rules(d)
            text = ['From your background you already have: %s.' % (', '.join(fixed) or 'nothing'), 'Pick %d more. Picked: %s.' % (n, ', '.join(d['Skills']) or 'none yet')] + self.said
            opts = [{'Text': '%s%s' % ('[x] ' if k in d['Skills'] else '', k), 'Cmd': 'mk:skill:' + k} for k in pick_from]
            if len(d['Skills']) == n:
                opts = [{'Text': 'These. Go on.', 'Cmd': 'mk:next'}] + opts
        else:                                                   # name
            text = ['Last: a name. (On a PC you can type your own.)'] + self.said
            opts = [{'Text': n, 'Cmd': 'mk:name:' + n} for n in NAMES]
        return {'Title': 'Make your wanderer', 'Text': top + text + ([''] + sofar if sofar else []), 'Options': opts + back, 'Top': True}

    def sofar(self):
        d, out = self.d, []
        if d['Origin']:
            o = rules.get('Origins', d['Origin'])
            st = next((x['Name'] for x in o.get('Stocks', []) if x['Id'] == d['Stock']), '') if o.get('Stocks') else ''
            out.append('So far: %s%s' % (o['Name'], (' (%s)' % st) if st else ''))
        if d['Role']:
            out.append('  %s' % rules.get('Roles', d['Role'])['Name'])
        if d['Background']:
            out.append('  %s' % rules.get('Backgrounds', d['Background'])['Name'])
        return out

    def order(self):
        d, o = self.d, ['origin']
        if d['Origin'] and rules.get('Origins', d['Origin']).get('Stocks'):
            o.append('stock')
        if d['Origin'] == 'machine':
            o.append('modules')
        if d['Origin'] == 'pure':
            o.append('free')
        return o + ['role', 'background', 'abilities', 'mutations', 'skills', 'name']

    def go(self, step):
        self.step, self.said = step, []
        if step == 'abilities' and self.d['Method'] == 'array':
            chargen.use_array(self.d)
            self.said = ['The standard array.']

    def next(self):
        o = self.order()
        self.go(o[min(len(o) - 1, o.index(self.step) + 1)])

    # ------------------------------------------------------------------ what a tap does
    def command(self, cmd):
        d, w = self.d, cmd.split(':')
        if w[1] == 'back':
            o = self.order()
            self.go(o[max(0, o.index(self.step) - 1)])
        elif w[1] == 'next':
            self.next()
        elif w[1] == 'origin':
            chargen.set_origin(d, w[2])
            self.next()
        elif w[1] == 'stock':
            d['Stock'] = w[2]
            self.next()
        elif w[1] == 'module':
            mods = [m for m in d['Modules'] if m != w[2]] if w[2] in d['Modules'] else (d['Modules'] + [w[2]])[-2:]
            chargen.set_modules(d, mods)
        elif w[1] == 'free':
            picks = [a for a in d['FreeAbil'] if a != w[2]] if w[2] in d['FreeAbil'] else (d['FreeAbil'] + [w[2]])[-2:]
            chargen.set_free_abil(d, picks)
        elif w[1] == 'role':
            chargen.set_role(d, w[2])
            chargen.use_array(d)
            self.next()
        elif w[1] == 'bg':
            chargen.set_background(d, w[2])
            self.next()
        elif w[1] == 'array':
            chargen.use_array(d)
            self.said = ['The standard array.']
        elif w[1] == 'roll':
            self.said = ['[ROLL] ' + l for l in chargen.roll_old_school(d)]
        elif w[1] == 'swap':
            chargen.swap(d, w[2], w[3])
        elif w[1] == 'mutate':
            self.said = chargen.roll_mutations(d)
        elif w[1] == 'reroll':
            self.said = self.said + chargen.reroll(d, w[2])
        elif w[1] == 'skill':
            msg = chargen.toggle_skill(d, w[2])
            self.said = [msg] if msg else []
        elif w[1] == 'name':
            d['Name'] = w[2]
            if not chargen.problems(d):
                return 'done'
            self.said = chargen.problems(d)
        return ''
