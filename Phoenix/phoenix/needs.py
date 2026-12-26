"""RIFT-15 (NetRunner 12-14): act 1's story in the city engine. The three needs of the Spire: a KEY (Deep 43), a VOICE (the cell
that ran Riven Sky), a REASON to be let near it (the Riftguard). Each need is two story days: the day it is set up and the day it
pays; a need's second day may not be its first. They open on day 5, in any order. After the third: the cutscene CS-A1.

Numbers: Gandor, RULINGS-R15 (Drops\\RIFT_act-1_three-needs_table_v1.md, v1.1, 16:56), section by section below. Words: Shakespeare,
data\\act1_needs.json (built by research\\RIFT_build_act1_needs.py). A need's day is the story's: it takes the day, no board, no pay.

The city calls: options(c) for the buttons, act(c, cmd) for 'need <PART> <A|B|LOUD|go>', on_new_day(c, out) every dawn.
State lives in c['needs'] (a dict made by start(c) on first use):
  stage   {'KEY': 0|1|2, ...}    0 not begun, 1 set up (day one done), 2 paid (done)
  day     {'KEY': n}            the day day one was done (day two must be a later day; REASON may be held back a day)
  flags   [..]                  FAVOUR-OWED, SIGNAL-TAKEN, KEY-TORN, VOICE-HALF, SIGNAL-BROKEN, SPIRE-ANSWERED, WARDEN-ESCORT,
                                SAW-THE-STAIR, BRANNOCK-ANSWER=A|B|LOUD, REASON-HARD (DC 16 tomorrow), VOICE-GATE, REASON-GATE
  shards  [..]                  deep-tap-vault-43, riven-sky-guide, sky-burning-2
  over    None | 'CS-A1'        the act's end has played
"""
import json, os
from . import grow, nights, paths, rounds, rules, tally

HERE = os.path.dirname(os.path.abspath(__file__))
OPENS = 5                       # R15 s0: the needs open on day 5
DEADLINE = 16                   # R15 s0: all three by day 16; each day past it before the third: every clock ticks once more
HOLDER = 'Syndicate'            # who holds the node over Deep 43 when no prelude says otherwise. R15 addendum 5, 1 (Gandor 12-14, and again 12-23 10:02): the Syndicate if its
#                                 clock in the prelude filled, else the Resistance: city.from_prelude writes c['chair']
NEEDS = ('KEY', 'VOICE', 'REASON')

# R15 s3: KEY-2's six fight rows, measured in rules.Fight (level 6 sheets, crew first). (approach, band) -> ranks
KEY2_FIGHT = {('A', 'FULL'): (6, 5), ('A', 'HALF'): (6, 5, 4), ('A', 'FEWER'): (6, 5, 5),
              ('B', 'FULL'): (6, 5, 4), ('B', 'HALF'): (6, 5, 4), ('B', 'FEWER'): (6, 5, 4, 4)}
KEY2_FIGHT_MASTER_B_FEWER = (6, 4, 4, 4)
PRESSURE = (5, 5, 5)            # R7 addendum 1: the LOUD way at KEY-1 fights three of rank 5 first

# The check rounds: (DC by approach) for each part. Skills are the words file's five.
DC = {'KEY-1': {'A': 14, 'B': 16, 'LOUD': 12}, 'KEY-2': {'A': 16, 'B': 16},
      'VOICE-1': {'A': 12, 'B': 14}, 'VOICE-2': {'A': 14, 'B': 14},     # VOICE-1: R15 addendum 1 (Gandor 18:51): 12 and 14, not 14 and 16
      'REASON-1': {'A': 14, 'B': 12}, 'REASON-2': {'A': 14, 'B': 14, 'LOUD': 14}}
DESCENT = [('The shaft', ('Vaultlore', 'Breachlore', 'Survival')),
           ('The flooded level', ('Tech', 'Investigation', 'Breachlore', 'Athletics')),
           ('The tide line', ('Athletics', 'Acrobatics', 'Survival'))]      # the third only by the maintenance way
DESCENT_DC = 14
SHAFT_DC = 12                   # R15 addendum 1: the shaft is DC 12
ACT1_DC_CAP = 17                # GM_Ruling_GEM-49 s1.2: hard Act-1 ceiling of DC 17 on master
CLOCK_HOME = 'the-upper-spires'


def _diff(c):
    d = c.get('difficulty') or c.get('style') or 'thick'
    return d if d in rules.DIFFICULTY else 'thick'


