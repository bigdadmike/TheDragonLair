"""make_cards.py - GRINDLINE card template v0.1, anime/kawaii (Dexter, 12-17).
Reads grindline_deck.json (Gandor's GRL-07 deck: starter, common, uncommon, rare, path, interaction, movement)
plus the five clutter cards, and draws every card at 744x1039 (63x88 mm at 300 dpi).
  python make_cards.py [deck.json] [outdir]
Writes cards/<id>.png, card_back.png, one sheet per type and a sampler sheet."""
import sys, os, json, math
import cairocffi as cairo
from kawaii import *

DECK = sys.argv[1] if len(sys.argv) > 1 else 'grindline_deck.json'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'cards'
W, H = 744, 1039
LEGAL = '© 2026 Simulacrum Studios. All rights reserved.'
RARITY = {'starter': ('STARTER', '#B9B2C4'), 'common': ('COMMON', '#FFFFFF'), 'uncommon': ('UNCOMMON', '#7FC8FF'),
          'rare': ('RARE', '#FFD24A'), 'path': ('PATH', '#FF8FB5')}
PATHS = {'corporate': 'Corporate', 'tech': 'Tech & Code', 'trades': 'Trades', 'healthcare': 'Healthcare',
         'creator': 'Creator', 'finance': 'Finance', 'hospitality': 'Hospitality', 'entrepreneur': 'Hustler'}


def load():
    d = json.load(open(DECK, encoding='utf-8')); cards = []
    for k in ('starter', 'common', 'uncommon', 'rare', 'path', 'interaction', 'movement'):
        cards += d.get(k, [])
    for k, v in d.get('clutter_play', {}).items():
        cards.append(dict(id='clutter_' + k, name=k.replace('_', ' ').title(), type='clutter', rarity='common', act=1,
                          text=v['play'], hours=v.get('hours'), cash=-v['cash'] if 'cash' in v else None,
                          clout=v.get('clout'), joy=v.get('joy')))
    return cards


def mood_for(cd):
    t = cd['type']
    if t == 'rival': return 'grumpy'
    if t == 'reckless': return 'shock'
    if t == 'clutter': return 'tired'
    if t == 'rest': return 'happy'
    if (cd.get('joy') or 0) < 0 or cd.get('burnout_cost') or cd.get('clutter'): return 'tired'
    if cd['rarity'] in ('rare', 'path'): return 'happy'
    return 'cute'


def hours_badge(cd):
    h = cd.get('hours')
    if h is not None: return str(h), 'h'
    if cd['type'] == 'shift': return str(8 + (cd.get('hours_delta') or 0)), 'h'
    if cd['type'] == 'study': return 'STEP', ''
    if cd['type'] == 'move': return 'GO', ''
    if cd['type'] == 'clutter': return '0', 'h'
    return '-', ''


# ---- stat chips -------------------------------------------------------------------
def ic_coin(c, x, y, r):
    c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); fill_ink(c, hexc('#FFD24A'), 3)
    text_c(c, '$', x, y + r * 0.5, TITLE_FONT, r * 1.4, INK)
def ic_heart(c, x, y, r): heart(c, x, y, r * 0.8, hexc('#FF7FA8'), 3)
def ic_star(c, x, y, r): star(c, x, y, r * 1.1, hexc('#FFD24A'), 3)
def ic_cap(c, x, y, r):
    c.new_path(); c.move_to(x - r * 1.2, y - r * 0.1); c.line_to(x, y - r * 0.8); c.line_to(x + r * 1.2, y - r * 0.1); c.line_to(x, y + r * 0.5); c.close_path()
    fill_ink(c, hexc('#8462E0'), 3)
def ic_steam(c, x, y, r):
    for dx, dy, rr in ((-r * 0.5, 0, r * 0.6), (r * 0.4, -r * 0.2, r * 0.7), (0, r * 0.4, r * 0.55)):
        c.new_path(); c.arc(x + dx, y + dy, rr, 0, 2 * math.pi); fill_ink(c, (0.93, 0.93, 0.97), 3)
def ic_spark(c, x, y, r): sparkle(c, x, y, r * 1.2, hexc('#AEF2EA'))
def ic_clock(c, x, y, r):
    c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); fill_ink(c, CREAM, 3)
    c.new_path(); c.move_to(x, y); c.line_to(x, y - r * 0.6); c.move_to(x, y); c.line_to(x + r * 0.5, y); c.set_source_rgb(*INK); c.set_line_width(3); c.stroke()


