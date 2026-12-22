"""Children of the Rift: a LIVING CITY (RIFT-00 step 2, NetRunner 12-14).

A hub the crew lives in between Parts: districts with a day and a night, people who remember, a fixer and a job board,
side quests whose choice the city shows, factions whose standing moves, and enemies with teeth. The rules are Gandor's
RULINGS-R1 (R3 standing, R5 the board, R6 hunts, R8 Influence) and his city tables (RIFT_elysium-drift_tables_v1: each
district's Fluctuation, street trouble, market; the three clocks; the board's pay and upkeep). Every word of the city is
Shakespeare's (data/city_elysium_drift.json). Anything marked "spike" or "stand-in" is mine and is theirs to replace.
Lifted in shape from Altered Horizon's city (districts joined by links, a clock, its own seeded streams so the game's dice
are untouched) and Starfall (people who remember; a board made from a seed).

No pygame, no screen: options(c) says what can be done here and now, act(c, cmd) does it and returns the lines.
  new_city(data, seed, crew, day)     the city as the prelude leaves it
  options(c) / act(c, cmd)            walk, talk, the fixer's board, a job, a side quest, sleep
  board(c)                            today's three jobs, the same for the same (city, day, seed)
  bot(c, style, days)                 lives in it; journal(c) is its shorthand log
A job that is a dive hands back a Metasphere site (phoenix.metasphere): the city and the net are one world.
"""
import json, os, random, re
from fractions import Fraction
from . import rules, metasphere, needs, missions, act2, nights, rounds

HERE = os.path.dirname(os.path.abspath(__file__))

PARTS_A_DAY, NIGHT_FROM = 6, 4          # R1: a game day is 6 to 8 Parts. spike: six; the last two are night
QUEST_PARTS = 1   # R9 and Gandor's hand-play 16:08 (BAD 7): ONE Part. Was 2 in the spike.   #                         # spike: a side quest takes two Parts. A board job takes the DAY, one a day (Gandor 14:55)
BANDS = [(-10, 'Hunted'), (-5, 'Hostile'), (-2, 'Wary'), (0, 'Neutral'), (1, 'Known'), (4, 'Trusted'), (6, 'Sworn')]   # R3
COLD_CREDITS = 200                      # R15 addendum 5: a city opened cold starts with 200 credits; out of the prelude, what it paid
OWED_TAKEN = 200                        # R15 addendum 5: owed over this comes off the next job's pay first
STANDING_CAP = 5                        # R12 (Gandor 16:15): NO standing rises above +5 until MISSION 2 of that faction's questline is done
NEVER_SWORN = ('GridCorp',)             # R12: GridCorp is never Sworn
SWORN_MISSION = 2
BOARD_CAP = 5                           # R3: board jobs alone never lift a faction above +5 or push it below -5
LOUD_BREAKS_CAP = True                  # addendum 2 (Gandor 15:16): only a LOUD job's -2 passes -5. Everything else stops there.
HUNT = {'Hostile': 10, 'Hunted': 20}    # R6: one roll a game day for the angriest faction, in percent
HUNT_QUIET = 2                          # R6: after any hunt event, two quiet days
COOL_DAYS = 10                          # R3: one step back toward Wary for every 10 quiet days, never while Hunted
INFLUENCE_AT = [3, 7, 12, 18, 25]       # R8: ranks 1 to 5
PAY_A_RANK = 40                         # tables, addendum 3 (Gandor 15:34, measured on level-6 sheets): 40 credits x its rank, to the whole crew
TROUBLE_AFTER_JOB = (2, 10)             # addendum 4: on the night after a job the district's rate is DOUBLED and never under 10 %; the bar stays safe
CLOCK_BACK_DAYS = 4                     # addendum 4: the crew takes one segment off a clock at most in any four days
PAY_PART = {'Full': 1.0, 'Half': 0.75, 'Fewer': 0.25}     # a Half pays three quarters; a Fewer pays the advance, one quarter
MAJOR_BONUS = 1.25                      # a major job pays a quarter more on a Full
QUEST_PAY = 0                           # addendum 2: a side quest pays NO credits: +2 standing, its shard, and its giver's thing
THING_SELLS = 25                        # ...an item, a door or a name; it sells for 25 at most
UPKEEP = 10                             # credits a head a day. Gandor 14:55: waived at SWORN; at Trusted a safe house halves it
CLOCK_DAYS = 4                          # tables 3 (FIRST SETTING): a clock left alone ticks every four days
FLUX_QUIET = 7                          # tables 2: seven quiet days, -1, never below the starting value
FLUX_BANDS = [(3, 'calm'), (6, 'restless'), (8, 'loud'), (9, 'breaking'), (10, 'the green tide')]
FLUX_LOOK = {'calm': 'The lights are steady.', 'restless': 'There is breachlight on the conduits.', 'loud': 'Breach quakes. Hollowbacks have been seen.',
             'breaking': 'People are leaving.', 'the green tide': 'The green tide is in.'}      # Gandor's table 2, his words
TROUBLE = ['a shakedown', 'a pickpocket']                 # tables 1: small; a stray Hollowback at Fluctuation 7 or more
PRESSURE = ['a frozen account', 'a fixer who will not answer', 'a broadcast with your faces', 'black ICE in your usual node']   # R6


def load(city_id='elysium_drift'):
    with open(os.path.join(HERE, '..', 'data', 'city_%s.json' % city_id), encoding='utf-8') as h:
        return json.load(h)


def band(n):
    """R3: Hunted (-6 and under), Hostile (-5 to -3), Wary (-2, -1), Neutral (0), Known (1 to 3), Trusted (4, 5), Sworn (6 and over)."""
    if n <= -6: return 'Hunted'
    if n <= -3: return 'Hostile'
    if n <= -1: return 'Wary'
    if n == 0: return 'Neutral'
    if n <= 3: return 'Known'
    if n <= 5: return 'Trusted'
    return 'Sworn'


FLUX_WORDS = [(2, 'calm'), (4, 'uneasy'), (6, 'restless'), (9, 'straining'), (10, 'the green tide')]   # R2 addendum 8 (Gandor 17:14); "uneasy" is his stand-in


def flux_word(n):
    """R2 addendum 8: the word a player reads for a district's Fluctuation: 0-2 calm, 3-4 uneasy, 5-6 restless, 7+ straining (10: the tide).
    flux_band() keeps the table's bands for the rules (hazards, looks); this is only the word."""
    return next(name for top, name in FLUX_WORDS if n <= top)


def flux_band(n):
    """Tables 2: 1 to 3 calm, 4 to 6 restless, 7 to 8 loud, 9 breaking, 10 the green tide. Everyone but a Null-Tech sees only the name."""
    return next(name for top, name in FLUX_BANDS if n <= top)


def hazard_every(n):
    """Tables 2: the hazard clock in a fight there: none when calm, every third round restless, every second loud, every round breaking."""
    return {'calm': None, 'restless': 3, 'loud': 2, 'breaking': 1, 'the green tide': 1}[flux_band(n)]


BAND_ORDER = ['Hunted', 'Hostile', 'Wary', 'Neutral', 'Known', 'Trusted', 'Sworn']


def price_factor(c, faction):
    """R3: standing sets prices, 5 % a band (Neutral is the listed price)."""
    return round(1 - 0.05 * (BAND_ORDER.index(band(c['standing'][faction])) - 3), 2)


def posted(c, job):
    """Where a job is given out: the districts its employer is in (Gandor 15:00: post a faction's jobs where that faction is).
    RIFT-18 (SQ3, the name on the wall): Zen's fourth job is also posted right on her far wall at the Melted Circuit."""
    at = [d['Id'] for d in c['data']['Districts'] if job['who'] in d.get('Present', [])] or [c['data']['Fixer']['At']]
    if job.get('fourth') and c['data']['Fixer']['At'] not in at:
        at = [c['data']['Fixer']['At']] + at
    return at


def new_city(data=None, seed=1, crew=None, day=4, level=6, clocks=None, act=1, story_days=(), credits=None, opening=True, difficulty='thick'):
    """The city as the prelude leaves it (R2: the prelude is 3 days; act 1 opens on day 4 at level 6; R3's standings).
    story_days: the days the story has the crew (Gandor 14:55: six of act 1's sixteen): no board, no pay, the day is the story's."""
    data = data or load()
    c = {'data': data, 'seed': seed, 'crew': crew if crew is not None else rules.new_crew(level=level), 'level': level,
         'difficulty': difficulty, 'style': difficulty,
         'day': day, 'part': 1, 'at': data['Start'], 'credits': credits or 0,                # Gandor 19:41: new_city starts at 0; the cold start (view\city.py) hands it COLD_CREDITS
         'standing': {f: data['StandingAfterPrelude'].get(f, 0) for f in data['Factions']},
         'last_loss': {f: day for f in data['Factions']},        # the day a faction's standing last fell (for cooling)
         'met': [], 'heard': [], 'remembers': {}, 'reminded': [], 'quests': {}, 'after': {}, 'shards': [],
         'act': act, 'story_days': set(story_days), 'flux': {d['Id']: d['Flux'] for d in data['Districts']}, 'flux_day': {d['Id']: day for d in data['Districts']},
         'closed': {}, 'clocks': {k['Id']: (clocks or {}).get(k['Id'], k.get('Start', 0)) for k in data['Clocks']}, 'clock_day': {k['Id']: day for k in data['Clocks']},
         'filled': [], 'troubles': [], 'things': [], 'night_at': None, 'clock_back': {}, 'clock_hold': {}, 'missions': {}, 'upkeep_paid': 0, 'owed': 0,
         'influence': 0, 'fulls': 0, 'jobs_done': [], 'job': None, 'hunt_quiet': 0, 'hunts': [], 'pressure': [],
         'dice': rules.Dice(seed), 'log': [], 'journal': [], 'over': None}
    _note(c, 'CITY %s day %d seed %s' % (data['Id'], day, seed))
    if opening and data.get('Lines', {}).get('Opening') and day == 4:                            # Shakespeare 18:57: the cold open, once, on act 1's first morning
        c['log'].append(data['Lines']['Opening'])
    needs.start(c)                                              # Doc 19:38: the act's state is made here, so reading the city never writes it
    missions._st(c)
    c['log'] += arrive(c)
    return c


def L(c, group, key=None, **kw):
    """One of Shakespeare's engine lines from the data (Lines), or None when he has not written it: the caller keeps a stand-in."""
    g = c['data'].get('Lines', {}).get(group)
    v = g.get(key) if (isinstance(g, dict) and key is not None) else g
    if isinstance(v, list):
        v = random.Random('line|%s|%s|%s|%d|%d' % (c['seed'], group, key, c['day'], len(c['log']))).choice(v) if v else None
    return v.format(**kw) if (v and kw) else (v or None)


def _note(c, text):
    c['journal'].append('d%d.%d %s' % (c['day'], c['part'], text))


