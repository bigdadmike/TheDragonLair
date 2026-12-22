"""story.py - scenes, triggers, effects, events, module play and encounters. Port of the reference's SH.Story.ps1
(the playing half; the reading half is modules.py) and of Invoke-SHEffects.

A scene with a true Trigger plays itself, the first unseen one in file order. A choice applies its Effects, then
its Next scene prints. A module ends when the flag <prefix>-done is set. An encounter goes on the board as a job.
Every number an effect moves goes through journal.py.
"""
import re

from . import journal, modules, rng, synergy, world, worldlog

ICE_TYPES = ('Barrier', 'Sentry', 'Attack', 'Tracer', 'Black')
_RANK = re.compile(r'^rank:([a-z]+)>=([A-Za-z]+)$')
_COUNTER = re.compile(r'^counter:([a-z0-9-]+)>=(\d+)$')
_CLOCK = re.compile(r'^clock:([a-z0-9-]+):expired$')
# SH-73 (Gandor 12-09 13:58): clocks a save made before they existed never got. Once the scene that starts the clock has been
# seen, the missing clock is set: the raid 4 days after the save's Act 4 day (or the first look), Juno 2 days from the first look.
CLOCK_FALLBACK = {'act4-raid': ('a4-open', 4, 'Act4Day'), 'act3-juno': ('a3-wren', 2, None), 'act3-copy': ('a3-juno', 3, 'JunoDay')}   # SH-75: the copy 3 days after Juno


def _clock_fallback(state, name):
    if name in state['Clocks'] or name not in CLOCK_FALLBACK:
        return
    owner, days, base = CLOCK_FALLBACK[name]
    if owner in state['Scenes']:
        state['Clocks'][name] = int(state.get(base) or state['Day']) + days if base else int(state['Day']) + days
_DAY = re.compile(r'^day:\+(\d+)$')
_IF = re.compile(r'^\[if ([^\]]+)\]\s*(.*)$')


# ---------------------------------------------------------------- triggers

def trigger_part(state, part, module=''):
    """One condition of a trigger. In a module scene, wins are the module's own."""
    from . import factions
    flags = state['Flags']
    if part == 'start':
        return True
    if part.startswith('wins:'):
        return int(state['ModuleWins'] if module else state['Wins']) >= int(part[5:])
    if part.startswith('flatlines:'):
        return int(state['Flatlines']) >= int(part[10:])
    if part.startswith('act:'):
        return int(state['Act']) >= int(part[4:])
    if part.startswith('system-done:'):
        return ('done:' + part[12:]) in flags
    if part.startswith('flag:'):
        flag = part[5:]
        return flag in flags or (flag.endswith('-seen') and flag[:-5] in state['Scenes'])
    found = _RANK.match(part)
    if found:
        need = factions.rank_index(name=found.group(2))
        if need < 0 or found.group(1) not in state['Standing']:
            return False
        return factions.rank_index(standing=int(state['Standing'][found.group(1)])) >= need
    if part.startswith('notflag:'):                  # SH-78: the exact opposite of flag:, '-seen' (a scene answered) included
        flag = part[8:]
        return not (flag in flags or (flag.endswith('-seen') and flag[:-5] in state['Scenes']))
    if part.startswith('role:'):                         # SH2: a line or scene told from a role's seat ([if role:gun])
        from . import party
        return party.primary(state) in part[5:].split('|')
    if part.startswith('notrole:'):
        from . import party
        return party.primary(state) not in part[8:].split('|')
    # the crew and the ley (roadmap phase 1, the mages campaign 2026-11-25)
    if part.startswith('burned>='):
        return len((state.get('Crew') or {}).get('Burned', [])) >= int(part[8:])
    if part == 'notburned':
        return len((state.get('Crew') or {}).get('Burned', [])) == 0
    if part == 'notburned3':
        return len((state.get('Crew') or {}).get('Burned', [])) < 3
    if part.startswith('hired:'):
        return part[6:] in (state.get('Crew') or {}).get('Roster', [])
    if part.startswith('encounter-done:'):
        return (part[15:] + '-done') in flags
    if part.startswith('did:'):                        # the runner has used that part of the game (the tutorial module)
        return part[4:] in (state.get('Did') or [])
    if part.startswith('encounter-failed:'):
        return (part[17:] + '-failed') in flags
    found = _COUNTER.match(part)
    if found:
        return int(state['Counters'].get(found.group(1), 0)) >= int(found.group(2))
    found = _CLOCK.match(part)
    if found:
        _clock_fallback(state, found.group(1))
        return found.group(1) in state['Clocks'] and int(state['Day']) >= int(state['Clocks'][found.group(1)])
    found = _DAY.match(part)
    if found:
        return int(state['Day']) - int(state['ModuleDay']) >= int(found.group(1))
    if part.startswith('rival-dead:') or part.startswith('rival-alive:'):
        dead = part.startswith('rival-dead:')
        rival_id = part[part.index(':') + 1:]
        for rival in state['Rivals']:
            if str(rival['Id']) == rival_id:
                return (rival['Alive'] is not True) == dead
        return False
    return False


