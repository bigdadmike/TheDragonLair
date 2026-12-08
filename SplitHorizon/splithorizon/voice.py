"""voice.py - more than one way to say a thing (Shakespeare's SH2 voice batch 1, data/voice.json).
The first line of every list is the line the game always had. Which one is said follows the dice already rolled, so a run
replays the same and no extra die is thrown."""
import json
import os

from . import rng

_V = {}


def data():
    if not _V:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'voice.json')
        try:
            with open(path, encoding='utf-8') as h:
                _V.update(json.load(h))
        except (OSError, ValueError):
            _V['_none'] = True
    return _V


def _turn():
    try:
        return int(rng.state()['Draws'])
    except Exception:
        return 0


def pick(lines, stock=''):
    """One of the lines, by how many dice the run has thrown; the stock line when there are none."""
    lines = [l for l in (lines or []) if l]
    return lines[_turn() % len(lines)] if lines else stock


def bark(member_id, what, stock=''):
    return pick(((data().get('Barks') or {}).get(member_id) or {}).get(what), stock)


def desk(key, stock, **fields):
    line = pick((data().get('Desk') or {}).get(key), stock)
    for k, v in fields.items():
        line = line.replace('{%s}' % k, str(v))
    return line


def before(approach):
    """The one flavour line said before a desk roll, or ''."""
    return pick(((data().get('Desk') or {}).get('before') or {}).get(approach) if isinstance(((data().get('Desk') or {}).get('before') or {}).get(approach), list)
                else [((data().get('Desk') or {}).get('before') or {}).get(approach)])


def getaway(route_id, hit, stock):
    return pick(((data().get('Getaway') or {}).get(route_id) or {}).get('Hit' if hit else 'Fail'), stock)
