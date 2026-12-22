"""saves.py - the Prelude and the city, kept and gone on with (Duet, GEM-532, 0.7.4). No window here.

Both windows use this one shelf, through the studio's shared kit (savekit.py, taken as it is): written beside the old file and
swapped in, the one before kept as .bak, never a crash on a bad file.

  auto-prelude, auto-city    kept by the game itself, after every move
  prelude, city              the player's own F5; F9 goes back to it
  prelude_state(st, said)    a running Prelude as plain data; city_state(c, said, page) the same for the city
  built(kind, state)         a new game made from that data and tried (a morning turned, for the city). If it is no good it raises
                             SaveRefused with a sentence for the player. The running game and its dice are never touched.
A Prelude is filed as the browser page files it (St and Log), so the page's Load file opens a PC save. The city goes in as one text: the kit
files a dict by the alphabet, and the city reads its districts in their own order.
"""
import json
import os
import random

from . import VERSION, city, dice, game, savekit
from .savekit import SaveRefused  # noqa: F401  (the windows ask for it here)

KINDS = ('prelude', 'city')
SAID = 60                                                   # the last lines on the screen, kept with the game
OLD = {'prelude': 'quick.json', 'city': 'city.json'}        # 0.7.3 and before: one F5 file each
NO = 'That save could not be read'


def refuse(why):
    return SaveRefused('%s: %s.' % (NO, why))


# ------------------------------------------------------------------ a running game, as plain data

def prelude_state(st, said, page=None):
    """page: the lines still waiting to be read before the next screen, or None."""
    return {'Kind': 'prelude', 'St': st, 'Log': [str(x) for x in said][-SAID:], 'Dice': dice.state(), 'Page': list(page) if page else None,
            'Rolled': list(st.get('Rolls') or [])}                # who has rolled this round, in the order they did


def city_state(c, said, page=None):
    """page: (the story part being read, the page it is open at), or None."""
    return {'Kind': 'city', 'Game': json.dumps(city.to_plain(c)), 'Said': [str(x) for x in said][-200:], 'Page': list(page) if page else None}


def prelude_place(st):
    if st['Screen'] in ('end', 'tocity') or st['Part'] >= len(game.data('parts')['Parts']):
        return 'finished'
    p = game.part(st)
    return '%s, %s' % (p['Title'], p['Time']) + (', in a fight' if st['Screen'] == 'fight' else '')


def city_place(c):
    return 'day %d, %s, %d credits' % (c['day'], city.district(c)['Name'], c['credits'])


# ------------------------------------------------------------------ and back

def _prelude(state):
    st = json.loads(json.dumps(state['St']))                # our own copy: nothing in the save is shared with a running game
    if not isinstance(st, dict) or not isinstance(st.get('Screen'), str):
        raise refuse('it is not a Prelude')
    for k, v in game.blank(st.get('Seed', 1)).items():      # what an older version did not have yet
        st.setdefault(k, v)
        if v is not None and not isinstance(st[k], type(v)):
            raise refuse('a part of it is missing or changed (%s)' % k)
    for k in game.data('parts')['Clocks']:
        st['Clocks'].setdefault(k, 0)
    for h in st['Crew']:
        own = next((x for x in game.data('iconics')['Crew'] if x['Name'] == h['Name']), None)
        for k, v in (game.make_hero(own) if own else {}).items():
            h.setdefault(k, v)
    if st['Screen'] == 'cut':
        game.cut_frame(st)
    if st['Screen'] not in ('end', 'tocity', 'cut'):
        prelude_place(st)
    if st.get('Rolls'):
        st['Rolls'] = {k: st['Rolls'][k] for k in [k for k in state.get('Rolled') or [] if k in st['Rolls']] + [k for k in st['Rolls'] if k not in (state.get('Rolled') or [])]}
    was = json.dumps(st)
    if not game.options(st):                                # what the window asks of it on the first frame
        raise refuse('it has nothing left to do')
    st = json.loads(was)
    roll = state.get('Dice')
    if roll:                                                # tried on dice of their own
        random.Random().setstate((roll[0], tuple(roll[1]), roll[2]))
    return st


