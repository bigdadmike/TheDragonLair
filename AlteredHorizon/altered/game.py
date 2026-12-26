"""game.py - Altered Horizon's core loop, as Gandor ruled it (RULINGS-H1, 12-07). AH-3. Logic only; view/play.py draws.

A night is 3 WATCHES (dusk, deep, grey). In a district you have four doors: THE BOARD, THE STREET, A ROOM, MOVE ON.
A job takes 2 watches and is THREE BEATS: a way in, the take, a way out. For each beat you pick a way (an ability) and
the price of a miss, both on the button with the odds. Heat is PER POWER, which is why you move. The 7th night is the
bill. Nobody dies: three hurts is the clinic, and so is a lost fight.

Built from H1 sections 1-7 and 12, and section 8's moods except feuding. NOT built (H1 9-11): complications and the
fixer's message, the party, the fight, standing, levels.
H1 10, THE RUN, is built (NetRunner, netrun.py): one big job a week from a fixer, from tier 2; its way in and way out are
beats like any job's, its take is Split Horizon's run; it takes the whole night and pays 4 x the tier's pay.
"""
import random

from . import career, city as city_mod, dice, rng
from . import netrun                      # H1 10: the run is THE TAKE of a big job (NetRunner, 12-07)
from . import fight                       # H3 3: the fight, a set piece (NetRunner, 12-07)
from . import trouble                     # AH-24: street trouble (Gandor 11:03, 11:28)
from . import shop                        # 0.1.11: somebody sells programs, and the deck holds four (Gandor, GEM-695)
from . import ending                      # 0.1.11: the ending is a page (Shakespeare, GEM-695)
from . import beats                       # 0.1.18: a line of story for each beat of a job
from . import skills                      # PROTOTYPE
from . import echoes                      # H2 s4: the Echo Cache, first slice (Gandor AH-07)

WATCHES = ('dusk', 'deep', 'grey')
KINDS = {  # the five kinds of work: (the take's ability, verbs, things)   words: Doc's, for Shakespeare
    'get away': ('Reflex', ['Carry', 'Run', 'Slip out with'], ['a sealed case', 'a hot drive', 'a message nobody will write down']),
    'deal': ('Charm', ['Broker', 'Talk down', 'Arrange'], ['a debt', 'a truce for one night', 'a favour between two people who hate each other']),
    'break in': ('Tech', ['Open', 'Lift the take from', 'Go quietly through'], ['a clinic lockbox', 'a transit office after hours', 'a vending wall']),
    'mend': ('Wits', ['Patch up', 'Sit up with', 'Find the dose for'], ['a dock hand', 'a courier with a fever', 'somebody the clinics turned away']),
    'hold': ('Grit', ['Stand the door at', 'Walk home', 'Wait beside'], ['a night market stall', 'a witness', 'a card game that must not be robbed']),
}
# Dexter, by hand on 0.1.12 r2: 'Walk home a night market stall'. These pairs take the next verb of their kind, so no dice move.
NOT_SAID = {('Walk home', 'a night market stall'), ('Walk home', 'a card game that must not be robbed'), ('Stand the door at', 'a witness'),
            ('Go quietly through', 'a clinic lockbox'), ('Go quietly through', 'a vending wall'),
            ('Talk down', 'a truce for one night'), ('Talk down', 'a favour between two people who hate each other')}


def job_words(verbs, verb, thing):
    while (verb, thing) in NOT_SAID:
        verb = verbs[(verbs.index(verb) + 1) % len(verbs)]
    return '%s %s' % (verb, thing)


def job_name(j):
    """The job inside a sentence of the journal: no full stop, and no second thought ('Copy the maintenance log. Yes, really, the way in: clean.')."""
    return j['Text'].replace(' Yes, really.', '').rstrip('.')


WAYS_IN = [('slip', 'Reflex'), ('talk', 'Charm'), ('break', 'Tech'), ('force', 'Grit')]
WAYS_OUT = [('run', 'Reflex'), ('bluff', 'Charm'), ('hold', 'Grit'), ('vanish', 'Wits')]
BEATS = ('the way in', 'the take', 'the way out')
GOAL = 5000          # H1 6: kept as the frame's end only
BILL = 250           # 150 on the deck's loan + 100 for the capsule, each 7th night
TICKET = 150         # H2 s2 (AH-07 step d): a crossing on the Line, 150 creds and one night
COPY_BILL = 10       # H2 s2: the weekly bill +10 for each copy held past the first two
FREE_COPIES = 2
CLEAR_COPY_COST = 120  # AH-07 (act 3): pay a splice clerk to scrub one Gate buffer of you. 0.1.8: 200 -> 120 (Clock, GM_Ruling_GEM-199 s4)
CLEAR_COPY_HEAT = 0    # 0.1.8: the clerk's way is the quiet way; heat with the Transit Authority +1 -> 0 (Clock, GEM-199 s4)

# 0.1.8 (Quill, GEM-203): the life line for a cleared copy follows the player's pronouns when the game knows them
CLEAR_COPY_LIFE = {'she': "Scrubbed a copy of herself off the Gate's archive rail.",
                   'he': "Scrubbed a copy of himself off the Gate's archive rail.",
                   'they': "Scrubbed a copy of themself off the Gate's archive rail.",
                   'default': 'Scrubbed a Gate copy off the archive rail.'}

# 0.1.8 (Quill, GEM-203): WHY NOT lines for a door that shows but cannot be used
WHY_NOT = {'clear_copy_short_creds': 'WHY NOT: the splice clerk wants {cost} creds and you hold {creds}.',
           'clear_copy_no_copies': 'WHY NOT: no extra Gate copy sits on the archive rail to scrub.',
           'clear_copy_wrong_district': 'WHY NOT: only a Transit Authority district keeps a splice clerk on the rail.',
           'clear_copy_no_watch': 'WHY NOT: scrubbing a copy takes 1 watch.',
           'gate_short_creds': 'WHY NOT: a ticket on the Line costs {ticket} creds and you hold {creds}.',
           'gate_new_bill_unpaid': 'WHY NOT: the departures board opens once you have paid one bill here.',
           'gate_wrong_district': "WHY NOT: the Line only leaves from the Transit Authority's Gate district.",
           'sell_no_echo': 'WHY NOT: you hold no confirmed echo about {rival} to sell here.',
           'air_no_echo': 'WHY NOT: you hold no confirmed echo to broadcast on the Open Channel.',
           'room_short_creds': 'WHY NOT: a quiet bed or street medic costs {cost} creds and you hold {creds}.',
           'room_no_watch': 'WHY NOT: this takes {watches} watch; walk the street till the night turns.'}


def why_not(key, **kw):
    return WHY_NOT[key].format(**kw)


def pronoun(st):
    """'she', 'he' or 'they' when the character sheet holds one; None when the game was never told."""
    p = str((st.get('C') or {}).get('Pronouns') or '').lower().split('/')[0].strip()
    return p if p in ('she', 'he', 'they') else None


def can_clear_copy(st, d=None):
    """AH-07 (act 3): clearing a copy opens once you hold at least one copy and stand in a Transit Authority or Lantern Syndicate
    district at Act 3 reach (third city on, three+ copies on the rail, or tier 3+ turf)."""
    d = d or here(st)
    if st.get('Copies', 0) < 1:
        return False
    if d['Power'] not in (city_mod.GATE_HOLDER, 'the Lantern Syndicate'):
        return False
    return st.get('Cities', 1) >= 3 or st.get('Copies', 0) >= 3 or tier(st, d) >= 3


def clear_copy(st, out, free=False):
    """Scrub one Gate copy of you from the Line's archive rail."""
    if st.get('Copies', 0) < 1:
        return False
    st['Copies'] -= 1
    st['ClearedCopies'] = st.get('ClearedCopies', 0) + 1
    if free:
        out.append('On the Transit host, a four-second continuity buffer with your own handle on it. You zero the sector before you jack out. Copies held: %d. Weekly bill: %d.' % (
            st['Copies'], bill_now(st)))
    else:
        out.append('In a back booth behind the shutters, a splice clerk pulls one four-second buffer of you off the archive rail and burns the parity strip. Copies held: %d. Weekly bill: %d.' % (
            st['Copies'], bill_now(st)))
    note(st, 'Cleared a Gate copy. Copies held: %d.' % st['Copies'])
    life(st, CLEAR_COPY_LIFE.get(pronoun(st) or 'default'))
    return True


def bill_now(st):
    """H2 s2: the week's bill, 250, +10 for each copy the Gate holds of you past the first two."""
    return BILL + COPY_BILL * max(0, st.get('Copies', 0) - FREE_COPIES) - (40 if skills.has(st, 'landlord') else 0)


