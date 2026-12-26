"""What a level gives that is theirs to say (0.10.0; the book, chapters 5 and 6; Gandor 12-23 04:40). At level 4 and at level 8: 2 on one score,
1 on two scores, or one of the book's twelve Traits. Until now the game chose, and nobody was told.

What the game chose stands lit when the page opens, so that Enter takes it and every sheet that was measured stands. The four are asked too.
A choice is kept as {'4': {'Up': ['STR', 'STR']}} or {'8': {'Trait': 'Faction Rank', 'Pick': 'Syndicate'}}: on the recipe ('Grow') of somebody the
player made, on the row ('grow') of one of the four. own.sheet() makes the row from it; for one of the four it is the difference between two such
sheets on their own row of the book. row['owed'] holds the levels they have reached and not been asked about.

What a Trait does at the table is asked here, has(h, name), and done where it happens. No drawing. The words are stand-ins (Duet) for Shakespeare."""
import copy

from . import moves, paths

AT = (4, 8)
PRICE = {'subdermal': 'Subdermal armor', 'interface': 'A neural interface'}          # Cybernetic Veteran: off the stalls, or a chip for one skill
FACTIONS = ('Resistance', 'Syndicate', 'GridCorp', 'Riftguard', 'Zion')

# name: (what it is, what it does here)
TRAITS = {
    'Breach Affinity': ('It knows you a little better than it should.', 'Affinity one step higher. The first Breach Point a day that you do not have adds no Strain.'),
    'Ley Line Attunement': ('You feel them from a mile off, like weather.', 'In a fight where the breach breaks in, 1 Breach Point comes back at the start of each of your turns.'),
    'Meta-Synaptic Link': ('You never needed the rig. The rig needed you.', 'In the net, you run with advantage from whoever is after you.'),
    'Breachfire Affinity': ('It burns you less than it burns other people.', 'Breachfire does half to you. Once a fight you catch it, and throw it: 1d10 and your best.'),
    'Reflected Resilience': ('You have met the other one, and gone home.', 'Advantage on Perception and on Wisdom saves, and against anything out of a mirror.'),
    'Annunaki Blood': ('Something old in your line.', 'Vaultlore, or twice as good at it. The first blow in a fight from anything built is at disadvantage against you.'),
    'Vaultshadow': ('You learned to walk where walking is heard.', 'Advantage on Stealth below ground and at night.'),
    'Breachfire Conduit': ('It goes through you, and some of it stays.', 'One more Breach Point.'),
    'Combat Reflexes': ('Your hand is there before you are.', 'The crew has 2 more on initiative. In the city, the first blow at you in a fight is at disadvantage.'),
    'Ghost Network': ('A runner in every district.', 'In a city, once a day, 10 credits: you talk to somebody in another district from where you stand.'),
    'Faction Rank': ('You hold rank, and they have not forgotten.', 'Once in each city, a job for them goes as well as it can. You say who they are.'),
    'Cybernetic Veteran': ('It was put in years ago, and it is paid for.', 'One piece of cyberware. You say which.'),
}
SHORT = {'Up': 'Two points'}


# ------------------------------------------------------------------ what they have
def recipe(h):
    return h.get('Own') or h.get('own')


def chosen(h):
    r = recipe(h)
    return (r.get('Grow') if r else h.get('grow')) or {}


def picks(h):
    """[(trait, pick)] on a hero of the Prelude, a city's row, or what own.sheet is given."""
    r, lv = recipe(h), moves.level(h)
    o = [(r['Trait'], None)] if r and r.get('Trait') else []
    return o + [(g['Trait'], g.get('Pick')) for k, g in sorted(chosen(h).items()) if g.get('Trait') and lv >= int(k)]


def has(h, name):
    if not recipe(h) and not h.get('grow'):
        return False
    return any(t == name for t, _ in picks(h))


def rank(h):
    """Who a Faction Rank is with, or None."""
    return next((p for t, p in picks(h) if t == 'Faction Rank'), None)


def lines(h):
    """For the card: a line for each Trait."""
    o = []
    for t, p in picks(h):
        o.append('%s%s: %s' % (t, {'Faction Rank': ', the %s' % p, 'Cybernetic Veteran': ', %s' % ware(p)}.get(t, ''), does(t, p)))
    return o


def does(t, p):
    """What it does, and for the two that ask something, with the answer in it."""
    if t == 'Cybernetic Veteran' and p:
        return {'subdermal': '1 more armor.', 'interface': '1 more on every Metasphere check.'}.get(p, 'a skill they were never taught.')
    return 'once in each city, a job for them goes as well as it can.' if t == 'Faction Rank' and p else TRAITS[t][1]


def ware(p):
    if not p:
        return ''
    return (PRICE[p][:1].lower() + PRICE[p][1:]) if p in PRICE else 'a chip for %s' % p[5:]


def worn(h, gid):
    """Whether the stalls have nothing to sell them there: it is in already."""
    return any(t == 'Cybernetic Veteran' and p == gid for t, p in picks(h))


def slots(h):
    return sum(t == 'Cybernetic Veteran' for t, _ in picks(h))


# ------------------------------------------------------------------ the asking
def owes(h):
    """The level somebody has still to be asked about, or None."""
    return next(iter(h.get('owed') or []), None)


def usual(h, lv):
    """What the game would choose: today's own sheets, to the point."""
    from . import own
    r = dict(own.kept(h))
    g = {k: v for k, v in (r.get('Grow') or {}).items() if k != str(lv)}
    a, _ = own.abilities(dict(r, Grow=g), lv - 1)
    b, _ = own.abilities(dict(r, Grow=g), lv)
    return {'Up': [k for k in own.AB for _ in range(b[k] - a[k])]}


