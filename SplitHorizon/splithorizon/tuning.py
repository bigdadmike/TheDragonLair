"""tuning.py - SH2: the role layer's numbers, read once from data/tuning.json (owner 2026-11-26: "I want to look at and
tweek this"). tune('Desk', 'Limit', 3): the file's value, or the built-in default when the file or the line is missing."""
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
