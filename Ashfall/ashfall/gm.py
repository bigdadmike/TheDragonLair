"""gm.py - the Game Master in the box: the tabletop toolkit, run by the dice.

A d20 table runs on procedures, not only on written scenes. This module builds scenes on the fly into a virtual module
'gm' kept in the save (state['GM']['Scenes']), so the story engine plays them like any other scene:
- Encounter checks while travelling (by day, and a night watch), rolled on tables by terrain and region:
  creatures, travellers, hazards, places to search, signs and finds.
- For creatures: who sees whom first (Perception against their stealth), how far off they are, and a reaction roll
  (2d6 + the best talker) that says whether they attack, hold back, ignore you or are curious.
- Travellers: traders, pilgrims, scavengers, patrols, raiders, refugees, hermits, wandering machines; each with a name,
  a mood from the reaction roll (and your standing with their faction), and things to do: trade, talk, help, pay, fight.
- Sites: a building or ruin to search room by room. Each site has an era (how old and how well locked), a kind
  (clinic, garage, bunker...), defenses and maybe a guardian that may recognise you, and loot rolled by kind and
  tier; Old World finds come out in a condition rolled from their age.
- Odd jobs: side quests made from parts (patron, task, place, complication, reward) on any town board, and rumours
  from travellers that may be true, half true or false.
Every roll is shown. Everything uses the game's seeded dice, so a save replays the same."""
from . import rng, rules, sky

GM = 'gm'

# ------------------------------------------------------------------ names (our own syllables)
_A = ['Ar', 'Bel', 'Cor', 'Dun', 'Ely', 'Fen', 'Gal', 'Har', 'Isk', 'Jory', 'Kel', 'Lun', 'Mav', 'Nell', 'Orr', 'Pell', 'Quin',
      'Ros', 'Sab', 'Tor', 'Ulla', 'Esme', 'Wim', 'Yarr', 'Zell', 'Bram', 'Cass', 'Dov', 'Esk', 'Fray', 'Gris', 'Holl', 'Ivo', 'Jess']
_B = ['a', 'en', 'is', 'o', 'wyn', 'ett', 'ik', 'ard', 'ey', 'ine', 'ock', 'ula', 'an', 'el', 'ith', 'um']
_S = ['Cinder', 'Hurdle', 'Thatch', 'Pewter', 'Marsh', 'Tallow', 'Brine', 'Slate', 'Wick', 'Hasp', 'Rivet', 'Sorrow', 'Quill',
      'Barrow', 'Lantern', 'Furrow', 'Tinder', 'Gable', 'Moss', 'Clay', 'Spindle', 'Ash', 'Rust', 'Copper']


def name():
    first = _A[rng.randint(0, len(_A) - 1)] + (_B[rng.randint(0, len(_B) - 1)] if rng.randint(1, 3) > 1 else '')
    return '%s %s' % (first, _S[rng.randint(0, len(_S) - 1)])


def pick(xs):
    return xs[rng.randint(0, len(xs) - 1)]


def d(n, s):
    return sum(rng.randint(1, s) for _ in range(n))


# ------------------------------------------------------------------ state

def store(state):
    g = state.setdefault('GM', {})
    g.setdefault('Scenes', {})
    g.setdefault('Jobs', {})
    g.setdefault('Next', 1)
    return g


def scenes(state):
    return store(state)['Scenes']


def clear(state, prefix):
    """Forget a generated place: its scenes, and the marks it left (rooms searched, rooms seen), so a new one starts fresh."""
    sc = scenes(state)
    for k in [k for k in sc if k.startswith(prefix)]:
        del sc[k]
    marks = ('%s-%s' % (GM, prefix), 'seen:%s:%s' % (GM, prefix))
    state['Flags'] = [f for f in state['Flags'] if not f.startswith(marks)]


def uid(state):
    g = store(state)
    n = g['Next']
    g['Next'] = n + 1
    return n


def level(state):
    from . import game
    return max(c['Level'] for c in game.alive(state))


def tier(state):
    return int(store(state).get('Tier', 0))


def set_tier(state, t):
    store(state)['Tier'] = int(t)


def best_mod(state, skill):
    from . import game
    best = -9
    for c in game.alive(state):
        parts = rules.skill_parts(c, skill) if skill not in rules.ABIL else [(rules.amod(c, skill), skill)]
        best = max(best, sum(p[0] for p in parts))
    return best


# ------------------------------------------------------------------ the tables

# encounter chance per check, out of 20 (a d20 at or under this number = an encounter), by terrain
CHANCE = {'ruins': 7, 'glass hills': 6, 'deep woods': 6, 'rail line': 5, 'river': 5, 'lake shore': 5, 'hill country': 5,
          'salt flats': 4, 'snowfields': 4}
NIGHT_CHANCE = 3  # the night watch: a d20 at or under 3

# what kind of encounter (d20), by terrain flavour: (lo, hi, kind)
KINDS = [(1, 8, 'creature'), (9, 11, 'travellers'), (12, 13, 'hazard'), (14, 15, 'site'), (16, 16, 'settlement'), (17, 19, 'find'), (20, 20, 'strange')]
KINDS_RUINS = [(1, 7, 'creature'), (8, 9, 'travellers'), (10, 11, 'hazard'), (12, 15, 'site'), (16, 16, 'settlement'), (17, 19, 'find'), (20, 20, 'strange')]

REACTION = [(2, 4, 'hostile', 'They come for you.'), (5, 7, 'wary', 'They stop and watch you, ready for trouble.'),
            (8, 10, 'indifferent', 'They have their own business and no interest in yours, yet.'),
            (11, 99, 'curious', 'They are curious, not hungry. Something about you interests them.')]

DIST = {'ruins': (2, 6, 10), 'deep woods': (2, 6, 10), 'glass hills': (3, 6, 20), 'hill country': (3, 6, 20)}

TRAVELLERS = [
    # kind, faction, look, foe id, can trade, toll
    ('scavengers', None, 'a scavenger crew dragging a sled of scrap, three of them, tough and thin', 'tollthug', True, False),
    ('traders', 'free-traders-league', 'an Open Hand caravan: two carts, a lizard-ox and a trader with a ledger on a string', 'tollthug', True, False),
    ('pilgrims', 'machine-cult', 'pilgrims of the Last Signal walking toward a tower nobody else can hear, humming in one long note', 'tollthug', False, False),
    ('patrol', 'pure-human-enclave', 'a Clean Line patrol in bone-white coats, with a list of who may pass and who may not', 'palewarden', False, True),
    ('raiders', 'raider-clans', 'Ember Clan riders with soot-striped faces, who smile far too wide', 'emberblade', False, True),
    ('refugees', None, 'a family on the move with everything they own on their backs, and a goat that has seen too much', None, False, False),
    ('seedfolk', 'seed-keepers', 'Seed-Keeper walkers with jars of seed sewn into their coats, planting as they go', None, True, False),
    ('hermit', None, 'a lone Changed hermit with a lantern of fireflies and too many opinions about the weather', None, False, False),
    ('wanderer', 'unwound', 'a wandering machine with a cracked faceplate, looking for the name of whoever built it', 'sentry', False, False),
    ('herders', 'greenblood', 'beast-kin herders driving hump-backed grazers, half-wary, half-hoping you are lost', None, True, False),
]

HAZARDS = [
    ('A sinkhole opens under the path, soft ash sliding into dark.', 'Athletics', 12, '2d6', 0, 'You scramble clear on the crumbling edge.'),
    ('A pocket of the Glow hangs in a hollow ahead, invisible except for the dead birds.', 'Survival', 13, '', 2, 'You read the dead ground and go round it.'),
    ('Acid rain hisses down from a yellow cloud. Shelter is a long way off.', 'Survival', 12, '1d8', 0, 'You find a rock lip and wait it out, dry.'),
    ('An old overpass groans above you, ready to come down.', 'Perception', 13, '2d8', 0, 'You spot the crack running and get through before it drops.'),
    ('The ground is studded with Old World mines, half-buried, still waiting.', 'Perception', 14, '3d6', 0, 'You see the first one, then the pattern, and step where they are not.'),
    ('A choking grey dust rises with the wind, thick enough to chew.', 'CON', 12, '1d6', 0, 'You wrap your face and keep breathing slow.'),
    ('A thicket of razor-vine has grown across the only path.', 'Athletics', 12, '1d10', 0, 'You cut a way through without leaving skin on it.'),
    ('A silence falls that is too complete. The air hums. Your thoughts slow.', 'WIS', 13, '', 1, 'You keep your mind moving and walk out of it.'),
    ('Flood water rushes down a dry gully that was dry a minute ago.', 'Athletics', 13, '2d6', 0, 'You climb out as the brown wave goes by.'),
    ('A spill of glittering slag, still warm, runs across the way.', 'Survival', 12, '1d8', 1, 'You find a cool line across it.'),
]

FINDS = [
    ('A dead traveller lies under a tarp, long past help. Their pack is still on them.', 'Scavenge', 11),
    ('A cache marked with a scratched hand sign: someone meant to come back.', 'Perception', 12),
    ('A crashed Old World flyer, nose-down in the dirt, its belly split open.', 'Tech', 13),
    ('A shrine of bottle caps and bones at a crossroads, offerings still fresh.', 'Lore', 12),
    ('A wrecked caravan, picked over, but not by anyone careful.', 'Scavenge', 12),
    ('A buried locker sticking out of a dune, its lid rusted but whole.', 'Athletics', 12),
]

STRANGE = [
    'At dusk the sky ripples like a curtain, and for a moment you see a city of lights hanging upside down above the clouds.',
    'A choir of radios, all on one hill, plays the same song from a world that ended. Nobody is listening but you.',
    'A herd of glowing deer crosses your path without a sound, and the grass they touch turns silver.',
    'A door stands alone in a field. No walls. It is locked. Someone has written PLEASE on it in chalk.',
    'Rain falls upward for a minute. The old people in the Hollow would call that a sign.',
    'A voice from an Old World speaker on a pole reads out names, very slowly. One of them is almost yours.',
]

