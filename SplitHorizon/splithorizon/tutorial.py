"""tutorial.py - the tutorial coach (owner 2026-11-25 14:19). A tip shows once, the first time its moment comes,
while state['Tutor'] is on. The words are data/tutorial.json; the moments are read off the game, never changed."""
import json
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'tutorial.json')


def tips(content):
    if 'Tutorial' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['Tutorial'] = json.load(handle).get('Tips', [])
        except (OSError, ValueError):
            content['Tutorial'] = []
    return content['Tutorial']


def moment(game, when):
    state, run = game['State'], game['Run']
    from . import party                                   # SH2: every role (the role's own moments)
    if when == 'desk':
        return bool(game.get('Desk')) and game['Desk']['Who']['You']
    if when == 'floor':
        return bool(game.get('Fight')) and game['Fight']['Gun']['Id'] == 'you'
    if when == 'crossing':
        return bool(game.get('Ritual')) and game['Ritual']['Who']['You']
    if when == 'van':
        return bool(game.get('Getaway')) and game['Getaway']['Who']['You']
    if when == 'party':
        return run is None and party.primary(state) != 'decker' and not state['Pending'] and not state['PendingEvent']
    bot_run = run is not None and run.get('Status') == 'active' and party.run_is_played_by_bot(state, game['Content'])
    if when == 'botrun':
        return bot_run
    if bot_run:
        return False                                      # a decker's tips are not for you while a bot runs the net
    if when == 'board':
        return run is None and not state['Pending'] and not state['PendingEvent'] and int(state['Runs']) == 0
    if when == 'after':
        return run is None and int(state['Runs']) >= 1 and not state['Pending'] and not state['PendingEvent']
    if when == 'billing':
        return run is None and int(state['Day']) >= 7 and not state['Pending']
    if run is None or run.get('Status') != 'active':
        return False
    from . import run as run_module, system
    live = run['System']
    if when == 'run':
        return True
    if when == 'hunter':
        return bool(run.get('Hunter'))
    if when == 'handshake':
        return run.get('Puzzle') is not None
    if when == 'ice':
        return any(system.node(live, n)['Revealed'] and system.node(live, n).get('Ice') is not None and run_module.ice_active(system.node(live, n)['Ice'])
                   for n in system.neighbors(live, run['Position']) if n in run.get('Scanned', []))
    here = system.node(live, run['Position'])
    if when == 'objective':
        return here['Objective'] and not run.get('ObjectiveDone')
    if when == 'done':
        return bool(run.get('ObjectiveDone'))
    if when == 'trace':
        return int(run['Ticks']) * 2 >= int(run['TraceMax'])
    return False


def coach(game):
    """The next tip whose moment has come, as lines (TUTOR> ...), or []. Marks it seen."""
    state = game['State']
    if not state.get('Tutor'):
        return []
    seen = state.setdefault('TutorSeen', [])
    for tip in tips(game['Content']):
        if tip['Id'] in seen:
            continue
        try:
            due = moment(game, tip['When'])
        except Exception:
            due = False
        if due:
            seen.append(tip['Id'])
            return [''] + ['TUTOR> %s' % line for line in tip['Text']] + ['(tutorial off to stop these; help tutorial for the whole walk-through)']
    return []