def trigger(state, text, module=''):
    """"a and b or c" reads (a and b) or c. An empty trigger never fires."""
    text = str(text or '').strip()
    if text == '':
        return False
    for way in re.split(r'\s+or\s+', text):
        if all(trigger_part(state, part, module) for part in re.split(r'\s+and\s+', way)):
            return True
    return False


# ---------------------------------------------------------------- effects

def apply_effects(state, content, effects):
    """Applies an Effects dict from a choice, an event or an encounter. Returns the lines to print."""
    lines = []
    if not effects:
        return lines
    why = ('side-campaign ' + str(state['Module'])) if state['Module'] else 'a choice'
    if 'credits' in effects:
        journal.add_credits(state, int(effects['credits']), 'story', why)
        lines.append('Credits %+d.' % int(effects['credits']))
    if 'creditspct' in effects:
        cut = int(state['Credits']) * abs(int(effects['creditspct'])) // 100
        journal.add_credits(state, -cut, 'story', 'a choice')
        lines.append('Credits -%d.' % cut)
    if 'heat' in effects:
        before = int(state['Heat'])
        journal.add_heat(state, int(effects['heat']), why)
        after = int(state['Heat'])                            # SH-73 (Gandor 12-09 13:58): the line shows its change
        lines.append('Heat %d -> %d (%+d).' % (before, after, after - before) if after != before else 'Heat stays at %d.' % after)
    if 'humanity' in effects:
        journal.add_humanity(state, int(effects['humanity']), why)
    if 'xp' in effects:
        lines.extend(journal.add_xp(state, int(effects['xp']), why))
    for faction, amount in (effects.get('rep') or {}).items():
        journal.add_standing(state, faction, int(amount), why)
    for flag in effects.get('flags') or []:
        if flag not in state['Flags']:
            state['Flags'] = list(state['Flags']) + [str(flag)]
    if 'crew' in effects:                     # the crew has a view on this choice (Wasteland pass 3)
        from . import crew
        lines.extend(crew.feel(state, content, str(effects['crew'])))
    for flag in effects.get('unflags') or []:
        state['Flags'] = [f for f in state['Flags'] if f != str(flag)]
    for name, amount in (effects.get('counters') or {}).items():
        state['Counters'][name] = int(state['Counters'].get(name, 0)) + int(amount)
    for name, days in (effects.get('clocks') or {}).items():
        state['Clocks'][name] = int(state['Day']) + int(days)
    feed = effects.get('feed') or []
    for text in ([feed] if isinstance(feed, str) else feed):
        worldlog.add_feed(state, str(text))
    if 'unlock' in effects and str(effects['unlock']) not in state['Unlocked']:
        state['Unlocked'] = list(state['Unlocked']) + [str(effects['unlock'])]
        lines.append('A new job is on the board.')
    if 'insurance' in effects:
        lines.append(world.set_insurance(state, str(effects['insurance'])))
    if 'premium' in effects:
        state['Premium'] = int(state['Premium']) + int(effects['premium'])
    if 'program' in effects and str(effects['program']) not in state['Deck']['Owned']:
        state['Deck']['Owned'] = list(state['Deck']['Owned']) + [str(effects['program'])]
        lines.append('You now own %s.' % effects['program'])
    if 'memory' in effects:
        journal.add_deck_base(state, 'memory', int(effects['memory']), why)
        lines.append('Deck memory is now %d.' % state['Deck']['MemoryMax'])
    if 'achievement' in effects:
        lines.extend(world.unlock_achievement(state, content, str(effects['achievement'])))
    if 'companion' in effects:
        said = str(effects['companion'])
        # only the companion's own lines go quiet with it; any other NAME> line is a person talking
        if not synergy.is_companion_line(said) or synergy.can_speak(state):
            lines.append(said)
    return lines


# ---------------------------------------------------------------- scenes