def need_dc(c, base_dc):
    """GM_Ruling_GEM-49 s1.2: apply DIFFICULTY[diff]['dc'] (-2 story, +0 thick, +2 master) with hard Act-1 ceiling DC 17."""
    if base_dc > 20:            # preserve synthetic test sentinels (e.g. dc=99)
        return base_dc
    dc_mod = rules.DIFFICULTY[_diff(c)]['dc']
    if dc_mod > 0 and c.get('act', 1) == 1:
        return min(ACT1_DC_CAP, base_dc + dc_mod)
    return base_dc + dc_mod


def words():
    return json.load(open(os.path.join(HERE, '..', 'data', 'act1_needs.json'), encoding='utf-8'))


_W = None


def W():
    global _W
    if _W is None:
        _W = words()
    return _W


def start(c):
    if 'needs' not in c:
        c['needs'] = {'stage': {k: 0 for k in NEEDS}, 'day': {}, 'flags': [], 'shards': [], 'over': None, 'holder': c.get('chair') or HOLDER, 'log': []}
    return c['needs']


def line(part, key, **kw):
    """Shakespeare's Lines block (v1.1, 18:58): a line for every case in R15 that had no words."""
    t = W()['Parts'][part].get('Lines', {}).get(key)
    if t is None:
        return None
    for k, v in kw.items():
        t = t.replace('{%s}' % k, v)
    return t


def has(c, f):
    return f in start(c)['flags']


def flag(c, f):
    n = start(c)
    if f not in n['flags']:
        n['flags'].append(f)


def done(c):
    return sum(1 for k in NEEDS if start(c)['stage'][k] == 2)


def _city():
    from . import city
    return city


# ---------------------------------------------------------------------------- the check round (R15 s0)
def bonuses(c, part, adv_lowest=False):
    """Each hero rolls the best of the part's five skills (one each). adv_lowest: R15 s1 FEWER, the lowest roller at disadvantage."""
    skills = list(W()['Parts'][part]['Check']['Skills'])
    return rounds.picks(c['crew'], skills)


def band_of(outcome):
    return {'clean': 'FULL', 'works': 'FULL', 'cost': 'HALF', 'turn': 'FEWER'}[outcome]


def odds(c, part, dc):
    paths.ground(c, part == 'KEY-2')
    o = rounds.odds(rounds.entries(c['crew'], list(W()['Parts'][part]['Check']['Skills'])), dc)   # the window's keys
    paths.ground(c)
    return o


def _round(c, part, dc, out, dis_lowest=False, way=None):
    """Roll the round, print every die, return (band, Shakespeare's band line, the missed heroes)."""
    base, dc = dc, need_dc(c, dc)
    paths.ground(c, part == 'KEY-2')                                   # 0.10.0
    es = rounds.entries(c['crew'], list(W()['Parts'][part]['Check']['Skills']))
    checks = [(e['name'], e['skill'], e['bonus']) for e in es]
    if dis_lowest:                                  # R15 s1 FEWER: the holder's people follow: the lowest roller at disadvantage
        lo = min(range(len(checks)), key=lambda i: checks[i][2])
        checks = [x + ((False,) if i != lo else ()) for i, x in enumerate(checks)]
        es[lo]['dis'] = True
    res = []
    C = W()['Parts'][part]['Check']
    whys = dict(C['Skills'], **(C.get('Why') or {}).get((way or '').rstrip('12'), {}))      # 0.9.4 (by hand): they paid the man in the chair, and Stealth was asked for to get past him unseen
    c['dice'].round_of(sum(1 + abs(rules.net(0, dis_lowest and len(x) == 3, x[2])) for x in checks))
    for i, x in enumerate(checks):
        dis = dis_lowest and len(x) == 3
        rounds.ran(x[2], x[0], out)
        r = rules.check(c['dice'], x[2], dc, dis=dis, who=x[0], skill=x[1], why=whys.get(x[1], ''))
        res.append(r)
        out.append('[ROLL] %s, %s%s: d20 %d %+d = %d vs DC %d%s. %s%s' % (x[0], x[1], rules.for_what(whys.get(x[1])), r['d20'], x[2], r['total'], dc, '' if dis else rules.two(r), 'SUCCESS' if r['ok'] else 'FAILED',
                                                                   ' (disadvantage: the holder\'s people are behind you)' if dis else ''))
    if rounds.after(c['dice'], es, res, dc, out):                     # 0.10.0
        return _round(c, part, base, out, dis_lowest, way)
    s = sum(r['successes'] for r in res)
    o = rules.outcome_of(s, len(res))
    band = band_of(o)
    missed = [r['who'] for r in res if not r['ok']]
    P = W()['Parts'][part]
    B = P.get('Bands_%s' % way, P['Bands']) if way else P['Bands']   # Shakespeare 19:11: a way of its own has bands of its own
    key = {'clean': 'all', 'works': 'all_but_one', 'cost': 'half', 'turn': 'fewer'}[o]
    line = B[key].replace('{missed}', missed[0] if missed else 'One of you')
    return band, line, missed


