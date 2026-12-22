"""saves.py - a wanderer kept, and gone on with (Duet, GEM-506, 1.9.66). No window here: tests and the browser copy can use it.

  state_of(state)    the running game as plain data, with its place in the dice: the same thing game.save() writes
  game_from(data)    a NEW state made from that data and checked. If it is no good it raises SaveRefused with a sentence for the
                     player; the running game and its dice are never touched
  Shelf(folder)      the saves on this PC, through the studio's shared kit (savekit.py, taken as it is): written beside the old
                     file and swapped in, the one before kept as .bak, never a crash on a bad file

Every wanderer has an id of their own (state['Slot'], "rook-3f2a"), so two called Rook never share a file, and a new one never
writes over an old one. A wanderer has up to three files: the player's own (Ctrl+S), the quick one (F5) and the game's own.
"""
import json
import os
import re

from . import VERSION, fight, game, rng, savekit
from .savekit import SaveRefused  # noqa: F401  (the window asks for it here)

QUICK = '-quick'                                                # an id ends in four letters or digits, so this can't be one
MOST_DRAWS = 50000000                                           # a long game draws some tens of thousands; more is a changed file
KINDS = {'keep': 'Saved game', 'quick': 'Quick save', 'auto': 'Autosave'}


def place(state):
    """Where a wanderer stands, in the game's own names."""
    at = (game.modules().get(state.get('Module', '')) or {}).get('Title') or (state.get('GM') or {}).get('Where') or 'out in the world'
    return at + (', in a fight' if state.get('Fight') else '')


def name_of(state):
    c = state['Party'][0]
    return '%s, level %d, day %d, %s' % (c['Name'], c['Level'], state['Day'], place(state))


def state_of(state):
    return dict(state, **rng.state())


def _need(ok, what):
    if not ok:
        raise SaveRefused('That save could not be read: %s.' % what)


def _build(data):
    _need(isinstance(data, dict) and isinstance(data.get('Party'), list) and 'Scene' in data, 'it is not an Ashfall save')
    st = json.loads(json.dumps(data))                           # our own copy: nothing in the save is shared with a running game
    _need(st['Party'] and all(isinstance(c, dict) for c in st['Party']), 'nobody is in it')
    seed, draws = st.get('Seed'), st.get('Draws')
    _need(isinstance(seed, int) and isinstance(draws, int) and 0 <= draws <= MOST_DRAWS, 'its dice are missing')
    for k, kind in (('Day', int), ('Flags', list), ('Quests', dict), ('Pending', list), ('Log', list), ('Driving', list)):
        _need(isinstance(st.get(k), kind), 'a part of it is missing or changed (%s)' % k)
    st = game.migrate(st)
    for c in st['Party']:
        for k in ('Id', 'Name', 'Role', 'Origin'):
            _need(isinstance(c.get(k), str), "a wanderer's page is changed")
        _need(all(isinstance(n, int) for n in (c.get('Level'), c['Hp']['cur'], c['Hp']['max'])), "a wanderer's page is changed")
    look = json.loads(json.dumps(st))                           # what the window asks on its first frame, asked of a copy
    if look.get('Fight'):
        fight.current(look)
    game.view(game.migrate(look))
    name_of(look)
    game.scene(look)
    return st


def game_from(data):
    """A new state, or SaveRefused with a sentence for the player. Start the dice with start_dice() once it is the game."""
    hold = rng._main, rng._held                                 # a look must not move the running game's dice
    try:
        rng.init(1)
        return _build(data)
    except SaveRefused:
        raise
    except Exception as e:                                      # a part missing or changed, wherever it is
        raise SaveRefused('That save could not be read: a part of it is missing or changed (%s).' % e.__class__.__name__)
    finally:
        rng._main, rng._held = hold


def start_dice(state):
    rng.init(state['Seed'], state['Draws'])


def read_file(path):
    """Any Ashfall save on disk: this build's, the browser copy's, or one from 1.9.65 and before."""
    try:
        with open(path, encoding='utf-8') as h:
            data = json.load(h)
    except (OSError, UnicodeDecodeError) as e:
        raise SaveRefused('That save could not be read (%s).' % (getattr(e, 'strerror', None) or 'it is not text'))
    except ValueError:
        raise SaveRefused('That save could not be read. It looks cut off or damaged.')
    if isinstance(data, dict) and 'savekit' in data:
        _need(data.get('game') == 'ashfall', 'it belongs to another game')
        data = data.get('state')
    elif isinstance(data, dict) and isinstance(data.get('State'), dict):
        data = data['State']                                    # the browser copy's file, as 1.9.65 wrote it
    return game_from(data)


