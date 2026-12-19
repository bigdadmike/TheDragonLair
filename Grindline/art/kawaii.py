"""kawaii.py - shared drawing kit for GRINDLINE's anime/kawaii look (Dexter, 12-17).
Pastel type colours, chunky ink outlines, faces with highlight eyes and blush, sparkles, polka dots.
Used by make_cards.py and make_board_art.py. Needs cairocffi and the Fredoka / Rounded Mplus fonts."""
import cairocffi as cairo, math, random

INK = (0.17, 0.13, 0.22)          # warm aubergine ink, softer than black
CREAM = (1.0, 0.985, 0.95)
WHITE = (1, 1, 1)
BLUSH = (1.0, 0.55, 0.62)
TITLE_FONT = 'Rounded Mplus 1c ExtraBold'
BODY_FONT = 'Fredoka Light'


def hexc(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix(a, b, t): return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


# card types: (light, deep, label)
TYPES = {
    'shift':    ('#FFC7A6', '#EE7A45', 'SHIFT'),
    'study':    ('#D7C8FF', '#8462E0', 'STUDY'),
    'rest':     ('#B9EED8', '#33A97C', 'REST'),
    'hustle':   ('#FFE7A0', '#D99A00', 'HUSTLE'),
    'network':  ('#B5E2FF', '#2E8AD6', 'NETWORK'),
    'reckless': ('#FFB3D1', '#E0457F', 'RECKLESS'),
    'perk':     ('#AEF2EA', '#17A89B', 'PERK'),
    'rival':    ('#FFB0A8', '#D9433A', 'RIVAL'),
    'move':     ('#C4D0FF', '#5068DB', 'MOVE'),
    'clutter':  ('#E2DCE8', '#8C8299', 'CLUTTER'),
}


def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def fill_ink(c, col, lw=6, ink=INK):
    c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(*ink); c.set_line_width(lw)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke(); c.new_path()


def ellipse(c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(rx, ry); c.new_sub_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()


def sparkle(c, x, y, r, col=WHITE, ink=True):
    c.new_path()
    for i in range(8):
        a = i * math.pi / 4; rr = r if i % 2 == 0 else r * 0.28
        (c.move_to if i == 0 else c.line_to)(x + rr * math.sin(a), y - rr * math.cos(a))
    c.close_path()
    if ink: fill_ink(c, col, max(1.5, r * 0.12))
    else: c.set_source_rgb(*col); c.fill()


def heart(c, x, y, s, col, lw=None):
    c.new_path(); c.move_to(x, y + s * 0.9)
    c.curve_to(x - s * 1.4, y - s * 0.1, x - s * 0.7, y - s * 1.1, x, y - s * 0.35)
    c.curve_to(x + s * 0.7, y - s * 1.1, x + s * 1.4, y - s * 0.1, x, y + s * 0.9); c.close_path()
    fill_ink(c, col, lw or max(2, s * 0.18))


def star(c, x, y, r, col, lw=None, rot=0):
    c.new_path()
    for i in range(10):
        a = rot - math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * 0.48
        (c.move_to if i == 0 else c.line_to)(x + rr * math.cos(a), y + rr * math.sin(a))
    c.close_path(); fill_ink(c, col, lw or max(2, r * 0.12))


def polka(c, x, y, w, h, col, r=9, step=46, seed=3):
    c.save(); rrect(c, x, y, w, h, 0); c.clip()
    c.set_source_rgba(*col, 1)
    row = 0
    yy = y - step
    while yy < y + h + step:
        xx = x - step + (step / 2 if row % 2 else 0)
        while xx < x + w + step:
            c.new_path(); c.arc(xx, yy, r, 0, 2 * math.pi); c.fill(); xx += step
        yy += step * 0.866; row += 1
    c.restore()


def face(c, x, y, s, mood='happy', blush=True):
    """A kawaii face centred at x,y; s ~ eye spacing scale (1.0 = 100px wide face)."""
    ex = 26 * s; ey = 0
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    if mood in ('happy', 'sleepy'):
        for sx in (-1, 1):                      # closed happy arcs ^ ^  or sleepy - -
            c.new_path()
            if mood == 'happy':
                c.arc(x + sx * ex, y + ey + 4 * s, 10 * s, math.pi * 1.1, math.pi * 1.9)
            else:
                c.move_to(x + sx * ex - 10 * s, y + 2 * s); c.line_to(x + sx * ex + 10 * s, y + 2 * s)
            c.set_source_rgb(*INK); c.set_line_width(5 * s); c.stroke()
    else:
        for sx in (-1, 1):                      # big shiny eyes
            ellipse(c, x + sx * ex, y, 9.5 * s, 12.5 * s); c.set_source_rgb(*INK); c.fill()
            c.new_path(); c.arc(x + sx * ex + 3.2 * s, y - 4.5 * s, 3.6 * s, 0, 2 * math.pi); c.set_source_rgb(*WHITE); c.fill()
            c.new_path(); c.arc(x + sx * ex - 3 * s, y + 5 * s, 1.6 * s, 0, 2 * math.pi); c.fill()
        if mood == 'grumpy':
            for sx in (-1, 1):
                c.new_path(); c.move_to(x + sx * (ex + 13 * s), y - 18 * s); c.line_to(x + sx * (ex - 9 * s), y - 11 * s)
                c.set_source_rgb(*INK); c.set_line_width(5 * s); c.stroke()
        if mood == 'tired':
            for sx in (-1, 1):
                c.new_path(); c.move_to(x + sx * (ex - 12 * s), y - 10 * s); c.line_to(x + sx * (ex + 12 * s), y - 14 * s)
                c.set_source_rgb(*INK); c.set_line_width(4 * s); c.stroke()
    if blush:
        for sx in (-1, 1):
            ellipse(c, x + sx * (ex + 14 * s), y + 15 * s, 10 * s, 5.5 * s); c.set_source_rgba(*BLUSH, 0.75); c.fill()
    c.new_path(); c.set_source_rgb(*INK); c.set_line_width(4.5 * s)
    if mood in ('happy', 'cute', 'sleepy'):             # a small cat mouth  w
        c.arc(x - 6 * s, y + 13 * s, 6 * s, 0.1, math.pi - 0.1); c.stroke()
        c.new_path(); c.arc(x + 6 * s, y + 13 * s, 6 * s, 0.1, math.pi - 0.1); c.stroke()
    elif mood == 'shock':
        ellipse(c, x, y + 20 * s, 7 * s, 9 * s); c.set_source_rgb(*INK); c.fill()
        c.new_path(); c.move_to(x + ex + 26 * s, y - 26 * s)                 # sweat drop
        c.curve_to(x + ex + 38 * s, y - 8 * s, x + ex + 38 * s, y, x + ex + 30 * s, y)
        c.curve_to(x + ex + 20 * s, y, x + ex + 20 * s, y - 10 * s, x + ex + 26 * s, y - 26 * s); c.close_path()
        fill_ink(c, (0.72, 0.9, 1.0), 2.5 * s)
    elif mood == 'grumpy':
        c.move_to(x - 9 * s, y + 20 * s); c.curve_to(x - 3 * s, y + 13 * s, x + 3 * s, y + 13 * s, x + 9 * s, y + 20 * s); c.stroke()
    elif mood == 'tired':
        c.move_to(x - 8 * s, y + 18 * s); c.curve_to(x - 3 * s, y + 14 * s, x + 3 * s, y + 22 * s, x + 8 * s, y + 18 * s); c.stroke()
    c.new_path()


def text_fit(c, txt, font, weight, max_w, size, min_size=10):
    while size > min_size:
        c.select_font_face(font, 0, weight); c.set_font_size(size)
        if c.text_extents(txt)[4] <= max_w: break
        size -= 1
    return size


def wrap(c, txt, max_w):
    words = txt.split(); lines = []; cur = ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if c.text_extents(t)[4] <= max_w: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines


def text_c(c, txt, x, y, font, size, col, weight=1, outline=None, ow=6):
    c.select_font_face(font, 0, weight); c.set_font_size(size)
    te = c.text_extents(txt); px = x - te[4] / 2 - te[0] * 0
    c.new_path(); c.move_to(px, y); c.text_path(txt)
    if outline:
        c.set_source_rgb(*outline); c.set_line_width(ow); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgb(*col); c.fill(); c.new_path()


# ---------------- mascots: cute objects with faces --------------------------------
def m_clock(c, x, y, s, deep, light, mood):
    for sx in (-1, 1):                                                   # bells
        c.new_path(); c.arc(x + sx * 78 * s, y - 104 * s, 34 * s, math.pi, 2 * math.pi); c.close_path(); fill_ink(c, deep, 6 * s)
    c.new_path(); c.move_to(x - 40 * s, y - 128 * s); c.line_to(x + 40 * s, y - 128 * s); c.set_line_width(9 * s); c.set_source_rgb(*INK); c.stroke()
    for sx in (-1, 1):                                                   # feet
        c.new_path(); c.move_to(x + sx * 60 * s, y + 100 * s); c.line_to(x + sx * 86 * s, y + 140 * s); c.set_line_width(12 * s); c.stroke()
    c.new_path(); c.arc(x, y, 128 * s, 0, 2 * math.pi); fill_ink(c, deep, 7 * s)
    c.new_path(); c.arc(x, y, 104 * s, 0, 2 * math.pi); fill_ink(c, CREAM, 5 * s)
    for i in range(12):
        a = i * math.pi / 6; r0 = 88 * s if i % 3 else 80 * s
        c.new_path(); c.move_to(x + r0 * math.sin(a), y - r0 * math.cos(a)); c.line_to(x + 96 * s * math.sin(a), y - 96 * s * math.cos(a))
        c.set_line_width(5 * s if i % 3 == 0 else 3 * s); c.set_source_rgb(*mix(INK, CREAM, 0.35)); c.stroke()
    c.new_path(); c.move_to(x, y - 34 * s); c.line_to(x, y - 74 * s); c.move_to(x, y - 34 * s); c.line_to(x + 42 * s, y - 52 * s)
    c.set_line_width(7 * s); c.set_source_rgb(*deep); c.stroke()
    c.new_path(); c.arc(x, y - 34 * s, 7 * s, 0, 2 * math.pi); c.set_source_rgb(*INK); c.fill()
    face(c, x, y + 22 * s, 1.15 * s, mood)


def m_book(c, x, y, s, deep, light, mood):
    rrect(c, x - 110 * s, y - 92 * s, 220 * s, 220 * s, 22 * s); fill_ink(c, deep, 7 * s)
    rrect(c, x - 96 * s, y + 104 * s, 196 * s, 18 * s, 6 * s); fill_ink(c, CREAM, 4 * s)           # pages
    rrect(c, x - 82 * s, y - 70 * s, 164 * s, 150 * s, 18 * s); fill_ink(c, light, 5 * s)
    c.new_path(); c.move_to(x - 120 * s, y - 120 * s); c.line_to(x, y - 160 * s); c.line_to(x + 120 * s, y - 120 * s); c.line_to(x, y - 82 * s); c.close_path()
    fill_ink(c, INK, 6 * s)                                                                      # mortarboard
    rrect(c, x - 50 * s, y - 112 * s, 100 * s, 30 * s, 6 * s); fill_ink(c, INK, 4 * s)
    c.new_path(); c.move_to(x, y - 120 * s); c.line_to(x + 96 * s, y - 104 * s); c.line_to(x + 96 * s, y - 60 * s)
    c.set_source_rgb(*hexc('#FFD24A')); c.set_line_width(6 * s); c.stroke()
    star(c, x + 96 * s, y - 52 * s, 12 * s, hexc('#FFD24A'))
    face(c, x, y + 8 * s, 1.1 * s, mood)


def m_cup(c, x, y, s, deep, light, mood):
    ellipse(c, x, y + 118 * s, 150 * s, 26 * s); fill_ink(c, CREAM, 6 * s)                      # saucer
    c.new_path(); c.arc(x + 118 * s, y + 10 * s, 40 * s, -math.pi / 2, math.pi / 2); c.set_line_width(20 * s); c.set_source_rgb(*INK); c.stroke()
    c.new_path(); c.arc(x + 118 * s, y + 10 * s, 40 * s, -math.pi / 2, math.pi / 2); c.set_line_width(10 * s); c.set_source_rgb(*deep); c.stroke()
    c.new_path(); c.move_to(x - 120 * s, y - 50 * s); c.line_to(x + 120 * s, y - 50 * s)
    c.curve_to(x + 120 * s, y + 70 * s, x + 70 * s, y + 112 * s, x, y + 112 * s)
    c.curve_to(x - 70 * s, y + 112 * s, x - 120 * s, y + 70 * s, x - 120 * s, y - 50 * s); c.close_path(); fill_ink(c, deep, 7 * s)
    ellipse(c, x, y - 50 * s, 120 * s, 20 * s); fill_ink(c, hexc('#B7754A'), 5 * s)
    for i, dx in enumerate((-40, 0, 40)):                                                      # steam
        c.new_path(); c.move_to(x + dx * s, y - 76 * s)
        c.curve_to(x + (dx - 20) * s, y - 100 * s, x + (dx + 20) * s, y - 120 * s, x + dx * s, y - 146 * s)
        c.set_line_width(7 * s); c.set_source_rgba(1, 1, 1, 0.95); c.stroke()
    heart(c, x, y - 166 * s, 18 * s, hexc('#FF8FB5'))
    face(c, x, y + 30 * s, 1.1 * s, mood)


def m_bag(c, x, y, s, deep, light, mood):
    c.new_path(); c.move_to(x - 40 * s, y - 92 * s)
    c.curve_to(x - 150 * s, y - 40 * s, x - 150 * s, y + 130 * s, x, y + 130 * s)
    c.curve_to(x + 150 * s, y + 130 * s, x + 150 * s, y - 40 * s, x + 40 * s, y - 92 * s); c.close_path(); fill_ink(c, deep, 7 * s)
    c.new_path(); c.move_to(x - 40 * s, y - 92 * s); c.line_to(x - 66 * s, y - 140 * s); c.line_to(x, y - 118 * s); c.line_to(x + 66 * s, y - 140 * s); c.line_to(x + 40 * s, y - 92 * s); c.close_path()
    fill_ink(c, deep, 6 * s)
    rrect(c, x - 52 * s, y - 104 * s, 104 * s, 22 * s, 10 * s); fill_ink(c, hexc('#E0453A'), 5 * s)
    c.new_path(); c.arc(x + 92 * s, y - 52 * s, 30 * s, 0, 2 * math.pi); fill_ink(c, hexc('#FFE27A'), 5 * s)
    text_c(c, '$', x + 92 * s, y - 38 * s, TITLE_FONT, 40 * s, INK, 1)
    face(c, x, y + 36 * s, 1.15 * s, mood)


def m_phone(c, x, y, s, deep, light, mood):
    rrect(c, x - 88 * s, y - 130 * s, 176 * s, 270 * s, 34 * s); fill_ink(c, deep, 7 * s)
    rrect(c, x - 70 * s, y - 102 * s, 140 * s, 206 * s, 18 * s); fill_ink(c, CREAM, 5 * s)
    c.new_path(); c.arc(x, y + 122 * s, 8 * s, 0, 2 * math.pi); c.set_source_rgb(*CREAM); c.fill()
    for bx, by, w in ((-150, -100, 100), (40, -128, 110)):                                     # speech bubbles
        rrect(c, x + bx * s, y + by * s, w * s, 56 * s, 24 * s); fill_ink(c, WHITE, 5 * s)
        for k in range(3):
            c.new_path(); c.arc(x + (bx + w / 2 - 22 + k * 22) * s, y + (by + 28) * s, 6 * s, 0, 2 * math.pi); c.set_source_rgb(*deep); c.fill()
    heart(c, x + 140 * s, y - 40 * s, 14 * s, hexc('#FF8FB5'))
    face(c, x, y + 4 * s, 1.05 * s, mood)


def m_die(c, x, y, s, deep, light, mood):
    c.save(); c.translate(x, y); c.rotate(-0.14)
    rrect(c, -116 * s, -116 * s, 232 * s, 232 * s, 40 * s); fill_ink(c, WHITE, 7 * s)
    for px, py in ((-70, -70), (70, -70), (-70, 70), (70, 70)):
        c.new_path(); c.arc(px * s, py * s, 14 * s, 0, 2 * math.pi); c.set_source_rgb(*deep); c.fill()
    face(c, 0, 0, 1.1 * s, mood)
    c.restore()
    for dx, dy, r in ((140, -110, 16), (-150, -60, 11), (130, 110, 12)):
        sparkle(c, x + dx * s, y + dy * s, r * s, hexc('#FFE27A'))


def m_star(c, x, y, s, deep, light, mood):
    star(c, x, y + 10 * s, 150 * s, hexc('#FFE27A'), 8 * s)
    face(c, x, y + 26 * s, 1.1 * s, mood)
    for dx, dy, r in ((-150, -120, 20), (150, -100, 15), (-130, 120, 13), (160, 110, 18)):
        sparkle(c, x + dx * s, y + dy * s, r * s, WHITE)


def m_cloud(c, x, y, s, deep, light, mood):
    c.new_path(); c.move_to(x - 40 * s, y + 80 * s); c.line_to(x - 4 * s, y + 80 * s); c.line_to(x - 30 * s, y + 140 * s)
    c.line_to(x + 40 * s, y + 66 * s); c.line_to(x + 6 * s, y + 66 * s); c.line_to(x + 26 * s, y + 20 * s); c.close_path()
    fill_ink(c, hexc('#FFD24A'), 5 * s)
    for cx_, cy_, r in ((-90, 10, 62), (-30, -50, 78), (55, -40, 70), (105, 20, 56), (0, 34, 80)):
        c.new_path(); c.arc(x + cx_ * s, y + cy_ * s, r * s, 0, 2 * math.pi)
        c.set_source_rgb(*INK); c.set_line_width(14 * s); c.stroke()
    for cx_, cy_, r in ((-90, 10, 62), (-30, -50, 78), (55, -40, 70), (105, 20, 56), (0, 34, 80)):
        c.new_path(); c.arc(x + cx_ * s, y + cy_ * s, r * s, 0, 2 * math.pi); c.set_source_rgb(*mix(deep, WHITE, 0.15)); c.fill()
    face(c, x, y + 4 * s, 1.15 * s, mood)


def m_bus(c, x, y, s, deep, light, mood):
    for wx in (-80, 80):
        c.new_path(); c.arc(x + wx * s, y + 92 * s, 34 * s, 0, 2 * math.pi); fill_ink(c, INK, 4 * s)
        c.new_path(); c.arc(x + wx * s, y + 92 * s, 14 * s, 0, 2 * math.pi); c.set_source_rgb(*mix(INK, WHITE, 0.6)); c.fill()
    rrect(c, x - 150 * s, y - 110 * s, 300 * s, 210 * s, 46 * s); fill_ink(c, deep, 7 * s)
    rrect(c, x - 124 * s, y - 88 * s, 248 * s, 70 * s, 18 * s); fill_ink(c, hexc('#DFF3FF'), 5 * s)
    c.new_path(); c.move_to(x - 40 * s, y - 88 * s); c.line_to(x - 40 * s, y - 18 * s); c.move_to(x + 40 * s, y - 88 * s); c.line_to(x + 40 * s, y - 18 * s)
    c.set_source_rgb(*INK); c.set_line_width(5 * s); c.stroke()
    for sx in (-1, 1):
        c.new_path(); c.arc(x + sx * 118 * s, y + 54 * s, 14 * s, 0, 2 * math.pi); fill_ink(c, hexc('#FFE27A'), 4 * s)
    face(c, x, y + 30 * s, 1.05 * s, mood)


def m_blob(c, x, y, s, deep, light, mood):
    c.new_path(); c.move_to(x - 140 * s, y + 110 * s)
    c.curve_to(x - 160 * s, y - 20 * s, x - 90 * s, y - 120 * s, x, y - 120 * s)
    c.curve_to(x + 90 * s, y - 120 * s, x + 160 * s, y - 20 * s, x + 140 * s, y + 110 * s)
    c.curve_to(x + 90 * s, y + 96 * s, x + 50 * s, y + 124 * s, x, y + 110 * s)
    c.curve_to(x - 50 * s, y + 124 * s, x - 90 * s, y + 96 * s, x - 140 * s, y + 110 * s); c.close_path()
    fill_ink(c, mix(deep, WHITE, 0.25), 7 * s)
    for i, (dx, dy, sz) in enumerate(((-110, -100, 30), (-150, -135, 24), (-185, -165, 18))):
        text_c(c, 'z', x + dx * s, y + dy * s, TITLE_FONT, sz * 1.6 * s, WHITE, 1, INK, 5 * s)
    face(c, x, y + 10 * s, 1.15 * s, mood)


MASCOT = {'shift': m_clock, 'study': m_book, 'rest': m_cup, 'hustle': m_bag, 'network': m_phone,
          'reckless': m_die, 'perk': m_star, 'rival': m_cloud, 'move': m_bus, 'clutter': m_blob}

