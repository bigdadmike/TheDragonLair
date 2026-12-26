"""The questlines' missions 5 and the four finales (0.9.0, GEM-712). Mission 5 is Havnholm's; the finale's day is spent at home, between the sea
road and the rivals, and its choice stands where it belongs on the last two days (Shakespeare; Gandor 12-22 13:54).

Numbers: Gandor, each mission's Numbers block in data/act3_missions5_finales.json, and his page of 12-22 over it: the round of The First Draft is DC 15;
The Seal's is 16, and 14 for a crew that told Aurion to go on arguing, or the truth. Words: Shakespeare, with his mends of 12-22.
Mission 5 asks +6 and mission 4, takes the day, pays +1 and 360 credits, 450 on a Full. A finale asks +8 and mission 5, takes the day and pays +1.
"Best of three" for The First Draft's climb is read as the best of three rolls (DEFAULT)."""
import json, os
from . import echoes, flaws, paths, rules, rounds, nights, act2, act3, roads

HERE = os.path.dirname(os.path.abspath(__file__))
LINE = {'Resistance': 'RES', 'Zion': 'ZION', 'Riftguard': 'GUARD', 'Syndicate': 'SYN'}
OF = {v: k for k, v in LINE.items()}
NEED, LAST_NEED = 6, 8
PAY, PAY_FULL = 360, 450
PLACE = {'RES-5': 'the-loft', 'ZION-5': 'the-works', 'GUARD-5': 'the-gate-watch', 'SYN-5': 'the-below-water'}
GOAL = {'RES-5': 'Earn an hour of Anya Volkov\'s time, and do not lie to her.', 'ZION-5': 'Put Aurion\'s question to Helga Strand.', 'GUARD-5': 'Stand the night on the Gate Watch, and ring the bell by hand.'}
KEPT = {'RES-6': {'ALL': 'RES', 'KIND': 'RES'}, 'ZION-6': {'OBEY': 'ZION', 'CHOOSE': 'ZION-B'}, 'GUARD-6': {'HOLD': 'GUARD', 'COME': 'GUARD-B'}, 'SYN-6': {'HOLD': 'SYN', 'BURN': 'SYN-B'}}
BROKEN = -3
ARGUMENT = 6
_W = {}


def W(mid):
    if not _W:
        with open(os.path.join(HERE, '..', 'data', 'act3_missions5_finales.json'), encoding='utf-8') as h:
            _W.update(json.load(h)['Missions'])
    return _W[mid]


def _city():
    from . import city
    return city


def flag(c, f):
    c.setdefault('mission_flags', [])
    if f not in c['mission_flags']:
        c['mission_flags'].append(f)


def has(c, f):
    return f in c.get('mission_flags', [])


# ---------------------------------------------------------------------------- Aurion's clock, which stands in the city the crew has left
def _nj(c):
    return c.get('been', {}).get('new-jerusalem') or {}


def argued(c):
    """The Argument is full: Aurion stands aside of itself."""
    b = _nj(c)
    return 'the-argument' in b.get('filled', []) or b.get('clocks', {}).get('the-argument', 0) >= ARGUMENT


def seal_dc(c):
    return act3.dc(c, 14 if act2.has(c, 'told-aurion-argue') or act2.has(c, 'told-aurion-true') else 16)


# ---------------------------------------------------------------------------- the buttons
def options(c):
    if str(c.get('mission_ask', '')).startswith('GUARD-5'):
        return _watch_options(c)
    if c['part'] != 1 or not act3.on(c) or c['act3']['over'] or c['act3']['ask']:
        return []
    o = []
    there = act3.here(c)
    for f in c.get('lines', []):
        n = c['missions'].get(f, 0) + 1
        if there and n in (3, 4):
            o.append({'cmd': None, 'label': 'MISSION, %s: %s' % (W('%s-5' % LINE[f])['Line'], act3.S('left_behind')), 'pct': None})
        if not there and c['act3']['done'] == act3.SAILED and n in (3, 4, 5):             # 0.10.4 (by hand): sworn on the last days, and not a word about what came next
            o.append({'cmd': None, 'label': 'MISSION, %s: %s %s' % (W('%s-5' % LINE[f])['Line'], act3.S('left_in_the_north' if n == 5 else 'left_behind'), act3.S('left_at_home')), 'pct': None})
        if n != (5 if there else 6) or (not there and c['act3']['done'] != act3.SAILED):
            continue
        mid = '%s-%d' % (LINE[f], n)
        P, need = W(mid), NEED if n == 5 else LAST_NEED
        if c['standing'][f] < need:
            o.append({'cmd': None, 'label': 'MISSION, %s: %s. It is offered at %+d. You are at %+d. %s' % (P['Line'], P['Name'], need, c['standing'][f], roads.way(c, f)), 'pct': None})
            continue
        if c.get('mission_wait', {}).get(mid, 0) > c['day']:
            o.append({'cmd': None, 'label': 'MISSION, %s: %s. Not today.' % (P['Line'], P['Name']), 'pct': None})
            continue
        if n == 6:
            o.append({'cmd': 'mission %s go' % mid, 'label': 'THE LAST MISSION, %s (it takes the day; %s +1): %s. What you choose in it comes later, at the stair.' % (P['Line'], f, P['Name']), 'pct': None})
            continue
        head = 'MISSION, %s (it takes the day; pays %d cr and %s +1, or %d and +2 on a Full): %s. ' % (P['Line'], PAY, f, PAY_FULL, P['Name'])
        o += globals()['_buttons_' + LINE[f]](c, mid, P, head)
    return o