LINE_WORDS = {   # Shakespeare, AH-42: the Gate's words on its doors (H3b s1)
    'new': ' (the Line runs on: nobody on this platform has been there, and the departures board spells it two different ways)',
    'back': ' (back: your face is still on file there, for better or worse)',
    'notyet': ' The Line runs on to %s, the clerk says, once you have paid your way here. One bill. The Line likes to know you stayed.'}

FAR_ARRIVAL = (   # Shakespeare, AH-42 (scribe\\ah42-the-line-words.md): arriving in a far city, one by the city's seed
    "{city} smells of a different ocean. The signs in the Gate hall are in the right letters and the wrong order, and every screen is showing the same face you have never seen, smiling.",
    "You come up out of the Gate into {city} at the wrong hour of the night. The money is the same money. Nothing else is, quite: the street names, the brands, the way people do not look at you.",
    "{city} is where the Line starts to feel long. Nobody here has heard of {first_city}. The kid at the noodle stall asks if it is a real place, and means it.")   # 0.1.8 (Quill, GEM-203): the city you started in


def line(st):
    """AH-41 (RULINGS-H3b s1): where the Line runs from here: [(name, 'gate:<name>')] for every city you hold, then the NEW one
    ('gate:new') once a bill has been paid in the city you stand in. From the first city, before any crossing: the one city across."""
    first = st.get('FirstCity')            # home first, then by name: a save sorts its cities, and the ticket keys changed places after a reload
    held = sorted((k for k in (st.get('Elsewhere') or {}) if k != st['City']['Name']), key=lambda k: (k != first, k))
    out = [(k, 'gate:%s' % k) for k in held]
    if not held or st.get('PaidHere', 0) >= 1:
        out.append((new_city(st)['Name'], 'gate:new'))
    return out


def new_city(st):
    """The Line's next new city from where you stand: never one you hold (H3b s1). The first crossing is H2's other_city, as before."""
    held = set(st.get('Elsewhere') or {}) | {st['City']['Name']}
    known = [st['City']] + [v['City'] for v in (st.get('Elsewhere') or {}).values()]
    return city_mod.own_names(city_mod.other_city(st['City'], avoid=held), {d['Name'] for c in known for d in c['Districts']})


def cross(st, out, to=None):
    """H2 s2: the Gate. The other city's districts, heat, sights and capsule are swapped in; this one's are kept, and its heat cools
    a point a night while you are gone (new_night). The Gate reads you: a copy held. Not a restore: the horizon does not move.
    AH-41 (H3b s1): to = a held city's name, or 'new'; None is H2's old door (a held city if there is one, else the new one)."""
    away = st.setdefault('Elsewhere', {})
    here_city = st['City']
    st.setdefault('FirstCity', here_city['Name'])
    nxt = new_city(st) if to in (None, 'new') else None
    away[here_city['Name']] = {'City': here_city, 'Heat': st['Heat'], 'Seen': st['Seen'], 'Home': st['Home']}
    if to == 'new':
        there = None
    elif to is not None:
        there = away.get(to)
    else:
        there = next((v for k, v in away.items() if k != here_city['Name']), None)
    far = False
    is_new_city = there is None
    if is_new_city:
        there = {'City': nxt or new_city(st), 'Heat': {}, 'Seen': [], 'Home': None}
        st['Cities'] = st.get('Cities', 1) + 1
        far = st['Cities'] >= 3                                     # AH-44 (Shakespeare's AH-42 words): a far city, the third on
    st['PaidHere'] = 0
    away.pop(there['City']['Name'], None)
    st['City'], st['Heat'], st['Seen'] = there['City'], there['Heat'], list(there['Seen'])
    gate = city_mod.gate_id(st['City'])
    st['At'] = gate
    st['Home'] = there['Home'] if there['Home'] is not None else gate
    if gate not in st['Seen']:
        st['Seen'].append(gate)
    clean_paper = skills.clean_papers_ready(st)
    if clean_paper:
        st['CleanPaperBill'] = st['Paid']
        st['Copies'] = st.get('Copies', 0)
    else:
        st['Copies'] = st.get('Copies', 0) + 1
    st['Crossings'] = st.get('Crossings', 0) + 1
    if clean_paper:
        out.append('You stand on the mark for four seconds. Your clean papers clear the scanner before the rail writes you down: no copy is kept. You step off the Line into %s.' % st['City']['Name'])
    else:
        out.append('You stand on the mark for four seconds. The Gate reads you, all of you, and somewhere a copy is kept. You step off the Line into %s.' % st['City']['Name'])
    if far:
        out.append(FAR_ARRIVAL[random.Random('far|%s' % st['City']['Seed']).randrange(len(FAR_ARRIVAL))].replace('{city}', st['City']['Name'])
                   .replace('{first_city}', st.get('FirstCity') or here_city['Name']))
    out.append(walk_in(st, here(st)))
    if echoes.carriers_active_here(st):                             # AH-07: street heat stays behind, Carrier files cross the Line
        out.append('%s On the Carrier trunk behind %s, your file was already here.' % (
            'The street faces are new.' if is_new_city else 'The street faces are the ones you left.', st['City']['Name']))
    if is_new_city:                                                 # AH-07: sYn3rgy's echo on arriving in a new city
        echoes.on_arrival(st, out, clean_paper=clean_paper)
    if st['Copies'] > FREE_COPIES:
        out.append('Copies held: %d. The weekly bill is %d now.' % (st['Copies'], bill_now(st)))
    note(st, 'Crossed the Line to %s%s. Copies held: %d.' % (st['City']['Name'], ' (Clean Papers: no copy)' if clean_paper else '', st['Copies']))
    life(st, 'Crossed to %s through the Gate.' % st['City']['Name'])
CLINIC, ROOM = 40, 20
KEEP = 50            # H1 16: a missed bill leaves her 50 to work with
LATE_FEE = 25        # H1 17: a tenth of one bill, flat, each time one is missed ("three bills and three late fees")
HURT_MAX = 3
HEAT_WORDS = ((8, 'HUNTED'), (5, 'WATCHED'), (3, 'NOTICED'), (0, 'nobody'))