def chips(cd):
    out = []
    def sgn(v): return ('+' if v > 0 else '') + str(v)
    if cd.get('cash'): out.append((ic_coin, ('+$' if cd['cash'] > 0 else '-$') + str(abs(cd['cash']))))
    if cd.get('pay_mult'): out.append((ic_coin, 'pay x' + ('%g' % cd['pay_mult'])))
    if cd.get('passive_weekly'): out.append((ic_coin, '+$%d/wk' % cd['passive_weekly']))
    if cd.get('joy'): out.append((ic_heart, sgn(cd['joy'])))
    if cd.get('clout'): out.append((ic_star, sgn(cd['clout'])))
    if cd.get('cred'): out.append((ic_cap, sgn(cd['cred'])))
    if cd.get('bonus_hours'): out.append((ic_clock, '+%dh' % cd['bonus_hours']))
    if cd.get('burnout_cost'): out.append((ic_steam, '+%d' % cd['burnout_cost']))
    if cd.get('shred'): out.append((ic_spark, 'shred %d' % cd['shred']))
    return out[:4]


def draw_card(c, cd):
    light, deep, label = TYPES[cd['type']]; L, D = hexc(light), hexc(deep)
    # frame with polka dots
    c.set_source_rgba(0, 0, 0, 0); c.paint()
    rrect(c, 6, 6, W - 12, H - 12, 46); c.set_source_rgb(*L); c.fill_preserve(); c.save(); c.clip()
    polka(c, 0, 0, W, H, mix(L, WHITE, 0.45), 10, 44); c.restore()
    rrect(c, 6, 6, W - 12, H - 12, 46); c.set_source_rgb(*INK); c.set_line_width(8); c.stroke()
    rrect(c, 26, 26, W - 52, H - 52, 32); fill_ink(c, CREAM, 5)
    # header: hours clock + name pill
    hb, unit = hours_badge(cd)
    c.new_path(); c.arc(100, 104, 64, 0, 2 * math.pi); fill_ink(c, WHITE, 7)
    c.new_path(); c.arc(100, 104, 52, 0, 2 * math.pi); c.set_source_rgb(*mix(L, WHITE, 0.4)); c.fill()
    for i in range(12):
        a = i * math.pi / 6
        c.new_path(); c.arc(100 + 57 * math.sin(a), 104 - 57 * math.cos(a), 2.6, 0, 2 * math.pi); c.set_source_rgb(*D); c.fill()
    if len(hb) <= 2:
        text_c(c, hb, 96 if unit else 100, 124, TITLE_FONT, 58, INK)
        if unit: text_c(c, unit, 100 + 30, 130, BODY_FONT, 26, D, 1)
    else:
        sz = text_fit(c, hb, TITLE_FONT, 1, 86, 34); text_c(c, hb, 100, 116, TITLE_FONT, sz, INK)
    rrect(c, 176, 58, 536, 92, 46); fill_ink(c, D, 6)
    nm = cd['name']; sz = text_fit(c, nm, TITLE_FONT, 1, 480, 46, 22)
    text_c(c, nm, 176 + 268, 104 + sz * 0.36, TITLE_FONT, sz, WHITE, 1, INK, 7)
    # art window
    ax, ay, aw, ah = 52, 170, W - 104, 400
    rrect(c, ax, ay, aw, ah, 30); c.save(); c.clip()
    g = cairo.LinearGradient(0, ay, 0, ay + ah); g.add_color_stop_rgb(0, *mix(L, WHITE, 0.15)); g.add_color_stop_rgb(1, *mix(L, WHITE, 0.7))
    c.set_source(g); c.paint()
    for k in range(7):                                                                   # soft sunburst
        a0 = k * 2 * math.pi / 7 + 0.2
        c.new_path(); c.move_to(W / 2, ay + ah * 0.55); c.arc(W / 2, ay + ah * 0.55, 600, a0, a0 + 0.22); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.28); c.fill()
    ellipse(c, W / 2, ay + ah - 30, 190, 26); c.set_source_rgba(*D, 0.22); c.fill()
    MASCOT[cd['type']](c, W / 2, ay + ah * 0.52, 1.05, D, L, mood_for(cd))
    for dx, dy, r in ((-270, -150, 14), (262, -160, 18), (-250, 110, 10), (280, 100, 12)):
        sparkle(c, W / 2 + dx, ay + ah / 2 + dy, r, WHITE)
    c.restore()
    rrect(c, ax, ay, aw, ah, 30); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    # rarity tag (top-right of window) and act / path tags (bottom)
    rl, rc = RARITY.get(cd['rarity'], ('', '#FFFFFF'))
    c.select_font_face(BODY_FONT, 0, 1); c.set_font_size(22); tw = c.text_extents(rl)[4]
    rrect(c, ax + aw - tw - 58, ay + 16, tw + 42, 38, 19); fill_ink(c, WHITE, 4)
    if cd['rarity'] == 'rare': star(c, ax + aw - tw - 38, ay + 35, 11, hexc(rc), 2.5)
    elif cd['rarity'] == 'path': heart(c, ax + aw - tw - 38, ay + 36, 9, hexc(rc), 2.5)
    else:
        c.new_path(); c.arc(ax + aw - tw - 38, ay + 35, 8, 0, 2 * math.pi); fill_ink(c, hexc(rc), 2.5)
    c.new_path(); c.move_to(ax + aw - tw - 26, ay + 43); c.set_source_rgb(*INK); c.select_font_face(BODY_FONT, 0, 1); c.set_font_size(22); c.show_text(rl)
    tag = 'ACT %d' % cd.get('act', 1)
    c.set_font_size(22); tw = c.text_extents(tag)[4]
    rrect(c, ax + 16, ay + ah - 54, tw + 30, 38, 19); fill_ink(c, WHITE, 4)
    c.new_path(); c.move_to(ax + 31, ay + ah - 27); c.set_source_rgb(*INK); c.show_text(tag)
    if cd.get('path'):
        pt = PATHS.get(cd['path'], cd['path']).upper(); tw = c.text_extents(pt)[4]
        rrect(c, ax + aw - tw - 46, ay + ah - 54, tw + 30, 38, 19); fill_ink(c, hexc('#FF8FB5'), 4)
        c.new_path(); c.move_to(ax + aw - tw - 31, ay + ah - 27); c.set_source_rgb(*WHITE); c.show_text(pt)
    # type ribbon
    c.select_font_face(TITLE_FONT, 0, 1); c.set_font_size(30); tw = c.text_extents(label)[4]
    rib = label + ('  ·  AIM' if cd.get('aim') else '')
    tw = c.text_extents(rib)[4]
    rrect(c, W / 2 - tw / 2 - 34, 548, tw + 68, 50, 25); fill_ink(c, D, 5)
    text_c(c, rib, W / 2, 584, TITLE_FONT, 30, WHITE)
    # rules text
    ch = chips(cd)
    tb_y, tb_h = 616, (300 if ch else 360)
    rrect(c, 52, tb_y, W - 104, tb_h, 26); c.set_source_rgb(*mix(L, WHITE, 0.78)); c.fill_preserve()
    c.set_source_rgb(*D); c.set_line_width(4); c.set_dash([14, 10]); c.stroke(); c.set_dash([]); c.new_path()
    size = 36
    while size > 20:
        c.select_font_face(BODY_FONT, 0, 0); c.set_font_size(size)
        lines = wrap(c, cd['text'], W - 160)
        if len(lines) * size * 1.22 <= tb_h - 40: break
        size -= 1
    lh = size * 1.22; y0 = tb_y + tb_h / 2 - len(lines) * lh / 2 + size * 0.8
    for i, ln in enumerate(lines):
        c.select_font_face(BODY_FONT, 0, 0); c.set_font_size(size); te = c.text_extents(ln)
        c.new_path(); c.move_to(W / 2 - te[4] / 2, y0 + i * lh); c.set_source_rgb(*INK); c.show_text(ln)
    # stat chips
    if ch:
        c.select_font_face(TITLE_FONT, 0, 1); c.set_font_size(28)
        ws = [c.text_extents(t)[4] + 76 for _, t in ch]; gap = 12; tot = sum(ws) + gap * (len(ws) - 1)
        x = W / 2 - tot / 2
        for (ic, t), w in zip(ch, ws):
            rrect(c, x, 930, w, 54, 27); fill_ink(c, WHITE, 4)
            ic(c, x + 30, 957, 15)
            c.select_font_face(TITLE_FONT, 0, 1); c.set_font_size(28); c.new_path(); c.move_to(x + 54, 967); c.set_source_rgb(*INK); c.show_text(t)
            x += w + gap
    # footer
    c.select_font_face(BODY_FONT, 0, 0); c.set_font_size(15); ft = 'GRINDLINE  ·  %s  ·  %s' % (cd['id'], LEGAL)
    te = c.text_extents(ft); c.new_path(); c.move_to(W / 2 - te[4] / 2, H - 34); c.set_source_rgb(*mix(INK, CREAM, 0.45)); c.show_text(ft)


