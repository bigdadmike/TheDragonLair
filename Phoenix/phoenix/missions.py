"""RIFT-16 (NetRunner 12-14): act 1's four first questline missions, on the city engine. RES-1 The Roll Call (the Resistance),
ZION-1 A Second Opinion (Zion, a dive), GUARD-1 The First Mark (the Riftguard, a six-round defence), SYN-1 The Collection (the Syndicate).

Numbers: Gandor, RULINGS-R16 (Drops\\RIFT_act-1_first-missions_table_v1.md, with addendum 1 at 18:51). Words: Shakespeare,
data\\act1_missions.json (built by research\\RIFT_build_act1_missions.py from his v1.1 words, 19:01).
R16 s0: mission 1 of a line is offered when that faction is Trusted (+4). It is a day's work. It pays +1 standing and the act's
major-job pay. A crew holds two lines at most, and not both of a rival pair (the Resistance and Zion; the Riftguard and the Syndicate).
Mission 1 done sets c['missions'][faction] = 1 (R12's cap reads mission 2, which is R14's and not built).

The city calls options(c) and act(c, cmd) for 'mission <ID> <WAY>'. State: c['lines'] (factions whose line the crew holds),
c['missions'], c['mission_flags'], c['mission_wait'] (a lost First Mark may be asked again after two days)."""
import json, os
from . import rules, missions2

HERE = os.path.dirname(os.path.abspath(__file__))
TRUSTED = 4
MAX_LINES = 2
RIVALS = {'Resistance': 'Zion', 'Zion': 'Resistance', 'Riftguard': 'Syndicate', 'Syndicate': 'Riftguard'}
WHO = {'RES-1': 'Resistance', 'ZION-1': 'Zion', 'GUARD-1': 'Riftguard', 'SYN-1': 'Syndicate'}
ORDER = ('RES-1', 'ZION-1', 'GUARD-1', 'SYN-1')

RES_SKILLS = ('Investigation', 'Persuasion', 'Insight', 'Stealth', 'Medicine')
SYN_SKILLS = {'SOFT': ('Persuasion', 'Insight', 'Investigation', 'Deception'), 'HARD': ('Intimidation', 'Investigation', 'Deception')}
DC = {'RES-1': {'go': 14}, 'SYN-1': {'SOFT': 14, 'HARD': 12}}
STREET = (3, 3, 3, 3, 3)                 # R7 addendum 1: street trouble, five of rank 3

# GUARD-1, R16 s3 and addendum 1 (measured in the game): two of rank 5 at the window; one of rank 4 at the start of rounds 2, 3, 4;
# ONE FOE ATTACK IN TEN goes at the warden (AC 14); a hit on her sends the count back to four ONCE (eight rounds at most); a Breach
# Point turns the blow meant for her ONCE a fight (the hero takes the hit, the count holds).
MARK_START, MARK_ADDS, MARK_WAVE = (5, 5), (4, 4, 4), (2, 3, 4)
MARK_SHARE, WARDEN_AC = 0.1, 14

ZION_SENTRIES = (3, 2)                   # R16 s2: two sentries of rank 3 (a company-sized net)

_W = None


def W():
    global _W
    if _W is None:
        _W = json.load(open(os.path.join(HERE, '..', 'data', 'act1_missions.json'), encoding='utf-8'))['Missions']
    return _W


def _city():
    from . import city
    return city


def _st(c):
    c.setdefault('lines', [])
    c.setdefault('missions', {})
    c.setdefault('mission_flags', [])
    c.setdefault('mission_wait', {})
    c.setdefault('mission_pending', None)
    return c


def flag(c, f):
    if f not in _st(c)['mission_flags']:
        c['mission_flags'].append(f)


def can_take(c, mid):
    """R16 s0: Trusted with the faction; not already done; two lines at most; never both of a rival pair."""
    _st(c)
    f = WHO[mid]
    if c['missions'].get(f, 0) >= 1 or c['standing'].get(f, 0) < TRUSTED:
        return False
    if c['mission_wait'].get(mid, 0) > c['day']:
        return False
    if f in c['lines']:
        return True
    return len(c['lines']) < MAX_LINES and RIVALS.get(f) not in c['lines']


