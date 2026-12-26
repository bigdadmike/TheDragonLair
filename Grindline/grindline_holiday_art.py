"""Drawn stand-ins for the Holiday Event standees (0.7.14, GEM-236).

Prism paints the real ones (Drops/Art/GRINDLINE/holiday_v1 -> art/holiday). Until a picture is on this PC the
game draws one of these: simple kawaii cut-outs with a white sticker edge on a round acrylic base, so the
event looks finished even before the art lands. Pillow only.
"""
import math

W, H = 360, 480


def _canvas():
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _face(d, cx, cy, s=1.0, ink=(60, 40, 40, 255)):
    r = int(7 * s)
    d.ellipse((cx - 22 * s - r, cy - r, cx - 22 * s + r, cy + r), fill=ink)
    d.ellipse((cx + 22 * s - r, cy - r, cx + 22 * s + r, cy + r), fill=ink)
    d.arc((cx - 12 * s, cy + 2 * s, cx + 12 * s, cy + 20 * s), 15, 165, fill=ink, width=max(2, int(4 * s)))
    d.ellipse((cx - 42 * s, cy + 6 * s, cx - 28 * s, cy + 16 * s), fill=(255, 150, 160, 200))
    d.ellipse((cx + 28 * s, cy + 6 * s, cx + 42 * s, cy + 16 * s), fill=(255, 150, 160, 200))


def _finish(fig, base_rgb=(220, 235, 245)):
    """White sticker outline around the figure, then the round base under it."""
    from PIL import Image, ImageDraw, ImageFilter
    a = fig.split()[3]
    edge = a.filter(ImageFilter.MaxFilter(13))
    out = Image.new("RGBA", fig.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    r, g, b = base_rgb
    d.ellipse((50, H - 62, W - 50, H - 8), fill=(r, g, b, 210), outline=(max(0, r - 80), max(0, g - 80), max(0, b - 80), 255), width=3)
    white = Image.new("RGBA", fig.size, (255, 255, 255, 255))
    out.paste(white, (0, 0), edge)
    out.alpha_composite(fig)
    return out


def _star(d, cx, cy, r, fill):
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=fill, outline=(200, 140, 20, 255))


def _box(d, x0, y0, x1, y1, rgb, ribbon):
    d.rounded_rectangle((x0, y0, x1, y1), radius=8, fill=rgb + (255,), outline=(90, 60, 60, 255), width=3)
    mx = (x0 + x1) // 2
    d.rectangle((mx - 6, y0, mx + 6, y1), fill=ribbon + (255,))
    d.ellipse((mx - 22, y0 - 16, mx - 2, y0 + 4), outline=ribbon + (255,), width=6)
    d.ellipse((mx + 2, y0 - 16, mx + 22, y0 + 4), outline=ribbon + (255,), width=6)


def tree():
    im, d = _canvas()
    d.rounded_rectangle((160, 360, 200, 420), radius=6, fill=(140, 90, 60, 255))
    greens = [(46, 160, 90), (58, 176, 100), (72, 190, 112)]
    tiers = [(330, 150, 250), (250, 120, 180), (170, 90, 110)]
    for (yb, half, yt), g in zip(tiers, greens):
        d.polygon([(180 - half, yb), (180 + half, yb), (180, yt - 40)], fill=g + (255,), outline=(30, 110, 60, 255))
    _face(d, 180, 250, 1.1)
    lights = [(255, 90, 90), (255, 210, 80), (110, 180, 255), (255, 140, 220)]
    k = 0
    for yb, half, yt in tiers:
        for j in range(5):
            u = (j + 0.5) / 5.0
            y = yt - 40 + (yb - (yt - 40)) * (0.35 + 0.55 * u)
            w = half * (0.35 + 0.55 * u)
            x = 180 + (-w + 2 * w * ((j * 37 + k * 11) % 10) / 10.0) * 0.85
            c = lights[k % 4]
            d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=c + (255,), outline=(255, 255, 255, 200), width=2)
            k += 1
    _star(d, 180, 52, 34, (255, 214, 70, 255))
    _box(d, 70, 380, 140, 440, (235, 90, 90), (255, 230, 120))
    _box(d, 220, 392, 290, 440, (110, 170, 240), (255, 255, 255))
    return _finish(im, (210, 240, 220))


