"""Act 2, The Thrones, in the city engine (0.8.0, GEM-704): the way there, New Jerusalem's Notice, the six story days, and the act's end.

Numbers: Gandor, RIFT_acts-2-and-3_numbers_v1 (R13, with addenda 1 and 3), RIFT_new-jerusalem-and-havnholm_tables_v1 (R4), his note on Notice
(12-14 14:40). Words: Shakespeare, data/act2_spine.json (his RIFT_act-2_spine_words_v1, as is) and data/act2_cuts.json (his act-end cutscenes).
data/act2_words.json (his missing lines of 12-22). What Gandor's papers left open he answered 12-22 11:29 (RIFT_0.8.0_act-2_eight-answers).

The city calls: door(c) and options(c) for the buttons, act(c, cmd) for 'act2 ...' and 'delve ...', on_dawn(c, out) every morning in New Jerusalem.
State: c['act2'] = {'done': how many story days, 'arrived': day, 'flags': [], 'ask': the scene that waits for an answer or None, 'over': None | the way out}
       c['delve'] = {'id', 'i', 'wait'} while the crew is on a stair;  c['notice'], c['notice_day'];  c['been'] = what a city left behind looked like."""
import copy
import json, os
from . import echoes, favour, flaws, grow, paths, rules, rounds, nights                      # act3 is asked for where it is needed: it asks for this file

HERE = os.path.dirname(os.path.abspath(__file__))
CITY = 'new_jerusalem'
ARRIVE_LEVEL = 8                         # Gandor 12-22 11:29. His missions 3 and 4 are measured at level 8; Karnak gives 9
WARN = 14
DAYS = 16                                # R4: the act's days; past them every clock ticks once more a day (Gandor 12-22 11:29)
DC_CAP = 19                              # Gandor 12-22 11:29: Master is +2, as in act 1, and no more than this
KARNAK, TERRACE = 'the-karnak-field', 'the-terrace'
QUIET = 3                                # Notice falls by 1 for every three quiet days
AUDIENCE_NOTICE = 3                      # R13: at 4 or 5 the Terrace refuses the crew
KEEPER, KEEPER_LATE = [8, 7, 6], [9, 7, 6]     # R13 addendum 3, measured in the game: 36.8 % and 46.5 % someone down
FIELD_SAVE = 13
PRICE = 600
MEANS_NET = ('power', (9, 2))            # Gandor 12-22 11:29: a power's net and two sentries, and the crew gets away with it in 45 to 60 of 100. Counted: rank 6, which he named, gives 76; rank 9 gives 52
THEFT = 52                               # percent, 400 dives on that net at level 9: 49 clean, 3 at a cost (Duet, counted). A miss is Notice 5, and it can be tried again
BEEN = ('at', 'flux', 'flux_day', 'closed', 'clocks', 'clock_day', 'clock_back', 'clock_hold', 'filled', 'met', 'heard', 'remembers', 'reminded', 'quests', 'after', 'sq_band')
FOES = {'karnak': ["the stair's warden", "the first of the dig's two", "the second of the dig's two"],
        'skyrail': ['the one in front', 'the second in grey', 'the third in grey']}
SHUT = ('karnak-2115-first-page', 'karnak-2115-carriers', 'karnak-2115-policy')      # they tell the stair's turn: shut until it has been told (Shakespeare, Oracle 12-22)
DAY = ['A2-1', 'A2-2', 'A2-3', 'A2-4', 'A2-5', 'A2-6']
PLAIN = {
    'soon': 'Day {n} in New Jerusalem. {left}, every clock in the city moves faster, until you have done what you came for.',
    'late': 'Day {n} in New Jerusalem. Nobody has asked you to leave. They have asked if you are comfortable. Every clock moves a little further today.',
    'refused': 'The Terrace is closed to you while Notice of you stands at {n}. It is put very kindly.',
    'owed': '(You owe Ramses a favour. He has not said what it is.)',
    'south': 'Take the skyrail to the Karnak field.',                      # 0.9.1: by hand, on a morning that began at Karnak
    'papers': "Go back up the line for the court's papers, and come south again with them.",
    'papers_got': "You ride back up the line for papers that let you near the stair. In the morning you come south again, with everybody else.",
    'theft': 'Your goal: find the reliquary under the Terrace, and come out with the pattern of the hands that set the seal. Two things walk down there that you cannot beat. You can only get past them.',
    'thief_retry': 'You come up with nothing in your hands. Behind you, politely, every door in the net closes one by one. The reliquary is where it was.',
}
_S = {}


def words(name='act2_spine'):
    if name not in _S:
        with open(os.path.join(HERE, '..', 'data', '%s.json' % name), encoding='utf-8') as h:
            _S[name] = json.load(h)
    return _S[name]


def W(day):
    return words()['Days'][day]


def T(*k):
    """Shakespeare's lines of 12-22: the door, Notice, the clocks, where the story rests."""
    x = words('act2_words')
    for i in k:
        x = x[i]
    return x