def _round_buttons(c, mid, text, skills, base):
    es, d = rounds.entries(c['crew'], skills), act3.dc(c, base)
    a, b, p = rounds.odds(es, d), rounds.odds(es, d, True), rounds.pair(es)
    return [{'cmd': 'mission %s go' % mid, 'label': '%s (check round, DC %d)' % (text, d), 'pct': a['Full'], 'odds': a}] + ([] if not p else [  # 0.10.1 (NetRunner): with three of them on Paranoia there is nobody to back anybody, so no button
            {'cmd': 'mission %s go help' % mid, 'label': '  ...with Help: %s backs %s (advantage, check round, DC %d)' % (es[p[0]]['name'], es[p[1]]['name'], d), 'pct': b['Full'], 'odds': b}])


def _buttons_RES(c, mid, P, head):
    h = climber(c)
    o = _round_buttons(c, mid, head + '%s First %s climbs for her' % (GOAL[mid], h['name']), P['Talk']['Skills'], P['Numbers']['Round']['DC'])
    _, b, d = climb(c, h, P['Numbers'])
    lost = (1 - rules.chance(b, d)) ** 3
    es = rounds.entries(c['crew'], P['Talk']['Skills'])
    for x, help_ in zip(o, (False, True)):                         # 0.9.2: a round that is short of one is a Full only behind a climb that was made
        n = round(100 * lost * rounds.works(es, act3.dc(c, P['Numbers']['Round']['DC']), help_))
        x['odds'] = dict(x['odds'], Full=x['odds']['Full'] - n, Half=x['odds']['Half'] + n)
        x['pct'] = x['odds']['Full']
    return o


def climb(c, h, N):
    """(the skill, its bonus, the DC) of the wall at the Loft."""
    sk = max(N['Test']['Skills'], key=lambda k: rules.worth(h, k))
    d = act3.dc(c, N['Test']['DC'])
    return sk, rules.skill_bonus(h, sk), d + (CLIMB if d + CLIMB <= 20 else 0)


def _buttons_SYN(c, mid, P, head):
    return _round_buttons(c, mid, head + P['Goal'].replace('Your goal: buy', 'Buy'), P['Skills'], P['Numbers']['Round']['DC'])


def _buttons_GUARD(c, mid, P, head):
    return [{'cmd': 'mission GUARD-5 go', 'label': head + '%s (four watches: one of you to each, and a Wisdom save, DC %d)' % (GOAL[mid], act3.dc(c, P['Numbers']['Watch']['DC'])), 'pct': None}]


def _ask(c, help_=True):
    """Who puts the question, their bonus, and who backs them: nobody, where there are not two who would."""
    es = rounds.entries(c['crew'], ('Insight',))
    p = rounds.pair(es)
    if not p or not help_:                                         # 0.10.1: the best of them asks, and with Help the best of those whom somebody backs
        return max(es, key=lambda e: e['bonus']), None
    return es[p[1]], es[p[0]]


def _buttons_ZION(c, mid, P, head):
    (one, _), (e, by) = _ask(c, False), _ask(c)
    d = act3.dc(c, P['Numbers']['Roll']['DC'])
    return [{'cmd': 'mission ZION-5 go', 'label': head + '%s %s listens (Insight, DC %d)' % (GOAL[mid], one['name'], d), 'pct': round(100 * rules.chance(one['bonus'], d))}] + ([] if not by else [
            {'cmd': 'mission ZION-5 go help', 'label': '  ...with Help: %s backs %s (advantage, DC %d)' % (by['name'], e['name'], d), 'pct': round(100 * rules.chance(e['bonus'], d, adv=True))}])