def snowman():
    im, d = _canvas()
    d.ellipse((90, 250, 270, 430), fill=(250, 252, 255, 255), outline=(150, 180, 210, 255), width=4)
    d.ellipse((115, 120, 245, 260), fill=(250, 252, 255, 255), outline=(150, 180, 210, 255), width=4)
    _face(d, 180, 180, 1.0)
    d.polygon([(178, 196), (178, 206), (215, 201)], fill=(255, 140, 40, 255))
    d.rectangle((120, 238, 240, 262), fill=(230, 70, 80, 255))
    d.rectangle((210, 250, 236, 320), fill=(230, 70, 80, 255))
    d.rectangle((130, 100, 230, 116), fill=(50, 50, 70, 255))
    d.rectangle((148, 40, 212, 104), fill=(50, 50, 70, 255))
    for y in (300, 340, 380):
        d.ellipse((172, y, 188, y + 16), fill=(60, 60, 80, 255))
    return _finish(im)


def gingerbread():
    im, d = _canvas()
    d.rectangle((80, 220, 280, 420), fill=(196, 126, 70, 255), outline=(120, 70, 40, 255), width=4)
    d.polygon([(60, 230), (300, 230), (180, 90)], fill=(170, 100, 55, 255), outline=(120, 70, 40, 255))
    for x in range(70, 300, 26):
        d.ellipse((x - 10, 222, x + 10, 242), fill=(255, 255, 255, 255))
    d.rounded_rectangle((150, 320, 210, 420), radius=24, fill=(140, 80, 40, 255), outline=(255, 255, 255, 255), width=4)
    d.rectangle((100, 260, 140, 300), fill=(255, 220, 120, 255), outline=(255, 255, 255, 255), width=4)
    d.rectangle((220, 260, 260, 300), fill=(255, 220, 120, 255), outline=(255, 255, 255, 255), width=4)
    for x, c in ((110, (240, 80, 90)), (180, (80, 200, 120)), (250, (110, 170, 255))):
        d.ellipse((x - 9, 180 + abs(180 - x) * 0.6 - 9 + 20, x + 9, 180 + abs(180 - x) * 0.6 + 9 + 20), fill=c + (255,))
    _face(d, 180, 150, 0.7)
    return _finish(im, (240, 225, 205))


def candy_canes():
    im, d = _canvas()
    for cx, flip in ((140, False), (220, True)):
        hook = (cx - 50, 70, cx + 10, 130) if not flip else (cx - 10, 70, cx + 50, 130)
        d.arc(hook, 180, 360, fill=(255, 255, 255, 255), width=24)
        stem_x = cx + 10 - 12 if not flip else cx - 10 - 12
        stem = (stem_x, 100, stem_x + 24, 420)
        d.rectangle(stem, fill=(255, 255, 255, 255))
        for y in range(100, 420, 34):
            d.polygon([(stem[0], y), (stem[2], y + 16), (stem[2], y + 30), (stem[0], y + 14)], fill=(230, 50, 70, 255))
        d.arc(hook, 200, 250, fill=(230, 50, 70, 255), width=24)
        d.arc(hook, 290, 340, fill=(230, 50, 70, 255), width=24)
    d.polygon([(150, 300), (210, 300), (180, 330)], fill=(60, 170, 90, 255))
    d.ellipse((165, 300, 195, 330), fill=(230, 50, 70, 255))
    return _finish(im)