def chose(c, qid):
    """'A', 'B' or 'C': which way that side quest of New Jerusalem was settled; '' when it was not."""
    name = c['quests'].get(qid)
    q = next((q for q in c['data']['Quests'] if q['Id'] == qid), None)
    return next(('ABC'[i] for i, x in enumerate(q['Choices']) if x['Name'] == name), '') if q and name else ''


def _city():
    from . import city
    return city


def here(c):
    """The crew is in the second city."""
    return c['data'].get('Act') == 2


def start(c):
    return c.setdefault('act2', {'done': 0, 'arrived': c['day'], 'flags': [], 'ask': None, 'over': None})


def flag(c, f):
    if f not in start(c)['flags']:
        c['act2']['flags'].append(f)


def has(c, f):
    return f in c.get('act2', {}).get('flags', [])


# ---------------------------------------------------------------------------- the way there
def door(c):
    """After Act 1, any morning in Elysium Drift: the skyrail, asked once more. One way until Act 3 (Gandor 12-22 11:29)."""
    if here(c) or not c.get('act_over') or c.get('act2_over') or c['part'] != 1:
        return []
    D = T('Door')
    if c.get('leaving'):
        return [{'cmd': 'act2 leave', 'label': D['ask_once']['yes'], 'pct': None}, {'cmd': 'act2 stay', 'label': D['ask_once']['no'], 'pct': None}]
    m = c.get('missions', {})
    sworn = [f for f in c.get('lines', []) if m.get(f, 0) >= 2]
    tail = ('%s have your oath.' % ' and '.join(_city()._the(f) for f in sworn)) if sworn else 'Nobody has your oath, so no questline will go on there.'
    return [{'cmd': 'act2 door', 'label': 'ACT 2: %s %s' % (D['button_each_morning'], tail), 'pct': None}]


def put_away(c):
    """What a city is remembered by, as a copy of its own (NetRunner 12-23 10:48: two cities were writing into one dict)."""
    return copy.deepcopy(dict({'sq_band': {}}, **{k: c[k] for k in BEEN if k in c}))


def travel(c, out, to=CITY, act_=2):
    """The crew, what it carries and what is thought of it go on. The city stays behind, as it stood."""
    city = _city()
    c.setdefault('been', {})[c['data']['Id']] = put_away(c)
    c['data'] = D = city.load(to)
    day = c['day']
    c.update({'act': act_, 'at': D['Start'], 'flux': {d['Id']: d['Flux'] for d in D['Districts']}, 'flux_day': {d['Id']: day for d in D['Districts']},
              'closed': {}, 'clocks': {k['Id']: 0 for k in D['Clocks']}, 'clock_day': {k['Id']: day for k in D['Clocks']}, 'clock_back': {}, 'clock_hold': {},
              'filled': [], 'met': [], 'heard': [], 'remembers': {}, 'reminded': [], 'quests': {}, 'after': {}, 'sq_band': {}, 'pressure': [], 'night_at': None,
              'notice': 0, 'notice_day': day, 'job': None})
    for k in ('letter', 'trouble_twice', 'leaving', 'clock_said', 'stair_held') + (('act2',) if act_ == 2 else ()):
        c.pop(k, None)
    if act_ == 2:
        start(c)
    city._note(c, 'ACT %d: %s' % (act_, D['Id']))


def go_home(c, out):
    """After the theft (Shakespeare; Gandor 12-22 11:35): back in Elysium Drift until Act 3, as the crew left it."""
    city = _city()
    c['been'][c['data']['Id']] = put_away(c)
    c['data'] = city.load('elysium_drift')
    c.update(dict({'sq_band': {}}, **c['been'].pop(c['data']['Id'])))
    day = c['day']
    c.update({'act': 1, 'at': c['data']['Fixer']['At'], 'flux_day': {k: day for k in c['flux']}, 'clock_day': {k: day for k in c['clocks']}, 'closed': {}, 'pressure': [], 'night_at': None,
              'notice': 0, 'job': None})
    c.pop('letter', None)
    city._note(c, 'HOME: %s' % c['data']['Id'])


# ---------------------------------------------------------------------------- Notice
def notice(c, n, why, out):
    """The city's heat, 0 to 5. It is not standing: a crew can be trusted and noticed."""
    if not c['data'].get('Heat') or not n:
        return
    if c['data']['Heat'] == 'Draught':                             # 0.9.0: Havnholm's heat, on the same rules, with its own words
        from . import act3
        return act3.draught(c, n, why, out)
    was = c.get('notice', 0)
    now = max(0, min(5, was + n))
    c['notice_day'] = c['day']
    if now == was:
        return
    c['notice'] = now
    if now < 5 and (c.get('letter') or {}).get('notice'):         # the card is taken away again, and so nobody calls (Shakespeare 12-22 11:54)
        c.pop('letter')
    _city()._note(c, 'NOTICE %+d = %d (%s)' % (now - was, now, why))
    out.append('NOTICE %d of 5 (%s).' % (now, why))
    out.append(T('Notice', 'down' if now < was else 'up', str(now)))
    if now == 5 and not c.get('letter'):                          # a Ley-Guard pair calls tomorrow: a hunt event; Notice is 3 afterwards
        c['letter'] = {'kind': 'pressure', 'what': 'the Ley-Guard', 'at': c['at'], 'when': 'dawn', 'faction': 'Zion', 'notice': True,
                       'ranks': nights.pressure_ranks(c['level'])[:2], 'due': c['day'] + 1}


