"""make_board_art_v03.py - GRINDLINE board art v0.3 (0.7.4, Claude): v0.2 plus town dressing and set-back lots.
Was: make_board_art.py - GRINDLINE board art v0.2, anime/kawaii (Dexter, 12-17).
A painted top-down map of the lazy-8 Crosstown, laid out from Coro's M4 tokens (the same x,z for every stop and
building pad), so it can lie under the 3D road as the table mat, or serve as the miniature view and the 2D board.
Also writes 28 stop tiles (256px) and a clock-tower dial (512px) as textures.
  python make_board_art.py [grindline_style_tokens.json] [outdir]"""
import sys, os, json, math, random
import cairocffi as cairo
from kawaii import *

TOK = sys.argv[1] if len(sys.argv) > 1 else 'grindline_style_tokens.json'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'board'
T = json.load(open(TOK, encoding='utf-8'))
SP = T['lazy8_track']['spaces']
DC = {k: hexc(v['primary']) for k, v in T['palette']['districts'].items()}
K = 80; W, H = 3440, 2220; CX, CY = W / 2, 1120
def P(x, z): return CX + x * K, CY - z * K
SHORT = {'Walk-Up Apts': 'Walk-Ups', 'Life Crossroads': 'Crossroads', 'QuickCup Coffee': 'QuickCup', 'Gridlock Zone': 'Gridlock',
         'Pawn & Refurb': 'Pawn', 'Payday / Hustle': 'Payday', 'Corner Bodega': 'Bodega', 'Northgate Campus': 'Campus',
         'Family Milestone': 'Family', 'Trades Hall': 'Trades Hall', 'DMV / Permit Office': 'Permits', 'Crosstown Clinic': 'Clinic',
         'Market Pulse': 'Market', 'Gym & Sauna': 'Gym', 'Midtown Towers': 'Towers', 'CTSE Exchange': 'Exchange',
         'Audit / Legal': 'Audit', 'FinePrint Mutual': 'FinePrint', 'City Hall / Courts': 'City Hall', 'Harborline Lofts': 'Lofts',
         'Auto & Tech': 'Auto & Tech', 'Street Wildcard': 'Wildcard', 'Media Studio': 'Studio', 'The Boardwalk': 'Boardwalk'}
GLYPH = {'crossroads': '?', 'sticky_trap': '!', 'payday': '$', 'market_pulse': '%', 'audit': '§', 'wildcard': '*', 'family': 'heart'}
rnd = random.Random(7)


def road_pts(u0, u1, n=400):
    return [P(-18 * math.sin(u), -9 * math.sin(2 * u)) for u in [u0 + (u1 - u0) * i / n for i in range(n + 1)]]


def stroke_path(c, pts, col, w, cap=cairo.LINE_CAP_ROUND, dash=None):
    c.new_path(); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]
    c.set_source_rgba(*col) if len(col) == 4 else c.set_source_rgb(*col)
    c.set_line_width(w); c.set_line_cap(cap); c.set_line_join(cairo.LINE_JOIN_ROUND)
    if dash: c.set_dash(dash)
    c.stroke(); c.set_dash([])


def draw_road(c, u0, u1, bridge=False):
    pts = road_pts(u0, u1)
    if bridge:
        stroke_path(c, [(x + 14, y + 22) for x, y in pts], (0.1, 0.06, 0.15, 0.25), 1.35 * K + 30)
    cap = cairo.LINE_CAP_BUTT if bridge else cairo.LINE_CAP_ROUND
    stroke_path(c, pts, INK, 1.35 * K + 26, cap)
    stroke_path(c, pts, (1, 1, 1), 1.35 * K + 12, cap)
    stroke_path(c, pts, hexc('#CFC6DA'), 1.35 * K - 6, cap)
    stroke_path(c, pts, hexc('#FFD86B'), 7, cairo.LINE_CAP_ROUND, [26, 22])
    if bridge:
        for side in (-1, 1):                       # railings
            off = []
            for i in range(len(pts)):
                a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]
                dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
                off.append((pts[i][0] - dy / L * side * (1.35 * K / 2 + 10), pts[i][1] + dx / L * side * (1.35 * K / 2 + 10)))
            stroke_path(c, off, hexc('#FF9EC4'), 10, cairo.LINE_CAP_ROUND, [4, 16])


