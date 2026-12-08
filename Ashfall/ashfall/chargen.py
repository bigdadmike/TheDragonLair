"""chargen.py - character creation in seven steps (owner 2026-11-26 21:58: "I want the character creation").

  1 Origin (and stock / modules)   2 Role   3 Background   4 Abilities (point buy, standard array, Old School 4d6)
  5 Mutations (rolled; one free reroll, "Second Chance")   6 Skills   7 Name and look -> finish() gives the character.

A draft is a plain dict the window edits step by step; every step can be revisited. Pure but for rng draws."""
from . import rng, rules
from .tuning import tune

STEPS = ['origin', 'role', 'background', 'abilities', 'mutations', 'skills', 'look', 'name']   # 1.9.25: 'look' (owner 23:22)
ARRAY = [15, 14, 13, 12, 10, 8]
COST = {8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 7, 15: 9}
BUDGET = 27


def new_draft():
    return {'Origin': '', 'Stock': '', 'Modules': [], 'Role': '', 'Background': '', 'Method': 'array',
            'Base': {a: 10 for a in rules.ABIL}, 'Pool': [], 'FreeAbil': [], 'Mutations': [], 'Rerolled': False,
            'Skills': [], 'Name': '', 'Look': '', 'Pronoun': 'they', 'Form': None}


# ---------------------------------------------------------------- 1-3

def set_origin(d, origin, stock=''):
    d['Origin'] = origin
    o = rules.get('Origins', origin)
    d['Stock'] = stock or (o['Stocks'][0]['Id'] if o.get('Stocks') else '')
    if origin != 'machine':
        d['Modules'] = []
    if origin != 'pure':
        d['FreeAbil'] = []
    d['Mutations'] = []                       # a new origin rolls fresh mutations
    d['Rerolled'] = False


def set_modules(d, mods):
    d['Modules'] = list(mods)[:2]


def set_role(d, role):
    d['Role'] = role
    d['Skills'] = []


def set_background(d, bg):
    d['Background'] = bg
    d['Skills'] = []


# ---------------------------------------------------------------- 4 abilities

def cost(base):
    return sum(COST.get(int(v), 99) for v in base.values())


def point_buy_ok(base):
    return all(8 <= int(v) <= 15 for v in base.values()) and cost(base) <= BUDGET


def suggested_order(role):
    r = rules.get('Roles', role) if role else None
    key = (r['Key'] if r else ['STR'])
    order = list(key) + ['CON', 'DEX', 'WIS', 'INT', 'CHA', 'STR']
    seen = []
    for a in order:
        if a not in seen:
            seen.append(a)
    return seen[:6]


def use_array(d):
    d['Method'] = 'array'
    for a, v in zip(suggested_order(d['Role']), ARRAY):
        d['Base'][a] = v


def use_point_buy(d):
    d['Method'] = 'pointbuy'
    order = suggested_order(d['Role'])
    base = {a: 8 for a in rules.ABIL}
    for a, v in zip(order, [15, 14, 13, 12, 10, 8]):
        base[a] = v
    d['Base'] = base                          # the array is 27 points exactly; the player moves points from there


def bump(d, ab, step):
    """Point buy: move one point. Returns '' or why not."""
    if d['Method'] != 'pointbuy':
        return 'Only point buy moves single points.'
    b = dict(d['Base'])
    b[ab] = int(b[ab]) + step
    if b[ab] < 8 or b[ab] > 15:
        return 'Point buy scores stay between 8 and 15.'
    if cost(b) > BUDGET:
        return 'That would cost %d points; you have %d.' % (cost(b), BUDGET)
    d['Base'] = b
    return ''


def roll_old_school(d):
    """4d6 drop the lowest, six times. The rolls land in the order of the role's key abilities; swap() rearranges."""
    d['Method'] = 'oldschool'
    lines, pool = [], []
    for _ in range(6):
        r = sorted(rng.randint(1, 6) for _ in range(4))
        pool.append(sum(r[1:]))
        lines.append('4d6 %s drop %d = %d' % (r, r[0], sum(r[1:])))
    d['Pool'] = list(pool)
    for a, v in zip(suggested_order(d['Role']), sorted(pool, reverse=True)):
        d['Base'][a] = v
    return lines