def heat_dc(c, at=None):
    """Notice 2 and over: the checks at the gates and the offices are 1 harder."""
    return 1 if c.get('notice', 0) >= 2 and (at or c['at']) in c['data'].get('Offices', []) else 0


def heat_dis(c, at=None):
    """Notice 3 and over: a minder. Stealth is at disadvantage in the public quarters, which is everywhere but the Karnak field."""
    return ('Stealth',) if c['data'].get('Heat') == 'Notice' and c.get('notice', 0) >= 3 and (at or c['at']) != KARNAK else ()


def dc(c, base, at=None):
    """An Act 2 round's DC: the difficulty's shift, capped, and what Notice adds."""
    d = c.get('difficulty') or c.get('style') or 'thick'
    return min(DC_CAP, base + rules.DIFFICULTY.get(d, rules.DIFFICULTY['thick'])['dc'] + heat_dc(c, at))


# ---------------------------------------------------------------------------- the people
def hesham(c):
    """The petitions clerk: his first words once, then his line by the crew's Influence, and what he says of the crew's company."""
    city = _city()
    f = c['data']['Fixer']
    if not has(c, 'met-hesham'):
        flag(c, 'met-hesham')
        return [T('Hesham', 'first_words')]
    if city.band(c['standing']['Zion']) in ('Hostile', 'Hunted'):
        return [T('Hesham', 'at_hostile')]
    out = ['%s: "%s"' % (f['Called'], f['Lines'][city.rank(c)])]
    if c.get('notice', 0) >= 3:
        out.append(T('Notice', 'hesham_at_4' if c['notice'] >= 4 else 'hesham_at_3'))
    return out + echoes.once(c, 'hesham')                          # 0.10.2


def on_the_way(c):
    """Rivka keeps count of who goes south twice."""
    if here(c) and c['at'] == KARNAK:
        flag(c, 'south-again' if has(c, 'been-south') else 'been-south')
        if has(c, 'south-again') and not has(c, 'rivka-said'):
            flag(c, 'rivka-said')
            _city().remember(c, 'rivka', c['data']['Lines']['Remember']['rivka']['going to Karnak again'])


# ---------------------------------------------------------------------------- what a mission did to a side quest that comes after it (Shakespeare, 12-22, 0.8.1)
def put_down(c):
    """Bay Seven is empty: ZION-3 went badly, and nobody had taken Number Seven anywhere first."""
    return 'number-seven-put-down' in c.get('mission_flags', []) and not chose(c, 'nj5')      # the mission keeps it, not the act


def ward_set(c):
    """The Dust Gate no longer blinks, and it was the Riftguard's third mission that did it."""
    return c['missions'].get('Riftguard', 0) >= 3 and chose(c, 'nj2') != 'A'


def gone(c, qid):
    """The trouble is over, and not by this crew's choice: the quest is not offered."""
    return here(c) and ((qid == 'nj5' and put_down(c)) or (qid == 'nj2' and ward_set(c)))


def quest_scene(c, q):
    S = q.get('Scene', [])
    if q['Id'] == 'nj5' and c['missions'].get('Zion', 0) >= 3:
        return S[:1] + T('AfterAMission', 'nj5 answered')
    if q['Id'] == 'nj6' and 'the-lower-stair' in c['filled']:
        return [T('AfterAMission', 'nj6 stair clear', 'first')] + S[1:]
    if q['Id'] == 'hv5' and c['missions'].get('Syndicate', 0) >= 5:   # 0.9.2 (by hand): the book was bought whole, and offered again the same afternoon
        from . import act3
        return act3.S('Closed') + S[2:]
    return S


def quest_after(c, qid, i):
    """The city's line for this choice, when the usual one is not true any more; or ''."""
    return T('AfterAMission', 'nj6 stair clear', 'A after') if (qid, i) == ('nj6', 0) and 'the-lower-stair' in c['filled'] else ''


def told_yet(c):
    """The stair has said what Zion took."""
    return not here(c) or c.get('act2', {}).get('done', 0) >= 5


def keep_shut(c, sid):
    """A page that would tell the stair's turn first. It counts, and is read after the stair, one a day."""
    if sid not in SHUT or told_yet(c) or sid in c.get('shards', []):
        return False
    c.setdefault('shut', []).append(sid)
    return True


def open_page(c, out):
    if c.get('shut') and told_yet(c):
        sid = c['shut'].pop(0)
        out.append(T('ByHand', 'opened'))
        out += _city().shard_found(c, sid)