def blob(c, cx, cy, rx, ry, seed, n=14, wob=0.12):
    r = random.Random(seed); pts = []
    for i in range(n):
        a = 2 * math.pi * i / n; k = 1 + r.uniform(-wob, wob); pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    c.new_path(); c.move_to(*[(pts[-1][0] + pts[0][0]) / 2, (pts[-1][1] + pts[0][1]) / 2])
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]; c.curve_to(p[0], p[1], p[0], p[1], (p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    c.close_path()


def tree(c, x, y, s, col=None, mood='cute'):
    col = col or hexc('#7BD389')
    c.new_path(); rrect(c, x - 8 * s, y - 4 * s, 16 * s, 34 * s, 6 * s); fill_ink(c, hexc('#B98154'), 4 * s)
    c.new_path(); c.arc(x, y - 30 * s, 40 * s, 0, 2 * math.pi); fill_ink(c, col, 5 * s)
    c.new_path(); c.arc(x - 12 * s, y - 44 * s, 10 * s, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.45); c.fill()
    face(c, x, y - 26 * s, 0.42 * s, mood)


def label(c, txt, x, y, col):
    c.select_font_face(TITLE_FONT, 0, 1); c.set_font_size(30); tw = c.text_extents(txt)[4]
    rrect(c, x - tw / 2 - 16, y - 24, tw + 32, 44, 22); fill_ink(c, WHITE, 4)
    c.new_path(); c.move_to(x - tw / 2, y + 9); c.set_source_rgb(*col); c.show_text(txt)


# ---------------- roadside buildings (front-on, standing on the pad) -------------------
def bld_house(c, x, y, s, body, roof, mood, shop=False, tall=1.0, heart_roof=False):
    h = 110 * s * tall; w = 110 * s
    rrect(c, x - w / 2, y - h, w, h, 14 * s); fill_ink(c, body, 5)
    if heart_roof:
        heart(c, x, y - h - 18 * s, 42 * s, hexc('#FF7FA8'), 5)
    else:
        c.new_path(); c.move_to(x - w / 2 - 14 * s, y - h + 8 * s); c.line_to(x, y - h - 48 * s); c.line_to(x + w / 2 + 14 * s, y - h + 8 * s); c.close_path()
        fill_ink(c, roof, 5)
    rows = max(1, int(tall * 1.6))
    for r in range(rows):
        for sx in (-1, 1):
            rrect(c, x + sx * 28 * s - 12 * s, y - h + 16 * s + r * 34 * s, 24 * s, 22 * s, 5 * s); fill_ink(c, hexc('#FFF2B8'), 3)
    if shop:
        c.new_path()
        for i in range(5):
            rrect(c, x - w / 2 - 6 * s + i * (w + 12 * s) / 5, y - 52 * s, (w + 12 * s) / 5, 20 * s, 4 * s)
            c.set_source_rgb(*(hexc('#FF6F91') if i % 2 == 0 else WHITE)); c.fill()
        rrect(c, x - w / 2 - 6 * s, y - 52 * s, w + 12 * s, 20 * s, 4 * s); c.set_source_rgb(*INK); c.set_line_width(3); c.stroke(); c.new_path()
    face(c, x, y - 22 * s, 0.5 * s, mood)


def bld_tower(c, x, y, s, body, mood, tall=1.0):
    h = 240 * s * tall; w = 96 * s
    rrect(c, x - w / 2, y - h, w, h, 16 * s); fill_ink(c, body, 5)
    for r in range(max(2, int(6 * tall))):
        for col in range(3):
            rrect(c, x - w / 2 + 12 * s + col * 26 * s, y - h + 14 * s + r * 26 * s, 18 * s, 16 * s, 3 * s)
            c.set_source_rgb(*(hexc('#E9F6FF') if (r + col) % 3 else hexc('#FFF2B8'))); c.fill()
    rrect(c, x - w / 2 - 6 * s, y - h - 14 * s, w + 12 * s, 18 * s, 6 * s); fill_ink(c, hexc('#E5C16C'), 4)
    face(c, x, y - 28 * s, 0.48 * s, mood)


def bld_hut(c, x, y, s, body, mood, wheel=False):
    if wheel:
        c.new_path(); c.arc(x, y - 110 * s, 80 * s, 0, 2 * math.pi); fill_ink(c, WHITE, 5)
        for i in range(8):
            a = i * math.pi / 4
            c.new_path(); c.move_to(x, y - 110 * s); c.arc(x, y - 110 * s, 74 * s, a, a + math.pi / 4); c.close_path()
            c.set_source_rgb(*(hexc('#FF9EC4') if i % 2 else hexc('#FFE27A'))); c.fill()
        c.new_path(); c.arc(x, y - 110 * s, 80 * s, 0, 2 * math.pi); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
        c.new_path(); c.move_to(x - 40 * s, y); c.line_to(x, y - 110 * s); c.line_to(x + 40 * s, y); c.set_line_width(8 * s); c.stroke()
        face(c, x, y - 110 * s, 0.55 * s, mood); return
    w = 120 * s; h = 80 * s
    rrect(c, x - w / 2, y - h, w, h, 10 * s); c.set_source_rgb(*WHITE); c.fill()
    c.save(); rrect(c, x - w / 2, y - h, w, h, 10 * s); c.clip()
    for i in range(8):
        if i % 2: c.rectangle(x - w / 2 + i * w / 8, y - h, w / 8, h); c.set_source_rgb(*body); c.fill()
    c.restore(); rrect(c, x - w / 2, y - h, w, h, 10 * s); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke(); c.new_path()
    c.new_path(); c.move_to(x - w / 2 - 16 * s, y - h + 4 * s); c.line_to(x, y - h - 44 * s); c.line_to(x + w / 2 + 16 * s, y - h + 4 * s); c.close_path()
    fill_ink(c, hexc('#4FC3F7'), 5)
    face(c, x, y - 34 * s, 0.5 * s, mood)


def bld_sign(c, x, y, s, kind, col):
    mood = {'sticky_trap': 'grumpy', 'audit': 'tired', 'payday': 'happy', 'wildcard': 'shock'}.get(kind, 'cute')
    if kind == 'sticky_trap':                                   # a traffic cone
        c.new_path(); c.move_to(x - 56 * s, y); c.line_to(x - 14 * s, y - 140 * s); c.line_to(x + 14 * s, y - 140 * s); c.line_to(x + 56 * s, y); c.close_path()
        fill_ink(c, hexc('#FF8A3D'), 5)
        rrect(c, x - 40 * s, y - 92 * s, 80 * s, 18 * s, 4 * s); c.set_source_rgb(*WHITE); c.fill()
        rrect(c, x - 70 * s, y - 10 * s, 140 * s, 16 * s, 6 * s); fill_ink(c, hexc('#FF8A3D'), 4)
        face(c, x, y - 44 * s, 0.42 * s, mood); return
    if kind == 'payday':
        c.new_path(); c.arc(x, y - 70 * s, 64 * s, 0, 2 * math.pi); fill_ink(c, hexc('#FFD24A'), 6)
        c.new_path(); c.arc(x, y - 70 * s, 50 * s, 0, 2 * math.pi); c.set_source_rgb(*hexc('#FFE98A')); c.fill()
        text_c(c, '$', x + 38 * s, y - 106 * s, TITLE_FONT, 40 * s, WHITE, 1, INK, 5)
        face(c, x, y - 64 * s, 0.6 * s, mood); return
    if kind == 'wildcard':
        star(c, x, y - 70 * s, 72 * s, hexc('#FFE27A'), 6); face(c, x, y - 62 * s, 0.5 * s, mood)
        for dx, dy in ((-70, -120), (72, -130), (80, -20)): sparkle(c, x + dx * s, y + dy * s, 16 * s, WHITE)
        return
    if kind == 'audit':                                         # a magnifying glass
        c.new_path(); c.move_to(x + 30 * s, y - 40 * s); c.line_to(x + 70 * s, y); c.set_source_rgb(*INK); c.set_line_width(26 * s); c.stroke()
        c.new_path(); c.move_to(x + 30 * s, y - 40 * s); c.line_to(x + 70 * s, y); c.set_source_rgb(*hexc('#B98154')); c.set_line_width(14 * s); c.stroke()
        c.new_path(); c.arc(x - 10 * s, y - 80 * s, 58 * s, 0, 2 * math.pi); fill_ink(c, hexc('#E5C16C'), 6)
        c.new_path(); c.arc(x - 10 * s, y - 80 * s, 44 * s, 0, 2 * math.pi); c.set_source_rgb(*hexc('#E9F6FF')); c.fill()
        face(c, x - 10 * s, y - 78 * s, 0.48 * s, mood); return
    if kind == 'market_pulse':                                  # a ticker board
        c.new_path(); c.move_to(x, y); c.line_to(x, y - 60 * s); c.set_source_rgb(*INK); c.set_line_width(12 * s); c.stroke()
        rrect(c, x - 66 * s, y - 150 * s, 132 * s, 96 * s, 14 * s); fill_ink(c, hexc('#2A2233'), 5)
        c.new_path(); c.move_to(x - 50 * s, y - 72 * s); c.line_to(x - 20 * s, y - 92 * s); c.line_to(x + 4 * s, y - 80 * s); c.line_to(x + 46 * s, y - 128 * s)
        c.set_source_rgb(*hexc('#5BE39A')); c.set_line_width(8 * s); c.stroke()
        c.new_path(); c.move_to(x + 46 * s, y - 128 * s); c.line_to(x + 24 * s, y - 124 * s); c.line_to(x + 44 * s, y - 108 * s); c.close_path(); c.set_source_rgb(*hexc('#5BE39A')); c.fill()
        return
    # crossroads: a signpost
    c.new_path(); c.move_to(x, y); c.line_to(x, y - 150 * s); c.set_source_rgb(*INK); c.set_line_width(16 * s); c.stroke()
    c.new_path(); c.move_to(x, y); c.line_to(x, y - 150 * s); c.set_source_rgb(*hexc('#B98154')); c.set_line_width(8 * s); c.stroke()
    for dy, d, cc in ((-130, 1, '#FF9EC4'), (-90, -1, '#9AD7FF')):
        c.new_path(); c.move_to(x - d * 10 * s, y + (dy - 16) * s); c.line_to(x + d * 70 * s, y + (dy - 16) * s); c.line_to(x + d * 90 * s, y + dy * s)
        c.line_to(x + d * 70 * s, y + (dy + 16) * s); c.line_to(x - d * 10 * s, y + (dy + 16) * s); c.close_path(); fill_ink(c, hexc(cc), 4)
    face(c, x + 30 * s, y - 92 * s, 0.32 * s, 'cute')


def building(c, sp, x, y, below=False):
    d = sp['district']; col = DC[d]; k = sp['kind']; mood = 'cute' if sp['idx'] % 3 else 'happy'
    s = 0.85
    if k in ('crossroads', 'sticky_trap', 'payday', 'wildcard', 'audit', 'market_pulse'):
        bld_sign(c, x, y, s, k, col)
    elif k == 'family':
        bld_house(c, x, y, s, hexc('#FFE3EC'), col, 'happy', heart_roof=True)
    elif sp['name'] == 'The Boardwalk':
        bld_hut(c, x, y, s, col, 'happy', wheel=True)
    elif d == 'Southside':
        bld_house(c, x, y, s, mix(col, WHITE, 0.25), mix(col, INK, 0.25), mood, shop=(k == 'shop'))
    elif d == 'Northgate':
        bld_house(c, x, y, s, hexc('#E9E2D4'), mix(col, WHITE, 0.1), mood, shop=(k == 'shop'), tall=1.3)
    elif d == 'Midtown':
        bld_tower(c, x, y, s, mix(col, hexc('#B8C7D4'), 0.5), mood, 0.62 if below else 1.0)
    else:
        bld_hut(c, x, y, s, mix(col, WHITE, 0.2), mood)


def stop_disc(c, sp, x, y, r=46):
    col = DC[sp['district']]
    c.new_path(); c.arc(x + 4, y + 6, r + 8, 0, 2 * math.pi); c.set_source_rgba(0.1, 0.05, 0.15, 0.25); c.fill()
    c.new_path(); c.arc(x, y, r + 8, 0, 2 * math.pi); fill_ink(c, WHITE, 5)
    c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()
    c.new_path(); c.arc(x - r * 0.35, y - r * 0.4, r * 0.22, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.45); c.fill()
    text_c(c, '%02d' % sp['idx'], x, y + r * 0.36, TITLE_FONT, r * 0.95, WHITE, 1, INK, 6)
    g = GLYPH.get(sp['kind'])
    if g:
        bx, by = x + r * 0.78, y - r * 0.78
        c.new_path(); c.arc(bx, by, r * 0.42, 0, 2 * math.pi); fill_ink(c, hexc('#FFE27A'), 4)
        if g == 'heart': heart(c, bx, by + 2, r * 0.2, hexc('#FF7FA8'), 2.5)
        elif g == '*': star(c, bx, by, r * 0.26, WHITE, 2.5)
        else: text_c(c, g, bx, by + r * 0.2, TITLE_FONT, r * 0.56, INK)


def clock_tower(c, x, y, s=1.0):
    rrect(c, x - 60 * s, y - 330 * s, 120 * s, 330 * s, 18 * s); fill_ink(c, hexc('#F3E3C8'), 6)
    for i in range(4):
        rrect(c, x - 30 * s, y - 120 * s - i * 50 * s, 60 * s, 28 * s, 8 * s); fill_ink(c, hexc('#FFF2B8'), 3)
    c.new_path(); c.move_to(x - 84 * s, y - 330 * s); c.line_to(x, y - 450 * s); c.line_to(x + 84 * s, y - 330 * s); c.close_path(); fill_ink(c, hexc('#C9A24D'), 6)
    star(c, x, y - 462 * s, 20 * s, hexc('#FFE27A'))
    c.new_path(); c.arc(x, y - 330 * s, 78 * s, 0, 2 * math.pi); fill_ink(c, hexc('#C9A24D'), 7)
    dial(c, x, y - 330 * s, 64 * s)
    rrect(c, x - 90 * s, y - 20 * s, 180 * s, 26 * s, 10 * s); fill_ink(c, hexc('#C9A24D'), 5)


def dial(c, x, y, r):
    c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); fill_ink(c, CREAM, max(3, r * 0.06))
    for i in range(12):
        a = i * math.pi / 6
        c.new_path(); c.arc(x + r * 0.82 * math.sin(a), y - r * 0.82 * math.cos(a), r * (0.07 if i % 3 == 0 else 0.04), 0, 2 * math.pi); c.set_source_rgb(*INK); c.fill()
    c.new_path(); c.move_to(x, y - r * 0.1); c.line_to(x, y - r * 0.6); c.move_to(x, y - r * 0.1); c.line_to(x + r * 0.42, y - r * 0.32)
    c.set_source_rgb(*hexc('#C9A24D')); c.set_line_width(r * 0.08); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    face(c, x, y + r * 0.25, r / 110, 'happy')


def boat(c, x, y, s):
    c.new_path(); c.move_to(x - 70 * s, y - 20 * s); c.line_to(x + 70 * s, y - 20 * s); c.curve_to(x + 60 * s, y + 20 * s, x - 60 * s, y + 20 * s, x - 70 * s, y - 20 * s)
    c.close_path(); fill_ink(c, hexc('#FF9EC4'), 5)
    c.new_path(); c.move_to(x, y - 20 * s); c.line_to(x, y - 110 * s); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
    c.new_path(); c.move_to(x + 4 * s, y - 106 * s); c.line_to(x + 60 * s, y - 34 * s); c.line_to(x + 4 * s, y - 34 * s); c.close_path(); fill_ink(c, WHITE, 4)
    face(c, x - 20 * s, y - 2 * s, 0.32 * s, 'happy')


def duck(c, x, y, s):
    ellipse(c, x, y, 30 * s, 20 * s); fill_ink(c, hexc('#FFE27A'), 4)
    c.new_path(); c.arc(x + 22 * s, y - 20 * s, 16 * s, 0, 2 * math.pi); fill_ink(c, hexc('#FFE27A'), 4)
    c.new_path(); c.move_to(x + 36 * s, y - 22 * s); c.line_to(x + 52 * s, y - 18 * s); c.line_to(x + 36 * s, y - 14 * s); c.close_path(); fill_ink(c, hexc('#FF8A3D'), 3)
    c.new_path(); c.arc(x + 26 * s, y - 24 * s, 3.2 * s, 0, 2 * math.pi); c.set_source_rgb(*INK); c.fill()


def cloud(c, x, y, s):
    for dx, dy, r in ((-60, 10, 44), (0, -14, 60), (64, 8, 46), (0, 26, 50)):
        c.new_path(); c.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi); c.set_source_rgb(*INK); c.set_line_width(10); c.stroke()
    for dx, dy, r in ((-60, 10, 44), (0, -14, 60), (64, 8, 46), (0, 26, 50)):
        c.new_path(); c.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi); c.set_source_rgb(*WHITE); c.fill()
    face(c, x, y + 6 * s, 0.45 * s, 'sleepy')


