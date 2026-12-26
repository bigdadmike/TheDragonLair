"""What helps this roll, as one wide picture for the dice windows (Dexter, 12-22).
paint(h) -> PIL image. h: parts [(name, +n)], target (what the total must reach), die, passes (how many faces win; the game counts
them, so 1 always fails and 20 always passes are in it), sure (bool: it cannot fail), note (one more line). No rules in here."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTE, CREAM, RED, GREEN = (38, 28, 24), (96, 78, 68), (255, 250, 236), (166, 52, 24), (16, 108, 72)
W, COLS, ROW = 1780, 3, 44


def _f(px, w="Bold"):
    return ImageFont.truetype(os.path.join(HERE, "fonts", f"Nunito-{w}.ttf"), px)


def words(h):
    """The first line, in words: also what the text game says."""
    die, n = int(h.get("die", 20)), int(h["passes"])
    if h.get("sure") or n >= die:
        return "Any roll will do", ""
    if n <= 0:
        return "No roll is enough today", ""
    need = die + 1 - n
    return (f"Only a {die} will do" if need == die else f"Roll {need} or more"), f"{n} in {die}"


def paint(h):
    parts = list(h.get("parts") or []); rows = (len(parts) + COLS - 1) // COLS; tot = sum(n for _, n in parts); die = int(h.get("die", 20)); n = int(h["passes"])
    note = h.get("note") or ""; H = 124 + rows * ROW + (40 if note else 0) + 12
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), 22, fill=CREAM, outline=INK, width=4)
    big, odds = words(h)
    d.text((32, 44), big, font=_f(52, "ExtraBold"), fill=RED if n <= 0 and not h.get("sure") else INK, anchor="lm")
    if odds:
        d.text((W - 32, 44), odds, font=_f(46, "ExtraBold"), fill=GREEN if n * 2 >= die else RED, anchor="rm")
    t = h.get("why_sure") if h.get("sure") else f"You need {h['target']}. " + (f"You bring {tot:+d}." if tot else "Nothing helps this roll yet.")
    d.text((32, 96), t or "", font=_f(32), fill=MUTE, anchor="lm")
    cw = (W - 64) / COLS
    for i, (nm, v) in enumerate(parts):
        x, y = 32 + (i % COLS) * cw, 146 + (i // COLS) * ROW; px = 31
        while px > 26 and d.textlength(nm, font=_f(px)) > cw - 84:
            px -= 1
        d.text((x + 56, y), f"{v:+d}", font=_f(32, "ExtraBold"), fill=GREEN if v > 0 else RED, anchor="rm"); d.text((x + 70, y), nm, font=_f(px), fill=INK, anchor="lm")
    if note:
        d.text((32, 146 + rows * ROW), note, font=_f(30, "SemiBold"), fill=INK, anchor="lm")
    return im
