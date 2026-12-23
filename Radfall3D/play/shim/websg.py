"""websg.py - the browser's stand-in for the small part of Panda3D and Ursina that Radfall 3D's own view files use.

It keeps the scene graph in Python (left-handed, y up, z forward, as Ursina sets Panda) and hands a page nothing but
finished things to draw: meshes, a matrix for each, a colour, an order. The game's view.py, scenes.py, film.py and
draw.py run on top of it unchanged. No rule and no game text is in here.  (Webz, GEM-719)"""
import json
import math
import os
from array import array

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- vectors
class Vec3(tuple):
    def __new__(cls, *a):
        if len(a) == 1 and not isinstance(a[0], (int, float)):
            a = tuple(a[0])
        if len(a) == 0:
            a = (0.0, 0.0, 0.0)
        if len(a) == 2:
            a = (a[0], a[1], 0.0)
        return tuple.__new__(cls, (float(a[0]), float(a[1]), float(a[2])))

    x = property(lambda s: s[0])
    y = property(lambda s: s[1])
    z = property(lambda s: s[2])

    def __add__(s, o):
        return Vec3(s[0] + o[0], s[1] + o[1], s[2] + o[2])
    __radd__ = __add__

    def __sub__(s, o):
        return Vec3(s[0] - o[0], s[1] - o[1], s[2] - o[2])

    def __rsub__(s, o):
        return Vec3(o[0] - s[0], o[1] - s[1], o[2] - s[2])

    def __mul__(s, k):
        if isinstance(k, (int, float)):
            return Vec3(s[0] * k, s[1] * k, s[2] * k)
        return Vec3(s[0] * k[0], s[1] * k[1], s[2] * k[2])
    __rmul__ = __mul__

    def __truediv__(s, k):
        return Vec3(s[0] / k, s[1] / k, s[2] / k)

    def __neg__(s):
        return Vec3(-s[0], -s[1], -s[2])

    def length(s):
        return math.sqrt(s[0] * s[0] + s[1] * s[1] + s[2] * s[2])

    def normalized(s):
        k = s.length() or 1.0
        return Vec3(s[0] / k, s[1] / k, s[2] / k)

    def dot(s, o):
        return s[0] * o[0] + s[1] * o[1] + s[2] * o[2]

    def cross(s, o):
        return Vec3(s[1] * o[2] - s[2] * o[1], s[2] * o[0] - s[0] * o[2], s[0] * o[1] - s[1] * o[0])

    getX = lambda s: s[0]
    getY = lambda s: s[1]
    getZ = lambda s: s[2]


class Point3(list):
    """A point the lens may write into, as Panda's is."""
    def __init__(self, *a):
        if len(a) == 1 and not isinstance(a[0], (int, float)):
            a = tuple(a[0])
        list.__init__(self, [float(v) for v in a] if a else [0.0, 0.0, 0.0])

    def set(self, *a):
        self[:] = [float(v) for v in a]


class Point2(list):
    def __init__(self, *a):
        list.__init__(self, [float(v) for v in a] if a else [0.0, 0.0])

    def set(self, *a):
        self[:] = [float(v) for v in a]


# ---------------------------------------------------------------- matrices: 16 numbers, row vectors (p' = p * M), as Panda
I4 = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)


def mul(a, b):
    return (a[0] * b[0] + a[1] * b[4] + a[2] * b[8], a[0] * b[1] + a[1] * b[5] + a[2] * b[9], a[0] * b[2] + a[1] * b[6] + a[2] * b[10], 0.0,
            a[4] * b[0] + a[5] * b[4] + a[6] * b[8], a[4] * b[1] + a[5] * b[5] + a[6] * b[9], a[4] * b[2] + a[5] * b[6] + a[6] * b[10], 0.0,
            a[8] * b[0] + a[9] * b[4] + a[10] * b[8], a[8] * b[1] + a[9] * b[5] + a[10] * b[9], a[8] * b[2] + a[9] * b[6] + a[10] * b[10], 0.0,
            a[12] * b[0] + a[13] * b[4] + a[14] * b[8] + b[12], a[12] * b[1] + a[13] * b[5] + a[14] * b[9] + b[13], a[12] * b[2] + a[13] * b[6] + a[14] * b[10] + b[14], 1.0)


