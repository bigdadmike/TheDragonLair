"""game.py - Altered Horizon's core loop, as Gandor ruled it (RULINGS-H1, 12-07). AH-3. Logic only; view/play.py draws.

A night is 3 WATCHES (dusk, deep, grey). In a district you have four doors: THE BOARD, THE STREET, A ROOM, MOVE ON.
A job takes 2 watches and is THREE BEATS: a way in, the take, a way out. For each beat you pick a way (an ability) and
the price of a miss, both on the button with the odds. Heat is PER POWER, which is why you move. The 7th night is the
bill. Nobody dies: three hurts is the clinic, a failed sweep is a cell.

Built from H1 sections 1-7 and 12, and section 8's moods except feuding. NOT built (H1 9-11): complications and the
fixer's message, the party, the fight, standing, levels.
H1 10, THE RUN, is built (NetRunner, netrun.py): one big job a week from a fixer, from tier 2; its way in and way out are
beats like any job's, its take is Split Horizon's run; it takes the whole night and pays 4 x the tier's pay.
"""
import random

from . import career, city as city_mod, dice, rng
from . import netrun                      # H1 10: the run is THE TAKE of a big job (NetRunner, 12-07)
from . import fight                       # H3 3: the fight, a set piece (NetRunner, 12-07)

WATCHES = ('dusk', 'deep', 'grey')
KINDS = {  # the five kinds of work: (the take's ability, verbs, things)   words: Doc's, for Shakespeare
    'get away': ('Reflex', ['Carry', 'Run', 'Slip out with'], ['a sealed case', 'a hot drive', 'a message nobody will write down']),
    'deal': ('Charm', ['Broker', 'Talk down', 'Arrange'], ['a debt', 'a truce for one night', 'a favour between two people who hate each other']),
    'break in': ('Tech', ['Open', 'Lift the take from', 'Go quietly through'], ['a clinic lockbox', 'a transit office after hours', 'a vending wall']),
    'mend': ('Wits', ['Patch up', 'Sit up with', 'Find the dose for'], ['a dock hand', 'a courier with a fever', 'somebody the clinics turned away']),
    'hold': ('Grit', ['Stand the door at', 'Walk home', 'Wait beside'], ['a night market stall', 'a witness', 'a card game that must not be robbed']),
}
WAYS_IN = [('slip', 'Reflex'), ('talk', 'Charm'), ('break', 'Tech'), ('force', 'Grit')]
WAYS_OUT = [('run', 'Reflex'), ('bluff', 'Charm'), ('hold', 'Grit'), ('vanish', 'Wits')]
BEATS = ('the way in', 'the take', 'the way out')
GOAL = 5000          # H1 6: kept as the frame's end only
BILL = 250           # 150 on the deck's loan + 100 for the capsule, each 7th night
CLINIC, ROOM = 40, 20
KEEP = 50            # H1 16: a missed bill leaves her 50 to work with
LATE_FEE = 25        # H1 17: a tenth of one bill, flat, each time one is missed ("three bills and three late fees")
HURT_MAX = 3
HEAT_WORDS = ((8, 'HUNTED'), (5, 'WATCHED'), (3, 'NOTICED'), (0, 'nobody'))


def heat_word(n):
    return next(w for lo, w in HEAT_WORDS if n >= lo)


def new(character, seed=None):
    seed = character['Seed'] if seed is None else seed
    rng.init(seed)
    town = city_mod.generate(seed)
    st = {'C': character, 'City': town, 'At': 0, 'Home': 0, 'Night': 1, 'Watch': 0, 'Creds': 100, 'Heat': {}, 'Hurt': 0,
          'Owed': 0, 'Journal': [], 'Out': [], 'Seen': [0], 'Done': [], 'Over': None, 'Mercy': 0, 'Own': [], 'Screen': 'district',
          'Job': None, 'Paid': 0, 'Blown': 0, 'Life': []}
    d = here(st)
    st['Out'] += ['You step off the night train into %s.' % town['Name'], city_mod.arrive(d), career.last_line(character),
                  'Your capsule is here in %s. The deck is on loan. The bill is %d creds every seventh night.' % (d['Name'], BILL)]
    note(st, 'Arrived in %s, %s district. %s runs it.' % (town['Name'], d['Name'], cap(d['Power'])))
    life(st, 'Stepped off the night train into %s. %s, working as %s.' % (town['Name'], career.ROOTS[character['Root']][0], career.a_job(character)))
    life(st, 'First saw %s. %s runs it.' % (d['Name'], cap(d['Power'])))
    return st


def cap(s):
    return s[0].upper() + s[1:]


def here(st):
    return st['City']['Districts'][st['At']]


