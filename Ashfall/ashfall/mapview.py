"""mapview.py - the world map, drawn (Doc 1.9.12; owner 2026-12-01: "a drawn world map ... the game's face").

One drawing for both sizes: the big map window and the small map in the side panel. Everything comes from
data/map.json and the game state:
  - the land itself: ash plain, the glass hills, the forest round Greenhollow, the river and the lake at Rivermouth,
    the snow of Cold Reach, the White Pan's salt, the Seam at Hinge, the Spire's needle. A piece of land is drawn only
    once a place in it has been seen (clear) or heard of (faint): the rest of the world is fog.
  - roads between places you know, solid once you have walked both ends, dashed if only heard of;
  - the Glow, as a pale green halo where it is strong;
  - YOU ARE HERE, the road you are on and how far along it you are;
  - a mark on every place that has an open quest;
  - today's weather in the corner.
Tkinter has no transparency, so "faint" is a stipple pattern. Drawing is deterministic (its own Random), so the map
does not flicker or move the game's dice."""
import json
import os
import random

from . import game, sky

W, H = 900, 520
INK = {'paper': '#2a2219', 'ash': '#3a3027', 'ash2': '#4a3e32', 'road': '#a8987c', 'road2': '#6b5b48', 'text': '#eadfc6', 'dim': '#8a7a66',
       'amber': '#e6ad4f', 'rust': '#e07b45', 'green': '#9fdc6a', 'glow': '#5f8f3a', 'forest': '#2f4a26', 'tree': '#4f7a3a', 'water': '#3d6b80',
       'water2': '#5a8ea3', 'snow': '#c9d6dc', 'salt': '#d8d2c0', 'seam': '#a070d0', 'spire': '#f0ead8', 'red': '#e05a4a', 'fog': '#1c1712'}

# the land: which place a piece belongs to (it shows when that place is known), what it is, and where
LAND = [
    ('north', 'snow', (330, 0, 560, 95)),
    ('salt', 'salt', (700, 395, 900, 505)),
    ('orchard', 'forest', (20, 90, 200, 205)),
    ('gvault', 'forest', (120, 215, 240, 290)),
    ('garden', 'forest', (365, 340, 430, 395)),
    ('hills', 'glass', (420, 160, 540, 245)),
    ('river', 'river', None),
    ('mall', 'lake', (285, 445, 410, 505)),
    ('seams', 'seam', (845, 300, 880, 380)),
    ('spire', 'spire', (782, 170, 800, 245)),
    ('psalm', 'hill', (680, 60, 770, 120)),
    ('harrow', 'wall', (610, 150, 670, 190)),
]
RIVER = [(560, 120), (520, 230), (500, 330), (470, 420), (400, 455), (340, 470), (300, 515)]


def load():
    with open(os.path.join(game.DATA, 'map.json'), encoding='utf-8') as h:
        return json.load(h)


def known(state, mp):
    """{place id: 'seen' | 'rumor'} for every place the party knows of."""
    flags = set(state.get('Flags', []))
    been = {f.split(':')[1] for f in flags if f.startswith('seen:') and f.count(':') >= 2}   # modules you have stood in
    out = {}
    for p in mp['Places']:
        if ('seen:' + p['Seen']) in flags or p['Id'] in been:   # 1.9.44: a town reached by the gate board counts too
            out[p['Id']] = 'seen'
        elif p.get('Rumor') and p['Rumor'] in flags:
            out[p['Id']] = 'rumor'
    return out


def here(state, mp, kn):
    """The place you are at (or last were), or None."""
    fl = state.get('Flags', [])
    seen = [p for p in mp['Places'] if kn.get(p['Id']) == 'seen']
    mine = [p for p in seen if p['Id'] == state.get('Module')] or [p for p in seen if p['Seen'].split(':')[0] == state.get('Module')] or seen

    def last(q):                                  # 1.9.44: when you were last there, by its own scene or its town's
        hits = [i for i, f in enumerate(fl) if f == 'seen:' + q['Seen'] or f.startswith('seen:%s:' % q['Id'])]
        return max(hits) if hits else -1
    return max(mine, key=last) if mine else None