def draw_back(c):
    c.set_source_rgba(0, 0, 0, 0); c.paint()
    rrect(c, 6, 6, W - 12, H - 12, 46); c.save(); c.clip()
    g = cairo.LinearGradient(0, 0, W, H)
    for i, col in enumerate(('#FFC7A6', '#FFB3D1', '#D7C8FF', '#B5E2FF', '#B9EED8')): g.add_color_stop_rgb(i / 4, *hexc(col))
    c.set_source(g); c.paint(); polka(c, 0, 0, W, H, (1, 1, 1), 9, 44)
    for k in range(16):
        a0 = k * 2 * math.pi / 16
        c.new_path(); c.move_to(W / 2, H / 2); c.arc(W / 2, H / 2, 900, a0, a0 + 0.12); c.close_path(); c.set_source_rgba(1, 1, 1, 0.25); c.fill()
    c.restore()
    rrect(c, 6, 6, W - 12, H - 12, 46); c.set_source_rgb(*INK); c.set_line_width(8); c.stroke()
    m_clock(c, W / 2, H / 2 - 70, 1.35, hexc('#EE7A45'), hexc('#FFC7A6'), 'happy')
    text_c(c, 'GRINDLINE', W / 2, H / 2 + 230, TITLE_FONT, 96, WHITE, 1, INK, 14)
    text_c(c, 'work · hustle · rest · repeat', W / 2, H / 2 + 286, BODY_FONT, 34, INK, 1)
    for dx, dy, r in ((-260, -360, 22), (250, -380, 28), (-280, 260, 18), (270, 300, 22), (0, -440, 16)):
        sparkle(c, W / 2 + dx, H / 2 + dy, r, WHITE)
    c.select_font_face(BODY_FONT, 0, 0); c.set_font_size(17); te = c.text_extents(LEGAL)
    c.new_path(); c.move_to(W / 2 - te[4] / 2, H - 40); c.set_source_rgb(*INK); c.show_text(LEGAL)


