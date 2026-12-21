"""altered.ico: Altered Horizon's desktop icon (0.1.8.1), 32x32 pixel art scaled up like Split Horizon's and Starfall's. Run: python tools/make_icon.py altered
The Gate's ring over a night skyline in rain: cyan ring, magenta towers, gold windows."""
import sys, random
from PIL import Image
G = 32
im = Image.new('RGBA', (G, G), (0, 0, 0, 0))
px = im.load()
FRAME, BG = (58, 62, 70, 255), (12, 10, 26, 255)
for y in range(G):
    for x in range(G):
        px[x, y] = FRAME if x in (0, G - 1) or y in (0, G - 1) else BG
for c in ((0, 0), (G - 1, 0), (0, G - 1), (G - 1, G - 1)):
    px[c] = (0, 0, 0, 0)
# the Gate: a cyan ring, a hot core
cx, cy, r = 16, 12, 7.2
for y in range(1, G - 1):
    for x in range(1, G - 1):
        d = ((x + .5 - cx) ** 2 + (y + .5 - cy) ** 2) ** .5
        if r - 1.4 <= d <= r:
            px[x, y] = (60, 230, 240, 255)
        elif r - 2.4 <= d < r - 1.4:
            px[x, y] = (30, 120, 150, 255)
        elif abs(x + .5 - cx) + abs(y + .5 - cy) < 2.6:
            px[x, y] = (240, 80, 170, 255)
# the horizon line, bent ("altered") where it crosses the ring
for x in range(1, G - 1):
    y = 19 if x < 12 or x > 20 else 18
    px[x, y] = (240, 80, 170, 255)
# towers
rnd = random.Random(7)
x = 1
TOWER = (52, 30, 84, 255)
while x < G - 1:
    w = rnd.randint(2, 4); h = rnd.randint(5, 11)
    for xx in range(x, min(G - 1, x + w)):
        for yy in range(G - 1 - h, G - 1):
            px[xx, yy] = TOWER
    for yy in range(G - h, G - 2, 2):
        for xx in range(x, min(G - 1, x + w)):
            if rnd.random() < .35:
                px[xx, yy] = (240, 200, 90, 255)
    x += w + rnd.randint(0, 1)
# rain
for (rx, ry) in ((4, 3), (9, 6), (25, 4), (28, 9), (6, 13), (23, 15), (12, 2), (20, 23), (3, 22)):
    for k in range(2):
        if px[rx, ry + k][:3] in (BG[:3], TOWER[:3]):
            px[rx, ry + k] = (110, 130, 200, 255)
big = im.resize((256, 256), Image.NEAREST)
big.save(sys.argv[1] + '.png')
big.save(sys.argv[1] + '.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