def scene_set(state, content):
    """The scenes the story looks at: the active module's first (and a finished module's, for a late scene), then the
    main story."""
    out = []
    for module in content.get('Modules', []):
        if module['Prefix'] == state['Module'] or module['Prefix'] in state['ModulesDone']:
            out.extend(module['Scenes'])
    out.extend(content['Story'])
    return out


def due_scene(state, scenes):
    """The first unseen scene whose trigger holds, in file order. None when none is due."""
    for scene in scenes:
        if scene['Id'] in state['Scenes'] or int(scene.get('Act', 0)) > int(state['Act']):
            continue
        of = str(scene.get('Module', '') or '')
        if of != '' and of != state['Module']:
            # a finished module keeps only its late scenes: a clock that runs out after the ending, an epilogue on <prefix>-done
            if of not in state['ModulesDone']:
                continue
            if 'clock:' not in str(scene['Trigger']) and ('flag:%s-done' % of) not in str(scene['Trigger']):
                continue
        if trigger(state, scene['Trigger'], of):
            return scene
    return None


def recap(state, content):
    """The story so far, like a series' "previously on": one or two sentences for each main-story scene the runner
    has seen, in the order they were seen, shaped by the choices made (each scene's Recap lines, [if] like Text),
    then where things stand now. Side-campaigns are named, not retold."""
    scenes = {s['Id']: s for s in content['Story']}
    lines = ['PREVIOUSLY ON SPLIT HORIZON']
    told = 0
    for scene_id in state['Scenes']:
        scene = scenes.get(scene_id)
        if scene is None:
            continue
        for text in scene.get('Recap') or []:
            found = _IF.match(str(text))
            if found:
                if not trigger(state, found.group(1)):
                    continue
                text = found.group(2)
            lines.append(str(text))
            told += 1
    if told == 0:
        lines.append('Nothing yet. Your story starts on the board.')
    done = [m['Title'] for m in content.get('Modules', []) if m['Prefix'] in state['ModulesDone']]
    if done:
        lines.append('Side-campaigns finished: %s.' % ', '.join(done))
    crew = (state.get('Crew') or {}).get('Roster', [])
    names = {m['Id']: m['Name'] for m in (content.get('Crew') or {}).get('Members', [])}
    now = 'Now it is day %d of act %d. %d runs, %d of them won, %d flatlines.' % (
        int(state['Day']), int(state['Act']), int(state['Runs']), int(state['Wins']), int(state['Flatlines']))
    lines.append(now)
    lines.append('You have %d credits%s. Heat %d.' % (int(state['Credits']), ', and owe %d' % int(state['Debt']) if int(state['Debt']) else '', int(state['Heat'])))
    if crew:
        lines.append('Your crew: %s.' % ', '.join(names.get(m, m) for m in crew))
    return lines


def scene_by_id(scenes, scene_id):
    return next((scene for scene in scenes if scene['Id'] == scene_id), None)


def pending_lines(state, content):
    """What the waiting scene says, as scene_text prints it, without printing it again or changing anything (the
    window's conversation screen shows these). [] when no scene waits."""
    scene = scene_by_id(scene_set(state, content), state.get('Pending', ''))
    if scene is None:
        return []
    of = str(scene.get('Module', '') or '')
    out = []
    for text in scene['Text']:
        text = str(text)
        found = _IF.match(text)
        if found:
            if not trigger(state, found.group(1), of):
                continue
            text = found.group(2)
        if synergy.is_companion_line(text) and not synergy.can_speak(state):
            continue
        out.append(text)
    return out


def scene_text(state, scene, scenes=()):
    """Prints a scene. With choices it becomes pending and the player answers with a number; without, it is read,
    and may hand over to an encounter or to its Next scene."""
    lines = ['']
    of = str(scene.get('Module', '') or '')
    lines.append('---- %s ----' % scene['Title'] if of else '---- ACT %s ----' % scene['Act'])
    for text in scene['Text']:
        text = str(text)
        found = _IF.match(text)
        if found:                                   # rule 2e: a line may begin with [if <trigger>]
            if not trigger(state, found.group(1), of):
                continue
            text = found.group(2)
        if synergy.is_companion_line(text) and not synergy.can_speak(state):
            continue
        lines.append(text)
    choices = scene.get('Choices') or []
    for number, choice in enumerate(choices, 1):
        lines.append('  %d. %s' % (number, choice['Text']))
    if not choices:
        if scene['Id'] not in state['Scenes']:
            state['Scenes'] = list(state['Scenes']) + [scene['Id']]
        if scene.get('Encounter'):
            lines.extend(open_scene_encounter(state, scene))
        elif scene.get('Next'):
            following = scene_by_id(scenes, scene['Next'])
            if following is not None and following['Id'] not in state['Scenes']:
                lines.extend(scene_text(state, following, scenes))
        return lines
    lines.append('Type the number of your choice.')
    state['Pending'] = str(scene['Id'])
    return lines


