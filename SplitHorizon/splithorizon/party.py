"""party.py - Split Horizon 2: every role playable (owner 2026-11-26 13:36, "Approved Every Role Playable").

You make one primary character and choose their ROLE: Decker, Gun, Mage or Face (the Rigger comes in a later phase).
The crew you hire fill the other roles. On a job each role has its part: the Decker runs the Lattice, the Gun clears
the floor and holds the door, the Mage wards and reads the ley, the Face talks. Whoever you are not controlling is
played by their bot, one move at a time, so a job you watch still plays out move by move on screen; click a crew
member's portrait to take their part over, and click yourself to hand it back.

The party in a save: state['Party'] = {'Primary': role, 'Control': 'you' or a crew id, 'Orders': {id: order}}.
'you' is the player character (the runner); the crew are the crew module's records (data/crew.json).
Orders for a bot: 'plan' (follow the plan, the safe way), 'judgement' (take chances the odds favour) or 'ask' (stop
and hand you control when their part comes up).

Pure: the bots read the game and return the next line to type; nothing here touches the screen or the dice."""
from . import crew, run as run_module, system
from .tuning import tune

ROLES = ('decker', 'gun', 'mage', 'face', 'rigger')
ROLE_NAMES = {'decker': 'Decker', 'gun': 'Gun', 'mage': 'Mage', 'face': 'Face', 'rigger': 'Rigger'}
ROLE_CLASS = {'decker': 'Decker', 'gun': 'Gun', 'mage': 'Mage', 'face': 'Fixer', 'rigger': 'Rigger'}       # the crew module's word for each
CLASS_ROLE = {v: k for k, v in ROLE_CLASS.items()}
ROLE_TEXT = {
    'decker': 'You run the Lattice: break the ICE, take the data. The game as it began.',
    'gun': 'You hold the floor: guards on the door, the stairwell while your Decker is under. Your crew Decker runs the net.',
    'mage': 'You read the ley and ward the crew from the hunter. Your crew Decker runs the net while you work the street.',
    'face': 'You talk: past the door, the client\'s terms, the bribe. Your crew Decker runs the net.',
    'rigger': 'You fly the drone before the job and drive the van after it: the building mapped from outside, the getaway. Your crew Decker runs the net.',
}
ROLE_SPREAD = {                 # the point buy a role opens on (27 points; the new-runner screen, Ready spread)
    'decker': None,             # chrome.buy_default(): 11s, 12 in LOGIC, INTUITION and TECH
    'gun': {'BODY': 14, 'REFLEX': 15, 'LOGIC': 10, 'INTUITION': 10, 'NERVE': 12, 'PRESENCE': 10, 'TECH': 10, 'EDGE': 10},
    'mage': {'BODY': 10, 'REFLEX': 10, 'LOGIC': 10, 'INTUITION': 15, 'NERVE': 14, 'PRESENCE': 12, 'TECH': 10, 'EDGE': 10},
    'face': {'BODY': 10, 'REFLEX': 10, 'LOGIC': 10, 'INTUITION': 14, 'NERVE': 10, 'PRESENCE': 15, 'TECH': 10, 'EDGE': 12},
    'rigger': {'BODY': 10, 'REFLEX': 14, 'LOGIC': 12, 'INTUITION': 10, 'NERVE': 10, 'PRESENCE': 10, 'TECH': 15, 'EDGE': 10},
}
ROLE_HELLO = {                  # Marrow's first text to a runner who is not a decker (first pass; ScreenPlay's to voice)
    'gun': 'A gun who wants to work the net. Fine. Sable runs the wire; you keep her body breathing. Do not shoot anyone I have to apologise for.',
    'mage': 'You hear the hum. Good. Sable takes the deck in; you keep the thing under the floor from noticing her.',
    'face': 'You talk, Sable types. You get the doors, the desks and the client. Smile like you mean it.',
    'rigger': 'Van, drones, no questions. Sable goes in, you get everyone out. Keep the engine warm.',
}
ORDERS = ('plan', 'judgement', 'ask')
ORDER_TEXT = {'plan': 'Follow the plan', 'judgement': 'Use judgement', 'ask': 'Ask me'}
STARTER_DECKER = 'sable'
FREELANCE = 'nyx'               # the freelance decker who takes the net when none of your crew can (a 40% cut)
FREELANCE_CUT = tune('Pay', 'FreelanceCut', 40)        # a primary who is not a Decker starts with one on the crew (data/crew.json)


