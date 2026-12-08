"""sky.py - the weather: seasons, climates and weather systems that roll in, settle and move on.

The year turns through four seasons of 30 days (the Thaw, High Sun, the Ashfall, the Long Dark). Each terrain has a
climate. Weather is a system with a life: it rolls in, lasts a few days, and gives way to what that climate and season
make likely next. A ruin-hopper in the Ashfall season sees grey ash drifting down like snow; the salt flats in High Sun
bake; the snowfields in the Long Dark kill the careless.

Weather touches everything on the road:
- water: heat makes you drink twice; rain fills your bottles
- speed: a tailwind gains a day; a blizzard or a lost day costs one
- the way: fog, dust, snow and ash need a Survival check to keep your bearings
- harm: acid rain, hail and cold (a warm coat or a good shelter helps; the best of you makes a shelter roll to halve it)
- the Glow: glowstorms and hot ash
- encounters: storms keep travellers home and hide stalkers; fog makes everyone harder to see
- foraging: rain makes water easy to find; heat and snow make everything harder
All of it shown, all of it rolled with the game's dice."""
from . import rng, rules

SEASONS = [('the Thaw', 'Meltwater runs in every ditch, and green comes back to the ash.'),
           ('High Sun', 'The long hot days. Water is worth more than scrap.'),
           ('the Ashfall', 'The season the world is named for: grey ash drifts down from the north like slow snow.'),
           ('the Long Dark', 'Short days, long cold nights, and the roads go quiet.')]
SEASON_DAYS = 30

# terrain -> climate
CLIMATE = {'ruins': 'temperate', 'rail line': 'temperate', 'river': 'wet', 'lake shore': 'wet', 'deep woods': 'wet', 'hill country': 'temperate',
           'glass hills': 'hot', 'salt flats': 'hot', 'snowfields': 'cold'}

# weather kinds: words, effects. Water: water each per day; Speed: +1 a day gained, -1 a day lost; Nav: Survival DC to keep your way;
# Harm: dice of damage (a shelter roll halves it); Cold: CON save DC or 1d6 cold (a warm coat gives advantage);
# Glow: exposure; Spot: modifier to your watch; Enc: modifier to the encounter chance; Forage: modifier to forage DCs; FillWater: bottles filled
WEATHER = {
    'clear': {'Name': 'clear skies', 'Text': 'The sky is the colour of old tin, and nothing falls from it. A good day for walking.', 'Spot': 1},
    'overcast': {'Name': 'overcast', 'Text': 'A lid of grey cloud sits on the world. Flat light, no shadows, easy walking.'},
    'fog': {'Name': 'fog', 'Text': 'Fog lies in the low ground, white and thick. Shapes come and go in it.', 'Nav': 12, 'Spot': -4, 'Enc': 1},
    'rain': {'Name': 'rain', 'Text': 'Steady rain, the honest kind. Everything is wet, but your bottles fill.', 'Spot': -1, 'Forage': -2, 'FillWater': 1},
    'storm': {'Name': 'a thunderstorm', 'Text': 'Thunder walks the hills. Lightning finds the old steel and the tall trees.', 'Harm': '1d6', 'Spot': -2, 'Enc': -2, 'FillWater': 2},
    'heat': {'Name': 'a heatwave', 'Text': 'The sun hammers the road flat. Everyone drinks twice what they should.', 'Water': 2, 'Forage': 2},
    'scorch': {'Name': 'scorching heat', 'Text': 'Heat like an open oven. The road shimmers; the air tastes of hot metal.', 'Water': 3, 'Harm': '1d4', 'Forage': 3, 'Enc': -1},
    'wind': {'Name': 'a tailwind', 'Text': 'A hard wind pushes at your backs and fills your teeth with grit, but it moves you along.', 'Speed': 1},
    'dust': {'Name': 'a duststorm', 'Text': 'A brown wall of dust rolls over the land. You cannot see your own feet.', 'Nav': 13, 'Spot': -4, 'Enc': -1},
    'saltstorm': {'Name': 'a salt storm', 'Text': 'White salt whips off the flats and stings every bit of bare skin.', 'Nav': 14, 'Harm': '1d4', 'Spot': -4, 'Water': 2},
    'ash': {'Name': 'ashfall', 'Text': 'Grey ash drifts down like snow, soft and endless. It gets in the water, the food, the lungs.', 'Nav': 11, 'Spot': -2, 'Forage': 2},
    'hotash': {'Name': 'hot ash', 'Text': 'The ash coming down today is warm, and it glows faintly where it settles.', 'Glow': 1, 'Spot': -2, 'Forage': 3},
    'acid': {'Name': 'acid rain', 'Text': 'The rain stings. It smells like a battery. Everyone takes cover too late.', 'Harm': '1d4', 'Forage': 2},
    'glowstorm': {'Name': 'a glowstorm', 'Text': 'The clouds turn green and the air hums. A glowstorm passes over, and everything it touches shines.', 'Glow': 2, 'Enc': -2},
    'cold': {'Name': 'a cold snap', 'Text': 'Frost on everything by morning. Breath smokes; fingers stop working.', 'Cold': 11, 'Forage': 2},
    'snow': {'Name': 'snow', 'Text': 'Snow falls thick and quiet, and the world goes white and close.', 'Cold': 12, 'Nav': 12, 'Spot': -2, 'Forage': 3, 'FillWater': 1},
    'blizzard': {'Name': 'a blizzard', 'Text': 'A blizzard screams in. You can barely stand, never mind walk.', 'Cold': 15, 'Nav': 15, 'Speed': -1, 'Spot': -5, 'Enc': -3, 'Forage': 6},
    'hail': {'Name': 'hail', 'Text': 'Hail the size of knuckles drums down from a black cloud.', 'Harm': '1d6', 'Spot': -1},
    'aurora': {'Name': 'the green lights', 'Text': 'Green lights ripple across the night sky, and every Old World radio for miles mutters to itself.', 'Glow': 1, 'Spot': 1},
}