def laundry(c, x0, y0, x1, y1):
    c.new_path(); c.move_to(x0, y0); c.curve_to((x0 + x1) / 2, y0 + 30, (x0 + x1) / 2, y1 + 30, x1, y1); c.set_source_rgb(*INK); c.set_line_width(3); c.stroke()
    cols = ['#FF9EC4', '#9AD7FF', '#FFE27A', '#A8E6CF', '#D7C8FF']
    for i in range(5):
        t = (i + 1) / 6; x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t + 22 * math.sin(math.pi * t)
        rrect(c, x - 12, y, 24, 30, 5); fill_ink(c, hexc(cols[i]), 3)



# ======================================================================================================
# v0.3 (0.7.4): lots set back from the road so every name label shows in full, labels in front of their
# lot (toward the player's camera), and a cosy town: grass verges and flowers along the road, a paved yard
# with a hedge and picket fence around each lot, a stepping-stone path to the road, trees in open ground.
# Writes <game>/grindline_lots.json (lot centre, lot yaw, label centre) that grindline3d.py reads.
# ======================================================================================================
LOT_HW, LOT_HD = 0.86, 0.72          # 3D plinth half-extents (1.58 x 1.30 coaster + porches/wings)
SHADOW = float(os.environ.get("LOT_SHADOW", "0.9"))                        # ground hidden behind a building from the default camera (south, 38 deg)
ROAD_HALF = 0.84                     # painted road half-width incl. its ink edge
road_pts_all = [(-18 * math.sin(2 * math.pi * i / 1600), -9 * math.sin(4 * math.pi * i / 1600)) for i in range(1600)]