def pay(c):
    """R16 s0: the act's major-job pay (the board's major job at the crew's level, on a Full)."""
    city = _city()
    rk = max(1, c['level'] - 1) + 1
    return int(city.PAY_A_RANK * rk * city.MAJOR_BONUS)


def odds(c, skills, dc):
    o = rules.round_odds([max(rules.skill_bonus(h, s) for s in skills) for h in c['crew']], dc)
    return {'Full': round(100 * (o['clean'] + o['works'])), 'Half': round(100 * o['cost']), 'Fewer': round(100 * o['turn'])}


def options(c):
    _st(c)
    if c.get('job'):
        return []
    if c.get('mission_ask') or c.get('delve'):
        return missions2.options(c)
    if c['data'].get('Act') == 2:                                     # 0.8.0: the first missions are the first city's
        return missions2.options(c)
    if c['mission_pending']:                                          # ZION-1: the answer, read or carried sealed (same day)
        P = W()['ZION-1']
        return [{'cmd': 'mission ZION-1 read', 'label': 'MISSION: %s' % P['Lines'].get('read_button', 'Read the answer.'), 'pct': None},          # Shakespeare 19:12 (4)
                {'cmd': 'mission ZION-1 sealed', 'label': 'MISSION: %s Zion +1 more' % P['Lines'].get('sealed_button', 'Carry it sealed.'), 'pct': None}]
    if c['part'] != 1:
        return []
    o = []
    for mid in ORDER:
        if not can_take(c, mid):
            f = WHO[mid]
            if (c['missions'].get(f, 0) < 1 and c['standing'].get(f, 0) >= TRUSTED and f not in c['lines']
                    and RIVALS.get(f) in c['lines']):                     # Gandor R16 BAD 3: say why, do not vanish
                o.append({'cmd': None, 'label': 'MISSION, %s: closed to you. You carry %s\'s line, and they know it.' % (W()[mid]['Line'], RIVALS[f]), 'pct': None})
            elif (c['missions'].get(f, 0) < 1 and c['standing'].get(f, 0) >= TRUSTED and f not in c['lines']
                    and len(c['lines']) >= MAX_LINES):
                o.append({'cmd': None, 'label': 'MISSION, %s: closed to you. You carry two lines already.' % W()[mid]['Line'], 'pct': None})
            continue
        P = W()[mid]
        head = 'MISSION, %s (Trusted; it takes the day; pays %d cr and %s +1): %s. ' % (P['Line'], pay(c), WHO[mid], P['Name'])
        if mid == 'RES-1':
            od = odds(c, RES_SKILLS, 14)
            o.append({'cmd': 'mission RES-1 go', 'label': head + '%s (check round across three districts, DC 14)' % P['Goal'], 'pct': od['Full'], 'odds': od})
        elif mid == 'ZION-1':
            o.append({'cmd': 'mission ZION-1 go', 'label': head + '%s (a dive: a company net, two sentries of rank 3)' % P['Goal'], 'pct': None})
        elif mid == 'GUARD-1':
            o.append({'cmd': 'mission GUARD-1 go', 'label': head + '%s (a defence: six rounds; she must not be touched)' % P['Goal'], 'pct': None})
        else:
            for a in P['Approaches']:
                od = odds(c, SYN_SKILLS[a['Id']], DC['SYN-1'][a['Id']])
                o.append({'cmd': 'mission SYN-1 %s' % a['Id'], 'label': head + '%s %s (check round, DC %d)' % (a['Text'], a['Risk'], DC['SYN-1'][a['Id']]),
                          'pct': od['Full'], 'odds': od})
    return o + missions2.options(c)