# what tends to come next: (climate, season index) -> weighted kinds. Unlisted seasons use the climate's default.
_BASE = {
    'temperate': {'clear': 6, 'overcast': 5, 'fog': 2, 'rain': 4, 'storm': 1, 'wind': 2, 'dust': 1, 'acid': 1, 'glowstorm': 1, 'hail': 1},
    'wet': {'clear': 4, 'overcast': 5, 'fog': 4, 'rain': 6, 'storm': 2, 'wind': 1, 'acid': 1, 'glowstorm': 1},
    'hot': {'clear': 6, 'heat': 5, 'scorch': 2, 'wind': 2, 'dust': 3, 'saltstorm': 2, 'glowstorm': 2, 'overcast': 1},
    'cold': {'clear': 4, 'overcast': 4, 'cold': 4, 'snow': 4, 'blizzard': 1, 'wind': 2, 'fog': 1, 'aurora': 1},
}
_SEASON = [  # season adjustments added to the climate's weights
    {'rain': 3, 'fog': 2, 'storm': 1, 'cold': 1},                       # the Thaw
    {'heat': 4, 'scorch': 2, 'storm': 2, 'dust': 2, 'clear': 2},        # High Sun
    {'ash': 6, 'hotash': 2, 'overcast': 2, 'wind': 1, 'acid': 1},       # the Ashfall
    {'cold': 4, 'snow': 3, 'blizzard': 1, 'overcast': 2, 'aurora': 1},  # the Long Dark
]