def quest_places(state, mp):
    """Place ids with an open quest, by the quest's module ('mall-quest-3' -> Rivermouth)."""
    mods = {p['Seen'].split(':')[0]: p['Id'] for p in mp['Places']}
    out = set()
    for q, s in (state.get('Quests') or {}).items():
        if s == 'done':
            continue
        head = q.split('-')[0]
        if head in mods:
            out.add(mods[head])
        elif q.startswith('hollow') or q in ('kesslers-door', 'wennas-garden'):
            out.add({'kesslers-door': 'kessler', 'wennas-garden': 'garden'}.get(q, 'hollow'))
    return out


def draw(cv, state, scale=1.0, small=False):
    """Draws the map on a canvas, scaled. Returns nothing; the canvas is cleared first."""
    cv.delete('all')
    mp = load()
    kn = known(state, mp)
    s = float(scale)
    r = random.Random(1979)

    def P(x, y):
        return x * s, y * s

    cv.create_rectangle(0, 0, W * s, H * s, fill=INK['fog'], width=0)
    # the ash plain, around everything you know of
    for pid, how in kn.items():
        p = next(q for q in mp['Places'] if q['Id'] == pid)
        for _ in range(10 if not small else 5):
            rx, ry = r.uniform(40, 95), r.uniform(30, 70)
            x, y = p['X'] + r.uniform(-30, 30), p['Y'] + r.uniform(-25, 25)
            cv.create_oval(*P(x - rx, y - ry), *P(x + rx, y + ry), fill=INK['paper'], width=0, stipple='' if how == 'seen' else 'gray50')
    for pid, how in kn.items():
        p = next(q for q in mp['Places'] if q['Id'] == pid)
        for _ in range(16 if not small else 6):
            x, y = p['X'] + r.uniform(-80, 80), p['Y'] + r.uniform(-50, 50)
            cv.create_oval(*P(x, y), *P(x + 2, y + 2), fill=r.choice((INK['ash'], INK['ash2'])), width=0)
    # the land
    for pid, kind, box in LAND:
        how = kn.get(pid)
        if not how:
            continue
        st = '' if how == 'seen' else 'gray50'
        if kind == 'river':
            pts = [c for xy in RIVER for c in P(*xy)]
            cv.create_line(*pts, fill=INK['water'], width=max(2, 6 * s), smooth=True, stipple=st)
            continue
        x0, y0, x1, y1 = box
        if kind == 'snow':
            for _ in range(14):
                cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                cv.create_oval(*P(cx - 40, cy - 18), *P(cx + 40, cy + 18), fill=INK['snow'], width=0, stipple='gray25' if not st else 'gray12')
        elif kind == 'salt':
            for _ in range(12):
                cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                cv.create_oval(*P(cx - 45, cy - 14), *P(cx + 45, cy + 14), fill=INK['salt'], width=0, stipple='gray25' if not st else 'gray12')
        elif kind == 'forest':
            for _ in range(int((x1 - x0) * (y1 - y0) / 500)):
                cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                cv.create_polygon(*P(cx, cy - 7), *P(cx - 5, cy + 4), *P(cx + 5, cy + 4), fill=r.choice((INK['forest'], INK['tree'])), outline='', stipple=st)
        elif kind == 'glass':
            for _ in range(18):
                cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                h = r.uniform(6, 14)
                cv.create_polygon(*P(cx, cy - h), *P(cx - 5, cy + 3), *P(cx + 5, cy + 3), fill=r.choice(('#7fae7a', '#9fd0a0', '#5f8f6a')), outline='', stipple=st)
        elif kind == 'lake':
            cv.create_oval(*P(x0, y0), *P(x1, y1), fill=INK['water'], outline=INK['water2'], width=1, stipple=st)
            for _ in range(5):
                cx, cy = r.uniform(x0 + 20, x1 - 20), r.uniform(y0 + 10, y1 - 10)
                cv.create_rectangle(*P(cx - 6, cy - 3), *P(cx + 6, cy + 3), fill=INK['ash2'], width=0, stipple=st)    # the drowned roofs
        elif kind == 'seam':
            cv.create_oval(*P(x0 - 4, y0), *P(x1 + 4, y1), fill='', outline=INK['seam'], width=1, dash=(2, 3))
            cv.create_line(*P((x0 + x1) / 2, y0 + 4), *P((x0 + x1) / 2, y1 - 4), fill=INK['seam'], width=max(1, 3 * s))
        elif kind == 'spire':
            cv.create_polygon(*P((x0 + x1) / 2, y0), *P(x0, y1), *P(x1, y1), fill=INK['spire'], outline='', stipple=st)
        elif kind == 'hill':
            cv.create_arc(*P(x0, y0), *P(x1, y1 + 60), start=0, extent=180, fill=INK['ash2'], outline='', stipple=st)
            cv.create_rectangle(*P(x0 + 55, y0 + 5), *P(x0 + 60, y0 + 22), fill=INK['road2'], width=0)               # the monastery's chimney
        elif kind == 'wall':
            cv.create_rectangle(*P(x0, y0 + 25), *P(x1, y1), fill='', outline=INK['road'], width=1)
            for k in range(5):
                xx = x0 + 6 + k * (x1 - x0 - 12) / 4
                cv.create_rectangle(*P(xx - 3, y0 + 18), *P(xx + 3, y0 + 25), fill=INK['road'], width=0)
    # the Glow
    for p in mp['Places']:
        if p.get('Glow') and kn.get(p['Id']):
            for k, st in ((70, 'gray12'), (45, 'gray25')):
                cv.create_oval(*P(p['X'] - k, p['Y'] - k * 0.7), *P(p['X'] + k, p['Y'] + k * 0.7), fill=INK['glow'], width=0, stipple=st)
    # roads
    pos = {p['Id']: p for p in mp['Places']}
    for a, b in mp['Roads']:
        if kn.get(a) and kn.get(b):
            both = kn[a] == 'seen' and kn[b] == 'seen'
            cv.create_line(*P(pos[a]['X'], pos[a]['Y']), *P(pos[b]['X'], pos[b]['Y']), fill=INK['road'] if both else INK['road2'],
                           width=max(1, (3 if both else 1) * s), dash=() if both else (4, 4))
    overlay(cv, state, mp, kn, s, small)


