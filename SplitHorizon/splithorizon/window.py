"""window.py - the deck's window (tkinter, standard library). Step 7 of the port; the steel frame, the YOUR MOVE list and the reader are RC2.

The window holds NO game rules. It sends each typed or clicked word to console.command(game, line) - the same door
the plain console and the tests use - prints the lines that come back, and draws the side panel from the state.
Colours, fonts, words and splashes are data: data/window/neon.json, data/window/window_strings.json, data/splash/.

The functions above the App class are plain (no tkinter) so they are tested everywhere; the App is tested only where
tkinter and a display exist.
"""
import json
import os
import re

from . import VERSION, console, dicetray, glossary, crew, economy, factions, jobs, journal, matrix as matrix_module, moves, run as run_module, shop, sound, speech, state as state_module, story, synergy, system

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINDOW_DATA = os.path.join(console.DATA, 'window')
SPLASH_DATA = os.path.join(console.DATA, 'splash')
SAVES = os.path.join(ROOT, 'saves')
# Gandor's ruling 2026-11-23: every line of the deck is monospaced. These first, then whatever neon.json names.
FONTS = ('Share Tech Mono', 'Cascadia Mono', 'Consolas', 'Courier New')        # the rig's own font first (bundled, data/fonts)
FONT_FALLBACKS = ('DejaVu Sans Mono', 'Liberation Mono', 'Menlo', 'Courier')
BOARD_BUTTONS = ('board', 'feed', 'sheet', 'shop', 'parts', 'implants', 'deck', 'standing', 'skills', 'journal', 'modules', 'rest', 'help', 'save')
RUN_BUTTONS = ('scan', 'status', 'escalate', 'copy', 'jackout', 'help')
ALARM_WORDS = ('TRACE COMPLETE', 'TRACED.', 'FLATLINE', 'DECK FAILURE', 'WHITE LIGHT', 'COVER LAPSED', 'HANDSHAKE REFUSED', 'alarm +', 'saw you', 'hit the deck', 'into you')


# ---------------------------------------------------------------- data

def read_json(path, default=None):
    try:
        with open(path, 'r', encoding='utf-8-sig') as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return default


def load_look(folder=WINDOW_DATA):
    """(neon, strings). Missing files give a plain look, never an error: the game must still open."""
    neon = read_json(os.path.join(folder, 'neon.json'), {}) or {}
    strings = read_json(os.path.join(folder, 'window_strings.json'), {}) or {}
    return neon, strings


def palette(neon, tier):
    """The colours of a deck tier (1, 2 or 3): THE RIG's (rig.py, owner 09:33 "a consistent theme"), amber phosphor on
    dark glass; the tier only shifts the accent. Every key the window uses is there."""
    from . import rig
    colors = dict(rig.COLORS)
    colors['Accent'] = rig.TIER_ACCENT[max(1, min(3, int(tier)))]
    return colors


def pick_font(available, neon):
    """The first monospaced family this machine has; 'TkFixedFont' (always monospaced) when it has none of them."""
    have = set(available)
    wanted = list(FONTS) + [f for f in neon.get('Font', {}).get('Family', []) if f not in FONTS] + list(FONT_FALLBACKS)
    return next((family for family in wanted if family in have), 'TkFixedFont')


def screen_title(strings, program):
    for screen in strings.get('Screens', []):
        if screen.get('Program') == program:
            return str(screen.get('Title', program.upper()))
    return program.upper()


def common(strings, key, default):
    return str(strings.get('Common', {}).get(key, default))


# ---------------------------------------------------------------- settings, saves, splash

def load_settings(path):
    settings = read_json(path, {})
    return settings if isinstance(settings, dict) else {}


def save_settings(path, settings):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = path + '.tmp'
    with open(temp, 'w', encoding='utf-8', newline='\n') as handle:
        json.dump(settings, handle, indent=1)
    os.replace(temp, path)


def next_splash(settings, splash, pick=None):
    """The splash to show now, by the shuffle-bag rule in splash.json: each one once before any repeats, never the
    same one twice in a row, the Start one on the first launch ever. Returns (record or None, new settings).
    pick(n) chooses an index below n (a test passes its own)."""
    records = list(splash.get('Splashes', []))
    if not records:
        return None, dict(settings)
    ids = [r['Id'] for r in records]
    key = str(splash.get('Rotation', {}).get('SettingsKey', 'splash_bag'))
    pick = pick or (lambda n: os.urandom(1)[0] % n)
    out = dict(settings)
    last = settings.get('last_splash', '')
    if last == '' and key not in settings:
        chosen = splash.get('Rotation', {}).get('Start', ids[0])
        chosen = chosen if chosen in ids else ids[0]
        bag = [i for i in ids if i != chosen]
    else:
        bag = [i for i in settings.get(key, []) if i in ids]
        if not bag:
            bag = list(ids)
        choices = [i for i in bag if i != last] or bag
        chosen = choices[pick(len(choices))]
        bag = [i for i in bag if i != chosen]
    out[key], out['last_splash'] = bag, chosen
    return next(r for r in records if r['Id'] == chosen), out


def list_saves(folder, include_broken=False):
    """[{'Handle', 'Day', 'Level', 'Path'}] for every save in the folder that loads, newest first; include_broken adds the
    ones that do not load (Broken True), last."""
    found = []
    if not os.path.isdir(folder):
        return found
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if not name.endswith('.json') or name == 'settings.json':
            continue
        saved = read_json(path)
        if isinstance(saved, dict) and not state_module.check(saved):
            from . import portrait
            found.append({'Handle': str(saved['Handle']), 'Day': int(saved['Day']), 'Level': int(saved.get('Level', 1)), 'Path': path, 'When': os.path.getmtime(path),
                          'Difficulty': str(saved.get('Difficulty', 'normal')), 'Face': portrait.for_state(saved)})
        elif include_broken:                              # an old save this build cannot load: listed so it can be deleted
            found.append({'Handle': str(saved.get('Handle', name[:-5])) if isinstance(saved, dict) else name[:-5], 'Day': 0, 'Level': 0, 'Path': path,
                          'When': os.path.getmtime(path), 'Difficulty': '', 'Broken': True})
    return sorted(found, key=lambda s: (bool(s.get('Broken')), -s['When']))


def delete_save(folder, path):
    """Deletes a runner (owner 2026-11-26 08:22). Nothing is thrown away: the save moves to <saves>\\_deleted\\ with the
    time on its name, so it can be put back by hand. Returns where it went."""
    import time
    bin_ = os.path.join(folder, '_deleted')
    os.makedirs(bin_, exist_ok=True)
    name = os.path.basename(path)
    dest = os.path.join(bin_, '%s_%s' % (time.strftime('%Y%m%d-%H%M%S'), name))
    os.replace(path, dest)
    return dest


def valid_handle(text):
    """A new runner's name. Not one that ends in a dash: "con" is kept as con-.json, and "con-" would be the same file (GEM-709)."""
    return re.match(r'^[A-Za-z0-9_-]{0,19}[A-Za-z0-9_]$', str(text).strip()) is not None


def save_path_for(folder, handle):
    """The runner's file. Windows keeps con, nul and a few more for itself, and settings.json is the game's own: those runners get
    a dash after the name (GEM-703)."""
    return os.path.join(folder, state_module.file_name(str(handle).strip().lower()) + '.json')


# ---------------------------------------------------------------- what the window shows (no tkinter)

def line_tag(line):
    """Which colour a printed line gets. Red is for alarms only, the same in every deck (Gandor)."""
    text = str(line)
    if any(word in text for word in ALARM_WORDS):
        return 'alarm'
    if synergy.is_companion_line(text):
        return 'companion'
    if text.startswith('---- ') or text.startswith('** ') or text.startswith('HANDSHAKE'):
        return 'head'
    if text.startswith('ACHIEVEMENT') or text.startswith('LEVEL ') or text.startswith('JOB DONE') or text.startswith('DONE: '):
        return 'money'
    if text.startswith('TUTOR> '):
        return 'tutor'
    if text.lstrip().startswith('[ROLL]'):
        return 'dice'
    if re.match(r'^[A-Z][A-Z .\'-]{1,24}> ', text):
        return 'voice'
    if text.startswith('> ') or text.startswith('  day ') or text.startswith('day ') or text.startswith('(') or text.startswith('[ '):
        return 'dim'
    if text.startswith('! ') or text.startswith('? '):
        return 'refused'
    return 'text'


def program_name(game):
    """The deck program in front: run while jacked in, comm while a scene or event waits, else board."""
    if game['Run'] is not None:
        return 'run'
    for key, name in (('Desk', 'desk'), ('Fight', 'floor'), ('Getaway', 'van'), ('Ritual', 'crossing')):     # SH2: the role parts
        if game.get(key):
            return name
    if game['State']['Pending'] != '' or game['State']['PendingEvent'] != '':
        return 'comm'
    return 'board'


def choice_count(game):
    """How many numbered answers the waiting scene or event has (0 when nothing waits)."""
    state, content = game['State'], game['Content']
    if state['Pending'] != '':
        scene = story.scene_by_id(story.scene_set(state, content), state['Pending'])
        return len(scene.get('Choices') or []) if scene else 0
    if state['PendingEvent'] != '':
        event = next((e for e in content['Events'] if e['Id'] == state['PendingEvent']), None)
        return len(event['Choices']) if event else 0
    return 0


def buttons(game):
    """The clickable words under the log: answers while something waits, run verbs in a run, else the programs."""
    waiting = choice_count(game)
    if game['Run'] is None and waiting:
        return [str(n) for n in range(1, waiting + 1)]
    return list(RUN_BUTTONS if game['Run'] is not None else BOARD_BUTTONS)


def net_layout(live):
    """Where each node sits on the panel's net map: {id: (column, row)}. Columns are the hops from the entry."""
    depth, order = {live['Entry']: 0}, [live['Entry']]
    for node_id in order:
        for near in system.neighbors(live, node_id):
            if near not in depth:
                depth[near] = depth[node_id] + 1
                order.append(near)
    for node in live['Nodes']:
        if node['Id'] not in depth:
            depth[node['Id']] = max(depth.values()) + 1
            order.append(node['Id'])
    rows, out = {}, {}
    for node_id in order:
        column = depth[node_id]
        out[node_id] = (column, rows.get(column, 0))
        rows[column] = rows.get(column, 0) + 1
    return out


def net_model(run):
    """The net map: nodes with what the runner knows of them, links, and the ley when the mage has read it."""
    live = run['System']
    places = net_layout(live)
    nodes = []
    for node in live['Nodes']:
        known = node['Revealed'] or node['Visited'] or node['Id'] in run['Scanned']
        ice = node['Ice']
        nodes.append({'Id': node['Id'], 'Place': places[node['Id']], 'Known': bool(known), 'Here': node['Id'] == run['Position'],
                      'Ice': bool(known and run_module.ice_active(ice) and node['Id'] in run['Scanned'] + [run['Position']]),
                      'Objective': bool(node['Objective'] and (node['Visited'] or node['Id'] in run['Scanned'])),
                      'Ley': int(node.get('Ley', 0)) if live.get('LeyKnown') else 0})
    links = [(l['A'], l['B']) for l in live['Links']]
    rival = run.get('Rival') or {}
    return {'Nodes': nodes, 'Links': links, 'LeyKnown': bool(live.get('LeyKnown')), 'Hunter': (run.get('Hunter') or {}).get('At', ''),
            'Rival': '' if rival.get('Gone', True) else rival['At'], 'RivalName': rival.get('Name', '')}


def panel_model(game):
    """Everything the side panel draws, read from the state and the journal (the log is the only source).
    Bars: {'Label', 'Value', 'Max', 'Text', 'Color'}. Standing rows carry the journal line that last moved them."""
    state, content = game['State'], game['Content']
    deck = state['Deck']
    level = int(state['Level'])
    used = shop.loadout_memory(content['Programs'], [p for p in deck['Loaded'] if any(r['Id'] == p for r in content['Programs'])])
    names = {p['Id']: p['Name'] for p in content['Programs']}
    model = {
        'Title': 'sYn3rgy> %s - %s' % (program_name(game), state['Handle']),
        'Sub': 'level %d  %s   act %d   day %d   deck: tier %d' % (level, journal.rank_title(level), state['Act'], state['Day'], synergy.deck_tier(state)),
        'Money': [('credits', int(state['Credits']))] + ([('debt', int(state['Debt']))] if int(state['Debt']) > 0 else []),
        'Cover': 'cover %s' % state['Insurance'],
        'Vitals': [{'Label': 'heat', 'Value': int(state['Heat']), 'Max': 20, 'Text': '%d of 20' % state['Heat'], 'Color': 'Alarm'},
                   {'Label': 'humanity', 'Value': int(state['Humanity']), 'Max': 100, 'Text': '%d' % state['Humanity'], 'Color': 'Accent'}] +
                  ([{'Label': 'satisfied', 'Value': economy.satisfaction(state, game['Content']), 'Max': 100,
                     'Text': '%d %s' % (economy.satisfaction(state, game['Content']), economy.tier(game['Content'], economy.satisfaction(state, game['Content'])).get('Name', '')), 'Color': 'Accent2'}]
                   if economy.data(game['Content']) else []),
        'Deck': [{'Label': 'memory', 'Value': used, 'Max': max(1, int(deck['MemoryMax'])), 'Text': '%d of %d' % (used, deck['MemoryMax']), 'Color': 'Accent2'},
                 {'Label': 'integrity', 'Value': int(deck['Integrity']), 'Max': max(10, int(deck['Integrity'])), 'Text': '%d' % deck['Integrity'], 'Color': 'Accent2'}],
        'Loaded': [str(names.get(p, p)) for p in deck['Loaded']],
        'Run': None, 'Standing': [], 'Edge': str(state['Feed'][-1]) if state['Feed'] else '',
    }
    run = game['Run']
    if run is not None:
        here = system.node(run['System'], run['Position'])
        model['Run'] = {'Name': str(run['System']['Name']), 'Where': '%s  %s' % (here['Id'], here['Kind']), 'Bars': [
            {'Label': 'trace', 'Value': run['Ticks'], 'Max': run['TraceMax'], 'Text': '%d of %d' % (run['Ticks'], run['TraceMax']), 'Color': 'Alarm' if run['Ticks'] * 4 >= run['TraceMax'] * 3 else 'Accent2'},
            {'Label': 'alarm', 'Value': run['Alarm'], 'Max': run['AlarmMax'], 'Text': '%d of %d' % (run['Alarm'], run['AlarmMax']), 'Color': 'Alarm'},
            {'Label': 'deck', 'Value': run['Integrity'], 'Max': max(1, run['IntegrityMax']), 'Text': '%d of %d' % (run['Integrity'], run['IntegrityMax']), 'Color': 'Accent2'}]}
    # the crew (roadmap phase 1): who rides on this job, or who is seated for the next one, and the mage's ley sight
    top = int(crew.data(content).get('BurnoutMax', 10))
    riders = run.get('Crew', []) if run is not None else [
        {'Id': m, 'Name': crew.member_record(content, m)['Name'], 'Class': crew.member_record(content, m)['Class'],
         'Burnout': int(crew.condition(state, m)['Burnout']), 'Down': not crew.available(state, m)}
        for m in crew.ensure(state)['Seated'] if crew.member_record(content, m)]
    model['Crew'] = [{'Label': '%s %s' % (r['Name'], r['Class'].lower()), 'Value': int(r['Burnout']), 'Max': top,
                      'Text': 'down' if r['Down'] else ('burnout %d' % int(r['Burnout']) if r['Class'] == 'Mage' else 'ready')
                      + (', loyal %d' % int(crew.condition(state, r['Id'])['Loyalty']) if r.get('Id') else ''),
                      'Color': 'Alarm' if r['Down'] else 'Money'} for r in riders]
    model['Net'] = net_model(run) if run is not None else None
    model['Items'] = [crew.item_record(content, i)['Name'] for i in crew.items(state) if crew.item_record(content, i)]
    moved = {}
    for entry in state['Journal']:
        if str(entry['Stat']).startswith('standing:'):
            moved[entry['Stat'][9:]] = entry
    newest = sorted(moved.values(), key=lambda e: state['Journal'].index(e))[-2:]
    for faction in content['Factions']:
        value = int(state['Standing'].get(faction['Id'], 0))
        entry = moved.get(faction['Id'])
        why = 'day %d  %+d  %s' % (entry['Day'], entry['Amount'], entry['Text']) if entry in newest else ''
        model['Standing'].append({'Name': str(faction['Name']), 'Value': value, 'Rank': factions.rank_name(value), 'Why': why})
    return model


# ---------------------------------------------------------------- RC2: the frame, the ribbon, the status bar, the reader (no tkinter)

# Gandor's ribbon read (2026-11-23 19:51): five groups; Rest stands apart at the right edge; Quit lives under File.
RIBBON = (('RUN', (('Board', 'board'), ('Jack in', 'screen:jackin'), ('Lattice', 'open:matrix'), ('Scan', 'scan'), ('Copy', 'copy'), ('Jack out', 'jackout'))),
          ('DECK', (('Programs', 'screen:programs'), ('Parts', 'screen:parts'), ('Deck', 'screen:deck'), ('Studio', 'screen:studio'))),
          ('CITY', (('Shop', 'screen:shop'), ('Stores', 'screen:stores'), ('Dealers', 'screen:dealers'), ('Pawn', 'screen:pawn'), ('Fence', 'screen:fence'), ('Undertow', 'screen:den'),
                    ('Noodles', 'screen:bar'), ('Clinic', 'screen:clinic'), ('Market', 'screen:market'), ('Trade', 'screen:trade'), ('Contracts', 'screen:contracts'), ('Stash', 'screen:stash'),
                    ('News', 'open:news'), ('Modules', 'screen:modules'))),
          ('RUNNER', (('Dossier', 'open:dossier'), ('Chrome', 'screen:chrome'), ('Sheet', 'screen:sheet'), ('Skills', 'screen:skills'), ('Implants', 'screen:implants'), ('Standing', 'screen:standing'),
                      ('Journal', 'screen:journal'), ('Insure', 'screen:insure'), ('Crew', 'screen:crew'), ('Home', 'screen:home'), ('Life', 'open:life'), ('Phone', 'open:phone'), ('Bank', 'screen:bank'), ('School', 'screen:school'))),
          ('SYSTEM', (('Recap', 'recap'), ('Save', 'save'), ('Help', 'help'), ('Rest', 'rest'))))
# which ribbon tab each menu shows (owner 2026-11-25: "like magicsim, the ribbon should correspond to the menu item selected")
MENU_TABS = {'Run': 'RUN', 'Deck': 'DECK', 'City': 'CITY', 'Runner': 'RUNNER', 'File': 'SYSTEM', 'Settings': 'SYSTEM', 'View': 'SYSTEM', 'Help': 'SYSTEM'}
LOG_KEEP = 2000            # lines the console keeps; older ones are trimmed (the recap and the journal keep the story)
# what each screen prints when it opens (the console's own word); the moves come from moves.moves(game, screen)
SCREEN_VERBS = {'jackin': 'board', 'programs': 'deck', 'parts': 'parts', 'deck': 'deck', 'shop': 'shop', 'clinic': 'pay', 'market': 'market',
                'feed': 'feed', 'modules': 'modules', 'dealers': 'dealers', 'sheet': 'sheet', 'skills': 'skills', 'implants': 'implants', 'standing': 'standing',
                'journal': 'journal', 'insure': 'insure', 'crew': 'crew', 'bar': 'bar',
                'home': 'home', 'fence': 'fence', 'stores': 'stores', 'pawn': 'pawn', 'den': 'den', 'studio': 'studio', 'bank': 'bank', 'school': 'school', 'trade': 'goods', 'chrome': 'chrome', 'contracts': 'terms', 'stash': 'stash'}
RUN_ONLY = ('scan', 'copy', 'jackout')


def screen_page(command):
    """True for 'screen:<name>:<n>', a numbered page of a screen's list (N11d: the dealers; N20: the modules). Turning a page prints
    nothing; only the list under the frame changes."""
    parts = str(command).split(':')
    return len(parts) == 3 and parts[0] == 'screen' and parts[1] in moves.PAGED and parts[2].isdigit()

PLATE_TIPS = {      # what each ribbon plate does, under the mouse (owner 13:23: ease of use)
    'board': 'The job board: every job you can take today.', 'screen:jackin': 'Take a job and jack in.', 'open:matrix': 'The Lattice: the run, drawn.',
    'scan': 'See the nodes linked to where you stand, and what guards them.', 'copy': 'Copy the data here (the objective, or something to sell).',
    'jackout': 'Leave the system. With the objective done, the job pays.', 'screen:programs': 'Load and unload your programs.',
    'screen:parts': 'Deck parts: memory, integrity, trace, cooling.', 'screen:deck': 'Your deck: chassis, parts, repairs.',
    'screen:studio': 'Build your own programs and apps; sell them on the Grid.', 'screen:shop': 'Programs for sale.', 'screen:stores': 'Clothes, gear, home goods.',
    'screen:dealers': 'Gear for you and the deck, by kind, twelve to a page. What is open depends on who trusts you.',
    'screen:pawn': 'Pawn what you own for quick cash.', 'screen:fence': 'Kessel buys copied data, while it is fresh.', 'screen:den': 'The Undertow: games of chance, loans.',
    'screen:bar': 'The noodle bar: find crew, hear rumours.', 'screen:clinic': 'Clinic Row: implants, healing, the neural processor.',
    'screen:market': 'The Meridian 25: buy and sell stock.', 'screen:trade': 'The trade net: buy cargo low, sell it high across the city.',
    'screen:contracts': 'Bargain a board job\'s terms with your merc rating.', 'screen:stash': 'Tech loot from your jobs: use it or sell it.',
    'open:news': 'The papers.', 'screen:modules': 'Side campaigns.', 'open:dossier': 'Your character sheet in the game (Esc menu: the printable one).',
    'screen:chrome': 'Attributes, the neural processor, sockets and chips.', 'screen:sheet': 'Your numbers, in the console.', 'screen:skills': 'Spend skill points.',
    'screen:implants': 'Implants for sale at the clinic.', 'screen:standing': 'How each faction sees you.', 'screen:journal': 'What has happened to you.',
    'screen:insure': 'Insurance: the clinic bill when you flatline.', 'screen:crew': 'Your crew.', 'screen:home': 'Your home and what is in it.',
    'open:life': 'Life: goals, money, home, happiness, bets, career.', 'open:phone': 'Your phone: texts.', 'screen:bank': 'The bank: savings and loans.',
    'screen:school': 'Classes that raise skills.', 'recap': 'Previously on Split Horizon: where you stand, read aloud.', 'save': 'Save the game (Ctrl+S).',
    'help': 'The commands you can type here.', 'rest': 'Rest a day: heat down, humanity up, the clock moves.'}
HEAT_RED = 10


def _guess_gender(name, lines):
    """'f', 'm' or '' for a made face: a title in the scene ("Auntie Volt") settles it, else the narration's pronouns."""
    text = ' '.join(str(l) for l in lines)
    low = ' %s ' % re.sub(r'[^a-z ]', ' ', text.lower())
    who = name.lower()
    if re.search(r'\b(auntie|aunt|mother|ms|mrs|miss|madam|grandma|sister|lady|queen)\s+%s\b' % re.escape(who), low):
        return 'f'
    if re.search(r'\b(uncle|father|mr|mister|grandpa|brother|sir|king)\s+%s\b' % re.escape(who), low):
        return 'm'
    narration = ' '.join(str(l) for l in lines if not re.match(r'^[A-Za-z0-9]+>', str(l))).lower()
    she = len(re.findall(r'\b(she|her|hers|herself)\b', narration))
    he = len(re.findall(r'\b(he|him|his|himself)\b', narration))
    return 'f' if she > he else ('m' if he > she else '')


def ribbon_model(game, offered=()):
    """[(group, [(label, command, enabled)])]. In a run only Scan, Copy, Jack out (each when the move list offers it)
    and Help; while a scene or event waits Save, Recap and Help; on the board everything but the run's three."""
    jacked = game['Run'] is not None
    waiting = not jacked and (game['State']['Pending'] != '' or game['State']['PendingEvent'] != '' or bool(game.get('Fight')) or bool(game.get('Desk')) or bool(game.get('Getaway')) or bool(game.get('Ritual')))
    out = []
    for group, plates in RIBBON:
        row = []
        for label, command in plates:
            if command == 'open:matrix':
                enabled = jacked                        # the Lattice is the run, drawn
            elif command.startswith('open:'):
                enabled = True                          # the Life, Phone, News and Dossier windows open any time
            elif jacked:
                enabled = command in ('help', 'recap') or (command in RUN_ONLY and command in offered)
            elif waiting:
                enabled = command in ('save', 'recap', 'help')
            else:
                enabled = command not in RUN_ONLY
            row.append((label, command, enabled))
        out.append((group, row))
    return out


def picture_model(game, art):
    """What the picture strip over the console shows (the graphics push, 2026-11-25): a waiting scene's picture, the
    Lattice while jacked in, and on the board the map of Meridian with a pin for each job you can take.
    {'File': png name or '', 'Pins': [{'Number', 'Label', 'X', 'Y', 'Command', 'Story'}]}."""
    state = game['State']
    if not art:
        return {'File': '', 'Pins': []}
    if game.get('Fight'):
        return {'File': '', 'Pins': [], 'Floor': game['Fight'], 'Head': ''}
    if game.get('Desk'):                                  # SH2: the Face's desk and the Rigger's road have their own pictures
        return {'File': '', 'Pins': [], 'Desk': game['Desk'], 'Head': ''}
    if game.get('Getaway'):
        return {'File': '', 'Pins': [], 'Road': game['Getaway'], 'Head': ''}
    if game.get('Ritual'):
        return {'File': '', 'Pins': [], 'Ley': game['Ritual'], 'Head': ''}
    if game['Run'] is not None:
        return {'File': art.get('Run', '') + '.png', 'Pins': [], 'Net': net_model(game['Run']), 'Head': ''}
    scene_id = state['Pending'] or (state['Scenes'][-1] if state['Scenes'] else '')
    if state['Pending'] or state['PendingEvent']:
        picture = art.get('Scenes', {}).get(state['Pending'], '')
        scene = next((s for s in game['Content']['Story'] if s['Id'] == state['Pending']), None)
        return {'File': picture + '.png' if picture else '', 'Pins': [], 'Head': speaker_head(art, scene['Text'] if scene else [])}
    pins, used = [], {}
    districts = art.get('Districts', {})
    for number, job in enumerate(jobs.board(game), 1):
        if console._needs_jack(state, job):
            continue
        name, x, y = districts.get(str(job.get('Faction', '')), districts.get('', ['', 480, 120]))
        offset = used.get(name, 0)
        used[name] = offset + 1
        opens = job.get('EncounterKind') == 'social' or bool(crew.obstacle(state, game['Content'], job))
        pins.append({'Number': number, 'Label': '%d. %s' % (number, job['Name']), 'X': int(x) + offset * 26, 'Y': int(y),
                     'Command': 'screen:job:%d' % number if opens else str(number), 'Story': not job.get('Generated')})
    return {'File': art.get('Board', '') + '.png', 'Pins': pins, 'Last': scene_id, 'Head': ''}


def speaker_head(art, lines):
    """The talking head for some lines: the first speaker who has a portrait, a person before sYn3rgy."""
    heads = art.get('Portraits', {})
    found = []
    for line in lines:
        tag = re.match(r'^(?:\[if [^\]]+\]\s*)?([A-Za-z0-9]+)>', str(line))
        if tag:
            name = tag.group(1) if tag.group(1) in heads else tag.group(1).upper()
            if name in heads:
                found.append(name)
    people = [t for t in found if t != 'sYn3rgy']
    pick = people[0] if people else (found[0] if found else '')
    return heads[pick] + '.png' if pick else ''


