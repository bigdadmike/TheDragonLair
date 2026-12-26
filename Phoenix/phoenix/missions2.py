"""The questlines' missions 2, 3 and 4 (0.8.0, GEM-704). Mission 2 is the oath, in Elysium Drift; 3 and 4 are Act 2's, in New Jerusalem and at Karnak.

Numbers: Gandor, RULINGS-R14 with addendum 4, which stand in each mission's Numbers block in the data. Words: Shakespeare, data/act1_missions2.json
and data/act2_missions34.json. Mission 2 is offered at +5 and sets +6; 3 and 4 ask +6 and the mission before. Each takes the day, pays +1 and the
act's major-job pay. missions.py calls this. Dives are run by the engine's careful diver, as A Second Opinion's is.
Not in his papers, so DEFAULTS: a lost fight on a mission costs two days and it may be asked again; a dive that brings nothing back likewise, tomorrow."""
import json, os
from . import echoes, rules, rounds, nights, act2, roads

HERE = os.path.dirname(os.path.abspath(__file__))
LINE = {'Resistance': 'RES', 'Zion': 'ZION', 'Riftguard': 'GUARD', 'Syndicate': 'SYN'}
OF = {v: k for k, v in LINE.items()}
OATH_AT, OATH_SETS, NEED = 5, 6, 6
PLACES = {'RES-2': ('a stairwell', 'a room of comms sets', 'a landing'), 'GUARD-2': ('a floor of dishes', 'an archive of sound', 'the readings room'),
          'SYN-2': ('the lobby', "the tellers' hall", 'the vault')}      # 0.9.1: the first words of Shakespeare's three looks, as names on the dive's map
SENTRIES = (5, 2)                                      # addendum 4 part 5: two of rank 5 for mission 2's dives
DIVE = 73                                              # percent, 200 dives at level 7: 63 clean, 10 at a cost (Duet, measured)
PLACE = {'RES-3': 'the-terrace', 'RES-4': act2.KARNAK, 'ZION-3': 'the-old-city-archive', 'ZION-4': 'the-terrace', 'GUARD-3': 'the-dust-gate',
         'GUARD-4': act2.KARNAK, 'SYN-3': 'the-terrace', 'SYN-4': act2.KARNAK}
GOAL = {'ZION-3': 'Find who allowed a War Scarab to ask, in the Archive, and hear its answer in the Scarab Yards.', 'GUARD-4': 'Go down the stair in front of Brannock.',
        'SYN-4': 'The dig\'s schedule.'}
_W = {}


def W(mid=None):
    if not _W:
        for f in ('act1_missions2', 'act2_missions34'):
            with open(os.path.join(HERE, '..', 'data', f + '.json'), encoding='utf-8') as h:
                _W.update(json.load(h)['Missions'])
    return _W[mid] if mid else _W


def _city():
    from . import city
    return city


def faction(mid):
    return OF[mid.split('-')[0]]


def flag(c, f):
    c.setdefault('mission_flags', [])
    if f not in c['mission_flags']:
        c['mission_flags'].append(f)


def has(c, f):
    return f in c.get('mission_flags', [])


def dc(c, mid, base):
    if mid.endswith('-2'):                                         # in Act 1's city, by Act 1's ceiling
        from . import needs
        return needs.need_dc(c, base)
    return act2.dc(c, base, PLACE[mid])


def pay(c):
    from . import missions
    return missions.pay(c)


def _why(words, skills):
    """Each skill with Shakespeare's word for what it does here, for the player who rolls it."""
    return {s: (words or {}).get(s, '') for s in skills}


def _es(c, mid, skills):
    return rounds.entries(c['crew'], skills if isinstance(skills, dict) else list(skills), act2.heat_dis(c, PLACE.get(mid)) if mid in PLACE else ())


def first_round(mid, way=None):
    """(skills, base DC) of the round the button shows, or None: a dive or a stair comes first."""
    N, P = W(mid)['Numbers'], W(mid)
    if mid in ('RES-2', 'GUARD-2', 'SYN-2', 'GUARD-4'):
        return None
    if mid == 'ZION-3':
        return N['Rounds'][0]['Skills'], N['Rounds'][0]['DC']
    if mid == 'SYN-4':
        return N['Round']['Skills'], N['Ways'][way]['DC']
    return N['Round']['Skills'], N['Round']['DC']


