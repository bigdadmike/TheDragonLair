"""draw.py - the few drawing tools the 3D view needs, on Ursina and the Panda3D under it: flat meshes with their shade baked
into the colours (no shaders and no shadow maps, so an office laptop runs it), cut-paper panels, and measured text."""
import math
import os

from panda3d.core import (CardMaker, DynamicTextFont, Filename, Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat, GeomVertexWriter, NodePath, SamplerState,
                          TextNode, TransparencyAttrib)
from PIL import Image
from ursina import Texture, camera, scene

from . import own
from .common import HERE

INK, PAPER, KRAFT, RUST, GOLD, GLOW = (.11, .085, .075, 1), (.95, .925, .865, 1), (.87, .80, .67, 1), (.66, .28, .16, 1), (.80, .62, .29, 1), (.45, .72, .28, 1)
GREY, FAINT, WHITE, BLUE, AMBER, RED = (.70, .67, .61, 1), (.33, .28, .25, 1), (1, 1, 1, 1), (.25, .48, .80, 1), (.88, .56, .14, 1), (.78, .20, .16, 1)
CREAM = (.97, .94, .87, 1)
_tex, _font = {}, [None]


KIT = ('m2_3d', 'm1_3d')                                    # the studio's own pictures, newest first
BASED = tuple('standee_' + k for k in ('bix', 'tally', 'salt_stalker', 'relayjack', 'brinehound', 'cablecoil', 'foldhound', 'drywalker', 'greyhusk', 'rattleback', 'wenna', 'hespa', 'peck', 'ashwolf'))      # stand-ins made from Prism's cards: the base is in the picture
CANON = ('standee_bix', 'face_bix', 'standee_tally', 'face_tally')      # Bix is a woken machine and Tally an uplifted hound: Crystal's (m2_3d), never the people in m1_3d


def _where(name):
    """(path, is it studio art). art/standees/<name>.png first, as Doc's standee notice has it; then the art kit; then a stand-in."""
    if name.startswith('standee_'):
        p = os.path.join(HERE, 'art', 'standees', name[8:] + '.png')
        if os.path.exists(p):
            return p, True
    for d in KIT[:1] if name in CANON else KIT:
        for ext in ('.png', '.jpg'):
            p = os.path.join(HERE, 'art', d, name + ext)
            if os.path.exists(p):
                return p, True
    for ext in ('.png', '.jpg'):
        p = os.path.join(HERE, 'art', 'standin', name + ext)
        if os.path.exists(p):
            return p, False
    return None, False


def find_art(name):
    """Prism's piece when it has landed, the stand-in until then, or None."""
    return _where(name)[0]


def pawn(name):
    """No picture at all: a plain pawn in a colour of its own, so the table still plays."""
    from PIL import ImageDraw
    if own.MARK in name:                                    # a hero the player built: their own look, as they chose it
        got = own.pixels(name)
        if got:
            return Image.frombytes('RGBA', got[:2], got[2])
    c = [(176, 92, 58), (92, 122, 128), (150, 128, 62), (112, 96, 128)][sum(map(ord, name)) % 4]
    im = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k, col in ((14, (246, 240, 226, 255)), (0, (28, 22, 20, 255)), (-10, c + (255,))):
        d.ellipse((256 - 70 - k, 90 - k, 256 + 70 + k, 230 + k), fill=col)
        d.polygon([(256 - 52 - k, 214 - k), (256 + 52 + k, 214 - k), (256 + 108 + k, 505), (256 - 108 - k, 505)], fill=col)
    return im


def painted(name):
    """True when the picture is from the art kit: those carry a base of their own."""
    return _where(name)[1] or name in BASED


