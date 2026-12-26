"""0.18.3 (hand-play): what the company carries, and what each thing is for.
Fifteen things can come into the pack between the first lamp and the last, and until now the game said "You have the Scale." once and never again.
The seven relics are in the writer's own words (data/story/path.json: what each can do, and what it takes). The small things are in data/story/carried.json: stand-ins, for Shakespeare."""
import json
import os

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'story')
_KEPT = {}


def _read(name):
    if name not in _KEPT:
        with open(os.path.join(HERE, name), encoding='utf-8') as h:
            _KEPT[name] = json.load(h)
    return _KEPT[name]


def relics():
    return _read('path.json')['Relics']


def small():
    return _read('carried.json')['Things']


def _said(thing, w):
    """The line for a thing as it is now: the last of its "Then" whose flag is up or whose chapter has been reached, or its own."""
    out = thing['Text']
    for t in thing.get('Then', []):
        if (t.get('Flag') in w.flags) or ('Chapter' in t and number(w.chapter) >= t['Chapter']):
            out = t['Text']
    return out


def number(ch):
    """'ch07' and the interlude after it, 'in07', are both 7."""
    return int(''.join(c for c in ch if c.isdigit()) or 0)


def rows(w):
    """[(name, what it is, relic?)] of everything in the pack: the relics first, then the small things, each in the order they came."""
    big = {r['Id']: r for r in relics()}
    out = [(big[i]['Name'], 'With it you can %s. It takes %s.' % (big[i]['Does'], big[i]['Takes']), True) for i in w.items if i in big]
    have = small()
    return out + [(have[i]['Name'], _said(have[i], w), False) for i in w.items if i in have]
