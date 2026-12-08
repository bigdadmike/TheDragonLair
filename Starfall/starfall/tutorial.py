"""tutorial.py - the coach's words (data/tutorial.json, written by Scribe). The game marks moments; the window shows
each tip once, the first time its moment comes, while the tutorial is on (Settings > Tutorial tips)."""
import json
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'tutorial.json')
_T = {}


def tips():
    if 't' not in _T:
        try:
            with open(DATA, encoding='utf-8') as h:
                _T['t'] = json.load(h).get('Tips', [])
        except (OSError, ValueError):
            _T['t'] = []
    return _T['t']
