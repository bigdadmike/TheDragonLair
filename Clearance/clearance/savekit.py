"""savekit: one way to save a game, for every Simulacrum Studios game. Standard library only. No window.

GEM-610 (Oracle, 12-21-2026), from five save faults Duet's reviews found five times over:
a new game wrote over the old one, there was no autosave, a save was written in place,
a damaged or newer save closed the game, and nothing was said to the player.

What the kit promises:
  1. Named slots. Two heroes with one name never share a file (new_slot gives each its own).
  2. A new game never writes over a slot without the game asking first (would_overwrite).
  3. Autosaves live in their own slots, apart from the player's saves.
  4. A save is written beside the old file and swapped in; the save before it is kept as a backup.
  5. A save that is empty, cut off, changed, from another game or from a newer version is refused in
     plain words (SaveRefused). The running game is not touched, and nothing on disk is lost.
     A damaged save falls back to its backup when the backup is good, and says so.
  6. Nothing is deleted. A removed slot goes to a _Delete folder beside the saves.

The game gives the kit a plain dict (lists, dicts, text, numbers, true/false, None) and gets the same dict back.

    kit = SaveKit(folder, game="ninth-lamp", version="0.15.3")
    kit.autosave(state, label="Chapter 4, the Lamp Stair")          # at every safe point
    kit.save("anna-3f2a", state, label="Anna, level 4")             # the player's own save
    info = kit.newest()                                              # for Continue on the title
    try:
        state, info = kit.load(info.slot, check=my_check)            # my_check raises SaveRefused, or returns
    except SaveRefused as no:
        show(str(no))                                                # plain words; the game carries on
"""
import hashlib
import json
import os
import re
import time
import uuid

KIT = 1                     # the envelope's own format number
AUTO = "auto"               # the name every autosave slot starts with


class SaveRefused(Exception):
    """A save the kit will not open or write. str() is a sentence for the player."""


class SlotInfo:
    def __init__(self, slot, path, label="", saved_at=0.0, version="", auto=False, ok=True, why="", from_backup=False):
        self.slot, self.path, self.label, self.saved_at, self.version = slot, path, label, saved_at, version
        self.auto, self.ok, self.why, self.from_backup = auto, ok, why, from_backup

    def when(self):
        """The time of the save in the player's own clock, for a Continue button."""
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(self.saved_at)) if self.saved_at else ""

    def __repr__(self):
        return "SlotInfo(%r, %r, %s%s)" % (self.slot, self.label, self.when(), "" if self.ok else ", " + self.why)


def version_key(v):
    """'0.15.2' -> (0, 15, 2); '0.7.15-r4' -> (0, 7, 15, 4). Words are ignored, so versions compare as numbers."""
    return tuple(int(n) for n in re.findall(r"\d+", str(v)))


def _digest(state_text):
    return hashlib.sha256(state_text.encode("utf-8")).hexdigest()


def _slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return s[:40] or "save"