def swap(d, a, b):
    d['Base'][a], d['Base'][b] = d['Base'][b], d['Base'][a]


def set_free_abil(d, picks):
    """Unchanged human: +1 to two different abilities."""
    d['FreeAbil'] = [p for p in picks if p in rules.ABIL][:2]


# ---------------------------------------------------------------- 5 mutations

def mutation_counts(d):
    o = rules.get('Origins', d['Origin']) if d['Origin'] else None
    return dict(o['Mutations']) if o else {'physical': 0, 'mental': 0}


def _roll_one(kind, avoid):
    table = [m for m in rules.content()['Mutations'] if m['Kind'] == kind]
    for _ in range(40):
        r = rng.randint(1, len(table))
        m = table[r - 1]
        if m['Id'] not in avoid:
            return m, r
    return table[0], 1


def roll_mutations(d):
    """Roll every mutation the origin gets. Returns lines."""
    d['Mutations'] = []
    lines = []
    for kind in ('physical', 'mental'):
        for _ in range(mutation_counts(d).get(kind, 0)):
            m, r = _roll_one(kind, d['Mutations'])
            d['Mutations'].append(m['Id'])
            lines.append('[ROLL] %s mutation: d40 %d = %s.' % (kind.title(), r, m['Name']))
    if d['Role'] == 'psion' and not any(rules.get('Mutations', x)['Kind'] == 'mental' for x in d['Mutations']):
        m, r = _roll_one('mental', d['Mutations'])     # a Psion always has a mind that changed
        d['Mutations'].append(m['Id'])
        lines.append('[ROLL] Psion gift, mental mutation: d40 %d = %s.' % (r, m['Name']))
    return lines


def can_reroll(d, state=None):
    if d['Rerolled'] or not d['Mutations']:
        return False
    if state and state.get('Difficulty') == 'master':
        return False
    return True


def reroll(d, which):
    """Second Chance: reroll one mutation (by id), once per character."""
    if which not in d['Mutations'] or d['Rerolled']:
        return ['No reroll left.']
    old = rules.get('Mutations', which)
    m, r = _roll_one(old['Kind'], d['Mutations'])
    d['Mutations'][d['Mutations'].index(which)] = m['Id']
    d['Rerolled'] = True
    return ['[ROLL] Second Chance on %s: d40 %d = %s.' % (old['Name'], r, m['Name'])]


# ---------------------------------------------------------------- 6 skills

def skill_rules(d):
    """(fixed skills from background, how many to pick, the list to pick from)."""
    r = rules.get('Roles', d['Role']) if d['Role'] else None
    bg = rules.get('Backgrounds', d['Background']) if d['Background'] else None
    fixed = list(bg['Skills']) if bg else []
    n = (r['Skills'] if r else 0) + (1 if d['Origin'] == 'pure' else 0)
    pick_from = [s for s in (r['SkillList'] if r else []) if s not in fixed]
    if d['Origin'] == 'pure':
        pick_from = [s for s in rules.content()['Skills'] if s not in fixed]
    return fixed, n, pick_from


def toggle_skill(d, skill):
    fixed, n, pick_from = skill_rules(d)
    if skill in d['Skills']:
        d['Skills'].remove(skill)
        return ''
    if skill not in pick_from:
        return '%s is not on your list.' % skill
    if len(d['Skills']) >= n:
        return 'You have picked %d already.' % n
    d['Skills'].append(skill)
    return ''


def auto_skills(d):
    fixed, n, pick_from = skill_rules(d)
    d['Skills'] = [s for s in d['Skills'] if s in pick_from][:n]
    for s in pick_from:
        if len(d['Skills']) >= n:
            break
        if s not in d['Skills']:
            d['Skills'].append(s)


# ---------------------------------------------------------------- the whole thing