def journal(c):
    return list(c['journal'])


def _in(name):
    """A name in the middle of a line: The Karnak field, and \"out of the Karnak field\"."""
    return 'the ' + name[4:] if name.startswith('The ') else name


def district(c, did=None):
    return next(d for d in c['data']['Districts'] if d['Id'] == (did or c['at']))


def night(c):
    return c['part'] > NIGHT_FROM


def rank(c):
    """R8: the Influence rank, 0 to 5."""
    return sum(1 for n in INFLUENCE_AT if c['influence'] >= n)


def add_influence(c, n=1, why=''):
    """R8: a point for an act finished, a questline finished, a side quest whose choice changed a district, a clone met and
    answered, every fifth job that ends on a Full. Returns the lines (the fixer's new line when a rank is reached)."""
    was = rank(c)
    c['influence'] += n
    _note(c, 'INFLUENCE +%d (%s) = %d r%d' % (n, why, c['influence'], rank(c)))
    if rank(c) > was:
        return ['INFLUENCE: rank %d.' % rank(c)]
    return []


# ---------------------------------------------------------------------------- standing (R3)
def pay_banked(c, faction):
    """R16 addendum 2: when a faction's mission 2 lifts the cap, what the cap ate is paid ("Brannock remembers."). Mission 2 is R14's."""
    k = c.get('banked', {}).pop(faction, 0)
    if not k:
        return []
    return ['%s remember what you did before.' % _the(faction)] + move(c, faction, k, 'banked under the cap')


def move(c, faction, n, why, board_job=False, floor=False):
    """Move a faction's standing. A board job alone never lifts it above +5 or pushes it below -5 (R3's caps). floor: a side
    quest's -1 stops at -5 too (Gandor 14:55); its +2 is not capped. Returns lines."""
    if not n or faction not in c['standing']:
        return []
    was = c['standing'][faction]
    now = was + n
    if board_job:
        now = min(now, max(was, BOARD_CAP)) if n > 0 else max(now, min(was, -BOARD_CAP))
    elif floor and n < 0:
        now = max(now, min(was, -BOARD_CAP))
    banked = 0
    if n > 0 and (faction in NEVER_SWORN or c.get('missions', {}).get(faction, 0) < SWORN_MISSION):   # R12: Sworn is earned in the questline
        capped = min(now, max(was, STANDING_CAP))
        if not board_job and faction not in NEVER_SWORN and capped < now:      # R16 addendum 2: the extra the cap eats is BANKED
            banked = min(now, 10) - capped
            c.setdefault('banked', {})[faction] = c.get('banked', {}).get(faction, 0) + banked
        now = capped
    now = max(-10, min(10, now))
    if now == was:
        if banked:
            return ['%s: no change for now. They remember it (+%d banked, paid when their mission 2 is done).' % (faction, banked)]
        return ['%s: no change (this cannot move them further: that is earned another way).' % faction]
    c['standing'][faction] = now
    if now < was:
        c['last_loss'][faction] = c['day']
    _note(c, 'STAND %s %+d = %d %s (%s)' % (faction[:4], now - was, now, band(now), why))
    out = ['%s %+d: %d, %s.' % (faction, now - was, now, band(now))]
    if band(now) != band(was):
        out.append('%s are now %s toward the crew.' % (_the(faction), band(now).upper()))
    return out


def _or(names):
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' or ' + names[-1]


def _the(f):
    return f if f in ('Zion', 'GridCorp') else 'The %s' % f


def _cool(c, out):
    """R3: anger cools: one step back toward Wary for every 10 quiet days, never while Hunted."""
    for f, n in c['standing'].items():
        if band(n) == 'Hostile' and c['day'] - c['last_loss'][f] >= COOL_DAYS:
            c['last_loss'][f] = c['day']
            c['standing'][f] = n + 1
            _note(c, 'COOL %s = %d' % (f[:4], n + 1))
            out.append('%s have had ten quiet days of you. They cool a step: %d, %s.' % (_the(f), n + 1, band(n + 1)))


def amends(c, faction, how):
    """R6: the ways back from Hunted (a debt paid, a job through a go-between, their rival betrayed): to Hostile, and cooling starts."""
    if band(c['standing'][faction]) != 'Hunted':
        return []
    c['standing'][faction] = -5
    c['last_loss'][faction] = c['day']
    _note(c, 'AMENDS %s (%s)' % (faction[:4], how))
    return ['%s call off the hunt (%s). They are HOSTILE now, and that can cool.' % (_the(faction), how)]


# ---------------------------------------------------------------------------- the board (R5)
JOB_WORDS = {   # spike STAND-INS for Shakespeare: one line a job kind; {who} the employer, {hit} who it hurts
    'street': ['{who} want something carried across the Outer Districts before the shift horn.', '{who} want a door opened that is meant to stay shut.',
               '{who} want a face found, and no word of who was asking.'],
    'dive': ['{who} want a file that is not public, out of {owner} network.', '{who} want to know what a sealed node is hiding.',
             '{who} want something left in a node, where {owner} people will find it.'],
}


def board(c, day=None):
    """R5: three jobs a day, made from a seed (city, day, world seed), so a run can be shared. Each has an employer; 7 in 10
    have a faction they hit. A hostile faction does not hire the crew (R3). 1 in 4 is a major job (R3). A job's rank follows
    crew level (spike: level // 2, the prelude's foes at level 6 are rank 3)."""
    day = c['day'] if day is None else day
    if day in c['story_days']:
        return []
    words = c['data'].get('Lines', {}).get('Jobs') or {}
    r = random.Random('board|%s|%s|%d' % (c['data']['Id'], c['seed'], day))
    jobs = []
    F = c['data']['Factions']
    major_i = r.randrange(3) if r.random() < 0.75 else None                          # Gandor 16:08 (BAD 2): about one job in four, and never three in a day:
    for i in range(3):                                                               # three days in four ONE of the three is the major one
        who = r.choice(F)
        hit = None
        if r.random() < 0.7:
            rival = c['data']['Rivals'].get(who)
            hit = rival if rival and r.random() < 0.6 else r.choice([f for f in F if f != who])
        kind = 'dive' if r.random() < 1 / 3 else 'street'
        major = i == major_i and c.get('notice', 0) < 4                               # 0.8.0: at Notice 4 nothing above the crew's rank is offered
        rk = max(1, c['level'] - 1) + (1 if major else 0) + (1 if rank(c) >= 3 and i == 0 else 0)   # tables 4: the crew's level less one, one job in
                                                                                    # four a rank higher (read as: the major one); R8 rank 3: rank-plus-one work
        places = [d['Id'] for d in c['data']['Districts'] if not d['Dive']]
        held = [d['Id'] for d in c['data']['Districts'] if hit and d['Holder'] == hit]
        at = r.choice(held or places)                                                 # where it happens (its Fluctuation moves if it goes loud)
        owner = 'power' if hit in ('Zion', 'GridCorp') else 'company'
        used = [x['_t'] for x in jobs]
        W = words.get(kind) or JOB_WORDS[kind]
        t = r.choice([w for w in W if w not in used] or W)
        text = t.format(who=_the(who), hit=hit or 'nobody', owner=("%s's" % _the(hit).replace('The ', 'the ')) if hit else "somebody's")
        j = {'id': 'd%d-%d' % (day, i + 1), 'day': day, 'who': who, 'hit': hit, 'kind': kind, 'major': major, 'rank': rk,
             'pay': PAY_A_RANK * rk, 'at': 'the-riftnet' if kind == 'dive' and 'the-riftnet' in [d['Id'] for d in c['data']['Districts']] else at,
             'text': text, '_t': t, 'dc': rules.round_dc(rules.DC_BY_SCENE['hard' if major else 'obstacle'], c['level'])}
        if kind == 'dive':
            j['dive'] = {'seed': '%s|%s' % (c['seed'], j['id']), 'depth': 'fractured' if major else 'deep', 'owner': owner}
        jobs.append(j)
    if c.get('fourth_job_day') == day:                                                # RIFT-18 (SQ3): Zen's far wall shows a fourth job that day, once
        r4 = random.Random('board4|%s|%s|%d' % (c['data']['Id'], c['seed'], day))
        open_f = [f for f in F if hires(c, {'who': f})] or list(F)
        who = r4.choice(open_f)
        hit = None
        if r4.random() < 0.7:
            rival = c['data']['Rivals'].get(who)
            hit = rival if rival and r4.random() < 0.6 else r4.choice([f for f in F if f != who])
        kind = 'dive' if r4.random() < 1 / 3 else 'street'
        major = r4.random() < 0.25
        rk = max(1, c['level'] - 1) + (1 if major else 0)
        places = [d['Id'] for d in c['data']['Districts'] if not d['Dive']]
        held = [d['Id'] for d in c['data']['Districts'] if hit and d['Holder'] == hit]
        at = r4.choice(held or places)
        owner = 'power' if hit in ('Zion', 'GridCorp') else 'company'
        used = [x['_t'] for x in jobs]
        W = words.get(kind) or JOB_WORDS[kind]
        t = r4.choice([w for w in W if w not in used] or W)
        text = t.format(who=_the(who), hit=hit or 'nobody', owner=("%s's" % _the(hit).replace('The ', 'the ')) if hit else "somebody's")
        j4 = {'id': 'd%d-4' % day, 'day': day, 'who': who, 'hit': hit, 'kind': kind, 'major': major, 'rank': rk,
              'pay': PAY_A_RANK * rk, 'at': 'the-riftnet' if kind == 'dive' and 'the-riftnet' in [d['Id'] for d in c['data']['Districts']] else at,
              'text': text, '_t': t, 'dc': rules.round_dc(rules.DC_BY_SCENE['hard' if major else 'obstacle'], c['level']), 'fourth': True}
        if kind == 'dive':
            j4['dive'] = {'seed': '%s|%s' % (c['seed'], j4['id']), 'depth': 'fractured' if major else 'deep', 'owner': owner}
        jobs.append(j4)
    return jobs


def hires(c, job):
    """R3: a hostile faction does not hire the crew."""
    return band(c['standing'][job['who']]) not in ('Hostile', 'Hunted')


def job_bonuses(c, job):
    """The crew's check round for a street job: each hero's best of the job's skills (spike: the prelude's approach skills)."""
    skills = ['Stealth', 'Investigation', 'Persuasion', 'Athletics', 'Tech', 'Insight']
    return [(h['name'], max(skills, key=lambda s: rules.skill_bonus(h, s)), max(rules.skill_bonus(h, s) for s in skills)) for h in c['crew']]


def job_entries(c, job):
    """0.8.0: the same round, with what Notice does to it (a minder makes Stealth harder)."""
    return rounds.entries(c['crew'], ['Stealth', 'Investigation', 'Persuasion', 'Athletics', 'Tech', 'Insight'], act2.heat_dis(c, job['at']))


