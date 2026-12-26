"""0.4.15 (by hand): what became of the people you met, and of the four of you. Read when the file is closed, before the page with the stars.

I had played ten campaigns to the end, and every one of them ended on a row of numbers.
Nothing is rolled and nothing in the game is changed here: the same campaign reads the same each time.
"""
from .world import data


def _known(w):
    return set(w.ever) | {'m%d:%s' % (w.mi + 1, f) for f in w.flags}


def people(w):
    """[(who, words)] in the order you met them, and the form last. Somebody you never met is not mentioned."""
    A, k, out = data('after'), _known(w), []
    for P in A['People']:
        if P.get('Job'):                                             # an odd job that nobody finished has nothing to tell
            if not any(x.startswith(P['Met'] + ':') and not x.endswith(':missed') for x in k):
                continue
        elif P['Met'] not in k:
            continue
        line = next((L['Text'] for L in P['Lines'] if all(f in k for f in L['If'])), None)
        if line:
            out.append((P['Who'], line))
    return out + [(A['Form']['Who'], A['Form']['Text'])]


def four(w):
    """[(who, words)]: one for each of the team, by class, and by what they have been through."""
    A, out = data('after'), []
    for i, v in enumerate(w.team):
        T, had = A['Tails'], dict(who=v['name'].split()[0], frowns=v['frowns'], stars=v['stars'], sat=v.get('sat', 0))
        head = '%s, %s' % (v['name'], v['class'])
        if v.get('retired'):
            out.append((head, T['Retired'].format(**had)))
            continue
        L = A['Classes'][v['class']]
        said = [L[(v.get('well', 0) + i) % len(L)]]
        said += [T[t] for t, ok in (('Spare', v.get('spares_used')), ('Frowns', v['frowns'] >= 7), ('Stars', v['stars'] >= 4), ('Sat', v.get('sat', 0) >= 4),
                                    ('Club', not i and v.get('club_did', 0) >= 2)) if ok][:2]
        out.append((head, ' '.join(said).format(**had)))
    return out