def overlay(cv, state, mp, kn, s, small):
    """The marks on top of the land: places, quests, YOU ARE HERE, the road you are on, the key and the day."""
    def P(x, y):
        return x * s, y * s
    # places
    quests = quest_places(state, mp)
    me = here(state, mp, kn)
    font = ('Segoe UI', 9 if not small else 7)
    for p in mp['Places']:
        how = kn.get(p['Id'])
        if not how:
            continue
        x, y = P(p['X'], p['Y'])
        rr = (11 if p.get('Town') else 7) * max(0.6, s)
        col = (INK['green'] if p.get('Glow') else (INK['amber'] if p.get('Town') else INK['rust'])) if how == 'seen' else INK['dim']
        cv.create_oval(x - rr, y - rr, x + rr, y + rr, fill=col if how == 'seen' else '', outline=col, width=2)
        if not small or p.get('Town') or (me and p['Id'] == me['Id']):
            t = cv.create_text(x, y + rr + (11 if not small else 7), text=p['Name'] + ('' if how == 'seen' else ' ?'), fill=INK['text'] if how == 'seen' else INK['dim'], font=font)
            if not small:                                  # a dark plate so names read over the land art
                b = cv.bbox(t)
                cv.tag_lower(cv.create_rectangle(b[0] - 3, b[1], b[2] + 3, b[3], fill=INK['paper'], outline=''), t)
        if p['Id'] in quests:
            cv.create_text(x + rr + 4, y - rr - 2, text='!', fill=INK['amber'], font=('Segoe UI', 12 if not small else 9, 'bold'))
    seams_marks(cv, state, mp, P, s, small)                       # AF-57 (Dexter): the Seams, if any are open, burned or lost
    if me:
        x, y = P(me['X'], me['Y'])
        k = 17 * max(0.6, s)
        cv.create_oval(x - k, y - k, x + k, y + k, outline=INK['amber'], width=2, dash=(3, 2))
        if not small:
            cv.create_text(x, y - 30, text='YOU SET OUT FROM HERE' if state.get('Travel') else 'YOU ARE HERE', fill=INK['amber'], font=('Segoe UI', 10, 'bold'))
    tv = state.get('Travel')
    if tv and me:
        to = str(tv.get('To', '')).split(':')[0]
        dest = next((p for p in mp['Places'] if (p['Id'] == to or p['Seen'].split(':')[0] == to) and p['Id'] != me['Id']), None)   # 1.9.44: by id too (a town reached from the gate board)
        if dest:
            ax, ay = P(me['X'], me['Y'])
            bx, by = P(dest['X'], dest['Y'])
            cv.create_line(ax, ay, bx, by, fill=INK['amber'], width=2, dash=(6, 4), arrow='last')
            total = max(int(tv.get('Days', 0) or 0), int(tv.get('Left', 0)) + 1)
            f = 1 - (int(tv.get('Left', 0)) + 0.5) / float(total + 0.5)
            cv.create_oval(ax + (bx - ax) * f - 5, ay + (by - ay) * f - 5, ax + (bx - ax) * f + 5, ay + (by - ay) * f + 5, fill=INK['amber'], outline=INK['fog'])
    if not small:
        cv.create_text(12, 14, anchor='w', fill=INK['dim'], font=('Segoe UI', 9),
                       text='Filled: places you have been.  Hollow, with ?: places you have only heard of.  Green haze: the Glow.  !: an open quest.  Dark: not yet known.')
        try:
            cv.create_text(W * s - 12, H * s - 12, anchor='se', fill=INK['amber'], font=('Segoe UI', 10, 'bold'), text='Day %d.  %s' % (state.get('Day', 1), sky.describe(state)))
        except Exception:
            pass
        if tv:
            cv.create_text(12, H * s - 12, anchor='sw', text='On the road: %s, %d more day%s' % (game.where(tv['Terrain']), tv['Left'], '' if tv['Left'] == 1 else 's'),
                           fill=INK['amber'], font=('Segoe UI', 10, 'bold'))