# 0.9.1: the plan's own marks ("KEY-1.", "A: ") stood on the player's page. The three things the Spire wants are named instead.
CALLED = {'KEY': 'the key', 'VOICE': 'the voice', 'REASON': 'the reason'}
HEAD = {'%s-%d' % (n, i): '%s, %s' % (CALLED[n].upper(), ('', 'FIRST PART', 'LAST PART')[i]) for n in CALLED for i in (1, 2)}


def bare(text):
    """A way without its letter: "A: Take a rubbing." is "Take a rubbing."""
    return text[3:] if text[:1] in 'ABCD' and text[1:3] == ': ' else text


def _scene(c, part, out):
    P = W()['Parts'][part]
    out.append('%s. %s' % (HEAD[part], P['Name'].upper()))
    out += P['Scene']
    out.append(P['Goal'])


def _hit_die(h, n=1):
    h['hd'] = max(0, h.get('hd', 0) - n)


def _strain(c, h, n, why, out):
    for x in rules.add_strain(h, c['dice'], n, why=why):
        out.append(rules.mut_said(h['name'], x))
    _city().sync_things(c)


def _fight(c, ranks, name, out):
    diff = _diff(c)
    foes = [rules.foe(r, name, diff) for r in ranks]
    f = rules.Fight(c['crew'], foes, dice=c['dice'], difficulty=diff, bag=c.setdefault('bag', {}), day=c['day'])
    nights.tell_all(c, f, name, out)
    r = f.run()
    out.append('THE FIGHT: %s (rank %s). %s in %d rounds%s.' % (nights.against(name, ranks), ', '.join(str(x) for x in ranks), 'WON' if r['result'] == 'won' else 'LOST',
                                                              r['rounds'], nights.fell(f)))
    out += nights.deeds(f)
    rules.after_fight(c['crew'])
    return r


# ---------------------------------------------------------------------------- the buttons
def gate(c, need):
    """What stands before day one: None (open) or the option that opens it."""
    s = c['standing']
    if need == 'VOICE' and not (s.get('Resistance', 0) >= 4 or 'q43' in c.get('quests', {}) or has(c, 'VOICE-GATE')):
        return 'VOICE talk'     # R15 s4: Resistance Trusted, or side quest 4.3 The Names done; otherwise one Talk job for the Resistance first
    if need == 'REASON' and not (s.get('Riftguard', 0) >= 0 or has(c, 'REASON-GATE')):
        return 'REASON job'     # R15 s6: Riftguard 0 or better; below that one job for them first
    return None


def _label(c, part, way, extra=''):
    P = W()['Parts'][part]
    a = next(x for x in P['Approaches'] if x['Id'] == way)
    base_dc = DC[part][way] if not (part == 'REASON-2' and has(c, 'REASON-HARD')) else 16
    if part == 'VOICE-2' and has(c, 'SIGNAL-TAKEN'):
        base_dc = 12
    dc = need_dc(c, base_dc)
    o = odds(c, part, dc)
    return {'cmd': 'need %s %s' % (part, way), 'label': 'STORY, %s (it takes the day): %s %s %s (check round, DC %d)%s' % (CALLED[part.split('-')[0]], P['Name'] + '.', bare(a['Text']), a['Risk'], dc, extra),
            'pct': o['Full'], 'odds': o, 'dc': dc, 'base_dc': base_dc}


def n_done(c, need):
    return start(c)['stage'][need] == 2


