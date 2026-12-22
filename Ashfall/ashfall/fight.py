"""fight.py - turn-based fights: the party against foes, d20 vs AC, every roll shown (the SH2 way).

Initiative d20 + DEX. On a party member's turn the player (or that member's bot) picks: attack, a mutation power, an
item, Second Wind (Warden), Talk it down (Speaker, once a fight) or Flee. Foes attack a standing party member.
0 HP = down: death saves on that member's turns (d20, 10+ = success; 3 successes stable, 3 failures dead; a natural
20 = back up with 1 HP). Death is not the end of the game: the whole party down = carried to the clinic (game.py)."""
import re

from . import dice, rng, rules, tactics


def foes_of(state, foes):
    """foes: [(creature id, count)] -> the foes as a fight has them, with the difficulty and the region's tier in
    their numbers. No dice: the button's odds line and the fight itself read the same foes."""
    mult = {'hard': rules.tune('Difficulty', 'HardHp', 1.25), 'master': rules.tune('Difficulty', 'MasterHp', 1.5)}.get(state.get('Difficulty'), 1.0)
    # a region's tier makes its foes hardier: +20% HP, +1 to hit and +1 AC per tier
    tier = 0
    try:
        from . import game
        tier = int(game.modules().get(state.get('Module', ''), {}).get('Tier', 0)) if state.get('Module') != 'gm' else int(state.get('GM', {}).get('Tier', 0))
    except Exception:
        tier = 0
    mult *= 1 + 0.2 * tier
    fs = []
    for entry in foes:
        cid, n = entry[0], entry[1]
        c = rules.get('Creatures', cid)
        base = entry[2] if len(entry) > 2 and entry[2] else c['Name']   # a scene may name its own foe (hand-play 12-01: every toll boss was "Gristle")
        for i in range(int(n)):
            hp = max(1, int(round(c['Hp'] * mult)))
            fs.append({'Id': '%s%d' % (cid, i + 1), 'Cid': cid, 'Name': base + ('' if n == 1 else ' %d' % (i + 1)), 'Named': base if base != c['Name'] else '', 'Hp': hp, 'Max': hp,
                       'Ac': c['Ac'] + tier, 'Atk': c['Atk'] + tier, 'Dmg': c['Dmg'], 'Dex': c.get('Dex', 0), 'Xp': c['Xp'], 'Wis': c.get('Wis', 0), 'Status': {}})
    return fs


def dice_average(expr):
    """'1d6+2' -> 5.5: what the dice come to on average."""
    total = 0.0
    for sign, part in re.findall(r'([+-]?)\s*(\d*d\d+|\d+)', str(expr).replace(' ', '')):
        k = -1 if sign == '-' else 1
        if 'd' in part:
            n, faces = part.split('d')
            total += k * int(n or 1) * (int(faces) + 1) / 2.0
        else:
            total += k * int(part)
    return total


def _common(name):
    """'Rust-hound whelp' -> 'rust-hound whelp' inside a sentence; a named foe ('Gristle, the toll boss') keeps its capital."""
    return name if ', ' in name else name[:1].lower() + name[1:]


def _plural(name, n, given=''):
    """Two of them: the creature's own Plural when its data gives one, else wolf -> wolves, man -> men, and an s."""
    if n == 1:
        return name
    if given:
        return given
    if name.endswith('wolf'):
        return name[:-1] + 'ves'
    if name.endswith('man'):
        return name[:-2] + 'en'
    return name + ('es' if name.endswith(('s', 'x', 'ch', 'sh')) else 's')


