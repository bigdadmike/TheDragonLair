"""GRINDLINE 0.7.11 3D: add-on and signature standees on the lots.

Each owned lot shows its add-ons as small flat standees on their spots (Clock's standee_spots: one spot per family,
so they never overlap), and a Villa or B&B swaps the building for its own standee. Prism's pictures come from
art/standees (the installer copies them from the G: drive); until a picture is on this PC a drawn stand-in shows
the add-on's colour and first letter.
"""
import os

from ursina import Entity, Texture, color

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"made": {}, "tex": {}, "frame": 0, "checks": {}}

FAMILY_RGB = {"storefront": (240, 170, 92), "green": (122, 196, 120), "roof": (150, 180, 220), "gate": (150, 150, 160),
              "building": (196, 142, 214)}


def _g(name, default=None):
    return _G.get(name, default)


def _pr():
    gp = _g("gp")
    return getattr(gp, "PROPERTY", None) if gp is not None else None


def _drawn(label, rgb):
    from PIL import Image, ImageDraw
    W, H = 200, 260
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r, g, b = rgb
    dark = (max(0, r - 90), max(0, g - 90), max(0, b - 90), 255)
    d.ellipse((20, 220, 180, 254), fill=(r, g, b, 200), outline=dark, width=3)
    d.rounded_rectangle((30, 20, 170, 226), radius=30, fill=(255, 251, 240, 255), outline=dark, width=5)
    d.rounded_rectangle((44, 34, 156, 150), radius=22, fill=(r, g, b, 255))
    try:
        from PIL import ImageFont
        import grindline_fonts as _gf16
        f = _gf16.pil(72) or ImageFont.truetype("DejaVuSans-Bold.ttf", 72)
    except Exception:
        f = None
    d.text((100, 92), (label or "?")[:1].upper(), fill=(255, 255, 255, 255), anchor="mm", font=f)
    return im


def _tex_for(key, label, family):
    if key in _ST["tex"]:
        return _ST["tex"][key]
    pr = _pr()
    fname = ((pr.ext.doc.get("art") or {}).get(key)) if pr is not None and pr.ext is not None else None
    im = None
    if fname:
        p = os.path.join(HERE, "art", "standees", fname)
        if os.path.isfile(p):
            try:
                from PIL import Image
                im = Image.open(p).convert("RGBA")
                bb = im.getbbox()
                if bb:
                    im = im.crop(bb)
                if im.height > 512:
                    im = im.resize((max(1, int(im.width * 512 / im.height)), 512), Image.LANCZOS)
                _ST["checks"]["real_art"] = _ST["checks"].get("real_art", 0) + 1
            except Exception:
                im = None
    if im is None:
        im = _drawn(label, FAMILY_RGB.get(family, (200, 180, 160)))
    t = Texture(im)
    _ST["tex"][key] = (t, im.size[1] / float(max(1, im.size[0])))
    return _ST["tex"][key]


def _refresh():
    pr = _pr()
    if pr is None or getattr(pr, "ext", None) is None:
        return
    try:
        import grindline_ui075 as u5
    except Exception:
        return
    lots = (u5._ST or {}).get("lots") or {}
    spots = pr.ext.doc.get("standee_spots") or {}
    shown = 0
    for lid, e in lots.items():
        lot = pr.by_id.get(lid)
        if lot is None:
            continue
        sig = pr.ext.built.get(lid) if pr.owner.get(lid) is not None else None
        adds = tuple(pr.ext.lot_addons(lot)) if pr.owner.get(lid) is not None else ()
        st = (sig, adds)
        old = _ST["made"].get(lid)
        big = e["stand"] if _g("BOARD082") and e.get("stand") is not None else e["bld"]   # 0.8.2: the big build takes the place of the house
        lost = sig in ("villa", "bnb") and big.texture is not _ST["tex"].get(sig, (None,))[0]   # 0.7.5 redrew the lot
        if old is not None and old["state"] == st and not lost:
            shown += len(old["ents"])
            continue
        if old is not None:
            for ent in old["ents"]:
                try:
                    ent.enabled = False
                except Exception:
                    pass
        ents = []
        root = e["root"]
        if sig in ("villa", "bnb"):
            t, ar = _tex_for(sig, pr.ext.name(sig), "building")
            big.texture = t
            big.color = color.white
            if big is e["bld"]:
                e["bld"].scale = (0.86 / max(0.5, ar) if ar > 1 else 0.86, 0.86 * ar if ar <= 1 else 0.86)
                e["bld"].enabled = True
                e["block"].enabled = e["roof"].enabled = False
            else:
                h = min(1.62, 1.70 * ar)
                big.scale, big.y = (h / ar, h), h * 0.5
        for aid in adds:
            fam = str((pr.ext.add.get(aid) or {}).get("family") or "storefront")
            sx, sz = (spots.get(fam) or [0.0, -0.4])[:2]
            t, ar = _tex_for(aid, pr.ext.name(aid), fam)
            h = 0.34
            if _g("BOARD082"):                               # 0.8.2: a row on the front lawn, large enough to see what you built
                h = 0.52
                sx, sz = -0.30 + 0.42 * len(ents), -0.52
            ent = Entity(parent=root, model="quad", texture=t, color=color.white, unlit=True, billboard=True,
                         double_sided=True, scale=(h / max(0.3, ar), h), position=(float(sx) * 0.8, 0.07 + h * 0.5, float(sz) * 0.8))
            if _g("BOARD082"):
                ent.setDepthOffset(9)
            ents.append(ent)
        _ST["made"][lid] = {"state": st, "ents": ents}
        shown += len(ents)
    _ST["checks"]["addon_standees"] = shown


class _Driver(Entity):
    def update(self):
        _ST["frame"] += 1
        if _ST["frame"] % 15:
            return
        try:
            _refresh()
        except Exception as exc:
            _ST["checks"]["error"] = str(exc)


def checks():
    return dict(_ST["checks"])


def install(g):
    _G.clear()
    _G.update(g)
    try:
        _Driver()
    except Exception as exc:
        print(f"[grindline_ui0711] {exc}")
    g["UI0711_CHECKS"] = checks
    g["UI0711_REFRESH"] = _refresh
