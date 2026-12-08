"""Side-campaign modules and side quests: the MODULE.md reader and the checker.

The contract is Fun\\SplitHorizon-Modules\\MODULE-CONTRACT.md, with the rulings since: scene ids
<prefix>-c<chapter>-<name>; "or" in a trigger ("a and b or c" reads (a and b) or c); flag:<scene id>-seen;
feed "..." as an effect; a line that begins [if <trigger>] (2e); Entry: <cond> with rank:<faction-id>>=<Rank>;
a side-quest file is several small modules under '## <prefix> - <title>' headings; four choices at most.

read_module(lines) reads; it does not judge. check_module(module) says what is wrong: 'ERROR ...' stops the
module from loading, 'NOTE ...' does not. The converted form is data/modules/<prefix>.json.
Ported from the PowerShell reference (SH.Story.ps1, 2.2.0-c2a); on the authors' files it gives the same lines.
"""
import json
import os
import re

EFFECT_NUMBERS = ('credits', 'creditspct', 'heat', 'humanity', 'xp')
LATER_WORDS = ('passenger', 'rival-kill', 'rival-recruit', 'market', 'deck', 'item')
TRIGGER_WORDS = ('rank', 'flag', 'notflag', 'encounter-done', 'encounter-failed', 'wins', 'counter', 'clock', 'day', 'act', 'rival-dead', 'rival-alive',
                 'did')     # did:<verb>: the runner has used that part of the game (the tutorial module, owner 00:55)
ENCOUNTER_KINDS = ('run', 'boss', 'chase', 'puzzle', 'social')
RANK_WORDS = 'Burned|Hunted|Distrusted|Unknown|Known|Trusted|Connected|Made'
_I = re.IGNORECASE
_WHOLE = re.compile(r'^\s*[+-]?\d+\s*$')
_AND_OR = re.compile(r'\s+(?:and|or)\s+', _I)


def _number(text):
    return int(text) if _WHOLE.match(text) else None


def split_list(text, separator):
    """Splits on a separator that is outside double quotes. Parts are trimmed; empty parts are dropped."""
    parts, current, in_quote = [], [], False
    for char in text:
        if char == '"':
            in_quote = not in_quote
        if char == separator and not in_quote:
            parts.append(''.join(current).strip())
            current = []
            continue
        current.append(char)
    parts.append(''.join(current).strip())
    return [part for part in parts if part != '']


def companion_voice(line):
    """K3: a module writes the companion as SYSOP>; the game shows sYn3rgy>. The words stay."""
    if line.startswith('SYSOP> '):
        return 'sYn3rgy> ' + line[7:]
    match = re.match(r'^(\[if [^\]]+\]\s*)SYSOP> (.*)$', line)
    if match:
        return match.group(1) + 'sYn3rgy> ' + match.group(2)
    return line


def read_effects(text):
    """'credits +400, flag wf-kept, rep commons +1, companion "NAME> text"' -> (effects dict, problems)."""
    problems, effects = [], {}
    flags, unflags, later, feed = [], [], [], []
    rep, counters, clocks = {}, {}, {}
    for item in split_list(text, ','):
        words = item.split()
        word = words[0].lower()
        if word in EFFECT_NUMBERS:
            number = _number(words[1]) if len(words) == 2 else None
            if number is None:
                problems.append('effect "%s": needs one whole number' % item)
            else:
                effects[word] = number
        elif word in ('rep', 'counter', 'clock'):
            number = _number(words[2]) if len(words) == 3 else None
            if number is None:
                problems.append('effect "%s": needs a name and a whole number' % item)
            else:
                {'rep': rep, 'counter': counters, 'clock': clocks}[word][words[1]] = number
        elif word in ('flag', 'unflag'):
            if len(words) == 2:
                (flags if word == 'flag' else unflags).append(words[1])
            else:
                problems.append('effect "%s": needs one name' % item)
        elif word in ('companion', 'feed'):
            said = item[len(word):].strip()
            if len(said) >= 2 and said.startswith('"') and said.endswith('"'):
                if word == 'companion':
                    effects['companion'] = companion_voice(said[1:-1])
                else:
                    feed.append(said[1:-1])
            else:
                problems.append('effect "%s": the line needs double quotes' % item)
        elif word in ('program', 'implant'):
            if len(words) == 2:
                effects[word] = words[1]
            else:
                problems.append('effect "%s": needs one id' % item)
        elif word in LATER_WORDS:
            later.append(item)
        else:
            problems.append('effect "%s": not an effect the contract lists' % item)
    for key, value in (('rep', rep), ('counters', counters), ('clocks', clocks), ('flags', flags), ('unflags', unflags), ('feed', feed), ('later', later)):
        if value:
            effects[key] = value
    return effects, problems


