"""muts.py - a Changed character's mutations open replies of their own on any skill check in the game (Doc 1.9.7).

Gamma World's mutations are the fun; Ashfall had them only as numbers on a roll. Here, when a scene asks for a check and
someone in the party carries a mutation that fits that skill, the scene offers one more reply: said the way that
mutation does it, rolled by its owner, three easier. It goes where the check goes, pass or fail, so no scene has to be
rewritten for it. One such reply per scene (the best fit), so a screen does not fill up with them.

WAYS: skill -> [(mutation ids, the reply)]. The reply is written for any scene that asks for that skill, so it says
how, not what."""
from . import rules

EASIER = 3
CLIMB = r'climb|scale|wall|cliff|rope|cable|ladder|up the|tower|roof'
LEAP = r'jump|leap|gap|across|over the|chasm|ditch|cross'
HEAVE = r'force|pry|lift|shove|push|heave|move|door|lid|rubble|boulder|lever'

WAYS = {
    'Stealth': [
                (['m22'], 'Step through the moment while they blink', None),
                (['m24'], 'Hush the watchers to sleep, and walk past', r'guard|watch|sentry|sleep|camp|gate|door'),
                (['p31'], 'Cloud the air with ink and go', None),
                (['p26', 'p27'], 'Stand still among the green until they pass', r'tree|wood|bush|garden|orchard|leaf|vine|grass|field'),
                (['p22'], 'Let your skin take the colours behind you, and go'),
                (['p17'], 'Fold yourself thin and small, and slip through'),
                (['m31'], 'Paint them a picture of nothing at all, and walk through it'),
                (['m34'], 'Borrow a face that belongs here')],
    'Athletics': [
                (['p37'], 'Spin a line and go up it', CLIMB),
                  (['p13'], 'Reach it from where you stand', CLIMB + '|' + LEAP),
                  (['m33'], 'Make it light for a moment', HEAVE),
                  (['p18', 'p7', 'p10'], 'Push through it. Your body will hold', r'force|run|carry|endure|hold|drag|haul|swim|current'),
                (['p14'], 'Go straight up it, the way your hands stick', CLIMB),
                  (['p6'], 'Jump it', LEAP),
                  (['p30'], 'Spread your wings and glide it', LEAP),
                  (['p3'], 'Use every arm you have', None),
                  (['m3', 'm21'], 'Move it with your mind instead', HEAVE)],
    'Perception': [
                (['m7'], 'You saw this coming. Look where it will be', None),
                (['p12'], 'Look again, with your night eyes'),
                   (['p28', 'p35', 'm32'], 'Close your eyes and listen to it instead'),
                   (['m2'], 'Let the itch at the back of your neck tell you where'),
                   (['m23'], 'Taste the air for what is wrong')],
    'Tech': [
                (['m19'], 'Think it through faster than it can go wrong', None),
             (['p9'], 'Spit on the lock and let it eat itself', r'lock|bolt|hinge|cover|latch|chain'),
                (['m6'], 'Ask the machine, the way machines ask each other'),
             (['m3'], 'Work the fiddly parts with your mind'),
             (['m32'], 'Listen to the hum inside it first'),
             (['p21', 'm16'], 'Give it a jolt of your own charge')],
    'Persuade': [
                (['m13'], 'Let them hear your thoughts plainly. No lie fits in there', None),
                 (['m35'], 'Be so calm that they calm too', None),
                (['m4', 'm28'], 'Feel for what they want, and offer that'),
                 (['m17', 'p20'], 'Just talk. People like to listen to you'),
                 (['m34'], 'Wear a face they trust'),
                 (['m38'], 'Speak to them in the words they grew up with')],
    'Intimidate': [
                (['m15', 'm8'], 'Do not blink. Let them see their threats slide off', None),
                   (['m1', 'm30'], 'Let them feel a little of what you could do to their minds', None),
                   (['p16', 'p25'], 'Smile with every one of your teeth', None),
                   (['p19'], 'Let a little of the spore cloud out', None),
                (['m10', 'p23'], 'Let them feel what you are'),
                   (['p39', 'p4', 'p2'], 'Show them your shape'),
                   (['p1', 'm39', 'p32', 'p40'], 'Let a little fire show')],
    'Survival': [
                (['p11'], 'Let the cold slide off your hide', r'cold|snow|ice|frost|wind|storm|shelter'),
                 (['p34'], 'Eat what nobody else can', r'food|hunt|forage|eat|meat|hungry'),
                 (['p36', 'p15', 'p8', 'm20'], 'Follow the Glow by feel; it does not frighten you', r'glow|rad|crater|hot|safe path'),
                 (['p38'], 'Go on what you carry inside you', r'water|thirst|dry|desert|heat|sun|well'),
                (['m37'], 'Trust the north inside you'),
                 (['m12'], 'Let your hands find the way'),
                 (['m25'], 'Ask the dead who walked here'),
                 (['p5'], 'Take the water way')],
    'Scavenge': [
                (['m14', 'm29'], 'Trust your luck, and reach in', None),
                 (['p29'], 'Snap it up with your tongue from where you stand', None),
                (['p33', 'm36'], 'Let the itch for good junk lead you'),
                 (['p24'], 'Run your palms along it and feel for metal'),
                 (['m12'], 'Dowse for it')],
    'Beastcraft': [(['m5'], 'Talk to it, in its own tongue'),
                   (['m27'], 'Hum it a tune it will follow')],
    'Lore': [(['m40', 'm25'], 'Listen to the dead who knew'),
             (['m11'], 'Remember it, every word, from wherever you saw it'),
             (['m18'], 'Look at it with your mind\'s eye')],
    'Medicine': [(['m9'], 'Lay your hands on it and let it mend'),
                 (['m26'], 'Take the pain into yourself')],
}


