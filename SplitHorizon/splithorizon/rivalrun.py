"""rivalrun.py - rival runners in the net (the diehard pass, 2026-11-25). Some nights a rival from the Commons board
is in the same system, after the same objective. They walk toward it on the trace clock; if they get there first they
copy it and jack out, and the job is gone. You can race them, or jam their link once (it sends them back to the
entry). Which nights, and who, is a hash of seed, job and day; never the random stream. Numbers: crew.json RivalRun.
"""
import zlib

from . import hunter, system


def rules(content):
    return (content.get('Crew') or {}).get('RivalRun') or {}


def enter(state, content, run, job):
    """At the start of a run: maybe a rival is in here too. Returns lines."""
    r = rules(content)
    alive = [x for x in state.get('Rivals', []) if x.get('Alive') and not x.get('Jailed') and ('drank-%s' % x['Id']) not in state['Flags']]
    if not r or not alive or int(state['Act']) < int(r.get('Act', 99)) or 'Encounter' in job:
        return []
    roll = zlib.crc32(('%s:%s:%s:rival' % (state['Rng']['Seed'], job.get('Id', job.get('Name', '')), state['Day'])).encode('utf-8'))
    from . import dice
    d20, dc = roll % 20 + 1, 21 - 2 * int(r.get('OutOfTen', 0))          # the city's d20 (owner 00:22)
    if not dice.passed(d20, [], dc):
        return []
    rival = alive[(roll // 10) % len(alive)]
    live = run['System']
    goal = next((n['Id'] for n in live['Nodes'] if n['Objective']), None)
    if goal is None:
        return []
    every = max(2, int(r.get('Every', 5)) - int(rival.get('Skill', 3)) // 3)
    run['Rival'] = {'Name': rival['Name'], 'Id': rival['Id'], 'At': live['Entry'], 'Goal': goal, 'Next': int(run['Ticks']) + every,
                    'Every': every, 'Jammed': False, 'Gone': False}
    return dice.check_lines('A rival on the same job tonight', d20, [], dc, 'DC', 'THEY ARE IN', 'clear') + [r.get('Enters', '%s is in here too. Same system, same objective. Race them.') % rival['Name']]


def step(state, content, run):
    """After every move: the rival walks toward the objective on the clock; at the objective they copy it and leave."""
    rival = run.get('Rival')
    if not rival or rival['Gone'] or run['Status'] != 'active':
        return []
    live, lines, r = run['System'], [], rules(content)
    goal = system.node(live, rival['Goal'])
    while int(run['Ticks']) >= int(rival['Next']) and not rival['Gone']:
        rival['Next'] = int(rival['Next']) + int(rival['Every'])
        if goal['Looted'] or run.get('ObjectiveDone'):
            rival['Gone'] = True
            lines.append(r.get('Late', '%s reaches the objective and finds it empty. They swear at you on the Commons tomorrow.') % rival['Name'])
            from . import rivals
            rivals.crossed(state, rival['Id'], 2, 'you beat them to %s' % live.get('Name', 'a job'))
            lines.append('%s will remember that. (Grudge +2.)' % rival['Name'])
            break
        ahead = hunter.path(live, rival['At'], rival['Goal'])
        if ahead:
            rival['At'] = ahead[0]
        if rival['At'] == rival['Goal']:
            goal['Looted'] = True
            rival['Gone'] = True
            lines.append(r.get('Wins', '%s copies the objective and jacks out. The job is gone.') % rival['Name'])
            for x in state.get('Rivals', []):
                if x['Id'] == rival.get('Id'):
                    x['Rep'] = int(x['Rep']) + 50                # beating you makes them bigger
            from . import phone
            phone.text(state, rival['Name'], 'Too slow. That one paid well, by the way.')
        else:
            lines.append(r.get('Moves', '%s is at %s, %d link(s) from the objective.') % (rival['Name'], rival['At'], len(hunter.path(live, rival['At'], rival['Goal']))))
    return lines


def can_jam(run):
    rival = run.get('Rival')
    if not rival or rival['Gone'] or rival['Jammed']:
        return False
    return rival['At'] in [run['Position']] + system.neighbors(run['System'], run['Position'])


def jam(content, run):
    """Jams the rival's link once: back to the entry. Costs ticks."""
    if not can_jam(run):
        return ['! no rival in reach to jam.']
    r = rules(content)
    rival = run['Rival']
    run['Ticks'] = min(int(run['TraceMax']), int(run['Ticks']) + int(r.get('JamTicks', 2)))
    rival['At'], rival['Jammed'] = run['System']['Entry'], True
    rival['Next'] = int(run['Ticks']) + int(rival['Every'])
    return [r.get('Jammed', 'You jam %s\'s link. They drop back to the entry, swearing. Trace +2.') % rival['Name']]
