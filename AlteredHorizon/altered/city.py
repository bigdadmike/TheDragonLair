"""city.py - a random cyberpunk city from a seed (owner 16:09: random cities, d20). Our own words only.
Same seed, same city. A city is districts joined by routes; each district has a power, a mood and a danger (1-5)."""
import random

FIRST = ['Neon', 'Rust', 'Glass', 'Ash', 'Copper', 'Static', 'Lantern', 'Hollow', 'Chrome', 'Tide']
SECOND = ['Reach', 'Sprawl', 'Stack', 'Basin', 'Harbor', 'Spire', 'Grid', 'Market', 'Yards', 'Heights']
POWERS = ['the Arcology Board', 'the Dock Unions', 'the Lantern Syndicate', 'the Free Clinics', 'the Transit Authority',
          'the Night Markets', 'the Old Families', 'the Open Channel']       # was the Signal Church: too near Ashfall's (Shakespeare 12-07)
MOODS = ['curfewed', 'festive', 'starving', 'booming', 'flooded', 'watched', 'feuding', 'quiet - too quiet']
CITY_NAMES = ['Meridian Low', 'New Calder', 'Saltgrid', 'Port Ostra', 'Lowmarch', 'Kessel Bay', 'Ironhaven', 'Port Halloran']   # Vantage is a Starfall world.
# Port Halloran is Altered Horizon's canonical starting city (FirstCity); Port Meridian sits across the Gate in Split Horizon 2.
# (Quill, GEM-203. Until Clock's GEM-204 rules on the start city, the seed still picks FirstCity from this list.)