def spread(role):
    from . import chrome
    return dict(ROLE_SPREAD.get(role) or chrome.buy_default())


def ensure(state):
    p = state.setdefault('Party', {})
    p.setdefault('Primary', 'decker')
    p.setdefault('Control', 'you')
    p.setdefault('Orders', {})
    if p['Primary'] not in ROLES:
        p['Primary'] = 'decker'
    return p


def primary(state):
    return ensure(state)['Primary']


def you_record(state):
    """The player character as a crew-style record."""
    role = primary(state)
    return {'Id': 'you', 'Name': str(state.get('Handle', 'You')), 'Class': ROLE_CLASS[role], 'Role': role}


def start(state, content, role):
    """A new runner's role (the new-runner screen). A non-Decker starts with Sable, a Decker, on the crew and seated."""
    role = str(role or 'decker').lower()
    if role not in ROLES:
        role = 'decker'
    p = ensure(state)
    p['Primary'], p['Control'] = role, 'you'
    lines = []
    if role == 'mage':                                    # a mage has the gift: MAGIC 14, as a crew mage starts
        from . import chrome
        attrs = chrome.ensure(state, content)['Attr']
        attrs['MAGIC'] = max(int(attrs.get('MAGIC', 0)), 14)
    if role != 'decker' and crew.member_record(content, STARTER_DECKER) is not None:
        c = crew.ensure(state)
        if STARTER_DECKER not in c['Roster']:
            c['Roster'].append(STARTER_DECKER)
            crew.condition(state, STARTER_DECKER)
        rec = crew.member_record(content, STARTER_DECKER)
        if any(crew.member_record(content, m) and crew.member_record(content, m)['Class'] == 'Decker' for m in c['Seated']):
            pass                                          # a decker already rides
        elif len(c['Seated']) < int(crew.data(content).get('Seats', 3)):
            c['Seated'].append(STARTER_DECKER)
            lines.append('%s, a decker, runs the net for you. %s' % (rec['Name'], rec.get('Hired', '')))
        else:
            lines.append('%s, a decker, is on your crew but every seat is full: bench someone and seat her (crew).' % rec['Name'])
    lines.insert(0, 'You are a %s. %s' % (ROLE_NAMES[role], ROLE_TEXT[role]))
    return lines


def members(state, content):
    """[{'Id', 'Name', 'Class', 'Role', 'You', 'Fit'}]: you first, then the seated crew."""
    out = [dict(you_record(state), You=True, Fit=True)]
    for member_id in crew.ensure(state)['Seated']:
        rec = crew.member_record(content, member_id)
        if rec is None:
            continue
        role = CLASS_ROLE.get(rec['Class'], '')
        out.append({'Id': rec['Id'], 'Name': rec['Name'], 'Class': rec['Class'], 'Role': role, 'You': False, 'Fit': crew.available(state, member_id)})
    if primary(state) != 'decker' and not any(m['Role'] == 'decker' and m['Fit'] for m in out):
        rec = crew.member_record(content, FREELANCE)          # nobody of yours can run the net: Nyx, freelance, for a bigger cut
        if rec is not None:
            out.append({'Id': rec['Id'], 'Name': rec['Name'], 'Class': 'Decker', 'Role': 'decker', 'You': False, 'Fit': True, 'Freelance': True})
    return out


def holder(state, content, role):
    """Who fills a role on the next job: you when it is your role, else the first fit seated crew member; None."""
    if primary(state) == role:
        return dict(you_record(state), You=True, Fit=True)
    return next((m for m in members(state, content) if not m['You'] and m['Role'] == role and m['Fit']), None)


def order(state, member_id):
    return ensure(state)['Orders'].get(member_id, 'plan')


def set_order(state, member_id, value):
    if value in ORDERS:
        ensure(state)['Orders'][member_id] = value


def controls(state, member_id):
    """True when the player plays this member's part: always for you, and for the crew member you took control of."""
    p = ensure(state)
    return member_id == 'you' or p['Control'] == member_id


def take_control(state, member_id):
    ensure(state)['Control'] = member_id or 'you'