def compose(pos, hpr, scale):
    """scale, then roll, pitch, heading, then the move: Panda's own order under y-up-left."""
    h, p, r = math.radians(hpr[0]), math.radians(hpr[1]), math.radians(hpr[2])
    m = (scale[0], 0.0, 0.0, 0.0, 0.0, scale[1], 0.0, 0.0, 0.0, 0.0, scale[2], 0.0, 0.0, 0.0, 0.0, 1.0)
    if r:
        c, s = math.cos(r), math.sin(r)
        m = mul(m, (c, -s, 0.0, 0.0, s, c, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0))
    if p:
        c, s = math.cos(p), math.sin(p)
        m = mul(m, (1.0, 0.0, 0.0, 0.0, 0.0, c, -s, 0.0, 0.0, s, c, 0.0, 0.0, 0.0, 0.0, 1.0))
    if h:
        c, s = math.cos(h), math.sin(h)
        m = mul(m, (c, 0.0, s, 0.0, 0.0, 1.0, 0.0, 0.0, -s, 0.0, c, 0.0, 0.0, 0.0, 0.0, 1.0))
    return m[:12] + (m[12] + pos[0], m[13] + pos[1], m[14] + pos[2], 1.0)


def xform(m, p):
    return (p[0] * m[0] + p[1] * m[4] + p[2] * m[8] + m[12], p[0] * m[1] + p[1] * m[5] + p[2] * m[9] + m[13], p[0] * m[2] + p[1] * m[6] + p[2] * m[10] + m[14])


