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
import json
import os
import re

from . import blows, paths, rules, rounds, tally

ROUND_DC = {'elysium-drift': 14, 'new-jerusalem': 15, 'havnholm': 16}                                   # Gandor 12-22 11:29
PAY_OFF = 100
CARRIED = 10
WAYS = {'talk': ('Talk', {'Persuasion': 'be good company', 'Deception': 'be somebody they had better not stop', 'Insight': 'find out what they would rather be doing'}),
        'lean': ('Lean on them', {'Intimidation': 'stand a little nearer than is polite', 'Athletics': 'pick one of them up, and put him down', 'Deception': 'let fall a name that they know'}),
        'slip': ('Slip away', {'Stealth': 'be gone while they look at each other', 'Perception': 'see the way round before they do', 'Insight': 'know when they will blink'})}
STILL = {'beast': {'Stealth': 'be as still as the wall', 'Perception': 'hear where it is, and where it is not', 'Insight': 'know what it is looking for'},       # 0.9.6: what each does there
         'ice': {'Stealth': 'lie as flat as the ice', 'Perception': 'count the runners by ear', 'Insight': 'tell which of the sledges is looking'}}                                                            # R6's kinds Talk, Lean and Tail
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


def skills(x, way):
    """What the four roll for a way out of it, and what each skill does there."""
    return STILL.get(x['kind'], WAYS[way][1])


def pair():
    from . import act2
    return act2.words('act2_words')['Notice']['the_pair']


_MORE = {}


def more(kind, n):
    """0.9.6 (by hand): the same two men asked for the same toll on the same stair three nights in a week. The first of a kind is Shakespeare's, and then
    these come in turn (data/nights_more.json). None for the first, and again when they have all been."""
    if not _MORE:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'nights_more.json'), encoding='utf-8') as h:
            _MORE.update(json.load(h))
    W = _MORE.get(kind) or []
    k = (n or 0) % (len(W) + 1)
    return W[k - 1] if k else None


def before(tr):
    """What a night's trouble starts with, where it is not the first of its kind."""
    w = more(tr['what'], tr.get('n'))
    return (w if isinstance(w, str) else w['before']).format(lost=tr.get('lost', 0)) if w else None


KIND = {'street': 'a shakedown', 'beast': 'a stray Hollowback', 'pressure': 'a pressure fight'}


def said(x, how):
    """The line for how it went: 'Full', 'Half', 'Fewer', 'won' or 'lost'."""
    if x.get('notice'):
        return pair()[how]
    if x['kind'] == 'kill':
        return more('kill squad, %s' % how, x.get('n')) or W('kill squad, %s' % how)
    if x['kind'] == 'ice':                                               # 0.9.0: the ice-road hunters
        from . import act3
        return act3.T('Ice', how)
    return (more(KIND[x['kind']], x.get('n')) or W(KIND[x['kind']]))[how]


def _city():
    from . import city
    return city


def _diff(c):
    d = c.get('difficulty') or c.get('style') or 'thick'
    return d if d in rules.DIFFICULTY else 'thick'


def street_ranks(level):
    """Gandor 12-23 10:47: the city being the city, somebody down in 5 to 8 of 100. 0.10.3: 6.6, 7.1, 6.6, 4.8, 6.8 at levels 6 to 10 (was 1 to 2)."""
    return [3] * 5 if level < 6 else {6: [4, 4, 3, 3, 3], 7: [6, 6, 6], 8: [8, 7, 7], 9: [9, 8, 8]}.get(level, [10, 9, 9])


def pressure_ranks(level):
    """Gandor 12-23 10:47: somebody leaning on you should bite, 10 to 12 in 100. 0.10.3: 11.9, 12.3, 10.0, 10.3, 11.2 at levels 6 to 10 (was 2 to 5)."""
    return [5, 5, 5] if level < 6 else {6: [6, 6, 5], 7: [7, 7, 7], 8: [8, 8, 7], 9: [9, 9, 9]}.get(level, [10, 10, 9])


def faction_kill(f):
    return W('kill squad, before', f)