# ---------------------------------------------------------------------------- doing it
def act(c, cmd):
    v = cmd.split()
    mid, help_ = v[1], v[-1] == 'help'
    out = []
    P = W(mid)
    if v[2] in ('keep', 'say'):
        return _watch(c, v[2], v[3], out)
    out.append('%s: %s' % (P['Line'].upper(), P['Name'].upper()))
    out.append(P['Offer'])
    if mid[-1] == '6':                                             # the day is spent now, and the choice waits for its place
        out.append(P['TheDay'])
        c['missions'][OF[mid.split('-')[0]]] = 6
        c['act3']['finales'].append(mid)
        out += _city().move(c, OF[mid.split('-')[0]], 1, mid)
        _city()._spend(c, _city().PARTS_A_DAY, out)
        return out
    c['at'] = PLACE[mid]
    globals()['_' + mid.replace('-', '_')](c, P, help_, out)
    if not c.get('mission_ask'):
        _city()._spend(c, _city().PARTS_A_DAY, out)
    return out


def _done(c, mid, out, full=False):
    f = OF[mid.split('-')[0]]
    c['missions'][f] = 5
    p = PAY_FULL if full else PAY
    c['credits'] += p
    out += _city().move(c, f, 2 if full else 1, mid)             # 0.10.0 (Gandor 12-23 05:26): doing it well is the road to the last one
    out.append(act3.S('Pay').format(n=p))
    if f == 'Riftguard' and act3.here(c):                          # R4 B2: the Riftguard's questline sets the Gate back
        _city().ease(c, out, 'the bell was answered')


CLIMB = 2                                                          # Gandor 12-22 20:15: one success in three rolls is kept, at a DC 2 higher, unless that passes 20


def climber(c):
    """The hero she points at: whoever carries most Strain, or the one who spoke last."""
    h = max(c['crew'], key=lambda h: h.get('strain', 0))
    return h if h.get('strain', 0) else c['crew'][-1]


def _RES_5(c, P, help_, out):
    s = act2.chose(c, 'hv6')
    for x in P['Scene']:
        if x.startswith('(With FLAG'):
            if s == 'C':
                out.append(x.split(') ', 1)[1])
            continue
        out.append(x)
    if s == 'B':
        out.append(P['SceneSold'])
    h, N = climber(c), P['Numbers']
    (sk, b, d), ok = climb(c, h, N), False
    for i in range(3):
        r = rules.check(c['dice'], b, d, who=h['name'], skill=sk, why=P['Test']['Skills'][sk])
        out.append('[ROLL] %s, %s, %s: d20 %d %+d = %d vs DC %d%s. %s' % (h['name'], sk, ('the first try', 'the second', 'the third')[i], r['d20'], b, r['total'], d, rules.two(r), 'SUCCESS' if r['ok'] else 'FAILED'))
        if r['ok']:
            ok = True
            break
    out.append(P['Test']['Pass' if ok else 'Fail'].replace('{name}', h['name']))
    band, key, missed, _ = rounds.roll(c['dice'], rounds.entries(c['crew'], P['Talk']['Skills']), act3.dc(c, N['Round']['DC']), out, help_)
    short = key == 'all_but_one' and not ok                         # 0.9.2 (Gandor 12-22 21:46): a Full is every part, or all but one with the climb made
    if short:
        band, key = 'HALF', 'half'
    out.append(rounds.said(P['Talk']['Bands'], key, missed))
    c['act3']['anya'] = band.lower()
    out.append(P['After'])
    n = len(c['crew'])
    out.append(act3.S('Draft', 'short' if short else 'not' if band != 'FULL' else 'all' if not missed else 'twice' if key == 'all' else 'climb').format(n=n, m=n - len(missed), climb=act3.S('Draft', 'made' if ok else 'fell')))
    _done(c, 'RES-5', out, band == 'FULL')


