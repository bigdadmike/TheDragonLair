"""The content: every file under data/. Content is data, never code; this module loads and checks it.

load_content(folder) returns one dict (Programs, Ice, Systems, Parts, Implants, Factions, Rivals, Story, Events,
Achievements, Feed, Synergy, Ranks, Skills, SkillUse, SkillStart) and hands the rank ladder and the skill list
to the modules that own those rules.
"""
import json
import os

from . import factions, journal

ARRAY_FILES = {'Programs': 'programs', 'Ice': 'ice', 'Systems': 'systems', 'Parts': 'parts', 'Implants': 'implants',
               'Factions': 'factions', 'Rivals': 'rivals', 'Story': 'story', 'Events': 'events',
               'Achievements': 'achievements', 'Ranks': 'ranks'}


class ContentError(Exception):
    pass


def read_json(path):
    if not os.path.isfile(path):
        raise ContentError('Content file not found: %s' % path)
    with open(path, 'r', encoding='utf-8-sig') as handle:
        text = handle.read()
    if not text.strip():
        raise ContentError('Content file is not valid JSON: %s' % path)
    try:
        return json.loads(text)
    except ValueError:
        raise ContentError('Content file is not valid JSON: %s' % path)


def load_records(path):
    """The records of a JSON array file (a single object counts as one record). Nulls are dropped."""
    data = read_json(path)
    if not isinstance(data, list):
        data = [data]
    return [record for record in data if record is not None]


def missing_fields(record, required):
    """Names of required fields that are absent, null or an empty string. 0 and False count as present."""
    missing = []
    for name in required:
        value = record.get(name) if isinstance(record, dict) else None
        if value is None or (isinstance(value, str) and value == ''):
            missing.append(name)
    return missing


def check_set(records, required, set_name):
    """One problem line per problem, nothing when the set is clean. Never raises on bad data."""
    fields = ['Id'] + [name for name in required if name != 'Id']
    problems = []
    seen = {}
    order = []
    for index, record in enumerate(records or []):
        id_text = '?'
        if isinstance(record, dict) and record.get('Id') not in (None, ''):
            id_text = str(record['Id'])
        for name in missing_fields(record, fields):
            problems.append('%s[%d] %s: missing %s' % (set_name, index, id_text, name))
        if id_text != '?':
            key = id_text.lower()
            if key in seen:
                seen[key][1] += 1
            else:
                seen[key] = [id_text, 1]
                order.append(key)
    for key in order:
        if seen[key][1] > 1:
            problems.append('%s: duplicate Id %s' % (set_name, seen[key][0]))
    return problems


def load_content(folder):
    content = {}
    for key, name in ARRAY_FILES.items():
        content[key] = load_records(os.path.join(folder, name + '.json'))
    content['Feed'] = read_json(os.path.join(folder, 'feed.json'))
    content['Synergy'] = read_json(os.path.join(folder, 'synergy.json'))
    skills = read_json(os.path.join(folder, 'skills.json'))
    content['Skills'] = list(skills.get('Skills', []))
    content['SkillUse'] = {k: v for k, v in skills.get('_use', {}).items() if not k.startswith('_')}
    content['SkillStart'] = {k: v for k, v in skills.get('_start', {}).items() if not k.startswith('_')}
    content['Modules'] = []          # filled by the module reader (step 2)
    background_path = os.path.join(folder, 'backgrounds.json')
    content['Backgrounds'] = read_json(background_path) if os.path.isfile(background_path) else {}     # Wasteland pass 2
    files_path = os.path.join(folder, 'files.json')
    content['Files'] = read_json(files_path) if os.path.isfile(files_path) else {}     # things to read in the systems
    economy_path = os.path.join(folder, 'economy.json')
    content['Economy'] = read_json(economy_path) if os.path.isfile(economy_path) else {}     # the economy pass
    for section in ('Homes', 'Life'):                    # keyed tables: their _about is a note, not a row
        if isinstance(content['Economy'].get(section), dict):
            content['Economy'][section] = {k: v for k, v in content['Economy'][section].items() if not k.startswith('_')}
    content['Events'] = [e for e in content['Events'] if not e.get('Fate')] + [dict(c, Weight=0, Fate=True) for c in content['Economy'].get('Fate', [])]
    npc_path = os.path.join(folder, 'npcs.json')
    content['Npcs'] = (read_json(npc_path) if os.path.isfile(npc_path) else {}).get('Npcs', [])     # every fixture NPC's voice
    content['Help'] = read_help(os.path.join(folder, 'help'))     # Scribe's help topics: help <topic>
    crew_path = os.path.join(folder, 'crew.json')
    content['Crew'] = read_json(crew_path) if os.path.isfile(crew_path) else {}     # roadmap phase 1
    factions.set_rules(content['Factions'], content['Ranks'])
    journal.set_skill_catalog(content['Skills'])
    return content


def check_content(content):
    """The checks the launcher runs before a game starts. Empty = good."""
    problems = []
    problems += check_set(content['Programs'], ['Id', 'Name', 'Category', 'Strength', 'MemoryCost', 'Ticks', 'Cooldown', 'Noise', 'Price'], 'programs')
    problems += check_set(content['Ice'], ['Id', 'Name', 'Type', 'Strength', 'Damage'], 'ice')
    problems += check_set(content['Factions'], ['Id', 'Name', 'Kind', 'Rival'], 'factions')
    problems += check_set(content['Skills'], ['Id', 'Name', 'Family', 'Attribute', 'Changes'], 'skills')
    ids = {f['Id'] for f in content['Factions'] if isinstance(f, dict) and 'Id' in f}
    for faction in content['Factions']:
        rival = faction.get('Rival', '')
        if rival and rival not in ids:
            problems.append('factions: %s names a rival that is not a faction: %s' % (faction.get('Id'), rival))
    names = [r.get('Name') for r in content['Ranks']]
    if len(content['Ranks']) != 8:
        problems.append('ranks: there must be eight, found %d' % len(content['Ranks']))
    for value in range(-100, 101):
        if sum(1 for r in content['Ranks'] if r['From'] <= value <= r['To']) != 1:
            problems.append('ranks: standing %d does not have exactly one rank (%s)' % (value, ', '.join(str(n) for n in names)))
            break
    for skill in content['SkillStart']:
        if skill not in {s['Id'] for s in content['Skills']}:
            problems.append('skills: _start names a skill that is not on the list: %s' % skill)
    return problems


def read_help(folder):
    """Scribe's help topics (data/help/NN_topic.md): topic -> {'Title', 'Lines'}, in file order. Markdown is kept
    plain: the '# ' title line becomes the title, blank lines stay as paragraph breaks."""
    out = {}
    if not os.path.isdir(folder):
        return out
    for name in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(name)
        if ext.lower() != '.md' or '_' not in stem:
            continue
        topic = stem.split('_', 1)[1].lower()
        with open(os.path.join(folder, name), encoding='utf-8') as handle:
            lines = [l.rstrip() for l in handle.read().splitlines()]
        title = topic
        if lines and lines[0].startswith('# '):
            title, lines = lines[0][2:].strip(), lines[1:]
        while lines and not lines[0]:
            lines = lines[1:]
        out[topic] = {'Title': title, 'Lines': [l.replace('**', '') for l in lines]}
    return out
