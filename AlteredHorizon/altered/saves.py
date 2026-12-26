"""saves.py - a life kept, and gone on with (Duet, GEM-540, 0.1.10). No window here.

  state_of(st, msgs)   the running game as plain data, the same four things the browser copy keeps: St, C, Msgs, Rng
  life_from(state)     (st, msgs, dice), made from that data and checked. If it is no good it raises SaveRefused with a
                       sentence for the player; the running game and its dice are never touched
  Shelf(folder)        the lives on this PC, through the studio's shared kit (savekit.py, taken as it is): written beside the
                       old file and swapped in, the one before kept as .bak, never a crash on a bad file

One save a life, written after every move: there is no going back to an earlier one. A new person never writes over an
old one. A finished life leaves the list once a new person steps off the train (its file moves to saves/_Delete).
"""
import json
import os

from . import VERSION, game, rng, savekit, skills
from .savekit import SaveRefused  # noqa: F401  (the window asks for it here)

SAID = 40                                                       # the last words kept with a life, as many as the window keeps
WELCOME_BACK = 'Welcome back. The city kept your place.'
MOST_DRAWS = 5000000                                            # a long life draws a few thousand; more is a changed file


def place(st):
    """'night 9, deep, Port Halloran, in a fight': where a life stands, in words."""
    if st.get('Over'):
        return 'night %d, %s. The city noticed.' % (st['Night'], st['City']['Name'])
    at = 'night %d, %s, %s' % (st['Night'], game.WATCHES[min(2, st['Watch'])], st['City']['Name'])
    if st.get('Fight'):
        return at + ', in a fight'
    if st.get('Run'):
        return at + ', in a run'
    if st.get('Job'):
        return at + ', on a job'
    return at


def name_of(st):
    return '%s, %s' % (st['C']['Name'], place(st))


def state_of(st, msgs):
    words = [str(m) for m in msgs if m != WELCOME_BACK][-SAID:]
    return {'St': st, 'C': st['C'], 'Msgs': words, 'Rng': rng.state(),
            'Line': list(st.get('Elsewhere') or {})}            # the kit files a dict by the alphabet; the Line lists cities as you left them


def _need(ok, what):
    if not ok:
        raise SaveRefused('That save could not be read: %s.' % what)


def _build(state):
    _need(isinstance(state, dict) and isinstance(state.get('St'), dict) and isinstance(state['St'].get('C'), dict), 'it is not an Altered Horizon life')
    state = json.loads(json.dumps(state))                       # our own copy: nothing in the save is shared with a running game
    st, r = state['St'], state.get('Rng') or {}
    seed, draws = r.get('Seed'), r.get('Draws', 0)
    _need(isinstance(seed, int) and isinstance(draws, int) and 0 <= draws <= MOST_DRAWS, 'its dice are missing')
    for k in ('Night', 'Watch', 'Creds', 'Hurt', 'At', 'Owed', 'Paid', 'Blown'):
        _need(isinstance(st.get(k), int), 'a part of it is missing or changed (%s)' % k)
    for k in ('Journal', 'Life', 'Seen', 'Done', 'Own'):
        _need(isinstance(st.get(k), list), 'a part of it is missing or changed (%s)' % k)
    _need(0 <= st['At'] < len(st['City']['Districts']), 'it stands nowhere in this city')
    away = st.get('Elsewhere')
    if away:
        order = [k for k in (state.get('Line') or []) if k in away]
        st['Elsewhere'] = {k: away[k] for k in order + [k for k in away if k not in order]}
    st['Own'] = []                                              # GEM-541: no typed die waits between moves
    said = [str(m) for m in (state.get('Msgs') or [])]
    if skills.owed(st):                                         # a life from before 0.1.18: two skills to choose, and its feats
        said.append(skills.data()['Owed'])
    was = rng.state() if rng.started() else None
    rng.init(seed, draws)
    try:                                                        # what the window asks of it on the first frame
        opts = game.options(st)
        _need(opts and all(len(o) == 2 for o in opts), 'it has nothing left to do')
        game.status(st), game.life_page(st), game.near_lines(st), game.beat_marks(st), name_of(st)
    finally:
        if was:
            rng.init(was['Seed'], was['Draws'])
    return st, said[-SAID:], (seed, draws)


def life_from(state):
    try:
        return _build(state)
    except SaveRefused:
        raise
    except Exception as e:                                      # a part missing or changed, wherever it is
        raise SaveRefused('That save could not be read: a part of it is missing or changed (%s).' % e.__class__.__name__)


class Shelf(object):
    """The lives on this PC."""

    def __init__(self, folder):
        self.folder = folder
        self.kit = savekit.SaveKit(folder, game='altered-horizon', version=VERSION)
        self.unread = 0                                         # files here that cannot be opened (kept, never deleted)

    def new_slot(self, name):
        """A file of its own for a new person: two called Vex never share one."""
        while True:
            slot = self.kit.auto_slot(self.kit.new_slot(name))
            if not os.path.exists(self.kit.path(slot)) and not os.path.exists(self.kit.path(slot) + '.bak'):
                return slot

    def keep(self, slot, st, msgs):
        return self.kit.save(slot, state_of(st, msgs), name_of(st), auto=True)

    def go_on(self, slot):
        """(st, msgs, dice, info), from the newest file or, when that is damaged, the one before it."""
        state, info = self.kit.load(slot, check=lambda s, _v: life_from(s))
        return life_from(state) + (info,)

    def lives(self):
        """[(slot, its name, when)] for Go on, newest first."""
        good, self.unread = [], 0
        for i in self.kit.slots(bad=True):
            if not i.ok:                                        # the one before it may still be good
                try:
                    _, i = self.kit.load(i.slot)
                except SaveRefused:
                    self.unread += 1
                    continue
            good.append(i)
        return [(i.slot, i.label, i.when()) for i in sorted(good, key=lambda i: -i.saved_at)]

    def clear_finished(self):
        """A new person has stepped off the train: finished lives leave the list. Nothing is destroyed (saves/_Delete)."""
        for slot, _, _ in self.lives():
            try:
                state, _ = self.kit.load(slot)
                if state['St'].get('Over'):
                    self.kit.remove(slot)
            except (SaveRefused, OSError, KeyError, TypeError, AttributeError):
                continue
