"""tactics.py - Ashfall GM-DESIGN s21.2 (Gandor 16:03; NetRunner builds after s13's wear): what a fighter can do besides
hit. Each is a button with its odds, and each costs the turn. Kept small: no grid, no squares.

COVER: a fight that starts among ruins or rocks (the terrain: ruins, glass hills, hill country) lets a fighter TAKE COVER:
  +2 AC until they move (a shove, or running). NOT BUILT: ranged foes at disadvantage (foes carry no range yet).
AIM (a called shot, -4 to hit, NetRunner's reading of the penalty for the limb and the weapon; Gandor gave -4 for the core):
  at its LEGS: on a hit it is lamed and cannot follow if you run (a run from foes that are all lamed always works);
  at its WEAPON: on a hit its damage is -2 for the rest of the fight;
  at a MACHINE'S CORE: Tech against DC 12 to see it first (a miss spends the turn), then -4 to hit, damage x2.
HELP: give a companion advantage on their next roll; your turn is spent.
SHOVE: d20 + STR against its d20 + DEX: it goes PRONE, and the next attack on it is at advantage.
OVERWATCH (ROVERS, from s4's volley): hold your shot; the first foe to act takes it before it can, at your best attack.
"""
from . import dice, rng, rules

COVER_TERRAIN = ('ruins', 'glass hills', 'hill country')
AIM = 4
CORE_DC = 12
COVER_AC = 2
DISARM = 2


def terrain(state):
    t = (state.get('Travel') or {}).get('Terrain')
    if not t:
        try:
            from . import game
            t = (game.modules().get(state.get('Module', '')) or {}).get('Terrain')
        except Exception:
            t = None
    return t or ''


def cover_here(state):
    return terrain(state) in COVER_TERRAIN


def machine(x):
    return bool(rules.get('Creatures', x['Cid']).get('Machine'))


def shove_odds(ch, x):
    """Percent that d20 + STR meets or beats its d20 + DEX."""
    edge = rules.amod(ch, 'STR') - int(x.get('Dex', 0))
    return sum(1 for a in range(1, 21) for b in range(1, 21) if a + edge >= b) * 100 // 400


def best_attack(ch, x):
    atks = rules.attacks(ch)
    if not atks:
        return None, None
    i = max(range(len(atks)), key=lambda k: dice.odds(atks[k]['Parts'], x['Ac']))
    return i, atks[i]


def options(state, f, ch, foes_up):
    out = []
    if cover_here(state) and not ch.get('Cover'):
        out.append(('Take cover (+%d AC until you move)' % COVER_AC, 'cover'))
    for x in foes_up:
        i, a = best_attack(ch, x)
        if a is None:
            continue
        aimed = dice.odds(list(a['Parts']) + [(-AIM, 'aimed')], x['Ac'])
        if not x['Status'].get('lamed'):
            out.append(('Aim at the legs of %s (%s, %d%%: it cannot follow if you run)' % (x['Name'], a['Name'], aimed), 'aim legs %d %s' % (i, x['Id'])))
        if not x['Status'].get('disarmed'):
            out.append(('Aim at the weapon of %s (%s, %d%%: its damage -%d)' % (x['Name'], a['Name'], aimed, DISARM), 'aim weapon %d %s' % (i, x['Id'])))
        if machine(x):
            see = dice.odds(rules.skill_parts(ch, 'Tech'), CORE_DC + rules.difficulty_dc(state))
            out.append(('Aim at the core of %s (Tech %d%% to see it, then %s %d%%, damage x2)' % (x['Name'], see, a['Name'], aimed), 'aim core %d %s' % (i, x['Id'])))
        out.append(('Shove %s (STR against its DEX, %d%%: prone, the next hit on it at advantage)' % (x['Name'], shove_odds(ch, x)), 'shove %s' % x['Id']))
    for m in state['Party']:
        if m is not ch and m['Hp']['cur'] > 0 and not m.get('Dead') and not m.get('Helped'):
            out.append(('Help %s (advantage on their next roll; your turn)' % m['Name'], 'help %s' % m['Id']))
    if ch['Role'] == 'rover' and not f.get('Watch'):
        out.append(('Overwatch (hold your shot: the first foe to act takes it first)', 'watch'))
    return out


def _foe(f, ident):
    return next((x for x in f['Foes'] if x['Id'] == ident), None)


def _member(state, ident):
    return next((c for c in state['Party'] if c['Id'] == ident), None)


