"""What costs you (0.10.0; the book, chapter 6; Gandor 12-23 04:40). Ten of the twelve Flaws: Bloodlust and Compassion Fatigue take the choice out of
the player's hands in a fight that is told in a line, so they are left out. One or two, or none, when you make somebody; the Chronicles' four have none.

Each one gives a Heroic Inspiration at the start of every Part of the Prelude and every morning in the cities: any one d20 of theirs rolled again.
It is held one at a time: with two Flaws the second comes when the first is spent, once in that Part or day. row['Insp'] / row['insp'] counts what
is left of the day: 2 is one in the hand and one to come.

A Flaw is asked here, has(h, name), and costs where it costs. No drawing. The words are stand-ins (Duet) for Shakespeare."""
from . import dice as P1, moves

MOST = 2
DEBT, ASKS, EVERY = 1000, 100, 5          # what is owed in all, what they come for, and how often in days
WIS_DC, FIX_DC = 12, 10

# name: (what it is, what it costs here)
FLAWS = {
    'Breach Sensitivity': ('It goes through you as if you were not there.', 'Disadvantage on saves against the breach: breachfire, tremors, what comes off a relic.'),
    'Ley Line Dissonance': ('You aim, and the line has moved.', 'Each Breach Point you put into a blow: a d6, and on a 1 it goes off ten feet from where you meant it.'),
    'Meta-Virus Susceptibility': ('Something got in once, and left the door open.', 'In the net: disadvantage on saves, and whatever hits you there takes 1 more Integrity.'),
    'Cybernetic Dependency': ('It wants oil, and it wants it every morning.', 'Every day a Tech check, DC 10, or Stealth, Acrobatics and nimble hands are at disadvantage until the next.'),
    'Digital Addiction': ('You left something in there. You think it was you.', 'After a dive a Wisdom save, DC 12, or whatever takes patience is at disadvantage until you sleep.'),
    'Greed': ('It is only that it was lying there.', 'You pick up the relics. When a job pays: a Wisdom save, DC 12, or a tenth of it is gone.'),
    'Claustrophobia': ('The walls have never moved. You watch them.', 'Below ground: disadvantage on your blows, and on every Wisdom check and save.'),
    'Paranoia': ('They were nice to you. That is how it starts.', 'You help nobody with a check, and nobody helps you.'),
    'Wanted': ('Your face is on a wall. It is a good likeness.', 'Once in the Prelude, and once in each city, somebody who has seen it turns up.'),
    'Debt': ('You owe somebody 1,000 credits. They will ask.', 'They ask in the cities: 100 credits every fifth day, until it is paid.'),
}
A_ROUND = 1      # how many Heroic Inspirations one check round takes from the whole crew; 0: as many as they have. Counted: with two Flaws each, eight tries a day, the day's
                 # first round was a Full 93 to 99 times in 100, where it is 42 to 63 without. With 1 it is 63 to 82, with 2 77 to 92 (Gandor's to say)
SHAKY = ('Stealth', 'Acrobatics', 'Sleight of Hand')
DRAWN = ('Investigation', 'Insight', 'Medicine')
CLOSE = ('Perception', 'Insight', 'Survival', 'Medicine', 'Animal Handling', 'Wisdom save')
NARROW = ('p1', 'p8', 'p10', 'p13')                                  # the Prelude's Parts with a roof just over their heads


# ------------------------------------------------------------------ what they have
def kept(h):
    r = h.get('Own') or h.get('own') or {}
    return r.get('Flaws') or ()


def has(h, name):
    return name in kept(h)


def anybody(crew, name):
    return next((h for h in crew if has(h, name)), None)


def nm(h):
    return h.get('Name') or h['name']


def key(h, k):
    """The Prelude's rows have capitals, the city's have not."""
    return k if 'Abilities' in h else k.lower()


def lines(h):
    """For the card: a line for each Flaw, and what they have for it."""
    o = ['%s: %s' % (f, FLAWS[f][1]) for f in kept(h)]
    if has(h, 'Debt') and h.get('debt') is not None:
        o[list(kept(h)).index('Debt')] = 'Debt: %d credits still, and they ask for %d every fifth day.' % (h['debt'], ASKS) if h['debt'] > 0 else 'Debt: paid, to the last credit.'
    if h.get(key(h, 'Shaky')):
        o.append('The implants were not seen to today: disadvantage on Stealth, Acrobatics and Sleight of Hand.')
    if h.get(key(h, 'Drawn')):
        o.append('They are still half in there: disadvantage on Investigation, Insight and Medicine until they have slept.')
    if kept(h):
        n = left(h)
        o.append('Heroic Inspiration: %s' % ('one in the hand: any one d20 of theirs again.' if n == 1 else 'one in the hand, and one more when that is spent.' if n > 1 else 'spent. It comes back with the next %s.' % ('Part' if 'Abilities' in h else 'morning')))
    return o


# ------------------------------------------------------------------ Heroic Inspiration
def left(h):
    return h.get(key(h, 'Insp'), 0)


def fresh(h):
    if kept(h):
        h[key(h, 'Insp')] = len(kept(h))