def _read_entry(raw):
    """The Entry line -> (raw text, readable condition or '')."""
    raw = raw.strip()
    tick = re.match(r'^`([^`]+)`', raw)
    raw = tick.group(1) if tick else re.split(r'\s+\(|\.(?:\s|$)', raw)[0].strip()
    attempt = re.sub(r'act\s*>=\s*(\d+)', r'act:\1', raw, flags=_I).strip()
    readable = attempt != ''
    for atom in _AND_OR.split(attempt):
        if not (re.match(r'^(act|wins|flatlines):\d+$', atom) or re.match(r'^(flag|notflag):[a-z0-9:-]+$', atom)
                or re.match(r'^rank:[a-z]+>=(%s)$' % RANK_WORDS, atom)):
            readable = False
    return raw, (attempt if readable else '')


def read_module(lines):
    """Reads the lines of a MODULE.md into a module dict: Prefix, Title, MinAct, Entry, EntryRaw, Scenes, Encounters,
    Placeholders, Passenger, Problems (lines the reader could not place)."""
    problems, scenes, encounters, placeholders, passenger = [], [], [], [], []
    entry = entry_raw = title = ''
    min_act, chapter, scene, part = 2, 0, None, ''
    for number, raw in enumerate(lines, 1):
        line = str(raw).rstrip()
        if line.strip() == '' or re.match(r'^-{3,}$', line.strip()):
            continue
        listed = re.match(r'^- (\[\[.*)$', line)
        if listed:
            line = listed.group(1)
        heading = re.match(r'^# (.+)$', line)
        if heading:
            if title == '':
                title = re.split(r' - MODULE\.md', heading.group(1), flags=_I)[0].strip()
            continue
        if line.startswith('## '):
            scene, part = None, ''
            chap = re.match(r'^## Chapter (\d+)', line, _I)
            if chap:
                chapter = int(chap.group(1))
            elif re.match(r'^## Passenger lines', line, _I):
                part = 'passenger'
            else:
                part = 'notes'
            continue
        head = re.match(r'^### (\S+)\s*(.*)$', line)
        if head:
            scene = {'Id': head.group(1), 'Act': 0, 'Module': '', 'Title': head.group(2).strip(), 'Chapter': chapter, 'Trigger': '',
                     'Text': [], 'Choices': [], 'Next': '', 'Encounter': '', 'EncounterReuse': False, 'EncounterShift': 0, 'Once': True, 'Line': number}
            scenes.append(scene)
            part = 'scene'
            continue
        if line.lstrip().startswith('[['):
            body = line.strip()
            if not body.endswith(']]'):
                problems.append('line %d: a placeholder must open and close on one line' % number)
                continue
            body = body[2:-2].strip()
            kind = body.split()[0] if body.split() else ''
            if kind.upper() != 'ENCOUNTER':
                placeholders.append({'Kind': kind, 'Text': body[len(kind):].strip(), 'Line': number})
                continue
            encounter = {'Id': '', 'Reuse': '', 'Kind': '', 'Tier': '', 'Ice': [], 'Objective': '', 'Fail': None, 'Reward': None, 'Note': '', 'Scene': '', 'Line': number}
            for field in split_list(body[9:], '|'):
                bare_tier = re.match(r'^tier\s+([+-]?\d+)$', field, _I)
                if bare_tier:
                    encounter['Tier'] = bare_tier.group(1)
                    continue
                colon = field.find(':')
                if colon < 1:
                    problems.append('line %d: encounter field "%s" has no name' % (number, field))
                    continue
                name, value = field[:colon].strip().lower(), field[colon + 1:].strip()
                if name == 'id':
                    encounter['Id'] = value
                elif name == 'reuse':
                    encounter['Reuse'] = value
                elif name == 'kind':
                    encounter['Kind'] = value.lower()
                elif name == 'tier':
                    encounter['Tier'] = value
                elif name == 'ice':
                    encounter['Ice'] = split_list(value, ',')
                elif name == 'objective':
                    encounter['Objective'] = value
                elif name == 'note':
                    encounter['Note'] = value
                elif name in ('fail', 'reward'):
                    effects, found = read_effects(value)
                    problems.extend('line %d: %s' % (number, problem) for problem in found)
                    encounter['Fail' if name == 'fail' else 'Reward'] = effects
                else:
                    problems.append('line %d: encounter field "%s" is not in the contract' % (number, name))
            if scene is not None:
                encounter['Scene'] = scene['Id']
                if scene['Encounter'] == '':
                    scene['Encounter'] = encounter['Id'] if encounter['Id'] != '' else encounter['Reuse']
                    if encounter['Id'] == '':
                        scene['EncounterReuse'] = True
                        moved = _number(str(encounter['Tier']))
                        if moved is not None:
                            scene['EncounterShift'] = moved
            encounters.append(encounter)
            continue
        if part == 'passenger':
            said = re.match(r'^- (.+)$', line)
            if said:
                passenger.append(companion_voice(said.group(1)))
            continue
        if scene is None:
            if not scenes:
                act = re.search(r'act\s*>=\s*(\d+)', line, _I)
                if act:
                    min_act = int(act.group(1))
                found = re.search(r'Entry:\s*(.+)$', line, _I)
                if found and entry_raw == '':
                    entry_raw, entry = _read_entry(found.group(1))
            continue
        trigger = re.match(r'^Trigger:\s*(.*)$', line, _I)
        if trigger:
            scene['Trigger'] = trigger.group(1).strip()
            continue
        following = re.match(r'^Next:\s*(\S+)\s*$', line, _I)
        if following:
            scene['Next'] = following.group(1)
            continue
        if line.lower() == 'text:':
            part = 'text'
            continue
        if line.lower() == 'choices:':
            part = 'choices'
            continue
        said = re.match(r'^- (.*)$', line)
        if part == 'text' and said:
            scene['Text'].append(companion_voice(said.group(1)))
            continue
        choice = re.match(r'^\d+\.\s+(.*)$', line)
        if part == 'choices' and choice:
            rest, effect_text, next_id = choice.group(1), '', ''
            cut = re.search(r'\s+Effects:\s*', rest, _I)
            if cut:
                effect_text, rest = rest[cut.end():], rest[:cut.start()]
            arrow = re.search(r'\s*->\s*(\S+)\s*$', rest)
            if arrow:
                next_id, rest = arrow.group(1), rest[:arrow.start()]
            effects, found = read_effects(effect_text)
            problems.extend('line %d: %s' % (number, problem) for problem in found)
            scene['Choices'].append({'Text': rest.strip(), 'Next': next_id, 'Effects': effects})
            continue
        problems.append('line %d: not a line of the scene shape: %s' % (number, line[:60] + '...' if len(line) > 60 else line))
    prefix = ''
    if scenes:
        lead = re.match(r'^([a-z]+)-', scenes[0]['Id'], _I)
        if lead:
            prefix = lead.group(1)
    for item in scenes:
        item['Module'] = prefix
    return {'Prefix': prefix, 'Title': title, 'MinAct': min_act, 'Entry': entry, 'EntryRaw': entry_raw, 'Quest': False, 'Scenes': scenes,
            'Encounters': encounters, 'Placeholders': placeholders, 'Passenger': passenger, 'Problems': problems}