def start(h):
    return usual(h, owes(h))


def score(h, ab):
    """What it was before this level, while they are being asked; what it is, otherwise."""
    n = h['Abilities'][ab] if 'Abilities' in h else h[ab.lower()]
    return n - start(h)['Up'].count(ab) if owes(h) and str(owes(h)) not in chosen(h) else n


def room(h, ab, up):
    return score(h, ab) + up.count(ab) < 20


def asks(h, sel):
    """The small question under a Trait: [(what the button says, pick)]."""
    t = sel.get('Trait')
    if t == 'Faction Rank':
        return [('The %s' % f if f not in ('Zion', 'GridCorp') else f, f) for f in FACTIONS]
    if t == 'Cybernetic Veteran':
        from . import market
        has_ = h.get('skills') or h.get('Skills')
        return [(PRICE[k], k) for k in PRICE] + [('A chip: %s' % s, 'chip:' + s) for s in market.CHIPS if s not in has_]
    return []


def whole(h, sel):
    if sel.get('Trait'):
        return not asks(h, sel) or bool(sel.get('Pick'))
    up = sel.get('Up') or []
    return len(up) == 2 or len(up) < 2 and not any(room(h, a, up) for a in ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA'))


def free(h, t):
    """Why this Trait is no use to them, or ''."""
    if has(h, t) and t not in ('Cybernetic Veteran',):
        return 'You have it.'
    if t == 'Breach Affinity' and (h.get('Affinity') or h.get('affinity')) == 'High':
        return 'Nobody stands higher with it than you do.'
    if t == 'Vaultshadow' and (recipe(h) or {}).get('Path') == 'Vaultshadow':
        return 'You are one already.'
    return ''


def options(h, sel):
    """[(label, key)]: the way on first when it is open, so that whoever takes the first of them takes what is lit."""
    from . import own
    o = [(taken(h, sel), 'take')] if whole(h, sel) else [('What the game would choose: %s' % taken(h, start(h)), 'usual')]
    o += [('%s, %d now' % (own.AB_NAME[a], score(h, a)), 'up|' + a) for a in own.AB if room(h, a, []) or a in (sel.get('Up') or [])]
    o += [('%s. %s' % (t, TRAITS[t][1]), 'trait|' + t) for t in TRAITS if not free(h, t)]
    o += [(w, 'pick|' + k) for w, k in asks(h, sel)]
    if whole(h, sel) and sel != start(h):
        o.append(('What the game would choose: %s' % taken(h, start(h)), 'usual'))
    return o


def taken(h, sel):
    from . import own
    if sel.get('Trait'):
        p = sel.get('Pick')
        return sel['Trait'] + (': ' + (ware(p) if sel['Trait'] == 'Cybernetic Veteran' else 'the ' + p) if p else '')
    up = sel.get('Up') or []
    return ' and '.join('%s %d' % (own.AB_NAME[a], score(h, a) + up.count(a)) for a in own.AB if a in up) or 'Nothing yet'


def press(h, sel, key):
    """A press on the page: the new selection. 'take' is the caller's."""
    v, _, k = key.partition('|')
    up = list(sel.get('Up') or [])
    if v == 'usual':
        return start(h)
    if v == 'up':
        if len(up) >= 2 and k not in up or len(up) >= 2 and up.count(k) == 2:
            up = []
        elif len(up) >= 2:
            up.remove(k)
            return {'Up': up}
        return {'Up': up + [k]} if room(h, k, up) else {'Up': [a for a in up if a != k]}
    if v == 'trait':
        return {'Trait': k}
    if v == 'pick' and sel.get('Trait'):
        return dict(sel, Pick=k)
    return sel


def keep(h, sel):
    """The choice is made: on whoever it is, there and then. Returns what is said of it."""
    said, n = brings(h, sel), remade(h, sel)
    h.clear()
    h.update(n)
    if not h['owed']:
        h.pop('owed')
    return said


def remade(h, sel, lv=None):
    """Whoever it is with this choice made, a new one: the same day, the same wounds."""
    lv, n = lv or owes(h), copy.deepcopy(h)
    c = dict(chosen(h), **{str(lv): dict(sel)})
    if recipe(n):
        k = 'Own' if n.get('Own') else 'own'
        n[k] = dict(n[k], Grow=c)
    else:
        n['grow'] = c
    if not lv_done(h, lv) and sel == usual(h, lv):
        pass                                                         # it is on the sheet already
    elif 'Abilities' in n:
        from . import game
        game.anew(n, h)
    else:
        paths.anew(n, n.get('mutation_list') or [])
        for k, most in (('hp', 'hp_max'), ('bp', 'bp_max')):
            n[k] = min(n[most], max(1 if h[k] > 0 else 0, h[k] + n[most] - h[most]))
    n['owed'] = [x for x in h.get('owed') or [] if x != lv]
    return n


def lv_done(h, lv):
    return str(lv) in chosen(h)


def bare(h):
    """Without what they have still to say: what the level itself brought."""
    n = h
    for lv in h.get('owed') or []:
        n = remade(n, {'Up': []}, lv)
    return n


def what(h, sel):
    """What the two points do to the sheet, in a line."""
    from . import gifts
    t = gifts.brings(bare(h), remade(h, sel))
    return '%s: %s.' % (taken(h, sel), t) if t else '%s: nothing by itself. It is the even numbers that count.' % taken(h, sel)


def brings(h, sel):
    """The line that is said and kept when it is taken."""
    n = (h.get('Name') or h['name']) + ': '
    return n + ('%s. %s' % (taken(h, sel), does(sel['Trait'], sel.get('Pick'))[:1].upper() + does(sel['Trait'], sel.get('Pick'))[1:]) if sel.get('Trait') else what(h, sel))
