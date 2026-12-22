"""pulse.py - every town has a pulse: a small living simulation of how it is doing.

Each town (the Hollow and every region town) tracks nine factors, 0-100:
  Mood (how happy its people are), Leadership (how firmly it is led), Prosperity (surplus and free time),
  Stores (food, water, fuel and stock laid by), Strife (quarrels and feuds; lower is better), Greed (lower is better),
  Trouble (disasters in progress; lower is better), Outside (new ideas and strangers' influence), Sway (its pull on
  its neighbours).
Factors push on each other along links (good stores feed prosperity, prosperity feeds mood, mood calms strife, strife
weakens leaders, trouble eats stores...). Each day the world rolls events for every town: the season, the weather,
luck, and what you did there. An event has a severity (negligible to critical) and its push ripples along the links.

When a factor runs too far, the town gets a crisis you can step into: a shortage, a feud, a disaster, a leaderless
council, a ring of thieves. Before that, it shows warning signs, and you can help it prepare. Help a town and it
remembers; let it slide and you will see it in the street.
All rolled with the game's dice; all saved with the game."""
from . import rng, rules, sky

FACTORS = ['Mood', 'Leadership', 'Prosperity', 'Stores', 'Strife', 'Greed', 'Trouble', 'Outside', 'Sway']
BAD = ('Strife', 'Greed', 'Trouble')  # lower is better
# links: from -> [(to, weight)]; weight in quarters of the change (positive: moves the same way)
LINKS = {
    'Stores': [('Prosperity', 2), ('Mood', 1)],
    'Prosperity': [('Mood', 2), ('Greed', 1), ('Sway', 2)],
    'Mood': [('Strife', -2), ('Leadership', 1)],
    'Leadership': [('Strife', -2), ('Prosperity', 1)],
    'Trouble': [('Stores', -2), ('Mood', -2)],
    'Greed': [('Stores', -2), ('Strife', 2)],
    'Strife': [('Leadership', -2), ('Mood', -1)],
    'Outside': [('Strife', 1), ('Prosperity', 1)],
    'Sway': [('Prosperity', 1)],
}
SEVERITY = [('negligible', 4, 0), ('minor', 6, 4), ('average', 8, 10), ('major', 12, 18), ('critical', 20, 30)]

# the day's luck: (factor, +1/-1, severity index, sign people see)
EVENTS = [
    ('Mood', 1, 1, 'a wedding, with dancing in the street'), ('Mood', 1, 0, 'a fine evening and a good song'), ('Mood', -1, 1, 'a death in a well-liked family'),
    ('Leadership', 1, 1, 'a wise ruling everyone agrees with'), ('Leadership', -1, 1, 'a council decision nobody likes'),
    ('Prosperity', 1, 2, 'a caravan deal that paid off'), ('Prosperity', -1, 1, 'a trade that went sour'),
    ('Stores', 1, 2, 'a good harvest coming in'), ('Stores', 1, 1, 'an Old World cache found under a floor'), ('Stores', -1, 1, 'rats in the grain store'),
    ('Stores', -1, 2, 'a cistern that cracked and drained'), ('Strife', 1, 1, 'a quarrel over a fence line'), ('Strife', 1, 2, 'two families feuding in public'),
    ('Greed', 1, 1, 'someone skimming from the stores'), ('Trouble', 1, 2, 'a fire in the night'), ('Trouble', 1, 3, 'raiders probing the walls'),
    ('Trouble', 1, 2, 'a fever going round'), ('Outside', 1, 1, 'strangers with new ideas in the square'), ('Sway', 1, 1, 'envoys from a neighbouring village'),
]
SEASON_EVENTS = {0: [('Mood', 1, 1, 'the first green shoots'), ('Trouble', 1, 1, 'a spring flood in the low streets')],
                 1: [('Stores', -1, 1, 'wells running low in the heat'), ('Strife', 1, 1, 'a quarrel over water')],
                 2: [('Mood', 1, 1, 'lantern nights for the Ashfall'), ('Stores', 1, 1, 'the autumn stores laid by')],
                 3: [('Stores', -1, 2, 'the hungry month'), ('Trouble', 1, 1, 'a cold sickness')]}
