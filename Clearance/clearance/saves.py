"""saves.py - a campaign kept, and brought back (Duet, GEM-560, 0.4.3). No window here: the PC and the browser copy can both use it.

  state_of(w, said)  the running game and its story text as plain data, the shape the browser copy already keeps: {'world', 'said'}
  world_from(state)  a NEW (World, said) made from that data and checked. If it is no good it raises SaveRefused with a
                     sentence for the player; the running game is never touched
  Shelf(folder)      the saves on this PC, through the studio's shared kit (savekit.py, taken as it is): written beside the
                     old file and swapped in, the one before kept as a backup, never a crash on a bad file

A campaign has two files: the one the player keeps with F5, and the one the game keeps by itself after every card.
The game's own never writes over the player's, and a new volunteer never writes over an old one.
"""
import json
import os

from . import VERSION, savekit
from .savekit import SaveRefused  # noqa: F401  (the window asks for it here)
from .world import World, data, team_words

SAID = 200                                                      # lines of story kept with a save
BEFORE_NAME = ('welcome', 'style', 'dice', 'name')              # nothing to keep yet: the volunteer has no name
INTAKE = ('class', 'scores', 'skills', 'sign')
SCREENS = BEFORE_NAME + INTAKE + ('envelope', 'orders', 'scene', 'fight', 'debrief')


def can_keep(w):
    return w.screen in SCREENS and w.screen not in BEFORE_NAME


def who(w):
    return (w.team[0]['name'] if w.team else w.form.get('name')) or 'Volunteer'


def place(w):
    """'Mission 2, The Wrong Granny': where a save stands, in words."""
    if w.screen in INTAKE:
        return 'the intake form, half filled in'
    if w.screen in ('envelope', 'orders'):
        return 'the plain envelope'
    if w.screen == 'debrief':
        return 'Mission %d, the debrief' % (w.mi + 1)
    if w.aside():
        return 'Mission %d, %s' % (w.mi + 1, w.aside()['Title']) if w.aside()['Id'][0] == 'V' else '%s, %s' % ('A side story' if w.aside()['Id'][0] == 'S' else 'An odd job', w.aside()['Title'])
    return 'Mission %d, %s%s' % (w.mi + 1, w.here()['Title'], ' (a fight)' if w.screen == 'fight' else '')


def name_of(w):
    return '%s. %s' % (who(w), place(w)[0].upper() + place(w)[1:])


def state_of(w, said=None):
    return {'world': w.to_json(), 'said': [str(x) for x in (said if said is not None else w.log)[-SAID:]]}


def story(w):
    """What to show for a save that kept no story text (0.4.2 and before): where you are, in the game's own words."""
    W, M = data('welcome'), w.mission
    if w.screen in INTAKE:
        return [W['Form'], {'class': 'Box 2: your public class.', 'scores': 'Box 3: your six abilities.',
                            'skills': 'Box 4: two skills your class knows.', 'sign': 'Box 7: ' + W['Sign']}[w.screen]]
    if w.screen == 'envelope':
        return [W['Close'], W['Envelope']]
    order = ['Your secret order: "%s"' % w.team[0]['order']] if w.team and w.team[0].get('order') else []
    if w.screen == 'orders':
        return order
    out = ['MISSION %d: %s' % (w.mi + 1, M['Title'].upper())]
    if w.screen == 'debrief':
        return out + ['THE DEBRIEF (level 38)'] + order + ([team_words()['Debrief']['Ask']] if 'order-said' not in w.flags else [])
    sc = w.here()
    out += order + ['', sc['Title'].upper()] + sc['Text']
    if w.fight:
        out.append('A FIGHT, round %d: %s.' % (w.fight['round'], ', '.join(
            '%s (%s)' % (f['name'], 'down' if f['down'] else 'HP %d of %d' % (f['hp'], f['max'])) for f in w.fight['foes'])))
    return out


def _need(ok, what):
    if not ok:
        raise SaveRefused('That save could not be read: %s.' % what)


def _build(state):
    _need(isinstance(state, dict), 'it is not a CLEARANCE save')
    j = state['world'] if 'world' in state else state           # 0.4.2 wrote the world by itself
    _need(isinstance(j, dict) and 'screen' in j and 'team' in j, 'it is not a CLEARANCE save')
    _need(j['screen'] in SCREENS, 'it stands nowhere in this game')
    _need(isinstance(j.get('mi', 0), int) and 0 <= j.get('mi', 0) < len(World().missions), 'its mission is not in this game')
    w = World.from_json(json.loads(json.dumps(j)))              # our own copy: nothing in the save is shared with a running game
    if w.screen in ('envelope', 'orders', 'scene', 'fight', 'debrief'):
        _need(w.team, 'its team is missing')
    if w.screen in ('scene', 'fight'):
        _need(w.here(), 'its scene is not in this game')
    _need((w.screen == 'fight') == bool(w.fight), 'its fight is missing')
    if w.hold:                                                  # 0.4.8: a card that waits for your word on a Smile is a card of this scene
        cmd, w.hold, hold = w.hold['cmd'], None, w.hold
        _need(cmd in [c for _, c in w.options()] and isinstance(hold['given'], list) and isinstance(hold['lines'], list), 'the card that waits is not in this scene')
        w.hold = hold
    # what the window and the rules ask of it on the first frame
    w.options(), w.card_options(), w.plate_key(), name_of(w)
    for v in w.team:
        for k in ('name', 'class', 'level', 'ac', 'hp', 'max_hp', 'stars', 'spares', 'smiles', 'frowns', 'down', 'scores', 'skills', 'saves', 'weapon'):
            v[k]
        _need(all(isinstance(v[k], int) for k in ('level', 'ac', 'hp', 'max_hp', 'stars', 'spares', 'smiles', 'frowns')), "a Volunteer's file is changed")
    said = state.get('said') if state is not j else None
    said = [str(x) for x in said[-SAID:]] if isinstance(said, list) else []
    return w, (said or w.log[-SAID:] or story(w))


