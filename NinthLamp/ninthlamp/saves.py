"""saves.py - a game kept, and brought back (Duet, GEM-521, 0.15.3). No window here: the PC and the browser copy can both use it.

  state_of(w)        the running game as plain data
  world_from(state)  a NEW world made from that data, checked first. The running game is never touched: if the data is no
                     good it raises SaveRefused with a sentence for the player, and the dice and the difficulty go back
  Shelf(folder)      the saves on this PC, one slot a company, through the studio's shared kit (savekit.py, taken as it is):
                     written beside the old file and swapped in, the one before kept as a backup, never a crash on a bad file

A company has two files: the one the player keeps with F5, and the one the game keeps by itself. The game's own never
writes over the player's.
"""
import json
import os
import time

from . import VERSION, looks, rng, rules, savekit, world
from .savekit import SaveRefused  # noqa: F401  (the window asks for it here)

KEYS = ('map_id', 'x', 'y', 'facing', 'flags', 'played', 'items', 'steps', 'since_send', 'sends', 'dark_on', 'scene', 'talking', 'over',
        'last_journal', 'style', 'own_dice')                    # what 0.15.2 kept, by the same names, so its saves open here
LATER = ('company', 'dark_since_scene', 'dark_last', 'dark_a', 'dark_b', 'own_fight', 'began', 'felled', 'grow_now')  # kept since 0.15.3; a save without them is a good save
STAGES = ('pick', 'choose', 'after')                            # a scene can be opened in these; a fight is never saved


def can_keep(w):
    """A moment that can be saved: not in a fight, and not while a price is being chosen."""
    return not w.fight and not (w.scene and w.scene.get('Stage') in ('choose', 'fight'))


def state_of(w):
    d = {k: getattr(w, k) for k in KEYS}
    d.update((k, getattr(w, k)) for k in LATER if hasattr(w, k))
    d['party'] = w.party
    d['chapter'] = w.chapter                                    # NL-43: a save knows its chapter
    d['journal'] = {'lines': w.journal.lines, 'unnoticed': w.journal.unnoticed, 'next': w.journal._next}
    d['heard'] = {k: sorted(v) for k, v in w.__dict__.get('_heard', {}).items()}
    if rng.started() and not rng.is_pushed():
        d['dice'] = rng.state()                                 # so that "Carry on" goes on with the same dice
    return d


def _need(ok, what):
    if not ok:
        raise SaveRefused('That save could not be read: %s.' % what)


def _build(d):
    _need(isinstance(d, dict), 'it is not a Ninth Lamp save')
    _need(isinstance(d.get('party'), list) and d['party'] and all(isinstance(h, dict) and h.get('Name') for h in d['party']), 'its company is missing')
    _need(isinstance(d.get('journal'), dict) and isinstance(d['journal'].get('lines'), list), 'its journal is missing')
    ch = d.get('chapter', 'ch01')
    _need(isinstance(ch, str) and os.path.basename(ch) == ch and os.path.exists(os.path.join(world.STORY, '%s-map.json' % ch)), 'its chapter is not in this game')
    d = json.loads(json.dumps(d))                               # our own copy: nothing in the save is shared with a running game
    # the chapter opens on copies: its first scene may change a hero (chapter 9 strikes a name), and that has already happened once
    w = world.World(chapter=ch, heroes=json.loads(json.dumps(d['party'])), style=d.get('style', 'thick'), own_dice=d.get('own_dice', False))
    for k in KEYS + LATER:
        if k in d:
            setattr(w, k, d[k])
    w.party = d['party']
    if not isinstance(d.get('began'), dict) or not all(isinstance(n, int) for n in d['began'].values()):
        w.began = {}                                            # a save of 0.15.10 or before
    if not isinstance(d.get('felled'), dict) or not all(isinstance(n, int) for n in d['felled'].values()):
        w.felled = {}
    w.journal.lines, w.journal.unnoticed = d['journal']['lines'], d['journal'].get('unnoticed', [])
    w.journal._next = d['journal'].get('next', max([l['Id'] for l in w.journal.lines] or [0]) + 1)
    w._heard = {k: set(v) for k, v in d.get('heard', {}).items()}
    w._light_cache = {}
    w.fight = None
    if '' in w.flags:                                           # GEM-520: before 0.15.3 "ask the MILLER" set a flag with no name
        w.flags = ['ask-gwilym' if f == '' else f for f in w.flags if f != '' or 'ask-gwilym' not in w.flags]
    # does this game still have the place and the scene the save stands in?
    _need(w.map_id in w.data['Maps'], 'its map is not in this game')
    _need(isinstance(w.x, int) and isinstance(w.y, int) and w.ch(w.x, w.y) is not None, 'it stands off the map')
    if w.scene:
        _need(w.scene.get('Id') in w.scenes, 'its scene is not in this game')
        _need(w.scene.get('Stage') in STAGES, 'it was made in the middle of a fight')
        nxt = w.scene.get('Next')
        _need(not nxt or nxt == 'end' or nxt in w.scenes, 'the scene after it is not in this game')
        w.scene_text(), w.replies()                             # what the window asks on its first frame
    w.where(), w.count_line(), w.lit_set(), w.people(), w.known_words()
    for h in w.party:
        h['Level'], h['Hp'], h['MaxHp'], h['Abilities'], h['Class'], h['Species'], h['Threads'], w.journal.memories(h['Name'])
    return w