class Shelf(object):
    """The saves on this PC."""
    OLD = {'autosave.json': 'auto', 'quicksave.json': 'quick'}  # 1.9.65 and before; every other .json is a Ctrl+S save

    def __init__(self, folder):
        self.folder = folder
        self.kit = savekit.SaveKit(folder, game='ashfall', version=VERSION)

    # ---- names
    def new_id(self, name):
        name = re.sub(r'[^A-Za-z0-9]+', '-', str(name)).strip('-')[:24]
        return self.kit.new_slot('w-' + name if name.lower().startswith(savekit.AUTO) else name)   # "auto..." is the game's own

    def id_of(self, state):
        if not state.get('Slot'):
            state['Slot'] = self.new_id(state['Party'][0]['Name'])
        return state['Slot']

    def slot(self, who, kind):
        return {'keep': who, 'quick': who + QUICK, 'auto': self.kit.auto_slot(who)}[kind]

    @staticmethod
    def split(slot):
        """(whose, which of the three)"""
        if slot.startswith(savekit.AUTO + '-'):
            return slot[len(savekit.AUTO) + 1:], 'auto'
        return (slot[:-len(QUICK)], 'quick') if slot.endswith(QUICK) else (slot, 'keep')

    # ---- keeping
    def keep(self, state, kind='keep'):
        """Writes it, or raises SaveRefused with a sentence for the player (the last save is untouched)."""
        slot = self.slot(self.id_of(state), kind)
        return self.kit.save(slot, state_of(state), name_of(state), auto=kind == 'auto')

    # ---- opening
    def open(self, slot):
        """(state, info). The dice are not started: see start_dice()."""
        data, info = self.kit.load(slot, check=lambda d, _v: game_from(d))
        st = game_from(data)
        st['Slot'] = self.split(slot)[0]
        return st, info

    def open_file(self, path):
        """Any save, from anywhere. One from another folder is a new wanderer here, so it never writes over yours."""
        folder, f = os.path.split(os.path.abspath(path))
        if f.endswith(self.kit.ext) and os.path.realpath(folder) == os.path.realpath(self.folder):
            return self.open(f[:-len(self.kit.ext)])[0]
        st = read_file(path)
        st.pop('Slot', None)
        return st

    def any(self):
        """Is there anything to go on with? Asked on every frame, so it only looks at the names."""
        return os.path.isdir(self.folder) and any(f.endswith((self.kit.ext, self.kit.ext + '.bak')) for f in os.listdir(self.folder))

    def list(self):
        """Every save that opens, newest first."""
        self.take_in_old()
        out = []
        for i in self.kit.slots(bad=True):
            if not i.ok:                                        # the one before it may still be good
                try:
                    i = self.kit.load(i.slot)[1]
                except SaveRefused:
                    continue
            out.append(i)
        return sorted(out, key=lambda i: -i.saved_at)

    def newest(self):
        got = self.list()
        return got[0] if got else None

    def carry_on(self):
        """The newest save that opens: (state, info). A bad one is passed over, and info.why says so."""
        said = None
        for i in self.list():
            try:
                st, info = self.open(i.slot)
                if said and not info.why:
                    info.why = 'The newest save could not be opened, so this is the one before it.'
                return st, info
            except SaveRefused as no:
                said = said or no
        raise said or SaveRefused('There is no save to go on with yet.')

    def damaged(self):
        """[(file name, why)]: files here that do not open. They are kept, never deleted."""
        out = []
        if not os.path.isdir(self.folder):
            return out
        for i in self.kit.slots(bad=True):
            if not i.ok:
                try:
                    self.kit.load(i.slot)
                except SaveRefused:
                    out.append((os.path.basename(i.path), i.why))
        for f in sorted(self._old_files()):
            try:
                read_file(os.path.join(self.folder, f))
            except SaveRefused as no:
                out.append((f, str(no)))
        return out

    # ---- tidying
    def remove(self, slot):
        """Out of the list. The file moves to _Delete beside the saves; nothing is destroyed."""
        return self.kit.remove(slot)

    def _old_files(self):
        if not os.path.isdir(self.folder):
            return []
        return [f for f in os.listdir(self.folder) if f.endswith('.json') and not f.endswith(self.kit.ext)]

    def take_in_old(self):
        """The saves of 1.9.65 and before join the list, each with its own day. The old files stay, renamed."""
        home = {}                                               # one wanderer's files are one wanderer: same dice, same name
        for f in sorted(self._old_files(), key=lambda f: (f in self.OLD, f)):
            old = os.path.join(self.folder, f)
            try:
                st = read_file(old)
                c, then = st['Party'][0], os.path.getmtime(old)
                who = (st['Seed'], c['Name'], c['Role'], c['Origin'])
                kind = self.OLD.get(f, 'keep')
                if who not in home or self.kit.info(self.slot(home[who], kind)):
                    home[who] = self.new_id(c['Name'])
                st['Slot'] = home[who]
                kit = savekit.SaveKit(self.folder, 'ashfall', VERSION, clock=lambda then=then: then)
                info = kit.adopt(old, self.slot(home[who], kind), st, name_of(st))
                if kind == 'auto':                              # adopt() does not know it is the game's own
                    info.auto = True
            except (SaveRefused, OSError, ValueError):
                continue                                        # left where it is, untouched; damaged() names it