def options(c):
    n = start(c)
    if n.get('descent'):                                                # RIFT-24: the stair waits for the crew's choice
        F = W()['Parts']['DESCENT']['FewerChoice']
        have = lambda k: ', '.join('%s %d' % (h['name'].split()[0], h.get(k, 0)) for h in c['crew'])      # 0.9.6 (by hand): and what each of you has, as on the way under Tharsis
        return [{'cmd': 'need DESCENT dice', 'label': '%s. You have: %s.' % (F.get('dice_button', 'Rest on the stair (two hit dice each)'), have('hd')), 'pct': None},
                {'cmd': 'need DESCENT strain', 'label': '%s. Your Strain: %s.' % (F.get('strain_button', 'Keep going (1 Strain each)'), have('strain')), 'pct': None}]
    if n['over'] or c['day'] < OPENS or c.get('job') or c['part'] != 1:
        return []                                                   # a need is a whole day: it starts in the morning
    o = []
    for need in NEEDS:
        st = n['stage'][need]
        if st == 2:
            continue
        if st == 0:
            g = gate(c, need)
            if g == 'VOICE talk':
                o.append({'cmd': 'need VOICE-0 talk', 'label': '%s (it takes the day). %s' % (line('VOICE-1', 'gate_button'), line('VOICE-1', 'gate')), 'pct': None})   # Doc 19:04 (4)
                continue
            if g == 'REASON job':
                o.append({'cmd': 'need REASON-0 job', 'label': 'JOB for the Riftguard (it takes the day; it opens the dead ground to you). %s' % line('REASON-1', 'gate'), 'pct': None})
                continue
            part = '%s-1' % need
            ways = [x['Id'] for x in W()['Parts'][part]['Approaches']]
            if need == 'KEY' and _city().band(c['standing'].get(n['holder'], 0)) == 'Hunted':
                ways = ['LOUD']                                     # R15 s1: hunted by the holder, only LOUD
            for w in ways:
                extra = ''
                if part == 'KEY-1' and w == 'A':                   # RIFT-26 (Gandor 12:10): A is EITHER/OR, two buttons (Shakespeare 12:15 words)
                    o += _key1_a(c)
                    continue
                if part == 'KEY-1' and w == 'LOUD':
                    extra = '; a fight first (three of rank 5); %s -2' % n['holder']
                o.append(_label(c, part, w, extra))
        elif st == 1 and c['day'] <= n['day'][need]:
            if need == 'REASON':                                         # Gandor 19:40: with or without REASON-HARD
                o.append({'cmd': None, 'label': line('REASON-1', 'wait_label') or 'Brannock: tomorrow.', 'pct': None})   # Gandor BAD 11, Shakespeare 19:20
        elif st == 1 and c['day'] > n['day'][need]:
            part = '%s-2' % need
            for w in [x['Id'] for x in W()['Parts'][part]['Approaches']]:
                extra = ''
                if part == 'KEY-2':
                    extra = '; then the wardens wake'
                if part == 'REASON-2' and w == 'LOUD':
                    extra = '; the Riftguard -3, and the ACT ENDS TONIGHT'
                o.append(_label(c, part, w, extra))
    return o


KEY1_A = {'A1': ('Pay it in credits.', '%d credits, counted out on the arm of the chair. Nobody owes anybody anything.'),
          'A2': ('Owe him the favour.', 'No money changes hands. They will name it later, and you will not like when.')}


def _key1_a(c):
    """RIFT-26: KEY-1 A as two buttons, pay (A1, only if the crew can) or owe the favour (A2). Never both."""
    p, known = _price(c)
    out = []
    for k in ('A1', 'A2'):
        if k == 'A1' and c['credits'] < p:
            continue
        o = _label(c, 'KEY-1', 'A')
        a = next(x for x in W()['Parts']['KEY-1']['Approaches'] if x['Id'] == 'A')
        text, risk = KEY1_A[k]
        o['label'] = o['label'].replace(bare(a['Text']), text, 1).replace(a['Risk'], risk % p if '%d' in risk else risk, 1)
        o['cmd'] = 'need KEY-1 %s' % k
        out.append(o)
    return out


def _price(c):
    """R15 s1: 300 credits, or a favour. Known or better with the holder: 150, or the favour waived."""
    known = c['standing'].get(start(c)['holder'], 0) >= 1
    return 150 if known else 300, known


def _price_text(c):
    p, known = _price(c)
    return ('%d credits, or nothing owed if you cannot pay (you are Known to them)' if known else '%d credits, or a favour owed') % p


