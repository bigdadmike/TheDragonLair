"""Night trouble, pressure and kill squads as real things (0.8.0, GEM-704). Until now the city only said they came.

Numbers: Gandor. The rows are his, measured in rules.Fight: R7 addenda 1 and 2 (level 6), R11 addendum 1 (levels 7 to 10). Before the
dice (R7 s1): street trouble opens with one round, to talk, lean or slip away: Full, no fight; Half, one foe fewer; Fewer, all of them.
Pressure can be paid off with 100 credits, which cools them a step; beating it cools nothing. A kill squad cannot be talked to or paid;
the runner's loose page runs from it, once. What they carried: 10 credits a foe. A lost fight costs two days, and
whoever sent it cools a step. In New Jerusalem a hunt is announced by a letter a day ahead (R4, A3).
His eight answers of 12-22 11:29: the round's DC by city, the Hollowback one foe two ranks above the old one, a lost fight's two days tick as any
two do, and no kill squad two nights running or the night before Karnak.
Words: Shakespeare, data/act2_words.json (12-22). The Ley-Guard pair of Notice 5 are two, and may be talked to: his lines for them have a round.

State: c['nights'], the things still to be met before the day can go on, first one first. While there is one, options(c) offers nothing else."""
from . import rules, rounds

ROUND_DC = {'elysium-drift': 14, 'new-jerusalem': 15, 'havnholm': 16}                                   # Gandor 12-22 11:29
PAY_OFF = 100
CARRIED = 10
WAYS = {'talk': ('Talk', ('Persuasion', 'Deception', 'Insight')), 'lean': ('Lean on them', ('Intimidation', 'Athletics', 'Deception')),
        'slip': ('Slip away', ('Stealth', 'Perception', 'Insight'))}                                        # R6's kinds Talk, Lean and Tail
WHO = {'the-blacklight-shipping-yards': 'a dock hand', 'the-underveil': 'a scavver', 'the-outer-districts': 'one of the breach-touched',
       'the-forgotten-plaza': 'a cutpurse', 'the-upper-spires': 'private watch'}                            # R7 s1, by district
SENT = {'Syndicate': 'a collector', 'GridCorp': 'contract security', 'Riftguard': 'a warden', 'Resistance': 'a masked cell hand', 'Zion': 'the Ley-Guard'}
PLAIN = {                                                            # the two or three things that need saying plainly, beside his lines
    'carried': '({n} credits, on the ground. Nobody comes back for them.)',
    'no_clock': 'The city did not wait.',
    'held': 'Nobody called in the night. The letter is still on the table, and it is still very good paper.',
    'paid': 'You count out {n} credits. They count it again, and go.',
    'ran': "The runner's loose page: one road, in pencil, and under it, \"if they are behind you.\" By noon nobody is.",
}


def W(*k):
    """Shakespeare's lines for the nights (12-22)."""
    from . import act2
    x = act2.words('act2_words')['Nights']
    for i in k:
        x = x[i]
    return x


def pair():
    from . import act2
    return act2.words('act2_words')['Notice']['the_pair']


def said(x, how):
    """The line for how it went: 'Full', 'Half', 'Fewer', 'won' or 'lost'."""
    if x.get('notice'):
        return pair()[how]
    if x['kind'] == 'kill':
        return W('kill squad, %s' % how)
    return W({'street': 'a shakedown', 'beast': 'a stray Hollowback', 'pressure': 'a pressure fight'}[x['kind']], how)


def _city():
    from . import city
    return city


def _diff(c):
    d = c.get('difficulty') or c.get('style') or 'thick'
    return d if d in rules.DIFFICULTY else 'thick'


def street_ranks(level):
    return [3] * 5 if level <= 6 else [8, 7, 7] if level >= 10 else [level - 2] * 3


def pressure_ranks(level):
    return [5, 5, 5] if level <= 6 else [level - 1, level - 2, level - 2]


def faction_kill(f):
    return W('kill squad, before', f)


def now(c):
    return (c.get('nights') or [None])[0]


