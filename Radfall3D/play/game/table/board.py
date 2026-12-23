"""board.py - the fight board's geometry: squares, height, cover, sight lines, flanking, watched squares, paths.

No dice and no character math here. Numbers are Clock's GM ruling GEM-87 section 4.1, kept in one place below.
A square is 5 feet. A unit's place is its top-left square; the pack leader stands on 2 x 2.

  .  open ground         ^  deck, one tier up        /  ramp (tier 0, joins the tiers)     g  glass shelf, one tier up
  r  under a roof        #  booth wall, full cover   P  highway pier, full cover
  =  the rim, two tiers up   J  the gantry, two tiers up   %  ramp from one tier to two   *  floor with the Glow in it   V  the valve, half   B  a low wall one tier up, half
  v  a steam grate, open ground   C  the console, half
  c  car wreck, half     b  bulkhead or low wall, half   H  hauler, full cover     k  a crate in the way, half     w  trip-wire, open ground
"""
import heapq

HALF, FULL = 2, 5            # AC (and DEX saves) behind half and full cover
FLANK = 2                    # to hit; the cover is worth nothing
HIGH = 2                     # ranged, one tier up or more; the same taken off shooting uphill
WATCH = -2                   # a held shot
DUST_FAR, DUST_HIT = 6, -2   # Dust: ranged beyond 6 squares
ASH_FAR = 5                  # Ash-Fall: heroes have half cover at 5 squares or more

BLOCK_FULL, BLOCK_HALF = '#PH', 'cbkVBC'
SOLID = BLOCK_FULL + BLOCK_HALF
TIER1, TIER2 = '^g%B', '=J'
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]


class Board:
    def __init__(self, rows):
        self.rows = [r for r in rows]
        self.h = len(rows)
        self.w = len(rows[0])

    def at(self, x, y):
        return self.rows[y][x] if 0 <= x < self.w and 0 <= y < self.h else ' '

    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def open(self, x, y):
        return self.inside(x, y) and self.at(x, y) not in SOLID

    def tier(self, x, y):
        k = self.at(x, y)
        return 2 if k in TIER2 else (1 if k in TIER1 else 0)

    def roofed(self, x, y):
        return self.at(x, y) == 'r'

    def cells(self):
        return [(x, y) for y in range(self.h) for x in range(self.w)]


def body(pos, size=1):
    x, y = pos
    return [(x + i, y + j) for i in range(size) for j in range(size)]


def dist(a, b, sa=1, sb=1):
    """Squares between two units, the short way (a diagonal is one)."""
    return min(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for p in body(a, sa) for q in body(b, sb))


def step_cost(bd, a, b):
    """One square, and one more for every tier you climb with no ramp under you."""
    up = bd.tier(*b) - bd.tier(*a)
    return 1 + (up if up > 0 and not (up == 1 and bd.at(*a) in '/%') else 0)


def _fits(bd, p, size, taken):
    return all(bd.open(*c) and c not in taken for c in body(p, size))


def reach(bd, start, steps, taken=(), size=1, through=()):
    """{square: (cost, square before it)} for every square a unit can stop on. through: friends it may walk past."""
    taken, through = set(taken), set(through)
    solid = taken - through
    best = {tuple(start): (0, None)}
    heap = [(0, tuple(start))]
    while heap:
        c, p = heapq.heappop(heap)
        if c > best[p][0]:
            continue
        for dx, dy in DIRS:
            q = (p[0] + dx, p[1] + dy)
            if not _fits(bd, q, size, solid):
                continue
            if dx and dy and not (bd.open(p[0] + dx, p[1]) or bd.open(p[0], p[1] + dy)):
                continue                                  # no squeezing between two walls corner to corner
            n = c + step_cost(bd, p, q)
            if n <= steps and (q not in best or n < best[q][0]):
                best[q] = (n, p)
                heapq.heappush(heap, (n, q))
    return {p: v for p, v in best.items() if p == tuple(start) or not any(b in taken for b in body(p, size))} | \
        {p: (v[0], v[1], True) for p, v in best.items() if p != tuple(start) and any(b in taken for b in body(p, size))}


def stops(reached):
    """Only the squares a unit may end on (reach() keeps the pass-through ones so a path can be read back)."""
    return {p: v[0] for p, v in reached.items() if len(v) == 2}


def path_to(reached, goal):
    """The squares walked, start first."""
    out, p = [], tuple(goal)
    while p is not None:
        out.append(p)
        p = reached[p][1]
    return out[::-1]