# ---------------------------------------------------------------------------- the days
def act(c, cmd):
    """cmd 'need <PART> <WAY>'. Returns the lines. The day is spent (the caller's city turns it)."""
    n = start(c)
    _, part, way = cmd.split()
    out = []
    city = _city()
    if part == 'DESCENT':                                               # RIFT-24: the choice, then the rest of the way down, then the day ends
        out += descent_choose(c, way)
        if n.get('descent'):
            return out
        city._spend(c, city.PARTS_A_DAY, out)
        return out
    if part == 'VOICE-0':
        out.append('You take a talk job for the Resistance: a message to a man in the Outer Districts who would rather not have it. By evening the cell knows your faces.')
        flag(c, 'VOICE-GATE')
    elif part == 'REASON-0':
        out.append('You walk a job for the Riftguard: a ward on a stair in the Underveil, chalked again where the damp took it. Brannock hears of it.')
        flag(c, 'REASON-GATE')
    else:
        need = part.split('-')[0]
        _scene(c, part, out)
        if part == 'KEY-1' and way == 'A':                               # RIFT-26: the old single A (bots, old picks): pay if you can, else owe
            way = 'A1' if c['credits'] >= _price(c)[0] else 'A2'
            cmd = 'need KEY-1 %s' % way
        a = next(x for x in W()['Parts'][part]['Approaches'] if x['Id'] == way[:1] or x['Id'] == way)
        out.append('> %s' % (KEY1_A[way][0] if way in KEY1_A else bare(a['Text'])))
        opt = next(o for o in options(c) if o['cmd'] == cmd)
        base_dc = opt.get('base_dc', opt['dc'])
        globals()['_' + part.replace('-', '_')](c, way, base_dc, out)
        n['log'].append('%d %s %s' % (c['day'], part, way))
        if part.endswith('-1'):
            n['stage'][need] = max(n['stage'][need], 1)
            n['day'][need] = max(n['day'].get(need, 0), c['day'])
        elif n['stage'][need] == 1:
            n['stage'][need] = 2
            out.append('THE %s IS FOUND. %s' % (need, W()['Parts']['ACT'].get('done_%d' % done(c)) or '%d of the three needs met.' % done(c)))   # Shakespeare 19:18: ACT.done_n
        if done(c) == 3 and not n['over']:
            out += end_act(c)
    if n.get('descent'):                                                # RIFT-24: the day ends when the crew reaches the engine
        return out
    city._spend(c, city.PARTS_A_DAY, out)
    return out


def _KEY_1(c, way, dc, out):
    n = start(c)
    city = _city()
    if way == 'LOUD':
        out.append(line('KEY-1', 'gate_hunted' if _city().band(c['standing'].get(n['holder'], 0)) == 'Hunted' else 'loud_start'))
        r = _fight(c, PRESSURE, '%s guards at the chair' % n['holder'], out)
        out += city.move(c, n['holder'], -2, 'KEY-1 loud', board_job=False)
        if r['result'] == 'lost':
            out.append('You wake in the street with the chair still at the head of the shaft. The way down is not yours today.')
            return
    band, said, missed = _round(c, 'KEY-1', dc, out, way=way)
    if way == 'A1' and band == 'HALF':                # RIFT-26 (Shakespeare 15:18): the pay path's HALF line names no favour
        said = 'The credits change hands, and you go down lighter than you meant to. It will do. It will have to.'
    if way == 'A2' and band == 'FULL' and len(missed) == 1 and _price(c)[1]:      # 0.10.3 (by hand): one of us "agreed to something", and then he waved it away
        said = line('KEY-1', 'known_one_missed', missed=missed[0])
    out.append(said)
    if way in ('A1', 'A2'):                           # RIFT-26 (Gandor 12:10): either/or, the player's pick
        p, known = _price(c)
        if way == 'A1':
            if known:
                out.append(line('KEY-1', 'known_discount'))
            c['credits'] -= p
            out.append('Paid: %d credits.' % p)
        elif known:
            out.append(line('KEY-1', 'own_side') if _city().band(c['standing'].get(n['holder'], 0)) in ('Trusted', 'Sworn') else line('KEY-1', 'known_favour'))      # 0.10.2: Shakespeare's line for it was never used
        else:
            flag(c, 'FAVOUR-OWED')
            out.append(line('KEY-1', 'favour_owed'))
            out.append('(FAVOUR OWED: one job for %s, unpaid, before the act ends.)' % _city()._the(n['holder']).replace('The ', 'the '))
        if band == 'HALF' and way == 'A2':            # R10: EVERY missed hero owes the favour too; never on A1 (Shakespeare 12:15) (Gandor 19:02, 3); say why (Doc 19:04, 2)
            flag(c, 'FAVOUR-OWED')
            for m in missed:
                flag(c, 'FAVOUR-OWED=%s' % m)
            if len(missed) == 1:
                out.append(line('KEY-1', 'favour_also', missed=missed[0]))  # Shakespeare 19:18
            else:                                                       # 0.9.6 (by hand): the same two sentences came once for each of them
                out.append(line('KEY-1', 'favour_all', missed=', '.join(missed[:-1]) + ' and ' + missed[-1]))
    out += descent(c, third=(way == 'B'), dis=(band == 'FEWER'))