def best_power(ch, foe):
    """The damage power this fighter would open with against AC ac, and for how many rounds (Gandor 2026-12-02 10:00:
    "the race uses each fighter's best attack INCLUDING a power with uses left, for as many rounds as the uses last").
    None, or {'Name', 'Pct', 'Dice', 'Left', 'Per'} where Per is its average damage a round, as fight.act deals it:
    an attack-roll power hits on d20 + its ability (+ proficiency unless NoProf) and adds nothing to its dice; a save
    power always lands and is halved on the foe's save (its WIS against 8 + proficiency + the ability, as fight.act).
    foe: {'Ac', 'Wis'}. Pct is the chance to hit, or for a save power the chance the foe FAILS its save."""
    ac = foe['Ac']
    best = None
    for p in rules.powers(ch):
        if not p.get('Dice') or p.get('Heal'):
            continue
        rounds = int(p['Left']) // max(1, int(p.get('Psi', 1))) if p.get('Psi') else int(p['Left'])
        if rounds <= 0:
            continue
        if p.get('Save'):
            dc = 8 + rules.prof(ch['Level']) + rules.amod(ch, p['Abil'])
            pct = 100 - dice.odds([(int(foe.get('Wis', 0)), 'nerve')], dc)
            per = dice_average(p['Dice']) * (pct + (100 - pct) / 2.0) / 100.0
        else:
            parts = [(rules.amod(ch, p['Abil']), p['Abil'])] + ([] if p.get('NoProf') else [(rules.prof(ch['Level']), 'proficiency')])
            pct = dice.odds(parts, ac)
            per = pct / 100.0 * dice_average(p['Dice'])
        if best is None or per > best['Per']:
            best = {'Name': p['Name'], 'Pct': pct, 'Dice': p['Dice'], 'Left': rounds, 'Per': per, 'Save': bool(p.get('Save'))}
    return best


def _weapon_per(c, ac):
    """(best weapon attack, its average damage a round) against AC ac; (None, 0) with nothing to swing."""
    a = rules.attacks(c)
    if not a:
        return None, 0.0
    b = max(a, key=lambda q: dice.odds(q['Parts'], ac) * dice_average(q['Dice']))
    return b, dice.odds(b['Parts'], ac) / 100.0 * (dice_average(b['Dice']) + sum(int(n) for n, w in b['Parts'] if w in ('STR', 'DEX')))


def rounds_to_win(standing, foe, theirs_hp):
    """Rounds (fractional) for the party to deal theirs_hp at the averages: each fighter opens with their best power while
    its uses last, when it beats their weapon, then the weapon (Gandor 10:00). 99 when nobody can hurt them."""
    plan = []
    for c in standing:
        _, weapon = _weapon_per(c, foe['Ac'])
        p = best_power(c, foe)
        plan.append((p['Per'], p['Left'], weapon) if p and p['Per'] > weapon else (weapon, 0, weapon))
    if not any(first or then for first, _, then in plan):
        return 99
    done, rounds = 0.0, 0
    while rounds < 99:
        dealt = sum(first if rounds < left else then for first, left, then in plan)
        if dealt <= 0:
            return 99
        if done + dealt >= theirs_hp:
            return rounds + (theirs_hp - done) / dealt
        done += dealt
        rounds += 1
    return 99


