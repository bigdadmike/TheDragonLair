"""desk.py - SH2: the Face's part on a crew job, THE DESK (owner 2026-11-26 13:36, Every Role Playable).

A front desk stands between the crew and the terminal. The Face talks: one try a move, each a d20 against the desk's
DC (11, +2 a tier above 1, +1 for every point of suspicion). A miss raises suspicion (a bluff that misses, two); at
three the desk calls it in: the alarm goes up and the crew go in the hard way. A bribe always works, if you can pay.
The Face may be you, or a crew Face (Odile) played by her bot; click her face to talk yourself.
Pure but for the d20: desk.command rolls on the game's stream, like every check."""
from . import voice
from . import chrome, crewlife, dice, journal, rng, story
from .tuning import tune

LIMIT = tune('Desk', 'Limit', 3)            # suspicion at which the desk makes the call
ALARM = tune('Desk', 'Alarm', 3)            # the alarm the call costs the run
CALLED_TRACE = tune('Desk', 'CalledTrace', 0)   # SH-09: trace the call costs the run before the crew is in (0 = off, as before)
BRIBE_TRACE = tune('Desk', 'BribeTrace', 0)     # SH-09: a bribe is a name in the visitors' log: trace before you start (0 = off)
DC_PLUS = tune('Desk', 'DcPlus', 0)             # SH-09: added to the desk's DC (0 = as before). The numbers are Gandor's to rule.


def new_desk(state, content, job, who, run):
    return {'Who': {'Id': who['Id'], 'Name': who['Name'], 'You': bool(who['You']), 'Talk': int(who.get('Talk', 0))},
            'Run': run, 'Job': job, 'Tier': int(job.get('Tier', 1)), 'Suspicion': -1 if run.get('Cased') else 0, 'Tries': 0, 'Status': 'on', 'Log': []}