def season(day):
    i = ((int(day) - 1) // SEASON_DAYS) % 4
    return i, SEASONS[i][0], SEASONS[i][1], SEASON_DAYS - ((int(day) - 1) % SEASON_DAYS)


def _weights(climate, si):
    w = dict(_BASE.get(climate, _BASE['temperate']))
    for k, v in _SEASON[si].items():
        if k in ('snow', 'blizzard', 'cold') and climate == 'hot':
            continue
        if k in ('heat', 'scorch') and climate == 'cold':
            continue
        w[k] = w.get(k, 0) + v
    if climate == 'cold':
        w.pop('rain', None)
    return w


def _roll(state, climate):
    si = season(state['Day'])[0]
    w = _weights(climate, si)
    tot = sum(w.values())
    r = rng.randint(1, tot)
    for k, v in sorted(w.items()):
        r -= v
        if r <= 0:
            return k
    return 'clear'


def climate_of(terrain):
    return CLIMATE.get(terrain or 'ruins', 'temperate')


def today(state, terrain=None):
    """The weather now, moving it on if days have passed or the climate changed. Returns (kind id, weather dict, lines of news)."""
    sk = state.setdefault('Sky', {})
    climate = climate_of(terrain or sk.get('Terrain'))
    lines = []
    if terrain:
        sk['Terrain'] = terrain
    if sk.get('Day') != state['Day'] or sk.get('Climate') != climate or sk.get('Kind') not in WEATHER:
        changed = bool(sk.get('Climate')) and sk.get('Climate') != climate and not sk.get('Called')
        sk['Left'] = int(sk.get('Left', 0)) - max(0, state['Day'] - int(sk.get('Day', state['Day'])))
        if sk['Left'] <= 0 or changed or sk.get('Kind') not in WEATHER:
            old = sk.get('Kind')
            sk['Kind'] = _roll(state, climate)
            if sk['Kind'] == old:
                sk['Kind'] = _roll(state, climate)  # weather moves on more often than not
            heavy = sk['Kind'] in ('blizzard', 'scorch', 'saltstorm', 'glowstorm', 'storm', 'hail', 'acid')
            sk['Left'] = 1 if heavy else rng.randint(1, 3)
            if old and old != sk['Kind']:
                lines.append('The weather turns: %s.' % WEATHER[sk['Kind']]['Name'])
        sk['Day'] = state['Day']
        sk['Climate'] = climate
        sk.pop('Called', None)
        si, sname, stext, left = season(state['Day'])
        if sk.get('Season') != si:
            if 'Season' in sk:
                lines.append('The season turns: %s. %s' % (sname, stext))
            sk['Season'] = si
    return sk['Kind'], WEATHER[sk['Kind']], lines


def mod(state, key):
    """The current weather's modifier for one effect key (0 if none)."""
    sk = state.get('Sky') or {}
    return int(WEATHER.get(sk.get('Kind', 'clear'), {}).get(key, 0))


def describe(state):
    sk = state.get('Sky') or {}
    si, sname, _, left = season(state['Day'])
    w = WEATHER.get(sk.get('Kind'))
    return '%s (%d days left). %s' % (sname[0].upper() + sname[1:], left, ('Weather: %s.' % w['Name']) if w else '')


def forecast(state, terrain):
    """Read the sky: a Survival roll says what tomorrow brings (rolled now, so it comes true)."""
    from . import dice, game
    sk = state.setdefault('Sky', {})
    who = max(game.alive(state), key=lambda m: sum(p[0] for p in rules.skill_parts(m, 'Survival')))
    ok, lines = rules.check(state, who, 'Survival', 12, what='read the sky')
    if not ok:
        return lines + ['The clouds keep their secrets tonight.']
    # roll tomorrow now: if today's weather runs out, the next kind is fixed in advance
    if int(sk.get('Left', 1)) <= 1:
        sk['Next'] = _roll(dict(state, Day=state['Day'] + 1), climate_of(terrain))
        nxt = sk['Next']
    else:
        nxt = sk.get('Kind', 'clear')
    return lines + ['Tomorrow will bring %s.' % WEATHER[nxt]['Name']]


def apply_next(state):
    """If someone read the sky, tomorrow's weather is the one they saw."""
    sk = state.get('Sky') or {}
    if sk.get('Next') and int(sk.get('Left', 1)) <= 1:
        sk['Kind'] = sk.pop('Next')
        sk['Left'] = 1 + rng.randint(0, 1)
        sk['Day'] = state['Day']
        sk['Called'] = True
        return True
    sk.pop('Next', None)
    return False


def warm(c):
    if c['Inventory'].get('Fur cloak', 0) > 0:
        return True
    return (c.get('Equipped') or {}).get('armor') in ('Padded coat', "Traveler's coat", 'Hazard suit', 'Field harness', 'Mirror cloak', 'Orange suit, sealed tight') or c['Origin'] == 'machine'


def travel_effects(state, terrain):
    """Everything today's weather does to a day on the road. Returns (lines, extra water each, day delta)."""
    from . import game
    kind, w, lines = today(state, terrain)
    out = list(lines)
    out.append('[SKY] %s, %s. %s' % (season(state['Day'])[1], w['Name'], w['Text']))
    delta = 0
    if w.get('Speed', 0) > 0:
        delta -= 1
        out.append('You make a day\'s ground in half a day.')
    if w.get('Speed', 0) < 0:
        delta += 1
        out.append('You lose the day hunkered down.')
    if w.get('Nav'):
        who = max(game.alive(state), key=lambda m: sum(p[0] for p in rules.skill_parts(m, 'Survival')))
        ok, l2 = rules.check(state, who, 'Survival', w['Nav'], what='keep your way')
        out += l2
        if ok:
            out.append('You keep your bearings.')
        else:
            out.append('You walk in a circle for hours. The day is lost.')
            delta += 1
    if w.get('Harm') or w.get('Cold'):
        who = max(game.alive(state), key=lambda m: sum(p[0] for p in rules.skill_parts(m, 'Survival')))
        tarp = any(c['Inventory'].get('Oilskin tarp', 0) > 0 for c in game.alive(state))
        sheltered, l2 = rules.check(state, who, 'Survival', 12 - (5 if tarp else 0), what='find or make shelter' + (' (oilskin tarp)' if tarp else ''))
        out += l2
        for c in game.alive(state):
            if w.get('Harm'):
                d, shown = rules.roll_dice(w['Harm'])
                if sheltered:
                    d = d // 2
                if d:
                    c['Hp']['cur'] = max(1, c['Hp']['cur'] - d)
                    out.append('%s takes %d from the weather (%s%s). HP %d.' % (c['Name'], d, shown, ', halved by shelter' if sheltered else '', c['Hp']['cur']))
            if w.get('Cold') and not (sheltered and warm(c)):
                if c['Origin'] == 'machine':
                    continue
                dc = w['Cold'] - (2 if sheltered else 0) + min(4, int((state.get('Sky') or {}).get('ColdStreak', 0)))
                ok, l3 = rules.save_throw(state, c, 'CON', dc, what='the cold')
                if warm(c) and not ok:
                    ok, l3 = rules.save_throw(state, c, 'CON', dc, what='the cold (warm coat, second chance)')
                out += l3
                if not ok:
                    d, shown = rules.roll_dice('1d4')
                    c['Hp']['cur'] = max(1, c['Hp']['cur'] - d)
                    out.append('%s is chilled to the bone: %d (%s). HP %d.' % (c['Name'], d, shown, c['Hp']['cur']))
        if sheltered:
            out.append('Your shelter holds.')
    sk = state.setdefault('Sky', {})
    if w.get('Cold'):
        sk['ColdStreak'] = int(sk.get('ColdStreak', 0)) + 1
        if sk['ColdStreak'] > 1:
            out.append('Day %d of the cold: it gets into your bones (cold saves +%d DC).' % (sk['ColdStreak'], min(4, sk['ColdStreak'] - 1)))
    else:
        sk['ColdStreak'] = 0
    if w.get('FillWater'):
        n = w['FillWater'] * len([c for c in game.alive(state) if c['Origin'] != 'machine'])
        if n:
            game.effects(state, {'give': {'Water': n}})
            out.append('You set out every pot and bottle: +%d Water.' % n)
    return out, int(w.get('Water', 1)), int(w.get('Glow', 0)), delta


# ------------------------------------------------------------------ the broken world's own weather: strange phenomena
# Beyond rain and wind, the old wars left the land itself unsettled: wandering lodestones (patches of fierce magnetism
# that drift across the land, lit by aurora), clouds of leftover machine-dust still doing jobs nobody remembers, fracture
# zones where the ground shrugs, and vents of bad air. A d20 each road day; some lands are stranger than others.

PHENOMENA = {
    'lodestone': {'Name': 'a wandering lodestone', 'Text': 'Your compass spins, your teeth ache, and at dusk an aurora knots itself overhead: a wandering lodestone, drifting across the land.'},
    'nanohaze': {'Name': 'the hum', 'Text': 'The air shimmers and hums: a cloud of Old World machine-dust, still doing some job it was set to long ago.'},
    'tremor': {'Name': 'a tremor', 'Text': 'The ground shrugs. Dust jumps, old walls lean, and somewhere a ruin finally gives up.'},
    'vent': {'Name': 'a bad-air vent', 'Text': 'A crack in the earth breathes out something yellow that smells of eggs and pennies.'},
}
STRANGE_LAND = {'glass hills': 5, 'ruins': 3, 'hill country': 3, 'salt flats': 2, 'snowfields': 2}
_WHICH = {'glass hills': ['lodestone', 'nanohaze', 'vent', 'tremor'], 'ruins': ['nanohaze', 'tremor', 'nanohaze', 'vent'], 'hill country': ['tremor', 'tremor', 'vent', 'lodestone'],
          'salt flats': ['vent', 'lodestone', 'nanohaze'], 'snowfields': ['lodestone', 'lodestone', 'tremor']}
_HUM = [('It is a rain-maker swarm. A small private cloud follows you all day and drizzles into your open bottles.', {'give': {'Water': 4}}),
        ('It is a mender swarm, still looking for broken things. It finds your cuts and closes them.', {'hp': 6}),
        ('It is a cleaner swarm. It scrubs the Glow off your skin and leaves you pink and tingling.', {'rads': -5}),
        ('It is a salvage swarm, stripping metal. It takes the buckles off your packs before you outrun it.', {'take': {'Scrap': 4}}),
        ('It is a builder swarm with nothing left to build. It leaves a perfect little shelter of fused glass behind you.', {'xp': 20}),
        ('It is a seeding swarm. Flowers bloom in your footprints for a mile, and you pick seeds from your hair for days.', {'give': {'Seeds': 2}})]


def phenomenon(state, terrain):
    """Maybe something strange today. Returns lines."""
    from . import game
    odds = STRANGE_LAND.get(terrain, 1) + (2 if (state.get('Travel') or {}).get('Route') == 'wild' else 0)   # cross-country promises strange finds
    r = rng.randint(1, 20)
    if r > odds:
        return []
    kinds = _WHICH.get(terrain, ['nanohaze', 'tremor'])
    k = kinds[rng.randint(0, len(kinds) - 1)]
    p = PHENOMENA[k]
    out = ['[STRANGE] d20 %d: %s %s' % (r, p['Name'].capitalize() + '.', p['Text'])]
    game._moment(state, 'strange-land')
    if k == 'lodestone':
        for c in game.alive(state):
            if c['Origin'] == 'machine':
                ok, l2 = rules.save_throw(state, c, 'CON', 15, what='the lodestone')
                d, shown = rules.roll_dice('2d6')
                d = d // 2 if ok else d
                c['Hp']['cur'] = max(1, c['Hp']['cur'] - d)
                out += l2 + ['%s\'s workings howl: %d (%s). HP %d.' % (c['Name'], d, shown, c['Hp']['cur'])]
            else:
                ok, l2 = rules.save_throw(state, c, 'WIS', 13, what='the lodestone visions')
                out += l2
                if not ok:
                    out.append('%s sees things that are not there all day, and walks into a few that are.' % c['Name'])
                    c['Hp']['cur'] = max(1, c['Hp']['cur'] - 2)
            for k2 in list((c.get('Charges') or {}).keys()):
                if c['Charges'][k2] > 0:
                    c['Charges'][k2] -= 1
                    out.append('%s\'s %s loses a charge to the field.' % (c['Name'], k2.lower()))
    elif k == 'nanohaze':
        text, do = _HUM[rng.randint(0, len(_HUM) - 1)]
        out.append(text)
        out += game.effects(state, do)
    elif k == 'tremor':
        for c in game.alive(state):
            ok, l2 = rules.save_throw(state, c, 'DEX', 12, what='the tremor')
            out += l2
            if not ok:
                d, shown = rules.roll_dice('1d6')
                c['Hp']['cur'] = max(1, c['Hp']['cur'] - d)
                out.append('%s is thrown down: %d (%s). HP %d.' % (c['Name'], d, shown, c['Hp']['cur']))
        if rng.randint(1, 3) == 1:
            out.append('The quake has opened a crack in the hillside, and something Old World glints inside.')
            out += game.effects(state, {'give': {'Scrap': rng.randint(2, 6)}, 'xp': 10})
    elif k == 'vent':
        who = max(game.alive(state), key=lambda m: sum(p_[0] for p_ in rules.skill_parts(m, 'Survival')))
        ok, l2 = rules.check(state, who, 'Survival', 12, what='smell it in time')
        out += l2
        if ok:
            out.append('You smell it in time and go round, upwind.')
        else:
            for c in game.alive(state):
                if c['Origin'] == 'machine':
                    continue
                ok2, l3 = rules.save_throw(state, c, 'CON', 13, what='bad air')
                out += l3
                if not ok2:
                    d, shown = rules.roll_dice('1d8')
                    c['Hp']['cur'] = max(1, c['Hp']['cur'] - d)
                    out.append('%s retches and reels: %d (%s). HP %d.' % (c['Name'], d, shown, c['Hp']['cur']))
    return out


# ------------------------------------------------------------------ the old weather-minds: call tomorrow's weather

CALLABLE = ['clear', 'rain', 'wind', 'overcast']


def call_weather(state, kind):
    sk = state.setdefault('Sky', {})
    if kind not in CALLABLE:
        return ['The station does not know that one.']
    sk['Next'] = kind
    sk['Left'] = 1
    return ['You key the old code into the weather-mind\'s wristband. Far off, something old wakes and listens. Tomorrow will bring %s.' % WEATHER[kind]['Name']]
