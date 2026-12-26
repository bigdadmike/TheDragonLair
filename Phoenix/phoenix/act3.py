"""Act 3, The Door, in the city engine (0.9.0, GEM-712): the way north, Havnholm's Draught, the four story days there, the sea road home, the
rivals, the north stair, and the eight endings.

Numbers: Gandor, RIFT_act-3_numbers-and-gaps_GAN_v2 (12-22), over his RIFT_acts-2-and-3_numbers_v1 (R13), his tables (R4) and his ruling on Draught
(12-14 14:58), and his three answers of 12-22 13:54. Words: Shakespeare, data/act3_spine.json (his spine with his mends of 12-22 put in) and
data/act3_words.json (clocks, endings, the crew's page). Its part 'Stand' is Duet's, until he writes those lines.

The city calls: door(c) and options(c) for the buttons, act(c, cmd) for 'act3 ...', on_dawn(c, out) every morning in Havnholm.
State: c['act3'] = {'done': story days done, 'arrived': day, 'flags': [], 'ask': what waits for an answer or None, 'over': None | the ending's Id,
                    'finales': [the missions 6 whose day was spent, in that order], 'came_to': {mission: its reading}, 'tries': climbs of the stair}
       c['notice'] is the Draught while the crew is in Havnholm."""
import json, os
from . import echoes, favour, rules, rounds, nights, act2, paths, tally

HERE = os.path.dirname(os.path.abspath(__file__))
CITY = 'havnholm'
WARN, DAYS, QUIET = 14, 16, 3
DC_CAP = 20                              # DEFAULT, as Act 2's 19 over its hard 17: Master is +2, and hard is 18 here
TRUSTED, FULL_TRUST = 4, 5               # the Alliance: the Queen's audience, and the Valkyries (Gandor v2, 14)
LOW = 1                                  # Draught 1 or less opens the Queen's court
NO_BERTH, ASHORE, BACK_AT = 4, 5, 3
BOAT = 200                               # the Syndicate's boat; who has less pays what they have
DAY = ['A3-1', 'A3-2', 'A3-3', 'A3-4']   # Havnholm's; then the sea (A3-5), the rivals (A3-6) and the stair (A3-7)
SAILED, SQUAD, STAIR = 5, 6, 7
LAST = [15, 10, 10]                      # the last guard and two lesser: 47 of 100 crews have somebody down, 2.1 lose it (Gandor 12-23 10:02, with the Paths; it was 13, 8, 8)
AGAIN = 0.75                             # and what they have left when the crew comes back
RIVAL = [12, 12, 11]                     # the squad on the ice road: 41 and 2.3 (the same; it was 10, 10, 10)
LIGHT = [12, 11, 10]                       # the ice road, a crew sworn to nobody, or one with the Valkyries behind it
RIVALS = {'Resistance': 'Zion', 'Zion': 'Resistance', 'Riftguard': 'Syndicate', 'Syndicate': 'Riftguard'}
ENDINGS = ['RES', 'ZION', 'ZION-B', 'GUARD', 'GUARD-B', 'SYN', 'SYN-B', 'FOUR']


def words(name='act3_spine'):
    return act2.words(name)


def W(day):
    return words()['Days'][day]


def T(*k):
    x = words('act3_words')
    for i in k:
        x = x[i]
    return x


def S(*k):
    """Duet's stand-ins."""
    return T('Stand', *k)


def _city():
    from . import city
    return city


def here(c):
    """The crew is in Havnholm."""
    return c['data'].get('Act') == 3


def on(c):
    return 'act3' in c


def home(c):
    """Back in Elysium Drift, with the stair still to climb."""
    return on(c) and not here(c) and not c['act3']['over']


def flag(c, f):
    if f not in c['act3']['flags']:
        c['act3']['flags'].append(f)


def has(c, f):
    return f in c.get('act3', {}).get('flags', [])


def settled(c, qid):
    """'A', 'B' or 'C': how that side story of Havnholm was settled, wherever the crew is now; '' when it was not."""
    if here(c):
        return act2.chose(c, qid)
    name = c.get('been', {}).get(CITY, {}).get('quests', {}).get(qid)
    q = next(q for q in _data()['Quests'] if q['Id'] == qid)
    return next(('ABC'[i] for i, x in enumerate(q['Choices']) if x['Name'] == name), '') if name else ''


def _data():
    if CITY not in act2._S:
        act2._S[CITY] = _city().load(CITY)
    return act2._S[CITY]


def dc(c, base):
    d = c.get('difficulty') or c.get('style') or 'thick'
    return min(DC_CAP, base + rules.DIFFICULTY.get(d, rules.DIFFICULTY['thick'])['dc'])


# ---------------------------------------------------------------------------- the way there
def _from(c):
    return 2 if c['data']['Id'] == 'elysium-drift' else 3           # days by sea (Gandor 12-14 14:58)