def heat(st, d=None):
    return st['Heat'].get((d or here(st))['Power'], 0)


def add_heat(st, power, n):
    was = heat_word(st['Heat'].get(power, 0))
    st['Heat'][power] = max(0, min(10, st['Heat'].get(power, 0) + n))
    now = heat_word(st['Heat'][power])
    if n > 0 and now != was and now in ('WATCHED', 'HUNTED'):       # a life so far: the first time a power watches, or hunts
        if (power, now) not in [tuple(x) for x in st.setdefault('Marked', [])]:
            st['Marked'].append([power, now])
            life(st, '%s began to %s.' % (cap(power), 'watch' if now == 'WATCHED' else 'hunt'))


def note(st, text):
    st['Journal'].append('%d. Night %d, %s. %s' % (len(st['Journal']) + 1, st['Night'], WATCHES[min(2, st['Watch'])], text))


def life(st, text, night=None):
    """A LIFE SO FAR (Doc 18:00; Gandor's Life table, ruled 18:19 for the Ninth Lamp and read across here): one plain line
    for what changed her or her road: a place first seen, the first job kept with each power, the first job NOT kept with
    each power (later ones are one line a week, on billing night: bad_week), a fight, a run, the cell, the clinic, a bill
    missed. Never routine checks, hurts or creds; later jobs kept are the count on the page.
    Kept with the game's state."""
    st.setdefault('Life', []).append('Night %d. %s' % (st['Night'] if night is None else night, text))


NUMBER_WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']


def _theirs(power):
    return power + ("'" if power.endswith('s') else "'s")


def bad_week(lost):
    """Gandor 12-07 18:39 (the Life table, the hard month): the week's lost jobs as ONE line, written on billing night.
    'A bad week: three jobs lost, two of them the Dock Unions'.' None when nothing was lost."""
    n = len(lost)
    if not n:
        return None
    word = NUMBER_WORDS[n] if n < len(NUMBER_WORDS) else str(n)
    top = max(sorted(set(lost)), key=lost.count)
    k = lost.count(top)
    if n == 1:
        tail = _theirs(top)
    elif k == n:
        tail = 'all of them %s' % _theirs(top)
    else:
        tail = '%s of them %s' % (NUMBER_WORDS[k] if k < len(NUMBER_WORDS) else str(k), _theirs(top))
    return 'A bad week: %s job%s lost, %s.' % (word, '' if n == 1 else 's', tail)


def life_page(st):
    """The page behind the L key: who she is (the sheet), then what she has done, oldest first."""
    c = st['C']
    head = ['%s. %s, working as %s.' % (c['Name'], career.ROOTS[c['Root']][0], career.a_job(c))]
    head += [l for l in career.sheet_so_far(c) if not l.startswith(('They call you', 'Still to choose'))]
    head.append('Jobs kept %d, blown %d. Bills paid %d.' % (st.get('Kept', 0), st.get('Blown', 0), st.get('Paid', 0)))
    return head, list(st.get('Life', [])) or ['Nothing yet. The city has not noticed you.']


def deck_held(st):
    """H1 16: two bills missed running: the deck is held, no runs, until the bill is clear."""
    return st.get('MissedRun', 0) >= 2


def room_cost(st):
    """A night's roof: her capsule is free at home, unless it is let (three bills missed running: H1 16); a room is 20,
    double where she is WATCHED."""
    if st['At'] == st['Home'] and st.get('MissedRun', 0) < 3:
        return 0
    return ROOM * (2 if heat(st) >= 5 else 1)


def left(st):
    return 3 - st['Watch']


def to_bill(st):
    return 7 - ((st['Night'] - 1) % 7) - 1


# ------------------------------------------------------------------ the board (H1 2, 3, 6, 8)
def tier(st, d=None):
    d = d or here(st)
    return min(5, d['Danger'] + (1 if d['Mood'] == 'quiet - too quiet' else 0))


def pay_for(d, t):
    p = 50 + 50 * t
    return int(p * {'booming': 1.25, 'starving': 0.75, 'quiet - too quiet': 2}.get(d['Mood'], 1))


