"""gear.py - what a captain carries (Doc SF-20; BACKLOG-Starfall #11; Dexter's forty, track X5, data/gear.json; every number
his and unruled until Gandor rules it).

Items live on the captain as pc['Items'] (a list of gear Ids, a thing can be carried twice). Where they count:
  tools    the captain's check with that skill: + the best tool's Bonus (core.skill_parts)     e.g. Hand scanner +1 Sensors
  weapons  a boarding fight: the captain's best gun (Gun Combat) and best blade (Melee) set the damage dice
  armour   a boarding fight: Defence is the armour's Ac + DEX (up to its DexCap) when that beats 10 + DEX; a riot shield adds 2
  heal     carried (a kit), not sold and not used yet; nor the tools with a scope or a few uses (works())
A career kit (the Benefits roll) brings its things (Kits); an older save whose captain took the kit gets them once.
The outfitter: a port's shop stocks a kind if its pattern is in SoldAt, nothing at or over the port's law limit (a
haven ignores law and price), and by port size only up to PriceCapBySize. It buys back at half.
"""
from . import core, sector

_CACHE = {}
CARDS = 'Deck of cards'     # SF-28: what Buoys with the crew needs aboard (Gandor GM-E3)
OLD_KITS = {"navy": "a dress sword and a sextant nobody uses", "marines": "a battle rifle with your number on the stock", "survey": "a field kit and a star atlas with your own notes", "merchant": "a broker's slate and a good coat", "rockjack": "a vacc suit that fits", "agent": "a body pistol and three sets of papers", "portside": "a knife and a ring of keys", "scholar": "a medical bag with a university crest"}   # the kit words before Shakespeare's 12-02 (saves keep them)


def data():
    if not _CACHE:
        _CACHE.update(core.by_file('gear.json'))
    return _CACHE


def item(gid):
    return next((g for g in data().get('Gear', []) if g['Id'] == gid), None)


def items(pc):
    return [g for g in (item(i) for i in pc.get('Items', [])) if g]


def kit_for(career_id):
    """The things in a career's kit (Dexter's Kits, by the career's name)."""
    name = (core.by_id('Careers', career_id) or {}).get('Name', '')
    return list(data().get('Kits', {}).get(name, []))


def give_kit(pc):
    got = kit_for(pc.get('Career'))
    pc.setdefault('Items', []).extend(got)
    return got


def ensure(state):
    """An older save: a captain who took the kit at the pay-off gets its things, once."""
    pc = state.get('Pc') or {}
    if 'Items' in pc or not pc.get('Career'):
        return
    pc['Items'] = []
    kit = core.data().get('Creation', {}).get('Kits', {}).get(pc['Career'])
    if (kit and kit in pc.get('Gear', [])) or OLD_KITS.get(pc['Career']) in pc.get('Gear', []):
        give_kit(pc)


def works(g):
    """In play now? Weapons, armour and the plain tools are; a tool with a scope or a few uses, and medicine, wait for
    their rules (they can be carried, from a kit, but the outfitter does not sell them yet)."""
    if g['Kind'] in ('weapon', 'armor'):
        return not g.get('Uses')
    return g['Kind'] == 'tool' and not g.get('Scope') and not g.get('Uses')


def tool_bonus(pc, skill):
    """(bonus, the tool's name) for the best tool the person carries for this skill, or None."""
    best = None
    for g in items(pc):
        if g['Kind'] == 'tool' and works(g) and g.get('Skill') == skill and (best is None or g.get('Bonus', 0) > best.get('Bonus', 0)):
            best = g
    if best is None:
        return None
    b = int(best.get('Bonus', 0))
    if best.get('MaxSkill') is not None and pc.get('Skills', {}).get(skill) is not None and pc['Skills'][skill] >= int(best['MaxSkill']):
        return None                                   # magnetic boots help only the clumsy
    return (b, best['Id'].lower()) if b else None


def _dice_avg(d):
    try:
        n, s = d.lower().split('d')
        s = s.split('+')[0]
        return int(n or 1) * (int(s) + 1) / 2.0
    except ValueError:
        return 0


def weapon(pc, skill):
    """The best weapon carried for this skill ('Gun Combat' or 'Melee'), or None."""
    ws = [g for g in items(pc) if g['Kind'] == 'weapon' and g.get('Skill') == skill and not g.get('Uses')]
    return max(ws, key=lambda g: _dice_avg(g.get('Dice', '0')), default=None)


