"""webfiles.py - a game's saves folder kept in the browser's own storage (web-common, 2026-12-20).

On pgtk the browser copy runs the PC window itself, and that window saves to files the way the PC does (F5, slots,
Save as, prefs). A page's files are gone when it reloads, so this copies the folder's small text files into
localStorage after they change, and puts them back when the page opens. Outside a browser it does nothing.
"""
import os
import time

import websave

_SEEN = {}


def _key(game):
    return 'files:' + game


def restore(game, folder):
    data = websave.get(_key(game)) or {}
    if not isinstance(data, dict):
        return 0
    os.makedirs(folder, exist_ok=True)
    n = 0
    for name, text in data.items():
        if '/' in name or '\\' in name or name.startswith('.'):
            continue
        try:
            with open(os.path.join(folder, name), 'w', encoding='utf-8') as h:
                h.write(text)
            n += 1
        except Exception as e:
            print('webfiles: could not restore', name, e)
    _SEEN[game] = (0.0, _stamp(folder))
    return n


def _stamp(folder):
    try:
        return tuple(sorted((f, os.path.getsize(os.path.join(folder, f)), int(os.path.getmtime(os.path.join(folder, f)) * 1000))
                            for f in os.listdir(folder) if f.endswith(('.json', '.txt', '.qsave'))))   # .qsave: F9's quicksave, so F10 works after a reload
    except OSError:
        return ()


def keep(game, folder, every=1.5):
    """Call often: when a file in the folder changed, the folder goes into localStorage (at most every `every` seconds)."""
    if not websave.ok():
        return
    last, stamp = _SEEN.get(game, (0.0, None))
    now = time.time()
    if now - last < every:
        return
    cur = _stamp(folder)
    _SEEN[game] = (now, cur)
    if cur == stamp:
        return
    data = {}
    for f, size, mt in cur:
        if size > 2000000:
            continue
        try:
            with open(os.path.join(folder, f), encoding='utf-8') as h:
                data[f] = h.read()
        except Exception:
            pass
    websave.put(_key(game), data)