def left_behind(c):
    """On walking in: what the place shows once, and what its person will say from now on."""
    out = []
    for true, key, at, who in ((put_down, 'nj5 put down', 'the-scarab-yards', 'foreman-samir'), (ward_set, 'nj2 closed', 'the-dust-gate', 'nasrin')):
        if here(c) and c['at'] == at and true(c) and not has(c, 'left: ' + key):
            flag(c, 'left: ' + key)
            _city().remember(c, who, T('AfterAMission', key, 'says'))
            out.append(T('AfterAMission', key, 'there'))
    return out


def dusk(c):
    """The blink at the Dust Gate, seen the first time. Closed by the Riftguard's ward, there is none."""
    if here(c) and c['at'] == 'the-dust-gate' and chose(c, 'nj2') != 'A' and not ward_set(c) and not has(c, 'saw-the-blink'):
        flag(c, 'saw-the-blink')
        return [T('Notice', 'blink')]
    return []


# ---------------------------------------------------------------------------- the mornings
def on_dawn(c, out):
    if not here(c):
        return
    s = start(c)
    if c.get('notice', 0) > 0 and c['day'] - c.get('notice_day', c['day']) >= QUIET and not (c.get('letter') or {}).get('notice'):
        notice(c, -1, 'three quiet days', out)
    if c.get('notice', 0) >= 4 and s['done'] >= 1 and not has(c, 'nefertiti-brake') and not (c.get('letter') or {}).get('notice'):      # R13 addendum 1: once, unasked
        flag(c, 'nefertiti-brake')
        out.append(T('Notice', 'nefertiti'))
        notice(c, -1, 'the Lady asked', out)
    late(c, out)


def late(c, out):
    """Gandor 12-22 11:29: sixteen days from arrival; a word on day 14; after that every clock once more a day until The Means."""
    s = start(c)
    n = c['day'] - s['arrived']
    if s['over']:
        return
    if n >= WARN and n <= DAYS and not has(c, 'warned-late'):
        flag(c, 'warned-late')
        out.append(PLAIN['soon'].format(n=n, left={0: 'After today', 1: 'After tomorrow'}.get(DAYS - n, 'After day %d' % DAYS)))
    if n > DAYS:
        full = sum(1 for k in c['data']['Clocks'] if k['Id'] in c['filled'])
        if full < len(c['data']['Clocks']):
            out.append((T('ByHand', 'some_full') if full else PLAIN['late']).format(n=n))
        elif not has(c, 'said-all-full'):                         # once: there is nothing left to move
            flag(c, 'said-all-full')
            out.append(T('ByHand', 'all_full').format(n=n))
        for k in c['data']['Clocks']:
            out += _city().clock_move(c, k['Id'], +1, 'past day %d' % DAYS)


def clock_filled(c, cid, out):
    """The Shadow Order filled costs Zion 1 and brings Notice 1, once; the clock is done then (Gandor 12-22 11:29). The other two are read by the story."""
    if cid == 'the-shadow-order':
        out += _city().move(c, 'Zion', -1, 'the Shadow Order')
        notice(c, 1, 'the whole city is being looked at', out)


def clock_line(c, k, back):
    """One line when a clock of this city moves, by how full it then is, and never the same one twice running."""
    n, seg = c['clocks'][k['Id']], k['Segments']
    how = ('stopped' if k['Id'] == 'the-lower-stair' else 'back') if back else 'nearly' if n >= seg - 1 else 'half' if 2 * n >= seg else 'early'
    if c.setdefault('clock_said', {}).get(k['Id']) == how:
        return []
    c['clock_said'][k['Id']] = how
    return [T('Clocks', k['Id'], how)]


# ---------------------------------------------------------------------------- a stair: rounds one after another, and what going on costs
def _rooms(c, did):
    if did == 'A2-5':
        P = W('A2-5')
        again = c and 'GUARD-4' in c.get('stairs', [])              # the same stair, and Brannock's mission has been down it
        look = T('Missions', 'the stair twice', 'A2-5 second, the door') if again else ''
        return [{'Look': '' if k == 'Round1' else look, 'Skills': P[k]['Skills'], 'Bands': P[k]['Bands'], 'dc': 15} for k in ('Round1', 'Round2')]
    from . import missions2
    return missions2.rooms(did)


def stair_help(c, did):
    """The words of the stair's Help button: who backs whom, round by round (Gandor 12-22 13:32: the stair has it like every other check round)."""
    who = []
    paths.ground(c, True)                                               # 0.10.0 (by hand): it named Bex Harrow, and the walls made it Ivo Penhallow
    for r in _rooms(c, did):
        es = rounds.entries(c['crew'], r['Skills'])
        p = rounds.pair(es)
        t = '%s backs %s' % (es[p[0]]['name'], es[p[1]]['name']) if p else ''
        if t and t not in who:
            who.append(t)
    paths.ground(c)
    if not who:
        return None
    return '  ...with Help in every round: %s (advantage)' % ', then '.join(who)