# sites: kind -> (room names, loot bias, skill to search)
SITES = {
    'clinic': (['waiting room', 'exam room', 'drug store-room', 'records office', 'surgery', 'cold room'], ['Stim', 'Healing herbs', 'Purge tab', 'Med-spray', 'Mender patch'], 'Medicine'),
    'garage': (['forecourt', 'workshop pit', 'parts cage', 'office', 'tow yard', 'paint bay'], ['Scrap', 'Toolkit', 'Power cell', 'Rope', 'Ammo'], 'Tech'),
    'grocery': (['shop floor', 'checkout row', 'stock room', 'cold store', 'loading dock'], ['Jerky', 'Ration bar', 'Water', 'Seeds', 'Trade goods'], 'Scavenge'),
    'school': (['front hall', 'classroom', 'library', 'gym', 'kitchen', 'staff room'], ['Map scrap', 'Trade goods', 'Water', 'Rope', 'Ration bar'], 'Lore'),
    'police post': (['front desk', 'cells', 'armory', 'evidence room', 'radio room'], ['Ammo', 'Pipe pistol', 'Padded coat', 'Key card', 'Scrap'], 'Perception'),
    'transit station': (['concourse', 'ticket hall', 'platform', 'tunnel mouth', 'control booth', 'maintenance shaft'], ['Scrap', 'Power cell', 'Key card', 'Map scrap', 'Trade goods'], 'Perception'),
    'factory': (['yard', 'line floor', 'boiler room', 'foreman\'s office', 'store sheds', 'roof gantry'], ['Scrap', 'Toolkit', 'Power cell', 'Trade goods', 'Ammo'], 'Tech'),
    'farmhouse': (['porch', 'kitchen', 'cellar', 'barn', 'grain loft'], ['Seeds', 'Jerky', 'Water', 'Rope', 'Healing herbs'], 'Survival'),
    'radio tower': (['fence gate', 'generator shed', 'equipment room', 'ladder cage', 'top platform'], ['Power cell', 'Voice box', 'Scrap', 'Toolkit', 'Dark slate'], 'Tech'),
    'warehouse': (['loading bay', 'racks', 'office loft', 'cold vault', 'back lot'], ['Trade goods', 'Scrap', 'Rope', 'Ration bar', 'Ammo'], 'Scavenge'),
    'apartment block': (['lobby', 'stairwell', 'flat with a blue door', 'roof garden', 'basement laundry', 'boiler room'], ['Water', 'Trade goods', 'Old World wristwatch', 'Memory globe', 'Jerky'], 'Scavenge'),
    'hospital': (['ambulance bay', 'ward', 'pharmacy', 'imaging room', 'morgue', 'generator floor'], ['Stim', 'Med-spray', 'Purge tab', 'Regen gel', 'Mender patch'], 'Medicine'),
    'substation': (['fence line', 'transformer yard', 'control hut', 'cable vault', 'battery room'], ['Power cell', 'Scrap', 'Toolkit', 'Spark ring', 'Key card'], 'Tech'),
    'library': (['reading room', 'stacks', 'map room', 'archive vault', 'basement'], ['Map scrap', 'Memory globe', 'Dark slate', 'Trade goods', 'Voice box'], 'Lore'),
    'weather station': (['fence gate', 'instrument hut', 'balloon shed', 'mast stair', 'the weather-mind\'s room'], ['Power cell', 'Dark slate', 'Voice box', 'Scrap', 'Toolkit'], 'Tech'),
    'bunker': (['blast door', 'decontamination room', 'barracks', 'command room', 'armory', 'reactor gallery', 'deep store'], ['Ammo', 'Power cell', 'Purge tab', 'Key card', 'Ration bar'], 'Tech'),
}
SITE_ROLL = ['farmhouse', 'grocery', 'garage', 'apartment block', 'warehouse', 'school', 'clinic', 'transit station', 'factory',
             'police post', 'library', 'radio tower', 'substation', 'hospital', 'weather station', 'bunker']

# eras: (name, d20 lo-hi, search DC add, glow chance in 6, defense chance in 6, loot rolls, artifact chance in 20, age years)
ERAS = [('post-collapse', 1, 10, 0, 0, 1, 1, 1, 30),
        ('late Old World', 11, 16, 1, 1, 2, 2, 3, 120),
        ('war-time', 17, 19, 2, 2, 4, 2, 5, 150),
        ('deep Old World', 20, 20, 3, 2, 5, 3, 8, 300)]

# what a building is made of decides how well it stood up to the years (added to a d100 for its condition)
FRAME = {'farmhouse': ('wood frame', 0), 'grocery': ('light steel', 5), 'garage': ('wood frame', 0), 'apartment block': ('concrete', 25),
         'warehouse': ('light steel', 5), 'school': ('masonry', 30), 'clinic': ('light steel', 5), 'transit station': ('concrete', 25),
         'factory': ('heavy steel', 15), 'police post': ('masonry', 30), 'library': ('masonry', 30), 'radio tower': ('heavy steel', 15),
         'substation': ('concrete', 25), 'hospital': ('heavy steel', 15), 'bunker': ('underground', 50), 'weather station': ('masonry', 30)}
AGE = {'post-collapse': 0, 'late Old World': 20, 'war-time': 30, 'deep Old World': 50}
# condition: (lowest score, name, Survival DC to move about inside, words)
CONDITION = [(75, 'sound', 0, 'It has stood up well: broken glass and dust, but the bones are good.'),
             (55, 'cracked', 8, 'Cracked but standing. The roof leaks, the plaster falls, the walls hold.'),
             (35, 'damaged', 11, 'Badly damaged. Every floor sags somewhere. Watch your step.'),
             (15, 'failing', 15, 'Failing. Whole rooms have caved in, and the rest is thinking about it.'),
             (-999, 'collapsed', 19, 'Mostly collapsed. What is left is a crawl through rubble.')]
# mishaps when a move inside goes wrong (d100 + how badly the check was missed is folded into the roll)
MISHAP = [(20, 'A rotten board gives and your leg goes through the floor.', '1d4'),
          (40, 'A chunk of something heavy falls from above.', '1d6'),
          (55, 'Part of a wall topples toward you.', '1d6'),
          (70, 'The ceiling sheds a shower of plaster and beams.', '1d6'),
          (80, 'A whole wall comes down with a roar.', '2d6'),
          (90, 'The ceiling comes down in slabs.', '3d6'),
          (95, 'The floor drops out from under you, and you fall to the level below.', '2d6'),
          (999, 'The whole building groans, shudders and starts to come down around you.', '3d6')]
# how picked-over a place is: (d6 top, words, search modifier)
PICKED = [(1, 'untouched, as far as you can tell', 5), (2, 'barely touched', 2), (4, 'lightly picked over', 0), (5, 'well picked over', -2), (6, 'stripped by many hands', -5)]
# what each tier of a search turns up, by kind of goods
CATS = {'food': ['Jerky', 'Ration bar', 'Water', 'Seeds'], 'mech': ['Scrap', 'Toolkit', 'Rope', 'Snare kit'], 'elec': ['Power cell', 'Voice box', 'Dark slate', 'Key card'],
        'ammo': ['Ammo'], 'meds': ['Stim', 'Healing herbs', 'Purge tab', 'Med-spray', 'Mender patch'], 'misc': ['Trade goods', 'Map scrap', 'Old World wristwatch', 'Memory globe', 'Rope']}
# by kind of site: four tiers of search result (DC 10, 13, 16, 19): (category, die)
SEARCH = {'clinic': [('meds', 3), ('misc', 2), ('meds', 4), ('elec', 2)], 'garage': [('mech', 6), ('elec', 3), ('ammo', 4), ('elec', 4)],
          'grocery': [('misc', 2), ('food', 6), ('food', 6), ('meds', 2)], 'school': [('misc', 3), ('food', 3), ('elec', 2), ('meds', 2)],
          'police post': [('misc', 2), ('elec', 2), ('ammo', 6), ('meds', 3)], 'transit station': [('misc', 3), ('mech', 4), ('elec', 3), ('food', 3)],
          'factory': [('mech', 6), ('elec', 4), ('mech', 6), ('meds', 2)], 'farmhouse': [('food', 3), ('mech', 3), ('food', 4), ('meds', 2)],
          'radio tower': [('mech', 3), ('elec', 4), ('elec', 4), ('misc', 2)], 'warehouse': [('misc', 4), ('mech', 4), ('food', 4), ('elec', 3)],
          'apartment block': [('misc', 3), ('food', 4), ('meds', 2), ('elec', 2)], 'hospital': [('meds', 4), ('elec', 2), ('meds', 6), ('misc', 3)],
          'substation': [('mech', 4), ('elec', 6), ('elec', 4), ('misc', 2)], 'library': [('misc', 4), ('elec', 2), ('misc', 3), ('meds', 2)],
          'bunker': [('food', 4), ('ammo', 6), ('meds', 4), ('elec', 6)], 'weather station': [('mech', 3), ('elec', 4), ('elec', 4), ('misc', 3)]}


def search(state, sr):
    """A tiered search: one roll, and every tier you reach turns something up (die - 1 of a kind, so a tier can come up empty)."""
    from . import dice, game
    skill = sr['Skill']
    who = max(game.alive(state), key=lambda m: sum(p[0] for p in rules.skill_parts(m, skill)))
    parts = list(rules.skill_parts(who, skill))
    if sr.get('Mod'):
        parts.append((int(sr['Mod']), sr.get('Why', 'picked over')))
    roll, note = rules.d20(1 if rules.has_adv(who, skill) else 0)
    tot = dice.total(roll, parts)
    lines = dice.note('%s: %s (search the %s): d20 %d%s %s = %d.' % (who['Name'], skill, sr.get('Room', 'place'), roll, note, dice.bonus_text(parts), tot))
    give = {}
    reached = 0
    for i, (cat, die) in enumerate(sr['Tiers']):
        dc = 10 + 3 * i + rules.difficulty_dc(state)
        if tot < dc and roll != 20:
            break
        reached += 1
        n = rng.randint(1, die)
        k = pick(CATS[cat])
        if k in ('Toolkit', 'Med-spray', 'Mender patch', 'Dark slate', 'Voice box', 'Memory globe', 'Old World wristwatch', 'Snare kit'):
            n = 1
        give[k] = give.get(k, 0) + n
    lines.append('Search result: %s.' % (['nothing worth carrying', 'the easy pickings (DC 10)', 'a good haul (DC 13)', 'a fine haul (DC 16)', 'everything worth finding (DC 19)'][reached]))
    do = {'give': give} if give else {}
    if sr.get('Flag'):
        do['flag'] = sr['Flag']
    if reached:
        do['xp'] = 5 * reached * level(state)
    return lines + (game.effects(state, do) if do else ['You come up empty-handed.'])


INDOOR = [
    ('The floor here is rotten through, a black drop under the boards.', 'Athletics', 12, '2d6', 0),
    ('Live wires hang from the ceiling, still spitting blue.', 'Tech', 13, '2d8', 0),
    ('A spill of something green has dried into a glowing crust across the floor.', 'Survival', 12, '1d6', 2),
    ('A tripwire, old but taut, runs at ankle height to a can of nails.', 'Perception', 13, '2d6', 0),
    ('The ceiling sags, held up by one tired beam.', 'Perception', 12, '3d6', 0),
    ('Black mould furs the walls. The air is thick with spores.', 'CON', 12, '1d8', 0),
    ('Water has filled the room to the knee, and something moves under it.', 'Survival', 12, '1d10', 0),
]

DEFENSES = [('a heavy door with a dead keypad', 'Tech', 'Athletics'),
            ('a jammed shutter, rusted in its track', 'Athletics', 'Tech'),
            ('a credential lock that blinks red: ACCESS LEVEL REQUIRED', 'Tech', 'Lore'),
            ('a wall of rubble from a collapse', 'Athletics', 'Survival'),
            ('flood water, waist-deep and cold', 'Survival', 'Athletics'),
            ('a hissing contact-poison mist from a cracked pipe', 'CON', 'Medicine')]

GUARDS = [('sentry', 'A rusted sentry drone wakes in its cradle. Its lamp sweeps you: UNRECOGNISED.'),
          ('crownguard', 'An Old World guard-frame steps out of an alcove and raises a stiff hand: HALT. STATE YOUR CLEARANCE.'),
          ('vaultwarden', 'Something huge and patient unfolds from the wall. It has been guarding this room longer than anyone has lived.')]


# ------------------------------------------------------------------ pools