def board(st, d=None):
    """Tonight's jobs on this district's board: three; two if its power is WATCHING you; one if it is too quiet."""
    d = d or here(st)
    r = random.Random('board|%s|%s|%s' % (st['City']['Seed'], d['Id'], st['Night']))
    n = 1 if d['Mood'] == 'quiet - too quiet' else (2 if heat(st, d) >= 5 else 3)
    out = []
    for i, kind in enumerate(r.sample(sorted(KINDS), 3)[:n]):
        ab, verbs, things = KINDS[kind]
        key = '%d:%d:%d' % (st['Night'], d['Id'], i)
        ins, outs = r.sample(WAYS_IN, 3), r.sample(WAYS_OUT, 3)
        if key not in st['Done']:
            out.append({'Key': key, 'Kind': kind, 'Ability': ab, 'Text': '%s %s' % (r.choice(verbs), r.choice(things)),
                        'Tier': tier(st, d), 'Pay': pay_for(d, tier(st, d)), 'In': ins, 'Out': outs, 'Power': d['Power'], 'Mood': d['Mood']})
    o = None if deck_held(st) else netrun.offer(st, d)   # H1 10: one run a week, by a fixer, from tier 2; last on the board. H1 16: not while the deck is held
    if o:
        out.append({'Key': o['Key'], 'Kind': 'run', 'Ability': 'Tech', 'Text': 'A fixer\'s run on the %s. %s' % (o['System']['Name'], o['System']['Brief'].rstrip('.')),
                    'Tier': o['Tier'], 'Pay': netrun.RUN_PAYS * pay_for(d, o['Tier']), 'In': r.sample(WAYS_IN, 3), 'Out': r.sample(WAYS_OUT, 3),
                    'Power': d['Power'], 'Mood': d['Mood'], 'Run': o})
    return out


def ways(job, beat):
    """[(name, ability)] for a beat of this job."""
    if beat == 0:
        return job['In']
    if beat == 1:
        return [(job['Kind'], job['Ability'])] + ([('steady hands', 'Nerve')] if job['Ability'] != 'Nerve' else [])
    return job['Out']


def parts(st, ability, way='', mood=''):
    """H1 4: ability modifier + 2 trained + 2 if it is your line of work's ability; Story +2; each hurt -1; festive talk and bluff +2."""
    c = st['C']
    p = [(career.mod(c['Scores'][ability]), ability), (2, 'trained')]
    if career.EDGES[c['Edge']][1] == ability:
        p.append((2, career.EDGES[c['Edge']][0]))
    if c['Style'] == 'story':
        p.append((2, 'story setting'))
    if st['Hurt']:
        p.append((-st['Hurt'], 'hurt'))
    if mood == 'festive' and way in ('talk', 'bluff'):
        p.append((2, 'the festival'))
    if st['Job'] and st['Job'].get('Shaken'):
        p.append((-2, 'the last beat went badly'))
    return p


def dc_for(st, job, beat):
    """H1 4: DC 10 + tier; Master +1; +1 for each 3 heat with the power; curfew: the way in is a tier harder after dusk."""
    dc = 10 + job['Tier'] + (1 if st['C']['Style'] == 'master' else 0) + st['Heat'].get(job['Power'], 0) // 3
    if beat == 0 and job['Mood'] == 'curfewed' and st['Watch'] >= 1:
        dc += 1
    return dc


def loud(job):
    return 1 + (job['Tier'] + 1) // 2 + (1 if job['Mood'] == 'watched' else 0)


def prices(job, beat):
    return [('loud', 'LOUD: heat +%d' % loud(job)), ('hurt', 'HURT: a hurt, -1 to every check')] + (
        [('short', 'SHORT: half the pay')] if beat == 1 else [])


