"""trouble.py - street trouble, the third source of danger (Gandor 2026-12-08 19:22 item 5, gating RULED 12-09 11:03; NetRunner AH-24).

Heat was the only way trouble found a runner, so care switched the game's danger off (AH-09/AH-21: a careful runner met
0 fights a week and 0 restores in 28 nights). Now: each watch spent OUT (not a whole-night sleep), one roll, chance
P x the district's danger, that trouble finds you. The kind is one of those the district's danger allows, at random:
a mugger crew from danger 1, a corp sweep that is not about you from 2, a rival runner from 3. It is a FIGHT
(fight.start): lost, they leave you in the gutter for the clinic: a restore.
Its own seeded stream ('trouble|city seed|night|watch'), so the game's dice stream is unchanged."""
import random

from . import fight

P = 0.04                                     # Gandor 11:03 6 %, 11:30 5 % then 4 % if careful is still over 1.5 (it was 1.57 at 5 %): 4 %
KINDS = [(1, 'A mugger crew'), (2, 'A corp sweep that is not about you'), (3, 'A rival runner')]
SWEEP = KINDS[1][1]
WON_PAYS = 20                                # Gandor 11:28: a WON trouble pays what they carried, 20 x danger (mugger, rival);
SWEEP_COOLS = 1                              # a won corp sweep pays nothing, but heat -1 with that power (they saw you handle it)


# Shakespeare's words (scribe\ah-street-trouble-three-kinds.md, e2d3daff; AH-25): three openers a kind, and its own ends.
WORDS = {
    'A mugger crew': {
        'Open': ['Three grown men with a pipe each step out of a doorway in {district}. The middle one says "Creds or kneecaps," like he practised it.',
                 'Somebody falls into step on your left, somebody else on your right. In {district}, at this hour, that is a sentence, not a coincidence.',
                 'A crew is working the street ahead of you, wallet by wallet. You are next, and they have seen you see them.'],
        'Won': 'They scatter the way they came, one of them limping. The street goes back to pretending it saw nothing.',
        'Off': 'You put a corner between you and them, then another. Nobody in {district} chases far for a stranger\'s wallet.',
        'Lost': 'The last thing you hear is somebody counting your creds out loud and being disappointed.'},     # AH-26: every Lost line stops before the clinic; restore() wakes you
    'A corp sweep that is not about you': {
        'Open': ['Drones drop to roof height all along the block. A voice from everywhere says {district} is now a secured area, and you are standing in it.',
                 'This is a sweep by {power}, and {district} is all inside it. It is not about you. The men in the grey armour do not care about the difference.',
                 'The street lights go to white, the doors lock themselves, and a line of riot shields comes round the corner at a walk.'],
        'Won': 'You are through the line and out the far side before it closes. Somewhere behind you, the somebody they wanted is not so lucky.',
        'Off': 'You go down a service stair the sweep forgot. It forgot it for a reason; you come out smelling of it.',
        'Lost': 'The last thing you see is a riot shield coming at you, with {power}\'s logo on it, upside down.'},
    'A rival runner': {
        'Open': ['Somebody in a good coat steps out of the rain and says your handle, which nobody on this street should know. "We want the same thing," she says. "Only one of us is getting it."',
                 'A runner you half know from the board is leaning on the wall in {district}, waiting. "Nothing personal," he says. "The fixer offered double if you do not show up tomorrow."',
                 'In {district} a stranger bumps you, hard, and you feel your deck get lighter. Then you feel them try for the rest.'],
        'Won': 'The rival goes over a railing and does not come back up the stairs. Tomorrow there will be one less handle on the board, for a while.',
        'Off': 'You leave the rival the street and keep your deck. Some nights that is the whole score.',
        'Lost': ['The last thing you see is the rival stepping over you. The last thing you hear is your handle, said like a joke.',
                 'The last thing you hear is the rival asking somebody the time.',                    # these two: Shakespeare, 12-23 12:22
                 "The last thing you see is the rival's hand, straightening your collar."]}}


