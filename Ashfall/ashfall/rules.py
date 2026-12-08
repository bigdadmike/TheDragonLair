"""rules.py - Ashfall's d20 rules on one character dict. Pure but for rng draws (the game's one stream).

The numbers a character shows are always worked out here from what it is (origin, stock, modules, mutations, role,
gear, level), never stored, so a sheet can't drift. Roll lines come from dice.py, the Split Horizon way."""
import json
import os
import re

from . import dice, rng
from .tuning import tune

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
_C = {}
ABIL = ["STR", "DEX", "CON", "INT", "WIS", "CHA"]


def content():
    if 'core' not in _C:
        with open(os.path.join(DATA, 'core.json'), encoding='utf-8') as h:
            _C['core'] = json.load(h)
        c = _C['core']
        c['ById'] = {}
        for key in ('Origins', 'Roles', 'Backgrounds', 'Mutations', 'Modules', 'Items', 'Creatures'):
            for x in c[key]:
                c['ById'][(key, x['Id'])] = x
    return _C['core']


def get(kind, ident):
    return content()['ById'].get((kind, ident))


def mod(score):
    return (int(score) - 10) // 2


def prof(level):
    return 2 + (max(1, int(level)) - 1) // 4


def sg(n):
    return '%+d' % int(n)


# ---------------------------------------------------------------- what a character is made of

def bonuses(ch):
    """Every bonus dict the character carries: origin, stock, modules, mutations (power and quirk), worn ring."""
    out = []
    o = get('Origins', ch['Origin'])
    if o:
        out.append(o.get('Bonus', {}))
        for st in o.get('Stocks', []):
            if st['Id'] == ch.get('Stock'):
                out.append(st.get('Bonus', {}))
    for m in ch.get('Modules', []):
        x = get('Modules', m)
        if x:
            out.append(x.get('Bonus', {}))
    for m in ch.get('Mutations', []):
        x = get('Mutations', m)
        if x:
            out.append(x.get('Bonus', {}))
            out.append(x.get('QuirkBonus', {}))
    return out


def named_bonuses(ch):
    """[(where it comes from, bonus)] for every bonus the character carries, so a roll can say "+2 Hoard pouch" and not
    "+2 mutations and gifts" (Doc 1.9.6: in Gamma World the mutations are the point; say them by name)."""
    out = []
    o = get('Origins', ch['Origin'])
    if o:
        out.append((o.get('Name', ch['Origin']), o.get('Bonus', {})))
        for st in o.get('Stocks', []):
            if st['Id'] == ch.get('Stock'):
                out.append((st.get('Name', o.get('Name', '')), st.get('Bonus', {})))
    for m in ch.get('Modules', []):
        x = get('Modules', m)
        if x:
            out.append((x.get('Name', m), x.get('Bonus', {})))
    for m in ch.get('Mutations', []):
        x = get('Mutations', m)
        if x:
            out.append((x['Name'], x.get('Bonus', {})))
            out.append((x['Name'] + ' (quirk)', x.get('QuirkBonus', {})))
    return out


def adv_from(ch, skill):
    """The names of what gives advantage on this skill."""
    return [n for n, b in named_bonuses(ch) if skill in (b.get('adv') or [])]


def has(ch, key):
    return any(b.get(key) for b in bonuses(ch))


def abilities(ch):
    a = dict(ch['Base'])
    for k, v in (ch.get('AbilBonus') or {}).items():          # background / Unchanged picks / level-ups
        a[k] = a.get(k, 10) + int(v)
    for b in bonuses(ch):
        for k, v in (b.get('abil') or {}).items():
            a[k] = min(20, a.get(k, 10) + int(v))
    if ch.get('Level', 1) >= 1:
        for k in ABIL:
            a[k] = min(30, a[k])
    return a


def amod(ch, ab):
    return mod(abilities(ch)[ab])


def level(ch):
    return int(ch.get('Level', 1))


def skill_parts(ch, skill):
    """[(amount, why)] for a skill check."""
    c = content()
    ab = c['Skills'][skill]
    parts = [(amod(ch, ab), ab)]
    if skill in ch.get('Skills', []):
        parts.append((prof(level(ch)), 'trained'))
    for name, b in named_bonuses(ch):
        extra = int((b.get('skill') or {}).get(skill, 0))
        if extra:
            parts.append((extra, name))
    sick = sickness(ch)
    if sick:
        parts.append((-sick, 'Sick %d' % sick))
    return parts + hungry_parts(ch)


def hungry_parts(ch):
    """[(-1, 'Hungry')] while the week's bill is unpaid (bill.py; Gandor G5 section 1): on every d20 test, beside Sick."""
    return [(-1, 'Hungry')] if ch.get('Hungry') else []


def has_adv(ch, skill):
    return any(skill in (b.get('adv') or []) for b in bonuses(ch))