def spend(h):
    h[key(h, 'Insp')] = max(0, left(h) - 1)
    return 'Heroic Inspiration%s' % ('; there is one more' if left(h) else '')


# ------------------------------------------------------------------ what it costs on a check
def lean(h, skill, close=False):
    """(-1, why) where a Flaw has them roll this one twice and keep the worse; (0, '')."""
    if not kept(h):
        return 0, ''
    if skill in SHAKY and h.get(key(h, 'Shaky')):
        return -1, 'the implants'
    if skill in DRAWN and h.get(key(h, 'Drawn')):
        return -1, 'still half in the net'
    if close and skill in CLOSE and has(h, 'Claustrophobia'):
        return -1, 'the walls'
    if skill in ('breach save', 'Constitution save') and has(h, 'Breach Sensitivity'):
        return -1, 'Breach Sensitivity'
    if skill == 'net save' and has(h, 'Meta-Virus Susceptibility'):
        return -1, 'Meta-Virus Susceptibility'
    return 0, ''


# ------------------------------------------------------------------ the Prelude
def part_begins(st):
    """At the first line of a Part: what the Flaws give, and what the day asks for."""
    from . import game
    if st.get('FlawPart') == st['Part']:
        return
    st['FlawPart'] = st['Part']
    who = [h for h in st['Crew'] if kept(h)]
    if not who:
        return
    for h in who:
        fresh(h)
        if has(h, 'Cybernetic Dependency') and st.get('FlawDay', True):
            b = game.skill_bonus(h, 'Tech')[0]
            face = game.roll20(st, h, 'Tech', b, FIX_DC, 'to see to the implants')
            ok = face + b >= FIX_DC
            h['Shaky'] = not ok
            st['Out'].append('[ROLL] %s, Tech, to see to the implants: d20 %d %s = %d vs DC %d. %s.' % (nm(h), face, P1.signed(b), face + b, FIX_DC, 'SUCCESS' if ok else 'FAILED'))
            st['Out'].append('  %s' % ('A drop of oil, and a word with the left hand. It will do for today.' if ok else
                                       'It clicks where it should not. Stealth, Acrobatics and Sleight of Hand are at disadvantage until tomorrow.'))
    st['FlawDay'] = False
    if game.part(st)['Id'] == 'p4' and anybody(who, 'Wanted'):
        st['Out'].append("%s's face is on the wall by the tram stop. It is a good likeness. Somebody has already torn off the number." % nm(anybody(who, 'Wanted')))
        game.do(st, {'clock': ['Syndicate', 1]})


def slept(st):
    st['FlawDay'] = True
    for h in st['Crew']:
        h.pop('Drawn', None)
        h.pop('Shaky', None)


def dived(st):
    """The Prelude's dive is over."""
    from . import game
    st['Up'] = True                                                  # out of the net: what is wrong in there is not wrong out here
    for h in st['Crew']:
        if has(h, 'Digital Addiction') and not h.get('Drawn'):
            b = h.get('Saves', {}).get('WIS', P1.mod(h['Abilities']['WIS']))
            face = game.roll20(st, h, 'Wisdom save', b, WIS_DC, 'not to go back')
            h['Drawn'] = face + b < WIS_DC
            st['Out'].append('[ROLL] %s, Wisdom save, not to go back: d20 %d %s = %d vs DC %d. %s.' % (nm(h), face, P1.signed(b), face + b, WIS_DC, 'FAILED' if h['Drawn'] else 'SUCCESS'))
            st['Out'].append('  ' + _pull(h))
    st.pop('Up')


def _pull(h):
    return ('%s sits there with the plug in one hand. It was so quiet in there. (Investigation, Insight and Medicine at disadvantage until they have slept.)' if h.get(key(h, 'Drawn')) else
            '%s puts the plug down, a little too carefully, and looks at the sky until it is only a sky.') % nm(h)


# ------------------------------------------------------------------ the cities
def save(c, h, skill, dc, why, out):
    """A Wisdom save or a Tech check of the morning. True when it is made."""
    from . import paths, rules
    if skill == 'Wisdom save':
        from . import own
        b = rules.mod(h['wis']) + (moves.prof(h) if 'WIS' in own.CLASSES[h['cls']]['saves'] else 0)
        n = paths.lean(h, 'Wisdom save')[0] + lean(h, 'Wisdom save', h.get('under'))[0]
    else:
        b, n = rules.skill_bonus(h, skill), 0
    return asked(c, h, skill, b, dc, why, out, n)