def generate(seed, districts=8):
    r = random.Random('city|%s' % seed)
    names = set()
    out = []
    while len(out) < districts:
        n = '%s %s' % (r.choice(FIRST), r.choice(SECOND))
        if n in names:
            continue
        names.add(n)
        out.append({'Id': len(out), 'Name': n, 'Power': r.choice(POWERS), 'Mood': r.choice(MOODS),
                    'Danger': r.randint(1, 5), 'Links': [], 'Pos': None})
    # AH-2: where each district sits on the map - a ring with a jitter, the first in the middle (same seed, same map)
    import math
    for i, d in enumerate(out):
        if i == 0:
            d['Pos'] = (0.5, 0.5)
        else:
            a = 2 * math.pi * (i - 1) / (districts - 1) + r.uniform(-0.2, 0.2)
            rad = r.uniform(0.30, 0.42)
            d['Pos'] = (round(0.5 + rad * math.cos(a), 3), round(0.5 + rad * math.sin(a) * 0.9, 3))
    for _ in [0]:
        pass
    for i in range(1, districts):                       # a spanning tree, so every district can be reached
        j = r.randrange(i)
        out[i]['Links'].append(j); out[j]['Links'].append(i)
    for _ in range(districts // 3):                     # and a few shortcuts
        a, b = r.sample(range(districts), 2)
        if b not in out[a]['Links']:
            out[a]['Links'].append(b); out[b]['Links'].append(a)
    name = r.choice(CITY_NAMES)
    home_rules(out, seed)
    gate = next((d for d in out if d['Power'] == GATE_HOLDER), out[-1])   # AH-07 step d: every city has the Gate, in the Transit
    gate['Power'] = GATE_HOLDER                          # Authority's district. RULED (Gandor 11:29): with none (345 seeds in 1000),
    gate['Gate'] = True                                  # the last district becomes theirs; home (district 0) stays as it was
    return {'Name': name, 'Seed': seed, 'Districts': out, 'Carriers': deal_carriers(seed)}


# The Five Carriers spanning Port Halloran, Port Meridian, and the Gate rail: Brightwater, Halvorsen-Kato, Aurelian, Corvid, Tessellate.
# (Quill, GEM-203.) THE CARRIERS (Gandor RULINGS-H2 s3; card AH-07, Shakespeare's STORY-AND-LORE-PASS line 19) sit behind the
# eight powers, dealt by the seed: every Carrier behind at least one power and at most two; at least one power with nobody behind it.
# Same seed, same deal. No screen lists it: the player learns it from echoes only. Its own dice: the city is the one this seed always made.
CARRIERS = ['Aurelian', 'Brightwater', 'Halvorsen-Kato', 'Corvid', 'Tessellate']
GATE_HOLDER = 'the Transit Authority'                   # H2 s3: the Transit Authority always holds the Gate, whoever is behind it


def gate_id(town):
    return next((d['Id'] for d in town['Districts'] if d.get('Gate')), next((d['Id'] for d in town['Districts'] if d['Power'] == GATE_HOLDER), len(town['Districts']) - 1))


def other_city(first, avoid=()):
    """H2 s2 (AH-07 step d): the city across the Line, made from the first city's seed; never the same name.
    AH-41 (RULINGS-H3b s1): avoid, the names already held, so the Line's NEW city is never one you hold."""
    for k in range(2, 60):
        c = generate('%s|across|%d' % (first['Seed'], k))
        if c['Name'] != first['Name'] and c['Name'] not in avoid:
            break
    g = c['Districts'][gate_id(c)]                       # Gandor 12-09 11:58: the crosser sleeps at the Gate; H1 16's home rule
    if g['Danger'] > 2:                                  # (danger 1-2) holds for that district only, from its own seed
        g['Danger'] = random.Random('gatehome|%s' % c['Seed']).randint(1, 2)
    return c


def own_names(town, taken):
    """0.1.18 (Duet, by hand: Ash Reach in Port Halloran, and then Ash Reach in Ironhaven): a district called as one she knows from
    another city keeps its second word and takes another first. Its own dice; nothing else about the city moves."""
    taken = set(taken)
    for d in town['Districts']:
        if d['Name'] in taken:
            mine, second = {x['Name'] for x in town['Districts']}, d['Name'].split(' ')[-1]
            free = [f for f in FIRST if '%s %s' % (f, second) not in taken | mine]
            if free:
                d['Name'] = '%s %s' % (random.Random('name|%s|%s' % (town['Seed'], d['Id'])).choice(free), second)
    return town


def deal_carriers(seed):
    """{carrier: [power, ...]} with 1 or 2 powers each; at least one power is left with nobody behind it."""
    r = random.Random('carriers|%s' % seed)
    powers = list(POWERS)
    r.shuffle(powers)
    free = powers[-r.randint(1, 3):]                    # one to three powers nobody stands behind
    held = [p for p in powers if p not in free]
    deal = {}
    for i, c in enumerate(CARRIERS):
        deal[c] = [held[i % len(held)]]
    spare = [p for p in held if not any(p in v for v in deal.values())]
    for c in r.sample(CARRIERS, len(CARRIERS)):         # the powers not dealt yet go to a Carrier with room; then some take a second
        if spare:
            deal[c].append(spare.pop())
        elif r.random() < 0.4:
            extra = [p for p in held if p not in deal[c]]
            deal[c].append(r.choice(extra))
    return deal


def behind(city, power):
    """The Carriers behind a power in this city (for the echoes; never shown as a list)."""
    return sorted(c for c, ps in (city.get('Carriers') or {}).items() if power in ps)


# H2 s2 / build notes step d: with one city there is nothing to cross to; the Gate is a place in the Transit Authority's district.
GATE_LINE = 'The Gate is here too, behind the Transit Authority\'s shutters: a mark painted on the floor where travellers stand for four seconds, and a ticket window for the Line.'


HOME_MOODS = ['festive', 'booming', 'curfewed', 'flooded', 'feuding']


def home_rules(districts, seed):
    """THE CITY TABLE (Gandor H1 16, 12-07 16:31): the district she arrives in is danger 1 or 2; at least one district
    joined to it is danger 2 or less; its first mood is festive, booming, curfewed, flooded or feuding (never starving,
    watched or too quiet). Its own dice, so the rest of the city is the city this seed always made."""
    r = random.Random('home|%s' % seed)
    home = districts[0]
    if home['Danger'] > 2:
        home['Danger'] = r.randint(1, 2)
    if home['Mood'] not in HOME_MOODS:
        home['Mood'] = r.choice(HOME_MOODS)
    near = [districts[n] for n in home['Links']]
    if near and not any(d['Danger'] <= 2 for d in near):
        min(near, key=lambda d: (d['Danger'], d['Id']))['Danger'] = 2


def reachable(city, start=0):
    seen, todo = {start}, [start]
    while todo:
        for n in city['Districts'][todo.pop()]['Links']:
            if n not in seen:
                seen.add(n); todo.append(n)
    return seen


# Shakespeare's arrival lines, one a mood (words-AH1.md 5)
ARRIVE = {
    'curfewed': "{district} is under curfew. The shutters are down, the drones are up, and the patrols of {power} want to know why you are not at home.",
    'festive': "{district} is having a festival. Lanterns, drums, fried everything. Half the district is drunk and the other half is working the crowd.",
    'starving': "{district} is hungry. The stalls are empty and the queues are long, and everyone looks at your bag before they look at your face.",
    'booming': "{district} is booming. New towers, new money, scaffolding on everything. There is work with {power}, and nobody asks what you did before.",
    'flooded': "{district} is under a hand of water. People wade to work with their shoes round their necks. The lower levels are somebody else's problem now.",
    'watched': "{district} is watched. A lens on every corner turns to follow you, politely. Somebody at {power} already knows what you had for breakfast.",
    'feuding': "{district} is at war with itself. Two colours of paint on every wall, and you are wearing neither. Choose a side of the street.",
    'quiet - too quiet': "{district} is quiet. No hawkers, no music, no kids. A place this size is never quiet by accident.",
}

# 0.1.18 (Duet, by hand: the same three sentences each time she walked back into the same street). The second time and after, while the
# mood holds, a short one. Stand-in words, for Shakespeare.
AGAIN = {
    'curfewed': "{district}, still under curfew. The patrols have learned your walk.",
    'festive': "{district}. The drums are still going, and so is everyone.",
    'starving': "{district}, still hungry. The queue has not moved.",
    'booming': "{district}, still booming. There is a new tower since last time, or the old one has grown.",
    'flooded': "{district}, still under water. You know which steps are missing now.",
    'watched': "{district}, still watched. The lenses find you one after another.",
    'feuding': "{district}, still at war with itself. There is fresh paint on the old paint.",
    'quiet - too quiet': "{district}, still quiet. You find you are walking on your toes.",
}


def arrive(d, again=False):
    p = d['Power']
    if again:
        return AGAIN[d['Mood']].format(district=d['Name']) + (' ' + GATE_LINE if p == GATE_HOLDER else '')
    line = ARRIVE[d['Mood']].format(district=d['Name'], power=p[0].upper() + p[1:] if ARRIVE[d['Mood']].startswith('{power}') else p,
                                    Power=p[0].upper() + p[1:])          # AH-08: a power that starts a sentence
    return line + (' ' + GATE_LINE if p == GATE_HOLDER else '')          # AH-07: the Gate (a crossing from here: game.py 'gate')