GREEN = r'tree|trunk|branch|twig|stump|plant|wood|forest|garden|root|seed|leaf|leaves|grow|vine|moss|bark|orchard|field|crop|weed|flower|soil'
ORIGINS = {   # an origin's own way, after the mutations: Rootfolk with growing things, beasts by nose and kin, machines with machines
    'Survival': [('root', 'Ask the green which way; the roots remember', None), ('beast', 'Follow your nose', None)],
    'Lore': [('root', 'Lay a palm on it and listen to what the green remembers', GREEN)],
    'Perception': [('root', 'Let the leaves tell you who passed', GREEN), ('beast', 'Follow your nose', None)],
    'Beastcraft': [('beast', 'Speak to it beast to beast', None), ('root', 'Be still and green until it trusts you', None)],
    'Persuade': [('root', 'Speak at the speed of the wood, and wait', r'walking (tree|oak)|old hush|\boak\b|treefolk|the trees')],
    'Tech': [('machine', 'Plug a finger in and ask it directly', None)],
    'Scavenge': [('machine', 'Scan for working parts', None)],
}
ORIGIN_NAMES = {'root': 'Rootfolk', 'beast': 'Uplifted beast', 'machine': 'Woken machine'}


def way(state, skill, party, words='', scene_words=''):
    """(member, mutation name, reply text) for the first fitting mutation in the party, or None. words: the
    choice's own text and what it does, for the replies that only fit some checks (a climb, a leap, a heave)."""
    import re
    for entry in WAYS.get(skill, []):
        ids, text = entry[0], entry[1]
        if len(entry) > 2 and entry[2] and not re.search(entry[2], words.lower()):
            continue
        for c in party:
            for m in c.get('Mutations', []):
                if m in ids:
                    x = rules.get('Mutations', m)
                    return c, (x['Name'] if x else m), text
    import re as _re
    for origin, text, rx in ORIGINS.get(skill, []):
        if rx and not _re.search(rx, (words + ' ' + scene_words).lower()):   # an origin's way may fit the place, not just the reply
            continue
        for c in party:
            if c.get('Origin') == origin:
                return c, ORIGIN_NAMES[origin], text
    return None
