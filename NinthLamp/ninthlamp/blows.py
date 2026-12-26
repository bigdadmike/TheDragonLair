"""blows.py - what a blow looks like (0.18.3). A fight told its numbers and nothing else; now each blow has a few words between the
damage and what is left. The words are in data/story/blows.json. Nothing here rolls a die or changes a number."""
import json
import os

_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'story', 'blows.json')
_ALL = {}
LIVING = ('clerk',)


def words():
    if not _ALL:
        try:
            with open(_FILE, encoding='utf-8') as h:
                _ALL.update((k, v) for k, v in json.load(h).items() if isinstance(v, list) and v)
        except (OSError, ValueError):
            _ALL['none'] = []                                       # the numbers do without
    return _ALL


def begin(f):
    """Where a fight starts in each list: another place for another fight, and the same place when the same fight is fought again."""
    return {'': sum(ord(c) for n, t in f.b.tokens.items() for c in n) + sum(t.get('Hp', 0) * 7 for t in f.b.tokens.values())}


def say(f, key, who='', at=''):
    """The next line of that list, or ''. They come in order, so none comes back before the rest have been."""
    lines = words().get(key) or []
    if not lines:
        return ''
    if not getattr(f, 'told', None):
        f.told = begin(f)
    n = f.told[key] = (f.told.get(key, f.told['']) + 1) % len(lines)
    return lines[n].replace('{who}', who).replace('{at}', at)


def _big(name):
    return name[:1].upper() + name[1:]


def kind(name):
    """dead, living or rat: whom the words are about."""
    n = name.lower().split()
    return 'rat' if any(w in ('rat', 'rats') for w in n) else 'living' if any(w in LIVING for w in n) else 'dead'


def tool(what):
    w = what.lower()
    for key, has in (('arrow', ('bow',)), ('fire', ('fire', 'flame')), ('cold', ('cold blast', 'frost')), ('thorn', ('thorn',)), ('hand', ('open hand',)), ('blunt', ('mace', 'staff', 'hammer', 'club'))):
        if any(h in w for h in has):
            return key
    return 'blade'


def hit(f, who, what, at, twice):
    if twice:
        return say(f, 'best', who, at)
    k = kind(at)
    return say(f, 'hit dead ' + tool(what) if k == 'dead' else 'hit ' + k, who, at)


def miss(f, who, what, at, natural):
    if natural == 1:
        return say(f, 'worst', who, at)
    k, t = kind(at), tool(what)
    return say(f, 'miss ' + t if t in ('arrow', 'fire') else 'miss' if k == 'dead' else 'miss ' + k, who, at)


def struck(f, what, at, twice):
    """A foe's blow on one of yours."""
    if twice:
        return say(f, 'struck worst', at=at)
    w = what.lower()
    key = next((k for k, has in (('teeth', ('teeth',)), ('pole', ('pole',)), ('wood', ('belaying', 'boathook')), ('door', ('door', 'both hands')), ('blade', ('blade',))) if any(h in w for h in has)), 'cold')
    return say(f, 'struck ' + key, at=at)


def near(f, at):
    return say(f, 'near', at=at)


def falls(f, name, lit):
    k = kind(name)
    f.fell = getattr(f, 'fell', 0) + 1
    if k == 'dead' and lit and f.fell % 3 == 0:
        return say(f, 'falls lit', at=_big(name))
    return say(f, 'falls' if k == 'dead' else 'falls ' + k, at=_big(name)) or '%s sinks down and is still.' % _big(name)