def job_dc(c, job, loud=False, gate=False):
    return job['dc'] - (2 if loud else 0) - (2 if gate else 0) + act2.heat_dc(c, job['at'])


def job_odds(c, job, loud=False, gate=False):
    """The odds on the button: the chance of Full (clean or works), Half (at a cost) and Fewer (a turn)."""
    return rounds.odds(job_entries(c, job), job_dc(c, job, loud, gate))


def settle(c, job, result, loud=False, seen=None):
    """R3: what a job does to standing. result 'Full' | 'Half' | 'Fewer'. The employer +1 when the plan works (Full or Half),
    +2 for a major job on a Full. The faction it hits: -1 if the crew was seen (always on Half or Fewer; half the time on a
    Full), -2 if the crew went loud. Board caps apply. Every fifth Full is a point of Influence (R8). Returns lines."""
    out = []
    if job['hit'] and seen is None:
        seen = True if result != 'Full' else c['dice'].random() < 0.5
    end = c['data'].get('Lines', {}).get('Ends', {}).get(job['kind'])
    W = c['data'].get('Lines', {})
    if end and result == 'Full' and job['hit'] and (seen or loud):                 # his Full lines say nobody saw: these are for when somebody did
        mine = (W.get('EndsLoud' if loud else 'EndsSeen') or {}).get(job['kind'])
        out.append(random.Random('end|%s|%s|seen' % (c['seed'], job['id'])).choice(mine) if mine else
                   ('Done. But you were seen.' if not loud else 'Done, and everybody heard it done.'))
    elif end:
        out.append(random.Random('end|%s|%s|%s' % (c['seed'], job['id'], result)).choice(end[result]))
    if result in ('Full', 'Half'):
        out += move(c, job['who'], 2 if (job['major'] and result == 'Full') else 1, 'job %s' % job['id'], board_job=True)
    pay = int(job['pay'] * PAY_PART[result] * (MAJOR_BONUS if job['major'] and result == 'Full' else 1))
    if c.get('owed', 0) > OWED_TAKEN and pay:                                         # R15 addendum 5: "Zen takes it off the top"
        took = min(pay, c['owed'] - OWED_TAKEN)                                       # Gandor 19:51: only the part over 200
        c['owed'] -= took
        pay -= took
        out.append('%s takes %d off the top for what you owe. %d still owed.' % (c['data']['Fixer']['Called'], took, c['owed']))
    c['credits'] += pay
    out.append({'Full': 'Paid in full: %d credits.', 'Half': 'Paid three quarters: %d credits. It went at a cost.',
                'Fewer': 'You keep the advance: %%d credits. %s do not say anything. That is worse.' % _the(job['who'])}[result] % pay)
    if result != 'Fewer':
        for k in c['data']['Clocks']:                                                 # tables 3: a job against it that works: -1
            against = k['Against'] and k['Against'] == job['hit']
            friend = result == 'Full' and k.get('Friend') and k['Friend'] == job['who']   # addendum 4: a Full FOR the Resistance sets Project Abyss back too
            soon = c['day'] - c['clock_back'].get(k['Id'], -99) < CLOCK_BACK_DAYS         # ...one segment at most in any four days
            if friend and not against and k['Id'] not in c['filled']:                 # addendum 5 (Gandor 16:15): a Resistance Full STOPS THE NEXT TICK, once; it takes nothing off
                if not c['clock_hold'].get(k['Id']):
                    c['clock_hold'][k['Id']] = True
                    _note(c, 'CLOCK %s next tick stopped' % k['Id'])
                    out.append('%s will not move the next time it would have.' % k['Name'])
                continue
            if against and not soon and k['Id'] not in c['filled'] and c['clocks'][k['Id']] > 0:
                c['clocks'][k['Id']] -= 1
                c['clock_back'][k['Id']] = c['day']
                c['clock_day'][k['Id']] = c['day']
                _note(c, 'CLOCK %s -1 = %d/%d' % (k['Id'], c['clocks'][k['Id']], k['Segments']))
                out.append('%s is set back: %d of %d.' % (k['Name'], c['clocks'][k['Id']], k['Segments']))
        if job['who'] == 'Riftguard' and job['kind'] == 'street':                    # tables 2: a Riftguard sealing job done: -1 (FIRST SETTING: read as
            out += flux_move(c, job['at'], -1, 'the Riftguard sealed something')      # any Riftguard street job that works)
    if loud:
        out += flux_move(c, job['at'], +1, 'a job went loud')                         # tables 2: a job or a fight ends loud: +1
    if job['hit']:
        if loud:
            out += move(c, job['hit'], -2, 'loud on %s' % job['id'], board_job=not LOUD_BREAKS_CAP)
        elif seen:
            out += move(c, job['hit'], -1, 'seen on %s' % job['id'], board_job=True)
    act2.notice(c, 2 if loud else 1 if (seen if job['hit'] else result != 'Full') else 0, 'a job went loud' if loud else 'you were seen', out)   # Gandor 12-14 14:40
    if job['hit'] == 'GridCorp' and result != 'Fewer' and L(c, 'Remember', 'ignatius-corbett'):
        remember(c, 'ignatius-corbett', c['data']['Lines']['Remember']['ignatius-corbett'].get('any choice that hurt GridCorp'))
    if result == 'Full':
        c['fulls'] += 1
        if c['fulls'] % 5 == 0:
            out += add_influence(c, 1, 'the fifth Full')
    c['jobs_done'].append(job['id'])
    _note(c, 'JOB %s %s %s%s -> %s' % (job['id'], job['who'][:4], job['kind'], ' LOUD' if loud else '', result))
    return out


# ---------------------------------------------------------------------------- the city's weather and its clocks (Gandor's tables 2 and 3)
def flux_look(c, did, band):
    """What thin lines look like here: the district's own words if it has them (the dig is no street), else the city's."""
    return ((c['data'].get('Lines') or {}).get('FluxLookAt') or {}).get(did, {}).get(band) or L(c, 'FluxLook', band) or FLUX_LOOK[band]


def flux_move(c, did, n, why):
    """Move a district's Fluctuation (1 to 10). At 10 the green tide: the district is CLOSED for one day, then falls to 7. Returns lines."""
    if did not in c['flux'] or not n:
        return []
    was = c['flux'][did]
    now = max(1, min(10, was + n))
    if now == was:
        return []
    c['flux'][did] = now
    if now > was:
        c['flux_day'][did] = c['day']
    _note(c, 'FLUX %s %+d = %d %s (%s)' % (did, now - was, now, flux_band(now), why))
    name = district(c, did)['Name']
    out = []
    if flux_band(now) != flux_band(was):
        low = lambda x: x[0].lower() + x[1:] if x.startswith('The ') else x
        look = flux_look(c, did, flux_band(now))
        if now == 10 and look.startswith('The green tide is in.'):                    # said once (Dexter, Shakespeare)
            look = look[len('The green tide is in.'):].strip()
        head = 'The green tide is in at %s (%s).' % (low(name), low(why)) if now == 10 else '%s is %s now (%s).' % (name, flux_word(now), why)
        out.append(('%s %s' % (head, look)).strip())
    if now == 10:
        c['closed'][did] = c['day'] + 1
        out.append('%s is CLOSED until the tide goes out.' % name)
    return out


def clock_move(c, cid, n, why):
    """Tick a faction clock. A clock that fills is not a game over: the city changes, its home district takes +3 Fluctuation,
    and act 1's delve gets harder by one step (c['filled'] is for the caller: the delve's DCs +1 each). Returns lines."""
    k = next(x for x in c['data']['Clocks'] if x['Id'] == cid)
    if cid in c['filled']:
        return []
    was = c['clocks'][cid]
    c['clocks'][cid] = max(0, min(k['Segments'], was + n))
    _note(c, 'CLOCK %s %+d = %d/%d (%s)' % (cid, n, c['clocks'][cid], k['Segments'], why))
    out = []
    if c['clocks'][cid] >= k['Segments']:
        c['filled'].append(cid)
        out.append('%s. %s' % (k['Name'].upper(), L(c, 'Clocks', cid) or ('It has happened: %s.' % k['What'])))
        out += flux_move(c, k['Home'], +3, '%s filled' % k['Name'])
        act2.clock_filled(c, cid, out)
    elif act2.here(c) and c['clocks'][cid] != was:
        out += act2.clock_line(c, k, c['clocks'][cid] < was)
    return out


def delve_dc_shift(c):
    """Tables 3: each filled clock makes act 1's delve one step harder (its DCs +1)."""
    return len(c['filled'])