def split_file(lines):
    """A side-quest file holds several small modules, each under '## <prefix> - <title>'. Returns a list of
    (lines, is_quest): the quest's gate first (its own Entry: line, else the act from the heading, else act 1), then
    the file's shared lines, then its own. A file without such headings comes back whole, is_quest False."""
    shared, parts, current = [], [], None
    for raw in lines:
        line = str(raw)
        head = re.match(r'^## ([a-z]{2,4}) - (.+?)(\s{2,}[\(\[].*)?\s*$', line)
        if head:
            act = re.search(r'act\s*>=\s*(\d+)', line, _I)
            current = ['# ' + head.group(2).strip(), 'Entry: act>=%s' % (act.group(1) if act else '1')] + shared
            parts.append(current)
            continue
        if current is None:
            if not re.match(r'^# ', line) and not re.search(r'act\s*>=', line, _I):
                shared.append(line)
        else:
            current.append(line)
    if not parts:
        return [(list(lines), False)]
    for part in parts:
        # An Entry: line the author wrote under the heading is the quest's gate; it goes first and the act line
        # made from the heading is dropped. (The first Entry line of a module is the one that is read.)
        own = [index for index, line in enumerate(part) if index >= 2 + len(shared) and re.match(r'^Entry:', line, _I)]
        if own:
            part[1] = part.pop(own[0])
    return [(part, True) for part in parts]


def _effect_list(effects, name):
    return list(effects.get(name, [])) if effects else []