def delve(c, did, out, i=0, help_=False):
    """Costs as Deep 43's descent (R15): Half, a hit die for each who missed; Fewer, the crew chooses: two hit dice each or 1 Strain each."""
    R = _rooms(c, did)
    c.pop('delve', None)
    paths.ground(c, True)                                               # 0.10.0
    while i < len(R):
        r = R[i]
        if r['Look']:
            out.append(r['Look'])
        es = rounds.last(rounds.entries(c['crew'], r['Skills'])) if did == 'A2-5' else rounds.entries(c['crew'], r['Skills'])
        band, key, missed, _ = rounds.roll(c['dice'], es, dc(c, r['dc'], KARNAK), out, help_)
        out.append(rounds.said(r['Bands'], key, missed))
        i += 1
        if band == 'HALF':
            for h in c['crew']:
                if h['name'] in missed:
                    h['hd'] = max(0, h.get('hd', 0) - 1)
            out.append('(%s: a hit die each.)' % ' and '.join(missed) if len(missed) > 1 else '(%s: a hit die.)' % missed[0])
        elif band == 'FEWER':
            c['delve'] = dict({'id': did, 'i': i}, **({'help': True} if help_ else {}))
            return
    _bottom(c, did, out)


def _bottom(c, did, out):
    c.pop('delve', None)
    if did == 'A2-5':
        return _keeper(c, out)
    from . import missions2
    missions2.bottom(c, did, out)


def _strain(c, h, why, out):
    for x in rules.add_strain(h, c['dice'], 1, why=why):
        out.append(rules.mut_said(h['name'], x))
    _city().sync_things(c)


# ---------------------------------------------------------------------------- the buttons
def options(c):
    if not here(c):
        return door(c)
    s = start(c)
    if c.get('great'):
        return nights.stands(c)
    if c.get('delve'):
        from . import needs
        F = needs.W()['Parts']['DESCENT']['FewerChoice']
        two = all(h.get('hd', 0) >= 2 for h in c['crew'])
        have = lambda k: ', '.join('%s %d' % (h['name'].split()[0], h.get(k, 0)) for h in c['crew'])          # both on the button: nothing else shows them (Dexter)
        return [{'cmd': 'delve dice' if two else None, 'label': '%s%s You have: %s.' % (F['dice_button'].rstrip('.'), '.' if two else ': not every one of you has two left.', have('hd')), 'pct': None},
                {'cmd': 'delve strain', 'label': '%s. Your Strain: %s.' % (F['strain_button'].rstrip('.'), have('strain')), 'pct': None}]
    if s['ask'] == 'A2-6':                                        # 0.8.1 (Dexter): the page first, and then the ways
        return _means(c, W('A2-6'), '') + [{'cmd': 'act2 later', 'label': 'Not today.', 'pct': None}]
    if s['ask'] == 'A2-2':
        return [{'cmd': 'act2 answer %s' % x['Id'], 'label': x['Text'], 'pct': None} for x in W('A2-2')['Choices']]
    if s['ask'] == 'A2-3':
        P = W('A2-3')
        ASK = {'VAT': 'Ask about the vat.', 'RAMSES': 'Ask about Ramses.', 'WAR': 'Ask about the war.', 'BOOK': 'Ask about the book.'}
        asked = lambda k: 'asked-%s' % k in s['flags']                # an asked question keeps its place, in gray, so no key moves (Dexter)
        return [{'cmd': None if asked(k) else 'act2 ask %s' % k, 'label': ASK.get(k, k) + (' (asked)' if asked(k) else ''), 'pct': None} for k in P['Talk']] + \
               [{'cmd': 'act2 answer %s' % x['Id'], 'label': x['Text'], 'pct': None} for x in P['Answer']]
    if s['over'] or c['part'] != 1 or c.get('job'):
        return []
    did = DAY[s['done']]
    P = W(did)
    head = 'STORY (it takes the day): %s. ' % P['Name']
    if did == 'A2-1':
        if c.get('notice', 0) > AUDIENCE_NOTICE:
            return [{'cmd': None, 'label': head + PLAIN['refused'].format(n=c['notice']), 'pct': None}]
        return _round_buttons(c, 'act2 A2-1', head + P['Goal'], P['Skills'], 15, TERRACE)
    if did == 'A2-2':
        return [{'cmd': 'act2 A2-2 go', 'label': head + 'Aurion has asked to speak with you, alone.', 'pct': None}]
    if did == 'A2-3':
        return [{'cmd': 'act2 A2-3 go', 'label': head + 'A general is buying bread, badly.', 'pct': None}]
    if did == 'A2-4':
        return [{'cmd': 'act2 A2-4 go', 'label': head + PLAIN['papers' if c['at'] == KARNAK else 'south'], 'pct': None}]
    if did == 'A2-5':
        late = 'the-lower-stair' in c['filled']
        return [{'cmd': 'act2 A2-5 go', 'label': head + 'Go down (two check rounds, DC %d, then a fight%s)' % (dc(c, 15, KARNAK), '; the dig is there before you' if late else ''), 'pct': None}] + ([] if not stair_help(c, 'A2-5') else [
                {'cmd': 'act2 A2-5 help', 'label': stair_help(c, 'A2-5'), 'pct': None}])
    return [{'cmd': 'act2 A2-6 go', 'label': 'STORY: %s. Hear what it would take. (It costs no time. The choice takes the day.)' % P['Name'], 'pct': None}]