def _round(c, skills, dc, bands, out, why=None):
    res = []
    c['dice'].round_of(len(c['crew']))
    for h in c['crew']:
        sk = max(skills, key=lambda s: rules.skill_bonus(h, s))
        r = rules.check(c['dice'], rules.skill_bonus(h, sk), dc, who=h['name'], skill=sk, why=(why or {}).get(sk, ''))
        res.append(r)
        out.append('[ROLL] %s, %s: d20 %d %+d = %d vs DC %d. %s' % (h['name'], sk, r['d20'], r['bonus'], r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
    o = rules.outcome_of(sum(r['successes'] for r in res), len(res))
    band = {'clean': 'FULL', 'works': 'FULL', 'cost': 'HALF', 'turn': 'FEWER'}[o]
    missed = [r['who'] for r in res if not r['ok']]
    key = {'clean': 'all', 'works': 'all_but_one', 'cost': 'half', 'turn': 'fewer'}[o]
    out.append(bands[key].replace('{missed}', missed[0] if missed else 'One of you'))
    return band, missed


def _scene(c, mid, out):
    P = W()[mid]
    out.append('%s: %s' % (P['Line'].upper(), P['Name'].upper()))
    out.append(P['Offer'])
    out += P['Scene']
    out.append(P['Goal'])


def _paid(c, mid, out, extra=0, why=''):
    city = _city()
    f = WHO[mid]
    if f not in c['lines']:
        c['lines'].append(f)
    c['missions'][f] = max(c['missions'].get(f, 0), 1)
    p = pay(c)
    c['credits'] += p
    out += city.move(c, f, 1 + extra, '%s %s' % (mid, why), board_job=False)
    out.append('Paid: %d credits.' % p)


def act(c, cmd):
    _st(c)
    if cmd.split()[1][-1] != '1':
        return missions2.act(c, cmd)
    _, mid, way = cmd.split()
    city = _city()
    out = []
    if mid == 'ZION-1' and way in ('read', 'sealed'):
        return _zion_answer(c, way, out)
    _scene(c, mid, out)
    globals()['_' + mid.replace('-', '_')](c, way, out)
    if not c['mission_pending']:
        city._spend(c, city.PARTS_A_DAY, out)
    return out


def _RES_1(c, way, out):
    P = W()['RES-1']
    band, missed = _round(c, RES_SKILLS, DC['RES-1']['go'], P['Bands'], out, P.get('Skills'))
    if band == 'HALF':
        flag(c, 'ROLL-CALL-SEEN')
        out.append(P['Lines']['roll_call_seen'].replace('{missed}', missed[0] if missed else 'One of you'))
    if band == 'FEWER':
        flag(c, 'NAME-MISSED')
        out.append(P['Lines']['name_missed'])
    out.append(P['After'])
    out.append(P['Lines']['pays'])
    _paid(c, 'RES-1', out)


def _ZION_1(c, way, out, result=None):
    """A dive (R16 s2). The engine's careful diver runs it unless the window has (result given)."""
    from . import metasphere
    city = _city()
    P = W()['ZION-1']
    out.append(P['Lines']['sentries'])
    out.append(P['Dive']['SentryTalk'])
    if result is None:
        seed = '%s|ZION-1|%d' % (c['seed'], c['day'])
        use_chair = city.pop_armed_thing(c, 'q45')
        if not use_chair and city.has_thing(c, 'q45') and any(
                h.get('integrity') is not None and h['integrity'] < rules.integrity_max(h['hp_max'], rules.prof(h['level']), h.get('net_native', False))
                for h in c['crew']):
            use_chair = city.use_thing(c, 'q45')
        dv = metasphere.bot(metasphere.start(metasphere.generate(seed, 'deep', 'company', difficulty=city.table(c), sentries=ZION_SENTRIES), c['crew'], seed=seed,
                                             chair=use_chair, loose_page=city.has_thing(c, 'q46'), thimble=city.has_thimble(c)), 'careful')
        if use_chair:
            out.append("Half an hour on Yusra's best chair first: every diver goes under with Integrity whole.")
        if dv.get('loose_page_used'):
            city.use_thing(c, 'q46')
            out.append('The runner\'s loose page: a single road, in pencil, "if they are behind you." You start one step further ahead.')
        city.sync_things(c)
        result, _ = city.dive_result(dv)
        for l in P['Dive']['NodeLooks']:
            out.append(l)
        out.append('The dive: %s.' % {'Full': 'in and out clean', 'Half': 'done, at a cost', 'Fewer': 'it did not reach the address'}.get(result, result))   # RIFT-26: Shakespeare 12:17 (the careful diver stays in the code)
    if result in ('Full', 'Half'):
        out.append(P['Dive']['Deliver'])
        out.append(P['Dive']['Answer'])
        c['mission_pending'] = 'ZION-1'
    else:
        out.append('You come out without reaching the address. The question is still a knot in your hand. It can be carried again tomorrow.')


def _zion_answer(c, way, out):
    city = _city()
    P = W()['ZION-1']
    c['mission_pending'] = None
    if way == 'read':
        out.append(P['Dive']['Read'])
        out.append(P['Lines']['read_pays'])
        flag(c, 'read-the-second-opinion')
        out += city.shard_found(c, P['Shard'])
        _paid(c, 'ZION-1', out, why='read')
    else:
        out.append(P['Dive']['NotRead'])
        out.append(P['Lines']['sealed_pays'])
        flag(c, 'carried-it-sealed')
        _paid(c, 'ZION-1', out, extra=1, why='sealed')
    out.append(P['After'])
    city._spend(c, city.PARTS_A_DAY, out)
    return out


def first_mark(c, out, spend_bp=True):
    """GUARD-1, The First Mark: hold the stair until the count is said. Returns {'result', 'back', 'bp', 'downs', 'rounds'}."""
    P = W()['GUARD-1']
    diff = c.get('difficulty') or c.get('style', 'thick')
    D = c['dice']
    f = rules.Fight(c['crew'], [rules.foe(r, 'a late thing at the window', diff) for r in MARK_START], dice=D)
    out.append(P['FightLines']['start'])
    out.append(P['Lines']['window_opens'])
    need, rnd, back, turned = 6, 0, False, None                      # need: the count's last number (Six)
    adds = list(MARK_ADDS)
    count = 0
    while count < need and not f.over:
        rnd += 1
        if rnd in MARK_WAVE and adds:
            f.foes.append(rules.foe(adds.pop(0), 'a late thing at the window', diff))
            k = len(MARK_ADDS) - len(adds)                              # Shakespeare 19:12 (3): more_come, _2, _3, _4, then the last again
            out.append(P['Lines'].get('more_come' if k == 1 else 'more_come_%d' % k) or P['Lines']['more_come_4'])
        for p in f.crew:
            if p['hp'] > 0:
                f._crew_turn(p)
        hit_her = False
        for e in f.foes:
            if e['hp'] <= 0:
                continue
            up = [p for p in f.crew if p['hp'] > 0]
            if not up:
                f.over = 'lost'
                break
            if D.random() < MARK_SHARE:                                  # one attack in ten at the warden
                h, crit = rules._atk(D, e['atk'], WARDEN_AC)
                if h and not back:
                    dm = round(D.uniform(.5, 1.5) * e['dmg']) * (2 if crit else 1)
                    payer = max([p for p in up if p.get('bp', 0) > 0] or [None], key=lambda q: q['hp'] if q else 0) if (spend_bp and turned is None) else None
                    if payer is not None:                                # addendum 1: a Breach Point turns the blow, once a fight
                        rules.spend_bp(payer, D, 1, why='the First Mark')
                        payer['hp'] = max(0, payer['hp'] - dm)
                        turned = payer['name']
                        out.append(P['Lines']['take_the_blow'].replace('{name}', payer['name']) + ' (%d to %s.)' % (dm, payer['name']))
                        if payer['hp'] == 0:
                            f.downs += 1
                    else:
                        hit_her = True
                continue
            p = D.choice(up)
            h, crit = rules._atk(D, e['atk'], p['ac'])
            if h:
                dm = round(D.uniform(.5, 1.5) * e['dmg']) * (2 if crit else 1)
                p['hp'] -= dm
                if p['hp'] <= 0:
                    p['hp'] = 0
                    f.downs += 1
                    out.append('%s is down.' % p['name'])
        if not any(p['hp'] > 0 for p in f.crew):
            f.over = 'lost'
        if f.over:
            break
        count += 1
        if hit_her and not back:                                         # "Again from four": three more numbers, eight rounds at most
            back = True
            count = max(3, 6 - (8 - rnd))
            out.append(P['Lines']['count_back'])
        else:
            out.append(P['Count'][min(count, 6) - 1])
        if all(e['hp'] <= 0 for e in f.foes) and not adds and count < need:
            out.append(P['Lines']['foes_down_count_on'])
            count = need
            break
    rules.after_fight(c['crew'])
    res = 'lost' if f.over == 'lost' else 'held'
    return {'result': res, 'back': back, 'bp': turned, 'downs': f.downs, 'rounds': rnd}


def _GUARD_1(c, way, out):
    city = _city()
    P = W()['GUARD-1']
    if city.has_thimble(c):
        out.append("In a pocket, the old man's brass thimble is warm.")
    r = first_mark(c, out)
    city.sync_things(c)
    out.append('THE FIRST MARK: %s after %d rounds%s; %s.' % ('HELD, the count said to Six,' if r['result'] == 'held' else 'LOST', r['rounds'],   # Gandor R16 BAD 2
                                                        ', the count went back once' if r['back'] else '', ('%d of you went down' % r['downs']) if r['downs'] else 'nobody went down'))
    if r['result'] == 'lost':                                           # R16 s3: the ward fails; the window stays; ask again after two days
        out.append(P['Lines']['lost'])
        flag(c, 'the-first-mark-open')
        out += city.flux_move(c, 'the-outer-districts', +1, 'the First Mark failed')
        c['mission_wait']['GUARD-1'] = c['day'] + 2
        return
    out.append(P['FightLines']['barely' if r['back'] else 'held'])
    if not r['back']:
        out.append(P['Lines']['never_went_back'])
    out.append(P['After'])
    _paid(c, 'GUARD-1', out, extra=0 if r['back'] else 1, why='held' if r['back'] else 'held, the count never went back')


def _SYN_1(c, way, out):
    city = _city()
    P = W()['SYN-1']
    band, missed = _round(c, SYN_SKILLS[way], DC['SYN-1'][way], P['Bands'], out, P.get('Skills'))
    flag(c, 'collected-kind' if way == 'SOFT' else 'collected-hard')
    if band == 'FULL':
        out.append(P['Lines']['seller_named'])
    if band == 'HALF' and way == 'SOFT':                               # R16 addendum 3: the paper without the name
        flag(c, 'SELLER-UNNAMED')
    if band == 'FEWER':
        flag(c, 'SELLER-UNNAMED')
        out.append(P['Lines']['seller_unnamed'])
        if way == 'HARD':
            out.append(P['Lines']['hard_fewer'])
            f = rules.Fight(c['crew'], [rules.foe(r, 'a stallholder', c.get('difficulty') or c.get('style', 'thick')) for r in STREET], dice=c['dice'])
            r = f.run()
            rules.after_fight(c['crew'])
            out.append('THE FIGHT: five of the Underveil\'s stallholders. %s in %d rounds%s.' % ('WON' if r['result'] == 'won' else 'LOST', r['rounds'],
                                                                                            (', %d of you went down' % r['downs']) if r['downs'] else ', nobody went down'))
    if way == 'HARD':
        c['after'].setdefault('the-underveil', []).append(P['Lines']['loud_district'])
        out.append(P['Lines']['loud_district'])
    out.append(P['After'][way])
    _paid(c, 'SYN-1', out, why=way)
