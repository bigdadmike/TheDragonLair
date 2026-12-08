"""glossary.py - a few words on every named thing, for the hover pop-ups (Doc 1.9.23; owner 2026-12-01 23:06: "hover
over descriptions on player character sheets, or when hovering items in store, backpack ... links on keywords to popup
a descript", the way MagicSim's card links work).

No Tk here, so the tests can read it. describe(name) gives (title, kind, [lines]) or None. The words for rules come
from the rules themselves (origins, roles, mutations, creatures carry their own text); the rest are written here.
An unknown Old World thing never gives away what it becomes.
"""
import re

from . import rules

ABILITIES = {
    'STR': 'Strength: lifting, climbing, hitting hard. Adds to melee attacks and their damage, and to Athletics.',
    'DEX': 'Dexterity: quick hands and feet. Adds to ranged and light attacks, to AC in light armour, to initiative, Stealth and Driving.',
    'CON': 'Constitution: toughness. Adds to your hit points every level, and helps you shrug off poison and rads.',
    'INT': 'Intelligence: reasoning and memory. Adds to Tech, Lore and Scavenge, and to working out Old World things.',
    'WIS': 'Wisdom: awareness and good sense. Adds to Perception, Survival, Medicine and Beastcraft.',
    'CHA': 'Charisma: presence and nerve. Adds to Persuade and Intimidate, and to a Speaker\'s haggling.',
}
SKILLS = {
    'Athletics': 'Climb, swim, force a door, hold on.', 'Stealth': 'Move unseen and unheard.',
    'Driving': 'Handle a cart, a rig or anything with wheels.', 'Survival': 'Find water, read tracks, read the sky, keep a camp safe.',
    'Perception': 'Notice what is there: an ambush, a trap, a lie in a face.', 'Beastcraft': 'Calm, read and handle animals and beast-things.',
    'Medicine': 'Treat wounds, sickness and rads; keep the dying alive.', 'Scavenge': 'Find what is worth taking in a ruin.',
    'Tech': 'Work Old World machines, locks and devices.', 'Lore': 'Know the old world and the new: history, places, factions.',
    'Persuade': 'Win people over with words, fairly.', 'Intimidate': 'Get your way with a threat.',
}
TERMS = {
    'AC': ('Armour Class', 'How hard you are to hit. An attack must roll this or more on d20 plus its bonus.'),
    'HP': ('Hit points', 'How much harm you can take. At 0 you are down and roll death saves.'),
    'XP': ('Experience', 'Earned for fights, puzzles and quests. Enough of it and you go up a level.'),
    'Rads': ('Rads', 'Radiation you have soaked up. At 10 you are sick (every d20 test is lower); at 30 you mutate. A Purge tab takes off 10; a clinic takes them all.'),
    'Sick': ('Sick', 'Too many rads: every d20 test is lower by the number shown. Purge tabs and clinics help.'),
    'Speed': ('Speed', 'How far you move in a turn, in feet.'),
    'Proficiency': ('Proficiency', 'A bonus for what you are trained in: your skills, your weapons, your saves. It grows with your level.'),
    'the Glow': ('The Glow', 'What is left of the old world\'s fire. It changes the living and fills you with rads. Green haze on the map.'),
    'LIT': ('LIT', 'In an Old World puzzle: a right mark in the right place.'),
    'WARM': ('WARM', 'In an Old World puzzle: a right mark, but in the wrong place.'),
    'bv': ('Barter value', 'What a thing is worth in trade. There are no coins: goods pay for goods.'),
    'death save': ('Death save', 'When you are down: d20 each turn. 10 or more is a success. Three successes and you are stable; three failures and you die.'),
    'advantage': ('Advantage', 'Roll two d20 and keep the higher.'),
    'initiative': ('Initiative', 'Who goes first in a fight: d20 plus DEX.'),
    'DC': ('Difficulty Class', 'The number a check must meet or beat: d20 plus your bonus. A natural 20 always works; a natural 1 never does.'),
    'the bill': ('The bill', 'Every seven days the party owes for food and water: 3 bv for each member who eats (a machine eats nothing). On the road it is paid at the next settlement\'s gate. Unpaid, everyone who eats is Hungry: -1 on every d20 test until it is paid.'),
    'death saves': ('Death saves', 'When you are down: d20 each turn. 10 or more is a success. Three successes and you are stable; three failures and you die.'),
}
GOODS = {
    'Ammo': 'Rounds for pipe guns and other firearms. Cheap to trade with, but you will miss it in a fight.',
    'Water': 'Clean water. Everyone but a machine drinks one a day on the road, two in the heat.',
    'Scrap': 'Bits of useful metal. What traders pay you in.',
    'Jerky': 'Dried meat. Food for the road.', 'Ration bar': 'An old sealed food bar. Still good, somehow.',
    'Seeds': 'Seeds that will still grow. Gardeners pay well for them.', 'Rope': 'Fifty feet of good rope.',
    'Power cell': 'A charge for an Old World weapon or device, and a day\'s life for a woken machine.',
    'Map scrap': 'A torn piece of an old map. Traders and scouts like them.', 'Trade goods': 'Odds and ends that sell.',
    'Key card': 'A card that opens an old door somewhere.', 'Dark slate': 'A dead screen from the old world.',
    'Memory globe': 'A glass ball that shows a moment from before.', 'Old World wristwatch': 'A watch that still ticks. A collector\'s piece.',
    'Voice box': 'A little box that talks back.',
}
TOOLS = {
    'Toolkit': 'Tools for fixing and opening things: helps with Tech.', 'Snare kit': 'Traps for small game: food on the road.',
    'Oilskin tarp': 'Keeps the rain and acid off at camp.', 'Fur cloak': 'Keeps the cold off.', 'Focus stone': 'A calm weight in the hand: helps a psion.',
}