def invert(m):
    """The inverse of a move-turn-scale matrix."""
    a, b, c, d, e, f, g, h, i = m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g) or 1e-12
    r = ((e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det, (f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det, (d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det)
    t = (-(m[12] * r[0] + m[13] * r[3] + m[14] * r[6]), -(m[12] * r[1] + m[13] * r[4] + m[14] * r[7]), -(m[12] * r[2] + m[13] * r[5] + m[14] * r[8]))
    return (r[0], r[1], r[2], 0.0, r[3], r[4], r[5], 0.0, r[6], r[7], r[8], 0.0, t[0], t[1], t[2], 1.0)


# ---------------------------------------------------------------- what is handed to the page
class Out:
    """The list of things for the page to do. A page (or a test) takes them with take()."""
    def __init__(self):
        self.ops, self.next, self.dirty, self.stamp, self.order_dirty = [], 1, [], 0, True
        self.missing = {}

    def take(self):
        o, self.ops = self.ops, []
        return o


OUT = Out()
NONE, ALPHA, DUAL = 0, 1, 2

# Calls the game makes that are meant to do nothing here, each for a reason. Anything else that the stand-in does not know is
# counted in OUT.missing, and the tests fail on it: a new call in the PC view must never be quietly dropped (Oracle, 12-22).
QUIET = {
    'Node': (),
    'Tex': ('setMinfilter', 'setMagfilter', 'setAnisotropicDegree'),      # the page filters every picture the same way
    'Font': (),
    'Lens': (),
    'DynamicTextFont': ('clear', 'setFg', 'setBg', 'setPageSize', 'setMinfilter'),   # the font sheet is made at build time
}


def unknown(kind, name):
    """What a call the stand-in has no answer for gets: nothing, and a mark against it unless it is on the list above."""
    if name.startswith('__'):
        raise AttributeError(name)
    if name not in QUIET[kind]:
        k = kind + '.' + name
        OUT.missing[k] = OUT.missing.get(k, 0) + 1
    return lambda *a, **k: None


class Geom:
    """Finished triangles: positions, colours, picture places, and which corners make each one."""
    def __init__(self, pos, col, uv, idx):
        self.pos, self.col, self.uv, self.idx = pos, col, uv, idx


class Node:
    """A NodePath, as far as the game uses one."""
    def __init__(self, name='', geom=None):
        self.name, self.parent, self.kids = name, None, []
        self._pos, self._hpr, self._scale = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
        self._cs, self._col, self._hid = None, None, False
        self._tex, self._texxf, self._tr, self._dt, self._dw, self._bin, self._cull = None, None, None, None, None, None, None
        self.geom, self.gid, self._sent = geom, 0, None
        self._dirty, self._gone, self.world, self._stamp = False, False, I4, -1
        self._loc, self._inv = None, (None, None)             # kept until it is moved: the view asks where things are thousands of times a picture
        self.region = None                                    # set on a root: '3d' or 'ui'

    # ---- the tree
    def _touch(self):
        if not self._dirty and not self._gone:
            self._dirty = True
            OUT.dirty.append(self)

    def attachNewNode(self, what):
        n = what if isinstance(what, Node) else Node(str(what))
        if n.parent:
            n.parent.kids.remove(n)
        n.parent = self
        self.kids.append(n)
        OUT.order_dirty = True
        n._touch()
        return n
    attach_new_node = attachNewNode

    def reparentTo(self, parent):
        parent.attachNewNode(self)
    reparent_to = reparentTo

    def removeNode(self):
        if self._gone:
            return
        if self.parent:
            self.parent.kids.remove(self)
            self.parent = None
        stack = [self]
        while stack:
            n = stack.pop()
            n._gone = True
            if n.gid:
                OUT.ops.append(['del', n.gid])
                n.gid = 0
            stack += n.kids
        OUT.order_dirty = True
    remove_node = removeNode

    def getChildren(self):
        return list(self.kids)
    get_children = getChildren

    def isEmpty(self):
        return self._gone

    def node(self):
        return self

    # ---- where it is
    def setPos(self, *a):
        self._pos = tuple(float(v) for v in (a[0] if len(a) == 1 else a))
        self._loc = None
        self._touch()
    set_pos = setPos

    def getPos(self, *a):
        return Vec3(self._pos)
    get_pos = getPos

    def setX(self, v):
        self.setPos(v, self._pos[1], self._pos[2])

    def setY(self, v):
        self.setPos(self._pos[0], v, self._pos[2])

    def setZ(self, v):
        self.setPos(self._pos[0], self._pos[1], v)

    def getX(self):
        return self._pos[0]

    def getY(self):
        return self._pos[1]

    def getZ(self):
        return self._pos[2]

    def setHpr(self, *a):
        self._hpr = tuple(float(v) for v in (a[0] if len(a) == 1 else a))
        self._loc = None
        self._touch()
    set_hpr = setHpr

    def getHpr(self):
        return Vec3(self._hpr)

    def setH(self, v):
        self.setHpr(v, self._hpr[1], self._hpr[2])

    def setP(self, v):
        self.setHpr(self._hpr[0], v, self._hpr[2])

    def setR(self, v):
        self.setHpr(self._hpr[0], self._hpr[1], v)

    def setScale(self, *a):
        a = a[0] if len(a) == 1 else a
        self._scale = (float(a),) * 3 if isinstance(a, (int, float)) else tuple(float(v) for v in a)
        self._loc = None
        self._touch()
    set_scale = setScale

    def getScale(self):
        return Vec3(self._scale)

    def local(self):
        m = self._loc
        if m is None:
            m = self._loc = compose(self._pos, self._hpr, self._scale)
        return m

    def net(self):
        """This node's matrix to the top of its tree, worked out now."""
        m, n = self.local(), self.parent
        while n:
            m = mul(m, n.local())
            n = n.parent
        return m

    def getRelativePoint(self, other, p):
        """A point given in other's space, in this node's."""
        w = xform(other.net(), p)
        n = self.net()
        if self._inv[0] != n:
            self._inv = (n, invert(n))
        return Point3(*xform(self._inv[1], w))
    get_relative_point = getRelativePoint

    # ---- how it looks
    def setColorScale(self, *a):
        a = a[0] if len(a) == 1 else a
        self._cs = (float(a[0]), float(a[1]), float(a[2]), float(a[3]) if len(a) > 3 else 1.0)
        self._touch()
    set_color_scale = setColorScale

    def setAlphaScale(self, v):
        c = self._cs or (1.0, 1.0, 1.0, 1.0)
        self._cs = (c[0], c[1], c[2], float(v))
        self._touch()

    def setColor(self, *a):
        a = a[0] if len(a) == 1 else a
        self._col = (float(a[0]), float(a[1]), float(a[2]), float(a[3]) if len(a) > 3 else 1.0)
        self._touch()
    set_color = setColor

    def show(self):
        if self._hid:
            self._hid = False
            self._touch()

    def hide(self):
        if not self._hid:
            self._hid = True
            self._touch()

    def isHidden(self):
        return self._hid

    def setTexture(self, t, *a):
        self._tex = t
        self._touch()
    set_texture = setTexture

    def setTexOffset(self, stage, u, v=None):
        if v is None:
            u, v = u
        x = self._texxf or (0.0, 0.0, 1.0, 1.0)
        self._texxf = (float(u), float(v), x[2], x[3])
        self._touch()

    def setTexScale(self, stage, u, v=None):
        if v is None:
            v = u
        x = self._texxf or (0.0, 0.0, 1.0, 1.0)
        self._texxf = (x[0], x[1], float(u), float(v))
        self._touch()

    def setTransparency(self, mode, *a):
        self._tr = int(mode)
        self._touch()
    set_transparency = setTransparency

    def setDepthTest(self, on, *a):
        self._dt = bool(on)
        self._touch()
    set_depth_test = setDepthTest

    def setDepthWrite(self, on, *a):
        self._dw = bool(on)
        self._touch()
    set_depth_write = setDepthWrite

    def setBin(self, name, sort, *a):
        self._bin = int(sort)
        self._touch()
    set_bin = setBin

    def setTwoSided(self, on, *a):
        pass                                                 # every face is drawn from both sides here

    def setAttrib(self, attrib, *a):
        if isinstance(attrib, tuple) and attrib[0] == 'cull':
            self._cull = attrib[1]
            self._touch()

    def clearFog(self):
        pass

    def __getattr__(self, name):
        return unknown('Node', name)


def _state(n, par):
    """What a node hands down: matrix, colour, hidden, and the drawing switches."""
    w = mul(n.local(), par[0]) if (n._pos != (0.0, 0.0, 0.0) or n._hpr != (0.0, 0.0, 0.0) or n._scale != (1.0, 1.0, 1.0)) else par[0]
    cs = par[1]
    if n._cs:
        c = n._cs
        cs = (cs[0] * c[0], cs[1] * c[1], cs[2] * c[2], cs[3] * c[3])
    return (w, cs, par[2] or n._hid, n._col or par[3], n._tex or par[4], par[5] if n._tr is None else n._tr, par[6] if n._dt is None else n._dt,
            par[7] if n._dw is None else n._dw, par[8] if n._bin is None else n._bin, n._cull or par[9], n.region or par[10], n._texxf or par[11])


TOP = (I4, (1.0, 1.0, 1.0, 1.0), False, None, None, NONE, True, True, None, None, '3d', None)


def _above(n):
    chain, p = [], n.parent
    while p:
        chain.append(p)
        p = p.parent
    st = TOP
    for a in reversed(chain):
        st = _state(a, st)
    return st, (chain[-1] if chain else n)


ROOTS = []


def flush():
    """Work out everything that changed since the last picture and put it on the list."""
    out = OUT
    out.stamp += 1
    dirty, out.dirty = out.dirty, []
    for d in dirty:
        d._dirty = False
        if d._gone or d._stamp == out.stamp:
            continue
        st, top = _above(d)
        if top not in ROOTS:
            continue                                         # not on a tree that is shown
        stack = [(d, st)]
        while stack:
            n, par = stack.pop()
            n._stamp = out.stamp
            n._dirty = False
            s = _state(n, par)
            n.world = s[0]
            if n.geom is not None:
                if not n.gid:
                    n.gid = out.next
                    out.next += 1
                    g = n.geom
                    out.ops.append(['geom', n.gid, g.pos, g.col, g.uv, g.idx])
                    n._sent = [None] * 6
                    out.order_dirty = True
                k = n._sent
                if k[0] != s[0]:
                    k[0] = s[0]
                    out.ops.append(['mat', n.gid, s[0]])
                look = (s[1], s[3])
                if k[1] != look:
                    k[1] = look
                    out.ops.append(['tint', n.gid, s[1], s[3]])
                if k[2] != s[2]:
                    k[2] = s[2]
                    out.ops.append(['vis', n.gid, 0 if s[2] else 1])
                t = s[4]
                mat = (t.key if t is not None else '', s[5], s[6], s[7], s[9], s[10], t.clamp if t is not None else False)
                if k[3] != mat:
                    k[3] = mat
                    out.ops.append(['look', n.gid, mat])
                if k[4] != s[11]:
                    k[4] = s[11]
                    out.ops.append(['texxf', n.gid, s[11] or (0.0, 0.0, 1.0, 1.0)])
                n._bin_now = s[8]
            for c in n.kids:
                stack.append((c, s))
    if out.order_dirty:
        out.order_dirty = False
        k, ords = 0, []
        for r in ROOTS:
            stack = [(r, None)]
            while stack:
                n, b = stack.pop()
                b = n._bin if n._bin is not None else b
                if n.gid:
                    k += 1
                    o = (b or 0) * 100000 + k
                    if n._sent[5] != o:
                        n._sent[5] = o
                        ords.append(n.gid)
                        ords.append(o)
                for c in reversed(n.kids):
                    stack.append((c, b))
        if ords:
            out.ops.append(['order', ords])
    return out


# ---------------------------------------------------------------- pictures
ART = {}                                                     # path beside the game -> (wide, high), filled by the page or the test


class Tex:
    """A picture by name. The page fetches it; here it is only a name and a size."""
    def __init__(self, key, size, ops=None):
        self.key, self.size, self.ops, self.clamp = key, size, ops, False
        if ops is not None:
            OUT.ops.append(['paint', key, size, ops])

    def setWrapU(self, m):
        self.clamp = self.clamp or m == 'clamp'

    def setWrapV(self, m):
        self.clamp = self.clamp or m == 'clamp'

    def getXSize(self):
        return self.size[0]

    def getYSize(self):
        return self.size[1]

    def getOrigFileXSize(self):
        return 0

    def getOrigFileYSize(self):
        return 0

    def __getattr__(self, name):
        return unknown('Tex', name)


# ---------------------------------------------------------------- letters
class Font:
    """Open Sans by its own measures: every width is the one the PC's text library gives."""
    def __init__(self):
        with open(os.path.join(HERE, 'font.json'), encoding='utf-8') as h:
            f = json.load(h)
        self.line, self.space, self.g = f['line'], f['space'], f['glyphs']
        self.tex = Tex('@font', (f['page'], f['page']))
        self.tex.clamp = True

    def adv(self, ch):
        g = self.g.get(ch)
        return g[0] if g else (self.space if ch.isspace() else self.g['?'][0])

    def __getattr__(self, name):
        return unknown('Font', name)


_FONT = [None]


def the_font():
    if _FONT[0] is None:
        _FONT[0] = Font()
    return _FONT[0]


def wrap_text(f, s, wide):
    """Panda's word wrap: fill a line with whole words; a word too long for a line is cut; the spaces at a break are dropped."""
    out = []
    for para in s.split('\n'):
        if not wide:
            out.append(para.rstrip() or para)
            continue
        p, n, first = 0, len(para), True
        while True:
            if not first:
                while p < n and para[p].isspace():           # the spaces a wrapped line would start with are dropped
                    p += 1
            first = False
            q, w, last_space, broke = p, 0.0, -1, False
            while q < n:
                ch = para[q]
                a = f.adv(ch)
                if ch.isspace():
                    last_space = q
                elif w + a > wide and q > p:
                    broke = True
                    break
                w += a
                q += 1
            if not broke:
                out.append(para[p:q].rstrip() or para[p:q])
                break
            if last_space >= p:
                out.append(para[p:last_space].rstrip())
                p = last_space + 1
            else:
                out.append(para[p:q])
                p = q
    return out or ['']


def line_width(f, s):
    return sum(f.adv(c) for c in s)


_TEXT = {}
GLYPH = [2, 56]                                              # the font's texture margin and its dots a unit, as the game last set them


def text_geom(s, align, wide):
    """One mesh for a piece of text, cut from the font sheet. Kept, because the same words are asked for again and again."""
    # Panda draws every letter its texture margin to the right of and below where it belongs (measured against the real library: the quad
    # starts at the ink and is two margins larger). The PC game allows for that in its own numbers, so the stand-in must do the same.
    off = GLYPH[0] / GLYPH[1]
    key = (s, align, wide, off)
    g = _TEXT.get(key)
    if g is not None:
        return g
    f = the_font()
    lines = wrap_text(f, s, wide)
    pos, uv, idx, n = array('f'), array('f'), array('I'), 0
    maxw = 0.0
    for i, ln in enumerate(lines):
        w = line_width(f, ln)
        maxw = max(maxw, w)
        x = (0.0 if align == 0 else (-w / 2 if align == 2 else -w)) + off
        y = -f.line * i - off
        for ch in ln:
            g = f.g.get(ch)
            if g is None:
                x += f.adv(ch)
                continue
            if len(g) > 1:
                x0, y0, x1, y1 = x + g[1], y + g[2], x + g[3], y + g[4]
                pos.extend((x0, y0, 0.0, x1, y0, 0.0, x1, y1, 0.0, x0, y1, 0.0))
                uv.extend((g[5], g[6], g[7], g[6], g[7], g[8], g[5], g[8]))
                idx.extend((n, n + 1, n + 2, n, n + 2, n + 3))
                n += 4
            x += g[0]
    col = array('f', [1.0]) * (n * 4)
    out = (Geom(pos, col, uv, idx), maxw, len(lines))
    if len(_TEXT) > 4000:
        _TEXT.clear()
    _TEXT[key] = out
    return out


# ---------------------------------------------------------------- the lens
class Lens:
    """A view of 60 across, near .1, far 10000, looking along +z; film one unit wide."""
    def __init__(self):
        self.fov, self.aspect, self.near, self.far, self.off = 60.0, 16 / 9, .1, 10000.0, (0.0, 0.0)

    def setFov(self, v, *a):
        self.fov = float(v)
    set_fov = setFov

    def getFov(self):
        return (self.fov, self.getVfov())

    def getVfov(self):
        return math.degrees(2 * math.atan(math.tan(math.radians(self.fov) / 2) / self.aspect))

    def getFilmSize(self):
        return (1.0, 1.0 / self.aspect)

    def setFilmOffset(self, x, y=0.0):
        self.off = (float(x), float(y))

    def _k(self):
        fx = 1.0 / math.tan(math.radians(self.fov) / 2)
        return fx, fx * self.aspect

    def mat(self):
        fx, fy = self._k()
        n, f = self.near, self.far
        return (fx, 0.0, 0.0, 0.0, 0.0, fy, 0.0, 0.0, -2 * self.off[0], -2 * self.off[1] * self.aspect, (f + n) / (f - n), 1.0, 0.0, 0.0, -2 * f * n / (f - n), 0.0)

    def project(self, p, out):
        if p[2] <= 0:
            return False
        fx, fy = self._k()
        out.set((p[0] * fx - 2 * self.off[0] * p[2]) / p[2], (p[1] * fy - 2 * self.off[1] * self.aspect * p[2]) / p[2])
        return -1 <= out[0] <= 1 and -1 <= out[1] <= 1

    def extrude(self, p2, near, far):
        fx, fy = self._k()
        dx, dy = (p2[0] + 2 * self.off[0]) / fx, (p2[1] + 2 * self.off[1] * self.aspect) / fy
        near.set(dx * self.near, dy * self.near, self.near)
        far.set(dx * self.far, dy * self.far, self.far)
        return True

    def __getattr__(self, name):
        return unknown('Lens', name)


GAME = [None]                                                # the folder the game's own files are in


def rel(path):
    """A file's name as the page knows it: its path from the game folder, with forward slashes."""
    p = str(path).replace('\\', '/')
    g = (GAME[0] or '').replace('\\', '/').rstrip('/') + '/'
    if g != '/' and p.startswith(g):
        return p[len(g):]
    for top in ('/art/', '/sound/'):
        if top in p:
            return p[p.rindex(top) + 1:]
    return p


try:
    with open(os.path.join(HERE, 'art.json'), encoding='utf-8') as _h:
        ART.update({k: tuple(v) for k, v in json.load(_h).items()})
except OSError:
    pass