def descent(c, third=False, dis=False, start_at=0):
    """R15 s2: the shaft, the flooded level and (way B) the tide line. It cannot be failed. The crew sleeps at the engine.
    RIFT-24: on a FEWER the crew CHOOSES (Shakespeare's two buttons): the descent stops there and waits (c['needs']['descent'])."""
    out = [] if start_at else ['THE DESCENT.']
    WD = W()['Parts']['DESCENT']
    paths.ground(c, True)
    for i, (name, skills) in enumerate(DESCENT[:3 if third else 2]):
        if i < start_at:
            continue
        rd = WD['Rounds'][i]
        if rd.get('Before'):
            out.append(rd['Before'])
        out.append(rd['Look'])
        skills = tuple(rd['Skills'])
        step_dc = need_dc(c, SHAFT_DC if i == 0 else DESCENT_DC)
        while True:                                                    # 0.10.0: more than once only where a Vaultshadow has them all forget it
            es = rounds.entries(c['crew'], skills)
            lo = min(range(len(es)), key=lambda k: es[k]['bonus']) if (dis and i == 0) else None
            if lo is not None:
                es[lo]['dis'] = True
            res = []
            c['dice'].round_of(sum(1 + abs(rules.net(0, e['dis'], e['bonus'])) for e in es))
            for e in es:
                rounds.ran(e['bonus'], e['name'], out)
                r = rules.check(c['dice'], e['bonus'], step_dc, dis=e['dis'], who=e['name'], skill=e['skill'], why=rd['Skills'].get(e['skill'], ''))
                res.append(r)
                out.append('[ROLL] %s, %s%s: d20 %d %+d = %d vs DC %d%s. %s' % (r['who'], r['skill'], rules.for_what(rd['Skills'].get(r['skill'])), r['d20'], r['bonus'], r['total'], r['dc'], rules.two(r), 'SUCCESS' if r['ok'] else 'FAILED'))
            if not rounds.after(c['dice'], es, res, step_dc, out):
                break
        band = band_of(rules.outcome_of(sum(r['successes'] for r in res), len(res)))
        missed = [r['who'] for r in res if not r['ok']]
        out.append(rd['Bands'][band.lower()].replace('{missed}', missed[0] if missed else 'One of you'))
        if band == 'HALF':
            for h in c['crew']:
                if h['name'] in missed:
                    _hit_die(h)
            out.append('(%s: a hit die each.)' % ' and '.join(missed))
        elif band == 'FEWER':                         # the crew chooses: two hit dice each, or 1 Strain each
            if all(h.get('hd', 0) >= 2 for h in c['crew']) and not c.get('auto_descent'):   # RIFT-24: the player's choice (c['auto_descent']: a sim's)
                start(c)['descent'] = {'third': third, 'dis': dis, 'next': i + 1, 'round': name}
                out.append(WD['FewerChoice']['prompt'])
                return out
            if all(h.get('hd', 0) >= 2 for h in c['crew']):
                for h in c['crew']:
                    _hit_die(h, 2)
                out.append(WD['FewerChoice']['dice'] + ' (Two hit dice each.)')
            else:
                out.append(WD['FewerChoice']['strain'] + ' (1 Strain each: not every one of you had two hit dice left.)')
                for h in c['crew']:
                    _strain(c, h, 1, name, out)
    return out + _descent_end(c)


def _descent_end(c):
    out = [W()['Parts']['DESCENT']['Camp']]
    c['at'] = 'the-underveil'                         # Gandor 19:02 (2): wake at the shaft's head, not the bar
    c['night_hd_kept'] = True                         # R15 addendum 4: the night at the engine gives back no hit dice
    return out


def descent_choose(c, pick):
    """RIFT-24: the crew's answer at a FEWER on the way down: 'dice' (two hit dice each) or 'strain' (1 Strain each); then the descent goes on."""
    n = start(c)
    d = n.pop('descent')
    WD = W()['Parts']['DESCENT']
    out = []
    if pick == 'dice':
        for h in c['crew']:
            _hit_die(h, 2)
        out.append(WD['FewerChoice']['dice'] + ' (Two hit dice each.)')
    else:
        out.append(WD['FewerChoice']['strain'] + ' (1 Strain each.)')
        for h in c['crew']:
            _strain(c, h, 1, d['round'], out)
    return out + descent(c, third=d['third'], dis=d['dis'], start_at=d['next'])