def world_from(state):
    """(a new World, its story text), or SaveRefused with a sentence for the player."""
    try:
        return _build(state)
    except SaveRefused:
        raise
    except Exception as e:                                      # a part missing or changed, wherever it is
        raise SaveRefused('That save could not be read: a part of it is missing or changed (%s).' % e.__class__.__name__)


class Shelf(object):
    """The saves on this PC."""
    OLD = ('clearance.json', 'clearance_autosave.json')         # F5 and the debrief autosave of 0.4.2 and before

    def __init__(self, folder):
        self.folder = folder
        self.kit = savekit.SaveKit(folder, game='clearance', version=VERSION)
        self.unread = 0                                         # files here that cannot be opened (kept, never deleted)

    # ---- keeping
    def _slot(self, w):
        if not getattr(w, 'campaign', ''):
            w.campaign = self.kit.new_slot(who(w))              # a slot of its own: two volunteers never share a file
        return w.campaign

    def keep(self, w, said=None):
        """F5: the player's own save of this campaign."""
        return self.kit.save(self._slot(w), state_of(w, said), name_of(w))

    def autokeep(self, w, said=None):
        """The game's own save of this campaign, after every card."""
        return self.kit.autosave(state_of(w, said), name_of(w), key=self._slot(w))

    # ---- opening
    def _open(self, slot):
        state, info = self.kit.load(slot, check=lambda st, _v: world_from(st))
        w, said = world_from(state)
        w.campaign = self._campaign(slot)
        return w, said, info

    def open_kept(self, w):
        """F9: this campaign's F5 save. None when F5 was never pressed in it."""
        slot = getattr(w, 'campaign', '')
        if not slot or not (os.path.exists(self.kit.path(slot)) or os.path.exists(self.kit.path(slot) + '.bak')):
            return None
        return self._open(slot)

    def carry_on(self, campaign):
        """The first screen: the newer of the campaign's two files; if that one is no good, the other."""
        said = None
        for slot in self._files(campaign):
            try:
                return self._open(slot)
            except SaveRefused as no:
                said = said or no
        raise said or SaveRefused('That save could not be read.')

    def _campaign(self, slot):
        pre = savekit.AUTO + '-'
        return slot[len(pre):] if slot.startswith(pre) else slot

    def _files(self, campaign):
        got = [i for i in (self.kit.info(campaign), self.kit.info(self.kit.auto_slot(campaign))) if i]
        return [i.slot for i in sorted(got, key=lambda i: -i.saved_at)]

    def campaigns(self):
        """[(campaign, its name, when)] newest first, for Continue."""
        self.take_in_old()
        best, bad = {}, set()
        for i in self.kit.slots(bad=True):                      # newest first
            c = self._campaign(i.slot)
            if not i.ok:                                        # the backup behind it may still be good
                try:
                    _, i = self.kit.load(i.slot)
                except SaveRefused:
                    bad.add(c)
                    continue
            if c not in best or i.saved_at > best[c].saved_at:
                best[c] = i
        self.unread = len(bad - set(best)) + sum(os.path.exists(os.path.join(self.folder, f)) for f in self.OLD)
        return [(c, i.label, i.when()) for c, i in sorted(best.items(), key=lambda ci: -ci[1].saved_at)]

    def take_in_old(self):
        """The two files of 0.4.2 become a campaign's own save and the game's own. The old files stay, renamed."""
        home = {}                                               # one game's F5 and autosave are one campaign: they share a seed and a name
        for f in self.OLD:
            old = os.path.join(self.folder, f)
            if not os.path.exists(old):
                continue
            try:
                with open(old, encoding='utf-8') as h:
                    w, said = world_from(json.load(h))
                if not can_keep(w):
                    raise SaveRefused('There is no volunteer in that save yet.')
                then = os.path.getmtime(old)
                kit = savekit.SaveKit(self.folder, 'clearance', VERSION, clock=lambda then=then: then)     # it keeps its own day
                w.campaign = home.get((w.seed, who(w)), '')
                slot = home[(w.seed, who(w))] = self._slot(w)
                kit.adopt(old, slot if f == self.OLD[0] else kit.auto_slot(slot), state_of(w, said), name_of(w))
            except (SaveRefused, OSError, ValueError):
                continue                                        # left where it is, untouched
