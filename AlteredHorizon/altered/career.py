"""career.py - the house rule for every game (owner 17:02): a friendly welcome, then difficulty (story / in the thick
of it / master), then "roll your own dice or not", then an engaged character creation where every step is a choice
with a reason. d20 throughout (owner 16:09). Our own words; no other game's terms."""
import random
from . import dice, skills

# words: Shakespeare, words-AH1.md (12-07)
STYLES = {'story': ('Story', 2, 'For the tale. Your checks get +2, and when you miss, the city looks the other way. Once.'),
          'thick': ('In the thick of it', 0, 'The city as it is. Fair odds, real costs, every roll shown.'),
          'master': ('Master', 0, 'The city as it thinks it is. Harder foes, no second chances, one save. You asked.')}
DICE = {'game': 'The game rolls, and shows you every die.', 'mine': 'My dice, my hand. I roll at the table and type what came up.'}
ABILITIES = ['Grit', 'Reflex', 'Wits', 'Nerve', 'Charm', 'Tech']
ROOTS = {'street': ('Raised on the street', {'Reflex': 2, 'Nerve': 1}, 'You know every alley, who owns it, and which ones to run down when it stops being true.'),
         'tower': ('Raised in a tower', {'Charm': 2, 'Wits': 1}, 'You grew up above the rain. You know the people who own the alleys, and what they are afraid of.'),
         'yard': ('Raised in the yards', {'Grit': 2, 'Tech': 1}, 'Cranes, hulls and second-hand everything. You can fix a thing twice, and once more if nobody is looking.'),
         'clinic': ('Raised in a free clinic', {'Wits': 2, 'Nerve': 1}, 'You grew up handing bandages to tired people. You have seen what the city does, and to whom.')}
EDGES = {'runner': ('Runner', 'Reflex', 'Fast in, fast out, and gone before the door finishes closing. +2 to get away.'),
         'fixer': ('Fixer', 'Charm', 'Everyone owes you a little, and you never call it all in at once. +2 to deals.'),
         'splicer': ('Splicer', 'Tech', 'Locks, nets and vending machines open for you out of something like respect. +2 to break in.'),
         'medic': ('Street medic', 'Wits', 'You keep people alive in stairwells, on credit. +2 to mend, and your own hurts cost half.'),
         'enforcer': ('Enforcer', 'Grit', 'You stand in the door. Most arguments end there. +2 to hold it.')}
STEPS = ['welcome', 'style', 'dice', 'name', 'root', 'roll', 'edge', 'skill', 'done']

WELCOME = ['ALTERED HORIZON', '',
           'It is raining, and the rain is warm, and every sign on the street is trying to sell you to yourself.',
           'Nobody here knows your name yet. That is the last free thing you will get.',
           'Three quick questions first. Then we make the person who walks into this city, one choice at a time.',
           'Every choice says what it does. The city hides plenty. This screen never will.']


def new(seed=None):
    return {'Step': 'welcome', 'Seed': seed if seed is not None else random.randrange(10 ** 9), 'Style': None,
            'Dice': None, 'Name': '', 'Root': None, 'Edge': None, 'Scores': {}, 'Log': [], 'Look': None, 'Portrait': ''}


def ability_rolls(seed):
    """4d6, drop the lowest, six times - shown, so the player sees where each number came from."""
    r = random.Random('abil|%s' % seed)
    out = []
    for _ in ABILITIES:
        d = sorted(r.randint(1, 6) for _ in range(4))
        out.append((sum(d[1:]), d))
    return out


def own_numbers(c):
    """True while a player who rolls their own dice still has numbers to roll (0.1.16: the game used to roll these six for them)."""
    return c['Step'] == 'roll' and c['Dice'] == 'mine' and len(c.get('Rolled', [])) < len(ABILITIES)


def four_dice(typed):
    """What a player typed for one number, as (total, the dice): four dice (2 5 5 3, or 2553), of which the lowest is dropped, or the
    total of the best three (14). None when it can be neither."""
    typed = str(typed).replace(',', ' ').strip()
    if not typed.replace(' ', '').isdecimal():
        return None
    d = [int(x) for x in typed.split()] if ' ' in typed else [int(x) for x in typed] if len(typed) == 4 else []
    if d:
        return (sum(sorted(d)[1:]), sorted(d)) if len(d) == 4 and all(1 <= x <= 6 for x in d) else None
    return (int(typed), []) if len(typed) <= 2 and 3 <= int(typed) <= 18 else None