def door(c):
    """After Act 2, any morning, wherever its end left the crew."""
    if on(c) or not c.get('act2_over') or c['part'] != 1 or c.get('job'):
        return []
    D = S('Door')
    if c.get('leaving') == 'act3':
        return [{'cmd': 'act3 leave', 'label': D['ask_once']['yes'], 'pct': None}, {'cmd': 'act3 stay', 'label': D['ask_once']['no'], 'pct': None}]
    left = [f for f in c.get('lines', []) if 2 <= c.get('missions', {}).get(f, 0) < 4]
    tail = (' %s: a line is not finished here, and it cannot go on in the north without what is left of it.' % ' and '.join(_city()._the(f) for f in left)) if left and act2.here(c) else ''
    return [{'cmd': 'act3 door', 'label': 'ACT 3: %s%s' % (D['button'], tail), 'pct': None}]


def _leave(c, out):
    city = _city()
    c.pop('leaving', None)
    days = _from(c)
    D = S('Door')
    out += D['leaving']
    act2.travel(c, out, CITY, 3)
    c['standing'].setdefault('Alliance', 0)
    c['last_loss'].setdefault('Alliance', c['day'])
    c['day'] += days
    c['part'] = 1
    city.rest(c)
    for k in ('flux_day', 'clock_day'):
        c[k] = {x: c['day'] for x in c[k]}
    c['notice_day'] = c['day']
    c['act3'] = {'done': 0, 'arrived': c['day'], 'flags': [], 'ask': None, 'over': None, 'finales': [], 'came_to': {}, 'tries': 0}
    out += D['first_sight']
    out.append(D['opening'])
    out.append('-- Day %d --' % c['day'])
    out += city.arrive(c)
    return out


# ---------------------------------------------------------------------------- Draught
def draught(c, n, why, out):
    """Havnholm's heat, 0 to 5, on Notice's rules. It is never violence: at 5 the pilot rows the crew to the ice."""
    was = c.get('notice', 0)
    now = max(0, min(5, was + n))
    c['notice_day'] = c['day']
    if now == was:
        return
    c['notice'] = now
    _city()._note(c, 'DRAUGHT %+d = %d (%s)' % (now - was, now, why))
    out.append('DRAUGHT %d of 5 (%s).' % (now, why))
    out.append(S('Draught', 'down' if now < was else 'up', str(now)))
    c['ashore'] = now == ASHORE


def loud(c, at):
    """What a loud thing costs: 2, and 1 where a fight is only a fight."""
    return 1 if at == 'the-below-water' else 2


def low(c, n):
    return here(c) and c.get('notice', 0) >= n


