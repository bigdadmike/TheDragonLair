"""Approximate 2D render of the stub's camera.ui tree (quads, textures, text) for layout review."""
import re
import ursina
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
U = H  # px per ui unit
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_fc = {}
def _font(px, bold=False):
    k = (int(px), bold)
    if k not in _fc:
        try: _fc[k] = ImageFont.truetype(FONT_B if bold else FONT, max(6, int(px)))
        except Exception: _fc[k] = ImageFont.load_default()
    return _fc[k]

def _chain(e):
    ch = []
    while e is not None:
        ch.append(e); e = getattr(e, "parent", None)
    return ch

def _world(e):
    x = y = z = 0.0; sx = sy = 1.0
    chain = _chain(e)
    if ursina.camera.ui not in chain: return None
    for a in reversed(chain[:-1]):  # from just below camera.ui down to e
        pass
    # accumulate positions (parents assumed unscaled roots, as in GRINDLINE)
    for a in chain:
        if a is ursina.camera.ui: break
        if not getattr(a, "enabled", True): return None
        x += a.x; y += a.y; z += a.z
    return x, y, z

def _col(c):
    try: return tuple(int(max(0, min(1, v)) * 255) for v in (c[0], c[1], c[2], c[3] if len(c) > 3 else 1))
    except Exception: return (255, 255, 255, 255)

def render(path, bg=(70, 92, 70)):
    img = Image.new("RGBA", (W, H), bg + (255,))
    items = []
    for e in ursina.ALL:
        w = _world(e)
        if w is None or e is ursina.camera.ui: continue
        items.append((w[2], id(e), e, w))
    items.sort(key=lambda t: -t[0])
    for _, _, e, (x, y, z) in items:
        cx = W / 2 + x * U; cy = H / 2 - y * U
        if isinstance(e, ursina.Text):
            s = re.sub(r"<[a-z_]+>", "", str(e.text or ""))
            if not s.strip(): continue
            px = 0.025 * float(e.scale_x) * U * 1.15
            f = _font(px)
            lines = s.split("\n")
            lh = px * 1.15
            tw = max(f.getlength(l) for l in lines); th = lh * len(lines)
            ox, oy = (getattr(e, "origin", (-0.5, 0.5)) + (0, 0))[:2]
            left = cx - (ox + 0.5) * tw
            top = cy - (0.5 - oy) * th
            col = _col(e.color)
            d = ImageDraw.Draw(img)
            for i, l in enumerate(lines):
                d.text((left, top + i * lh), l, fill=col, font=f)
            continue
        if getattr(e, "model", None) != "quad": continue
        sw, sh = float(e.scale_x) * U, float(e.scale_y) * U
        if sw < 1 or sh < 1 or sw > 6000: continue
        col = _col(e.color)
        tex = getattr(e, "texture", None)
        pil = getattr(tex, "_img", None) if tex is not None else None
        box = (int(cx - sw / 2), int(cy - sh / 2))
        if pil is not None and hasattr(pil, "resize"):
            t = pil.convert("RGBA").resize((max(1, int(sw)), max(1, int(sh))))
            if col[:3] != (255, 255, 255):
                tint = Image.new("RGBA", t.size, col[:3] + (255,))
                t = Image.composite(Image.blend(t, tint, 0.35), t, t.getchannel("A"))
            if col[3] < 255:
                a = t.getchannel("A").point(lambda v: v * col[3] // 255); t.putalpha(a)
            img.alpha_composite(t, box)
        else:
            ov = Image.new("RGBA", (max(1, int(sw)), max(1, int(sh))), col)
            img.alpha_composite(ov, box)
    img.convert("RGB").save(path)
    return path