def bot_plays(state, member_id):
    """True when this member's part is played by their bot: a crew member you have not taken over whose order is not
    'ask'; anyone at all (you too) in WATCH mode (party watch on: the bots play the whole job while you watch)."""
    if ensure(state).get('Watch'):
        return True
    if member_id == 'you' or controls(state, member_id):
        return False
    return order(state, member_id) != 'ask'


def run_is_played_by_bot(state, content):
    """True when the Decker on the job is played by a bot (crew you are not controlling, or anyone in watch mode)."""
    decker = holder(state, content, 'decker')
    return decker is not None and bot_plays(state, decker['Id'])


def floor_is_played_by_bot(state, content, fight):
    return bot_plays(state, fight['Gun']['Id'])


# ---------------------------------------------------------------- the bots: the next line to type, or None

def _path(live, start, goal):
    queue, seen = [[start]], {start}
    while queue:
        path = queue.pop(0)
        if path[-1] == goal:
            return path[1:]
        for near in system.neighbors(live, path[-1]):
            if near not in seen:
                seen.add(near)
                queue.append(path + [near])
    return []


def decker_step(game, judgement=False):
    """The Decker bot's next move in a run, as typed: it plays honestly except that it reads a puzzle's solution (as
    the test bots do). It scans before stepping while it is quiet, cuts a found tripwire, breaks what is in the way,
    takes the objective and leaves; it jacks out early when the trace is past 85% (75% on the plan)."""
    run = game.get('Run')
    if run is None or run['Status'] != 'active':
        return None
    from . import netdepth, puzzles
    memo = run.setdefault('Bot', {'Steps': 0, 'Escalated': False, 'Scanned': []})
    memo['Steps'] = int(memo['Steps']) + 1
    if memo['Steps'] > 240:
        return 'jackout'
    if run.get('Puzzle') is not None:                    # the plan for this puzzle, made when it opens, one step a move
        if not memo.get('Queue'):
            memo['Queue'] = list(puzzles.solve_steps(run['Puzzle'])) or ['abort']
        return memo['Queue'].pop(0)
    memo['Queue'] = []
    if run['ObjectiveDone']:
        return 'jackout'
    if int(run['Integrity']) <= 2 and run.get('Hunter') and run['Position'] != next(n['Id'] for n in run['System']['Nodes'] if n.get('Objective')):
        return 'jackout'                                 # the deck is cracking and something is hunting her: out
    meat = run.get('Meat') or {}
    if int(meat.get('Stage', 0)) >= 2 and not meat.get('Held'):
        return 'jackout'                                 # a hand on the stairwell door: out before they come in
    live = run['System']
    goal = next(n['Id'] for n in live['Nodes'] if n.get('Objective'))
    limit = tune('Bots', 'JudgementJackout', 0.85) if judgement else tune('Bots', 'PlanJackout', 0.75)
    if run['Position'] != goal and int(run['Ticks']) >= int(run['TraceMax']) * limit:
        return 'jackout'                                 # too hot to go on; at the objective she always tries the copy
    from . import files
    if files.unread(game['State'], run) and int(run['Ticks']) * 2 < int(run['TraceMax']) and not run.get('Hunter'):
        return 'read'                                    # quiet: she reads the mail here (the Face's leverage later)
    if run['Position'] == goal:
        here = system.node(live, goal)
        if int(here.get('Access', 0)) < 2 and not memo['Escalated']:
            memo['Escalated'] = True
            return 'escalate'
        memo['Copies'] = int(memo.get('Copies', 0)) + 1
        return 'copy' if memo['Copies'] <= 3 else 'jackout'
    path = _path(live, run['Position'], goal)
    if not path:
        return 'jackout'
    nxt = path[0]
    scanner = next((p for p in run['Loadout'] if p['Category'] == 'Scanner'), None)
    if (run.get('Depth') and scanner is not None and nxt not in run['Scanned'] and nxt not in memo['Scanned']
            and run['ReadyAt'].get(scanner['Id'], 0) <= run['Ticks'] and not run.get('Hunter') and int(run['Alarm']) < 3):
        memo['Scanned'].append(nxt)
        return 'scan'
    if nxt in [n for n, _ in netdepth.disarm_options(run)]:
        return 'disarm %s' % nxt
    if run_module.ice_active(system.node(live, nxt)['Ice']):
        breaker = next((p for p in run['Loadout'] if p['Category'] == 'Breaker'), None)
        if breaker is None:
            return 'jackout'
        if run['ReadyAt'].get(breaker['Id'], 0) > run['Ticks']:
            return 'wait'
        memo['Breaks'] = int(memo.get('Breaks', 0)) + 1
        if memo['Breaks'] > 12:
            return 'jackout'
        return 'run %s %s' % (breaker['Id'], nxt)
    return 'connect %s' % nxt


