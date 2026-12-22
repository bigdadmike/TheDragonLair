"""A check round with one Help, disadvantage and the exact odds of it (0.8.0, GEM-704). Act 2's story days, missions and nights use it.
An entry is {'name', 'skill', 'bonus', 'dis'}: one for each of the crew, with the best of the round's skills. Help is Gandor's of 12-14 17:12:
the lowest roller backs the sharpest, whose roll has advantage and counts for both."""
from fractions import Fraction
from . import rules

DIS = 4                                  # what disadvantage is worth when a hero picks the skill to roll


def entry(h, skills, dis=()):
    """h rolls the best of the skills. dis: the skills that roll at disadvantage today (Notice 3: Stealth)."""
    sk = max(skills, key=lambda s: rules.skill_bonus(h, s) - (DIS if s in dis else 0))
    return {'name': h['name'], 'skill': sk, 'bonus': rules.skill_bonus(h, sk), 'dis': sk in dis, 'why': skills[sk] if isinstance(skills, dict) else ''}


def entries(crew, skills, dis=()):
    return [entry(h, skills if isinstance(skills, dict) else list(skills), dis) for h in crew]


def pair(es):
    """(who helps, who is helped), by place, or None."""
    if len(es) < 2:
        return None
    w = [e['bonus'] - (DIS if e['dis'] else 0) for e in es]
    lo = min(range(len(es)), key=lambda i: w[i])
    return lo, max([i for i in range(len(es)) if i != lo], key=lambda i: w[i])


def _faces(e, adv):
    """{successes: chance} of one roll. Help and disadvantage cancel out."""
    out = {0: Fraction(0), 1: Fraction(0), 2: Fraction(0)}
    two = 1 if adv and not e['dis'] else -1 if e['dis'] and not adv else 0
    for r in range(1, 21):
        p = Fraction(1, 20) if not two else Fraction(2 * r - 1, 400) if two == 1 else Fraction(41 - 2 * r, 400)
        out[(2 if r == 20 else 1) if r + e['bonus'] >= e['dc'] else 0] += p
    return out


def odds(es, dc, help_=False):
    """The chance of Full, Half and Fewer, in whole percent, for the button."""
    p = pair(es) if help_ else None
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
    return {'Full': round(100 * float(out['clean'] + out['works'])), 'Half': round(100 * float(out['cost'])), 'Fewer': round(100 * float(out['turn']))}


def roll(dice, es, dc, out, help_=False, why=''):
    """Every die is shown. why: what hangs on the round, where a skill has no word of its own for it. Returns (band, the key of its words, who missed, each one's total by name)."""
    p = pair(es) if help_ else None
    if p:
        out.append('%s helps %s.' % (es[p[0]]['name'], es[p[1]]['name']))
    n, missed, total = 0, [], {}
    dice.round_of(sum(2 if (bool(p) and i == p[1]) != e['dis'] else 1 for i, e in enumerate(es) if not (p and i == p[0])))
    for i, e in enumerate(es):
        if p and i == p[0]:
            continue
        adv = bool(p) and i == p[1]
        r = rules.check(dice, e['bonus'], dc, adv=adv and not e['dis'], dis=e['dis'] and not adv, who=e['name'], skill=e['skill'], why=e.get('why') or why)
        two = ' (%s: %d and %d)' % ('advantage' if adv else 'disadvantage', r['rolls'][0], r['rolls'][1]) if len(r['rolls']) == 2 else ''
        out.append('[ROLL] %s, %s: d20 %d %+d = %d vs DC %d%s. %s' % (e['name'], e['skill'], r['d20'], e['bonus'], r['total'], dc, two, 'SUCCESS' if r['ok'] else 'FAILED'))
        n += r['successes']
        total[e['name']] = r['total']
        if not r['ok']:
            missed.append(e['name'])
        if adv:
            out.append("  %s steadies %s's hand. It is enough." % (es[p[0]]['name'], e['name']) if r['ok'] else '  Two pairs of eyes, and both missed it.')
            total[es[p[0]]['name']] = r['total']
            n += 1 if r['ok'] else 0
            if not r['ok']:
                missed.append(es[p[0]]['name'])
    o = rules.outcome_of(n, len(es))
    return {'clean': 'FULL', 'works': 'FULL', 'cost': 'HALF', 'turn': 'FEWER'}[o], {'clean': 'all', 'works': 'all_but_one', 'cost': 'half', 'turn': 'fewer'}[o], missed, total


def said(bands, key, missed):
    """Shakespeare's line for the round. A mission has no all_but_one line now and then: its full one is said."""
    b = bands.get(key) or bands.get({'all': 'full', 'all_but_one': 'full'}.get(key, key)) or bands.get('full') or ''
    return b.replace('{missed}', missed[0] if missed else 'One of you')