def problems(d):
    """What still stops finish(), as plain lines (empty = ready)."""
    out = []
    if not d['Origin']:
        out.append('Pick an origin.')
    if d['Origin'] == 'machine' and len(d['Modules']) != 2:
        out.append('Pick two system modules.')
    if d['Origin'] == 'pure' and len(d['FreeAbil']) != 2:
        out.append('Pick two abilities for Old blood (+1 each).')
    if not d['Role']:
        out.append('Pick a role.')
    if not d['Background']:
        out.append('Pick a background.')
    if d['Method'] == 'pointbuy' and not point_buy_ok(d['Base']):
        out.append('Point buy is over budget.')
    want = mutation_counts(d)
    need = want.get('physical', 0) + want.get('mental', 0)
    if len(d['Mutations']) < need:
        out.append('Roll your mutations.')
    fixed, n, _ = skill_rules(d)
    if len(d['Skills']) != n:
        out.append('Pick %d skill%s.' % (n, '' if n == 1 else 's'))
    if not d['Name'].strip():
        out.append('Give your character a name.')
    return out


def finish(d, ident='you'):
    """The finished character. Raises ValueError with the problems when not ready."""
    p = problems(d)
    if p:
        raise ValueError(' '.join(p))
    r = rules.get('Roles', d['Role'])
    bg = rules.get('Backgrounds', d['Background'])
    fixed, _, _ = skill_rules(d)
    from . import form as form_mod
    f = form_mod.fit(d.get('Form') or form_mod.default(d['Origin'], d['Role'], d['Name'].strip(), d['Stock']), d['Origin'], d['Role'], d['Stock'])
    ch = {'Id': ident, 'Name': d['Name'].strip(), 'Look': d['Look'], 'Pronoun': d['Pronoun'], 'Form': f,
          'Origin': d['Origin'], 'Stock': d['Stock'], 'Modules': list(d['Modules']), 'Role': d['Role'], 'Background': d['Background'],
          'Base': dict(d['Base']), 'AbilBonus': {a: 1 for a in d['FreeAbil']}, 'Mutations': list(d['Mutations']),
          'Skills': sorted(set(fixed + d['Skills'])), 'Level': 1, 'Xp': 0, 'Rads': 0, 'Uses': {}, 'Charges': {},
          'Inventory': {}, 'Equipped': {}, 'Known': [], 'DeathSaves': {'s': 0, 'f': 0}, 'Bot': ident != 'you'}
    for g in r['Gear']:
        add_item(ch, g, 1)
    for g, q in bg['Goods'].items():
        add_item(ch, g, q)
    add_item(ch, 'Water', 4)
    add_item(ch, 'Stim', 1)
    if any(rules.item(g) and rules.item(g).get('Ammo') for g in r['Gear']):
        add_item(ch, 'Ammo', 20)
    for g in r['Gear']:
        it = rules.item(g)
        if it and it['Kind'] == 'weapon' and 'weapon' not in ch['Equipped']:
            ch['Equipped']['weapon'] = g
        if it and it['Kind'] == 'armor':
            ch['Equipped']['armor'] = g
    if d['Origin'] == 'machine':
        add_item(ch, 'Power cell', 3)
    ch['Hp'] = {'cur': rules.hp_max(ch), 'max': rules.hp_max(ch), 'temp': 0}
    if d['Role'] == 'psion':
        ch['Psi'] = 1 + rules.amod(ch, 'WIS')
    return ch


def add_item(ch, ident, qty=1):
    inv = ch.setdefault('Inventory', {})
    inv[ident] = inv.get(ident, 0) + qty
    it = rules.item(ident)
    if it and it.get('Charges'):
        ch.setdefault('Charges', {}).setdefault(ident, it['Charges'])


def quick_draft(origin, role, background, name, stock='', modules=None, method='array'):
    """A ready draft: every step filled, mutations rolled. finish() makes it a character; the wizard can still change it."""
    d = new_draft()
    set_origin(d, origin, stock)
    if origin == 'machine':
        set_modules(d, modules or ['plating', 'toolarm'])
    set_role(d, role)
    set_background(d, background)
    if method == 'oldschool':
        roll_old_school(d)
    else:
        use_array(d)
    if origin == 'pure':
        set_free_abil(d, suggested_order(role)[:2])
    roll_mutations(d)
    auto_skills(d)
    d['Name'] = name
    from . import form as form_mod
    d['Form'] = form_mod.for_character({'Origin': origin, 'Role': role, 'Name': name, 'Stock': d['Stock']})
    return d