WEATHER_EVENTS = {'storm': ('Trouble', 1, 1, 'roofs torn off in the storm'), 'blizzard': ('Stores', -1, 2, 'a blizzard that buried the woodpiles'),
                  'scorch': ('Stores', -1, 1, 'crops scorched in the fields'), 'rain': ('Stores', 1, 0, 'rain barrels full'),
                  'glowstorm': ('Trouble', 1, 1, 'a glowstorm that left the well hot'), 'acid': ('Stores', -1, 1, 'acid rain on the gardens'),
                  'clear': ('Mood', 1, 0, 'a fine clear day'), 'hail': ('Stores', -1, 1, 'hail through the greenhouse glass')}

# crises: factor, test, kind, words, how to help [(text, skill, dc)], cost-free gift line
CRISES = [
    ('Stores', lambda v: v < 25, 'shortage', 'The stores are nearly empty. People are counting beans.',
     [('Share your own food and water (Jerky 2, Water 4).', None, 0), ('Lead a foraging party into the hills (Survival).', 'Survival', 13), ('Find the hoarder (Perception).', 'Perception', 14)]),
    ('Strife', lambda v: v > 70, 'feud', 'A feud has split the town in two. Doors are barred, and someone will get hurt soon.',
     [('Broker a peace (Persuade).', 'Persuade', 14), ('Make both sides back down (Intimidate).', 'Intimidate', 15), ('Find out who started it (Lore).', 'Lore', 13)]),
    ('Trouble', lambda v: v > 55, 'disaster', 'Trouble has come all at once: fire damage, sick people and a wall half down.',
     [('Haul and rebuild (Athletics).', 'Athletics', 13), ('Nurse the sick (Medicine).', 'Medicine', 13), ('Patch the old machines that keep the town running (Tech).', 'Tech', 14)]),
    ('Leadership', lambda v: v < 25, 'leaderless', 'The council has fallen apart. Nobody is in charge, and everybody is.',
     [('Back the steadiest candidate and win the room for them (Persuade).', 'Persuade', 14), ('Keep order until it settles (Intimidate).', 'Intimidate', 14)]),
    ('Greed', lambda v: v > 75, 'thieves', 'A ring of thieves is bleeding the stores dry, and the guards look the other way.',
     [('Stake out the stores (Perception).', 'Perception', 14), ('Follow the money (Lore).', 'Lore', 14), ('Catch them in the act (a fight).', 'FIGHT', 0)]),
]

WORDS = {'Mood': ['grim', 'unhappy', 'uneasy', 'steady', 'cheerful', 'joyful'], 'Leadership': ['broken', 'weak', 'shaky', 'steady', 'firm', 'beloved'],
         'Prosperity': ['ruined', 'poor', 'scraping by', 'getting by', 'comfortable', 'thriving'], 'Stores': ['empty', 'thin', 'low', 'enough', 'good', 'full'],
         'Strife': ['peaceful', 'calm', 'grumbling', 'quarrelsome', 'feuding', 'at each other\'s throats'], 'Greed': ['honest', 'fair', 'a little greedy', 'greedy', 'crooked', 'rotten'],
         'Trouble': ['quiet', 'a few troubles', 'troubled', 'struggling', 'in crisis', 'in chaos']}


