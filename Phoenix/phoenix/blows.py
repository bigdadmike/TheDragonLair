"""0.10.3 (Duet, by hand): the rounds of a city's fight, told so that they can be read. The fight's own log says one thing at a time ("X hits the first guard for 9"
twelve times over, and never that anybody of theirs had gone down). Here each of them takes what it takes in one sentence, whoever falls is said to fall, and
the best blow of the round, on each side, is a thing that you can see (data/blows.json, in turn, never by a die). No rule and no die is touched."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
_W = {}
ARMS = (('maul', 'maul'), ('rapier', 'rapier'), ('twin blade', 'blades'), ('breach blade', 'breach'), ('lance', 'breach'), ('shotgun', 'shotgun'), ('rifle', 'rifle'),
        ('pistol', 'pistol'), ('shock code', 'code'))
BIG = .15                                                             # of what it had when it was whole: a blow worth looking at
HARD = .2
STONE = ("stair's", 'lesser', 'construct', 'guardian')                    # what stood there before there was a city: no pockets, no visor, no wrong foot
STONY = set()                                                         # those of this fight that are built, by name
HANDS = ('shape in the dust', 'stallholder', 'dock hand', 'scavver', 'cutpurse', 'breach-touched')      # who comes at you with what is in their hands: words only, the rules ask moves.gun


def words():
    if not _W:
        with open(os.path.join(HERE, '..', 'data', 'blows.json'), encoding='utf-8') as h:
            _W.update(json.load(h))
    return _W


def arm(h):
    n = h['attack'].get('name', '').lower()
    return next((k for w, k in ARMS if w in n), 'other')


def with_what(by, h, foe):
    """by: how the log names it: 'Ivo Penhallow', "Ivo Penhallow's code", "Ivo Penhallow's second drone", "Jonah Cross's charge"."""
    rest = by[len(h['name']):]
    return 'beast' if 'hollowback' in foe.lower() else 'stone' if foe in STONY or any(w in foe for w in STONE) else 'sledge' if 'sledge' in foe else 'drone' if 'drone' in rest else 'thrown' if rest.startswith("'s ") and not re.search('code|blade|reflection|blood', rest) else arm(h)


def big(x):
    return x[:1].upper() + x[1:]


def joined(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def _said(turn, key, who, foe):
    L = words()
    for k in key:
        L = L[k]
    return L[turn('blow ' + ' '.join(key)) % len(L)].format(who=who, foe=foe, Foe=big(foe))


def told(crew, foes, before, log, turn):
    """The lines of one round. before: what each of them had left when it began. turn(key): how often that has been said before (it counts)."""
    left, names = dict(before), sorted((f['n'] for f in foes), key=len, reverse=True)
    whole = {f['n']: float(f['hp_max']) for f in foes}
    STONY.clear()
    STONY.update(f['n'] for f in foes if f.get('construct'))
    who_of = lambda x: next((h for h in crew if x.startswith(h['name'])), None)
    yours, theirs, group, notes = [], [], {}, []
    best, worst = [None], [None]                                     # (how much of a thing it is, the words' key, who, foe)

    def flush():
        yours.extend(notes)                                           # what they did besides, first, so that a fall is the last thing said
        for foe, got in group.items():                                # 0.10.4 (by hand): one sentence each. A grenade in between made two of the first
            by = {}
            for n, src in got:
                by.setdefault(src, []).append(str(n))
            yours.append('%s takes %s%s.' % (big(foe), joined(['%s from %s' % (' and '.join(n) if len(n) < 3 else joined(n), src) for src, n in by.items()]),
                                             ', and is down' if left.get(foe, 1) <= 0 else ''))
        group.clear(), notes.clear()
    up, late, again, still = [], [], [], []

    def rises():
        if up:
            theirs.append('The breach comes up, and takes %s.' % joined(up))
        theirs.extend(late)
        del up[:], late[:]
    foes_turn = False
    for x in log:
        m = re.match(r'the (?:breach|hazard): (.+) takes (\d+)$', x)
        if m:                                                         # it comes up under everybody at once: one sentence
            foes_turn = True
            up.append('%s from %s' % (m.group(2), m.group(1)))
            continue
        if up and not x.endswith(' is down') and ' catches the breachfire' not in x:
            rises()
        m = None
        for n in names:
            m = re.match(r'(.+?) (?:hits|burns) %s for (\d+)$' % re.escape(n), x) or re.match(r'(.+): %s takes (\d+)$' % re.escape(n), x)
            if m:
                break
        if m:
            h, dm = who_of(m.group(1)), int(m.group(2))
            left[n] = left.get(n, 0) - dm
            src = re.sub(r' catches the breachfire and throws it$', '', m.group(1))
            if foes_turn:                                             # an answer to a blow of theirs: said where it happened
                (late if up else theirs).append('%s takes %d from %s%s.' % (big(n), dm, src, ', and is down' if left[n] <= 0 else ''))
            else:
                group.setdefault(n, []).append((dm, src))
            if h:
                k = 'last' if left[n] <= 0 else 'big' if dm >= BIG * whole[n] else None
                got = (k == 'last', dm)
                if k and (best[0] is None or got > best[0][0]):
                    best[0] = (got, (with_what(m.group(1), h, n), k), h['name'], n)
            continue
        m = re.match(r'(.+) misses, and will not have it \(Heroic Inspiration(?:; .+)?\)$', x)
        if m and not foes_turn:                                      # three of these in one round were three times the same sentence
            again.append(m.group(1))
            continue
        if x.endswith(' stands there') and x[:-13] in names:          # 0.10.4 (by hand): said three times over, of the three on the stair
            foes_turn = True
            still.append(x[:-13])
            continue
        f = next((n for n in names if x.startswith(n + ' ')), None)
        foes_turn = foes_turn or f is not None or x.startswith(('the hazard: ', 'the breach: ')) or ' runs Firewall, and ' in x
        m = f and re.match(r'%s hits (.+?) for (\d+)' % re.escape(f), x)
        h = who_of(m.group(1)) if m else None
        if h:
            got = (0, int(m.group(2)) / float(h['hp_max']))
            if got[1] >= HARD and (worst[0] is None or got > worst[0][0]):
                from . import moves
                worst[0] = (got, ('them, beast' if 'hollowback' in f.lower() else 'them, stone' if f in STONY or any(w in f for w in STONE) else 'them, sledge' if 'sledge' in f else 'them, gun' if moves.gun(f) and not any(w in f for w in HANDS) else 'them, near',), h['name'], f)
        elif x.endswith(' is down') and who_of(x):
            worst[0] = ((1, 0), ('them, down',), who_of(x)['name'], '')
        (late if up else theirs if foes_turn else notes).append(big(x) + '.')
    flush()
    rises()
    out = []
    if again:
        each = [(n, again.count(n)) for n in dict.fromkeys(again)]
        yours.insert(0, '%s, and will not have it (Heroic Inspiration).' % (
            '%s misses%s' % (each[0][0], '' if each[0][1] == 1 else ' twice' if each[0][1] == 2 else ' %d times' % each[0][1]) if len(each) == 1 else
            joined([n + (' twice' if k == 2 else ' %d times' % k if k > 2 else '') for n, k in each]) + ' miss'))
    if still:
        theirs.insert(0, '%s %s there.' % (big(joined(still)), 'stands' if len(still) == 1 else 'stand'))
    if best[0]:
        yours.insert(0, _said(turn, *best[0][1:]))
    if worst[0]:
        theirs.insert(0, _said(turn, *worst[0][1:]))
    for part in (yours, theirs):
        if part:
            out.append(' '.join(part))
    return out or ['Nobody gets through to anybody.']


# ---------------------------------------------------------------------------- 0.10.4: the same, down in the net
def _net(d, key, who, foe):
    """In turn, and never by a die: where a dive begins in the list is the site's own number, and it counts on from there."""
    import zlib
    L = words()['net']
    for k in key:
        L = L[k]
    n = d.setdefault('told', {})
    k = ' '.join(key)
    i = n.get(k, zlib.crc32(str(d['site'].get('seed')).encode()))
    n[k] = (i + 1) % len(L)
    return big(L[i % len(L)].format(who=who, foe=foe, Foe=big(foe)))


