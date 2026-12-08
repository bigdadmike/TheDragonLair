"""fight.py - the Gun's tactical floor (the graphics push, owner 2026-11-25 12:49 "all plz"; the roadmap's phase 3).

When a job has a guard in the way and a Gun rides with you, "let <gun> deal with the guard" opens a short fight on the
floor before you jack in: a grid, cover, action points and turns, Wasteland and Fallout style. The run waits, built
and paused, until the fight ends:
  - every guard down: you jack in clean;
  - the Gun goes down: he spends days in the clinic, and you jack in with the alarm already up;
  - you pull him out: the same as going in anyway.
Shots are rolled on the game's random stream (a fight is a choice the player made, like a breaker's roll).
All numbers are in data/crew.json Fight. Plain Python, no tkinter.
"""
import zlib

from . import dice, rng

COLS, ROWS = 12, 5


def rules(content):
    return (content.get('Crew') or {}).get('Fight') or {}


def new_fight(state, content, job, gun, run, guards_count=None, where='floor'):
    """The floor: the Gun at the left, guards at the right, cover where a hash of seed, job and day puts it."""
    r = rules(content)
    seed = zlib.crc32(('%s:%s:%s:%s' % (state['Rng']['Seed'], job.get('Id', job.get('Name', '')), state['Day'], where)).encode('utf-8'))
    guards = []
    count = int(guards_count) if guards_count is not None else int(r.get('Guards', 2)) + max(0, int(job.get('Tier', 1)) - 2)
    for i in range(count):
        guards.append({'Id': 'G%d' % (i + 1), 'X': COLS - 2 - (i % 2), 'Y': (1 + 2 * i) % ROWS, 'Hp': int(r.get('GuardHp', 4))})
    cover = set()
    for k in range(int(r.get('Cover', 6))):
        cell = ((seed >> (k * 3)) % (COLS - 5)) + 2, (seed >> (k * 5 + 1)) % ROWS
        cover.add(cell)
    cover = sorted(c for c in cover if all((c[0], c[1]) != (g['X'], g['Y']) for g in guards))
    from . import crewlife
    hp = int(r.get('GunHp', 10)) + crewlife.bonus(state, content, gun['Id'], 'hp')
    return {'Gun': {'Id': gun['Id'], 'Name': gun['Name'], 'X': 0, 'Y': ROWS // 2, 'Hp': hp, 'HpMax': hp,
                    'Skill': crewlife.bonus(state, content, gun['Id'], 'hit'), 'Armour': crewlife.bonus(state, content, gun['Id'], 'guard')},
            'Guards': guards, 'Cover': [list(c) for c in cover], 'Ap': int(r.get('Ap', 4)), 'Turn': 1, 'Run': run, 'Job': job,
            'Status': 'on', 'Log': [], 'Rules': r, 'Where': where}


def in_cover(fight, x, y):
    return [x, y] in fight['Cover']