def _round_buttons(c, cmd, text, skills, base, at):
    es = rounds.entries(c['crew'], skills, heat_dis(c, at))
    d = dc(c, base, at)
    a, b, p = rounds.odds(es, d), rounds.odds(es, d, True), rounds.pair(es)
    return [{'cmd': '%s go' % cmd, 'label': '%s (check round, DC %d)' % (text, d), 'pct': a['Full'], 'odds': a}] + ([] if not p else [  # 0.10.1 (NetRunner): with three of them on Paranoia there is nobody to back anybody, so no button
            {'cmd': '%s help' % cmd, 'label': '  ...with Help: %s backs %s (advantage, check round, DC %d)' % (es[p[0]]['name'], es[p[1]]['name'], d), 'pct': b['Full'], 'odds': b}])


def _means(c, P, head):
    z = c['standing']['Zion']
    o = []
    for w in P['Ways']:
        text = w['Text'].split('(')[0].strip()
        if w['Id'] == 'GIVEN':
            o.append({'cmd': 'act2 means GIVEN' if z >= 4 else None, 'label': head + '%s (Zion +2)%s' % (text, '' if z >= 4 else ': Zion would have to trust you, at +4. You are at %+d.' % z), 'pct': None})
        elif w['Id'] == 'BARGAINED':
            o.append({'cmd': 'act2 means PAID' if c['credits'] >= PRICE else None, 'label': head + '%s (%d credits)%s' % (text, PRICE, '' if c['credits'] >= PRICE else ': you have %d.' % c['credits']), 'pct': None})
            o.append({'cmd': 'act2 means OWED', 'label': head + 'Owe Ramses a favour for it. He will name it later.', 'pct': None})
        else:
            o.append({'cmd': 'act2 means STOLEN', 'label': head + '%s Zion -3, a kill squad waiting, and you must leave the city and what is unfinished in it.' % text, 'pct': THEFT})
    return o


# ---------------------------------------------------------------------------- doing it
def act(c, cmd):
    city = _city()
    out = []
    v = cmd.split()
    if v[0] == 'delve':
        d = c['delve']
        from . import needs
        F = needs.W()['Parts']['DESCENT']['FewerChoice']
        if v[1] == 'dice':
            for h in c['crew']:
                h['hd'] = max(0, h.get('hd', 0) - 2)
            out.append(F['dice'] + ' (Two hit dice each.)')
        else:
            out.append(F['strain'] + ' (1 Strain each.)')
            for h in c['crew']:
                _strain(c, h, 'the stair', out)
        delve(c, d['id'], out, d['i'], d.get('help', False))
        if not c.get('delve') and not c.get('great'):
            _day(c, out)
        return out
    if v[1] == 'door':
        c['leaving'] = True
        return [T('Door', 'ask_once', 'text')]
    if v[1] == 'stay':
        c.pop('leaving', None)
        return []
    if v[1] == 'leave':
        if c['at'] == c['data']['Fixer']['At']:
            out.append(T('Door', 'zen'))
        out += T('Door', 'leaving')
        favour.leaving(c, out)                                      # 0.10.2
        travel(c, out)
        out += T('Door', 'first_sight')
        out += level_up(c, ARRIVE_LEVEL)
        c['part'] = 1
        c['day'] += 1
        city.rest(c)
        for k in ('flux_day', 'clock_day'):
            c[k] = {x: c['day'] for x in c[k]}
        c['notice_day'] = c['act2']['arrived'] = c['day']
        out.append(T('Door', 'opening'))
        out.append('-- Day %d --' % c['day'])
        out += city.arrive(c)
        return out
    s = start(c)
    if v[1] == 'stand':                                           # the choice in the middle of a great fight
        then, res = nights.stand(c, v[2], out)
        if res is None:                                           # 0.9.2: the stair's guard still stands, and asks again
            return out
        if then == 'A3-7':                                        # 0.9.0: the north stair asks the same question
            from . import act3
            act3.fought(c, res, out)
            return out
        if then == 'A3-6':                                        # 0.10.4: and so do the rivals
            from . import act3
            act3.collided(c, res, out)
            return out
        if then == 'A2-6':
            _fled(c, res, out)
        else:
            _kept(c, res, out)
            _day(c, out)
        return out
    if v[1] == 'later':
        s['ask'] = None
        return []
    if v[1] == 'ask':
        flag(c, 'asked-%s' % v[2])
        return [W('A2-3')['Talk'][v[2]]]
    if v[1] == 'answer':
        globals()['_answer_%s' % s['ask'].replace('-', '_')](c, v[2], out)
        s['ask'] = None
        s['done'] += 1
        _day(c, out)
        return out
    if v[1] == 'means':
        s['ask'] = None
        _take(c, v[2], out)
        return out
    did = v[1]
    P = W(did)
    out.append('%s.' % P['Name'].upper())
    if did == 'A2-4' and c['at'] == KARNAK:
        out.append(PLAIN['papers_got'])
    if did == 'A2-5' and 'GUARD-4' in c.get('stairs', []):
        out.append(T('Missions', 'the stair twice', 'A2-5 second, before the Scene'))
    for x in P['Scene']:
        out.append(x)
        if did == 'A2-3' and x.endswith('the first was better company."') and any(h['name'].startswith('Marcus') for h in c['crew']):
            out.append(T('Missions', 'A2-3, his name', "after 'the first was better company.'"))
    if did in ('A2-2', 'A2-3', 'A2-6'):                                   # the scene waits for what the crew says
        s['ask'] = did
        return out
    globals()['_' + did.replace('-', '_')](c, v[2], out)
    if not c.get('delve') and not c.get('great'):
        _day(c, out)
    return out


