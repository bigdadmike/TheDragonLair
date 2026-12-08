"""battle.py - the fight's command menu and backdrop, in plain Python so the tests can read it (Doc 1.9.21; owner
2026-12-01 22:50: "Phantasy Star like combat possible?").

The fight itself (fight.py) does not change. This only sorts the same options into a few commands, the way old console
fights did: Fight, Skill, Item, Talk / Run. Pick a command, then pick from its list (or click a foe on the screen to see
only what you can do to that foe). Every option is still there, one or two clicks away, with the same words and odds.
"""

CATS = (('Fight', ('attack',)), ('Tactics', ('aim', 'shove', 'cover', 'help', 'watch')), ('Skill', ('power', 'wind')), ('Item', ('item',)),
        ('Talk / Run', ('talk', 'flee')))          # Tactics: s21.2 (NetRunner)
FLAT = ('deathsave', 'bot')         # a single forced choice is never put in a menu


def category(cmd):
    verb = (cmd or '').split(' ', 1)[0]
    for name, verbs in CATS:
        if verb in verbs:
            return name
    return 'Other'


def group(opts):
    """[(command name, [(label, cmd), ...]), ...] in a fixed order, empty commands left out.
    None when the options should be shown as they are (a death save, a bot's turn, nothing to sort)."""
    if not opts or any(c.split(' ', 1)[0] in FLAT for _, c in opts):
        return None
    out = []
    for name, _ in CATS + (('Other', ()),):
        got = [(l, c) for l, c in opts if category(c) == name]
        if got:
            out.append((name, got))
    return out


def for_target(opts, ident):
    """The options aimed at one foe or friend (the command's last word is the target's Id)."""
    return [(l, c) for l, c in opts if c.split()[-1] == ident]


def short(label, target_name=None):
    """A menu line without the words the menu already says: 'Attack Rust-hound with Pipe (1d6, 65%)' -> 'Pipe (1d6, 65%)'
    once the Fight command is open and the foe is picked."""
    if target_name and label.startswith('Attack %s with ' % target_name):
        return label[len('Attack %s with ' % target_name):]
    return label


def backdrop(snap, sky_kind=''):
    """Which picture stands behind the foes: 'vault' (old-world walls), 'deep' (a Deep Place), 'town', 'road', 'ruin'."""
    if snap.get('Indoors'):
        return 'vault'
    if snap.get('Deep'):
        return 'deep'
    if snap.get('Town') and not snap.get('Road'):
        return 'town'
    if snap.get('Road'):
        return 'road'
    return 'ruin'


SKIES = {   # top colour, horizon colour
    'clear': ('#2a2230', '#8a5a3a'), 'glowstorm': ('#14240f', '#5a8a3a'), 'rain': ('#1a2026', '#46525a'),
    'storm': ('#14181e', '#3a4450'), 'acid': ('#1e2212', '#6a7030'), 'fog': ('#2a2622', '#5a544c'), 'ashfall': ('#26201c', '#6a5446'),
    'snow': ('#222830', '#6a7480'), 'blizzard': ('#222830', '#7a8490'), 'heat': ('#2a1a10', '#a0602a'), 'scorch': ('#301a0e', '#b05a20'),
    'dust': ('#2a2216', '#8a6a3a'), 'aurora': ('#141e26', '#3a7a6a'),
}


def sky(kind):
    return SKIES.get(kind or 'clear', SKIES['clear'])


def changes(before, after):
    """{id: change} for every token whose HP moved since the last picture (negative is damage, positive is healing)."""
    return {k: after[k] - before[k] for k in after if k in before and after[k] != before[k]}


# ---------------------------------------------------------------- 1.9.27: the town as a street you can click
TOWN_HUBS = {'hollow': 'square', 'cross': 'cross-hub', 'gvault': 'gvault-hub', 'harrow': 'harrow-hub', 'mall': 'mall-hub',
             'north': 'north-hub', 'orchard': 'orchard-hub', 'psalm': 'psalm-hub', 'salt': 'salt-hub', 'seams': 'seams-hub'}
