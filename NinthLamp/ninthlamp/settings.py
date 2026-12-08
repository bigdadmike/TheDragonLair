"""settings.py - every player setting in one place, with its default (carried over from Ashfall 1.9.14, owner 2026-12-01 10:45: "all standard
game settings should be here"). No Tk here, so the tests can read it. ui.py shows them in Settings > All settings.

Owner 10:45: the read-along (the reader) is offered when a new character starts, OFF by default, and can be changed here.
Owner 10:35: sound can be turned off; the ambience starts with the game at 60% of the system volume. There is no music.
"""
import json
import os

VERSION = 1          # bump when a default has to change for players who already have a settings file

DEFAULTS = {
    # game
    'Difficulty': 'normal', 'Tutor': True, 'Dice': True, 'Autosave': True,
    # display
    'TextSize': 12, 'FullScreen': False, 'TypeOut': True, 'Pictures': True,
    # sound
    'Sound': True, 'Effects': True, 'Ambience': 60,
    # reader (read-along)
    'Reader': False, 'AskReader': True, 'ReadChoices': True, 'ReadRolls': False, 'Voice': '', 'Speed': 0, 'VoiceVolume': 100,
}

# what each one is, in words, for the window and the help (key: (section, label))
LABELS = {
    'Difficulty': ('Game', 'Difficulty'), 'Tutor': ('Game', 'Tutorial tips'), 'Dice': ('Game', 'Show dice rolls'),
    'Autosave': ('Game', 'Autosave (new day or place; quitting saves)'),
    'TextSize': ('Display', 'Story text size'), 'FullScreen': ('Display', 'Full screen'), 'TypeOut': ('Display', 'Type out new scenes'), 'Pictures': ('Display', 'Show pictures'),
    'Sound': ('Sound', 'All sound'), 'Effects': ('Sound', 'Sound effects'), 'Ambience': ('Sound', 'Ambience (% of system volume)'),
    'Reader': ('Reader', 'Read the story aloud'), 'AskReader': ('Reader', 'Ask about reading aloud when a new character starts'),
    'ReadChoices': ('Reader', 'Read the replies too'), 'ReadRolls': ('Reader', 'Read dice rolls too'), 'Voice': ('Reader', 'Voice'),
    'Speed': ('Reader', 'Reading speed'), 'VoiceVolume': ('Reader', 'Voice volume (%)'),
}


def migrate(st):
    """Settings saved by an older version: fill in what is new, and change the one default the owner changed on purpose."""
    out = dict(DEFAULTS)
    out.update(st or {})
    if int(out.get('SettingsVersion', 0)) < 1:
        out['Reader'] = False           # 1.9.14: the read-along is off until the player asks for it (it was on by default before)
        out['AskReader'] = True
    out['SettingsVersion'] = VERSION
    return out


def load(path):
    try:
        with open(path, encoding='utf-8') as h:
            return migrate(json.load(h))
    except (OSError, ValueError):
        return migrate({})


def save(path, st):
    try:
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        with open(path, 'w', encoding='utf-8') as h:
            json.dump(st, h, indent=1)
    except OSError:
        pass


def reset(st):
    """Everything back to the defaults, keeping nothing but the version."""
    out = dict(DEFAULTS)
    out['SettingsVersion'] = VERSION
    st.clear()
    st.update(out)
    return st