def now(c):
    return (c.get('nights') or [None])[0]


def trouble(c, tr):
    """A shakedown or a Hollowback out of street_trouble(), to be met tonight."""
    beast = tr['what'] == 'a stray Hollowback'
    c.setdefault('nights', []).append({'kind': 'beast' if beast else 'street', 'what': tr['what'], 'at': tr['at'], 'when': 'night', 'faction': None, 'n': tr.get('n', 0),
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
    x = {'kind': 'kill' if kill else 'pressure', 'n': sum(1 for h in c['hunts'] if h['kind'] == ev['kind']) - 1, 'what': ev['what'], 'at': c['at'], 'when': 'dawn', 'faction': ev['faction'],
         'ranks': _city().kill_squad_ranks(c['level']) if kill else pressure_ranks(c['level'])}
    if c['data'].get('Heat') == 'Notice':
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
        out.append((more('a pressure fight', x.get('n')) or W('a pressure fight'))['before'])
    elif x['kind'] == 'kill':
        out.append(faction_kill(x['faction']))


def _low(x):
    return _city()._the(x['faction']).replace('The ', 'the ')


def name(x):
    return 'the Hollowback' if x['kind'] == 'beast' else 'the first of three sledges' if x['kind'] == 'ice' else SENT.get(x['faction']) or WHO.get(x['at'], 'a stranger')


def dc(c):
    if (now(c) or {}).get('kind') == 'ice':
        from . import act3
        return act3.dc(c, ROUND_DC['havnholm'])
    d = ROUND_DC.get(c['data']['Id'], 14) + rules.DIFFICULTY[_diff(c)]['dc']
    return min({1: 17, 2: 19}.get(c.get('act', 1), 20), d)                                                      # each act's own ceiling


NUM = {2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six'}


def against(who, ranks):
    """0.9.6 (by hand): "THE FIGHT: a scavver (rank 5, 5, 5)", and there were three of them."""
    n = NUM.get(len(ranks))
    if who.startswith('the first of three '):
        return who[13:]
    if not n or 'dust' in who:
        return who
    if who in CALLED:
        return '%s, and %s friend%s' % (who, {2: 'a', 3: 'two', 4: 'three'}.get(len(ranks), 'some'), '' if len(ranks) == 2 else 's')
    if who.startswith('one of ') or who == 'private watch':
        return '%s of %s' % (n, 'the private watch' if who == 'private watch' else who[7:])
    if who.startswith(('a ', 'an ')):
        a, of, b = who.split(' ', 1)[1].partition(' of ')
        return '%s %s%s%s' % (n, a[:-3] + 'men' if a.endswith('man') else a + 's', of, b)
    return '%s of %s' % (n, who) if who.startswith('the ') and 'the one' not in who else '%s of %s' % (n, 'their ' + who) if who == 'contract security' else who


def down_names(f):
    """Who has gone down so far. A great fight is a new Fight after every answer, and brings the names of those before it."""
    return list(getattr(f, 'fell', [])) + [x[:-len(' is down')] for x in f.log if x.endswith(' is down')]


def fell(f):
    """Who went down, by name, where the fight was one piece; else how many."""
    names = down_names(f)
    if not f.downs:
        return ', nobody went down'
    if len(names) != f.downs:
        return ', %d of you went down' % f.downs
    names = list(dict.fromkeys(names))
    return ', %s went down' % (names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1])


def heavy(c, x):
    """A kill squad is what the ground it stands on makes of it (city.squad_there). Everybody else is who they were."""
    return dict(x, ranks=_city().squad_there(c, x['ranks'], x['at'])) if x and x['kind'] == 'kill' else x


def options(c):
    x = heavy(c, now(c))
    if x.get('mid'):
        return stands(c, x['mid'])
    n = len(x['ranks']) - 1
    many = '%s%s, rank %s; you are level %d' % ('two Ley-Guard' if x.get('notice') else against(name(x), x['ranks']) if x['kind'] == 'ice' else name(x), '' if not n or x.get('notice') or x['kind'] == 'ice' else ' and %s more' % {1: 'one', 2: 'two', 3: 'three', 4: 'four'}.get(n, n), ', '.join(str(r) for r in x['ranks']), c['level'])
    if x['kind'] == 'street' and n > 1:                          # 0.9.1: the night says two of them, and the button said three or five
        many = '%s and %s behind them, rank %s; you are level %d' % ((more('a shakedown', x.get('n')) or {'who': 'the two on the stair'})['who'], {2: 'one more', 3: 'two more', 4: 'three more'}[n], ', '.join(str(r) for r in x['ranks']), c['level'])
    o = []
    if x['kind'] == 'ice':
        od = rounds.odds(rounds.entries(c['crew'], skills(x, 'slip')), dc(c))
        o.append({'cmd': 'night slip', 'label': 'Lie flat on the ice and let them go by (check round, DC %d)' % dc(c), 'pct': od['Full'], 'odds': od})
    if x['kind'] in ('street', 'beast') or x.get('notice'):
        for w in (('talk', 'lean', 'slip') if x['kind'] == 'street' else ('talk', 'slip') if x.get('notice') else ('slip',)):
            od = rounds.odds(rounds.entries(c['crew'], skills(x, w)), dc(c))
            o.append({'cmd': 'night %s' % w, 'label': '%s (check round, DC %d)' % (WAYS[w][0], dc(c)), 'pct': od['Full'], 'odds': od})
    elif x['kind'] == 'pressure':
        o.append({'cmd': 'night pay', 'label': 'Pay %s %d credits, and they cool a step' % (_low(x), PAY_OFF), 'pct': None} if c['credits'] >= PAY_OFF else
                 {'cmd': None, 'label': 'Pay %s %d credits: you have %d' % (_low(x), PAY_OFF, c['credits']), 'pct': None})
    if x['kind'] == 'kill' and _city().has_thing(c, 'q46'):
        o.append({'cmd': 'night run', 'label': "Run, by the runner's loose page (one use)", 'pct': None})
    o += paths.ways(c)                                            # 0.10.0
    hz = _city().breach_in(c, x['at'])                            # 0.9.5: and what the ground there will do
    o.append({'cmd': 'night fight', 'label': 'Fight (%s%s)' % (many, '; the breach breaks in %s' % _city().OFTEN[hz[0]] if hz else ''), 'pct': None})
    return o


def deeds(f):
    """0.9.5 (by hand): a street fight was one line, and nobody could tell what anybody in it had done. One more, from the fight's own log."""
    who = [h['name'] for h in f.crew]
    dealt, saved, fire, back = {}, {}, {}, {}

    def add(d, k, n):
        d[k] = d.get(k, 0) + n
    for x in f.log:
        n = next((w for w in who if x.startswith(w)), None)
        m = re.search(r' hits (.+) for (\d+)(?: \(Uncanny Dodge: half of (\d+)\))?$', x) or re.search(r": (.+) takes (\d+)()$", x)
        if n and m:
            add(dealt, n, int(m.group(2)))
        elif m and m.group(3):
            add(saved, m.group(1), int(m.group(3)) - int(m.group(2)))
        elif n and 'runs Firewall' in x:
            add(fire, n, 1)
        elif n and re.search(r'(\d+) back$', x):
            add(back, n, int(re.search(r'(\d+) back$', x).group(1)))
    o = []
    if dealt:
        best = max(dealt, key=dealt.get)
        o.append('%s dealt the most damage, %d.' % (best, dealt[best]))
    o += ['%s saw it coming, and took %d less.' % x for x in saved.items()]
    o += ["%s's Firewall turned %s." % (n, {1: 'one blow', 2: 'two blows', 3: 'three blows'}.get(k, '%d blows' % k)) for n, k in fire.items()]
    o += ['%s put %d back into people.' % x for x in back.items()]
    return [' '.join(o)] if o else []


# ---- a fight that stops once and goes on (0.10.2: Gandor 12-23 10:02, "a street fight may stop once and ask")
KEPT = ('rnd', 'downs', 'fielded', 'breaches', 'burned', 'wary', 'tallied', 'missed_switch', 'hazard', 'log')


def keep(f):
    """What a fight remembers, for the save: the crew carries its own part."""
    x = {k: getattr(f, k) for k in KEPT if getattr(f, k, None)}
    x['foes'] = f.foes
    return x


def go_on(c, x, **stand):
    """The same fight again, from what keep() wrote down. 0.10.2: the field that stands, the box of grenades and who has been surprised once all came back
    new after the question; the great fights had that too."""
    f = rules.Fight(c['crew'], x['foes'], dice=c['dice'], hazard=tuple(x['hazard']) if x.get('hazard') else None, difficulty=_diff(c), bag=c.setdefault('bag', {}), day=c['day'])
    for k in KEPT:
        if k in x and k != 'hazard':
            setattr(f, k, list(x[k]) if k in ('wary', 'log') else x[k])
    for k, v in stand.items():
        setattr(f, k, v)
    return f


# 0.10.4 (Gandor, 12-23 11:34: "The Rivals Collide stops once and asks: yes, like the street"): the words are in `data/nights_more.json`, "rivals_fight"
ASKS = ('street', 'pressure', 'kill', 'ice')                          # who stops for a breath after two rounds; the Hollowback does not


def street(c, x, ranks, out):
    """A fight in the street: two rounds, then the three buttons, once, if there is a choice left. Returns 'won' or 'lost', or None while it waits."""
    f = rules.Fight(c['crew'], [rules.foe(r, name(x), _diff(c)) for r in ranks], dice=c['dice'], hazard=_city().breach_in(c, x['at']), difficulty=_diff(c), bag=c.setdefault('bag', {}), day=c['day'])
    for i, foe in enumerate(f.foes):
        foe['n'] = one_of(name(x), i)
    _tell(c, f, 0, fight_words(where(x)), out)
    mid = dict(keep(f), where=where(x), ranks=list(ranks))
    if not f.over and sum(1 for o in stands(c, mid) if o['cmd']) > 1:
        c['nights'][0]['mid'] = mid
        out += [breath(x), standing(c, f.foes)]
        return None
    return _street_end(c, x, f, ranks, out)


SHORT = {'contract security': 'guard', 'private watch': 'watchman', 'a masked cell hand': 'masked hand'}


# 0.10.4 (by hand): "The third of them takes 4 from Oriel's grenade. The second of them..." There are three, and one is loud
CALLED = {'the one who lost the argument': ('the loud one', 'the quiet one', 'the one by the door', 'the one with the hat')}
OF = {'the cell': 'the %s of the cell', 'the one who lost the argument': 'the %s of them', 'the Ley-Guard': 'the %s Ley-Guard', 'the dust on the stair': 'the %s shape in the dust',
      'the other bidders': 'the %s bidder', 'a warden of Deep 43': 'the %s warden'}


def one_of(who, i):
    """Three of a kind have to be told apart when the rounds are told: the first dock hand, the second, the third."""
    n = ('first', 'second', 'third', 'fourth', 'fifth', 'sixth')[i]
    if who in CALLED and i < len(CALLED[who]):
        return CALLED[who][i]
    if who in OF:                                                   # 0.10.3: the story's fights are told as well
        return OF[who] % n
    if who.endswith('guards at the chair'):
        return 'the %s guard' % n
    if who.endswith('sledges'):                                     # 0.10.3: on the ice road
        return 'the %s sledge' % n
    if who.startswith('one of ') or who == 'a stranger':
        return 'the %s of %s' % (n, who[7:] if who != 'a stranger' else 'them')
    for a in ('a ', 'an ', 'the '):
        if who.startswith(a) and who not in SHORT:
            who = who[len(a):]
    return 'the %s %s' % (n, SHORT.get(who, who))


def where(x):
    """Whose words a night's fight has: there is no street on the ice."""
    return 'ice' if x['kind'] == 'ice' else 'street'


def breath(x):
    w = more('breath, ' + x['kind'], (x.get('n') or 0) + 1)
    return w or fight_words(where(x))['it_stops']


def _street_end(c, x, f, ranks, out):
    while not f.over:
        f.round()
    tally.fought(c, f)
    rules.after_fight(c['crew'])
    out.append('THE FIGHT: %s (rank %s). %s in %d round%s%s.' % (against(name(x), ranks), ', '.join(str(r) for r in ranks), 'WON' if f.over == 'won' else 'LOST',
                                                               f.rnd, '' if f.rnd == 1 else 's', fell(f)) + _city().breach_said(f))
    out += deeds(f)
    return f.over


def street_on(c, x, way, out):
    """The answer holds to the end of the fight. Returns 'won' or 'lost'."""
    mid = c['nights'][0].pop('mid')
    who = worst(c)['name']
    words = fight_words(where(x))
    out.append(words[way]['said'].format(name=who))
    f = go_on(c, mid, stand=way, covered=who)
    while not f.over:
        _tell(c, f, f.rnd, words, out)
    return _street_end(c, x, f, mid['ranks'], out)


def tell_all(c, f, name, out):
    """0.10.3 (by hand): "THE FIGHT: the one who lost the argument. WON in 7 rounds" was the whole of the last fight before the climb. Every round is told, by the same dice."""
    if len(f.foes) > 1 and len({x['n'] for x in f.foes}) == 1:
        for i, x in enumerate(f.foes):
            x['n'] = one_of(name, i)
    while not f.over:
        _tell(c, f, f.rnd, None, out)


def fight(c, ranks, name, out, at=None):
    """One fight by the crew's own sheets, as the story's fights are run. Returns 'won' or 'lost'. at: the street it is in, where the breach can break in."""
    f = rules.Fight(c['crew'], [rules.foe(r, name, _diff(c)) for r in ranks], dice=c['dice'], hazard=_city().breach_in(c, at) if at else None, difficulty=_diff(c), bag=c.setdefault('bag', {}), day=c['day'])
    tell_all(c, f, name, out)
    r = f.run()
    rules.after_fight(c['crew'])
    out.append('THE FIGHT: %s (rank %s). %s in %d round%s%s.' % (against(name, ranks), ', '.join(str(x) for x in ranks), 'WON' if r['result'] == 'won' else 'LOST',
                                                               r['rounds'], '' if r['rounds'] == 1 else 's', fell(f)) + _city().breach_said(f))
    out += deeds(f)
    return r['result']


# ---------------------------------------------------------------------------- the act's great fights: told round by round, with one choice in the middle
def _foes(c, ranks, names):
    return [rules.foe(r, n, _diff(c)) for r, n in zip(ranks, names)]


def _tell(c, f, frm, words, out, rounds_=2):
    """The rounds since frm, one after another, from the fight's own log."""
    while not f.over and f.rnd < frm + rounds_:
        n, m, before = len(f.log), f.rnd, {x['n']: x['hp'] for x in f.foes}
        f.round()
        out.append('Round %d.' % (m + 1))
        got = [x.replace('the hazard: ', 'the breach: ') for x in f.log[n:] if x != 'COVER DONE' and not x.endswith(' takes 0')]      # 0.10.2 (by hand)
        out += blows.told(f.crew, f.foes, before, got, lambda k: _city()._turn(c, k))                       # 0.10.3
        if 'COVER DONE' in f.log[n:]:
            out.append(words['cover_done'].format(name=f.covered))
    tally.fought(c, f)


def standing(c, foes):
    """Every hero's hit points, and what still stands."""
    crew = ', '.join('%s %d of %d' % (h['name'], h['hp'], h['hp_max']) if h['hp'] > 0 else '%s is down' % h['name'] for h in c['crew'])
    return 'You: %s. Still standing: %s.' % (crew, ', '.join('%s (%d of %d)' % (f['n'], f['hp'], f['hp_max']) for f in foes if f['hp'] > 0))


def worst(c):
    """The hero worst hurt of those still up."""
    up = [h for h in c['crew'] if h['hp'] > 0]
    return min(up, key=lambda h: h['hp'] / float(h['hp_max'])) if up else None


def fight_words(where):
    from . import act2, act3
    if where in ('street', 'ice', 'rivals'):
        more('', 0)
        return dict(_MORE['%s_fight' % where], cover_done=act2.T('ByHand', 'fight', 'karnak')['cover_done'])
    return act3.W('A3-7')['Question'] if where == 'north' else act2.T('ByHand', 'fight', where)


def great(c, ranks, names, title, where, then, out, part=1.0, it_stops=''):
    """Two rounds, and then the crew is asked, once. Returns 'won' or 'lost' when it is over by then, or None: c['great'] waits."""
    foes = _foes(c, ranks, names)
    for x in foes:                                                  # 0.9.0: what they have left of it, the morning after
        x['hp'] = max(1, int(x['hp'] * part))
    f = rules.Fight(c['crew'], foes, dice=c['dice'], difficulty=_diff(c), bag=c.setdefault('bag', {}), day=c['day'])
    _tell(c, f, 0, fight_words('karnak'), out)
    x = {'where': where, 'then': then, 'title': title, 'ranks': list(ranks)}
    x.update(keep(f))
    if where != 'rivals':                                           # 0.10.4: the rivals' fight is one piece, as a street fight is, and says at its end who did what
        x['fell'] = down_names(f)
        x.pop('log', None), x.pop('tallied', None)                   # told already; who fell is by name
    if f.over:
        return _end(c, f, x, out)
    c['great'] = x
    out += [it_stops or fight_words(where)['it_stops'], standing(c, f.foes)]
    return None


def stands(c, x=None):
    """The three buttons. The tips are the same everywhere. x: a street fight that waits; else the act's great one."""
    from . import act2
    cmd = 'night' if x else 'act2 stand'
    x = x or c['great']
    W_, tips = fight_words(x['where']), act2.T('ByHand', 'fight', 'karnak')
    h, alone = worst(c), sum(1 for p in c['crew'] if p['hp'] > 0) < 2
    o = []
    for way in ('press', 'hold', 'cover'):
        whole = way == 'cover' and not alone and h['hp'] >= h['hp_max']       # nobody is hurt: there is nobody to cover (NetRunner, 0.8.2)
        one = way == 'hold' and sum(1 for f in x['foes'] if f['hp'] > 0) < 2   # 0.9.2 (Dexter and Duet both pressed it): one of them left, and only one can reach you anyway
        no = one or way == 'cover' and (alone or whole)
        o.append({'cmd': None if no else '%s %s' % (cmd, way), 'pct': None,
                  'label': tips['hold_one' if one else 'cover_whole' if whole else 'cover_alone'] if no else '%s (%s)' % (W_[way]['button'].format(name=h['name']), tips[way]['tip'].format(name=h['name']).rstrip('.'))})
    return o


def stand(c, way, out):
    """The answer holds to the end of the fight (Gandor). Returns (what comes after it, 'won' or 'lost').
    0.9.2 (Dexter, twice, and by hand): the last fight of Part One is asked again after every round, and is not over yet when the second is None."""
    from . import act2, act3
    x, who = c.pop('great'), worst(c)['name']
    W_ = fight_words(x['where'])
    each = x['where'] == 'north'
    x['stood'] = x.get('stood', 0) + 1
    if each and way in x.get('ways', []):                             # 0.9.3 (by hand): the same line, word for word, round after round
        again = act3.S('Guard', way)
        out.append(again[(x['ways'].count(way) - 1) % len(again)].format(name=who))
    elif x.get('way') != (way, who):
        out.append(W_[way]['said'].format(name=who))
    x.setdefault('ways', []).append(way)
    f = go_on(c, x, stand=way, covered=who, fell=x.get('fell', []))
    while not f.over:
        _tell(c, f, f.rnd, act2.T('ByHand', 'fight', 'karnak'), out, 1 if each else 2)
        if each and not f.over:
            x.update(keep(f), fell=down_names(f), way=(way, who))
            x.pop('log', None), x.pop('tallied', None)
            c['great'] = x
            out.append(standing(c, f.foes))
            return x['then'], None
    return x['then'], _end(c, f, x, out)


def _end(c, f, x, out):
    rules.after_fight(c['crew'])
    out.append('THE FIGHT: %s (rank %s). %s in %d round%s%s.' % (x['title'], ', '.join(str(r) for r in x['ranks']), 'WON' if f.over == 'won' else 'LOST',
                                                               f.rnd, '' if f.rnd == 1 else 's', fell(f)))
    out += deeds(f) if x['where'] == 'rivals' else []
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
    from . import act2, act3, needs
    city = _city()
    line = W('after_a_lost_fight')
    n = len(out)
    for _ in range(days):
        c['day'] += 1
        city._clocks_alone(c, out)
        (act2 if act2.here(c) else act3 if act3.here(c) else needs).late(c, out)
    moved = len(out) > n
    head, tail = line.split('. ', 1)
    out.insert(n, (('' if short else head + '. ') + (tail if moved else PLAIN['no_clock'])).strip())        # the night's own line has said the two days


def act(c, cmd, out):
    """The choice, and then the rest of the night or the morning."""
    city = _city()
    x = heavy(c, now(c))
    way = cmd.split()[1]
    ranks, meet, res = list(x['ranks']), way == 'fight', None
    if way in ('press', 'hold', 'cover'):                         # 0.10.2: the answer in the middle of it
        ranks, meet = x['mid']['ranks'], True
        res = street_on(c, x, way, out)
    elif way in WAYS:
        band, _, _, _ = rounds.roll(c['dice'], rounds.entries(c['crew'], skills(x, way)), dc(c), out, why='if it goes wrong: a fight')
        lines = (more('ways', None) or _MORE['ways']).get(way, {}).get(band.capitalize()) if x['kind'] == 'street' and not x.get('notice') else None
        out.append(lines[(x.get('n') or 0) % len(lines)] if lines else said(x, band.capitalize()))      # 0.9.6 (by hand): they slipped away, and "You talk about the weather"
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
    elif way in ('door', 'way'):
        out.append(paths.gone(c, way))
    elif way == 'burn':                                           # 0.10.0: said before the fight, and then it is one
        paths.lets_go(c, out)
        meet = True
    if meet and not res:
        res = street(c, x, ranks, out) if x['kind'] in ASKS and not x.get('notice') else fight(c, ranks, name(x), out, x['at'])
        if res is None:
            return
    if x['kind'] == 'kill':
        c['kill_day'] = c['day']
    c['nights'].pop(0)
    beaten = False
    if meet:
        beaten = res == 'lost'
        out.append(said(x, 'lost' if beaten else 'won'))
        if beaten and x['kind'] == 'ice':                           # a Watch boat takes them on: nothing more is lost than the fight
            c['nights'] = []
            cool(c, x['faction'], out)
        elif beaten:
            c['nights'] = []
            lost(c, out, 1 if x['when'] == 'night' else 2, short=True)
            cool(c, x['faction'], out)
        elif x['kind'] not in ('beast', 'kill', 'ice') and not x.get('notice'):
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
    if x['when'] == 'ice':
        from . import act3
        return act3.after_the_ice(c, x, out)
    if x['when'] == 'night':
        city._dawn(c, out)
    elif beaten:
        c['part'] = 1
        city.rest(c)
        out.append('-- Day %d --' % c['day'])


def bot_pick(c, style='careful'):
    """careful: the best odds of no fight, or the money; loud: the fight."""
    o = {x['cmd']: x for x in options(c) if x['cmd']}
    if now(c).get('mid'):
        return 'night hold' if style != 'loud' and 'night hold' in o else 'night press'
    if style == 'loud':
        return 'night fight'
    for k in ('night run', 'night pay'):
        if k in o:
            return k
    r = [k for k in o if o[k]['pct'] is not None]
    return max(r, key=lambda k: o[k]['pct']) if r else 'night fight'