def road_y(u):
    """Height of the 3D road (same as grindline3d.lazy8_point): the bridge and two hills are raised."""
    um = u % (2 * math.pi)
    return (0.05 + 0.62 * math.exp(-((min(um, 2 * math.pi - um)) / 0.26) ** 2)
            + 0.30 * math.exp(-((um - 0.72 * math.pi) / 0.35) ** 2) + 0.85 * math.exp(-((um - 1.28 * math.pi) / 0.38) ** 2))


ROAD3D = [(-18 * math.sin(2 * math.pi * i / 800), -9 * math.sin(4 * math.pi * i / 800), road_y(2 * math.pi * i / 800)) for i in range(800)]


def label_clear_of_3d_road(r):
    """The 3D road is 1.58 wide and stands up to 0.9 high on the hills; a label just north of a raised stretch
    disappears behind it from the camera. Needs clearance plus the road's 'shadow' when the label is behind it."""
    pts = list(r)
    for i in range(4):
        a, b = r[i], r[(i + 1) % 4]
        pts += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (0.25, 0.5, 0.75)]
    for x, z in pts:
        for rx, rz, ry in ROAD3D:
            d = math.hypot(x - rx, z - rz)
            need = 0.79 + 0.14
            if z > rz and ry > 0.08:
                need += (ry - 0.05) * 1.35
            if d < need:
                return False
    return True