def resolve_scene_choice(state, content, scenes, number):
    """Applies the chosen option of the pending scene. Returns lines; may print the next scene."""
    lines = []
    scene = scene_by_id(scenes, str(state['Pending']))
    if scene is None:
        state['Pending'] = ''
        return lines
    choices = scene.get('Choices') or []
    if number < 1 or number > len(choices):
        return ['Choose 1 to %d.' % len(choices)]
    choice = choices[number - 1]
    state['Scenes'] = list(state['Scenes']) + [str(scene['Id'])]
    state['Pending'] = ''
    if str(scene['Id']) == 'a3-juno':
        state['JunoDay'] = int(state['Day'])                  # SH-74 (Gandor 14:27): Act 4's 8-day fallback counts from here
    lines.append('> %s' % choice['Text'])
    lines.extend(pay_once(state, content, str(scene['Id']) if scene.get('Module') else '', choice.get('Effects')))
    lines.extend(open_scene_encounter(state, scene))
    lines.extend(complete_module_if_done(state))
    if 'ending' in state['Flags']:
        lines.extend(world.unlock_achievement(state, content, 'ending'))
    if choice.get('Next'):
        following = scene_by_id(scenes, str(choice['Next']))
        if following is not None:
            lines.extend(scene_text(state, following, scenes))
    return lines


# ---------------------------------------------------------------- events

def event_text(state, event):
    lines = ['', '** %s' % event['Text']]
    for number, choice in enumerate(event['Choices'], 1):
        lines.append('  %d. %s' % (number, choice['Text']))
    lines.append('Type the number of your choice.')
    state['PendingEvent'] = str(event['Id'])
    return lines


def resolve_event_choice(state, content, number):
    event = next((e for e in content['Events'] if e['Id'] == state['PendingEvent']), None)
    if event is None:
        state['PendingEvent'] = ''
        return []
    choices = event['Choices']
    if number < 1 or number > len(choices):
        return ['Choose 1 to %d.' % len(choices)]
    choice = choices[number - 1]
    state['PendingEvent'] = ''
    lines = ['> %s' % choice['Text']]
    effects = choice.get('Effects') or {}
    lines.extend(apply_effects(state, content, effects))
    if 'rush-job' in (effects.get('flags') or []):
        state['Rush'] = True
    return lines


# ---------------------------------------------------------------- modules in play

def entry_text(module):
    if module.get('Entry'):
        text = re.sub(r'act:(\d+)', r'act \1', str(module['Entry']))
        return re.sub(r'rank:([a-z]+)>=([A-Za-z]+)', r'\2 with \1', text)
    return 'act %s' % module['MinAct']


def entry_open(state, module):
    """May this runner start the module: the level it asks for (owner 2026-11-25 15:24), then its Entry line when it has
    one, else the act."""
    if int(state.get('Level', 1)) < int(module.get('MinLevel', 1)):
        return False
    if module.get('Entry'):
        return trigger(state, str(module['Entry']))
    return int(state['Act']) >= int(module['MinAct'])


def read_module_index(path):
    """data/module_index.json: where each module is met and its author's one-line pitch. A missing or broken file
    is an empty index: the list still works, in one group, without pitches."""
    import json
    try:
        with open(path, 'r', encoding='utf-8-sig') as handle:
            index = json.load(handle)
    except (OSError, ValueError):
        return {}
    return index if isinstance(index, dict) and isinstance(index.get('Modules', {}), dict) else {}


ELSEWHERE = 'Elsewhere in the city'
_SPEAKS = re.compile(r"^([A-Z][A-Z0-9 .'-]{1,24})> ")


def module_giver(module):
    """Who gives the work: the first person who speaks in the module's first scene (never the companion). '' when
    nobody does. 'THE GRID' -> 'The Grid'."""
    for scene in module.get('Scenes', [])[:1]:
        for text in scene.get('Text', []):
            found = _SPEAKS.match(str(text))
            if found and not synergy.is_companion_line(str(text)):
                return ' '.join(word.capitalize() for word in found.group(1).split())
    return ''


