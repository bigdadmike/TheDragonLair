"""A check round with one Help, disadvantage and the exact odds of it (0.8.0, GEM-704). Act 2's story days, missions and nights use it.
An entry is {'name', 'skill', 'bonus', 'dis'}: one for each of the crew, with the best of the round's skills. Help is Gandor's of 12-14 17:12:
the lowest roller backs the sharpest, whose roll has advantage and counts for both."""
from fractions import Fraction
from . import flaws, moves, paths, rules

DIS = 4                                  # what disadvantage is worth when a hero picks the skill to roll


def entry(h, skills, dis=()):
    """h rolls the best of the skills. dis: the skills that roll at disadvantage today (Notice 3: Stealth)."""
    sk = max(skills, key=lambda s: DIS * rules.net(0, s in dis, rules.skill_bonus(h, s)) + rules.skill_bonus(h, s))
    return {'name': h['name'], 'skill': sk, 'bonus': rules.skill_bonus(h, sk), 'dis': sk in dis, 'why': skills[sk] if isinstance(skills, dict) else '', 'h': h}


def entries(crew, skills, dis=()):
    es = [entry(h, skills if isinstance(skills, dict) else list(skills), dis) for h in crew]
    program(crew, es)
    asked(crew, es)
    return es


def last(es):
    """A finale's round (0.10.0, Gandor 12-23 04:40): what goes wrong in it has gone wrong, and nobody makes it not have happened."""
    for e in es:
        e['final'] = True
    return es


def asked(crew, es):
    """0.10.0: the Riftwalkers' Oracle, from level 6: once between two rests an Investigation or an Insight has advantage. It goes where Help would not."""
    by = next((h for h in crew if paths.oracle(h, 'Riftwalker', 6) and paths.ready(h, 'asked') and h.get('hp', 1) > 0), None)
    fit = [i for i, e in enumerate(es) if e['skill'] in ('Investigation', 'Insight') and rules.net(0, e['dis'], e['bonus']) <= 0] if by else []
    if fit:
        p = pair(es) or (0, 0)
        e = es[min(fit, key=lambda i: (i in p, i == p[0], i))]
        b = rules.Bonus(e['bonus'])
        b.lean = getattr(e['bonus'], 'lean', 0) + 1
        b.why, b.asked = 'the net was asked' if b.lean else '', by
        e['bonus'] = b


def picks(crew, skills):
    """[(name, skill, bonus)]: the same, for the first act's rounds, which keep their own count."""
    return [(e['name'], e['skill'], e['bonus']) for e in entries(crew, skills)]


def program(crew, es):
    """0.9.6: a Technomancer runs one program a round for one of them. It goes to somebody Help would not touch, where there is one."""
    p = pair(es) or (0, 0)
    for by in crew if moves.CITY_RUNS else ():
        know = [x for x in moves.programs(by) if by.get('hp', 1) > 0 and moves.can(by, x)]
        fit = [i for i, e in enumerate(es) if moves.FOR.get(e['skill']) in know and rules.net(0, e['dis'], e['bonus']) <= 0]
        if fit:
            e = es[min(fit, key=lambda i: (i in p, i == p[0], i))]
            b = rules.Bonus(e['bonus'])
            b.lean = getattr(e['bonus'], 'lean', 0) + 1
            b.why, b.prog = moves.FOR[e['skill']] if b.lean else '', (by, moves.FOR[e['skill']])
            e['bonus'] = b
            return


def ran(bonus, name, out):
    """The program behind this roll, if there is one, is run: said, and one run fewer."""
    if getattr(bonus, 'asked', None):
        paths.spend(bonus.asked, 'asked', 'rest')
        out.append('%s asks the net, and it answers.' % bonus.asked['name'])
    if getattr(bonus, 'prog', None):
        by, prog = bonus.prog
        moves.run(by)
        out.append(moves.RAN[prog].format(by=by['name'], name='them' if by['name'] == name else name))


def pair(es):
    """(who helps, who is helped), by place, or None."""
    at = [i for i, e in enumerate(es) if not (e.get('h') and flaws.has(e['h'], 'Paranoia'))]      # 0.10.0: they help nobody, and nobody helps them
    if len(at) < 2:
        return None
    w = [e['bonus'] + DIS * rules.net(0, e['dis'], e['bonus']) for e in es]
    lo = min(at, key=lambda i: w[i])
    return lo, max([i for i in at if i != lo], key=lambda i: w[i])