GAME_DIR = os.path.dirname(os.path.abspath(TOK))


def W2(px, py): return ((px - CX) / K, (CY - py) / K)


def poly_corners(cx, cz, yaw, hw=LOT_HW, hd=LOT_HD):
    c_, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [(cx + a * c_ + b * s_, cz - a * s_ + b * c_) for a, b in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]


def sat(p, q):
    for poly in (p, q):
        for i in range(len(poly)):
            x1, z1 = poly[i]; x2, z2 = poly[(i + 1) % len(poly)]; ax = (-(z2 - z1), x2 - x1)
            pa = [x * ax[0] + z * ax[1] for x, z in p]; qa = [x * ax[0] + z * ax[1] for x, z in q]
            if max(pa) < min(qa) or max(qa) < min(pa):
                return False
    return True


def rect(cx, cz, hw, hh, m=0.0):
    return [(cx - hw - m, cz - hh - m), (cx + hw + m, cz - hh - m), (cx + hw + m, cz + hh + m), (cx - hw - m, cz + hh + m)]


def hull(pts):
    pts = sorted(set(pts))
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def road_dist(x, z):
    return min(math.hypot(x - rx, z - rz) for rx, rz in road_pts_all[::3])


def poly_clear_of_road(poly, clear):
    pts = list(poly)
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        pts += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (0.25, 0.5, 0.75)]
    return all(road_dist(x, z) >= clear for x, z in pts)


def label_size(txt, fs=31):
    sf_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8); c_ = cairo.Context(sf_)
    c_.select_font_face(TITLE_FONT, 0, 1); c_.set_font_size(fs); tw = c_.text_extents(txt)[4]
    return (tw + 34) / 2 / K, 23 / K


FIXED = []     # things painted on the mat that nothing may cover: (cx, cz, hw, hh)
FIXED.append((0.0, 10.9 - 0.1, 4.7, 0.85))                                   # CROSSTOWN cartouche
FIXED.append(W2(CX, CY + 3.9 * K + 108 - 2) + (2.0, 0.32))                    # Crosstown Station label
for d_, (lx_, lz_) in {'SOUTHSIDE': (-12.6, -4.1), 'NORTHGATE': (-12.6, 4.1), 'MIDTOWN': (12.6, -4.25), 'HARBORLINE': (12.6, 4.25)}.items():
    FIXED.append((lx_, lz_ - 0.25, 3.0, 0.42))
FIXED.append((SP[0]['x'] + 1.38, SP[0]['z'] - 1.05, 0.95, 0.32))             # START
FIXED.append((-3.6, 11.0, 1.4, 0.9)); FIXED.append((4.2, -11.3, 1.1, 0.75))    # clouds
MAT_HALF_X, MAT_ZMIN, MAT_ZMAX = W / 2 / K - 0.25, -(H - CY) / K + 0.3, CY / K - 0.3


CUR_SCALE = [1.0]
SCALES = {}


def solve_layout():
    """Place 28 lots and their labels. Greedy, nearest-to-the-old-pad first, with a second pass."""
    placed, labels = {}, {}
    def ok_lot(i, poly, cx, cz):
        if not poly_clear_of_road(poly, ROAD_HALF + 0.30): return False
        xs_ = [q[0] for q in poly]; zs_ = [q[1] for q in poly]
        if max(abs(min(xs_)), abs(max(xs_))) > MAT_HALF_X + 0.05 or min(zs_) < MAT_ZMIN + 0.1 or max(zs_) > MAT_ZMAX: return False
        if any(sat(poly, rect(*f, 0.12)) for f in FIXED): return False
        for j, (pp, _, _, _) in placed.items():
            if j != i and sat(hull(poly + [(x, z + 0.0) for x, z in poly]), poly_corners(*pp, hw=LOT_HW + 0.32, hd=LOT_HD + 0.32)):
                return False
        for j, (lc, lsz) in labels.items():
            if j == i: continue
            if sat(poly, rect(*lc, *lsz, 0.14)): return False
            if sat(hull(poly + [(x, z + SHADOW * CUR_SCALE[0]) for x, z in poly]), rect(*lc, *lsz, 0.02)): return False
        return True
    def label_spots(cx, cz, yaw, poly, lsz):
        xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
        zmin = min(zs); hw, hh = lsz
        out = [(cx, zmin - hh - 0.22)]                                   # in front (camera side)
        for side in (-1, 1):                                             # beside, low
            out.append((cx + side * ((max(xs) - min(xs)) / 2 + hw + 0.18), zmin + hh + 0.05))
        for side in (-1, 1):                                             # in front, slid sideways
            out.append((cx + side * 0.55, zmin - hh - 0.22))
        out.append((cx, zmin - hh - 0.55))
        return out
    def ok_label(i, lc, lsz, own_poly):
        r = rect(*lc, *lsz, 0.0)
        if not poly_clear_of_road(rect(*lc, *lsz, 0.06), ROAD_HALF + 0.12): return False
        if not label_clear_of_3d_road(rect(*lc, *lsz, 0.0)): return False
        if abs(lc[0]) + lsz[0] > MAT_HALF_X or lc[1] - lsz[1] < MAT_ZMIN or lc[1] + lsz[1] > MAT_ZMAX: return False
        if any(sat(r, rect(*f, 0.12)) for f in FIXED): return False
        if sat(rect(*lc, *lsz, 0.10), own_poly): return False
        for j, (pp, _, _, pol) in placed.items():
            if j == i: continue
            if sat(rect(*lc, *lsz, 0.14), pol): return False
            if sat(hull(pol + [(x, z + SHADOW * SCALES.get(j, 1.0)) for x, z in pol]), r): return False
        for j, (lc2, lsz2) in labels.items():
            if j != i and sat(rect(*lc, *lsz, 0.10), rect(*lc2, *lsz2)): return False
        # the stop's own tile must stay readable too
        for sp2 in SP:
            if sat(rect(*lc, *lsz, 0.05), rect(sp2['x'], sp2['z'], 0.76, 0.76)): return False
        return True
    order = sorted(SP, key=lambda s: s['idx'])
    for _pass in range(3):
        for sp in order:
            i = sp['idx']; rx, rz = sp['x'], sp['z']; bx0, by0, bz0 = sp['building_xyz']
            placed.pop(i, None); labels.pop(i, None)
            nx, nz = bx0 - rx, bz0 - rz; d0 = math.hypot(nx, nz); nx, nz = nx / d0, nz / d0; tx, tz = -nz, nx
            txt = SHORT.get(sp['name'], sp['name']); lsz = label_size(txt)
            best = None
            for sc_try in (1.0, 0.9, 0.8, 0.72):
              CUR_SCALE[0] = sc_try
              if best is not None: break
              for di in range(-8, 70):
                  d = d0 + di * 0.06
                  if best is not None and abs(d - d0) > best[0] + 0.01:
                      break
                  for si in sorted(range(-24, 25), key=abs):
                      s = si * 0.06
                      cost = abs(d - d0) * (1.0 if d >= d0 else 2.0) + abs(s) * 1.4
                      if best is not None and cost >= best[0]:
                          continue
                      cx, cz = rx + nx * d + tx * s, rz + nz * d + tz * s
                      yaw = 180.0                     # every building faces the camera (south), door and face in view
                      poly = poly_corners(cx, cz, yaw, LOT_HW * CUR_SCALE[0], LOT_HD * CUR_SCALE[0])
                      if not ok_lot(i, poly, cx, cz):
                          continue
                      for k, lc in enumerate(label_spots(cx, cz, yaw, poly, lsz)):
                          if ok_label(i, lc, lsz, poly):
                              best = (cost + k * 0.35, cx, cz, yaw, lc, poly, CUR_SCALE[0])
                              break
            if best is None:
                raise SystemExit(f'no lot for stop {i}')
            _, cx, cz, yaw, lc, poly, scl = best
            placed[i] = ((cx, cz, yaw), by0, txt, poly); labels[i] = (lc, lsz); SCALES[i] = scl
    return placed, labels


