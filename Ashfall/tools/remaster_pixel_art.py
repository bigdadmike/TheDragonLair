"""remaster_pixel_art.py - Dexter, AF-R3 (12-09). The stand-in portraits and creatures of make_pixel_art.py redrawn with the remaster
rules (Fun\\SharedCore\\art\\STYLE-GUIDE.md): the same figures, but
  - the backdrop as clean rings of glow (it was random dither and falling ash: grain), three flakes of ash at most;
  - a 1-pixel ink outline round every figure and creature (they melted into the ground before);
  - at 256 x 256, the lights they already have (a psion's band, a pin, an eye, the glow behind) bloomed softly (remaster_banners.finish).
Writes over data/art/portrait/*.png and data/art/creature/*.png (old ones: keep a copy first). Pillow and numpy, build tools only.
    python tools/remaster_pixel_art.py [ART_DIR]"""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_pixel_art as A
from remaster_banners import finish

INK = A.INK


def backdrop(n, glow, seed):
    im = Image.new('RGB', (n, n), A.ASH)
    d = ImageDraw.Draw(im)
    mid = tuple(int(a * 0.55 + b * 0.45) for a, b in zip(A.ASH2, glow))
    d.ellipse((n * 0.5 - n * 0.45, n * 0.42 - n * 0.45, n * 0.5 + n * 0.45, n * 0.42 + n * 0.45), fill=A.ASH2)   # two clean rings of glow
    d.ellipse((n * 0.5 - n * 0.25, n * 0.42 - n * 0.25, n * 0.5 + n * 0.25, n * 0.42 + n * 0.25), fill=mid)
    for (x, y) in ((3, 5), (27, 9), (6, 18))[:3]:
        im.putpixel((x, y), (110, 100, 90))                                                                     # three flakes of ash
    return im, d


def outlined(layer):
    """A figure layer (RGBA) with a 1-pixel ink line round it."""
    a = layer.split()[3]
    w, h = layer.size
    px, out = a.load(), layer.copy()
    op = out.load()
    for y in range(h):
        for x in range(w):
            if px[x, y] == 0 and any(0 <= x + dx < w and 0 <= y + dy < h and px[x + dx, y + dy] > 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                op[x, y] = INK + (255,)
    return out


def make(art):
    def portrait(name, draw, glow, seed):
        im, _ = backdrop(32, glow, seed)
        fig = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        draw(ImageDraw.Draw(fig))
        im.paste(outlined(fig), (0, 0), outlined(fig))
        p = os.path.join(art, 'portrait', name + '.png')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        finish(im).resize((256, 256), Image.NEAREST).save(p, optimize=True)
        return p

    def creature(name, draw, glow, seed):
        fig = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        draw(ImageDraw.Draw(fig))
        fig = outlined(fig)
        p = os.path.join(art, 'creature', name + '.png')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        fig.resize((256, 256), Image.NEAREST).save(p, optimize=True)                                            # clear ground: no glow baked
        return p
    real_save = A.save

    def save(im, path, size):                                                     # the Cinder Hollow banner gets the same light as the rest
        if os.sep + 'scene' + os.sep in path or '/scene/' in path:
            path = os.path.join(art, 'scene', os.path.basename(path))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            finish(im).resize(size, Image.NEAREST).save(path, optimize=True)
            return path
        return real_save(im, path, size)
    A.portrait, A.creature, A.save = portrait, creature, save
    made = A.role_portraits() + [portrait('pure', A.p_pure, A.AMBER, 1), portrait('changed', A.p_changed, A.GLOW, 2),
                                 portrait('beast-hound', A.p_hound, A.RUST, 3), portrait('beast', A.p_hound, A.RUST, 3),
                                 portrait('root', A.p_root, A.GLOW, 4), portrait('machine', A.p_machine, A.AMBER, 5),
                                 creature('rusthound-whelp', A.c_whelp, A.RUST, 6), creature('rusthound', A.c_whelp, A.RUST, 7),
                                 creature('sentry', A.c_drone, (120, 170, 210), 8), creature('sentry-kessler', A.c_drone, (120, 170, 210), 9), A.banner_hollow()]
    print('remastered %d pictures into %s' % (len(made), art))


if __name__ == '__main__':
    make(sys.argv[1] if len(sys.argv) > 1 else A.ART)