def quick(origin, role, background, name, ident='you', stock='', modules=None, method='array'):
    """A finished character in one call (the tests and the bots)."""
    return finish(quick_draft(origin, role, background, name, stock, modules, method), ident)


# Quick play (owner 12-01 12:26: "a quickplay for all roles, they can just choose one and play, or customize before start").
# One ready-made wanderer per role, each on an origin and background that suit it. Names are our own and used nowhere else.
PREMADES = [
    {'Role': 'warden', 'Origin': 'changed', 'Background': 'pit', 'Name': 'Torvi', 'Stock': '',
     'Plays': 'Stands in front and hits hard. Armour, a good weapon, Second Wind. The easiest start.'},
    {'Role': 'tinker', 'Origin': 'machine', 'Background': 'vault', 'Name': 'Bix', 'Stock': '', 'Modules': ['plating', 'toolarm'],
     'Plays': 'A woken machine who opens what others cannot: Old World tech, locks and puzzles. Shrugs off the Glow.'},
    {'Role': 'psion', 'Origin': 'changed', 'Background': 'seed', 'Name': 'Juniper', 'Stock': '',
     'Plays': 'Fights with the mind: mental powers paid with Psi points, and two mutations to lean on. Fragile up close.'},
    {'Role': 'speaker', 'Origin': 'pure', 'Background': 'caravan', 'Name': 'Sable', 'Stock': '',
     'Plays': 'Talks, trades and leads. Better prices, and words that can end a fight. Unchanged: advantage against the Glow.'},
    {'Role': 'rover', 'Origin': 'beast', 'Background': 'tribe', 'Name': 'Tally', 'Stock': 'hound',
     'Plays': 'An uplifted hound who scouts and tracks: spots trouble on the road first, keen nose, at home in the wild.'},
]


PREMADE_LOOKS = {   # 1.9.27: each ready-made wanderer's own look and dice (picked by hand so all five read well at a glance)
    'Torvi': {'Skin': 'Olive', 'Growth': 'Horns', 'Glow': 'Green', 'Kit': 'Plates', 'Hair': 'Crest', 'HairColour': 'Red', 'Coat': 'Rust',
              'Marks': 'Scar', 'Dice': 'Blood', 'Crit': 'Gold'},
    'Bix': {'Head': 'Box', 'Plating': 'Brass', 'Glow': 'Amber', 'Antenna': 'Yes', 'Kit': 'Goggles', 'Coat': 'Teal', 'Dice': 'Brass', 'Crit': 'White fire'},
    'Juniper': {'Skin': 'Fair', 'Growth': 'Third eye', 'Glow': 'Violet', 'Kit': 'Glow band', 'Hair': 'Long', 'HairColour': 'White', 'Coat': 'Navy',
                'Marks': 'None', 'Dice': 'Night', 'Crit': 'Violet'},
    'Sable': {'Skin': 'Brown', 'Kit': 'Wide hat', 'Hair': 'Braid', 'HairColour': 'Black', 'Coat': 'Wine', 'Marks': 'Paint', 'Dice': 'Bone', 'Crit': 'Gold'},
    'Tally': {'Fur': 'Tan', 'Eyes': 'Amber', 'Kit': 'Bandolier', 'Coat': 'Olive', 'Marks': 'None', 'Dice': 'Jade', 'Crit': 'Glow'},
}


def premade_draft(p):
    d = quick_draft(p['Origin'], p['Role'], p['Background'], p['Name'], p.get('Stock', ''), p.get('Modules'))
    d['Form'].update(PREMADE_LOOKS.get(p['Name'], {}))
    return d


def summary(ch):
    o = rules.get('Origins', ch['Origin'])
    r = rules.get('Roles', ch['Role'])
    ac, _ = rules.armor_class(ch)
    a = rules.abilities(ch)
    muts = ', '.join(rules.get('Mutations', m)['Name'] for m in ch['Mutations']) or 'none'
    return '%s, %s %s %d. HP %d, AC %d. %s. Mutations: %s.' % (ch['Name'], o['Name'], r['Name'], ch['Level'], ch['Hp']['max'], ac,
                                                            ' '.join('%s %d' % (k, a[k]) for k in rules.ABIL), muts)