def preview(state, foes, ambush=False):
    """The odds on a fight button, from numbers the game already has (Dexter X8; Gandor G5 v1.1: on every fight):
    ('2 Rust-hounds. You hit 60% for 1d8. Each of them hits you 60% for 1d6+2. You have 10 HP; they have 11 each.',
    verdict). verdict: 'badly', 'close' or '' (see verdict()). 'You' is the one who leads; with others
    standing beside you the HP is the party's and the line says so. No dice are rolled."""
    fs = foes_of(state, foes)
    lead = next((c for c in state['Party'] if up(c)), None)
    if not fs or lead is None:
        return '', False
    if ambush:
        for x in fs:
            x['Hp'] = max(1, x['Hp'] * 3 // 4)
    kinds = []
    for x in fs:
        if x['Cid'] not in [k['Cid'] for k in kinds]:
            kinds.append(dict(x, N=len([y for y in fs if y['Cid'] == x['Cid']])))
    atks = rules.attacks(lead)
    best = max(atks, key=lambda a: dice.odds(a['Parts'], kinds[0]['Ac']) * dice_average(a['Dice']))
    power = best_power(lead, kinds[0])
    if power and power['Per'] <= _weapon_per(lead, kinds[0]['Ac'])[1]:
        power = None                                      # the weapon is better: the line says the weapon, as before
    ac, _ = rules.armor_class(lead)
    standing = [c for c in state['Party'] if up(c)]
    hp = sum(max(0, c['Hp']['cur']) for c in standing)
    names = ', '.join(k['Named'] if k.get('Named') and k['N'] == 1 else
                      '%d %s' % (k['N'], _plural(_common(rules.get('Creatures', k['Cid'])['Name']), k['N'], rules.get('Creatures', k['Cid']).get('Plural', ''))) for k in kinds)
    you_hit = ' / '.join('%d%%' % dice.odds(best['Parts'], k['Ac']) for k in kinds)
    one = len(fs) == 1
    they_hit = ' / '.join('%d%% for %s' % (dice.odds([(k['Atk'], 'attack')], ac), k['Dmg']) for k in kinds)
    they_have = ' / '.join('%d%s' % (k['Hp'], ' each' if k['N'] > 1 else '') for k in kinds)
    who = 'It hits' if one else ('Each of them hits' if len(kinds) == 1 else 'They hit')
    mine = 'You have %d HP' % hp if len(standing) == 1 else 'Your party of %d has %d HP' % (len(standing), hp)
    if power:                                             # Gandor 10:00: the words name the power when it is the best
        verb = 'jab' if power['Name'] == 'Mind-jab' else 'use %s' % power['Name']
        pcts = ' / '.join('%d%%' % best_power(lead, k)['Pct'] for k in kinds)
        if power['Save']:
            you = 'You %s: %s it fails its save, %s (half if it saves), %d left' % (verb, pcts, power['Dice'], power['Left'])
        else:
            you = 'You %s %s for %s, %d left' % (verb, pcts, power['Dice'], power['Left'])
    else:
        you = 'You hit %s for %s' % (you_hit, best['Dice'])
    line = '%s. %s. %s you %s. %s; %s %s.' % (names, you, who, they_hit, mine, 'it has' if one else 'they have', they_have)
    per_round = sum(dice.odds([(x['Atk'], 'attack')], ac) / 100.0 * dice_average(x['Dmg']) for x in fs)
    # Doc 1.9.7: "badly" is now a race, not one round. Who drops first if every round goes as the averages say?
    # (Rivermouth: two gilthands beat a lone level-3 Rover 200 times in 200, and the button never warned.)
    theirs_hp = sum(x['Hp'] for x in fs)
    lose_in = hp / per_round if per_round else 99
    win_in = rounds_to_win(standing, kinds[0], theirs_hp)
    return line + (' The ambush has them a quarter down.' if ambush else ''), verdict(per_round, hp, lose_in, win_in)


CLOSE = 0.8     # Gandor 12-02 10:27: under 0.8 of the rounds you need, it goes badly; within 0.8 either way, it is close


def verdict(per_round, hp, lose_in, win_in):
    """'badly' (one average round takes half your HP, or you drop in under 0.8 of the rounds you need to win), 'close'
    (the two races within 0.8 of each other either way), or '' when you clearly win."""
    if per_round > hp / 2.0 or lose_in < CLOSE * win_in:
        return 'badly'
    if lose_in * CLOSE < win_in:
        return 'close'
    return ''


VERDICT_WORDS = {'badly': ' This will go badly.', 'close': ' This is close.', '': ''}


def new_fight(state, foes, flee_ok=True, glow=0):
    """foes: [(creature id, count)]. Returns the fight dict (state['Fight'])."""
    fs = foes_of(state, foes)
    tactics.end_of_fight(state)                                    # s21.2: cover and help do not carry over
    for c in state['Party']:
        c.pop('Fought', None)
        if up(c):                                                  # 1.9.66 (GEM-507): on their feet, so no longer "stable" and out of it
            c.pop('Stable', None)
    met = state.setdefault('Met', [])
    for cid, n, *_ in foes:
        if cid not in met:
            met.append(cid)
    f = {'Round': 1, 'Foes': fs, 'Order': [], 'Turn': 0, 'FleeOk': bool(flee_ok), 'Talked': False, 'Glow': int(glow), 'Status': 'on', 'Log': []}
    lines = ['A FIGHT: ' + ', '.join(x['Name'] for x in fs) + '.']
    # out under the sky, the weather fights too: murk spoils aim at range, a glowstorm burns everyone in it
    sc = state.get('Scene', '')
    if state.get('Module') == 'road' or (state.get('Module') == 'gm' and sc.startswith('e-') and not sc.startswith('e-s')):
        from . import sky
        spot = sky.mod(state, 'Spot')
        if spot <= -2:
            f['Murk'] = 2 if spot <= -4 else 1
            lines.append('The weather closes in: shots at range take -%d.' % f['Murk'])
        if sky.mod(state, 'Glow'):
            f['Glow'] = max(f['Glow'], sky.mod(state, 'Glow'))
            lines.append('The fight is under a glowing sky.')
    order = []
    for ch in state['Party']:
        adv = 1 if rules.has(ch, 'init_adv') else 0
        roll, note = rules.d20(adv)
        parts = rules.init_parts(ch) + ([(sum(int(b.get('party_init', 0)) for p in state['Party'] for b in rules.bonuses(p)), 'mind link')] if any(rules.has(p, 'party_init') for p in state['Party']) else [])
        t = dice.total(roll, parts)
        order.append((t, 1, ch['Id']))
        lines += dice.note('%s initiative: d20 %d%s %s = %d' % (ch['Name'], roll, note, dice.bonus_text(parts), t))
    for x in fs:
        roll = rng.randint(1, 20)
        order.append((roll + x['Dex'], 0, x['Id']))
        lines += dice.note('%s initiative: d20 %d %+d DEX = %d' % (x['Name'], roll, x['Dex'], roll + x['Dex']))   # every roll shown (hand-play 12-01)
    order.sort(key=lambda o: (-o[0], -o[1]))
    f['Order'] = [o[2] for o in order]
    f['Log'] = lines
    state['Fight'] = f
    return f


def member(state, ident):
    return next((c for c in state['Party'] if c['Id'] == ident), None)


def foe(f, ident):
    return next((x for x in f['Foes'] if x['Id'] == ident), None)


def used(ch, item_id):
    """1.9.66 (Gandor s13.2: "a weapon or armour used in a fight"): a weapon is used once it attacks, armour once its wearer
    is attacked, hit or miss. wear.after_fight() reads it."""
    if item_id and item_id not in ch.setdefault('Fought', []):
        ch['Fought'].append(item_id)


def up(ch):
    return ch['Hp']['cur'] > 0 and not ch.get('Dead')


def current(state):
    f = state['Fight']
    return f['Order'][f['Turn'] % len(f['Order'])]


def standing_foes(f):
    return [x for x in f['Foes'] if x['Hp'] > 0 and not x['Status'].get('fled')]


def options(state):
    """[(label, command)] for the party member whose turn it is."""
    f = state['Fight']
    ch = member(state, current(state))
    if ch is None:
        return []
    if not up(ch):
        return [('Roll a death save', 'deathsave')]
    out = []
    atks = rules.attacks(ch)
    foes_up = standing_foes(f)
    compact = len(atks) * len(foes_up) > 9
    if compact:
        # a big fight: your best attack against every foe, your other attacks against the most wounded one
        def avg(a):
            tot = 0.0
            for part in a['Dice'].split('+'):
                if 'd' in part:
                    n, d = part.split('d')
                    tot += int(n or 1) * (int(d) + 1) / 2.0
            return tot
        best = max(range(len(atks)), key=lambda i: avg(atks[i]))
        weakest = min(foes_up, key=lambda x: x['Hp'])
        for x in foes_up:
            a = atks[best]
            out.append(('Attack %s with %s (%s, %d%%)' % (x['Name'], a['Name'], a['Dice'], dice.odds(a['Parts'], x['Ac'])), 'attack %d %s' % (best, x['Id'])))
        for i, a in enumerate(atks):
            if i != best:
                out.append(('Attack %s with %s (%s, %d%%)' % (weakest['Name'], a['Name'], a['Dice'], dice.odds(a['Parts'], weakest['Ac'])), 'attack %d %s' % (i, weakest['Id'])))
    for i, a in enumerate([] if compact else atks):
        for x in standing_foes(f):
            odds = dice.odds(a['Parts'], x['Ac'])
            out.append(('Attack %s with %s (%s, %d%%)' % (x['Name'], a['Name'], a['Dice'], odds), 'attack %d %s' % (i, x['Id'])))
    for p in rules.powers(ch):
        if p['Left'] <= 0:
            continue
        if p.get('Heal'):
            for m in state['Party']:
                if m['Hp']['cur'] < m['Hp']['max']:
                    out.append(('%s on %s (%d left)' % (p['Name'], m['Name'], p['Left']), 'power %s %s' % (p['Name'].replace(' ', '_'), m['Id'])))
        elif p.get('Dice'):
            for x in standing_foes(f):
                if p.get('Save'):                         # the odds on a power's button too (hand-play 12-01: attacks had them, powers did not)
                    dc = 8 + rules.prof(ch['Level']) + rules.amod(ch, p['Abil'])
                    said = '%d%% it fails its save' % (100 - dice.odds([(x['Wis'], 'nerve')], dc))
                else:
                    parts = [(rules.amod(ch, p['Abil']), p['Abil'])] + ([] if p.get('NoProf') else [(rules.prof(ch['Level']), 'proficiency')])
                    said = '%d%%' % dice.odds(parts, x['Ac'])
                out.append(('%s at %s (%s, %s, %d left)' % (p['Name'], x['Name'], p['Dice'], said, p['Left']), 'power %s %s' % (p['Name'].replace(' ', '_'), x['Id'])))
        else:
            out.append(('%s (%d left)' % (p['Name'], p['Left']), 'power %s all' % p['Name'].replace(' ', '_')))
    for it in sorted(k for k, q in ch['Inventory'].items() if q > 0 and (rules.item(k) or {}).get('Kind') == 'heal'):
        if not rules.item(it).get('Charges') or ch.get('Charges', {}).get(it, rules.item(it)['Charges']) > 0:
            for m in state['Party']:
                if m['Hp']['cur'] < m['Hp']['max'] and not m.get('Dead') and not (m['Origin'] == 'machine'):
                    out.append(('Use %s on %s' % (it, m['Name']), 'item %s %s' % (it.replace(' ', '_'), m['Id'])))
    if ch['Role'] == 'warden' and not ch.get('WindUsed'):
        out.append(('Second Wind (heal 1d10 + %d)' % ch['Level'], 'wind'))
    if ch['Role'] == 'speaker' and not f['Talked']:
        out.append(('Talk them down (Persuade vs their nerve)', 'talk'))
    out += tactics.options(state, f, ch, standing_foes(f))          # s21.2: cover, aim, shove, help, overwatch (NetRunner)
    if f['FleeOk']:
        out.append(('Run for it (the party flees: DEX check DC 12)' if not tactics.all_lamed(f) else
                    'Run for it (every foe is lamed: it cannot follow)', 'flee'))
    return out


def _damage(expr, crit):
    if crit:
        expr = '+'.join(p if 'd' not in p else '%dd%s' % (2 * int(p.split('d')[0] or 1), p.split('d')[1]) for p in str(expr).replace('-', '+-').split('+') if p)
    return rules.roll_dice(expr)


def act(state, cmd):
    """Run one command for the member whose turn it is. Returns lines. Advances the turn and runs foes' turns."""
    f = state['Fight']
    ch = member(state, current(state))
    words = cmd.split()
    lines = []
    verb = words[0] if words else ''
    if verb == 'deathsave':
        lines += death_save(state, ch)
    elif verb == 'attack':
        a = dict(rules.attacks(ch)[int(words[1])])
        x = foe(f, words[2])
        if f.get('Murk') and int(a.get('Range') or 5) > 5:
            a['Parts'] = list(a['Parts']) + [(-f['Murk'], 'weather')]
        adv = 1 if (x['Status'].pop('prone', 0) | bool(ch.pop('Helped', None))) else (-1 if ch.get('Frightened') else 0)   # s21.2: prone, helped
        used(ch, a.get('Item'))
        roll, note = rules.d20(adv)
        ok = dice.passed(roll, a['Parts'], x['Ac'])
        lines += dice.check_lines('%s attacks %s with %s' % (ch['Name'], x['Name'], a['Name']), roll, a['Parts'], x['Ac'], against='AC', win='HIT', lose='MISS', note=note)
        if ok:
            mod = rules.amod(ch, a['Abil'])
            dmg, shown = _damage(a['Dice'], roll == 20)
            dmg = max(1, dmg + mod)
            x['Hp'] -= dmg
            lines.append('%s%s damage: %s %s = %d. %s %s.' % ('CRITICAL! ' if roll == 20 else '', a['Name'], shown, rules.sg(mod), dmg, x['Name'],
                                                         'goes down' if x['Hp'] <= 0 else 'has %d of %d HP' % (x['Hp'], x['Max'])))
            if a['Item'] and rules.item(a['Item']).get('Ammo'):
                ch['Inventory']['Ammo'] = max(0, ch['Inventory'].get('Ammo', 0) - 1)
        if a['Item'] and rules.item(a['Item']).get('Charges'):
            left = ch.setdefault('Charges', {}).get(a['Item'], rules.item(a['Item'])['Charges']) - 1
            ch['Charges'][a['Item']] = max(0, left)
            if left <= 0:
                lines.append('The %s whines and goes dark: out of charge. (A power cell recharges it: Ctrl+G after the fight.)' % a['Item'])
    elif verb == 'power':
        name = words[1].replace('_', ' ')
        p = next(q for q in rules.powers(ch) if q['Name'] == name)
        if p.get('Psi'):                                  # paid in psi points, not in uses (Mind-jab)
            ch['Psi'] = max(0, int(ch.get('Psi', 0)) - int(p['Psi']))
        else:
            ch.setdefault('Uses', {})[name] = p['Left'] - 1
        if p.get('Heal'):
            m = member(state, words[2])
            h, shown = rules.roll_dice(p['Heal'])
            h += rules.amod(ch, p['Abil'])
            lines += _heal(m, max(1, h), '%s: %s %s' % (name, shown, rules.sg(rules.amod(ch, p['Abil']))))
        elif p.get('Dice'):
            x = foe(f, words[2])
            if p.get('Save'):
                dc = 8 + rules.prof(ch['Level']) + rules.amod(ch, p['Abil'])
                roll = rng.randint(1, 20)
                saved = dice.passed(roll, [(x['Wis'], 'nerve')], dc)
                lines += dice.check_lines('%s saves against %s' % (x['Name'], name), roll, [(x['Wis'], 'nerve')], dc, win='HALF', lose='FULL')
                dmg, shown = rules.roll_dice(p['Dice'])
                dmg = dmg // 2 if saved else dmg
            else:
                parts = [(rules.amod(ch, p['Abil']), p['Abil'])] + ([] if p.get('NoProf') else [(rules.prof(ch['Level']), 'proficiency')])
                roll, note = rules.d20()
                ok = dice.passed(roll, parts, x['Ac'])
                lines += dice.check_lines('%s: %s at %s' % (ch['Name'], name, x['Name']), roll, parts, x['Ac'], against='AC', win='HIT', lose='MISS', note=note)
                dmg, shown = _damage(p['Dice'], roll == 20) if ok else (0, '')
                if ok and p.get('Jab'):
                    x['Status']['jabbed'] = int(p['Jab'])
                    lines.append('%s reels: -%d on its next attack.' % (x['Name'], int(p['Jab'])))
            if dmg:
                x['Hp'] -= dmg
                lines.append('%s: %s = %d %s damage. %s %s.' % (name, shown, dmg, p.get('Type', ''), x['Name'], 'goes down' if x['Hp'] <= 0 else 'has %d HP' % x['Hp']))
        else:
            dc = 8 + rules.prof(ch['Level']) + rules.amod(ch, p['Abil'])
            for x in standing_foes(f):
                roll = rng.randint(1, 20)
                saved = dice.passed(roll, [(x['Wis'], 'nerve')], dc)
                lines += dice.check_lines('%s resists %s' % (x['Name'], name), roll, [(x['Wis'], 'nerve')], dc, win='RESISTS', lose='AFFECTED')
                if not saved:
                    x['Status']['shaken'] = 1
            lines.append(p.get('Text', ''))
    elif verb == 'item':
        it = words[1].replace('_', ' ')
        m = member(state, words[2])
        h, shown = rules.roll_dice(rules.item(it)['Heal'])
        if rules.item(it).get('Charges'):
            ch.setdefault('Charges', {})[it] = ch['Charges'].get(it, rules.item(it)['Charges']) - 1
        else:
            ch['Inventory'][it] -= 1
            if ch['Inventory'][it] <= 0:
                del ch['Inventory'][it]
        lines += _heal(m, h, '%s: %s' % (it, shown))
    elif verb == 'wind':
        ch['WindUsed'] = True
        h, shown = rules.roll_dice('1d10')
        lines += _heal(ch, h + ch['Level'], 'Second Wind: %s + %d' % (shown, ch['Level']))
    elif verb == 'talk':
        f['Talked'] = True
        lead = max(standing_foes(f), key=lambda x: x['Max'])
        parts = rules.skill_parts(ch, 'Persuade')
        dc = 10 + lead['Wis'] + 2 * len(standing_foes(f)) + rules.difficulty_dc(state)
        roll, note = rules.d20(1 if rules.has_adv(ch, 'Persuade') else 0)
        ok = dice.passed(roll, parts, dc)
        lines += dice.check_lines('%s talks to %s' % (ch['Name'], lead['Name']), roll, parts, dc, note=note)
        if ok:
            f['Status'] = 'talked'
            lines.append('%s lowers %s weapon. "Fine. Walk on." The fight is over.' % (lead['Name'], 'their'))
            return lines
        lines.append('%s laughs. "Nice try."' % lead['Name'])
    elif verb in ('cover', 'aim', 'shove', 'help', 'watch'):       # s21.2 (NetRunner)
        lines += tactics.act(state, ch, words)
    elif verb == 'flee' and tactics.all_lamed(f):
        f['Status'] = 'fled'
        for c in state['Party']:
            c.pop('Cover', None)
        lines.append('Every one of them is lamed. You walk away, and nothing follows.')
        return lines
    elif verb == 'flee':
        for c in state['Party']:
            c.pop('Cover', None)
        worst = min((c for c in state['Party'] if up(c)), key=lambda c: rules.amod(c, 'DEX'))
        ok, l2 = rules.check(state, worst, 'DEX', 12, what='the party runs')
        lines += l2
        if ok:
            f['Status'] = 'fled'
            lines.append('You break away and run until the shouting stops.')
            return lines
        lines.append('%s stumbles; the party is caught.' % worst['Name'])
    lines += _after_party_turn(state)
    return lines


def _heal(m, amount, how):
    if m['Hp']['cur'] <= 0:
        m['DeathSaves'] = {'s': 0, 'f': 0}
    m.pop('Stable', None)                                          # 1.9.66 (GEM-507): healed, so they take their turns again
    before = m['Hp']['cur']
    m['Hp']['cur'] = min(m['Hp']['max'], max(0, m['Hp']['cur']) + int(amount))
    return ['%s = %d. %s HP %d -> %d.' % (how, int(amount), m['Name'], max(0, before), m['Hp']['cur'])]


def death_save(state, ch):
    roll = rng.randint(1, 20)
    adv = rules.has(ch, 'death_adv')
    if adv:
        roll = max(roll, rng.randint(1, 20))
    ds = ch.setdefault('DeathSaves', {'s': 0, 'f': 0})
    if roll == 20:
        ch['Hp']['cur'] = 1
        ch['DeathSaves'] = {'s': 0, 'f': 0}
        return ['[ROLL] %s death save: d20 20 (natural 20). Back up with 1 HP!' % ch['Name']]
    if roll == 1:
        ds['f'] += 2
    elif roll >= 10:
        ds['s'] += 1
    else:
        ds['f'] += 1
    out = ['[ROLL] %s death save: d20 %d%s. %d success, %d failure.' % (ch['Name'], roll, ' (best of two: Twin hearts)' if adv else '', ds['s'], ds['f'])]
    if ds['f'] >= 3:
        ch['Dead'] = True
        out.append('%s is gone.' % ch['Name'])
    elif ds['s'] >= 3:
        ch['Stable'] = True
        out.append('%s is stable, out cold but breathing.' % ch['Name'])
    return out


def over(state):
    f = state['Fight']
    if f['Status'] in ('talked', 'fled'):
        return f['Status']
    if not standing_foes(f):
        return 'won'
    if not any(up(c) for c in state['Party']):
        return 'lost'
    return ''


def _foe_turn(state, x):
    f = state['Fight']
    targets = [c for c in state['Party'] if up(c)]
    if not targets:
        return []
    t = targets[rng.randint(0, len(targets) - 1)]
    used(t, (t.get('Equipped') or {}).get('armor'))
    ac, _ = rules.armor_class(t)
    ac += tactics.foe_ac_bonus(t)                                  # s21.2: in cover
    adv = -1 if x['Status'].pop('shaken', 0) else 0
    roll, note = rules.d20(adv)
    jab = int(x['Status'].pop('jabbed', 0))
    parts = [(x['Atk'], 'attack')] + ([(-jab, 'mind-jab')] if jab else [])
    lines = dice.check_lines('%s attacks %s' % (x['Name'], t['Name']), roll, parts, ac, against='AC', win='HIT', lose='MISS', note=note)
    if dice.passed(roll, parts, ac):
        dmg, shown = _damage(x['Dmg'], roll == 20)
        cut = tactics.foe_damage_cut(x)                            # s21.2: its weapon knocked aside
        if cut:
            dmg, shown = max(0, dmg - cut), '%s -%d bent weapon' % (shown, cut)
        t['Hp']['cur'] -= dmg
        lines.append('%s takes %d (%s). %s' % (t['Name'], dmg, shown, '%s is DOWN.' % t['Name'] if t['Hp']['cur'] <= 0 else 'HP %d of %d.' % (t['Hp']['cur'], t['Hp']['max'])))
        if t['Hp']['cur'] <= 0:
            t['Hp']['cur'] = 0
            t['DeathSaves'] = {'s': 0, 'f': 0}
            t.pop('Stable', None)
        th = next((b['thorns'] for b in rules.bonuses(t) if b.get('thorns')), None)
        if th:
            d2, s2 = rules.roll_dice(th)
            x['Hp'] -= d2
            lines.append('%s is hurt by %s\'s body: %s = %d.' % (x['Name'], t['Name'], s2, d2))
    rc = rules.get('Creatures', x['Cid'])
    if rc.get('Rads'):
        lines += rules.expose(state, t, rc['Rads'])
    return lines


def _after_party_turn(state):
    """Advance past the member who just acted; run foe turns until a party member is up (or the fight ends)."""
    f = state['Fight']
    lines = []
    for _ in range(len(f['Order']) * 3):
        if over(state):
            return lines
        f['Turn'] += 1
        if f['Turn'] % len(f['Order']) == 0:
            f['Round'] += 1
            lines.append('-- Round %d --' % f['Round'])
            for c in state['Party']:
                regen = sum(int(b.get('regen', 0)) for b in rules.bonuses(c))
                if regen and up(c) and c['Hp']['cur'] < c['Hp']['max']:
                    c['Hp']['cur'] = min(c['Hp']['max'], c['Hp']['cur'] + regen)
        who = current(state)
        x = foe(f, who)
        if x is not None:
            if x['Hp'] > 0 and f.get('Watch'):
                lines += tactics.overwatch(state, x)                 # s21.2: a rover's held shot goes first
            if x['Hp'] > 0:
                lines += _foe_turn(state, x)
            continue
        ch = member(state, who)
        if ch is None or ch.get('Dead') or ch.get('Stable'):
            continue
        return lines
    return lines


def start_turns(state):
    """After new_fight: run foes that go before the first party member."""
    f = state['Fight']
    f['Turn'] = -1
    f['Round'] = 0                                # the step to turn 0 makes it round 1 (hand-play 12-01: the first header said "Round 2")
    return _after_party_turn(state)


def bot_command(state):
    """The bot's pick for the member whose turn it is: heal a badly hurt ally, else the best attack on the weakest foe."""
    opts = options(state)
    if not opts:
        return ''
    if opts[0][1] == 'deathsave':
        return 'deathsave'
    hurt = [m for m in state['Party'] if not m.get('Dead') and m['Hp']['cur'] <= m['Hp']['max'] * 0.35]
    for label, cmd in opts:
        if hurt and (cmd.startswith('item') or (cmd.startswith('power') and cmd.split()[-1] in [h['Id'] for h in hurt] and 'Heal' in label)):
            if cmd.split()[-1] in [h['Id'] for h in hurt]:
                return cmd
    me = member(state, current(state))
    if me['Role'] == 'warden' and not me.get('WindUsed') and me['Hp']['cur'] <= me['Hp']['max'] * 0.4:
        return 'wind'
    f = state['Fight']
    weakest = min(standing_foes(f), key=lambda x: x['Hp'])
    best, score = '', -1
    for label, cmd in opts:
        w = cmd.split()
        if w[0] == 'power' and w[-1] == weakest['Id']:
            s = 70
        elif w[0] == 'attack' and w[2] == weakest['Id']:
            s = int(label.rsplit(',', 1)[-1].strip(' %)'))
        else:
            continue
        if s > score:
            best, score = cmd, s
    return best or opts[0][1]


def rewards(state):
    f = state['Fight']
    xp = sum(x['Xp'] for x in f['Foes'] if x['Hp'] <= 0)
    alive = [c for c in state['Party'] if not c.get('Dead') and not c.get('Temp')]   # a story ally (Allies) does not take a share
    each = xp // max(1, len(alive))
    for c in alive:
        c['Xp'] = c.get('Xp', 0) + each
    return xp, each
