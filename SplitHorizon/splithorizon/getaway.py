"""getaway.py - SH2: the Rigger (owner 2026-11-26 13:36, Every Role Playable; the proposal's fifth role).

The Rigger has two parts on a job:
  THE DRONE PASS (before): a drone flies the building and maps the first nodes of the system from outside, so the
      Decker starts with them scanned (ICE seen, tripwires found). Automatic: scout(state, content, run).
  THE GETAWAY (after the run): three legs of road, a route chosen each leg, each a d20 against the pursuit. The
      pursuit starts from how loud the run was (alarm, a trace) and a missed leg adds to it. At the end: a clean
      getaway cools your heat; a hot one adds heat; a caught van costs heat, the deck and maybe a crew member's day.
The Rigger may be you, or a crew Rigger (Dutch) played by his bot (click his face to drive yourself).
Pure but for the d20s (the game's own stream, like every check)."""
from . import voice
from collections import deque

from . import chrome, crewlife, dice, journal, rng, system
from .tuning import tune

LEGS = tune('Getaway', 'Legs', 3)
ROUTES = (
    {'Id': 'road', 'Label': 'Floor it down the main road', 'Attr': 'REFLEX', 'Dc': tune('Getaway', 'RoadDc', 10), 'Miss': 1,
     'Hit': 'You thread the traffic at ninety and nobody keeps up.', 'Fail': 'A patrol car swings in behind you, lights on.'},
    {'Id': 'alleys', 'Label': 'Cut through the back alleys', 'Attr': 'LOGIC', 'Dc': tune('Getaway', 'AlleysDc', 12), 'Miss': 1,
     'Hit': 'Left, left, under the rail line, out by the noodle stand. Gone.', 'Fail': 'A dead end. You lose a minute backing out.'},
    {'Id': 'decoy', 'Label': 'Send a drone the other way (a decoy)', 'Attr': 'TECH', 'Dc': tune('Getaway', 'DecoyDc', 13), 'Miss': 2,
     'Hit': 'Every camera in the district follows the drone. You drive home slow.', 'Fail': 'They shoot the drone down and look the right way.'},
)


def scout(state, content, run, who):
    """The drone pass: up to four nodes nearest the entry are scanned before the Decker jacks in. Returns lines."""
    live = run['System']
    start = run['Position']
    seen, queue, found = {start}, deque([start]), []
    reach = 4 + max(0, crewlife.bonus(state, content, who['Id'], 'drones'))
    while queue and len(found) < reach:
        here = queue.popleft()
        for near in system.neighbors(live, here):
            if near not in seen:
                seen.add(near)
                queue.append(near)
                found.append(near)
    from . import netdepth
    for node_id in found:
        if node_id not in run['Scanned']:
            run['Scanned'].append(node_id)
        t = netdepth.trap(system.node(live, node_id))
        if t:
            t['Known'] = True
    who_says = 'Your drone' if who['You'] else '%s\'s drone' % who['Name']
    return ['THE DRONE PASS. %s flies the building and reads the wiring through the windows: %s mapped before anyone jacks in.' % (who_says, ', '.join(found) or 'nothing')]


def new_getaway(state, content, run, who):
    pursuit = int(run.get('Alarm', 0)) // 4 + (2 if run.get('Status') == 'traced' else 0)
    return {'Who': {'Id': who['Id'], 'Name': who['Name'], 'You': bool(who['You'])}, 'Run': run, 'Leg': 1, 'Pursuit': pursuit,
            'Start': pursuit, 'Status': 'on'}


def _mods(state, content, gw, route):
    who = gw['Who']
    prof = 2 + (int(state.get('Level', 1)) - 1) // 4
    parts = [(prof, 'driving')]
    if who['You']:
        mod = chrome.attr_mod(state, content, route['Attr'])
        if mod:
            parts.append((mod, route['Attr'].title()))
        hands = crewlife.bonus(state, content, 'you', 'drive')
        if hands:
            parts.append((hands, 'your Reflexes'))
    else:
        hands = crewlife.bonus(state, content, who['Id'], 'drive')
        if hands:
            parts.append((hands, '%s\'s driving' % who['Name']))
    return parts