def filled(im):
    """A hexagon that fills its picture, on ground of its own colour. A smaller one left a thick black rim round every tile of the Glow Fields and the
    Ash Crown: a tile is not see-through, so what is empty in the picture comes out black. (Looked at by hand, 0.4.3.)"""
    a = im.getchannel('A')
    box = a.point(lambda v: 255 if v > 200 else 0).getbbox()
    if not box:
        return im
    x0, y0, x1, y1 = box
    if y1 - y0 < im.height * .97:                            # as tall as the picture is what the tiles are cut for
        r, cx, cy = (y1 - y0) / 2, (x0 + x1) / 2, (y0 + y1) / 2
        im = im.crop((round(cx - r), round(cy - r), round(cx + r), round(cy + r))).resize(im.size, Image.LANCZOS)
    raw = im.resize((32, 32), Image.BOX).tobytes()
    solid = [p for p in zip(raw[0::4], raw[1::4], raw[2::4], raw[3::4]) if p[3] > 250]
    if not solid:
        return im
    ground = Image.new('RGBA', im.size, tuple(sum(p[i] for p in solid) // len(solid) for i in range(3)) + (255,))
    ground.alpha_composite(im)
    return ground


def endless(im, part=.22):
    """A sky that slides for ever: its far edge is faded into its near one, both ways. The dust had a straight edge standing in the air. (Hand play, 0.4.3.)"""
    from PIL import ImageChops
    b, bands = int(im.width * part), im.convert('RGBa').split()      # with the see-through already counted in, so that clear never fades through black
    for turn in (False, True):
        out = []
        for c in bands:
            c = c.transpose(Image.Transpose.ROTATE_90) if turn else c
            w, h = c.size
            ramp = Image.linear_gradient('L').rotate(90).resize((b, h))      # dark at the left: there the far edge shows
            near, far = c.crop((0, 0, b, h)), c.crop((w - b, 0, w, h))
            n = c.crop((0, 0, w - b, h))
            n.paste(ImageChops.add(ImageChops.multiply(near, ramp), ImageChops.multiply(far, ImageChops.invert(ramp))), (0, 0))
            out.append(n.transpose(Image.Transpose.ROTATE_270) if turn else n)
        bands = out
    return Image.merge('RGBa', bands).convert('RGBA').resize(im.size, Image.LANCZOS)


def tex(name):
    if name not in _tex:
        p = find_art(name)
        try:
            im = Image.open(p).convert('RGBA') if p else pawn(name)
        except OSError:                                      # a half-copied picture is no reason to stop the game
            im = pawn(name)
        if name.startswith('hex'):
            im = filled(im)
        if name.startswith('weather'):
            im = endless(im)
        if max(im.size) > 1024:
            im.thumbnail((1024, 1024), Image.LANCZOS)
        t = Texture(im)._texture
        t.setMinfilter(SamplerState.FT_linear_mipmap_linear)
        t.setMagfilter(SamplerState.FT_linear)
        t.setAnisotropicDegree(4)
        if name.startswith(('standee', 'face', 'badge', 'die', 'ring', 'shadow', 'logo', 'sky', 'mote', 'icon', 'hex', 'load', 'film')):
            t.setWrapU(SamplerState.WM_clamp)
            t.setWrapV(SamplerState.WM_clamp)
        _tex[name] = t
    return _tex[name]


PPU, MARGIN = 56, 10                                          # small letters are drawn from the shrunk pages: with a neighbour two dots away they had a hairline beside them
SHIFT = (MARGIN - 2) / PPU                                    # Panda sets a letter down by its margin, right and lower: this puts it back where it was with 2


def font():
    if _font[0] is None:
        f = DynamicTextFont(Filename.fromOsSpecific(os.path.join(HERE, 'fonts', 'OpenSans-Regular.ttf')))      # the game's own copy (Oracle's done-list, line 29)
        f.clear()
        f.setFg((.996, .996, .996, 1))                       # not pure white: an alpha-only glyph page comes out black under GL 3.2
        f.setBg((.996, .996, .996, 0))
        f.setPageSize(1024, 1024)
        f.setPixelsPerUnit(PPU)
        f.setTextureMargin(MARGIN)
        f.setMinfilter(SamplerState.FT_linear_mipmap_linear)
        _font[0] = f
    return _font[0]


# ---------------------------------------------------------------- meshes
class Soup:
    """A pile of coloured, textured triangles that becomes one node."""
    def __init__(self):
        self.v, self.t = [], []

    def quad(self, a, b, c, d, col=WHITE, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        """Corners in order; col is one colour or four."""
        n = len(self.v)
        cols = col if isinstance(col[0], tuple) else (col,) * 4
        self.v += list(zip((a, b, c, d), cols, uv))
        self.t += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
        return self

    def fan(self, mid, rim, col=WHITE, uvs=None):
        n = len(self.v)
        self.v.append((mid, col, (.5, .5)))
        for i, p in enumerate(rim):
            self.v.append((p, col, uvs[i] if uvs else (.5, .5)))
        k = len(rim)
        self.t += [(n, n + 1 + i, n + 1 + (i + 1) % k) for i in range(k)]
        return self

    def box(self, x0, y0, z0, x1, y1, z1, col, top=None, uvtop=None):
        """Shade by side: top full, front .8, left .62, right .7, back .55."""
        def s(f):
            return (col[0] * f, col[1] * f, col[2] * f, col[3])
        self.quad((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), top or col)
        self.quad((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (s(.55), s(.55), s(.82), s(.82)))
        self.quad((x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (s(.4), s(.4), s(.55), s(.55)))
        self.quad((x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (s(.42), s(.42), s(.64), s(.64)))
        self.quad((x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0), (s(.48), s(.48), s(.72), s(.72)))
        return self

    def drum(self, x, y, z, r, h, col, n=20, top=None, r2=None):
        """An upright cylinder, or a cone frustum."""
        r2 = r if r2 is None else r2
        a = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n):
            p, q = a[i], a[(i + 1) % n]
            f = .62 + .2 * -p[1] + .08 * p[0]
            c = (col[0] * f, col[1] * f, col[2] * f, col[3])
            self.quad((x + p[0] * r, y, z + p[1] * r), (x + q[0] * r, y, z + q[1] * r), (x + q[0] * r2, y + h, z + q[1] * r2), (x + p[0] * r2, y + h, z + p[1] * r2), c)
        self.fan((x, y + h, z), [(x + p[0] * r2, y + h, z + p[1] * r2) for p in a], top or col)
        return self

    def node(self, parent, texture=None, name='soup', clear=False):
        fmt = GeomVertexFormat.getV3c4t2()
        data = GeomVertexData(name, fmt, Geom.UHStatic)
        data.setNumRows(len(self.v))
        v, c, t = GeomVertexWriter(data, 'vertex'), GeomVertexWriter(data, 'color'), GeomVertexWriter(data, 'texcoord')
        for p, col, uv in self.v:
            v.addData3(*p)
            c.addData4(*col)
            t.addData2(*uv)
        tris = GeomTriangles(Geom.UHStatic)
        for q in self.t:
            tris.addVertices(*q)
        g = Geom(data)
        g.addPrimitive(tris)
        gn = GeomNode(name)
        gn.addGeom(g)
        np = NodePath(gn)
        np.reparentTo(parent)
        np.setTwoSided(True)
        if texture:
            np.setTexture(tex(texture), 1)
        if clear:
            np.setTransparency(TransparencyAttrib.MAlpha)
            np.setDepthWrite(False)
        return np


def card(parent, name, w, h, origin=(.5, 0), dual=True):
    """A flat picture standing up, facing the reader."""
    s = Soup()
    x0, y0 = -w * origin[0], -h * origin[1]
    s.quad((x0, y0, 0), (x0 + w, y0, 0), (x0 + w, y0 + h, 0), (x0, y0 + h, 0))
    n = s.node(parent, name, name)
    n.setTransparency(TransparencyAttrib.MDual if dual else TransparencyAttrib.MAlpha)
    return n


def flat(parent, name, x, y, z, w, col=WHITE, spin=0):
    """A flat picture lying on the board."""
    s = Soup()
    k, a, b = w / 2, math.cos(math.radians(spin)), math.sin(math.radians(spin))
    pts = [(x + px * a - pz * b, y, z + px * b + pz * a) for px, pz in ((-k, -k), (k, -k), (k, k), (-k, k))]
    s.quad(*pts, col=col)
    return s.node(parent, name, name, clear=True)


# ---------------------------------------------------------------- the paper on the glass
def _round(x, y, w, h, r, steps=5):
    pts = []
    for cx, cy, a0 in ((x + w - r, y - r, 0), (x + r, y - r, 90), (x + r, y - h + r, 180), (x + w - r, y - h + r, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r, 0))
    return pts


def paper(parent, x, y, w, h, fill=PAPER, edge=INK, line=.0028, r=.012, shadow=.006):
    """A cut card, top left at x, y (y goes up)."""
    s = Soup()
    r = min(r, w / 2 - .0001, h / 2 - .0001)
    mid = (x + w / 2, y - h / 2, 0)
    if shadow:
        s.fan((mid[0] + shadow * .7, mid[1] - shadow, 0), _round(x + shadow * .7, y - shadow, w, h, r), (0, 0, 0, .34))
    if edge:
        s.fan(mid, _round(x, y, w, h, r), edge)
    k = line if edge else 0
    s.fan(mid, _round(x + k, y - k, w - 2 * k, h - 2 * k, max(.0005, r - k)), fill)
    n = s.node(parent, None, 'paper')
    n.setTransparency(TransparencyAttrib.MAlpha)
    return n


def picture(parent, name, x, y, w, h, col=WHITE):
    cm = CardMaker(name)
    cm.setFrame(x, x + w, y - h, y)
    n = parent.attachNewNode(cm.generate())
    n.setTexture(tex(name), 1)
    n.setTransparency(TransparencyAttrib.MAlpha)
    n.setColor(*col)
    n.setTwoSided(True)
    return n


class Words:
    """Text that knows its own size. x, y is the top of the first line; align l, c or r."""
    def __init__(self, parent, s, x, y, size=.024, col=INK, wrap=None, align='l', bold=False):
        t = TextNode('t')
        t.setFont(font())
        t.setText(str(s))
        t.setTextColor(*col)
        t.setAlign({'l': TextNode.ALeft, 'c': TextNode.ACenter, 'r': TextNode.ARight}[align])
        if wrap:
            t.setWordwrap(max(1.0, wrap / size))
        self.lines = t.getNumRows()
        self.h = t.getLineHeight() * size * self.lines
        self.w = t.getWidth() * size
        self.np = parent.attachNewNode('words')
        for i in range(2 if bold else 1):
            n = self.np.attachNewNode(t.generate())
            n.setPos(i * .045, 0, 0)
            n.setColor(*col)
        self.np.setPos(x - SHIFT * size, y - size * (.98 - SHIFT), 0)
        self.np.setScale(size)
        self.np.setTransparency(TransparencyAttrib.MAlpha)


def measure(s, size, wrap=None):
    t = TextNode('m')
    t.setFont(font())
    if wrap:
        t.setWordwrap(max(1.0, wrap / size))
    t.setText(str(s))
    return t.getWidth() * size, t.getLineHeight() * size * t.getNumRows()


def layer(name, sort):
    n = camera.ui.attachNewNode(name)
    n.setDepthTest(False)
    n.setDepthWrite(False)
    n.setBin('fixed', sort)
    n.setTwoSided(True)
    return n


def world(name):
    return scene.attachNewNode(name)
