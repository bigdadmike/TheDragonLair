"""fight.py - THE FIGHT in Altered Horizon (Gandor RULING H3 s3, 12-07 16:28: "the fight is small enough to build beside
the run: state is threat, each person's hurts, and the three ways dealt a round"; NetRunner 2026-12-07). v1: logic only.
The mat is Dexter's (view\\fightmat.py); mat(st) hands it plain data.

A fight is a set piece, never every job. v1 wires ONE: a failed SWEEP when a power is hunting her (H1 s7).
THREAT: 2 + half the tier (rounded down) + 1 for each two people in the party after the first.
EACH ROUND, each of her people still standing makes one check, DC 10 + tier (Master +1, as every check). Three ways are
  dealt that round from six: force (Grit), shoot or dodge (Reflex), jam (Tech), stare down (Nerve), out-think (Wits),
  talk down (Charm). The odds are on each button.
A PASS takes 1 threat. A MISS gives that person 1 hurt. Threat 0: WON. Everybody at three hurts: LOST.
BREAK OFF, any round: a way-out check, run (Reflex) or vanish (Wits). A pass: she is out, heat +2 with that power. A miss:
  a hurt, and the fight goes on.
WON: heat +1 with that power (they remember).
LOST is never death: the clinic, a restore and a night. (There was a cell once; HUNTED is the clinic since AH-21, and Gandor took it out, GEM-707.)
v1 is ONE PERSON (AH-3 has no party yet): the state holds a list of people so a crew drops in.
Her own die if she rolls her own. The ways are dealt by the game's dice."""
from . import beats, dice, rng

WAYS = [('force', 'Grit'), ('shoot or dodge', 'Reflex'), ('jam', 'Tech'), ('stare down', 'Nerve'), ('out-think', 'Wits'), ('talk down', 'Charm')]
OFF = [('run', 'Reflex'), ('vanish', 'Wits')]
DEALT = 3
OFF_HEAT, WON_HEAT = 2, 1


from . import trouble  # noqa: E402  (AH-25: the street trouble's own words)

def threat_for(tier, party=1):
    return 2 + int(tier) // 2 + max(0, int(party) - 1) // 2


def on(st):
    return bool(st.get('Fight'))


def _streets(f):
    """AH-24: a mugger crew or a rival runner is nobody's people: no heat with the district's power for fighting them."""
    t = f.get('Trouble')
    return bool(t) and not t['Kind'].startswith('A corp sweep')


def deal():
    return [list(w) for w in rng.shuffled(WAYS)[:DEALT]]


def start(st, power, tier, why):
    """Begin a fight. why: the line that says what it is. Returns the lines to show."""
    from . import skills
    t = max(1, threat_for(tier, 1) - (1 if skills.has(st, 'back-to-the-wall') else 0))
    st['Fight'] = {'Power': power, 'Tier': int(tier), 'Threat': t, 'Start': t, 'Round': 1, 'Dealt': deal(),
                   'Back': st.get('Screen', 'district'), 'Last': ['', '']}
    st['Screen'] = 'fight'
    return [why, 'A FIGHT. Threat %d. Each round: pick a way. A pass takes one threat; a miss is a hurt. Or break off.' % t]


def dc(st):
    f = st['Fight']
    from . import skills
    return 10 + f['Tier'] + skills.push(st) + (1 if st['C']['Style'] == 'master' else 0)


def _parts(st, ability, way=''):
    from . import game
    return game.parts(st, ability, way if way in ('run', 'vanish') else 'fight ' + way if way else '')


def options(st):
    """[(text, command)]: the three ways dealt this round, then the two ways to break off. Odds on every one."""
    from . import game
    f = st['Fight']
    out = []
    for way, ab in f['Dealt']:
        out.append(('%s (%s, %d%%). A pass: threat %d to %d. A miss: a hurt.' % (
            way.capitalize(), ab, dice.odds(_parts(st, ab, way), dc(st)), f['Threat'], f['Threat'] - 1), 'fight:%s' % way))
    for way, ab in OFF:
        out.append((('Break off: %s (%s, %d%%). A pass: out. A miss: a hurt, and it goes on.' % (way, ab, dice.odds(_parts(st, ab, way), dc(st)))) if _streets(f) else
                    ('Break off: %s (%s, %d%%). A pass: out, heat +%d with %s. A miss: a hurt, and it goes on.' % (
                        way, ab, dice.odds(_parts(st, ab, way), dc(st)), OFF_HEAT, f['Power'])), 'fight:off:%s' % way))
    return out