PLACES = [   # (kind, label on the street, pattern in a reply), in the order they stand along the street
    ('gate', 'Gate', r'gate and look|wider world|^Head (back|home)|^Leave the|^Travel'),
    ('story', 'The trouble', r"\((the main story|[^)]*'s story)\)"),
    ('market', 'Market', r'market|barter|trader'),
    ('tavern', 'Tavern', r'tavern|\binn\b|Lantern Inn|a bed'),
    ('clinic', 'Clinic', r'clinic'),
    ('board', 'Job board', r'job board|jobs on'),
    ('adventure', 'Adventures', r'^ADVENTURE:'),
    ('help', 'Folk in need', r'Ask around for anyone else'),
    ('around', 'Around town', r'^AROUND TOWN'),
    ('deep', 'The Deep Place', r'Ask about the Deep Place'),
    ('scav', 'Ruins', r'Go scavenging'),
    ('wander', 'Wander', r'^Wander |Spend a day around'),
]


def is_town_hub(module, scene):
    return TOWN_HUBS.get(module) == scene


def street(opts):
    """[(kind, label, [(reply, cmd), ...])] for the replies a town's street can show, in street order; the rest stay
    as plain replies only."""
    import re
    out = []
    for kind, label, pat in PLACES:
        got = [(l, c) for l, c in opts if re.search(pat, l, re.I if kind not in ('adventure', 'around', 'wander', 'gate') else 0)]
        if got:
            out.append((kind, label, got))
    return out


# ---------------------------------------------------------------- 1.9.29: the Deep Places, seen from inside
# Owner 22:55, Phantasy Star as the guide: its dungeons were walked in first person. A Deep Place's ways (left, right,
# ahead, down, back) are drawn as the corridor in front of you, each opening a click; every other choice stays a reply.
WAYS = [
    ('left', r'\b(west|left)\b|dirt passage|storerooms'),
    ('right', r'\b(east|right)\b|tiled corridor'),
    ('down', r'\b(down|ladder|stair|stairs|descend|shaft|hatch)\b'),
    ('ahead', r"\b(ahead|onward|forward|straight|through|next room|walk into|carry on|move on|go on|deeper|keep going|follow)\b"),
    ('back', r"\b(back|leave|not today|retreat|return|climb out|turn round|turn around|head out|get out)\b"),
    ('fight', r'^Fight!?$|^Fight\b'),
]


def corridor(opts):
    """{way: [(reply, cmd), ...]} for the replies that move you (or fight what is ahead). A reply goes to its first way."""
    import re
    out = {}
    for l, c in opts:
        for way, pat in WAYS:
            if re.search(pat, l, re.I):
                out.setdefault(way, []).append((l, c))
                break
    return out


# ---------------------------------------------------------------- 1.9.31: weather you can see
# kind: (particle, colour, count, fall speed, drift, size). None: nothing falls (the sky picture alone says it).
FALLING = {
    'rain': ('streak', '#8aa4c0', 70, 9, -1, 6), 'storm': ('streak', '#9ab0c8', 110, 12, -3, 8), 'acid': ('streak', '#b0c060', 80, 9, -1, 6),
    'hail': ('dot', '#e0e8f0', 50, 10, 0, 3), 'snow': ('dot', '#f0f4f8', 70, 2, 1, 2), 'blizzard': ('dot', '#f0f4f8', 150, 4, 6, 2),
    'ash': ('dot', '#8a7d70', 70, 1, 1, 2), 'hotash': ('dot', '#e08a40', 60, 1, 1, 2), 'glowstorm': ('dot', '#9fdc6a', 60, 1, 2, 2),
    'dust': ('dot', '#a08060', 120, 1, 7, 2), 'saltstorm': ('dot', '#f0ece0', 120, 1, 8, 2), 'wind': ('dot', '#6d6257', 30, 1, 6, 1),
    'fog': ('fog', '#c8c4bc', 8, 0, 1, 0), 'aurora': None, 'clear': None, 'overcast': None, 'heat': None, 'scorch': None, 'cold': None,
}


def falling(kind):
    return FALLING.get(kind or 'clear')
