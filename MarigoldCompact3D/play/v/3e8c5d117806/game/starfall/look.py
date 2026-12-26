"""look.py - Starfall's pictures, drawn (Doc SF-4, owner 2026-12-02 00:30: "Split Horizon 2 and Starfall need this too" - the look
Ashfall got tonight). No picture files: every ship, star and face is drawn from code, in the same old-console style.

  - faces: the captain's look (form.py), on the ribbon and the fight screen
  - the dice tray: every d20 lands, the captain's in their own colour, everyone else's in bone
  - the ship fight as a screen: the stars, your ship and theirs at the range you are fighting at, hull bars, the shield,
    turret fire, damage floating off whoever was hit
  - the chart: a starfield behind the lanes, each world drawn by what its port is
"""
import math
import random
import re
try:
    import tkinter as tk
except ImportError:          # the tests read faces() and the tray's names without a window
    tk = None
import zlib

from . import dice, form

_FACES = {}


def form_image(f, size):
    z = max(1, int(size) // 32)
    key = (repr(sorted(f.items())), z)
    if key not in _FACES:
        g = form.grid(f)
        img = tk.PhotoImage(width=32, height=32)
        img.put(' '.join('{' + ' '.join('#%02x%02x%02x' % c for c in row) + '}' for row in g))
        _FACES[key] = img.zoom(z, z) if z > 1 else img
        if len(_FACES) > 100:
            _FACES.pop(next(iter(_FACES)))
    return _FACES[key]


def draw_d20(cv, x, y, r, face, body, ink, crit, glow=False, tag=()):
    pts = []
    for k in range(6):
        a = math.radians(90 + 60 * k)
        pts += [x + r * math.cos(a), y - r * math.sin(a)]
    fill = '#%02x%02x%02x' % (crit if face == 20 else (tuple(int(v * 0.45) for v in body) if face == 1 else body))
    edge = '#%02x%02x%02x' % tuple(int(v * 0.6) for v in body)
    if glow or face == 20:
        cv.create_oval(x - r - 6, y - r - 6, x + r + 6, y + r + 6, outline='#%02x%02x%02x' % crit, width=2, tags=tag)
    cv.create_polygon(*pts, fill=fill, outline=edge, width=2, tags=tag)
    tri = [x, y - r * 0.82, x - r * 0.72, y + r * 0.42, x + r * 0.72, y + r * 0.42]
    cv.create_polygon(*tri, fill='', outline=edge, tags=tag)
    for k, idx in enumerate((0, 4, 8)):
        cv.create_line(tri[2 * k], tri[2 * k + 1], pts[idx], pts[idx + 1], fill=edge, tags=tag)
    cv.create_text(x, y, text=str(face), fill='#%02x%02x%02x' % (ink if face != 20 else (30, 20, 10)), font=('Consolas', max(8, int(r * 0.55)), 'bold'), tags=tag)
    if face == 1:
        cv.create_line(x - r * 0.5, y - r * 0.6, x - r * 0.1, y, x + r * 0.3, y + r * 0.6, fill='#1a1410', width=2, tags=tag)


_D20 = re.compile(r'd20 (\d+)')
_VS = re.compile(r'= (-?\d+) (?:vs|against) (?:DC|Defence|AC) (\d+)')


def faces(lines, captain=''):
    """[(by, face, total, mine, result)] for the d20s in these lines."""
    out = []
    for l in lines or []:
        if not dice.is_roll(l):
            continue
        m = _D20.search(l)
        if not m:
            continue
        body = l.strip()[len(dice.TAG):].strip()
        by = re.split(r'[,:]| vs ', body)[0].strip()
        v = _VS.search(l)
        res = 'win' if re.search(r'\b(SUCCESS|HIT)\b', l) else ('lose' if re.search(r'\b(FAILED|MISS)\b', l) else '')
        out.append((by, int(m.group(1)), int(v.group(1)) if v else None, bool(captain) and by.startswith(captain.split()[0]), res))
    return out


def _short(by):
    """What fits under a die: 'Cass Pellmoor' -> 'Cass', 'two Wasps' -> 'Wasps', 'a lone Wasp' -> 'Wasp'."""
    if 'fire control' in by:                                  # W-26
        return 'Guns'
    w = by.split()
    while len(w) > 1 and w[0][:1].islower():
        w = w[1:]
    if len(w) > 1 and (w[0].endswith("'s") or w[0] in ('Red', 'Black', 'Old', 'Lone', 'Grey', 'White', 'Long')):
        w = w[-1:]
    s = w[0] if len(w) > 1 and len(' '.join(w)) > 9 else ' '.join(w)
    return s if len(s) <= 9 else s[:8] + '.'


def tray(cv, root, rolls, pc_form, history):
    """The last five d20s, the newest tumbling in. history: the list the app keeps between moves (mutated)."""
    W = int(cv['width'])
    new = [(r, True) for r in rolls]
    history[:] = ([(r, False) for r, _ in history] + new)[-5:]
    body_c, ink_c, crit_c = form.dice_of(pc_form)
    bone = ((196, 188, 172), (40, 30, 20), (255, 210, 80))
    tumble = random.Random()
    spots = [(W - 44 - (len(history) - 1 - i) * 104, r, fresh) for i, (r, fresh) in enumerate(history)]
    cv._gen = gen = getattr(cv, '_gen', 0) + 1

    def frame(k):
        if not cv.winfo_exists() or cv._gen != gen:
            return
        cv.delete('all')
        for x, (by, face, tot, mine, res), fresh in spots:
            body, ink, crit = (body_c, ink_c, crit_c) if mine else bone
            if not fresh:
                body = tuple(int(v * 0.75) for v in body)
            settled = k >= 6 or not fresh
            draw_d20(cv, x, 26 + (0 if settled else tumble.randint(-3, 3)), 22, face if settled else tumble.randint(1, 20), body, ink, crit)
            if settled:
                good = (res == 'win') if mine else (res == 'lose')        # green: it went your way, whoever rolled
                col = '#7f8bab' if not res else ('#8fe08f' if good else '#ff7a6b')
                cv.create_text(x, 57, text=_short(by) + ('  %d' % tot if tot is not None else ''), fill=col, font=('Consolas', 8, 'bold'))
        if k < 6:
            root.after(55, lambda: frame(k + 1))
    frame(0)


# ---------------------------------------------------------------- ships
HULLS = {   # a ship's outline on a 24 x 12 grid: x = hull, w = window, e = engine glow, g = gun
    'packet': ["......xxxxxx............", "....xxxxxxxxxx..........", "..gxxxwwxxxxxxxxx.......", "eexxxxxxxxxxxxxxxxxx....",
               "eexxxxxxxxxxxxxxxxxxxx..", "eexxxxxxxxxxxxxxxxxx....", "..gxxxxxxxxxxxxxx.......", "....xxxxxxxxxx..........",
               "......xxxxxx............", "........................", "........................", "........................"],
    'raider': [".....xx.................", "....xxxx........x.......", "..gxxxxxxxxxxxxxxx......", "eexxxxxwwxxxxxxxxxxx....",
               "eeexxxxxxxxxxxxxxxxxxxx.", "eexxxxxxxxxxxxxxxxxx....", "..gxxxxxxxxxxxxxxx......", "....xxxx........x.......",
               ".....xx.................", "........................", "........................", "........................"],
    'wasp': ["........................", "........................", "......x.................", ".....xxx................",
             "eeexxxxxxxxxx...........", ".....xxx................", "......x.................", "........................",
             "........................", "........................", "........................", "........................"],
}


def hull_rows(hid):
    """SF-9: each of the ten hulls its own outline, from its numbers (owner 00:48 "the full treatment"): longer and
    deeper with tonnage, a gun mark per hardpoint, a bay door per fighter wing, a bridge window, the drive at the back.
    32 x 14, same letters as HULLS (x hull, w window, e engine, g gun, b bay)."""
    from . import ship as shipmod
    try:
        h = shipmod.hull(hid)
    except Exception:
        return None
    tons = int(h.get('Tons', 200))
    length = max(14, min(30, 10 + tons // 50))
    depth = max(3, min(6, 2 + tons // 400))                       # half height
    mid = 7
    rows = [['.'] * 32 for _ in range(14)]
    for y in range(mid - depth, mid + depth + 1):
        taper = abs(y - mid) * 2                                  # a nose that narrows to a point
        for x in range(2, 2 + length - taper):
            rows[y][x] = 'x'
    for y in range(mid - depth + 1, mid + depth):                 # the drive
        rows[y][0] = rows[y][1] = 'e'
    wx = 2 + length - depth * 2 - 3                               # the bridge window, near the nose
    if 0 < wx < 31:
        rows[mid - 1][wx] = rows[mid - 1][wx + 1] = 'w'
    guns = int(h.get('Hardpoints', 1))
    for k in range(guns):                                         # guns along the top and bottom edges
        gx = 4 + (k * max(1, (length - 8) // max(1, guns)))
        gy = mid - depth - 1 if k % 2 == 0 else mid + depth + 1
        if 0 <= gy < 14 and gx < 31:
            rows[gy][gx] = 'g'
    for k in range(int(h.get('Wings', 0))):                       # fighter bays as dark doors
        bx = 5 + k * 4
        if bx + 1 < 2 + length:
            rows[mid + 1][bx] = rows[mid + 1][bx + 1] = 'b'
    return [''.join(r) for r in rows]


def ship_image(kind, colour, flip=False, zoom=4):
    rows = hull_rows(kind) if kind not in HULLS else None
    rows = rows or HULLS.get(kind, HULLS['raider'])
    pal = {'x': colour, 'w': '#9fd8ff', 'e': '#ffb040', 'g': '#c0c0c8', 'b': '#1a1f2e'}
    W_, H_ = len(rows[0]), len(rows)
    img = tk.PhotoImage(width=W_, height=H_)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in pal:
                img.put(pal[ch], ((W_ - 1 - x) if flip else x, y))
    return img.zoom(zoom, zoom)


def stars(cv, W, H, seed=7, n=120, tag='stars'):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.uniform(0, W), r.uniform(0, H)
        c = r.choice(('#ffffff', '#c8d0e0', '#8890a0', '#5a6480'))
        s = 2 if r.random() < 0.08 else 1
        cv.create_rectangle(x, y, x + s, y + s, fill=c, outline='', tags=tag)


def bar(cv, x, y, w, now, top, col, label=''):
    cv.create_rectangle(x, y, x + w, y + 6, fill='#1d2747', outline='')
    frac = max(0.0, min(1.0, now / float(top or 1)))
    cv.create_rectangle(x, y, x + int(w * frac), y + 6, fill=col if frac > 0.25 else '#ff7a6b', outline='')
    if label:
        cv.create_text(x, y - 7, anchor='w', text=label, fill='#d7deee', font=('Consolas', 8))


def fight(cv, root, state, last, hp_before):
    """The ship fight as a screen. last: the lines the move printed (who fired, who was hit)."""
    f, ship = state.get('Fight') or {}, state['Ship']
    cv.delete('all')
    W = max(cv.winfo_width(), 440)
    H = max(int(cv['height']), cv.winfo_height())             # beside the story it is as tall as the pane
    cv.create_rectangle(0, 0, W, H, fill='#05070f', outline='')
    stars(cv, W, H, seed=zlib.crc32(str(state.get('At')).encode()))
    gap = {'close': 0.25, 'short': 0.25, 'medium': 0.45, 'long': 0.65}.get(f.get('Band', 'medium'), 0.45)
    mx, ex = int(W * (0.5 - gap / 2)), int(W * (0.5 + gap / 2))
    cy = H // 2 + 4
    imgs = []
    me = ship_image(ship.get('Hull', 'tern') if isinstance(ship.get('Hull'), str) else 'tern', '#8aa4c0', zoom=4)
    imgs.append(me)
    cv.create_image(mx, cy, image=me, tags='me')
    if ship.get('Soak'):
        cv.create_oval(mx - 56, cy - 34, mx + 56, cy + 34, outline='#6fd3ff', dash=(3, 3), tags='me')
    bar(cv, mx - 50, cy + 40, 100, ship['Hp'], ship['MaxHp'], '#8fe08f', '%s  hull %d/%d' % (ship['Name'], ship['Hp'], ship['MaxHp']))
    foes = [e for e in f.get('Foes', []) if not e.get('Gone')]
    at = {'me': (mx, cy)}
    apart = max(60, min(96, (H - 50) // max(1, len(foes[:3]))))
    for i, e in enumerate(foes[:3]):
        y = cy + (i - (len(foes[:3]) - 1) / 2.0) * apart
        from .shipfight import FOES
        kind = 'wasp' if 'wasp' in str(e.get('Kind', '')) else FOES.get(e.get('Kind'), {}).get('Hull', 'raider')
        col = '#c07060' if e['Hull'] > 0 else '#3a3a44'
        im = ship_image(kind, col, flip=True, zoom=4)
        imgs.append(im)
        tag = 'foe%d' % i
        if 'pair' in str(e.get('Name', '')):          # SF-8: a pair of Wasps is two craft, not one (Doc's hand play)
            cv.create_image(ex - 14, y - 12, image=im, tags=tag)
            cv.create_image(ex + 14, y + 10, image=im, tags=tag)
        else:
            cv.create_image(ex, y, image=im, tags=tag)
        if e.get('Soak'):
            cv.create_oval(ex - 56, y - 30, ex + 56, y + 30, outline='#ff9a7a', dash=(3, 3), tags=tag)
        bar(cv, ex - 50, y + 34, 100, max(0, e['Hull']), e['MaxHull'], '#c0602a', '%s  %d/%d' % (e['Ship'][:16], max(0, e['Hull']), e['MaxHull']))
        if e['Hull'] <= 0:
            cv.create_text(ex, y, text='DARK', fill='#7f8bab', font=('Consolas', 10, 'bold'))
        at[e['Ship']] = (ex, y)
    cv._imgs = imgs
    cv.create_text(10, 12, anchor='w', text='ROUND %d   range: %s' % (f.get('Round', 1), f.get('Band', '')), fill='#f2c14e', font=('Consolas', 10, 'bold'))
    # who fired at whom: bolts across, then damage floating up
    shots = []
    for l in last or []:
        m = re.match(r'\[ROLL\] (.+?), turret \d+(?: at (.+?))?: d20', l or '')
        if m:
            hit = bool(re.search(r'\bHIT\b', l))
            if m.group(2):                                     # we fired at them
                shots.append((at['me'], at.get(m.group(2), (ex, cy)), hit, '#6fd3ff'))
            else:
                src = next((at[k] for k in at if k != 'me' and l.find(k) > 0), (ex, cy))
                shots.append((src, at['me'], hit, '#ff7a3c'))

    def bolt(k):
        if not cv.winfo_exists():
            return
        cv.delete('bolt')
        if k < len(shots) * 3:
            (a, b, hit, col) = shots[k // 3]
            t = (k % 3 + 1) / 3.0
            x1, y1 = a[0] + (b[0] - a[0]) * (t - 0.33), a[1] + (b[1] - a[1]) * (t - 0.33)
            x2, y2 = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            cv.create_line(x1, y1, x2, y2, fill=col, width=3, tags='bolt')
            if k % 3 == 2 and hit:
                cv.create_oval(b[0] - 14, b[1] - 14, b[0] + 14, b[1] + 14, fill='#ffe080', outline='', tags='bolt')
            root.after(45, lambda: bolt(k + 1))
    bolt(0)
    lost = hp_before - ship['Hp'] if hp_before is not None else 0
    if lost > 0:
        fl = cv.create_text(mx, cy - 40, text='-%d' % lost, fill='#ff5a40', font=('Consolas', 16, 'bold'))

        def up(k):
            if not cv.winfo_exists() or k > 12:
                cv.winfo_exists() and cv.delete(fl)
                return
            cv.move(fl, 0, -2)
            root.after(60, lambda: up(k + 1))
        root.after(len(shots) * 140, lambda: up(0))


# ---------------------------------------------------------------- the chart's worlds
PORT_COLOURS = {'hub': '#f2c14e', 'market': '#8fe08f', 'depot': '#9fb4d9', 'farm': '#b8e986', 'mine': '#c9a26b', 'haven': '#ff5d5d',
                'yard': '#6fd3ff', 'foundry': '#ff944d'}


def world(cv, x, y, r, pattern, colour, seed):
    """A little world: a disc with a lit side and a band or two, by what its port is."""
    rr = random.Random(seed)
    base = PORT_COLOURS.get(pattern or '', '#5a6480')
    cv.create_oval(x - r, y - r, x + r, y + r, fill=base, outline=colour, width=1)
    cv.create_oval(x - r + 2, y - r + 2, x + r * 0.2, y + r * 0.2, fill='', outline='#ffffff', width=1)
    if pattern in ('mine', 'foundry', 'depot'):
        cv.create_line(x - r, y + rr.uniform(-r / 2, r / 2), x + r, y + rr.uniform(-r / 2, r / 2), fill='#1d2747')
    if pattern == 'hub':
        cv.create_oval(x - r - 4, y - 2, x + r + 4, y + 2, outline='#f2c14e')