def _KEY_2(c, way, dc, out):
    n = start(c)
    band, said, missed = _round(c, 'KEY-2', dc, out, way=way)
    out.append(said)
    if way == 'B':
        flag(c, 'SIGNAL-TAKEN')
        out.append(line('KEY-2', 'signal_taken'))
        if band == 'HALF':
            for h in c['crew']:
                _hit_die(h)
            out.append('Every one of you spends a hit die getting the plate free.')
    if band == 'FEWER':
        flag(c, 'KEY-TORN')
        out.append(line('KEY-2', 'key_torn_%s' % way) or line('KEY-2', 'key_torn'))   # Shakespeare 19:15 (2): say what is missing, once
    ranks = KEY2_FIGHT[(way, band)]
    if (way, band) == ('B', 'FEWER') and _diff(c) == 'master':
        ranks = KEY2_FIGHT_MASTER_B_FEWER
    out.append('THE WARDENS WAKE.')
    out.append(line('KEY-2', 'wake'))
    out.append(line('KEY-2', 'construct_note'))     # Gandor 19:02 (4): no builder's note on screen
    r = _fight(c, ranks, 'a warden of Deep 43', out)
    if r['result'] == 'won':
        out.append(line('KEY-2', 'won'))
    else:                                             # Gandor 19:06 (9): the level is said at waking
        out.append(line('KEY-2', 'lost'))
        out.append(line('KEY-2', 'lost_wake') or '')   # Shakespeare 19:20 (Gandor 9): the waking line, then LEVEL 7 in place of the camp line
        got = level_up(c, 7)
        if got:
            out += ['LEVEL 7.'] + got[1:]
    P = W()['Parts']['KEY-2']
    out.append(P['Turn'].split('any band.', 1)[-1].strip())          # the words' note says 'say it plainly'; the line is what follows
    out += _city().shard_found(c, P['Shard'])                            # Gandor 10:45: one list, c['shards'], and the player sees the Set and Title
    if r['result'] == 'lost':                         # R15 s3: wake at the shaft's head two days later, with the key; every clock ticked twice
        c['day'] += 1
        city = _city()
        for k in c['data']['Clocks']:
            out += city.clock_move(c, k['Id'], +2, 'the crew lay two days in Deep 43')
    else:
        out += level_up(c, 7)
    c['at'] = 'the-underveil'                         # the shaft's head


def level_up(c, to):
    """R15 s3: LEVEL 7 at the camp after KEY-2 (Gandor's sheets, rules.resheet)."""
    if c['level'] >= to:
        return []
    c['level'] = to
    old = list(c['crew'])
    c['crew'][:] = rules.resheet(old, to)       # Gandor 19:02 (1): resheet RETURNS the new crew; the city's list is replaced in place
    return [line('KEY-2', 'level') or 'LEVEL %d.' % to] + [rules.gains(grow.bare(a), grow.bare(b)) for a, b in zip(old, c['crew'])]


def _VOICE_1(c, way, dc, out):
    band, said, missed = _round(c, 'VOICE-1', dc, out, way=way)
    out.append(said)
    if band == 'HALF' and way == 'A':
        out += _city().clock_move(c, 'the-splinter', +1, 'VOICE-1 at a cost')
    if band == 'FEWER':
        flag(c, 'VOICE-HALF')
        out.append(line('VOICE-1', 'voice_half'))
    if way == 'B':
        flag(c, 'VOICE-CARRIED')                     # R15 s4: the Splinter never ticks from this need


def _VOICE_2(c, way, dc, out):
    city = _city()
    if has(c, 'SIGNAL-TAKEN'):
        out.append(line('VOICE-2', 'signal_taken'))
    band, said, missed = _round(c, 'VOICE-2', dc, out, way=way)
    if way == 'B' and band == 'FEWER':
        band = 'HALF'                                 # R15 s5: held open, a FEWER counts as a HALF
        said = W()['Parts']['VOICE-2']['Bands']['half']
    out.append(said)
    if way == 'A':
        if band == 'HALF':
            out += city.clock_move(c, 'project-abyss', +1, 'VOICE-2 went out wide')
        if band == 'FEWER':
            flag(c, 'SIGNAL-BROKEN')
            out.append(line('VOICE-2', 'roof_minus'))
            out += city.move(c, 'Resistance', -1, 'their roof, their mast', board_job=False)
    else:
        out.append(line('VOICE-2', 'b_listen' if n_done(c, 'KEY') else 'b_listen_nokey'))   # Gandor 6 / Shakespeare 19:18
        out += city.move(c, 'GridCorp', -1, 'VOICE-2 held open', board_job=False)
        out += city.clock_move(c, 'project-abyss', +1, 'VOICE-2 held open')
        flag(c, 'SPIRE-ANSWERED')
    out += _city().shard_found(c, W()['Parts']['VOICE-2']['Shard'])


def _REASON_1(c, way, dc, out):
    n = start(c)
    if _city().has_thimble(c):
        out.append("In a pocket, the old man's brass thimble is warm.")
    band, said, missed = _round(c, 'REASON-1', dc, out, way=way)
    out.append(said)
    if way == 'B':                                    # R15 s6: the watch costs Strain: FULL none, HALF 1 to the lowest roller, FEWER 1 each
        if band == 'HALF':
            lo = min(c['crew'], key=lambda h: max(rules.skill_bonus(h, s) for s in W()['Parts']['REASON-1']['Check']['Skills']))
            out.append(line('REASON-1', 'b_strain', lowest=lo['name']))
            _strain(c, lo, 1, 'the watch', out)
        elif band == 'FEWER':
            for h in c['crew']:
                _strain(c, h, 1, 'the watch', out)
    if band == 'HALF':
        flag(c, 'REASON-HARD')
    if band == 'FEWER':
        out.append(line('REASON-1', 'fewer_day'))
        out += _city().move(c, 'Riftguard', -1, 'REASON-1 sent away', board_job=False)
        n['day']['REASON'] = c['day'] + 1             # one more day before REASON-2