def _faces(e, adv):
    """{successes: chance} of one roll. Help and disadvantage cancel out."""
    out = {0: Fraction(0), 1: Fraction(0), 2: Fraction(0)}
    two = rules.net(adv, e['dis'], e['bonus'])
    for r in range(1, 21):
        p = rules.face_odds(r, two)
        out[(2 if r == 20 else 1) if r + e['bonus'] >= e['dc'] else 0] += p
    return out


# ------------------------------------------------------------------ 0.10.0: what a Path can still do once the dice lie there
RANK = {'turn': 0, 'cost': 1, 'works': 2, 'clean': 2}


def able(es):
    """What is left of the day: {'door': [places], 'insp': [places], 'again': who, 'forget': who}; {} where nobody has any of it, and the round is counted as it always was."""
    hs = [e['h'] for e in es if e.get('h') and e['h'].get('hp', 1) > 0]
    o = {'tries': flaws.A_ROUND or 99, 'door': [i for i, e in enumerate(es) if e.get('h') in hs and e['skill'] in paths.DOORS and paths.on(e['h'], 'Breachwalker', 6) and paths.ready(e['h'], 'door')] if hs else [],
         'insp': [i for i, e in enumerate(es) if e.get('h') in hs for _ in range(flaws.left(e['h']))] if hs else [],
         'again': next((h for h in hs if paths.oracle(h, 'Riftwalker', 10) and paths.ready(h, 'again')), None),
         'forget': next((h for h in hs if paths.on(h, 'Vaultshadow', 10) and paths.ready(h, 'forget')), None) if es and not es[0].get('final') else None}
    return o if any(v for k, v in o.items() if k != 'tries') else {}


def plan(got, worth, odds_, n, left):
    """The next thing somebody does about it, or None. got: the successes, by place; worth: what one more there would count for; odds_: how likely a second die is to
    make it. Nothing once a day is spent where it would change nothing; a Heroic Inspiration is, where the ones who have one could change it between them (0.10.0, by
    hand: all four had missed, all four had one, and nobody took a breath)."""
    now = RANK[rules.outcome_of(sum(got), n)]
    better = [i for i, g in enumerate(got) if not g and worth[i] and RANK[rules.outcome_of(sum(got) + worth[i], n)] > now]
    for i in better:
        if i in left.get('door', ()):
            return 'door', i
    tries = left.get('tries', 99)
    mine = [i for i in better if tries and i in left.get('insp', ()) and odds_[i]]      # 0.10.0: Heroic Inspiration, their own d20 again
    if mine:
        return 'insp', max(mine, key=lambda i: odds_[i])
    if not better:
        could = [i for i, g in enumerate(got) if not g and worth[i] and i in left.get('insp', ()) and odds_[i]]
        if tries and RANK[rules.outcome_of(sum(got) + sum(sorted((worth[i] for i in could), reverse=True)[:tries]), n)] > now:
            return 'insp', max(could, key=lambda i: odds_[i])
    if better and left.get('again'):
        i = max(better, key=lambda i: odds_[i])
        if odds_[i]:
            return 'again', i
    return ('forget', None) if not now and left.get('forget') else None


def _spread(faces, worth, n, left):
    """{outcome: chance}, with all of that in it."""
    import itertools
    out = {k: Fraction(0) for k in rules.OUTCOMES}
    sure = [float(1 - f[0]) for f in faces]

    def on(got, p, left):
        w = plan(got, worth, sure, n, left)
        if not w:
            out[rules.outcome_of(sum(got), n)] += p
        elif w[0] == 'door':
            on(got[:w[1]] + [worth[w[1]]] + got[w[1] + 1:], p, dict(left, door=[i for i in left['door'] if i != w[1]]))
        elif w[0] in ('again', 'insp'):
            i = w[1]
            rest = dict(left, again=None) if w[0] == 'again' else dict(left, tries=left.get('tries', 99) - 1, insp=left['insp'][:left['insp'].index(i)] + left['insp'][left['insp'].index(i) + 1:])
            for s, q in faces[i].items():
                if q:
                    on(got[:i] + [s + (worth[i] - 1 if s else 0)] + got[i + 1:], p * q, rest)
        else:
            for k, q in _spread(faces, worth, n, dict(left, forget=None)).items():
                out[k] += p * q
    for combo in itertools.product(*[[(s, q) for s, q in f.items() if q] for f in faces]):
        p = Fraction(1)
        for _, q in combo:
            p *= q
        on([s + (worth[i] - 1 if s else 0) for i, (s, _) in enumerate(combo)], p, left)
    return out