def six_numbers(c):
    """[(total, dice)]: hers where she rolled them, the game's where it did."""
    return list(c.get('Rolled', [])) + ability_rolls(c['Seed'])[len(c.get('Rolled', [])):]


def mod(score):
    return (score - 10) // 2


def prompt(c):
    s = c['Step']
    if s == 'welcome':
        return WELCOME, [('Begin', 'go')]
    if s == 'style':
        return ['How do you want the city to treat you?'], [('%s - %s' % (v[0], v[2]), k) for k, v in STYLES.items()]
    if s == 'dice':
        return ['Who rolls the dice?'], [(v, k) for k, v in DICE.items()]
    if s == 'name':
        return ['What do they call you down here? Not your name. What they call you. (type it)'], []
    if s == 'root':
        return ['Where were you raised? It shapes what you are good at.'], [
            ('%s (%s) - %s' % (v[0], ', '.join('+%d %s' % (n, a) for a, n in v[1].items()), v[2]), k) for k, v in ROOTS.items()]
    if s == 'roll':
        got = c.get('Rolled', [])
        if own_numbers(c):
            return ['Roll four d6 for %s, number %d of six.' % (ABILITIES[len(got)], len(got) + 1),
                    'Type the four dice (2 5 5 3). Or drop the lowest yourself and type the total of the other three (13).'] + [
                    '  %s %d%s' % (a, t, '  from %s' % ', '.join(map(str, d)) if d else '') for a, (t, d) in zip(ABILITIES, got)], []
        lines = ['Your six numbers (4d6, the lowest die dropped):'] + ['  %s %d, %s' % (a, t, 'from %s' % ', '.join(map(str, d)) if d else 'as you rolled it') for a, (t, d) in zip(ABILITIES, six_numbers(c))]
        return lines + ['Your raising adds to them.'], [('Keep them', 'keep')] + (
            [('Type them again', 'again')] if c['Dice'] == 'mine' else [])
    if s == 'edge':
        return ['What do you do for money?'], [('%s - %s' % (v[0], v[2]), k) for k, v in EDGES.items()]
    if s == 'skill':                                     # 0.1.18 (Gandor 2026-12-23): two of the eighteen, and the city teaches the rest
        known = c.get('Known', [])
        return ['What are you already good at? Choose %s. Each starts you at +1, and the rest you learn by doing.' % ('two' if not known else 'one more')], [
            ('%s (%s) - %s%s' % (k['Name'], k['Ability'], k['What'], ('. ' + k['Note']) if k.get('Note') else ''), k['Id'])
            for k in skills.data()['Skills'] if k['Id'] not in known]
    return sheet(c), []


def answer(c, value):
    s = c['Step']
    if s == 'welcome':
        c['Step'] = 'style'
    elif s == 'style' and value in STYLES:
        c['Style'] = value; c['Step'] = 'dice'
    elif s == 'dice' and value in DICE:
        c['Dice'] = value; c['Step'] = 'name'
    elif s == 'name' and str(value).strip():
        c['Name'] = str(value).strip()[:24]; c['Step'] = 'root'
    elif s == 'root' and value in ROOTS:
        c['Root'] = value; c['Step'] = 'roll'
    elif s == 'roll' and value == 'again':
        c['Rolled'] = []
    elif own_numbers(c) and value != 'keep':
        one = four_dice(value) if str(value).strip() else ability_rolls(c['Seed'])[len(c.get('Rolled', []))]      # nothing typed: the game rolls this one
        if one is None:
            return False
        c['Rolled'] = c.get('Rolled', []) + [one]
    elif s == 'roll':
        sc = {a: t for a, (t, _) in zip(ABILITIES, six_numbers(c))}
        c.pop('Rolled', None)
        for a, n in ROOTS[c['Root']][1].items():
            sc[a] += n
        c['Scores'] = sc; c['Step'] = 'edge'
    elif s == 'edge' and value in EDGES:
        c['Edge'] = value; c['Step'] = 'skill'
    elif s == 'skill' and value in [v for _, v in prompt(c)[1]]:
        c['Known'] = c.get('Known', []) + [value]
        if len(c['Known']) == skills.data()['Start']:
            c['Step'] = 'done'
    else:
        return False
    return True