def _arm_of(weapon):
    return next((k for w, k in ARMS if w in weapon.lower()), 'drone' if 'drone' in weapon.lower() else 'other')


def net_yours(d, foes, hits, missed):
    """Your half of a round. hits: (who, what they carry, how much, a natural 20, whom), in the order of it. missed: (who, whom)."""
    out, whole, n = [], {f['n']: float(f['hp_max']) for f in foes}, {f['n']: f['hp'] for f in foes}
    best = None
    for i, (who, weapon, dm, crit, foe) in enumerate(hits):
        last = n[foe] <= 0 and not any(h[4] == foe for h in hits[i + 1:])
        if (last or dm >= BIG * whole[foe]) and (best is None or (last, dm) > best[0]):
            best = ((last, dm), (_arm_of(weapon) if weapon != 'ours' else 'ours', 'last' if last else 'big'), who, foe)
    said = []
    if best:
        said.append(_net(d, *best[1:]))
    for foe in dict.fromkeys(h[4] for h in hits):
        said.append('%s takes %s%s' % (big(foe), joined(['%d from %s%s' % (h[2], h[0], ' (a natural 20)' if h[3] else '') for h in hits if h[4] == foe]),
                                       ', and comes apart.' if n[foe] <= 0 else ': %d left.' % n[foe]))
    for foe in dict.fromkeys(m[1] for m in missed):
        who = [m[0] for m in missed if m[1] == foe]
        said.append('%s %s %s.' % (joined(who), 'misses' if len(who) == 1 else 'miss', foe))
    return ['  ' + ' '.join(said)] if said else out


def net_won(d):
    return _net(d, ('won',), '', '')


def net_back(d):
    """A place in the net that they come back to: it was described word for word again."""
    return _net(d, ('back',), '', '')


def net_theirs(d, f, who, dm, crit, left):
    """One of them, and whoever it struck. The picture comes once a round, with the first of them that lands."""
    key = 'them, mirror' if f.get('mirror') else 'them, echo' if f['n'].startswith('Echo') else 'them'
    first = d['fight'] is not None and d['fight'].get('pictured') != d['fight']['round']
    if first:
        d['fight']['pictured'] = d['fight']['round']
    return '  %s%s takes %d from %s%s%s.' % (_net(d, (key,), who, f['n']) + ' ' if first else '', who, dm, f['n'], ' (a natural 20)' if crit else '',
                                             ', and has no Integrity left' if left <= 0 else ': %d left' % left)