def _day(c, out):
    """The day is the story's: it ends here, and the night is not charged for."""
    _city()._spend(c, _city().PARTS_A_DAY, out)


def level_up(c, to):
    if c['level'] >= to:
        return []
    c['level'] = to
    old = list(c['crew'])
    c['crew'][:] = rules.resheet(old, to)
    return ['LEVEL %d.' % to] + [rules.gains(grow.bare(a), grow.bare(b)) for a, b in zip(old, c['crew'])]


def _A2_1(c, how, out):
    P = W('A2-1')
    out.append(P['Goal'])
    es = rounds.entries(c['crew'], P['Skills'], heat_dis(c, TERRACE))
    band, key, missed, _ = rounds.roll(c['dice'], es, dc(c, 15, TERRACE), out, how == 'help')
    out.append(rounds.said(P['Bands'], key, missed))
    out.append(P['FirstAnswer'])
    if band != 'FEWER':                                           # R13: Fewer: it is short, and the first answer is all the crew gets
        out.append(P['Aurion'])
    if band == 'FULL':
        out += _city().move(c, 'Zion', 1, 'A2-1')
    out.append(T('ByHand', 'nefertiti, fewer') if band == 'FEWER' else P['After'])
    c['act2']['done'] = 1
    c['at'] = TERRACE
    _city().remember(c, 'maryam-abiodun', c['data']['Lines']['Remember']['maryam-abiodun']['after the audience'])


def _answer_A2_2(c, way, out):
    P = W('A2-2')
    x = next(x for x in P['Choices'] if x['Id'] == way)
    out.append(x['Result'])
    flag(c, {'A': 'told-aurion-argue', 'B': 'told-aurion-hold', 'C': 'told-aurion-true'}[way])
    sworn = any(_city().band(n) == 'Sworn' for n in c['standing'].values())
    if way == 'A' or (way == 'C' and not sworn):
        out += _city().clock_move(c, 'the-argument', +1, 'what you told Aurion')
        out.append('The Argument: %d of 6.' % c['clocks']['the-argument'])
    out += _city().shard_found(c, P['Shard'])
    c['at'] = 'the-uplink-wards'


def _answer_A2_3(c, way, out):
    P = W('A2-3')
    out.append(next(x for x in P['Answer'] if x['Id'] == way)['Result'])
    flag(c, 'marcus-%s' % way)
    out += _city().shard_found(c, P['Shard'])
    out += _city().add_influence(c, 1, 'a clone met and answered')  # R8


def _A2_4(c, how, out):
    P = W('A2-4')
    s = []
    c['dice'].round_of(len(c['crew']))
    for h in c['crew']:
        b = rules.mod(h['con'])
        if not flaws.asked(c, h, 'Constitution save', b, FIELD_SAVE, 'if it fails: 1 Strain, and the mutation die', out, flaws.lean(h, 'Constitution save')[0], tell=False):      # 0.10.0
            s.append(h)
    if len(s) < len(c['crew']):
        out.append(P['Arrive']['saved'])
    if len(s) == 1:
        out.append(P['Arrive']['strained'].replace('{name}', s[0]['name']))
    elif s:                                                       # one sentence for all of them (Dexter, Shakespeare)
        names = [h['name'] for h in s]
        out.append(T('ByHand', 'strain', 'all_four') if len(s) == len(c['crew']) else T('ByHand', 'strain', 'two_or_more').format(names=', '.join(names[:-1]) + ' and ' + names[-1]))
    for h in s:
        _strain(c, h, 'the Karnak field', out)
    out += P['FieldLooks']
    out += _city().shard_found(c, P['Shard'])
    c['act2']['done'] = 4
    c['at'] = KARNAK


def _A2_5(c, how, out):
    c['at'] = KARNAK
    delve(c, 'A2-5', out, help_=how == 'help')


def _keeper(c, out):
    """The stair's keeper and the dig's two (R13 addendum 3). A lost fight is not the end: Ramses's people carry the crew up."""
    P = W('A2-5')
    late = 'the-lower-stair' in c['filled']
    out.append(P['Fight']['start'])
    if late:
        out.append(P['Fight']['extra_if_clock_full'])
    res = nights.great(c, KEEPER_LATE if late else KEEPER, FOES['karnak'], "the stair's warden and the dig's two", 'karnak', 'A2-5', out)
    if res:
        _kept(c, res, out)