def gun_step(game):
    """The Gun bot's next move on the floor: the best shot when it has the AP, cover when it is in the open, else end
    the turn."""
    fight = game.get('Fight')
    if not fight or fight['Status'] != 'on':
        return None
    from . import fight as fight_module
    opts = fight_module.options(fight)
    standing = {g['Id']: g for g in fight_module.standing(fight)}
    shots = [o for o in opts if o['Command'].startswith('fire ') and o['Command'][5:].upper() in standing]
    if shots:
        best = max(shots, key=lambda o: fight_module.hit_chance(fight, standing[o['Command'][5:].upper()]))
        return best['Command']
    gun = fight['Gun']
    if not fight_module.in_cover(fight, gun['X'], gun['Y']):
        cover = [o for o in opts if o['Command'].startswith('move ') and 'cover' in o['Label']]
        if cover:
            return cover[0]['Command']
    return 'end'


def _mage_bot(game, include_you=False):
    """The crew mage riding the run, when a bot plays them (not you, not the one you took over), else None.
    include_you: the mage whoever plays her (the tests' stand-in player uses the bot's advice for your own spells)."""
    run = game.get('Run')
    if run is None or run['Status'] != 'active' or run.get('Puzzle') is not None:
        return None
    who = crew.mage(run)
    if who is None:
        return None
    if not include_you and not bot_plays(game['State'], who['Id']):
        return None
    return who


def mage_step(game, include_you=False):
    """The crew mage bot's spell now, or None. Pure (bot_line writes down what was cast): mend a deck down two or more,
    ward when the alarm is at half, call a spirit once at the start (it maps the system for the Decker)."""
    who = _mage_bot(game, include_you)
    if who is None:
        return None
    run, content = game['Run'], game['Content']
    cast = (run.get('Bot') or {}).get('Cast', [])
    if int(run['Integrity']) <= int(run['IntegrityMax']) - 2 and not crew.can_cast(run, content, 'mend'):
        return 'mend'
    if int(run['Alarm']) * 2 >= int(run['AlarmMax']) and not crew.can_cast(run, content, 'ward') and cast.count('ward') < 3:
        return 'ward'
    if 'call' not in cast and int(run['Ticks']) <= 2 and not crew.can_cast(run, content, 'call'):
        return 'call'
    return None


def _van_bot(game):
    g = game.get('Getaway')
    if not g or g['Status'] != 'on':
        return False
    return bot_plays(game['State'], g['Who']['Id'])


def waiting_on(game):
    """A crew member whose order is 'Ask me' and whose part is up now: (id, name, part) or None. Their part waits for you."""
    state, content = game['State'], game['Content']
    if ensure(state).get('Watch'):
        return None
    parts = []
    if game.get('Desk'):
        parts.append((game['Desk']['Who']['Id'], game['Desk']['Who']['Name'], 'the desk'))
    if game.get('Ritual'):
        parts.append((game['Ritual']['Who']['Id'], game['Ritual']['Who']['Name'], 'the crossing'))
    if game.get('Getaway'):
        parts.append((game['Getaway']['Who']['Id'], game['Getaway']['Who']['Name'], 'the van'))
    if game.get('Fight'):
        parts.append((game['Fight']['Gun']['Id'], game['Fight']['Gun']['Name'], 'the floor'))
    run = game.get('Run')
    if run is not None and run['Status'] == 'active':
        decker = holder(state, content, 'decker')
        if decker is not None:
            parts.append((decker['Id'], decker['Name'], 'the net'))
    for member_id, name, part in parts:
        if member_id != 'you' and not controls(state, member_id) and order(state, member_id) == 'ask':
            return member_id, name, part
    return None