def chances(es, dc, help_=False):
    """{outcome: chance} of the round."""
    p = pair(es) if help_ else None
    left = able(es)
    if left:
        faces = [{0: Fraction(1), 1: Fraction(0), 2: Fraction(0)} if p and i == p[0] else _faces(dict(e, dc=dc), bool(p) and i == p[1]) for i, e in enumerate(es)]
        return _spread(faces, [0 if p and i == p[0] else 2 if p and i == p[1] else 1 for i in range(len(es))], len(es), left)
    dist = {0: Fraction(1)}
    for i, e in enumerate(es):
        if p and i == p[0]:
            continue
        one = _faces(dict(e, dc=dc), bool(p) and i == p[1])
        nd = {}
        for k, a in dist.items():
            for s, b in one.items():
                n = k + s + (1 if p and i == p[1] and s else 0)
                nd[n] = nd.get(n, 0) + a * b
        dist = nd
    out = {k: Fraction(0) for k in rules.OUTCOMES}
    for k, a in dist.items():
        out[rules.outcome_of(k, len(es))] += a
    return out


def works(es, dc, help_=False):
    """The chance of all but one."""
    return float(chances(es, dc, help_)['works'])


def odds(es, dc, help_=False):
    """The chance of Full, Half and Fewer, in whole percent, for the button."""
    out = chances(es, dc, help_)
    return {'Full': round(100 * float(out['clean'] + out['works'])), 'Half': round(100 * float(out['cost'])), 'Fewer': round(100 * float(out['turn']))}


