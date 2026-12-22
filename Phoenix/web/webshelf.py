# The game's saves folder, kept in the browser. The game writes files, as it does on a PC (phoenix/saves.py, savekit.py);
# this copies the folder into the page's own storage when it changes, and puts it back when the page opens.
import json
import os
import re

import websave

KEY = 'phoenix:files'
GOOD = re.compile(r'^[A-Za-z0-9_.-]{1,80}\.json$')         # not the .bak files: a browser keeps all or nothing, and has little room
FORMAT = 'rift-shelf'
LOST = 'The saves kept in this browser could not be read. A copy is set aside.'
NO_COPY = 'The saves kept in this browser could not be read, and there is no room for a copy of them. The next save takes their place.'


class Shelf(object):
    def __init__(self, folder):
        self.folder, self.seen, self.refused, self.lost = folder, None, False, ''      # lost: the sentence to say
        os.makedirs(folder, exist_ok=True)
        kept, raw = websave.get(KEY), self.raw()
        if raw and not (kept is not None and self.put_back(kept)):      # it is cut short, or holds nothing of ours
            if websave.put_raw(KEY + ':bad', raw):       # set aside, so the next visit does not trip on it
                websave.clear(KEY)
                self.lost = LOST
            else:                                        # no room for a copy: the old text stays where it is
                self.lost = NO_COPY
        elif not raw and websave.WIN is not None:
            self.refused = not websave.put(KEY + ':test', 1)
            websave.clear(KEY + ':test')
        self.seen = self.stamp()

    def raw(self):
        try:
            t = websave.WIN.localStorage.getItem(websave.PREFIX + KEY)
            return '' if t is None or str(t) in ('null', 'undefined') else str(t)
        except Exception:
            return ''

    def names(self):
        return sorted(n for n in os.listdir(self.folder) if GOOD.match(n) and os.path.isfile(os.path.join(self.folder, n)))

    def stamp(self):
        out = []
        for n in self.names():
            s = os.stat(os.path.join(self.folder, n))
            out.append((n, s.st_size, s.st_mtime_ns, s.st_ino))
        return out

    def files(self):
        out = {}
        for n in self.names():
            try:
                with open(os.path.join(self.folder, n), encoding='utf-8') as h:
                    out[n] = h.read()
            except (OSError, UnicodeDecodeError):
                pass
        return out

    def whole(self):
        return {'format': FORMAT, 'files': self.files()}

    def put_back(self, obj, only_shifts=False):
        """True when there was at least one file in it that belongs here. Nothing is written otherwise."""
        f = obj.get('files') if isinstance(obj, dict) and obj.get('format') == FORMAT else None
        if not isinstance(f, dict):
            return False
        good = dict((n, t) for n, t in f.items() if isinstance(n, str) and isinstance(t, str) and GOOD.match(n) and not (only_shifts and n == 'settings.json'))
        for n, t in good.items():
            with open(os.path.join(self.folder, n), 'w', encoding='utf-8') as h:
                h.write(t)
        return bool(good)

    def tick(self):
        """Something was saved: keep it. Returns a sentence when the browser will not."""
        now = self.stamp()
        if now == self.seen:
            return None
        self.seen = now
        ok = websave.WIN is None or websave.put(KEY, self.whole())
        first, self.refused = (not ok and not self.refused), not ok
        return "This browser is NOT keeping your game. Use Save file to keep it." if first else None