def routes(state, content, gw):
    out = []
    for r in ROUTES:
        parts = _mods(state, content, gw, r)
        dc = int(r['Dc']) + int(gw['Pursuit'])
        out.append(dict(r, Parts=parts, DcNow=dc, Odds=dice.odds(parts, dc)))
    return out


def options(state, content, gw):
    return [{'Label': '%s (%d%%)' % (r['Label'], r['Odds']), 'Command': 'drive %s' % r['Id'], 'Confirm': ''} for r in routes(state, content, gw)]


def title(gw):
    return 'The getaway. Leg %d of %d%s. %s. Pursuit %d.' % (gw['Leg'], LEGS, ', second try' if gw.get('Retried') == gw['Leg'] else '',
                                                            'You drive' if gw['Who']['You'] else gw['Who']['Name'] + ' drives', int(gw['Pursuit']))


def command(state, content, gw, line):
    words = line.strip().lower().split()
    if words[:1] != ['drive'] or len(words) < 2:
        return ['? in the van: drive road, drive alleys, drive decoy']
    route = next((r for r in routes(state, content, gw) if r['Id'] == words[1]), None)
    if route is None:
        return ['? no such route']
    roll = rng.randint(1, 20)
    who = 'You' if gw['Who']['You'] else gw['Who']['Name']
    lines = dice.check_lines('%s: %s' % (who, route['Label']), roll, route['Parts'], route['DcNow'])
    if dice.passed(roll, route['Parts'], route['DcNow']):
        gw['Pursuit'] = max(0, int(gw['Pursuit']) - 1)
        lines.append(voice.getaway(route['Id'], True, route['Hit']))
    elif _second_try(state, content, gw):                 # the Drone leash (the GetawayRetry hook, N25): this miss does not count
        gw['Retried'] = int(gw['Leg'])                   # the leg being driven again
        lines.append(voice.getaway(route['Id'], False, route['Fail']))
        lines.append('The leash reels the drone back in and it finds you a second line. Leg %d again: the miss does not count.' % int(gw['Leg']))
        return lines
    else:
        gw['Pursuit'] = int(gw['Pursuit']) + int(route['Miss'])
        lines.append(voice.getaway(route['Id'], False, route['Fail']))
    gw['Leg'] = int(gw['Leg']) + 1
    if gw['Leg'] > LEGS:
        gw['Status'] = 'done'
        lines.extend(_end(state, content, gw))
    return lines


def _second_try(state, content, gw):
    if gw.get('Retried'):
        return False
    from . import gear
    return gear.getaway_retries(state, content) > 0


def _end(state, content, gw):
    p = int(gw['Pursuit'])
    if not gw['Who']['You']:                             # a crew Rigger's Mechanic: every two ranks, the van shrugs off a miss
        mech = int((crewlife.sheet(state, content, gw['Who']['Id']).get('Skills') or {}).get('mechanic', 0)) // 2
        p = max(0, p - mech)
    run = gw['Run']
    if p <= 1:
        journal.add_heat(state, tune('Getaway', 'CleanHeat', -1), 'a clean getaway')
        gw['Result'] = 'clean'
        return ['CLEAN GETAWAY. Nobody followed you home. Heat -1.']
    if p <= 3:
        run['HeatAfter'] = int(run.get('HeatAfter', 0)) + tune('Getaway', 'HotHeat', 2)
        gw['Result'] = 'hot'
        return ['HOT GETAWAY. You made it, but they have the van on camera. Heat +2.']
    run['HeatAfter'] = int(run.get('HeatAfter', 0)) + tune('Getaway', 'CaughtHeat', 4)
    run['Integrity'] = max(0, int(run.get('Integrity', 0)) - 1)
    gw['Result'] = 'caught'
    return ['THE VAN IS BOXED IN. You bail out on foot with the deck under your arm. It takes a knock. Heat +4.']


def bot_step(state, content, gw):
    """The Rigger bot: the best odds, the decoy only when it is clearly better (its miss costs double)."""
    best = max(routes(state, content, gw), key=lambda r: r['Odds'] - (12 if r['Miss'] > 1 else 0))
    return 'drive %s' % best['Id']