def verge_and_flowers(c, lots_polys, label_rects):
    """Grass verges along the whole road with little flowers; drawn under the road."""
    pts = road_pts(0, 2 * math.pi, 1600)
    stroke_path(c, pts, mix(hexc('#9FD98A'), INK, 0.35), 1.35 * K + 26 + 2 * 0.40 * K + 8)
    stroke_path(c, pts, hexc('#BFE8A6'), 1.35 * K + 26 + 2 * 0.40 * K)
    fr = random.Random(74)
    cols = ['#FF9EC4', '#FFE27A', '#FFFFFF', '#C9B6FF', '#FFB38A']
    for i in range(0, 1600, 7):
        u = 2 * math.pi * i / 1600
        x, z = -18 * math.sin(u), -9 * math.sin(2 * u)
        dx, dz = -18 * math.cos(u), -18 * math.cos(2 * u)
        L = math.hypot(dx, dz) or 1; nx_, nz_ = -dz / L, dx / L
        for side in (-1, 1):
            off = side * (ROAD_HALF + 0.20 + fr.uniform(-0.06, 0.06))
            fx, fz = x + nx_ * off, z + nz_ * off
            if any(math.hypot(fx - s['x'], fz - s['z']) < 1.05 for s in SP): continue
            if abs(fx) < 2.2 and abs(fz) < 2.2: continue     # the crossing
            if fr.random() < 0.55: continue
            px, py = P(fx, fz); r = fr.uniform(5, 8)
            col = hexc(fr.choice(cols))
            for k in range(5):
                a = k * 2 * math.pi / 5
                c.new_path(); c.arc(px + math.cos(a) * r, py + math.sin(a) * r, r * 0.7, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()
            c.new_path(); c.arc(px, py, r * 0.5, 0, 2 * math.pi); c.set_source_rgb(*hexc('#FFC94A')); c.fill()


def yard(c, sp, cx, cz, yaw, poly, sc=1.0):
    """Paved yard, hedge on the back and sides, picket fence each side of the gate, stepping stones to the road."""
    col = DC[sp['district']]
    ypoly = poly_corners(cx, cz, yaw, LOT_HW * sc + 0.22, LOT_HD * sc + 0.22)
    pts = [P(*p) for p in ypoly]
    c.new_path(); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path()
    c.set_source_rgb(*mix(hexc('#F6EEDC'), col, 0.10)); c.fill_preserve(); c.set_source_rgb(*mix(col, INK, 0.35)); c.set_line_width(4); c.stroke()
    # paving grid
    c.save(); c.new_path(); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path(); c.clip()
    for k in range(-6, 7):
        a = poly_corners(cx, cz, yaw, LOT_HW + 0.22, 0.0)
        for t in (k * 0.22,):
            p1 = (cx + (-(LOT_HW + 0.3)) * math.cos(math.radians(yaw)) + t * math.sin(math.radians(yaw)),
                  cz - (-(LOT_HW + 0.3)) * math.sin(math.radians(yaw)) + t * math.cos(math.radians(yaw)))
            p2 = (cx + (LOT_HW + 0.3) * math.cos(math.radians(yaw)) + t * math.sin(math.radians(yaw)),
                  cz - (LOT_HW + 0.3) * math.sin(math.radians(yaw)) + t * math.cos(math.radians(yaw)))
            c.new_path(); c.move_to(*P(*p1)); c.line_to(*P(*p2)); c.set_source_rgba(*mix(col, INK, 0.2), 0.12); c.set_line_width(2); c.stroke()
    c.restore()
    # Edges of the yard in world space; the front (south) faces the camera and gets a picket fence with a gate,
    # the edge facing the road is left open for stepping stones, the rest get a round hedge.
    hp = poly_corners(cx, cz, yaw, LOT_HW * sc + 0.30, LOT_HD * sc + 0.30)
    edges = [(hp[k], hp[(k + 1) % 4]) for k in range(4)]
    def normal(e):
        (x1, z1), (x2, z2) = e; mx, mz = (x1 + x2) / 2 - cx, (z1 + z2) / 2 - cz; L = math.hypot(mx, mz) or 1
        return mx / L, mz / L
    front = min(edges, key=lambda e: normal(e)[1])
    tx_, tz_ = sp['x'] - cx, sp['z'] - cz; L = math.hypot(tx_, tz_) or 1
    roadward = max(edges, key=lambda e: normal(e)[0] * tx_ / L + normal(e)[1] * tz_ / L)
    def bumps(a, b, frac=1.0):
        n = max(3, int(math.hypot(b[0] - a[0], b[1] - a[1]) * frac / 0.20))
        for k in range(n + 1):
            t = k / n * frac
            x = a[0] + (b[0] - a[0]) * t; z = a[1] + (b[1] - a[1]) * t
            px, py = P(x, z)
            c.new_path(); c.arc(px, py, 11, 0, 2 * math.pi); fill_ink(c, hexc('#7CCB74'), 3)
    def pickets(a, b, gap=True):
        n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.14)
        for k in range(n + 1):
            t = k / max(1, n)
            if gap and 0.36 < t < 0.64: continue
            x = a[0] + (b[0] - a[0]) * t; z = a[1] + (b[1] - a[1]) * t
            px, py = P(x, z)
            rrect(c, px - 4, py - 9, 8, 18, 3); fill_ink(c, WHITE, 2.5)
    for e in edges:
        if e is front:
            pickets(*e, gap=True)
        elif e is roadward:
            pickets(*e, gap=True)
        else:
            bumps(*e)
    # stepping stones: from the road-side gate to the road verge (if the road side is the front, straight out)
    gx = (roadward[0][0] + roadward[1][0]) / 2; gz = (roadward[0][1] + roadward[1][1]) / 2
    dx_, dz_ = sp['x'] - gx, sp['z'] - gz; L = math.hypot(dx_, dz_) or 1
    for k in range(0, 30):
        x = gx + dx_ / L * (0.16 + k * 0.30); z = gz + dz_ / L * (0.16 + k * 0.30)
        if road_dist(x, z) < ROAD_HALF + 0.30: break
        px, py = P(x, z); ellipse(c, px, py, 15, 10); fill_ink(c, hexc('#EDE3D2'), 3)
    # flower pots at the front corners
    for p_ in front:
        px, py = P(*p_); c.new_path(); c.arc(px, py, 12, 0, 2 * math.pi); fill_ink(c, hexc('#FF9EC4'), 3)