def wreath():
    im, d = _canvas()
    d.rectangle((170, 230, 190, 430), fill=(130, 90, 60, 255))
    d.ellipse((80, 60, 280, 260), outline=(50, 160, 90, 255), width=48)
    for k in range(14):
        a = k * 2 * math.pi / 14
        x, y = 180 + 76 * math.cos(a), 160 + 76 * math.sin(a)
        d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(40, 140, 80, 255))
        if k % 3 == 0:
            d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(230, 50, 60, 255))
    d.polygon([(180, 232), (140, 272), (150, 210)], fill=(230, 60, 70, 255))
    d.polygon([(180, 232), (220, 272), (210, 210)], fill=(230, 60, 70, 255))
    d.ellipse((166, 218, 194, 246), fill=(240, 80, 90, 255))
    return _finish(im)


def presents():
    im, d = _canvas()
    _box(d, 80, 300, 280, 430, (240, 100, 110), (255, 230, 120))
    _box(d, 110, 200, 250, 300, (110, 190, 140), (255, 255, 255))
    _box(d, 140, 120, 220, 200, (120, 170, 245), (255, 220, 240))
    _face(d, 180, 360, 0.9)
    return _finish(im)


def lamp():
    im, d = _canvas()
    d.rectangle((168, 110, 192, 430), fill=(60, 70, 90, 255))
    d.rounded_rectangle((140, 40, 220, 120), radius=12, fill=(255, 230, 140, 255), outline=(60, 70, 90, 255), width=6)
    d.polygon([(130, 44), (230, 44), (180, 10)], fill=(60, 70, 90, 255))
    for k in range(9):
        y = 140 + k * 32
        x = 180 + (30 if k % 2 == 0 else -30)
        d.ellipse((x - 26, y - 14, x + 26, y + 14), fill=(50, 160, 90, 255))
        d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=((255, 90, 90) if k % 2 else (255, 210, 80)) + (255,))
    d.polygon([(180, 120), (140, 150), (150, 110)], fill=(230, 60, 70, 255))
    d.polygon([(180, 120), (220, 150), (210, 110)], fill=(230, 60, 70, 255))
    return _finish(im)


def reindeer():
    im, d = _canvas()
    d.rounded_rectangle((90, 240, 270, 340), radius=50, fill=(170, 115, 75, 255), outline=(110, 70, 45, 255), width=4)
    for x in (110, 150, 210, 250):
        d.rectangle((x - 10, 320, x + 10, 420), fill=(150, 100, 65, 255))
    d.ellipse((170, 110, 290, 230), fill=(180, 125, 85, 255), outline=(110, 70, 45, 255), width=4)
    for sx in (-1, 1):
        x0 = 230 + sx * 30
        d.line((x0, 120, x0 + sx * 20, 50), fill=(120, 80, 50, 255), width=10)
        d.line((x0 + sx * 12, 84, x0 + sx * 40, 70), fill=(120, 80, 50, 255), width=8)
    _face(d, 230, 165, 0.8)
    d.ellipse((268, 178, 298, 208), fill=(240, 50, 60, 255))
    return _finish(im)


def sled():
    im, d = _canvas()
    d.rounded_rectangle((70, 260, 300, 320), radius=16, fill=(230, 70, 80, 255), outline=(140, 40, 50, 255), width=4)
    d.arc((40, 300, 340, 420), 0, 180, fill=(250, 210, 90, 255), width=12)
    d.line((70, 360, 300, 360), fill=(250, 210, 90, 255), width=10)
    _box(d, 110, 190, 190, 260, (110, 190, 140), (255, 255, 255))
    _box(d, 200, 210, 270, 260, (120, 170, 245), (255, 230, 120))
    _face(d, 185, 290, 0.8)
    return _finish(im)