def module_mark(state, module):
    """(what the list says about a module, its place in the order): active, open, what it needs, finished."""
    if state['Module'] == module['Prefix']:
        return 'ACTIVE', 0
    if module['Prefix'] in state['ModulesDone']:
        return 'finished', 3
    if int(state.get('Level', 1)) < int(module.get('MinLevel', 1)):
        return 'needs level %d' % int(module['MinLevel']), 2
    if not entry_open(state, module):
        return 'needs ' + entry_text(module), 2
    return 'open', 1


def module_groups(state, content):
    """The modules as the list shows them (Dexter SH2 item 4): [(heading, [row, ...])]. The side-campaigns first, then
    one group for each district in the city's order, then the ones nobody has placed. Inside a group: the one you
    are in, then the open ones, then the closed, then the finished; file order otherwise.
    A row: {'Prefix', 'Title', 'Level', 'Scenes', 'Mark', 'Open', 'Giver', 'Pitch', 'District'}."""
    index = content.get('ModuleIndex') or {}
    placed = index.get('Modules', {})
    districts = [str(d) for d in index.get('Districts', [])]
    groups = {}
    for position, module in enumerate(content.get('Modules', [])):
        where = placed.get(module['Prefix'], {})
        district = str(where.get('District', '') or '')
        mark, order = module_mark(state, module)
        row = {'Prefix': str(module['Prefix']), 'Title': str(module['Title']), 'Level': int(module.get('MinLevel', 1)), 'Scenes': len(module['Scenes']),
               'Mark': mark, 'Open': order <= 1, 'Giver': module_giver(module), 'Pitch': str(where.get('Pitch', '') or ''), 'District': district,
               '_order': (order, position)}
        heading = 'SIDE-CAMPAIGNS' if not module.get('Quest') else (district if district in districts else ELSEWHERE)
        groups.setdefault(heading, []).append(row)
    out = []
    for heading in ['SIDE-CAMPAIGNS'] + districts + [ELSEWHERE]:
        rows = sorted(groups.get(heading, []), key=lambda row: row['_order'])
        if rows:
            out.append((heading if heading in ('SIDE-CAMPAIGNS', ELSEWHERE) else heading[0].upper() + heading[1:], rows))
    return out


def module_list_text(state, content):
    """The board's `modules` command: grouped by district, open before closed, who gives the work, and the author's
    one line about it. A module's own line is as it always was (id, title, level, scenes, mark); who and why go under it."""
    if not content.get('Modules'):
        return ['No side-campaigns are installed.']
    lines = ['SIDE-CAMPAIGNS AND SIDE QUESTS   start <id> begins one; leave drops the one you are in.']
    for heading, rows in module_groups(state, content):
        lines += ['', heading.upper() if heading != 'SIDE-CAMPAIGNS' else heading]
        for row in rows:
            lines.append('  %-5s %-34s level %d+  %3d scenes  %s' % (row['Prefix'], row['Title'], row['Level'], row['Scenes'], row['Mark']))
            met = row['District'] if heading == 'SIDE-CAMPAIGNS' else ''         # a quest's district is its heading
            who = ' '.join(part for part in ('From %s.' % row['Giver'] if row['Giver'] else '', 'Starts in %s.' % met if met else '') if part)
            lines.extend(_fold((who + ' ' + row['Pitch']).strip(), 90, '        '))
    return lines


def _fold(text, width, indent):
    """A sentence on as many lines as it needs, each under the indent."""
    out, line = [], ''
    for word in str(text).split():
        if line and len(line) + 1 + len(word) > width:
            out.append(indent + line)
            line = word
        else:
            line = (line + ' ' + word).strip()
    return out + ([indent + line] if line else [])


def start_module(state, content, prefix):
    """The board's `start <prefix>` command. One module at a time."""
    module = modules.get_module(content, str(prefix).lower())
    if module is None:
        return ['No side-campaign of that id. Type modules.']
    if state['Module'] != '':
        return ['You are in %s. Type leave first.' % state['Module']]
    if module['Prefix'] in state['ModulesDone']:
        return ['%s is finished.' % module['Title']]
    if int(state.get('Level', 1)) < int(module.get('MinLevel', 1)):
        return ['%s is for runners of level %d and up. You are level %d.' % (module['Title'], int(module['MinLevel']), int(state.get('Level', 1)))]
    if not entry_open(state, module):
        return ['%s is not open to you yet. It needs: %s.' % (module['Title'], entry_text(module))]
    state['Module'] = str(module['Prefix'])
    state['ModuleDay'] = int(state['Day'])
    state['ModuleWins'] = 0
    again = any(str(key).startswith(str(module['Prefix']) + '-') for key in state['PaidBefore'])
    return ['Side-campaign started: %s.%s' % (module['Title'], ' What it has paid you before, it does not pay twice.' if again else '')]