# ---------------------------------------------------------------------------- what a side quest already changed (Shakespeare, 12-22)
def _t(*k):
    return act2.T('Missions', *k)


def offer(c, mid, P):
    return _t('GUARD-3 if NJ2 A (the blink is closed)', 'Offer') if mid == 'GUARD-3' and act2.chose(c, 'nj2') == 'A' else echoes.instead(c, mid + ' Offer', P['Offer'])


def scene(c, mid, P):
    """The mission's scene as this city now is."""
    out = []
    for i, x in enumerate(P.get('Scene', [])):
        if x.startswith('(With FLAG kept-the-blink)'):
            if act2.chose(c, 'nj2') != 'B':
                continue
            x = x.split(') ', 1)[1]
        if mid == 'GUARD-3' and i == 1 and act2.chose(c, 'nj2') == 'A':
            x = _t('GUARD-3 if NJ2 A (the blink is closed)', 'Scene, second line')
        if mid == 'RES-4' and i == 0 and act2.chose(c, 'nj6') == 'B':
            x = _t('RES-4 Scene, first line, if NJ6 B (the stoppage)')
        if mid == 'SYN-4' and i == 1 and act2.chose(c, 'nj6'):
            x = _t('SYN-4 Scene, second line', 'NJ6 ' + act2.chose(c, 'nj6'))
        out.append(x)
    return out


def archive_look(c, P):
    n = act2.chose(c, 'nj1')
    if n == 'C':
        return P['Round1']['Look'].replace('a correction that was never made', 'a page that was never corrected')
    return _t('ZION-3 Round1 Look', 'NJ1 ' + n if n else 'NJ1 not done')


def bay_look(c, P):
    n = act2.chose(c, 'nj5')
    if n in ('A', 'B'):
        return _t('ZION-3 Round2 Look', 'NJ5 ' + n)
    return P['Round2']['Look'] + (' Aurion sent it home for the inspection, so that it could be asked properly.' if n == 'C' else '')


# ---------------------------------------------------------------------------- the buttons
def options(c):
    if c.get('mission_ask'):                                       # RES-2: the echo is found, and what to do with it is the crew's
        return [{'cmd': 'mission RES-2 %s' % x['Id'], 'label': x['Text'], 'pct': None} for x in W('RES-2')['Choice']]
    if c['part'] != 1:
        return []
    there = act2.here(c)
    o = []
    for f in c.get('lines', []):
        n = c['missions'].get(f, 0) + 1
        mid = '%s-%d' % (LINE[f], n)
        if n < 2 or n > 4 or (n == 2) == there:
            continue
        P, need = W(mid), OATH_AT if n == 2 else NEED
        if c['standing'][f] < need:
            o.append({'cmd': None, 'label': 'MISSION, %s: %s. It is offered at %+d. You are at %+d. %s' % (P['Line'], P['Name'], need, c['standing'][f], roads.way(c, f)), 'pct': None})
            continue
        if c.get('mission_wait', {}).get(mid, 0) > c['day']:
            o.append({'cmd': None, 'label': 'MISSION, %s: %s. Not today.' % (P['Line'], P['Name']), 'pct': None})
            continue
        head = 'MISSION, %s%s (it takes the day; pays %d cr and %s +1): %s. ' % (P['Line'], ' (the oath)' if n == 2 else '', pay(c), f, P['Name'])
        goal = (P.get('Goal') or GOAL[mid]).replace('Your goal: ', '')
        goal = goal[0].upper() + goal[1:]
        for a in P.get('Approaches') or [None]:
            way = a['Id'] if a else 'go'
            text = head + ('%s %s' % (a['Text'], a['Risk']) if a else goal)
            r = first_round(mid, way)
            if not r:
                o.append({'cmd': 'mission %s %s' % (mid, way), 'pct': None if mid == 'GUARD-4' else DIVE,
                          'label': '%s (%s)' % (text, 'a stair: three check rounds, then a fight' if mid == 'GUARD-4' else 'a dive: a company net, two sentries of rank 5')})
                if mid == 'GUARD-4' and act2.stair_help(c, mid):
                    o.append({'cmd': 'mission GUARD-4 %s help' % way, 'label': act2.stair_help(c, mid), 'pct': None})
                continue
            es, d = _es(c, mid, r[0]), dc(c, mid, r[1])
            p = rounds.pair(es)
            for h in (False, True) if p else (False,):
                od = rounds.odds(es, d, h)
                o.append({'cmd': 'mission %s %s%s' % (mid, way, ' help' if h else ''), 'pct': od['Full'], 'odds': od,
                          'label': '  ...with Help: %s backs %s (advantage, check round, DC %d)' % (es[p[0]]['name'], es[p[1]]['name'], d) if h else
                                   '%s (check round, DC %d)' % (text, d)})
    return o