def _base(state, content, desk):
    who = desk['Who']
    extra = [(crewlife.bonus(state, content, who['Id'], 'talk'), 'your contacts' if who['You'] else '%s\'s contacts' % who['Name'])]   # SH-09 play: was "your's contacts"
    if not who['You']:
        extra.append((int(who.get('Talk', 0)) // 5, who['Name']))
    parts, dc = story.talk_check(state, desk['Tier'], extra)
    return parts, dc + int(desk['Suspicion']) + DC_PLUS


def leverage(state, content, faction):
    """The name of a file of this corp's that someone on the crew has read (read:<id> in the flags), or ''."""
    if not faction:
        return ''
    from . import files
    for record in (files._catalog(content).get('Factions', {}) or {}).get(faction, []):
        if ('read:%s' % record['Id']) in state['Flags']:
            return record.get('Name', record['Id'])
    return ''


def bribe_cost(desk):
    return tune('Desk', 'BribePerTier', 60) * int(desk['Tier'])


def approaches(state, content, desk):
    """[{'Id', 'Label', 'Parts', 'Dc', 'Odds', 'Cost'}] for this try."""
    parts, dc = _base(state, content, desk)
    out = [{'Id': 'charm', 'Label': 'Charm the desk', 'Parts': parts, 'Dc': dc, 'Cost': 0, 'Miss': 1}]
    edge = chrome.attr_mod(state, content, 'EDGE') - chrome.attr_mod(state, content, 'PRESENCE')
    out.append({'Id': 'bluff', 'Label': 'Bluff: you are from IT (Edge; a miss is worse)', 'Parts': parts + ([(edge, 'Edge, not Presence')] if edge else []) + [(1, 'nobody checks IT')],
                'Dc': dc, 'Cost': 0, 'Miss': 2})
    faction = str(desk['Job'].get('Faction', ''))
    standing = int(state.get('Standing', {}).get(faction, 0)) if faction else 0
    name_bonus = max(-3, min(4, standing // 20))
    if faction and name_bonus:
        fname = next((f['Name'] for f in content.get('Factions', []) if str(f['Id']) == faction), faction)
        out.append({'Id': 'name', 'Label': 'Drop a name (your standing with %s)' % fname,
                    'Parts': parts + [(name_bonus, 'standing %+d' % standing)], 'Dc': dc, 'Cost': 0, 'Miss': 1})
    for a in out:
        a['Odds'] = dice.odds(a['Parts'], a['Dc'])
    lever = leverage(state, content, faction)
    if lever:                                           # the proposal's "leverage": what the crew read in their mail
        out.append({'Id': 'leverage', 'Label': 'Use what you read in their mail (%s)' % lever, 'Parts': parts + [(4, 'leverage')], 'Dc': dc, 'Cost': 0, 'Miss': 1,
                    'Odds': dice.odds(parts + [(4, 'leverage')], dc)})
    if int(state['Credits']) >= bribe_cost(desk):
        out.append({'Id': 'bribe', 'Label': 'Slide %d cr across the desk%s' % (bribe_cost(desk), ' (your name goes in the log: trace +%d)' % BRIBE_TRACE if BRIBE_TRACE else ''),
                    'Parts': [], 'Dc': 0, 'Cost': bribe_cost(desk), 'Odds': 100, 'Miss': 0})
    return out


def options(state, content, desk):
    """[{'Label', 'Command', 'Confirm'}] for YOUR MOVE."""
    out = [{'Label': '%s (%d%%)' % (a['Label'], a['Odds']) if a['Id'] != 'bribe' else a['Label'], 'Command': 'talk %s' % a['Id'], 'Confirm': ''}
           for a in approaches(state, content, desk)]
    cost = 'alarm +%d' % ALARM + (', trace +%d' % CALLED_TRACE if CALLED_TRACE else '')
    out.append({'Label': 'Walk past the desk (they call it in: %s)' % cost, 'Command': 'walk',
                'Confirm': 'The desk will call it in: %s. Walk past?' % cost})
    return out


def title(desk):
    return 'The desk. %s. Suspicion %d of %d.' % ('You talk' if desk['Who']['You'] else desk['Who']['Name'] + ' talks', max(0, int(desk['Suspicion'])), LIMIT) + \
        (' (You cased it: they like you.)' if int(desk['Suspicion']) < 0 else '')


def command(state, content, desk, line):
    """One try at the desk. Returns lines; desk['Status'] becomes 'through' or 'called' when it is over."""
    words = line.strip().lower().split()
    verb = words[0] if words else ''
    who = 'You' if desk['Who']['You'] else desk['Who']['Name']
    if verb == 'walk':
        desk['Status'] = 'called'
        return ['%s walk%s past the desk. Behind you, a phone comes off its hook.' % (who, '' if desk['Who']['You'] else 's')]
    if verb != 'talk' or len(words) < 2:
        return ['? at the desk: talk charm, talk bluff, talk name, talk bribe, or walk']
    choice = next((a for a in approaches(state, content, desk) if a['Id'] == words[1]), None)
    if choice is None:
        return ['! that will not work here']
    desk['Tries'] = int(desk['Tries']) + 1
    if choice['Id'] == 'bribe':
        journal.add_credits(state, -choice['Cost'], 'job', 'a bribe at the front desk')
        desk['Status'] = 'through'
        desk['Bribed'] = True
        return ['%s slide%s %d cr across the desk. The desk finds your name on the list.' % (who, '' if desk['Who']['You'] else 's', choice['Cost'])]
    roll = rng.randint(1, 20)
    lines = dice.check_lines('%s: %s' % (who, choice['Label'].split(' (')[0]), roll, choice['Parts'], choice['Dc'])
    if dice.passed(roll, choice['Parts'], choice['Dc']):
        desk['Status'] = 'through'
        return lines + [voice.desk('through', 'The desk waves the crew through. Nobody writes anything down.')]
    desk['Suspicion'] = int(desk['Suspicion']) + int(choice['Miss'])
    if desk['Suspicion'] >= LIMIT:
        desk['Status'] = 'called'
        return lines + [voice.desk('called', 'The desk stops smiling and picks up the phone.')]
    return lines + [voice.desk('not_buying', 'The desk is not buying it. Suspicion {s} of {limit}.', s=desk['Suspicion'], limit=LIMIT)]


def bot_step(state, content, desk):
    """The Face bot: the best odds; a bribe when the odds are poor and it can pay; walks at the last point of suspicion
    only if nothing is better than a coin toss."""
    ways = approaches(state, content, desk)
    talk = [a for a in ways if a['Id'] != 'bribe']
    best = max(talk, key=lambda a: (a['Odds'] - (10 if a['Miss'] > 1 and desk['Suspicion'] + 2 >= LIMIT else 0)))
    if best['Odds'] < 50 and any(a['Id'] == 'bribe' for a in ways):
        return 'talk bribe'
    return 'talk %s' % best['Id']
