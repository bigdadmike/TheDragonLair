"""city.py - a random cyberpunk city from a seed (owner 16:09: random cities, d20). Our own words only.
Same seed, same city. A city is districts joined by routes; each district has a power, a mood and a danger (1-5)."""
import random

FIRST = ['Neon', 'Rust', 'Glass', 'Ash', 'Copper', 'Static', 'Lantern', 'Hollow', 'Chrome', 'Tide']
SECOND = ['Reach', 'Sprawl', 'Stack', 'Basin', 'Harbor', 'Spire', 'Grid', 'Market', 'Yards', 'Heights']
POWERS = ['the Arcology Board', 'the Dock Unions', 'the Lantern Syndicate', 'the Free Clinics', 'the Transit Authority',
          'the Night Markets', 'the Old Families', 'the Open Channel']       # was the Signal Church: too near Ashfall's (Shakespeare 12-07)
MOODS = ['curfewed', 'festive', 'starving', 'booming', 'flooded', 'watched', 'feuding', 'quiet - too quiet']
CITY_NAMES = ['Meridian Low', 'New Calder', 'Saltgrid', 'Port Ostra', 'Lowmarch', 'Kessel Bay', 'Ironhaven', 'Port Halloran']   # Vantage is a Starfall world; Port Meridian is this game's own city; Port Halloran is Gandor's pick, H1 13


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
    return {'Name': name, 'Seed': seed, 'Districts': out}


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
    'curfewed': "{district} is under curfew. The shutters are down, the drones are up, and {power}'s patrols want to know why you are not at home.",
    'festive': "{district} is having a festival. Lanterns, drums, fried everything. Half the district is drunk and the other half is working the crowd.",
    'starving': "{district} is hungry. The stalls are empty and the queues are long, and everyone looks at your bag before they look at your face.",
    'booming': "{district} is booming. New towers, new money, scaffolding on everything. {power} is hiring, and not asking what you did before.",
    'flooded': "{district} is under a hand of water. People wade to work with their shoes round their necks. The lower levels are somebody else's problem now.",
    'watched': "{district} is watched. A lens on every corner turns to follow you, politely. {power} already knows what you had for breakfast.",
    'feuding': "{district} is at war with itself. Two colours of paint on every wall, and you are wearing neither. Choose a side of the street.",
    'quiet - too quiet': "{district} is quiet. No hawkers, no music, no kids. A place this size is never quiet by accident.",
}


def arrive(d):
    p = d['Power']
    return ARRIVE[d['Mood']].format(district=d['Name'], power=p[0].upper() + p[1:] if ARRIVE[d['Mood']].startswith('{power}') else p)