def _desk_bot(game):
    d = game.get('Desk')
    if not d or d['Status'] != 'on':
        return False
    return bot_plays(game['State'], d['Who']['Id'])


def bot_active(game):
    """Who has the next move as a bot (a crew id), or None. Pure: it asks nothing of the bots (the window arms its
    timer on this, then asks bot_line for the move when the timer fires)."""
    state, content = game['State'], game['Content']
    if game.get('Ritual'):
        r = game['Ritual']
        return r['Who']['Id'] if r['Status'] == 'on' and bot_plays(state, r['Who']['Id']) else None
    if game.get('Getaway'):
        return game['Getaway']['Who']['Id'] if _van_bot(game) else None
    if game.get('Desk'):
        return game['Desk']['Who']['Id'] if _desk_bot(game) else None
    if game.get('Fight'):
        return game['Fight']['Gun']['Id'] if floor_is_played_by_bot(state, content, game['Fight']) and game['Fight']['Status'] == 'on' else None
    if mage_step(game):
        return _mage_bot(game)['Id']
    if street_step(game)[0]:
        return street_step(game)[0]
    run = game.get('Run')
    if run is not None and run['Status'] == 'active' and run_is_played_by_bot(state, content):
        return holder(state, content, 'decker')['Id']
    return None


def bot_line(game):
    """The next line any bot on the job wants to type, with who types it: (member id, line), or (None, None)."""
    state, content = game['State'], game['Content']
    if game.get('Ritual'):
        r = game['Ritual']
        if r['Status'] != 'on' or not bot_plays(state, r['Who']['Id']):
            return None, None
        from . import ritual
        return r['Who']['Id'], ritual.bot_step(state, content, r)
    if game.get('Getaway'):
        if not _van_bot(game):
            return None, None
        from . import getaway
        return game['Getaway']['Who']['Id'], getaway.bot_step(state, content, game['Getaway'])
    if game.get('Desk'):
        if not _desk_bot(game):
            return None, None
        from . import desk
        return game['Desk']['Who']['Id'], desk.bot_step(state, content, game['Desk'])
    if game.get('Fight') and floor_is_played_by_bot(state, content, game['Fight']):
        return game['Fight']['Gun']['Id'], gun_step(game)
    who, line = street_step(game)
    if line:
        return who, line
    spell = mage_step(game)
    if spell:
        memo = game['Run'].setdefault('Bot', {'Steps': 0, 'Escalated': False, 'Scanned': []})
        memo['Cast'] = list(memo.get('Cast', [])) + [spell]
        return _mage_bot(game)['Id'], spell
    if game.get('Run') is not None and run_is_played_by_bot(state, content):
        decker = holder(state, content, 'decker')
        return decker['Id'], decker_step(game, order(state, decker['Id']) == 'judgement')
    return None, None


NET_CUT = tune('Pay', 'NetCut', 25)        # percent of a job's pay to the crew Decker who ran the net: Sable works for the cut, nothing up front


def net_cut(state, content, earned, success):
    """Pay by contribution: when a crew Decker ran the net, she takes NET_CUT percent of what the job paid, into her own
    wallet. Returns lines. Nothing when you ran it yourself, the job failed or paid nothing."""
    decker = holder(state, content, 'decker')
    if not success or earned <= 0 or decker is None or decker['You']:
        return []
    share = FREELANCE_CUT if decker.get('Freelance') else NET_CUT
    cut = int(earned) * share // 100
    if cut <= 0:
        return []
    from . import crewlife, journal
    journal.add_credits(state, -cut, 'crew', '%s\'s cut for running the net' % decker['Name'])
    crewlife.paid(state, content, decker['Id'], cut)
    return ['%s takes her cut for running the net: %d%%, %d cr.' % (decker['Name'], share, cut)]


LEGWORK_COST = tune('Legwork', 'Cost', 50)   # the Face's legwork: drinks with someone who works there
LEGWORK_TRACE = tune('Legwork', 'Trace', 5)   # the trace limit gained: you know their shift change


def can_case(state, content):
    """A Face on the next job (you, or a seated, fit crew Face) can case a job before it is taken."""
    return holder(state, content, 'face') is not None


def cased(state, job):
    return str(job.get('Id', '')) in (state.get('Cased') or [])