def street_trouble(c, salt=''):
    """Tables 1 (FIRST SETTING): one roll a night in the district the crew sleep in. Small, and separate from R6's hunts: a shakedown,
    a pickpocket, a stray Hollowback at Fluctuation 7 or more. Its own seeded stream. Returns None or {'at', 'what'}."""
    after_job = bool(c.get('night_at'))
    d = district(c, c.get('night_at') or c['at'])                         # addendum 2 C: after a job, the district the JOB was in (the way home)
    c['night_at'] = None
    r = random.Random('trouble|%s|%s|%d%s' % (c['data']['Id'], c['seed'], c['day'], salt))
    rate = d['Trouble']
    if not any(x['Trouble'] for x in c['data']['Districts']):              # nobody robs you in New Jerusalem, after a job either (Gandor R4; Shakespeare 12-22 11:54)
        return None
    if after_job and d['Id'] != c['data']['Fixer']['At']:
        rate = max(rate * TROUBLE_AFTER_JOB[0], TROUBLE_AFTER_JOB[1])
    if r.random() * 100 >= rate:
        return None
    what = 'a stray Hollowback' if c['flux'][d['Id']] >= 7 else r.choice(TROUBLE)
    ev = {'at': d['Id'], 'day': c['day'], 'what': what}
    if what == 'a pickpocket':
        ev['lost'] = min(c['credits'], 20)
        c['credits'] -= ev['lost']
    elif what == 'a stray Hollowback':
        ev['foes'] = [rules.foe(max(1, c['level'] // 2), 'Hollowback')]
    c['troubles'].append(ev)
    _note(c, 'TROUBLE %s %s' % (d['Id'], what))
    return ev


def upkeep(c):
    """Tables 4 with Gandor 14:55: 10 credits a head a day; waived at SWORN; at Trusted a safe house halves it."""
    bands = {band(n) for n in c['standing'].values()}
    full = UPKEEP * len(c['crew'])
    return 0 if 'Sworn' in bands else full // 2 if 'Trusted' in bands else full


def price(c, list_price, faction=None):
    """What something costs here: the district's market cut (tables 1), then the seller's standing, 5 % a band (R3)."""
    cut = district(c).get('Cut') or 0
    return max(1, round(list_price * (1 - cut / 100) * (price_factor(c, faction) if faction else 1)))


# ---------------------------------------------------------------------------- enemies have teeth (R6)
def angriest(c):
    f = min(c['standing'], key=lambda k: c['standing'][k])
    return f if band(c['standing'][f]) in HUNT else None


def kill_squad_ranks(level):
    """Measured in rules.Fight (Gandor 12-14): level 6: two of rank 6 and one of rank 4 (39.0 % someone down; R7 addendum 2).
    Levels 7 to 9: one of rank L and two of L-1; level 10: three of rank 9 (R11 addendum 1). Below 6: the prelude's three at level // 2."""
    if level < 6:
        return [max(1, level // 2)] * 3
    if level == 6:
        return [6, 6, 4]
    return [9, 9, 9] if level >= 10 else [level, level - 1, level - 1]


def hunt_roll(c):
    """R6: one roll a game day, for the angriest faction only: Hostile 10 %, Hunted 20 %. After any hunt event, two quiet days.
    Hostile brings pressure; Hunted the same or, half the time, a kill squad at the crew's rank. Its own seeded stream.
    Returns None or {'faction', 'kind': 'pressure' | 'kill squad', 'what', 'foes'}."""
    if c['hunt_quiet'] > 0:
        c['hunt_quiet'] -= 1
        return None
    f = angriest(c)
    if not f:
        return None
    r = random.Random('hunt|%s|%s|%d' % (c['data']['Id'], c['seed'], c['day']))
    b = band(c['standing'][f])
    if r.random() * 100 >= HUNT[b]:
        return None
    c['hunt_quiet'] = HUNT_QUIET
    ev = {'faction': f, 'day': c['day'], 'kind': 'pressure', 'what': r.choice(PRESSURE), 'foes': []}
    if b == 'Hunted' and r.random() < 0.5:
        ev.update(kind='kill squad', what='a kill squad', foes=[rules.foe(rk, '%s kill squad' % f) for rk in kill_squad_ranks(c['level'])])
    c['hunts'].append(ev)
    if ev['kind'] == 'pressure':
        c['pressure'].append(ev['what'])
    _note(c, 'HUNT %s %s' % (f[:4], ev['kind']))
    return ev


# ---------------------------------------------------------------------------- the city itself
def _after(c, a):
    """What a side quest's choice left in the city: Shakespeare's line for the day or for the night, else the one line there is."""
    if not isinstance(a, dict):
        return a
    return a.get('Night' if night(c) else 'Day') or a['Any']


def arrive(c):
    if nights.now(c):                                                                 # 0.8.0: the night is not over
        return []
    d = district(c)
    fb = flux_band(c['flux'][d['Id']])
    out = ['%s, %s %d (Part %d of %d). The lines here: %s.' % (d['Name'].upper(), 'night of day' if night(c) else 'day', c['day'], c['part'], PARTS_A_DAY, flux_word(c['flux'][d['Id']]))]
    out.append(d['Night'] if night(c) else d['Day'])
    more = d.get('NightMore' if night(c) else 'DayMore')                              # Shakespeare 19:29: one more line of the district, by the day
    if more:
        out.append(more if isinstance(more, str) else random.Random('more|%s|%s|%d|%d' % (c['seed'], d['Id'], c['day'], c['part'] > NIGHT_FROM)).choice(more))
    if c['flux'][d['Id']] >= 7:
        out.append(flux_look(c, d['Id'], fb))
        if has_thimble(c):                                                        # RIFT-18 (SQ4): warm whenever the crew stands in a thin place
            out.append("In a pocket, the old man's brass thimble is warm.")
    kept = act2.chose(c, 'nj2') == 'B' and act2.ward_set(c) and d['Id'] == 'the-dust-gate'      # 0.8.1: the blink they kept has been closed since
    out += ['After what you did: %s' % _after(c, a) for a in c['after'].get(d['Id'], []) if not kept]     # a side quest's choice, shown (step 4)
    out += act2.left_behind(c)
    if d['Holder']:
        out.append('%s hold this district. They are %s toward the crew.' % (_the(d['Holder']), band(c['standing'][d['Holder']]).upper()))
    return out


def people_here(c):
    return [p for p in c['data']['People'] if p['At'] == c['at']]


def quests_here(c):
    return [q for q in c['data']['Quests'] if q['At'] == c['at'] and q['Id'] not in c['quests'] and not act2.gone(c, q['Id'])]


# ---------------------------------------------------------------------------- lore shards (Gandor's journal spec 12-15 10:45, section 1 and 4)
QUEST_SHARD = {'4.1': 'sky-burning-3', '4.2': 'karnak-2115-manifest', '4.3': 'riven-sky-1', '4.4': 'childs-guide-echoes',
               '4.5': 'mirage-war-parlour', '4.6': 'deep-tap-runner'}     # Elysium Drift's six side quests, by the shard's Found field
_SHARDS = {}


def shards():
    """The sixty (game\\data\\lore_shards.json, Shakespeare's RIFT_lore-shards_v2 as is), by Id."""
    if not _SHARDS:
        with open(os.path.join(HERE, '..', 'data', 'lore_shards.json'), encoding='utf-8') as h:
            for s in json.load(h)['Shards']:
                _SHARDS[s['Id']] = s
    return _SHARDS


def shard_found(c, sid):
    """One list, c['shards'], of Ids. The line: "A lore shard: <Set>, <Title>.", its text, then "(Journal: <Set>, n of 5.)" """
    S = shards()
    if sid not in S:                                                  # a prose shard from an old file: say it as it was, keep nothing unknown
        return ['A shard: %s' % sid]
    shut = act2.keep_shut(c, sid)
    lst = c.setdefault('shards', [])
    if sid not in lst:
        lst.append(sid)
    s = S[sid]
    have = sum(1 for x in lst if x in S and S[x]['Set'] == s['Set'])
    if shut:
        return [act2.T('ByHand', 'shut', sid), '(%s %d of 5.)' % (act2.T('ByHand', 'in_the_journal'), have)]
    lines = ['A lore shard: %s, %s.' % (s['Set'], s['Title'])]
    if s.get('Text'):
        lines.append(s['Text'])
    lines.append('(Journal: %s, %d of 5.)' % (s['Set'], have))
    return lines


# ---------------------------------------------------------------------------- the giver's things (RIFT-18, Gandor's table s2)
YARDS_ID = 'the-blacklight-shipping-yards'
THING_RULES = {
    'q41': ('coil', "One use: the holder's mutation die counts one band lower"),
    'q42': ('side_gate', 'One use: one job in the Blacklight Yards has its check round at DC 2 lower'),
    'q43': ('wall_name', "One use: at the Melted Circuit, Zen's wall shows a fourth job today"),
    'q44': ('thimble', 'No rule: warm whenever the crew stands in a thin place'),
    'q45': ('chair', 'One use: one dive starts with Integrity whole'),
    'q46': ('loose_page', 'One use: one chase, in the street or a dive, starts one step further ahead'),
}


def has_thing(c, qid):
    """True when the crew holds the giver's thing from quest qid and has not spent its one use."""
    if qid == 'q44':
        return has_thimble(c)
    return any(t.get('quest') == qid and not t.get('used') for t in c.get('things', []))


def has_thimble(c):
    """SQ4's brass thimble has no rule and is never spent: it warms whenever the crew stands in a thin place."""
    return any(t.get('quest') == 'q44' for t in c.get('things', []))


def use_thing(c, qid):
    """Spend a one-use giver's thing once. Returns True if it was available and spent."""
    if qid == 'q44':
        return has_thimble(c)
    for t in c.get('things', []):
        if t.get('quest') == qid and not t.get('used'):
            t['used'] = True
            if qid == 'q41':
                for h in c.get('crew', []):
                    h.pop('coil', None)
            c.get('armed_things', []).remove(qid) if qid in c.get('armed_things', []) else None
            _note(c, 'THING %s used' % qid)
            return True
    return False


def arm_thing(c, qid):
    """Mark a one-use thing ready for the next matching action (side gate, chair, loose page)."""
    if not has_thing(c, qid):
        return False
    armed = c.setdefault('armed_things', [])
    if qid not in armed:
        armed.append(qid)
    return True


def pop_armed_thing(c, qid):
    """Consume an armed thing if it is still available."""
    armed = c.get('armed_things') or []
    if qid in armed:
        armed.remove(qid)
        return use_thing(c, qid)
    return False


def sync_things(c):
    """Keep c['things'] in step when Ruvim's coil (q41) burned through on a hero's Strain roll."""
    if any(t.get('quest') == 'q41' and not t.get('used') for t in c.get('things', [])):
        if not any(h.get('coil') for h in c.get('crew', [])):
            use_thing(c, 'q41')


def give_coil(c, who):
    """Hand Ruvim's rewound stabilizer coil (q41) to the named crew member before it is spent."""
    if not has_thing(c, 'q41'):
        return []
    target = next((h for h in c['crew'] if h['name'] == who or h['name'].split()[0].lower() == who.lower() or h.get('key') == who.lower()), None)
    if target is None:
        return ['Nobody by that name is in the crew.']
    for h in c['crew']:
        h.pop('coil', None)
    target['coil'] = True
    for t in c.get('things', []):
        if t.get('quest') == 'q41' and not t.get('used'):
            t['holder'] = target['name']
            break
    _note(c, 'COIL -> %s' % target['name'].split()[0])
    return ["%s takes Ruvim's stabilizer coil." % target['name']]


def street_chase(c, pursuer='the patrol', foe_bonus=None):
    """RIFT-18 (SQ6, the runner's loose page) & R2 addendum 6: a four-step street chase (starts 2 apart; 4 apart is gone; 0 is caught).
    Holding the loose page (q46) starts the first street or dive chase one step further ahead (3 apart) and spends the page."""
    out = []
    steps = metasphere.CHASE_START
    used_page = False
    if has_thing(c, 'q46'):
        use_thing(c, 'q46')
        steps = metasphere.CHASE_START + 1
        used_page = True
        out.append('The runner\'s loose page: a single road, in pencil, "if they are behind you." You start one step further ahead.')
    start_steps = steps
    skills = ('Athletics', 'Acrobatics', 'Stealth')
    runner = max(c['crew'], key=lambda h: max(rules.skill_bonus(h, s) for s in skills))
    sk = max(skills, key=lambda s: rules.skill_bonus(runner, s))
    rb = rules.skill_bonus(runner, sk)
    fb = (2 + max(1, c['level'] // 2)) if foe_bonus is None else foe_bonus
    out.append('A chase through %s (%d steps between you; four and you are gone).' % (district(c)['Name'].replace('The ', 'the '), steps))
    _note(c, 'STREET_CHASE start %d' % steps)
    rnd = 0
    while 0 < steps < metasphere.CHASE_FAR and rnd < 20:
        rnd += 1
        while True:
            mine, _ = c['dice'].mine(what='%s %s (street chase)' % (runner['name'], sk), who=runner['name'], skill=sk, bonus=rb, against=pursuer)
            theirs, _ = c['dice'].d20(what='%s (street chase)' % pursuer)
            out.append('[ROLL] The chase: %s (%s) d20 %d %+d = %d against %s d20 %d %+d = %d.' % (
                runner['name'], sk, mine, rb, mine + rb, pursuer, theirs, fb, theirs + fb))
            c['dice'].say(out[-1])
            if mine + rb != theirs + fb:
                break
        if mine + rb > theirs + fb:
            steps += 1
            out.append('You open a corner on them (%d steps).' % steps if steps < metasphere.CHASE_FAR else 'Four steps clear: they lose you in the cross-alleys.')
        else:
            steps -= 1
            out.append('They close a step (%d between you).' % steps if steps > 0 else 'Cut off at the corner: they are on you.')
        c['dice'].say(out[-1])
    res = 'away' if steps >= metasphere.CHASE_FAR else 'caught'
    _note(c, 'STREET_CHASE %s r%d' % (res, rnd))
    c['log'] += out
    return {'result': res, 'start_steps': start_steps, 'steps': steps, 'rounds': rnd, 'loose_page_used': used_page, 'lines': out}


def remember_line(mine, q, ch):
    """A person's line for a quest's choice: keyed '<quest> <choice>', where the choice may be the start of its name (Shakespeare's
    names grow: "Deliver it" keys "Deliver it to the envoy, unopened"), else '<quest> any'."""
    exact = mine.get('%s %s' % (q['Id'], ch['Name']))
    if exact:
        return exact
    pre = '%s ' % q['Id']
    hits = [k for k in mine if k.startswith(pre) and not k.endswith(' any') and ch['Name'].startswith(k[len(pre):])]
    return mine[max(hits, key=len)] if hits else mine.get('%s any' % q['Id'])


def speaks(name, line):
    """A person's line, said. Two who finish each other's sentences bring their own marks; '(a new sub-archivist)' is who says it now."""
    if line.startswith('(a '):
        who, line = line[1:].split(') ', 1)
        name = who[0].upper() + who[1:]
    elif line.startswith('('):
        return '%s remembers. %s' % (name, line)
    return '%s: %s' % (name, line.replace('" / "', '" "') if line.startswith('"') else '"%s"' % line)


def remember(c, pid, what):
    """A person keeps hold of one thing about the crew (Shakespeare: the game brings it back at least once)."""
    c['remembers'][pid] = what
    if pid in c['reminded']:
        c['reminded'].remove(pid)
    _note(c, 'REMEMBER %s: %s' % (pid, what))


# ---------------------------------------------------------------------------- Master (0.8.0): "DCs are never shown", as the welcome says and the Prelude keeps
_DC = [(re.compile(x), y) for x, y in ((r' vs DC \d+', ''), (r' \(DC \d+\)', ''), (r'\(DC \d+; ', '('), (r',? ?\bDC \d+(?=[,);])', ''))]


def table(c):
    """The difficulty this life is played at: 'story', 'thick' or 'master'."""
    return c.get('difficulty') or c.get('style') or 'thick'


def hidden(c):
    return table(c) == 'master'


def plain(text):
    for x, y in _DC:
        text = x.sub(y, text)
    return text


def shown(c, o):
    """The buttons as this player may see them: on Master no DC and no odds."""
    return [dict({k: v for k, v in x.items() if k != 'odds'}, label=plain(x['label']), pct=None) for x in o] if hidden(c) else o


def told(c, lines):
    return [plain(x) for x in lines] if hidden(c) else lines


def options(c):
    return shown(c, _options(c))


def _options(c):
    if c['over']:
        return []
    o = []
    if needs.start(c).get('descent'):                                             # RIFT-24: the stair waits for the crew's choice: nothing else
        return needs.options(c)
    if nights.now(c):                                                            # 0.8.0: somebody is there, and nothing else can be done first
        return nights.options(c)
    if c.get('great') or c.get('delve') or c.get('act2', {}).get('ask') or c.get('leaving'):
        return act2.options(c)
    if c.get('mission_ask'):
        return missions.options(c)
    if c.get('mission_pending'):                                                 # RIFT-16: the dive's answer is waiting: read it or carry it sealed
        return missions.options(c)
    if c['day'] in c['story_days'] and not c['job']:
        return [{'cmd': 'story', 'label': 'The story has you today (no board, no pay)', 'pct': None}]
    if c['job']:
        j = c['job']
        if j['kind'] == 'dive':
            o.append({'cmd': 'job dive', 'label': 'Go under: the dive (%s, %s)' % (j['dive']['depth'], j['dive']['owner']), 'pct': None})
            if has_thing(c, 'q45'):
                o.append({'cmd': 'job dive chair', 'label': "  ...from Yusra's best chair (one use: start with Integrity whole)", 'pct': None})
        else:
            q, l = job_odds(c, j), job_odds(c, j, loud=True)
            o.append({'cmd': 'job quiet', 'label': 'Do it quietly (check round, DC %d)' % job_dc(c, j), 'pct': q['Full'], 'odds': q})
            if j['at'] == YARDS_ID and has_thing(c, 'q42'):
                qg = job_odds(c, j, gate=True)
                o.append({'cmd': 'job quiet gate', 'label': "  ...by Marisol's side gate (one use: check round, DC %d)" % job_dc(c, j, gate=True), 'pct': qg['Full'], 'odds': qg})
            if j['hit']:
                o.append({'cmd': 'job loud', 'label': 'Go loud (DC %d; %s will know: -2)' % (job_dc(c, j, loud=True), _the(j['hit']).replace('The ', 'the ')), 'pct': l['Full'], 'odds': l})
                if j['at'] == YARDS_ID and has_thing(c, 'q42'):
                    lg = job_odds(c, j, loud=True, gate=True)
                    o.append({'cmd': 'job loud gate', 'label': "  ...loud, by Marisol's side gate (one use: DC %d; %s will know: -2)" % (job_dc(c, j, loud=True, gate=True), _the(j['hit']).replace('The ', 'the ')), 'pct': lg['Full'], 'odds': lg})
        o.append({'cmd': 'job drop', 'label': 'Hand the job back', 'pct': None})
        return o
    o += needs.options(c) if not act2.here(c) else []                            # RIFT-15: act 1's three needs (each takes the day)
    o += act2.options(c)                                                         # 0.8.0: the way to Act 2, and its six story days
    o += missions.options(c)                                                     # RIFT-16: the four first questline missions, at Trusted
    d = district(c)
    for p in people_here(c):
        o.append({'cmd': 'talk %s' % p['Id'], 'label': 'Talk to %s, %s' % (p['Name'], p['What']), 'pct': None})
    if c['at'] == c['data']['Fixer']['At']:
        o.append({'cmd': 'fixer', 'label': '%s: %s' % (c['data']['Fixer'].get('Booth', 'The back booth'), c['data']['Fixer']['Called']), 'pct': None})
        if has_thing(c, 'q43') and c.get('fourth_job_day') != c['day'] and c['day'] not in c['story_days']:
            o.append({'cmd': 'thing q43', 'label': 'Say the thirteenth name to %s (one use: a fourth job on the wall today)' % c['data']['Fixer']['Called'], 'pct': None})
    if True:
        if not any(x.startswith('d%d-' % c['day']) for x in c['jobs_done']):      # a board job takes the day: one a day
            for j in board(c):
                if hires(c, j) and c['at'] in posted(c, j):                       # given out where its employer is
                    o.append({'cmd': 'take %s' % j['id'], 'label': 'JOB%s (it takes the day), %s, %d cr: %s %s' % (' (major)' if j['major'] else '', j['who'], j['pay'], j['text'], ('It is against %s.' % _the(j['hit']).replace('The ', 'the ')) if j['hit'] else 'It is against nobody who counts.'), 'pct': None})
    if c['part'] + QUEST_PARTS - 1 <= PARTS_A_DAY:
        for q in quests_here(c):
            if q['Id'] not in c['heard']:
                if q.get('Skills'):
                    od = quest_odds(c, q)
                    o.append({'cmd': 'hear %s' % q['Id'], 'label': 'Trouble here: %s. Hear it out (check round, DC %d)' % (q['Title'], sq_dc(c, q)), 'pct': od['Full'], 'odds': od})
                    hp = quest_help_pair(c, q)
                    if hp:
                        od_h = quest_odds(c, q, help_=True)
                        o.append({'cmd': 'hear %s help' % q['Id'], 'label': '  ...with Help: %s backs %s (advantage, check round, DC %d)' % (hp[2][0], hp[3][0], sq_dc(c, q)), 'pct': od_h['Full'], 'odds': od_h})
                else:
                    o.append({'cmd': 'hear %s' % q['Id'], 'label': 'Trouble here: %s. Hear it out' % q['Title'], 'pct': None})
                continue
            band = c.get('sq_band', {}).get(q['Id'], 'FULL')
            for i, ch in enumerate(q['Choices']):
                o.append({'cmd': 'quest %s %d' % (q['Id'], i + 1), 'label': '%s: %s' % (q['Title'], _way_text(ch, band, act2.quest_after(c, q['Id'], i))), 'pct': None})
    for l in d['Links']:
        ride = max(d.get('Ride', 0), district(c, l).get('Ride', 0))                # 0.8.0: the skyrail, half a day each way
        if ride and c['part'] + ride > PARTS_A_DAY and l not in c['closed']:
            o.append({'cmd': None, 'label': 'The skyrail to %s takes half a day: too late today' % district(c, l)['Name'].replace('The ', 'the '), 'pct': None})
        elif ride and l not in c['closed']:
            o.append({'cmd': 'go %s' % l, 'label': 'Take the skyrail to %s (half a day)' % district(c, l)['Name'].replace('The ', 'the '), 'pct': None})
        elif l in c['closed']:
            o.append({'cmd': None, 'label': '%s is closed: the green tide' % district(c, l)['Name'], 'pct': None})
        else:
            o.append({'cmd': 'go %s' % l, 'label': 'Walk to %s' % _in(district(c, l)['Name']), 'pct': None})
    o.append({'cmd': 'sleep', 'label': 'Find a bed: the day ends', 'pct': None})
    return o


def quest_bonuses(c, q):
    """Each hero's best of the side quest's five skills."""
    skills = q['Skills']
    return [(h['name'], max(skills, key=lambda s: rules.skill_bonus(h, s)), max(rules.skill_bonus(h, s) for s in skills)) for h in c['crew']]


def sq_dc(c, q=None):
    """RIFT-18 (Gandor 17:12): DC 14 in Elysium Drift; R13: 15 in New Jerusalem, and what Notice adds at an office."""
    return c['data'].get('QuestDC', SQ_DC) + (act2.heat_dc(c, q['At']) if q else 0)


def quest_entries(c, q):
    return rounds.entries(c['crew'], q['Skills'], act2.heat_dis(c, q['At']))


def quest_help_pair(c, q):
    """RIFT-18 (Gandor 17:12): one Help in a side quest's check round: the lowest roller backs the sharpest."""
    es = quest_entries(c, q)
    p = rounds.pair(es)
    return p and (p[0], p[1]) + tuple((es[i]['name'], es[i]['skill'], es[i]['bonus']) for i in p)


def quest_odds(c, q, help_=False):
    """Exact Full / Half / Fewer odds for a side quest's check round (with or without one Help)."""
    return rounds.odds(quest_entries(c, q), sq_dc(c, q), help_)


def _look(c, q, out, help_=False):
    """RIFT-18 (Gandor 17:12): the side quest's check round, on hearing it out (no Part of its own: the choice pays the one Part).
    It never decides the choice: it decides what the crew SEES of each way, and what looking costs."""
    out += act2.quest_scene(c, q)
    out.append(q.get('Goal', ''))
    band, key, missed, total = rounds.roll(c['dice'], quest_entries(c, q), sq_dc(c, q), out, help_)
    hp = help_
    out.append(rounds.said(q['Bands'], key, missed))
    c.setdefault('sq_band', {})[q['Id']] = band
    if band == 'HALF':
        lo = min(c['crew'], key=lambda h: total[h['name']])
        lo['hd'] = max(0, lo.get('hd', 0) - 1)
        out.append('(%s spends a hit die. You will see what each way costs, but not what it leaves behind.)' % lo['name'])
    elif band == 'FEWER':
        for h in c['crew']:
            h['hd'] = max(0, h.get('hd', 0) - 1)
        if c['data'].get('Heat'):                                          # R13 s2: in New Jerusalem a Fewer is noticed instead
            out.append('(Every one of you spends a hit die, and you have been noticed. You will see only the ways themselves.)')
            act2.notice(c, 1, 'you asked too many questions', out)
        else:
            c['trouble_twice'] = q['At']
            out.append('(Every one of you spends a hit die, and %s will be twice as rough tonight. You will see only the ways themselves.)' % district(c, q['At'])['Name'].replace('The ', 'the '))
    else:
        out.append('(You will see what each way costs and what it leaves behind.)')
    _note(c, 'LOOK %s %s%s' % (q['Number'], band, ' help' if hp else ''))


SQ_DC = 14                              # RIFT-18 (Gandor 17:12): a side quest's check round, DC 14, the quest's five skills


def _way_text(ch, band, now=''):
    """RIFT-18: what the crew sees of a way, by the band: FULL its Standing and its After; HALF its Standing only; FEWER its own words only."""
    words = ch['Text'].split(':')[0] if ':' in ch['Text'] else ch['Text']
    st = ', '.join('%s %+d' % (f, v) for f, v in ch['Standing'].items()) or 'no standing, no Influence'
    if band == 'FEWER':
        return words
    if band == 'HALF':
        return '%s (%s)' % (words, st)
    aft = now or ch.get('AfterDay') or ch.get('After') or 'nothing the city will show'
    return '%s (%s; after: %s)' % (words, st, aft)


def _home(c, job):
    """After a job the crew goes home to the bar; the night's street trouble is rolled for the district the job was in."""
    c['night_at'] = job['at'] if job['at'] in c['flux'] and not district(c, job['at'])['Dive'] else None
    c['at'] = job.get('given_at') or c['data']['Fixer']['At']                        # Gandor 16:08 (BAD 5): the crew sleeps where the job was GIVEN


def _spend(c, parts, out):
    was_night = night(c)
    c['part'] += parts
    if c['part'] > PARTS_A_DAY:
        _new_day(c, out)
        out += arrive(c)                                                           # nothing, while somebody is in the way of the night
        return
    if night(c) and not was_night:
        out.append('Night comes down on %s.' % _in(district(c)['Name']))
        out.append(district(c)['Night'])
        out += act2.dusk(c)


def rest(c):
    """R15 addendum 4 (Gandor 19:06): every night the crew sleeps is a LONG REST: hit points, Breach Points, 2 Strain off (as the prelude),
    and HALF the hit dice back (the night at the engine, after the descent, gives none back)."""
    keep = c.pop('night_hd_kept', False)
    for h in c['crew']:
        hd = h.get('hd', 0)
        rules.long_rest(h)
        h.pop('integrity', None)
        h['hd'] = hd if keep else min(h['level'], hd + max(1, h['level'] // 2))


def _new_day(c, out):
    twice = c.pop('trouble_twice', None)                                              # RIFT-18: a side quest's FEWER rolls that district's trouble twice
    if c.get('night_hd_kept'):                                                        # R15 addendum 7: no street trouble on a night in the vault
        c['night_at'] = None
        trs, twice = [], None
    else:
        trs = [street_trouble(c)]
    if twice:
        c['night_at'] = twice
        trs.append(street_trouble(c, '|again'))
    for tr in [x for x in trs if x]:
        out.append('%s. ' % ('In the night' if tr['at'] == c['at'] else 'On the way home through %s' % district(c, tr['at'])['Name'].replace('The ', 'the '))
                   + (L(c, 'Trouble', tr['what'], lost=tr.get('lost', 0)) or tr['what']))
        if tr['what'] != 'a pickpocket':                                              # 0.8.0 (GEM-704): it is met, not only said
            nights.trouble(c, tr)
    if not nights.now(c):
        _dawn(c, out)


def _clocks_alone(c, out):
    """The morning's own ticks. A lost fight's two days have them too, a day at a time (Gandor 12-22 11:29: not twice over)."""
    for k in c['data']['Clocks']:                                                     # a clock left alone ticks every four days
        if k['Id'] not in c['filled'] and c['day'] - c['clock_day'][k['Id']] >= k.get('Days', CLOCK_DAYS):
            c['clock_day'][k['Id']] = c['day']
            if c['clock_hold'].pop(k['Id'], None):                                    # addendum 5: stopped, this once
                _note(c, 'CLOCK %s held' % k['Id'])
                continue
            if c.get('stair_held') and k['Id'] == 'the-lower-stair':                # NJ6, hidden: the stoppage is over
                c.pop('stair_held')
                out.append(act2.T('Clocks', k['Id'], 'starts_again'))
            out += clock_move(c, k['Id'], +1, 'left alone')


def _dawn(c, out):
    """The rest of the night, and the morning after it."""
    c['day'] += 1
    c['part'] = 1
    out.append('-- Day %d --' % c['day'])
    rest(c)                                                                           # R15 addendum 4: every night the crew sleeps is a long rest
    cost = 0 if c.pop('story_night', False) else upkeep(c)                            # R15 addendum 6 (Gandor 19:18): after a story, need or mission day
    if cost:                                                                          # the crew is put up by whoever the day was for
        paid = min(c['credits'], cost)
        c['credits'] -= paid
        c['upkeep_paid'] += paid
        c['owed'] += cost - paid
        out.append('Upkeep: %d credits.' % cost if paid == cost else 'Upkeep: %d credits, and you had %d. Somebody sleeps badly.' % (cost, paid))   # RIFT-26: Shakespeare 12:20
    for did, until in list(c['closed'].items()):                                      # the tide goes out: the district falls to 7
        if c['day'] > until:
            del c['closed'][did]
            c['flux'][did] = 7
            c['flux_day'][did] = c['day']
            out.append('The tide has gone out of %s. It is %s, and open.' % (_in(district(c, did)['Name']), flux_word(7)))
    for did, n in c['flux'].items():                                                  # seven quiet days: -1, never below where it started
        start = district(c, did)['Flux']
        if did not in c['closed'] and n > start and c['day'] - c['flux_day'][did] >= FLUX_QUIET:
            c['flux_day'][did] = c['day']
            out += flux_move(c, did, -1, 'seven quiet days')
            c['flux_day'][did] = c['day']
    _clocks_alone(c, out)
    _cool(c, out)
    act2.open_page(c, out)
    if act2.here(c):
        act2.on_dawn(c, out)
        nights.letter_due(c, out)
    else:
        needs.on_new_day(c, out)                                                      # RIFT-15: past day 16 the clocks do not wait
    ev = hunt_roll(c) if not (nights.now(c) or c.get('letter')) else None
    if ev:
        if ev['kind'] != 'kill squad':
            out.append('%s lean on you. %s' % (_the(ev['faction']), L(c, 'Pressure', ev['what']) or (ev['what'] + '.')))
        nights.hunt(c, ev, out)                                                       # 0.8.0 (GEM-704): they come, and it is met
    c['last_event'] = ev


def act(c, cmd, result=None):
    n = len(c['log'])
    out = _act(c, cmd, result)
    c['log'][n:] = told(c, c['log'][n:])
    return told(c, out)


def _act(c, cmd, result=None):
    """Do one thing. result: for 'job dive', what the dive came to ('Full' | 'Half' | 'Fewer') when the caller has run it
    (phoenix.metasphere); left out, the engine's careful bot dives. Returns the lines."""
    if c['over']:
        return []
    if cmd == 'need KEY-1 A':                                         # RIFT-26: the old single KEY-1 A (bots, old picks): pay if you can, else owe
        cmd = 'need KEY-1 A1' if 'need KEY-1 A1' in [o['cmd'] for o in options(c)] else 'need KEY-1 A2'
    if isinstance(cmd, str) and cmd.startswith('thing q41 ') and has_thing(c, 'q41'):
        out = give_coil(c, cmd[len('thing q41 '):].strip())
        c['log'] += out
        return out
    if isinstance(cmd, str) and cmd in ('thing q42', 'thing q45') and has_thing(c, cmd.split()[1]):
        qid = cmd.split()[1]
        arm_thing(c, qid)
        msg = "Marisol's side gate is ready for your next Blacklight Yards job." if qid == 'q42' else "Yusra's best chair is ready for your next dive."
        c['log'].append(msg)
        return [msg]
    if cmd is None or cmd not in [o['cmd'] for o in options(c)]:
        c['log'].append('You cannot do that here.')
        return ['You cannot do that here.']
    out = []
    D = c['data']
    if cmd.startswith('night '):                                           # 0.8.0: the night's trouble or the morning's, met
        nights.act(c, cmd, out)
        out += arrive(c)
        c['log'] += out
        return out
    if cmd.split()[0] in ('mission', 'need', 'act2', 'delve'):             # RIFT-16 / RIFT-15 / 0.8.0: missions, needs and act2 turn the day
        c['story_night'] = True                                            # R15 addendum 6: no upkeep the night after (popped at dawn)
        out += {'mission': missions, 'need': needs}.get(cmd.split()[0], act2).act(c, cmd)
        if not nights.now(c):                                              # the step did not end the day, or it was a day's ride (Oracle: the next night is the city's)
            c.pop('story_night', None)
        c['log'] += out
        return out
    if cmd == 'story':
        _note(c, 'STORY')
        c['story_night'] = True
        out.append('The day is the story\'s.')
        _new_day(c, out)
        out += arrive(c)
    elif cmd.startswith('go '):
        ride = max(district(c).get('Ride', 0), district(c, cmd[3:]).get('Ride', 0))
        c['at'] = cmd[3:]
        _note(c, '@%s' % c['at'])
        act2.on_the_way(c)
        if ride:
            _spend(c, ride, out)
        out += arrive(c)
    elif cmd.startswith('talk '):
        p = next(x for x in D['People'] if x['Id'] == cmd[5:])
        if p['Id'] not in c['met']:
            c['met'].append(p['Id'])
            now = c['remembers'].get(p['Id']) if act2.here(c) else None        # met after what you did here: they do not say it is as it was
            out.append(speaks('%s, %s' % (p['Name'], p['What']), now) if now else '%s, %s. "%s"' % (p['Name'], p['What'], p['First']))
            _note(c, 'MET %s' % p['Id'])
        elif p['Id'] not in c['reminded'] and p['Id'] in c['remembers']:
            c['reminded'].append(p['Id'])                                  # what you did, said once, the next time you speak
            line = c['remembers'][p['Id']]
            out.append(speaks(p['Name'], line))
            _note(c, 'REMINDED %s' % p['Id'])
        else:                                                              # Doc RIFT-09 BAD 5: once they know you they KEEP knowing you (their default line)
            known = (c['data'].get('Lines', {}).get('Remember', {}).get(p['Id']) or {}).get('default')
            if act2.here(c):                                                   # Shakespeare 12-22: what they lived through stays with them
                known = c['remembers'].get(p['Id']) or known
            out.append(speaks(p['Name'], known or p['First']))
    elif cmd == 'fixer':
        f = D['Fixer']
        out += act2.hesham(c) if act2.here(c) else ['%s: "%s"' % (f['Called'], f['Lines'][rank(c)])]
        if 'a fixer who will not answer' in c['pressure']:
            c['pressure'].remove('a fixer who will not answer')
            out.append('(She did not answer yesterday. She does not say why.)' if not act2.here(c) else '(The desk was closed to you yesterday. Nobody says why.)')
        today = [j for j in board(c) if j['id'] not in c['jobs_done']]
        wall = f.get('Wall', 'on the wall')
        out += ['    %s, %d cr%s: %s%s%s' % (wall[0].upper() + wall[1:], j['pay'], (' (major: %d on a Full)' % int(j['pay'] * MAJOR_BONUS)) if j['major'] else '', j['text'],
                                                    '' if c['at'] in posted(c, j) else ' Ask for it at %s.' % _or([district(c, x)['Name'].replace('The ', 'the ') for x in posted(c, j)]), '' if hires(c, j) else '   [%s will not hire you]' % _the(j['who']).replace('The ', 'the ')) for j in today] or ['  ' + f.get('Bare', 'The wall is bare today.')]
    elif cmd == 'thing q43':
        use_thing(c, 'q43')
        c['fourth_job_day'] = c['day']
        f = D['Fixer']
        out.append('You say the name Eszter did not sign for. %s looks at you once, reaches under the bar, and pins a fourth card to the far wall.' % f['Called'])
        j4 = next((j for j in board(c) if j.get('fourth')), None)
        if j4:
            out.append('    On the far wall, %d cr%s: %s' % (j4['pay'], (' (major: %d on a Full)' % int(j4['pay'] * MAJOR_BONUS)) if j4['major'] else '', j4['text']))
    elif cmd.startswith('take '):
        c['job'] = dict(next(j for j in board(c) if j['id'] == cmd[5:]), given_at=c['at'])
        out.append('You take it. %s' % c['job']['text'])
        _note(c, 'TAKE %s' % c['job']['id'])
    elif cmd == 'job drop':
        _note(c, 'DROP %s' % c['job']['id'])
        c['job'] = None
        out.append(L(c, 'HandBack') or 'You hand it back. Zen does not look up.')
    elif cmd in ('job quiet', 'job loud', 'job quiet gate', 'job loud gate'):
        j, loud = c['job'], 'loud' in cmd
        gate = cmd.endswith(' gate') or (j['at'] == YARDS_ID and pop_armed_thing(c, 'q42'))
        if cmd.endswith(' gate'):
            use_thing(c, 'q42')
        dc = job_dc(c, j, loud, gate)
        if gate:
            out.append("Marisol left the customs shed's side gate on the latch. You start already inside (DC %d)." % dc)
        band, _, _, _ = rounds.roll(c['dice'], job_entries(c, j), dc, out)
        res = {'FULL': 'Full', 'HALF': 'Half', 'FEWER': 'Fewer'}[band]
        got = settle(c, j, res, loud=loud)
        out += ['%s (%s)' % (got[0], res)] + got[1:]
        _home(c, j)
        c['job'] = None
        _spend(c, PARTS_A_DAY, out)                                        # a board job takes the day
    elif cmd in ('job dive', 'job dive chair'):
        j = c['job']
        use_chair = (cmd == 'job dive chair') or pop_armed_thing(c, 'q45')
        if cmd == 'job dive chair':
            use_thing(c, 'q45')
        elif not use_chair and result is None and has_thing(c, 'q45') and any(
                h.get('integrity') is not None and h['integrity'] < rules.integrity_max(h['hp_max'], rules.prof(h['level']), h.get('net_native', False))
                for h in c['crew']):
            use_chair = use_thing(c, 'q45')
        if use_chair:
            out.append("Half an hour on Yusra's best chair first: every diver goes under with Integrity whole.")
        if result is None:
            dv = metasphere.bot(metasphere.start(metasphere.generate(j['dive']['seed'], j['dive']['depth'], j['dive']['owner'], difficulty=table(c)), c['crew'], seed=j['dive']['seed'],
                                                 chair=use_chair, loose_page=has_thing(c, 'q46'), thimble=has_thimble(c)), 'careful')
            if dv.get('loose_page_used'):
                use_thing(c, 'q46')
                out.append('The runner\'s loose page: a single road, in pencil, "if they are behind you." You start one step further ahead.')
            sync_things(c)
            result, seen = dive_result(dv)
            out.append('The dive: %s.' % dv['over'])
        else:
            seen = None
        if result == 'Left':                                               # Gandor 16:15 (BAD 4): left before any node was opened: LEFT. Nothing moves.
            out.append('You came out before you had touched anything. Nobody knows you were there. The job goes back on the wall.')
            _note(c, 'LEFT %s' % j['id'])
        else:
            out += settle(c, j, result, seen=seen)
        _home(c, j)
        c['job'] = None
        _spend(c, PARTS_A_DAY, out)
    elif cmd.startswith('hear '):
        parts_cmd = cmd.split()
        qid, help_ = parts_cmd[1], (len(parts_cmd) > 2 and parts_cmd[2] == 'help')
        q = next(x for x in D['Quests'] if x['Id'] == qid)
        c['heard'].append(q['Id'])
        out.append('%s.' % q['Title'].upper() if q.get('Scene') else '%s. %s' % (q['Title'].upper(), q['Trouble']))   # Shakespeare 19:33 (1): the Scene says it
        _note(c, 'HEARD %s' % q['Number'])
        if q.get('Skills'):
            _look(c, q, out, help_=help_)
    elif cmd.startswith('quest '):
        _, qid, n = cmd.split()
        q = next(x for x in D['Quests'] if x['Id'] == qid)
        ch = q['Choices'][int(n) - 1]
        c['quests'][qid] = ch['Name']
        out.append('%s. %s' % (q['Title'].upper(), ch['Name']) if ch.get('Result') else '%s. %s' % (q['Title'].upper(), ch['Text']))   # Shakespeare 19:33 (2)
        if ch.get('Result'):                                               # Gandor's hand-play (BAD 11): the kind choice said nothing. Shakespeare's Result line, every way
            out.append(ch['Result'])
        for f, v in ch['Standing'].items():
            out += move(c, f, v, 'quest %s' % q['Number'], floor=True)     # R3: a side quest's +2 is not capped; its -1 stops at -5 (Gandor 14:55)
        if ch['After'] and ch['Standing']:                                 # Gandor 14:22: a choice that moves no standing earns no Influence
            now = act2.quest_after(c, qid, int(n) - 1)
            seen = {'Any': now} if now else {'Any': ch['After'], 'Day': ch.get('AfterDay'), 'Night': ch.get('AfterNight')}
            c['after'].setdefault(q['At'], []).append(seen)                # and shows nothing in the city
            out.append('After: %s' % _after(c, seen))
            out += add_influence(c, 1, 'a district changed')              # R8
        act2.notice(c, ch.get('Notice', 0), 'what you carried out', out)    # 0.8.0: New Jerusalem's quests move its heat and its clock
        for k, n in ch.get('Clock', {}).items():
            out += clock_move(c, k, n, q['Title'])
        for k, n in ch.get('Hold', {}).items():
            if k in c['filled']:                                               # 0.8.1: there is nothing left to stop
                continue
            c['clock_day'][k] += n                                             # stopped for n days
            c['stair_held'] = True
            out.append(act2.T('Clocks', k, 'stopped'))
        if ch.get('Seals'):
            out += flux_move(c, q['At'], -2, 'it was sealed')              # tables 2: a side quest's "seal it" choice: -2
        if QUEST_PAY:
            c['credits'] += QUEST_PAY * c['act']
            out.append('For the trouble: %d credits.' % (QUEST_PAY * c['act']))
        thing = ch.get('Thing') or q.get('Thing')                          # the giver's thing (Shakespeare names each; until then it has no name)
        t_id, t_rule = THING_RULES.get(q['Id'], (q['Id'], ''))
        entry = {'quest': q['Id'], 'id': t_id, 'name': thing or 'something of %s' % q['Title'], 'sells': THING_SELLS, 'used': False}
        if q['Id'] == 'q41' and c['crew']:
            for h in c['crew']:
                h.pop('coil', None)
            holder = max(c['crew'], key=lambda h: h.get('strain', 0))
            holder['coil'] = True
            entry['holder'] = holder['name']
        c['things'].append(entry)
        if thing:
            out.append('For the trouble: %s.' % thing.rstrip('.'))
            if q['Id'] == 'q41' and entry.get('holder'):
                out.append("(%s holds it. %s.)" % (entry['holder'], t_rule))
            elif t_rule:
                out.append('(%s.)' % t_rule)
        if ch['Strain']:
            for h in c['crew']:
                for x in rules.add_strain(h, c['dice'], 1, why=q['Title']):
                    out.append('[ROLL] %s, the mutation die: d20 %d vs Strain %d. %s%s' % (h['name'], x['roll'], x['strain'], rules.mut_text(x) if x['mutated'] else 'Nothing yet.', rules.coil_note(x)))
            sync_things(c)
        said = D.get('Lines', {}).get('Remember', {})
        for p in D['People']:                                              # the people who would see it keep hold of it (Shakespeare's lines, by quest and choice)
            mine = said.get(p['Id'], {})
            line = remember_line(mine, q, ch)
            if line:
                remember(c, p['Id'], line)
            elif not said and (p['Name'].split()[-1] in ch['Text'] or p['Name'].split()[0] in ch['Text']):
                remember(c, p['Id'], '(%s: you chose "%s".)' % (q['Title'], ch['Name']))
        out += shard_found(c, QUEST_SHARD.get(q['Number']) or q.get('ShardId') or q['Shard'])   # Gandor 10:45: the shard's Id, not its prose
        _note(c, 'QUEST %s -> %s' % (q['Number'], ch['Name']))
        _spend(c, QUEST_PARTS, out)
    elif cmd == 'sleep':
        _new_day(c, out)
        out += arrive(c)
    c['log'] += out
    return out


def dive_result(dv):
    """What a dive came to, as a job: Full (out with it, nobody dumped), Half (got it, somebody dumped or the alarm went),
    Fewer (came out without it, or everyone dumped). And whether the crew was seen (the alarm, or a fight)."""
    got = bool(dv.get('got'))
    dumped = any(a['out'] for a in dv['avatars'])
    touched = dv.get('seen') or dv.get('found') or dv.get('alarm') or dv.get('alarmed') or dv.get('fight') or \
        any(n.get('done') or n.get('open') for n in dv['site']['nodes'].values() if isinstance(n, dict))
    if not got and not dumped and not touched:                             # Gandor 16:15: left before any node is opened: nothing moves
        return 'Left', False
    seen = bool(dv.get('alarmed')) or dumped
    if got and dv['over'] != 'dumped':
        return ('Half' if dumped or dv.get('alarmed') else 'Full'), seen
    return 'Fewer', True


# ---------------------------------------------------------------------------- the bot
def bot(c, style='careful', days=16):
    """Lives in the city for days (R2: act 1 is 16). 'careful': one quiet job a day, then talks to everyone and does the side quests
    for its best friend's side. 'loud': goes loud whenever it can. 'mercenary': the best pay, quiet. journal(c) is its shorthand log."""
    end = c['day'] + days
    guard = 0
    fixer = c['data']['Fixer']['At']
    quested = None                                                          # one side quest a day at most, then the job
    while c['day'] < end and guard < 5000:
        guard += 1
        o = {x['cmd']: x for x in options(c) if x['cmd']}
        if 'story' in o:
            act(c, 'story')
            continue
        if nights.now(c):
            act(c, nights.bot_pick(c, style))
            continue
        if c['job']:
            act(c, 'job dive' if 'job dive' in o else ('job loud' if style == 'loud' and 'job loud' in o else 'job quiet'))
            continue
        quests = style != 'mercenary' and quested != c['day'] and c['part'] + QUEST_PARTS - 1 <= PARTS_A_DAY
        talk = [k for k in o if k.startswith('talk ') and (k[5:] not in c['met'] or (k[5:] in c['remembers'] and k[5:] not in c['reminded']))]
        quest = [k for k in o if k.startswith('quest ')] if quests else []
        hear = [k for k in o if k.startswith('hear ')] if quests else []
        take = [k for k in o if k.startswith('take ')]
        worked = any(x.startswith('d%d-' % c['day']) for x in c['jobs_done'])
        want = _next_place(c, style if quests else 'mercenary')
        if talk:
            cmd = talk[0]
        elif hear:
            cmd = hear[0]
        elif quest:
            cmd = max(quest, key=lambda k: _quest_score(c, k))
            quested = c['day']
        elif want and want != c['at'] and _toward(c, want) != c['at']:
            cmd = 'go %s' % _toward(c, want)                                # people to meet, or today's one side quest, before the job
        else:
            open_ = [] if worked else [j for j in board(c) if hires(c, j)]
            best = max(open_, key=lambda j: ((j['pay'], j['id']) if style == 'mercenary' else (c['standing'][j['who']], j['id']))) if open_ else None
            if best is None:
                cmd = 'sleep'
            elif 'take %s' % best['id'] in o:
                cmd = 'take %s' % best['id']
            else:
                near = min(posted(c, best), key=lambda x: _dist(c, x))
                step = _toward(c, near)
                cmd = ('go %s' % step) if step != c['at'] else 'sleep'
        act(c, cmd)
    return c


def _quest_score(c, cmd):
    _, qid, n = cmd.split()
    ch = next(q for q in c['data']['Quests'] if q['Id'] == qid)['Choices'][int(n) - 1]
    return sum(c['standing'][f] * v for f, v in ch['Standing'].items())


def _next_place(c, style='careful'):
    """The nearest-listed district with somebody unmet, or a side quest it has the Parts for today."""
    time = c['part'] + QUEST_PARTS - 1 <= PARTS_A_DAY and style != 'mercenary'
    for d in c['data']['Districts']:
        if any(p['At'] == d['Id'] and p['Id'] not in c['met'] for p in c['data']['People']):
            return d['Id']
        if time and any(q['At'] == d['Id'] and q['Id'] not in c['quests'] for q in c['data']['Quests']):
            return d['Id']
    return None


def _dist(c, goal):
    n, at = 0, c['at']
    seen = {at}
    edge = [at]
    while edge and goal not in edge:
        edge = [l for x in edge for l in district(c, x)['Links'] if l not in seen and l not in c['closed']]
        seen.update(edge)
        n += 1
    return n if edge else 99


def _toward(c, goal):
    seen, q = {c['at']: None}, [c['at']]
    while q:
        x = q.pop(0)
        if x == goal:
            while seen[x] is not None and seen[x] != c['at']:
                x = seen[x]
            return x
        for l in district(c, x)['Links']:
            if l not in seen and l not in c['closed']:
                seen[l] = x
                q.append(l)
    return c['at']


# ---------------------------------------------------------------------------- the prelude's crew comes to the city, and the city saves (RIFT-23)
PRELUDE_ADVANCE = 200  # Doc RULED 12-15 12:27: a carried crew starts with 200, the Syndicate's advance on the job the end screen names (Gandor may change it)
PRELUDE_PAY = {}     # RIFT-23: anything MORE the prelude paid, by flag. None yet: sq-syndicate/sq-resistance mean a job was OFFERED, not paid.


def from_prelude(st, data=None):
    """RIFT-23 (push 2, 12-15): the city as THIS prelude leaves it. The crew are the same four, re-sheeted to level 6 (R2) and keeping what
    they lived (Strain, mutations); the credits are what the prelude paid, and no cold 200 (Gandor 19:41); the prelude's choices ride along
    as flags the city can read (c['prelude_flags']) and its journal carries on. Seed, difficulty and own dice carry too."""
    by_name = {rules.sheet(k, 6)['name']: k for k in rules.ORDER}
    old = [h for h in st.get('Crew', []) if h.get('Name') in by_name]
    keys = [by_name[h['Name']] for h in old] or list(rules.ORDER)
    crew = rules.new_crew(keys, level=6)
    for n, h in zip(crew, old):
        n['strain'] = int(h.get('Strain', 0))
        n['mutations'] = len(h.get('Mutations') or [])
        n['mutation_list'] = list(h.get('Mutations') or [])
    paid = PRELUDE_ADVANCE + sum(v for f, v in PRELUDE_PAY.items() if f in st.get('Flags', []))
    pc = st.get('Clocks', {})                                       # the prelude's three clocks go on as the city's (P-1 names to the city's Ids)
    clocks = {'riftflare-crossroads': pc.get('Syndicate', 0), 'the-splinter': pc.get('Splinter', 0), 'project-abyss': pc.get('Abyss', 4)}
    style = st.get('Style', 'thick')
    c = new_city(data=data, seed=st.get('Seed', 1), crew=crew, credits=paid, opening=False, clocks=clocks, difficulty=style)
    c['prelude_flags'] = list(st.get('Flags', []))
    c['style'], c['difficulty'], c['own_dice'] = style, style, bool(st.get('OwnDice'))
    c['journal'] = list(st.get('Journal', [])) + c.get('journal', [])
    c['carried'] = True
    ln = (c['data'].get('Lines') or {}).get('OpeningCarried')        # Shakespeare's line for a crew that came from the prelude (asked 12-15)
    if ln:
        c['log'].insert(0, ln.replace('{credits}', str(paid)))
    return c


def to_plain(c):
    """The city as plain data: everything but the data (read again from the data file) and the dice (their state is kept)."""
    out = {k: v for k, v in c.items() if k not in ('data', 'dice')}
    out['story_days'] = sorted(c.get('story_days', ()))
    st = c['dice'].r.getstate()
    out['_dice'] = [st[0], list(st[1]), st[2]]
    out['_city'] = c['data'].get('Id', 'elysium_drift')
    out['_version'] = 1
    return out


def save_city(c, path):
    """The city to a file, written beside the old one and swapped in."""
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as h:
        json.dump(to_plain(c), h)
    os.replace(tmp, path)
    return path


BY_ID = ('standing', 'last_loss', 'flux', 'flux_day', 'clocks', 'clock_day', 'needs', 'missions')   # one entry for each faction, district, clock or need


def _fill(c):
    """GEM-532: what an older version did not keep is filled in from a fresh city of the same day, so a missing part does not close
    the window days later (flux_day and last_loss did). What is there is not touched."""
    new = new_city(data=c['data'], seed=c.get('seed', 1), day=c['day'], difficulty=c.get('difficulty') or c.get('style') or 'thick', opening=False)
    for k, v in new.items():
        if k not in c:
            c[k] = v if k not in ('log', 'journal') else []
        elif k in BY_ID and isinstance(c[k], dict):
            for x, y in v.items():
                if (k, x) != ('needs', 'shards'):                      # that list joined the one list
                    c[k].setdefault(x, y)
    for h in c['crew']:                                                # a hero's own sheet has the parts a later version added
        k = h.get('key') or next((k for k in rules.ORDER if rules.sheet(k)['name'] == h['name']), None)
        for x, y in (rules.new_crew([k], level=h.get('level', c['level']))[0] if k else {}).items():
            h.setdefault(x, y)


def from_plain(obj, data=None):
    c = dict(obj)
    c['data'] = data or load(str(obj.get('_city') or 'elysium_drift').replace('-', '_'))
    c['story_days'] = set(obj.get('story_days', []))
    c['dice'] = rules.Dice(c.get('seed', 1))
    if obj.get('_dice'):
        a, b, g = obj['_dice']
        c['dice'].r.setstate((a, tuple(b), g))
    for k in ('_dice', '_city', '_version'):
        c.pop(k, None)
    byprose = {q['Shard']: QUEST_SHARD.get(q['Number']) for q in c['data'].get('Quests', []) if q.get('Shard')}   # Gandor 10:45: an old save's prose to its Id
    c['shards'] = [byprose.get(x) or x for x in c.get('shards', [])]
    old = (c.get('needs') or {}).pop('shards', None) or []             # and needs.py's own list joins the one list
    c['shards'] += [x for x in old if x not in c['shards']]
    _fill(c)
    return c


def load_city(path, data=None):
    with open(path, encoding='utf-8') as h:
        obj = json.load(h)
    return from_plain(obj, data)
