"""chronos.py - Chronos, the city's clock (owner 2026-11-25 15:09: a bot that runs time and events in the background).
While you are on the board the city's hours pass on their own (the window calls advance() every so many real
seconds; View > Chronos sets the pace or pauses it). As the hours pass, the day's texts arrive when their hour comes,
and past midnight the next day starts - bills, papers, the market, the crew - whether you are ready or not.
Not during a run, a fight, or a choice that waits: Chronos is patient with those."""
from . import pulse


def can_run(game):
    state = game['State']
    return game['Run'] is None and not game.get('Fight') and not game.get('Desk') and not game.get('Getaway') and not game.get('Ritual') and not state['Pending'] and not state['PendingEvent'] and not game.get('Quit')


def advance(game, hours=1):
    """The city's clock moves on. Returns lines (only when the day turns, or texts arrive)."""
    if not can_run(game):
        return []
    state, content = game['State'], game['Content']
    lines = []
    for _ in range(int(hours)):
        state['Hour'] = pulse.hour(state) + 1
        arrived = pulse.deliver(state)
        if arrived:
            lines.append('(%s: %d new text%s)' % (pulse.clock(state), arrived, '' if arrived == 1 else 's'))
        end = int((pulse.rules(content).get('Hours') or {}).get('End', 24))
        if pulse.hour(state) >= end:
            from . import world, console
            lines.append('Midnight. The city does not wait for you.')
            lines.extend(world.new_day(state, content))
            lines.extend(console.story_update(game))
            break
    return lines