# ------------------------------------------------------------------ what you can do
def options(st):
    """[(text, command)]. Every button says its watches; a button that rolls says its odds and the price of a miss.
    A door you cannot use says why, with the command 'no' (H1 12: a WHY NOT line)."""
    if st['Over']:
        return [('Start again with a new face.', 'new')]
    if fight.on(st):                                     # H3 3: in a fight, only the fight
        return fight.options(st)
    d, scr = here(st), st['Screen']
    if scr == 'job' and st['Job']:
        j, b = st['Job'], st['Job']['Beat']
        if j.get('Run') and b == 1:                      # the take of a fixer's job is the run itself
            return netrun.options(st) if netrun.running(st) else [(netrun.jack_in_words(st, j), 'run:start')]
        out = []
        for way, ab in ways(j, b):
            p = parts(st, ab, way, j['Mood'])
            for key, label in prices(j, b):
                out.append(('%s (%s, %d%%). A miss: %s.' % (way.capitalize(), ab, dice.odds(p, dc_for(st, j, b)), label), 'beat:%s:%s' % (way, key)))
        return out
    if scr == 'board':
        out = []
        for j in board(st):
            best = [max(dice.odds(parts(st, ab, w, j['Mood']), dc_for(st, j, b)) for w, ab in ways(j, b)) for b in range(3)]
            if j.get('Run'):                             # H1 10: the whole night, 4 x the tier's pay; the take is the run
                text = '%s. Tier %d, pays %d and what the side data sells for, THE WHOLE NIGHT. Your best odds: in %d%%, out %d%%; the take is a run.%s' % (
                    j['Text'], j['Tier'], j['Pay'], best[0], best[2], netrun.long_odds(st, j['Run']))
                out.append((text, 'take:%s' % j['Key']) if left(st) >= 3 else (text + ' WHY NOT: it needs the whole night, from dusk.', 'no'))
                continue
            text = '%s. Tier %d, pays %d, 2 watches. Your best odds: in %d%%, the take %d%%, out %d%%.' % (j['Text'], j['Tier'], j['Pay'], best[0], best[1], best[2])
            out.append((text, 'take:%s' % j['Key']) if left(st) >= 2 else (text + ' WHY NOT: it needs 2 watches and %d is left tonight.' % left(st), 'no'))
        if deck_held(st):
            out.append(('The fixers have nothing for you: your deck is HELD until the bill is clear. WHY NOT: two bills missed running.', 'no'))
        if not out:
            out.append(('The board is bare tonight. It is new each night.', 'no'))
        return out + [('Back to the street corner.', 'back')]
    if scr == 'room':
        cost = room_cost(st)
        what = 'your capsule' if not cost else 'a room, %d creds' % cost
        out = []
        if st['Creds'] >= cost:
            out.append(('Lie low in %s. (the rest of the night; heat with %s -2)' % (what, d['Power']), 'low'))
            out.append(('Sleep till dusk in %s. (ends the night)' % what, 'sleep'))
        else:
            out.append(('A room here is %d creds and you have %d. WHY NOT: %s' % (cost, st['Creds'], 'your capsule is let until the bill is clear. Earn it on the board.'
                                                                                 if st.get('MissedRun', 0) >= 3 else 'go home to your capsule, or earn it.'), 'no'))
        if st['Hurt']:
            out.append(('See the street medic. (%d creds, 1 watch; your hurts go)' % CLINIC, 'mend') if st['Creds'] >= CLINIC else
                       ('The street medic wants %d creds and you have %d.' % (CLINIC, st['Creds']), 'no'))
        return out + [('Back to the street corner.', 'back')]
    if scr == 'move':
        out = []
        for n in d['Links']:
            x = st['City']['Districts'][n]
            w = 2 if 'flooded' in (d['Mood'], x['Mood']) else 1
            know = ('%s, danger %d, %s runs it, your heat there: %s' % (x['Mood'], x['Danger'], x['Power'], heat_word(heat(st, x)))) if n in st['Seen'] else 'not seen yet'
            out.append(('%s: %s. (%d watch%s)' % (x['Name'], know, w, '' if w == 1 else 'es'), 'go:%d' % n))
        return out + [('Back to the street corner.', 'back')]
    # the district: the same four doors, always (H1 2)
    return [('THE BOARD: %s work tonight.' % (d['Power'] + ("'" if d['Power'].endswith('s') else "'s")), 'board'),      # H4 7: "the Dock Unions'"

            ('THE STREET: listen for a rumour. (1 watch)', 'street'),
            ('A ROOM: lie low, mend, sleep.', 'room'),
            ('MOVE ON: the joined districts.', 'move')]


def roll(st):
    if st['Own']:
        return max(1, min(20, int(st['Own'].pop(0))))
    return rng.randint(1, 20)


def needs_roll(st, cmd):
    """The check a command rolls, for the own-dice prompt, or None. (A sweep is rolled by the game.)"""
    if cmd.startswith('run:'):
        return netrun.needs_roll(st, cmd)
    if cmd.startswith('fight:'):
        return fight.needs_roll(st, cmd)
    if cmd.startswith('beat:') and st['Job']:
        j, b = st['Job'], st['Job']['Beat']
        way = cmd.split(':')[1]
        ab = dict(ways(j, b)).get(way)
        if ab:
            return {'Who': st['C']['Name'], 'What': '%s, %s' % (way, ab), 'Parts': parts(st, ab, way, j['Mood']), 'Dc': dc_for(st, j, b)}
    return None


# ------------------------------------------------------------------ time, the bill, the sweep (H1 1, 6, 7)
def spend(st, n, out, whole=False):
    """n watches pass (whole: the rest of the night). Hunted: a sweep each watch in their districts. Then the night turns."""
    n = left(st) if whole else n
    for _ in range(n):
        st['Watch'] += 1
        d = here(st)
        if heat(st, d) >= 8 and not st['Over'] and not whole:
            ab = max(('Nerve', 'Reflex'), key=lambda a: st['C']['Scores'][a])
            p, dc = parts(st, ab), 12 + tier(st, d)
            r = rng.randint(1, 20)
            out += dice.check_lines('%s, %s (a sweep: %s is hunting you)' % (st['C']['Name'], ab, d['Power']), r, p, dc)
            if not dice.passed(r, p, dc):                    # H3 3: a failed sweep is a FIGHT; lost, it is the cell
                out += fight.start(st, d['Power'], tier(st, d), '%s\'s people have you boxed in.' % cap(d['Power']))
                break
    if st['Watch'] >= 3:                                 # (a fight begun on the night's last watch is fought at the next dusk)
        new_night(st, out)