def scatter_trees(c, lots, labels):
    tr = random.Random(2026)
    blocked = []
    for (cx, cz, yaw), _, _, poly in lots.values():
        blocked.append(hull(poly + [(x, z + SHADOW + 0.5) for x, z in poly]))
    for lc, lsz in labels.values():
        blocked.append(rect(*lc, *lsz, 0.35))
    for f in FIXED:
        blocked.append(rect(*f, 0.3))
    placed_t = []
    for _ in range(2600):
        if len(placed_t) >= 46: break
        x = tr.uniform(-MAT_HALF_X + 0.6, MAT_HALF_X - 0.6); z = tr.uniform(MAT_ZMIN + 0.6, MAT_ZMAX - 0.6)
        if road_dist(x, z) < ROAD_HALF + 0.75: continue
        # not inside the park / bay blobs (they have their own dressing)
        if math.hypot((x + 12.6) / 6.6, z / 5.0) < 1.05 or math.hypot((x - 12.6) / 7.0, z / 5.3) < 1.05: continue
        box = rect(x, z + 0.45, 0.45, 0.65)
        if any(sat(box, b) for b in blocked): continue
        if any(math.hypot(x - a, z - b) < 1.25 for a, b in placed_t): continue
        placed_t.append((x, z))
    for x, z in sorted(placed_t, key=lambda p: -p[1]):
        px, py = P(x, z); s = tr.uniform(0.78, 1.02)
        tree(c, px, py, s, hexc(tr.choice(['#7BD389', '#9BE08A', '#8FD694', '#FFB3D1'])), tr.choice(['cute', 'happy', 'sleepy']))
    return placed_t