def _kept(c, res, out):
    P = W('A2-5')
    out.append(P['Fight']['won'] if res == 'won' else 'You wake on the stair, with a blanket over you that has a seal woven into it. Somebody has carried you up to the first lamp. (Notice of you is gone, and Zion knows everything you did here.)')
    if res == 'lost':
        c['notice'], c['notice_day'] = 0, c['day']
        c.pop('letter', None)
        flag(c, 'zion-saw-karnak')
    c.setdefault('stairs', []).append('A2-5')
    turn = P['Turn'].split('on any band: ', 1)[-1]
    out.append(turn[0].upper() + turn[1:])
    out += cut(c, P['CutsceneAfter'])                              # Shakespeare 12-22: after the turn, before the second answer
    out.append(P['SecondAnswer'])
    out += _city().shard_found(c, P['Shard'])
    c['act2']['done'] = 5
    out += level_up(c, 9)


def _take(c, how, out):
    city = _city()
    P = W('A2-6')
    s = start(c)
    way = {'PAID': 'BARGAINED', 'OWED': 'BARGAINED'}.get(how, how)
    w = next(x for x in P['Ways'] if x['Id'] == way)
    c['at'] = TERRACE
    if way == 'STOLEN':
        res = city.mission_dive(c, '%s|A2-6|%d' % (c['seed'], c['day']), MEANS_NET[0], MEANS_NET[1], out, looks=P['DiveLooks'],
                                names=('a corridor of doors', 'a room that is the Terrace', 'the reliquary'), aim=PLAIN['theft'], got='it did not reach the reliquary')
        if res == 'Fewer':
            out.append(PLAIN['thief_retry'])
            notice(c, 5, 'somebody was in the vault under the Terrace', out)
            return _day(c, out)
    out.append(T('ByHand', 'owed') if how == 'OWED' else w['Result'])
    if how == 'PAID':
        c['credits'] -= PRICE
    if how == 'OWED':
        flag(c, 'zion-favour-owed')
        out.append(PLAIN['owed'])
    flag(c, 'means-%s' % way.lower())
    if way == 'GIVEN':
        out += city.move(c, 'Zion', 2, 'the means, given')
    if way == 'STOLEN':                                            # outside the caps (R4 A3)
        c['standing']['Zion'] = max(-10, c['standing']['Zion'] - 3)
        c['last_loss']['Zion'] = c['day']
        out.append('Zion -3: %d, %s.' % (c['standing']['Zion'], city.band(c['standing']['Zion'])))
        c['notice'], c['notice_day'] = 5, c['day']
        c['kill_day'] = c['day']
        c['hunt_quiet'] = max(c['hunt_quiet'], city.HUNT_QUIET)
        res = nights.great(c, city.CALM.get(min(10, c['level'])) or city.kill_squad_ranks(c['level']), FOES['skyrail'], 'the kill squad at the skyrail', 'skyrail', 'A2-6', out)
        if res:
            _fled(c, res, out)
        return
    _over(c, way, out)


def _fled(c, res, out):
    if res == 'lost':
        out.append('You get to the carriage because one of you was carried, and it was not always the same one.')
        c['day'] += 1
    c.pop('letter', None)
    _over(c, 'STOLEN', out)


def _over(c, way, out):
    city = _city()
    P, s = W('A2-6'), start(c)
    s['done'], s['over'] = 6, way
    c['act2_over'] = True
    out += cut(c, P['CutsceneAfter'], way)
    if way == 'STOLEN':
        go_home(c, out)
    from . import act3                                             # 0.9.0: the story goes on in the north
    out += [T('Rests', 'after_stolen' if way == 'STOLEN' else 'lines')[1], act3.S('Door', 'rests')]
    out += city.add_influence(c, 1, 'an act finished')              # R8
    city._note(c, 'ACT 2 OVER: %s' % way)
    _day(c, out)


def cut(c, cid, way=None):
    """A cutscene as lines, in CS-A1's shape: numbered shots and cards, and the window makes pages of them."""
    C = words('act2_cuts')[cid]
    shots = C['Ways'][way] if way else C['Shots']                  # his rubbing variant is for a crew that never went down, and this one has just stood there
    return ['', '%s. %s' % (cid, C['Title'].upper())] + ['  ' + x for x in shots]


# ---------------------------------------------------------------------------- the bot
def bot_pick(c, style='careful'):
    """A way on for the bots. careful: Help, the paid way or the owed one. loud: no Help, and the theft."""
    o = [x['cmd'] for x in options(c) if x['cmd']]
    if not o:
        return None
    for k in (('act2 means STOLEN',) if style == 'loud' else ('act2 means GIVEN', 'act2 means PAID', 'act2 means OWED')):
        if k in o:
            return k
    for k in ('A2-1', 'A2-5'):
        if 'act2 %s help' % k in o:
            return 'act2 %s %s' % (k, 'go' if style == 'loud' else 'help')
    return o[0]