def _item(it):
    k, name = it['Kind'], it['Id']
    out = []
    if k == 'unknown':
        return ('Old World thing', ['Nobody in the party knows what this is yet. Work it out (a code puzzle) and you will know what it does.',
                                   'Worth about %s bv as it is.' % _n(it.get('Bv', 0))])
    if k == 'weapon':
        out.append('%s damage, %s.' % (it.get('Dice', '?'), 'ranged, %d ft' % it['Range'] if it.get('Range') else 'close in'))
        out.append('Uses %s to hit.' % it.get('Abil', 'STR'))
    elif k == 'armor':
        out.append('Armour: AC %d.' % it['Ac'])
    elif k == 'ring':
        out.append('Worn: AC +%d.' % it['Ac'])
    elif k == 'heal':
        out.append('Heals %s hit points. Machines are mended by rest, not medicine.' % it['Heal'])
    elif k == 'rad':
        out.append('Takes off rads.')
    elif k == 'goods':
        out.append(GOODS.get(name, 'Goods: good for trade.'))
    elif k == 'tool':
        out.append(TOOLS.get(name, 'A tool.'))
    if it.get('Charges'):
        out.append('Runs on charges (%d); a power cell refills it.' % it['Charges'])
    out.append('Worth about %s bv.' % _n(it.get('Bv', 0)))
    return ({'weapon': 'Weapon', 'armor': 'Armour', 'ring': 'Ring', 'heal': 'Medicine', 'rad': 'Medicine', 'goods': 'Goods',
             'tool': 'Tool'}.get(k, k.title()), out)


def _n(v):
    return ('%g' % v) if isinstance(v, float) else str(v)


_CACHE = {}


def entries():
    """{name: (title, kind, [lines])} for everything with a name."""
    if _CACHE:
        return _CACHE
    c = rules.content()
    out = {}
    for k, v in TERMS.items():
        out[k] = (v[0], 'Rule', [v[1]])
    for k, v in ABILITIES.items():
        out[k] = (k, 'Ability', [v])
    for k, v in SKILLS.items():
        out[k] = (k, 'Skill (%s)' % c['Skills'].get(k, ''), [v])
    for o in c['Origins']:
        out[o['Name']] = (o['Name'], 'Origin', [o['Pitch']] + o.get('Traits', []))
    for r in c['Roles']:
        out[r['Name']] = (r['Name'], 'Role', [r['Pitch'], r['Feature']])
    for b in c['Backgrounds']:
        out[b['Name']] = (b['Name'], 'Background', [b['Pitch']])
    for m in c['Mutations']:
        out[m['Name']] = (m['Name'], 'Mutation (%s)' % m['Kind'], [m['Power'], m['Quirk']])
    for m in c['Modules']:
        out[m['Name']] = (m['Name'], 'Machine module', [m['Text']])
    for it in c['Items']:
        kind, lines = _item(it)
        out[it['Id']] = (it['Id'], kind, lines)
    for cr in c['Creatures']:
        if cr['Name'] not in out:
            out[cr['Name']] = (cr['Name'], 'Creature', [cr.get('Text', ''), 'Usually AC %d, about %d HP, hits for %s.' % (cr['Ac'], cr['Hp'], cr['Dmg'])])
    _CACHE.update(out)
    return _CACHE


def describe(name):
    """(title, kind, [lines]) or None. A numbered foe ('Rust-hound 2') is described as its kind."""
    e = entries()
    if name in e:
        return e[name]
    base = re.sub(r'\s+\d+$', '', name or '')
    return e.get(base)


_RX = []


def pattern():
    """One regex for the names worth linking in the story: items, creatures, mutations, origins, roles, the Glow.
    Longest first; whole words; case as written (so 'water' in a sentence stays plain, 'Water' the item links)."""
    if not _RX:
        e = entries()
        names = [n for n, (_, kind, _l) in e.items() if kind not in ('Rule', 'Ability') and len(n) > 3] + ['the Glow']
        names.sort(key=len, reverse=True)
        _RX.append(re.compile(r'(?<![\w-])(' + '|'.join(re.escape(n) for n in names) + r')(?![\w-])'))
    return _RX[0]