def attack(fight, guard):
    """The Gun's shot, d20 (owner 00:22): d20 + 6 (his base) - 1 a square past 3 + his Firearms, gear and Reflex,
    against the guard's AC 11 (+5 in cover). Returns (parts, ac). Same odds as the old 80% at close range."""
    r, gun = fight['Rules'], fight['Gun']
    distance = abs(gun['X'] - guard['X']) + abs(gun['Y'] - guard['Y'])
    parts = [((int(r.get('Base', 80)) - 50) // 5 - 2, 'base'), (-(int(r.get('Range', 5)) // 5) * max(0, distance - 3), 'range %d squares' % distance)]   # -2: his Reflex is counted on its own
    if int(gun.get('Skill', 0)):
        parts.append((int(gun['Skill']), '%s\'s Firearms, gear and Reflex' % gun['Name']))
    ac = 11 + (int(r.get('CoverCut', 25)) // 5 if in_cover(fight, guard['X'], guard['Y']) else 0)
    return [p for p in parts if int(p[0])], ac


def guard_attack(fight):
    """A guard's shot: d20 + (GuardBase - 50) / 5 against the Gun's AC 11 (+5 in cover, + his Tactics and armour)."""
    r, gun = fight['Rules'], fight['Gun']
    parts = [((int(r.get('GuardBase', 45)) - 50) // 5, 'guard')]
    ac = 11 + (int(r.get('CoverCut', 25)) // 5 if in_cover(fight, gun['X'], gun['Y']) else 0) - int(gun.get('Armour', 0))
    return [p for p in parts if int(p[0])], ac


def hit_chance(fight, guard):
    """Percent the Gun hits a guard (the d20 shot's odds)."""
    parts, ac = attack(fight, guard)
    return dice.odds(parts, ac)


def standing(fight):
    return [g for g in fight['Guards'] if g['Hp'] > 0]


def options(fight):
    """[{'Label', 'Command', 'Confirm'}] for the Gun's turn."""
    out = []
    gun, r = fight['Gun'], fight['Rules']
    if fight['Ap'] >= int(r.get('FireAp', 2)):
        for g in standing(fight):
            out.append({'Label': 'Fire at %s (%d AP, %d%% to hit)' % (g['Id'], int(r.get('FireAp', 2)), hit_chance(fight, g)), 'Command': 'fire %s' % g['Id'], 'Confirm': ''})
    if fight['Ap'] >= int(r.get('MoveAp', 1)):
        near = sorted((abs(c[0] - gun['X']) + abs(c[1] - gun['Y']), c) for c in fight['Cover'] if [gun['X'], gun['Y']] != c)
        for dist, c in near[:2]:
            cost = max(1, dist - 1) * int(r.get('MoveAp', 1))      # SH2-28 (acting Gandor 12-02): a square a point, the dive free
            if cost <= fight['Ap'] and not any(g['X'] == c[0] and g['Y'] == c[1] for g in standing(fight)):
                out.append({'Label': 'Move to the cover at %s (%d AP)' % (_cell(c), cost), 'Command': 'move %d %d' % (c[0], c[1]), 'Confirm': ''})
        ahead = [gun['X'] + 1, gun['Y']]
        if ahead[0] < COLS and not any(g['X'] == ahead[0] and g['Y'] == ahead[1] for g in standing(fight)):
            out.append({'Label': 'Advance one square (%d AP)' % int(r.get('MoveAp', 1)), 'Command': 'move %d %d' % tuple(ahead), 'Confirm': ''})
    out.append({'Label': 'End the turn (the guards shoot back)', 'Command': 'end', 'Confirm': ''})
    if fight.get('Where') == 'exit':                     # SH2: the way out after the run
        out.append({'Label': 'Run for the back door (heat +3)', 'Command': 'withdraw', 'Confirm': 'Everyone on the block will see you go. Run for it?'})
        return out
    if fight.get('Where') == 'stairs':                   # SH2: the stairwell mid-run
        out.append({'Label': 'Fall back from the stairs (they reach the door and pull the cable)', 'Command': 'withdraw',
                    'Confirm': 'They will come in and pull the cable: the run ends. Fall back?'})
        return out
    out.append({'Label': 'Pull back and let your decker go in anyway' if gun['Id'] == 'you' else 'Pull %s out and go in anyway' % gun['Name'], 'Command': 'withdraw',
                'Confirm': 'The guard is still there: the alarm goes up when you jack in.'})
    return out


def _cell(c):
    return '%s%d' % ('ABCDEFGHIJKL'[c[0]], c[1] + 1)


def command(fight, line):
    """One move on the floor. Returns the lines. fight['Status'] becomes 'won', 'down' or 'out' when it is over."""
    words = line.strip().lower().split()
    verb = words[0] if words else ''
    r, gun = fight['Rules'], fight['Gun']
    lines = []
    if verb == 'fire' and len(words) > 1:
        guard = next((g for g in standing(fight) if g['Id'].lower() == words[1]), None)
        if guard is None or fight['Ap'] < int(r.get('FireAp', 2)):
            return ['! no shot: %s' % ('not enough AP' if guard else 'no such guard standing')]
        fight['Ap'] -= int(r.get('FireAp', 2))
        parts, ac = attack(fight, guard)
        roll = rng.randint(1, 20)                           # the d20 (owner 00:22)
        lines += dice.check_lines('%s fires at %s' % (gun['Name'], guard['Id']), roll, parts, ac, 'AC', 'HIT', 'MISS')
        if dice.passed(roll, parts, ac):
            guard['Hp'] -= int(r.get('GunDamage', 3))
            lines.append('%s fires at %s: hit (d20 %d, %d against AC %d).%s' % (gun['Name'], guard['Id'], roll, dice.total(roll, parts), ac,
                                                                              ' %s is down.' % guard['Id'] if guard['Hp'] <= 0 else ''))
        else:
            lines.append('%s fires at %s: miss (d20 %d, %d against AC %d).' % (gun['Name'], guard['Id'], roll, dice.total(roll, parts), ac))
        if not standing(fight):
            fight['Status'] = 'won'
            lines.append('The floor is quiet. Nobody is calling anyone.')
            return lines
    elif verb == 'move' and len(words) == 3 and words[1].isdigit() and words[2].isdigit():
        x, y = int(words[1]), int(words[2])
        offered = [o['Command'] for o in options(fight)]
        if 'move %d %d' % (x, y) not in offered:
            return ['! %s cannot get there this turn.' % gun['Name']]
        dist = abs(x - gun['X']) + abs(y - gun['Y'])
        fight['Ap'] -= 1 if [x, y] == [gun['X'] + 1, gun['Y']] and not in_cover(fight, x, y) else max(1, dist - 1) * int(fight['Rules'].get('MoveAp', 1))
        gun['X'], gun['Y'] = x, y
        lines.append('%s moves to %s%s.' % (gun['Name'], _cell([x, y]), ', behind cover' if in_cover(fight, x, y) else ''))
    elif verb == 'end':
        lines.extend(_guards_turn(fight))
    elif verb == 'withdraw':
        fight['Status'] = 'out'
        lines.append('%s backs out the way he came. The guard is still on the door.' % gun['Name'])
        return lines
    else:
        return ['? on the floor: fire <guard>, move <x> <y>, end, withdraw']
    if fight['Ap'] <= 0 and fight['Status'] == 'on':
        lines.append('Out of AP: the turn is over, and the guards shoot back.')   # SH2-23 (Doc's play as a Gun: I pressed
        lines.extend(_guards_turn(fight))                                          # End after this and lost a turn)
    return lines


def _guards_turn(fight):
    r, gun = fight['Rules'], fight['Gun']
    lines = []
    for g in standing(fight):
        parts, ac = guard_attack(fight)
        roll = rng.randint(1, 20)
        lines += dice.check_lines('%s shoots at %s' % (g['Id'], gun['Name']), roll, parts, ac, 'AC', 'HIT', 'MISS',
                                  note=' (%s%s)' % ('in cover' if in_cover(fight, gun['X'], gun['Y']) else 'in the open',
                                                    ', armour %+d' % -int(gun['Armour']) if int(gun.get('Armour', 0)) else ''))
        if dice.passed(roll, parts, ac):
            gun['Hp'] -= int(r.get('GuardDamage', 2))
            lines.append('%s shoots back: hit. %s is at %d of %d.' % (g['Id'], gun['Name'], max(0, gun['Hp']), gun['HpMax']))
        else:
            lines.append('%s shoots back: miss.' % g['Id'])
        if gun['Hp'] <= 0:
            fight['Status'] = 'down'
            lines.append('%s goes down. Someone has called it in.' % gun['Name'])
            return lines
    fight['Turn'] += 1
    fight['Ap'] = int(r.get('Ap', 4))
    lines.append('Turn %d. %s has %d AP.' % (fight['Turn'], gun['Name'], fight['Ap']))
    return lines