def case(state, content, job):
    """The Face's legwork on a job (owner 13:36, the proposal's first phase): drinks with someone who works there. The
    run gets more trace to work in and the desk starts a point friendlier. Returns lines."""
    face = holder(state, content, 'face')
    if face is None:
        return ['! casing a job takes a Face: be one, or hire one (crew).']
    if cased(state, job):
        return ['You already know %s inside out.' % job['Name']]
    if int(state['Credits']) < LEGWORK_COST:
        return ['! casing it costs %d cr in drinks. You have %d.' % (LEGWORK_COST, int(state['Credits']))]
    from . import journal
    journal.add_credits(state, -LEGWORK_COST, 'job', 'casing %s' % job['Name'])
    state['Cased'] = (list(state.get('Cased') or []) + [str(job['Id'])])[-20:]
    who = 'You buy' if face['You'] else '%s buys' % face['Name']
    return ['LEGWORK. %s drinks for a night-shift guard from %s. Now you know the shift change and the desk\'s name.' % (who, job['Name']),
            'On this job: trace limit +%d, and the desk starts a point friendlier.' % LEGWORK_TRACE]


# ---------------------------------------------------------------- the street while the net runs (once a run each)

STALL_TRACE = tune('Street', 'StallTrace', 4)     # the Face's call to the security desk: the trace clock set back
DRONE_TICKS = tune('Street', 'DroneTicks', 2)     # the Rigger's drone on a door panel: the time it takes


def street_moves(state, content, run):
    """While the Decker is under, the street has its own moves, once a run each: the Face calls the security desk with a
    story (stall), the Rigger cracks a door panel from outside (drone <node>: a Barrier next to the Decker drops).
    [{'Label', 'Command', 'Confirm', 'Who'}]"""
    from . import run as run_module, system
    out = []
    face = holder(state, content, 'face')
    if face is not None and not run.get('Stalled') and run['Status'] == 'active':
        from . import dice
        parts, dc = stall_check(state, content, run, face)
        crew_bits = ', '.join('%s %+d' % (n, int(v)) for v, n in parts if 'contacts' in n and int(v))
        out.append({'Label': '%s: call the security desk with a story (DC %d, %d%%%s; trace -%d if it works; alarm +2 if not; once)' % (
                    'You' if face['You'] else face['Name'], dc, dice.odds(parts, dc), ('; ' + crew_bits) if crew_bits else '', STALL_TRACE),
                    'Command': 'stall', 'Confirm': '', 'Who': face['Id']})        # SH-24: the odds and the crew's bonus BEFORE the roll (GM-SH2 #6)
    rigger = holder(state, content, 'rigger')
    if rigger is not None and not run.get('DroneUsed') and run['Status'] == 'active':
        for node_id in system.neighbors(run['System'], run['Position']):
            ice = system.node(run['System'], node_id).get('Ice')
            if ice and run_module.ice_active(ice) and ice.get('Type') == 'Barrier' and node_id in run.get('Scanned', []):
                out.append({'Label': '%s: crack the door panel behind %s from outside (its Barrier drops; trace +%d; once)' % (
                    'Your drone' if rigger['You'] else rigger['Name'] + '\'s drone', node_id, DRONE_TICKS), 'Command': 'drone %s' % node_id, 'Confirm': '', 'Who': rigger['Id']})
    return out


def street_step(game):
    """The street bots' move during a run, or (None, None): a crew Face stalls the desk once the trace is past half;
    a crew Rigger's drone takes a scanned Barrier next to the Decker. Pure: only reads the game."""
    run = game.get('Run')
    if run is None or run['Status'] != 'active' or run.get('Puzzle') is not None:
        return None, None
    state, content = game['State'], game['Content']
    for m in street_moves(state, content, run):
        if not bot_plays(state, m['Who']):
            continue
        if m['Command'] == 'stall' and int(run['Ticks']) * 2 >= int(run['TraceMax']):
            return m['Who'], 'stall'
        if m['Command'].startswith('drone '):
            return m['Who'], m['Command']
    return None, None


def stall_check(state, content, run, face):
    """The stall's talk check: (parts, dc). ONE place for the button's odds and the roll (SH-24)."""
    from . import crewlife, story
    return story.talk_check(state, int(run['System'].get('Tier', 1)),
                            [(crewlife.bonus(state, content, face['Id'], 'talk'), 'your contacts' if face['You'] else '%s\'s contacts' % face['Name'])])


