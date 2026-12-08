"""hunter.py - ICE that hunts you (the diehard pass, 2026-11-25). Once the alarm gets loud enough, something comes in
behind you at the entry and walks the links toward wherever you are, one node every few ticks. If it reaches your
node it takes a bite of the deck and calls it in, then drops back to the entry and starts again. You can keep moving,
jack out, or have your mage ward it (a ward holds it in place for a while).

It moves on the trace clock, never on the random stream. Numbers in data/crew.json Hunter. Plain Python.
"""
from . import system


def rules(content):
    return (content.get('Crew') or {}).get('Hunter') or {}


def path(live, start, goal):
    """The shortest way along the links from start to goal, as node ids after start. [] when already there."""
    back, queue = {start: None}, [start]
    for here in queue:
        if here == goal:
            break
        for near in system.neighbors(live, here):
            if near not in back:
                back[near] = here
                queue.append(near)
    if goal not in back:
        return []
    out, at = [], goal
    while at != start:
        out.append(at)
        at = back[at]
    return list(reversed(out))


def step(state, content, run, moving=False):
    """After every move in a run: maybe the hunter comes in, then it walks as far as the clock lets it. Returns lines.

    moving: you just changed nodes. Then the hunter takes at most ONE link, however many ticks the move cost, and the
    rest of its clock is let go (Kevin, 2026-11-25 17:09: a 4-tick move let it take two links and catch him as he
    arrived, from a node away). Standing still (breaking ICE, copying, waiting) it keeps its full pace. So the rule a
    player can learn: on the move you are as fast as it is; stop to work and it closes in."""
    r = rules(content)
    if not r or run['Status'] != 'active' or int(state['Act']) < int(r.get('Act', 99)):
        return []
    live, lines = run['System'], []
    hunt = run.get('Hunter')
    if hunt is None:
        if int(run['Alarm']) < int(r.get('Alarm', 5)):
            return []
        hunt = run['Hunter'] = {'At': live['Entry'], 'Next': int(run['Ticks']) + int(r.get('Every', 3)), 'Bites': 0}
        lines.append(r.get('Comes', 'Something has come in behind you at %s.') % live['Entry'])
        held = int(run.get('WardHold', 0))
        if held > 0:                       # the crossing's ward, anchored before anything hunted (N30; Dexter 12-02 10:16)
            hunt['Next'] = int(hunt['Next']) + held
            run['WardHold'], run['WardSpent'] = 0, held
            lines.append(r.get('Warded', 'It finds the ward first. It is held there %d ticks.') % held)
    every = int(r.get('Every', 3)) + int((run.get('Mods') or {}).get('Quick', 0))     # Reflex: it is a step slower to catch you
    steps = 0
    while run['Status'] == 'active' and int(run['Ticks']) >= int(hunt['Next']):
        if moving and steps >= 1:
            hunt['Next'] = int(run['Ticks']) + every               # on the move: one link, then its clock starts again
            break
        steps += 1
        hunt['Next'] = int(hunt['Next']) + every
        if hunt['At'] != run['Position']:
            ahead = path(live, hunt['At'], run['Position'])
            if ahead:
                hunt['At'] = ahead[0]
                if hunt['At'] != run['Position']:
                    lines.append(r.get('Moves', 'The hunter moves to %s. %d link(s) behind you.') % (hunt['At'], len(ahead) - 1))
        if hunt['At'] == run['Position']:
            hunt['Bites'] += 1
            run['Ticks'] = min(int(run['TraceMax']), int(run['Ticks']) + int(r.get('Trace', 5)))
            run['Integrity'] = max(0, int(run['Integrity']) - int(r.get('Bite', 2)))
            lines.append(r.get('Finds', 'The hunter finds you.'))
            if int(run['Ticks']) >= int(run['TraceMax']):
                lines.append('  Its call puts the trace at %d of %d.' % (int(run['Ticks']), int(run['TraceMax'])))
            hunt['At'] = live['Entry']
            hunt['Next'] = int(run['Ticks']) + every * 2
            if run['Integrity'] <= 0:
                run['Status'] = 'deckfail'
                lines.append('DECK FAILURE. Connection dropped.')
            elif run['Ticks'] >= run['TraceMax']:
                run['Status'] = 'traced'
                lines.append('TRACE COMPLETE. Connection identified.')
            break
    return lines


def threat(content, run, destination, cost):
    """Would the hunter be on you after a move to destination costing cost ticks? (the warning on the move button)"""
    hunt = run.get('Hunter')
    if not hunt or run['Status'] != 'active':
        return False
    if int(run['Ticks']) + int(cost) < int(hunt['Next']):
        return False                                   # it does not move (or bite) before you arrive
    if hunt['At'] == destination:
        return True
    ahead = path(run['System'], hunt['At'], destination)
    return len(ahead) == 1


def next_in(run):
    """Ticks until the hunter moves again, or None."""
    hunt = run.get('Hunter')
    return max(0, int(hunt['Next']) - int(run['Ticks'])) if hunt else None


def hold(run, ticks):
    """A ward holds the hunter where it is for some ticks."""
    if run.get('Hunter'):
        run['Hunter']['Next'] = int(run['Hunter']['Next']) + int(ticks)
        return True
    return False


def where(run):
    return run['Hunter']['At'] if run.get('Hunter') else ''