def defence(pc, base, dexmod):
    """(Defence, what makes it) for the boarding fight."""
    best, why = base + dexmod, ''
    shield = 0
    for g in items(pc):
        if g['Kind'] != 'armor':
            continue
        if g.get('Adds'):
            shield = max(shield, int(g.get('Ac', 0)))
            continue
        d = int(g.get('Ac', 10)) + min(dexmod, int(g.get('DexCap', 99)))
        if d > best:
            best, why = d, g['Id'].lower()
    if shield:
        best += shield
        why = (why + ' and a riot shield') if why else 'a riot shield'
    return best, why


def shelf(state, system):
    """What this port's outfitter has: [gear], or [] when it has no outfitter."""
    sold = data().get('SoldAt', {})
    pat = system.get('Pattern') or ''
    if not pat:
        return []
    haven = pat == 'haven'
    cap = sold.get('PriceCapBySize', {}).get(system.get('Size', 'medium'), 2000)
    out = []
    for g in data().get('Gear', []):
        if pat not in sold.get(g['Kind'], []) or not (works(g) or g['Id'] == CARDS):
            continue
        if not haven and int(g.get('LawLimit', 6)) <= int(system.get('Law', 0)):
            continue
        if not haven and int(g['Price']) > cap:
            continue
        out.append(g)
    return out


def buy(state, gid):
    g, out = item(gid), state['Out']
    if g is None or g not in shelf(state, sector.here(state)) or state['Marks'] < g['Price']:
        out.append('Not here, or not today.')
        return False
    state['Marks'] -= int(g['Price'])
    state['Pc'].setdefault('Items', []).append(gid)
    out.append('Bought: %s, %s. %s' % (gid, core.mk(g['Price']), g.get('Says', '')))
    return True


def sell(state, gid):
    out = state['Out']
    if gid not in state['Pc'].get('Items', []):
        return False
    g = item(gid)
    state['Pc']['Items'].remove(gid)
    state['Marks'] += int(g['Price']) // 2
    out.append('Sold: %s, %s (half what it cost new).' % (gid, core.mk(int(g['Price']) // 2)))
    return True


def what(g):
    """One line of what a thing does, in the game's words."""
    if g['Id'] == CARDS:
        return 'Buoys with your crew in the Long'          # SF-28 (Gandor GM-E3)
    if not works(g):
        return 'carried; no use in play yet'
    k = g['Kind']
    if k == 'weapon':
        return '%s, %s %s (%s)' % (g['Dice'], g['Skill'], g.get('Abil', ''), g.get('Range', ''))
    if k == 'armor':
        return ('+%d Defence (a shield)' % g['Ac']) if g.get('Adds') else 'armour %d%s' % (g['Ac'], '' if g.get('DexCap', 99) >= 99 else ', DEX up to +%d' % g['DexCap'])
    if k == 'heal':
        return 'heals %s' % g.get('Heal', '?')
    return '+%d %s%s' % (g.get('Bonus', 0), g.get('Skill', ''), (' (%s)' % g['Scope']) if g.get('Scope') else '')


def board(state, system):
    lines = ['THE OUTFITTER. What a person carries: tools help the captain\'s own checks; weapons and armour count when a boarding',
             'party comes through the lock. Sells back at half.', '']
    sh = shelf(state, system)
    for kind, head in (('weapon', 'WEAPONS'), ('armor', 'ARMOUR'), ('tool', 'TOOLS')):
        row = [g for g in sh if g['Kind'] == kind]
        if row:
            lines.append(head + ':')
            lines += ['  %-18s %8s   %s' % (g['Id'], core.mk(g['Price']), what(g)) for g in row]
    mine = state['Pc'].get('Items', [])
    lines += ['', 'You carry: ' + (', '.join(mine) if mine else 'nothing worth listing') + '.']
    return lines


def _article(n):
    """SF-50: 'magnetic boots', 'dock leathers' are plural - no 'a'."""
    if n.endswith('s') and not n.endswith('ss'):
        return 'a pair of ' + n if any(w in n for w in ('boots', 'leathers', 'gloves', 'goggles')) else n
    return ('an ' if n[0] in 'aeiou' else 'a ') + n


def options(state, system):
    o = [('Buy %s. (%s; %s)' % (_article(g['Id'].lower()), core.mk(g['Price']), what(g)), 'gbuy:' + g['Id'])
         for g in shelf(state, system) if state['Marks'] >= g['Price']]
    o += [('Sell your %s. (%s)' % (i.lower(), core.mk(item(i)['Price'] // 2)), 'gsell:' + i) for i in sorted(set(state['Pc'].get('Items', []))) if item(i)]
    return o