def word(f, v):
    return WORDS[f][min(5, max(0, int(v) // 17))]


def towns():
    from . import game
    out = {'hollow': 'Cinder Hollow'}
    for mid, m in game.modules().items():
        if m.get('Tier') is not None and '%s-hub' % mid in m.get('Scenes', {}):
            out[mid] = m.get('Town') or m.get('Title', mid)
    return out


def state_of(state, town):
    p = state.setdefault('Pulse', {})
    if town not in p:
        t = {f: 50 for f in FACTORS}
        t.update({'Trouble': 10, 'Strife': 30, 'Greed': 30, 'Day': state['Day'], 'Signs': [], 'Helped': 0, 'Crisis': None})
        for f in ('Mood', 'Leadership', 'Prosperity', 'Stores'):
            t[f] = 40 + rng.randint(0, 25)
        p[town] = t
    return p[town]


def push(t, factor, sign, sev, depth=0):
    """Apply an event to one factor and ripple it along the links (one step)."""
    name, die, bonus = SEVERITY[max(0, min(4, sev))]
    amt = rng.randint(1, die) + bonus
    t[factor] = max(0, min(100, t[factor] + sign * amt))
    if depth == 0:
        for to, w in LINKS.get(factor, []):
            ch = (amt * abs(w)) // 4
            if ch:
                t[to] = max(0, min(100, t[to] + sign * (1 if w > 0 else -1) * ch))
    return name, amt


def tick(state, town, days=None):
    """Move a town's life on to today."""
    t = state_of(state, town)
    n = min(10, max(0, state['Day'] - t['Day'])) if days is None else days
    for i in range(n):
        day = t['Day'] + i + 1
        # drift: trouble fades, the rest lean back toward the middle
        t['Trouble'] = max(0, t['Trouble'] - 4)
        for f in FACTORS:
            if f != 'Trouble':
                t[f] += (1 if t[f] < 50 else -1 if t[f] > 50 else 0)
        evs = []
        if rng.randint(1, 3) == 1:
            evs.append(EVENTS[rng.randint(0, len(EVENTS) - 1)])
        si = sky.season(day)[0]
        if rng.randint(1, 6) == 1:
            se = SEASON_EVENTS[si]
            evs.append(se[rng.randint(0, len(se) - 1)])
        wx = (state.get('Sky') or {}).get('Kind')
        if wx in WEATHER_EVENTS and rng.randint(1, 4) == 1 and i == n - 1:
            evs.append(WEATHER_EVENTS[wx])
        for f, sign, sev, sign_text in evs:
            if t.get('Prepared') and sign * (1 if f not in BAD else -1) < 0:
                sev = max(0, sev - 2)
                t['Prepared'] = False
                sign_text += ' (but the town had prepared, and it hurt less)'
            push(t, f, sign, sev)
            t['Signs'] = (t['Signs'] + [sign_text])[-4:]
    t['Day'] = state['Day']
    if not t.get('Crisis'):
        for f, test, kind, text, helps in CRISES:
            if test(t[f]):
                t['Crisis'] = kind
                break
    return t


def warning(t):
    """Advance warning: a factor near its edge."""
    if t.get('Crisis'):
        return None
    if t['Stores'] < 35:
        return 'People are rationing. If the stores drop much further, there will be real hunger.'
    if t['Strife'] > 60:
        return 'Voices are raised in the square more than usual. A feud is brewing.'
    if t['Trouble'] > 45:
        return 'Smoke and worried faces. One more blow and the town will be in real trouble.'
    if t['Leadership'] < 35:
        return 'Nobody seems sure who is in charge any more.'
    if t['Greed'] > 65:
        return 'Things go missing from the stores, and nobody asks where.'
    return None


def report(state, town, name):
    t = tick(state, town)
    line = 'The pulse of %s: mood %s, stores %s, %s, leaders %s.' % (name, word('Mood', t['Mood']), word('Stores', t['Stores']), word('Strife', t['Strife']), word('Leadership', t['Leadership']))
    return t, line


def scene(state, town, name, home):
    """The town's pulse as a scene in the gm module: how it is doing, recent signs, warnings, and any crisis to step into."""
    from . import gm, game
    t, line = report(state, town, name)
    sc = gm.scenes(state)
    key = 'p-%s' % town
    gm.clear(state, key)
    lv = gm.level(state)
    text = [line, 'Prosperity: %s. Honesty: %s. Trouble: %s.' % (word('Prosperity', t['Prosperity']), word('Greed', t['Greed']), word('Trouble', t['Trouble']))]
    if t['Signs']:
        text.append('Lately: %s.' % '; '.join(t['Signs'][-3:]))
    ch = []
    w = warning(t)
    if w:
        text.append('WARNING SIGNS: ' + w)
        if not t.get('Prepared'):
            ch.append(gm._ck('Help the town prepare for what is coming (Survival).', 'Survival', 12, key + '-prep', key + '-noprep', what='help them prepare'))
    if t.get('Crisis'):
        f, test, kind, ctext, helps = next(c for c in CRISES if c[2] == t['Crisis'])
        text.append('CRISIS: ' + ctext)
        for i, (htext, skill, dc) in enumerate(helps):
            if skill is None:
                ch.append({'Text': htext, 'If': {'item': 'Water'}, 'Do': {'take': {'Jerky': 2, 'Water': 4}}, 'Goto': key + '-fixed'})
            elif skill == 'FIGHT':
                cr = gm.pick(gm.pool(state, town, None))
                ch.append(gm._fight(htext, [['tollthug', max(1, min(4, lv // 2 + 1))]], key + '-fixed', home))
            else:
                ch.append(gm._ck(htext, skill, dc + gm.tier(state), key + '-fixed', key + '-fail', what='help with the ' + kind))
    elif t.get('HandDay') != state['Day']:                    # 1.9.66 (GEM-508): once a day in each town
        ch.append({'Text': 'Lend a hand around town for the day (it all helps).', 'Do': {'xp': 10 * lv}, 'Goto': key + '-hand'})
    else:
        text.append('You have lent a hand here today. There will be more to do tomorrow.')
    if t['Mood'] >= 80 and t.get('Helped', 0) >= 2 and ('gm-gift-%s' % town) not in state['Flags']:
        ch.insert(0, {'Text': 'Accept the town\'s thanks.', 'Do': {'flag': 'gm-gift-%s' % town, 'artifact': 1, 'give': {'Water': 4, 'Stim': 2}, 'xp': 50 * lv}, 'Goto': home})
        text.append('People stop you in the street to say thank you. The council has something for you.')
    ch.append({'Text': 'Back.', 'Goto': home})
    sc[key] = gm._sc(text, ch)
    sc[key + '-prep'] = gm._sc(['You help board windows, fill barrels and stack sandbags. Whatever comes, it will hurt less.'],
                               [{'Text': 'Good.', 'Do': {'xp': 20 * lv, 'flag': 'gm-prep-%s-%d' % (town, state['Day'])}, 'Goto': home}])
    sc[key + '-noprep'] = gm._sc(['You do what you can, but it is not much.'], [{'Text': 'Back.', 'Goto': home}])
    sc[key + '-fixed'] = gm._sc(['It is not quick and it is not easy, but by evening the worst is over. People will remember who helped.'],
                                [{'Text': 'Good.', 'Do': {'xp': 60 * lv, 'give': {'Scrap': 5 + 2 * lv}, 'flag': 'gm-fixed-%s-%d' % (town, state['Day'])}, 'Goto': home}])
    sc[key + '-fail'] = gm._sc(['It goes badly. Tomorrow you can try again, if the town lets you.'], [{'Text': 'Back.', 'Goto': home}])
    sc[key + '-hand'] = gm._sc(['A day of carrying, mending and listening. Small things, but small things are most of what a town is.'],
                               [{'Text': 'Back.', 'Do': {'flag': 'gm-hand-%s-%d' % (town, state['Day'])}, 'Goto': home}])
    return key


def settle(state):
    """Called after every command: turn the marks left by pulse scenes into changes in the towns."""
    for f in [f for f in state['Flags'] if f.startswith(('gm-prep-', 'gm-fixed-', 'gm-hand-'))]:
        kind, town = f.split('-')[1], f.split('-')[2]
        t = state_of(state, town)
        if kind == 'prep':
            t['Prepared'] = True
        elif kind == 'fixed' and t.get('Crisis'):
            crisis = t['Crisis']
            factor = next(c[0] for c in CRISES if c[2] == crisis)
            push(t, factor, -1 if factor in BAD else 1, 3)
            push(t, 'Mood', 1, 1)
            t['Crisis'] = None
            t['Helped'] = t.get('Helped', 0) + 1
            t['Signs'] = (t['Signs'] + ['the day you helped with the %s' % crisis])[-4:]
        elif kind == 'hand':
            t['HandDay'] = state['Day']
            push(t, 'Mood', 1, 0)
            push(t, 'Stores', 1, 0)
        state['Flags'].remove(f)


def quest_done(state, quest):
    """A quest finished in a town lifts that town."""
    town = quest.split('-')[0]
    if town in (state.get('Pulse') or {}):
        t = state['Pulse'][town]
        push(t, 'Prosperity', 1, 1)
        push(t, 'Mood', 1, 1)
        t['Helped'] = t.get('Helped', 0) + 1
