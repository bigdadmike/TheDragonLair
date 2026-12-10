"""remaster_banners.py - Dexter, AF-R2 (12-09; owner 16:03 "remaster ashfall ... we have learned quite a bit since"). Redraws every
pixel banner of make_pixel_banners.py with the remaster rules the Ninth Lamp proved (Fun\\SharedCore\\art\\STYLE-GUIDE.md):
  NATIVE (128 x 32, unchanged shapes): the sky in a few clean bands instead of a smooth ramp, and a third of the dust specks
  (they were grain); the same seeds, so every banner keeps its own skyline.
  MODERN (at 1024 x 256): whole-number x8, then the lights the banner already has (windows, lamps, embers, the Glow, the Seams'
  violet) bloomed softly, and a light vignette.
Writes over data/art/scene/<name>.png (old ones: keep a copy first). Needs Pillow and numpy (build tools only).
    python tools/remaster_banners.py [OUTDIR]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_pixel_banners as B

BANDS = 5


def sky(top, bottom, seed, specks=(120, 100, 90), n=50, upto=0.6):
    im = Image.new('RGB', (B.W, B.H))
    d = ImageDraw.Draw(im)
    for y in range(B.H):
        t = min(BANDS - 1, int(y / float(B.H) * BANDS)) / float(BANDS - 1)          # a few clean bands, legacy style
        d.line((0, y, B.W, y), fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    r = random_for(seed)
    for _ in range(n):
        x, y = r.randrange(B.W), r.randrange(int(B.H * upto))                       # draw the same specks as before (same dice)...
        if _ % 3 == 0:                                                              # ...but keep only one in three
            im.putpixel((x, y), specks)
    return im, d, r


def random_for(seed):
    import random
    return random.Random(seed)


def finish(native):
    k = max(1, 1024 // native.width)                                                # whole-number scale to the 1024-wide banner
    big = native.convert('RGB').resize((native.width * k, native.height * k), Image.NEAREST)
    a = np.asarray(big, np.float32) / 255.0
    mx, mn = a.max(axis=2), a.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    light = a * ((np.clip((mx - 0.55) / 0.45, 0, 1) * np.clip((sat - 0.42) / 0.2, 0, 1)) ** 1.2)[..., None]   # bright AND strongly coloured: a light (not skin)
    L = Image.fromarray((np.clip(light, 0, 1) * 255).astype('uint8'))
    out = a.copy()
    for r, k in ((18, 0.55), (6, 0.5), (2, 0.25)):
        out += k * np.asarray(L.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0
    hi = out > 0.8                                                                  # a soft shoulder only at the top: the picture's own colours stay
    out[hi] = 0.8 + 0.2 * (1 - np.exp(-(out[hi] - 0.8) / 0.2))
    h, w = out.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    dd = np.sqrt(((xs - w / 2) / (w / 2)) ** 2 + ((ys - h / 2) / (h / 2)) ** 2)
    out *= (1 - 0.3 * np.clip(dd - 0.65, 0, 1) / 0.6)[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype('uint8'))


def make(out):
    os.makedirs(out, exist_ok=True)

    def save(im, name):
        p = os.path.join(out, name + '.png')
        finish(im).save(p, optimize=True)
        return p
    B.sky, B.save = sky, save
    made = [f() for f in (B.tut, B.cross, B.ember, B.gvault, B.harrow, B.mall, B.north, B.orchard, B.psalm, B.rain, B.road, B.ruins,
                          B.salt, B.seams, B.spire, B.well, B.garden, B.kessler, B.deep)]
    print('remastered %d banners into %s' % (len(made), out))


if __name__ == '__main__':
    make(sys.argv[1] if len(sys.argv) > 1 else B.OUT)