def mailbox():
    im, d = _canvas()
    d.rectangle((168, 250, 192, 430), fill=(120, 90, 70, 255))
    d.rounded_rectangle((90, 120, 270, 260), radius=50, fill=(230, 60, 70, 255), outline=(150, 30, 40, 255), width=5)
    d.rectangle((150, 190, 210, 206), fill=(60, 40, 40, 255))
    d.rectangle((270, 110, 282, 180), fill=(255, 210, 80, 255))
    d.rectangle((282, 110, 316, 136), fill=(255, 210, 80, 255))
    try:
        from PIL import ImageFont
        import grindline_fonts as _gf16
        f = _gf16.pil(22) or ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    except Exception:
        f = None
    d.text((180, 236), "NORTH POLE", fill=(255, 255, 255, 255), anchor="mm", font=f)
    _face(d, 180, 160, 0.8, ink=(255, 255, 255, 255))
    return _finish(im)


def carolers():
    im, d = _canvas()
    for cx, coat, hat in ((120, (110, 160, 230), (230, 60, 70)), (240, (120, 190, 140), (255, 210, 80))):
        d.rounded_rectangle((cx - 48, 220, cx + 48, 420), radius=36, fill=coat + (255,), outline=(70, 70, 90, 255), width=4)
        d.ellipse((cx - 46, 120, cx + 46, 212), fill=(255, 226, 205, 255), outline=(90, 60, 60, 255), width=3)
        d.polygon([(cx - 46, 140), (cx + 46, 140), (cx + 10, 70)], fill=hat + (255,))
        d.ellipse((cx + 0, 58, cx + 22, 80), fill=(255, 255, 255, 255))
        _face(d, cx, 168, 0.7)
        d.ellipse((cx - 8, 182, cx + 8, 198), fill=(120, 50, 50, 255))
        d.rectangle((cx - 34, 270, cx + 34, 320), fill=(250, 245, 230, 255), outline=(90, 60, 60, 255), width=3)
    for x, y in ((178, 90), (200, 60)):
        d.ellipse((x - 9, y - 7, x + 9, y + 7), fill=(60, 40, 60, 255))
        d.line((x + 8, y, x + 8, y - 34), fill=(60, 40, 60, 255), width=4)
    return _finish(im)


def cocoa():
    im, d = _canvas()
    d.rounded_rectangle((70, 230, 290, 360), radius=14, fill=(196, 140, 100, 255), outline=(120, 80, 50, 255), width=4)
    d.rectangle((60, 120, 300, 150), fill=(230, 70, 80, 255))
    for x in range(60, 300, 40):
        d.rectangle((x, 120, x + 20, 150), fill=(255, 255, 255, 255))
    d.rectangle((80, 150, 90, 230), fill=(120, 80, 50, 255))
    d.rectangle((270, 150, 280, 230), fill=(120, 80, 50, 255))
    for cx in (110, 250):
        d.ellipse((cx - 32, 340, cx + 32, 404), fill=(70, 70, 90, 255))
        d.ellipse((cx - 12, 360, cx + 12, 384), fill=(200, 200, 210, 255))
    d.rounded_rectangle((150, 170, 210, 228), radius=10, fill=(255, 255, 255, 255), outline=(120, 80, 50, 255), width=4)
    d.arc((200, 182, 228, 214), 270, 90, fill=(120, 80, 50, 255), width=5)
    for k in range(3):
        d.arc((160 + k * 14, 140, 176 + k * 14, 170), 180, 360, fill=(255, 255, 255, 220), width=3)
    _face(d, 180, 286, 0.9)
    return _finish(im)


DRAWERS = {"tree": tree, "snowman": snowman, "gingerbread": gingerbread, "candy_canes": candy_canes, "wreath": wreath,
           "presents": presents, "lamp": lamp, "reindeer": reindeer, "sled": sled, "mailbox": mailbox,
           "carolers": carolers, "cocoa": cocoa}


def standin(decor_id):
    fn = DRAWERS.get(decor_id)
    if fn is None:
        im, d = _canvas()
        d.ellipse((100, 120, 260, 280), fill=(230, 60, 70, 255))
        return _finish(im)
    return fn()
