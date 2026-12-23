"""save.py - one JSON file a slot, written whole or not at all. saves/ sits beside the game; the installer never touches it."""
import json
import os

from .common import HERE, M

DIR = os.environ.get('RADFALL3D_SAVES') or os.path.join(HERE, 'saves')
VERSIONS = (1, 2, 3, 4)
SLOTS = ['auto', 'quick', '1', '2', '3']


def path(slot):
    return os.path.join(DIR, 'radfall3d_%s.json' % slot)


def line(st):
    """What the slot says about itself."""
    who = st['Party'][0]['Name'] if st.get('Party') else 'Nobody yet'
    town = M['Towns'][st.get('Town', 'hollow')]['In']
    road = {'salt': 'on the salt', 'basin': 'in the Glow Fields', 'crown': 'on the northern rise'}.get(st.get('Map'), 'on the Glass Road')
    where = {'fight': 'in a fight', 'travel': road, 'hub': town, 'card': 'mid-story, ' + (town if st.get('Back') == 'hub' else road), 'raise': 'growing stronger', 'end': 'the end'}.get(st['Mode'], 'at the welcome')
    return '%s, day %d, %s' % (who, st['Day'], where)


def write(state, slot):
    """The new save whole, and the one before it kept beside it."""
    os.makedirs(DIR, exist_ok=True)
    tmp, p = path(slot) + '.tmp', path(slot)
    with open(tmp, 'w', encoding='utf-8') as h:
        json.dump(state, h)
    if _open(p) is not None:                                    # never keep a damaged one over a good one
        os.replace(p, p + '.before')
    os.replace(tmp, p)


def _open(p):
    try:
        with open(p, encoding='utf-8') as h:
            s = json.load(h)
        return s if s.get('Version') in VERSIONS and 'Mode' in s else None
    except (OSError, ValueError, AttributeError):
        return None


def damaged(slot):
    """Is there a file in this slot that cannot be read?"""
    return os.path.exists(path(slot)) and _open(path(slot)) is None


def read(slot):
    """The state in a slot; the one before it when that is damaged; None when there is nothing to read."""
    s = _open(path(slot))
    return s if s is not None or not damaged(slot) else _open(path(slot) + '.before')


def latest():
    """The slot saved last that can be played on, or None: what Continue opens."""
    got = []
    for s in SLOTS:
        try:
            t = os.path.getmtime(path(s))
        except OSError:
            continue
        st = read(s)
        if st and st.get('Party') and st['Mode'] not in ('welcome', 'party', 'create'):
            got.append((t, s))
    return max(got)[1] if got else None


def settings(new=None):
    p = os.path.join(DIR, 'settings.json')
    if new is not None:
        os.makedirs(DIR, exist_ok=True)
        with open(p, 'w', encoding='utf-8') as h:
            json.dump(new, h)
        return new
    try:
        with open(p, encoding='utf-8') as h:
            return json.load(h)
    except (OSError, ValueError):
        return {}