def _REASON_2(c, way, dc, out):
    n = start(c)
    city = _city()
    if city.has_thimble(c):
        out.append("In a pocket, the old man's brass thimble is warm.")
    band, said, missed = _round(c, 'REASON-2', dc, out, way=way)
    if way != 'LOUD':                                 # Gandor 19:06 (8): the LOUD way closes nothing
        out.append(said)
    if way == 'B':
        out.append('Everyone who looked through gains 1 Strain.')   # Shakespeare 19:15 (3): say it on the page
        for h in c['crew']:
            _strain(c, h, 1, 'looking through', out)
        flag(c, 'SAW-THE-STAIR')
    if band == 'HALF':
        flag(c, 'WARDEN-ESCORT')
        out.append(line('REASON-2', 'warden_escort'))
    if band == 'FEWER':
        out += city.move(c, 'Riftguard', -1, 'REASON-2', board_job=False)
    flag(c, 'BRANNOCK-ANSWER=%s' % way)
    out.append(line('REASON-2', 'remembered'))
    out += _city().shard_found(c, W()['Parts']['REASON-2']['Shard'])
    if way == 'LOUD':                                 # R15 s7 (Gandor's reading; Shakespeare may overrule): the act ends tonight
        out += city.move(c, 'Riftguard', -3, 'went through', board_job=False)
        n['stage']['REASON'] = 2
        for need, f in (('KEY', 'KEY-TORN'), ('VOICE', 'VOICE-HALF'), ('VOICE', 'SIGNAL-BROKEN')):
            if n['stage'][need] < 2 and (need != 'VOICE' or f == 'VOICE-HALF' and n['stage'][need] == 0 or f == 'SIGNAL-BROKEN' and n['stage'][need] == 1):
                flag(c, f)
        out.append(line('REASON-2', 'loud'))
        if any(n['stage'][k] < 2 for k in ('KEY', 'VOICE')):
            out.append(line('REASON-2', 'loud_carried'))
        out += end_act(c)


def end_act(c):
    n = start(c)
    n['over'] = 'CS-A1'
    cs = W()['CS-A1']
    out = [] if n['flags'] and 'BRANNOCK-ANSWER=LOUD' in n['flags'] else [W()['Parts']['ACT']['all_three']]
    out += ['', 'CS-A1. %s' % cs['Title'].upper()] + ['  ' + l for l in cs['Lines']]
    out += W()['Parts']['ACT']['over']                               # 0.7.6 (Shakespeare): the game says where the story stops. RIFT-26 (Gandor 12:10): the flags go to the log, not the screen
    n['log'].append('act 1 over; flags carried: %s' % (', '.join(f for f in n['flags'] if f not in ('VOICE-GATE', 'REASON-GATE', 'REASON-HARD', 'VOICE-CARRIED')) or 'none'))
    c['act_over'] = True
    return out


def late(c, out):
    """R15 s0: each day past 16 before the third need is done: every clock ticks once more."""
    n = start(c)
    if n['over'] or c['day'] <= DEADLINE or done(c) == 3:
        return
    city = _city()
    out.append(W()['Parts']['ACT']['day_past_16'].replace('{day}', str(c['day'])))
    for k in c['data']['Clocks']:
        out += city.clock_move(c, k['Id'], +1, 'past day 16')


def on_new_day(c, out):
    late(c, out)


# ---------------------------------------------------------------------------- the bot
def bot_pick(c, style='careful'):
    """The bot's pick among the need buttons: KEY first, then VOICE, then REASON; the best FULL odds; never LOUD unless loud."""
    o = [x for x in options(c) if x['cmd']]
    if not o:
        return None
    if start(c).get('descent'):                                         # RIFT-24: the bot rests on the stair (the engine's old pick)
        return 'need DESCENT dice'
    order = {'KEY': 0, 'VOICE': 1, 'REASON': 2}

    def score(x):
        part, way = x['cmd'].split()[1:]
        loud = way == 'LOUD'
        return (order[part.split('-')[0]], (loud != (style == 'loud')), -(x['pct'] or 0))
    return min(o, key=score)['cmd']