# ---------------------------------------------------------------------------- doing it
def act(c, cmd):
    v = cmd.split()
    mid, way, help_ = v[1], v[2], v[-1] == 'help'
    out = []
    P = W(mid)
    if c.get('mission_ask'):
        c.pop('mission_ask')
        _echo(c, way, out)
    else:
        out.append('%s: %s' % (P['Line'].upper(), P['Name'].upper()))
        out.append(offer(c, mid, P))
        if P.get('OathLine'):
            out.append(P['OathLine'])
        out += scene(c, mid, P)
        if P.get('Goal'):
            out.append(P['Goal'])
        c['at'] = PLACE.get(mid, c['at'])
        globals()['_' + mid.replace('-', '_')](c, P, way, help_, out)
    if not c.get('mission_ask') and not c.get('delve'):
        _city()._spend(c, _city().PARTS_A_DAY, out)
    return out


def _round(c, mid, skills, base, bands, help_, out, dis_lowest=False):
    es = _es(c, mid, _why(W(mid).get('Skills') or W(mid).get('Talk', {}).get('Skills') or W(mid).get('Round1', {}).get('Skills'), skills))
    if dis_lowest:
        min(es, key=lambda e: e['bonus'])['dis'] = True
    band, key, missed, _ = rounds.roll(c['dice'], es, dc(c, mid, base), out, help_)
    out.append(rounds.said(bands, key, missed))
    return band, missed


def _done(c, mid, out, why='', shard=True):
    """+1 and the day's pay. The oath: the cap is lifted, +6, and what the cap ate is paid."""
    city = _city()
    f, n, P = faction(mid), int(mid[-1]), W(mid)
    c['missions'][f] = n
    if P.get('Turn'):
        x = act2.T('ByHand', 'syn4 before the stair')
        out.append(P['Turn'].replace(x['old'], x['new']) if not act2.told_yet(c) else P['Turn'])      # what Zion moved is the stair's to tell
    if shard and P.get('Shard'):
        out += city.shard_found(c, P['Shard'])
    a = P.get('After')
    if isinstance(a, dict):
        a = a.get(why) or a.get('full')
    if mid == 'GUARD-3' and act2.chose(c, 'nj2') == 'A':
        a = _t('GUARD-3 if NJ2 A (the blink is closed)', 'After')
    if why == 'put down':
        a = _t('ZION-3 After, if Round 2 was Fewer')
    if a:
        out.append(echoes.instead(c, mid + ' After', a))         # 0.10.2
    p = pay(c)
    c['credits'] += p
    out += city.move(c, f, 1, mid, board_job=False)
    if n == 2:
        if c['standing'][f] < OATH_SETS:
            out += city.move(c, f, OATH_SETS - c['standing'][f], '%s, the oath' % mid)
        out += city.pay_banked(c, f)
    out.append('Paid: %d credits.' % p)
    if f == 'Zion' and n > 2:
        out += city.clock_move(c, 'the-argument', +1, mid)         # R4 A2: +1 for each Zion mission done


def _again(c, mid, days, out, line):
    out.append(line)
    c.setdefault('mission_wait', {})[mid] = c['day'] + days