def status_parts(game, saved_at=''):
    """The status bar: [(text, colour key)]. Heat shows once above 0: the accent until 10, red after (Gandor)."""
    state = game['State']
    level = int(state['Level'])
    parts = [('day %d  |  act %d  |  level %d %s  |  deck tier %d  |  %s' % (
        state['Day'], state['Act'], level, journal.rank_title(level), synergy.deck_tier(state), 'saved %s' % saved_at if saved_at else 'not saved yet'), 'Ink')]
    if game['Content'].get('Economy'):                    # the clock and the billing countdown (owner, approved 14:52)
        from . import economy, pulse
        left = (int(state['Day']) // 7 + 1) * 7 - int(state['Day']) if int(state['Day']) % 7 else 0
        due = economy.weekly_out(game['Content'], state)
        parts[0] = (parts[0][0] + '  |  %s  |  %s' % (pulse.clock(state), 'billing TODAY: %d' % due if left == 0 else 'billing in %d day%s: %d due' % (left, '' if left == 1 else 's', due)), 'Ink')
    heat = int(state['Heat'])
    if heat > 0:
        parts.append(('  |  heat %d of 20' % heat, 'Alarm' if heat > HEAT_RED else 'Accent'))
    return parts


WEEKDAYS = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')     # day 1 is a Monday: rent is Sunday (Mrs. Varga), billing day


def footer_model(game, saved_at=''):
    """The footer (owner 2026-11-25 15:08: time and date in the bottom bar, and quick-see info like your money):
    [(key, text, colour)] left to right. Colour: Ink, Money, Alarm, Accent, Dim."""
    state, content = game['State'], game['Content']
    day = int(state['Day'])
    out = [('date', '%s  day %d' % (WEEKDAYS[(day - 1) % 7], day), 'Ink')]
    if content.get('Economy'):
        from . import economy, pulse
        out.append(('time', pulse.clock(state), 'Ink'))
        out.append(('money', '%s cr' % format(int(state['Credits']), ','), 'Money'))
        econ = state.get('Econ') or {}
        owe = int(state['Debt']) + int((econ.get('Loan') or {}).get('Owed', 0)) + int((econ.get('Shark') or {}).get('Owed', 0))
        if owe:
            out.append(('owe', 'owe %s' % format(owe, ','), 'Alarm' if int((econ.get('Shark') or {}).get('Owed', 0)) or int(state['Debt']) else 'Dim'))
        left = (7 - day % 7) % 7
        due = economy.weekly_out(content, state)
        out.append(('billing', 'BILLING TODAY: %s' % format(due, ',') if left == 0 else 'billing Sun: %s (%d day%s)' % (format(due, ','), left, '' if left == 1 else 's'),
                    'Alarm' if left <= 1 and due > int(state['Credits']) else ('Accent' if left <= 1 else 'Ink')))
        out.append(('satisfied', 'satisfied %d' % economy.satisfaction(state, content), 'Ink'))
        roster = economy.roster_size(state)
        if roster:
            out.append(('crew', 'crew %d, %d beds' % (roster, economy.beds(content, state)), 'Alarm' if not economy.flat_room(state, content) else 'Ink'))
    heat = int(state['Heat'])
    out.append(('heat', 'heat %d/20' % heat, 'Alarm' if heat > HEAT_RED else ('Accent' if heat > 0 else 'Dim')))
    level = int(state['Level'])
    out.append(('rank', 'act %d  lvl %d %s  tier %d' % (int(state['Act']), level, journal.rank_title(level), synergy.deck_tier(state)), 'Dim'))
    out.append(('saved', 'saved %s' % saved_at if saved_at else 'not saved yet', 'Dim'))
    return out


def spoken_turn(lines, model):
    """What the reader says after a move: the game's answer, then what it waits for, then the choices when a scene or
    event waits (the authors' text), never the tags, the prompt or the rules on the screen (Shakespeare's D8)."""
    said = [speech.spoken([line for line in lines if not re.match(r'^\s*\d+\. ', str(line)) and not str(line).startswith('Type the number')])]
    said.append(speech.spoken_title(model['Title']))
    picks = [re.sub(r'^Take job \d+: ', '', m['Label']) for m in model['Moves'] if m['Kind'] in ('choice', 'job')]
    if picks:
        said.append(speech.spoken_choices(picks if picks[0][:1].isdigit() else ['%d. %s' % (n, label) for n, label in enumerate(picks, 1)]))
    return '\n'.join(part for part in said if part)


def brushed(tk, width, height, base=(40, 44, 48), seed=3):
    """Brushed steel as a PhotoImage (a P6 PPM made in memory, no files): long horizontal strokes, light at the top."""
    import random
    r = random.Random(seed)
    out = bytearray()
    for y in range(height):
        t = y / max(1, height - 1)
        lift = 26 * (1 - t) ** 2 - 14 * t + r.randint(-6, 6)
        row, x = bytearray(), 0
        while x < width:
            stroke, jitter = r.randint(18, 140), r.randint(-9, 9)
            pixel = bytes(max(0, min(255, int(c + lift + jitter))) for c in base)
            row += pixel * min(stroke, width - x)
            x += stroke
        out += row
    return tk.PhotoImage(data=b'P6 %d %d 255\n' % (width, height) + bytes(out))


# THE RIG (rig.py): gunmetal, amber phosphor, cyan net, magenta danger (owner 2026-11-26 09:33); the old light chrome is gone
CHROME = {'Face': '#353B41', 'Hover': '#4A535B', 'Edge': '#14171A', 'Ink': '#E9D3A2'}     # choice buttons
STEEL = {'Frame': '#16191B', 'Rim': '#4A5259', 'Groove': '#0E1012', 'Shade': '#0E1012', 'Glint': '#5A636B', 'Ink': '#E9D3A2', 'Bar': '#23272B',
         'Glass': '#0A0F0C', 'Well': '#070908', 'Off': '#4D5257'}


# ---------------------------------------------------------------- the window

class App:
    """One window. start() shows the splash, then the boot screen, then the deck in its steel frame (RC2): menu bar,
    ribbon, the console on the left with the YOUR MOVE list under it, the deck panel on the right, the status bar."""

    def __init__(self, root, tk, settings_path=None, saves_folder=SAVES, data_folder=console.DATA, confirm=None, speaker=None, stopper=None,
                 threaded=False, audio_process=False):
        import tkinter.font as tkfont
        from . import audio
        self.root, self.tk, self.saves, self.data = root, tk, saves_folder, data_folder
        self.threaded = bool(threaded)            # the real window: the game's work runs off the Tk thread (the tests stay in step)
        self.busy, self.worker, self.diag = None, None, None
        self.audio = audio.Audio(process=audio_process)
        self.settings_path = settings_path or os.path.join(saves_folder, 'settings.json')
        self.settings = load_settings(self.settings_path)
        self.neon, self.strings = load_look(os.path.join(data_folder, 'window'))
        families = tkfont.families(root)
        self.family = pick_font(families, self.neon)
        from . import rig
        self.crt_family = rig.CRT_FONT if rig.CRT_FONT in families else self.family      # the phosphor text (VT323), bundled
        self.kit = rig.Kit(tk, root)
        rig.ttk_style(root, self.family)                  # notebooks, combo boxes: the rig's metal, not the system's
        try:
            rig.window_icon(tk, root)                     # the taskbar shows the sun and the horizon, not a feather
        except Exception:
            pass
        self.colors = palette(self.neon, 3)
        self.game, self.frame, self.history, self.history_at, self.image = None, None, [], 0, None
        self.confirm = confirm
        self.speaker = speaker or (lambda text: self.audio.speak(text, str(self.settings.get('voice', '')), int(self.settings.get('rate', 0) or 0)))
        self.stopper = stopper or self.audio.quiet
        self.voice_job, self.last_said, self.screen, self.saved_at, self.typed_digits = None, '', '', '', ''
        self.text_size = int(self.settings.get('text_size', 12) or 12)
        self.images, self.plates, self.model = {}, {}, None
        self.art = read_json(os.path.join(data_folder, 'art', 'art.json'), {}) or {}
        self.pictures = {}
        root.title('Split Horizon 2 - the crew')
        wide, high = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry('%dx%d' % (min(1440, max(1100, wide - 40)), min(880, max(680, high - 80))))
        root.minsize(1100, 680)
        for sequence in ('<F11>', '<Alt-Return>'):       # true full screen, no title bar, the old games' Alt+Enter
            root.bind(sequence, lambda event: self.toggle_fullscreen())
        try:                                             # start full screen (owner 2026-11-25 14:19), the title bar kept
            root.state('zoomed')
        except Exception:
            try:
                root.attributes('-zoomed', True)
            except Exception:
                pass
        if threaded and self.settings.get('fullscreen', True) is not False:     # owner 12:33: open full screen, no window frame (F11 / Alt+Enter leaves it)
            try:
                root.attributes('-fullscreen', True)
            except Exception:
                pass
        self._width = 0
        root.configure(bg=STEEL['Frame'])
        root.protocol('WM_DELETE_WINDOW', self.close)

    def font(self, size=12, bold=False):
        return (self.family, size, 'bold' if bold else 'normal')

    def pixel_font(self, size=12, bold=False):
        """A font sized in pixels as at 96 dpi (size points x 4/3), whatever Windows' scaling: for screens drawn to fixed
        coordinates (the Lattice, the Dossier), so their text never outgrows its boxes at 125%."""
        return (self.family, -int(round(size * 4 / 3.0)), 'bold' if bold else 'normal')

    def crt(self, size=12):
        """The phosphor font for the console text: VT323 runs small, so it is set a third larger."""
        if self.crt_family != self.family:
            return (self.crt_family, int(round(size * 1.4)))
        return (self.family, size)

    def _clear(self):
        if self.frame is not None:
            self.frame.destroy()
        self.root.config(menu='')
        self.frame = self.tk.Frame(self.root, bg=self.colors['Back'])
        self.frame.pack(fill='both', expand=True)
        return self.frame

    def _label(self, parent, text, color='Text', size=12, bold=False, **pack):
        widget = self.tk.Label(parent, text=text, bg=parent['bg'], fg=self.colors.get(color, color), font=self.font(size, bold), anchor='w', justify='left')
        widget.pack(**(pack or {'anchor': 'w'}))
        return widget

    def _button_group(self, parent, choices, current):
        """A row of plates where one is the setting in force (held lit, as a radio button would be): choices are
        [(label, value, action)], current() the value now. A click acts, then the row lights what is in force."""
        plates = []

        def light():
            try:
                now = current()
            except Exception:
                now = None
            for widget, value in plates:
                if hasattr(widget, 'select'):
                    widget.select(value == now)

        for label, value, action in choices:
            plates.append((self._button(parent, label, lambda a=action: (a(), light())), value))
        light()
        return [widget for widget, value in plates]

    def _button(self, parent, text, command, color='Accent2'):
        """A choice: a riveted plate (rig.py); a magenta rim marks the main one, select() holds one lit."""
        from . import rig
        widget = rig.make_button(self, parent, ' %s ' % text, command, main=(color == 'Accent'))
        widget.pack(side='left', padx=(0, 6))
        return widget

    def ask(self, question):
        if self.confirm is not None:
            return bool(self.confirm(question))
        return self._rig_ask(question)

    def _rig_ask(self, question):
        """A yes-or-no on the rig (no grey Windows box): a card over the frame, Yes and No plates, Enter is yes and Esc
        is no. It waits for the answer the way a message box does."""
        tk = self.tk
        from . import rig
        burn = ((self.game or {}).get('Content') or {}).get('Crew', {}).get('BurnWords') or {}
        yes, no = (burn['yes'], burn['no']) if burn and question in (burn['ask'], burn['ask_alone']) else ('Yes', 'No')      # its own words (Shakespeare)
        card = tk.Frame(self.root, bg=rig.PALETTE['Glass'], highlightthickness=3, highlightbackground=rig.PALETTE['Magenta'], padx=28, pady=22)
        card.place(relx=0.5, rely=0.4, anchor='center')       # over the game (Tk has no see-through shade); it holds the input
        shade = card
        tk.Label(card, text='SPLIT HORIZON', bg=rig.PALETTE['Glass'], fg=rig.PALETTE['Cyan'], font=self.font(10, True)).pack(anchor='w')
        tk.Label(card, text=question, bg=rig.PALETTE['Glass'], fg=rig.PALETTE['Phosphor'], font=self.crt(15), wraplength=640, justify='left').pack(anchor='w', pady=(8, 16))
        answer = tk.IntVar(self.root, value=-1)
        row = tk.Frame(card, bg=rig.PALETTE['Glass'])
        row.pack(anchor='e')
        rig.make_button(self, row, '  %s  ' % yes.upper(), lambda: answer.set(1), main=True).pack(side='left', padx=(0, 8))
        rig.make_button(self, row, '  %s  ' % no.upper(), lambda: answer.set(0)).pack(side='left')
        shade.bind('<Return>', lambda e: (answer.set(1), 'break')[1])
        shade.bind('<Escape>', lambda e: (answer.set(0), 'break')[1])      # Esc is this card's No, and nothing else's
        try:
            shade.focus_set()
            shade.grab_set()
        except Exception:
            pass
        try:
            self.root.wait_variable(answer)
        finally:
            try:
                shade.grab_release()
                shade.destroy()
            except Exception:
                pass
        return answer.get() == 1

    def _resized(self, event):
        if self.game is not None and self.model is not None and abs(event.width - self._width) > 4:
            self._width = event.width
            self._ribbon()

    def _steel(self, width, height, seed):
        key = (width, height, seed)
        if key not in self.images:
            self.images[key] = brushed(self.tk, width, height, seed=seed)
        return self.images[key]

    # -------- splash and boot (unchanged from step 7)

    def start(self):
        if self.settings.get('skip_splash') is True:
            return self.show_boot()
        splash = read_json(os.path.join(self.data, 'splash', 'splash.json'), {}) or {}
        record, self.settings = next_splash(self.settings, splash)
        self._save_settings()
        path = os.path.join(self.data, 'splash', str(record['File'])) if record else ''
        if not record or not os.path.isfile(path):
            return self.show_boot()
        frame = self._clear()
        frame.configure(bg=str(splash.get('Back', self.colors['Back'])))
        try:
            self.image = self.tk.PhotoImage(file=path)
        except self.tk.TclError:
            return self.show_boot()
        picture = self.tk.Label(frame, image=self.image, bg=frame['bg'], borderwidth=0)
        picture.place(relx=0.5, rely=0.5, anchor='center')
        wait = int(splash.get('Dismiss', {}).get('MinMs', 600))

        def arm():
            if self.frame is not frame or self.game is not None:
                return                               # the splash is gone already: a late arm must not bind the game's clicks to it
            for sequence in ('<Key>', '<Button-1>'):
                self.root.bind(sequence, lambda event: self._leave_splash())
        self.root.after(wait, arm)

    def _save_settings(self):
        try:
            save_settings(self.settings_path, self.settings)
        except OSError:
            pass

    def _leave_splash(self):
        for sequence in ('<Key>', '<Button-1>'):
            self.root.unbind(sequence)
        if self.game is not None:
            return                                   # never throws a running game back to the title
        self.image = None
        self.show_boot()

    def show_boot(self, problem='', new=False):
        """The opening screen. With saved runners it is the list of them and a New game button; the new-runner page (name,
        life path, difficulty, tutorial, face) is its own screen behind that button (owner 2026-11-26 09:29). With none
        saved, the new-runner page is what opens."""
        self._quiet()
        self.game = None
        if self.settings.get('music', True) is not False and self.settings.get('sound', True) is not False:
            self.audio.loop(os.path.join(self.data, 'sound'), 'theme', True, self.ambient_volume())      # the title card's music
        frame = self._clear()
        outer = self._scroll_box(frame)                     # it grew (faces, nine life paths, difficulty): it scrolls when the
                                                            # screen is short (owner 09:27: 1920x1080 at 125% cut off the start button)
        outer.configure(padx=28, pady=18, highlightthickness=2, highlightbackground='#4A5259')
        box = self.tk.Frame(outer, bg=outer['bg'])
        box.pack(side='left', anchor='n')
        self.preview = None
        self._title_banner(box, screen_title(self.strings, 'boot'))
        if 'sh2' in VERSION and self.threaded and not self.settings.get('sh2_welcome_seen'):
            self.root.after(600, lambda: self.game is None and self.sh2_welcome())      # SH2: once, what is new
        saves = list_saves(self.saves, include_broken=True)
        if saves and not new:
            self._boot_art(outer)
            self._saves_screen(box, saves, problem)
            return
        self._label(box, 'new runner: a name (letters, digits, - and _, 20 at most), then Enter', 'Text', 12)
        name_row = self.tk.Frame(box, bg=self.colors['Back'])
        name_row.pack(anchor='w', pady=(4, 4))
        self.name = self.tk.Entry(name_row, bg=self.colors['Panel'], fg=self.colors['Text'], insertbackground=self.colors['Accent'], font=self.font(14), width=24,
                                  relief='flat', highlightthickness=1, highlightbackground=self.colors['Line'], highlightcolor=self.colors['Accent2'])
        self.name.pack(side='left', padx=(0, 8))
        self._button(name_row, 'start this runner', lambda: self.new_runner(self.name.get()), 'Accent')    # up here too: always in reach
        if 'sh2' in VERSION:
            self._button(name_row, 'watch a heist (demo)', self.showcase)
        self.boot_note = self._label(box, problem, 'Money', 11)               # beside the name it is about (GEM-709): it stood under the faces, off the screen
        self.name.bind('<Return>', lambda event: self.new_runner(self.name.get()))
        self.name.focus_set()
        # who the runner was before the deck (Wasteland pass 2): one click, shown with what it gives
        content = console.load_content(self.data)
        self.background_choices = console.backgrounds(content)
        self.background = (content.get('Backgrounds') or {}).get('Default', '')
        if self.background_choices:
            self._label(box, 'who were you before the deck?', 'Text', 12)
            self.background_buttons = {}
            picks = None
            for n, record in enumerate(self.background_choices):          # five to a row: nine life paths now (owner 00:08)
                if n % 5 == 0:
                    picks = self.tk.Frame(box, bg=self.colors['Back'])
                    picks.pack(anchor='w', pady=(2, 2))
                self.background_buttons[record['Id']] = self._button(picks, record['Name'], lambda b=record['Id']: self.pick_background(b))
            self.background_line = self._label(box, '', 'Dim', 11)
            self.pick_background(self.background)
        self._difficulty_picker(box)
        self._portrait_picker(box)
        row = self.tk.Frame(box, bg=self.colors['Back'])
        row.pack(anchor='w', pady=(6, 0))
        self._button(row, 'start this runner', lambda: self.new_runner(self.name.get()), 'Accent')
        row = self.tk.Frame(box, bg=self.colors['Back'])
        row.pack(anchor='w', pady=(14, 0))
        if saves:
            self._button(row, 'back to the saved runners', lambda: self.show_boot(), 'Dim')
        else:
            self._label(box, next((s_.get('Empty', '') for s_ in self.strings.get('Screens', []) if s_.get('Program') == 'boot'), 'No saved runner yet. Start one.'), 'Dim', 11)
        self._button(row, 'quit', self.root.destroy, 'Dim')
        self._preview_card(outer)
        self.name.bind('<KeyRelease>', lambda event: self._update_preview(), add='+')

    def _preview_card(self, outer):
        """The new runner as you build them (THE RIG, a 90s character-creation screen): the face large, the name as you
        type it, the life path and what it gives, the difficulty. Wide screens only."""
        try:
            wide = self.root.winfo_width() if self.root.winfo_width() > 1 else self.root.winfo_screenwidth()
        except Exception:
            wide = 0
        if wide < 1700:
            return
        holder = self.tk.Frame(outer, bg='#4A5259', padx=2, pady=2)
        holder.pack(side='left', anchor='n', padx=(28, 0), pady=(10, 0))
        self.preview = self.tk.Canvas(holder, width=440, height=700, bg='#0A0F0C', highlightthickness=0, bd=0)
        self.preview.pack()
        self._update_preview()

    def _update_preview(self):
        cv = getattr(self, 'preview', None)
        if cv is None:
            return
        try:
            if not cv.winfo_exists():
                return
        except Exception:
            return
        from . import difficulty, portrait
        cv.delete('all')
        for y in range(0, 700, 3):
            cv.create_line(0, y, 440, y, fill='#0D1310')
        cv.create_text(20, 22, text='RUNNER PREVIEW', anchor='w', fill='#43E3FF', font=self.font(11, True))
        cv.create_line(20, 36, 420, 36, fill='#3A3326')
        seed, gender = self._face_seed()
        self.preview_face = portrait.photo(self.tk, self.root, seed, (), '', 8, '', gender)
        cv.create_image(220, 170, image=self.preview_face)
        fw, fh = self.preview_face.width(), self.preview_face.height()
        cv.create_rectangle(220 - fw // 2 - 3, 170 - fh // 2 - 3, 220 + fw // 2 + 2, 170 + fh // 2 + 2, outline='#4A5259', width=2)
        name = (self.name.get().strip() if getattr(self, 'name', None) is not None else '') or '(your name)'
        cv.create_text(220, 300, text=name.upper(), fill='#FFC56A', font=self.font(20, True))
        record = next((b for b in getattr(self, 'background_choices', []) if b['Id'] == getattr(self, 'background', '')), None)
        y = 336
        if record is not None:
            cv.create_text(20, y, text='// LIFE PATH: %s' % record['Name'].upper(), anchor='w', fill='#FF3FA4', font=self.font(10, True))
            y += 18
            item = cv.create_text(20, y, text=record.get('Line', ''), anchor='nw', width=400, fill='#A07C45', font=self.font(9))
            y = cv.bbox(item)[3] + 8
            gives = ['%s +%d' % (skill, ranks) for skill, ranks in record.get('Skills', {}).items()] + (['%+d credits' % record['Credits']] if record.get('Credits') else [])
            if gives:
                item = cv.create_text(20, y, text='STARTS WITH: ' + ', '.join(gives), anchor='nw', width=400, fill='#E9D3A2', font=self.font(9, True))
                y = cv.bbox(item)[3] + 8
            for perk in record.get('PerkText', []):
                item = cv.create_text(28, y, text='+ ' + perk, anchor='nw', width=392, fill='#43E3FF', font=self.font(9))
                y = cv.bbox(item)[3] + 4
        y += 10
        key = getattr(self, 'difficulty', 'normal')
        cv.create_text(20, y, text='// DIFFICULTY: %s' % difficulty.DEFAULTS[key]['Name'].upper(), anchor='w', fill='#FF3FA4', font=self.font(10, True))
        item = cv.create_text(20, y + 14, text=difficulty.DEFAULTS[key]['Line'], anchor='nw', width=400, fill='#A07C45', font=self.font(9))
        y = cv.bbox(item)[3] + 14
        cv.create_text(20, y, text='// TUTORIAL: %s' % ('FIRST LIGHT, THREE SHORT ACTS' if getattr(self, 'tutorial_pick', False) else 'OFF'),
                       anchor='w', fill='#FF3FA4', font=self.font(10, True))

    def _boot_art(self, outer):
        """On a wide screen, one of the splash paintings beside the title card, half size, in a riveted frame (THE RIG)."""
        try:
            wide = self.root.winfo_width() if self.root.winfo_width() > 1 else self.root.winfo_screenwidth()
        except Exception:
            wide = 0
        if wide < 1700:
            return
        files = sorted(f for f in os.listdir(os.path.join(self.data, 'splash')) if f.endswith('.png')) if os.path.isdir(os.path.join(self.data, 'splash')) else []
        if not files:
            return
        import time as _time
        pick = files[int(_time.time() // 3600) % len(files)]          # a different painting each hour
        try:
            full = self.tk.PhotoImage(file=os.path.join(self.data, 'splash', pick))
            self.boot_picture = full.subsample(2, 2)
        except Exception:
            return
        holder = self.tk.Frame(outer, bg='#4A5259', padx=2, pady=2)
        holder.pack(side='left', anchor='n', padx=(28, 0), pady=(10, 0))
        self.tk.Label(holder, image=self.boot_picture, bd=0, bg='#000000').pack()

    def _title_banner(self, box, title):
        """The title, a 90s box-art way: a neon word with its glow, a rule, the version on the rail."""
        cv = self.tk.Canvas(box, width=920, height=96, bg=box['bg'], highlightthickness=0, bd=0)
        cv.pack(anchor='w', pady=(0, 6))
        font = (self.family, 44, 'bold')
        for dx, dy, colour in ((-3, 0, '#3A0A26'), (3, 0, '#3A0A26'), (0, -3, '#3A0A26'), (0, 3, '#3A0A26'), (-1, -1, '#7A1450'), (1, 1, '#7A1450'), (2, 3, '#0A2A30')):
            cv.create_text(8 + dx, 44 + dy, text=title, anchor='w', fill=colour, font=font)
        cv.create_text(8, 44, text=title, anchor='w', fill='#FF3FA4', font=font)
        if 'sh2' in VERSION:                              # SH2: the crew build, beside the working game
            right = cv.bbox(cv.find_all()[-1])[2] if cv.find_all() else 600
            cv.create_text(right + 18, 44, text='2', anchor='w', fill='#43E3FF', font=font)
            cv.create_text(right + 70, 50, text='THE CREW', anchor='w', fill='#43E3FF', font=self.font(14, True))
        cv.create_line(8, 80, 912, 80, fill='#4A5259')
        cv.create_line(8, 81, 912, 81, fill='#0E1012')
        cv.create_text(912, 90, text='VERSION %s' % VERSION, anchor='e', fill='#7F7462', font=self.font(9, True))
        cv.create_text(8, 90, text='A CYBERDECK, A CITY, AND THE NET UNDER IT' + ('   -   PICK YOUR ROLE. RUN YOUR CREW.' if 'sh2' in VERSION else ''), anchor='w', fill='#43E3FF', font=self.font(9, True))
        self.title_canvas = cv

    def _saves_screen(self, box, saves, problem=''):
        """The saved runners: continue or delete each; New game opens the new-runner page."""
        row = self.tk.Frame(box, bg=self.colors['Back'])
        row.pack(anchor='w', pady=(4, 10))
        self.new_game_button = self._button(row, '  NEW GAME  ', lambda: self.show_boot(new=True), 'Accent')
        self._label(row, '   a new runner: name, life path, difficulty, tutorial and face', 'Dim', 11, side='left')
        self.boot_note = self._label(box, problem, 'Money', 11)
        self._label(box, 'saved runners:', 'Text', 12)
        holder = box
        if len(saves) > 8:                               # many runners: the list scrolls (owner 14:19)
            outer = self.tk.Frame(box, bg=self.colors['Back'])
            outer.pack(anchor='w', fill='x')
            canvas = self.tk.Canvas(outer, bg=self.colors['Back'], highlightthickness=0, bd=0, height=8 * 40, width=760)
            bar = self._scrollbar(outer, canvas.yview)
            canvas.configure(yscrollcommand=bar.set)
            bar.pack(side='right', fill='y')
            canvas.pack(side='left')
            holder = self.tk.Frame(canvas, bg=self.colors['Back'])
            canvas.create_window(0, 0, window=holder, anchor='nw')
            holder.bind('<Configure>', lambda event: canvas.configure(scrollregion=canvas.bbox('all')))
        for saved in saves:
            row = self.tk.Frame(holder, bg=self.colors['Back'])
            row.pack(anchor='w', pady=2)
            if saved.get('Broken'):
                self._label(row, '%-29s (an old save this build cannot load)' % saved['Handle'], 'Dim', 12, side='left')
            else:
                face = saved.get('Face')
                if face:
                    from . import portrait
                    picture = portrait.photo(self.tk, self.root, face[0], (), '', 2, '', face[1])
                    self.__dict__.setdefault('save_faces', []).append(picture)
                    self.tk.Label(row, image=picture, bg=row['bg'], bd=0, highlightthickness=1, highlightbackground='#4A5259').pack(side='left', padx=(0, 8))
                self._button(row, 'continue', lambda path=saved['Path']: self.continue_runner(path))
                self._label(row, '%-20s level %-3d day %-4d %-7s' % (saved['Handle'], saved['Level'], saved['Day'], saved.get('Difficulty', 'normal').title()), 'Text', 12, side='left')
            self._button(row, 'delete', lambda s_=saved: self.delete_runner(s_), 'Dim')
        row = self.tk.Frame(box, bg=self.colors['Back'])
        row.pack(anchor='w', pady=(14, 0))
        self._button(row, 'credits', self.about, 'Dim')
        self._button(row, 'quit', self.root.destroy, 'Dim')

    def delete_runner(self, saved):
        """The delete button on the boot screen: asks first, then moves the save to saves\\_deleted\\ and redraws the list."""
        if not self.ask('Delete the runner %s? The save moves to saves\\_deleted\\ (it can be put back by hand).' % saved['Handle']):
            return
        try:
            delete_save(self.saves, saved['Path'])
        except OSError as error:
            self.boot_note.configure(text='Could not delete %s: %s' % (saved['Handle'], error))
            return
        self.show_boot('Deleted %s. (It is in saves\\_deleted\\ if you want it back.)' % saved['Handle'])

    def _scrollbar(self, master, command):
        """A scrollbar in the rig's metal (rig.RigScrollbar), not the system's grey one."""
        from . import rig
        return rig.RigScrollbar(self.tk, master, command=command)

    def _scroll_box(self, frame):
        """A frame that scrolls: a canvas with a scrollbar on the right that shows only when the page is taller than the
        window, the mouse wheel anywhere on it, and the page centred left to right. Returns the frame to fill."""
        tk = self.tk
        canvas = tk.Canvas(frame, bg=self.colors['Back'], highlightthickness=0, bd=0)
        bar = self._scrollbar(frame, canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(side='left', fill='both', expand=True)
        box = tk.Frame(canvas, bg=self.colors['Back'])
        item = canvas.create_window(0, 0, window=box, anchor='n')
        state = {'shown': False}

        def fit(event=None):
            width, height = canvas.winfo_width(), canvas.winfo_height()
            top = max(8, (height - box.winfo_reqheight()) * 2 // 5)          # a short page sits a little above the middle, like a title menu
            canvas.coords(item, max(width // 2, box.winfo_reqwidth() // 2), top)
            canvas.configure(scrollregion=(0, 0, max(width, box.winfo_reqwidth()), box.winfo_reqheight() + 24))
            need = box.winfo_reqheight() + 24 > height > 1
            if need != state['shown']:
                state['shown'] = need
                if need:
                    bar.pack(side='right', fill='y', before=canvas)
                else:
                    bar.pack_forget()
                    canvas.yview_moveto(0)
        box.bind('<Configure>', fit)
        canvas.bind('<Configure>', fit)

        def wheel(event):
            if not state['shown']:
                return
            if getattr(event, 'num', 0) in (4, 5):
                canvas.yview_scroll(-3 if event.num == 4 else 3, 'units')
            else:
                canvas.yview_scroll(-3 if event.delta > 0 else 3, 'units')
        for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
            frame.bind_all(sequence, lambda e: wheel(e) if self.frame is frame and self.game is None else None, add='')
        self.boot_canvas, self.boot_bar = canvas, bar
        return box

    def _difficulty_picker(self, box):
        """Easy, Normal, Hard, Master (owner 00:53): one click, with what it means under it."""
        from . import difficulty
        self.difficulty = getattr(self, 'difficulty', 'normal')
        row = self.tk.Frame(box, bg=self.colors['Back'])
        row.pack(anchor='w', pady=(4, 0))
        self._label(row, 'difficulty:', 'Text', 12, side='left')
        self.difficulty_buttons = {}
        for key in difficulty.ORDER:
            self.difficulty_buttons[key] = self._button(row, difficulty.DEFAULTS[key]['Name'], lambda k=key: self.pick_difficulty(k))
        self._tutorial_picker(row)                         # the same row: Run the tutorial? Yes / No
        self.difficulty_line = self._label(box, '', 'Dim', 11)
        self.pick_difficulty(self.difficulty)
        self._role_picker(box)
        self._attribute_picker(box)

    def _role_picker(self, box):
        """SH2 (owner 13:36, Every Role Playable): your primary role. A Decker plays the game as it began; a Gun, a Mage or
        a Face plays the street, with Sable on the crew to run the net (her bot plays it; click her face to take over)."""
        from . import party
        self.role_pick = getattr(self, 'role_pick', 'decker')
        row = self.tk.Frame(box, bg=self.colors['Back'])
        row.pack(anchor='w', pady=(4, 0))
        self._label(row, 'your role:', 'Text', 12, side='left')
        self.role_buttons = {}
        for key in party.ROLES:
            self.role_buttons[key] = self._button(row, party.ROLE_NAMES[key], lambda k=key: self.pick_role(k))
        self.role_line = self._label(box, '', 'Dim', 11)
        self.pick_role(self.role_pick, spread=False)

    def pick_role(self, key, spread=True):
        from . import party
        self.role_pick = key if key in party.ROLES else 'decker'
        if spread:                                    # the role's own spread of the 27 points (Ready spread gives it again)
            self.attr_buy = party.spread(self.role_pick)
            self._buy_show()
        for k, button in self.role_buttons.items():
            button.select(k == self.role_pick)
        extra = '' if self.role_pick == 'decker' else '  Sable, a decker, joins your crew to run the net.'
        self.role_line.configure(text=party.ROLE_TEXT[self.role_pick] + extra, wraplength=760, justify='left')

    def _attribute_picker(self, box):
        """The point buy (owner 12:36): every attribute starts at 8, 27 points to spend, a point a step until 15 and two a step
        after; 18 at most. It opens on a ready spread (11s, 12 in Logic, Intuition and Tech); Reset puts all at 8."""
        from . import chrome
        tk = self.tk
        self.attr_buy = dict(getattr(self, 'attr_buy', None) or chrome.buy_default())
        self._label(box, 'attributes: 27 points. Each starts at 8; a step costs 1, or 2 once it is 15. Your life path adds its bonus on top.', 'Text', 12)
        grid = tk.Frame(box, bg=self.colors['Back'])
        grid.pack(anchor='w', pady=(2, 0))
        names = {a['Id']: a for a in (read_json(os.path.join(self.data, 'chrome.json'), {}) or {}).get('Attributes', [])}
        self.attr_labels = {}
        for n, a in enumerate(chrome.BUY_ATTRS):
            cell = tk.Frame(grid, bg=self.colors['Back'])
            cell.grid(row=n // 4, column=n % 4, sticky='w', padx=(0, 22), pady=2)
            title = tk.Label(cell, text=(names.get(a, {}).get('Name') or a.title()).upper(), bg=self.colors['Back'], fg=self.colors['Text'],
                             font=self.font(11, True), width=10, anchor='w')
            title.pack(side='left')
            self._button(cell, '-', lambda k=a: self._buy_step(k, -1)).pack_configure(padx=(0, 2))
            value = tk.Label(cell, text='', bg=self.colors['Back'], fg='#FFC56A', font=self.crt(18), width=7)
            value.pack(side='left')
            self._button(cell, '+', lambda k=a: self._buy_step(k, 1))
            what = names.get(a, {}).get('What', '')
            if what:
                for w in (title, value):
                    w.bind('<Enter>', lambda e, t=what: self._show_tip(t, e.x_root, e.y_root + 50))
                    w.bind('<Leave>', lambda e: self._hide_tip())
            self.attr_labels[a] = value
        row = tk.Frame(box, bg=self.colors['Back'])
        row.pack(anchor='w', pady=(2, 4))
        self.attr_left = tk.Label(row, text='', bg=self.colors['Back'], fg='#7DFF8A', font=self.font(12, True))
        self.attr_left.pack(side='left', padx=(0, 12))
        self._button(row, 'Reset to 8', lambda: self._buy_set({a: chrome.BUY_START for a in chrome.BUY_ATTRS}), 'Dim')
        self._button(row, 'Ready spread', lambda: self._buy_set(self._role_spread()), 'Dim')
        self._buy_show()

    def _role_spread(self):
        from . import party
        return party.spread(getattr(self, 'role_pick', 'decker'))

    def _buy_set(self, scores):
        self.attr_buy = dict(scores)
        self._buy_show()

    def _buy_step(self, attr, way):
        from . import chrome
        now = int(self.attr_buy.get(attr, chrome.BUY_START))
        want = dict(self.attr_buy, **{attr: now + way})
        if chrome.buy_valid(want):
            self.attr_buy = want
            self._buy_show()
            return
        self._buy_show()                              # refused (no points, or 8 / 18): say so, not a dead button
        try:
            self.sfx('fail')
            why = 'not enough points left' if way > 0 and now < chrome.BUY_MAX else ('18 is the most' if way > 0 else '8 is the least')
            self.attr_left.configure(text=why, fg='#FF4D4D')
            self.root.after(900, self._buy_show)
        except Exception:
            pass

    def _buy_show(self):
        from . import chrome
        for a, label in getattr(self, 'attr_labels', {}).items():
            score = int(self.attr_buy.get(a, chrome.BUY_START))
            mod = (score - 10) // 2
            try:
                label.configure(text='%d (%+d)' % (score, mod), fg='#FF3FA4' if score >= chrome.BUY_TWO_FROM else '#FFC56A')
            except Exception:
                pass
        left = chrome.buy_left(self.attr_buy)
        try:
            self.attr_left.configure(text='%d point%s left' % (left, '' if left == 1 else 's'), fg='#7DFF8A' if left == 0 else ('#FFC56A' if left > 0 else '#FF4D4D'))
        except Exception:
            pass

    def _tutorial_picker(self, box):
        """Run the tutorial? (owner 00:55): FIRST LIGHT, a three-act module that walks you through the whole game."""
        self.tutorial_pick = getattr(self, 'tutorial_pick', self.settings.get('tutorial_module', True) is not False)
        row = box
        self._label(row, '     tutorial (FIRST LIGHT)?', 'Text', 12, side='left')
        self.tutorial_buttons = {True: self._button(row, 'Yes', lambda: self.pick_tutorial(True)), False: self._button(row, 'No', lambda: self.pick_tutorial(False))}
        self.pick_tutorial(self.tutorial_pick)

    def pick_tutorial(self, yes):
        self.tutorial_pick = bool(yes)
        for k, button in self.tutorial_buttons.items():
            button.select(k == self.tutorial_pick)
        self._update_preview()

    def pick_difficulty(self, key):
        from . import difficulty
        self.difficulty = key
        for k, button in self.difficulty_buttons.items():
            button.select(k == key)
        self.difficulty_line.configure(text=difficulty.DEFAULTS[key]['Line'], wraplength=760, justify='left')
        self._update_preview()

    def _portrait_picker(self, box):
        """Pick your face, the old SSI way (owner 00:04): thirty made faces, fifteen men and fifteen women."""
        from . import portrait
        self._label(box, 'your face:', 'Text', 12)
        short = self.root.winfo_height() > 1 and self.root.winfo_height() < 980      # a short screen (125% scaling): smaller faces, 15 a row
        per_row, cw, ch, scale = (15, 54, 62, 2) if short else (10, 78, 90, 3)
        cv = self.tk.Canvas(box, bg=self.colors['Back'], highlightthickness=0, bd=0, width=per_row * cw, height=(30 // per_row) * ch)
        cv.pack(anchor='w', pady=(2, 2))
        self.portrait_faces, self.portrait_pick = [], getattr(self, 'portrait_pick', 0)
        for i, (seed, gender) in enumerate(portrait.PREMADE):
            x, y = (i % per_row) * cw, (i // per_row) * ch
            face = portrait.photo(self.tk, self.root, seed, (), '', scale, '', gender)
            self.portrait_faces.append(face)
            tag = 'face-%d' % i
            self.portrait_items = getattr(self, 'portrait_items', {})
            self.portrait_items[i] = (cv.create_image(x + cw // 2, y + ch // 2, image=face, tags=tag), scale)
            cv.create_rectangle(x + 1, y + 1, x + cw - 3, y + ch - 3, outline=self.colors['Accent'] if i == self.portrait_pick else '', width=3, tags=('frame', 'frame-%d' % i, tag))
            # the frame sits on top of the face and catches the click, so it carries the face's tag too (RC33 bug: stuck on the first face)
            cv.tag_bind(tag, '<Button-1>', lambda e, n=i: self._pick_face(n))
        self.portrait_canvas = cv
        row = self.tk.Frame(box, bg=self.colors['Back'])     # SH2-20: then make it yours (owner 23:22 "customize their form")
        row.pack(anchor='w', pady=(0, 4))
        self._label(row, 'change it:', 'Dim', 10, side='left', padx=(0, 6))
        for part, _ in portrait.PARTS:
            self._button(row, {'Jacket': 'Coat', 'Backdrop': 'Back', 'Cyber-eye': 'Eye', 'Chrome jaw': 'Jaw'}.get(part, part), lambda p=part: self._tweak_face(p))
        self._button(row, 'As made', lambda: self._tweak_face(None))
        self.portrait_part_note = self._label(box, '', 'Dim', 10)

    def _face_seed(self):
        """(seed, gender) of the face being made: the picked one, with any changes (portrait.join)."""
        from . import portrait
        seed, gender = portrait.PREMADE[int(getattr(self, 'portrait_pick', 0)) % len(portrait.PREMADE)]
        return portrait.join(seed, getattr(self, 'portrait_look', None) or {}), gender

    def _tweak_face(self, part):
        """One part of the face on to its next choice (None: back to the face as it was made)."""
        from . import portrait
        if part is None:
            self.portrait_look = {}
        else:
            seed, gender = self._face_seed()
            self.portrait_look = portrait.split(portrait.step(seed, part, gender))[1]
        try:
            seed, gender = self._face_seed()
            now = portrait.shown(seed, gender)
            self.portrait_part_note.configure(text=('%s: %s' % (part, {'Cut': portrait.CUTS[now['Cut']], 'Cyber-eye': ('no', 'yes')[now['Cyber-eye']],
                                                                     'Chrome jaw': ('no', 'yes')[now['Chrome jaw']], 'Ink': portrait.INKS[now['Ink']]}.get(part, '%d of %d' % (now[part] + 1, dict(portrait.PARTS)[part]))))
                                              if part else 'as made')
            item, scale = self.portrait_items[int(self.portrait_pick) % len(portrait.PREMADE)]      # the picked face in the grid shows it too
            self.portrait_tweaked = portrait.photo(self.tk, self.root, seed, (), '', scale, '', gender)
            self.portrait_canvas.itemconfigure(item, image=self.portrait_tweaked)
        except Exception:
            pass
        self._update_preview()

    def _pick_face(self, n):
        if getattr(self, 'portrait_look', None):          # leaving a changed face: the grid shows it as made again
            try:
                item, _ = self.portrait_items[int(self.portrait_pick) % len(self.portrait_faces)]
                self.portrait_canvas.itemconfigure(item, image=self.portrait_faces[int(self.portrait_pick) % len(self.portrait_faces)])
            except Exception:
                pass
        self.portrait_pick = n
        self.portrait_look = {}
        self.portrait_canvas.itemconfigure('frame', outline='')
        self.portrait_canvas.itemconfigure('frame-%d' % n, outline=self.colors['Accent'])
        self._update_preview()

    def pick_background(self, background_id):
        self.background = background_id
        record = next((b for b in self.background_choices if b['Id'] == background_id), None)
        for key, button in self.background_buttons.items():           # the picked one is pressed in
            button.select(key == background_id)
        if record is not None:
            gives = ['%s +%d' % (skill, ranks) for skill, ranks in record.get('Skills', {}).items()]
            gives += ['%+d credits' % record['Credits']] if record.get('Credits') else []
            gives += ['deck integrity +%d' % record['Integrity']] if record.get('Integrity') else []
            gives += ['%s %+d' % (faction, amount) for faction, amount in record.get('Standing', {}).items()]
            self.background_line.configure(text='%s  (%s)\n%s' % (record['Line'], ', '.join(gives), '\n'.join('+ ' + t for t in record.get('PerkText', []))),
                                           wraplength=760, justify='left')
        self._update_preview()

    def new_runner(self, handle, seed=None):
        import time
        handle = str(handle).strip()
        if not valid_handle(handle):
            self.boot_note.configure(text='That name will not do: letters, digits, - and _, 20 at most, and not a - at the end.')
            return
        path = save_path_for(self.saves, handle)
        if os.path.exists(path):
            self.boot_note.configure(text='A runner of that name is saved already. Continue it, or pick another name.')
            return
        os.makedirs(self.saves, exist_ok=True)
        game, lines = console.start(handle, int(time.time()) % 1000000 if seed is None else seed, path, self.data,
                                    background=getattr(self, 'background', ''), difficulty_level=getattr(self, 'difficulty', 'normal'),
                                    tutorial=bool(getattr(self, 'tutorial_pick', False)), attributes=getattr(self, 'attr_buy', None),
                                    role=getattr(self, 'role_pick', 'decker'))
        from . import portrait
        face_seed, gender = self._face_seed()
        game['State']['Portrait'] = {'Seed': face_seed, 'Gender': gender}
        self.saved_at = ''
        if self.settings.get('tutorial', True) is not False:
            game['State']['Tutor'] = True                 # a new runner starts with the tutorial coach (owner 14:19)
            from . import tutorial
            lines = list(lines) + tutorial.coach(game)
        self.show_deck(game, lines)
        self._boot_sequence(game, new=True)

    def sh2_welcome(self):
        """SH2, once: what this build is, in six lines, with the demo and the manual page a click away."""
        from . import rig
        P = rig.PALETTE
        self.settings['sh2_welcome_seen'] = True
        self._save_settings()
        win = rig.make_bay(self, 'SPLIT HORIZON 2', card=700)
        win.configure(bg=P['Glass'], highlightthickness=3, highlightbackground=P['Cyan'])
        self.tk.Label(win, text='SPLIT HORIZON 2 - THE CREW', bg=P['Glass'], fg=P['Cyan'], font=self.crt(30)).pack(pady=(14, 2))
        self.tk.Label(win, text='Pick your role. Run your crew.', bg=P['Glass'], fg=P['Magenta'], font=self.crt(16)).pack()
        for line in ('Five roles: Decker, Gun, Mage, Face, Rigger. Pick one when you make a runner, or change it in Settings.',
                     'A job has a part for each: the drone, the desk, the crossing, the floor, the net, the van.',
                     'The crew\'s bots play the parts you do not. Click a face on the ribbon to take one over.',
                     'Crew jobs, spotlight jobs and a heist each act come by text.',
                     'Every number is yours to tweak: Settings > Crew bots > Open the tuning file.',
                     'The main game in C:\\Scripts\\SplitHorizon is untouched. This one lives in C:\\Scripts\\SH2.'):
            self.tk.Label(win, text='  ' + line, bg=P['Glass'], fg=P['Phosphor'], font=self.crt(12), wraplength=640, justify='left', anchor='w').pack(fill='x', padx=24, pady=1)
        row = self.tk.Frame(win, bg=P['Glass'])
        row.pack(pady=(10, 14))
        self._button(row, 'Watch a heist (demo)', lambda: (win.destroy(), self.showcase()), color='Accent')
        self._button(row, 'Read: Every role', lambda: (win.destroy(), self.manual_window('every-role')))
        self._button(row, 'Close', win.destroy)
        win.bind('<Key>', lambda *e: e and (win.destroy(), 'break')[1])
        self.sh2_welcome_win = win
        return win

    def showcase(self, seed=None):
        """SH2: a demo heist to watch: a Gun with a full crew (Sable, Odile, Wren, Dutch) at act 3, the heist on the
        board, watch mode on; the bots play every part, the drone to the van. Nothing is saved."""
        import time
        from . import crewjobs, jobs as jobs_module
        game, lines = console.start('Showcase', int(time.time()) % 1000000 if seed is None else seed, '', self.data, role='gun')
        state = game['State']

        def answer():
            k = 0
            while console.prompt(game) == 'choice' and k < 40:
                console.command(game, '1')
                k += 1
        answer()
        from . import journal
        journal.add_credits(state, 20000 - int(state['Credits']), 'job', 'the demo heist\'s float')
        state['Act'] = 3
        state['Flags'] = list(state['Flags']) + ['met-wren']
        for who in ('odile', 'wren', 'dutch'):
            answer()
            console.command(game, 'hire %s' % who)
        answer()
        state['Tutor'] = False
        console.command(game, 'party watch on')
        job = crewjobs.offer(state, game['Content'], demo=True)       # the demo has no story behind it: the finale's When is not asked
        number = next((n for n, j in enumerate(jobs_module.board(game), 1) if j['Id'] == (job or {}).get('Id')), 0)
        self.saved_at = ''
        self.show_deck(game, ['THE HEIST (a demo). Watch mode is on: the bots play every part. Click any face to take a part;',
                              'Settings > Watch mode off gives you your own. Nothing here is saved.'])
        if number:
            self.root.after(800, lambda: self.game is game and self.send('take %d' % number))
        return game

    def continue_runner(self, path):
        import time
        try:
            game, lines = console.start('runner', 0, path, self.data)
        except state_module.StateError as error:
            return self.show_boot(common(self.strings, 'LoadFailed', 'That save will not load. It is not changed. {why}').replace('{why}', str(error)))
        self.saved_at = time.strftime('%H:%M', time.localtime(os.path.getmtime(path)))
        self.show_deck(game, lines)
        self._boot_sequence(game, new=False)
        if self.settings.get('recap_screen', True) is not False:     # owner 13:07: the recap is the first screen when you come back
            booting = self.threaded and self.settings.get('boot_sequence') is not False
            self.root.after(2600 if booting else 300, lambda: self.game is game and self.previously_window())

    # -------- the deck in its frame

    def _menus(self):
        tk = self.tk
        bar = tk.Menu(self.root, bg=STEEL['Bar'], fg=STEEL['Ink'], activebackground='#4A5259', activeforeground='#FFC56A', font=self.font(10), tearoff=0)
        self.menus = {}

        def menu(name, items):
            m = tk.Menu(bar, tearoff=0, bg='#1C2024', fg=STEEL['Ink'], activebackground='#4A5259', activeforeground='#FFC56A', selectcolor='#FFC56A',
                        font=self.font(10), relief='flat', bd=1)
            for item in items:
                if item is None:
                    m.add_separator()
                elif item[0] == 'check':
                    m.add_checkbutton(label=item[1], variable=item[2], command=item[3], accelerator=item[4] if len(item) > 4 else '')
                else:
                    m.add_command(label=item[0], command=item[1], accelerator=item[2] if len(item) > 2 else '')
            m.configure(postcommand=lambda tab=MENU_TABS.get(name): self.show_tab(tab))
            bar.add_cascade(label=name, menu=m)
            self.menus[name] = m

        self.read_var = tk.BooleanVar(self.root, value=self.settings.get('read_aloud', True) is not False)
        menu('File', (('New runner or load', self.leave_runner), ('Save', lambda: self.do('save'), 'Ctrl+S'), ('Quicksave', self.quicksave, 'F9'),
                      ('Quickload', self.quickload, 'F10'), ('Save a copy (a slot)', self.save_slot), None, ('Settings...', self.settings_window), None, ('Quit', self.close)))
        menu('Run', [(label, lambda c=command: self.do(c)) for label, command in RIBBON[0][1]])
        menu('Deck', [(label, lambda c=command: self.do(c)) for label, command in RIBBON[1][1]])
        menu('City', [(label, lambda c=command: self.do(c)) for label, command in RIBBON[2][1]])
        menu('Runner', [(label, lambda c=command: self.do(c)) for label, command in RIBBON[3][1]] + [None, ('The story so far (recap)', lambda: self.do('recap')), ('Rest a day', lambda: self.do('rest')), ('Achievements', lambda: self.achievements_window()), ('Character sheet (print or save as PDF)', lambda: self.print_sheet())])
        self.picture_var = tk.BooleanVar(self.root, value=self.settings.get('pictures', True) is not False)
        self.sound_var = tk.BooleanVar(self.root, value=self.settings.get('sound', True) is not False)
        self.hardcore_var = tk.BooleanVar(self.root, value=self.settings.get('hardcore', False) is True)
        self.card_var = tk.BooleanVar(self.root, value=self.settings.get('summary_card', True) is not False)
        self.matrix_var = tk.BooleanVar(self.root, value=self.settings.get('matrix_auto', True) is not False)
        self.dice_var = tk.BooleanVar(self.root, value=self.game is None or self.game['State'].get('ShowDice', True) is not False)
        self.ticker_var = tk.BooleanVar(self.root, value=self.settings.get('ticker', True) is not False)
        # Settings: everything you set, in its own menu (owner 2026-11-26 00:58: "add a settings tab to menu, move setting type
        # things from under view"); View keeps what you look at
        menu('Settings', [('All settings...', self.settings_window), None,
                          ('check', 'Sound', self.sound_var, self._sound_toggled), ('check', 'Pictures', self.picture_var, self._pictures_toggled),
                          ('check', 'Read aloud', self.read_var, self._read_toggled)] +
                         [('Voice: %s%s' % (label[len('Piper: '):], '   (now)' if self.settings.get('voice', '') == label else ''), lambda v=label: self._pick_voice(v))
                          for label, _ in speech.piper_voices()] +
                         [('Voice: Windows%s' % ('   (now)' if self.settings.get('voice', '') == 'windows' else ''), lambda: self._pick_voice('windows'))] +
                         [('Reading speed: %s%s' % (name, '   (now)' if speech.speed_name(self.settings.get('rate', 0)) == name else ''), lambda r=rate: self._pick_rate(r))
                          for name, rate in speech.SPEEDS] +
                         [None, ('check', 'Show the dice: every roll, its odds and why', self.dice_var, lambda: self.send('dice %s' % ('on' if self.dice_var.get() else 'off'))),
                          ('check', 'Open the Lattice when you jack in', self.matrix_var, self._matrix_toggled),
                          ('check', 'Hardcore: the clock runs while you think', self.hardcore_var, self._hardcore_toggled),
                          ('Puzzles: mixed (each ICE its own puzzle)', lambda: self.send('puzzles mixed')), ('Puzzles: code only (best by ear)', lambda: self.send('puzzles code'))] +
                         [('Difficulty: %s' % name.title(), lambda n=name: self.send('difficulty %s' % n)) for name in ('easy', 'normal', 'hard', 'master')] +
                         [None, ('check', 'While-you-slept card each new day', self.card_var, self._card_toggled),
                          ('check', 'Stock ticker', self.ticker_var, self._ticker_toggled),
                          ('Tutorial tips on', lambda: self.do('tutorial on')), ('Tutorial tips off', lambda: self.do('tutorial off'))] +
                         [None] + [(label + ('   (now)' if self.chronos_seconds() == seconds else ''), lambda s=seconds: self._chronos_pace(s)) for label, seconds in self.CHRONOS_PACE])
        menu('View', [('Read that again', self.read_again, 'F5'), ('Stop reading', self._quiet, 'Esc'), None,
                      ('The Lattice', lambda: self.do('open:matrix')), ('The dossier', lambda: self.do('open:dossier')), ('The phone', lambda: self.do('open:phone')),
                      ('The market board (pop-out)', self.market_window), ('The papers (pop-out)', self.news_window),
                      None, ('Larger text', lambda: self.resize_text(1), 'Ctrl++'), ('Smaller text', lambda: self.resize_text(-1), 'Ctrl+-')])
        from . import content as content_module
        topics = content_module.read_help(os.path.join(self.data, 'help'))
        menu('Help', [('The manual (every page, with an index)', lambda: self.manual_window()), None,
                      ('Tutorial: a first run, step by step', lambda: self.do('help tutorial')),
                      ('Tutorial tips on', lambda: self.do('tutorial on')), ('Tutorial tips off', lambda: self.do('tutorial off')),
                      None, ('How to play', lambda: self.do('help'))] + [None] +
             [(page['Title'], lambda t=topic: self.do('help ' + t)) for topic, page in topics.items()] + [None, ('About', self.about)])
        old = getattr(self, 'menubar', None)
        self.menubar = bar                        # THE RIG: no system menu bar; the strip at the top of the frame posts these
        if self.settings.get('classic_menu') is True:
            self.root.config(menu=bar)
        if old is not None:
            try:
                old.destroy()                     # each board built a new bar and kept the old ones
            except Exception:
                pass
        self.root.bind('<F5>', lambda event: self.read_again())
        self.root.bind('<Escape>', self._escape)
        self.root.bind('<Control-s>', lambda event: self.do('save'))
        self.root.bind('<F9>', lambda event: self.quicksave())
        self.root.bind('<F10>', lambda event: self.quickload())
        for n in range(1, 6):                             # SH2: Ctrl+1 to 5 takes a part on the party bar (1 is you)
            self.root.bind('<Control-Key-%d>' % n, lambda event, i=n - 1: self._party_key(i))
        self.root.bind('<Control-plus>', lambda event: self.resize_text(1))
        self.root.bind('<Control-equal>', lambda event: self.resize_text(1))
        self.root.bind('<Control-minus>', lambda event: self.resize_text(-1))

    MUSIC = {'rain': 'city', 'drone': 'net', 'floor': 'fight'}      # SH2-24: the floor's own loop (tools/make_floor_music.py)

    def ambience(self, name):
        """The loop to play for a place: the music (city on the board, net in a run) when Settings > Music is on (the
        default, THE RIG), or the plain ambience (rain, the drone)."""
        if self.settings.get('music', True) is not False and os.path.isfile(os.path.join(self.data, 'sound', self.MUSIC.get(name, name) + '.wav')):
            return self.MUSIC.get(name, name)
        return name

    def sfx(self, name='click'):
        """A short rig sound (click, panel) when sound is on; never an error."""
        try:
            var = getattr(self, 'sound_var', None)
            on = bool(var.get()) if var is not None else self.settings.get('sound', True) is not False
            if on:
                self.audio.effect(os.path.join(self.data, 'sound'), name, True)
        except Exception:
            pass

    def _boot_sequence(self, game, new):
        """The deck powers up (THE RIG, a 90s cold boot): a BIOS screen types itself over the frame for a second or two,
        with the modem's handshake, then lifts. A click or a key skips it; Settings 'boot_sequence' false turns it off.
        Only in the real window (the tests and the reader do not wait for it)."""
        if not self.threaded or self.settings.get('boot_sequence') is False:
            return
        tk, state = self.tk, game['State']
        cover = tk.Frame(self.root, bg='#000000')
        cover.place(x=0, y=0, relwidth=1, relheight=1)
        cover.lift()
        text = tk.Text(cover, bg='#000000', fg='#FFC56A', font=self.crt(16), relief='flat', bd=0, highlightthickness=0, padx=60, pady=50, cursor='none')
        text.pack(fill='both', expand=True)
        deck = state.get('Deck') or {}
        names = {p['Id']: p['Name'] for p in game['Content'].get('Programs', [])}
        loaded = '  '.join(names.get(str(p), str(p)).upper() for p in deck.get('Loaded', []))
        script = ['SYN3RGY BIOS v0.9.%d    (c) whoever owned this deck before you' % (int(state.get('Day', 1)) % 10), '',
                  'CPU ............................ OK', 'MEMORY ......................... %d SLOTS OK' % int(deck.get('MemoryMax', 4)),
                  'INTEGRITY ...................... %d' % int(deck.get('Integrity', 5)),
                  'LOADOUT ........................ %s' % (loaded or 'EMPTY'),
                  'NEURAL LINK .................... %s' % str(state.get('Handle', '')).upper(),
                  'PORT MERIDIAN GRID ............. CARRIER DETECT', '',
                  ('HELLO, %s.' if new else 'WELCOME BACK, %s.') % str(state.get('Handle', '')).upper()]
        self.sfx('jackin')
        done = {'over': False}

        def finish(event=None):
            if done['over']:
                return
            done['over'] = True
            try:
                cover.destroy()
            except Exception:
                pass
            try:
                self.entry.focus_set()
            except Exception:
                pass

        def step(i):
            if done['over'] or not cover.winfo_exists():
                return
            if i < len(script):
                text.insert('end', script[i] + '\n')
                self.root.after(110 if script[i] else 60, lambda: step(i + 1))
            else:
                self.root.after(700, finish)
        for sequence in ('<Button-1>', '<Key>'):
            text.bind(sequence, finish)
            cover.bind(sequence, finish)
        text.focus_set()
        step(0)

    def _bay(self, title):
        """A screen inside the rig's frame (rig.make_bay), or a window before the frame is up."""
        from . import rig
        return rig.make_bay(self, title)

    def _escape(self, event=None):
        """Esc, the 90s way: it closes the screen on top; with none open it hushes the reader; with nothing to hush it
        brings up the game menu (and Esc again puts it away)."""
        widget = getattr(event, 'widget', None)
        try:
            if widget is not None and not widget.winfo_exists():
                return 'break'                            # the screen's own Esc already closed it: one key, one close
        except Exception:
            return 'break'
        if [b for b in getattr(self, 'bays', []) if b.winfo_exists()]:
            self.close_top_bay()
        elif getattr(self, 'voice_job', None) is not None:
            self._quiet()
        elif self.game is not None:
            self.game_menu()
        return 'break'

    def game_menu(self):
        """The pause card (Esc with nothing open): resume, save, load, settings, the manual, quit, each a plate."""
        from . import rig
        old = getattr(self, 'pause_card', None)
        if old is not None and old.winfo_exists():
            return old
        card = rig.make_bay(self, 'GAME MENU', card=440)
        card.title('Game menu - Split Horizon')
        body = self.tk.Frame(card, bg=rig.PALETTE['Back'], padx=40, pady=18)
        body.pack(fill='both', expand=True)
        self.tk.Label(body, text='SPLIT HORIZON', bg=rig.PALETTE['Back'], fg=rig.PALETTE['Magenta'], font=self.font(18, True)).pack(pady=(0, 2))
        state = self.game['State']
        self.tk.Label(body, text='%s  -  day %d  -  %s' % (state.get('Handle', ''), int(state['Day']), ('saved %s' % self.saved_at) if self.saved_at else 'not saved yet'),
                      bg=rig.PALETTE['Back'], fg=rig.PALETTE['PhosphorDim'], font=self.font(10)).pack(pady=(0, 14))

        def then(action):
            def go():
                try:
                    card.destroy()
                except Exception:
                    pass
                action()
            return go
        for label, action, main in (('RESUME', lambda: None, True), ('SAVE   [Ctrl+S]', lambda: self.do('save'), False),
                                    ('QUICKSAVE   [F9]', self.quicksave, False), ('QUICKLOAD   [F10]', self.quickload, False),
                                    ('RECAP', self.previously_window, False), ('CHARACTER SHEET', self.print_sheet, False),
                                    ('SETTINGS', self.settings_window, False), ('THE MANUAL   [F1]', self.manual_window, False),
                                    ('NEW RUNNER OR LOAD', self.leave_runner, False), ('QUIT', self.close, False)):
            rig.make_button(self, body, label, then(action), main=main, font=self.font(12, True), width=320, height=40).pack(pady=4)
        self.pause_card = card
        return card

    def toggle_fullscreen(self):
        try:
            on = not bool(self.root.attributes('-fullscreen'))
            self.root.attributes('-fullscreen', on)
            self.settings['fullscreen'] = on
            self._save_settings()
        except Exception:
            pass
        return 'break'

    def close_top_bay(self):
        """Esc: closes the screen on top of the frame (the Lattice, the Dossier, the Phone), or stops the reader."""
        bays = [b for b in getattr(self, 'bays', []) if b.winfo_exists()]
        self.bays = bays
        if bays:
            bays[-1].close_bay()
        else:
            self._quiet()

    def _menu_strip(self, frame):
        """The menus as engraved words on the frame's top rail (THE RIG: no grey Windows bar). A click posts the menu under
        the word; F1 opens the manual. Settings > 'classic_menu' in settings.json brings the system bar back."""
        tk = self.tk
        rail = tk.Canvas(frame, height=24, highlightthickness=0, bd=0, bg=STEEL['Bar'])
        rail.pack(fill='x')
        rail.create_image(0, 0, anchor='nw', image=self.kit.strip(2600, 24, 9))
        x = 10
        for name in self.menus:
            tag = 'menu-%s' % name
            item = rail.create_text(x, 12, text=name.upper(), anchor='w', fill=STEEL['Ink'], font=self.font(10, True), tags=tag)
            bbox = rail.bbox(item)
            rail.tag_bind(tag, '<Button-1>', lambda e, n=name, x0=bbox[0]: self.menus[n].post(rail.winfo_rootx() + x0 - 4, rail.winfo_rooty() + 24))
            rail.tag_bind(tag, '<Enter>', lambda e, t=tag: (rail.itemconfigure(t, fill='#FFC56A'), rail.configure(cursor='hand2')))
            rail.tag_bind(tag, '<Leave>', lambda e, t=tag: (rail.itemconfigure(t, fill=STEEL['Ink']), rail.configure(cursor='')))
            x = bbox[2] + 22
        rail.create_text(4000, 12, text='', anchor='e', tags='rail-right')
        self.root.bind('<F1>', lambda event: self.manual_window())          # F1: the manual, as in every game of the day
        self.menu_rail = rail

    def _bezel(self, parent, seed):
        """A panel in a chrome rim with an engraved, brushed title strip. Returns (rim, caption canvas, body)."""
        tk = self.tk
        rim = tk.Frame(parent, bg=STEEL['Rim'], bd=0)
        mid = tk.Frame(rim, bg=STEEL['Groove'])
        mid.pack(fill='both', expand=True, padx=1, pady=1)
        cap = tk.Canvas(mid, height=26, highlightthickness=0, bd=0, bg=STEEL['Bar'])
        cap.pack(fill='x')
        cap.create_image(0, 0, anchor='nw', image=self._steel(1300, 26, seed))
        cap.create_text(11, 14, anchor='w', text='', fill=STEEL['Ink'], font=self.font(10, True), tags='title')
        body = tk.Frame(mid, bg=self.colors['Panel'])
        body.pack(fill='both', expand=True, padx=3, pady=(0, 3))
        return rim, cap, body

    def show_deck(self, game, first_lines):
        tk = self.tk
        self.game, self.screen, self.typed_digits = game, '', ''
        self.tab = 'RUN'
        self.colors = palette(self.neon, synergy.deck_tier(game['State']))
        colors = self.colors
        frame = self._clear()
        frame.configure(bg=STEEL['Frame'])
        self._menus()
        self._menu_strip(frame)
        self.ribbon = tk.Canvas(frame, height=80, highlightthickness=0, bd=0, bg=STEEL['Bar'])
        self.ribbon.pack(fill='x')
        self.ribbon.bind('<Configure>', self._resized)
        # the stock ticker (owner 15:03): the Meridian 25 crawling under the ribbon; click it for the board
        self.ticker = tk.Canvas(frame, height=24, highlightthickness=0, bd=0, bg='#050A08', cursor='hand2')
        if self.ticker_var.get():
            self.ticker.pack(fill='x')
        self.ticker.bind('<Button-1>', lambda event: self.market_window())
        self._ticker_x = None
        if not getattr(self, 'ticker_job', None):
            self.ticker_job = self.root.after(60, self._ticker_step)
        self.status = tk.Frame(frame, bg='#070908', highlightthickness=1, highlightbackground='#4A5259')     # the LED strip (THE RIG)
        self.status.pack(side='bottom', fill='x', padx=8, pady=(0, 6))
        # the footer: date, time, money and the rest at a glance (owner 15:08); a hidden label keeps the old line for the tests
        self.status_main = tk.Label(self.status, bg='#070908', fg=STEEL['Ink'], anchor='w', font=self.font(10), padx=10)
        self.status_heat = tk.Label(self.status, bg='#070908', fg=STEEL['Ink'], anchor='w', font=self.font(10, True))
        self.footer = {}
        for key in ('date', 'time', 'money', 'owe', 'billing', 'satisfied', 'crew', 'heat', 'rank', 'saved'):
            label = tk.Label(self.status, bg='#070908', fg=STEEL['Ink'], font=self.crt(11) if key in ('date', 'time', 'money', 'owe', 'billing') else self.font(10), padx=6, pady=3,
                             anchor='w')          # squeezed on a narrow screen it loses its tail, never both ends ("aved y")
            label.pack(side='left')
            self.footer[key] = label
        self.footer['money'].configure(cursor='hand2')
        self.footer['money'].bind('<Button-1>', lambda event: self.life_window())
        self.footer['billing'].configure(cursor='hand2')
        self.footer['billing'].bind('<Button-1>', lambda event: self.life_window())
        self.pc_clock = tk.Label(self.status, bg='#070908', fg='#8A8273', font=self.font(9), padx=8)
        self.chronos_label = tk.Label(self.status, bg='#070908', fg=STEEL['Ink'], font=self.font(10, True), padx=6, cursor='hand2')
        self.chronos_label.bind('<Button-1>', lambda event: self._chronos_cycle())
        explain = {'date': 'The day of the campaign. Day 1 was a Monday; every Sunday is billing day.',
                   'time': 'The time in Meridian. Errands take hours; Chronos moves the clock on its own on the board. Past midnight the next day starts.',
                   'money': 'Your credits. Click for the Life window: money, your place, happiness, bets.',
                   'owe': 'Everything you owe: Marrow for the deck, Rook, and the clinic and bills on your debt. Red when it costs interest.',
                   'billing': 'Sunday is billing day: rent, living, feeding the crew, the rig and Marrow\'s deck payment. What you cannot pay goes on your debt.',
                   'satisfied': 'How well you live (0-100). Sharp at 60, on top of the world at 80: clients pay more and you hold your nerve longer.',
                   'crew': 'Your crew and the beds where you live. Not enough beds and they sleep on the floor and like you less.',
                   'heat': 'How many people are looking for you (20 is the top). Over 10 it is dangerous: raids, worse prices, hunters.',
                   'rank': 'The act of the story, your level, and your deck\'s tier.', 'saved': 'When the game was last saved (Ctrl+S, or F9 for a quicksave).'}
        for key, words in explain.items():
            self.footer[key].bind('<Enter>', lambda event, w=words: self._show_tip(w, event.x_root, event.y_root - 30))
            self.footer[key].bind('<Leave>', lambda event: self._hide_tip())
        self.status_voice = tk.Label(self.status, bg='#070908', fg=STEEL['Ink'], anchor='e', font=self.font(10), padx=10, cursor='hand2')
        self.pc_clock.pack(side='right')
        self.chronos_label.pack(side='right')
        self.status_voice.pack(side='right')
        self.status_voice.bind('<Button-1>', lambda event: (self.read_var.set(not self.read_var.get()), self._read_toggled()))
        # sound (effects and ambience) and its volume, apart from the reading voice (owner 2026-11-25 14:00)
        self.ambient_scale = tk.Scale(self.status, from_=0, to=100, orient='horizontal', length=110, showvalue=False, bg='#070908', fg=STEEL['Ink'],
                                      troughcolor='#0E1012', activebackground='#FFC56A', highlightthickness=0, bd=0, sliderlength=14, command=self._ambient_changed)
        self.ambient_scale.set(self.ambient_volume())
        if self.root.winfo_screenwidth() >= 2200 or self.settings.get('ambient_on_bar') is True:      # roomy screens only; Settings has it
            self.ambient_scale.pack(side='right', padx=(0, 6))
            tk.Label(self.status, text='ambient', bg='#070908', fg=STEEL['Ink'], font=self.font(10)).pack(side='right')
        for word, action in (('life', self.life_window), ('phone', self.phone_window)):
            link = tk.Label(self.status, text='', bg='#070908', fg=STEEL['Ink'], font=self.font(10, True), padx=8, cursor='hand2')
            link.bind('<Button-1>', lambda event, a=action: a())
            link.pack(side='right')
            setattr(self, 'status_' + word, link)
        self.status_sound = tk.Label(self.status, bg='#070908', fg=STEEL['Ink'], anchor='e', font=self.font(10, True), padx=10, cursor='hand2')
        self.status_sound.pack(side='right')
        self.status_sound.bind('<Button-1>', lambda event: self._sound_button())
        for label in self.footer.values():                # the right-hand switches are packed first, so they never get squeezed out
            label.pack_forget()
            label.pack(side='left')
        main = tk.Frame(frame, bg=STEEL['Frame'])
        main.pack(fill='both', expand=True, padx=8, pady=8)
        self.main_area = main                             # the bays (Matrix, Dossier, Phone) open over this (rig.make_bay)
        self.bays = []
        right, self.deck_cap, right_body = self._bezel(main, 11)
        right.pack(side='right', fill='y')
        right.configure(width=470)
        right.pack_propagate(False)
        left, self.console_cap, left_body = self._bezel(main, 5)
        left.pack(side='left', fill='both', expand=True, padx=(0, 8))
        self.panel = tk.Canvas(right_body, bg=colors['Panel'], highlightthickness=0, bd=0)
        panel_bar = self._scrollbar(right_body, self.panel.yview)
        panel_bar.pack(side='right', fill='y')
        self.panel.configure(yscrollcommand=panel_bar.set)
        self.panel.pack(fill='both', expand=True)
        self.panel.bind('<MouseWheel>', lambda event: self.panel.yview_scroll(-1 if event.delta > 0 else 1, 'units'))
        self.panel.bind('<Button-4>', lambda event: self.panel.yview_scroll(-1, 'units'))
        self.panel.bind('<Button-5>', lambda event: self.panel.yview_scroll(1, 'units'))
        # the console: the log, the YOUR MOVE strip, the line you may type in
        entry_row = tk.Frame(left_body, bg=colors['Panel'])
        entry_row.pack(side='bottom', fill='x', padx=8, pady=(4, 8))
        self.prompt = tk.Label(entry_row, text='', bg=colors['Panel'], fg=colors['Accent2'], font=self.font(12, True))
        self.prompt.pack(side='left')
        self.entry = tk.Entry(entry_row, bg=STEEL['Well'], fg=colors['Text'], insertbackground=colors['Accent'], font=self.font(12), relief='flat', bd=0,
                              highlightthickness=1, highlightbackground=STEEL['Rim'], highlightcolor=colors['Accent2'])
        self.entry.pack(side='left', fill='x', expand=True, padx=(8, 0), ipady=4)
        self.entry.bind('<Return>', lambda event: self.send(self.entry.get()))
        self.entry.bind('<Alt-Return>', lambda event: self.toggle_fullscreen())      # Alt+Enter is the screen, not a send
        for digit in '123456789':                         # number keys click the YOUR MOVE buttons when the line is empty
            self.root.bind('<Key-%s>' % digit, lambda event, d=digit: self._number_key(d))
        self.entry.bind('<Up>', lambda event: self._recall(-1))
        self.entry.bind('<Tab>', lambda event: self._complete())          # Tab finishes a command, the way a shell does
        self.entry.bind('<Down>', lambda event: self._recall(1))
        self.strip = tk.Frame(left_body, bg=STEEL['Well'], highlightthickness=1, highlightbackground=colors['Line'])
        self.strip.pack(side='bottom', fill='x', padx=8, pady=(4, 0))
        strip_head = tk.Frame(self.strip, bg=STEEL['Well'])
        strip_head.pack(fill='x', padx=8, pady=(6, 2))
        tk.Label(strip_head, text='YOUR MOVE', bg=STEEL['Well'], fg=colors['Accent'], font=self.font(10, True)).pack(side='left')
        self.strip_title = tk.Label(strip_head, text='', bg=STEEL['Well'], fg=colors['Text'], font=self.font(11), anchor='w', justify='left', wraplength=520)
        self.strip_title.pack(side='left', padx=(10, 0), fill='x', expand=True)
        for word, command in (('stop', self._quiet), ('read again', self.read_again)):
            link = tk.Label(strip_head, text='[%s]' % word, bg=STEEL['Well'], fg=colors['Dim'], font=self.font(10), cursor='hand2')
            link.bind('<Button-1>', lambda event, c=command: c())
            link.pack(side='right', padx=(6, 0))
        # the moves scroll when there are more than fit (owner 14:19: scroll bars where appropriate)
        moves_box = tk.Frame(self.strip, bg=STEEL['Well'])
        moves_box.pack(fill='x', padx=8, pady=(2, 8))
        self.moves_canvas = tk.Canvas(moves_box, bg=STEEL['Well'], highlightthickness=0, bd=0, height=60)
        self.moves_bar = self._scrollbar(moves_box, self.moves_canvas.yview)
        self.moves_canvas.configure(yscrollcommand=self.moves_bar.set)
        self.moves_canvas.pack(side='left', fill='x', expand=True)
        self.button_row = tk.Frame(self.moves_canvas, bg=STEEL['Well'])
        self._moves_window = self.moves_canvas.create_window(0, 0, window=self.button_row, anchor='nw')
        self.moves_canvas.bind('<Configure>', lambda event: self.moves_canvas.itemconfigure(self._moves_window, width=event.width))
        self.button_row.bind('<Configure>', lambda event: self._fit_soon())
        for widget in (self.moves_canvas, self.button_row):
            widget.bind('<MouseWheel>', lambda event: self.moves_canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units'))
        # the picture strip (the graphics push): scenes, the Lattice, and the map of Meridian with the jobs pinned on it
        tall = self.root.winfo_screenheight() >= 900
        self.picture = tk.Canvas(left_body, height=240 if tall else 180, bg=colors['Panel'], highlightthickness=0, bd=0)
        self.picture.bind('<Configure>', lambda event: self._picture_soon())
        if self.threaded and not getattr(self, '_rain_job', None):          # the real window only (the tests do not wait for weather)
            self._rain_job = self.root.after(200, self._rain_tick)
        if self.picture_var.get() and self.art:
            self.picture.pack(side='top', fill='x')
        self.log = tk.Text(left_body, bg=colors['Panel'], fg=colors['Text'], font=self.crt(self.text_size), wrap='word', relief='flat', padx=10, pady=8,
                           state='disabled', highlightthickness=0, bd=0, cursor='arrow')
        log_bar = self._scrollbar(left_body, self.log.yview)
        log_bar.pack(side='right', fill='y')
        self.log.configure(yscrollcommand=log_bar.set)
        self.log.pack(fill='both', expand=True)
        self._tags()
        self.print_lines(first_lines)
        if not getattr(self, 'clock_job', None):
            self.clock_job = self.root.after(1000, self._clock)
        self.audio.loop(os.path.join(self.data, 'sound'), self.ambience('drone' if game['Run'] is not None else 'rain'), bool(self.sound_var.get()))
        self.refresh()
        self.root.after(80, lambda: self.game is game and self._talk_after(first_lines))
        self.read(first_lines)
        self.entry.focus_set()

    def _tags(self):
        colors, size = self.colors, self.text_size
        for tag, color, bold in (('text', 'Text', False), ('dim', 'Dim', False), ('companion', 'Accent2', False), ('head', 'Accent', True),
                                 ('alarm', 'Alarm', True), ('money', 'Money', False), ('voice', 'Text', True), ('refused', 'Money', False), ('echo', 'Dim', False)):
            # a row too wide for the log wraps with a hanging indent, so a table still reads as rows
            self.log.tag_configure(tag, foreground=colors[color], font=self.crt(size), lmargin2=40)       # phosphor text (THE RIG)
        self.log.tag_configure('tutor', foreground='#7FE9FF', background='#0D1A1E', font=self.crt(size), lmargin1=10, lmargin2=40, spacing1=3)   # the tutor's channel
        self.log.tag_configure('dice', foreground='#7FD3FF', font=self.crt(max(9, size - 1)), lmargin1=20, lmargin2=40)   # the rolls (owner 17:20)
        self.log.tag_configure('gloss', underline=True)
        self.log.tag_raise('gloss')
        if not getattr(self, '_gloss_bound', False):
            self._gloss_bound = True
            self.log.tag_bind('gloss', '<Enter>', lambda e: self._gloss_hover(e), add='+')
            self.log.tag_bind('gloss', '<Motion>', lambda e: self._gloss_hover(e), add='+')
            self.log.tag_bind('gloss', '<Leave>', lambda e: self._gloss_off(), add='+')
            self.log.tag_bind('gloss', '<Button-1>', lambda e: self._gloss_hover(e, pin=True), add='+')

    def resize_text(self, step):
        self.text_size = max(9, min(20, self.text_size + step))
        self.settings['text_size'] = self.text_size
        self._save_settings()
        if self.game is not None:
            self.log.configure(font=self.crt(self.text_size))
            self._tags()

    def print_lines(self, lines, tag=None):
        self._throw_dice(lines)
        self.log.configure(state='normal')
        for line in lines:
            for part in str(line).split('\n'):
                at = self.log.index('end-1c')
                self.log.insert('end', part + '\n', tag or line_tag(part))
                if self.settings.get('links', True) is not False and tag != 'echo':
                    try:
                        for a, b, name in glossary.links(self.data, part):     # SH2-21: names you can hover for their card
                            self.log.tag_add('gloss', '%s+%dc' % (at, a), '%s+%dc' % (at, b))
                    except Exception:
                        pass
                if part.startswith('ACHIEVEMENT  ') and self.settings.get('toasts', True) is not False:   # a trophy pops, as they did
                    self._toast('ACHIEVEMENT UNLOCKED', part[13:], self.achievements_window)
                    self.sfx('panel')
        lines = int(self.log.index('end-1c').split('.')[0])
        if lines > LOG_KEEP:
            self.log.delete('1.0', '%d.0' % (lines - LOG_KEEP + 1))
        self.log.configure(state='disabled')
        self.log.see('end')

    def _throw_dice(self, lines):
        """SH2-20: the d20s in what is about to be printed land in the dice tray (Settings: the dice tray; off with the
        dice hidden or the pictures off). Never an error: the log is the record, the tray is only a picture."""
        try:
            if self.settings.get('dice_tray', True) is False or self.settings.get('pictures', True) is False:
                return
            if self.game is not None and self.game['State'].get('ShowDice', True) is False:
                return
            rolls = dicetray.faces(lines)
            if not rolls:
                return
            if getattr(self, 'dice_tray', None) is None:
                self.dice_tray = dicetray.Tray(self.root, self.tk, self.settings, self.sfx, self.font)
            self.dice_tray.show(rolls)
        except Exception:
            pass

    def do(self, command, confirm='', label=''):
        """One click: a ribbon plate, a menu item or a line of the YOUR MOVE list. Screens are the window's own;
        everything else is a console line, sent as if typed."""
        if self.game is None:
            return
        if confirm and not self.ask(confirm):
            return
        if label and self.settings.get('roll_own') and dicetray.rolls(label) and self.busy is None:
            return self._await_roll(command)              # SH2-25: the die waits for your click (Settings)
        if command == 'recap':
            return self.previously_window()              # the Recap plate: the screen, read aloud (owner 13:07)
        if command == 'open:life':
            return self.life_window()
        if command == 'open:matrix':
            return self.matrix_window()
        if command == 'open:dossier':
            if self.game is not None and console.did(self.game['State'], 'sheet') and self.game['Run'] is None:
                self.read(console.story_update(self.game))      # the tutorial's lesson one waits on a look at your sheet
            return self.dossier_window()
        if command == 'open:phone':
            return self.phone_window()
        if command == 'open:news':
            return self.news_window()
        if command == 'open:board':
            return self.market_window()
        if command.startswith('open:catalogue:'):
            return self.catalogue_window(command.split(':')[2])
        if command.startswith('screen:'):             # a screen is the move list under the frame: clear what covers it (owner 12:30:
            for bay in reversed([b for b in getattr(self, 'bays', []) if b.winfo_exists()]):   # "clicked Markets... it is reading it")
                try:
                    bay.close_bay()
                except Exception:
                    pass
        if command.startswith('screen:job:') or screen_page(command):
            self.screen = command[7:]                 # the ways past a job's obstacle, or another page of a list: the window's own list
            self._quiet()
            self.refresh()
            self.read([])
            return None
        if command.startswith('screen:'):
            name = command[7:]
            self.screen = '' if name == 'jackin' else name
            self.tab = next((group for group, plates in RIBBON if any(c == command for _, c in plates)), self.tab)
            return self.send(SCREEN_VERBS.get(name, 'board'), keep_screen=True)
        if command == 'jackout' and not confirm and self.game['Run'] is not None and not self.game['Run'].get('ObjectiveDone'):
            if not self.ask('The objective is not done. Jack out anyway?'):
                return
        return self.send(command)

    def _await_roll(self, command):
        """SH2-25, roll my own dice (backlog #14; Ashfall has had it since 1.9.25): the move waits in the dice tray
        until you click the die or press Space; Esc puts it down and you choose again. Nothing is rolled until then."""
        try:
            if getattr(self, 'dice_tray', None) is None:
                self.dice_tray = dicetray.Tray(self.root, self.tk, self.settings, self.sfx, self.font)
            at = console.prompt(self.game)
            who = at.split('@')[0] if '@' in at else str(self.game['State'].get('Handle') or 'You')
            note = getattr(self, 'toast_win', None)
            if note is not None and note.winfo_exists():
                note.destroy()                            # a text's note sits on the corner; the text stays in the phone
            self.waiting_roll = command
            self.dice_tray.wait(who, lambda: self._roll_go(command), self._roll_down)
        except Exception:
            self.waiting_roll = None
            return self.do(command)                       # never lose the move: if the tray cannot wait, roll at once

    def _roll_go(self, command):
        self.waiting_roll = None
        return self.do(command)

    def _roll_down(self):
        self.waiting_roll = None
        try:
            self.entry.focus_set()
        except Exception:
            pass

    def send(self, line, keep_screen=False):
        """One line from the keyboard or a click: echo it, hand it to the game, print what comes back, read it."""
        import time as _time
        if self.busy is not None:
            return None                           # the last move is still being worked out: one at a time
        self.last_move = _time.time()
        line = str(line)
        self._quiet()
        self.entry.delete(0, 'end')
        self.typed_digits = ''
        if line.strip() != '':
            self.history.append(line)
        self.history_at = len(self.history)
        if not keep_screen and (line.strip().split()[:1] in (['board'], ['jobs'], ['rest']) or self.screen.startswith('job:')):
            self.screen = ''                          # a job's list of ways is for one click; then the board again
        was_run = self.game['Run'] is not None
        day_before = int(self.game['State']['Day'])
        st = self.game['State']
        self._stats_before = (int(st['Credits']), int(st.get('Xp', 0)), int(st['Heat']), int(st['Level']))
        self._run_name = str(((self.game['Run'] or {}).get('System') or {}).get('Name', '')) if was_run else getattr(self, '_run_name', '')
        from . import phone as phone_module
        unread_before = phone_module.unread(self.game['State'])
        try:
            economy.ensure(self.game['State'])['Harsh'] = bool(self.hardcore_var.get())     # Hardcore: the collector is real
        except Exception:
            pass
        before = sound.snapshot(self.game)
        self.print_lines(['%s> %s' % (console.prompt(self.game), line)], 'echo')
        self._work('command: ' + line, lambda: console.command(self.game, line),
                   lambda lines: self._after_send(line, lines, keep_screen, before, was_run, day_before, unread_before))

    def _after_send(self, line, lines, keep_screen, before, was_run, day_before, unread_before):
        """The second half of send(): what came back is printed, the screen follows, the voice reads."""
        import time
        from . import phone as phone_module
        if self.game is None:
            return None
        self._sounds(before, lines)
        self.print_lines(lines)
        self.said_head = speaker_head(self.art, lines) if self.game['Run'] is None else ''
        if any(str(l).startswith('(autosaved)') or str(l).startswith('Saved to ') for l in lines):
            self.saved_at = time.strftime('%H:%M')
        if self.game['Quit']:
            return self.close(ask=False)
        typed = {verb: name for name, verb in SCREEN_VERBS.items() if name not in ('jackin', 'programs') and name in moves.SCREENS}.get((line.strip().split() or [''])[0].lower())
        if not keep_screen and typed and self.game['Run'] is None:
            self.screen = typed                       # typing "bar" or "crew" opens the same screen a click does
            self.tab = next((group for group, plates in RIBBON if any(c == 'screen:' + typed for _, c in plates)), self.tab)
        if was_run != (self.game['Run'] is not None) or self.game['State']['Pending'] or self.game['State']['PendingEvent']:
            self.screen = ''
        if self.game['Run'] is not None:
            self.tab = 'RUN'                          # jacked in: the run's buttons are the ones that work
        self.refresh()
        view = getattr(self, 'dossier_view', None)
        if view is not None and view.alive():
            try:
                view.fill()                           # the sheet follows the move (a point trained, a chip socketed)
            except Exception:
                pass
        self._matrix_after(was_run, lines, line)
        self._talk_after(lines)
        who, self._bot_who = getattr(self, '_bot_who', ''), ''
        if who:                                           # SH2: a bot's move is read short, and the next one waits for the voice
            short = [l for l in lines if str(l).strip() and not str(l).startswith(('  ', '[ROLL]'))][:2]
            self.read(['%s:' % who] + short)
            if self.read_var.get():
                self._bot_quiet_at = time.time() + 1.0 + len(' '.join(map(str, short))) / 14.0
        else:
            self.read(lines)
        if int(self.game['State']['Day']) > day_before and self.settings.get('summary_card', True) is not False:
            self.root.after(250, lambda: self.night_card(day_before, lines, phone_module.unread(self.game['State']) - unread_before))
        rise = next((str(l) for l in lines if re.match(r'^LEVEL \d+: ', str(l))), None)
        if rise and self.settings.get('summary_card', True) is not False:
            self.root.after(700, lambda: self.level_card(rise))         # over the debrief: the best news last
        if was_run and self.game['Run'] is None and self.settings.get('summary_card', True) is not False:
            stats = getattr(self, '_stats_before', None)
            self.root.after(400, lambda: self.run_card(lines, stats))      # on top of the night card when both come
        self._autopilot_arm()

    # -------- SH2: the bots who play the parts you are not playing (party.py)

    def _ask_notice(self):
        """SH2: a crew member on 'Ask me' whose part is up says so once, and how to take it."""
        from . import party
        if self.game is None:
            return None
        waiting = party.waiting_on(self.game)
        key = waiting and (waiting[0], waiting[2], int(self.game['State']['Day']), int(self.game['State']['Runs']))
        if waiting and key != getattr(self, '_asked', None):
            self._asked = key
            n = next((i for i, m in enumerate(party.members(self.game['State'], self.game['Content']), 1) if m['Id'] == waiting[0]), 0)
            self.print_lines(['%s waits for you (Ask me): %s is yours. Click %s face on the ribbon%s to play it.' % (
                waiting[1], waiting[2], 'his' if (party.crew.member_record(self.game['Content'], waiting[0]) or {}).get('Gender') == 'm' else 'her',
                ' or press Ctrl+%d' % n if n else '')])
        return waiting

    def _autopilot_arm(self):
        """When a crew member's bot has the next move (Sable in the net, Brask on the floor), it makes it after a beat, as
        a typed line, so you watch the job play out one move at a time. Click their face on the ribbon to take over."""
        from . import party
        self._ask_notice()
        if self.game is None or getattr(self, '_auto_after', None) is not None or party.bot_active(self.game) is None:
            return None
        game = self.game

        def go():
            self._auto_after = None
            if self.game is not game or party.bot_active(game) is None:
                return None
            menu = getattr(self, 'pause_card', None)
            menu_up = False
            try:
                menu_up = bool(menu is not None and menu.winfo_exists())
            except Exception:
                pass
            import time as _t
            talking = self.read_var.get() and _t.time() < getattr(self, '_bot_quiet_at', 0)      # let the voice finish the last move
            if self.busy is not None or getattr(self, 'auto_paused', False) or menu_up or talking:   # the game menu (Esc) pauses the bots too
                self._auto_after = self.root.after(400, go)       # a move still being worked out, or you paused them: wait
                return None
            who, line = party.bot_line(game)
            if line:
                self._bot_who = next((m['Name'] for m in party.members(game['State'], game['Content']) if m['Id'] == who), '')
                self.send(line)
        self._auto_after = self.root.after(int(self.settings.get('bot_ms', 700) or 700), go)
        return self._auto_after

    def _open_tuning(self):
        """SH2: data/tuning.json, every number of the role layer, in the system's editor (Notepad on Windows)."""
        from . import tuning
        try:
            if hasattr(os, 'startfile'):
                os.startfile(tuning.DATA)                 # noqa: the owner's own PC
                self.print_lines(['Opened %s. Change a value, save, and start the game again.' % tuning.DATA])
            else:
                self.print_lines(['The tuning file is %s. Change a value, save, and start the game again.' % tuning.DATA])
        except OSError as error:
            self.print_lines(['! could not open %s: %s' % (tuning.DATA, error)])

    def _bot_speed(self, ms):
        self.settings['bot_ms'] = int(ms)
        self._save_settings()

    def _party_key(self, index):
        from . import party
        if self.game is None:
            return None
        members = party.members(self.game['State'], self.game['Content'])
        if index < len(members):
            self.take_part(members[index]['Id'])
        return 'break'

    def take_part(self, member_id):
        """A click on a face in the party bar: play that member's part (their bot stands down), or, on yourself or on the
        one you already play, hand it back."""
        from . import party
        if self.game is None:
            return None
        state = self.game['State']
        g = self.game
        if g['Run'] is None and not (g.get('Fight') or g.get('Desk') or g.get('Getaway') or g.get('Ritual')):
            # between jobs a face opens that character's sheet (the proposal: switching mid-job, sheets between jobs)
            view = self.dossier_window()
            if view is not None:
                view._go('RUNNER' if member_id == 'you' else 'CREW')
            return None
        now = party.ensure(state)['Control']
        target = 'you' if member_id in ('you', now) else member_id
        name = next((m['Name'] for m in party.members(state, self.game['Content']) if m['Id'] == member_id), member_id)
        party.take_control(state, target)
        msg = ('You take %s\'s part. Their bot stands down; click your own face to hand it back.' % name) if target != 'you' else \
            'You play your own part again. The crew are their bots.'
        extra = party.stepped_in(self.game)
        if extra:
            self.print_lines(extra)
        self.print_lines([msg])
        self.read([msg])
        self.refresh()
        self._autopilot_arm()
        return target

    def _party_bar(self, cv, x):
        """The party on the ribbon: you and the seated crew, a face each with the role under it. The one you are playing
        is lit; a bot that is playing now has a green dot. Returns the new x."""
        from . import party, portrait
        if self.game is None:
            return x
        state, content = self.game['State'], self.game['Content']
        cache = self.__dict__.setdefault('_party_faces', {})
        active = party.bot_active(self.game)
        x += 10
        for m in party.members(state, content):
            tag = 'party-%s' % m['Id']
            if m['You']:
                pic = state.get('Portrait') or {}
                key = ('you', pic.get('Seed', state['Handle']), pic.get('Gender', ''))
            else:
                key = (m['Id'], m['Name'].lower(), (party.crew.member_record(content, m['Id']) or {}).get('Gender', ''))
            if key not in cache:
                try:
                    cache[key] = portrait.photo(self.tk, self.root, key[1], (), '', 2, '', key[2])
                except Exception:
                    cache[key] = None
            lit = party.controls(state, m['Id']) and (m['You'] == (party.ensure(state)['Control'] == 'you'))
            cv.create_rectangle(x - 2, 18, x + 49, 77, fill='#0A0F0C', outline='#FFC56A' if lit else '#2A2F34', width=2, tags=tag)
            if cache[key] is not None:
                cv.create_image(x + 24, 46, image=cache[key], tags=tag)
            cv.create_rectangle(x, 64, x + 47, 76, fill='#0B0C0D', outline='', tags=tag)
            cv.create_text(x + 24, 70, text=party.ROLE_NAMES.get(m['Role'], m['Class']).upper(), fill='#FFC56A' if lit else '#43E3FF',
                           font=(self.family, 7, 'bold'), tags=tag)
            if active == m['Id']:
                cv.create_oval(x + 38, 21, x + 46, 29, fill='#7DFF8A', outline='', tags=tag)
            if not m.get('Fit', True):                     # in the clinic: dimmed, CLINIC across the face
                cv.create_rectangle(x, 20, x + 47, 62, fill='#000000', stipple='gray50', outline='', tags=tag)
                cv.create_text(x + 24, 42, text='CLINIC', fill='#FF4040', font=(self.family, 7, 'bold'), tags=tag)
            elif m.get('Freelance'):
                cv.create_text(x + 24, 26, text='FREELANCE', fill='#FFC56A', font=(self.family, 6, 'bold'), tags=tag)
            between = self.game['Run'] is None and not any(self.game.get(k) for k in ('Fight', 'Desk', 'Getaway', 'Ritual'))
            tip = '%s, %s. %s' % (m['Name'], party.ROLE_NAMES.get(m['Role'], m['Class']), 'Click for the sheet (on a job, a click takes the part).' if between else
                                  'You. Click to play your own part.' if m['You'] else ('You are playing this part: click to hand it back to the bot.' if lit else
                                                                                         'Their bot plays this part (%s). Click to play it yourself.' % party.ORDER_TEXT[party.order(state, m['Id'])].lower()))
            cv.tag_bind(tag, '<Button-1>', lambda event, i=m['Id']: (self.sfx(), self.take_part(i)))
            cv.tag_bind(tag, '<Enter>', lambda event, y=tip: (cv.configure(cursor='hand2'), self._show_tip(y, event.x_root, event.y_root + 60)))
            cv.tag_bind(tag, '<Leave>', lambda event: (cv.configure(cursor=''), self._hide_tip()))
            x += 54
        return x

    def level_card(self, line):
        """LEVEL UP, the way the old games stopped everything for it: the new level and rank large, what came with it,
        and a plate straight to spending the skill point."""
        if self.game is None:
            return None
        from . import rig
        P = rig.PALETTE
        m = re.match(r'^LEVEL (\d+): ([^.]+)\.\s*(.*)$', line)
        level, rank, rest = (m.group(1), m.group(2), m.group(3)) if m else ('', '', line)
        self.sfx('win')
        win = rig.make_bay(self, 'LEVEL UP', card=620)
        win.title('Level up')
        win.configure(bg=P['Glass'], highlightthickness=3, highlightbackground=P['Magenta'])
        self.tk.Label(win, text='LEVEL UP', bg=P['Glass'], fg=P['Magenta'], font=self.crt(40)).pack(pady=(12, 0))
        self.tk.Label(win, text='LEVEL %s  -  %s' % (level, rank.upper()) if level else '', bg=P['Glass'], fg=P['Phosphor'], font=self.crt(22)).pack()
        self.tk.Label(win, text=rest, bg=P['Glass'], fg=P['Label'], font=self.crt(13), wraplength=560).pack(pady=(8, 4))
        buttons = self.tk.Frame(win, bg=P['Glass'])
        buttons.pack(pady=(6, 14))
        if int(self.game['State'].get('SkillPoints', 0)) > 0 and self.game['Run'] is None:
            self._button(buttons, 'Spend the skill point', lambda: (win.destroy(), self.dossier_window()), color='Accent')
        self._button(buttons, 'OK', win.destroy)
        win.bind('<Key>', lambda *event: event and (win.destroy(), 'break')[1])      # the key closes the card and does nothing else
        self.level_card_win = win
        return win

    def run_card(self, lines, stats=None):
        """The debrief, as the 90s did it: a card after every run with how it ended in large letters, what it paid, the
        experience, the heat, and the lines that matter. Any key or OK closes it."""
        if self.game is None:
            return None
        from . import rig
        P = rig.PALETTE
        text = [str(l) for l in lines]
        joined = '\n'.join(text)
        if 'JOB DONE' in joined:
            title, colour = 'RUN COMPLETE', '#7DFF8A'
        elif 'TRACED' in joined:
            title, colour = 'TRACED', '#FF4D4D'
        elif 'FLATLINE' in joined.upper():
            title, colour = 'FLATLINED', '#FF4D4D'
        elif 'Out without the objective' in joined:
            title, colour = 'OUT EARLY', '#FFC56A'
        else:
            title, colour = 'JACKED OUT', '#FFC56A'
        start = next((i for i, l in enumerate(text) if l.startswith(('Jacked out', 'TRACED', 'FLATLINE', 'DECK FAILURE')) or 'FLATLINE' in l), 0)
        end = next((i for i, l in enumerate(text) if i > start and l.startswith('Credits:')), len(text))
        keep = [l for l in text[start:end] if l.strip() and not re.match(r'^[A-Za-z0-9]+>', l) and not l.startswith(('Jacked out', '('))][:10]
        if title in ('RUN COMPLETE', 'TRACED', 'FLATLINED'):
            self.sfx('win' if title == 'RUN COMPLETE' else 'fail')     # the level-clear sting, or the bad news
        win = rig.make_bay(self, 'DEBRIEF', card=760)
        win.title('Debrief')
        win.configure(bg=P['Glass'], highlightthickness=3, highlightbackground=colour)
        job = getattr(self, '_run_name', '')
        self.tk.Label(win, text=title, bg=P['Glass'], fg=colour, font=self.crt(34)).pack(anchor='w', padx=18, pady=(10, 0))
        if job:
            self.tk.Label(win, text=job.upper(), bg=P['Glass'], fg=P['Cyan'], font=self.font(11, True)).pack(anchor='w', padx=18)
        st = self.game['State']
        if stats:
            credits, xp, heat, level = stats
            row = self.tk.Frame(win, bg=P['Glass'])
            row.pack(anchor='w', padx=18, pady=(10, 6))
            for label, value, good in (('CREDITS', int(st['Credits']) - credits, True), ('XP', int(st.get('Xp', 0)) - xp, True), ('HEAT', int(st['Heat']) - heat, False)):
                box = self.tk.Frame(row, bg='#070908', highlightthickness=1, highlightbackground=P['GunHi'], padx=14, pady=6)
                box.pack(side='left', padx=(0, 10))
                self.tk.Label(box, text=label, bg='#070908', fg=P['PhosphorDim'], font=self.font(9, True)).pack(anchor='w')
                tone = P['Phosphor'] if value == 0 else (('#7DFF8A' if value > 0 else '#FF4D4D') if good else ('#FF4D4D' if value > 0 else '#7DFF8A'))
                self.tk.Label(box, text='%+d' % value if value else '0', bg='#070908', fg=tone, font=self.crt(22)).pack(anchor='w')
            if int(st['Level']) > level:
                self.tk.Label(row, text='LEVEL %d!' % int(st['Level']), bg=P['Glass'], fg=P['Magenta'], font=self.crt(24)).pack(side='left', padx=10)
        for l in keep:
            self.tk.Label(win, text=l, bg=P['Glass'], fg=P['Phosphor'], font=self.crt(12), anchor='w', justify='left', wraplength=700).pack(anchor='w', padx=18)
        buttons = self.tk.Frame(win, bg=P['Glass'])
        buttons.pack(anchor='w', padx=18, pady=12)
        self._button(buttons, 'OK', win.destroy, color='Accent')
        win.bind('<Key>', lambda *event: event and (win.destroy(), 'break')[1])      # the key closes the card and does nothing else
        try:
            win.focus_set()
        except Exception:
            pass
        self.run_card_win = win
        return win

    # -------- the conversation screen (THE RIG: Fallout's talking heads)

    def _talk_after(self, lines):
        """After a move: a scene with choices and a face opens the conversation screen; one that is answered closes it.
        Settings 'talk_screen' false keeps scenes in the console (the real window only, unless the setting says yes)."""
        view = getattr(self, 'talk_view', None)
        state = self.game['State'] if self.game else None
        waiting = bool(state and state['Pending'] and self.game['Run'] is None and not self.game.get('Fight') and not self.game.get('Desk') and not self.game.get('Getaway') and not self.game.get('Ritual'))
        if view is not None and view.winfo_exists() and not waiting:
            view.close_bay()
            self.talk_view = None
        setting = self.settings.get('talk_screen')
        if not waiting or setting is False or (setting is not True and not self.threaded):
            return
        model = picture_model(self.game, self.art)
        choices = [m for m in (self.model or {}).get('Moves', []) if m['Kind'] == 'choice']
        head = model.get('Head')
        if not head:                                      # a speaker with no painted portrait (a module's): a made face
            scene = story.scene_by_id(story.scene_set(state, self.game['Content']), state['Pending'])
            names = [m_.group(1) for m_ in (re.match(r'^([A-Za-z][A-Za-z0-9]+)>', str(l)) for l in (scene['Text'] if scene else [])) if m_]
            names = [n for n in names if n not in ('TUTOR', 'sYn3rgy')]
            head = ('gen:%s:%s' % (names[0], _guess_gender(names[0], scene['Text'] if scene else []))) if names else ''
        if head and choices:
            self.talk_window(lines, head, choices)

    def talk_window(self, lines, head, choices):
        """A conversation, Fallout style: the speaker's face large on the left, what is said on the glass, and the
        answers as lines of amber text that light under the mouse. A click answers; Esc goes back to the console."""
        tk = self.tk
        old = getattr(self, 'talk_view', None)
        if old is not None and old.winfo_exists():
            old.close_bay()
        win = self._bay('CONVERSATION')
        if isinstance(win, tk.Toplevel):
            win.destroy()
            return None
        self.talk_view = win
        body = tk.Frame(win, bg='#0A0F0C')
        body.pack(fill='both', expand=True)
        left = tk.Frame(body, bg='#0A0F0C')
        left.pack(side='left', fill='y', padx=24, pady=24)
        if head.startswith('gen:'):
            from . import portrait
            name, _, gender = head[4:].partition(':')
            face = portrait.photo(self.tk, self.root, name.lower(), (), '', 10, '', gender)
            self.talk_face = face
        else:
            face = self._image(head)
            name = next((k for k, v in self.art.get('Portraits', {}).items() if v + '.png' == head), '')
            self.talk_face = face.zoom(2, 2) if face is not None else None
        if face is not None:
            frame = tk.Frame(left, bg='#4A5259', padx=3, pady=3)
            frame.pack()
            tk.Label(frame, image=self.talk_face, bd=0, bg='#000000').pack()
        tk.Label(left, text=name.upper(), bg='#0A0F0C', fg='#FFC56A', font=self.font(20, True)).pack(pady=(10, 0))
        right = tk.Frame(body, bg='#0A0F0C')
        right.pack(side='left', fill='both', expand=True, padx=(0, 24), pady=24)
        answers = tk.Frame(right, bg='#0A0F0C')             # the answers first, at the bottom: a long speech never hides them
        answers.pack(side='bottom', fill='x')
        said = tk.Text(right, bg='#0A0F0C', fg='#FFC56A', font=self.crt(15), wrap='word', relief='flat', bd=0, highlightthickness=0, height=8, cursor='arrow')
        said.tag_configure('who', foreground='#43E3FF')
        speech_lines = story.pending_lines(self.game['State'], self.game['Content']) or \
            [str(l) for l in lines if str(l).strip() and not re.match(r'^\s*\d+\. ', str(l)) and not str(l).startswith('Type the number')]
        for l in speech_lines[-18:]:
            m = re.match(r'^([A-Za-z0-9]+)>\s*(.*)$', l)
            if m:
                said.insert('end', m.group(1) + '> ', 'who')
                said.insert('end', m.group(2) + '\n\n')
            else:
                said.insert('end', l + '\n\n')
        said.configure(state='disabled')
        said.pack(fill='both', expand=True)
        said.see('end')
        tk.Frame(answers, bg='#3A3326', height=2).pack(fill='x', pady=(10, 10))
        self.talk_options = []
        for n, choice in enumerate(choices, 1):
            text = choice['Label'] if re.match(r'^\d+\. ', choice['Label']) else '%d. %s' % (n, choice['Label'])
            option = tk.Label(answers, text=text, bg='#0A0F0C', fg='#E9D3A2', font=self.crt(15), anchor='w', justify='left', wraplength=900, cursor='hand2')
            option.pack(fill='x', pady=3)
            self.talk_options.append(option)
            option.bind('<Enter>', lambda e, w=option: w.configure(fg='#43E3FF'))
            option.bind('<Leave>', lambda e, w=option: w.configure(fg='#E9D3A2'))
            option.bind('<Button-1>', lambda e, c=choice: (self.sfx(), self.do(c['Command'], c['Confirm'], c['Label'])))
        return win

    # -------- the Lattice and the dossier (owner 2026-11-25 23:33: "detailed netrunning... character screens")

    def matrix_window(self):
        """The Lattice view: the run as a MechWarrior-style cockpit round an isometric picture of the system."""
        from . import matrixview
        if getattr(self, 'matrix_view', None) is not None and self.matrix_view.alive():
            self.matrix_view.win.lift()
            self.matrix_view.win.focus_force()
        else:
            self.matrix_view = matrixview.MatrixView(self, self.tk)
        self.matrix_view.update(matrix_module.model(self.game) if self.game else None)
        return self.matrix_view

    def _matrix_after(self, was_run, lines, line):
        """After a move: jacking in opens the Lattice (if wanted); a move in it floats its outcome; the end of the run
        shows how it ended for a moment, then the view closes."""
        view = getattr(self, 'matrix_view', None)
        live = self.game is not None and self.game['Run'] is not None
        if live and not was_run:
            self._dive()                              # the jack-in: a dive down the wire (THE RIG), the real window only
        if live and not was_run and self.settings.get('matrix_auto', True) is not False:
            view = self.matrix_window()
        if view is None or not view.alive():
            return
        if live:
            view.update(matrix_module.model(self.game), lines, line)
        elif was_run and view.model is not None:
            text = ' '.join(str(l) for l in lines).upper()
            paused = self.game is not None and any(self.game.get(k) for k in ('Fight', 'Desk', 'Ritual'))      # SH2: the stairs, not the end
            view.model = dict(view.model, Status='paused' if paused else 'traced' if 'TRACED' in text else 'flatlined' if 'FLATLINE' in text else 'done')
            view.draw()
            self.root.after(2500, lambda: view.close() if view.alive() and (self.game is None or self.game['Run'] is None) else None)

    def _dive(self):
        """Jacking in: half a second of falling down a wire, rings of cyan and magenta rushing out of the centre of the
        screen, then the Lattice. Settings 'boot_sequence' false (the deck's power-up) skips this too."""
        if not self.threaded or self.settings.get('boot_sequence') is False:
            return
        tk = self.tk
        cover = tk.Canvas(self.root, bg='#000000', highlightthickness=0, bd=0)
        cover.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.lift(cover)                               # a Canvas's own lift() raises items, not the widget
        w, h = max(800, self.root.winfo_width()), max(600, self.root.winfo_height())
        cx, cy = w / 2.0, h / 2.0

        def frame(i):
            if not cover.winfo_exists():
                return
            if i >= 14:
                cover.destroy()
                return
            cover.delete('all')
            for k in range(10):
                d = ((i * 0.08 + k / 10.0) % 1.0) ** 2.2
                rx, ry = d * cx * 1.2, d * cy * 1.2
                colour = '#43E3FF' if k % 2 else '#FF3FA4'
                cover.create_rectangle(cx - rx, cy - ry, cx + rx, cy + ry, outline=colour, width=1 + int(d * 4))
            for a in range(0, 360, 30):
                import math
                cover.create_line(cx, cy, cx + math.cos(math.radians(a)) * w, cy + math.sin(math.radians(a)) * h, fill='#12303A')
            self.root.after(35, lambda: frame(i + 1))
        frame(0)

    def _matrix_toggled(self):
        self.settings['matrix_auto'] = bool(self.matrix_var.get())
        self._save_settings()

    def manual_window(self, topic=''):
        """The game's manual, the way a 90s box had one: the index down the left, the page on the glass, inside the frame.
        The same pages 'help <topic>' prints (data/help)."""
        from . import content as content_module, rig
        tk = self.tk
        pages = content_module.read_help(os.path.join(self.data, 'help'))
        if not pages:
            return None
        win = self._bay('MANUAL')
        win.configure(bg=rig.PALETTE['Back'])
        index = tk.Frame(win, bg=rig.PALETTE['Gun'], width=300)
        index.pack(side='left', fill='y')
        index.pack_propagate(False)
        tk.Label(index, text='SPLIT HORIZON\nTHE MANUAL', bg=rig.PALETTE['Gun'], fg=rig.PALETTE['Magenta'], font=self.font(14, True), justify='left').pack(anchor='w', padx=16, pady=(14, 10))
        topics = rig.scroll_frame(self, index, rig.PALETTE['Gun'])        # thirty pages: the index scrolls on a short screen
        page = tk.Text(win, bg=rig.PALETTE['Glass'], fg=rig.PALETTE['Phosphor'], font=self.crt(14), wrap='word', relief='flat', bd=0, highlightthickness=0,
                       padx=30, pady=24, cursor='arrow', spacing1=2, spacing3=6)
        bar = self._scrollbar(win, page.yview)
        page.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        page.pack(side='left', fill='both', expand=True)
        page.tag_configure('title', foreground=rig.PALETTE['Cyan'], font=self.font(18, True), spacing3=12)
        links = {}

        def show(key):
            page.configure(state='normal')
            page.delete('1.0', 'end')
            page.insert('end', pages[key]['Title'].upper() + '\n', 'title')
            for line in pages[key]['Lines']:
                page.insert('end', line + '\n')
            page.configure(state='disabled')
            for k, label in links.items():
                label.configure(fg=rig.PALETTE['Phosphor'] if k == key else rig.PALETTE['Label'], bg='#3A3326' if k == key else rig.PALETTE['Gun'])
            self.manual_page = key
        for key, record in pages.items():
            label = tk.Label(topics, text=record['Title'], bg=rig.PALETTE['Gun'], fg=rig.PALETTE['Label'], font=self.font(10), anchor='w', cursor='hand2', padx=16, pady=2)
            label.pack(fill='x')
            label.bind('<Button-1>', lambda e, k=key: (self.sfx(), show(k)))
            links[key] = label
        show(topic if topic in pages else next(iter(pages)))
        self.manual_view = win
        return win

    def previously_window(self):
        """PREVIOUSLY ON SPLIT HORIZON (previously.py): who you are now, the story so far, the last day's news, your money,
        what you hold and sell. Play (it starts playing when read aloud is on), Pause (keeps your place) and Stop (back to
        the top) work the reader through it a section at a time; the section being read is lit."""
        if self.game is None:
            return None
        from . import previously, rig
        P = rig.PALETTE
        tk = self.tk
        old = getattr(self, 'recap_view', None)
        if old is not None and old.winfo_exists():
            old.close_bay()
        sections = previously.sections(self.game)
        win = self._bay('PREVIOUSLY ON SPLIT HORIZON')
        win.title('Previously on Split Horizon')
        win.configure(bg=P['Back'])
        head = tk.Frame(win, bg=P['Back'])
        head.pack(fill='x', padx=18, pady=(12, 4))
        tk.Label(head, text='PREVIOUSLY ON SPLIT HORIZON', bg=P['Back'], fg=P['Magenta'], font=self.crt(30)).pack(side='left')
        controls = tk.Frame(head, bg=P['Back'])
        controls.pack(side='right')
        state = {'index': 0, 'playing': False, 'job': None}
        buttons = {}
        body = tk.Frame(win, bg=P['Glass'], highlightthickness=1, highlightbackground=P['GunHi'])
        row = tk.Frame(win, bg=P['Back'])
        row.pack(side='bottom', fill='x', padx=18, pady=10)
        body.pack(fill='both', expand=True, padx=18)
        text = tk.Text(body, bg=P['Glass'], fg=P['Phosphor'], font=self.crt(15), wrap='word', relief='flat', bd=0, highlightthickness=0, padx=24, pady=16,
                       cursor='arrow', spacing1=2, spacing3=4)
        bar = self._scrollbar(body, text.yview)
        text.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        text.pack(fill='both', expand=True)
        text.tag_configure('title', foreground=P['Cyan'], font=self.font(13, True), spacing1=14, spacing3=4)
        text.tag_configure('now', background='#1A1F12')
        for n, section in enumerate(sections):
            text.insert('end', section['Title'] + '\n', ('title', 'sec%d' % n))
            for line in section['Lines']:
                text.insert('end', line + '\n', ('sec%d' % n,))
        text.configure(state='disabled')

        def light():
            text.tag_remove('now', '1.0', 'end')
            if state['playing'] or state['index']:
                ranges = text.tag_ranges('sec%d' % min(state['index'], len(sections) - 1))
                if ranges:
                    text.tag_add('now', ranges[0], ranges[-1])
                    text.see(ranges[0])
            for name, plate in buttons.items():
                plate.select(name == ('play' if state['playing'] else ('pause' if state['index'] else 'stop')))

        def cancel():
            if state['job'] is not None:
                try:
                    self.root.after_cancel(state['job'])
                except Exception:
                    pass
                state['job'] = None

        def play():
            cancel()
            if state['index'] >= len(sections):
                state['index'] = 0
            state['playing'] = True
            spoken = sections[state['index']]['Spoken']
            self._say(spoken)
            seconds = 1.2 + len(spoken) / 13.0               # the reader gives no end signal: a section's length paces the next
            state['job'] = self.root.after(int(seconds * 1000), advance)
            light()

        def advance():
            state['job'] = None
            if not state['playing'] or not win.winfo_exists():
                return
            state['index'] += 1
            if state['index'] < len(sections):
                play()
            else:
                state['playing'], state['index'] = False, 0
                light()

        def pause():
            cancel()
            state['playing'] = False
            self._quiet()
            light()

        def stop():
            pause()
            state['index'] = 0
            light()
        from . import rig as rig_module
        for name, label, action in (('play', '  PLAY  ', play), ('pause', '  PAUSE  ', pause), ('stop', '  STOP  ', stop)):
            plate = rig_module.make_button(self, controls, label, action, font=self.font(11, True))
            plate.pack(side='left', padx=(6, 0))
            buttons[name] = plate

        def close():
            stop()
            win.destroy()
        win.protocol('WM_DELETE_WINDOW', close)
        self._button(row, 'Continue', close, color='Accent')
        self._button(row, 'The character sheet', lambda: (close(), self.print_sheet()))
        self.recap_view, self.recap_state = win, state
        self.recap_controls = {'play': play, 'pause': pause, 'stop': stop}
        if self.read_var.get():
            play()                                       # Play is the default
        else:
            light()
        return win

    def print_sheet(self, open_it=True):
        """The runner's two-page character sheet (sheet.py), written to saves\\sheets\\ and opened in the browser to print
        or save as a PDF (owner 12:24: nice-looking sheets, like the ones Coro made for his D&D characters)."""
        if self.game is None:
            return None
        from . import sheet
        try:
            path = sheet.write(self.game, self.saves, self.data)
        except OSError as error:
            self.print_lines(['! Could not write the character sheet: %s' % error])
            return None
        self.print_lines(['Character sheet: %s (opened in your browser: print it, or print to PDF).' % path], 'dim')
        if open_it:
            try:
                import webbrowser
                webbrowser.open('file:///' + os.path.abspath(path).replace('\\', '/').lstrip('/'))
            except Exception:
                pass
        return path

    def achievements_window(self):
        """The trophy wall: every achievement as a plaque, lit when earned, dark until then (the name and the hint show
        either way: a 90s game told you what to chase)."""
        if self.game is None:
            return None
        from . import rig
        tk, P = self.tk, rig.PALETTE
        win = self._bay('ACHIEVEMENTS')
        win.title('Achievements - Split Horizon')
        cv = tk.Canvas(win, bg=P['Glass'], highlightthickness=0, bd=0)
        bar = rig.RigScrollbar(tk, win, command=cv.yview)
        cv.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        cv.pack(fill='both', expand=True)
        for sequence, step in (('<MouseWheel>', None), ('<Button-4>', -3), ('<Button-5>', 3)):
            cv.bind(sequence, lambda e, s_=step: cv.yview_scroll(s_ if s_ else (-3 if e.delta > 0 else 3), 'units'))
        state, content = self.game['State'], self.game['Content']
        earned = set(state.get('Achievements', []))
        items = content.get('Achievements', [])

        def draw(event=None):
            cv.delete('all')
            width = max(640, cv.winfo_width())
            font = self.pixel_font
            cv.create_text(24, 26, anchor='w', text='ACHIEVEMENTS', fill=P['Cyan'], font=font(16, True))
            cv.create_text(width - 24, 26, anchor='e', text='%d OF %d EARNED' % (len([a for a in items if a['Id'] in earned]), len(items)),
                           fill=P['Phosphor'], font=font(13, True))
            cv.create_line(24, 46, width - 24, 46, fill=P['Line'])
            card_w, card_h = 420, 92
            cols = max(1, (width - 40) // (card_w + 16))
            for n, a in enumerate(items):
                x, y = 24 + (n % cols) * (card_w + 16), 62 + (n // cols) * (card_h + 14)
                lit = a['Id'] in earned
                cv.create_rectangle(x, y, x + card_w, y + card_h, fill='#141A12' if lit else '#0C0F0E', outline=P['Phosphor'] if lit else '#22282C', width=2)
                cv.create_oval(x + 16, y + 20, x + 68, y + 72, fill='#FFC56A' if lit else '#161A18', outline=P['GunHi'] if lit else '#22282C', width=3)
                cv.create_text(x + 42, y + 46, text='*' if lit else '?', fill='#3A2A0A' if lit else '#3A4148', font=font(20, True))
                cv.create_text(x + 84, y + 26, anchor='w', text=a['Name'].upper(), width=card_w - 96, fill=P['Phosphor'] if lit else P['PhosphorDim'], font=font(11, True))
                cv.create_text(x + 84, y + 56, anchor='w', text=a['Text'], width=card_w - 96, fill=P['Label'] if lit else '#6E6656', font=font(9))
            rows = (len(items) + cols - 1) // cols
            cv.configure(scrollregion=(0, 0, width, 62 + rows * (card_h + 14) + 20))
        cv.bind('<Configure>', draw)
        draw()
        self.achievements_view = win
        return win

    def catalogue_window(self, kind):
        """The shop as pictures (catalogue.py), inside the frame; one at a time."""
        from . import catalogue
        old = getattr(self, 'catalogue_view', None)
        if old is not None and old.alive():
            old.close()
        self.catalogue_view = catalogue.CatalogueView(self, self.tk, kind)
        return self.catalogue_view

    def dossier_window(self):
        from . import dossier
        if getattr(self, 'dossier_view', None) is not None and self.dossier_view.alive():
            self.dossier_view.win.lift()
            self.dossier_view.fill()
            return self.dossier_view
        self.dossier_view = dossier.DossierView(self, self.tk)
        return self.dossier_view

    # -------- the game's work, off the Tk thread (optimization pass, owner 16:12)

    def _work(self, what, job, done):
        """Runs job() and hands its result to done(). In the real window job runs on the worker thread while Tk keeps
        drawing (and the watchdog keeps watching); the tests run it in step. A job that raises prints a short line and
        writes a crash log instead of taking the window down."""
        if self.diag is not None:
            self.diag.where = what
        if not self.threaded:
            try:
                result = job()
            except Exception:
                return self._work_failed(what)
            return done(result)
        if self.worker is None:
            from concurrent.futures import ThreadPoolExecutor
            self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='SplitHorizonGame')
        self.busy = (what, self.worker.submit(job), done, __import__('time').monotonic())
        self._busy_cursor(True)
        self.root.after(5, self._work_poll)
        return None

    def _work_poll(self):
        import time
        if self.busy is None:
            return
        what, future, done, started = self.busy
        if not future.done():
            if time.monotonic() - started > 1.5 and hasattr(self, 'status_main'):
                try:
                    self.status_main.configure(text='Working...')
                except Exception:
                    pass
            self.root.after(15, self._work_poll)
            return
        self.busy = None
        self._busy_cursor(False)
        if self.diag is not None:
            self.diag.where = ''
        try:
            result = future.result()
        except Exception:
            return self._work_failed(what, future.exception())
        return done(result)

    def _work_failed(self, what, error=None):
        import sys as _sys
        if error is None:
            kind, error, tb = _sys.exc_info()
        else:
            kind, tb = type(error), error.__traceback__
        path = self.diag.crash(kind, error, tb) if self.diag is not None else ''
        try:
            self.print_lines(['(Something went wrong in "%s": %s. The game is still here; nothing was lost.%s)'
                              % (what.split(': ', 1)[-1], error, ' A note was left in ' + path if path else '')], 'dim')
            self.refresh()
        except Exception:
            pass
        if not self.threaded and self.diag is None:
            raise error
        return None

    def _busy_cursor(self, on):
        try:
            self.root.configure(cursor='watch' if on else '')
        except Exception:
            pass

    def _recall(self, step):
        if not self.history:
            return 'break'
        self.history_at = max(0, min(len(self.history), self.history_at + step))
        self.entry.delete(0, 'end')
        if self.history_at < len(self.history):
            self.entry.insert(0, self.history[self.history_at])
        return 'break'

    # -------- the reader (gate A)

    def _conversation_up(self):
        """True when a scene with choices waits and the conversation screen shows it (the same test _talk_after makes)."""
        state = self.game['State'] if self.game else None
        if not (state and state['Pending'] and self.game['Run'] is None and not self.game.get('Fight') and not self.game.get('Desk') and not self.game.get('Getaway') and not self.game.get('Ritual')):
            return False
        setting = self.settings.get('talk_screen')
        if setting is False or (setting is not True and not self.threaded):
            return False
        return any(m['Kind'] == 'choice' for m in (self.model or {}).get('Moves', []))

    def _verbs(self):
        """The words the command line knows here: the run's in a run, the board's (and the screens') on the board."""
        from . import shell
        if self.game is not None and self.game['Run'] is not None:
            return sorted(set(shell.VERBS) | set(shell.ALIASES))
        words = set()
        for line in console.BOARD_HELP:
            first = re.split(r'[ /]', line.strip())[0] if line.strip() else ''
            if first.isalpha():
                words.add(first)
        words |= {'board', 'rest', 'save', 'recap', 'help', 'difficulty', 'puzzles', 'dice', 'tutorial', 'goods', 'trade', 'chrome', 'terms', 'stash',
                  'phone', 'crew', 'studio', 'craft', 'train', 'buy', 'sell', 'pawn', 'fence', 'bar', 'clinic', 'bank', 'school', 'home', 'stock', 'portfolio'}
        return sorted(words)

    def _complete(self):
        text = self.entry.get()
        if not text.strip() or ' ' in text.strip():
            return 'break'
        hits = [v for v in self._verbs() if v.startswith(text.strip().lower())]
        if len(hits) == 1:
            self.entry.delete(0, 'end')
            self.entry.insert(0, hits[0] + ' ')
        elif hits:
            common = os.path.commonprefix(hits)
            if len(common) > len(text.strip()):
                self.entry.delete(0, 'end')
                self.entry.insert(0, common)
            self.print_lines(['  ' + '   '.join(hits[:24])], 'dim')
        return 'break'

    def _top_screen(self):
        bays = [b for b in getattr(self, 'bays', []) if b.winfo_exists()]
        return bays[-1] if bays else None

    def read(self, lines):
        if self._conversation_up():                   # owner 12:58: read the conversation on screen, not the console behind it
            speech_lines = story.pending_lines(self.game['State'], self.game['Content'])
            if speech_lines:
                lines = speech_lines
        top = self._top_screen()
        matrix = getattr(getattr(self, 'matrix_view', None), 'win', None)
        if top is not None and top is not getattr(self, 'talk_view', None) and top is not matrix:   # the Lattice IS the run: read in full
            # owner 13:23 "focus": a screen is on top, so the console behind it is not read; a click made in that screen still
            # hears its one-line answer ("Bought RustKey."), and nothing about the move list underneath
            first = next((str(l) for l in lines if str(l).strip() and not re.match(r'^\s*\d+\. ', str(l))), '')
            self.last_said = speech.spoken([first]) if first else ''
            if self.read_var.get() and self.last_said:
                self._say(self.last_said)
            return
        self.last_said = spoken_turn(lines, self.model) if self.model else speech.spoken(lines)
        if self.read_var.get():
            self._say(self.last_said)

    def read_again(self):
        if self.game is not None and self.last_said:
            self._quiet()
            self._say(self.last_said)

    def announce_screen(self, title):
        """A screen opening takes the reader: what was being read stops, and the screen says its name."""
        try:
            if getattr(self, 'read_var', None) is not None and self.read_var.get() and self.game is not None:
                self._say(str(title).title() + '.')
            else:
                self._quiet()
        except Exception:
            pass

    def _say(self, text):
        """One voice at a time: whatever is being read stops before the next starts (owner 15:52: Details and the board
        talked over each other)."""
        if text:
            self._quiet()
            self.voice_job = self.speaker(text)
            if self.read_var.get() if hasattr(self, 'read_var') else True:
                import time as _time                       # the face on the picture strip talks while the reader does
                self.talk_until = _time.time() + min(30.0, len(text) / 15.0)
                if not getattr(self, '_talk_job', None):
                    self._talk_tick()

    def _talk_tick(self):
        """A voice-print under the face on the picture strip while it reads (a talking head, the 90s way)."""
        import time as _time
        cv = getattr(self, 'picture', None)
        box = getattr(self, 'head_box', None)
        try:
            if cv is None or not cv.winfo_exists():
                return
            cv.delete('voiceprint')
            if box is None or _time.time() > getattr(self, 'talk_until', 0):
                self._talk_job = None
                return
            x0, y0, x1, y1 = box
            import random
            r = random.Random(int(_time.time() * 20))
            bars, w = 28, (x1 - x0 - 16) / 28.0
            base = y1 - 24
            for i in range(bars):
                h = r.randint(2, 18)
                cv.create_rectangle(x0 + 8 + i * w, base - h, x0 + 8 + i * w + w * 0.6, base, fill='#43E3FF', outline='', tags='voiceprint', state='disabled')
            self._talk_job = self.root.after(90, self._talk_tick)
        except Exception:
            self._talk_job = None

    def _quiet(self):
        self.talk_until = 0
        if getattr(self, 'voice_job', None) is not None:
            try:
                self.stopper(self.voice_job)
            except Exception:
                pass
        self.voice_job = None

    def _read_toggled(self):
        self.settings['read_aloud'] = bool(self.read_var.get())
        self._save_settings()
        if not self.read_var.get():
            self._quiet()
        if self.game is not None:
            self._status()
            if self.read_var.get() and self.busy is None and str(self.game['State'].get('Puzzles', 'mixed')) != 'code':
                self.send('puzzles code')             # switched on by hand: a voice cannot read a drawn lock (Gandor 16:49)
                self.print_lines(['(Read aloud is on, so the locks are codes now. Settings, Puzzles: mixed brings the drawn ones back.)'])

    CREDITS = (('SPLIT HORIZON', 'title'), ('a cyberdeck, a city, and the net under it', 'sub'), ('', ''), ('VERSION %s' % VERSION, 'sub'), ('', ''),
               ('PRODUCER', 'head'), ('Michael', 'name'), ('', ''), ('GAME MASTER', 'head'), ('GM', 'name'), ('', ''),
               ('NET DESIGN', 'head'), ('Sr. Coder', 'name'), ('', ''), ('STORY AND SCENES', 'head'), ('ScreenPlay', 'name'), ('', ''),
               ('ENGINEERING', 'head'), ('Engineering', 'name'), ('', ''), ('THE MANUAL', 'head'), ('TechWriter', 'name'), ('', ''),
               ('MARKETING', 'head'), ('Marketing', 'name'), ('', ''), ('COORDINATION', 'head'), ('Coro', 'name'), ('', ''),
               ('PRODUCTION AND INTEGRATION', 'head'), ('Doc', 'name'), ('', ''),
               ('TYPE', 'head'), ('Share Tech Mono and VT323, SIL Open Font License', 'name'), ('', ''),
               ('MADE IN THE SPIRIT OF', 'head'), ('the computer role-playing games of the late 1980s', 'name'), ('', ''), ('', ''),
               ('Thank you for jacking in.', 'sub'))

    def about(self):
        """Help > About: the credits roll, the way a 90s game ended its box: names rising up the glass. A click or Esc
        closes it."""
        from . import rig
        P = rig.PALETTE
        win = rig.make_bay(self, 'ABOUT')
        win.title('About - Split Horizon')
        if isinstance(win, self.tk.Toplevel):            # from the title screen: a window of its own
            win.geometry('900x640')
            win.configure(bg='#000000')
            win.bind('<Escape>', lambda e: win.destroy())
        cv = self.tk.Canvas(win, bg='#000000', highlightthickness=0, bd=0)
        cv.pack(fill='both', expand=True)
        styles = {'title': (self.crt(48), P['Magenta']), 'sub': (self.crt(16), P['Cyan']), 'head': (self.font(11, True), P['PhosphorDim']),
                  'name': (self.crt(20), P['Phosphor']), '': (self.font(8), '#000000')}
        state = {'y': None}

        def lay():
            cv.delete('roll')
            width, height = max(400, cv.winfo_width()), max(300, cv.winfo_height())
            y = state['y'] if state['y'] is not None else height
            for words, style in self.CREDITS:
                font, colour = styles[style]
                cv.create_text(width // 2, y, text=words, fill=colour, font=font, tags='roll')
                y += 54 if style == 'title' else (24 if style == 'head' else 34)
            return y

        def roll():
            if not win.winfo_exists():
                return
            state['y'] = (state['y'] if state['y'] is not None else max(300, cv.winfo_height())) - 2
            bottom = lay()
            if bottom < 0:
                state['y'] = max(300, cv.winfo_height())
            self.root.after(30, roll)                 # on the root: a timer on a closed bay must not outlive it
        cv.bind('<Button-1>', lambda e: win.close_bay() if hasattr(win, 'close_bay') else win.destroy())
        self.root.after(30, roll)
        self.about_win = win
        return win

    def leave_runner(self):
        if self.game is not None and not self.ask('Leave this runner? The game is saved first.'):
            return
        self._save_game()
        self.audio.stop()
        self.show_boot()

    def _quick_path(self):
        game = self.game
        if game is None or not game['SavePath']:
            return ''
        base, ext = os.path.splitext(game['SavePath'])
        return base + '.quick' + ext.replace('.json', '') + '.qsave'

    def quicksave(self):
        """F9: a quick save beside the runner's own save (owner, approved). Not during a run."""
        path = self._quick_path()
        if not path or self.game['Run'] is not None:
            self.print_lines(['! quicksave works on the board, not in a run.'])
            return None
        try:
            state_module.save(self.game['State'], path)
            self.print_lines(['(quicksaved, %s %s)' % (WEEKDAYS[(int(self.game['State']['Day']) - 1) % 7], 'day %d' % int(self.game['State']['Day']))], 'dim')
        except (state_module.StateError, OSError) as error:
            self.print_lines(['! quicksave failed: %s' % error])
        return path

    def quickload(self):
        """F10: back to the quicksave (asks first)."""
        path = self._quick_path()
        if not path or not os.path.isfile(path):
            self.print_lines(['! no quicksave yet (F9 makes one).'])
            return None
        if not self.ask('Go back to the quicksave? Everything since is lost.'):
            return None
        save_path = self.game['SavePath']
        game, lines = console.start('', 0, path, self.data)
        game['SavePath'] = save_path
        self.show_deck(game, ['(quickloaded)'] + lines)
        return game

    def save_slot(self):
        """A copy of the save under a new name: it shows on the boot screen as its own runner slot."""
        import shutil, time as _time
        game = self.game
        if game is None or not game['SavePath'] or game['Run'] is not None:
            return None
        self._save_game()
        base, ext = os.path.splitext(game['SavePath'])
        path = '%s_day%d_%s%s' % (base, int(game['State']['Day']), _time.strftime('%H%M'), ext)
        try:
            shutil.copyfile(game['SavePath'], path)
            self.print_lines(['(a copy is saved: %s)' % os.path.basename(path)], 'dim')
        except OSError as error:
            self.print_lines(['! could not copy the save: %s' % error])
        return path

    def settings_window(self):
        """Every setting in one place (owner, approved)."""
        tk = self.tk
        win = self._bay('SETTINGS')
        win.title('Settings')
        win.configure(bg=STEEL['Frame'])
        win.transient(self.root)
        from . import rig
        outer = rig.scroll_frame(self, win, STEEL['Frame'])        # scrolls on a short screen
        body = tk.Frame(outer, bg=STEEL['Frame'])
        body.pack(fill='both', expand=True, padx=16, pady=12)

        def heading(words):
            tk.Label(body, text=words, bg=STEEL['Frame'], fg='#FFC56A', font=self.font(12, True), anchor='w').pack(fill='x', pady=(10, 2))

        def check(words, var, action):
            """A toggle on the rig: a lamp that lights when on, and the words; a click anywhere on the line flips it."""
            line = tk.Frame(body, bg=STEEL['Frame'], cursor='hand2')
            line.pack(fill='x', pady=1)
            lamp = tk.Canvas(line, width=34, height=18, bg=STEEL['Frame'], highlightthickness=0, bd=0, cursor='hand2')
            lamp.pack(side='left', padx=(0, 8))
            label = tk.Label(line, text=words, bg=STEEL['Frame'], fg=STEEL['Ink'], font=self.font(11), anchor='w', cursor='hand2')
            label.pack(side='left', fill='x')

            def paint(*_):
                on = bool(var.get())
                lamp.delete('all')
                lamp.create_rectangle(1, 2, 33, 16, fill='#070908', outline='#4A5259')
                lamp.create_rectangle(4 if not on else 18, 5, 16 if not on else 30, 13, fill='#7DFF8A' if on else '#2A2F2C', outline='')
                label.configure(fg=STEEL['Ink'] if on else '#8A8273')

            def flip(event=None):
                var.set(not bool(var.get()))
                getattr(self, 'sfx', lambda *a: None)()
                action()
                paint()
            for widget in (line, lamp, label):
                widget.bind('<Button-1>', flip)
                widget.bind('<Enter>', lambda e: label.configure(fg='#FFC56A'))
                widget.bind('<Leave>', lambda e: paint())
            paint()
            line.flip = flip
        heading('Sound and voice')
        check('Sound (effects and the rain / net ambience)', self.sound_var, self._sound_toggled)
        row = tk.Frame(body, bg=STEEL['Frame'])
        row.pack(fill='x')
        tk.Label(row, text='Ambient volume', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11)).pack(side='left')
        meter = tk.Canvas(row, width=300, height=24, bg=STEEL['Frame'], highlightthickness=0, bd=0, cursor='hand2')   # a 90s volume meter:
        meter.pack(side='left', padx=8)                                                                                  # twenty lamps, click or drag

        def paint_meter(value):
            meter.delete('all')
            lit = int(round(value / 5.0))
            for n in range(20):
                x = n * 12
                colour = ('#7DFF8A' if n < 12 else ('#FFC56A' if n < 17 else '#FF4D4D')) if n < lit else '#1A1F1C'
                meter.create_rectangle(x, 4, x + 9, 20, fill=colour, outline='')
            meter.create_text(246, 12, anchor='w', text='%d' % value, fill='#FFC56A', font=self.font(10, True))

        def set_meter(event):
            value = max(0, min(100, int(round(event.x / 12.0 * 5))))
            paint_meter(value)
            self._ambient_changed(value)
        meter.bind('<Button-1>', set_meter)
        meter.bind('<B1-Motion>', set_meter)
        paint_meter(self.ambient_volume())
        self.ambient_meter = meter
        check('Read aloud', self.read_var, self._read_toggled)
        # the voice and the speed, the way MagicSim picks them (owner 00:57): a list of every voice, Windows' found on a thread
        from tkinter import ttk
        voices = ['(default voice)'] + [label for label, _ in speech.piper_voices()] + ['Windows (its default voice)']
        now = str(self.settings.get('voice', '') or '')
        shown = {'': '(default voice)', 'windows': 'Windows (its default voice)'}.get(now, now)
        voice_var = tk.StringVar(win, value=shown if shown in voices else shown or voices[0])
        row = tk.Frame(body, bg=STEEL['Frame'])
        row.pack(fill='x', pady=(2, 0))
        tk.Label(row, text='Voice', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11), width=14, anchor='w').pack(side='left')
        voice_box = ttk.Combobox(row, textvariable=voice_var, values=voices, state='readonly', width=44)
        voice_box.pack(side='left')
        tk.Label(body, text='   Windows voices are added to the list when they are found.', bg=STEEL['Frame'], fg='#7F7462', font=self.font(9), anchor='w').pack(fill='x')
        speed_var = tk.StringVar(win, value=speech.speed_name(self.settings.get('rate', 0)))
        row = tk.Frame(body, bg=STEEL['Frame'])
        row.pack(fill='x', pady=(2, 0))
        tk.Label(row, text='Reading speed', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11), width=14, anchor='w').pack(side='left')
        speed_box = ttk.Combobox(row, textvariable=speed_var, values=[n for n, _ in speech.SPEEDS], state='readonly', width=12)
        speed_box.pack(side='left')

        def voice_picked(event=None):
            v = voice_var.get()
            self._pick_voice('' if v.startswith('(') else 'windows' if v.startswith('Windows (') else v)

        def speed_picked(event=None):
            self._pick_rate(dict(speech.SPEEDS).get(speed_var.get(), 0))
        voice_box.bind('<<ComboboxSelected>>', voice_picked)
        speed_box.bind('<<ComboboxSelected>>', speed_picked)
        self._button(row, 'Test the voice', lambda: self.speaker('This is how I sound at this speed, runner. The net is listening.'))

        def found(names):
            try:
                if win.winfo_exists() and names:
                    voice_box.configure(values=voices + names)
            except Exception:
                pass

        def look():
            names = speech.windows_voices()
            try:
                self.root.after(0, lambda: found(names))
            except Exception:
                pass
        import threading
        threading.Thread(target=look, daemon=True).start()
        heading('The city')
        row = tk.Frame(body, bg=STEEL['Frame'])
        row.pack(fill='x')
        tk.Label(row, text='Chronos (the city\'s clock on the board)', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11)).pack(side='left')
        self._button_group(row, [(label.split(': ')[1].split(' (')[0], seconds, lambda s=seconds: self._chronos_pace(s)) for label, seconds in self.CHRONOS_PACE],
                           lambda: self.chronos_seconds())
        check('Hardcore: the clock runs while you think in a run, and missed deck payments cost the deck', self.hardcore_var, self._hardcore_toggled)
        heading('The game')
        row = tk.Frame(body, bg=STEEL['Frame'])
        row.pack(fill='x')
        tk.Label(row, text='Difficulty', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11), width=14, anchor='w').pack(side='left')
        from . import difficulty as difficulty_module
        state_of = lambda: (self.game or {}).get('State') or {}
        self._button_group(row, [(name.title(), name, lambda n=name: self.send('difficulty %s' % n)) for name in ('easy', 'normal', 'hard', 'master')],
                           lambda: difficulty_module.level(state_of()) if self.game else None)
        row = tk.Frame(body, bg=STEEL['Frame'])
        row.pack(fill='x', pady=(2, 0))
        tk.Label(row, text='ICE puzzles', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11), width=14, anchor='w').pack(side='left')
        self._button_group(row, [('Mixed (each ICE its own)', 'mixed', lambda: self.send('puzzles mixed')), ('Code only (by ear)', 'code', lambda: self.send('puzzles code'))],
                           lambda: str(state_of().get('Puzzles', 'mixed')) if self.game else None)
        row = tk.Frame(body, bg=STEEL['Frame'])          # SH2: how fast the crew's bots move, and their orders
        row.pack(fill='x', pady=(2, 0))
        tk.Label(row, text='Crew bots', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11), width=14, anchor='w').pack(side='left')
        self._button_group(row, [(label, ms, lambda m=ms: self._bot_speed(m)) for label, ms in (('Slow', 1400), ('Normal', 700), ('Fast', 250))],
                           lambda: int(self.settings.get('bot_ms', 700) or 700))
        self._button(row, 'Open the tuning file', self._open_tuning, 'Dim')
        if self.game is not None:
            from . import party
            row = tk.Frame(body, bg=STEEL['Frame'])
            row.pack(fill='x', pady=(2, 0))
            tk.Label(row, text='Your role', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11), width=14, anchor='w').pack(side='left')
            self._button_group(row, [(party.ROLE_NAMES[r], r, lambda r=r: self.send('party role %s' % r)) for r in party.ROLES],
                               lambda: party.primary(self.game['State']) if self.game else None)
            for m in party.members(self.game['State'], self.game['Content']):
                if m['You']:
                    continue
                row = tk.Frame(body, bg=STEEL['Frame'])
                row.pack(fill='x', pady=(2, 0))
                tk.Label(row, text='  %s (%s)' % (m['Name'], party.ROLE_NAMES.get(m['Role'], m['Class'])), bg=STEEL['Frame'], fg='#E9D3A2',
                         font=self.font(11), width=20, anchor='w').pack(side='left')
                self._button_group(row, [(party.ORDER_TEXT[o], o, lambda i=m['Id'], o=o: self.send('party order %s %s' % (i, o))) for o in party.ORDERS],
                                   lambda i=m['Id']: party.order(self.game['State'], i) if self.game else None)
        if self.game is not None:
            from . import party
            watch_var = tk.BooleanVar(win, value=bool(party.ensure(self.game['State']).get('Watch')))
            check('Watch mode: the bots play every part, mine too', watch_var, lambda: self.send('party watch %s' % ('on' if watch_var.get() else 'off')))
            spot_var = tk.BooleanVar(win, value=bool(party.ensure(self.game['State']).get('SpotlightBots')))
            check('Let the bots take spotlight parts (a crew job\'s part that is yours to play)', spot_var,
                  lambda: self.send('party spotlight %s' % ('bots' if spot_var.get() else 'me')))
        check('Show the dice: every roll, its odds and why', self.dice_var, lambda: self.send('dice %s' % ('on' if self.dice_var.get() else 'off')))
        check('Open the Lattice when you jack in', self.matrix_var, self._matrix_toggled)
        tray_var = tk.BooleanVar(win, value=self.settings.get('dice_tray', True) is not False)
        check('The dice tray: every d20 lands in the corner, yours in your colour', tray_var,
              lambda: (self.settings.__setitem__('dice_tray', bool(tray_var.get())), self._save_settings()))
        own_var = tk.BooleanVar(win, value=bool(self.settings.get('roll_own')))
        check('Roll my own dice: a move with odds waits in the tray for you to click the die', own_var,
              lambda: (self.settings.__setitem__('roll_own', bool(own_var.get())), self._save_settings()))
        for label, key, names, default in (('Your dice', 'dice_set', list(dicetray.DICE), dicetray.DEFAULT_DICE),
                                           ('A natural 20', 'dice_crit', list(dicetray.CRITS), dicetray.DEFAULT_CRIT)):
            def pick(name, key=key):
                self.settings[key] = name
                self._save_settings()
                self._throw_dice(['[ROLL] Your dice: d20 14 = 14 vs DC 10. SUCCESS.', '[ROLL] Your dice: d20 20 = 20 vs DC 10. SUCCESS.'])
            for first in range(0, len(names), 4):          # four plates a row, so the window keeps its width
                row = tk.Frame(body, bg=STEEL['Frame'])
                row.pack(fill='x', pady=(2, 0))
                tk.Label(row, text=label if not first else '', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11), width=14, anchor='w').pack(side='left')
                self._button_group(row, [(n, n, lambda n=n, pick=pick: pick(n)) for n in names[first:first + 4]],
                                   lambda key=key, default=default: self.settings.get(key, default))
        heading('The window')
        self.fullscreen_var = self.tk.BooleanVar(self.root, value=bool(self.root.attributes('-fullscreen')))
        check('Full screen, no window frame (F11 or Alt+Enter)', self.fullscreen_var,
              lambda: self.toggle_fullscreen() if bool(self.root.attributes('-fullscreen')) != bool(self.fullscreen_var.get()) else None)
        check('Pictures', self.picture_var, self._pictures_toggled)
        sep_var = tk.BooleanVar(win, value=self.settings.get('separate_windows') is True)
        menu_var = tk.BooleanVar(win, value=self.settings.get('classic_menu') is True)

        def keep(key, var, after=None):
            self.settings[key] = bool(var.get())
            self._save_settings()
            if after:
                after()
        check('Open the Lattice, Dossier and Phone in their own windows (not inside the frame)', sep_var, lambda: keep('separate_windows', sep_var))
        music_var = tk.BooleanVar(win, value=self.settings.get('music', True) is not False)

        def music_changed():
            keep('music', music_var)
            if self.game is not None:
                self.audio.loop(os.path.join(self.data, 'sound'), self.ambience('drone' if self.game['Run'] is not None else 'rain'), bool(self.sound_var.get()),
                                self.ambient_volume())
        boot_var = tk.BooleanVar(win, value=self.settings.get('boot_sequence') is not False)
        check('Music: synth on the board and in the net (off: the rain and the drone)', music_var, music_changed)
        talk_var = tk.BooleanVar(win, value=self.settings.get('talk_screen') is not False)
        check('Conversations on their own screen, face to face (off: in the console)', talk_var, lambda: keep('talk_screen', talk_var))
        rain_var = tk.BooleanVar(win, value=self.settings.get('rain_fx', True) is not False)
        check('Rain over the picture on the board', rain_var, lambda: keep('rain_fx', rain_var))
        check('The deck boots up when a runner starts (a second or two; a click skips it)', boot_var, lambda: keep('boot_sequence', boot_var))
        check('The Windows menu bar as well (the frame has its own menus)', menu_var,
              lambda: keep('classic_menu', menu_var, lambda: self.root.config(menu=self.menubar if menu_var.get() else '')))
        check('Stock ticker', self.ticker_var, self._ticker_toggled)
        check('While-you-slept card each new day', self.card_var, self._card_toggled)
        toast_var = tk.BooleanVar(win, value=self.settings.get('toasts', True) is not False)
        check('A note when a text arrives', toast_var, lambda: (self.settings.__setitem__('toasts', bool(toast_var.get())), self._save_settings()))
        tutor_var = tk.BooleanVar(win, value=bool(self.game and self.game['State'].get('Tutor')))
        check('Tutorial tips', tutor_var, lambda: self.do('tutorial %s' % ('on' if tutor_var.get() else 'off')))
        row = tk.Frame(body, bg=STEEL['Frame'])
        row.pack(fill='x', pady=(4, 0))
        tk.Label(row, text='Text size', bg=STEEL['Frame'], fg='#E9D3A2', font=self.font(11)).pack(side='left')
        self._button(row, 'Smaller', lambda: self.resize_text(-1))
        self._button(row, 'Larger', lambda: self.resize_text(1))
        row = tk.Frame(win, bg=STEEL['Frame'])
        row.pack(fill='x', padx=16, pady=(0, 14))
        self._button(row, 'Close', win.destroy)
        win.bind('<Escape>', lambda event: win.destroy())
        self.settings_win = win
        return win

    def _save_game(self):
        game = self.game
        if game is not None and game['SavePath']:
            try:
                state_module.save(game['State'], game['SavePath'])
            except (state_module.StateError, OSError):
                pass

    # -------- drawing

    def refresh(self):
        if self.busy is not None:
            return None                           # the game is mid-move; the move's own refresh comes when it is done
        """Redraws everything outside the log from the state."""
        game = self.game
        self.model = moves.moves(game, self.screen)
        panel = panel_model(game)
        self.title_text = panel['Title']
        self.console_cap.itemconfigure('title', text=panel['Title'])
        self.deck_cap.itemconfigure('title', text='DECK - tier %d' % synergy.deck_tier(game['State']))
        self.prompt.configure(text='%s>' % console.prompt(game))
        if getattr(self, 'catalogue_view', None) is not None and self.catalogue_view.alive():
            self.catalogue_view.fill()
        if getattr(self, 'matrix_view', None) is not None and self.matrix_view.alive() and game['Run'] is not None:
            self.matrix_view.update(matrix_module.model(game))
        self._ribbon()
        self._moves()
        self._picture()
        self._status()
        self._panel(panel)

    # ---- hardcore (the diehard pass): jacked in, the trace ticks on its own while you sit and think

    HARDCORE_SECONDS = 8

    def _ticker_toggled(self):
        self.settings['ticker'] = bool(self.ticker_var.get())
        self._save_settings()
        try:
            if self.ticker_var.get():
                self.ticker.pack(fill='x', after=self.ribbon)
            else:
                self.ticker.pack_forget()
        except Exception:
            pass

    def ticker_text(self):
        from . import exchange
        if self.game is None:
            return ''
        state, content = self.game['State'], self.game['Content']
        hist = exchange.ensure(state, content)['History']
        parts = ['%s %d' % (exchange.rules(content).get('IndexName', 'Meridian 25').upper(), exchange.index(state, content))]
        for c in exchange.companies(content):
            h = hist.get(c['Ticker'], [])
            change = (h[-1] - h[-2]) if len(h) >= 2 else 0
            parts.append('%s %d %s%s' % (c['Ticker'], exchange.price(state, content, c['Ticker']), '+' if change > 0 else ('-' if change < 0 else '='), abs(change) if change else ''))
        news = exchange.ensure(state, content)['News'][-1:]
        return '     '.join(parts + ['  ' + n for n in news])

    def _ticker_step(self):
        """The ticker crawls a little every 60 ms; it rebuilds its text when it runs off the left edge."""
        self.ticker_job = None
        try:
            cv = self.ticker
            if not cv.winfo_exists():
                return
            if self.ticker_var.get() and cv.winfo_ismapped():
                width = max(200, cv.winfo_width())
                if self._ticker_x is None or not cv.find_withtag('crawl'):
                    cv.delete('crawl')
                    self._ticker_x = width
                    cv.create_text(width, 12, text=self.ticker_text(), fill='#FFC56A', font=self.font(10, True), anchor='w', tags='crawl')
                self._ticker_x -= 2
                cv.coords('crawl', self._ticker_x, 12)
                box = cv.bbox('crawl')
                if box and box[2] < 0:
                    cv.delete('crawl')
            self.ticker_job = self.root.after(60, self._ticker_step)
        except Exception:
            self.ticker_job = None

    def news_window(self):
        """The papers (owner 15:03): Meridian Byte, the Underground Report, the Deckers' Journal, and the feed."""
        if self.game is None:
            return None
        from tkinter import ttk
        from . import news
        tk = self.tk
        win = getattr(self, 'news_win', None)
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass
        win = self._bay('THE PAPERS')
        win.title('The papers - day %d' % int(self.game['State']['Day']))
        win.configure(bg=STEEL['Frame'])
        win.geometry('900x620')
        book = ttk.Notebook(win)
        book.pack(fill='both', expand=True, padx=10, pady=10)
        outlets = news.rules(self.game['Content']).get('Outlets') or {}
        for key, outlet in list(outlets.items()) + [('feed', {'Name': 'The feed', 'About': 'Every line the city put out.'})]:
            frame = tk.Frame(book, bg='#0A0F0C')                   # a news terminal on the rig's glass (THE RIG)
            book.add(frame, text=outlet['Name'])
            text = tk.Text(frame, bg='#0A0F0C', fg='#FFC56A', font=self.crt(12), wrap='word', relief='flat', padx=16, pady=12, bd=0, highlightthickness=0)
            bar = self._scrollbar(frame, text.yview)
            text.configure(yscrollcommand=bar.set)
            bar.pack(side='right', fill='y')
            text.pack(fill='both', expand=True)
            text.tag_configure('mast', font=self.font(18, True), foreground='#43E3FF', spacing3=2)
            text.tag_configure('about', font=self.font(10), foreground='#A07C45', spacing3=10)
            text.tag_configure('day', font=self.font(10, True), foreground='#FF3FA4', spacing1=8)
            text.tag_configure('head', font=self.crt(12), lmargin1=10, lmargin2=10, spacing1=3)
            text.insert('end', outlet['Name'].upper() + '\n', 'mast')
            text.insert('end', outlet['About'] + '\n', 'about')
            text.tag_configure('quiet', font=self.crt(12), foreground='#A07C45', lmargin1=10, spacing1=12)
            before = text.index('end-1c')
            if key == 'feed':
                for line in reversed(self.game['State'].get('Feed', [])):
                    text.insert('end', line + '\n', 'head')
            else:
                last = None
                for item in reversed([s for s in news.stories(self.game['State']) if s['Outlet'] == key][-60:]):
                    if item['Day'] != last:
                        text.insert('end', 'DAY %d\n' % int(item['Day']), 'day')
                        last = item['Day']
                    text.insert('end', item['Head'] + '\n', 'head')
            if text.index('end-1c') == before:                        # day one: say why the page is bare, not a blank screen
                text.insert('end', 'Nothing on the wire yet. The presses run overnight: rest a day and the first edition lands.\n', 'quiet')
            text.configure(state='disabled')
        row = tk.Frame(win, bg=STEEL['Frame'])
        row.pack(side='bottom', fill='x', padx=10, pady=(0, 10), before=win.pack_slaves()[0])     # the buttons never fall off a short screen
        self._button(row, 'The market board', self.market_window)
        self._button(row, 'Close', win.destroy)
        win.bind('<Escape>', lambda event: win.destroy())
        self.news_win = win
        return win

    def market_window(self):
        """The market board as a pop-out (owner 15:03): the Meridian 25, your portfolio, the news; it follows the game."""
        if self.game is None:
            return None
        win = getattr(self, 'board_win', None)
        if win is not None:
            try:
                win.lift()
                self._fill_board()
                return win
            except Exception:
                self.board_win = None
        tk = self.tk
        win = self._bay('MERIDIAN 25')
        win.title('Meridian 25')
        win.configure(bg='#050A08')
        win.geometry('980x640')
        body = tk.Frame(win, bg='#050A08')
        body.pack(fill='both', expand=True, padx=10, pady=10)
        self.board_text = tk.Text(body, bg='#050A08', fg='#7CFFB2', font=self.font(11), wrap='none', relief='flat', padx=10, pady=8, bd=0, highlightthickness=0)
        bar = self._scrollbar(body, self.board_text.yview)
        self.board_text.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        self.board_text.pack(fill='both', expand=True)
        self.board_text.tag_configure('up', foreground='#7CFFB2')
        self.board_text.tag_configure('down', foreground='#FF6B6B')
        self.board_text.tag_configure('head', foreground='#FFC56A', font=self.font(12, True))
        row = tk.Frame(win, bg='#050A08')
        row.pack(side='bottom', fill='x', padx=10, pady=(0, 10), before=win.pack_slaves()[0])
        self._button(row, 'Trade (City > Market)', lambda: self.do('screen:market'))
        self._button(row, 'Close', lambda: self._close_board())
        win.protocol('WM_DELETE_WINDOW', self._close_board)
        self.board_win = win
        self._fill_board()
        return win

    def _close_board(self):
        try:
            self.board_win.destroy()
        except Exception:
            pass
        self.board_win = None

    def _fill_board(self):
        from . import exchange
        state, content = self.game['State'], self.game['Content']
        text = self.board_text
        text.configure(state='normal')
        text.delete('1.0', 'end')
        lines = exchange.board_text(state, content)
        text.insert('end', lines[0] + '\n\n', 'head')
        hist = exchange.ensure(state, content)['History']
        for line in lines[1:]:
            ticker = line.split()[0] if line.startswith('  ') and line.split() else ''
            h = hist.get(ticker, [])
            change = (h[-1] - h[-2]) if len(h) >= 2 else 0
            if exchange.company(content, ticker) and len(h) >= 2:
                tag = ('down' if change < 0 else 'up')
                text.insert('end', line[:60], tag)              # the text spark (columns 60-80) gives way to a drawn one
                text.window_create('end', window=self._spark(text, h[-30:], change))     # the last 30 days, drawn (THE RIG)
                text.insert('end', line[80:] + '\n', tag)
            else:
                text.insert('end', line + '\n', ('down' if change < 0 else 'up') if exchange.company(content, ticker) else ())
        text.insert('end', '\n')
        for line in exchange.portfolio_text(state, content):
            text.insert('end', line + '\n', 'head' if line.startswith('PORTFOLIO') else ())
        text.configure(state='disabled')

    def _spark(self, parent, values, change):
        """A price line as a little phosphor chart, green when the last day rose, red when it fell."""
        w, h = 150, 16
        cv = self.tk.Canvas(parent, width=w, height=h, bg='#050A08', highlightthickness=0, bd=0)
        low, high = min(values), max(values)
        span = float(high - low) or 1.0
        points = []
        for n, v in enumerate(values):
            points += [2 + n * (w - 4) / float(max(1, len(values) - 1)), h - 2 - (v - low) / span * (h - 4)]
        if len(points) >= 4:
            cv.create_line(*points, fill='#FF6B6B' if change < 0 else '#7CFFB2', width=1)
        return cv

    CHRONOS_PACE = (('Chronos: paused', 0), ('Chronos: slow (an hour every 2 minutes)', 120), ('Chronos: normal (an hour a minute)', 60),
                    ('Chronos: fast (an hour every 20 seconds)', 20))

    def chronos_seconds(self):
        try:
            return max(0, int(self.settings.get('chronos', 60)))
        except (TypeError, ValueError):
            return 60

    def _chronos_cycle(self):
        paces = [seconds for _, seconds in self.CHRONOS_PACE]
        now = self.chronos_seconds()
        self._chronos_pace(paces[(paces.index(now) + 1) % len(paces)] if now in paces else 60)

    def _chronos_pace(self, seconds):
        self.settings['chronos'] = int(seconds)
        self._save_settings()
        self.chronos_last = None
        self._status()

    def _chronos_tick(self, now):
        """Chronos (owner 15:09): on the board the city's hours pass on their own, at the pace set in View."""
        from . import chronos
        pace = self.chronos_seconds()
        if self.game is None or not pace or not chronos.can_run(self.game):
            self.chronos_last = None
            return
        if getattr(self, 'chronos_last', None) is None:
            self.chronos_last = now
            return
        import time as _time
        rv = getattr(self, 'read_var', None)
        if rv is not None and rv.get() and _time.time() < getattr(self, 'talk_until', 0):
            self.chronos_last = now                       # SH2-27 (Gandor R2 A2): the clock waits while the reader speaks,
            return                                        # then a whole hour's pace runs from when it stops
        if now - self.chronos_last < pace:
            return
        self.chronos_last = now
        if self.busy is not None:
            return
        day_before = int(self.game['State']['Day'])
        self._work('chronos', lambda: chronos.advance(self.game), lambda lines: self._after_chronos(day_before, lines))

    def _after_chronos(self, day_before, lines):
        if self.game is None:
            return
        if lines:
            self.print_lines(lines)
        self.refresh()
        if int(self.game['State']['Day']) > day_before and self.settings.get('summary_card', True) is not False:
            self.night_card(day_before, lines, 0)

    def _toast(self, sender, words, on_click=None):
        """A text arrived: a small note at the bottom right for a few seconds; click it for the phone."""
        try:
            old = getattr(self, 'toast_win', None)
            if old is not None:
                old.destroy()
            tip = self.tk.Toplevel(self.root)
            tip.wm_overrideredirect(True)
            x = self.root.winfo_rootx() + self.root.winfo_width() - 460
            y = self.root.winfo_rooty() + self.root.winfo_height() - 140
            tip.wm_geometry('+%d+%d' % (max(0, x), max(0, y)))
            gold = sender.startswith('ACHIEVEMENT')
            rim = self.tk.Frame(tip, bg='#FFC56A' if gold else '#FF3FA4', padx=2, pady=2, cursor='hand2')   # a rig card: glass in a lit rim
            rim.pack()
            inner = self.tk.Frame(rim, bg='#0A0F0C', cursor='hand2')
            inner.pack()
            head = self.tk.Label(inner, text=sender.upper(), bg='#0A0F0C', fg='#FFC56A' if gold else '#43E3FF', font=self.font(10, True), anchor='w',
                                 padx=12, pady=(6), cursor='hand2')
            head.pack(fill='x')
            box = self.tk.Label(inner, text=words[:140], bg='#0A0F0C', fg='#E9D3A2', font=self.crt(12), justify='left', anchor='w',
                                wraplength=420, padx=12, pady=6, cursor='hand2')
            box.pack(fill='x')
            for widget in (rim, inner, head):
                widget.bind('<Button-1>', lambda event: box.event_generate('<Button-1>'))
            box.bind('<Button-1>', lambda event: (tip.destroy(), (on_click or self.phone_window)()))
            self.toast_win = tip
            if not sender.startswith('ACHIEVEMENT'):
                self.sfx('buzz')                          # the phone on the table
            self.root.after(4500, lambda: tip.destroy() if tip.winfo_exists() else None)
        except Exception:
            pass

    def _card_toggled(self):
        self.settings['summary_card'] = bool(self.card_var.get())
        self._save_settings()

    def _hardcore_toggled(self):
        self.settings['hardcore'] = bool(self.hardcore_var.get())
        self._save_settings()
        self._status()

    def _clock(self):
        """Every second: in hardcore, when jacked in and idle for HARDCORE_SECONDS, one tick passes by itself."""
        import time
        try:
            if self.game is not None and self.hardcore_var.get() and self.game['Run'] is not None and self.game['Run']['Status'] == 'active' \
                    and time.time() - getattr(self, 'last_move', time.time()) >= self.HARDCORE_SECONDS:
                self.print_lines(['(the clock runs: a tick passes while you think)'], 'dim')
                self.send('wait')
            if self.game is not None and hasattr(self, 'pc_clock'):
                self.pc_clock.configure(text='PC %s' % time.strftime('%H:%M'))
            self._chronos_tick(time.time())
        finally:
            self.clock_job = self.root.after(1000, self._clock) if self.game is not None else None

    def _sounds(self, before, lines):
        """The sound of a move: one effect (the most important), and the ambience for where you are now."""
        if self.game is None:
            return
        effects, ambience = sound.cues(before, sound.snapshot(self.game), lines)
        folder = os.path.join(self.data, 'sound')
        on = bool(self.sound_var.get())
        if effects:
            self.audio.effect(folder, effects[0], on)
        self.audio.loop(folder, self.ambience(ambience), on, self.ambient_volume())

    def ambient_volume(self):
        try:
            return max(0, min(100, int(self.settings.get('ambient', 60))))
        except (TypeError, ValueError):
            return 60

    def _ambient_changed(self, value):
        """The ambient slider (owner 2026-11-25 14:00). Saved between sessions; the loop restarts at the new level."""
        self.settings['ambient'] = int(float(value))
        old = getattr(self, '_ambient_job', None)
        if old is not None:
            try:
                self.root.after_cancel(old)
            except Exception:
                pass
        self._ambient_job = self.root.after(400, self._ambient_settled)

    def _ambient_settled(self):
        """The slider stopped moving: save once, play once (dragging it was a save and a new WAV per step)."""
        self._ambient_job = None
        self._save_settings()
        if self.game is not None and self.sound_var.get():
            self.audio.loop(os.path.join(self.data, 'sound'), self.ambience('drone' if self.game['Run'] is not None else 'rain'), True, self.ambient_volume())

    def _pick_voice(self, voice):
        """View > Voice: a Piper voice by its label, or 'windows' for Windows' own voice. Saved between sessions."""
        self.settings['voice'] = '' if voice.startswith('Piper:') and 'Female' in voice else voice
        self._save_settings()
        self.read_again()

    def _pick_rate(self, rate):
        """Settings > Reading speed (MagicSim's five: Slow to Fast). Saved between sessions."""
        self.settings['rate'] = int(rate)
        self._save_settings()
        self.read_again()

    def _sound_button(self):
        """The status bar's sound button: effects and ambience off or on; the reading voice is its own switch."""
        self.sound_var.set(not self.sound_var.get())
        self._sound_toggled()
        self._status()

    def _sound_toggled(self):
        self.settings['sound'] = bool(self.sound_var.get())
        self._save_settings()
        if not self.sound_var.get():
            self.audio.stop()
        elif self.game is not None:
            self.audio.loop(os.path.join(self.data, 'sound'), self.ambience('drone' if self.game['Run'] is not None else 'rain'), True, self.ambient_volume())
        if hasattr(self, 'status_sound'):
            self._status()

    def _pictures_toggled(self):
        self.settings['pictures'] = bool(self.picture_var.get())
        self._save_settings()
        if self.game is None:
            return
        if self.picture_var.get() and self.art:
            self.picture.pack(side='top', fill='x', before=self.log)
            self._picture()
        else:
            self.picture.pack_forget()

    def _rain_tick(self):
        """Rain over the picture strip on the board (THE RIG: the city is never still). Streaks fall and wrap; in the net,
        with pictures off, or on a floor fight, there is none."""
        cv = getattr(self, 'picture', None)
        try:
            if cv is None or not cv.winfo_exists() or self.game is None:
                self._rain_job = None
                return
            raining = self.game['Run'] is None and self.picture_var.get() and self.settings.get('rain_fx', True) is not False and cv.winfo_ismapped()
            if not raining:
                cv.delete('rainfx')
                self._rain_job = self.root.after(500, self._rain_tick)
                return
            width, height = max(1, cv.winfo_width()), max(1, int(cv.cget('height')))
            drops = getattr(self, '_drops', None)
            import random
            if not drops or getattr(self, '_drops_w', 0) != width:
                r = random.Random(7)
                self._drops = drops = [[r.uniform(0, width), r.uniform(0, height), r.uniform(9, 16)] for _ in range(max(30, width // 22))]
                self._drops_w = width
            cv.delete('rainfx')
            for d in drops:
                d[1] += d[2]
                d[0] -= d[2] * 0.25
                if d[1] > height:
                    d[1] -= height + 20
                    d[0] = random.uniform(0, width + 40)
                cv.create_line(d[0], d[1], d[0] - d[2] * 0.3, d[1] - d[2] * 1.2, fill='#3E5A66', tags='rainfx', state='disabled')    # clicks fall through to the pins
            cv.tag_raise('rainfx')
            for tag in ('voiceprint',):
                cv.tag_raise(tag)
            self._rain_job = self.root.after(60, self._rain_tick)
        except Exception:
            self._rain_job = None

    def _picture_soon(self):
        """Redraws the picture strip once the window has its size (it is centred on the real width)."""
        if getattr(self, '_picture_job', None):
            try:
                self.root.after_cancel(self._picture_job)
            except Exception:
                pass
        self._picture_job = self.root.after(60, lambda: (setattr(self, '_picture_job', None), self.game is not None and self._picture()))

    def _image(self, name):
        if name not in self.pictures:
            path = os.path.join(self.data, 'art', name)
            try:
                self.pictures[name] = self.tk.PhotoImage(file=path) if os.path.isfile(path) else None
            except self.tk.TclError:
                self.pictures[name] = None
        return self.pictures[name]

    def _picture(self):
        """Draws the picture strip: the picture, centred, and on the board a clickable pin for each job."""
        if not (self.art and self.picture_var.get()):
            return
        cv, colors = self.picture, self.colors
        cv.delete('all')
        self.head_box = None
        model = picture_model(self.game, self.art)
        if self.screen == 'bar' and model.get('Pins') is not None and not model.get('Net') and not model.get('Floor') and 'Last' in model:
            model = {'File': 'noodle.png', 'Pins': [], 'Head': 'p_marrow.png'}           # the noodle stand, and Marrow
        image = self._image(model['File']) if model['File'] else None
        width = max(400, cv.winfo_width() if cv.winfo_width() > 1 else 940)
        height = int(cv.cget('height'))
        left = (width - 960) // 2
        top = (height - 240) // 2
        if model.get('Floor'):
            self._floor(cv, model['Floor'], width, height)
            return
        if model.get('Desk'):
            self._desk_picture(cv, model['Desk'], width, height)
            return
        if model.get('Road'):
            self._road_picture(cv, model['Road'], width, height)
            return
        if model.get('Ley'):
            self._ley_picture(cv, model['Ley'], width, height)
            return
        if image is None:
            return
        for y in range(0, height, 3):                     # THE RIG: the glass's scanlines either side of the picture
            cv.create_line(0, y, width, y, fill='#0D1310')
        cv.create_image(width // 2, height // 2, image=image)
        iw, ih = image.width(), image.height()
        cv.create_rectangle(width // 2 - iw // 2 - 2, height // 2 - ih // 2 - 2, width // 2 + iw // 2 + 1, height // 2 + ih // 2 + 1, outline='#4A5259')
        self.pins = {}
        head = model.get('Head') or getattr(self, 'said_head', '')
        if model.get('Net'):
            self._net_scene(cv, model['Net'], left, top)
            head = ''
        if head:
            face = self._image(head)
            if face is not None:
                cv.create_rectangle(width - 252, height // 2 - 121, width - 10, height // 2 + 121, outline=colors['Line'])
                cv.create_image(width - 131, height // 2, image=face)
                self.head_box = (width - 252, height // 2 - 121, width - 10, height // 2 + 121)
        for pin in model['Pins']:
            x, y = left + pin['X'], top + pin['Y']
            tag = 'pin-%d' % pin['Number']
            fill = colors['Accent'] if pin['Story'] else colors['Text']
            cv.create_oval(x - 11, y - 11, x + 11, y + 11, fill=STEEL['Glass'], outline=fill, width=2, tags=tag)
            cv.create_text(x, y, text=str(pin['Number']), fill=fill, font=self.font(10, True), tags=tag)
            cv.tag_bind(tag, '<Button-1>', lambda event, c=pin['Command']: self.do(c))
            cv.tag_bind(tag, '<Enter>', lambda event, t=pin['Label'], px=x, py=y: self._pin_tip(t, px, py))
            cv.tag_bind(tag, '<Leave>', lambda event: cv.delete('tip'))
            self.pins[pin['Number']] = pin['Command']

    def _net_scene(self, cv, net, left, top):
        """The run picture draws the actual net: a neon tower for each node, standing on the Lattice's floor, nearer
        rows lower and bigger. Amber is you, red is ICE up, dashed is unknown; violet and teal rings are the ley.
        Click a tower to connect to it, or to run a breaker on it when that is what the move list offers."""
        colors = self.colors
        columns = max(n['Place'][0] for n in net['Nodes']) + 1
        rows = max(n['Place'][1] for n in net['Nodes']) + 1
        where = {}
        for n in net['Nodes']:
            col, row = n['Place']
            depth = (row + 1) / float(rows + 1)
            x = left + 120 + (660 * col / max(1, columns - 1) if columns > 1 else 330) + 70 * row
            y = top + 125 + 95 * depth
            where[n['Id']] = (x, y, 0.7 + 0.5 * depth)
        known = {n['Id']: n['Known'] for n in net['Nodes']}
        for a, b in net['Links']:
            if known[a] and known[b]:
                cv.create_line(where[a][0], where[a][1], where[b][0], where[b][1], fill='#2E9E78', width=2)
        offered = moves.commands(self.model) if self.model else []
        for n in sorted(net['Nodes'], key=lambda n: where[n['Id']][1]):
            x, y, k = where[n['Id']]
            tag = 'tower-%s' % n['Id']
            if n['Ley']:
                glow = '#C9A8FF' if n['Ley'] == 2 else '#6FE3D8'
                cv.create_oval(x - 40 * k, y - 10 * k, x + 40 * k, y + 10 * k, outline=glow, width=3 if n['Ley'] == 2 else 2, tags=tag)
            h = 70 * k
            if not n['Known']:
                cv.create_rectangle(x - 14 * k, y - h, x + 14 * k, y, outline='#5E666C', dash=(4, 3), tags=tag)
                cv.create_text(x, y - h / 2, text='?', fill='#8D9399', font=self.font(11, True), tags=tag)
            else:
                edge = colors['Accent'] if n['Here'] else (colors['Alarm'] if n['Ice'] else '#2EE6A0')
                cv.create_rectangle(x - 14 * k, y - h, x + 14 * k, y, fill='#06140F', outline=edge, width=3 if n['Here'] or n['Ice'] else 2, tags=tag)
                cv.create_text(x, y - h - 10, text=n['Id'], fill=edge, font=self.font(10, True), tags=tag)
                if n['Objective']:
                    cv.create_text(x + 20 * k, y - h, text='*', fill=colors['Money'], font=self.font(16, True), tags=tag)
            command = next((c for c in offered if c == 'connect %s' % n['Id']), None) or next((c for c in offered if c.startswith('run ') and c.endswith(' %s' % n['Id'])), None)
            if command:
                cv.tag_bind(tag, '<Button-1>', lambda event, c=command: (self.sfx(), self.do(c)))
                cv.tag_bind(tag, '<Enter>', lambda event, t='%s: %s' % (n['Id'], command), px=x, py=y - h: self._pin_tip(t, px, py))
                cv.tag_bind(tag, '<Leave>', lambda event: cv.delete('tip'))
        if net.get('Hunter') in where:                       # the hunter: a red diamond at the foot of its tower
            hx, hy, hk = where[net['Hunter']]
            size = 12 * hk
            cv.create_polygon(hx - size, hy, hx, hy - size, hx + size, hy, hx, hy + size, fill=colors['Alarm'], outline='#FFFFFF')
            cv.create_text(hx, hy + size + 9, text='HUNTER', fill=colors['Alarm'], font=self.font(9, True))
        if net.get('Rival') in where:                        # a rival runner: a cyan triangle, named
            rx, ry, rk = where[net['Rival']]
            size = 11 * rk
            cv.create_polygon(rx + 18 * rk - size, ry, rx + 18 * rk, ry - size * 1.6, rx + 18 * rk + size, ry, fill='#20E0FF', outline='#FFFFFF')
            cv.create_text(rx + 18 * rk, ry + 10, text=net['RivalName'].upper(), fill='#20E0FF', font=self.font(9, True))
        self.towers = {n['Id']: where[n['Id']] for n in net['Nodes']}

    def _desk_picture(self, cv, d, width, height):
        """SH2: the Face's desk: the desk and the one behind it, and the suspicion as three lamps (3 = the phone)."""
        from . import desk as desk_module, rig
        P = rig.PALETTE
        cv.create_rectangle(0, 0, width, height, fill='#0B0C0D', outline='')
        for y in range(0, height, 3):
            cv.create_line(0, y, width, y, fill='#101614')
        cx, base = width // 2, height - 14
        cv.create_oval(cx - 19, base - 122, cx + 19, base - 84, fill='#5A4A3A', outline='')                           # the one behind it
        cv.create_rectangle(cx - 48, base - 86, cx + 48, base - 50, fill='#33404A', outline='')
        cv.create_rectangle(cx - 240, base - 50, cx + 240, base, fill='#2A2F34', outline='#4A5259', width=2)          # the desk
        cv.create_rectangle(cx - 232, base - 50, cx + 232, base - 44, fill='#3A4046', outline='')
        cv.create_rectangle(cx + 110, base - 84, cx + 180, base - 52, fill='#0A0F0C', outline=P['Cyan'])              # their screen
        cv.create_text(cx + 145, base - 68, text='VISITORS', fill=P['Cyan'], font=self.font(8, True))
        sus = max(0, int(d['Suspicion']))
        cv.create_text(30, 22, anchor='w', text='THE DESK', fill=P['Magenta'], font=self.crt(22))
        cv.create_text(30, 52, anchor='w', text=('You talk.' if d['Who']['You'] else '%s talks.' % d['Who']['Name']) + ('   They like you (cased).' if int(d['Suspicion']) < 0 else ''),
                       fill=P['Phosphor'], font=self.font(11, True))
        cv.create_text(width - 200, 22, anchor='w', text='SUSPICION', fill=P['Label'], font=self.font(9, True))
        for i in range(desk_module.LIMIT):
            on = i < sus
            cv.create_oval(width - 200 + i * 34, 36, width - 176 + i * 34, 60, fill=('#FF4040' if sus >= desk_module.LIMIT - 1 else '#FFC56A') if on else '#1A1D20', outline='#4A5259')

    def _ley_picture(self, cv, rt, width, height):
        """SH2: the Mage's ley map: the system's nodes over the old power, the lines and crossings lit as she reads them.
        Click a node to anchor the ward there."""
        from . import matrix, ritual, rig, system
        P = rig.PALETTE
        live = rt['Run']['System']
        cv.create_rectangle(0, 0, width, height, fill='#07050C', outline='')
        grid = matrix.layout(live)
        xs = [g[0] for g in grid.values()]
        ys = [g[1] for g in grid.values()]
        sx = (width - 320) / float(max(1, max(xs) - min(xs)))
        sy = (height - 70) / float(max(1, max(ys) - min(ys))) if max(ys) != min(ys) else 0
        at = {n: (260 + (g[0] - min(xs)) * sx, 40 + (g[1] - min(ys)) * sy if sy else height / 2.0 + 10) for n, g in grid.items()}
        for n in live['Nodes']:
            for near in system.neighbors(live, n['Id']):
                if n['Id'] < near:
                    cv.create_line(*at[n['Id']], *at[near], fill='#2A2440', width=2)
        anchors = {a[0]: a for a in ritual.anchors(rt['Run'])}
        for n in live['Nodes']:
            x, y = at[n['Id']]
            ley = int(n.get('Ley', 0))
            ring = {2: '#C9A8FF', 1: '#6FE3D8'}.get(ley)
            tag = 'ley-%s' % n['Id']
            if ring:
                for k in range(3 if ley == 2 else 2):
                    cv.create_oval(x - 16 - k * 7, y - 16 - k * 7, x + 16 + k * 7, y + 16 + k * 7, outline=ring, width=2 if k == 0 else 1, tags=tag)
            cv.create_oval(x - 11, y - 11, x + 11, y + 11, fill='#FFC56A' if n.get('Objective') else '#3A3450', outline='', tags=tag)
            cv.create_text(x, y + 26, text=n['Id'], fill='#B8A8D8', font=self.font(8, True), tags=tag)
            a = anchors.get(n['Id'])
            if a is not None and rt['Status'] == 'on':
                cv.tag_bind(tag, '<Button-1>', lambda e, c='anchor %s' % n['Id']: e and self.do(c))
                cv.tag_bind(tag, '<Enter>', lambda e, t='%s: %s, alarm -%d, the hunter held %d' % (n['Id'], ritual.EFFECT[min(2, ley)][2], a[3], a[4]):
                            (cv.configure(cursor='hand2'), self._show_tip(t, e.x_root, e.y_root + 30)))
                cv.tag_bind(tag, '<Leave>', lambda e: (cv.configure(cursor=''), self._hide_tip()))
        cv.create_text(24, 22, anchor='w', text='THE CROSSING', fill='#C9A8FF', font=self.crt(22))
        cv.create_text(24, 52, anchor='w', text='You read the ley.' if rt['Who']['You'] else '%s reads the ley.' % rt['Who']['Name'], fill=P['Phosphor'], font=self.font(11, True))
        cv.create_text(24, 76, anchor='w', text='CROSSING  alarm -3', fill='#C9A8FF', font=self.font(9, True))
        cv.create_text(24, 94, anchor='w', text='LINE      alarm -2', fill='#6FE3D8', font=self.font(9, True))
        cv.create_text(24, 112, anchor='w', text='click a node to anchor', fill='#7A6E90', font=self.font(9, True))

    def _road_picture(self, cv, g, width, height):
        """SH2: the Rigger's getaway as a road: the building, three legs, home; the van where it is; the pursuit behind it."""
        from . import getaway, rig
        P = rig.PALETTE
        cv.create_rectangle(0, 0, width, height, fill='#07090B', outline='')
        legs = getaway.LEGS
        x0, x1, y = 90, width - 80, int(height * 0.62)
        step = (x1 - x0) / float(legs)
        for i in range(legs):
            a, b = x0 + i * step, x0 + (i + 1) * step
            cv.create_line(a, y, b, y + (30 if i % 2 == 0 else -30) * 0, fill='#2A3A40', width=14)
            cv.create_line(a, y, b, y, fill='#FFC56A' if i + 1 < int(g['Leg']) else '#3A4A50', width=2, dash=(10, 8))
            cv.create_text((a + b) / 2, y + 28, text='LEG %d' % (i + 1), fill='#7A8A90', font=self.font(9, True))
        cv.create_rectangle(x0 - 50, y - 30, x0 - 10, y + 10, fill='#1C2226', outline='#4A5259')
        cv.create_text(x0 - 30, y + 24, text='THE JOB', fill='#7A8A90', font=self.font(8, True))
        cv.create_rectangle(x1 + 10, y - 30, x1 + 50, y + 10, fill='#1C2226', outline=P['Cyan'])
        cv.create_text(x1 + 30, y + 24, text='HOME', fill=P['Cyan'], font=self.font(8, True))
        at = x0 + min(legs, int(g['Leg']) - 1) * step + (24 if g['Status'] == 'on' else step)
        cv.create_rectangle(at - 22, y - 14, at + 22, y + 10, fill=P['Phosphor'], outline='')                       # the van
        cv.create_text(at, y - 2, text='VAN', fill='#0B0C0D', font=self.font(8, True))
        for k in range(int(g['Pursuit'])):                                                                          # the pursuit
            px = at - 50 - k * 26
            cv.create_oval(px - 9, y - 9, px + 9, y + 9, fill='#FF4040' if k % 2 == 0 else '#43A0FF', outline='')
        if g['Status'] == 'on' and self.game is not None:     # the route map: this leg's three ways, click one to drive it
            a = x0 + (int(g['Leg']) - 1) * step
            b = a + step
            for k, r in enumerate(getaway.routes(self.game['State'], self.game['Content'], g)):
                dy = (k - 1) * 36
                tag = 'route-%s' % r['Id']
                col = '#7DFF8A' if r['Odds'] >= 65 else ('#FFC56A' if r['Odds'] >= 45 else '#FF4040')
                cv.create_line(a + 50, y, (a + b) / 2 + 20, y + dy * 1.4, b - 10, y, fill=col, width=3, smooth=True, tags=tag)
                cv.create_text(b + 6, y + dy - 2, anchor='w', text='%s %d%%' % (r['Id'].upper(), r['Odds']), fill=col, font=self.font(9, True), tags=tag)
                cv.tag_bind(tag, '<Button-1>', lambda e, c='drive %s' % r['Id']: e and self.do(c))
                cv.tag_bind(tag, '<Enter>', lambda e, t=r['Label']: (cv.configure(cursor='hand2'), self._show_tip(t, e.x_root, e.y_root + 30)))
                cv.tag_bind(tag, '<Leave>', lambda e: (cv.configure(cursor=''), self._hide_tip()))
        cv.create_text(30, 22, anchor='w', text='THE GETAWAY', fill=P['Magenta'], font=self.crt(22))
        cv.create_text(30, 52, anchor='w', text='%s.   Leg %d of %d.   Pursuit %d.' % ('You drive' if g['Who']['You'] else g['Who']['Name'] + ' drives',
                                                                              min(legs, int(g['Leg'])), legs, int(g['Pursuit'])), fill=P['Phosphor'], font=self.font(11, True))

    def _floor(self, cv, f, width, height):
        """The Gun's tactical floor, top down: the grid, cover, the Gun, the guards and his line of fire. Click a
        guard to fire at it, a lit square to move there."""
        from . import fight as fight_module
        colors = self.colors
        cols, rows = fight_module.COLS, fight_module.ROWS
        cell = min((width - 40) // cols, (height - 30) // rows)
        x0, y0 = (width - cell * cols) // 2, (height - cell * rows) // 2
        cv.create_rectangle(0, 0, width, height, fill='#0D0B08', outline='')
        offered = moves.commands(self.model) if self.model else []
        for cx in range(cols):
            for cy in range(rows):
                x, y = x0 + cx * cell, y0 + cy * cell
                move = 'move %d %d' % (cx, cy)
                cover = [cx, cy] in f['Cover']
                fill = '#6B5A36' if cover else ('#1E2A20' if move in offered else '#15120D')
                tag = 'sq-%d-%d' % (cx, cy)
                cv.create_rectangle(x, y, x + cell - 2, y + cell - 2, fill=fill, outline='#2E271B', tags=tag)
                if move in offered:
                    cv.create_rectangle(x + 2, y + 2, x + cell - 4, y + cell - 4, outline=colors['Accent2'], dash=(3, 3), tags=tag)
                    cv.tag_bind(tag, '<Button-1>', lambda event, c=move: self.do(c))
        gun = f['Gun']
        gx, gy = x0 + gun['X'] * cell + cell // 2, y0 + gun['Y'] * cell + cell // 2
        for g in fight_module.standing(f):
            x, y = x0 + g['X'] * cell + cell // 2, y0 + g['Y'] * cell + cell // 2
            tag = 'guard-%s' % g['Id']
            cv.create_line(gx, gy, x, y, fill='#F2C66D', dash=(4, 4))
            cv.create_text((gx + x) // 2, (gy + y) // 2 - 8, text='%d%%' % fight_module.hit_chance(f, g), fill='#F2C66D', font=self.font(9, True))
            cv.create_oval(x - cell // 3, y - cell // 3, x + cell // 3, y + cell // 3, fill=colors['Alarm'], outline='', tags=tag)
            cv.create_text(x, y, text=g['Id'], fill='#0D0B08', font=self.font(9, True), tags=tag)
            if 'fire %s' % g['Id'] in offered:
                cv.tag_bind(tag, '<Button-1>', lambda event, c='fire %s' % g['Id']: self.do(c))
        cv.create_oval(gx - cell // 3, gy - cell // 3, gx + cell // 3, gy + cell // 3, fill=colors['Accent'], outline='')
        cv.create_text(gx, gy, text=gun['Name'][0], fill='#0D0B08', font=self.font(11, True))
        cv.create_text(10, 10, anchor='nw', text='%s  %d of %d   AP %d   turn %d' % (gun['Name'], max(0, gun['Hp']), gun['HpMax'], f['Ap'], f['Turn']),
                       fill='#F2C66D', font=self.font(10, True))

    def _pin_tip(self, words, x, y):
        cv = self.picture
        cv.delete('tip')
        item = cv.create_text(x + 16, y - 16, text=words, fill=self.colors['Text'], font=self.font(10, True), anchor='w', tags='tip')
        box = cv.bbox(item)
        if box:
            cv.create_rectangle(box[0] - 4, box[1] - 2, box[2] + 4, box[3] + 2, fill=STEEL['Well'], outline=self.colors['Line'], tags='tip')
            cv.tag_raise(item)

    def _status(self):
        parts = status_parts(self.game, self.saved_at)
        self.status_main.configure(text=parts[0][0])
        colours = {'Ink': STEEL['Ink'], 'Money': '#7DFF8A', 'Alarm': '#FF4D4D', 'Accent': '#FFC56A', 'Dim': '#8A8273'}     # LEDs on the rig's bar
        shown = {key: (text, colour) for key, text, colour in footer_model(self.game, self.saved_at)}
        for key, label in getattr(self, 'footer', {}).items():
            text, colour = shown.get(key, ('', 'Ink'))
            label.configure(text=('%s  |' % text) if text else '', fg=colours.get(colour, STEEL['Ink']))
        try:
            import time as _time
            self.pc_clock.configure(text='PC %s' % _time.strftime('%H:%M'))
            pace = self.chronos_seconds()
            self.chronos_label.configure(text='[ Chronos: %s ]' % ('paused' if not pace else ('1 h / %d s' % pace if pace < 60 else '1 h / %d min' % (pace // 60))),
                                         fg='#8A8273' if not pace else STEEL['Ink'])
        except Exception:
            pass
        heat = parts[1] if len(parts) > 1 else ('', 'Ink')
        self.status_heat.configure(text=heat[0], fg=STEEL['Ink'] if heat[1] == 'Ink' else ('#FF4D4D' if heat[1] == 'Alarm' else '#FFC56A'))
        self.status_voice.configure(text='%sread aloud: %s' % ('HARDCORE  |  ' if self.hardcore_var.get() else '', 'on' if self.read_var.get() else 'off'))
        if hasattr(self, 'status_sound'):
            self.status_sound.configure(text='[ sound: %s ]' % ('on' if self.sound_var.get() else 'OFF'))
        if hasattr(self, 'status_phone') and self.game is not None:
            from . import phone
            new = phone.unread(self.game['State'])
            total = len(phone.messages(self.game['State']))
            seen = getattr(self, '_texts_seen', None)
            if seen is not None and total > seen and new and self.settings.get('toasts', True) is not False:
                last = phone.messages(self.game['State'])[-1]
                if last['From'] != 'You':
                    self._toast(last['From'], last['Text'])
            self._texts_seen = total
            self.status_phone.configure(text='[ phone%s ]' % (': %d new' % new if new else ''), fg='#FF4D4D' if new else STEEL['Ink'])
            self.status_life.configure(text='[ life ]')
        if getattr(self, 'life_win', None) is not None:
            try:
                self._fill_life()
            except Exception:
                pass
        if getattr(self, 'board_win', None) is not None:
            try:
                self._fill_board()
            except Exception:
                pass
        if self.game is not None and getattr(self, '_ticker_day', None) != (int(self.game['State']['Day']), int(self.game['State'].get('Hour', 8))):
            self._ticker_day = (int(self.game['State']['Day']), int(self.game['State'].get('Hour', 8)))
            try:
                self.ticker.delete('crawl')       # the next crawl carries the new prices
            except Exception:
                pass

    def show_tab(self, tab):
        """Shows one ribbon tab (a menu opening picks its tab, like MagicSim). SYSTEM stays at the right on every tab."""
        if tab and self.game is not None:
            self.tab = tab
            self._ribbon()

    def _ribbon(self):
        """The ribbon: a row of tabs, the chosen tab's buttons, and the SYSTEM buttons at the right (Rest apart)."""
        cv = self.ribbon
        cv.delete('all')
        cv.create_image(0, 0, anchor='nw', image=self.kit.strip(2600, 80, 3))
        self.plates = {}
        offered = moves.commands(self.model) if self.game['Run'] is not None else ()
        width = max(1100, self._width or self.root.winfo_width())
        groups = ribbon_model(self.game, offered)
        for group, plates in groups:                 # every button's state is known, shown or not (the tests read it)
            for label, command, enabled in plates:
                self.plates[label] = enabled
        tab = getattr(self, 'tab', 'RUN')
        static = self._static_plates(cv)           # owner 12:34: Phone, Life, Character sheet, Team, always at the left
        x = 10 + static
        for group, _ in groups:
            if group == 'SYSTEM':
                continue
            chosen = group == tab
            tag = 'tab-%s' % group
            w = 12 + 9 * len(group)
            cv.create_image(x, 2, anchor='nw', image=self.kit.plate(w, 19, 'lit' if chosen else 'up'), tags=tag)
            cv.create_text(x + w // 2, 11, text=group, fill='#FFC56A' if chosen else STEEL['Ink'], font=self.font(9, True), tags=tag)
            cv.tag_bind(tag, '<Button-1>', lambda event, g=group: self.show_tab(g))
            x += w + 4
        shown = next((plates for group, plates in groups if group == tab), [])
        system_ = next(plates for group, plates in groups if group == 'SYSTEM')
        regular = [p for p in system_ if p[1] != 'rest']
        rest = [p for p in system_ if p[1] == 'rest']
        count = len(shown) + len(regular) + 1
        self.plate_w = max(56, min(104, (width - 40 - 40 - static) // max(1, count) - 4))
        x = 10 + static
        for label, command, enabled in shown:
            self._plate(cv, x, label, command, enabled)
            x += self.plate_w + 4
        right = width - self.plate_w - 10
        for label, command, enabled in rest:
            self._plate(cv, right, label, command, enabled)
        x = max(x + 20, right - 24 - len(regular) * (self.plate_w + 4))
        cv.create_line(x - 10, 24, x - 10, 74, fill=STEEL['Shade'])
        cv.create_line(x - 9, 24, x - 9, 74, fill=STEEL['Glint'])
        for label, command, enabled in regular:
            self._plate(cv, x, label, command, enabled)
            x += self.plate_w + 4
        cv.create_line(0, 79, 4000, 79, fill='#15181A')

    STATIC_PLATES = (('Phone', 'bubble', 'phone'), ('Life', 'house', 'life'), ('Sheet', 'file', 'sheet'), ('Team', 'shirt', 'team'))

    def _static_plates(self, cv):
        """The four icon plates at the left of the ribbon, the same on every tab: the phone, Life, your character sheet (the
        Dossier, with PRINT SHEET on it) and your team (the Dossier's crew). Returns the width they take."""
        from . import icons
        w, x = 58, 10
        actions = {'phone': self.phone_window, 'life': self.life_window, 'sheet': self.dossier_window,
                   'team': lambda: (lambda v: v._go('CREW') if v is not None else None)(self.dossier_window())}
        if not hasattr(self, '_static_icons'):
            self._static_icons = {}
        for label, key, action in self.STATIC_PLATES:
            tag = 'static-%s' % action
            cv.create_image(x, 26, anchor='nw', image=self.kit.plate(w, 46, 'up'), tags=(tag, tag + '-img'))
            if key not in self._static_icons:
                try:
                    self._static_icons[key] = icons.photo(self.tk, self.root, key, '#2A2F34', 2)
                except Exception:
                    self._static_icons[key] = None
            if self._static_icons[key] is not None:
                cv.create_image(x + w // 2, 42, image=self._static_icons[key], tags=tag)
            cv.create_text(x + w // 2, 63, text=label, fill=STEEL['Ink'], font=(self.family, 8, 'bold'), tags=tag)
            if action == 'phone' and self.game is not None:
                from . import phone as phone_module
                new = phone_module.unread(self.game['State'])
                if new:                               # the unread count, as a red badge
                    cv.create_oval(x + w - 18, 28, x + w - 4, 42, fill='#C0392B', outline='', tags=tag)
                    cv.create_text(x + w - 11, 35, text=str(min(9, new)), fill='#FFFFFF', font=(self.family, 7, 'bold'), tags=tag)
            cv.tag_bind(tag, '<Button-1>', lambda event, a=actions[action]: (self.sfx(), a()))
            cv.tag_bind(tag, '<Enter>', lambda event, t=tag: (cv.configure(cursor='hand2'), cv.itemconfigure(t + '-img', image=self.kit.plate(w, 46, 'hover'))))
            cv.tag_bind(tag, '<Leave>', lambda event, t=tag: (cv.configure(cursor=''), cv.itemconfigure(t + '-img', image=self.kit.plate(w, 46, 'up'))))
            x += w + 4
        x = self._party_bar(cv, x)                 # SH2: the party, a face each (click to take a part)
        cv.create_line(x + 4, 24, x + 4, 74, fill=STEEL['Shade'])
        cv.create_line(x + 5, 24, x + 5, 74, fill=STEEL['Glint'])
        return x + 4

    def _plate(self, cv, x, label, command, enabled):
        """A ribbon button: dark glass set in a chrome rim. Greyed is drawn dim and does nothing."""
        tag = 'plate-%s' % command.replace(':', '-')
        hot = (command == 'board' and self.screen == '' and self.game['Run'] is None) or command == 'screen:%s' % self.screen.split(':')[0]
        w = self.plate_w
        state = 'off' if not enabled else ('lit' if hot else 'up')
        cv.create_image(x, 26, anchor='nw', image=self.kit.plate(w, 46, state), tags=(tag, tag + '-img'))
        fg = ('#FFC56A' if hot else STEEL['Ink']) if enabled else STEEL['Off']
        cv.create_text(x + w // 2, 49, text=label, fill=fg, font=(self.family, 10 if w >= 76 else 9, 'bold'), tags=tag)
        if enabled:
            tip = PLATE_TIPS.get(command, '')
            cv.tag_bind(tag, '<Button-1>', lambda event, c=command: (self._hide_tip(), self.do(c)))
            cv.tag_bind(tag, '<Enter>', lambda event, t=tag, s=state, y=tip: (cv.configure(cursor='hand2'), cv.itemconfigure(t + '-img', image=self.kit.plate(w, 46, 'hover')),
                                                                               y and self._show_tip(y, event.x_root, event.y_root + 60)))
            cv.tag_bind(tag, '<Leave>', lambda event, t=tag, s=state: (cv.configure(cursor=''), cv.itemconfigure(t + '-img', image=self.kit.plate(w, 46, s)), self._hide_tip()))
        else:                                         # a dim plate says why it is dim, under the mouse
            why = self._plate_why(command)
            cv.tag_bind(tag, '<Enter>', lambda event, y=why: self._show_tip(y, event.x_root, event.y_root + 60))
            cv.tag_bind(tag, '<Leave>', lambda event: self._hide_tip())

    def _plate_why(self, command):
        game = self.game
        if game is None:
            return ''
        if game['Run'] is not None:
            if command == 'open:matrix' or command in RUN_ONLY:
                return 'Not from where you stand: the move list says what this node allows.'
            return 'You are jacked in: jack out first.'
        if game['State']['Pending'] or game['State']['PendingEvent'] or game.get('Fight') or game.get('Desk') or game.get('Getaway') or game.get('Ritual'):
            return 'Answer first: pick one of the choices under YOUR MOVE.'
        if command in RUN_ONLY or command == 'open:matrix':
            return 'Only in a run: take a job and jack in.'
        return 'Not now.'

    def icon(self, command, bg=None, scale=2):
        """The pixel icon for a command (icons.py), cached; None when it has none."""
        from . import icons
        key = icons.key_for(self.game['Content'] if self.game else {}, command)
        if not key:
            return None
        cache = self.__dict__.setdefault('icon_cache', {})
        name = (key, bg or CHROME['Face'], scale)
        if name not in cache:
            cache[name] = icons.photo(self.tk, self.root, key, bg or CHROME['Face'], scale)
        return cache[name]

    def _moves(self):
        """The YOUR MOVE strip: whole lines to click (Gandor 20:51), or the keypad in a handshake."""
        tk, colors = self.tk, self.colors
        self._hide_tip()                              # the hovered button is going: its tip goes with it
        for child in self.button_row.winfo_children():
            child.destroy()
        model = self.model
        self.strip_title.configure(text=model['Title'])
        if model['Keypad']:
            self._keypad(model['Keypad'])
        items = model['Moves']
        columns = 1 if len(items) <= 6 or max(len(m['Label']) for m in items) > 44 else 2     # long labels get the whole width
        for index, item in enumerate(items):
            # a chrome button with bold black text, so a choice always looks like a choice (owner 14:19); the
            # coloured edge still tells a job, a spell or a costly move apart
            edge = '#9A7A3A' if item['Kind'] in ('choice', 'job') else ('#8E5BD6' if item['Kind'] == 'spell' else ('#C0392B' if item['Confirm'] else CHROME['Edge']))
            cell = tk.Frame(self.button_row, bg=STEEL['Well'])
            numbered = index < 9 and not model['Keypad'] and not re.match(r'^\d+\. ', item['Label'])     # a scene's choices are numbered already
            widget = tk.Label(cell, text=('%d  %s' % (index + 1, item['Label'])) if numbered else item['Label'],
                              bg=CHROME['Face'], fg=CHROME['Ink'], font=self.font(11, True), anchor='w',
                              padx=10, pady=4, cursor='hand2', relief='raised', bd=2, highlightthickness=2, highlightbackground=edge)
            picture = self.icon(item['Command'])                 # a picture for everything (owner 23:59)
            if picture is not None:
                widget.configure(image=picture, compound='left')
            widget.bind('<Button-1>', lambda event, m=item: (self.sfx(), self.do(m['Command'], m['Confirm'], m['Label'])))
            widget.bind('<Enter>', lambda event, w=widget, m=item: (w.configure(bg=CHROME['Hover'], fg='#FFC56A'), self._tip_for(m, event)))
            widget.bind('<Leave>', lambda event, w=widget: (w.configure(bg=CHROME['Face'], fg=CHROME['Ink']), self._hide_tip()))
            widget.bind('<MouseWheel>', lambda event: self.moves_canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units'))
            if item.get('Job'):
                from . import rig
                more = rig.make_button(self, cell, 'Details', lambda n=item['Job']: self.job_details(n), font=self.font(10, True))
                more.pack(side='right', padx=(4, 0))
            widget.pack(side='left', fill='x', expand=True)
            cell.grid(row=index // columns + (2 if model['Keypad'] else 0), column=index % columns, sticky='we', padx=(0, 6), pady=2)
            widget.move = item
        for column in range(columns):
            self.button_row.grid_columnconfigure(column, weight=1)
        self._fit_last = None
        self._fit_soon()

    NIGHT_WORDS = ('Rent ', 'Living ', 'Feeding the crew', 'Rig upkeep', 'Billing day', 'Debt interest', 'You were ', 'Sales on', 'The Numbers', 'CALLIT settled',
                   'Rook\'s ten percent', 'They take', 'MARROW>', 'GOON>', 'Your pawn ticket', 'A corp team', 'At home:', 'It is past midnight', 'Retainer from',
                   'Satisfaction ', 'The last payment', 'You could not make')

    def night_card(self, day_before, lines, new_texts):
        """'While you slept': a card for each new day with the bills, the results and the texts, so the console does not have
        to be read for them (owner, approved 14:52). It closes on any click or key."""
        if self.game is None:
            return None
        rows = [str(l) for l in lines if str(l).startswith(self.NIGHT_WORDS) or (' sleeps on your floor' in str(l)) or str(l).endswith(' noted the job.')]
        state = self.game['State']
        from . import exchange
        if new_texts > 0:
            rows.append('%d new text%s on your phone.' % (new_texts, '' if new_texts == 1 else 's'))
        news = exchange.ensure(state, self.game['Content'])['News']
        if news and news[-1].startswith('day %d:' % int(state['Day'])):
            rows.append('Markets: %s' % news[-1].split(': ', 1)[1])
        if not rows:
            return None
        tk = self.tk
        old = getattr(self, 'night_win', None)
        if old is not None:
            try:
                old.destroy()
            except Exception:
                pass
        from . import rig as _rig
        win = _rig.make_bay(self, 'WHILE YOU SLEPT', card=760)
        win.title('Day %d' % int(state['Day']))
        from . import rig                                 # a printout off the rig: amber phosphor on dark glass, in a metal rim
        win.configure(bg=rig.PALETTE['Glass'], highlightthickness=3, highlightbackground=rig.PALETTE['GunHi'])
        win.transient(self.root)
        tk.Label(win, text='WHILE YOU SLEPT  -  day %d, %s' % (int(state['Day']), 'billing day' if int(state['Day']) % 7 == 0 else 'billing in %d' % (7 - int(state['Day']) % 7)),
                 bg=rig.PALETTE['Glass'], fg=rig.PALETTE['Cyan'], font=self.font(13, True)).pack(anchor='w', padx=14, pady=(12, 6))
        if self.settings.get('pictures', True) is not False:   # SH2-21: the crash pad at night, rain on the window
            try:
                from . import crashpad
                standing = state.get('Standing') or {}
                best = max(standing, key=lambda k: standing[k]) if standing else 'commons'
                neon = crashpad.NEON.get(best, '#FF2BD6')
                pad = tk.Canvas(win, width=crashpad.W * 6, height=crashpad.H * 6, bg='#000000', highlightthickness=0)
                pad.pack(padx=14, pady=(0, 8))
                self.pad_image = crashpad.photo(tk, state.get('Handle', 'runner'), neon, 6)
                pad.create_image(0, 0, anchor='nw', image=self.pad_image)
                crashpad.animate(pad, self.root, 6, neon)
            except Exception:
                pass
        for row in rows[:16]:
            tk.Label(win, text=row, bg=rig.PALETTE['Glass'], fg=rig.PALETTE['Phosphor'], font=self.crt(12), anchor='w', justify='left', wraplength=640).pack(anchor='w', padx=18)
        buttons = tk.Frame(win, bg=rig.PALETTE['Glass'])
        buttons.pack(anchor='w', padx=14, pady=12)
        self._button(buttons, 'OK', lambda: win.destroy())
        if new_texts > 0:
            self._button(buttons, 'Phone', lambda: (win.destroy(), self.phone_window()))
        self._button(buttons, 'Life', lambda: (win.destroy(), self.life_window()))
        win.bind('<Key>', lambda *event: event and (win.destroy(), 'break')[1])      # the key closes the card and does nothing else
        try:
            win.geometry('+%d+%d' % (self.root.winfo_rootx() + 120, self.root.winfo_rooty() + 140))
        except Exception:
            pass
        self.night_win = win
        return win

    def _number_key(self, digit):
        """1-9 press the Nth choice button, unless you are typing a line (or a handshake code) - then it is just a digit.
        (owner, approved 14:52)"""
        if self.game is None or (self.model or {}).get('Keypad'):
            return None
        top = [b for b in getattr(self, 'bays', []) if b.winfo_exists()]
        if top and top[-1] is not getattr(self, 'talk_view', None):
            return None                               # a screen is up (the Lattice's 1-9 are its programs): its keys, not the move list's
        try:
            if self.root.focus_get() is self.entry and self.entry.get().strip():
                return None
        except Exception:
            pass
        buttons = self.move_buttons()
        n = int(digit)
        if 1 <= n <= len(buttons):
            item = buttons[n - 1].move
            self.root.after_idle(lambda: self.entry.delete(0, 'end'))
            self.do(item['Command'], item['Confirm'], item['Label'])
            return 'break'
        return None

    def move_buttons(self):
        """The choice buttons in the YOUR MOVE box, in order (each carries .move)."""
        out = []
        for cell in self.button_row.winfo_children():
            out.extend(w for w in cell.winfo_children() if hasattr(w, 'move'))
        return out

    def _fit_moves(self):
        """The moves box grows with its buttons up to a third of the window, then scrolls."""
        if getattr(self, '_fitting', False):
            return                                # no update_idletasks here (it re-entered Configure on Windows); one fit at a time
        self._fitting = True
        try:
            need = self.button_row.winfo_reqheight()
            if need == getattr(self, '_fit_last', None) and self.root.winfo_height() == getattr(self, '_fit_root', None):
                return
            self._fit_last, self._fit_root = need, self.root.winfo_height()
            room = max(120, self.root.winfo_height() // 3)
            self.moves_canvas.configure(height=min(need, room), scrollregion=(0, 0, 0, need))
            if need > room:
                if not self.moves_bar.winfo_ismapped():
                    self.moves_bar.pack(side='right', fill='y')
            elif self.moves_bar.winfo_ismapped():
                self.moves_bar.pack_forget()
        except Exception:
            pass
        finally:
            self._fitting = False

    def _fit_soon(self):
        if getattr(self, '_fit_job', None) is None:
            def run():
                self._fit_job = None
                self._fit_moves()
            self._fit_job = self.root.after_idle(run)

    def _job_at(self, number):
        open_jobs = jobs.board(self.game)
        return open_jobs[number - 1] if 1 <= number <= len(open_jobs) else None

    def _tip_for(self, item, event):
        """Hovering a job: its quick details (owner 14:19)."""
        if not item.get('Job') or self.game is None or self.busy is not None:
            return
        from . import briefing
        job = self._job_at(int(item['Job']))
        if job is not None:
            self._show_tip(briefing.details(self.game, job)['Short'] + '  (Details for more.)', event.x_root, event.y_root)

    # ---------------------------------------------------------------- SH2-21: hover cards on the log's names
    def _gloss_hover(self, e, pin=False):
        log = self.log
        idx = log.index('@%d,%d' % (e.x, e.y))
        rng = log.tag_prevrange('gloss', idx + '+1c')
        if not rng:
            return
        name = log.get(*rng)
        if getattr(self, '_gloss_name', None) == name and not pin:
            return
        self._gloss_off(force=pin)
        self._gloss_name = name
        x, y = e.x_root + 16, e.y_root + 18
        if pin:
            self._gloss_card(name, x, y, True)
        else:
            self._gloss_job = self.root.after(300, lambda: self._gloss_card(name, x, y, False))

    def _gloss_off(self, force=False):
        job = getattr(self, '_gloss_job', None)
        if job:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
            self._gloss_job = None
        card = getattr(self, '_gloss_win', None)
        if card is not None and (force or not getattr(self, '_gloss_pinned', False)):
            try:
                card.destroy()
            except Exception:
                pass
            self._gloss_win, self._gloss_name = None, None

    def _gloss_card(self, name, x, y, pin):
        got = glossary.describe(self.data, name)
        if not got:
            return
        kind, title, lines = got
        self._gloss_off(force=True)
        card = self.tk.Toplevel(self.root)
        card.wm_overrideredirect(True)
        card.configure(bg='#FF2BD6' if pin else '#43E3FF')
        box = self.tk.Frame(card, bg='#0A0F0C', padx=12, pady=8)
        box.pack(padx=2, pady=2)
        self.tk.Label(box, text=kind.upper(), bg='#0A0F0C', fg='#8A8273', font=self.crt(9)).pack(anchor='w')
        self.tk.Label(box, text=title, bg='#0A0F0C', fg='#FFC56A', font=self.crt(15)).pack(anchor='w')
        for l in lines:
            self.tk.Label(box, text=l, bg='#0A0F0C', fg='#CFE8D8', font=self.crt(11), wraplength=440, justify='left').pack(anchor='w')
        if pin:
            self.tk.Label(box, text='(click to close)', bg='#0A0F0C', fg='#8A8273', font=self.crt(9)).pack(anchor='e')
            for w in (card, box):
                w.bind('<Button-1>', lambda e: self._gloss_off(force=True))
        card.update_idletasks()
        x = min(x, self.root.winfo_screenwidth() - card.winfo_reqwidth() - 8)
        y = min(y, self.root.winfo_screenheight() - card.winfo_reqheight() - 8)
        card.wm_geometry('+%d+%d' % (max(0, x), max(0, y)))
        self._gloss_win, self._gloss_pinned = card, pin

    def _show_tip(self, words, x, y):
        self._hide_tip()
        tip = self.tk.Toplevel(self.root)
        tip.wm_overrideredirect(True)
        tip.wm_geometry('+%d+%d' % (x + 16, y - 44))
        self.tk.Label(tip, text=words, bg='#0A0F0C', fg='#FFC56A', font=self.crt(12), bd=0, padx=10, pady=5, wraplength=520, justify='left',
                      highlightthickness=2, highlightbackground='#A07C45').pack()          # a scrap of phosphor glass (THE RIG)
        self.tip = tip

    def _hide_tip(self):
        tip = getattr(self, 'tip', None)
        if tip is not None:
            try:
                tip.destroy()
            except Exception:
                pass
        self.tip = None

    # ---------------------------------------------------------------- the Life window (owner 14:38: tabbed, think Sims)

    def life_window(self):
        """A tabbed window on your life: Money, Your place, Happiness, Bets and investments. It follows the game while open."""
        if self.game is None:
            return None
        if getattr(self, 'life_win', None) is not None:
            try:
                self.life_win.lift()
                return self.life_win
            except Exception:
                self.life_win = None
        from tkinter import ttk
        tk = self.tk
        win = self._bay('LIFE')
        win.title('Life - %s' % self.game['State']['Handle'])
        win.configure(bg=STEEL['Frame'])
        win.geometry('900x640')
        style = ttk.Style(win)
        try:
            style.configure('Life.TNotebook.Tab', font=self.font(11, True), padding=(14, 6))
        except Exception:
            pass
        book = ttk.Notebook(win, style='Life.TNotebook')
        book.pack(fill='both', expand=True, padx=10, pady=10)
        self.life_pages = {}
        for name in ('Goals', 'Money', 'Your place', 'Happiness', 'Bets and investments', 'Career and school'):
            frame = tk.Frame(book, bg=self.colors['Panel'])
            book.add(frame, text=name)
            text = tk.Text(frame, bg=self.colors['Panel'], fg=self.colors['Text'], font=self.font(11), wrap='word', relief='flat', padx=14, pady=10, bd=0, highlightthickness=0)
            bar = self._scrollbar(frame, text.yview)
            text.configure(yscrollcommand=bar.set)
            bar.pack(side='right', fill='y')
            text.pack(fill='both', expand=True)
            text.tag_configure('head', foreground=self.colors['Accent'], font=self.font(12, True), spacing1=8)
            text.tag_configure('good', foreground=self.colors['Accent2'])
            text.tag_configure('bad', foreground=self.colors['Alarm'])
            text.tag_configure('dim', foreground=self.colors['Dim'])
            text.tag_configure('bar', foreground='#FFC56A', font=self.font(11, True))
            self.life_pages[name] = text
        row = tk.Frame(win, bg=STEEL['Frame'])
        row.pack(side='bottom', fill='x', padx=10, pady=(0, 10), before=win.pack_slaves()[0])     # the buttons never fall off a short screen
        for label, command in (('Stores', 'screen:stores'), ('Home', 'screen:home'), ('Pawn', 'screen:pawn'), ('Undertow', 'screen:den'), ('Markets', 'screen:market')):
            self._button(row, label, lambda c=command: self.do(c))
        self._button(row, 'Close', lambda: self._close_life())
        win.protocol('WM_DELETE_WINDOW', self._close_life)
        win.bind('<Escape>', lambda event: self._close_life())
        self.life_win = win
        self._fill_life()
        return win

    def _close_life(self):
        try:
            self.life_win.destroy()
        except Exception:
            pass
        self.life_win = None

    def _goal_gauges(self, text, state, content):
        """The four goals as race bars, Jones in the Fast Lane style: your bar in amber, the rival's mark in magenta,
        the goal at the right end."""
        from . import life
        g = life.ensure(state, content)
        now = life.standing_now(state, content)
        rows = ('Wealth', 'Happiness', 'Skill', 'Street')
        w, row_h = 760, 46
        cv = self.tk.Canvas(text, width=w, height=row_h * len(rows) + 30, bg='#0A0F0C', highlightthickness=0, bd=0)
        cv.create_text(0, 10, anchor='w', text='THE RACE', fill='#43E3FF', font=self.font(11, True))
        cv.create_text(w, 10, anchor='e', text='you (amber)   the rival (magenta)', fill='#A07C45', font=self.font(9))
        for n, key in enumerate(rows):
            y = 30 + n * row_h
            goal = max(1, int(g['Goals'][key]))
            mine, theirs = int(now[key]), int(g['Rival'][key])
            x0, x1 = 120, w - 90
            cv.create_text(0, y + 14, anchor='w', text=key.upper(), fill='#E9D3A2', font=self.font(11, True))
            cv.create_rectangle(x0, y + 4, x1, y + 24, fill='#070908', outline='#4A5259')
            for tick in range(1, 4):
                tx = x0 + (x1 - x0) * tick // 4
                cv.create_line(tx, y + 4, tx, y + 24, fill='#1E2420')
            fill = x0 + int((x1 - x0) * max(0, min(goal, mine)) / float(goal))
            if fill > x0:
                cv.create_rectangle(x0 + 1, y + 5, fill, y + 23, fill='#FFC56A' if mine < goal else '#7DFF8A', outline='')
            rx = x0 + int((x1 - x0) * max(0, min(goal, theirs)) / float(goal))
            cv.create_polygon(rx - 6, y + 30, rx + 6, y + 30, rx, y + 24, fill='#FF3FA4', outline='')
            cv.create_text(x1 + 10, y + 14, anchor='w', text='%d%%' % min(100, 100 * max(0, mine) // goal), fill='#FFC56A', font=self.font(11, True))
        text.configure(state='normal')
        text.insert('end', '\n')
        text.window_create('end', window=cv, padx=10)
        text.insert('end', '\n')
        text.configure(state='disabled')
        return cv

    def _fill_life(self):
        from . import city, finance, underworld
        state, content = self.game['State'], self.game['Content']

        def page(name, rows):
            text = self.life_pages[name]
            text.configure(state='normal')
            text.delete('1.0', 'end')
            for words, tag in rows:
                text.insert('end', words + '\n', tag)
            text.configure(state='disabled')

        from . import life
        rows = [(l, 'head' if i == 0 else ()) for i, l in enumerate(life.goals_text(state, content))]
        rows.append(('', ()))
        rows.append(('Jones (the rival) chases the same four goals. Reach yours first.', 'dim'))
        page('Goals', rows)
        try:
            self._goal_gauges(self.life_pages['Goals'], state, content)
        except Exception:
            pass
        rows = [(l, 'head' if i == 0 else ()) for i, l in enumerate(life.career_text(state, content))]
        rows += [('', ())] + [(l, 'head' if i == 0 else ()) for i, l in enumerate(life.school_text(state, content))]
        rows += [('', ())] + [(l, ()) for l in life.bank_text(state, content)]
        page('Career and school', rows)
        money = finance.summary(state, content)
        rows = [('Net worth %d.   This week: earned %d, spent %d.' % (money['Net'], money['Earned'], -money['Spent']), 'head')]
        for heading, items in money['Sections']:
            if heading.startswith('What you hold'):
                continue
            rows.append((heading, 'head'))
            for label, value in items:
                tag = 'good' if isinstance(value, int) and value > 0 else ('bad' if isinstance(value, int) and value < 0 else ())
                rows.append(('  %-60s %s' % (label, ('%+d' % value) if isinstance(value, int) and value else ('' if isinstance(value, int) else value)), tag))
        known = underworld.known_as(state, content)
        rows.append(('The city knows you as %s.' % known if known else 'The city does not know you yet.', 'dim'))
        page('Money', rows)

        place, way = economy.home(content, state), economy.life(content, state)
        rows = [('Your %s' % place['Name'].lower(), 'head'), (place.get('Text', ''), ()),
                ('Rent %d a week. Resting here: %s.%s' % (economy.rent(content, state),
                 ', '.join(w for w in ('heat -%d extra' % int(place.get('RestHeat', 0)) if int(place.get('RestHeat', 0)) else '',
                                       'humanity +%d extra' % int(place.get('RestHumanity', 0)) if int(place.get('RestHumanity', 0)) else '') if w) or 'nothing extra',
                 ' A safe in the floor: a raid takes half.' if place.get('Safe') else ''), 'dim'),
                ('You live %s: %d a week. %s' % (way.get('Name', '').lower(), int(way.get('Cost', 0)), way.get('Text', '')), ()),
                ('What you own', 'head')]
        mine = economy.owned_goods(state, content)
        for g in mine:
            if g['Id'] in life.broken(state):
                rows.append(('  %-34s BROKEN: repair it (Home)' % g['Name'], 'bad'))
                continue
            does = economy.rest_words(g)
            rows.append(('  %-34s +%d a week%s   %s' % (g['Name'], int(g.get('Sat', 0)), ('; at home: ' + does) if does else '', g.get('Text', '')), 'good'))
        if not mine:
            rows.append(('  Nothing yet. A coffee machine is a start (City > Stores).', 'dim'))
        from . import crew as crew_module
        roster = crew_module.ensure(state)['Roster']
        if roster:
            rows.append(('Your crew at your place', 'head'))
            for member_id in roster:
                record = crew_module.member_record(content, member_id) or {}
                liked = economy.flat_favourites(state, content, member_id)
                cond = crew_module.condition(state, member_id)
                if not economy.flat_room(state, content):
                    words = 'sleeps on the floor: %d beds for %d of you (loyalty -1 a week until you move somewhere bigger)' % (economy.beds(content, state), 1 + economy.roster_size(state))
                elif liked:
                    words = 'loves the %s (loyalty +1 a week)%s' % (' and the '.join(liked[:2]), '; rests here, burnout -1 more a day' if record.get('School') else '')
                else:
                    likes = ((economy.data(content).get('Flat') or {}).get('Likes') or {}).get(member_id, [])
                    names = [g['Name'].lower() for g in economy.goods_catalog(content) if g['Id'] in likes][:2]
                    words = 'drops by; would like a %s' % ' or a '.join(names) if names else 'drops by'
                rows.append(('  %-8s loyalty %d, burnout %d: %s' % (record.get('Name', member_id), int(cond['Loyalty']), int(cond['Burnout']), words), 'good' if liked else ()))
        homes = economy.data(content).get('Homes') or {}
        wanting = [g for g in economy.goods_catalog(content) if g['Kind'] != 'consumable' and g['Id'] not in economy.ensure(state)['Goods']]
        if wanting:
            rows.append(('Room for more', 'head'))
            for g in wanting:
                fits = economy._room(state, content, g)
                does = economy.rest_words(g)
                rows.append(('  %-12s %-34s %5d cr  +%d a week%s%s' % (g.get('Category', ''), g['Name'], int(g['Price']), int(g.get('Sat', 0)), ('; ' + does) if does else '',
                                                                     '' if fits else '   (needs a %s)' % homes[g['Needs']]['Name'].lower()), () if fits else 'dim'))
        for key, h in homes.items():
            if key != economy.ensure(state)['Home']:
                rows.append(('  Move to the %s: %d down, %d a week. %s' % (h['Name'].lower(), int(h.get('Deposit', 0)), int(h['Rent']) + int(economy.data(content).get('RentPerAct', 20)) * int(state['Act']), h.get('Text', '')), 'dim'))
        page('Your place', rows)

        value = economy.satisfaction(state, content)
        tier = economy.tier(content, value)
        pay, trace = economy.performance(state, content)
        filled = value // 5
        rows = [('Satisfaction %d of 100: %s' % (value, tier.get('Name', '')), 'head'),
                ('  [' + '#' * filled + '.' * (20 - filled) + ']', 'bar'),
                (tier.get('Text', ''), ()),
                ('What it does: pay %+d%% on every job, trace limit %+d on a run.' % (pay, trace), 'good' if pay > 0 else ('bad' if pay < 0 else ())),
                ('Where it comes from (your life supports %d; it moves halfway there every billing day)' % economy.target(state, content), 'head')]
        for source, points in economy.satisfaction_parts(state, content):
            rows.append(('  %-40s %+d' % (source, points), 'good' if points > 0 else ('bad' if points < 0 else ())))
        rows.append(('The tiers', 'head'))
        for t in sorted((economy.data(content).get('Satisfaction') or {}).get('Tiers', []), key=lambda t: int(t['From'])):
            rows.append(('  from %3d  %-20s pay %+d%%, trace %+d' % (int(t['From']), t['Name'], int(t.get('PayPct', 0)), int(t.get('Trace', 0))), 'good' if t['Name'] == tier.get('Name') else 'dim'))
        rows.append(('A spa night or dinner in the Spires lifts it at once. Winning at the Undertow lifts it a little; losing takes a little.', 'dim'))
        page('Happiness', rows)

        from . import exchange
        held_rows, worth, paid = exchange.portfolio(state, content)
        rows = [('Stocks: the %s at %d' % (exchange.rules(content).get('IndexName', 'Meridian 25'), exchange.index(state, content)), 'head')]
        for ticker, name, n, each, value, cost in held_rows:
            rows.append(('  %-5s %-28s x%d at %d = %d (paid %d, %+d)' % (ticker, name, n, each, value, cost, value - cost), 'good' if value >= cost else 'bad'))
        if not held_rows:
            rows.append(('  None. City > Market lists the Meridian 25.', 'dim'))
        rows.append(('CALLIT (settles on billing day)', 'head'))
        econ = city.ensure(state)
        for h in econ['Callit']['Holdings']:
            rows.append(('  %s %s x%d, paid %d, pays %d if it lands' % (h['Text'], h['Side'].upper(), int(h['Shares']), int(h['Paid']), 100 * int(h['Shares'])), ()))
        for n, c in enumerate(city.contracts(state, content), 1):
            yes = city.price(state, content, c)
            rows.append(('  open %d. %s  YES %d / NO %d' % (n, c['Text'], yes, 100 - yes), 'dim'))
        rows.append(('The Numbers (Mother Tally)', 'head'))
        for t in econ['Numbers']:
            rows.append(('  %d on %s %s (%s)' % (int(t['Stake']), city.stats(content)[t['Stat']]['Name'], city.pick_words(t), 'day %d' % int(t['Key']) if t['Period'] == 'day' else 'week %d' % int(t['Key'])), ()))
        if not econ['Numbers']:
            rows.append(('  No tickets.', 'dim'))
        from . import studio
        made = studio.ensure(state)['Released']
        rows.append(('Your releases on the Grid', 'head'))
        for item in made:
            rows.append(('  %s (%s %s, reviews %d): %d sold, %d earned' % (item['Name'], item['Category'].lower(), item['Kind'], int(item['Score']), int(item['Sold']), int(item['Earned'])), 'good'))
        if studio.ensure(state)['Project']:
            rows.append(('  In the studio: %s' % studio.ensure(state)['Project']['Title'], ()))
        if not made and not studio.ensure(state)['Project']:
            rows.append(('  Nothing yet. Deck > Studio builds programs and apps.', 'dim'))
        owned = life.owned_assets(state, content)
        rows.append(('What you own outright', 'head'))
        for a in owned:
            rows.append(('  %s: %s' % (a['Name'], a['Text']), 'good'))
        if not owned:
            rows.append(('  Nothing yet. Big purchases are on the Home screen when you can afford them (assets lists them).', 'dim'))
        rows.append(('Loans and tickets', 'head'))
        shark = econ.get('Shark') or {}
        rows.append(('  Rook: %s' % ('%d owed, 10%% a week' % int(shark.get('Owed', 0)) if int(shark.get('Owed', 0)) else 'nothing owed'), 'bad' if int(shark.get('Owed', 0)) else 'dim'))
        loan = econ.get('Loan') or {}
        rows.append(('  Marrow (the deck): %s' % ('%d owed, %d a week' % (int(loan['Owed']), int(loan['Weekly'])) if int(loan.get('Owed', 0)) else 'paid off'), 'bad' if int(loan.get('Owed', 0)) else 'good'))
        for t in econ.get('Tickets', []):
            rows.append(('  Pawn: %s, redeem for %d by day %d' % (t['Name'], int(t['Redeem']), int(t['Until'])), ()))
        bag = econ.get('Paydata', [])
        if bag:
            rows.append(('  Data in the bag: %d lot(s), %d at Kessel today' % (len(bag), sum(economy.price(state, content, l) for l in bag)), 'good'))
        page('Bets and investments', rows)

    # ---------------------------------------------------------------- the phone (owner 14:36: texts in their own window)

    def phone_window(self):
        """The phone, spruced up (phoneview.py, owner 23:59): faces, bubbles, pictures, jobs, offers, the trade report, delete."""
        if self.game is None:
            return None
        from . import phoneview
        view = getattr(self, 'phone_view', None)
        if view is not None and view.alive():
            view.win.lift()
            view.fill()
            return view.win
        self.phone_view = phoneview.PhoneView(self, self.tk)
        self.phone_win = self.phone_view.win
        return self.phone_win

    def _answer(self, number, word):
        """Answer an offer from the phone: the same as typing reply <n> yes|no."""
        if self.busy is not None:
            return
        self.print_lines(['%s> reply %d %s' % (console.prompt(self.game), int(number), word)], 'echo')

        def done(lines):
            self.print_lines(lines)
            self.refresh()
            self._fill_phone()
        self._work('reply %d %s' % (int(number), word), lambda: console.command(self.game, 'reply %d %s' % (int(number), word)), done)

    def _close_phone(self):
        view = getattr(self, 'phone_view', None)
        if view is not None:
            view.close()
        self.phone_win = None
        self._status()

    def _fill_phone(self):
        view = getattr(self, 'phone_view', None)
        if view is not None and view.alive():
            view.fill()

    def job_details(self, number):
        """A window with everything a job means for you: who pays, the target, pay, standing, reputation, heat, risks
        (owner 14:19). It is the console's 'details <n>' in a window, with a button to take the job."""
        from . import briefing
        job = self._job_at(int(number))
        if job is None:
            return None
        self._hide_tip()
        model = briefing.details(self.game, job)
        tk, colors = self.tk, self.colors
        win = self._bay('JOB DETAILS')
        win.title('Job %d: %s' % (int(number), job.get('Name', '')))
        win.configure(bg=STEEL['Frame'])
        win.transient(self.root)
        tk.Label(win, text='JOB %d: %s' % (int(number), model['Title']), bg=STEEL['Frame'], fg=colors['Accent'], font=self.font(14, True), anchor='w').pack(fill='x', padx=14, pady=(12, 6))
        row = tk.Frame(win, bg=STEEL['Frame'])                 # the buttons first, at the bottom: a long brief never hides them
        row.pack(side='bottom', fill='x', padx=14, pady=12)
        self._job_card(win, model)
        body = tk.Frame(win, bg=colors['Panel'])
        body.pack(fill='both', expand=True, padx=(0, 14))
        text = tk.Text(body, bg=colors['Panel'], fg=colors['Text'], font=self.font(11), wrap='word', relief='flat', padx=10, pady=8, height=18, width=86, bd=0, highlightthickness=0)
        bar = self._scrollbar(body, text.yview)
        text.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        text.pack(side='left', fill='both', expand=True)
        import tkinter.font as tkfont
        indent = tkfont.Font(root=self.root, font=self.font(11, True)).measure('M' * 21)
        text.tag_configure('row', lmargin2=indent, spacing1=2)
        text.tag_configure('label', foreground=colors['Accent2'], font=self.font(11, True))
        text.tag_configure('risk', foreground=colors['Alarm'], font=self.font(11, True))
        for label, words in model['Lines']:
            hot = label == 'Needs' or (label == 'Overall risk' and model['Risk'] in ('high', 'very high'))
            text.insert('end', '%-20s ' % (label + ':'), ('label', 'row'))
            text.insert('end', '%s\n' % words, ('risk', 'row') if hot else ('row',))
        text.configure(state='disabled')
        move = next((m for m in (self.model or {}).get('Moves', []) if m.get('Job') == int(number)), None)

        if move is not None:
            self._button(row, 'Take this job', lambda: (win.destroy(), self.do(move['Command'], move['Confirm'])), color='Accent')
        self._button(row, 'Close', win.destroy)
        win.bind('<Escape>', lambda event: win.destroy())
        if self.read_var.get():
            self._say('. '.join('%s: %s' % (label, words) for label, words in model['Lines'][:6]))
        self.details_window = win
        return win

    RISK_STEPS = ('low', 'moderate', 'high', 'very high')

    def _job_card(self, win, model):
        """The left of the job details, a 90s mission screen: who is paying (a face), the pay in large figures and the
        risk as a four-lamp gauge."""
        tk = self.tk
        from . import portrait, rig
        P = rig.PALETTE
        card = tk.Frame(win, bg=P['Glass'], highlightthickness=1, highlightbackground=P['GunHi'], padx=18, pady=16, width=300)
        card.pack(side='left', fill='y', padx=14)
        face = self._image('p_marrow.png') if model.get('Story') else None
        if face is not None:
            face = face.zoom(2, 2) if face.width() < 140 else face
        else:
            try:
                face = portrait.photo(tk, self.root, str(model.get('Client', 'client')).lower(), (), '', 7, '', '')
            except Exception:
                face = None
        self.job_face = face
        if face is not None:
            rim = tk.Frame(card, bg=P['GunHi'], padx=3, pady=3)
            rim.pack()
            tk.Label(rim, image=face, bd=0, bg='#000000').pack()
        tk.Label(card, text='CLIENT', bg=P['Glass'], fg=P['PhosphorDim'], font=self.font(9, True)).pack(anchor='w', pady=(12, 0))
        tk.Label(card, text=str(model.get('Client', '')).upper(), bg=P['Glass'], fg=P['Cyan'], font=self.font(12, True), wraplength=250, justify='left').pack(anchor='w')
        tk.Label(card, text='PAY', bg=P['Glass'], fg=P['PhosphorDim'], font=self.font(9, True)).pack(anchor='w', pady=(12, 0))
        tk.Label(card, text='%s cr' % format(int(model.get('Pay', 0)), ','), bg=P['Glass'], fg=P['Phosphor'], font=self.crt(30)).pack(anchor='w')
        tk.Label(card, text='RISK', bg=P['Glass'], fg=P['PhosphorDim'], font=self.font(9, True)).pack(anchor='w', pady=(12, 2))
        lamps = tk.Canvas(card, width=250, height=26, bg=P['Glass'], highlightthickness=0, bd=0)
        lamps.pack(anchor='w')
        lit = self.RISK_STEPS.index(model['Risk']) + 1 if model.get('Risk') in self.RISK_STEPS else 0
        for n, colour in enumerate(('#7DFF8A', '#FFC56A', '#FF8A3D', '#FF4D4D')):
            x = n * 62
            lamps.create_rectangle(x, 4, x + 54, 22, fill=colour if n < lit else '#1A1F1C', outline=P['GunHi'])
        tk.Label(card, text=str(model.get('Risk', '')).upper() + ('   -   %s' % model['Difficulty'].upper() if model.get('Difficulty') else ''),
                 bg=P['Glass'], fg='#FF4D4D' if lit >= 3 else P['Label'], font=self.font(10, True)).pack(anchor='w', pady=(4, 0))
        return card

    def _keypad(self, pad):
        """The handshake as buttons: the digits typed so far over the code's slots, 1..Symbols, clear, send."""
        tk, colors = self.tk, self.colors
        slots = ' '.join((self.typed_digits[i] if i < len(self.typed_digits) else '_') for i in range(pad['Length']))
        hint = '' if set(pad['Known']) == {'.'} else '      known:  %s' % ' '.join(c if c != '.' else '_' for c in pad['Known'])
        self.keypad_slots = tk.Label(self.button_row, text='guess:  %s%s' % (slots, hint), bg=STEEL['Well'], fg=colors['Accent'], font=self.font(14, True), anchor='w')
        self.keypad_slots.grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 4))
        keys = tk.Frame(self.button_row, bg=STEEL['Well'])
        keys.grid(row=1, column=0, columnspan=2, sticky='w', pady=(0, 6))
        self.keys = {}
        from . import rig
        for digit in range(1, int(pad['Symbols']) + 1):
            key = rig.make_button(self, keys, ' %d ' % digit, lambda d=digit: self.key(str(d)), font=self.font(14, True), width=48)     # riveted keys (THE RIG)
            key.pack(side='left', padx=(0, 6))
            self.keys[str(digit)] = key
        for word, action in (('clear', lambda: self.key('')), ('send guess', self._send_guess)):
            full = len(self.typed_digits) == int(pad['Length'])
            key = rig.make_button(self, keys, ' %s ' % word, action, main=(word != 'clear' and full), font=self.font(11, True), height=40)
            if word != 'clear' and not full:
                key.configure(fg='#7A7F86')
            key.pack(side='left', padx=(10, 0))
            self.keys[word] = key

    def key(self, digit):
        pad = self.model['Keypad'] if self.model else None
        if not pad:
            return
        if digit == '':
            self.typed_digits = ''
        elif len(self.typed_digits) < int(pad['Length']):
            self.typed_digits += digit
        typed = self.typed_digits
        self._moves()
        self.typed_digits = typed

    def _send_guess(self):
        pad = self.model['Keypad'] if self.model else None
        if pad and len(self.typed_digits) == int(pad['Length']):
            self.send(self.typed_digits)

    def _panel(self, model):
        colors, canvas = self.colors, self.panel
        canvas.delete('all')
        self._y = 14
        right = 440

        def text(x, words, color='Text', size=10, bold=False, anchor='nw'):
            canvas.create_text(x, self._y, text=words, fill=colors.get(color, color), font=self.font(size, bold), anchor=anchor)

        def row(height=21):
            self._y += height

        def bar(item, x=118, width=170):
            text(14, item['Label'])
            canvas.create_rectangle(x, self._y + 2, x + width, self._y + 15, fill=STEEL['Well'], outline='#8D9399')
            share = max(0.0, min(1.0, item['Value'] / float(item['Max'] or 1)))
            if share > 0:
                canvas.create_rectangle(x + 1, self._y + 3, x + 1 + int((width - 2) * share), self._y + 14, fill=colors[item['Color']], width=0)
            text(x + width + 10, item['Text'], 'Alarm' if item['Color'] == 'Alarm' and item['Value'] > 0 else 'Text')
            row()

        def heading(words):
            self._y += 6
            text(14, words, 'Accent', 11, True)
            canvas.create_line(14, self._y + 17, right, self._y + 17, fill=colors['Line'])
            row(26)

        if model['Run'] is not None:
            heading(screen_title(self.strings, 'run'))
            text(14, model['Run']['Name'], 'Accent2', 10, True); row()
            text(14, 'you are in %s' % model['Run']['Where'], 'Dim'); row()
            for item in model['Run']['Bars']:
                bar(item)
        if model['Crew']:
            heading('CREW')
            for item in model['Crew']:
                bar(item)
        if model['Net']:
            self._net(canvas, model['Net'], right)
        heading('BIOMONITOR')
        for item in model['Vitals']:
            bar(item)
        money = '   '.join('%s %d' % pair for pair in model['Money'])
        text(14, '%s      %s' % (money, model['Cover']), 'Money'); row()
        if model.get('Items'):
            text(14, 'carrying: %s' % ', '.join(model['Items']), 'Text', 9); row(18)
        heading(screen_title(self.strings, 'deck'))
        for item in model['Deck']:
            bar(item)
        heading('LOADED PROGRAMS')
        names = list(model['Loaded'])
        slots = max(2, len(names) + (len(names) % 2))
        for i in range(slots):
            name = names[i] if i < len(names) else 'empty'
            cx, cy = 14 + (i % 2) * 214, self._y + (i // 2) * 40
            canvas.create_rectangle(cx, cy, cx + 206, cy + 32, fill=STEEL['Well'], outline=STEEL['Rim'] if name != 'empty' else STEEL['Off'])
            canvas.create_text(cx + 103, cy + 16, text=name, fill=colors['Text'] if name != 'empty' else colors['Dim'], font=self.font(10, True))
        self._y += ((slots + 1) // 2) * 40
        heading(screen_title(self.strings, 'ledger'))
        for standing in model['Standing']:
            text(14, standing['Name'][:24])
            x, width = 236, 70
            middle = x + width // 2
            canvas.create_rectangle(x, self._y + 3, x + width, self._y + 14, fill=STEEL['Well'], width=0)
            reach = int(standing['Value'] / 100.0 * (width // 2))
            if reach:
                canvas.create_rectangle(min(middle, middle + reach), self._y + 3, max(middle, middle + reach), self._y + 14, fill=colors['Alarm' if reach < 0 else 'Accent2'], width=0)
            canvas.create_line(middle, self._y + 2, middle, self._y + 15, fill=colors['Dim'])
            low = standing['Value'] < 0
            text(x + width + 8, '%+4d' % standing['Value'], 'Alarm' if low else 'Text')
            text(right, standing['Rank'], 'Alarm' if low else 'Dim', anchor='ne')
            row()
            if standing['Why'] and model['Run'] is None:        # in a run the map needs the room; the reasons wait
                text(30, standing['Why'][:56], 'Dim', 9); row(16)
        if model['Edge']:
            self._y += 8
            canvas.create_line(14, self._y, right, self._y, fill=colors['Line'])
            self._y += 6
            canvas.create_text(14, self._y, text=model['Edge'], fill=colors['Dim'], font=self.font(9), anchor='nw', width=right - 14)
            self._y += 40
        # taller than the window: the panel scrolls with the mouse wheel
        canvas.configure(scrollregion=(0, 0, right + 20, self._y + 20))

    def _net(self, canvas, net, right):
        """The net map (the decker's) with the ley under it once the mage has read it (the mage's)."""
        colors = self.colors
        self._y += 6
        canvas.create_text(14, self._y, text='THE NET AND THE LEY' if net['LeyKnown'] else 'THE NET', fill=colors['Accent'], font=self.font(11, True), anchor='nw')
        canvas.create_line(14, self._y + 17, right, self._y + 17, fill=colors['Line'])
        self._y += 26
        columns = max(n['Place'][0] for n in net['Nodes']) + 1
        rows = max(n['Place'][1] for n in net['Nodes']) + 1
        step_x = min(96, (right - 60) // max(1, columns - 1)) if columns > 1 else 0
        top = self._y + 4
        where = {n['Id']: (34 + n['Place'][0] * step_x, top + 14 + n['Place'][1] * 40) for n in net['Nodes']}
        known = {n['Id']: n['Known'] for n in net['Nodes']}
        for a, b in net['Links']:
            if known[a] and known[b]:
                canvas.create_line(where[a][0], where[a][1], where[b][0], where[b][1], fill='#5E666C', width=2)
        for n in net['Nodes']:
            x, y = where[n['Id']]
            if n['Ley']:
                glow = '#C9A8FF' if n['Ley'] == 2 else '#6FE3D8'
                canvas.create_oval(x - 24, y - 17, x + 24, y + 17, outline=glow, width=3 if n['Ley'] == 2 else 2)
            if not n['Known']:
                canvas.create_rectangle(x - 18, y - 11, x + 18, y + 11, outline='#8D9399', dash=(3, 3))
                canvas.create_text(x, y, text='?', fill=colors['Dim'], font=self.font(9, True))
                continue
            canvas.create_rectangle(x - 18, y - 11, x + 18, y + 11, fill=STEEL['Well'],
                                    outline=colors['Accent'] if n['Here'] else (colors['Alarm'] if n['Ice'] else '#8D9399'), width=2 if n['Here'] or n['Ice'] else 1)
            canvas.create_text(x, y, text=n['Id'], fill=colors['Text'], font=self.font(9, True))
            if n['Objective']:
                canvas.create_text(x + 22, y - 12, text='*', fill=colors['Money'], font=self.font(12, True), anchor='w')
        self._y = top + rows * 40 + 4
        legend = 'amber: you   red: ICE up   *: the objective'
        if net['LeyKnown']:
            legend += '   violet ring: a crossing   teal: a line'
        canvas.create_text(14, self._y, text=legend, fill=colors['Dim'], font=self.font(9), anchor='nw', width=right - 14)
        self._y += 30

    def close(self, ask=True):
        """Saves the game (when there is one) and closes. Asked first, unless the player typed quit."""
        game = self.game
        if game is not None and ask and not game['Quit']:
            if not self.ask(common(self.strings, 'ConfirmQuit', 'Jack out of the deck? Your game is saved first.')):
                return
        if self.busy is not None:
            try:
                self.busy[1].result(timeout=5)        # let the move in hand finish before saving
            except Exception:
                pass
            self.busy = None
        self._quiet()
        self.audio.stop()
        self._save_game()
        self.audio.close()
        if self.diag is not None:
            self.diag.stop()
        if self.worker is not None:
            self.worker.shutdown(wait=False)
        self.root.destroy()


def main(argv=None):
    """python -m splithorizon --window"""
    try:
        import tkinter as tk
    except ImportError:
        print('The window needs tkinter, which this Python does not have. Python from python.org has it.')
        print('The game also plays in the console:  python -m splithorizon YourName --save my.json')
        return 1
    from . import rig
    rig.dpi_aware()                                       # real pixels at 125% scaling (owner 09:27)
    rig.register_fonts(console.DATA)                      # the rig's fonts, for this process only
    try:
        root = tk.Tk()
    except tk.TclError as error:
        print('The window cannot open here (%s).' % error)
        print('The game also plays in the console:  python -m splithorizon YourName --save my.json')
        return 1
    from . import diagnostics
    app = App(root, tk, threaded=True, audio_process=True)
    app.diag = diagnostics.Diagnostics(app.saves, VERSION, app.history)
    app.diag.install(root)
    app.diag.start(root)
    app.start()
    root.mainloop()
    app.audio.close()
    return 0