def check_module(module, game_scene_ids=()):
    """What is wrong with a module, one line each. Empty = clean."""
    out = []
    prefix = module['Prefix']
    out.extend('ERROR %s' % problem for problem in module['Problems'])
    if module.get('EntryRaw', '') != '' and module.get('Entry', '') == '':
        out.append('NOTE the Entry line "%s" is not in the grammar (act>=N, flag:x, rank:<faction>>=<Rank>, joined by and/or); act>=%d is used' % (module['EntryRaw'], module['MinAct']))
    if not re.match(r'^[a-z]{2,4}$', prefix, _I):
        out.append('ERROR prefix "%s": 2 to 4 lowercase letters, taken from the first scene id' % prefix)
        return out
    scene_ids, encounter_ids, set_flags, targets, starts = set(), set(), set(), {}, 0
    for encounter in module['Encounters']:
        eid = encounter['Id']
        if eid == '':
            if encounter['Reuse'] == '':
                out.append('ERROR line %d: an encounter needs id: or reuse:' % encounter['Line'])
            continue
        if not re.match('^' + re.escape(prefix) + r'-e\d+[a-z]?$', eid, _I):
            out.append('ERROR encounter %s: the id must be %s-e<nn>' % (eid, prefix))
        if eid in encounter_ids:
            out.append('ERROR encounter %s: the id is used twice' % eid)
        encounter_ids.add(eid)
        set_flags.update((eid + '-done', eid + '-failed'))
        if encounter['Kind'] not in ENCOUNTER_KINDS:
            out.append('ERROR encounter %s: kind "%s" is not run, boss, chase, puzzle or social' % (eid, encounter['Kind']))
        for effects in (encounter['Reward'], encounter['Fail']):
            for flag in _effect_list(effects, 'flags'):
                set_flags.add(flag)
                if not flag.lower().startswith(prefix.lower() + '-'):
                    out.append('ERROR encounter %s: flag %s is set without the prefix' % (eid, flag))
            for later in _effect_list(effects, 'later'):
                out.append('NOTE encounter %s: effect "%s" is read but the engine does not apply it yet' % (eid, later))
    for encounter in module['Encounters']:
        if encounter['Reuse'] != '' and encounter['Reuse'] not in encounter_ids:
            out.append('ERROR line %d: reuse of %s, which is not an encounter of this module' % (encounter['Line'], encounter['Reuse']))
    for scene in module['Scenes']:
        sid = scene['Id']
        if not re.match('^' + re.escape(prefix) + r'-c\d+-[a-z0-9-]+$', sid, _I):
            out.append('ERROR scene %s: the id must be %s-c<chapter>-<name>, lowercase' % (sid, prefix))
        if sid in scene_ids:
            out.append('ERROR scene %s: the id is used twice' % sid)
        if sid in game_scene_ids:
            out.append('ERROR scene %s: the main game has a scene of that id' % sid)
        scene_ids.add(sid)
        for choice in scene['Choices']:
            for flag in _effect_list(choice['Effects'], 'flags'):
                set_flags.add(flag)
                if not flag.lower().startswith(prefix.lower() + '-'):
                    out.append('ERROR scene %s: flag %s is set without the prefix' % (sid, flag))
            for later in _effect_list(choice['Effects'], 'later'):
                out.append('NOTE scene %s: effect "%s" is read but the engine does not apply it yet' % (sid, later))
            if choice['Next'] != '':
                targets[choice['Next']] = sid
            if choice['Text'] == '':
                out.append('ERROR scene %s: a choice has no text' % sid)
        if scene['Next'] != '':
            targets[scene['Next']] = sid
    for target, source in targets.items():
        if target not in scene_ids:
            out.append('ERROR scene %s: -> %s is not a scene of this module' % (source, target))
    for scene in module['Scenes']:
        sid, count = scene['Id'], len(scene['Choices'])
        if count > 4:
            out.append('ERROR scene %s: %d choices; the window has four buttons' % (sid, count))
        if not scene['Text']:
            out.append('ERROR scene %s: no text' % sid)
        if count > 0 and scene['Next'] != '':
            out.append('ERROR scene %s: has choices and a Next line; one or the other' % sid)
        if count > 0 and scene['Encounter'] != '':
            out.append('NOTE scene %s: has choices and an encounter; the encounter starts after the choice' % sid)
        if scene['Trigger'] == '' and sid not in targets:
            out.append('ERROR scene %s: no trigger and no scene points at it, so it can never play' % sid)
        if scene['Trigger'].lower() == 'start':
            starts += 1
        trigger = scene['Trigger']
        if re.search(r'\s+and\s+', trigger, _I) and re.search(r'\s+or\s+', trigger, _I):
            out.append('NOTE scene %s: "and" binds before "or" in a trigger' % sid)
        for atom in [a for a in _AND_OR.split(trigger) if a != '']:
            if atom.lower() == 'start':
                continue
            colon = atom.find(':')
            word, value = (atom[:colon], atom[colon + 1:]) if colon > 0 else (atom, '')
            if word.lower() not in TRIGGER_WORDS:
                out.append('ERROR scene %s: trigger "%s" is not in the contract' % (sid, atom))
                continue
            word = word.lower()
            if word in ('flag', 'notflag') and value.lower().startswith(prefix.lower() + '-') and value not in set_flags \
                    and not (value.endswith('-seen') and value[:-5] in scene_ids):
                out.append('ERROR scene %s: reads flag %s, which nothing in the module sets' % (sid, value))
            if word in ('encounter-done', 'encounter-failed') and value not in encounter_ids:
                out.append('ERROR scene %s: waits for encounter %s, which the module does not have' % (sid, value))
            if word == 'counter' and not re.match(r'^[a-z0-9-]+>=\d+$', value, _I):
                out.append('ERROR scene %s: write the counter trigger as counter:<name>>=<n>' % sid)
            if word == 'day' and not re.match(r'^\+\d+$', value):
                out.append('ERROR scene %s: write the day trigger as day:+<n>' % sid)
            if word == 'clock' and not re.match(r'^[a-z0-9-]+:expired$', value, _I):
                out.append('ERROR scene %s: write the clock trigger as clock:<name>:expired' % sid)
            if word == 'rank' and not re.match(r'^[a-z]+>=(%s)$' % RANK_WORDS, value):
                out.append('ERROR scene %s: write the rank trigger as rank:<faction-id>>=<Rank>, the rank one of the eight words' % sid)
            if word in ('wins', 'act') and not re.match(r'^\d+$', value):
                out.append('ERROR scene %s: trigger "%s" needs a whole number' % (sid, atom))
        for text in scene['Text']:
            condition = re.match(r'^\[if ([^\]]+)\]', text, _I)
            if condition:
                for atom in _AND_OR.split(condition.group(1)):
                    if atom.lower() != 'start' and atom.split(':')[0].lower() not in TRIGGER_WORDS:
                        out.append('ERROR scene %s: line condition "%s" is not in the trigger grammar' % (sid, atom))
            if len(re.sub(r'^\[if [^\]]+\]\s*', '', text, flags=_I)) > 120:
                out.append('NOTE scene %s: a line of %d characters (the contract asks for under 120)' % (sid, len(text)))
            if re.search(r'[^\x20-\x7E]', text):
                out.append('ERROR scene %s: a character outside plain ASCII in "%s"' % (sid, text[:30]))
    if starts != 1:
        out.append('ERROR the module has %d scenes with "Trigger: start"; it needs exactly one' % starts)
    return out


