"""ritual.py - SH2: the Mage's part, THE CROSSING (owner 2026-11-26 13:36, Every Role Playable; the proposal's "a ley map
of the block: rituals, wards, sight").

Before the crew goes in, the Mage reads the ley under the building and anchors a quiet ward on one node of the
system. A node on a crossing holds the ward best, a node on a line less, bare ground least:
  crossing   alarm -3, the hunter held 12 ticks
  line       alarm -2, the hunter held 8 ticks
  nothing    alarm -1, the hunter held 4 ticks
The Mage sees the ley as she works, so the Decker goes in with it known (the Lattice shows it).
It costs her 2 burnout, as the street ward does. A crew Mage's bot picks the strongest node.
Pure: no dice."""
from . import crew, hunter
from .tuning import tune

EFFECT = {2: (tune('Crossing', 'CrossingAlarm', 3), tune('Crossing', 'CrossingHold', 12), 'a crossing'),
          1: (tune('Crossing', 'LineAlarm', 2), tune('Crossing', 'LineHold', 8), 'a ley line'),
          0: (tune('Crossing', 'BareAlarm', 1), tune('Crossing', 'BareHold', 4), 'bare ground')}
BURNOUT = tune('Crossing', 'Burnout', 2)


def new_ritual(state, content, run, who, kind=None):
    return {'Who': {'Id': who['Id'], 'Name': who['Name'], 'You': bool(who['You'])}, 'Run': run, 'Kind': kind, 'Status': 'on'}


def anchors(run):
    """[(node id, node name, ley, alarm off, hold)] strongest first, the objective first among equals."""
    out = []
    for n in run['System']['Nodes']:
        ley = int(n.get('Ley', 0))
        off, hold, _ = EFFECT[min(2, max(0, ley))]
        out.append((n['Id'], n.get('Kind', n['Id']), ley, off, hold, bool(n.get('Objective'))))
    out.sort(key=lambda a: (-a[2], not a[5], a[0]))
    return out


def options(state, content, rt):
    out = []
    for node_id, name, ley, off, hold, goal in anchors(rt['Run'])[:6]:
        out.append({'Label': 'Anchor the ward on %s (%s%s): %s, alarm -%d, the hunter held %d' % (node_id, name, ', the objective' if goal else '', EFFECT[ley][2], off, hold),
                    'Command': 'anchor %s' % node_id, 'Confirm': ''})
    out.append({'Label': 'Leave it: no ward tonight', 'Command': 'leave', 'Confirm': 'No ward: the system hears you coming. Leave it?'})
    return out


def title(rt):
    return 'The crossing. %s the ley under the building. Burnout +%d for the ward.' % ('You read' if rt['Who']['You'] else rt['Who']['Name'] + ' reads', BURNOUT)


def command(state, content, rt, line):
    """anchor <node> or leave. Returns lines; rt['Status'] becomes 'warded' or 'left'."""
    words = line.strip().lower().split()
    run = rt['Run']
    who = 'You' if rt['Who']['You'] else rt['Who']['Name']
    if words[:1] == ['leave']:
        rt['Status'] = 'left'
        return ['%s let%s the crossing be. Whatever is down there stays awake.' % (who, '' if rt['Who']['You'] else 's')]
    if words[:1] != ['anchor'] or len(words) < 2:
        return ['? at the crossing: anchor <node>, or leave']
    pick = next((a for a in anchors(run) if a[0] == words[1]), None)
    if pick is None:
        return ['? no node %s in this system' % words[1]]
    node_id, name, ley, off, hold, goal = pick
    top = int(crew.data(content).get('BurnoutMax', 10))
    rider = next((x for x in run.get('Crew', []) if x['Id'] == rt['Who']['Id']), None)
    cond = crew.condition(state, rt['Who']['Id'])
    burnout = int(rider['Burnout']) if rider is not None else int(cond['Burnout'])
    if burnout + BURNOUT >= top:
        rt['Status'] = 'left'
        return ['%s %s burned out: the ley slides away from the hands. No ward.' % (who, 'are' if rt['Who']['You'] else 'is')]
    if rider is not None:
        rider['Burnout'] = burnout + BURNOUT
    else:
        cond['Burnout'] = burnout + BURNOUT
    run['Alarm'] = max(0, int(run['Alarm']) - off)
    run['Warded'] = True
    if not hunter.hold(run, hold):                   # nothing hunts yet: the ward waits for it (hunter.step spends it)
        run['WardHold'] = int(run.get('WardHold', 0)) + hold
    run['System']['LeyKnown'] = True                 # she read it: the Decker sees it too
    rt['Status'] = 'warded'
    return ['%s anchor%s the ward on %s, on %s. The system\'s alarms go soft (alarm -%d); anything that hunts in there will find the ward first (held %d).'
            % (who, '' if rt['Who']['You'] else 's', node_id, EFFECT[ley][2], off, hold),
            'The ley is known now: the Lattice shows the lines and the crossings.']


def bot_step(state, content, rt):
    return 'anchor %s' % anchors(rt['Run'])[0][0]
