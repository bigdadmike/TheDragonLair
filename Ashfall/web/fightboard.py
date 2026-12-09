"""AF-02 (board, 12-08): the fight drawn in the Ashfall browser copy, as the PC's fight board (ui.py fight_board, 1.9.21)
in small: the round, the foes standing in the middle with their HP, the party's boxes along the bottom, whoever's turn it
is in amber, the fallen grey, the last roll as a d20 (gold 20, red 1). The fight's newest lines run under the board.
NetRunner. It reads the state and the log only: fight.py is unchanged and nothing here rolls."""
import re

from ashfall import fight

BG = (21, 17, 13)
GROUND = (34, 27, 20)
INK = (236, 228, 214)
DIM = (140, 128, 112)
AMBER = (240, 180, 80)
FOE = (255, 154, 122)
HPBG = (58, 42, 34)
HPFOE = (192, 96, 42)
ROLLC = (110, 210, 255)
_ROLL = re.compile(r'\[ROLL\] (.+?): d20 (\d+)')


def last_roll(lines):
    for raw in reversed(lines):
        m = _ROLL.search(str(raw))
        if m:
            return m.group(1), int(m.group(2))
    return None


def _hp_col(frac):
    return (95, 174, 79) if frac > 0.5 else ((217, 162, 58) if frac > 0.25 else (192, 64, 42))


def _die(pg, s, big, x, y, face):
    col = AMBER if face == 20 else ((255, 90, 80) if face == 1 else ROLLC)
    pts = [(x + 24, y), (x + 46, y + 12), (x + 46, y + 38), (x + 24, y + 50), (x + 2, y + 38), (x + 2, y + 12)]
    pg.draw.polygon(s, (30, 24, 18), pts)
    pg.draw.polygon(s, col, pts, 2)
    t = big.render(str(face), True, col)
    s.blit(t, (x + 24 - t.get_width() // 2, y + 25 - t.get_height() // 2))


def _figure(pg, s, cx, cy, size, col, down):
    """A foe as a plain figure: a head and a body (no picture files in the browser copy)."""
    c = DIM if down else col
    pg.draw.ellipse(s, (14, 11, 8), (cx - size // 2, cy + size // 2 - 6, size, 12))
    pg.draw.rect(s, c, (cx - size // 4, cy - size // 6, size // 2, size // 2 + size // 6), border_radius=6)
    pg.draw.circle(s, c, (cx, cy - size // 4), size // 6)


def draw(pg, state, lines):
    """Returns a textfront Draw function: draw(surface, rect, front)."""
    def paint(s, r, front):
        f = state.get('Fight') or {}
        small, font, big = front.small, front.font, front.big
        board_h = int(r.h * 0.6)
        br = pg.Rect(r.x, r.y, r.w, board_h)
        pg.draw.rect(s, BG, br, border_radius=6)
        pg.draw.rect(s, GROUND, (br.x, br.y + int(board_h * 0.55), br.w, board_h - int(board_h * 0.55)))
        s.blit(font.render('ROUND %d' % f.get('Round', 1), True, AMBER), (br.x + 10, br.y + 6))
        try:
            now = fight.current(state)
        except Exception:
            now = None
        foes = [x for x in f.get('Foes', []) if not x['Status'].get('fled')]
        n = max(1, len(foes))
        size = 72 if n <= 3 else (60 if n <= 5 else 46)
        gap = min(size + 50, (br.w - 120) // n)
        x0 = br.x + (br.w - 70) // 2 - gap * (n - 1) // 2
        for i, x_ in enumerate(foes):
            cx, cy = x0 + i * gap, br.y + 40 + size // 2 + (i % 2) * 8
            down = x_['Hp'] <= 0
            _figure(pg, s, cx, cy, size, FOE, down)
            name = x_['Name'] if len(x_['Name']) < 18 else x_['Name'][:17] + '.'
            t = small.render(name + (' (down)' if down else ''), True, DIM if down else FOE)
            s.blit(t, (cx - t.get_width() // 2, cy - size // 2 - 18))
            frac = max(0.0, min(1.0, x_['Hp'] / float(x_['Max'] or 1)))
            pg.draw.rect(s, HPBG, (cx - 34, cy + size // 2 + 10, 68, 6))
            pg.draw.rect(s, HPFOE, (cx - 34, cy + size // 2 + 10, int(68 * frac), 6))
            t = small.render('%d/%d  AC %d' % (max(0, x_['Hp']), x_['Max'], x_['Ac']), True, DIM)
            s.blit(t, (cx - t.get_width() // 2, cy + size // 2 + 18))
        party = list(state.get('Party') or [])
        m = max(1, len(party))
        bw = min(220, (br.w - 20) // m)
        top = br.bottom - 58
        for i, c in enumerate(party):
            x = br.x + 10 + i * bw
            down = c['Hp']['cur'] <= 0
            cur = c['Id'] == now and not down
            pg.draw.rect(s, (42, 33, 22) if cur else (28, 23, 18), (x, top, bw - 8, 52), border_radius=6)
            pg.draw.rect(s, AMBER if cur else (74, 60, 46), (x, top, bw - 8, 52), 2 if cur else 1, border_radius=6)
            nm = c['Name'] if len(c['Name']) < 15 else c['Name'][:14] + '.'
            s.blit(small.render(nm + ('  <' if cur else ''), True, AMBER if cur else (DIM if down else INK)), (x + 8, top + 5))
            s.blit(small.render('down' if down else 'HP %d/%d' % (c['Hp']['cur'], c['Hp']['max']), True, (192, 64, 42) if down else INK), (x + 8, top + 22))
            frac = max(0.0, min(1.0, c['Hp']['cur'] / float(c['Hp']['max'] or 1)))
            pg.draw.rect(s, HPBG, (x + 8, top + 40, bw - 28, 5))
            pg.draw.rect(s, _hp_col(frac), (x + 8, top + 40, int((bw - 28) * frac), 5))
        rl = last_roll(lines[-40:])
        if rl:
            _die(pg, s, big, br.right - 60, br.y + 8, rl[1])
            who = rl[0].split(' attacks ')[0].split(',')[0][:12]
            t = small.render(who, True, DIM)
            s.blit(t, (min(br.right - 6 - t.get_width(), br.right - 36 - t.get_width() // 2), br.y + 62))
        lh = small.get_height() + 3
        y = br.bottom + 6
        fit = max(1, (r.bottom - y) // lh)
        shown = []
        for raw in lines[-60:]:
            shown += front.wrap(str(raw), small, r.w - 16) if raw else ['']
        for ln in shown[-fit:]:
            s.blit(small.render(ln, True, ROLLC if ln.startswith('[ROLL]') else INK), (r.x + 6, y))
            y += lh
    return paint