def strike(state, ch, a, x, extra=(), adv=0, mult=1, what=''):
    """One attack with a = rules.attacks()[i]. Returns (hit, lines)."""
    f = state['Fight']
    a = dict(a)
    parts = list(a['Parts']) + list(extra)
    if f.get('Murk') and int(a.get('Range') or 5) > 5:
        parts.append((-f['Murk'], 'weather'))
    if x['Status'].pop('prone', 0):
        adv = max(adv, 1)
    if ch.pop('Helped', None):
        adv = max(adv, 1)
    from .fight import used
    used(ch, a.get('Item'))
    roll, note = rules.d20(adv if adv else (-1 if ch.get('Frightened') else 0))
    ok = dice.passed(roll, parts, x['Ac'])
    lines = dice.check_lines('%s %s %s with %s' % (ch['Name'], what or 'attacks', x['Name'], a['Name']), roll, parts, x['Ac'], against='AC', win='HIT', lose='MISS', note=note)
    if ok:
        mod = rules.amod(ch, a['Abil'])
        from .fight import _damage
        dmg, shown = _damage(a['Dice'], roll == 20)
        dmg = max(1, (dmg + mod) * mult)
        x['Hp'] -= dmg
        lines.append('%s%s damage: %s %s%s = %d. %s %s.' % ('CRITICAL! ' if roll == 20 else '', a['Name'], shown, rules.sg(mod), ' x%d' % mult if mult > 1 else '', dmg,
                                                         x['Name'], 'goes down' if x['Hp'] <= 0 else 'has %d of %d HP' % (x['Hp'], x['Max'])))
        if a.get('Item') and (rules.item(a['Item']) or {}).get('Ammo'):
            ch['Inventory']['Ammo'] = max(0, ch['Inventory'].get('Ammo', 0) - 1)
    full = (rules.item(a.get('Item')) or {}).get('Charges') if a.get('Item') else 0
    if full:                                                       # 1.9.66 (GEM-507): an aimed or a held shot spends its charge too
        left = max(0, ch.setdefault('Charges', {}).get(a['Item'], full) - 1)
        ch['Charges'][a['Item']] = left
        if not left:
            lines.append('The %s whines and goes dark: out of charge. (A power cell recharges it: Ctrl+G after the fight.)' % a['Item'])
    return ok, lines


def act(state, ch, words):
    """The s21 verbs. Returns lines (the turn is spent either way)."""
    f, verb, lines = state['Fight'], words[0], []
    if verb == 'cover':
        ch['Cover'] = True
        lines.append('%s gets down behind what is left of a wall. (+%d AC until they move)' % (ch['Name'], COVER_AC))
    elif verb == 'aim':
        part, i, x = words[1], int(words[2]), _foe(f, words[3])
        a = rules.attacks(ch)[i]
        if part == 'core':
            ok, l2 = rules.check(state, ch, 'Tech', CORE_DC + rules.difficulty_dc(state), what='finding the core of %s' % x['Name'])
            lines += l2
            if not ok:
                lines.append('%s cannot find the core in all that plating. The moment passes.' % ch['Name'])
                return lines
            hit, l2 = strike(state, ch, a, x, [(-AIM, 'aimed at the core')], mult=2, what='fires at the core of')
            lines += l2
        else:
            hit, l2 = strike(state, ch, a, x, [(-AIM, 'aimed at the %s' % part)], what='aims at the %s of' % ('legs' if part == 'legs' else 'weapon'))
            lines += l2
            if hit and x['Hp'] > 0:
                if part == 'legs':
                    x['Status']['lamed'] = 1
                    lines.append('%s is lamed. It will not catch anyone who runs.' % x['Name'])
                else:
                    x['Status']['disarmed'] = DISARM
                    lines.append('%s\'s weapon is knocked aside and bent: its damage -%d.' % (x['Name'], DISARM))
            elif not hit:
                lines.append('%s takes the hard shot, and misses it.' % ch['Name'])
    elif verb == 'shove':
        x = _foe(f, words[1])
        ch.pop('Cover', None)
        mine, theirs = rng.randint(1, 20), rng.randint(1, 20)
        a, b = mine + rules.amod(ch, 'STR'), theirs + int(x.get('Dex', 0))
        lines += dice.note('%s shoves %s: d20 %d %+d STR = %d against its d20 %d %+d DEX = %d.' % (ch['Name'], x['Name'], mine, rules.amod(ch, 'STR'), a, theirs, int(x.get('Dex', 0)), b))
        if a >= b:
            x['Status']['prone'] = 1
            lines.append('%s goes down in the dirt. The next hit on it comes easy.' % x['Name'])
        else:
            lines.append('%s plants its feet. It does not go down.' % x['Name'])
    elif verb == 'help':
        m = _member(state, words[1])
        if m:
            m['Helped'] = True
            lines.append('%s covers %s and calls the angle. (%s: advantage on the next roll)' % (ch['Name'], m['Name'], m['Name']))
    elif verb == 'watch':
        f['Watch'] = ch['Id']
        lines.append('%s holds the shot, sights on the open ground, and waits for something to move.' % ch['Name'])
    return lines


def overwatch(state, x):
    """Before a foe acts: a rover's held shot takes it first. Returns lines."""
    f = state['Fight']
    wid = f.pop('Watch', None)
    ch = _member(state, wid) if wid else None
    if not ch or ch['Hp']['cur'] <= 0 or ch.get('Dead'):
        return []
    i, a = best_attack(ch, x)
    if a is None:
        return []
    hit, lines = strike(state, ch, a, x, what='takes the held shot at')
    return ['%s moves, and %s was waiting.' % (x['Name'], ch['Name'])] + lines


def foe_ac_bonus(t):
    return COVER_AC if t.get('Cover') else 0


def foe_damage_cut(x):
    return int(x['Status'].get('disarmed', 0))


def all_lamed(f):
    up = [x for x in f['Foes'] if x['Hp'] > 0 and not x['Status'].get('fled')]
    return bool(up) and all(x['Status'].get('lamed') for x in up)


def end_of_fight(state):
    for c in state['Party']:
        c.pop('Cover', None)
        c.pop('Helped', None)