def _ZION_5(c, P, help_, out):
    out += P['Scene'] + [P['Answer']]
    e, by = _ask(c, help_)
    help_ = help_ and bool(by)
    d = act3.dc(c, P['Numbers']['Roll']['DC'])
    if help_:
        out.append('%s helps %s.' % (by['name'], e['name']))
    r = rules.check(c['dice'], e['bonus'], d, adv=help_, who=e['name'], skill='Insight', why='carry every word of it away')
    two = ' (advantage: %d and %d)' % tuple(r['rolls'][:2]) if help_ and len(r['rolls']) == 2 else rules.two(r)
    out.append('[ROLL] %s, Insight: d20 %d %+d = %d vs DC %d%s. %s' % (e['name'], r['d20'], e['bonus'], r['total'], d, two, 'SUCCESS' if r['ok'] else 'FAILED'))
    out.append(P['Roll']['Pass' if r['ok'] else 'Fail'])
    out += P['Return']
    if r['ok']:
        b = _nj(c)
        if b and not argued(c):
            b['clocks']['the-argument'] = b['clocks'].get('the-argument', 0) + 1
            out.append('The Argument: %d of %d.' % (b['clocks']['the-argument'], ARGUMENT))
    out.append(P['After'].split(' The Argument clock')[0])
    _done(c, 'ZION-5', out, r['ok'])


def _SYN_5(c, P, help_, out):
    read, closed = c.get('sq_band', {}).get('hv5') == 'FULL' and bool(act2.chose(c, 'hv5')), act2.chose(c, 'hv5') == 'A'
    S = list(P['Scene'])
    if closed:
        S[0], S[-1] = P['SceneClosed']
    out += S + [P['Goal']]
    band, key, missed, _ = rounds.roll(c['dice'], rounds.entries(c['crew'], P['Skills']), act3.dc(c, P['Numbers']['Round']['DC']), out, help_)
    out.append(rounds.said(P['Bands'], key, missed))
    if band == 'HALF':
        act2.notice(c, 1, 'somebody very rich', out)
    if band == 'FEWER':
        out.append(P['Fight']['start'])
        act2.notice(c, 1, 'a fight Below-Water', out)
        if nights.fight(c, P['Numbers']['Fight']['Ranks'], 'the other bidders', out) == 'lost':
            out.append(act3.S('SYN-5 lost'))
            nights.lost(c, out, 1)
            c.setdefault('mission_wait', {})['SYN-5'] = c['day'] + 2
            return
        out.append(P['Fight']['won'])
    out.append(P['AfterRead'] if read else P['After'])
    _done(c, 'SYN-5', out, band == 'FULL')


# ---- the bell: four hours, one of the crew to each, in the order the player says
def _GUARD_5(c, P, help_, out):
    c['mission_ask'] = 'GUARD-5'
    c['watch'] = {'hour': 0, 'left': [h['name'] for h in c['crew']]}
    out.append(P['Hours'][0]['Look'])


def _watch_options(c):
    P = W('GUARD-5')
    if c['mission_ask'] == 'GUARD-5 say':
        return [{'cmd': 'mission GUARD-5 say %s' % x['Id'], 'label': x['Text'], 'pct': None} for x in P['Choice']]
    w, d = c['watch'], act3.dc(c, P['Numbers']['Watch']['DC'])
    o = []
    for i, h in enumerate(c['crew']):
        if h['name'] in w['left']:
            b = rules.mod(h['wis'])
            o.append({'cmd': 'mission GUARD-5 keep %d' % i, 'label': '%s keeps the %s hour (Wisdom save, DC %d; if it fails, 1 Strain)' % (h['name'], P['Hours'][w['hour']]['Hour'].lower(), d),
                      'pct': round(100 * rules.chance(b, d, adv=bool(paths.lean(h, 'Wisdom save')[0]), dis=bool(flaws.lean(h, 'breach save')[0])))})
    return o


def _watch(c, how, what, out):
    P = W('GUARD-5')
    if how == 'say':
        x = next(x for x in P['Choice'] if x['Id'] == what)
        out.append(x['Result'])
        flag(c, x['Flag'])
        for k in ('mission_ask', 'watch'):
            c.pop(k)
        _done(c, 'GUARD-5', out, True)
        _city()._spend(c, _city().PARTS_A_DAY, out)
        return out
    w, h = c['watch'], c['crew'][int(what)]
    H, d, b = P['Hours'][w['hour']], act3.dc(c, P['Numbers']['Watch']['DC']), rules.mod(h['wis'])
    out.append(H['Keeper'].replace('{name}', h['name']))
    if not flaws.asked(c, h, 'Wisdom save', b, d, 'if it fails: 1 Strain, and the mutation die', out, paths.lean(h, 'Wisdom save')[0] + flaws.lean(h, 'breach save')[0], tell=False):      # 0.10.0
        if H.get('Fail'):
            out.append(H['Fail'].replace('{name}', h['name']))
        act2._strain(c, h, 'the bell', out)
    w['left'].remove(h['name'])
    w['hour'] += 1
    if w['hour'] < len(P['Hours']):
        early = w['hour'] == 2 and act3.on(c) and c['act3']['done'] < 3        # 0.9.3 (by hand): "you know what they are now", and we had not been down yet
        out.append(act3.S('Bell', 'lights') if early else P['Hours'][w['hour']]['Look'])
        return out
    out += [H['Answer'], P['Question']]
    c['mission_ask'] = 'GUARD-5 say'
    return out