def trouble(c, tr):
    """A shakedown or a Hollowback out of street_trouble(), to be met tonight."""
    beast = tr['what'] == 'a stray Hollowback'
    c.setdefault('nights', []).append({'kind': 'beast' if beast else 'street', 'what': tr['what'], 'at': tr['at'], 'when': 'night', 'faction': None,
                                       'ranks': [max(1, c['level'] // 2) + 2] if beast else street_ranks(c['level'])})


def held(c):
    """Gandor 12-22 11:29: no kill squad two nights running, and none the night before Karnak."""
    from . import act2
    before = act2.here(c) and not c.get('act2_over') and act2.start(c)['done'] in (3, 4)
    return before or c['day'] - c.get('kill_day', -9) <= 1


def hunt(c, ev, out):
    """Pressure or a kill squad out of hunt_roll(), this morning; in a city that writes letters, tomorrow."""
    kill = ev['kind'] == 'kill squad'
    if kill and held(c):
        return
    x = {'kind': 'kill' if kill else 'pressure', 'what': ev['what'], 'at': c['at'], 'when': 'dawn', 'faction': ev['faction'],
         'ranks': _city().kill_squad_ranks(c['level']) if kill else pressure_ranks(c['level'])}
    if c['data'].get('Heat'):
        c['letter'] = dict(x, due=c['day'] + 2)                         # it comes in the morning and says "tomorrow night"
        out.append(W('the_letter', 'line').format(faction=_city()._the(ev['faction'])))
    else:
        c.setdefault('nights', []).append(x)
        open_(c, out)


def letter_due(c, out):
    if c.get('letter') and c['letter']['due'] <= c['day']:
        if c['letter']['kind'] == 'kill' and held(c):
            if not c['letter'].get('late'):
                c['letter']['late'] = True
                out.append(PLAIN['held'])
            return
        x = c.pop('letter')
        x.pop('due')
        x.pop('late', None)
        x['at'] = c['at']
        c.setdefault('nights', []).append(x)
        open_(c, out)


def open_(c, out):
    """What is said when it starts. The trouble itself has been said by the night."""
    x = now(c)
    if x.get('notice'):
        out.append(pair()['at_the_door'])
    elif x['kind'] == 'pressure':
        out.append(W('a pressure fight', 'before'))
    elif x['kind'] == 'kill':
        out.append(faction_kill(x['faction']))


def _low(x):
    return _city()._the(x['faction']).replace('The ', 'the ')


def name(x):
    return 'the Hollowback' if x['kind'] == 'beast' else SENT.get(x['faction']) or WHO.get(x['at'], 'a stranger')


def dc(c):
    d = ROUND_DC.get(c['data']['Id'], 14) + rules.DIFFICULTY[_diff(c)]['dc']
    return min(17 if c.get('act', 1) == 1 else 19, d)                                                      # each act's own ceiling


def options(c):
    x = now(c)
    n = len(x['ranks']) - 1
    many = '%s%s, rank %s; you are level %d' % ('two Ley-Guard' if x.get('notice') else name(x), '' if not n or x.get('notice') else ' and %s more' % {1: 'one', 2: 'two', 3: 'three', 4: 'four'}.get(n, n), ', '.join(str(r) for r in x['ranks']), c['level'])
    o = []
    if x['kind'] in ('street', 'beast') or x.get('notice'):
        for w in (('talk', 'lean', 'slip') if x['kind'] == 'street' else ('talk', 'slip') if x.get('notice') else ('slip',)):
            od = rounds.odds(rounds.entries(c['crew'], WAYS[w][1]), dc(c))
            o.append({'cmd': 'night %s' % w, 'label': '%s (check round, DC %d)' % (WAYS[w][0], dc(c)), 'pct': od['Full'], 'odds': od})
    elif x['kind'] == 'pressure':
        o.append({'cmd': 'night pay', 'label': 'Pay %s %d credits, and they cool a step' % (_low(x), PAY_OFF), 'pct': None} if c['credits'] >= PAY_OFF else
                 {'cmd': None, 'label': 'Pay %s %d credits: you have %d' % (_low(x), PAY_OFF, c['credits']), 'pct': None})
    if x['kind'] == 'kill' and _city().has_thing(c, 'q46'):
        o.append({'cmd': 'night run', 'label': "Run, by the runner's loose page (one use)", 'pct': None})
    o.append({'cmd': 'night fight', 'label': 'Fight (%s)' % many, 'pct': None})
    return o


def fight(c, ranks, name, out):
    """One fight by the crew's own sheets, as the story's fights are run. Returns 'won' or 'lost'."""
    f = rules.Fight(c['crew'], [rules.foe(r, name, _diff(c)) for r in ranks], dice=c['dice'])
    r = f.run()
    rules.after_fight(c['crew'])
    out.append('THE FIGHT: %s (rank %s). %s in %d round%s%s.' % (name, ', '.join(str(x) for x in ranks), 'WON' if r['result'] == 'won' else 'LOST',
                                                               r['rounds'], '' if r['rounds'] == 1 else 's', (', %d of you went down' % r['downs']) if r['downs'] else ', nobody went down'))
    return r['result']


# ---------------------------------------------------------------------------- the act's great fights: told round by round, with one choice in the middle
def _foes(c, ranks, names):
    return [rules.foe(r, n, _diff(c)) for r, n in zip(ranks, names)]


def _tell(f, frm, words, out):
    """The rounds since frm, one after another, from the fight's own log."""
    while not f.over and f.rnd < frm + 2:
        n, m = len(f.log), f.rnd
        f.round()
        out.append('Round %d.' % (m + 1))
        got = [x for x in f.log[n:] if x != 'COVER DONE']
        out.append(' '.join(x[0].upper() + x[1:] + '.' for x in got) if got else 'Nobody gets through to anybody.')
        if 'COVER DONE' in f.log[n:]:
            out.append(words['cover_done'].format(name=f.covered))


def standing(c, foes):
    """Every hero's hit points, and what still stands."""
    crew = ', '.join('%s %d of %d' % (h['name'], h['hp'], h['hp_max']) if h['hp'] > 0 else '%s is down' % h['name'] for h in c['crew'])
    return 'You: %s. Still standing: %s.' % (crew, ', '.join('%s (%d of %d)' % (f['n'], f['hp'], f['hp_max']) for f in foes if f['hp'] > 0))


def worst(c):
    """The hero worst hurt of those still up."""
    up = [h for h in c['crew'] if h['hp'] > 0]
    return min(up, key=lambda h: h['hp'] / float(h['hp_max'])) if up else None


def great(c, ranks, names, title, where, then, out):
    """Two rounds, and then the crew is asked, once. Returns 'won' or 'lost' when it is over by then, or None: c['great'] waits."""
    from . import act2
    W_ = act2.T('ByHand', 'fight')
    f = rules.Fight(c['crew'], _foes(c, ranks, names), dice=c['dice'])
    _tell(f, 0, W_['karnak'], out)
    x = {'where': where, 'then': then, 'title': title, 'ranks': list(ranks), 'foes': f.foes, 'rnd': f.rnd, 'downs': f.downs}
    if f.over:
        return _end(c, f, x, out)
    c['great'] = x
    out += [W_[where]['it_stops'], standing(c, f.foes)]
    return None


def stands(c):
    """The three buttons. The tips are the same in both places."""
    from . import act2
    x = c['great']
    W_, tips = act2.T('ByHand', 'fight', x['where']), act2.T('ByHand', 'fight', 'karnak')
    h, alone = worst(c), sum(1 for p in c['crew'] if p['hp'] > 0) < 2
    o = []
    for way in ('press', 'hold', 'cover'):
        no = way == 'cover' and alone
        o.append({'cmd': None if no else 'act2 stand %s' % way, 'pct': None,
                  'label': tips['cover_alone'] if no else '%s (%s)' % (W_[way]['button'].format(name=h['name']), tips[way]['tip'].format(name=h['name']).rstrip('.'))})
    return o


def stand(c, way, out):
    """The answer holds to the end of the fight (Gandor). Returns (what comes after it, 'won' or 'lost')."""
    from . import act2
    x, who = c.pop('great'), worst(c)['name']
    W_ = act2.T('ByHand', 'fight', x['where'])
    out.append(W_[way]['said'].format(name=who))
    f = rules.Fight(c['crew'], x['foes'], dice=c['dice'])
    f.rnd, f.downs, f.stand, f.covered = x['rnd'], x['downs'], way, who
    while not f.over:
        _tell(f, f.rnd, act2.T('ByHand', 'fight', 'karnak'), out)
    return x['then'], _end(c, f, x, out)


def _end(c, f, x, out):
    rules.after_fight(c['crew'])
    out.append('THE FIGHT: %s (rank %s). %s in %d round%s%s.' % (x['title'], ', '.join(str(r) for r in x['ranks']), 'WON' if f.over == 'won' else 'LOST',
                                                               f.rnd, '' if f.rnd == 1 else 's', (', %d of you went down' % f.downs) if f.downs else ', nobody went down'))
    return f.over


def cool(c, f, out):
    """A faction's anger cools one step, and no further than Neutral."""
    if f and c['standing'].get(f, 0) < 0:
        c['standing'][f] += 1
        c['last_loss'][f] = c['day']
        _city()._note(c, 'COOL %s = %d' % (f[:4], c['standing'][f]))
        out.append('%s cool a step: %d, %s.' % (_city()._the(f), c['standing'][f], _city().band(c['standing'][f])))


def lost(c, out, days, short=False):
    """Two days on. The clocks tick on those days as on any two, and not again for the loss (Gandor 12-22 11:29)."""
    from . import act2, needs
    city = _city()
    line = W('after_a_lost_fight')
    n = len(out)
    for _ in range(days):
        c['day'] += 1
        city._clocks_alone(c, out)
        (act2 if act2.here(c) else needs).late(c, out)
    moved = len(out) > n
    head, tail = line.split('. ', 1)
    out.insert(n, (('' if short else head + '. ') + (tail if moved else PLAIN['no_clock'])).strip())        # the night's own line has said the two days


def act(c, cmd, out):
    """The choice, and then the rest of the night or the morning."""
    city = _city()
    x = now(c)
    way = cmd.split()[1]
    ranks, meet = list(x['ranks']), way == 'fight'
    if way in WAYS:
        band, _, _, _ = rounds.roll(c['dice'], rounds.entries(c['crew'], WAYS[way][1]), dc(c), out, why='if it goes wrong: a fight')
        out.append(said(x, band.capitalize()))
        if band != 'FULL':
            meet = True
            if band == 'HALF':
                ranks = [max(1, ranks[0] - 1)] if x['kind'] == 'beast' else ranks[:-1]
    elif way == 'pay':
        c['credits'] -= PAY_OFF
        out.append(PLAIN['paid'].format(n=PAY_OFF))
        cool(c, x['faction'], out)
    elif way == 'run':
        city.use_thing(c, 'q46')
        out.append(PLAIN['ran'])
    if x['kind'] == 'kill':
        c['kill_day'] = c['day']
    c['nights'].pop(0)
    beaten = False
    if meet:
        beaten = fight(c, ranks, name(x), out) == 'lost'
        out.append(said(x, 'lost' if beaten else 'won'))
        if beaten:
            c['nights'] = []
            lost(c, out, 1 if x['when'] == 'night' else 2, short=True)
            cool(c, x['faction'], out)
        elif x['kind'] not in ('beast', 'kill') and not x.get('notice'):
            got = CARRIED * len(ranks)
            c['credits'] += got
            out.append(PLAIN['carried'].format(n=got))
    city._note(c, 'NIGHT %s %s%s' % (x['kind'], way, ' LOST' if beaten else ''))
    if x.get('notice'):                                            # the Ley-Guard have called: the city looks away again
        c['notice'] = min(c.get('notice', 0), 3)
        c['notice_day'] = c['day']
        out.append(pair()['after'])
        if 'sergeant-kenan' in c['met']:
            city.remember(c, 'sergeant-kenan', city.L(c, 'Remember', 'sergeant-kenan')['after the pair at the door'])
    if now(c):
        return open_(c, out)
    if x['when'] == 'night':
        city._dawn(c, out)
    elif beaten:
        c['part'] = 1
        city.rest(c)
        out.append('-- Day %d --' % c['day'])


def bot_pick(c, style='careful'):
    """careful: the best odds of no fight, or the money; loud: the fight."""
    o = {x['cmd']: x for x in options(c) if x['cmd']}
    if style == 'loud':
        return 'night fight'
    for k in ('night run', 'night pay'):
        if k in o:
            return k
    r = [k for k in o if o[k]['pct'] is not None]
    return max(r, key=lambda k: o[k]['pct']) if r else 'night fight'