def needs_roll(st, cmd):
    if not on(st) or not cmd.startswith('fight:'):
        return None
    bits = cmd.split(':')
    ab = dict(OFF).get(bits[2]) if bits[1] == 'off' and len(bits) == 3 else dict((w, a) for w, a in st['Fight']['Dealt']).get(bits[1])
    if not ab:
        return None
    return {'Who': st['C']['Name'], 'What': '%s, %s' % (bits[-1], ab), 'Parts': _parts(st, ab, bits[-1]), 'Dc': dc(st)}


def command(st, cmd):
    """One round. Returns (lines, result) where result is '' while it goes on, or 'won', 'off', 'lost'."""
    from . import game
    f, out = st['Fight'], []
    ck = needs_roll(st, cmd)
    if not ck:
        return out, ''
    off = cmd.startswith('fight:off:')
    way = cmd.split(':')[-1]
    r = game.roll(st)
    out += dice.check_lines('%s, %s' % (st['C']['Name'], ck['What']), r, ck['Parts'], ck['Dc'])
    ok = dice.passed(r, ck['Parts'], ck['Dc'])
    f['Last'] = [way, 'pass' if ok else 'miss']
    from . import skills
    up = skills.used(st, way if off else 'fight ' + way) if ok else ''      # a new rank is said after what it did, as on a job
    if off and ok:
        if _streets(f):
            out.append(('You are out of it, and gone. ' + trouble.say(f['Trouble'], 'Off')).strip())
        else:
            game.add_heat(st, f['Power'], OFF_HEAT)
            out.append('You are out of it, and gone. ' + game.heat_line(f['Power'], st['Heat'][f['Power']]))
        game.tell(out, up)
        return out, _end(st, 'off')
    if ok:
        f['Threat'] -= 1
        alone = (f.get('Trouble') or {}).get('Kind') == 'A rival runner'             # one person on the mat, so nobody is "one of them" (Dexter)
        game.tell(out, beats.fight(st, way, 'alone' if alone or not f['Threat'] else 'crew'))
        out.append('%s: %s Threat %d of %d.' % (way.capitalize(), 'that one landed.' if alone else 'one of them is out of it.', f['Threat'], f['Start']))
        game.tell(out, up)
    else:
        st['Hurt'] += 1
        game.tell(out, beats.fight(st, way, 'miss'))
        out.append('%s: it costs you. Hurt %d of %d%s.' % (way.capitalize(), st['Hurt'], game.HURT_MAX, ', and the fight goes on' if off else ''))
    if f['Threat'] <= 0:
        if _streets(f):
            out.append('WON. ' + (trouble.say(f['Trouble'], 'Won') or 'They will think twice about this street.'))
        else:
            game.add_heat(st, f['Power'], WON_HEAT)
            out.append('WON. They will remember it. ' + game.heat_line(f['Power'], st['Heat'][f['Power']]))
        return out, _end(st, 'won')
    if st['Hurt'] >= game.HURT_MAX:
        out.append(('LOST. Three hurts, and the floor. ' + (trouble.say(f['Trouble'], 'Lost', pick=st['Night']) if f.get('Trouble') else '')).strip())
        return out, _end(st, 'lost')
    f['Round'] += 1
    f['Dealt'] = deal()
    return out, ''


def _end(st, result):
    f = st.pop('Fight')
    st['Screen'] = f['Back'] if f['Back'] != 'fight' else 'district'
    st['FightResult'] = {'Result': result, 'Power': f['Power'], 'Rounds': f['Round'], 'Trouble': f.get('Trouble')}
    return result


def mat(st):
    """Plain data for Dexter's fight mat (view\\fightmat.draw): people, threat, start, dealt."""
    from . import game
    f = st['Fight']
    c = st['C']
    return {'foe': trouble.who(f.get('Trouble')), 'people': [{'Look': c.get('Look'), 'Name': c['Name'], 'Hurt': st['Hurt'], 'HurtMax': game.HURT_MAX, 'Way': f['Last'][0], 'Result': f['Last'][1]}],
            'threat': f['Threat'], 'start': f['Start'],
            'dealt': [(w, '%s %d%%' % (w.capitalize(), dice.odds(_parts(st, ab, w), dc(st)))) for w, ab in f['Dealt']]}      # Dexter 17:24: the way's name on the card. Way and odds only: with the ability too, 'Shoot or dodge' runs off his 190-wide card