# ---------------------------------------------------------------------------- the four finales, where their choices stand
def scene(c, mid):
    P = W(mid)
    S = list(P['Scene'])
    if mid == 'RES-6':
        S[1] = P['SceneBy'][c['act3'].get('anya', 'fewer')]
    if mid == 'ZION-6':
        if act3.means(c) == 'GIVEN':
            S[0] = P['SceneGiven']
        S += [t for k, t in P['Remembers'].items() if act2.has(c, k)]
    if mid == 'GUARD-6':
        S = [x.split(') ', 1)[1] if x.startswith('(With FLAG') else x for x in S if not x.startswith('(With FLAG') or has(c, x.split('FLAG ', 1)[1].split(')', 1)[0])]
    return ['%s: %s' % (P['Line'].upper(), P['Name'].upper())] + S + echoes.at(c, mid)      # 0.10.2


def choices(c, mid):
    P = W(mid)
    o = []
    for x in P['Choices']:
        t = P['ObeyGiven'] if x['Id'] == 'OBEY' and act3.means(c) == 'GIVEN' else x['Text']
        o.append({'cmd': 'act3 choose %s' % x['Id'], 'label': t, 'pct': None})
    return o


def seal(c):
    P = W('ZION-6')['Round']
    es, d = rounds.last(rounds.entries(c['crew'], P['Skills'])), seal_dc(c)
    a, b, p = rounds.odds(es, d), rounds.odds(es, d, True), rounds.pair(es)
    return [{'cmd': 'act3 seal go', 'label': 'Tell it (check round, DC %d)' % d, 'pct': a['Full'], 'odds': a}] + ([] if not p else [  # 0.10.1 (NetRunner): with three of them on Paranoia there is nobody to back anybody, so no button
            {'cmd': 'act3 seal help', 'label': '  ...with Help: %s backs %s (advantage, check round, DC %d)' % (es[p[0]]['name'], es[p[1]]['name'], d), 'pct': b['Full'], 'odds': b}])


def at_the_seal(c, help_, out):
    """Full or Half: it stands aside, and the choice is the crew's. Fewer: nobody is left to say it to, and the line stays unfinished."""
    P, s = W('ZION-6')['Round'], c['act3']
    band, key, missed, _ = rounds.roll(c['dice'], rounds.last(rounds.entries(c['crew'], P['Skills'])), seal_dc(c), out, help_)
    out.append(rounds.said(P['Bands'], key, missed))
    s['ask'] = None
    if band != 'FEWER':
        s['ask'] = 'ZION-6'
        return
    act3.flag(c, 'walked-past-aurion')
    _break(c, 'Zion', out)
    act3._key(c, out)


def _break(c, f, out):
    if c['standing'][f] > BROKEN:
        c['standing'][f] = BROKEN
        c['last_loss'][f] = c['day']
    out.append('%s: %d, %s.' % (f, c['standing'][f], _city().band(c['standing'][f])))


def chosen(c, mid, way, out):
    P, s = W(mid), c['act3']
    x = next(x for x in P['Choices'] if x['Id'] == way)
    out.append(x['ResultFewer'] if x.get('ResultFewer') and s.get('anya', 'fewer') == 'fewer' else x['Result'])
    s['came_to'][mid] = KEPT[mid][way]
    if way == 'KIND':
        act3.flag(c, 'told-kind')
    if KEPT[mid][way].endswith('-B'):
        _break(c, OF[mid.split('-')[0]], out)
    if mid != 'RES-6':                                             # hers is picked up at the top of the stair
        out += _city().shard_found(c, P['Shard'])
    out += _city().add_influence(c, 1, 'a questline finished')      # R8
