"""SH-02 (board, 12-08): the Lattice run drawn in the browser copy, and the last roll as a die (the PC's dice tray, in small).
NetRunner. Reads only matrix.model(game) and the [ROLL] lines the game already prints: the rules do not change, nothing here rolls.
The picture goes in textfront's text panel (view()['Draw']): the map on top, the run's newest lines under it."""
import re

from splithorizon import matrix

BG = (14, 18, 30)
LINK = (70, 90, 130)
GHOST = (45, 55, 80)
INK = (232, 236, 244)
DIM = (140, 150, 175)
HERE = (90, 220, 255)
SEEN = (120, 140, 180)
UNSEEN = (55, 62, 85)
GOAL = (255, 210, 90)
ROLLC = (110, 210, 255)
ICE = {'Barrier': (90, 150, 255), 'Sentry': (255, 200, 60), 'Attack': (255, 110, 70), 'Black': (200, 60, 200), 'Tracer': (120, 230, 120)}
_ROLL = re.compile(r'\[ROLL\] (.+?): d20 (\d+)(.*)')


def last_roll(lines):
    """(who and what, the d20 face, the rest of the line) of the newest [ROLL] line, or None."""
    for raw in reversed(lines):
        m = _ROLL.search(str(raw))
        if m:
            return m.group(1), int(m.group(2)), m.group(3)
    return None


def _gauge(pg, s, font, x, y, w, label, val, top, col):
    pg.draw.rect(s, (30, 36, 54), (x, y, w, 10), border_radius=4)
    if top:
        pg.draw.rect(s, col, (x, y, max(2, int(w * min(1.0, float(val) / top))), 10), border_radius=4)
    s.blit(font.render('%s %d/%d' % (label, val, top), True, DIM), (x, y + 12))


def _die(pg, s, font, big, x, y, face):
    """A d20 as a hexagon with its face: gold on a 20, red on a 1."""
    col = GOAL if face == 20 else ((255, 90, 80) if face == 1 else ROLLC)
    pts = [(x + 26, y), (x + 50, y + 13), (x + 50, y + 41), (x + 26, y + 54), (x + 2, y + 41), (x + 2, y + 13)]
    pg.draw.polygon(s, (24, 30, 48), pts)
    pg.draw.polygon(s, col, pts, 2)
    t = big.render(str(face), True, col)
    s.blit(t, (x + 26 - t.get_width() // 2, y + 27 - t.get_height() // 2))


def draw(pg, game, lines):
    """Returns a textfront Draw function: draw(surface, rect, front)."""
    def paint(s, r, front):
        m = matrix.model(game)
        font, small, big = front.font, front.small, front.big
        if m is None:
            s.blit(small.render('(not jacked in)', True, DIM), (r.x + 8, r.y + 8))
            return
        map_h = int(r.h * 0.62)
        mr = pg.Rect(r.x, r.y, r.w, map_h)
        pg.draw.rect(s, BG, mr, border_radius=6)
        s.blit(font.render('%s  (tier %d)' % (m['System'], m['Tier']), True, INK), (mr.x + 10, mr.y + 6))
        gw = (r.w - 40) // 3
        for i, (label, val, top, col) in enumerate((('trace', m['Trace'], m['TraceMax'], (255, 120, 90)), ('alarm', m['Alarm'], m['AlarmMax'], (255, 200, 60)),
                                                   ('deck', m['Integrity'], m['IntegrityMax'], HERE))):
            _gauge(pg, s, small, mr.x + 10 + i * (gw + 10), mr.y + 32, gw, label, val, top, col)
        # the floor: columns are hops from the entry, left to right; rows spread a column
        grid = {n['Id']: n['Grid'] for n in m['Nodes']}
        xs = [g[0] for g in grid.values()] or [0]
        ys = [g[1] for g in grid.values()] or [0]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        top, pad, side = mr.y + 64, 56, 84                   # side: a column on the right for the die
        area = pg.Rect(mr.x + pad, top + 40, mr.w - 2 * pad - side, mr.bottom - top - 70)

        def at(nid):
            gx, gy = grid[nid]
            px = area.x + (area.w * (gx - x0) / float(x1 - x0) if x1 > x0 else area.w / 2.0)
            py = area.y + (area.h * (gy - y0) / float(y1 - y0) if y1 > y0 else area.h / 2.0)
            return int(px), int(py)
        for a, b in m['Ghost']:
            pg.draw.line(s, GHOST, at(a), at(b), 1)
        for a, b in m['Links']:
            pg.draw.line(s, LINK, at(a), at(b), 3)
        rad = max(10, min(20, area.h // 9))
        for n in m['Nodes']:
            x, y = at(n['Id'])
            fill = HERE if n['Here'] else (SEEN if n['Known'] else UNSEEN)
            pg.draw.circle(s, (20, 24, 38), (x, y), rad + 3)
            pg.draw.circle(s, fill, (x, y), rad, 0 if n['Here'] else 3)
            ice = n.get('Ice')
            if ice:
                col = ICE.get(ice['Type'], (200, 200, 200))
                if ice['Up']:
                    pg.draw.circle(s, col, (x, y), rad + 6, 3)
                tag = '%s %d%s' % (ice['Type'], ice['Strength'], '' if ice['Up'] else (' broken' if ice['Broken'] else ' by'))
                t = small.render(tag, True, col if ice['Up'] else DIM)
                s.blit(t, (x - t.get_width() // 2, y + rad + 8))
            if n['Objective']:
                s.blit(font.render('*', True, GOAL), (x + rad - 2, y - rad - 12))
            name = n['Id'] + ((' ' + n['Kind']) if n['Kind'] else '')
            t = small.render(name, True, INK if n['Known'] else DIM)
            s.blit(t, (x - t.get_width() // 2, y - rad - 20))
        if m.get('Hunter') and m['Hunter']['At'] in grid:
            x, y = at(m['Hunter']['At'])
            pg.draw.rect(s, (255, 70, 70), (x - rad - 8, y - 6, 8, 12))
        if m.get('Rival') and m['Rival']['At'] in grid:
            x, y = at(m['Rival']['At'])
            pg.draw.rect(s, (200, 120, 255), (x + rad + 2, y - 6, 8, 12))
        # the last roll, as a die, top right of the floor
        rl = last_roll(lines)
        if rl:
            _die(pg, s, small, big, mr.right - 66, mr.y + 66, rl[1])
            who = rl[0].split(',')[0].split(':')[0].split()[0][:10]
            t = small.render(who, True, DIM)
            s.blit(t, (min(mr.right - 6 - t.get_width(), mr.right - 40 - t.get_width() // 2), mr.y + 124))
        # the run's newest lines under the map
        lh = small.get_height() + 3
        y = mr.bottom + 6
        fit = max(1, (r.bottom - y) // lh)
        shown = []
        for raw in lines[-60:]:
            shown += front.wrap(str(raw), small, r.w - 16) if raw else ['']
        for ln in shown[-fit:]:
            col = ROLLC if ln.startswith('[ROLL]') else INK
            s.blit(small.render(ln, True, col), (r.x + 6, y))
            y += lh
    return paint
