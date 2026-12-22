"""wear.py - Ashfall GM-DESIGN s13.2 (Gandor, 2026-12-02 15:12; the sister of Starfall's s13 systems): gear that wears,
and mending it. NetRunner, 2026-12-02, v1.

A weapon or armour used in a fight has a 1 in 20 to drop a step: GOOD, WORN, BROKEN. Worn: -1 to hit (a weapon) or -1
AC (armour). Broken: it does nothing (the attack falls back to what else the hand has; the armour gives no AC).
c['Wear'] = {item id: 'WORN' | 'BROKEN'}; GOOD is not written.
MEND: Tech (Scavenge for crude gear, anything with no Tech in core.json) against STANDARD (DC 12, plus the game's
difficulty) with 2 scrap: up a step; a natural 1 breaks it. The scrap is used on every try (it is the material).
NOT BUILT: a town smith for bv, the Tinker's jury-rig raising broken to worn, Old World finds starting at their condition
(gm.py's CONDITION), and the backpack (s13.1)."""
from . import dice, rng, rules

STEPS = ['GOOD', 'WORN', 'BROKEN']
DROP_IN = 20
STANDARD = 12
SCRAP = 2


def cond(ch, item_id):
    return (ch.get('Wear') or {}).get(item_id, 'GOOD')


def _set(ch, item_id, step):
    w = ch.setdefault('Wear', {})
    if step == 'GOOD':
        w.pop(item_id, None)
    else:
        w[item_id] = step


def after_fight(state):
    """Each fighter's weapon and armour: 1 in 20 to drop a step. Returns the lines.
    1.9.66: in a fight, only what was used in it (fight.used() marks it); a talk, or a run before a blow, wears nothing."""
    lines = []
    used = bool(state.get('Fight'))
    for c in state['Party']:
        if c.get('Dead') or c.get('Temp'):
            continue
        for slot in ('weapon', 'armor'):
            k = (c.get('Equipped') or {}).get(slot)
            if not k or cond(c, k) == 'BROKEN' or (used and k not in c.get('Fought', [])):
                continue
            if rng.randint(1, DROP_IN) == 1:
                step = STEPS[STEPS.index(cond(c, k)) + 1]
                _set(c, k, step)
                lines.append("%s's %s is %s now.%s" % (c['Name'], k, step.lower(),
                                                       ' It will do nothing until it is mended.' if step == 'BROKEN' else ''))
    for c in state['Party']:
        c.pop('Fought', None)
    return lines


def skill_for(item_id):
    it = rules.item(item_id) or {}
    return 'Tech' if it.get('Tech') else 'Scavenge'


def menders(state, ch, item_id):
    return [m for m in state['Party'] if not m.get('Dead') and not m.get('Temp')]


def odds(state, ch, item_id):
    sk = skill_for(item_id)
    best = max(menders(state, ch, item_id), key=lambda m: sum(a for a, _ in rules.skill_parts(m, sk)))
    return best, sk, dice.odds_adv(rules.skill_parts(best, sk), STANDARD + rules.difficulty_dc(state), 1 if rules.has_adv(best, sk) else 0)


def scrap_of(state):
    return sum(m['Inventory'].get('Scrap', 0) for m in state['Party'] if not m.get('Dead'))


def can_mend(state, ch, item_id):
    return ch['Inventory'].get(item_id, 0) > 0 and cond(ch, item_id) != 'GOOD' and scrap_of(state) >= SCRAP


def _pay_scrap(state):
    need = SCRAP
    for m in state['Party']:
        n = min(need, m['Inventory'].get('Scrap', 0))
        if n:
            m['Inventory']['Scrap'] -= n
            if m['Inventory']['Scrap'] <= 0:
                del m['Inventory']['Scrap']
            need -= n
        if not need:
            return


def mend(state, ch, item_id):
    """The best hand in the party tries. Pass: up a step. A natural 1: broken. Two scrap either way."""
    if not can_mend(state, ch, item_id):
        return ['Nothing to mend it with: it takes %d scrap.' % SCRAP]
    who, sk, _ = odds(state, ch, item_id)
    _pay_scrap(state)
    parts = rules.skill_parts(who, sk)
    adv = 1 if rules.has_adv(who, sk) else 0
    dc = STANDARD + rules.difficulty_dc(state)
    roll, note = rules.d20(adv)
    lines = dice.check_lines('%s: %s (mending the %s)' % (who['Name'], sk, item_id), roll, parts, dc, note=note)
    if roll == 1:
        _set(ch, item_id, 'BROKEN')
        lines.append('The %s comes apart in %s\'s hands. Broken.' % (item_id, who['Name']))
    elif dice.passed(roll, parts, dc):
        step = STEPS[STEPS.index(cond(ch, item_id)) - 1]
        _set(ch, item_id, step)
        lines.append('The %s is %s again. Two scrap used.' % (item_id, step.lower()))
    else:
        lines.append('It does not take. Two scrap gone, and the %s is no better.' % item_id)
    return lines


def tag(ch, item_id):
    """' (worn)' or ' (broken)' for a list, '' when good."""
    c = cond(ch, item_id)
    return '' if c == 'GOOD' else ' (%s)' % c.lower()