def asked(c, h, skill, b, dc, why, out, n=0, tell=True):
    """One die of somebody's own, and one more if it fails and they have a Heroic Inspiration. n: over 0 advantage, under 0 disadvantage. tell: the line says what it is for."""
    from . import rules
    what = '%s, %s' % (skill, why) if tell else skill
    r = rules.check(c['dice'], b, dc, who=h['name'], skill=skill, why=why, adv=n > 0, dis=n < 0)
    if not r['ok'] and left(h) and rules.chance(b, dc) > 0:           # whatever is asked of them first, they have it for that
        out.append('[ROLL] %s, %s: d20 %d %+d = %d vs DC %d. FAILED' % (h['name'], what, r['d20'], b, r['total'], dc))
        out.append('  %s takes a breath, and rolls it again. (%s)' % (h['name'], spend(h)))
        r = rules.check(c['dice'], b, dc, who=h['name'], skill=skill, why=why, adv=n > 0, dis=n < 0)
    two = ' (%s: %s)' % ('advantage' if n > 0 else 'disadvantage', ' and '.join(str(x) for x in r['rolls'])) if len(r.get('rolls') or ()) > 1 else ''
    out.append('[ROLL] %s, %s: d20 %d %+d = %d vs DC %d%s. %s' % (h['name'], what, r['d20'], b, r['total'], dc, two, 'SUCCESS' if r['ok'] else 'FAILED'))
    return r['ok']


def dawn(c, out):
    for h in c['crew']:
        if not kept(h):
            continue
        h.pop('drawn', None)
        fresh(h)
        if has(h, 'Cybernetic Dependency'):
            h['shaky'] = not save(c, h, 'Tech', FIX_DC, 'to see to the implants', out)
            if h['shaky']:
                out.append('  It clicks where it should not. Stealth, Acrobatics and Sleight of Hand are at disadvantage today.')
        if has(h, 'Debt'):
            owe(c, h, out)


def owe(c, h, out):
    h.setdefault('debt', DEBT)
    if h['debt'] <= 0 or c['day'] % EVERY:
        return
    n = min(ASKS, h['debt'], c['credits'])
    c['credits'] -= n
    h['debt'] -= n
    if h['debt'] <= 0:
        out.append('The one who comes for %s counts it twice, and folds the paper, and tears it in two. %d credits, and that was the last of it.' % (h['name'], n))
    elif n:
        out.append('Somebody is waiting at the foot of the stairs for %s, with a hat in both hands. %d credits. %d still to go.' % (h['name'], n, h['debt']))
    else:
        h['debt'] += ASKS // 10
        out.append('Somebody is waiting for %s, and there is nothing to give. They write that down. It is %d now.' % (h['name'], h['debt']))


def wanted(c):
    """The one morning in this city when somebody knows the face: an event as city.hunt_roll makes them, or None."""
    import random
    h = anybody(c['crew'], 'Wanted')
    if not h or c['data']['Id'] in c.get('known_face', []):
        return None
    c.setdefault('faces', {}).setdefault(c['data']['Id'], c['day'] + 2)
    if c['day'] < c['faces'][c['data']['Id']]:
        return None
    r = random.Random('wanted|%s|%s' % (c['data']['Id'], c['seed']))
    if not c['standing']:
        return None
    from . import city
    f = min(sorted(c['standing']), key=lambda k: (c['standing'][k], r.random()))
    c.setdefault('known_face', []).append(c['data']['Id'])
    ev = {'faction': f, 'day': c['day'], 'kind': 'pressure', 'what': r.choice(city.PRESSURE), 'foes': [], 'face': h['name']}
    c['hunts'].append(ev)
    c['pressure'].append(ev['what'])
    return ev


def paid(c, got, out):
    """A job has paid, and somebody saw something on the way home. A tenth of what it paid, not of what the night left of it (by hand)."""
    for h in c['crew']:
        if got >= 10 and has(h, 'Greed') and h.get('bought') != c['day']:
            h['bought'] = c['day']
            if save(c, h, 'Wisdom save', WIS_DC, 'to walk past it', out):
                out.append('  %s walks past the stall, and past it again, and home.' % h['name'])
            else:
                n = max(1, got // 10)
                c['credits'] -= n
                out.append('  %s comes home with something in a cloth. It is old. It does not do anything. %d credits.' % (h['name'], n))


def after_dive(c, out):
    for h in c['crew']:
        if h.pop('dived', None) and has(h, 'Digital Addiction') and not h.get('drawn'):
            h['drawn'] = not save(c, h, 'Wisdom save', WIS_DC, 'not to go back', out)
            out.append('  ' + _pull(h))


# ------------------------------------------------------------------ a city's fight. f: rules.Fight
def blow(f, p, bonus, ac, adv=False):
    """rules._atk for somebody with a Flaw: the walls, and one d20 again once it is going badly."""
    from . import rules
    if not kept(p):
        return rules._atk(f.dice, bonus, ac, adv=adv)
    dis = bool(p.get('under') and has(p, 'Claustrophobia'))
    one = lambda: min(rules._atk_by(f.dice, bonus, ac), rules._atk_by(f.dice, bonus, ac))[:2] if dis and not adv else rules._atk(f.dice, bonus, ac, adv=adv and not dis)
    h, c = one()
    if not h and left(p) and any(q['hp'] < q['hp_max'] / 2.0 for q in f.crew):
        f.log.append('%s misses, and will not have it (%s)' % (p['name'], spend(p)))
        h, c = one()
    return h, c


def astray(p, d6):
    """A Breach Point has been spent. Whether it goes off somewhere else."""
    return has(p, 'Ley Line Dissonance') and d6() == 1