def dues(c, cost):
    """Draught 2: harbour dues at every hull, a tenth more."""
    return -(-cost * 11 // 10) if low(c, 2) else cost


def aslaug(c):
    f = c['data']['Fixer']
    out = ['%s: "%s"' % (f['Called'], f['Lines'][_city().rank(c)])]
    if low(c, NO_BERTH):
        out.append(S('Draught', 'at_4'))
    elif low(c, 3):
        out.append(S('Draught', 'aslaug_at_3'))
    return out


def _ice(c, out):
    """Three days on the ice (Gandor 12-14 14:58), and the city's clocks do not wait. Whoever hunts the crew may find it there, once."""
    city = _city()
    c.pop('ashore', None)
    out.append(S('Draught', 'pilot'))
    for _ in range(3):
        c['day'] += 1
        city._clocks_alone(c, out)
        late(c, out)
    c['notice'], c['notice_day'], c['at'] = BACK_AT, c['day'], c['data']['Fixer']['At']
    city.rest(c)
    out.append('-- Day %d --' % c['day'])
    ev = city.hunt_roll(c)
    if ev:
        return ice_road(c, out, ev['faction'], 'ashore')
    out.append(S('Draught', 'back'))


def ice_road(c, out, faction, then):
    c.setdefault('nights', []).append({'kind': 'ice', 'what': 'the ice road', 'at': c['at'], 'when': 'ice', 'then': then, 'faction': faction, 'ranks': nights.pressure_ranks(c['level'])})
    out += ([S('Ice', 'at_sea')] if then == 'sea' else []) + [T('Ice', 'before')]


# ---------------------------------------------------------------------------- the mornings
def place(c, d):
    """0.9.2 (Dexter): the line of a place that is not as it was when the crew comes home from the north; or None."""
    return S('Home', 'places', d['Id'], 'Night' if _city().night(c) else 'Day') if on(c) and not here(c) and c['act3']['done'] >= SAILED and d['Id'] in S('Home', 'places') else None


def on_dawn(c, out):
    if not here(c) or c['act3']['over']:
        return
    if c.get('ashore'):
        return _ice(c, out)
    if c.get('notice', 0) > 0 and c['day'] - c.get('notice_day', c['day']) >= QUIET:
        draught(c, -1, 'three quiet days', out)
    if low(c, NO_BERTH):
        out.append(S('Draught', 'no_berth'))
    late(c, out)


def late(c, out):
    """Sixteen days from the arrival, a word on day 14, and after that every clock once more a day. Nothing shuts."""
    if not here(c):
        return
    n = c['day'] - c['act3']['arrived']
    L = S('Late')
    if WARN <= n <= DAYS and not has(c, 'warned-late'):
        flag(c, 'warned-late')
        out.append(L['soon'].format(n=n, left={0: 'After today', 1: 'After tomorrow'}.get(DAYS - n, 'After day %d' % DAYS)))
    if n > DAYS:
        ks = [k['Id'] for k in c['data']['Clocks'] if not stopped(c, k['Id'])]
        full = sum(1 for k in ks if k in c['filled'])
        if full < len(ks):
            out.append(L['some_full' if full else 'late'].format(n=n))
        elif not has(c, 'said-all-full'):
            flag(c, 'said-all-full')
            out.append(L['all_full'].format(n=n))
        for k in ks:
            out += _city().clock_move(c, k, +1, 'past day %d' % DAYS)


def stopped(c, cid):
    """The Sentence runs from the day the eleven boats are heard of until somebody has decided about them. The Accord stops when the crew has told
    the Queen what to do with it (found by hand: the envoy had left without his coat, and was given a warmer chair the same night)."""
    if cid == 'the-accord' and here(c) and any(has(c, 'treaty %s' % x['Id']) for x in W('A3-4')['TreatyWind']['Choices']):
        return True
    return cid == 'the-sentence' and here(c) and ('hv1' not in c['heard'] or 'hv1' in c['quests'] or has(c, 'boats-settled'))


def heard(c, qid):
    if here(c) and qid == 'hv1':
        c['clock_day']['the-sentence'] = c['day']


def clock_filled(c, cid, out):
    """The Accord costs the Alliance 1 and gives Zion 1, once. The Sentence closes the side story. The Gate is read by the bell."""
    if cid == 'the-accord':
        out += _city().move(c, 'Zion', 1, 'the accord')
        out += _city().move(c, 'Alliance', -1, 'the accord')
    if cid == 'the-sentence':
        flag(c, 'boats-settled')


def clock_line(c, k, back):
    n, seg = c['clocks'][k['Id']], k['Segments']
    how = 'back' if back else 'nearly' if n >= seg - 1 else 'half' if 2 * n >= seg else 'early'
    if c.setdefault('clock_said', {}).get(k['Id']) == how:
        return []
    c['clock_said'][k['Id']] = how
    return [S('Clocks', k['Id'], how)]


def gone(c, qid):
    """The boats were sent back in the night, or the Queen has asked about them already."""
    return here(c) and qid == 'hv1' and has(c, 'boats-settled')


# ---------------------------------------------------------------------------- the buttons
def _buttons(c, cmd, text, skills, bases, down=None):
    paths.ground(c, down)                                          # 0.10.0
    es = rounds.entries(c['crew'], skills)
    paths.ground(c)
    ds = [dc(c, b) for b in bases]
    d = ds[0]
    a, b, p = rounds.odds(es, d), rounds.odds(es, d, True), rounds.pair(es)
    how = 'check round, DC %d' % d if len(ds) == 1 else 'two check rounds, DC %d and DC %d' % tuple(ds)
    one = len(ds) == 1                                             # two rounds have no one number
    return [dict({'cmd': '%s go' % cmd, 'label': '%s (%s)' % (text, how), 'pct': a['Full'] if one else None}, **({'odds': a} if one else {}))] + ([] if not p else [  # 0.10.1 (NetRunner): with three of them on Paranoia there is nobody to back anybody, so no button
            dict({'cmd': '%s help' % cmd, 'label': '  ...with Help: %s backs %s (advantage, %s)' % (es[p[0]]['name'], es[p[1]]['name'], how), 'pct': b['Full'] if one else None}, **({'odds': b} if one else {}))])


def court(c):
    return c['standing'].get('Alliance', 0) >= TRUSTED or bool(act2.chose(c, 'hv2')) or c.get('notice', 0) <= LOW


def bell(c):
    return c['standing']['Riftguard'] >= 0 or c['standing'].get('Alliance', 0) >= TRUSTED


def bell_dcs(c):
    return (17, 19) if 'the-gate-stirs' in c['filled'] else (16, 18)


def turn(c):
    """Which of the city's two turns it is: the fuller clock's. A tie, or boats already settled: the treaty."""
    if 'hv1' in c['quests'] or has(c, 'boats-settled') or 'hv1' not in c['heard'] and not c['clocks']['the-sentence']:
        return 'TreatyWind'
    seg = {k['Id']: k['Segments'] for k in c['data']['Clocks']}
    return 'Boats' if c['clocks']['the-sentence'] * seg['the-accord'] > c['clocks']['the-accord'] * seg['the-sentence'] else 'TreatyWind'


def options(c):
    if not on(c):
        return door(c)
    s = c['act3']
    if s['over']:
        return []
    if c.get('great'):
        return nights.stands(c)
    if s['ask']:
        return _asked(c, s['ask'])
    if c['part'] != 1 or c.get('job'):
        return []
    if s['done'] < len(DAY):
        did = DAY[s['done']]
        P = W(did)
        head = 'STORY (it takes %s): %s. ' % ('two days' if did in ('A3-3', 'A3-4') else 'the day', P['Name'])
        n = {'a': c['standing'].get('Alliance', 0), 'r': c['standing']['Riftguard'], 'd': c.get('notice', 0)}
        if did == 'A3-1':
            return [{'cmd': 'act3 A3-1 go' if court(c) else None, 'label': head + ('The Queen will hear you tonight, standing.' if court(c) else S('A3-1', 'closed').format(**n)), 'pct': None}]
        if did == 'A3-2':
            return _buttons(c, 'act3 A3-2', head + P['GoalAgain' if s.get('anya') else 'Goal'].replace('Your goal: learn', 'Learn'), P['Skills'], (16,))
        if did == 'A3-3':
            if not bell(c):
                return [{'cmd': None, 'label': head + S('A3-3', 'closed').format(**n), 'pct': None}]
            return _buttons(c, 'act3 A3-3', head + 'Go down in the bell, and look', P['Round1']['Skills'], bell_dcs(c), True)
        X = P[turn(c)]
        return _buttons(c, 'act3 A3-4', 'STORY (it takes two days): %s. %s' % (X['Name'], X['Goal'].replace('Your goal: s', 'S').replace('Your goal: f', 'F')), X['Skills'], (16,))
    if s['done'] == len(DAY):
        note = ' ' + S('Sail', 'boat_note').format(n=min(BOAT, c['credits'])) if low(c, NO_BERTH) else ''
        return [{'cmd': 'act3 A3-5 go', 'label': 'STORY: %s. %s%s' % (W('A3-5')['Name'], S('Sail', 'button'), note), 'pct': None}]
    if s['done'] == SAILED:
        return [{'cmd': 'act3 A3-6 go', 'label': 'STORY: %s. %s' % (W('A3-6')['Name'], S('A3-6', 'offer')), 'pct': None}]
    return []


def _asked(c, ask):
    from . import missions3
    b = lambda cmd, label: {'cmd': cmd, 'label': label, 'pct': None}
    if ask == 'A3-1':
        o = [b(None if has(c, 'replied-%d' % i) else 'act3 say %d' % i, x['Text'] + (' (asked)' if has(c, 'replied-%d' % i) else '')) for i, x in enumerate(W('A3-1')['Replies'])]
        return o + [b('act3 say done', S('A3-1', 'done'))]
    if ask == 'A3-4':
        X = W('A3-4')[c['act3']['turn']]
        return [b('act3 turn %s' % x['Id'], x['Text'] + _seen(c, x)) for x in X['Choices']]
    if ask in ('RES-6', 'ZION-6', 'GUARD-6', 'SYN-6'):
        return missions3.choices(c, ask)
    if ask == 'bed':
        return [b('act3 bed', S('A3-6', 'bed'))]
    if ask == 'A3-7':
        return [b('act3 A3-7 go', 'STORY: %s. %s' % (W('A3-7')['Name'], S('A3-7', 'go')))]
    if ask == 'again':
        return [b('act3 again', S('A3-7', 'again'))]
    if ask == 'seal':
        return missions3.seal(c)
    if has(c, 'hand-on-the-door'):                                 # 0.9.2 (Dexter, twice): a key pressed fast in the fight opened it. It is asked again, and key 1 is the way back
        return [b('act3 door WAIT', S('A3-7', 'hand_off')), b('act3 door SURE', S('A3-7', 'hand_on'))]
    return [b('act3 door OPEN', next(x['Text'] for x in W('A3-7')['Choice'] if x['Id'] == 'OPEN')),
            b(None if has(c, 'not-yet') else 'act3 door NOT-YET', next(x['Text'] for x in W('A3-7')['Choice'] if x['Id'] == 'NOT-YET') + (' (asked)' if has(c, 'not-yet') else ''))]


def _seen(c, x):
    """What the crew sees of each way, by how the round went: as a side story's."""
    if c['act3'].get('band') == 'FEWER':
        return ''
    return ' (%s)' % (', '.join('%s %+d' % (f, n) for f, n in x['Moves'].items() if n) or 'no standing')


# ---------------------------------------------------------------------------- doing it
def act(c, cmd):
    from . import missions3
    v = cmd.split()
    out = []
    if v[1] == 'door' and not on(c):
        c['leaving'] = 'act3'
        return [S('Door', 'ask_once', 'text').format(n=_from(c))]
    if v[1] == 'stay':
        c.pop('leaving', None)
        return []
    if v[1] == 'leave':
        return _leave(c, out)
    s = c['act3']
    if v[1] == 'say':
        if v[2] == 'done':
            s['ask'], s['done'] = None, 1
            _days(c, 1, out)
            return out
        flag(c, 'replied-%s' % v[2])
        return [W('A3-1')['Replies'][int(v[2])]['Result']]
    if v[1] == 'turn':
        _turned(c, v[2], out)
        return out
    if v[1] == 'bed':
        _bed(c, out)
        return out
    if v[1] == 'again':
        s['ask'] = None
        _stair(c, out)
        return out
    if v[1] == 'seal':
        missions3.at_the_seal(c, v[2] == 'help', out)
        return out
    if v[1] == 'choose':                                           # a finale's choice, where it belongs
        mid, s['ask'] = s['ask'], None
        missions3.chosen(c, mid, v[2], out)
        {'RES-6': lambda c, out: _to_bed(c, out, True), 'ZION-6': _key, 'SYN-6': _through, 'GUARD-6': _end}[mid](c, out)
        return out
    if v[1] == 'door':
        if v[2] == 'NOT-YET':
            flag(c, 'not-yet')
            return [next(x['Result'] for x in W('A3-7')['Choice'] if x['Id'] == 'NOT-YET')]
        if v[2] == 'OPEN':
            flag(c, 'hand-on-the-door')
            return [S('A3-7', 'hand')]
        if has(c, 'hand-on-the-door'):
            s['flags'].remove('hand-on-the-door')
        if v[2] == 'WAIT':
            return [S('A3-7', 'hand_back')]
        s['ask'] = None
        _open(c, out)
        return out
    did = v[1]
    if did != 'A3-4':
        out.append('%s.' % W(did)['Name'].upper())
    globals()['_' + did.replace('-', '_')](c, v[2] == 'help', out)
    return out


def _days(c, n, out):
    """The story's days end here, and the nights are not charged for."""
    city = _city()
    for i in range(n - 1):
        c['story_night'] = True
        city._new_day(c, out)
    c['story_night'] = True
    city._spend(c, 99, out)
    out[:] = [x for x, y in zip(out, out[1:] + ['']) if not (x.startswith('-- Day ') and y.startswith('-- Day '))]      # 0.9.3 (by hand): a day with nothing under it


def _round(c, skills, base, bands, help_, out):
    band, key, missed, _ = rounds.roll(c['dice'], rounds.entries(c['crew'], skills), dc(c, base), out, help_)
    out.append(rounds.said(bands, key, missed))
    return band


def _A3_1(c, help_, out):
    P = W('A3-1')
    c['at'] = 'the-queens-hull'
    out += P['Scene'] + [P['HerAnswer'], P['Strand']]
    out += _city().shard_found(c, P['Shard'])
    c['act3']['ask'] = 'A3-1'


def _A3_2(c, help_, out):
    P = W('A3-2')
    c['at'] = 'the-loft'
    met = bool(c['act3'].get('anya'))                       # 0.9.3 (by hand): after The First Draft she was introduced a second time, and kept to herself what she had told us the day before
    out += (P['SceneAgain'] if met else P['Scene']) + [P['GoalAgain' if met else 'Goal']]
    band = _round(c, P['Skills'], 16, P['Bands'], help_, out)
    if band == 'FEWER':                                     # she rubbed it out: nobody carries a drawing
        out.append(P['GivesRubbed'].replace('Nyx', c['crew'][-1]['name']))
        c['act3']['done'] = 2
        return _days(c, 1, out)
    out.append('(%s)' % P['Gives'].split(': ', 1)[1].split('. ')[0].replace('a chalk', 'You carry a chalk').rstrip('.') + '.')
    out[-1] = out[-1].replace(').', '.)')
    c['act3']['done'] = 2
    _days(c, 1, out)


def _A3_3(c, help_, out):
    P = W('A3-3')
    city = _city()
    c['at'] = 'the-gate-watch'
    rung = c.get('missions', {}).get('Riftguard', 0) >= 5       # 0.9.3 (by hand): a night on her deck with the rope in our hands, and the boats were shown to us for the first time
    out += [S('Bell', 'again')] + P['Scene'][1:] if rung else P['Scene']
    paths.ground(c, True)                                          # 0.10.0 (by hand): an iron bell under two hundred meters of water has walls too
    for n, base in zip((1, 2), bell_dcs(c)):
        R = P['Round%d' % n]
        if _round(c, R['Skills'], base, R['Bands'], help_, out) == 'FEWER':
            out.append('(1 Strain each.)')
            for h in c['crew']:
                act2._strain(c, h, 'the bell', out)
            out += city.clock_move(c, 'the-gate-stirs', +1, 'it looked')
    out.append(P['AfterBy'][act2.chose(c, 'hv3') or 'none'])
    out += city.shard_found(c, P['Shard'])
    c['act3']['done'] = 3
    _days(c, 2, out)


def _A3_4(c, help_, out):
    s = c['act3']
    s['turn'] = turn(c)
    X = W('A3-4')[s['turn']]
    boats = s['turn'] == 'Boats'
    c['at'] = 'the-outer-moorings' if boats else 'the-queens-hull'
    out.append('%s.' % X['Name'].upper())
    scene = list(X['Scene'])
    if not boats and act2.chose(c, 'hv2') == 'B':
        scene[0] = X['IfKeySold']['Scene']
    out += scene + [X['Goal']]
    s['band'] = _round(c, X['Skills'], 16, S('A3-4', 'Bands', 'boats' if boats else 'treaty'), help_, out)
    s['ask'] = 'A3-4'


def _turned(c, way, out):
    s, city = c['act3'], _city()
    X = W('A3-4')[s['turn']]
    x = next(x for x in X['Choices'] if x['Id'] == way)
    sold = s['turn'] == 'TreatyWind' and act2.chose(c, 'hv2') == 'B'
    out.append(X['IfKeySold'][way] if sold else x['Result'])
    for f, n in x['Moves'].items():
        out += city.move(c, f, n, 'the city\'s turn')
    flag(c, '%s %s' % ('boats' if s['turn'] == 'Boats' else 'treaty', way))
    if s['turn'] == 'Boats':
        flag(c, 'boats-settled')
    s['ask'], s['done'] = None, len(DAY)
    out += city.add_influence(c, 1, 'a city turned')                # R8
    _days(c, 2, out)
    if here(c) and not nights.now(c):
        out.append(S('Sail', 'ready'))


def _A3_5(c, help_, out):
    """Two days by sea. Level 10 on the first night of them. If somebody hunts the crew, they come on the ice road."""
    city, P, s = _city(), W('A3-5'), c['act3']
    if low(c, NO_BERTH):
        paid = min(BOAT, c['credits'])
        c['credits'] -= paid
        out.append(P['SyndicateBoat'])
        out.append('(%d credits.)' % paid)
    out.append(P['Scene'][0])
    out += P['CampLines'][:2]
    c['day'] += 1
    c['notice'] = 0
    c.pop('ashore', None)
    out += act2.level_up(c, 10)
    _night_at_sea(c)
    worst = city.angriest(c)
    if worst and worst != 'Alliance':
        s['done'] = SAILED
        return ice_road(c, out, worst, 'sea')
    s['done'] = SAILED
    _ashore_at_home(c, out)


def _night_at_sea(c):
    for h in c['crew']:
        rules.long_rest(h)
        h.pop('integrity', None)


def _ashore_at_home(c, out, walk=True):
    city, P = _city(), W('A3-5')
    out.append(P['Scene'][1])
    out.append(P['CampLines'][2])
    act2.go_home(c, out)
    c['act'] = 3
    c['day'] += 1
    c['part'] = 1
    _night_at_sea(c)
    for k in ('flux_day', 'clock_day'):
        c[k] = {x: c['day'] for x in c[k]}
    out.append(S('Sail', 'home'))
    out.append('-- Day %d --' % c['day'])
    out.append(S('Home', 'waits'))
    if walk:
        out += city.arrive(c)


def after_the_ice(c, x, out):
    """The ice road is behind them: ashore, the pilot is coming; at sea, the harbour is."""
    if x['then'] == 'sea':
        _ashore_at_home(c, out, False)                              # the city says where they are
    else:
        out.append(S('Draught', 'back'))


# ---------------------------------------------------------------------------- the last two days
def sworn(c):
    return [f for f in c.get('lines', []) if c.get('missions', {}).get(f, 0) >= 2]


def squad(c):
    """(who they are from or None, their ranks): the faction whose line the crew closed; for one sworn to nobody, whoever won the argument."""
    mine = sworn(c)
    if not mine:
        return None, LIGHT
    f = min((RIVALS[x] for x in mine), key=lambda r: c['standing'][r])
    return f, LIGHT if valkyries(c) else RIVAL


def valkyries(c):
    return c['standing'].get('Alliance', 0) >= FULL_TRUST


def _A3_6(c, help_, out):
    P, s = W('A3-6'), c['act3']
    c['at'] = c['data']['Fixer']['At']
    out += P['Scene']
    f, ranks = squad(c)
    if valkyries(c):
        out.append(P['Valkyries'])
    T_ = ['treaty %s' % x['Id'] for x in W('A3-4')['TreatyWind']['Choices']]
    if f == 'Zion' and has(c, T_[0]):                       # 0.9.2 (Dexter): Zion had its treaty, and still took it personally
        out.append(S('A3-6', 'signed'))
    out.append(P['Squad'][f] if f else P['Unsworn'])
    if f and not (f == 'Zion' and has(c, T_[0])):           # 0.9.3 (Dexter): whose they are, and why
        out.append(S('A3-6', 'sent', 'refused' if f == 'Zion' and has(c, T_[1]) else f))
    who = 'the cell' if f == 'Resistance' else nights.SENT.get(f, 'the one who lost the argument')
    res = nights.great(c, ranks, [nights.one_of(who, i) for i in range(len(ranks))], nights.against(who, ranks), 'rivals', 'A3-6', out, it_stops=S('A3-6', 'breath', f or 'nobody'))
    if res:                                                  # 0.10.4: None is the question, and act2.do() comes back here with the answer's end
        collided(c, res, out)


def collided(c, res, out):
    s = c['act3']
    out.append(nights.W('kill squad, won') if res == 'won' else S('A3-6', 'lost'))
    c['kill_day'] = c['day']
    s['done'] = SQUAD
    if 'RES-6' in s['finales']:
        from . import missions3
        out.append(S('A3-7', 'evening'))
        out += missions3.scene(c, 'RES-6')
        s['ask'] = 'RES-6'
        return
    _to_bed(c, out)


def _to_bed(c, out, after=False):
    if after:                                               # 0.9.3 (by hand): one line we stood at the needle, the next Zen "has not moved"
        out.append(S('A3-7', 'back'))
    out.append(W('A3-6')['After'])
    c['act3']['ask'] = 'bed'


def _sleep(c):
    """A night in a bed that somebody has aired: everything back."""
    c['day'] += 1
    c['part'] = 1
    _night_at_sea(c)


def _bed(c, out):
    _sleep(c)
    out.append(W('A3-6')['Morning'])
    out.append('Day %d.' % c['day'])
    c['act3']['ask'] = 'A3-7'


def _A3_7(c, help_, out):
    P, s = W('A3-7'), c['act3']
    c['at'] = 'the-upper-spires'
    out.append(P['Scene'][0])
    out += _city().shard_found(c, P['HomeShard'])
    s['ask'] = None
    if 'ZION-6' in s['finales']:
        from . import missions3
        out += missions3.scene(c, 'ZION-6')
        s['ask'] = 'ZION-6' if missions3.argued(c) else 'seal'
        return
    _key(c, out)


def means(c):
    s = c.get('act2', {})
    return {'GIVEN': 'GIVEN', 'STOLEN': 'STOLEN', 'BARGAINED': 'OWED' if act2.has(c, 'zion-favour-owed') else 'PAID'}.get(s.get('over'), 'PAID')


def _key(c, out):
    P = W('A3-7')
    out.append(P['Scene'][1])
    out.append(P['Means'][means(c)])
    X = T('Cut', 'CS-A4')
    out += ['CS-A4. %s' % X['Title']] + ['  ' + x for x in X['Shots']]
    out += [P['Scene'][2]] + echoes.at(c, 'stair')                  # 0.10.2
    _stair(c, out)


def _stair(c, out):
    """The stair's last guard and two lesser. A lost climb is not the end: they stand at three quarters the next morning, and every morning after."""
    P, s = W('A3-7'), c['act3']
    s['tries'] += 1
    out.append(P['Fight']['start'] if s['tries'] == 1 else P['Second']['scene'] if s['tries'] == 2 else P['Second']['third_and_after'])
    res = nights.great(c, LAST, S('Foes'), "the stair's last guard and two lesser", 'north', 'A3-7', out, part=1.0 if s['tries'] == 1 else AGAIN)
    if res:
        fought(c, res, out)


def fought(c, res, out):
    P, s = W('A3-7'), c['act3']
    if res == 'lost':
        out.append(P['Fight']['lost'])
        _sleep(c)
        out.append('Day %d.' % c['day'])
        s['ask'] = 'again'
        return
    out.append(P['Fight']['won'])
    out += P['Greta']
    if s['came_to'].get('RES-6'):                                  # the set that Tasha carries picks it up, clean
        from . import missions3
        out += _city().shard_found(c, missions3.W('RES-6')['Shard'])
    out += _city().shard_found(c, P['Shard'])
    s['ask'] = 'greta'


def _open(c, out):
    from . import missions3
    s = c['act3']
    if 'SYN-6' in s['finales']:
        out += missions3.scene(c, 'SYN-6')
        s['ask'] = 'SYN-6'
        return
    _through(c, out)


def _through(c, out):
    from . import missions3
    s = c['act3']
    if 'GUARD-6' in s['finales']:
        out += missions3.scene(c, 'GUARD-6')
        s['ask'] = 'GUARD-6'
        return
    _end(c, out)


# ---------------------------------------------------------------------------- the end
def reading(c):
    """(the ending shown, every ending this crew earned). The one whose day was spent last is shown (Gandor 12-22 13:54)."""
    s = c['act3']
    got = [s['came_to'][m] for m in s['finales'] if s['came_to'].get(m)]
    return (got[-1], got) if got else ('FOUR', ['FOUR'])


def _end(c, out):
    s = c['act3']
    s['over'], _ = reading(c)
    E = T('Endings', s['over'])
    out += _city().add_influence(c, 1, 'an act finished')
    out += ending_lines(c)
    out.append('%s. %s' % (E['Name'], E['Card']))
    s['page'] = page(c)
    c['over'] = 'ended'
    _city()._note(c, 'THE END: %s' % s['over'])


def ending_lines(c):
    return [ln for _, ln in ending(c)] + T('Last')


def ending(c):
    """[(the picture, the line said over it)] of the ending this crew came to."""
    s = c['act3']
    E = T('Endings', s['over'])
    L = [list(x) for x in E['Lines']]
    if s['over'] == 'RES' and has(c, 'told-kind'):
        L[1][1] = E['KindLine']
    if s['over'] == 'ZION' and means(c) == 'GIVEN':
        L[1][1] = E['GivenLine']
    if s['over'] == 'FOUR' and has(c, 'walked-past-aurion'):
        L[-1][1] = E['AfterSeal']
    return L


SIDES1 = ('q41', 'q42', 'q43', 'q44', 'q45', 'q46')
SIDES2 = ('nj1', 'nj2', 'nj3', 'nj4', 'nj5', 'nj6')
SIDES3 = ('hv1', 'hv2', 'hv3', 'hv4', 'hv5', 'hv6')
MOST = 11


def _quests(c, city_id):
    return c['quests'] if c['data']['Id'] == city_id else c.get('been', {}).get(city_id, {}).get('quests', {})


def met(c, pid):
    return pid in c['met'] or any(pid in b.get('met', []) for b in c.get('been', {}).values())


def did(c):
    """What this crew did, in the order it did it, eleven lines at most: the oldest side stories go first, the finale and the guard never."""
    X, s = T('Page'), c['act3']
    names = [h['name'] for h in c['crew']]
    top = [X['always_first'].format(**{'name%d' % (i + 1): n for i, n in enumerate((names + [''] * 4)[:4])})]
    Q = X['side_stories']
    line = lambda qid, name: next((t for k, t in Q[qid].items() if name.startswith(k)), None)
    first = [t for q, name in _quests(c, 'elysium-drift').items() if q in Q for t in [line(q, name)] if t]
    second = [t for q, name in _quests(c, 'new-jerusalem').items() if q in Q for t in [line(q, name)] if t]
    third = [Q[q.upper()][settled(c, q)] for q in _quests(c, CITY) if q.upper() in Q]
    turn_ = [Q['the_third_day'][f] for f in s['flags'] if f in Q['the_third_day']]
    n = s['tries']
    guard = [X['the_guard']['first try' if n <= 1 else 'second try' if n == 2 else 'third or later'].format(n=n - 1)]
    F = X['the_finale']
    KEY = {'RES': 'Told, kind' if has(c, 'told-kind') else 'Told', 'ZION': 'Sent', 'ZION-B': 'The Argument Aloud', 'GUARD': 'Shut', 'GUARD-B': 'The Post', 'SYN': 'Held', 'SYN-B': 'Paid in Full',
           'FOUR': 'The Four, after a Fewer in The Seal' if has(c, 'walked-past-aurion') else 'The Four'}
    last = [F[KEY[r]] for r in reading(c)[1]]
    fifth = [S('Page5', f) for f in ('Resistance', 'Zion', 'Riftguard', 'Syndicate') if c.get('missions', {}).get(f, 0) >= 5]      # 0.9.3 (by hand): a night on the bell, and the page did not know
    turn_ = fifth + turn_
    must = len(top) + 1 + len(turn_) + len(guard) + len(last)
    sides = [('1', t) for t in first] + [('2', t) for t in second] + [('3', t) for t in third]
    sides = sides[max(0, len(sides) - (MOST - must)):]
    return top + [t for k, t in sides if k == '1'] + [t for k, t in sides if k == '2'] + [X['the_means'][means(c)]] + [t for k, t in sides if k == '3'] + turn_ + guard + last


def remembers(c):
    """[(who, what)], four at most: the finale's own person first, and only people this crew met."""
    R, s = T('Page', 'who_remembers'), c['act3']
    who = []
    for r in reversed(reading(c)[1]):
        k = {'RES': 'Tasha, kind' if has(c, 'told-kind') else 'Tasha', 'ZION': 'Aurion, Sent', 'ZION-B': 'Aurion, aloud', 'GUARD': 'Brannock, Shut', 'GUARD-B': 'Brannock, The Post',
             'SYN': 'Isabella Duarte, Held', 'SYN-B': 'Isabella Duarte, Paid in Full'}.get(r)
        if k:
            who.append(k)
    who += ['Zen'] + ['Embla, HV1 A'] * (settled(c, 'hv1') == 'A' and met(c, 'embla')) + ['Njal'] * (settled(c, 'hv2') == 'C')
    who += ['Gunnhild', 'Anya Volkov', 'Cleopatra'] + ['Ramses, %s' % means(c)] * (means(c) in ('GIVEN', 'OWED', 'STOLEN'))
    who += [n for n, p in (('Nasrin', 'nasrin'), ('Yael', 'yael'), ('Leocadia', 'leocadia')) if met(c, p)] + ['Nefertiti']
    seen, out = set(), []
    for k in who:
        n = k.split(',')[0]
        if n not in seen and k in R:
            seen.add(n)
            out.append((n, R[k]))
    return out[:4]


def page(c):
    """The crew's page: what they keep. Plain data, kept with the game."""
    X = T('Page')
    E = T('Endings', c['act3']['over'])
    shown, got = reading(c)
    scars = sum(int(h.get('mutations') or 0) for h in c['crew'])
    G = X['what_you_carry']['gifts']
    gift = G.get(shown) or G[{'RES': 'Resistance', 'ZION': 'Zion', 'GUARD': 'Riftguard', 'SYN': 'Syndicate', 'FOUR': 'The Four'}[shown.split('-')[0]]]
    carry = X['what_you_carry']['line'].format(gift=gift, n=len(c.get('shards', [])), credits=c['credits'],
                                               scars=X['what_you_carry']['scars'].get(str(scars), X['what_you_carry']['scars']['more']).format(k=scars))
    owes = [h for h in c['crew'] if (h.get('debt') or 0) > 0]      # 0.10.0: nobody can ask for it here
    if owes:
        carry += ' %s still %s %d, and nobody here can ask for it.' % (' and '.join(x for x in (', '.join(h['name'].split()[0] for h in owes[:-1]), owes[-1]['name'].split()[0]) if x), 'owes' if len(owes) == 1 else 'owe', sum(h['debt'] for h in owes))
    if favour.owed(c):                                             # 0.10.2
        carry += favour.END
    if len(c.get('shards', [])) == 1:
        carry = carry.replace('1 pages', '1 page')
    return {'ending': shown, 'picture': E['Pictures'][0], 'names': [T('Endings', r, 'Name') for r in got], 'name': E['Name'], 'card': E['Card'] if not (shown == 'FOUR' and has(c, 'walked-past-aurion')) else E['AfterSeal'],
            'did': did(c), 'each': tally.city_lines(c), 'remembers': [list(x) for x in remembers(c)], 'carry': carry, 'crew': [h['name'] for h in c['crew']], 'day': c['day']}


# ---------------------------------------------------------------------------- the bot
def bot_pick(c, style='careful'):
    """A way on for the bots."""
    o = [x['cmd'] for x in options(c) if x['cmd']]
    if not o:
        return None
    for k in o:
        if k.endswith(' help') and style != 'loud':
            return k
    for k in ('act3 door SURE', 'act3 door OPEN'):
        if k in o:
            return k
    return o[-1] if style == 'loud' and c['act3']['ask'] in ('RES-6', 'ZION-6', 'GUARD-6', 'SYN-6') else o[0]