def mend_cost(st):
    """The street medic takes 40. A street medic pays half for their own hurts: the work is theirs, the supplies are not free (Gandor 2026-12-23)."""
    return (CLINIC // 2 if st['C'].get('Edge') == 'medic' else CLINIC) // (2 if skills.has(st, 'own-stitches') else 1)


def whose(power):
    """The Dock Unions' and the Arcology Board's."""
    return power + ("'" if power.endswith('s') else "'s")


def heat_word(n):
    return next(w for lo, w in HEAT_WORDS if n >= lo)


def heat_line(power, n):
    """AH-08 (Shakespeare's AH-9 s3): the word, not the number: 'Heat with the Dock Unions: nobody yet.' / 'NOTICED.'"""
    w = heat_word(n)
    return 'Heat with %s: %s.' % (power, 'nobody yet' if w == 'nobody' else w)


STREET = (                                # AH-08 (Shakespeare's AH-9 s1): eight voices; a night does not hear one twice
    'A noodle seller talks while she works. "{d}? {Mood}, these days. It\'s {p} who run it. Danger, call it {n} of five."',
    'A kid on a delivery bike, not stopping: "{d}? {Mood}. It belongs to {p}. {N} out of five, and I\'d go round."',
    'Two old men at a game board, not looking up: "{d}," says one. "{Mood}," says the other. "{P}," says the first. Neither will give you a number, but one of them holds up {n} finger{s}.',
    'A clinic orderly on a smoke break: "We get a lot from {d} lately. {Mood}. It\'s {p} who run it. Call it a {n}, and bring your own bandages."',
    'A street preacher, between verses: "{d} is {mood}, with {p} sitting on it like a hen. {N} of five, brother. Pray or pay."',
    'A tired courier in a doorway, checking her feet: "{d}? Did a drop there last night. {Mood}. {P}. I\'d call it a {n}. I\'d call it a lot of things."',
    'A busker who works the info in between songs, for a coin: "{d}, {mood}, run by {p}, {n} of five. That one\'s free. The next one\'s a song."',
    'A cop off duty, who should not be talking to you: "{d}. {Mood}. {P}. {N}, and you did not hear it from me."')


NUMBER = ('nothing', 'one', 'two', 'three', 'four', 'five')          # 0.1.18: they talk; '3 of five, brother' was half a sign
START_CITY = 'Port Halloran'   # 0.1.9 (Clock, GM_Ruling_GEM-204 s1): every normal run starts in Port Halloran, the canon home
RANDOM_CITY = False            # 0.1.9: opt in to a seed-picked start city (view/play.py --random-city, or character['RandomCity'])


def new(character, seed=None):
    seed = character['Seed'] if seed is None else seed
    rng.init(seed)
    town = city_mod.generate(seed)
    if not (RANDOM_CITY or character.get('RandomCity')):
        town['Name'] = START_CITY                   # the districts, powers and Carriers are still the seed's own
    st = {'C': character, 'City': town, 'FirstCity': town['Name'], 'At': 0, 'Home': 0, 'Night': 1, 'Watch': 0, 'Creds': 100, 'Heat': {}, 'Hurt': 0,
          'Owed': 0, 'Journal': [], 'Out': [], 'Seen': [0], 'Done': [], 'Over': None, 'Mercy': 0, 'Own': [], 'Screen': 'district',
          'Job': None, 'Paid': 0, 'Blown': 0, 'Life': [], 'CarrierStanding': {}, 'TellerTrust': {}, 'EchoTeller': {}}
    if 'Known' in character:                         # the two skills chosen on the way in; a person made before 0.1.18 has none yet (skills.owed)
        skills.begin(st, character['Known'])
    horizon(st, seed)
    d = here(st)
    st['Told'] = {'%s|%s' % (town['Name'], d['Id']): d['Mood']}
    st['Out'] += ['You step off the night train into %s.' % town['Name'], city_mod.arrive(d), career.last_line(character),
                  'Your capsule is here in %s. The deck is on loan. The bill is %d creds every seventh night.' % (d['Name'], BILL)]
    note(st, 'Arrived in %s, %s district. It is run by %s.' % (town['Name'], d['Name'], d['Power']))
    life(st, 'Stepped off the night train into %s. %s, working as %s.' % (town['Name'], career.ROOTS[character['Root']][0], career.a_job(character)))
    life(st, 'First saw %s. It is run by %s.' % (d['Name'], d['Power']))
    return st


def cap(s):
    return s[0].upper() + s[1:]


def here(st):
    return st['City']['Districts'][st['At']]


def walk_in(st, x):
    """0.1.18: the street in full the first time you see it in this mood, and in a line after that."""
    told, key = st.setdefault('Told', {}), '%s|%s' % (st['City']['Name'], x['Id'])
    again = told.get(key) == x['Mood']
    told[key] = x['Mood']
    return city_mod.arrive(x, again)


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
    each power (later ones are one line a week, on billing night: bad_week), a fight, a run, the clinic, a bill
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
    head += skills.page(st)
    head.append('Jobs kept %d, blown %d. Bills paid %d.' % (st.get('Kept', 0), st.get('Blown', 0), st.get('Paid', 0)))
    return head, list(st.get('Life', [])) or ['Nothing yet. The city has not noticed you.']


def deck_held(st):
    """H1 16: two bills missed running: the deck is held, no runs, until the bill is clear."""
    return st.get('MissedRun', 0) >= 2


def on_a_job(st):
    """In the middle of a job, its deck page included (0.1.11): no walking off."""
    return bool(st['Job']) and st['Screen'] in ('job', 'deck')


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


PAY = {1: 100, 2: 150, 3: 250, 4: 380, 5: 540}            # 0.1.11 (Gandor, GEM-695 s1): danger pays. It was 50 + 50 a tier


def pay_for(d, t):
    p = PAY[t]
    return int(p * {'booming': 1.25, 'starving': 0.75, 'quiet - too quiet': 2}.get(d['Mood'], 1))


def aired_pay(st, d, pay):
    """H2 s4 BROADCAST IT: a job against a power whose secret was aired in the last seven nights pays +25 %."""
    return int(pay * echoes.BROADCAST_PAY) if echoes.aired(st, d['Power']) else pay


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
            out.append({'Key': key, 'Kind': kind, 'Ability': ab, 'Text': job_words(verbs, r.choice(verbs), r.choice(things)),
                        'Tier': tier(st, d), 'Pay': aired_pay(st, d, pay_for(d, tier(st, d))), 'In': ins, 'Out': outs, 'Power': d['Power'], 'Mood': d['Mood']})
    o = None if deck_held(st) else netrun.offer(st, d)   # H1 10: one run a week, by a fixer, from tier 2; last on the board. H1 16: not while the deck is held
    if o:
        out.append({'Key': o['Key'], 'Kind': 'run', 'Ability': 'Tech', 'Text': 'A fixer\'s run on the %s. %s' % (o['System']['Name'], o['System']['Brief'].rstrip('.')),
                    'Tier': o['Tier'], 'Pay': aired_pay(st, d, netrun.RUN_PAYS * pay_for(d, o['Tier'])), 'In': r.sample(WAYS_IN, 3), 'Out': r.sample(WAYS_OUT, 3),
                    'Power': d['Power'], 'Mood': d['Mood'], 'Run': o})
    return out


def ways(job, beat):
    """[(name, ability)] for a beat of this job."""
    if beat == 0:
        return job['In']
    if beat == 1:
        return [(job['Kind'], job['Ability'])] + ([('steady hands', 'Nerve')] if job['Ability'] != 'Nerve' else [])
    return job['Out']


def parts(st, ability, way='', mood='', power=''):
    """H1 4: ability modifier + 2 trained + 2 if it is your line of work's ability; Story +2; each hurt -1; festive talk and bluff +2;
    AH-07: Carrier standing file bonus/flag across cities on talk/bluff/deal."""
    c = st['C']
    p = [(career.mod(c['Scores'][ability]), ability), (2, 'trained')]
    if career.EDGES[c['Edge']][1] == ability:
        p.append((2, career.EDGES[c['Edge']][0]))
    p.extend(skills.part(st, way))
    if c['Style'] == 'story':
        p.append((2, 'story setting'))
    if way == 'sweep' and skills.has(st, 'soft-steps'):
        p.append((3, 'Soft Steps'))
    if way == 'run program' and skills.has(st, 'quick-fingers'):
        p.append((1, 'Quick Fingers'))
    hurt = st['Hurt'] - (1 if skills.has(st, 'thick-skin') else 0)
    if hurt > 0:
        p.append((-hurt, 'hurt'))
    if mood == 'festive' and way in ('talk', 'bluff'):
        p.append((2, 'the festival'))
    if st['Job'] and st['Job'].get('Shaken'):
        p.append((-2, 'the last beat went badly'))
    pw = power or (st['Job']['Power'] if st.get('Job') else '')
    if pw:
        p.extend(echoes.carrier_parts_for(st, pw, way))
    return p


def dc_for(st, job, beat):
    """H1 4: DC 10 + tier; Master +1; +1 for each 3 heat with the power; curfew: the way in is a tier harder after dusk."""
    dc = 10 + job['Tier'] + skills.push(st) + (1 if st['C']['Style'] == 'master' else 0) + st['Heat'].get(job['Power'], 0) // 3
    if beat == 0 and job['Mood'] == 'curfewed' and st['Watch'] >= 1:
        dc += 1
    return dc


def loud(job):
    return 1 + (job['Tier'] + 1) // 2 + (1 if job['Mood'] == 'watched' else 0) - (1 if job.get('Quiet') else 0)


def prices(job, beat):
    return [('loud', 'LOUD: heat +%d' % loud(job)), ('hurt', 'HURT: -1 to every check')] + (
        [('short', 'SHORT: half the pay')] if beat == 1 else [])


# ------------------------------------------------------------------ what you can do
def options(st):
    """[(text, command)]. Every button says its watches; a button that rolls says its odds and the price of a miss.
    A door you cannot use says why, with the command 'no' (H1 12: a WHY NOT line)."""
    if st['Over']:
        return list(zip(ending.buttons(), ('new', 'life')))
    if skills.waiting(st):
        return skills.picks(st)
    if st.get('Strike') and echoes.strikable(st):         # THE LAST THREE: the player picks what the restore takes (AH-07)
        names = {'RU': 'rumour', 'WI': 'witness', 'RE': 'record'}
        return [('Let it go: %s (%s, %s)' % (echoes._say(echoes.by_id(e), st), names[echoes.by_id(e)['Grade']], echoes.cache(st)[e]), 'strike:%s' % e)
                for e in echoes.strikable(st)]
    if fight.on(st):                                     # H3 3: in a fight, only the fight
        return fight.options(st)
    d, scr = here(st), st['Screen']
    if scr == 'deck':
        return shop.deck_options(st)
    if scr == 'shop':
        return shop.shop_options(st, d)
    if scr == 'job' and st['Job']:
        j, b = st['Job'], st['Job']['Beat']
        if j.get('PendingMiss'):
            pm = j['PendingMiss']
            return [('Call in a marker (%s): turn this miss into a pass that is LOUD (heat +%d with %s).' % (skills.marker_rate_words(), loud(j), j['Power']), 'marker:use'),
                    ('Take the miss (%s).' % dict(prices(j, b))[pm['Price']], 'marker:no')]
        if j.get('Run') and b == 1:                      # the take of a fixer's job is the run itself
            return netrun.options(st) if netrun.running(st) else [(netrun.jack_in_words(st, j), 'run:start')] + shop.deck_door(st)
        out = []
        for way, ab in ways(j, b):
            p = parts(st, ab, way, j['Mood'])
            for key, label in prices(j, b):
                out.append(('%s (%s, %d%%). A miss: %s.' % (way.capitalize(), ab, dice.odds(p, dc_for(st, j, b)), label), 'beat:%s:%s' % (way, key)))
        lev = echoes.levers(st, j['Power'])                 # H2 s4 LEVERAGE, play it (Gandor AH-07): a talk or bluff beat passes, no roll
        for way, ab in ways(j, b):
            if way in ('talk', 'bluff') and lev:
                out.append(('%s, and play what you know about %s (an echo, spent): it passes, no roll.' % (way.capitalize(), j['Power']), 'lever:%s:%s' % (way, lev[0])))
        return out
    if scr == 'board':
        out = []
        for j in board(st):
            best = [max(dice.odds(parts(st, ab, w, j['Mood'], j['Power']), dc_for(st, j, b)) for w, ab in ways(j, b)) for b in range(3)]
            if j.get('Run'):                             # H1 10: the whole night, 4 x the tier's pay; the take is the run
                text = '%s. Tier %d, pays %d and what the side data sells for, THE WHOLE NIGHT. Your best odds: in %d%%, out %d%%; the take is a run.%s' % (
                    j['Text'], j['Tier'], j['Pay'], best[0], best[2], netrun.long_odds(st, j['Run']))
                out.append((text, 'take:%s' % j['Key']) if left(st) >= 3 else (text + ' WHY NOT: it needs the whole night, from dusk.', 'no'))
                continue
            text = '%s. Tier %d, pays %d, 2 watches. Your best odds: in %d%%, the take %d%%, out %d%%.' % (j['Text'], j['Tier'], j['Pay'], best[0], best[1], best[2])
            out.append((text, 'take:%s' % j['Key']) if left(st) >= 2 else (text + ' WHY NOT: it needs 2 watches and %d is left tonight.' % left(st), 'no'))
        if not deck_held(st) and netrun.spent(st, d):        # Dexter, by hand on 0.1.12: she bought a 200 cred breaker the night after her run, and no board said why there was nothing to use it on
            out.append(('A fixer\'s run. WHY NOT: you have done this week\'s, and they pay for one a week. The next is on a board from night %d.' % netrun.next_run_night(st), 'no'))
        if deck_held(st):
            out.append(('The fixers have nothing for you: your deck is HELD until the bill is clear. WHY NOT: two bills missed running.', 'no'))
        if not out:
            out.append(('The board is bare tonight. It is new each night.', 'no'))
        return out + shop.door(st, d) + shop.deck_door(st) + [('Back to the street corner.', 'back')]
    if scr == 'room':
        cost = room_cost(st)
        what = 'your capsule' if not cost else 'a room, %d creds' % cost
        out = []
        if st['Creds'] >= cost:
            out.append(('Lie low in %s. (the rest of the night; heat with %s -2)' % (what, d['Power']), 'low'))
            out.append(('Sleep till dusk in %s. (ends the night)' % what, 'sleep'))
        else:
            out.append(('A room here is %d creds and you have %d. WHY NOT: %s' % (cost, st['Creds'], 'your capsule is let until the bill is clear. Earn it on the board, or walk the street till the night turns.'
                                                                                 if st.get('MissedRun', 0) >= 3 else 'go home to your capsule, or earn it.'), 'no'))
        if st.get('Echoes'):
            out.append(('Go through your echoes. (%d held, %d grey, %d broken; no time)' % echoes.counts(st), 'cache'))
        if 'Horizon' in st and not st['HorizonKnown']:
            out.append(('A clinic reading: how many more times they can bring you back. (%d creds, 1 watch)' % READING, 'reading') if st['Creds'] >= READING else
                       ('A clinic reading is %d creds and you have %d.' % (READING, st['Creds']), 'no'))
        if st['Hurt']:
            cost = mend_cost(st)
            if st['C'].get('Edge') == 'medic':
                out.append(('Mend yourself. (%d creds of supplies, 1 watch; your hurts go)' % cost, 'mend') if st['Creds'] >= cost else
                           ('Mending yourself takes %d creds of supplies and you have %d.' % (cost, st['Creds']), 'no'))
            else:
                out.append(('See the street medic. (%d creds, 1 watch; your hurts go)' % cost, 'mend') if st['Creds'] >= cost else
                           ('The street medic wants %d creds and you have %d.' % (cost, st['Creds']), 'no'))
        return out + [('Back to the street corner.', 'back')]
    if scr == 'move':
        out = []
        for n in d['Links']:
            x = st['City']['Districts'][n]
            w = 2 if 'flooded' in (d['Mood'], x['Mood']) else 1
            gate = ' The Gate is there, and the Line out of the city.' if n == city_mod.gate_id(st['City']) else ''       # GEM-707: something in the first city points to it
            know = ('%s, danger %d, run by %s, your heat there: %s' % (x['Mood'].replace(' -', ','), x['Danger'], x['Power'], heat_word(heat(st, x)))) if n in st['Seen'] else unseen(x)
            out.append(('%s: %s.%s (%d watch%s)' % (x['Name'], know, gate, w, '' if w == 1 else 'es'), 'go:%d' % n))
        return out + [('Back to the street corner.', 'back')]
    # the district: the same four doors, always (H1 2); and, when you hold something its rival wants, a fifth (H2 s4 SELL IT)
    sell = echoes.sellable(st, d['Power'])
    blocked = []                                         # 0.1.8: doors here you cannot use yet, each with its WHY NOT, after the four
    extra = [('SELL what you know about %s to %s: %d creds, your heat with %s %d. (1 watch; the echo is spent)' % (
        echoes.RIVALS[d['Power']], d['Power'], echoes.SELL_PER_DANGER * d['Danger'], d['Power'], echoes.SELL_HEAT), 'sell:%s' % sell[0])] if sell and left(st) >= 1 else []
    if d['Id'] == city_mod.gate_id(st['City']) and st['Creds'] < TICKET:          # 0.1.8 (Quill, GEM-203): the Gate, out of reach
        blocked += [('THE GATE: ' + why_not('gate_short_creds', ticket=TICKET, creds=st['Creds']), 'no')]
    if d['Id'] == city_mod.gate_id(st['City']) and st['Creds'] >= TICKET and left(st) >= 1:     # H2 s2: the Gate (AH-07 step d)
        held_note = (' (copies held: %d; past %d, the bill is +%d a week each)' % (st.get('Copies', 0), FREE_COPIES, COPY_BILL)) if st.get('Copies') else ''
        ln = line(st)
        copy_words = 'Clean Papers: this crossing leaves no copy' if skills.clean_papers_ready(st) else 'The Gate keeps a copy of you'
        for i, (name, c) in enumerate(ln):              # AH-41 (H3b s1): every city you hold, and the new one when it is open;
            extra += [('THE GATE: a ticket on the Line to %s%s, %d creds and the night. %s%s.' % (   # the first keeps
                name, LINE_WORDS['new'] if c == 'gate:new' else LINE_WORDS['back'], TICKET, copy_words, held_note if i == 0 else ''), 'gate' if i == 0 else c)]   # H2's 'gate'
                                                                # 0.1.8 (GEM-201): the copies note once, on the first ticket
        if ln and not any(c == 'gate:new' for _, c in ln):  # AH-44 (AH-42's words): the one-bill gate, said on the Gate's first door
            extra[-len(ln)] = (extra[-len(ln)][0] + LINE_WORDS['notyet'] % new_city(st)['Name'], extra[-len(ln)][1])

    if left(st) >= 1 and can_clear_copy(st, d) and st['Creds'] >= CLEAR_COPY_COST:   # AH-07 (act 3): clearing a Gate copy
        next_bill = BILL + COPY_BILL * max(0, st['Copies'] - 1 - FREE_COPIES)
        extra += [('CLEAR A COPY: pay a splice clerk %d creds to scrub one Gate buffer of you (copies %d to %d, weekly bill %d; heat with %s +1; 1 watch).' % (
            CLEAR_COPY_COST, st['Copies'], st['Copies'] - 1, next_bill, city_mod.GATE_HOLDER), 'clear:copy')] if CLEAR_COPY_HEAT else [(
            'CLEAR A COPY: pay a splice clerk %d creds to scrub one Gate buffer of you (copies %d to %d, weekly bill %d; no heat; 1 watch).' % (
                CLEAR_COPY_COST, st['Copies'], st['Copies'] - 1, next_bill), 'clear:copy')]
    elif can_clear_copy(st, d):                          # 0.1.8 (Quill, GEM-203): the clerk is here, but not for you yet
        blocked += [('CLEAR A COPY: the splice clerk is in. ' + (why_not('clear_copy_no_watch') if left(st) < 1 else
                   why_not('clear_copy_short_creds', cost=CLEAR_COPY_COST, creds=st['Creds'])), 'no')]
    elif d['Power'] in (city_mod.GATE_HOLDER, 'the Lantern Syndicate') and st.get('ClearedCopies') and not st.get('Copies'):
        blocked += [('CLEAR A COPY: ' + why_not('clear_copy_no_copies'), 'no')]
    if left(st) >= 1:                                    # H2 s4 BROADCAST IT, in a district the Open Channel runs
        extra += [('BROADCAST what you know about %s through the Open Channel: their jobs pay +25%% for %d nights; your heat with %s +%d. (1 watch; the echo is spent)' % (
            p, echoes.BROADCAST_NIGHTS, p, echoes.BROADCAST_HEAT), 'air:%s' % eid) for p, eid in sorted(echoes.broadcastable(st, d['Power']).items())]
    # the four doors keep their numbers whatever else opens (Dexter, by hand on 0.1.12: 1 was the board, then 1 was a ticket out of the city)
    return [('THE BOARD: %s work tonight.' % whose(d['Power']), 'board'),      # H4 7: "the Dock Unions'"

            ('THE STREET: listen for a rumour. (1 watch)', 'street'),
            ('A ROOM: lie low, mend, sleep.', 'room'),
            ('MOVE ON: the joined districts.', 'move')] + extra + blocked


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
    said = len(out)
    for _ in range(n):
        st['Watch'] += 1
        said = len(out)
        d = here(st)
        if st['Hurt'] >= HURT_MAX:                           # GEM-541: at three hurts the clinic has her; no sweep and no trouble finds her
            continue
        if heat(st, d) >= 8 and not st['Over'] and not whole:
            ab = max(('Nerve', 'Reflex'), key=lambda a: st['C']['Scores'][a])
            p, dc = parts(st, ab, 'sweep'), 12 + tier(st, d) + skills.push(st)
            r = rng.randint(1, 20)
            out += dice.check_lines('%s, %s (a sweep: you are being hunted by %s)' % (st['C']['Name'], ab, d['Power']), r, p, dc)
            if not dice.passed(r, p, dc):                    # H3 3: a failed sweep is a FIGHT; lost, it is the clinic and a restore
                out += fight.start(st, d['Power'], tier(st, d), '%s people have you boxed in.' % cap(whose(d['Power'])))
                break
        elif not whole and trouble.check(st, d, tier(st, d), out):   # AH-24: the third source, street trouble (Gandor 11:03)
            break
    if st['Watch'] >= 3:                                 # (a fight begun on the night's last watch is fought at the next dusk)
        late = out[said:] if fight.on(st) else []        # 0.1.18 (Duet, by hand): the night and its bill are said first, then who steps
        if late:                                         # out of the rain: it read 'A FIGHT', then the bill, then the fight
            del out[said:]
            st['Fight']['Back'] = 'district'
        new_night(st, out)
        out += late


def clinic_cut(creds):
    """H1 15: the clinic at three hurts takes 40 creds and a tenth of the rest (what she has, if she has less than 40)."""
    first = min(creds, CLINIC)
    return first + (creds - first) // 10


def near_lines(st):
    """H1 15: the clinic says its price while she is one step from it."""
    out = []
    if st['Hurt'] == HURT_MAX - 1:
        out.append('One more hurt is the clinic: a night, %d creds and a tenth of the rest (%d as you stand).' % (CLINIC, clinic_cut(st['Creds'])))
    if heat(st) >= 8:
        out.append('You are being hunted here by %s: a sweep each watch. Lose a fight to them and you wake in the clinic: a restore, a night, %d creds and a tenth of the rest (%d as you stand).' % (
            here(st)['Power'], CLINIC, clinic_cut(st['Creds'])))
    return out


def fight_round(st, cmd, out):
    """H3 3: one round of a fight, and what its end does: won or broken off, the night goes on; lost, the clinic and a restore."""
    lines, result = fight.command(st, cmd)
    out += lines
    if not result:
        return
    res = st.pop('FightResult')
    foe = {'A mugger crew': 'a mugger crew', 'A rival runner': 'a rival runner'}.get((res.get('Trouble') or {}).get('Kind'), whose(res['Power']) + ' people')   # Dexter: her life said the Night Markets where it was three men with pipes
    note(st, 'A fight with %s: %s, in %d round%s.' % (foe, {'won': 'won', 'off': 'broke off', 'lost': 'lost'}[result], res['Rounds'], '' if res['Rounds'] == 1 else 's'))
    life(st, {'won': 'Stood against %s, and they backed off.', 'off': 'Walked away from a fight with %s.',
              'lost': 'Went down in a fight with %s.'}[result] % foe)
    if result == 'won' and res.get('Trouble'):               # AH-24 (Gandor 11:28): a won street trouble pays
        trouble.won(st, res['Trouble'], res['Power'], out)
    if result == 'lost':                                      # Gandor AH-01 ruling 2: down with nobody to take her = a flatline brought back (H2 s1)
        cut = min(st['Creds'], netrun.CLINIC_CUT)
        cut += (st['Creds'] - cut) * netrun.CLINIC_TENTH // 100
        restore(st, cut, out, 'Went down in a fight.')
        st['Job'] = None
        st['Screen'] = 'district'
        spend(st, 0, out, whole=True)                         # the night is gone, as the clinic's
        return
    if st['Watch'] >= 3:
        new_night(st, out)


def new_night(st, out):
    paid = st['Paid']
    here_power = here(st)['Power']
    for p in list(st['Heat']):
        if (p != here_power or (skills.has(st, 'cold-trail') and st['Night'] % 2 == 0)) and st['Heat'][p] > 0:
            st['Heat'][p] -= 1                                  # H1 7: -1 each night you spend outside their districts
    for kept in (st.get('Elsewhere') or {}).values():           # H2 s2: heat stays in its city and cools a point a night while you are gone
        for p in list(kept['Heat']):
            if kept['Heat'][p] > 0:
                kept['Heat'][p] -= 1
    st['Night'] += 1
    st['Watch'] = 0
    st['Mercy'] = 0
    st.pop('NearSaid', None)
    if st['Screen'] in ('room', 'board', 'move', 'shop', 'deck'):               # H1 16: after any command that turns the night, the screen is the district
        st['Screen'] = 'district'
    out.append('--- Night %d, dusk. %s' % (st['Night'], ('The bill is due tonight.' if to_bill(st) == 0 else '%d night%s to the bill.' % (to_bill(st), '' if to_bill(st) == 1 else 's'))))
    if (st['Night'] - 1) % 7 == 0:                              # billing night was last night
        week = bad_week(st.get('WeekLost') or [])
        if week:
            life(st, week, night=st['Night'] - 1)
        st['WeekLost'] = []
        due = bill_now(st) + st['Owed']
        if st['Creds'] >= due:
            st['Creds'] -= due
            st['Owed'] = 0
            st['Paid'] += 1
            st['PaidHere'] = st.get('PaidHere', 0) + 1          # AH-41 (H3b s1): a new city opens after one bill paid where you stand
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
        change_moods(st, out)
    gate_line(st, out)
    if st['Paid'] > paid:                                       # said last, so it stands over the three
        skills.paid(st, out)


def unseen(x):
    """What people say of a district she has not seen (Gandor by hand: nothing told her that the short road went to danger 4). No number: the street's
    rumours still give that. Shakespeare's words."""
    return 'not seen yet. %s, they say' % ('Quiet' if x['Danger'] <= 2 else 'Rough' if x['Danger'] == 3 else 'People come back from there poorer')


def gate_line(st, out):
    """GEM-707: once in a life, at a dusk she could buy a ticket and has never left: where the Gate is, by name, and what it costs.
    From the first bill she has paid (Shakespeare, Oracle: 'You could leave' weighs more then)."""
    if not st['Paid'] or st.get('GateSaid') or st.get('Elsewhere') or st['Creds'] < TICKET + ROOM or here(st)['Id'] == city_mod.gate_id(st['City']):
        return
    st['GateSaid'] = True
    d = st['City']['Districts'][city_mod.gate_id(st['City'])]
    out.append(shop.MORE['gate'].format(district=d['Name'], ticket=TICKET))
    note(st, 'The Gate is in %s. A ticket on the Line is %d.' % (d['Name'], TICKET))


MOVERS = 3                                               # 0.1.11 (Gandor, GEM-695 s2): the city changes its mind
PASSING = ('booming', 'quiet - too quiet')               # what pays most never stays


def _and(xs):
    return ', '.join(xs[:-1]) + ' and ' + xs[-1] if len(xs) > 1 else xs[0]


def change_moods(st, out):
    """The morning of each bill: three districts of the city she stands in get a new mood, every booming and every too-quiet one
    among them (all of those, when there are more than three). Never the mood it had. Its own dice."""
    r = random.Random('moods|%s|%s' % (st['City']['Seed'], st['Night']))
    town = st['City']['Districts']
    go = [d for d in town if d['Mood'] in PASSING]
    rest = [d for d in town if d['Mood'] not in PASSING]
    go += r.sample(rest, max(0, min(len(rest), MOVERS - len(go))))
    for d in go:
        d['Mood'] = r.choice([m for m in city_mod.MOODS if m != d['Mood']])
    go.sort(key=lambda d: d['Id'] not in st['Seen'])      # the ones she knows first
    say = shop.words('bill_morning')
    names, told, moods = {}, [], []
    for d in go:                                          # two alike in one breath: the second says 'too' (Shakespeare)
        told.append(say['mood_again' if d['Mood'] in moods else 'mood'][d['Mood']])
        moods.append(d['Mood'])
    for k, d, words in zip('abc', go, told):
        names[k], names['mood_' + k] = d['Name'], words
    week = (st['Night'] - 1) // 7                         # no line twice running; from her own seed, so not after a night on the Line either (0.1.12)
    line = say['line'][(random.Random('talk|%s' % st['C']['Seed']).randrange(99) + week) % len(say['line'])]
    if ', {b}' in line:                                   # 0.1.18: 'Glass Harbor has gone quiet, and nobody likes it, and Rust Spire ...': one breath, so shorter
        names = {k: v.replace('has gone quiet, and nobody likes it', 'has gone too quiet') for k, v in names.items()}
    out.append(line.format(**names) +
               (' And %s.' % _and(['%s %s' % (d['Name'], w.replace('has gone quiet, and nobody likes it', 'has gone too quiet'))
                                     for d, w in zip(go[3:], told[3:])]) if go[3:] else ''))    # one sentence, not 'And ... And ... And ...'


# ------------------------------------------------------------------ commands
def command(st, cmd):
    out = st['Out'] = []
    c, d = st['C'], here(st)
    if st['Over'] or cmd == 'no':
        return out
    if skills.waiting(st):
        skills.choose(st, cmd, out)
        return out
    if st.get('Strike') and echoes.strikable(st):         # THE LAST THREE: nothing else until the pick is made
        if cmd.startswith('strike:') and echoes.strike(st, cmd[7:], out):
            st['Strike'] = False
            note(st, 'A restore took an echo.')
        else:
            out.append('First choose what the restore takes.')
        return out
    st['Strike'] = False
    if st.get('Job') and st['Job'].get('PendingMiss'):
        resolve_marker(st, cmd, out)
    elif fight.on(st):
        if cmd.startswith('fight:'):
            fight_round(st, cmd, out)
    elif cmd in ('board', 'room', 'move') and not on_a_job(st):
        st['Screen'] = cmd
    elif cmd == 'back' and st['Screen'] == 'deck':       # 0.1.11: the deck's page goes back to where it was opened
        st['Screen'], st['RunPage'] = st.pop('DeckFrom', 'board'), 0
    elif cmd == 'back' and st['Screen'] == 'shop':
        if st.pop('ShopLook', None) is None:             # with a program in hand, Back puts it down
            st['Screen'], st['RunPage'] = 'board', 0
    elif cmd == 'back' and not on_a_job(st):
        st['Screen'] = 'district'
    elif cmd == 'shop' and st['Screen'] == 'board' and d['Danger'] >= shop.FROM_DANGER:
        st['Screen'], st['RunPage'] = 'shop', 0
        st.pop('ShopLook', None)
        out += shop.arrive(st, d)
    elif cmd.startswith('look:') and st['Screen'] == 'shop' and any(p['Id'] == cmd[5:] for p in shop.stock(st, d)):
        st['ShopLook'] = cmd[5:]
    elif cmd == 'deck' and st['Screen'] in ('board', 'shop', 'job') and shop.deck_door(st) and not netrun.running(st):
        st['DeckFrom'], st['Screen'], st['RunPage'] = st['Screen'], 'deck', 0
        if st.get('DeckSaid') != st['Night']:             # 0.1.12 (NetRunner): once a night, not each time it is opened
            st['DeckSaid'] = st['Night']
            out.append('%s %s' % (shop.words('load', 'title'), shop.words('load', 'body')))
    elif cmd == 'page:more' and st['Screen'] in ('shop', 'deck'):
        st['RunPage'] = int(st.get('RunPage', 0)) + 1
    elif cmd.startswith('buy:') and st['Screen'] == 'shop':
        if shop.buy(st, d, cmd[4:], out):
            st.pop('ShopLook', None)
            note(st, 'Bought %s for %d.' % (shop.by_id(cmd[4:])['Name'], shop.PRICES[cmd[4:]]))
            if not shop.stock(st, d):
                out.append(shop.words('seller', 'own_all'))
    elif cmd.startswith('load:') and st['Screen'] == 'deck':
        shop.load(st, cmd[5:])
    elif cmd == 'street':
        r = random.Random('street|%s|%s|%s|%s' % (st['City']['Seed'], d['Id'], st['Night'], st['Watch']))
        unseen = [x for x in st['City']['Districts'] if x['Id'] not in st['Seen']]
        if unseen:
            x = r.choice(unseen)
            st['Seen'].append(x['Id'])
            if st.get('StreetNight') != st['Night']:
                st['StreetNight'], st['StreetHeard'] = st['Night'], []
            vi = r.choice([i for i in range(len(STREET)) if i not in st['StreetHeard']] or list(range(len(STREET))))
            st['StreetHeard'].append(vi)
            out.append(STREET[vi].format(d=x['Name'], mood=x['Mood'].replace(' -', ','), Mood=cap(x['Mood'].replace(' -', ',')), p=x['Power'], P=cap(x['Power']), n=NUMBER[x['Danger']], N=cap(NUMBER[x['Danger']]),
                                          s='' if x['Danger'] == 1 else 's'))
            note(st, 'Heard about %s: %s, danger %d, %s.' % (x['Name'], x['Mood'], x['Danger'], x['Power']))
            teller = echoes.TELLERS[vi]
        else:
            best = max(st['City']['Districts'], key=lambda x: pay_for(x, tier(st, x)))
            out.append('You know every district by name now. The talk tonight is that %s pays best, if you can stand it.' % best['Name'])
            teller = echoes.TELLERS[r.randrange(len(echoes.TELLERS))]
        echoes.hear(st, d['Power'], out, teller=teller)  # H2 s4: a watch of bar talk gives a rumour, remembered by its teller
        spend(st, 1, out)
    elif cmd.startswith('run:') and st['Job'] and st['Job'].get('Run') and st['Job']['Beat'] == 1:
        run_take(st, cmd, out)
    elif cmd.startswith('take:') and left(st) >= 2:
        j = next((x for x in board(st) if x['Key'] == cmd[5:]), None)
        if j and j.get('Run') and left(st) < 3:
            j = None                                     # a run needs the whole night
        if j:
            st['Job'] = dict(j, **({'Quiet': 1} if skills.has(st, 'quiet-miss') else {}), Beat=0, Misses=0, Short=False, Shaken=False, Marks=[])
            st['Done'].append(j['Key'])
            st['Screen'] = 'job'
            out.append(('%s It is against %s.' % (j['Text'] if j['Text'][-1:] in '.!?' else j['Text'] + '.', j['Power']) if j.get('Run') else '%s, for %s.' % (j['Text'], j['Power'])) +
                       ' Three beats: the way in, the take, the way out.')
    elif cmd.startswith('beat:') and st['Job'] and not (st['Job'].get('Run') and st['Job']['Beat'] == 1):
        beat(st, cmd, out)
    elif cmd.startswith('lever:') and st['Job'] and not (st['Job'].get('Run') and st['Job']['Beat'] == 1):
        lever(st, cmd, out)
    elif cmd.startswith('go:') and int(cmd[3:]) in d['Links'] and not on_a_job(st):
        x = st['City']['Districts'][int(cmd[3:])]
        w = 2 if 'flooded' in (d['Mood'], x['Mood']) else 1
        st['At'] = x['Id']
        st['Screen'] = 'district'
        first = x['Id'] not in st['Seen']
        if first:
            st['Seen'].append(x['Id'])
        out.append(walk_in(st, x))
        out.append('It is run by %s. Danger %d. Your heat with them: %s.' % (x['Power'], x['Danger'], heat_word(heat(st, x))))
        if first:
            note(st, 'First time in %s: %s, danger %d. It is run by %s.' % (x['Name'], x['Mood'], x['Danger'], x['Power']))
            life(st, 'First saw %s. It is run by %s.' % (x['Name'], x['Power']))
        spend(st, w, out)
    elif cmd.startswith('sell:') and cmd[5:] in echoes.sellable(st, d['Power']) and left(st) >= 1:
        eid = cmd[5:]
        e = echoes.by_id(eid)
        pay = echoes.SELL_PER_DANGER * d['Danger']
        echoes.spend(st, eid)
        st['Creds'] += pay
        out.append('In a back room that smells of solder, someone who works for %s listens to what you know: %s They pay %d creds, and write your face down next to it.' % (d['Power'], echoes._say(e, st), pay))   # Shakespeare 11:27
        was = st['Heat'].get(d['Power'], 0)
        add_heat(st, d['Power'], echoes.SELL_HEAT)
        echoes.move_carriers_behind(st, d['Power'], 1)
        st.setdefault('Sold', []).append(eid)
        out.append(('Your heat with %s: %d to %d.' % (d['Power'], was, st['Heat'][d['Power']])) if was else
                   '%s had no quarrel with you. Now they have a reason not to start one.' % cap(d['Power']))
        note(st, 'Sold what we knew about %s to %s.' % (e['Power'], d['Power']))
        spend(st, 1, out)
    elif cmd.startswith('air:') and cmd[4:] in echoes.broadcastable(st, d['Power']).values() and left(st) >= 1:
        eid = cmd[4:]
        e = echoes.by_id(eid)
        echoes.spend(st, eid)
        st.setdefault('Broadcast', {})[e['Power']] = st['Night'] + echoes.BROADCAST_NIGHTS
        out.append('The Open Channel puts it out on every screen in the city before the hour turns: %s Work against %s pays a quarter more for %d nights. They will know who it came from.' % (
            echoes._say(e, st), e['Power'], echoes.BROADCAST_NIGHTS))
        add_heat(st, e['Power'], echoes.BROADCAST_HEAT)
        echoes.move_carriers_behind(st, e['Power'], -1)
        note(st, 'Aired what we knew about %s on the Open Channel.' % e['Power'])
        spend(st, 1, out)
    elif cmd == 'clear:copy' and can_clear_copy(st, d) and st['Creds'] >= CLEAR_COPY_COST and left(st) >= 1:
        st['Creds'] -= CLEAR_COPY_COST
        clear_copy(st, out, free=False)
        if CLEAR_COPY_HEAT:
            add_heat(st, city_mod.GATE_HOLDER, CLEAR_COPY_HEAT)
        spend(st, 1, out)
    elif (cmd == 'gate' or cmd.startswith('gate:')) and d['Id'] == city_mod.gate_id(st['City']) and st['Creds'] >= TICKET and left(st) >= 1 \
            and (cmd == 'gate' or cmd in [c for _, c in line(st)]):
        st['Creds'] -= TICKET
        out.append('You buy a ticket on the Line: %d creds. You have %d.' % (TICKET, st['Creds']))
        spend(st, 0, out, whole=True)                     # the crossing takes the night; you arrive at dusk
        cross(st, out, None if cmd == 'gate' else cmd[5:])
    elif cmd == 'cache':
        out.extend(echoes.lines(st))
    elif cmd == 'reading' and 'Horizon' in st and not st['HorizonKnown'] and st['Creds'] >= READING:
        st['Creds'] -= READING
        st['HorizonKnown'] = True
        out.append('A clinic tech runs a cold scanner along your spine and reads the number off the screen: your horizon is %d. You have been brought back %d time%s.' % (
            st['Horizon'], st.get('Restores', 0), '' if st.get('Restores', 0) == 1 else 's'))
        note(st, 'A clinic reading: horizon %d.' % st['Horizon'])
        spend(st, 1, out)
    elif cmd in ('low', 'sleep', 'mend'):
        cost = room_cost(st)
        if cmd == 'mend' and st['Hurt'] and st['Creds'] >= mend_cost(st):
            st['Creds'] -= mend_cost(st)
            st['Hurt'] = 0
            out.append('A stairwell, a strip light, %s steady hand. %d creds. You walk out whole.' % ('your own' if st['C'].get('Edge') == 'medic' else 'a', mend_cost(st)))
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
        note(st, 'The city noticed.')
        life(st, 'The city noticed.')
    if st['Screen'] == 'district' and not st['Over'] and not fight.on(st):      # H1 15: said once a night, and again when it changes
        near = near_lines(st)
        out += [l for l in near if l.split('(')[0] not in (st.get('NearSaid') or [])]                # only the one that is new (by hand, hunted: the long line came back with every hurt)
        st['NearSaid'] = [l.split('(')[0] for l in near]
    return out


def tell(out, line):
    if line:
        out.append(line)


def _apply_miss(st, j, b, price, shaken, line, out):
    j['Misses'] += 1
    j['Marks'].append(price)
    tell(out, line)
    if shaken:
        j['Shaken'] = True
    if price == 'loud':
        add_heat(st, j['Power'], loud(j))
        out.append('%s goes LOUD. %s' % (cap(BEATS[b]), heat_line(j['Power'], st['Heat'][j['Power']])))
    elif price == 'hurt':
        st['Hurt'] += 1
        out.append('%s costs you: hurt %d of %d, and -1 to every check until a medic sees it.' % (cap(BEATS[b]), st['Hurt'], HURT_MAX))
    else:
        j['Short'] = True
        out.append('The take comes up SHORT: half the pay.')
    if j['Shaken'] and j['Beat'] < 2 and j['Misses'] < 2:    # GEM-541: only while a beat is still to come
        out.append('It went badly: the next beat is at -2.')
    note(st, '%s, %s: missed (%s).' % (job_name(j), BEATS[b], price))
    j['Beat'] += 1
    wrap(st, out)


def resolve_marker(st, cmd, out):
    """Resolve a pending Call In a Marker decision on a missed job beat (Gandor 2026-12-23 12:19)."""
    j = st['Job']
    pm = j.get('PendingMiss')
    if not pm or cmd not in ('marker:use', 'marker:no'):
        out.append('First choose whether to call in your marker or take the miss.')
        return
    j.pop('PendingMiss')
    b = pm['Beat']
    if cmd == 'marker:use':
        st['MarkerBill'] = st['Paid']
        j['NotClean'] = True
        j['Shaken'] = False
        j['Marks'].append('loud')
        add_heat(st, j['Power'], loud(j))
        out.append('You call in a marker: %s passes, LOUD. %s' % (cap(BEATS[b]), heat_line(j['Power'], st['Heat'][j['Power']])))
        note(st, '%s, %s: passed on a marker (LOUD).' % (job_name(j), BEATS[b]))
        j['Beat'] += 1
        wrap(st, out)
    else:
        _apply_miss(st, j, b, pm['Price'], pm['Shaken'], pm['Line'], out)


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
        tell(out, beats.line(st, j, b, way, 'clean'))
        out.append('%s: done clean.' % cap(BEATS[b]))
        note(st, '%s, %s: clean.' % (job_name(j), BEATS[b]))
        tell(out, skills.used(st, way))
        j['Beat'] += 1
        wrap(st, out)
    elif c['Style'] == 'story' and not st['Mercy']:
        st['Mercy'] = 1
        j['Marks'].append('forgiven')
        out.append('%s goes wrong, and the city looks the other way. Once a night. That was tonight\'s.' % cap(BEATS[b]))
        j['Beat'] += 1
        wrap(st, out)
    else:
        shaken = dice.total(r, p) <= dc - 5 and not skills.has(st, 'shake-it-off')
        line = beats.line(st, j, b, way, price)
        if skills.marker_ready(st):
            j['PendingMiss'] = {'Beat': b, 'Way': way, 'Price': price, 'Shaken': shaken, 'Line': line}
            out.append('%s missed. Call in a marker (%s) to turn it into a pass that is LOUD, or take the miss.' % (cap(BEATS[b]), skills.marker_rate_words()))
            return
        _apply_miss(st, j, b, price, shaken, line, out)


def lever(st, cmd, out):
    """H2 s4 LEVERAGE, PLAY IT (Gandor AH-07): spend a held echo about this job's power; a talk or bluff beat passes with no roll."""
    j = st['Job']
    b = j['Beat']
    _, way, eid = cmd.split(':')
    if way not in ('talk', 'bluff') or way not in dict(ways(j, b)) or eid not in echoes.levers(st, j['Power']):
        return
    echoes.spend(st, eid)
    j['Shaken'] = False
    j['Marks'].append('clean')
    out.append('You say what you know, quietly. %s: done clean, no roll. The echo is spent.' % cap(BEATS[b]))
    note(st, '%s, %s: clean, on an echo.' % (job_name(j), BEATS[b]))
    j['Beat'] += 1
    wrap(st, out)


def run_take(st, cmd, out):
    """H1 10: the take of a fixer's job is the run (netrun.py). It takes what the way in gave, and hands back PASSED (a
    clean beat), SHORT (half the pay) or BLOWN (the job is blown). Traced: heat with the power as a LOUD miss."""
    j = st['Job']
    if cmd == 'run:start' and not netrun.running(st):
        st['Screen'] = 'job'                             # 0.1.11: it may be pressed on the deck's page
        st.pop('DeckFrom', None)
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
        note(st, '%s, the take: the run, out with it.' % job_name(j))
        echoes.run_record(st, j['Power'], out)           # H2 s4: a record, and the grey rumours about this power confirmed or broken
        if j['Power'] == city_mod.GATE_HOLDER and st.get('Copies', 0) >= 1:
            clear_copy(st, out, free=True)
        life(st, 'Ran %s system and came out with it.' % whose(j['Power']))
    elif res == 'short':
        j['Misses'] += 1
        j['Short'] = True
        j['Marks'].append('short')
        out.append('The take comes up SHORT: half the pay.')
        note(st, '%s, the take: the run came out short.' % job_name(j))
    else:
        j['Misses'] = 2
        j['RunLost'] = True                              # GEM-541: the run itself blew the job, whatever the way in was
        j['Marks'].append('loud' if s['Status'] == 'traced' else 'hurt')
        if s['Status'] == 'traced':
            add_heat(st, j['Power'], loud(j))
            out.append(heat_line(j['Power'], st['Heat'][j['Power']]))
        elif s['Status'] == 'deckfail' and s['Flatline']:      # H4 3: a flatline is a RESTORE (H2 s1), not hurts
            cut = min(st['Creds'], netrun.CLINIC_CUT)
            cut += (st['Creds'] - cut) * netrun.CLINIC_TENTH // 100
            restore(st, cut, out, 'Flatlined in a run.')
            j['Restored'] = True
            life(st, 'Flatlined in a system, and was brought back.')
        elif s['Status'] == 'deckfail':
            st['Hurt'] += netrun.DECKFAIL_HURT
            out.append('Hurt %d of %d.' % (st['Hurt'], HURT_MAX))
        note(st, '%s, the take: the run was %s.' % (job_name(j), 'traced' if s['Status'] == 'traced' else 'lost'))
    j['Beat'] += 1
    wrap(st, out)


def wrap(st, out):
    """After a beat: two misses and the job is blown; three beats and it is paid. (Doc's code, lifted out of beat() so the
    run can end a job the same way.)"""
    j = st['Job']
    if j['Misses'] >= 2 or j['Beat'] >= 3:
        if j['Misses'] >= 2:
            st['Blown'] += 1
            out.append('%s: the job is BLOWN. No pay.' % ('The run is lost' if j.get('RunLost') else 'Two misses'))
            if j['Tier'] >= 3 and not j.get('Restored'):     # GEM-541: a restore has just cleared her hurts; it does not add one
                st['Hurt'] += 1
                out.append('And at this tier it costs a hurt on the way out: %d of %d.' % (st['Hurt'], HURT_MAX))
            note(st, '%s: blown.' % job_name(j))
            if j['Power'] not in st.setdefault('LostWith', []):        # Gandor 18:39: its own line only the first time with each power
                st['LostWith'].append(j['Power'])
                life(st, 'Took a job %s %s and did not keep it: %s.' % ('against' if j.get('Run') else 'for', j['Power'], job_name(j)))
            else:
                st.setdefault('WeekLost', []).append(j['Power'])        # the rest are written by the week
        else:
            clean_job = not j['Misses'] and not j.get('NotClean')
            pay = (j['Pay'] // 2 if j['Short'] else j['Pay']) + (40 if clean_job and skills.has(st, 'clean-work') else 0) + int(j.get('Loot', 0))      # a run's side data sells with the job
            st['Creds'] += pay
            if clean_job:
                add_heat(st, j['Power'], -1)
            out.append('PAID: %d creds%s. You have %d. Heat with %s: %s. Hurts: %d.' % (
                pay, ', and a CLEAN job cools you a point' if clean_job else '', st['Creds'], j['Power'], heat_word(st['Heat'].get(j['Power'], 0)), st['Hurt']))
            note(st, '%s: paid %d.' % (job_name(j), pay))
            if clean_job and not j.get('Run'):
                echoes.witness(st, j['Power'], out, j['Key'])   # H2 s4: a clean job, one in three
            st['Kept'] = st.get('Kept', 0) + 1
            if j['Power'] not in st.setdefault('Worked', []):          # the first job kept with each power is a line; the rest are the count
                st['Worked'].append(j['Power'])
                life(st, 'Kept a first job %s %s: %s.' % ('against' if j.get('Run') else 'for', j['Power'], job_name(j)))
        st['Job'] = None
        st['Screen'] = 'district'
        if j.get('Run'):
            spend(st, 0, out, whole=True)                # H1 10: a run takes the whole night
        else:
            spend(st, 2, out)


# ------------------------------------------------------------------ H2 s1, THE HORIZON (Gandor RULINGS-H2 s1; build notes AH-01, step a)
READING = 100                                            # a clinic reading: 100 creds and a watch shows the horizon exactly


def horizon(st, seed):
    """6 + d6 (7-12), rolled once at creation on its own stream (the game's dice are not moved); the sheet shows it
    within one either way, fixed for the game, until a clinic reading shows it exactly."""
    r = random.Random('horizon|%s' % seed)
    st['Horizon'] = 6 + r.randint(1, 6)
    st['HorizonShown'] = st['Horizon'] + r.choice((-1, 0, 1))
    st.setdefault('Restores', 0)
    st['HorizonKnown'] = False
    st['Altered'] = False


def horizon_words(st):
    if 'Horizon' not in st:                              # a save from before H2
        return ''
    if st['HorizonKnown']:
        return 'of %d' % st['Horizon']
    return 'of about %d' % st['HorizonShown']


def restore(st, cut, out, how):
    """H2 s1: a flatline brought back (in a run, or a fight lost with nobody to take you). The clinic's cut, hurts cleared,
    Restores +1; past the horizon she is ALTERED. Nothing takes a restore back."""
    if skills.has(st, 'clinic-friend') and not st.get('FreeBed'):
        st['FreeBed'], cut = 1, 0
    st['Creds'] -= cut
    st['Hurt'] = 0
    st['Restores'] = st.get('Restores', 0) + 1
    out.append('They restore you. You wake in a clinic. The night is gone, and %s. Restores: %d%s.' % (
        'so are %d creds for the bed' % cut if cut else 'nobody mentions the bed' if st.get('FreeBed') else 'you had nothing for the bed', st['Restores'], (' ' + horizon_words(st)) if horizon_words(st) else ''))
    note(st, '%s Restored. Restore %d.' % (how, st['Restores']))
    if 'Horizon' in st and st['Horizon'] - 2 <= st['Restores'] <= st['Horizon']:      # THE LAST THREE (NetRunner AH-07; RULINGS-H2 s1)
        if echoes.strikable(st):                                                      # stand-in words, for Shakespeare
            out.append('Something has to go. Choose what you forget. You can go and learn it again; it will not feel like remembering.')
            st['Strike'] = True
        else:
            out.append('Something has to go, and there is nothing in the Cache for it to take. It takes something you will never know you had.')
    if 'Horizon' in st and not st['Altered'] and st['Restores'] > st['Horizon']:
        st['Altered'] = True
        out.append('ALTERED. Past your horizon. In the Lattice you are quicker (+1); the people who knew you before do not quite know you now (Charm -2 with them).')
        note(st, 'Past the horizon: ALTERED.')
        life(st, 'Came back once too often, and came back altered.')


def status(st):
    return 'Night %d, %s   %d creds%s   hurt %d/%d   %s%s' % (st['Night'], WATCHES[min(2, st['Watch'])], st['Creds'],
                                                                 ('  (owed %d)' % st['Owed']) if st['Owed'] else '', st['Hurt'], HURT_MAX,
                                                                 'bill in %d' % to_bill(st) if to_bill(st) else 'bill due tonight',
                                                                 ('   restores %d %s' % (st['Restores'], horizon_words(st))).rstrip() if st.get('Restores') else '')      # H4 3


def beat_marks(st):
    """The three beat marks for the job screen (Dexter draws them): 'clean', 'loud', 'hurt', 'short', 'forgiven' or ''."""
    j = st['Job']
    return (j['Marks'] + ['', '', ''])[:3] if j else []