def cell_cut(creds):
    """H1 15: the cell takes 20 percent of her creds, 20 at least (all of it if she has less than 20)."""
    return min(creds, max(20, creds * 20 // 100))


def clinic_cut(creds):
    """H1 15: the clinic at three hurts takes 40 creds and a tenth of the rest (what she has, if she has less than 40)."""
    first = min(creds, CLINIC)
    return first + (creds - first) // 10


def near_lines(st):
    """H1 15: the cell and the clinic say their price while she is one step from them."""
    out = []
    if st['Hurt'] == HURT_MAX - 1:
        out.append('One more hurt is the clinic: a night, %d creds and a tenth of the rest (%d as you stand).' % (CLINIC, clinic_cut(st['Creds'])))
    if heat(st) >= 8:
        out.append('%s is hunting you here: a sweep each watch. A fight lost to them is a cell: a night and 20 percent (%d as you stand).' % (
            cap(here(st)['Power']), cell_cut(st['Creds'])))
    return out


def cell(st, power, out):
    """The cell (H1 7; Doc's code, lifted out of spend() so a lost fight ends the same way): a night and a cut."""
    cut = cell_cut(st['Creds'])                          # H1 15, the Cut table: a night and 20 percent (20 at least). Not half.
    st['Creds'] -= cut
    st['Heat'][power] = 4
    st['Watch'] = 3
    out.append('%s picks you up. A night in a cell and a cut of a fifth: %d creds. They know your face now, and they are done with you for a while.' % (cap(power), cut))
    note(st, 'A night in %s\'s cell. It cost %d.' % (power, cut))
    life(st, 'Spent a night in a cell. %s know the face now.' % cap(power))


def fight_round(st, cmd, out):
    """H3 3: one round of a fight, and what its end does: won or broken off, the night goes on; lost to a power, the cell."""
    lines, result = fight.command(st, cmd)
    out += lines
    if not result:
        return
    res = st.pop('FightResult')
    note(st, 'A fight with %s\'s people: %s, in %d round%s.' % (res['Power'], {'won': 'won', 'off': 'broke off', 'lost': 'lost'}[result], res['Rounds'], '' if res['Rounds'] == 1 else 's'))
    life(st, {'won': 'Stood against %s\'s people, and they backed off.', 'off': 'Walked away from a fight with %s\'s people.',
              'lost': 'Went down in a fight with %s\'s people.'}[result] % res['Power'])
    if result == 'lost' and res['Cell']:
        st['Hurt'] = HURT_MAX - 1                             # the cell, not the clinic: they patch her enough to stand ([CHECK] Gandor)
        st['Job'] = None
        st['Screen'] = 'district'
        cell(st, res['Power'], out)
    if st['Watch'] >= 3:
        new_night(st, out)


def new_night(st, out):
    here_power = here(st)['Power']
    for p in list(st['Heat']):
        if p != here_power and st['Heat'][p] > 0:
            st['Heat'][p] -= 1                                  # H1 7: -1 each night you spend outside their districts
    st['Night'] += 1
    st['Watch'] = 0
    st['Mercy'] = 0
    st.pop('NearSaid', None)
    if st['Screen'] in ('room', 'board', 'move'):               # H1 16: after any command that turns the night, the screen is the district
        st['Screen'] = 'district'
    out.append('--- Night %d, dusk. %s' % (st['Night'], ('The bill is due tonight.' if to_bill(st) == 0 else '%d night%s to the bill.' % (to_bill(st), '' if to_bill(st) == 1 else 's'))))
    if (st['Night'] - 1) % 7 == 0:                              # billing night was last night
        week = bad_week(st.get('WeekLost') or [])
        if week:
            life(st, week, night=st['Night'] - 1)
        st['WeekLost'] = []
        due = BILL + st['Owed']
        if st['Creds'] >= due:
            st['Creds'] -= due
            st['Owed'] = 0
            st['Paid'] += 1
            out.append('The bill: %d creds, paid. The deck stays yours another week. You have %d.' % (due, st['Creds']))
            if st.get('MissedRun', 0) >= 2:
                out.append('You are clear. %s' % ('The deck is yours again, and so is the capsule.' if st['MissedRun'] >= 3 else 'The deck is yours again.'))
            st['MissedRun'] = 0
            note(st, 'Paid the bill, %d.' % due)
        else:                                                   # H1 16, the Money table: a missed bill. Never the end.
            took = max(0, st['Creds'] - KEEP)
            still = due - took
            top = LATE_FEE                                      # Gandor H1 17 (12-07 19:14): once per missed bill, on that bill, never on the running total
            st['Owed'] = still + top
            st['Creds'] -= took
            st['MissedRun'] = st.get('MissedRun', 0) + 1
            out.append('The bill: %d creds, and you could not meet it. They take %d and leave you %d to work with. %d is still owed; with a late fee of %d, %d goes on next week.' % (
                due, took, st['Creds'], still, top, st['Owed']))
            if st['MissedRun'] == 2:
                out.append('Two bills missed running: the deck is HELD. No runs until you are clear. Jobs go on.')
            elif st['MissedRun'] >= 3:
                out.append('Three bills missed running: the capsule is LET to someone else. A room is %d a night, here as anywhere, until you are clear.' % ROOM)
            note(st, 'Could not meet the bill. %d owed.' % st['Owed'])
            life(st, 'Could not meet the bill on the deck.')


# ------------------------------------------------------------------ commands
def command(st, cmd):
    out = st['Out'] = []
    c, d = st['C'], here(st)
    if st['Over'] or cmd == 'no':
        return out
    if fight.on(st):
        if cmd.startswith('fight:'):
            fight_round(st, cmd, out)
    elif cmd in ('board', 'room', 'move'):
        st['Screen'] = cmd
    elif cmd == 'back':
        st['Screen'] = 'district'
    elif cmd == 'street':
        r = random.Random('street|%s|%s|%s|%s' % (st['City']['Seed'], d['Id'], st['Night'], st['Watch']))
        unseen = [x for x in st['City']['Districts'] if x['Id'] not in st['Seen']]
        if unseen:
            x = r.choice(unseen)
            st['Seen'].append(x['Id'])
            out.append('A noodle seller talks while she works. "%s? %s, these days. %s runs it. Danger, call it %d of five."' % (x['Name'], cap(x['Mood']), cap(x['Power']), x['Danger']))
            note(st, 'Heard about %s: %s, danger %d, %s.' % (x['Name'], x['Mood'], x['Danger'], x['Power']))
        else:
            best = max(st['City']['Districts'], key=lambda x: pay_for(x, tier(st, x)))
            out.append('You know every district by name now. The talk tonight is that %s pays best, if you can stand it.' % best['Name'])
        spend(st, 1, out)
    elif cmd.startswith('run:') and st['Job'] and st['Job'].get('Run') and st['Job']['Beat'] == 1:
        run_take(st, cmd, out)
    elif cmd.startswith('take:') and left(st) >= 2:
        j = next((x for x in board(st) if x['Key'] == cmd[5:]), None)
        if j and j.get('Run') and left(st) < 3:
            j = None                                     # a run needs the whole night
        if j:
            st['Job'] = dict(j, Beat=0, Misses=0, Short=False, Shaken=False, Marks=[])
            st['Done'].append(j['Key'])
            st['Screen'] = 'job'
            out.append('%s, %s %s. Three beats: the way in, the take, the way out.' % (j['Text'], 'against' if j.get('Run') else 'for', j['Power']))
    elif cmd.startswith('beat:') and st['Job'] and not (st['Job'].get('Run') and st['Job']['Beat'] == 1):
        beat(st, cmd, out)
    elif cmd.startswith('go:') and int(cmd[3:]) in d['Links']:
        x = st['City']['Districts'][int(cmd[3:])]
        w = 2 if 'flooded' in (d['Mood'], x['Mood']) else 1
        st['At'] = x['Id']
        st['Screen'] = 'district'
        first = x['Id'] not in st['Seen']
        if first:
            st['Seen'].append(x['Id'])
        out.append(city_mod.arrive(x))
        out.append('%s runs it. Danger %d. Your heat with them: %s.' % (cap(x['Power']), x['Danger'], heat_word(heat(st, x))))
        if first:
            note(st, 'First time in %s: %s, danger %d. %s runs it.' % (x['Name'], x['Mood'], x['Danger'], cap(x['Power'])))
            life(st, 'First saw %s. %s runs it.' % (x['Name'], cap(x['Power'])))
        spend(st, w, out)
    elif cmd in ('low', 'sleep', 'mend'):
        cost = room_cost(st)
        if cmd == 'mend' and st['Hurt'] and st['Creds'] >= CLINIC:
            st['Creds'] -= CLINIC
            st['Hurt'] = 0
            out.append('A stairwell, a strip light, a steady hand. %d creds. You walk out whole.' % CLINIC)
            spend(st, 1, out)
        elif cmd in ('low', 'sleep') and st['Creds'] >= cost:
            st['Creds'] -= cost
            if cmd == 'low':
                add_heat(st, d['Power'], -2)
                out.append('You stay in, eat noodles, and let %s forget a little. Your heat with them: %s.' % (d['Power'], heat_word(heat(st))))
            else:
                out.append('You sleep. The rain does not.')
            st['Screen'] = 'district'
            spend(st, 0, out, whole=True)
    # three hurts: the clinic takes you in (AH-2's rule stands, H1 5)
    if st['Hurt'] >= HURT_MAX:
        lost = clinic_cut(st['Creds'])                        # H1 15, the Cut table: one night, 40 creds and a tenth. Not half, not two nights.
        st['Creds'] -= lost
        st['Hurt'] = 0
        st['Job'] = None
        st['Screen'] = 'district'
        out.append('You wake in a free clinic. They kept you alive and kept %d creds for the bed. The night is gone.' % lost)
        note(st, 'Woke in a free clinic. It cost %d.' % lost)
        life(st, 'Went down, and woke in a free clinic.')
        spend(st, 0, out, whole=True)
    if st['Creds'] >= GOAL and not st['Over']:
        st['Over'] = 'noticed'
        out.append('%d creds, and people in %s say your street name before you walk in. The city has noticed you. '
                   'That is the end of this frame, and the start of the real trouble.' % (st['Creds'], st['City']['Name']))
        note(st, 'The city noticed.')
        life(st, 'The city noticed.')
    if st['Screen'] == 'district' and not st['Over'] and not fight.on(st):      # H1 15: said once a night, and again when it changes
        near = near_lines(st)
        if near and [l.split('(')[0] for l in near] != st.get('NearSaid'):
            out += near
        st['NearSaid'] = [l.split('(')[0] for l in near]
    return out


def beat(st, cmd, out):
    """One beat of the job: the way and the price were on the button. H1 3-5."""
    j, c = st['Job'], st['C']
    b = j['Beat']
    _, way, price = cmd.split(':')
    ab = dict(ways(j, b)).get(way)
    if not ab or price not in dict(prices(j, b)):
        return
    p, dc = parts(st, ab, way, j['Mood']), dc_for(st, j, b)
    r = roll(st)
    out += dice.check_lines('%s, %s (%s)' % (c['Name'], ab, way), r, p, dc)
    j['Shaken'] = False
    if dice.passed(r, p, dc):
        j['Marks'].append('clean')
        out.append('%s: done clean.' % cap(BEATS[b]))
        note(st, '%s, %s: clean.' % (j['Text'], BEATS[b]))
    elif c['Style'] == 'story' and not st['Mercy']:
        st['Mercy'] = 1
        j['Marks'].append('forgiven')
        out.append('%s goes wrong, and the city looks the other way. Once a night. That was tonight\'s.' % cap(BEATS[b]))
    else:
        j['Misses'] += 1
        j['Marks'].append(price)
        if dice.total(r, p) <= dc - 5:
            j['Shaken'] = True
        if price == 'loud':
            add_heat(st, j['Power'], loud(j))
            out.append('%s goes LOUD. Heat with %s is now %d: %s.' % (cap(BEATS[b]), j['Power'], st['Heat'][j['Power']], heat_word(st['Heat'][j['Power']])))
        elif price == 'hurt':
            st['Hurt'] += 1
            out.append('%s costs you: hurt %d of %d, and -1 to every check until a medic sees it.' % (cap(BEATS[b]), st['Hurt'], HURT_MAX))
        else:
            j['Short'] = True
            out.append('The take comes up SHORT: half the pay.')
        if j['Shaken']:
            out.append('It went badly: the next beat is at -2.')
        note(st, '%s, %s: missed (%s).' % (j['Text'], BEATS[b], price))
    j['Beat'] += 1
    wrap(st, out)


def run_take(st, cmd, out):
    """H1 10: the take of a fixer's job is the run (netrun.py). It takes what the way in gave, and hands back PASSED (a
    clean beat), SHORT (half the pay) or BLOWN (the job is blown). Traced: heat with the power as a LOUD miss."""
    j = st['Job']
    if cmd == 'run:start' and not netrun.running(st):
        mark = j['Marks'][0] if j['Marks'] else 'clean'
        out += netrun.start(st, j['Run'], way_in=mark if mark in ('loud', 'hurt') else 'clean')
        return
    out += netrun.command(st, cmd)
    if netrun.running(st) or 'RunResult' not in st:
        return
    res, s = st.pop('RunResult'), st.pop('RunSummary')
    j['Shaken'] = False
    if res == 'passed':
        j['Marks'].append('clean')
        j['Loot'] = int(s['Loot'])
        note(st, '%s, the take: the run, out with it.' % j['Text'])
        life(st, 'Ran %s\'s system and came out with it.' % j['Power'])
    elif res == 'short':
        j['Misses'] += 1
        j['Short'] = True
        j['Marks'].append('short')
        out.append('The take comes up SHORT: half the pay.')
        note(st, '%s, the take: the run came out short.' % j['Text'])
    else:
        j['Misses'] = 2
        j['Marks'].append('loud' if s['Status'] == 'traced' else 'hurt')
        if s['Status'] == 'traced':
            add_heat(st, j['Power'], loud(j))
            out.append('Heat with %s is now %d: %s.' % (j['Power'], st['Heat'][j['Power']], heat_word(st['Heat'][j['Power']])))
        elif s['Status'] == 'deckfail' and s['Flatline']:      # H4 3: a flatline is a RESTORE (H2 s1), not hurts
            cut = min(st['Creds'], netrun.CLINIC_CUT)
            cut += (st['Creds'] - cut) * netrun.CLINIC_TENTH // 100
            st['Creds'] -= cut
            st['Hurt'] = 0
            st['Restores'] = st.get('Restores', 0) + 1
            out.append('They restore you. You wake in a clinic with the night gone and the bill paid for you: %d creds. Restores: %d.' % (cut, st['Restores']))
            note(st, 'Flatlined in a run. Restored. Restore %d.' % st['Restores'])
            life(st, 'Flatlined in a system, and was brought back.')
        elif s['Status'] == 'deckfail':
            st['Hurt'] += netrun.DECKFAIL_HURT
            out.append('Hurt %d of %d.' % (st['Hurt'], HURT_MAX))
        note(st, '%s, the take: the run was %s.' % (j['Text'], 'traced' if s['Status'] == 'traced' else 'lost'))
    j['Beat'] += 1
    wrap(st, out)


def wrap(st, out):
    """After a beat: two misses and the job is blown; three beats and it is paid. (Doc's code, lifted out of beat() so the
    run can end a job the same way.)"""
    j = st['Job']
    if j['Misses'] >= 2 or j['Beat'] >= 3:
        if j['Misses'] >= 2:
            st['Blown'] += 1
            out.append('Two misses: the job is BLOWN. No pay.')
            if j['Tier'] >= 3:
                st['Hurt'] += 1
                out.append('And at this tier it costs a hurt on the way out: %d of %d.' % (st['Hurt'], HURT_MAX))
            note(st, '%s: blown.' % j['Text'])
            if j['Power'] not in st.setdefault('LostWith', []):        # Gandor 18:39: its own line only the first time with each power
                st['LostWith'].append(j['Power'])
                life(st, 'Took a job %s %s and did not keep it: %s.' % ('against' if j.get('Run') else 'for', j['Power'], j['Text'].rstrip('.')))
            else:
                st.setdefault('WeekLost', []).append(j['Power'])        # the rest are written by the week
        else:
            pay = (j['Pay'] // 2 if j['Short'] else j['Pay']) + int(j.get('Loot', 0))      # a run's side data sells with the job
            st['Creds'] += pay
            if not j['Misses']:
                add_heat(st, j['Power'], -1)
            out.append('PAID: %d creds%s. You have %d. Heat with %s: %s. Hurts: %d.' % (
                pay, ', and a CLEAN job cools you a point' if not j['Misses'] else '', st['Creds'], j['Power'], heat_word(st['Heat'].get(j['Power'], 0)), st['Hurt']))
            note(st, '%s: paid %d.' % (j['Text'], pay))
            st['Kept'] = st.get('Kept', 0) + 1
            if j['Power'] not in st.setdefault('Worked', []):          # the first job kept with each power is a line; the rest are the count
                st['Worked'].append(j['Power'])
                life(st, 'Kept a first job %s %s: %s.' % ('against' if j.get('Run') else 'for', j['Power'], j['Text'].rstrip('.')))
        st['Job'] = None
        st['Screen'] = 'district'
        if j.get('Run'):
            spend(st, 0, out, whole=True)                # H1 10: a run takes the whole night
        else:
            spend(st, 2, out)


def status(st):
    return 'Night %d, %s   %d creds%s   hurt %d/%d   bill in %d%s' % (st['Night'], WATCHES[min(2, st['Watch'])], st['Creds'],
                                                                 ('  (owed %d)' % st['Owed']) if st['Owed'] else '', st['Hurt'], HURT_MAX, to_bill(st),
                                                                 ('   restores %d' % st['Restores']) if st.get('Restores') else '')      # H4 3


def beat_marks(st):
    """The three beat marks for the job screen (Dexter draws them): 'clean', 'loud', 'hurt', 'short', 'forgiven' or ''."""
    j = st['Job']
    return (j['Marks'] + ['', '', ''])[:3] if j else []