def main():
    MATNAME = 'board_mat_v03'
    os.makedirs(OUT, exist_ok=True)
    lots, labels = solve_layout()
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(sf)
    c.set_source_rgb(*hexc('#FFF6EA')); c.paint()
    quads = {'Southside': (-1, -1), 'Northgate': (-1, 1), 'Midtown': (1, -1), 'Harborline': (1, 1)}
    for d, (sx, sz) in quads.items():
        x, y = P(sx * 12.5, sz * 6.5); blob(c, x, y, 15 * K, 8.2 * K, hash(d) % 100, 18, 0.06)
        c.set_source_rgb(*mix(DC[d], WHITE, 0.72)); c.fill_preserve(); c.set_source_rgb(*mix(DC[d], WHITE, 0.45)); c.set_line_width(8); c.stroke()
        c.save(); blob(c, x, y, 15 * K, 8.2 * K, hash(d) % 100, 18, 0.06); c.clip(); polka(c, x - 16 * K, y - 9 * K, 32 * K, 18 * K, mix(DC[d], WHITE, 0.6), 8, 52); c.restore()
    x, y = P(12.6, 0); blob(c, x, y, 6.6 * K, 5.0 * K, 11, 16, 0.1); fill_ink(c, hexc('#FFE9B5'), 6)
    blob(c, x, y, 5.7 * K, 4.2 * K, 12, 16, 0.1); c.set_source_rgb(*hexc('#8FD3F5')); c.fill_preserve(); c.set_source_rgb(*hexc('#4FA9D8')); c.set_line_width(6); c.stroke()
    for i in range(26):
        sparkle(c, x + rnd.uniform(-4.6, 4.6) * K, y + rnd.uniform(-3.2, 3.2) * K, rnd.uniform(6, 13), WHITE, ink=False)
    for i in range(9):
        wx, wy = x + rnd.uniform(-4, 4) * K, y + rnd.uniform(-3, 3) * K
        c.new_path(); c.arc(wx, wy, 18, math.pi * 1.15, math.pi * 1.85); c.arc(wx + 34, wy, 18, math.pi * 1.15, math.pi * 1.85)
        c.set_source_rgb(1, 1, 1); c.set_line_width(4); c.stroke()
    boat(c, x - 1.6 * K, y + 0.6 * K, 1.1); duck(c, x + 2.2 * K, y - 1.2 * K, 1.0); duck(c, x + 2.9 * K, y - 0.8 * K, 0.8)
    x, y = P(-12.6, 0); blob(c, x, y, 6.2 * K, 4.6 * K, 21, 16, 0.1); fill_ink(c, hexc('#B7E8A8'), 6)
    c.new_path(); c.move_to(x - 4.6 * K, y + 1.8 * K); c.curve_to(x - 2 * K, y - 0.4 * K, x + 1 * K, y + 2.4 * K, x + 4.4 * K, y - 1.2 * K)
    c.set_source_rgb(*hexc('#F3E3C8')); c.set_line_width(36); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    ellipse(c, x + 1.2 * K, y - 1.6 * K, 1.3 * K, 0.8 * K); fill_ink(c, hexc('#8FD3F5'), 5); duck(c, x + 1.3 * K, y - 1.55 * K, 0.7)
    for tx, tz, sc in ((-4.2, -2.4, 1.0), (-2.6, -3.0, 0.8), (-0.6, 2.8, 1.1), (2.6, 2.6, 0.9), (3.8, 0.6, 1.0), (-4.4, 1.2, 0.9), (1.2, 0.6, 0.8), (-2.2, 1.0, 0.95)):
        tree(c, x + tx * K, y + tz * K, sc, hexc(rnd.choice(['#7BD389', '#9BE08A', '#FFB3D1'])), rnd.choice(['cute', 'happy', 'sleepy']))
    # yards first (under verges), then verges + flowers, then the road
    for i, ((cx, cz, yaw), _, _, poly) in sorted(lots.items(), key=lambda kv: -kv[1][0][1]):
        yard(c, SP[i], cx, cz, yaw, poly, SCALES.get(i, 1.0))
    verge_and_flowers(c, lots, labels)
    u_end = 2 * math.pi + 0.4398
    u27 = SP[27]['u_rad']
    draw_road(c, 0.4398 - 0.05, u27 + 0.05)
    x, y = P(0, -3.9)
    label(c, 'Crosstown Station', x, y + 108, INK)
    draw_road(c, u27 - 0.02, u_end + 0.02, bridge=True)
    trees = scatter_trees(c, lots, labels)
    for i, ((lx, lz), lsz) in labels.items():
        sp = SP[i]; px, py = P(lx, lz)
        label(c, SHORT.get(sp['name'], sp['name']), px, py - 1, mix(DC[sp['district']], INK, 0.35))
    for sp in SP:
        stop_disc(c, sp, *P(sp['x'], sp['z']))
    x, y = P(SP[0]['x'], SP[0]['z'])
    text_c(c, 'START', x + 110, y + 92, TITLE_FONT, 40, hexc('#FF7FA8'), 1, INK, 8)
    for d, (lx, lz) in {'SOUTHSIDE': (-12.6, -4.1), 'NORTHGATE': (-12.6, 4.1), 'MIDTOWN': (12.6, -4.25), 'HARBORLINE': (12.6, 4.25)}.items():
        x, y = P(lx, lz)
        text_c(c, d, x, y + 20, TITLE_FONT, 54, DC[d.title()], 1, INK, 10)
    cloud(c, *P(-3.6, 11.0), 0.9); cloud(c, *P(4.2, -11.3), 0.75)
    x, y = P(0, 10.9)
    rrect(c, x - 360, y - 70, 720, 120, 60); fill_ink(c, WHITE, 7)
    text_c(c, 'CROSSTOWN', x, y + 22, TITLE_FONT, 76, hexc('#EE7A45'), 1, INK, 12)
    for dx in (-330, 330): sparkle(c, x + dx, y - 74, 22, hexc('#FFE27A'))
    c.select_font_face(BODY_FONT, 0, 0); c.set_font_size(22); lg = 'GRINDLINE board art v0.3 · © 2026 Simulacrum Studios. All rights reserved. · AI-assisted art, Dexter & Claude'
    te = c.text_extents(lg); c.new_path(); c.move_to(W - te[4] - 30, H - 22); c.set_source_rgb(*mix(INK, WHITE, 0.4)); c.show_text(lg)
    sf.write_to_png(os.path.join(OUT, MATNAME + '.png'))
    out = {"_note": "GRINDLINE 0.7.4 lots from art/make_board_art_v03.py: lot centre [x, y, z] and yaw, label centre and half-size "
                    "(world units), trees painted on the mat (x, z). Buildings stand on these lots; labels are painted on the mat.",
           "lots": {}, "trees": [[round(a, 2), round(b, 2)] for a, b in trees]}
    for i, ((cx, cz, yaw), by0, txt, poly) in lots.items():
        (lx, lz), (hw, hh) = labels[i]
        out["lots"][str(i)] = {"xyz": [round(cx, 3), by0, round(cz, 3)], "yaw": round(yaw, 1), "label": txt,
                               "label_xz": [round(lx, 3), round(lz, 3)], "label_half": [round(hw, 3), round(hh, 3)],
                               "scale": SCALES.get(i, 1.0)}
    json.dump(out, open(os.path.join(OUT, 'grindline_lots.json'), 'w'), indent=1)
    print('ok', len(lots), 'lots,', len(trees), 'trees')


if __name__ == '__main__':
    main()