def costs_only(effects):
    """What is left of a scene's effects when it has paid you before: the story and the costs, none of the gains."""
    kept = {}
    for key, value in effects.items():
        if key in ('credits', 'xp', 'humanity', 'memory'):
            if int(value) >= 0:
                continue
        elif key in ('heat', 'premium'):
            if int(value) <= 0:
                continue
        elif key == 'rep':
            value = {name: amount for name, amount in value.items() if int(amount) < 0}
            if not value:
                continue
        elif key in ('program', 'implant', 'crew'):      # crew: they said what they think of it the first time
            continue
        kept[key] = value
    return kept


def pay_once(state, content, key, effects):
    """Applies the effects of a side-campaign's scene or job. One that has paid in an earlier try (you left, and began
    again) keeps its costs and its story and pays nothing (GEM-551). key '' is the main story: it cannot be left."""
    if key == '' or not effects:
        return apply_effects(state, content, effects)
    if key in state['PaidBefore']:
        kept = costs_only(effects)
        return apply_effects(state, content, kept) + (['(This paid you the first time. It does not pay twice.)'] if kept != effects else [])
    if key not in state['PaidNow']:
        state['PaidNow'] = list(state['PaidNow']) + [key]
    return apply_effects(state, content, effects)


def leave_module(state):
    """The board's `leave` command: the module is dropped whole (scenes, flags, counters, clocks), so it can be
    started again."""
    if state['Module'] == '':
        return ['You are not in a side-campaign.']
    left = str(state['Module'])
    mark = left + '-'
    state['Module'] = ''
    # what this try has paid, under a name of its own: everything else that begins with the mark is wiped below. The scenes
    # and jobs are read too, for a save from before 4.0.0-sh2.36, which has no PaidNow.
    paid = [str(s) for s in state['Scenes'] if str(s).startswith(mark)] + [str(f)[:-5] for f in state['Flags'] if str(f).startswith(mark) and str(f).endswith('-done')]
    state['PaidBefore'] = sorted(set(state['PaidBefore']) | set(paid) | {k for k in state['PaidNow'] if str(k).startswith(mark)})
    state['PaidNow'] = []
    for key in ('Scenes', 'Flags', 'OpenEncounters'):
        state[key] = [item for item in state[key] if not str(item).startswith(mark)]
    for key in ('Counters', 'Clocks'):
        state[key] = {name: value for name, value in state[key].items() if not name.startswith(mark)}
    if str(state['Pending']).startswith(mark):
        state['Pending'] = ''
    return ['You left %s. Nothing of it is kept; start %s begins it again.' % (left, left)]


def complete_module_if_done(state):
    """A module ends when it sets the flag <prefix>-done. Returns the line to print, or nothing."""
    if state['Module'] == '' or (state['Module'] + '-done') not in state['Flags']:
        return []
    done = str(state['Module'])
    state['ModulesDone'] = list(state['ModulesDone']) + [done]
    state['Module'] = ''
    state['PaidNow'] = []
    return ['Side-campaign finished: %s.' % done]


# ---------------------------------------------------------------- encounters

def resolve_encounter_ice(name, tier, module, ice_catalog):
    """'Barrier brute', a catalog name ('Clay Tile') or a module's own ICE name (from its [[ICE ...]] line) ->
    {'IceId', 'Name', 'Protocol'}: the catalog ICE that stands in, and the name and protocol to show instead."""
    text = str(name).strip()
    words = text.split()
    for ice in ice_catalog:
        if ice['Name'] == text:
            return {'IceId': str(ice['Id']), 'Name': '', 'Protocol': ''}
    kind, protocol, shown = '', '', ''
    if words and words[0] in ICE_TYPES:
        kind = words[0]
        if len(words) > 1:
            protocol = words[1].lower()
    else:
        shown = text
        for placeholder in module.get('Placeholders', []):
            if placeholder['Kind'] != 'ICE':
                continue
            fields = modules.split_list(str(placeholder['Text']), '|')
            if len(fields) < 3 or fields[1] != text:
                continue
            if fields[2] in ICE_TYPES:
                kind = fields[2]
            if len(fields) >= 4:
                protocol = fields[3].lower()
            if len(fields) >= 5 and re.match(r'^\s*[+-]?\d+\s*$', fields[4]):
                tier = int(fields[4])
        if kind == '':
            kind = 'Sentry'
    if protocol not in ('brute', 'logic', 'phantom'):
        protocol = ''
    best, best_gap = None, 99
    for ice in ice_catalog:
        if ice['Type'] != kind:
            continue
        gap = abs(int(ice['Tier']) - tier)
        if gap < best_gap:
            best, best_gap = ice, gap
    if best is None:
        return {'IceId': '', 'Name': '', 'Protocol': ''}
    return {'IceId': str(best['Id']), 'Name': shown, 'Protocol': protocol}


