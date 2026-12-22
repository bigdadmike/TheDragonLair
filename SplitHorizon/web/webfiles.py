"""webfiles.py - a game's saves folder kept in the browser's own storage (web-common, 2026-12-20).

On pgtk the browser copy runs the PC window itself, and that window saves to files the way the PC does (F5, slots,
Save as, prefs). A page's files are gone when it reloads, so this copies the folder's small text files into
localStorage after they change, and puts them back when the page opens. Outside a browser it does nothing.
"""
import os
import time

import websave

_SEEN = {}
_TOLD = set()
LOST = 'The saves kept in this browser could not be read. A copy is set aside, and the game starts without them.'
NO_COPY = 'The saves kept in this browser could not be read, and there is no room for a copy of them. The next save takes their place.'
NOT_KEPT = 'This browser is NOT keeping your saves. They will be gone when you close or reload this page.'


def tell(words):
    """In the browser's own box: the game's window is the PC's, and has no place for a page's troubles. Once each."""
    if words in _TOLD:
        return
    _TOLD.add(words)
    try:
        websave.WIN.alert(words)
    except Exception:
        print('webfiles:', words)


def _key(game):
    return 'files:' + game


def restore(game, folder):
    os.makedirs(folder, exist_ok=True)
    torn, data = websave.unread(_key(game)), websave.get(_key(game))
    if torn is not None or not isinstance(data, (dict, type(None))):        # not ours to read: kept aside before the next save goes over it
        try:
            websave.WIN.localStorage.setItem(websave.PREFIX + _key(game) + ':bad', torn if torn is not None else websave.json.dumps(data))
            websave.clear(_key(game))
            tell(LOST)
        except Exception as e:                                              # no room for a copy: say that, and leave the old text where it is
            print('webfiles: could not set it aside', e)
            tell(NO_COPY)
        data = None
    n = 0
    for name, text in (data or {}).items():
        if not isinstance(text, str) or '/' in name or '\\' in name or name.startswith('.'):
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
    if websave.put(_key(game), data):
        _TOLD.discard(NOT_KEPT)
    elif data:
        tell(NOT_KEPT)