def line(a, b):
    """The squares a straight line crosses between two square centres, ends left out."""
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0)) * 4
    seen = []
    for i in range(1, n):
        p = (int(x0 + (x1 - x0) * i / n + 0.5), int(y0 + (y1 - y0) * i / n + 0.5))
        if p not in (a, b) and p not in seen:
            seen.append(p)
    return seen


def _near(p, q):
    return max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 1


def sees(bd, a, b):
    """A line of sight. Full cover blocks it, unless it is the wall one of the two is leaning out from."""
    for p in line(a, b):
        if bd.at(*p) in BLOCK_FULL and not _near(p, a) and not _near(p, b):
            return False
    return True


def sees_unit(bd, a, b, sa=1, sb=1):
    return any(sees(bd, p, q) for p in body(a, sa) for q in body(b, sb))


def _toward(b, a, o):
    """Is the thing at offset o from b on a's side of b (within 45 degrees)?"""
    dx, dy = a[0] - b[0], a[1] - b[1]
    m = (dx * dx + dy * dy) ** 0.5 * (o[0] ** 2 + o[1] ** 2) ** 0.5
    return m and (dx * o[0] + dy * o[1]) / m >= 0.70


def cover(bd, frm, to, sa=1, sb=1):
    """(AC from cover, has it any cover beside it at all) for a shot from one unit at another. Nothing at arm's length,
    and a standee on a 2 x 2 base is too big to hide."""
    if sb > 1:
        return 0, False
    a = min(body(frm, sa), key=lambda p: dist(p, to))
    got, any_ = 0, False
    for o in DIRS:
        ch = bd.at(to[0] + o[0], to[1] + o[1])
        v = FULL if ch in BLOCK_FULL else (HALF if ch in BLOCK_HALF else 0)
        if not v or ch == ' ':
            continue
        any_ = True
        if _toward(to, a, o):
            got = max(got, v)
    if dist(frm, to, sa, sb) <= 1:
        got = 0
    return got, any_


def best_cover(bd, p):
    """What the square itself offers, for the shield drawn on it: 0, 2 or 5."""
    vs = [FULL if bd.at(p[0] + dx, p[1] + dy) in BLOCK_FULL else (HALF if bd.at(p[0] + dx, p[1] + dy) in BLOCK_HALF else 0)
          for dx, dy in DIRS if bd.at(p[0] + dx, p[1] + dy) != ' ']
    return max(vs or [0])


def flanked(bd, frm, to, friends, sa=1, sb=1):
    """Why the target is flanked for this attacker, or ''. Two ways: the target leans on cover and none of it stands
    between you; or, at arm's length, a friend stands on the far side of it."""
    got, any_ = cover(bd, frm, to, sa, sb)
    near = dist(frm, to, sa, sb) <= 1
    if any_ and not got and not near:
        return 'round the cover'
    if near:
        cx, cy = to[0] + (sb - 1) / 2.0, to[1] + (sb - 1) / 2.0
        ax, ay = frm[0] + (sa - 1) / 2.0 - cx, frm[1] + (sa - 1) / 2.0 - cy
        for q, sq in friends:
            if dist(q, to, sq, sb) > 1:
                continue
            bx, by = q[0] + (sq - 1) / 2.0 - cx, q[1] + (sq - 1) / 2.0 - cy
            m = ((ax * ax + ay * ay) * (bx * bx + by * by)) ** 0.5
            if m and (ax * bx + ay * by) / m <= -0.70:
                return 'from both sides'
    return ''


# ---------------------------------------------------------------- the hex board (flat-topped, odd columns half a hex down)

def hex_near(c):
    q, r = c
    odd = q % 2
    return [(q, r - 1), (q, r + 1), (q + 1, r - 1 + odd), (q + 1, r + odd), (q - 1, r - 1 + odd), (q - 1, r + odd)]


def _cube(c):
    q, r = c
    z = r - (q - (q & 1)) // 2
    return q, z, -q - z


def hex_dist(a, b):
    p, q = _cube(a), _cube(b)
    return max(abs(p[0] - q[0]), abs(p[1] - q[1]), abs(p[2] - q[2]))


def hex_paths(start, cost, known):
    """{hex: (steps, hex before it)} over the known board. cost(hex) is the steps to enter it, None when it is shut."""
    best = {start: (0, None)}
    heap = [(0, start)]
    while heap:
        c, p = heapq.heappop(heap)
        if c > best[p][0]:
            continue
        for q in hex_near(p):
            if q not in known:
                continue
            k = cost(q)
            if k is None:
                continue
            if q not in best or c + k < best[q][0]:
                best[q] = (c + k, p)
                heapq.heappush(heap, (c + k, q))
    return best
