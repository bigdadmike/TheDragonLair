"""own.py - a figure for a hero the player built: Ashfall's own 32 by 32 portrait (ashfall/form.py), cut out of its backdrop and
stood on a base. Before 0.4.4 a rootfolk Rover with a crown of moss stood on the table as Tally the dog, and beside Tally there were two.

The whole look is spelled in the picture's name, "own~Origin=root~Role=rover~Bark=Oak...", so a save, a fight and a page can all
say 'standee_' + it or 'face_' + it, and nothing has to be kept anywhere else."""
from ashfall import form

MARK = 'own~'
SKIP = ('Dice', 'Crit')


def name(f):
    return MARK + '~'.join('%s=%s' % (k, f[k]) for k in sorted(f) if f[k] and k not in SKIP)


def draft(d):
    """What the figure looks like so far, while it is being built: nothing yet, then the people, then the trade."""
    if not d['Origin']:
        return MARK
    f = dict(d['Form'] or form.default(d['Origin'], d['Role'] or 'rover', '', d['Stock']))
    if not d['Role']:
        f.pop('Kit', None)
    return name(f)


def _read(n):
    return dict(p.split('=', 1) for p in n.split(MARK, 1)[1].split('~') if '=' in p)


def _clear(rows):
    """The squares behind the head: everything of the backdrop's own colours that the edge of the picture reaches."""
    n, back = len(rows), {(40, 33, 27), (52, 43, 35), (110, 100, 90)}
    f = [(x, y) for x in range(n) for y in (0,)] + [(x, y) for y in range(n) for x in (0, n - 1)]
    glow = {form._mix((52, 43, 35), g, .35) for g in list(form.GLOWS.values()) + [(240, 180, 80)]}
    out = set()
    while f:
        x, y = f.pop()
        if (x, y) in out or not (0 <= x < n and 0 <= y < n) or tuple(rows[y][x]) not in back | glow:
            continue
        out.add((x, y))
        f += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return out


def _big(rows, k):
    """Every dot k times as wide and as high, as raw bytes."""
    return b''.join(b''.join(bytes(c) * k for c in row) * k for row in rows)


def _grow(cells, r):
    """A mask, r dots fatter on every side."""
    a = {(x + d, y) for x, y in cells for d in range(-r, r + 1)}
    return {(x, y + d) for x, y in a for d in range(-r, r + 1)}


def pixels(n):
    """(width, height, RGBA bytes) for standee_own~... or face_own~..., or None for nobody yet. No Pillow, so the browser can draw it too."""
    f = _read(n)
    if n.startswith('face_'):
        rows = form.grid(f) if f else [[(40, 33, 27)] * 32 for _ in range(32)]
        return 364, 364, _big([[tuple(c) + (255,) for c in row[3:29]] for row in rows[1:27]], 14)
    if not f:
        return None
    rows = form.grid(f)
    gone, S, K = _clear(rows), 128, 3                          # three dots to a square, shoulders as wide as the base
    x0, y0 = S // 2 - 16 * K, S - 32 * K
    me = {(x0 + x * K + i, y0 + y * K + j): tuple(rows[y][x]) + (255,) for y in range(32) for x in range(32) if (x, y) not in gone for i in range(K) for j in range(K)}
    card, ink = _grow(me, 2), _grow(me, 3)                     # a white die-cut edge with a thin line round it, like every other card on the table
    out = [[me.get((x, y)) or ((250, 246, 236, 255) if (x, y) in card else (60, 48, 40, 255) if (x, y) in ink else (0, 0, 0, 0)) for x in range(S)] for y in range(S)]
    return S * 4, S * 4, _big(out, 4)
