"""meatside.py - danger to the body while you are jacked in (the diehard pass, 2026-11-25). Your body sits in a
stairwell with a cable in its neck. Some nights, someone comes up the stairs: first footsteps, then a hand on the
door, then they come in and pull the plug (deck damage, heat, the run is over). A Gun riding on the job holds the
door. A mage's ward on the door buys time. Or jack out before they get there. Which nights is a hash of seed, job
and day, and it runs on the trace clock; never the random stream. Numbers and words: crew.json Meatside.
"""
import zlib


def rules(content):
    return (content.get('Crew') or {}).get('Meatside') or {}


def arm(state, content, run, job):
    """At the start of a run: maybe someone will come up the stairs, at a tick of the trace clock."""
    r = rules(content)
    from . import party
    gun_you = party.primary(state) == 'gun'                # SH2 spotlight: a Gun's stairwell, from act 1, half the runs
    if not r or (int(state['Act']) < int(r.get('Act', 99)) and not gun_you) or 'Encounter' in job:
        return
    roll = zlib.crc32(('%s:%s:%s:meat' % (state['Rng']['Seed'], job.get('Id', job.get('Name', '')), state['Day'])).encode('utf-8'))
    if roll % 10 >= (int(r.get('GunOutOfTen', 5)) if gun_you else int(r.get('OutOfTen', 0))):
        return
    first = int(r.get('From', 6)) + (roll // 10) % int(r.get('Spread', 8))
    run['Meat'] = {'Steps': first, 'Door': first + int(r.get('ToDoor', 5)), 'In': first + int(r.get('ToDoor', 5)) + int(r.get('ToIn', 4)),
                   'Stage': 0, 'Held': False}


def step(state, content, run):
    """After every move: the footsteps, the door, then the plug. Returns lines."""
    meat = run.get('Meat')
    if not meat or run['Status'] != 'active' or meat['Held']:
        return []
    r, lines = rules(content), []
    gun = next((c for c in run.get('Crew', []) if c.get('Class') == 'Gun' and not c.get('Down')), None)
    ticks = int(run['Ticks'])
    if meat['Stage'] < 1 and ticks >= meat['Steps']:
        meat['Stage'] = 1
        lines.append(r.get('Steps', 'Out in the meat: footsteps on the stairs.'))
        if gun is not None and gun.get('Id') == 'you':     # SH2: you are the Gun: you go to the door yourself (a fight)
            meat['Stairs'] = 'due'
            lines.append(r.get('YouGo', 'You leave the deck with your decker and go to the stairwell door.'))
            return lines
        if gun is not None:
            meat['Held'] = True
            lines.append(r.get('Held', '%s goes to the door.') % gun['Name'])
            return lines
    if meat['Stage'] < 2 and ticks >= meat['Door']:
        meat['Stage'] = 2
        lines.append(r.get('Door', 'Someone is at the door. Jack out now, or they come in.'))
    if meat['Stage'] < 3 and ticks >= meat['In']:
        meat['Stage'] = 3
        run['Integrity'] = max(0, int(run['Integrity']) - int(r.get('Damage', 2)))
        run['Status'] = 'deckfail'
        run['HeatAfter'] = int(run.get('HeatAfter', 0)) + int(r.get('Heat', 2))
        lines.append(r.get('In', 'The door opens. Someone pulls the cable out of your neck.'))
    return lines


def ward(run, ticks):
    """A ward on the door buys time."""
    meat = run.get('Meat')
    if meat and meat['Stage'] < 3 and not meat['Held']:
        meat['Door'] += int(ticks)
        meat['In'] += int(ticks)
        return True
    return False


def warning(run):
    meat = run.get('Meat')
    if not meat or meat['Held'] or meat['Stage'] == 0:
        return ''
    return 'Someone is at your door.' if meat['Stage'] >= 2 else 'Footsteps on the stairs, out in the meat.'
