"""Draws radfall_cards.ico and radfall_cards.png: a fanned hand of three cards under a green glow. python tools/make_icon.py (needs Pillow)"""
import os
from PIL import Image, ImageDraw
S = 256
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle((6, 6, S - 6, S - 6), 40, fill=(30, 27, 23, 255), outline=(222, 180, 84, 255), width=5)
for r, a in ((96, 40), (76, 70), (56, 110)):
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((128 - r, 86 - r, 128 + r, 86 + r), fill=(150, 210, 70, a))
    im.alpha_composite(glow)
for ang, col in ((-20, (214, 140, 62)), (0, (96, 168, 110)), (20, (110, 150, 210))):
    card = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    c = ImageDraw.Draw(card)
    c.rounded_rectangle((86, 70, 170, 196), 10, fill=tuple(int(v * 0.55) for v in col) + (255,), outline=(236, 228, 208, 255), width=4)
    c.rectangle((96, 82, 160, 126), fill=col + (255,))
    for y in (140, 154, 168):
        c.line((98, y, 158, y), fill=(236, 228, 208, 255), width=4)
    card = card.rotate(-ang, center=(128, 230), resample=Image.BICUBIC)
    im.alpha_composite(card)
d = ImageDraw.Draw(im)
d.polygon([(128, 26), (139, 52), (166, 52), (144, 68), (152, 94), (128, 78), (104, 94), (112, 68), (90, 52), (117, 52)], fill=(222, 180, 84, 255))
im.save(os.path.join(ROOT, "radfall_cards.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
im.resize((64, 64), Image.LANCZOS).save(os.path.join(ROOT, "radfall_cards.png"))
im.save(os.path.join(ROOT, "review", "radfall_cards_icon_256.png"))
print("wrote icon")