def _knot_place(knot_id):
    try:
        with open(os.path.join(game.DATA, 'knots.json'), encoding='utf-8') as h:
            return next((k.get('Place', '') for k in json.load(h).get('Knots', []) if k['Id'] == knot_id), '')
    except Exception:
        return ''


def seams_marks(cv, state, mp, P, s, small):
    """AF-57 (Dexter; AF-40 step 5, Gandor 19:24 "the tear on the line at each Knot"). From state['Seams'] (ashfall\\seams.py):
    an OPEN Seam is a violet tear beside its Knot's place, with six pips under it filled to its clock (S17: a mark at 2, 4, 6);
    a BURNED Knot is a dark scar there (closed for good by the line-craft); a place a Comer took is crossed in red. Seams ship
    OFF (tuning Seams.On), so in today's game nothing is drawn. Violet is the Seam colour the land art already uses."""
    sm = state.get('Seams') or {}
    if not (sm.get('Open') or sm.get('Burned') or sm.get('Comers')):
        return
    byname = {p['Name'].lower(): p for p in mp['Places']}
    k = max(0.6, s)
    for seam in sm.get('Open', []):
        p = byname.get(str(seam.get('Place', '')).lower())
        if not p:
            continue
        x, y = P(p['X'], p['Y'])
        east = p['X'] > W * 0.75                                  # near the east edge (Hinge is): the tear and its words go on the west side
        x += (-20 if east else 20) * k
        tear = [(x, y - 13 * k), (x + 4 * k, y - 7 * k), (x - 3 * k, y - 2 * k), (x + 5 * k, y + 3 * k), (x - 2 * k, y + 9 * k), (x + 2 * k, y + 14 * k)]
        flat = [c for pt in tear for c in pt]
        cv.create_line(*flat, fill='#3a2a50', width=max(2, int(7 * k)), tags=('seam',))               # the dark of it
        cv.create_line(*flat, fill=INK['seam'], width=max(1, int(3 * k)), tags=('seam',))             # the light along it
        clock = int(seam.get('Clock', 0))
        for i in range(6):
            px, py = x - 12 * k + i * 5 * k, y + 20 * k
            cv.create_oval(px - 2 * k, py - 2 * k, px + 2 * k, py + 2 * k, fill=INK['seam'] if i < clock else '', outline=INK['seam'], tags=('seam',))
        if not small:
            t = cv.create_text(x + (-10 if east else 10) * k, y - 12 * k, anchor='e' if east else 'w', text='%s, clock %d of 6' % (seam.get('Name', 'a Seam'), clock),
                               fill=INK['seam'], font=('Segoe UI', 9), tags=('seam',))
            b = cv.bbox(t)
            if b:
                cv.tag_lower(cv.create_rectangle(b[0] - 3, b[1], b[2] + 3, b[3], fill=INK['paper'], outline='', tags=('seam',)), t)
    for kid in sm.get('Burned', []):
        p = byname.get(_knot_place(kid).lower())
        if not p:
            continue
        x, y = P(p['X'], p['Y'])
        x += 20 * k
        cv.create_line(x - 4 * k, y - 10 * k, x + 3 * k, y + 10 * k, fill='#14100c', width=max(2, int(5 * k)), tags=('seam',))   # a scar: the Knot burned
        cv.create_line(x - 4 * k, y - 10 * k, x + 3 * k, y + 10 * k, fill=INK['dim'], width=1, tags=('seam',))
    for c in sm.get('Comers', []):
        p = byname.get(str(c.get('Place', '')).lower())
        if not p:
            continue
        x, y = P(p['X'], p['Y'])
        r = 13 * k
        cv.create_line(x - r, y - r, x + r, y + r, fill=INK['red'], width=2, tags=('seam',))          # a Comer stays: no board, no keeper
        cv.create_line(x - r, y + r, x + r, y - r, fill=INK['red'], width=2, tags=('seam',))