def _city(state):
    raw = json.loads(state['Game'])
    for k, kind in (('day', int), ('at', str), ('credits', int), ('crew', list), ('standing', dict), ('clocks', dict)):
        if not isinstance(raw, dict) or not isinstance(raw.get(k), kind) or not raw.get(k) and kind is list:
            raise refuse('a part of it is missing or changed (%s)' % k)       # these no fresh city can lend
    c = city.from_plain(raw)
    if not city.options(c) and not c['over']:
        raise refuse('it has nothing left to do')
    city.district(c), city.upkeep(c), city.board(c), city.rank(c), city_place(c)
    try_ = city.from_plain(json.loads(state['Game']))       # a night turned on a copy: a missing part shows now, not in a week
    city._new_day(try_, [])
    city.arrive(try_)
    return c


def built(kind, state):
    """The game in a save, or SaveRefused with words for the player."""
    try:
        if not isinstance(state, dict) or state.get('Kind') != kind:
            raise refuse('it is not a Children of the Rift %s' % kind)
        return {'prelude': _prelude, 'city': _city}[kind](state)
    except SaveRefused:
        raise
    except Exception as e:                                  # a part missing or changed, wherever it is
        raise refuse('a part of it is missing or changed (%s)' % e.__class__.__name__)


class Kept(object):
    """One save on the shelf: what the first screen says of it."""

    def __init__(self, kind, slot, info):
        self.kind, self.slot, self.label, self.at, self.when = kind, slot, info.label, info.saved_at, info.when()
        self.own = not slot.startswith(savekit.AUTO)


class Shelf(object):
    """The two games on this PC."""

    def __init__(self, folder):
        self.folder = folder
        self.kit = savekit.SaveKit(folder, game='children-of-the-rift', version=VERSION)

    def auto(self, kind):
        return self.kit.auto_slot(kind)

    def there(self, slot):
        return os.path.exists(self.kit.path(slot)) or os.path.exists(self.kit.path(slot) + '.bak')

    # -------------------------------------------------------------- writing
    def keep(self, kind, state, label, own=False):
        """own: the player's F5. Otherwise the game's own save, which never touches the F5 one."""
        return self.kit.save(kind if own else self.auto(kind), state, label, auto=not own)

    def clear(self, kind):
        """A new game takes this one's place. The files move to saves/_Delete; nothing is destroyed."""
        for slot in (self.auto(kind), kind):
            if self.there(slot):
                self.kit.remove(slot)

    # -------------------------------------------------------------- reading
    def look(self):
        """([Kept], newest first, that really open; [a sentence for each file that does not])."""
        good, bad = [], []
        for kind in KINDS:
            for slot in (self.auto(kind), kind):
                if not self.there(slot):
                    continue
                try:
                    _, info = self.kit.load(slot, check=lambda s, _v: built(kind, s))
                    good.append(Kept(kind, slot, info))
                except SaveRefused as no:
                    bad.append('%s (%s)' % (no, os.path.basename(self.kit.path(slot))))
        return sorted(good, key=lambda k: (-k.at, k.own)), bad

    def open(self, slot, kind):
        """(the game, its state, a line for the player or ''). Nothing is changed when it refuses."""
        state, info = self.kit.load(slot, check=lambda s, _v: built(kind, s))
        return built(kind, state), state, info.why

    # -------------------------------------------------------------- before the kit
    def take_in_old(self):
        """quick.json and city.json, from 0.7.3 and before, become the F5 saves. The old files stay, renamed. One that cannot be
        read is left where it is. Returns a sentence for each of those."""
        bad = []
        for kind, name in OLD.items():
            path = os.path.join(self.folder, name)
            if not os.path.exists(path):
                continue
            try:
                with open(path, encoding='utf-8') as h:
                    obj = json.load(h)
                state = {'Kind': kind, 'St': obj, 'Game': json.dumps(obj), 'Said': []}
                g = built(kind, state)
                state = prelude_old(g) if kind == 'prelude' else city_state(g, g['log'][-3:])
                if self.there(kind):                        # someone went back to the old version for a while: both are kept
                    self.kit.remove(kind)
                now, when = self.kit.clock, os.path.getmtime(path)
                self.kit.clock = lambda: when               # it is as old as it is
                try:
                    self.kit.adopt(path, kind, state, label_of(kind, g))
                finally:
                    self.kit.clock = now
            except (ValueError, OSError):
                bad.append('%s. It is still there: %s.' % (NO, name))
            except SaveRefused as no:
                bad.append('%s (%s)' % (no, name))
        return bad


def prelude_old(st):
    """0.7.3 kept no dice and no words with a Prelude: fresh dice, and the last thing that happened."""
    s = prelude_state(st, st.get('Out') or [])
    s['Dice'] = None
    return s


def label_of(kind, g):
    return prelude_place(g) if kind == 'prelude' else city_place(g)