def errors(problems):
    return [line for line in problems if line.startswith('ERROR')]


def read_file(path):
    """Every module of a MODULE.md or a side-quest file: a list of module dicts (Quest set on quests)."""
    with open(path, 'r', encoding='utf-8-sig') as handle:
        lines = handle.read().splitlines()
    result = []
    for part, is_quest in split_file(lines):
        module = read_module(part)
        module['Quest'] = is_quest
        result.append(module)
    return result


def summary(module, problems):
    wrong = len(errors(problems))
    return '%s  "%s"  %d scenes, %d encounters  -  %d ERROR, %d NOTE' % (module['Prefix'], module['Title'], len(module['Scenes']), len(module['Encounters']), wrong, len(problems) - wrong)


def add_to_content(content, module):
    """Puts a module into content['Modules'] when it has no ERROR. Returns the problem lines (empty = loaded clean)."""
    game_ids = {scene['Id'] for scene in content.get('Story', [])}
    problems = check_module(module, game_ids)
    if any(loaded['Prefix'] == module['Prefix'] for loaded in content['Modules']):
        problems.append('ERROR prefix "%s" is already loaded' % module['Prefix'])
    if not errors(problems):
        content['Modules'].append(module)
    return problems


def load_folder(content, folder):
    """Loads every data/modules/<prefix>.json, in name order. A file with an ERROR is left out; its lines come back
    with the file name in front."""
    out = []
    if not os.path.isdir(folder):
        return out
    for name in sorted(os.listdir(folder)):
        if not name.endswith('.json'):
            continue
        with open(os.path.join(folder, name), 'r', encoding='utf-8-sig') as handle:
            module = json.load(handle)
        out.extend('%s: %s' % (name, line) for line in add_to_content(content, module))
    return out


def get_module(content, prefix):
    for module in content.get('Modules', []):
        if module['Prefix'] == prefix:
            return module
    return None