def encounter_job(module, encounter, shift, ice_catalog):
    """The board job for one encounter. No random draw: the same encounter is the same system every time. One node
    per ICE in the order written; the last one guards the objective."""
    tier = int(encounter['Tier']) if re.match(r'^\s*[+-]?\d+\s*$', str(encounter.get('Tier', ''))) else 1
    tier = max(1, min(4, tier + int(shift)))
    kind = str(encounter['Kind'])
    names = [str(n) for n in encounter.get('Ice', []) if str(n) != '']
    if kind == 'puzzle' and not names:
        names.append('Barrier logic')
    if kind == 'boss' and not any(n.startswith('Black') for n in names):
        names.append('Black')
    guard = ''
    if kind != 'chase' and names:
        guard = names.pop()
    nodes = [{'Id': 'n1', 'Kind': 'Gateway', 'IceId': '', 'Loot': 0, 'Objective': False, 'IceName': '', 'IceProtocol': ''}]
    links = []
    index = 1
    order = names + [guard]
    for position, name in enumerate(order):
        is_last = position == len(order) - 1
        if name == '' and not is_last:
            continue
        ice = resolve_encounter_ice(name, tier, module, ice_catalog) if name != '' else {'IceId': '', 'Name': '', 'Protocol': ''}
        index += 1
        nodes.append({'Id': 'n%d' % index, 'Kind': 'DataStore' if is_last else 'Junction', 'IceId': ice['IceId'], 'Loot': 0,
                      'Objective': is_last, 'IceName': ice['Name'], 'IceProtocol': ice['Protocol']})
        links.append({'A': 'n%d' % (index - 1), 'B': 'n%d' % index})
    final = any(('encounter-failed:' + str(encounter['Id'])) in str(scene['Trigger']) for scene in module['Scenes'])
    return {'Id': str(encounter['Id']), 'Name': str(module['Title'])[:34], 'Tier': tier, 'Payout': 0, 'Brief': str(encounter['Objective']),
            'Entry': 'n1', 'Nodes': nodes, 'Links': links, 'Encounter': str(encounter['Id']), 'Module': str(module['Prefix']),
            'EncounterKind': kind, 'Shift': int(shift), 'Jackless': 'jackless' in str(encounter.get('Note', '')),
            'TraceMax': 20 if kind == 'chase' else 0, 'Retry': not final, 'Traps': 'traps' in str(encounter.get('Note', ''))}


def open_encounter_jobs(state, content):
    """The open encounters of the active module, as board jobs."""
    module = modules.get_module(content, str(state['Module'])) if state['Module'] else None
    if module is None:
        return []
    jobs = []
    for entry in state['OpenEncounters']:
        parts = str(entry).split('|')
        shift = int(parts[1]) if len(parts) > 1 and re.match(r'^[+-]?\d+$', parts[1]) else 0
        for encounter in module['Encounters']:
            if encounter['Id'] == parts[0]:
                jobs.append(encounter_job(module, encounter, shift, content['Ice']))
    return jobs


def open_scene_encounter(state, scene):
    """A scene has been read or answered: its encounter, if it has one, goes on the board. A reuse opens the encounter
    again (its old result is forgotten) and the scene that carries it can play again."""
    encounter_id = str(scene.get('Encounter', '') or '')
    if encounter_id == '':
        return []
    shift = int(scene.get('EncounterShift', 0) or 0)
    if scene.get('EncounterReuse') is True:
        state['Flags'] = [f for f in state['Flags'] if f not in (encounter_id + '-done', encounter_id + '-failed')]
        state['Scenes'] = [s for s in state['Scenes'] if s != scene['Id']]
    state['OpenEncounters'] = [e for e in state['OpenEncounters'] if not str(e).startswith(encounter_id + '|')] + ['%s|%d' % (encounter_id, shift)]
    return ['[ On the board now: %s. ]' % encounter_id]