def say(t, key, d=None, pick=0):
    """A line of Shakespeare's for this trouble: key Open (pick one of three), Won, Off or Lost; tokens from the district."""
    w = WORDS.get(t.get('Kind'), {}).get(key)
    if not w:
        return ''
    line = w[pick % len(w)] if isinstance(w, list) else w
    d = d or t
    power = str(d.get('Power', 'somebody'))
    if power.endswith('s'):                                      # the Night Markets' logo, not the Night Markets's
        line = line.replace("{power}'s", "{power}'").replace("{Power}'s", "{Power}'")
    return (line.replace('{district}', str(d.get('Name', 'the street'))).replace('{mood}', str(d.get('Mood', '')).lower())
            .replace('{Power}', power[:1].upper() + power[1:]).replace('{power}', power))


WHO = {'A mugger crew': ('pipes', 'crew', 'crew'), SWEEP: ('drones', 'armour', 'shields'), 'A rival runner': ('rival', 'rival', 'rival')}


def who(t):
    """Who the opener speaks of, for the fight mat: a key of view/fightmat.FOES. A fight that is no street trouble is a power's own people."""
    if not t:
        return 'heavies'
    return WHO.get(t.get('Kind'), ('heavies',) * 3)[int(t.get('Open', 1)) % 3]        # a life saved before 0.1.11 has no Open


def kinds(danger):
    return [name for need, name in KINDS if int(danger) >= need]


def check(st, d, tier, out):
    """One roll for this watch in district d. Starts the fight and returns True when trouble finds you."""
    if st.get('Fight') or st.get('Over'):
        return False
    danger = int(d.get('Danger', 0))
    ks = kinds(danger)
    if not ks:
        return False
    r = random.Random('trouble|%s|%s|%s' % (st['City']['Seed'], st['Night'], st['Watch']))
    if r.random() >= P * danger:
        return False
    who = r.choice(ks)
    t = {'Kind': who, 'Danger': danger, 'Name': d.get('Name', ''), 'Mood': d.get('Mood', ''), 'Power': d['Power']}
    t['Open'] = r.randrange(3)
    heard = st.setdefault('TroubleHeard', {}).setdefault(who, [])       # 0.1.18 (Duet, by hand: the same rival bumped her three times): all three
    if t['Open'] in heard:                                              # openers of a kind are heard before one comes round again
        t['Open'] = next((i for i in ((t['Open'] + 1) % 3, (t['Open'] + 2) % 3) if i not in heard), t['Open'])
    heard[:] = [t['Open']] if len(heard) >= 2 else heard + [t['Open']]
    # the opener is                                       # kept: the mat draws who the opener speaks of (Dexter, 0.1.11)
    opener = say(t, 'Open', pick=t['Open'])                      # AH-25: Shakespeare's opener, from the trouble's own stream
    n = fight.threat_for(tier)                                   # one man on the mat for each threat, so the words count them the same (Dexter)
    if n != 3 and opener.startswith('Three grown men'):
        opener = opener.replace('Three', {2: 'Two', 4: 'Four', 5: 'Five'}.get(n, 'A few'), 1).replace('The middle one', 'The one in front')
    out += fight.start(st, d['Power'], tier, opener or ('%s finds you on the street.' % who))   # AH-26: the opener alone
    st['Fight']['Trouble'] = t
    return True


def won(st, t, power, out):
    """Gandor 11:28: what a won street trouble gives. Returns the creds paid."""
    if t['Kind'] == SWEEP:
        if st['Heat'].get(power, 0) > 0:
            st['Heat'][power] = max(0, st['Heat'][power] - SWEEP_COOLS)
        out.append(say(t, 'Won') + ' %s saw you handle it, and that counts for something.' % (power[0].upper() + power[1:]))
        return 0
    pay = WON_PAYS * int(t['Danger'])
    st['Creds'] += pay
    out.append('They were carrying %d creds. They are not now.' % pay)
    return pay