NUM = ('None', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine')


def tally(n, of, twice, band):
    """0.9.6 (by hand): the same two hits of three were Half on one day and Full on the next, because a helper counts too, and nothing ever said so."""
    two = '' if not twice else ', the 20 counting twice' if twice == 1 else ', each 20 counting twice'
    many = 'None of you' if not n else 'All %s of you' % NUM[of].lower() if n >= of and not twice else '%s of %s' % (NUM[min(n, of)], NUM[of].lower())
    return '  It counts as %s of %s%s: %s.' % (NUM[min(n, of)].lower(), NUM[of].lower(), two, band) if twice else '  %s made it: %s.' % (many, band)


SAY = {'door': "  A shut door is no check for {name}: it counts. (Breachwalker, once a day)",
       'again': '  {by} saw it coming. {name} rolls again. (Oracle, once a day)',
       'insp': '  {name} takes a breath, and rolls it again. ({what})',
       'forget': '  {by} shakes their head, and none of it has happened. Everybody rolls again. (Vaultshadow, once a day)'}


def after(dice, es, res, dc, out, helped=None, why=''):
    """The dice lie there. res: rules.check()'s answers, by place (None for whoever helps); helped: the place of the one who is helped.
    Changes res, and says so. True when the whole round is to be rolled again."""
    left, n, tries = able(es), len(es), flaws.A_ROUND or 99
    while left:
        worth = [0 if r is None else 2 if i == helped else 1 for i, r in enumerate(res)]
        got = [0 if r is None else r['successes'] + (1 if i == helped and r['successes'] else 0) for i, r in enumerate(res)]
        sure = [0 if r is None else rules.chance(r['bonus'], dc, adv=i == helped, dis=es[i]['dis']) for i, r in enumerate(res)]
        w = plan(got, worth, sure, n, left)
        if not w:
            return False
        kind, i = w
        by = es[i]['h'] if kind in ('door', 'insp') else left[kind]
        what = flaws.spend(by) if kind == 'insp' else paths.spend(by, kind)
        out.append(SAY[kind].format(by=by['name'], what=what, name=es[i]['name'] if i is not None and es[i]['h'] is not by else 'And they' if i is not None and kind == 'again' else by['name']).replace('. And they rolls', ', and rolls'))
        if kind == 'forget':
            return True
        if kind == 'door':
            res[i] = dict(res[i], ok=True, successes=1)
        else:
            e = es[i]
            dice.round_of(2 if rules.net(i == helped, e['dis'], e['bonus']) else 1)
            r = rules.check(dice, e['bonus'], dc, adv=i == helped, dis=e['dis'], who=e['name'], skill=e['skill'], why=e.get('why') or why)
            out.append('[ROLL] %s, %s, again: d20 %d %+d = %d vs DC %d. %s' % (e['name'], e['skill'], r['d20'], e['bonus'], r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
            res[i] = r
        tries -= kind == 'insp'
        left = able(es)
        if left:
            left['tries'] = tries
    return False


def roll(dice, es, dc, out, help_=False, why=''):
    """Every die is shown. why: what hangs on the round, where a skill has no word of its own for it. Returns (band, the key of its words, who missed, each one's total by name)."""
    p = pair(es) if help_ else None
    if p:
        out.append('%s helps %s.' % (es[p[0]]['name'], es[p[1]]['name']))
    n, missed, total, twice, res, first = 0, [], {}, 0, [None] * len(es), {}
    dice.round_of(sum(2 if rules.net(bool(p) and i == p[1], e['dis'], e['bonus']) else 1 for i, e in enumerate(es) if not (p and i == p[0])))
    for i, e in enumerate(es):
        if p and i == p[0]:
            continue
        adv = bool(p) and i == p[1]
        if not adv:
            ran(e['bonus'], e['name'], out)
        r = rules.check(dice, e['bonus'], dc, adv=adv, dis=e['dis'], who=e['name'], skill=e['skill'], why=e.get('why') or why)
        way = rules.net(adv, e['dis'], e['bonus'])
        two = '' if len(r['rolls']) < 2 else rules.two(r) if getattr(e['bonus'], 'lean', 0) == way and not adv and not e['dis'] else ' (%s: %d and %d)' % ('advantage' if way > 0 else 'disadvantage', r['rolls'][0], r['rolls'][1])
        what = e.get('why')
        if what and first.setdefault(what, e['name']) != e['name']:      # 0.10.3 (by hand): two of you at one thing had the same words twice in four lines
            what = 'with %s' % first[what]
        out.append('[ROLL] %s, %s%s: d20 %d %+d = %d vs DC %d%s. %s' % (e['name'], e['skill'], rules.for_what(what), r['d20'], e['bonus'], r['total'], dc, two, 'SUCCESS' if r['ok'] else 'FAILED'))
        res[i] = r
        if adv:
            alone = len(r['rolls']) == 2 and r['rolls'][0] + e['bonus'] >= dc          # 0.9.3 (by hand): a 20, and the helper's hand was what did it
            out.append("  %s is at %s's shoulder, and is not needed." % (es[p[0]]['name'], e['name']) if alone and r['ok'] else
                       "  %s steadies %s's hand. It is enough." % (es[p[0]]['name'], e['name']) if r['ok'] else '  Two pairs of eyes, and both missed it.')
    if after(dice, es, res, dc, out, p[1] if p else None, why):
        return roll(dice, es, dc, out, help_, why)
    for i, (e, r) in enumerate(zip(es, res)):
        if r is None:
            continue
        n += r['successes']
        twice += r['successes'] > 1
        total[e['name']] = r['total']
        if not r['ok']:
            missed.append(e['name'])
        if p and i == p[1]:
            total[es[p[0]]['name']] = r['total']
            n += 1 if r['ok'] else 0
            if not r['ok']:
                missed.append(es[p[0]]['name'])
    o = rules.outcome_of(n, len(es))
    if len(es) > 1:
        out.append(tally(n, len(es), twice, {'clean': 'FULL', 'works': 'FULL', 'cost': 'HALF', 'turn': 'FEWER'}[o]))
    return {'clean': 'FULL', 'works': 'FULL', 'cost': 'HALF', 'turn': 'FEWER'}[o], {'clean': 'all', 'works': 'all_but_one', 'cost': 'half', 'turn': 'fewer'}[o], missed, total


def said(bands, key, missed):
    """Shakespeare's line for the round. A mission has no all_but_one line now and then: its full one is said."""
    b = bands.get(key) or bands.get({'all': 'full', 'all_but_one': 'full'}.get(key, key)) or bands.get('full') or ''
    return b.replace('{missed}', missed[0] if missed else 'One of you')
