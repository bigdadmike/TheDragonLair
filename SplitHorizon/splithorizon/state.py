"""The saved game: one dict, saved as JSON. Field names are the reference's (Handle, Credits, Deck ...), so the
content files and the specs read the same in both versions. Old PowerShell saves are NOT read (ruled).

new_state builds a runner; upgrade adds any field a save lacks; check says what is wrong; save and load.
The runner's numbers are CHANGED only through journal.py; this module builds and stores them.
"""
import copy
import json
import os
import re

from . import rng

SAVE_VERSION = 3
FACTIONS = ['aurelian', 'brightwater', 'halvorsen', 'corvid', 'tessellate', 'washline', 'commons', 'authority']


class StateError(Exception):
    pass


NOT_FILES = {'con', 'prn', 'aux', 'nul', 'settings'} | {kind + digit for kind in ('com', 'lpt') for digit in '0123456789'}


def file_name(handle):
    """A handle as a file's name: as it is, or with a dash after it where Windows or the game keeps the name for itself."""
    return handle + '-' if handle.lower() in NOT_FILES else handle


def _defaults():
    return {
        'Level': 1, 'Xp': 0, 'Heat': 0, 'Humanity': 100, 'Insurance': 'none', 'Premium': 0, 'Debt': 0,
        'Act': 1, 'Runs': 0, 'Wins': 0, 'Flatlines': 0, 'LastFlatlineDay': 0, 'CleanRuns': 0,
        'Unlocked': ['sys-pawn', 'sys-freight'], 'Scenes': [], 'Events': [], 'Achievements': [], 'Implants': [],
        'Rep': {'Street': 0, 'Reliability': 0, 'Notoriety': 0},
        'Standing': {name: 0 for name in FACTIONS},
        'Market': {'AUR': 120, 'BWA': 88, 'HKF': 240, 'CRV': 64, 'TSL': 150},
        'Holdings': {'AUR': 0, 'BWA': 0, 'HKF': 0, 'CRV': 0, 'TSL': 0},
        'Rivals': [], 'Feed': [], 'WorldLog': [], 'WorldSeq': 0, 'Pending': '', 'PendingEvent': '',
        'Companion': True, 'Rush': False, 'EventDay': -1, 'Classic': False,
        'Module': '', 'ModuleDay': 0, 'ModulesDone': [], 'ModuleWins': 0, 'OpenEncounters': [],
        'PaidNow': [], 'PaidBefore': [],                 # side-campaign scenes and jobs that have paid: in this try, in one you left
        'Counters': {}, 'Clocks': {},
        'Skills': {}, 'SkillPoints': 0, 'SkillUsed': {}, 'Journal': [],
        'Crew': {'Roster': [], 'Seated': [], 'Members': {}, 'Burned': []}, 'Items': [], 'Tuned': {}, 'Rumours': [],
    }


def _deck_defaults():
    return {'Chassis': 'street', 'BaseMemory': 4, 'BaseIntegrity': 5, 'BaseTrace': 0, 'BaseCooling': 0,
            'MemoryMax': 4, 'Integrity': 5, 'TraceBonus': 0, 'Cooling': 0, 'Parts': [], 'Broken': [],
            'Owned': [], 'Loaded': []}


STARTERS = ('brk-1', 'stl-1', 'scn-1')                     # every runner's own three: free, never sold, never taken


def new_state(handle, seed, start_skills=None):
    """A new runner. start_skills: {skill id: rank} the runner begins with (data/skills.json, _start)."""
    trimmed = str(handle).strip()
    if not (1 <= len(trimmed) <= 20) or not re.match(r'^[A-Za-z0-9_-]+$', trimmed):
        raise StateError('Handle is not valid')
    state = {
        'SaveVersion': SAVE_VERSION, 'Handle': trimmed, 'Credits': 400, 'Day': 1,
        'Rng': {'Seed': int(seed), 'Draws': 0},
        'Deck': {'Owned': list(STARTERS), 'Loaded': ['brk-1', 'scn-1']},
        'Flags': [],
        'Skills': {str(k): int(v) for k, v in (start_skills or {}).items() if int(v) > 0},
    }
    return upgrade(state)


def upgrade(state):
    """Adds every field the state lacks. Safe to call on any state; changes nothing that is there."""
    for key, value in _defaults().items():
        if key not in state:
            state[key] = value
    for key, value in _deck_defaults().items():
        if key not in state['Deck']:
            state['Deck'][key] = value
    for name in FACTIONS:
        state['Standing'].setdefault(name, 0)
    state['SaveVersion'] = SAVE_VERSION
    return state


def check(state):
    """What is wrong with a state, one line each. Empty = good."""
    if not isinstance(state, dict):
        return ['state: is not a saved game']
    problems = ['state: missing %s' % name for name in ('SaveVersion', 'Handle', 'Credits', 'Day', 'Rng', 'Deck', 'Flags') if name not in state]
    if problems:
        return problems
    if state['SaveVersion'] != SAVE_VERSION:
        problems.append('state: unsupported SaveVersion %s' % state['SaveVersion'])
    if not isinstance(state['Credits'], int) or state['Credits'] < 0:
        problems.append('state: Credits is negative')
    deck = state['Deck'] if isinstance(state['Deck'], dict) else {}
    owned = list(deck.get('Owned', []))
    for program in deck.get('Loaded', []):
        if program not in owned:
            problems.append('deck: loaded program not owned: %s' % program)
    return problems


def save(state, path):
    """Writes the state as JSON: to a temp file first, then in place of the old one. The save carries the place
    in the random stream (Rng: Seed, Draws), so a loaded game goes on with the same dice. Refused while a side
    stream is in front (inside a world day), and if the stream in memory is another game's."""
    problems = check(state)
    if problems:
        raise StateError('State is not valid: %s' % problems[0])
    if not rng.started():
        raise StateError('Cannot save: the random stream was never started')
    if rng.is_pushed():
        raise StateError('Cannot save while a side stream is in front')
    place = rng.state()
    if int(place['Seed']) != int(state['Rng']['Seed']):
        raise StateError('Cannot save: the random stream in memory is not this game\'s (seed %d, the game has %d)' % (place['Seed'], state['Rng']['Seed']))
    state['Rng'] = {'Seed': int(place['Seed']), 'Draws': int(place['Draws'])}
    temp = str(path) + '.tmp'
    with open(temp, 'w', encoding='utf-8', newline='\n') as handle:
        json.dump(state, handle, indent=1)
    os.replace(temp, path)


def load(path):
    """Reads a save and puts the random stream back where the save left it."""
    if not os.path.isfile(path):
        raise StateError('Save file not found: %s' % path)
    try:
        with open(path, 'r', encoding='utf-8-sig') as handle:
            state = json.load(handle)
    except ValueError:
        raise StateError('Save file is not valid JSON: %s' % path)
    problems = check(state)
    if problems:
        raise StateError('Save file is not valid: %s' % problems[0])
    rng.init(int(state['Rng']['Seed']), int(state['Rng'].get('Draws', 0)))
    upgrade(state)
    owned = state['Deck']['Owned']                        # GEM-552: a starter program lost before 4.0.0-sh2.36 comes back
    state['Deck']['Owned'] = [p for p in STARTERS if p not in owned] + list(owned)
    return state


def clone(state):
    return copy.deepcopy(state)