def street_command(state, content, run, verb, args):
    """stall / drone <node> during a run. Returns lines."""
    from . import dice, rng, run as run_module, story, system
    if verb == 'stall':
        face = holder(state, content, 'face')
        if face is None or run.get('Stalled'):
            return ['! nobody can stall the desk now (a Face, once a run).']
        run['Stalled'] = True
        roll = rng.randint(1, 20)
        parts, dc = stall_check(state, content, run, face)
        lines = dice.check_lines('%s stalls the security desk' % ('You' if face['You'] else face['Name']), roll, parts, dc)
        note(run, 'you' if face['You'] else face['Name'], 'a stall (%s)' % ('it worked' if dice.passed(roll, parts, dc) else 'it did not'))
        if dice.passed(roll, parts, dc):
            run['Ticks'] = max(0, int(run['Ticks']) - STALL_TRACE)
            return lines + ['"This is building services, we have a leak on six, can you hold the logs?" They hold the logs. Trace -%d.' % STALL_TRACE]
        run['Alarm'] = min(int(run['AlarmMax']), int(run['Alarm']) + 2)
        return lines + ['The desk asks for a callback number. Somebody starts checking. Alarm +2.']
    if verb == 'drone':
        target = (args or [''])[0]
        if not any(m['Command'] == 'drone %s' % target for m in street_moves(state, content, run)):
            return ['! no door panel for the drone there (a Barrier next to the Decker, scanned; once a run).']
        run['DroneUsed'] = True
        rig = holder(state, content, 'rigger')
        note(run, 'you' if rig and rig['You'] else (rig or {}).get('Name', 'the drone'), 'a door panel')
        system.node(run['System'], target)['Ice']['Broken'] = True
        run['Ticks'] = int(run['Ticks']) + DRONE_TICKS
        if run['Ticks'] >= run['TraceMax']:
            run['Ticks'], run['Status'] = run['TraceMax'], 'traced'
        return ['Outside, a drone settles on the wall by the server room and shorts the door panel. The Barrier on %s goes dark. Trace +%d.' % (target, DRONE_TICKS)]
    return ['? stall, or drone <node>']


def note(run, who, what):
    """Writes down who carried which part of the job, for the debrief (pay and experience go by contribution)."""
    if run is not None and who:
        run.setdefault('Played', []).append([str(who), str(what)])


def bark(content, member_id, what):
    """A crew member's one line when their part is done (data/crew.json Barks), as a list: [] when they have none."""
    rec = crew.member_record(content, member_id) or {}
    from . import voice
    said = voice.bark(member_id, what, (rec.get('Barks') or {}).get(what, ''))
    return [said] if said else []


def crew_line(state, content, run):
    """The debrief's one line about the crew: who carried what. '' when it was you alone."""
    played = list(run.get('Played') or [])
    decker = holder(state, content, 'decker')
    if decker is not None and not decker['You'] and run.get('Ticks') is not None and not run.get('NoNet'):
        played.insert(0, [decker['Name'], 'the net'])
    if not played:
        return ''
    return 'The crew: ' + '; '.join('%s, %s' % (who, what) for who, what in played) + '.'


FACE_BONUS = tune('Pay', 'FaceBonus', 15)     # percent more pay when a Face talks the client up after a job that worked


def face_terms(state, content, earned, success, tier):
    """The Face's part after the job: you talk the client up. A d20 talk check (story.talk_check, plus your level's
    proficiency) against its DC; made, the client pays FACE_BONUS percent more. Only for a Face. Returns lines."""
    if primary(state) != 'face' or not success or earned <= 0:
        return []
    from . import crewlife, dice, journal, rng, story
    roll = rng.randint(1, 20)
    parts, dc = story.talk_check(state, tier, [(crewlife.bonus(state, content, 'you', 'talk'), 'your contacts')])
    lines = dice.check_lines('You talk the client up', roll, parts, dc)
    if not dice.passed(roll, parts, dc):
        return lines + ['You lean on the client for a bonus. They smile and pay what was agreed.']
    more = int(earned) * FACE_BONUS // 100
    journal.add_credits(state, more, 'job', 'you talked the client up')
    return lines + ['You talk the client up: the job was harder than they said, and you have the logs to show it. +%d cr (%d%%).' % (more, FACE_BONUS)]