def hp_max(ch):
    r = get('Roles', ch['Role'])
    hd = r['HitDie']
    lvl = level(ch)
    con = amod(ch, 'CON')
    per = sum(int(b.get('hp_per_level', 0)) for b in bonuses(ch))
    hp = hd + con + (lvl - 1) * (hd // 2 + 1 + con) + per * lvl + int(ch.get('HpBonus', 0))
    return max(1, hp)


def item(ident):
    return get('Items', ident)


def armor_class(ch):
    """(AC, how) from worn armor (or 10), Dex, origin/module/mutation AC, a worn ring with charge."""
    dex = amod(ch, 'DEX')
    arm = item((ch.get('Equipped') or {}).get('armor') or '')
    worn = (ch.get('Wear') or {}).get(arm['Id']) if arm else None      # s13.2 (NetRunner): worn -1, broken gives nothing
    if worn == 'BROKEN':
        arm = None
    if arm:
        d = min(dex, int(arm.get('DexCap', 99)))
        ac, how = int(arm['Ac']) + d, '%s %d + DEX %s' % (arm['Id'], arm['Ac'], sg(d))
        if worn == 'WORN':
            ac, how = ac - 1, how + ' - 1 (worn)'
    else:
        ac, how = 10 + dex, '10 + DEX %s' % sg(dex)
    extra = sum(int(b.get('ac', 0)) for b in bonuses(ch))
    if extra:
        ac += extra
        how += ' + %d (body)' % extra
    ring = item((ch.get('Equipped') or {}).get('ring') or '')
    if ring and ch.get('Charges', {}).get(ring['Id'], 0) > 0:
        ac += int(ring.get('Ac', 0))
        how += ' + %d %s' % (ring.get('Ac', 0), ring['Id'])
    return ac, how


# s13.1 THE BACKPACK (Gandor 15:12; NetRunner v1): carry = 10 + STR x 2 loads. A load is a weapon or a piece of armour,
# a cask of water, 10 scrap, 20 rounds, a stack of 5 rations (Jerky, Ration bar), 5 small things (heal, rad, a power
# cell) or any other thing. Rings weigh nothing. Over: speed halved, Stealth at disadvantage. The stack sizes for ammo,
# rations and small things are NetRunner's v0 (Gandor named 10 scrap and a ration stack, not its size).
STACKS = {'Scrap': 10, 'Ammo': 20, 'Jerky': 5, 'Ration bar': 5, 'Power cell': 5}


def loads(ch):
    n = 0
    for k, q in (ch.get('Inventory') or {}).items():
        if q <= 0:
            continue
        it = item(k) or {}
        if it.get('Kind') == 'ring':
            continue
        per = STACKS.get(k) or (5 if it.get('Kind') in ('heal', 'rad') else 1)
        n += -(-int(q) // per)
    return n


def carry(ch):
    return 10 + 2 * int(abilities(ch)['STR'])


def overloaded(ch):
    return loads(ch) > carry(ch)


def pack_line(ch):
    return 'Your pack: %d of %d.%s' % (loads(ch), carry(ch), ' Too much: half speed, and no sneaking.' if overloaded(ch) else '')


def speed(ch):
    o = get('Origins', ch['Origin'])
    s = int(o.get('Speed', 30)) + sum(int(b.get('speed', 0)) for b in bonuses(ch))
    return s // 2 if overloaded(ch) else s


def init_parts(ch):
    p = [(amod(ch, 'DEX'), 'DEX')]
    extra = sum(int(b.get('init', 0)) for b in bonuses(ch))
    if extra:
        p.append((extra, 'quick'))
    return p


def sickness(ch):
    if has(ch, 'rad_immune'):
        return 1 if ch.get('NoCell') else 0
    r = int(ch.get('Rads', 0))
    t1, t2 = tune('Glow', 'Sick1', 10), tune('Glow', 'Sick2', 20)
    return 2 if r >= t2 else (1 if r >= t1 else 0)


def attacks(ch):
    """[{'Name','Dice','Abil','Parts','Range','Type','Item'}] the character can make now."""
    out = []
    P = prof(level(ch))
    w = item((ch.get('Equipped') or {}).get('weapon') or '')
    if w and w.get('Charges') and ch.get('Charges', {}).get(w['Id'], w['Charges']) <= 0:
        w = None
    worn = (ch.get('Wear') or {}).get(w['Id']) if w else None           # s13.2 (NetRunner): worn -1 to hit, broken does nothing
    if worn == 'BROKEN':
        w = None
    if w:
        ab = w['Abil']
        if ab == 'STR' and amod(ch, 'DEX') > amod(ch, 'STR') and w['Dice'] in ('1d4',):
            ab = 'DEX'
        out.append({'Name': w['Id'], 'Dice': w['Dice'], 'Abil': ab, 'Range': w.get('Range', 5), 'Type': 'weapon', 'Item': w['Id'],
                    'Parts': [(amod(ch, ab), ab), (P, 'proficiency')] + ([(sum(int(b.get('melee_bonus', 0)) for b in bonuses(ch)), 'reach')] if not w.get('Range') and has(ch, 'melee_bonus') else [])
                    + ([(-1, 'worn')] if worn == 'WORN' else [])})
    for b in bonuses(ch):
        n = b.get('natural')
        if n:
            out.append({'Name': n['Name'], 'Dice': n['Dice'], 'Abil': n['Abil'], 'Range': n.get('Range', 5), 'Type': n.get('Type', 'natural'), 'Item': '',
                        'Parts': [(amod(ch, n['Abil']), n['Abil']), (P, 'proficiency')]})
    if not out:
        out.append({'Name': 'Fists', 'Dice': '1d2', 'Abil': 'STR', 'Range': 5, 'Type': 'unarmed', 'Item': '', 'Parts': [(amod(ch, 'STR'), 'STR'), (P, 'proficiency')]})
    sick = sickness(ch)
    if sick:
        for a in out:
            a['Parts'] = a['Parts'] + [(-sick, 'Sick %d' % sick)]
    for a in out:
        a['Parts'] = a['Parts'] + hungry_parts(ch)
    return out


def powers(ch):
    """[{'Name', 'Uses', 'Left', ...}] the mutation powers, with uses left this rest."""
    out = []
    for b in bonuses(ch):
        p = b.get('power')
        if p:
            q = dict(p)
            q['Left'] = int((ch.get('Uses') or {}).get(p['Name'], p['Uses']))
            out.append(q)
    if ch.get('Role') == 'psion' and not any(p.get('Psi') for p in out):     # G5 s8: no psi point is ever without a use. A
        out.append(dict(MIND_JAB, Left=int(ch.get('Psi', 0))))              # mutation power is paid in uses, so a psion whose
    return out                                                              # only power is one (Spore cloud) still jabs (NetRunner 12-02)


# Gandor G5 v1.1 section 8: "No psi points are ever without a use." A Psion whose mutations give no power to spend
# them on has this one: 1 psi point, a d20 + WIS against the target's AC (no proficiency), 1d4, and the target is
# -2 on its next attack. Not a mutation and not stored: it is there whenever the Psion has nothing else.
MIND_JAB = {'Name': 'Mind-jab', 'Uses': 0, 'Dice': '1d6',   # 1.9.45, acting Gandor 12-02: 1d4 -> 1d6 (a lone psion lost 63% of first road fights)
             'Abil': 'WIS', 'Type': 'psychic', 'Range': 60, 'Psi': 1, 'NoProf': True, 'Jab': 2}


def rads_label(ch):
    """('rads 12 / sick at 20', tone) for the party strip (Gandor G5 section 3): the rads and the next threshold.
    tone: 'red' at or past Sick 2, 'amber' within 5 of the next threshold, else ''. ('', '') for a machine."""
    if has(ch, 'rad_immune'):
        return '', ''
    r = int(ch.get('Rads', 0))
    t1, t2, t3 = tune('Glow', 'Sick1', 10), tune('Glow', 'Sick2', 20), tune('Glow', 'Mutate', 30)
    nxt, word = (t1, 'sick at') if r < t1 else ((t2, 'sick at') if r < t2 else (t3, 'changed at'))
    tone = 'red' if r >= t2 else ('amber' if nxt - r <= 5 else '')
    return 'rads %d / %s %d' % (r, word, nxt), tone


# ---------------------------------------------------------------- dice

def roll_dice(expr):
    """'2d6+1d4+3' -> (total, 'rolls text')."""
    total, shown = 0, []
    for sign, part in re.findall(r'([+-]?)\s*(\d*d\d+|\d+)', str(expr).replace(' ', '')):
        k = -1 if sign == '-' else 1
        if 'd' in part:
            n, f = part.split('d')
            n = int(n or 1)
            rs = [rng.randint(1, int(f)) for _ in range(n)]
            total += k * sum(rs)
            shown.append('%s[%s]' % (part, ','.join(map(str, rs))))
        else:
            total += k * int(part)
            shown.append(('-' if k < 0 else '') + part)
    return total, ' + '.join(shown)


def d20(adv=0):
    """adv: +1 advantage, -1 disadvantage, 0 plain. Returns (used, note)."""
    a = rng.randint(1, 20)
    if adv == 0:
        return a, ''
    b = rng.randint(1, 20)
    use = max(a, b) if adv > 0 else min(a, b)
    return use, ' (%s %d,%d)' % ('advantage' if adv > 0 else 'disadvantage', a, b)


def difficulty_dc(state):
    return {'easy': -2, 'normal': 0, 'hard': 2, 'master': 4}.get(state.get('Difficulty', 'normal'), 0)


def check(state, ch, skill, dc, adv=0, what=''):
    """A skill check (skill name) or an ability check ('STR'...). Returns (ok, lines)."""
    if skill in ABIL:
        parts = [(amod(ch, skill), skill)]
        if sickness(ch):
            parts.append((-sickness(ch), 'Sick %d' % sickness(ch)))
        parts += hungry_parts(ch)
    else:
        parts = skill_parts(ch, skill)
        if has_adv(ch, skill):
            adv = 1 if adv >= 0 else 0
            what = (what + ', ' if what else '') + 'advantage from ' + ' and '.join(adv_from(ch, skill))
        if skill == 'Stealth' and overloaded(ch):         # s13.1: a full pack rattles
            adv = 0 if adv > 0 else -1
            what = (what + ', ' if what else '') + 'disadvantage: the pack is too full'
    dc = int(dc) + difficulty_dc(state)
    roll, note = d20(adv)
    ok = dice.passed(roll, parts, dc)
    label = '%s: %s%s' % (ch['Name'], skill, (' (' + what + ')') if what else '')
    return ok, dice.check_lines(label, roll, parts + [], dc, note=note)


def save_throw(state, ch, ab, dc, what=''):
    r = get('Roles', ch['Role'])
    parts = [(amod(ch, ab), ab)]
    if ab in r['Saves']:
        parts.append((prof(level(ch)), 'proficient'))
    parts += hungry_parts(ch)
    adv = 1 if any(ab in (b.get('save_adv') or []) for b in bonuses(ch)) else 0
    if what == 'radiation':
        if has(ch, 'rad_adv') or (ch.get('Equipped') or {}).get('armor') == 'Hazard suit':
            adv = 1
        rs = sum(int(b.get('rad_save', 0)) for b in bonuses(ch))
        if rs:
            parts.append((rs, 'Glow sense'))
    dc = int(dc) + difficulty_dc(state)
    roll, note = d20(adv)
    ok = dice.passed(roll, parts, dc)
    return ok, dice.check_lines('%s: %s save%s' % (ch['Name'], ab, (' vs ' + what) if what else ''), roll, parts, dc, note=note)


# ---------------------------------------------------------------- the Glow

def expose(state, ch, glow, content_=None):
    """One exposure to a Glow zone. Returns lines; may make the character mutate (state['PendingMutation'])."""
    glow = int(glow)
    if glow <= 0:
        return []
    if has(ch, 'rad_immune'):
        told = state.setdefault('Told', [])
        if 'machine-glow:' + ch['Id'] in told:
            return []
        told.append('machine-glow:' + ch['Id'])
        return ['%s is a machine: the Glow does nothing.' % ch['Name']]
    if glow <= 2 and has(ch, 'rad_low_immune'):
        return ['%s drinks the weak Glow like water (Rad sponge).' % ch['Name']]
    ok, lines = save_throw(state, ch, 'CON', 8 + 2 * glow, 'radiation')
    if ok:
        return lines + ['The Glow slides off %s (rads unchanged: %d).' % (ch['Name'], int(ch.get('Rads', 0)))]
    return lines + add_rads(state, ch, glow)


def add_rads(state, ch, amount):
    """Rads taken with no save (a failed save in the Glow; a door that takes them, vault.py). A machine takes none.
    Returns lines; may make the character sick or mutate."""
    if has(ch, 'rad_immune'):
        return ['%s is a machine: the Glow does nothing.' % ch['Name']]
    amount = int(amount)
    before = sickness(ch)
    ch['Rads'] = int(ch.get('Rads', 0)) + amount
    lines = ['%s takes %d rads (now %d).' % (ch['Name'], amount, ch['Rads'])]
    if sickness(ch) > before:
        lines.append('%s is Sick %d: -%d on every d20 test until the rads come down.' % (ch['Name'], sickness(ch), sickness(ch)))
    if ch['Rads'] >= tune('Glow', 'Mutate', 30):
        ch['Rads'] = tune('Glow', 'MutateReset', 15)
        state.setdefault('PendingMutation', []).append(ch['Id'])
        lines.append('The Glow rewrites %s. A new mutation is coming.' % ch['Name'])
    return lines


def charge_max(ch, item_id):
    """The most a charged thing holds for this character: the item's own, or less once a door has drunk from it."""
    most = int((item(item_id) or {}).get('Charges') or 0)
    cap = (ch.get('ChargeCap') or {}).get(item_id)
    return most if cap is None else max(0, min(most, int(cap)))


def rads_down(ch, amount):
    ch['Rads'] = max(0, int(ch.get('Rads', 0)) - int(amount))
