"""The pictures on the cards (0.4.22). A painted one is art/cards/<card id>.jpg, 4 to 3. Every other card gets a stand-in drawn here: its faction's
sign over the wasteland, and the shape of what the card is. A painted picture takes a stand-in's place by its file name alone.
    python view/pictures.py          which cards are painted, and how many still wait"""
import math
import os
import random
import re

import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "art", "cards")
W, H = 480, 360
_whole, _cut = {}, {}


def painted(card):
    p = os.path.join(ART, "%s.jpg" % card.get("id", ""))
    return p if os.path.exists(p) else None


# A pair's Chief who is two people: until the pair has a painting of its own, the two paintings side by side, once both are there (0.4.28).
BOTH = {"rf_pair_001": ("rf_hollow_001", "rf_road_001"), "rf_pair_004": ("rf_spire_001", "rf_hollow_005"), "rf_pair_010": ("rf_hollow_004", "rf_glow_001"),
        "rf_pair_013": ("rf_road_002", "rf_spire_002"), "rf_pair_016": ("rf_road_005", "rf_ring_002"), "rf_pair_022": ("rf_spire_004", "rf_ring_003"), "rf_pair_028": ("rf_ring_003", "rf_glow_003")}


def side_by_side(card):
    """Both people of a pair's Chief in one picture, a slanted bar between them; None while either still waits for a painter."""
    ps = [painted({"id": i}) for i in BOTH.get(card.get("id"), ())]
    if len(ps) != 2 or None in ps:
        return None
    try:
        a, b = [pygame.transform.smoothscale(im.convert(24) if im.get_bitsize() != 24 else im, (W, H)) for im in map(pygame.image.load, ps)]
    except (pygame.error, OSError, ValueError):
        return None
    out, lean = pygame.Surface((W, H), 0, 24), 34
    out.blit(a, (-W // 4, 0))                                # each one's middle, where the painter put them
    for y in range(H):
        x = W // 2 + lean - 2 * lean * y // H
        out.blit(b, (x, y), (x - W // 4, y, W - x, 1))
    pygame.draw.line(out, (24, 21, 18), (W // 2 + lean, 0), (W // 2 - lean, H), 7)
    pygame.draw.line(out, (150, 128, 92), (W // 2 + lean, 0), (W // 2 - lean, H), 2)
    return out


def name_of(card):
    """What a picture is kept under. Tokens all have the id "token", so the name counts too."""
    return "%s %s" % (card.get("id", ""), card.get("name", ""))


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


# ---------- the shapes: each is drawn about (x, y), r high from the middle ----------
def _poly(s, col, pts, x, y, r):
    pygame.draw.polygon(s, col, [(x + px * r, y + py * r) for px, py in pts])


def person(s, c, d, x, y, r, head="bare", hold="strap"):
    """head: bare, hood, hat, helmet, cap, bun. hold: strap, pole, lantern, pack, spanner, bow."""
    if hold == "pole":
        pygame.draw.line(s, c, (x + r * 0.72, y - r * 0.95), (x + r * 0.72, y + r * 0.95), max(3, int(r * 0.08)))
        _poly(s, c, [(0.72, -1.25), (0.86, -0.92), (0.72, -0.8), (0.58, -0.92)], x, y, r)
    elif hold == "pack":
        pygame.draw.rect(s, mix(c, d, 0.35), (int(x - r * 0.72), int(y - r * 0.36), int(r * 1.44), int(r * 0.9)), border_radius=int(r * 0.16))
    elif hold == "bow":
        pygame.draw.arc(s, c, pygame.Rect(int(x + r * 0.2), int(y - r * 0.75), int(r * 0.75), int(r * 1.6)), -1.4, 1.4, max(3, int(r * 0.08)))
        pygame.draw.line(s, c, (x + r * 0.64, y - r * 0.72), (x + r * 0.64, y + r * 0.82), max(2, int(r * 0.03)))
    if head == "hood":
        _poly(s, mix(c, d, 0.3), [(-0.42, -0.1), (-0.44, -0.6), (-0.2, -0.95), (0.06, -1.02), (0.36, -0.76), (0.44, -0.5), (0.42, -0.1)], x, y, r)
    elif head == "bun":
        pygame.draw.circle(s, mix(c, d, 0.3), (int(x), int(y - r * 0.92)), int(r * 0.15))
        pygame.draw.circle(s, mix(c, d, 0.3), (int(x), int(y - r * 0.6)), int(r * 0.34))
    pygame.draw.circle(s, c, (int(x), int(y - r * 0.52)), int(r * (0.3 if head != "hood" else 0.25)))
    _poly(s, c, [(-0.62, 0.95), (-0.5, 0.02), (-0.2, -0.2), (0.2, -0.2), (0.5, 0.02), (0.62, 0.95)], x, y, r)
    if head == "hat":
        _poly(s, mix(c, d, 0.35), [(-0.62, -0.62), (-0.24, -0.72), (-0.2, -1.02), (0.2, -1.02), (0.24, -0.72), (0.62, -0.62)], x, y, r)
    elif head == "helmet":
        pygame.draw.circle(s, mix(c, d, 0.35), (int(x), int(y - r * 0.58)), int(r * 0.34), draw_top_left=True, draw_top_right=True)
        _poly(s, mix(c, d, 0.35), [(-0.42, -0.58), (0.42, -0.58), (0.42, -0.5), (-0.42, -0.5)], x, y, r)
    elif head == "cap":
        _poly(s, mix(c, d, 0.35), [(-0.31, -0.6), (-0.24, -0.84), (0.2, -0.86), (0.31, -0.64), (0.62, -0.58), (0.3, -0.54)], x, y, r)
    if head in ("bare", "hood"):
        _poly(s, d, [(-0.3, -0.58), (0.3, -0.58), (0.26, -0.42), (-0.26, -0.42)] if head == "bare" else [(-0.2, -0.56), (0.2, -0.56), (0.16, -0.44), (-0.16, -0.44)], x, y, r)       # goggles
    else:
        for m in (-1, 1):
            pygame.draw.circle(s, d, (int(x + m * r * 0.11), int(y - r * 0.44)), max(2, int(r * 0.045)))
    if hold == "strap":
        pygame.draw.line(s, d, (x - r * 0.42, y + r * 0.02), (x + r * 0.4, y + r * 0.8), max(2, int(r * 0.09)))
    elif hold == "lantern":
        pygame.draw.line(s, d, (x + r * 0.36, y + r * 0.1), (x + r * 0.7, y + r * 0.12), max(2, int(r * 0.06)))
        pygame.draw.circle(s, mix(c, (255, 244, 200), 0.7), (int(x + r * 0.74), int(y + r * 0.34)), int(r * 0.17))
        pygame.draw.circle(s, d, (int(x + r * 0.74), int(y + r * 0.34)), int(r * 0.17), max(2, int(r * 0.04)))
    elif hold == "spanner":
        pygame.draw.line(s, d, (x - r * 0.3, y + r * 0.72), (x + r * 0.24, y + r * 0.2), max(3, int(r * 0.1)))
        pygame.draw.circle(s, d, (int(x + r * 0.28), int(y + r * 0.16)), int(r * 0.15), max(3, int(r * 0.07)))
    elif hold == "pack":
        for m in (-1, 1):
            pygame.draw.line(s, d, (x + m * r * 0.26, y - r * 0.16), (x + m * r * 0.3, y + r * 0.5), max(2, int(r * 0.07)))


def legend(s, c, d, x, y, r, head="bare", hold="strap"):
    _poly(s, c, [(-0.25, -0.15), (-0.95, 0.95), (0.95, 0.95), (0.25, -0.15)], x, y, r)             # a long coat
    person(s, mix(c, (255, 255, 255), 0.18), d, x, y, r, head, hold)


def crowd(s, c, d, x, y, r, head="bare", hold="strap"):
    heads = ("hat", "bare", "hood", "bun", "cap", "helmet")
    i = heads.index(head)
    person(s, mix(c, d, 0.42), d, x - r * 0.72, y + r * 0.12, r * 0.78, heads[(i + 1) % 6], "none")
    person(s, mix(c, d, 0.42), d, x + r * 0.72, y + r * 0.12, r * 0.78, heads[(i + 2) % 6], "none")
    person(s, c, d, x, y + r * 0.06, r * 0.9, head, hold)


def beast(s, c, d, x, y, r, horns=False):
    _poly(s, c, [(-1.05, -0.1), (-0.8, -0.36), (0.35, -0.42), (0.62, -0.2), (0.62, 0.32), (-0.95, 0.36)], x, y, r)
    for px in (-0.86, -0.56, 0.2, 0.46):
        pygame.draw.line(s, c, (x + px * r, y + r * 0.2), (x + px * r, y + r * 0.92), max(4, int(r * 0.15)))
    _poly(s, c, [(0.4, -0.3), (0.62, -0.78), (0.96, -0.8), (1.24, -0.46), (1.2, -0.26), (0.9, -0.24), (0.6, 0.02)], x, y, r)
    pygame.draw.line(s, c, (x - r * 1.0, y - r * 0.2), (x - r * 1.24, y + r * 0.18), max(3, int(r * 0.08)))
    if horns:
        _poly(s, mix(c, (255, 250, 235), 0.4), [(0.72, -0.76), (0.6, -1.14), (0.9, -1.2), (0.76, -1.06), (0.86, -0.78)], x, y, r)
    else:
        _poly(s, c, [(0.62, -0.74), (0.66, -1.08), (0.84, -0.78)], x, y, r)
    pygame.draw.circle(s, d, (int(x + r * 0.92), int(y - r * 0.58)), max(2, int(r * 0.06)))


def low(s, c, d, x, y, r):
    """Something close to the ground: a dome of a back, short legs and a tail."""
    pts = [(math.cos(math.pi * i / 12) * 0.86 - 0.1, 0.5 - math.sin(math.pi * i / 12) * 0.86) for i in range(13)]
    for px in (-0.72, -0.3, 0.12, 0.5):
        pygame.draw.line(s, c, (x + px * r, y + r * 0.45), (x + (px - 0.1) * r, y + r * 0.84), max(4, int(r * 0.13)))
    _poly(s, c, pts, x, y, r)
    _poly(s, c, [(0.62, 0.42), (0.8, 0.06), (1.14, 0.08), (1.26, 0.3), (1.1, 0.46)], x, y, r)
    _poly(s, c, [(-0.86, 0.5), (-0.84, 0.3), (-1.4, 0.62)], x, y, r)
    for i in range(3):
        pygame.draw.arc(s, d, pygame.Rect(int(x + (-0.78 + i * 0.36) * r), int(y - r * (0.2 + (i == 1) * 0.1)), int(r * 0.5), int(r * 1.1)), math.radians(30), math.radians(150), max(2, int(r * 0.045)))
    pygame.draw.circle(s, d, (int(x + r * 1.0), int(y + r * 0.2)), max(2, int(r * 0.05)))


def machine(s, c, d, x, y, r):
    _poly(s, c, [(-0.55, 0.62), (-0.62, -0.2), (0.62, -0.2), (0.55, 0.62)], x, y, r)
    _poly(s, c, [(-0.34, -0.28), (-0.34, -0.8), (0.34, -0.8), (0.34, -0.28)], x, y, r)
    pygame.draw.circle(s, d, (int(x), int(y - r * 0.55)), int(r * 0.17))
    pygame.draw.circle(s, mix(c, (255, 236, 170), 0.8), (int(x), int(y - r * 0.55)), int(r * 0.09))
    pygame.draw.line(s, c, (x + r * 0.2, y - r * 0.8), (x + r * 0.34, y - r * 1.12), max(2, int(r * 0.05)))
    for m in (-1, 1):
        pygame.draw.line(s, c, (x + m * r * 0.7, y - r * 0.1), (x + m * r * 0.86, y + r * 0.48), max(4, int(r * 0.15)))
        pygame.draw.line(s, c, (x + m * r * 0.3, y + r * 0.6), (x + m * r * 0.34, y + r * 0.95), max(4, int(r * 0.2)))
    for i in range(3):
        pygame.draw.line(s, d, (x - r * 0.3, y + r * (0.02 + i * 0.16)), (x + r * 0.3, y + r * (0.02 + i * 0.16)), max(2, int(r * 0.05)))


def plant(s, c, d, x, y, r):
    pygame.draw.line(s, c, (x, y + r * 0.95), (x, y - r * 0.6), max(4, int(r * 0.16)))
    for i, m in enumerate((-1, 1, -1, 1)):
        q = 0.62 - i * 0.36
        _poly(s, c, [(0, q), (0.5 * m, q - 0.42), (0.98 * m, q - 0.4), (0.6 * m, q - 0.08)], x, y, r)
        pygame.draw.line(s, d, (x + r * 0.1 * m, y + r * (q - 0.08)), (x + r * 0.8 * m, y + r * (q - 0.34)), max(2, int(r * 0.03)))
    _poly(s, mix(c, (255, 250, 220), 0.35), [(0, -1.15), (0.28, -0.72), (0, -0.46), (-0.28, -0.72)], x, y, r)


WHAT = (   # words in a name: what stands there, and how it is dressed. The first line that fits counts.
    (r"Ox|Bull|Ram|Goat|Herd|Red-Ox Team", beast, dict(horns=True)), (r"Lizard|Rat|Scuttler|Drift Crawler|Tortoise|Rad-Eater|Mind-Gnawer|Slow Silt|Swarm", low, {}), (r"Hound|Mule|Glass-Stalker|Pack", beast, {}),
    (r"Bot|Drone|Turret|Unit|AI|Juggernaut|Colossus|Giant|Prism-Etched|Hatch Guardian|Sentry Bot|Woken", machine, {}),
    (r"Tendril|Strangler|Sprout|Tree|Thornhedge|Rootfolk|Bloom|Bloomvine|Thatch", plant, {}),
    (r"Crew|Party|Crowd|Twins|Laborers|Line|Wardens|Militia|Patrol|Convoy|Riders|Team|Caravan|Keepers|&", crowd, {}),
    (r"Pikeman|Lancer|Halberdier|Digger|Sweeper|Hand|Diver|Dredger|Marshal|Duelist|Drover|Goatherd|Driver", None, dict(hold="pole")), (r"Archer|Spotter|Scout|Lookout", None, dict(hold="bow", head="hood")),
    (r"Monk|Brother|Novice|Prophet|Sister|Psion|Oracle|Seer|Witch|Whisperer|Diviner|Listener|Wraith|Haunt", None, dict(head="hood")),
    (r"Runner|Courier|Hauler|Bearer|Carrier|Smuggler|Picker|Trader|Hawker", None, dict(hold="pack")), (r"Mender|Fitter|Welder|Rigger|Splicer|Tinker|Mason|Cutter|Grinder|Stripper|Mechanic|Wheelwright", None, dict(hold="spanner")),
    (r"Guard|Sentry|Warden|Sergeant|Officer|Enforcer|Recruit|Trainee", None, dict(head="helmet")), (r"Clerk|Cook|Matron|Mother|Annie|Medic|Keeper|Madame", None, dict(head="bun")))


def dressed(card):
    """(shape, how) for a survivor's or a Legend's stand-in, by its name, and by luck where the name says nothing. The same card always looks the same."""
    r = random.Random("look " + name_of(card))
    how = {"head": r.choice(("bare", "hood", "hat", "helmet", "cap", "bun")), "hold": r.choice(("strap", "pole", "lantern", "pack", "spanner", "strap"))}
    base = legend if card.get("kind") == "Legend" else person
    for words, shape, more in WHAT:
        if re.search(r"(?<![\w-])(?:%s)(?![\w-])" % words, card.get("name", "")) or ("&" in words and "&" in card.get("name", "")):
            return (shape, more) if shape in (beast, low, machine, plant) else (shape or base, dict(how, **more))
    return base, how


def gear(s, c, d, x, y, r):
    w = max(4, int(r * 0.26))
    pygame.draw.line(s, c, (x - r * 0.6, y + r * 0.7), (x + r * 0.42, y - r * 0.42), w)
    pygame.draw.circle(s, c, (int(x + r * 0.5), int(y - r * 0.5)), int(r * 0.42))
    _poly(s, d, [(0.36, -0.52), (0.72, -1.12), (1.12, -0.72), (0.52, -0.36)], x, y, r)               # the jaw of a wrench
    pygame.draw.circle(s, d, (int(x - r * 0.56), int(y + r * 0.66)), int(r * 0.09))


def rig(s, c, d, x, y, r):
    _poly(s, c, [(-1.2, 0.45), (-1.2, -0.45), (0.3, -0.45), (0.3, 0.45)], x, y, r)
    _poly(s, c, [(0.36, 0.45), (0.36, -0.25), (0.85, -0.25), (1.2, 0.1), (1.2, 0.45)], x, y, r)
    _poly(s, d, [(0.5, 0.02), (0.5, -0.14), (0.8, -0.14), (0.95, 0.02)], x, y, r)
    for px in (-0.8, -0.2, 0.8):
        pygame.draw.circle(s, c, (int(x + px * r), int(y + r * 0.52)), int(r * 0.27))
        pygame.draw.circle(s, d, (int(x + px * r), int(y + r * 0.52)), int(r * 0.12))


def site(s, c, d, x, y, r):
    _poly(s, c, [(-1.3, 0.9), (-0.9, 0.1), (-0.55, 0.0), (-0.35, -0.75), (0.25, -0.8), (0.5, -0.05), (0.95, 0.15), (1.3, 0.9)], x, y, r)
    _poly(s, d, [(-0.2, 0.9), (-0.2, 0.42), (0.0, 0.25), (0.2, 0.42), (0.2, 0.9)], x, y, r)


def outpost(s, c, d, x, y, r):
    for a, b in (((-0.6, 0.95), (-0.32, -0.3)), ((0.6, 0.95), (0.32, -0.3)), ((-0.52, 0.6), (0.4, 0.1)), ((0.52, 0.6), (-0.4, 0.1))):
        pygame.draw.line(s, c, (x + a[0] * r, y + a[1] * r), (x + b[0] * r, y + b[1] * r), max(3, int(r * 0.11)))
    _poly(s, c, [(-0.55, -0.25), (-0.55, -0.7), (0.55, -0.7), (0.55, -0.25)], x, y, r)
    _poly(s, c, [(-0.72, -0.72), (0.0, -1.1), (0.72, -0.72)], x, y, r)
    _poly(s, d, [(-0.3, -0.38), (-0.3, -0.58), (0.3, -0.58), (0.3, -0.38)], x, y, r)


def tactic(s, c, d, x, y, r):
    _poly(s, c, [(0.25, -1.05), (-0.6, 0.12), (-0.08, 0.12), (-0.3, 1.0), (0.62, -0.22), (0.1, -0.22)], x, y, r)


def plan(s, c, d, x, y, r):
    _poly(s, c, [(-0.75, 0.85), (-0.62, -0.9), (0.75, -0.8), (0.62, 0.95)], x, y, r)
    for i in range(4):
        pygame.draw.line(s, d, (x - r * 0.44, y - r * (0.52 - i * 0.28)), (x + r * (0.46 if i < 3 else 0.05), y - r * (0.47 - i * 0.28)), max(2, int(r * 0.06)))
    pygame.draw.circle(s, d, (int(x + r * 0.34), int(y + r * 0.58)), int(r * 0.17))


def icon(s, c, d, x, y, r):
    pts = [(math.sin(i * math.pi / 8) * (1.1 if i % 2 == 0 else 0.62), -math.cos(i * math.pi / 8) * (1.1 if i % 2 == 0 else 0.62)) for i in range(16)]
    _poly(s, c, pts, x, y, r)
    legend(s, d, c, x, y + r * 0.12, r * 0.52)


KIND = {"Survivor": person, "Legend": legend, "Gear": gear, "Rig": rig, "Site": site, "Outpost": outpost, "Tactic": tactic, "Plan": plan, "Icon": icon}


# ---------- the eight signs, after Dexter's brief (GEM-347) ----------
def sign(s, fid, c, d, x, y, r):
    lw = max(3, int(r * 0.14))
    if fid == "hollow":                                      # a drop of water
        pygame.draw.circle(s, c, (int(x), int(y + r * 0.28)), int(r * 0.6))
        _poly(s, c, [(0, -1.0), (0.54, 0.02), (-0.54, 0.02)], x, y, r)
        pygame.draw.circle(s, d, (int(x - r * 0.16), int(y + r * 0.38)), int(r * 0.2))
    elif fid == "road":                                      # a wagon wheel
        pygame.draw.circle(s, c, (int(x), int(y)), int(r * 0.92), lw)
        for i in range(4):
            a = i * math.pi / 4
            pygame.draw.line(s, c, (x - math.cos(a) * r * 0.85, y - math.sin(a) * r * 0.85), (x + math.cos(a) * r * 0.85, y + math.sin(a) * r * 0.85), max(2, lw * 2 // 3))
        pygame.draw.circle(s, c, (int(x), int(y)), int(r * 0.22))
    elif fid == "spire":                                     # a gate-shield with a keyhole
        _poly(s, c, [(-0.72, -0.85), (0, -1.0), (0.72, -0.85), (0.66, 0.3), (0, 1.0), (-0.66, 0.3)], x, y, r)
        pygame.draw.circle(s, d, (int(x), int(y - r * 0.2)), int(r * 0.2))
        _poly(s, d, [(-0.09, -0.15), (0.09, -0.15), (0.2, 0.42), (-0.2, 0.42)], x, y, r)
    elif fid == "ring":                                      # a cog
        for i in range(8):
            a = i * math.pi / 4
            pygame.draw.circle(s, c, (int(x + math.cos(a) * r * 0.8), int(y + math.sin(a) * r * 0.8)), int(r * 0.2))
        pygame.draw.circle(s, c, (int(x), int(y)), int(r * 0.76))
        pygame.draw.circle(s, d, (int(x), int(y)), int(r * 0.32))
    elif fid == "glow":                                      # a crown of growth
        _poly(s, c, [(-0.85, 0.7), (-0.95, -0.4), (-0.42, 0.1), (0, -1.0), (0.42, 0.1), (0.95, -0.4), (0.85, 0.7)], x, y, r)
    elif fid == "glass":                                     # a shard on end, and a chip
        _poly(s, c, [(-0.1, -1.0), (0.32, -0.3), (0.2, 0.95), (-0.42, 0.5)], x, y, r)
        pygame.draw.line(s, d, (x - r * 0.1, y - r * 0.95), (x - r * 0.05, y + r * 0.7), max(2, lw // 2))
        _poly(s, c, [(0.5, 0.35), (0.78, 0.6), (0.5, 0.9)], x, y, r)
    elif fid == "rust":                                      # an ox head
        _poly(s, c, [(-0.42, -0.3), (0.42, -0.3), (0.34, 0.45), (0.22, 0.9), (-0.22, 0.9), (-0.34, 0.45)], x, y, r)
        for m in (-1, 1):
            _poly(s, c, [(0.35 * m, -0.32), (0.8 * m, -0.42), (0.92 * m, -0.95), (1.1 * m, -0.35), (0.8 * m, -0.05), (0.35 * m, -0.02)], x, y, r)
            pygame.draw.circle(s, d, (int(x + m * r * 0.2), int(y + r * 0.08)), int(r * 0.08))
    elif fid == "choir":                                     # a mast, and two rings of signal
        _poly(s, c, [(0, -0.35), (0.34, 1.0), (-0.34, 1.0)], x, y, r)
        for q in (0.42, 0.75):
            pygame.draw.arc(s, c, pygame.Rect(int(x - q * r), int(y - r * 0.4 - q * r), int(2 * q * r), int(2 * q * r)), math.radians(20), math.radians(160), max(2, lw * 2 // 3))
    else:                                                    # nobody's: a bolt head
        _poly(s, c, [(math.cos(i * math.pi / 3) * 0.85, math.sin(i * math.pi / 3) * 0.85) for i in range(6)], x, y, r)
        pygame.draw.circle(s, d, (int(x), int(y)), int(r * 0.4))


def stand_in(card, cols, fids):
    """cols, fids: the colours and ids of its factions, one or two (none: nobody's card)."""
    r = random.Random(name_of(card))
    col = cols[0]
    s = pygame.Surface((2 * W, 2 * H))                       # drawn twice as large and shrunk, so no edge is ragged
    night, day = mix(col, (14, 13, 12), 0.80), mix(mix(col, (120, 96, 70), 0.45), (30, 27, 24), 0.25)
    if card.get("vault"):
        night, day = (22, 17, 32), (86, 66, 116)
    for y in range(H):
        pygame.draw.rect(s, mix(night, day, (y / H) ** 1.2), (0, 2 * y, 2 * W, 2))
    sx, sy, sr = r.randrange(70, W - 70), r.randrange(60, 120), r.randrange(26, 46)
    pygame.draw.circle(s, mix(day, (255, 236, 200), 0.25), (2 * sx, 2 * sy), 2 * sr)
    for far in (0.62, 0.78):                                 # two lines of mesas
        c, x = mix(day, (16, 14, 12), far - 0.1), -20
        pts = [(-20, H)]
        while x < W + 40:
            top = H * far - r.randrange(10, 80) * (1.2 - far)
            pts += [(x, top + 26), (x + 14, top), (x + r.randrange(40, 90), top + 3)]
            x = pts[-1][0] + 12
            pts.append((x, H * far + 14))
            x += r.randrange(10, 60)
        pygame.draw.polygon(s, c, [(2 * a, 2 * b) for a, b in pts + [(W + 60, H)]])
    pygame.draw.rect(s, mix(day, (16, 14, 12), 0.8), (0, int(H * 1.76), 2 * W, H))
    for _ in range(26):
        x, y = r.randrange(W), r.randrange(int(H * 0.88), H)
        pygame.draw.line(s, mix(day, (16, 14, 12), 0.6), (2 * x, 2 * y), (2 * x + 2 * r.randrange(4, 22), 2 * y), 4)
    back = mix(col, night, 0.62)
    if len(fids) > 1:
        sign(s, fids[0], back, night, W * 0.46, 260, 176)
        sign(s, fids[1], mix(cols[1], night, 0.62), night, W * 1.54, 260, 176)
    else:
        sign(s, fids[0] if fids else None, back, night, W * (0.48 if r.random() < 0.5 else 1.52), 260, 200)
    shape, how = dressed(card) if card.get("kind") in ("Survivor", "Legend", None) else (KIND.get(card.get("kind"), person), {})
    shape(s, mix(col, (255, 246, 226), 0.22), mix(col, (12, 11, 10), 0.86), W + 2 * r.randrange(-18, 19), 412, 232, **how)
    return pygame.transform.smoothscale(s, (W, H))


def whole(card, cols, fids):
    """The whole picture, W by H."""
    key = name_of(card)
    if key not in _whole:
        im, p = None, painted(card)
        if p:
            try:
                im = pygame.image.load(p)
                im = pygame.transform.smoothscale(im.convert(24) if im.get_bitsize() != 24 else im, (W, H))
            except (pygame.error, OSError, ValueError):       # a picture that won't open must not stop the game
                im = None
        im = im or side_by_side(card)
        if len(_whole) > 90:                                 # two decks and a bit. With no limit, all 520 looked at in one sitting held 402 MB (NetRunner, 0.4.22)
            _whole.pop(next(iter(_whole)))
        _whole[key] = im or stand_in(card, cols, fids)
    return _whole[key]


def cut(card, cols, fids, w, h, dark=None):
    """The picture cut to w by h pixels, its middle kept (a little above it, where the faces are). dark: (colour, how much of the picture shows through), for a picture behind words."""
    key = (name_of(card), w, h, dark)
    if key not in _cut:
        if len(_cut) > 600:
            _cut.clear()
        im = whole(card, cols, fids)
        k = max(w / W, h / H)
        a, b = min(W, max(1, round(w / k))), min(H, max(1, round(h / k)))
        im = pygame.transform.smoothscale(im.subsurface(((W - a) // 2, int((H - b) * 0.36), a, b)), (max(1, w), max(1, h)))
        if dark:
            col, t = dark
            v = pygame.Surface(im.get_size())
            v.fill(col)
            im.set_alpha(int(255 * t))
            v.blit(im, (0, 0))
            im = v
        _cut[key] = im
    return _cut[key]


if __name__ == "__main__":
    import sys
    sys.path.insert(0, ROOT)
    from radfall import cards as C
    cs = [c for c in C.load_cards().values() if c.get("id") != "token"]
    have = [c for c in cs if painted(c)]
    print("%d of %d cards are painted:" % (len(have), len(cs)))
    for c in have:
        print("  %-16s %s" % (c["id"], c["name"]))