def complete_encounter(state, content, job, success):
    """Settles an encounter: the flag, the reward or fail effects, the board. Returns lines."""
    lines = []
    encounter_id = str(job['Encounter'])
    module = modules.get_module(content, str(job['Module']))
    encounter = next((e for e in module['Encounters'] if e['Id'] == encounter_id), None) if module else None
    state['OpenEncounters'] = [e for e in state['OpenEncounters'] if not str(e).startswith(encounter_id + '|')]
    state['Flags'] = [f for f in state['Flags'] if f not in (encounter_id + '-done', encounter_id + '-failed')]
    if success:
        state['Flags'] = state['Flags'] + [encounter_id + '-done']
        state['ModuleWins'] = int(state['ModuleWins']) + 1
        lines.append('DONE: %s' % job['Brief'])
        if encounter is not None:
            lines.extend(pay_once(state, content, encounter_id, encounter.get('Reward')))
    else:
        state['Flags'] = state['Flags'] + [encounter_id + '-failed']
        lines.append('FAILED: %s' % job['Brief'])
        if encounter is not None:
            lines.extend(apply_effects(state, content, encounter.get('Fail')))
        if job.get('Retry') is True:
            state['OpenEncounters'] = state['OpenEncounters'] + ['%s|%d' % (encounter_id, int(job['Shift']))]
            lines.append('It is still on the board.')
    lines.extend(complete_module_if_done(state))
    return lines


def talk_check(state, tier, extra=()):
    """The d20 talk check (owner 00:22): d20 + Negotiation (modified: chips count) + Presence + 2 with humanity 70 or
    more, -2 with heat 10 or more, + your life path and standing, + what you bring (extra), against DC 11 + 2 a tier
    above 1. Returns (parts, dc). Gandor's 2026-11-23 ruling, moved onto the d20 at the same odds."""
    from . import chrome, perks
    content = perks._content()
    rank = chrome.skill(state, content, 'negotiation') if content else journal.skill_rank(state, 'negotiation')
    parts = [(rank, 'Negotiation %d' % rank)]
    if content:
        parts.append((chrome.attr_mod(state, content, 'PRESENCE'), 'Presence'))
    if int(state['Humanity']) >= 70:
        parts.append((2, 'humanity %d' % int(state['Humanity'])))
    if int(state['Heat']) >= 10:
        parts.append((-2, 'heat %d' % int(state['Heat'])))
    if perks.value(state, 'TalkBonus'):
        parts.append((perks.value(state, 'TalkBonus') // 5, 'your life path and standing'))
    return [p for p in parts if int(p[0])] + [p for p in extra if int(p[0])], 11 + 2 * (int(tier) - 1)


def talk_chance(state, tier):
    """The talk check's chance in percent (for buttons and the briefing)."""
    from . import dice
    parts, dc = talk_check(state, tier)
    return dice.odds(parts, dc)


def talk_parts(state, tier):
    """Kept for old callers: (base 0, parts) of the d20 talk check."""
    parts, _ = talk_check(state, tier)
    return 0, parts


def clamp_note(base, parts, value):
    return '' if base + sum(int(a) for a, _ in parts) == int(value) else ' (kept inside its limits)'


def social_encounter(state, content, job, approach=''):
    """A social encounter is not a run: one roll, shown. Then a day passes."""
    from . import crew                       # roadmap phase 2, first step: how you play it (data/crew.json Talk)
    bonus, heat_on_fail, said = crew.talk_bonus(state, content, approach, job['Tier'])
    roll = rng.randint(1, 20)
    from . import dice
    parts, dc = talk_check(state, job['Tier'], [(int(bonus) // 5, 'your approach')])
    won = dice.passed(roll, parts, dc)
    lines = ['You go and talk. %s' % job['Brief']] + said + ['talks: d20 %d, %d against DC %d' % (roll, dice.total(roll, parts), dc)]
    lines += dice.check_lines('You talk (Negotiation)', roll, parts, dc)
    if not won and heat_on_fail:
        journal.add_heat(state, heat_on_fail, 'leaned on someone and it went wrong')
        lines.append('It goes wrong, and they remember your face. Heat +%d.' % heat_on_fail)
    lines.extend(world.use_skill(state, content, 'negotiation', 'talked: ' + str(job['Brief'])))
    lines.extend(complete_encounter(state, content, job, won))
    lines.extend(world.new_day(state, content))
    return lines
