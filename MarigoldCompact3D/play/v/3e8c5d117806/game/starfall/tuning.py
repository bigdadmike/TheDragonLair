"""tuning.py - every balance number in one file, data/tuning.json (the SH2 way: "I want to look at and tweak this").
tune('Glow', 'Mutate', 30): the file's value, or the default when the file or the line is missing."""
import json
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'tuning.json')
_CACHE = {}


def load():
    if 'all' not in _CACHE:
        try:
            with open(DATA, encoding='utf-8') as handle:
                _CACHE['all'] = json.load(handle)
        except (OSError, ValueError):
            _CACHE['all'] = {}
    return _CACHE['all']


def tune(group, key, default):
    value = (load().get(group) or {}).get(key, default)
    try:
        return type(default)(value)
    except (TypeError, ValueError):
        return default