class SaveKit:
    def __init__(self, folder, game, version, ext=".save.json", clock=time.time):
        self.folder, self.game, self.version, self.ext, self.clock = folder, game, str(version), ext, clock

    # ---------- names ----------
    def path(self, slot):
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", slot or ""):
            raise SaveRefused("That save name can't be used: %r." % slot)
        return os.path.join(self.folder, slot + self.ext)

    def new_slot(self, name):
        """A slot name no other save has: the name, tidied, and a short id. Two heroes called Anna get two files."""
        name = _slug(name)
        if name.startswith(AUTO):                       # "Automaton": that start is the autosaves' own, so go round it
            name = "x-" + name
        while True:
            slot = "%s-%s" % (name, uuid.uuid4().hex[:4])
            if not os.path.exists(self.path(slot)):
                return slot

    def auto_slot(self, key=""):
        """The autosave slot for one hero, company or city (key), apart from every player's save."""
        return AUTO + ("-" + _slug(key) if key else "")

    # ---------- looking ----------
    def info(self, slot):
        """What is in a slot, without handing over the game inside. None when there is no such slot."""
        p = self.path(slot)
        if not os.path.exists(p):
            return None
        try:
            env, _ = self._read(p)
            return SlotInfo(slot, p, env.get("label", ""), env.get("saved_at", 0.0), env.get("version", ""), bool(env.get("auto")))
        except SaveRefused as no:
            return SlotInfo(slot, p, saved_at=os.path.getmtime(p), auto=slot.startswith(AUTO), ok=False, why=str(no))

    def slots(self, autos=True, bad=False):
        """Every save here, newest first. bad=True also lists the ones that can't be read, with why."""
        out = []
        if os.path.isdir(self.folder):
            for f in os.listdir(self.folder):
                if f.endswith(self.ext):
                    i = self.info(f[:-len(self.ext)])
                    if i and (i.ok or bad) and (autos or not i.auto):
                        out.append(i)
        return sorted(out, key=lambda i: -i.saved_at)

    def newest(self):
        """The save a Continue button should open: the newest good one, the player's or an autosave."""
        s = self.slots()
        return s[0] if s else None

    def would_overwrite(self, slot):
        """Ask this before a new game or a save takes a slot. A SlotInfo means: ask the player first."""
        return self.info(slot)

    # ---------- writing ----------
    def save(self, slot, state, label="", auto=False):
        """Write beside the old file, then swap. The save before this one is kept as the backup."""
        p = self.path(slot)
        try:
            text = json.dumps(state, sort_keys=True, ensure_ascii=False)
        except (TypeError, ValueError) as e:
            raise SaveRefused("The game could not be saved: something in it can't be written down (%s)." % e)
        env = {"savekit": KIT, "game": self.game, "version": self.version, "slot": slot, "label": label,
               "saved_at": self.clock(), "auto": bool(auto), "check": _digest(text), "state": json.loads(text)}
        tmp = p + ".tmp-%s" % uuid.uuid4().hex[:6]
        try:
            os.makedirs(self.folder, exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(env, f, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            with open(tmp, encoding="utf-8") as f:      # read it back before it replaces anything
                back = json.load(f)
            if _digest(json.dumps(back["state"], sort_keys=True, ensure_ascii=False)) != env["check"]:
                raise OSError("the file did not read back as written")
            if os.path.exists(p):
                try:
                    self._read(p)                       # only a good save is worth keeping as the backup
                    os.replace(p, p + ".bak")
                except SaveRefused:                     # a wreck is not a backup, but it is not destroyed either
                    os.replace(p, self._discard_path(os.path.basename(p)))
            os.replace(tmp, p)
        except OSError as e:
            try:
                if os.path.exists(tmp):
                    os.replace(tmp, self._discard_path(os.path.basename(tmp)))
            except OSError:
                pass
            raise SaveRefused("The game could not be saved (%s). Your last save is untouched." % (e.strerror or e))
        return SlotInfo(slot, p, label, env["saved_at"], self.version, bool(auto))

    def autosave(self, state, label="", key=""):
        return self.save(self.auto_slot(key), state, label, auto=True)

    # ---------- reading ----------
    def _read(self, p):
        try:
            with open(p, encoding="utf-8") as f:
                raw = f.read()
        except (OSError, UnicodeDecodeError) as e:
            raise SaveRefused("That save could not be read (%s)." % (getattr(e, "strerror", None) or "it is not text"))
        if not raw.strip():
            raise SaveRefused("That save is empty.")
        try:
            env = json.loads(raw)
        except ValueError:
            raise SaveRefused("That save could not be read. It looks cut off or damaged.")
        if not isinstance(env, dict) or "state" not in env or "check" not in env:
            raise SaveRefused("That file is not a save from this game.")
        if env.get("game") != self.game:
            raise SaveRefused("That save belongs to another game (%s)." % env.get("game", "unknown"))
        if env.get("savekit", 0) > KIT:
            raise SaveRefused("That save was made by a newer version of the game. Update the game to open it.")
        text = json.dumps(env["state"], sort_keys=True, ensure_ascii=False)
        if _digest(text) != env["check"]:
            raise SaveRefused("That save could not be read. It has been changed or damaged.")
        if version_key(env.get("version", "0")) > version_key(self.version):
            raise SaveRefused("That save was made by a newer version of the game (%s; this is %s). Update the game to open it." % (env.get("version"), self.version))
        return env, env["state"]

    def load(self, slot, check=None, upgrade=None):
        """(state, SlotInfo). Raises SaveRefused with a sentence for the player; nothing is changed when it does.

        check(state, saved_version): the game's own look at the save BEFORE it touches the running game
            (does the scene still exist, is the map there). It raises SaveRefused or returns.
        upgrade(state, saved_version) -> state: fills an older save in from a fresh game. Called only for an older version.
        A damaged save falls back to its backup; info.from_backup is then True and info.why says so.
        """
        p = self.path(slot)
        if not os.path.exists(p) and not os.path.exists(p + ".bak"):
            raise SaveRefused("There is no save called %s." % slot)
        tried = []
        for cand, is_bak in ((p, False), (p + ".bak", True)):
            if not os.path.exists(cand):
                continue
            try:
                env, state = self._read(cand)
                saved = env.get("version", "0")
                if upgrade is not None and version_key(saved) < version_key(self.version):
                    state = upgrade(state, saved)
                if check is not None:
                    check(state, saved)
                why = ("The newest save could not be read, so this is the one before it." if is_bak else "")
                return state, SlotInfo(slot, cand, env.get("label", ""), env.get("saved_at", 0.0), saved, bool(env.get("auto")), True, why, is_bak)
            except SaveRefused as no:
                tried.append(str(no))
            except Exception as e:                      # the game's own check or upgrade fell over: still a refusal, never a crash
                tried.append("That save could not be used (%s)." % (e.__class__.__name__))
        raise SaveRefused(tried[0])

    # ---------- removing (nothing is deleted) ----------
    def _discard_path(self, name):
        d = os.path.join(self.folder, "_Delete")
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, "%s.%s" % (name, time.strftime("%Y%m%d-%H%M%S", time.localtime(self.clock()))))

    def remove(self, slot):
        """Take a slot out of the list. The file and its backup move to _Delete beside the saves; nothing is destroyed."""
        p = self.path(slot)
        moved = False
        for cand in (p, p + ".bak"):
            if os.path.exists(cand):
                os.replace(cand, self._discard_path(os.path.basename(cand)))
                moved = True
        return moved

    def adopt(self, old_path, slot, state, label=""):
        """Bring a save from before the kit into it: the game reads its old file its old way and hands the dict over.
        The old file is kept, renamed with .pre-savekit, so the old game can still be put back."""
        info = self.save(slot, state, label)
        if os.path.exists(old_path):
            os.replace(old_path, old_path + ".pre-savekit")
        return info