def pool(state, region=None, terrain=None):
    """Creatures fit for this place and the party's level: the region's own beasts first, else anything that fits."""
    from . import game
    lv = level(state)
    enc = game.encounter_pools()
    ids = list(enc.get('region', {}).get(region or '', [])) + list(enc.get('terrain', {}).get(terrain or '', []))
    cr = {c['Id']: c for c in rules.content()['Creatures']}
    from . import game as _g
    hi = 30 * lv * len(_g.alive(state)) + 25
    lo = min(10 * lv, hi // 3)
    fit = [cr[i] for i in dict.fromkeys(ids) if i in cr and lo <= cr[i].get('Xp', 0) <= hi]
    if len(fit) < 3:
        fit += [c for c in cr.values() if lo <= c.get('Xp', 0) <= hi and c.get('Xp', 0) < 1000][:30]
    return fit or list(cr.values())[:5]


def group(state, c):
    """How many: an XP budget for the party's size and level, counting the region's toughening (each tier makes
    every foe tougher, so it counts for more), and never more than the party's size plus two."""
    from . import game
    party = len(game.alive(state))
    budget = 30 * level(state) * party + 25
    cost = max(25, c['Xp']) * (1 + 0.3 * tier(state))
    n = max(1, min(party + 2, int(budget // cost)))
    return max(1, min(n, d(1, n) + (1 if n > 2 else 0)))


# ------------------------------------------------------------------ helpers to build scenes

def _sc(text, choices, glow=0):
    s = {'Text': [t for t in text if t], 'Choices': choices}
    if glow:
        s['Glow'] = int(glow)
    return s


def _ck(text, skill, dc, ok, bad, okdo=None, baddo=None, who='best', what=''):
    c = {'Text': text, 'Check': {'Skill': skill, 'Dc': int(dc), 'Who': who, 'Pass': ok, 'Fail': bad, 'What': what or text.lower().rstrip('.')[:40]}}
    if okdo:
        c['Check']['PassDo'] = okdo
    if baddo:
        c['Check']['FailDo'] = baddo
    return c


def _fight(text, foes, win, flee, windo=None):
    f = {'Text': text, 'Fight': {'Foes': foes, 'Win': win, 'Lose': 'hollow:clinic', 'Flee': flee}}
    if windo:
        f['Fight']['WinDo'] = windo
    return f


def loot(state, bias, rolls, era_age=30):
    """A pile of goods: a few rolls on the site's bias list, plus scrap by tier and level."""
    out = {}
    for _ in range(rolls):
        k = pick(bias)
        if not rules.item(k):
            k = 'Scrap'
        out[k] = out.get(k, 0) + (d(2, 4) if k in ('Scrap', 'Ammo', 'Water') else 1)
    out['Scrap'] = out.get('Scrap', 0) + d(1, 4) + level(state) + 2 * tier(state)
    return out


def salvage_age(years):
    """Old World things come out in a condition set by how long they have waited (a d20 against the years)."""
    r = rng.randint(1, 20)
    if years <= 10:
        band = (1, 6)
    elif years <= 50:
        band = (6, 11)
    else:
        band = (11, 16)
    if r <= band[0]:
        return r, 'jury', 'It barely holds together: it will work, but not well.'
    if r <= band[1]:
        return r, 'erratic', 'It works, mostly. It coughs now and then.'
    return r, 'clean', 'It is in good shape, as if it had been waiting for you.'


# ------------------------------------------------------------------ the encounter check

def check(state, terrain, region, night=False):
    """Roll the encounter check. Returns (encounter?, lines)."""
    chance = NIGHT_CHANCE if night else CHANCE.get(terrain, 5) + (1 if tier(state) >= 3 else 0) + sky.mod(state, 'Enc') + {'highway': 2, 'wild': -1}.get((state.get('Travel') or {}).get('Route'), 0)
    chance = max(1, chance)
    r = rng.randint(1, 20)
    hit = r <= chance
    what = 'Night watch' if night else 'Encounter check'
    return hit, ['[ROLL] %s (%s): d20 %d, %d or less meets something. %s' % (what, terrain, r, chance, 'Something is out there.' if hit else 'Quiet.')]


def encounter(state, terrain, region, exit_to, night=False, kind=None):
    """Build an encounter scene and return its id (in the gm module)."""
    clear(state, 'e-')
    if not kind:
        r = rng.randint(1, 20)
        table = KINDS_RUINS if terrain == 'ruins' else KINDS
        kind = next(k for lo, hi, k in table if lo <= r <= hi)
        rt = (state.get('Travel') or {}).get('Route', 'road')
        if rt == 'highway' and kind in ('hazard', 'find', 'strange') and rng.randint(1, 2) == 1:
            kind = 'travellers'
        if rt == 'wild' and kind in ('travellers', 'settlement') and rng.randint(1, 2) == 1:
            kind = pick(['site', 'find', 'strange'])
        if night and kind in ('site', 'find', 'hazard', 'settlement'):
            kind = 'creature'
    fn = {'creature': creature, 'travellers': travellers, 'hazard': hazard, 'site': site_from_road, 'find': find, 'strange': strange, 'settlement': settlement}[kind]
    return fn(state, terrain, region, exit_to, night)


def reaction(state, mod, extra=0):
    a, b = rng.randint(1, 6), rng.randint(1, 6)
    t = a + b + mod + extra
    band = next(x for x in REACTION if x[0] <= t <= x[1]) if t >= 2 else REACTION[0]
    sign = lambda n: ('+%d' % n) if n >= 0 else str(n)
    return band[2], band[3], '[ROLL] Reaction: 2d6 %d+%d %s%s = %d: %s.' % (a, b, sign(mod), (' ' + sign(extra)) if extra else '', t, band[2].upper())


def creature(state, terrain, region, exit_to, night=False):
    c = pick(pool(state, region, terrain))
    n = group(state, c)
    who = c['Name'] if n == 1 else '%d %ss' % (n, c['Name'].rstrip('s'))
    dn, ds, mul = DIST.get(terrain, (4, 6, 20))
    dist = d(dn, ds) * mul
    # who sees whom first: the party's best Perception (passive, 10 + mod) against their stealth (d20 + DEX)
    pp = 10 + best_mod(state, 'Perception') + sky.mod(state, 'Spot')
    their = rng.randint(1, 20) + c.get('Dex', 0) + (2 if night else 0)
    machine = bool(c.get('Machine'))
    talk = 'Tech' if machine else 'Beastcraft'
    mod = max(best_mod(state, talk), best_mod(state, 'Persuade') - 2)
    hunger = 0 if not night else -2
    mood, mood_text, roll = reaction(state, max(-2, min(4, mod // 2)), hunger)
    base = 'e-c'
    foes = [[c['Id'], n]]
    text = ['%s %s, about %d feet off.' % ('Out of the dark come' if night else 'Ahead:', who, dist), c.get('Text', ''),
            '[ROLL] Spotting: your best watch %d%s against their stealth %d. %s' % (pp, (' (weather %+d)' % sky.mod(state, 'Spot')) if sky.mod(state, 'Spot') else '', their, 'You see them first.' if pp >= their else 'They saw you first.')]
    ch = []
    if pp >= their:
        amb = _fight('Strike first, while they have not seen you (they start hurt and off guard).', foes, 'e-won', exit_to, windo={'xp': 10})
        amb['Fight']['Ambush'] = True
        ch.append(amb)
        ch.append(_ck('Slip away before they notice you.', 'Stealth', 10 + n, exit_to, base + '-seen', what='slip away'))
        ch.append({'Text': 'Wait and watch what they do.', 'Goto': base + '-mood'})
    else:
        ch.append({'Text': 'Hold still and see what they do.', 'Goto': base + '-mood'})
        ch.append(_fight('Fight!', foes, 'e-won', exit_to))
    sc = scenes(state)
    sc[base] = _sc(text, ch)
    # their mood
    mood_ch = []
    if mood == 'hostile':
        mood_ch = [_fight('Fight!', foes, 'e-won', exit_to),
                   _ck('Run for it.', 'Athletics', 11 + n, exit_to, base + '-caught', what='outrun them')]
    elif mood == 'wary':
        mood_ch = [_ck('Back away slowly, eyes down, nothing sudden.', 'Survival' if not machine else 'Tech', 12, exit_to, base + '-caught', okdo={'xp': 15 * level(state)}, what='back away'),
                   {'Text': 'Toss them some food and go round (costs Jerky).', 'If': {'item': 'Jerky'}, 'Do': {'take': {'Jerky': 1}, 'xp': 10 * level(state)}, 'Goto': exit_to} if not machine else
                   {'Text': 'Hold up a power cell like an offering (costs a Power cell).', 'If': {'item': 'Power cell'}, 'Do': {'take': {'Power cell': 1}, 'xp': 10 * level(state)}, 'Goto': exit_to},
                   _fight('Attack before they make up their minds.', foes, 'e-won', exit_to)]
    elif mood == 'indifferent':
        mood_ch = [{'Text': 'Let them pass. Not every fight is yours.', 'Do': {'xp': 10 * level(state)}, 'Goto': exit_to},
                   _fight('Hunt them anyway (meat, hide, parts).', foes, 'e-won', exit_to)]
    else:
        gift = {'Water': 2} if not machine else {'Power cell': 1}
        mood_ch = [_ck('Win their trust.' if not machine else 'Talk to it in its own clicks and beeps.', talk, 12, base + '-friend', exit_to, what='win them over'),
                   {'Text': 'Leave them be.', 'Goto': exit_to},
                   _fight('Attack.', foes, 'e-won', exit_to)]
        sc[base + '-friend'] = _sc(['They come close, sniff, circle, and decide you are part of the landscape. Then one of them leads you to something.' if not machine else
                                    'It plays you a little song of tones, then opens a hatch in its side and offers you what is in it.'],
                                   [{'Text': 'Take it, and go your way.', 'Do': {'give': gift, 'xp': 25 * level(state)}, 'Goto': exit_to}])
    sc[base + '-mood'] = _sc([roll, mood_text], mood_ch)
    sc[base + '-seen'] = _sc(['A stone turns under your boot. Every head comes up at once.', roll, mood_text], mood_ch)
    sc[base + '-caught'] = _sc(['Not fast enough. They are on you.'], [_fight('Fight!', foes, 'e-won', exit_to)])
    sc['e-won'] = _sc(['It is over. You catch your breath and check yourselves for new holes.'],
                      [_ck('Search what is left of them.', 'Scavenge', 11, 'e-spoils', exit_to, what='search the bodies'),
                       {'Text': 'Move on.', 'Goto': exit_to}])
    sc['e-spoils'] = _sc(['Useful bits, if you are not squeamish.'], [{'Text': 'Pack it and move on.', 'Do': {'give': loot(state, ['Scrap', 'Jerky', 'Ammo'], 1)}, 'Goto': exit_to}])
    return base


def travellers(state, terrain, region, exit_to, night=False):
    from . import game
    kind, fac, look, foe, trade, toll = pick(TRAVELLERS)
    lead = name()
    rep = game.rep(state, fac) if fac else 0
    # word gets around: robbing honest travellers makes the next ones warier (smoke, signal towers, gossip)
    noto = min(4, state.get('Notoriety', 0) // 2)
    mood, mood_text, roll = reaction(state, max(-1, min(4, best_mod(state, 'Persuade') // 2)), max(-3, min(3, rep)) - noto)
    if kind == 'raiders' and mood == 'curious':
        mood = 'indifferent'
    base = 'e-t'
    sc = scenes(state)
    lv = level(state)
    who = ('They call themself %s.' % lead) if kind in ('hermit', 'wanderer') else ('Their leader calls %s %s.' % ('herself' if rng.randint(0, 1) else 'himself', lead))
    text = ['You meet %s. %s' % (look, who), roll,
            {'hostile': 'Hands go to weapons. Nobody smiles.', 'wary': 'They keep their distance and their hands close to their belts.',
             'indifferent': 'They nod, the way travellers do, and would as soon keep walking.', 'curious': 'They wave you over to share the shade and the news.'}[mood]]
    ch = []
    n = max(1, min(4, lv // 2 + 1))
    foes = [[foe, n]] if foe else []
    if mood == 'hostile' and foe:
        if toll:
            pay = 5 + 3 * lv
            ch.append({'Text': '"Fine. Here is your toll." (pay %d scrap)' % pay, 'If': {'item': 'Scrap'}, 'Do': {'take': {'Scrap': pay}}, 'Goto': exit_to})
        ch.append(_ck('Talk them down.', 'Persuade', 13 + tier(state), base + '-calm', base + '-fight', what='talk them down'))
        ch.append(_ck('Stare them down.', 'Intimidate', 14 + tier(state), exit_to, base + '-fight', okdo={'xp': 20 * lv}, what='stare them down'))
        ch.append(_fight('Fight!', foes, base + '-won', exit_to))
    else:
        if trade:
            ch.append({'Text': 'Trade with them.', 'Shop': 'open-hand' if kind == 'traders' else 'wayside', 'Goto': base})
        ch.append({'Text': 'Ask what news they carry.', 'Goto': base + '-news'})
        if kind in ('refugees', 'pilgrims', 'herders', 'hermit'):
            ch.append(_ck('Tend to the ones who are hurt.' if kind != 'hermit' else 'Look at the bad leg they are favouring.', 'Medicine', 12, base + '-thanks', base + '-sorry', what='treat the hurt'))
            ch.append({'Text': 'Share some water (costs 2 Water).', 'If': {'item': 'Water'}, 'Do': {'take': {'Water': 2}}, 'Goto': base + '-thanks'})
        if kind == 'wanderer':
            ch.append(_ck('(Machine only) Share a handshake of old code with it.', 'Tech', 11, base + '-thanks', base + '-sorry', what='share code'))
            ch[-1]['If'] = {'origin': 'machine'}
        if kind == 'patrol':
            ch.append(_ck('Show them you are no threat and ask for their pass list.', 'Persuade', 13, base + '-thanks', base + '-sorry', what='get a word in'))
        ch.append({'Text': 'Wish them well and go on.', 'Goto': exit_to})
        if foe and mood != 'curious':
            ch.append(_fight('Rob them (they will fight).', foes, base + '-won', exit_to, windo=dict({'rep': {fac: -2}} if fac else {}, notoriety=1 if kind != 'raiders' else 0)))
    sc[base] = _sc(text, ch)
    sc[base + '-calm'] = _sc(['Shoulders drop. Somebody laughs. "Go on, then. Before we change our minds."'],
                             [{'Text': 'Go, and do not look back.', 'Do': {'xp': 25 * lv}, 'Goto': exit_to}])
    sc[base + '-fight'] = _sc(['That went badly. Steel comes out.'], [_fight('Fight!', foes or [['tollthug', 1]], base + '-won', exit_to)])
    sc[base + '-won'] = _sc(['They scatter or they fall. Their packs stay behind.'],
                            [{'Text': 'Take what they carried.', 'Do': {'give': loot(state, ['Water', 'Jerky', 'Ammo', 'Trade goods', 'Stim'], 2)}, 'Goto': exit_to}])
    reward = {'xp': 30 * lv}
    if fac:
        reward['rep'] = {fac: 1}
    sc[base + '-thanks'] = _sc(['%s presses your hand. "We will remember this," %s says, and gives you something for the road.' % (lead, lead.split()[0])],
                               [{'Text': 'Take it, and go on.', 'Do': dict(reward, give={'Healing herbs': 1, 'Scrap': 3 + lv}), 'Goto': base + '-news'}])
    sc[base + '-sorry'] = _sc(['It does not go well. They thank you anyway, a little stiffly.'], [{'Text': 'Go on.', 'Goto': exit_to}])
    # news: a rumour, sometimes a job; rumours may be true, half true or false
    job = make_job(state, town=None, region=region, source=lead)
    sc[base + '-news'] = _sc(['"There is talk," %s says, "%s"' % (lead.split()[0], job['Rumour'])],
                             [{'Text': 'Note it down (an odd job in your quest log: follow it up from any town).', 'Do': {'quest': {job['Quest']: 'open'}}, 'Goto': exit_to},
                              {'Text': 'Thank them and go on.', 'Goto': exit_to}])
    return base


def hazard(state, terrain, region, exit_to, night=False):
    text, skill, dc, dmg, glow, ok = pick(HAZARDS)
    dc += tier(state)
    sc = scenes(state)
    fail = []
    if dmg:
        n, shown = rules.roll_dice(dmg)
        n += tier(state) * 2
        fail.append('It hurts: %d damage each (%s).' % (n, shown))
        faildo = {'hp': -n}
    else:
        faildo = {}
    sc['e-h-bad'] = _sc(['It catches you.'] + fail, [{'Text': 'Pick yourselves up and go on.', 'Goto': exit_to}], glow=glow)
    sc['e-h-ok'] = _sc([ok], [{'Text': 'Go on.', 'Goto': exit_to}])
    sc['e-h'] = _sc([text], [_ck('Deal with it (%s).' % skill, skill, dc, 'e-h-ok', 'e-h-bad', okdo={'xp': 15 * level(state)}, baddo=faildo, what='get through'),
                             _ck('Go the long way round (Survival, costs a day).', 'Survival', dc - 3, 'e-h-long', 'e-h-bad', baddo=faildo, what='find a way round')])
    sc['e-h-long'] = _sc(['It costs you a day, but you come out the other side whole.'], [{'Text': 'Go on.', 'Do': {'take': {'Water': 1}}, 'Goto': exit_to}])
    return 'e-h'


def find(state, terrain, region, exit_to, night=False):
    text, skill, dc = pick(FINDS)
    sc = scenes(state)
    stuff = loot(state, ['Water', 'Jerky', 'Stim', 'Ammo', 'Rope', 'Map scrap', 'Purge tab', 'Power cell'], 2)
    art = {'artifact': 1} if rng.randint(1, 20) <= 2 + tier(state) else {}
    sc['e-f'] = _sc([text], [_ck('Search it properly (%s).' % skill, skill, dc + tier(state), 'e-f-ok', 'e-f-bad', what='search it'),
                             {'Text': 'Leave it. Some things are left for a reason.', 'Goto': exit_to}])
    sc['e-f-ok'] = _sc(['Patience pays.' + (' And there is something else, wrapped in oilcloth: Old World work.' if art else '')],
                       [{'Text': 'Pack it up and go on.', 'Do': dict({'give': stuff, 'xp': 15 * level(state)}, **art), 'Goto': exit_to}])
    sc['e-f-bad'] = _sc(['You find a little, and a lot of nothing.'], [{'Text': 'Go on.', 'Do': {'give': {'Scrap': d(1, 6)}}, 'Goto': exit_to}])
    return 'e-f'


def strange(state, terrain, region, exit_to, night=False):
    sc = scenes(state)
    sc['e-s'] = _sc([pick(STRANGE)], [_ck('Try to understand what you saw (Lore).', 'Lore', 13, 'e-s-ok', exit_to, what='make sense of it'),
                                     {'Text': 'Shake it off and keep going.', 'Goto': exit_to}])
    sc['e-s-ok'] = _sc(['It fits something an old story told you. The world is stranger than the Hollow thinks, and it is not all bad.'],
                       [{'Text': 'Keep the thought, and go on.', 'Do': {'xp': 40 * level(state)}, 'Goto': exit_to}])
    return 'e-s'


# ------------------------------------------------------------------ sites: a building to search, room by room

def site(state, prefix, exit_to, region=None, terrain=None, kind=None, objective=None):
    """Build a site under prefix (e.g. 'e-s' or 'j3-'). objective: {'Text', 'Do'} put in the last room. Returns the entry id."""
    from . import game
    clear(state, prefix)
    sc = scenes(state)
    lv = level(state)
    t = tier(state)
    kind = kind or SITE_ROLL[min(len(SITE_ROLL) - 1, max(0, rng.randint(0, 9) + min(5, lv // 2 + t)))]
    names, bias, sk = SITES[kind]
    er = rng.randint(1, 20)
    era, _, _, dcadd, glowc, defc, lrolls, artc, years = next(e for e in ERAS if e[1] <= er <= e[2])
    nrooms = min(len(names), 3 + d(1, 3) + (1 if era in ('war-time', 'deep Old World') else 0))
    # what it is made of, how the years treated it, how many hands have been through it
    frame, fmod = FRAME.get(kind, ('light steel', 5))
    score = rng.randint(1, 100) + fmod - AGE[era]
    _, cond, move_dc, cond_text = next(c for c in CONDITION if score >= c[0])
    if cond == 'collapsed':
        nrooms = min(nrooms, 2)
    pr = rng.randint(1, 6)
    picked_text, picked_mod = next((t, m) for top, t, m in PICKED if pr <= top)
    if era == 'deep Old World':
        picked_text, picked_mod = PICKED[0][1], PICKED[0][2]
    rooms = names[:1] + sorted(names[1:], key=lambda _: rng.randint(0, 99))[:nrooms - 1]
    above = kind not in ('bunker',) and rng.randint(1, 6) > 1
    dc = 11 + dcadd + t
    title = '%s %s' % ('an' if kind[0] in 'aeio' else 'a', kind)
    ent = prefix + '0'
    exit_c = {'Text': 'Leave this place.', 'Goto': exit_to}
    look = {'post-collapse': 'Somebody lived here after the end, and left in a hurry.',
            'late Old World': 'The Old World built it, and the Old World left it: dust, glass, quiet.',
            'war-time': 'Old warnings are painted on everything. Whoever built this expected the worst, and got it.',
            'deep Old World': 'It is older than the other ruins, older than the stories. The air inside has not moved in a very long time.'}[era]
    first = prefix + 'r1'
    from . import vault
    if era in vault.PAYS:                                 # the one-cost rule: said at the door, paid on the threshold (Gandor G5 section 2)
        look += ' ' + vault.door_line(era)
        first = prefix + 'cost'
        sc[first] = dict(_sc(['You are at the threshold. The door wants its price before it lets you further.'], [{'Text': 'Pay it and go in.', 'Goto': prefix + 'r1'}]),
                         VaultCost={'Era': era, 'Prefix': prefix, 'Then': prefix + 'r1', 'Out': exit_c.get('Goto', '')})
    entry = [_ck('Go in and search it (%s).' % ('above ground' if above else 'stairs going down'), 'Perception', dc - 2, first, prefix + 'trap0', what='spot the dangers going in'),
             exit_c]
    # a defense at the door?
    if rng.randint(1, 6) <= defc:
        dtext, s1, s2 = pick(DEFENSES)
        entry = [_ck('Get past it the hard way (%s).' % s1, s1, dc + 1, first, prefix + 'trap0', what='get past the door'),
                 _ck('Find another way in (%s).' % s2, s2, dc + 2, first, prefix + 'trap0', what='find another way'),
                 {'Text': '(Tinker only) Rig a bypass with your kit.', 'If': {'role': 'tinker'}, 'Goto': first},
                 exit_c]
        look += ' The way in is barred by %s.' % dtext
    sc[ent] = _sc(['You find %s, %s. [Era: %s. Built of %s. Condition: %s. %s. %d rooms.]' % (title, 'standing above the ash' if above else 'its stairs going down into the dark', era, frame, cond,
                                                                                         picked_text[0].upper() + picked_text[1:], nrooms), look, cond_text], entry)
    tiers = SEARCH.get(kind, SEARCH['warehouse'])
    sc[prefix + 'trap0'] = _sc(['Something gives as you go in: a snapped wire, a falling panel, a gasp of stale gas.'],
                               [{'Text': 'Shake it off and go on in.', 'Do': {'hp': -(d(1, 6) + t)}, 'Goto': first}])
    for i, rn in enumerate(rooms, 1):
        rid = prefix + 'r%d' % i
        nxt = prefix + 'r%d' % (i + 1) if i < len(rooms) else None
        last = nxt is None
        roll = rng.randint(1, 20) if not last else 21
        glow = 0
        if rng.randint(1, 6) <= glowc:
            glow = 1 + (1 if era in ('war-time', 'deep Old World') and rng.randint(1, 2) == 1 else 0)
        done = '%s-%s-r%d' % (GM, prefix, i)
        ch = []
        text = ['The %s.' % rn]
        after = 'You have been through it already. Nothing here you have not seen.'   # 1.9.42: the room once it is done
        room = 'bare'                                 # 1.9.43: what the first-person view draws in the room
        if roll <= 6:
            text.append(pick(['Empty, mostly: mould, broken chairs, a calendar stuck on a month nobody remembers.', 'Picked clean long ago. Someone wrote their name on the wall, and the year.',
                              'Bones in the corner, very old. Not your business now.', 'Rain has come in through the roof. Ferns grow from the floor.']))
            ch.append({'Text': 'Search it anyway (Scavenge: the higher you roll, the more you find).', 'Search': {'Skill': 'Scavenge', 'Mod': picked_mod - 3, 'Why': picked_text + ', and bare',
                                                                                                                   'Tiers': tiers, 'Room': rn, 'Flag': done}, 'Goto': rid})
        elif roll <= 11:
            text.append(pick(['Lockers and drawers, most hanging open, a few still shut.', 'Shelves of tins, tools and old paper, most of it rotten, some of it not.',
                              'A cupboard with its door painted shut.']))
            after = 'Drawers pulled out, shelves cleared, doors hanging open: you have been through it all.'
            room = 'shelves'
            ch.append({'Text': 'Search it (Scavenge: the higher you roll, the more you find).', 'Search': {'Skill': 'Scavenge', 'Mod': picked_mod, 'Why': picked_text,
                                                                                                          'Tiers': tiers, 'Room': rn, 'Flag': done}, 'Goto': rid})
            if sk != 'Scavenge':
                ch.append(_ck('Search it the way a %s expert would (%s).' % (sk.lower(), sk), sk, dc, rid + 'x', rid + 'n', what='search the ' + rn))
        elif roll <= 13:
            htext, hs, hdc, hdmg, hglow = pick(INDOOR)
            text.append(htext)
            room = 'hazard'
            glow = max(glow, hglow)
            n, _ = rules.roll_dice(hdmg or '1d4')
            ch.append(_ck('Get across safely (%s).' % hs, hs, hdc + t, rid + 'x', rid + 'n', baddo={'hp': -n}, what='get across'))
        elif roll <= 16:
            c = pick(pool(state, region, terrain))
            k = max(1, group(state, c) - 1)
            text.append('Something has made its lair here: %s%s. %s' % (c['Name'], '' if k == 1 else ' (%d)' % k, c.get('Text', '')))
            after = 'The lair, quiet now. Bones, a nest of rags, and the smell.'
            room = 'lair'
            ch.append(_fight('Fight for the room.', [[c['Id'], k]], rid + 'x', rid + 'b'))
            ch.append(_ck('Sneak past to the next room.', 'Stealth', dc, nxt or rid + 'x', rid + 'w', what='sneak past'))
        elif roll <= 18:
            text.append('A locked door, sound and heavy. Whatever is behind it was worth locking up.')
            after = 'The heavy door, done with: whatever it kept, it keeps no longer.'
            room = 'door'
            ch.append(_ck('Pick the lock (Tech).', 'Tech', dc + 2, rid + 'v', rid + 'n', what='work the lock'))
            ch.append(_ck('Force it (Athletics).', 'Athletics', dc + 3, rid + 'v', rid + 'n', baddo={'hp': -d(1, 4)}, what='force the door'))
            ch.append({'Text': 'Use a key card on the reader.', 'If': {'item': 'Key card'}, 'Do': {'take': {'Key card': 1}}, 'Goto': rid + 'v'})
        elif roll <= 19:
            text.append('A body in an old coat, a notebook still in the pocket.')
            after = 'The body in the old coat. Its pockets have nothing more to say.'
            room = 'body'
            ch.append(_ck('Read the notebook (Lore).', 'Lore', 11, rid + 'm', rid + 'n', what='make out the notes'))
        elif roll == 20:
            text.append('A case on a plinth, behind glass that has never broken. Something Old World waits inside.')
            after = 'The case stands open and empty on its plinth. What it kept is in your pack now.'
            room = 'case'
            g = GUARDS[min(2, t // 2 + (1 if era == 'deep Old World' else 0))]
            ch.append({'Text': 'Open the case.', 'Goto': rid + 'g'})
            sc[rid + 'g'] = _sc([g[1]], [_ck('Convince it you belong here (Persuade, or Tech to fake a clearance).', 'Tech' if rng.randint(0, 1) else 'Persuade', dc + 3, rid + 'a', rid + 'gf', what='pass as cleared'),
                                         _fight('Fight it.', [[g[0], 1]], rid + 'a', rid + 'b'),
                                         {'Text': 'Back away slowly.', 'Goto': rid + 'b'}])
            sc[rid + 'gf'] = _sc(['It does not believe you.'], [_fight('Fight it.', [[g[0], 1]], rid + 'a', rid + 'b')])
            age = salvage_age(years)
            sc[rid + 'a'] = _sc(['The case opens with a sigh of old air. [ROLL] Salvage age: d20 %d after %d years: %s' % (age[0], years, age[2])],
                                [{'Text': 'Take it.', 'Do': {'artifact': 1, 'xp': 60 * lv, 'flag': done}, 'Goto': rid}])
        else:
            # the heart of the site: the best of it, the objective, and maybe its keeper
            after = 'The heart of the place, quiet now. You have what mattered here.'
            room = 'heart'
            text.append('The heart of the place. %s' % pick(['Whatever the builders cared about most ended up in here.', 'This room was locked from the inside.',
                                                              'The air is warmer here, and something hums under the floor.']))
            if objective:
                text.append(objective['Text'])
            if kind == 'weather station' and not objective:
                text.append('In the middle of the room a column of old glass hums, full of slow grey cloud: the weather-mind, still dreaming of skies.')
                ch.append(_ck('Wake the weather-mind and pair it to a wristband (Tech).', 'Tech', dc + 3, rid + 'wk', rid + 'wf', what='wake the weather-mind'))
                ch.append({'Text': '(Machine only) Speak to it in its own language.', 'If': {'origin': 'machine', 'noflag': 'weather-key'}, 'Goto': rid + 'wk'})
                sc[rid + 'wk'] = _sc(['The cloud in the glass turns and looks at you, if a cloud can look. A wristband on the console blinks green: you can ask it for tomorrow\'s weather now, from any camp.'],
                                     [{'Text': 'Take the band.', 'Do': {'flag': ['weather-key', done], 'xp': 80 * lv}, 'Goto': rid}])
                sc[rid + 'wf'] = _sc(['Sparks, a smell of ozone, and the cloud in the glass goes dark. Maybe another station, another day.'],
                                     [{'Text': 'Step back.', 'Do': {'flag': done}, 'Goto': rid}])
            if rng.randint(1, 3) == 1 or objective:
                c = pick(pool(state, region, terrain))
                k = max(1, group(state, c))
                ch.append(_fight('Deal with the keeper of this room: %s%s.' % (c['Name'], '' if k == 1 else ' (%d)' % k), [[c['Id'], k]], rid + 'v', rid + 'b'))
                ch.append(_ck('Get in and out unseen (Stealth).', 'Stealth', dc + 2, rid + 'v', rid + 'w', what='slip past the keeper'))
            else:
                ch.append({'Text': 'Search the heart of the place.', 'Goto': rid + 'v'})
        ch = [dict(c, If=dict(c.get('If') or {}, noflag=done)) for c in ch]
        if nxt and move_dc:
            ch.append(_ck('Go on to the next room (watch your footing).', 'Survival', move_dc, nxt, rid + 'mis', what='pick a safe way'))
            ch.append(_ck('Go on slowly, testing every board (safer).', 'Survival', max(5, move_dc - 4), nxt, rid + 'mis', what='inch along safely'))
            mr = rng.randint(1, 100) + 5 * min(3, tier(state))
            mtext, mdmg = next((t, dd) for top, t, dd in MISHAP if mr <= top)
            n, shown = rules.roll_dice(mdmg)
            if mr > 95:
                sc[rid + 'mis'] = _sc([mtext], [_ck('Run for the way out! (DEX)', 'DEX', 13, rid + 'out', rid + 'outhit', what='get out in time')])
                sc[rid + 'out'] = _sc(['You dive out into daylight as the building folds in on itself behind you. Whatever else was inside stays there.'],
                                      [{'Text': 'Cough, spit dust, and go.', 'Do': {'hp': -max(1, n // 2)}, 'Goto': exit_to}])
                sc[rid + 'outhit'] = _sc(['It catches you on the way out. You crawl clear of the rubble, bleeding.'],
                                         [{'Text': 'Limp away.', 'Do': {'hp': -n}, 'Goto': exit_to}])
            else:
                sc[rid + 'mis'] = _sc([mtext], [_ck('Throw yourself clear (DEX).', 'DEX', 13, rid + 'mish', rid + 'misf', what='get clear')])
                sc[rid + 'mish'] = _sc(['You twist away and take only part of it.'], [{'Text': 'Go on.', 'Do': {'hp': -max(1, n // 2)}, 'Goto': nxt}])
                sc[rid + 'misf'] = _sc(['It hits you full on: %d damage (%s).' % (n, shown)], [{'Text': 'Get up and go on.', 'Do': {'hp': -n}, 'Goto': nxt}])
        elif nxt:
            ch.append({'Text': 'Go on to the next room.', 'Goto': nxt})
        else:
            ch.append({'Text': 'That is all of it. Leave.', 'Goto': exit_to})
        if i > 1:
            ch.append({'Text': 'Get out of here.', 'Goto': exit_to})
        sc[rid] = _sc(text, ch, glow=glow)
        sc[rid]['Done'] = {'Flag': done, 'Text': ['The %s.' % rn, after]}
        sc[rid]['Room'] = room
        good = loot(state, bias, lrolls, years)
        better = loot(state, bias, lrolls + 1, years)
        art = rng.randint(1, 20) <= artc
        sc[rid + 'x'] = _sc(['You go through it all, carefully.'], [{'Text': 'Pack it up.', 'Do': {'give': good, 'xp': 10 * lv, 'flag': done}, 'Goto': rid}])
        sc[rid + 'n'] = _sc(['Nothing worth the trouble, or it went wrong.'], [{'Text': 'Go on.', 'Do': {'flag': done}, 'Goto': rid}])
        vdo = {'give': better, 'xp': 25 * lv, 'flag': done}
        if art or last:
            vdo['artifact'] = 1
        vt = ['Behind it: the good stuff.' + (' And an Old World device, still in its wrapping.' if vdo.get('artifact') else '')]
        if last and objective:
            vdo = dict(vdo, **objective['Do'])
            vt.append(objective.get('Got', 'You have what you came for.'))
        sc[rid + 'v'] = _sc(vt, [{'Text': 'Take it.', 'Do': vdo, 'Goto': rid}])
        sc[rid + 'b'] = _sc(['You back off. The way you came is still open.'], [{'Text': 'Go on to the next room.' if nxt else 'Leave.', 'Goto': nxt or exit_to},
                                                                             {'Text': 'Get out of here.', 'Goto': exit_to}])
        sc[rid + 'w'] = _sc(['Not quietly enough.'], [{'Text': 'Fight!', 'Goto': rid}])
        sc[rid + 'm'] = _sc(['The notes are a map, half of it, and a warning: "%s"' % pick(['Do not trust the lights in the lower rooms.', 'The best of it is at the back. So is the thing that lives there.',
                                                                                          'We left the key card under the third tile.', 'If you read this, we did not make it. Take the water.'])],
                            [{'Text': 'Keep the map.', 'Do': {'give': {'Map scrap': 1, 'Water': 1}, 'xp': 15 * lv, 'flag': done}, 'Goto': rid}])
    return ent


def site_from_road(state, terrain, region, exit_to, night=False):
    return site(state, 'e-s', exit_to, region, terrain)


# ------------------------------------------------------------------ odd jobs: side quests from parts

PATRONS = ['a widow who keeps bees on a roof', 'a scrap boss with gold teeth', 'a hedge doctor', 'a Last Signal priest', 'a caravan master',
           'a Seed-Keeper with dirt to the elbows', 'a frightened kid', 'an old soldier with one good eye', 'a schoolteacher with no school left',
           'a beast-kin elder', 'a machine who runs the town clock', 'a farmer whose son went to the ruins']
TASKS = [('fetch', 'bring back %s from %s', ['a box of medicine', 'a crate of seed stock', 'a radio part', 'an Old World ledger', 'a sealed water filter', 'a child\'s music box']),
         ('rescue', 'find %s, last seen heading to %s', ['a lost scavenger', 'a runaway apprentice', 'a missing courier', 'two kids who went exploring']),
         ('clear', 'clear %s out of %s', ['a nest of something', 'squatters who shoot first', 'a broken machine that will not stop']),
         ('hunt', 'hunt down %s that has been taking livestock out %s', ['a beast'])]
COMPLICATIONS = ['Someone else wants it too.', 'The place is hotter with the Glow than they said.', 'The patron is not telling you everything.',
                 'It has to be done before the next storm.', 'A rival crew left yesterday.', '']
TRUTH = ['true', 'true', 'half', 'false']


def make_job(state, town=None, region=None, source=None):
    g = store(state)
    n = uid(state)
    kind, pattern, objs = pick(TASKS)
    obj = pick(objs)
    sk = pick(SITE_ROLL[:12])
    place = 'an old %s %s' % (sk, pick(['two days out', 'out past the dry river', 'a day toward the hills', 'near the dead highway']))
    lv = level(state)
    pay = 10 + 8 * lv + 4 * tier(state)
    patron = pick(PATRONS)
    truth = pick(TRUTH) if source else 'true'
    job = {'N': n, 'Day': state['Day'], 'Kind': kind, 'Site': sk, 'Obj': obj, 'Patron': patron, 'Town': town, 'Region': region, 'Pay': pay, 'Truth': truth,
           'Quest': 'odd-job-%d' % n, 'Days': rng.randint(1, 2), 'Complication': pick(COMPLICATIONS), 'Source': source or ''}
    if kind == 'hunt':
        c = pick(pool(state, region, None))
        job['Foe'] = c['Id']
        job['Text'] = 'Hunt down a %s that has been taking livestock, %s.' % (c['Name'].lower(), place.split(' ', 3)[-1])
    else:
        job['Text'] = (pattern % (obj, place)).capitalize() + '.'
    job['Title'] = '%s (for %s)' % (job['Text'].rstrip('.'), patron)
    job['Rumour'] = 'that %s needs someone to %s Pay is %d scrap, or so they say.' % (patron, job['Text'][0].lower() + job['Text'][1:], pay)
    g['Jobs'][str(n)] = job
    return job


def job_scenes(state, job, home):
    """The scenes of one job: setting out, the site, the end. home = where to go back to."""
    from . import game
    n = job['N']
    p = 'j%d-' % n
    sc = scenes(state)
    job['Home'] = home
    q = job['Quest']
    flag = 'gm-job-%d-got' % n
    back = 'gm:' + p + 'back'
    if job['Kind'] == 'hunt':
        c = rules.get('Creatures', job['Foe'])
        k = max(1, group(state, c))
        sc[p + 'go'] = _sc(['You follow the tracks: %s' % job['Text']], [{'Text': 'Set out (%d day%s).' % (job['Days'], '' if job['Days'] == 1 else 's'),
                                                                            'Travel': {'To': 'gm:' + p + 'lair', 'Days': job['Days'], 'Terrain': 'ruins'}},
                                                                           {'Text': 'Not yet.', 'Goto': home}])
        sc[p + 'lair'] = _sc(['You find its lair: bones, tufts of fur, a smell like wet iron. It is home.', c.get('Text', ''), job['Complication']],
                             [_fight('Finish it.', [[c['Id'], k]], p + 'back', home, windo={'flag': flag, 'xp': 30 * level(state)}),
                              _ck('Set a trap first (Survival), then strike.', 'Survival', 13, p + 'trap', p + 'lair2', what='set a trap')])
        sc[p + 'trap'] = _sc(['The trap bites. It is hurt and furious.'], [_fight('Finish it.', [[c['Id'], max(1, k - 1)]], p + 'back', home, windo={'flag': flag, 'xp': 40 * level(state)})])
        sc[p + 'lair2'] = _sc(['It smells the trap and comes for you instead.'], [_fight('Fight!', [[c['Id'], k]], p + 'back', home, windo={'flag': flag})])
    else:
        objective = {'Text': {'fetch': 'And there it is: %s.' % job['Obj'], 'rescue': 'And there, tied up or trapped: %s, alive.' % job['Obj'],
                              'clear': 'This is where they nest. Clear it and the job is done.'}[job['Kind']],
                     'Do': {'flag': flag}, 'Got': 'Job done. Time to get paid.'}
        if job['Truth'] == 'false':
            objective = {'Text': 'There is nothing here like you were told. The rumour was wrong, or a lie.', 'Do': {'flag': flag}, 'Got': 'At least the place had loot.'}
        site(state, p + 's', back, job.get('Region'), None, kind=job['Site'], objective=objective)
        sc[p + 'go'] = _sc(['%s %s' % (job['Text'], job['Complication'])],
                           [{'Text': 'Set out (%d day%s).' % (job['Days'], '' if job['Days'] == 1 else 's'), 'Travel': {'To': 'gm:' + p + 's0', 'Days': job['Days'], 'Terrain': 'ruins'}},
                            {'Text': 'Not yet.', 'Goto': home}])
    from . import seams                               # AF-40 step 3 (G1): the Comers' places cut work pay
    paid = {'quest': {q: 'done'}, 'give': {'Scrap': seams.pay(state, job['Pay'] if job['Truth'] != 'false' else job['Pay'] // 3, job.get('Region'), _knots())}, 'xp': 40 * level(state), 'flag': 'gm-jobdone-%d' % n}
    if job['Truth'] == 'half':
        paid['give']['Scrap'] = seams.pay(state, job['Pay'] // 2, job.get('Region'), _knots())
    sc[p + 'back'] = _sc(['It is done. %s' % ('The patron will want to hear it.' if job['Truth'] == 'true' else 'Whatever the truth of the rumour, you did the work.')],
                         [{'Text': 'Head home and collect (%d day%s).' % (job['Days'], '' if job['Days'] == 1 else 's'), 'If': {'flag': flag},
                           'Travel': {'To': 'gm:' + p + 'paid', 'Days': job['Days'], 'Terrain': 'ruins'}},
                          {'Text': 'Head home.', 'If': {'noflag': flag}, 'Goto': home}])
    sc[p + 'paid'] = _sc(['Back where it started, %s counts out what was promised%s.' % (job['Patron'], '' if job['Truth'] == 'true' else ', or what they can spare')],
                         [{'Text': 'Take the pay.', 'Do': paid, 'Goto': home}])
    return p + 'go'


def board(state, town, region, home):
    """A town's odd-jobs board: three jobs made from parts, fresh each day."""
    sc = scenes(state)
    g = store(state)
    key = 'b-%s' % town
    if g.get('BoardDay', {}).get(town) != state['Day'] or key not in sc:
        clear(state, key)
        ch = []
        for _ in range(3):
            job = make_job(state, town=town, region=region)
            job['Home'] = home
            ch.append({'Text': job['Title'] + '. Pay %d scrap.' % job['Pay'], 'Job': job['N']})
        ch.append({'Text': 'Nothing here for you today.', 'Goto': home})
        sc[key] = _sc(['A board of odd jobs, nailed up by whoever had a nail. Notes in many hands, some hopeful, some desperate. New ones go up every day.'], ch)
        g.setdefault('BoardDay', {})[town] = state['Day']
    return key


def explore(state, town, region, terrain, home):
    """Head out from town to search a building nearby (a day out and back)."""
    return site(state, 'x-', home, region, terrain)


# ------------------------------------------------------------------ the day's talk: a town event, once a day per town

TOWN = [
    ('market', 'It is market day. Stalls you have never seen are set up in the square, and prices are soft.',
     [{'Text': 'Browse the visiting stalls.', 'Shop': 'wayside'}]),
    ('caravan', 'A caravan has come in, dusty and loud, with news from three regions and a cart of Old World odds and ends.',
     [{'Text': 'See the Old World odds and ends.', 'Shop': 'relics'}]),
    ('brawl', 'A brawl spills out of a doorway: two scavengers and a dispute about a dead man\'s boots.',
     [{'check': ('Persuade', 12, 'You talk them apart. One of them buys you a drink, the other gives you the boots\' laces, which is something.', {'xp': 1, 'give': {'Scrap': 3}})},
      {'check': ('Intimidate', 13, 'One look and they both find somewhere else to be.', {'xp': 1})}]),
    ('sick', 'A fever is going round. The healer is run off their feet and asking anyone with steady hands to help.',
     [{'check': ('Medicine', 12, 'You work a long day at the healer\'s side. People will remember your face.', {'xp': 2, 'give': {'Healing herbs': 2}})}]),
    ('stranger', 'A stranger with a sunburnt face sits alone, a map spread under one hand, watching the door.',
     [{'job': True}]),
    ('storm', 'A storm is coming. The whole town is roping down roofs and hauling in washing, and every hand helps.',
     [{'check': ('Athletics', 11, 'You haul and tie until the wind goes over. Somebody feeds you after.', {'xp': 1, 'give': {'Jerky': 2}})}]),
    ('wedding', 'There is a wedding: two families, one goat, too much home brew. Everyone is invited, including you.',
     [{'Text': 'Dance, eat, forget the road for an evening.', 'Do': {'hp': 4}}]),
    ('recruiter', 'A recruiter from a faction is in town, buying drinks and asking about you by name.',
     [{'check': ('Persuade', 12, 'You trade stories and leave on good terms. Doors open a little wider for you now.', {'xp': 1})}]),
    ('thief', 'Somebody shouts "thief!" and a small figure darts past with a bag that is not theirs.',
     [{'check': ('Athletics', 12, 'You catch the bag (and let the kid go). The owner pays you for your trouble.', {'xp': 1, 'give': {'Scrap': 6}})},
      {'check': ('Perception', 13, 'You see where the kid dumps the bag, and return it. The owner is grateful.', {'xp': 1, 'give': {'Scrap': 6}})}]),
    ('quiet', 'A quiet day. Dust, chores, someone singing badly. Not every day needs to be a story.', []),
]


def town_event(state, town, region, home):
    sc = scenes(state)
    key = 'tv-%s' % town
    g = store(state)
    if g.get('TalkDay', {}).get(town) == state['Day'] and key in sc:
        return key
    clear(state, key)
    lv = level(state)
    r = rng.randint(0, len(TOWN) - 1)
    if (state.get('Sky') or {}).get('Kind') in ('storm', 'blizzard', 'saltstorm', 'dust', 'glowstorm', 'hail'):
        r = next(i for i, t in enumerate(TOWN) if t[0] == 'storm')
    kind, text, acts = TOWN[r]
    ch = []
    for i, a in enumerate(acts):
        if 'check' in a:
            sk, dc, ok, do = a['check']
            do = dict(do)
            do['xp'] = do.get('xp', 1) * 20 * lv
            sc['%s-ok%d' % (key, i)] = _sc([ok], [{'Text': 'Good.', 'Do': dict(do, flag='%s-%s-%d' % (GM, key, state['Day'])), 'Goto': home}])
            sc['%s-no%d' % (key, i)] = _sc(['It does not go your way. Tomorrow is another day.'], [{'Text': 'Shrug it off.', 'Do': {'flag': '%s-%s-%d' % (GM, key, state['Day'])}, 'Goto': home}])
            c = _ck('Step in (%s).' % sk, sk, dc + tier(state), '%s-ok%d' % (key, i), '%s-no%d' % (key, i), what='step in')
            c['If'] = {'noflag': '%s-%s-%d' % (GM, key, state['Day'])}
            ch.append(c)
        elif a.get('job'):
            job = make_job(state, town=town, region=region, source=name())
            job['Home'] = home
            sc[key + '-map'] = _sc(['"You look like someone who goes places," the stranger says. "Here is one: %s"' % job['Rumour']],
                                   [{'Text': 'Take the job.', 'Job': job['N']},
                                    {'Text': 'Not for me.', 'Goto': home}])
            ch.append({'Text': 'Sit down across from the stranger.', 'Goto': key + '-map'})
        else:
            ch.append(dict(a, Goto=a.get('Goto', key)) if 'Shop' in a else dict(a, Goto=home))
    ch.append({'Text': 'Back to what you were doing.', 'Goto': home})
    w = sky.WEATHER.get((state.get('Sky') or {}).get('Kind'), {})
    sc[key] = _sc(['Day %d, %s. %s' % (state['Day'], sky.season(state['Day'])[1], ('Outside: %s.' % w['Name']) if w else ''), text], ch)
    g.setdefault('TalkDay', {})[town] = state['Day']
    return key


# ------------------------------------------------------------------ living off the land: hunt, gather and find water at camp

# terrain: (hunt DC, gather DC, water DC)
FORAGE = {'ruins': (14, 13, 15), 'glass hills': (16, 16, 17), 'deep woods': (11, 10, 11), 'rail line': (13, 12, 13), 'river': (12, 11, 8),
          'lake shore': (11, 11, 8), 'hill country': (12, 12, 13), 'salt flats': (18, 17, 19), 'snowfields': (16, 18, 10)}


def forage(state, terrain, how):
    """how: 'hunt' (meat, and the chance of getting hurt: the hunted bite back) or 'gather' (plants and water, safer).
    One Survival roll; the margin decides: well short and you come back hurt and empty-handed, short and empty-handed,
    on the mark you eat but pay for it in blood, and the better you beat it the less it costs."""
    from . import dice, game
    hunt_dc, gather_dc, water_dc = FORAGE.get(terrain, (13, 12, 13))
    who = max(game.alive(state), key=lambda m: sum(p[0] for p in rules.skill_parts(m, 'Survival')))
    parts = list(rules.skill_parts(who, 'Survival'))
    if how == 'hunt' and who['Role'] in ('warden', 'rover'):
        parts.append((2, 'hunter\'s eye'))
    dc = (hunt_dc if how == 'hunt' else gather_dc) + rules.difficulty_dc(state) + sky.mod(state, 'Forage')
    roll, note = rules.d20(1 if rules.has_adv(who, 'Survival') else 0)
    tot = dice.total(roll, parts)
    m = tot - dc
    lines = dice.note('%s: Survival (%s, %s): d20 %d%s %s = %d vs DC %d.' % (who['Name'], 'hunting' if how == 'hunt' else 'gathering', terrain, roll, note, dice.bonus_text(parts), tot, dc))
    give = {}
    hurt = 0
    if m <= -6:
        hurt = d(max(1, (-m - 5)), 4)
        lines.append('Nothing, and the land takes its price: %s comes back torn up (%d damage).' % (who['Name'], hurt))
    elif m < 0:
        lines.append('Nothing worth eating. You come back tired and empty-handed.')
    else:
        n = len(game.alive(state))
        if how == 'hunt':
            give['Jerky'] = n + max(0, m // 2)
            hurt = 0 if m >= 3 else d(3 - m, 4)
            lines.append('Meat for everyone%s.' % ('' if not hurt else ', but the prey fought back (%d damage)' % hurt))
        else:
            give['Healing herbs'] = 1 if m >= 3 else 0
            give['Jerky'] = max(1, n // 2)
        if tot >= water_dc + rules.difficulty_dc(state) + sky.mod(state, 'Forage') - 3 * sky.mod(state, 'FillWater'):
            give['Water'] = n + (1 if m >= 3 else 0)
            lines.append('You find water, too: a seep, a cistern, a clean puddle under a rock.')
        give = {k: v for k, v in give.items() if v}
    if hurt:
        who['Hp']['cur'] = max(1, who['Hp']['cur'] - hurt)
    do = {'give': give} if give else {}
    if m >= 0:
        do['xp'] = 10 * level(state)
    return lines + (game.effects(state, do) if do else [])


# ------------------------------------------------------------------ settlements met on the road: made from parts
# A settlement has a way of life, a size, six qualities (how strong, mobile, hardy, learned, watchful and well led it is),
# a few specialties, some features (walls, power, a well...) and two traits that colour how it treats strangers.

SETTLE_KIND = [(3, 'nomad camp', 'a camp of carts and hide tents that will be somewhere else next month'),
               (8, 'old town', 'an old town patched together from Old World houses, as stubborn as its people'),
               (13, 'new town', 'a new town of fresh timber and hope, built where nothing stood ten years ago'),
               (16, 'specialist town', 'a town that lives by one trade and talks of little else'),
               (20, 'frontier post', 'a frontier post: a stockade, a watchtower and people who sleep with their boots on')]
SETTLE_PART = ['Hollow', 'Ford', 'Rest', 'Gate', 'Well', 'Reach', 'Stead', 'Crossing', 'Mill', 'Hold', 'Bend', 'Spring', 'Market', 'Lantern']
SETTLE_PRE = ['Tin', 'Copper', 'Ash', 'Glass', 'Rust', 'Bramble', 'Tinder', 'Salt', 'Mule', 'Owl', 'Cinder', 'Pale', 'Second', 'Old Road', 'Dry', 'Bell']
# specialties: name, shop, service
SPECIALTY = [('farming', 'settle-farm', 'food'), ('healing', 'settle-meds', 'heal'), ('smithing', 'settle-arms', None), ('tinkering', 'settle-tech', 'charge'),
             ('salvage', 'settle-salvage', None), ('water-finding', 'settle-farm', 'water'), ('glow-cleansing', 'settle-meds', 'rads'), ('trading', 'wayside', None),
             ('beast-taming', 'settle-farm', None), ('old-lore', 'relics', 'lore')]
FEATURES = ['a wall of stacked cars', 'a deep clean well', 'a windmill that still turns', 'a watchtower with a bell', 'a greenhouse of salvaged glass',
            'a forge that never goes out', 'a working radio', 'a shrine to something nobody will name', 'a ditch full of sharpened stakes', 'a still that makes fuel and worse',
            'solar panels on every roof', 'a schoolroom', 'a clinic with a real bed', 'a market square', 'a lookout drone, mended a hundred times']
# traits: name, reaction modifier, price modifier (% better), words
TRAITS = [('friendly', 2, 5, 'People wave before they know who you are.'), ('suspicious', -2, -5, 'Every door has two bolts and every face has questions.'),
          ('generous', 1, 10, 'They feed strangers first and ask later.'), ('frugal', 0, -5, 'Nothing is wasted, and nothing is cheap.'),
          ('pious', 0, 0, 'Prayers at every meal, to a god with no name you know.'), ('rowdy', -1, 0, 'Someone is always singing, fighting or both.'),
          ('orderly', 0, 0, 'Clean streets, posted rules, and a fine for spitting.'), ('fearful', -1, 0, 'They look past you, at the road, at whatever you might have brought.'),
          ('proud', -1, -5, 'They will tell you, unasked, that this is the best town in the world.'), ('curious', 2, 0, 'Children follow you, asking what you are.'),
          ('pro-technology', 1, 0, 'Old World things are treasured here; tinkers are honoured.'), ('anti-technology', -1, 0, 'They smash Old World things on sight, and eye your pack.'),
          ('mutant-friendly', 1, 0, 'Changed folk and beast-kin walk here with nobody staring.'), ('pure-blooded', -1, 0, 'They check your eyes and your hands at the gate.'),
          ('mercantile', 0, 10, 'Everything here has a price, and the price is fair.'), ('feudal', -1, 0, 'A boss owns the well, and everyone owes the boss.')]


def settlement(state, terrain, region, exit_to, night=False):
    """A settlement met on the road: generated, named, with its own mood, trade, services and work."""
    from . import game
    lv = level(state)
    r = rng.randint(1, 20)
    kind, look = next((k, l) for top, k, l in SETTLE_KIND if r <= top)
    size = rng.randint(1, 4) if kind == 'nomad camp' else rng.randint(1, 10)
    people = {1: 'a few dozen', 2: 'about a hundred', 3: 'a couple of hundred', 4: 'a few hundred', 5: 'about five hundred', 6: 'a thousand or so',
              7: 'a couple of thousand', 8: 'several thousand', 9: 'ten thousand', 10: 'more than anyone has counted'}[size]
    q = {k: sorted(rng.randint(1, 6) for _ in range(4))[1:] for k in ('Force', 'Mobility', 'Resilience', 'Learning', 'Awareness', 'Command')}
    q = {k: sum(v) for k, v in q.items()}
    nspec = max(1, min(4, (2 if kind in ('nomad camp', 'specialist town', 'frontier post') else 1) + (q['Learning'] - 10) // 3))
    specs = []
    while len(specs) < nspec:
        sp = pick(SPECIALTY)
        if sp not in specs:
            specs.append(sp)
    feats = []
    for _ in range(min(5, 1 + size // 3)):
        f = pick(FEATURES)
        if f not in feats:
            feats.append(f)
    t1 = pick(TRAITS)
    t2 = pick([t for t in TRAITS if t is not t1 and {t[0], t1[0]} not in ({'friendly', 'suspicious'}, {'generous', 'frugal'}, {'pro-technology', 'anti-technology'}, {'mutant-friendly', 'pure-blooded'})])
    nm = '%s %s' % (pick(SETTLE_PRE), pick(SETTLE_PART))
    g = store(state)
    g.setdefault('Towns', [])
    if nm not in g['Towns']:
        g['Towns'].append(nm)
    # the gate: a reaction roll, the town's traits and the party's make-up
    extra = t1[1] + t2[1] - min(4, state.get('Notoriety', 0) // 2)
    if any(c['Origin'] in ('changed', 'beast') for c in game.alive(state)):
        extra += 1 if 'mutant-friendly' in (t1[0], t2[0]) else (-2 if 'pure-blooded' in (t1[0], t2[0]) else 0)
    mood, mood_text, roll = reaction(state, max(-1, min(4, best_mod(state, 'Persuade') // 2)), extra)
    base = 'e-v'
    sc = scenes(state)
    deal = t1[2] + t2[2]
    head = ['You come on %s, %s: %s. %s live here.' % (nm, kind, look, people[0].upper() + people[1:]),
            'You see %s.' % (', '.join(feats[:-1]) + (' and ' if len(feats) > 1 else '') + feats[-1]),
            '%s %s' % (t1[3], t2[3]),
            '[Known for: %s. Traits: %s, %s. Force %d, Watch %d, Learning %d.]' % (', '.join(s[0] for s in specs), t1[0], t2[0], q['Force'], q['Awareness'], q['Learning']),
            roll]
    if mood == 'hostile':
        sc[base] = _sc(head + ['The gate stays shut. A voice from the wall: "Keep walking."'],
                       [_ck('Talk your way in.', 'Persuade', 12 + q['Command'] // 4, base + '-in', base + '-no', what='talk your way in'),
                        _ck('Show them you are worth trading with (trade goods, a good story).', 'Lore', 13, base + '-in', base + '-no', what='prove your worth'),
                        {'Text': 'Keep walking.', 'Goto': exit_to}])
        sc[base + '-no'] = _sc(['A warning shot kicks up dust at your feet.'], [{'Text': 'Keep walking.', 'Goto': exit_to}])
    else:
        sc[base] = _sc(head + [{'wary': 'They let you in, and somebody follows you everywhere.', 'indifferent': 'They let you in and leave you to it.',
                                'curious': 'They throw the gate open and someone presses a cup of water into your hand.'}[mood]],
                       [{'Text': 'Go in.', 'Goto': base + '-in'}, {'Text': 'Pass by.', 'Goto': exit_to}])
    ch = []
    for name_, shop, service in specs:
        ch.append({'Text': 'Trade with the %s folk.' % name_, 'Shop': shop})
        if service == 'heal':
            ch.append({'Text': 'Pay the healer to patch everyone up (6 scrap).', 'If': {'item': 'Scrap'}, 'Do': {'take': {'Scrap': 6}, 'heal': True}, 'Goto': base + '-in'})
        if service == 'rads':
            ch.append({'Text': 'Sit in the cleansing house and sweat the Glow out (5 scrap).', 'If': {'item': 'Scrap'}, 'Do': {'take': {'Scrap': 5}, 'rads': -10}, 'Goto': base + '-in'})
        if service == 'water':
            ch.append({'Text': 'Fill every bottle at the water-finders\' well (2 scrap).', 'If': {'item': 'Scrap'}, 'Do': {'take': {'Scrap': 2}, 'give': {'Water': 3 * len(game.alive(state))}}, 'Goto': base + '-in'})
        if service == 'charge':
            ch.append({'Text': 'Have the tinkers charge a power cell for you (4 scrap).', 'If': {'item': 'Scrap'}, 'Do': {'take': {'Scrap': 4}, 'give': {'Power cell': 1}}, 'Goto': base + '-in'})
        if service == 'lore':
            ch.append(_ck('Ask the lore-keepers about the devices you carry.', 'Lore', 12, base + '-lore', base + '-in', what='learn from the lore-keepers'))
            ch[-1]['If'] = {'noflag': 'gm-e-v-lore'}          # 1.9.66 (GEM-508): they pay for it once
    ch.append({'Text': 'Rent a corner to sleep in (3 scrap): a long rest.', 'If': {'item': 'Scrap'}, 'Do': {'take': {'Scrap': 3}}, 'Rest': 'long', 'Goto': base + '-in'})
    job = make_job(state, town=nm, region=region, source=nm)
    job['Patron'] = '%s of %s' % (job['Patron'], nm)
    ch.append({'Text': 'Ask if anyone here needs help.', 'Goto': base + '-job'})
    ch.append({'Text': 'Move on.', 'Goto': exit_to})
    sc[base + '-in'] = _sc(['Inside %s.%s' % (nm, (' Prices here run %d%% %s.' % (abs(deal), 'kind' if deal > 0 else 'dear')) if deal else '')], ch)
    sc[base + '-lore'] = _sc(['An old woman turns your finds over in her hands and tells you what she remembers of them. It helps.'],
                             [{'Text': 'Thank her.', 'Do': {'xp': 25 * lv, 'flag': 'gm-e-v-lore'}, 'Goto': base + '-in'}])
    sc[base + '-job'] = _sc(['"There is something," says someone at the well: %s' % job['Rumour']],
                            [{'Text': 'Note it down (an odd job; follow it up from any town).', 'Do': {'quest': {job['Quest']: 'open'}}, 'Goto': base + '-in'},
                             {'Text': 'Not now.', 'Goto': base + '-in'}])
    _ = deal
    return base


# ------------------------------------------------------------------ connections: jobs lead to jobs, and jobs left alone go bad

FOLLOWUPS = ['"You did well. There is one more thing, if you are willing," says %s, and lowers their voice.',
             'Word of the job gets around. %s passes on a name: someone else needs the same kind of help.',
             'What you brought back raises a new question, and %s wants it answered.',
             'Somebody did not like what you did for %s. They are making trouble now, and it needs dealing with.']


def connections(state):
    """After each command: finished jobs may lead on to new ones; jobs left too long fall through. Returns lines."""
    from . import game, pulse
    g = state.get('GM') or {}
    out = []
    # forget day-marks older than yesterday (once-a-day options)
    day = state['Day']
    keep = []
    for f in state['Flags']:
        if f.startswith(('forage-day-', 'sky-day-', 'call-day-', 'talk-')):
            try:
                if int(f.rsplit('-', 1)[1]) < day - 1:
                    continue
            except ValueError:
                pass
        keep.append(f)
    if len(keep) != len(state['Flags']):
        state['Flags'][:] = keep
    for f in [f for f in state['Flags'] if f.startswith('gm-jobdone-')]:
        state['Flags'].remove(f)
        n = f.split('-')[-1]
        job = g.get('Jobs', {}).get(n)
        if job and rng.randint(1, 5) <= 2:
            nj = make_job(state, town=job.get('Town'), region=job.get('Region'), source=job['Patron'])
            nj['Patron'] = job['Patron']
            nj['Truth'] = 'true'
            out.append('CONNECTION: ' + pick(FOLLOWUPS) % job['Patron'] + ' (A new odd job: %s. Follow it up from any town.)' % nj['Text'].rstrip('.'))
            state['Quests'][nj['Quest']] = 'open'
    for n, job in list(g.get('Jobs', {}).items()):
        if state['Quests'].get(job['Quest']) == 'open' and state['Day'] - int(job.get('Day', state['Day'])) > 14:
            del state['Quests'][job['Quest']]
            out.append('Word reaches you: the odd job for %s fell through. Nobody came, and they stopped waiting.' % job['Patron'])
            if job.get('Town') in (state.get('Pulse') or {}):
                pulse.push(state['Pulse'][job['Town']], 'Mood', -1, 0)
        if state['Quests'].get(job['Quest']) is None and state['Day'] - int(job.get('Day', state['Day'])) > 30:
            del g['Jobs'][n]
            clear(state, 'j%s-' % n)
    return out


# ------------------------------------------------------------------ which way: the old highway, the back roads, or cross-country

def route(state, tv, home):
    """Choose a route before a long trip: faster and busier, or slower and stranger."""
    sc = scenes(state)
    d = int(tv.get('Days', 2))
    base = dict(tv)
    sc['route'] = _sc(['Which way? The old highway is quick and busy: traders, patrols, and raiders who charge tolls. The back roads are the usual way. '
                       'Cross-country is slow and lonely, but the wild hides ruins and strange things nobody has picked over.'],
                      [{'Text': 'The old highway (%d day%s; more travellers and tolls).' % (max(1, d - 1), '' if d - 1 == 1 else 's'), 'Travel': dict(base, Days=max(1, d - 1), Route='highway')},
                       {'Text': 'The back roads (%d days).' % d, 'Travel': dict(base, Route='road')},
                       {'Text': 'Cross-country (%d days; fewer people, more ruins and strange finds).' % (d + 1), 'Travel': dict(base, Days=d + 1, Route='wild')},
                       {'Text': 'Not yet.', 'Goto': home}])
    return 'route'


# ------------------------------------------------------------------ around town: the town's own goings-on in one place

def around(state, town, name, home):
    from . import pulse
    sc = scenes(state)
    store(state)['Around'] = {'Town': town, 'Home': home}
    t = pulse.tick(state, town) if town in pulse.towns() else None
    ch = []
    if t is not None:
        flag = '  (CRISIS: the town needs help)' if t.get('Crisis') else ('  (warning signs)' if pulse.warning(t) else '')
        ch.append({'Text': 'How is %s doing? (the town\'s pulse)%s' % (name, flag), 'Cmd': 'gm pulse'})
    ch.append({'Text': 'Catch the day\'s talk (something new happens each day).', 'Cmd': 'gm talk'})
    ch.append({'Text': 'Read the odd-jobs board (new jobs every day).', 'Cmd': 'gm board'})
    ch.append({'Text': 'Search a ruined building nearby (a day out; anything could be inside).', 'Cmd': 'gm explore'})
    for n, j in sorted(store(state)['Jobs'].items(), key=lambda kv: int(kv[0])):
        if state['Quests'].get(j['Quest']) == 'open' and j.get('Source'):
            ch.append({'Text': 'Follow up the rumour: %s' % j['Text'], 'Cmd': 'gm job %s' % n})
    ch.append({'Text': 'Back.', 'Goto': home})
    line = pulse.report(state, town, name)[1] if t is not None else ''
    sc['around'] = _sc(['Around %s. %s' % (name, line)], ch)
    return 'around'


def _knots():
    """AF-40 step 4: the Knot table (game.knots; imported late, game imports gm)."""
    from . import game
    return game.knots()