# ---------------------------------------------------------------- 1.9.22: the tile world
# Owner 2026-12-01 22:55: "worldmap like phantasy star as our guide". The big map is drawn as an old console overworld:
# the land in square tiles (ash, rubble, forest, glass hills, water, snow, salt, the Glow), roads as tile paths, and the
# party walking it. Same knowledge rules as the drawn map: only what you have seen or heard of shows; the rest is dark.
TILE = 10                                  # map units per tile: 90 x 52 tiles
COLS, ROWS = W // TILE, H // TILE
TERRAIN = {   # base colour, speck colour
    'fog': ('#14100c', '#1c1712'), 'ash': ('#4a3e30', '#5a4c3a'), 'rubble': ('#423628', '#2a2219'), 'forest': ('#2a4422', '#3e6a30'),
    'glass': ('#4a6a52', '#9fd0a0'), 'water': ('#2e5a70', '#5a8ea3'), 'snow': ('#b8c6cc', '#e8f0f2'), 'salt': ('#c8c0aa', '#e8e2d0'),
    'hill': ('#54463a', '#6a5a4a'), 'road': ('#8a7a60', '#a8987c'), 'trail': ('#5e5040', '#7a6a52'), 'glow': ('#3e5a2a', '#7ab050'),
    'seam': ('#3a2a50', '#a070d0'), 'spire': ('#d8d2c0', '#f0ead8'), 'wall': ('#6a5a48', '#a8987c'),
}