def _dive(c, mid, out, stay=''):
    """The careful diver, as in ZION-1. Returns Full, Half or Fewer."""
    D = W(mid)['Dive']
    if not c.get('window'):
        out.append(D['SentryTalk'])
    return _city().mission_dive(c, '%s|%s|%d' % (c['seed'], mid, c['day']), 'company', SENTRIES, out, looks=D['NodeLooks'], names=PLACES[mid],
                                talk=D['SentryTalk'].replace(', and lets you by, and watches you all the way to the vault', ''), aim=W(mid)['Goal'], stay=stay,
                                got='they saw you, and you ran with what you had' if mid == 'GUARD-2' else 'it did not get what it went for')


def _beaten(c, mid, out, line):
    """A lost fight on a mission: two days (this one and one more), every clock twice, and it may be asked again."""
    out.append(line)
    nights.lost(c, out, 1)
    c.setdefault('mission_wait', {})[mid] = c['day'] + 2


# ---- mission 2, the oaths
def _RES_2(c, P, way, help_, out):
    N = P['Numbers']['Round']
    if _dive(c, 'RES-2', out, stay='Stand still, and listen.') == 'Fewer':                          # R14: the echo is lost, and the choice is made blind
        out.append(P['Talk']['Bands']['fewer'])
    else:
        out.append(P['Dive']['Found'])
        _round(c, 'RES-2', N['Skills'], N['DC'], P['Talk']['Bands'], True, out)     # with Help: he measured it so, and there is no button to ask
    c['mission_ask'] = 'RES-2'


def _echo(c, way, out):
    x = next(x for x in W('RES-2')['Choice'] if x['Id'] == way)
    out.append(x['Result'])
    flag(c, x['Flag'])
    _done(c, 'RES-2', out)


def _ZION_2(c, P, way, help_, out):
    N = P['Numbers']['Round']
    band, _ = _round(c, 'ZION-2', N['Skills'], N['DC'], P['Bands'], help_, out)
    _done(c, 'ZION-2', out, why='fewer' if band == 'FEWER' else 'full')


def _GUARD_2(c, P, way, help_, out):
    res = _dive(c, 'GUARD-2', out, stay='Take them, and come out.')
    if res != 'Full':
        out.append(P['Dive'][res].split(' (GridCorp')[0])
    if res == 'Fewer':
        out += _city().move(c, 'GridCorp', -1, 'GUARD-2, seen')
    if res == 'Half':
        flag(c, 'three-years-of-five')
    out.append(echoes.instead(c, 'GUARD-2 Map', P['Map']))      # 0.10.2: three years of the five, and five years drew themselves
    _done(c, 'GUARD-2', out)


def _SYN_2(c, P, way, help_, out):
    res = _dive(c, 'SYN-2', out)
    if res == 'Fewer':
        return _again(c, 'SYN-2', 1, out, 'You come out without the list. The handshake holds. It can be tried again tomorrow.')
    out.append(P['Dive'][res])
    if res == 'Half':
        flag(c, 'no-fortieth-name')
    _done(c, 'SYN-2', out)


# ---- missions 3 and 4
def _RES_3(c, P, way, help_, out):
    N = P['Numbers']
    band, _ = _round(c, 'RES-3', N['Round']['Skills'], N['Round']['DC'], P['Bands'], help_, out, dis_lowest=has(c, 'let-it-finish'))   # R14 add. 3: a third of the log is lost
    act2.notice(c, N['Notice'][band.lower()], 'the third desk from the window', out)
    _done(c, 'RES-3', out)


def _RES_4(c, P, way, help_, out):
    N = P['Numbers']
    band, _ = _round(c, 'RES-4', N['Round']['Skills'], N['Round']['DC'], dict(P['Bands'], **P.get('Bands_' + way, {})), help_, out)
    if band != 'FULL':
        out.append(P['Fight']['start'])
        if nights.fight(c, N['Fight']['Ranks'], 'the Ley-Guard', out) == 'lost':
            return _beaten(c, 'RES-4', out, 'They walk the digger back to the field, and the digger looks at you the whole way.')
        out.append(P['Fight']['won'])
    _done(c, 'RES-4', out)


