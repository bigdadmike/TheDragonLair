"""GRINDLINE 0.7.16: a start-up log and a watchdog (GEM-613 item 17).

On 12-21 the game was seen stuck on its loading screen on Windows and nothing said where. From this build every
start writes boot.log beside the game (the one before is kept as boot.prev.log):

  - one line for each loading stage, with the seconds since the start;
  - if the start-up has not reached the title screen, every 60 seconds the watchdog writes where every thread of
    the program is standing (Python's faulthandler), so a stuck start-up names its own line of code;
  - "title reached" once the main loop is turning, after which the watchdog is switched off.

Nothing here touches the game's rules or its window. Every call is wrapped: a log that cannot be written is skipped.
"""
import faulthandler
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
_ST = {"fh": None, "t0": time.monotonic(), "last": "", "done": False, "armed": False}
WATCH_S = 60


def _open():
    if _ST["fh"] is not None or _ST["done"]:
        return _ST["fh"]
    try:
        path = os.path.join(HERE, "boot.log")
        if os.path.isfile(path):
            try:
                os.replace(path, os.path.join(HERE, "boot.prev.log"))
            except OSError:
                pass
        fh = open(path, "w", encoding="utf-8", buffering=1)
        _ST["fh"] = fh
        ver = ""
        try:
            ver = open(os.path.join(HERE, "VERSION.txt"), encoding="utf-8").read().strip()
        except OSError:
            pass
        fh.write(f"GRINDLINE {ver} start {time.strftime('%Y-%m-%d %H:%M:%S')} python {sys.version.split()[0]} "
                 f"{sys.platform} args {' '.join(sys.argv[1:])}\n")
    except Exception:
        _ST["fh"] = None
    return _ST["fh"]


def mark(stage):
    """Write one line: seconds since start, then the stage. The same stage twice in a row is written once."""
    stage = str(stage or "").strip()
    if not stage or stage == _ST["last"] or _ST["done"]:
        return
    _ST["last"] = stage
    fh = _open()
    if fh is None:
        return
    try:
        fh.write(f"{time.monotonic() - _ST['t0']:7.1f}s  {stage}\n")
    except Exception:
        pass


def arm():
    """Start the watchdog: while the start-up is not finished, dump every thread's position each WATCH_S seconds."""
    fh = _open()
    if fh is None or _ST["armed"]:
        return False
    try:
        faulthandler.enable(file=fh, all_threads=True)          # a hard crash (access violation) is written too
        faulthandler.dump_traceback_later(WATCH_S, repeat=True, file=fh, exit=False)
        _ST["armed"] = True
        mark(f"watchdog on: if this start-up stalls, the place is written here every {WATCH_S} s")
    except Exception:
        return False
    return True


def reached_title():
    """The main loop is turning: stop the watchdog and close the log."""
    if _ST["done"]:
        return
    mark("title reached: main loop is turning")
    try:
        faulthandler.cancel_dump_traceback_later()
    except Exception:
        pass
    _ST["done"] = True


def install(g):
    """Call reached_title() from the first frames of the main loop (not from start-up code)."""
    orig_update = g.get("update")
    if not callable(orig_update) or getattr(orig_update, "_bootlog0716", False):
        return False
    n = {"frames": 0}

    def _upd(*a, **kw):
        if not _ST["done"]:
            n["frames"] += 1
            if n["frames"] >= 3:
                reached_title()
        return orig_update(*a, **kw)
    _upd._bootlog0716 = True
    g["update"] = _upd
    return True
