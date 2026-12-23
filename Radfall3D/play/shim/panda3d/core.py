"""panda3d.core, as far as Radfall 3D's draw.py, view.py, scenes.py, film.py and sound.py ask for it. See websg.py."""
from array import array

import websg
from websg import Node as NodePath, Point2, Point3, Vec3 as LVector3     # noqa: F401

LPoint3 = LPoint3f = Point3
LPoint2 = LPoint2f = Point2
Vec3 = LVector3


class Filename:
    def __init__(self, p=''):
        self.p = str(p)

    @staticmethod
    def fromOsSpecific(p):
        return Filename(p)
    from_os_specific = fromOsSpecific

    def __str__(self):
        return self.p


class TransparencyAttrib:
    MNone, MAlpha, MDual = websg.NONE, websg.ALPHA, websg.DUAL
    M_none, M_alpha, M_dual = MNone, MAlpha, MDual


class CullFaceAttrib:
    MCullNone, MCullClockwise, MCullCounterClockwise = 0, 1, 2

    @staticmethod
    def make(mode=1):
        return ('cull', mode)


class SamplerState:
    FT_linear_mipmap_linear = FT_linear = FT_nearest = 'filter'
    WM_clamp, WM_repeat = 'clamp', 'repeat'


class TextureStage:
    @staticmethod
    def getDefault():
        return 'default'
    get_default = getDefault


class GeomVertexFormat:
    @staticmethod
    def getV3c4t2():
        return 'v3c4t2'


class Geom(object):
    UHStatic = UHDynamic = 0

    def __init__(self, data):
        self.data, self.tris = data, None

    def addPrimitive(self, t):
        self.tris = t


class GeomVertexData:
    def __init__(self, name, fmt, usage):
        self.vertex, self.color, self.texcoord = array('f'), array('f'), array('f')

    def setNumRows(self, n):
        pass


class GeomVertexWriter:
    def __init__(self, data, column):
        self.a = getattr(data, column)
        self.addData3 = self.addData4 = self.addData2 = self._add

    def _add(self, *v):
        self.a.extend(v)


class GeomTriangles:
    def __init__(self, usage):
        self.i = array('I')

    def addVertices(self, a, b, c):
        self.i.extend((a, b, c))


class GeomNode(NodePath):
    def __init__(self, name=''):
        websg.Node.__init__(self, name)

    def addGeom(self, g):
        d = g.data
        self.geom = websg.Geom(d.vertex, d.color, d.texcoord, g.tris.i)


_real_init = NodePath.__init__


def _np(what='', *a):
    """NodePath(a GeomNode) is that node; NodePath('name') is a new empty one."""
    return what if isinstance(what, websg.Node) else websg.Node(str(what))


class _NodePathMaker(type):
    def __call__(cls, what='', *a):
        return _np(what)

    def __instancecheck__(cls, x):
        return isinstance(x, websg.Node)


class NodePath(metaclass=_NodePathMaker):                    # noqa: F811
    pass


class CardMaker:
    def __init__(self, name=''):
        self.name, self.f = name, (-1.0, 1.0, -1.0, 1.0)

    def setFrame(self, l, r, b, t):
        self.f = (float(l), float(r), float(b), float(t))
    set_frame = setFrame

    def generate(self):
        l, r, b, t = self.f
        n = websg.Node(self.name)
        n.geom = websg.Geom(array('f', (l, b, 0, r, b, 0, r, t, 0, l, t, 0)), array('f', (1.0,) * 16), array('f', (0, 0, 1, 0, 1, 1, 0, 1)), array('I', (0, 1, 2, 0, 2, 3)))
        return n


class DynamicTextFont:
    def __init__(self, *a):
        pass

    def setTextureMargin(self, m):
        websg.GLYPH[0] = int(m)

    def setPixelsPerUnit(self, n):
        websg.GLYPH[1] = float(n)

    def __getattr__(self, name):
        return websg.unknown('DynamicTextFont', name)


class TextNode:
    ALeft, ARight, ACenter = 0, 1, 2
    A_left, A_right, A_center = 0, 1, 2

    def __init__(self, name=''):
        self.s, self.align, self.wrap, self.col = '', 0, 0.0, (1.0, 1.0, 1.0, 1.0)

    def setFont(self, f):
        pass

    def setText(self, s):
        self.s = str(s)

    def setTextColor(self, *c):
        self.col = tuple(c[0]) if len(c) == 1 else c

    def setAlign(self, a):
        self.align = a

    def setWordwrap(self, w):
        self.wrap = float(w)

    def _g(self):
        return websg.text_geom(self.s, self.align, self.wrap)

    def getNumRows(self):
        return self._g()[2]

    def getLineHeight(self):
        return websg.the_font().line

    def getWidth(self):
        return self._g()[1]

    def generate(self):
        n = websg.Node('text')
        n.geom = self._g()[0]
        n._tex = websg.the_font().tex
        n._col = tuple(float(v) for v in self.col)
        return n


class PandaSystem:
    @staticmethod
    def getVersionString():
        return 'web'


def loadPrcFileData(*a):
    pass