def check_parts(c, ability, edge_bonus=False):
    parts = [(mod(c['Scores'][ability]), ability)]
    if STYLES[c['Style']][1]:
        parts.append((STYLES[c['Style']][1], 'story setting'))
    if edge_bonus and EDGES[c['Edge']][1] == ability:
        parts.append((2, EDGES[c['Edge']][0]))
    return parts


def sheet(c):
    out = ['%s - %s, %s' % (c['Name'], EDGES[c['Edge']][0], ROOTS[c['Root']][0].lower()),
           'Play: %s. Dice: %s' % (STYLES[c['Style']][0], DICE[c['Dice']])]
    out += ['  %-6s %2d (%+d)' % (a, c['Scores'][a], mod(c['Scores'][a])) for a in ABILITIES]
    if c.get('Known'):
        out.append('Good at: %s' % ', '.join(k['Name'] for k in skills.data()['Skills'] if k['Id'] in c['Known']))
    return out


# ---- the road, and the sheet as you choose (Doc 18:00, owner approved 17:56: the same three as the Ninth Lamp) ----
ROAD = [('welcome', 'Welcome'), ('style', 'The city'), ('dice', 'The dice'), ('name', 'A name'), ('root', 'Raised'),
        ('roll', 'Numbers'), ('edge', 'Work'), ('skill', 'Skills'), ('look', 'The look'), ('done', 'The train')]


def step_bar(c):
    """[(name, 'done' | 'on' | 'todo')] for the bar along the top: the whole road of making a person, and where you are."""
    keys = [k for k, _ in ROAD]
    at = keys.index(c['Step']) if c['Step'] in keys else 0
    return [(n, 'done' if i < at else ('on' if i == at else 'todo')) for i, (_, n) in enumerate(ROAD)]


def still_to_choose(c):
    """The steps not yet taken, by name (the look counts until she steps off the train)."""
    return [n for n, state in step_bar(c) if state != 'done' and n not in ('Welcome', 'The train')]


def sheet_so_far(c):
    """The sheet as it stands: only what has been chosen, and what each choice did. Nothing is shown before its step."""
    out = []
    if c.get('Name'):
        out.append('They call you %s.' % c['Name'])
    if c.get('Style'):
        n = STYLES[c['Style']][1]
        out.append('The city: %s%s.' % (STYLES[c['Style']][0], (', every check %+d' % n) if n else ''))
    if c.get('Dice'):
        out.append('The dice: %s.' % ('the game rolls' if c['Dice'] == 'game' else 'your own, at the table'))
    if c.get('Root'):
        out.append('%s: %s.' % (ROOTS[c['Root']][0], ', '.join('%+d %s' % (n, a) for a, n in ROOTS[c['Root']][1].items())))
    if c.get('Scores'):
        sc = c['Scores']
        out.append('  '.join('%s %d (%+d)' % (a, sc[a], mod(sc[a])) for a in ABILITIES[:3]))
        out.append('  '.join('%s %d (%+d)' % (a, sc[a], mod(sc[a])) for a in ABILITIES[3:]))
        top = sorted(ABILITIES, key=lambda a: -sc[a])[:2]
        out.append('Best at %s and %s.' % (top[0], top[1]))
    if c.get('Edge'):
        e = EDGES[c['Edge']]
        out.append('Work: %s, +2 on %s when the work calls for it.' % (e[0], e[1]))
    if c.get('Known'):
        out.append('Already good at: %s.' % ', '.join('%s (+1 to %s)' % (k['Name'], k['What'][0].lower() + k['What'][1:]) for i in c['Known'] for k in skills.data()['Skills'] if k['Id'] == i))
    left = still_to_choose(c)
    if left and c['Step'] != 'welcome':
        out.append('Still to choose: %s.' % ', '.join(x[0].lower() + x[1:] for x in left))
    return out


def a_job(c):
    """'a runner', 'an enforcer': the work, with its article."""
    w = EDGES[c['Edge']][0].lower()
    return ('an ' if w[0] in 'aeiou' else 'a ') + w


def last_line(c):
    """Shakespeare's one-liner at the end of creation."""
    return '%s. %s, working as %s. The city has not noticed you yet. Enjoy it.' % (c['Name'], ROOTS[c['Root']][0], a_job(c))