def world_from(state):
    """A new world from a save's data, or SaveRefused. Whatever happens, the running game, its dice and its difficulty stay."""
    dice, style = (rng.state() if rng.started() and not rng.is_pushed() else None), rules.STYLE
    try:
        return _build(state)
    except SaveRefused:
        raise
    except Exception as e:                                      # a part missing or changed, wherever it is
        raise SaveRefused('That save could not be read: a part of it is missing or changed (%s).' % e.__class__.__name__)
    finally:
        rules.STYLE = style                                     # the window sets it when it takes the new world
        if dice:
            rng.init(dice['Seed'], dice['Draws'])


def name_of(w):
    """'Maren's company. Chapter 4, The Man on the Bridge': what a save is called on the first screen."""
    n = int(w.chapter[2:]) if w.chapter[2:].isdigit() else 1
    part = '%s %d' % ('Interlude' if w.chapter.startswith('in') else 'Chapter', n)
    at = 'the end' if w.over else (w.scenes[w.scene['Id']]['Name'] if w.scene else w.m()['Name'])
    who = w.party[0]['Name']
    return '%s\'%s company. %s, %s' % (who, '' if who.endswith('s') else 's', part, at)


class Shelf(object):
    """The saves on this PC."""
    OLD = 'quick.json'                                          # the one save slot of 0.15.2 and before

    def __init__(self, folder):
        self.folder = folder
        self.kit = savekit.SaveKit(folder, game='ninth-lamp', version=VERSION)
        self.unread = 0                                         # files here that cannot be opened (kept, never deleted)

    # ---- keeping
    def new_company(self, w):
        w.company = self.kit.new_slot(w.party[0]['Name'])       # a slot of its own: two companies never share a file

    def _slot(self, w):
        if not getattr(w, 'company', ''):
            self.new_company(w)
        return w.company

    def keep(self, w):
        """F5: the player's own save of this company."""
        slot = self._slot(w)
        return self.kit.save(slot, state_of(w), name_of(w))

    def autokeep(self, w):
        """The game's own save of this company."""
        slot = self._slot(w)
        return self.kit.autosave(state_of(w), name_of(w), key=slot)

    # ---- opening
    def _open(self, slot):
        state, info = self.kit.load(slot, check=lambda st, _v: world_from(st))
        w = world_from(state)
        w.company = self._company(slot)
        return w, state.get('dice'), info

    def open_kept(self, w):
        """F9: this company's F5 save. None when F5 was never pressed."""
        slot = getattr(w, 'company', '')
        if not slot or not (os.path.exists(self.kit.path(slot)) or os.path.exists(self.kit.path(slot) + '.bak')):
            return None
        return self._open(slot)

    def carry_on(self, company):
        """The first screen: the newer of the company's two files; if that one is no good, the other."""
        said = None
        for slot in self._files(company):
            try:
                return self._open(slot)
            except SaveRefused as no:
                said = said or no
        raise said or SaveRefused('That save could not be read.')

    def _company(self, slot):
        pre = savekit.AUTO + '-'
        return slot[len(pre):] if slot.startswith(pre) else slot

    def _files(self, company):
        got = [i for i in (self.kit.info(company), self.kit.info(self.kit.auto_slot(company))) if i]
        return [i.slot for i in sorted(got, key=lambda i: -i.saved_at)]

    def companies(self):
        """[(company, its name, when)] newest first, for "Carry on"."""
        self.take_in_old()
        best, bad = {}, set()
        for i in self.kit.slots(bad=True):                      # newest first
            c = self._company(i.slot)
            if not i.ok:                                        # the backup behind it may still be good
                try:
                    _, i = self.kit.load(i.slot)
                except SaveRefused:
                    bad.add(c)
                    continue
            if c not in best or i.saved_at > best[c].saved_at:
                best[c] = i
        self.unread = len(bad - set(best)) + os.path.exists(os.path.join(self.folder, self.OLD))
        self.last = {c: i.saved_at for c, i in best.items()}
        return [(c, i.label, i.when() + self.who_else(i.slot)) for c, i in sorted(best.items(), key=lambda ci: -ci[1].saved_at)]

    # ---- the company you are still making (0.18.3, Oracle's done-list 31: a new player's first ten minutes survive a closed window)
    MAKING = 'making-'

    def keep_making(self, setup, mark=''):
        """The pages of making a company, as they stand, in a small file of their own. Returns its mark."""
        mark = mark or '%s%x' % (self.MAKING, int(time.time() * 1000))
        path = os.path.join(self.folder, mark + '.json')
        try:
            os.makedirs(self.folder, exist_ok=True)
            with open(path + '.new', 'w', encoding='utf-8') as h:
                json.dump({'game': 'ninth-lamp', 'version': VERSION, 'setup': setup}, h, ensure_ascii=False)
            os.replace(path + '.new', path)
        except OSError as no:
            raise SaveRefused('The company you are making could not be kept (%s).' % (no.strerror or 'the disk said no'))
        return mark

    def making(self, mark):
        """Those pages again, on the seat they were left at."""
        try:
            with open(os.path.join(self.folder, os.path.basename(mark) + '.json'), encoding='utf-8') as h:
                got = json.load(h)['setup']
            st = looks.new_setup()
            st.update((k, got[k]) for k in st if k in got)
            _need(len(st['Seats']) == 4 and st['Seat'] in range(4) and st['Style'] in [k for k, _, _ in looks.STYLES] and st['Dice'] in [k for k, _ in looks.DICE], 'a part of it is missing')
            looks.build_party(st)                                   # it can set out as it stands
            st['Step'], st['Row'] = 'seats', min(max(0, int(st['Row'])), len(looks.seat_rows(st['Seats'][st['Seat']])))
            return st
        except SaveRefused:
            raise
        except Exception as e:
            raise SaveRefused('The company you were making could not be read (%s). The file stays where it is.' % e.__class__.__name__)

    def on_the_shelf(self):
        """The half made and the ones on the road in one list, the last one you touched first: Enter goes on with that one."""
        road, half = self.companies(), self.makings()
        at = {m: os.path.getmtime(os.path.join(self.folder, m + '.json')) for m, _, _ in half}
        at.update(self.last)
        return sorted(half + road, key=lambda r: -at[r[0]])

    def makings(self):
        """[(mark, what it is called, where it stands)] newest first, for the first screen. One that cannot be read is left out, and left alone."""
        out = []
        try:
            files = [f for f in os.listdir(self.folder) if f.startswith(self.MAKING) and f.endswith('.json')]
            files.sort(key=lambda f: -os.path.getmtime(os.path.join(self.folder, f)))
        except OSError:
            return []
        for f in files:
            try:
                st = self.making(f[:-5])
                when = time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(os.path.join(self.folder, f))))
            except (SaveRefused, OSError):
                continue
            n = [str(s['Name'])[:14] for s in st['Seats']]
            out.append((f[:-5], 'The company you were making: %s, %s, %s and %s' % tuple(n), '%s   At hero %d of 4. They have not set out yet.' % (when, st['Seat'] + 1)))
        return out

    def made(self, mark):
        """They have set out, and are kept as a company from now on: the pages go."""
        try:
            os.remove(os.path.join(self.folder, os.path.basename(mark) + '.json'))
        except OSError:
            pass

    def who_else(self, slot):
        """0.18.2 (hand-play: three "Galen's company. Chapter 6, Morning At The Fourteenth" one under another): '   Level 5, Master, with Elspet, Celyn and Idwal'."""
        try:
            d = self.kit.load(slot)[0]
            names = [str(h['Name'])[:14] for h in d['party'][1:]]
            style = {'story': 'Story', 'thick': 'In the thick of it', 'master': 'Master'}[d['style']]
            return '   Level %d, %s%s' % (d['party'][0]['Level'], style, ', with %s and %s' % (', '.join(names[:-1]), names[-1]) if len(names) > 1 else '')
        except Exception:
            return ''

    def take_in_old(self):
        """A save from 0.15.2 or before (saves/quick.json) becomes a company's own save. The old file stays, renamed."""
        old = os.path.join(self.folder, self.OLD)
        if not os.path.exists(old):
            return False
        try:
            with open(old, encoding='utf-8') as h:
                d = json.load(h)
            w = world_from(d)
            then = os.path.getmtime(old)
            kit = savekit.SaveKit(self.folder, 'ninth-lamp', VERSION, clock=lambda: then)      # it keeps its own day
            self.new_company(w)
            st = state_of(w)
            st.pop('dice', None)                                # the old game did not keep them
            kit.adopt(old, w.company, st, name_of(w))
            return True
        except (SaveRefused, OSError, ValueError):
            return False                                        # left where it is, untouched
