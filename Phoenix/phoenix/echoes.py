"""What the crew did comes back once (0.10.2). By reading: a dozen choices and half-successes set a flag, and nothing in the game ever read it; two of them were
even spoken over (thirty-nine names on a torn list, and Isabella "reads the forty lines"). Words: data/echoes.json, stand-ins. Nothing is rolled here."""
import json
import os

_W = {}


def W():
    if not _W:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'echoes.json'), encoding='utf-8') as h:
            _W.update(json.load(h))
    return _W


def has(c, f):
    return f in c.get('mission_flags', [])


def at(c, place):
    """What is remembered here: a list of lines, as they were done."""
    return [x['Say'] for x in W()['At'].get(place, []) if has(c, x['If'])]


def once(c, place):
    """The same, and each only the first time it is asked for."""
    out = []
    for x in W()['At'].get(place, []):
        if has(c, x['If']) and x['If'] not in c.setdefault('echoed', []):
            c['echoed'].append(x['If'])
            out.append(x['Say'])
    return out


def instead(c, key, text):
    """The line as it was written, or as it has to be after what they did."""
    x = W()['Instead'].get(key)
    if not x or not text or not has(c, x['If']):
        return text
    return x['Say'] if 'Say' in x else text.replace(x['Old'], x['New'], 1)