def _ZION_3(c, P, way, help_, out):
    R = P['Numbers']['Rounds']
    out.append(archive_look(c, P))
    _round(c, 'ZION-3', R[0]['Skills'], R[0]['DC'], P['Round1']['Bands'], help_, out)
    c['at'] = 'the-scarab-yards'
    out.append(bay_look(c, P))
    n = act2.chose(c, 'nj5')
    if n:
        out.append(P['Remembers'].split(': ', 1)[1] if n == 'C' else _t('ZION-3 Remembers', 'NJ5 ' + n))
    es = rounds.entries(c['crew'], _why(P['Round2']['Skills'], R[1]['Skills']), act2.heat_dis(c, 'the-scarab-yards'))
    band, key, missed, _ = rounds.roll(c['dice'], es, act2.dc(c, R[1]['DC'], 'the-scarab-yards'), out, help_)
    out.append(rounds.said(P['Round2']['Bands'], key, missed))
    if band == 'FEWER':
        flag(c, 'number-seven-put-down')
    _done(c, 'ZION-3', out, why='put down' if band == 'FEWER' else '')
    _city().remember(c, 'brother-oded', c['data']['Lines']['Remember']['brother-oded']['ZION-3 done'])


def _ZION_4(c, P, way, help_, out):
    N = P['Numbers']
    band, _ = _round(c, 'ZION-4', N['Round']['Skills'], N['Round']['DC'], P['Bands'], help_, out)
    if band == 'FULL':
        out += P['Overheard']
    elif band == 'HALF':
        out.append(c['dice'].choice(P['Overheard']))
    else:
        act2.notice(c, N['Notice']['fewer'], 'the garden on the roof', out)
    out.append(P['Exit'])
    _done(c, 'ZION-4', out)


def _GUARD_3(c, P, way, help_, out):
    N = P['Numbers']
    out.append(P['Count'])
    band, _ = _round(c, 'GUARD-3', N['Round']['Skills'], N['Round']['DC'], P['Bands'], help_, out)
    if band == 'FEWER':                                            # tomorrow's blink; nothing is paid
        c.setdefault('mission_wait', {})['GUARD-3'] = c['day'] + 1
        return
    act2.notice(c, N['Notice'].get(band.lower(), 0), 'chalk on the arch', out)
    _done(c, 'GUARD-3', out)


def rooms(mid):
    P, D = W(mid), W(mid)['Numbers']['Delve']
    return [{'Look': r['Look'], 'Skills': D['Skills'], 'Bands': r['Bands'], 'dc': d} for r, d in zip(P['Rooms'], D['DCs'])]


def _GUARD_4(c, P, way, help_, out):
    if 'A2-5' in c.get('stairs', []):
        out.append(_t('the stair twice', 'GUARD-4 second, before the first room'))
    act2.delve(c, 'GUARD-4', out, help_=help_)


def bottom(c, mid, out):
    P = W(mid)
    out += [P['Fight']['start'], P['Fight']['count']]
    if nights.fight(c, P['Numbers']['Fight']['Ranks'], 'the dust on the stair', out) == 'lost':
        return _beaten(c, mid, out, 'Brannock gets you up the stair, two and then two. She does not say how.')
    out.append(P['Fight']['won'])
    c.setdefault('stairs', []).append(mid)
    _done(c, mid, out)


def _SYN_3(c, P, way, help_, out):
    N = P['Numbers']
    band, _ = _round(c, 'SYN-3', N['Round']['Skills'], N['Round']['DC'], P['Bands'], help_, out)
    if band == 'FEWER':
        flag(c, 'hesham-remembers')
        act2.notice(c, N['Notice']['fewer'], 'a drawer in the petitions office', out)
    _done(c, 'SYN-3', out)


def _SYN_4(c, P, way, help_, out):
    N = P['Numbers']
    _round(c, 'SYN-4', N['Round']['Skills'], N['Ways'][way]['DC'], dict(P['Bands'], **P.get('Bands_' + way, {})), help_, out)
    if way == 'SABOTAGE':
        if 'the-lower-stair' not in c['filled'] and c['clocks']['the-lower-stair'] > 0:
            c['clocks']['the-lower-stair'] -= 1
            c['clock_day']['the-lower-stair'] = c['day']
            out.append('The Lower Stair is set back: %d of 8.' % c['clocks']['the-lower-stair'])
        act2.notice(c, N['Ways'][way]['Notice'], 'the pumps on the lower stair', out)
    _done(c, 'SYN-4', out)