def stairs_fight_due(game):
    """True when the stairwell is the Gun's (you) and someone is on the stairs: the run stops for a fight on the stairs."""
    run = game.get('Run')
    meat = (run or {}).get('Meat') or {}
    return bool(run is not None and meat.get('Stairs') == 'due')


def text(state, content):
    """The console's 'party' command."""
    p = ensure(state)
    lines = ['THE CREW. You are a %s (your primary role). %s' % (ROLE_NAMES[p['Primary']], ROLE_TEXT[p['Primary']])]
    for m in members(state, content):
        ctl = '  <- you are playing this part' if (m['You'] and p['Control'] == 'you') or (not m['You'] and p['Control'] == m['Id']) else ''
        lines.append('  %-10s %-7s %s%s%s' % (m['Name'], ROLE_NAMES.get(m['Role'], m['Class']), '' if m['You'] else ORDER_TEXT[order(state, m['Id'])],
                                            '' if m['Fit'] else ' (in the clinic)', ctl))
    if holder(state, content, 'decker') is None:
        lines.append('  No Decker on the next job. Every job needs one: hire and seat a decker (crew).')
    open_roles = [ROLE_NAMES[r] for r in ROLES if holder(state, content, r) is None and r != 'decker']
    if open_roles:
        lines.append('  Open roles: %s (hire them: crew).' % ', '.join(open_roles))
    lines.append('party take <name> plays that member\'s part; party take me gives it back. party order <name> plan|judgement|ask. party role <role> changes yours (on the board).')
    return lines


def stepped_in(game):
    """The achievement for taking a crew member's part in the middle of a job (lines, or [])."""
    from . import world
    busy = game.get('Run') is not None or game.get('Fight') or game.get('Desk') or game.get('Getaway')
    if not busy or ensure(game['State'])['Control'] == 'you':
        return []
    return world.unlock_achievement(game['State'], game['Content'], 'stepped-in')


def command(state, content, words):
    if not words:
        return text(state, content)
    verb = words[0]
    if verb == 'take' and len(words) > 1:
        name = ' '.join(words[1:]).lower()
        if name in ('me', 'you', 'myself', str(state.get('Handle', '')).lower()):
            take_control(state, 'you')
            return ['You play your own part again. The crew are their bots.']
        m = next((m for m in members(state, content) if not m['You'] and (m['Id'] == name or m['Name'].lower() == name)), None)
        if m is None:
            return ['? nobody of that name is on the next job.']
        take_control(state, m['Id'])
        return ['You take %s\'s part (%s). Their bot stands down; party take me hands it back.' % (m['Name'], ROLE_NAMES.get(m['Role'], m['Class']))]
    if verb == 'spotlight':                            # a crew job's spotlight part: yours (me), or the bots'
        bots = (words[1:2] or ['me'])[0] == 'bots'
        ensure(state)['SpotlightBots'] = bots
        return ['Spotlight parts: %s.' % ('the bots play them' if bots else 'yours to play, whoever plays that role')]
    if verb == 'watch':                                # the bots play every part, yours too, while you watch
        on = (words[1:2] or ['on'])[0] != 'off'
        ensure(state)['Watch'] = on
        return ['Watch mode %s.' % ('on: the bots play every part, yours too. party watch off gives you your part back' if on else 'off: you play your own part again')]
    if verb == 'role' and len(words) > 1:              # an old runner (or any) changes role on the board
        role = words[1]
        if role not in ROLES:
            return ['? party role decker|gun|mage|face']
        if role == primary(state):
            return ['You are already a %s.' % ROLE_NAMES[role]]
        return ['You change roles.'] + start(state, content, role)
    if verb == 'order' and len(words) > 2:
        name, value = words[1].lower(), words[2].lower()
        m = next((m for m in members(state, content) if not m['You'] and (m['Id'] == name or m['Name'].lower() == name)), None)
        if m is None or value not in ORDERS:
            return ['? party order <name> plan|judgement|ask']
        set_order(state, m['Id'], value)
        return ['%s: %s.' % (m['Name'], ORDER_TEXT[value])]
    return text(state, content)