def _near_river(x, y, d=9):
    for (x0, y0), (x1, y1) in zip(RIVER, RIVER[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / float(dx * dx + dy * dy)))
        if (x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2 < d * d:
            return True
    return False


def _line(a, b):
    """The tiles a straight road crosses (Bresenham on the tile grid)."""
    (x0, y0), (x1, y1) = a, b
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err, out = dx + dy, []
    while True:
        out.append((x0, y0))
        if (x0, y0) == (x1, y1):
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def terrain_grid(state):
    """[[(kind, known), ...] per row]: what each tile is, and 'seen', 'rumor' or None. No Tk: the tests read it."""
    mp = load()
    kn = known(state, mp)
    places = {p['Id']: p for p in mp['Places']}
    r = random.Random(1979)
    grid = [[('fog', None)] * COLS for _ in range(ROWS)]
    for j in range(ROWS):
        for i in range(COLS):
            x, y = i * TILE + TILE / 2.0, j * TILE + TILE / 2.0
            how = None
            for pid, h in kn.items():
                p = places[pid]
                if ((x - p['X']) / 120.0) ** 2 + ((y - p['Y']) / 85.0) ** 2 < 1:
                    if h == 'seen' or how is None:
                        how = h
            if how is None:
                continue
            kind = 'rubble' if r.random() < 0.12 else 'ash'
            for pid, k, box in LAND:
                if not kn.get(pid):
                    continue
                if k == 'river':
                    if _near_river(x, y):
                        kind = 'water'
                    continue
                x0, y0, x1, y1 = box
                if x0 <= x <= x1 and y0 <= y <= y1:
                    kind = {'snow': 'snow', 'salt': 'salt', 'forest': 'forest', 'glass': 'glass', 'lake': 'water', 'seam': 'seam',
                            'spire': 'spire', 'hill': 'hill', 'wall': 'wall'}[k]
            for p in mp['Places']:
                if p.get('Glow') and kn.get(p['Id']) and kind in ('ash', 'rubble') and ((x - p['X']) / 60.0) ** 2 + ((y - p['Y']) / 42.0) ** 2 < 1:
                    kind = 'glow'
            grid[j][i] = (kind, how)
    for a, b in mp['Roads']:
        if kn.get(a) and kn.get(b):
            both = kn[a] == 'seen' and kn[b] == 'seen'
            pa = (int(places[a]['X'] // TILE), int(places[a]['Y'] // TILE))
            pb = (int(places[b]['X'] // TILE), int(places[b]['Y'] // TILE))
            for i, j in _line(pa, pb):
                if 0 <= i < COLS and 0 <= j < ROWS:
                    old, how = grid[j][i]
                    if old != 'water' or both:
                        grid[j][i] = ('road' if both else 'trail', how or 'rumor')
    return grid


FOG_FADE = 1.8        # AF-R3: tiles over which known land darkens into the fog
GLOW_R, GLOW_RGB, GLOW_BANDS = 95.0, (52, 104, 30), 5     # AF-R3: the Glow's light: reach (map units), colour, legacy bands


def _fog_distance(grid):
    """Per tile: how many steps to the nearest fog (or the map's edge counts as far). Fog itself is 0."""
    INF = 99
    d = [[0 if grid[j][i][0] == 'fog' else INF for i in range(COLS)] for j in range(ROWS)]
    q = [(i, j) for j in range(ROWS) for i in range(COLS) if d[j][i] == 0]
    k = 0
    while k < len(q):
        i, j = q[k]
        k += 1
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < COLS and 0 <= b < ROWS and d[b][a] > d[j][i] + 1:
                d[b][a] = d[j][i] + 1
                q.append((a, b))
    return d


def light_pass(grid, rows, px, mp):
    """AF-R3 (Dexter 12-09): the remaster's modern layer for the map, computed into the pixels (Tk has no alpha).
    1. Known land darkens smoothly into the fog over FOG_FADE tiles (sampled per pixel between tile centres), so the
       edge of what you know is a soft dusk, not a staircase; the ink line at the very edge stays (the legacy half).
    2. The Glow is a light, not only a tile: a green falloff added round each known Glow place, in GLOW_BANDS steps
       like the old games' banded lamps. Fog is never lit.
    rows: lists of '#rrggbb' per pixel row. Returns the same shape. Pure Python; the map is cached, so it runs once
    each time what the party knows changes."""
    d = _fog_distance(grid)
    glows = [p for p in mp['Places'] if p.get('Glow') and grid[min(ROWS - 1, int(p['Y'] // TILE))][min(COLS - 1, int(p['X'] // TILE))][0] != 'fog']
    cache = {}
    out = []
    unit = TILE / float(px)

    def dist_at(fx, fy):                                   # bilinear between tile centres, in tiles
        fx, fy = fx - 0.5, fy - 0.5
        i0, j0 = int(fx // 1), int(fy // 1)
        u, v = fx - i0, fy - j0
        s = 0.0
        for (di, dj, w) in ((0, 0, (1 - u) * (1 - v)), (1, 0, u * (1 - v)), (0, 1, (1 - u) * v), (1, 1, u * v)):
            a, b = min(COLS - 1, max(0, i0 + di)), min(ROWS - 1, max(0, j0 + dj))
            s += w * min(d[b][a], 6)
        return s

    for y, line in enumerate(rows):
        j = y // px
        new = []
        for x, h in enumerate(line):
            i = x // px
            if grid[j][i][0] == 'fog' or h == '#1a140e':
                new.append(h)
                continue
            c = cache.get(h)
            if c is None:
                c = cache[h] = (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))
            k = 1.0
            if d[j][i] <= FOG_FADE + 1:
                dd = dist_at((x + 0.5) / px, (y + 0.5) / px)
                k = 0.5 + 0.5 * min(1.0, max(0.0, (dd - 0.5) / FOG_FADE))
                k = round(k * 16) / 16.0                    # sixteen steps: smooth to the eye, still palette-like
            r, g, b = c[0] * k, c[1] * k, c[2] * k
            if glows:
                mx, my = (x + 0.5) * unit, (y + 0.5) * unit
                for p in glows:
                    if abs(mx - p['X']) > GLOW_R or abs(my - p['Y']) > GLOW_R:
                        continue
                    e = ((mx - p['X']) ** 2 + ((my - p['Y']) * 1.35) ** 2) ** 0.5 / GLOW_R
                    if e < 1:
                        a = (1 - e) ** 2
                        a = int(a * GLOW_BANDS + 0.999) / float(GLOW_BANDS)   # banded, the legacy way
                        r, g, b = r + GLOW_RGB[0] * a, g + GLOW_RGB[1] * a, b + GLOW_RGB[2] * a
            new.append('#%02x%02x%02x' % (min(255, int(r)), min(255, int(g)), min(255, int(b))))
        out.append(new)
    return out


_TILES = {}


def tile_image(state, zoom=2, px=None):
    """The land as one Tk image: every tile px pixels wide (TILE/zoom by default), each with a few specks so it reads as
    texture, then blown up by zoom. Cached by what the party knows (the land only changes when that does)."""
    import tkinter as tk
    px = px or TILE // zoom                   # 5 pixels a tile, blown up twice
    key = (tuple(sorted(known(state, load()).items())), px, zoom)
    if key in _TILES:
        try:
            _TILES[key].width()
            return _TILES[key]
        except tk.TclError:
            _TILES.pop(key, None)
    grid = terrain_grid(state)
    r = random.Random(7)
    img = tk.PhotoImage(width=COLS * px, height=ROWS * px)
    rows = []
    for j in range(ROWS):
        for yy in range(px):
            line = []
            for i in range(COLS):
                kind, how = grid[j][i]
                base, speck = TERRAIN[kind]
                if how == 'rumor':
                    base, speck = _dim(base), _dim(speck)
                edge = kind != 'fog' and any(not (0 <= j + dj < ROWS and 0 <= i + di < COLS) or grid[j + dj][i + di][0] == 'fog'
                                             for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                for xx in range(px):
                    # AF-R4 (Dexter 12-09, the remaster): texture as a quiet ordered pattern, not random grain (was 22% specks)
                    c = speck if ((xx * 2 + yy * 3 + i * 5 + j * 7) % (6 if kind != 'fog' else 23) == 0) else base
                    if kind == 'forest' and (xx + yy * 2) % 5 == 0:
                        c = speck
                    if kind == 'water' and (xx + j) % 4 == 0 and yy == 2:
                        c = speck
                    if kind in ('road', 'trail') and (xx in (0, px - 1) or yy in (0, px - 1)) and (xx + yy) % 2:
                        c = _dim(base)
                    if edge and (xx in (0, px - 1) or yy in (0, px - 1)) and any(
                            grid[j + dj][i + di][0] == 'fog' for di, dj, cond in ((1, 0, xx == px - 1), (-1, 0, xx == 0), (0, 1, yy == px - 1), (0, -1, yy == 0))
                            if cond and 0 <= j + dj < ROWS and 0 <= i + di < COLS):
                        c = '#1a140e'                         # AF-R4: an ink line where the known land meets the fog
                    line.append(c)
            rows.append(line)
    rows = ['{' + ' '.join(line) + '}' for line in light_pass(grid, rows, px, load())]   # AF-R3: the modern layer, baked
    img.put(' '.join(rows))
    out = img.zoom(zoom, zoom) if zoom > 1 else img
    if len(_TILES) > 12:
        _TILES.clear()
    _TILES[key] = out
    return out


def draw_small(cv, state):
    """The side panel's little map, in the same tiles as the big one (1.9.33)."""
    cv.delete('all')
    img = tile_image(state, zoom=1, px=3)
    cv._land = img
    cv.create_image(0, 0, anchor='nw', image=img)
    mp = load()
    overlay(cv, state, mp, known(state, mp), 0.3, True)


def _dim(c):
    r, g, b = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % (int(r * 0.45 + 20 * 0.55), int(g * 0.45 + 16 * 0.55), int(b * 0.45 + 12 * 0.55))


def draw_world(cv, state):
    """The big map in tiles, with the same marks on top as the drawn map, and the party walking it."""
    cv.delete('all')
    img = tile_image(state)
    cv._land = img
    cv.create_image(0, 0, anchor='nw', image=img)
    mp = load()
    kn = known(state, mp)
    overlay(cv, state, mp, kn, 1.0, False)
    me = here(state, mp, kn)
    if me:                                    # the party, as a little figure standing on the place (or on the road)
        from . import pixel
        x, y = me['X'], me['Y']
        x0, y0 = x, y
        tv = state.get('Travel')
        if tv:
            to = str(tv.get('To', '')).split(':')[0]
            dest = next((p for p in mp['Places'] if (p['Id'] == to or p['Seen'].split(':')[0] == to) and p['Id'] != me['Id']), None)   # 1.9.44: by id too (a town reached from the gate board)
            if dest:
                total = max(int(tv.get('Days', 0) or 0), int(tv.get('Left', 0)) + 1)
                f = 1 - (int(tv.get('Left', 0)) + 0.5) / float(total + 0.5)
                f0 = max(0.0, 1 - (int(tv.get('Left', 0)) + 1.5) / float(total + 0.5))   # where yesterday ended
                x0, y0 = x + (dest['X'] - x) * f0, y + (dest['Y'] - y) * f0
                for k in range(1, 12):                       # 1.9.44: the way walked so far, as footprints
                    t = f0 * k / 12.0
                    cv.create_oval(x + (dest['X'] - x) * t - 2, y + (dest['Y'] - y) * t - 2, x + (dest['X'] - x) * t + 2,
                                   y + (dest['Y'] - y) * t + 2, fill=INK['amber'], outline='')
                x, y = x + (dest['X'] - x) * f, y + (dest['Y'] - y) * f
        lead = (state.get('Party') or [{}])[0]
        fig = pixel.image(pixel.hero_shape(lead), 'hero', pixel.HERO_TINTS.get(lead.get('Role'), '#8a6a4a'), zoom=2)
        cv._fig = fig
        dx, dy = (0, -14) if (x0, y0) != (me['X'], me['Y']) or (x, y) != (me['X'], me['Y']) else (-30, 4)   # on the road: on it
        fid = cv.create_image(x0 + dx, y0 + dy, image=fig)

        def walk(k, n=14):                                    # 1.9.44 (BACKLOG-Ashfall #13): the party walks today's stretch
            try:
                if not cv.winfo_exists():
                    return
                t = k / float(n)
                cv.coords(fid, x0 + (x - x0) * t + dx, y0 + (y - y0) * t + dy - (2 if k % 2 else 0))
                if k < n:
                    cv.after(70, lambda: walk(k + 1, n))
            except Exception:
                pass
        walk(0 if (x0, y0) != (x, y) else 14)