def render(cd, path):
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(sf); draw_card(c, cd); sf.write_to_png(path); return sf


def sheet(surfs, path, cols=5, scale=0.36):
    w, h = int(W * scale), int(H * scale); rows = (len(surfs) + cols - 1) // cols
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, cols * (w + 16) + 16, rows * (h + 16) + 16); c = cairo.Context(sf)
    c.set_source_rgb(*hexc('#2A2233')); c.paint()
    for i, s in enumerate(surfs):
        c.save(); c.translate(16 + (i % cols) * (w + 16), 16 + (i // cols) * (h + 16)); c.scale(scale, scale); c.set_source_surface(s, 0, 0); c.paint(); c.restore()
    sf.write_to_png(path)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    cards = load(); surfs = {}
    for cd in cards:
        surfs[cd['id']] = (cd, render(cd, os.path.join(OUT, cd['id'] + '.png')))
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); draw_back(cairo.Context(sf)); sf.write_to_png(os.path.join(OUT, 'card_back.png'))
    by = {}
    for cd, s in surfs.values(): by.setdefault(cd['type'], []).append(s)
    for t, ss in by.items(): sheet(ss, os.path.join(OUT, 'sheet_%s.png' % t))
    pick = []
    for t in TYPES:
        cands = [s for cd, s in surfs.values() if cd['type'] == t]
        if cands: pick.append(cands[min(1, len(cands) - 1)])
    sheet(pick + [sf], os.path.join(OUT, 'sampler.png'), cols=6, scale=0.4)
    print(len(cards), 'cards')

