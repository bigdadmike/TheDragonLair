"""ursina, as far as Radfall 3D asks for it: one entity that is told the time and the keys, a camera, a window, a mouse. See websg.py."""
import os

import websg
from websg import Vec3                                       # noqa: F401

__file__ = os.path.join(websg.HERE, 'ursina', '__init__.py')


class _Time:
    dt = dt_unscaled = 1 / 60


time = _Time()


class _Window:
    aspect_ratio = 16 / 9
    size = (1280, 720)
    _color = (.13, .10, .09, 1)
    _full = False
    want_full = None                                         # the page reads this and clears it

    @property
    def color(self):
        return self._color

    @color.setter
    def color(self, c):
        c = tuple(float(v) for v in c)
        if c != self._color:
            self._color = c
            websg.OUT.ops.append(['sky', c])

    @property
    def fullscreen(self):
        return self._full

    @fullscreen.setter
    def fullscreen(self, v):
        self._full = bool(v)
        self.want_full = 1 if v else 0


window = _Window()


class _Mouse:
    x = y = 0.0


mouse = _Mouse()


class _App:
    quit_asked = False

    def quit(self):
        self.quit_asked = True
        websg.OUT.ops.append(['quit'])


application = _App()


class _Held(dict):
    """Ursina's held_keys: 1 while a key is down, 0 otherwise, and 0 for a key never seen. webmain.key keeps it."""
    def __missing__(self, k):
        return 0


held_keys = _Held()
scene = websg.Node('scene')
scene.region = '3d'


class _Camera:
    """The eye. position and rotation (pitch, yaw, roll) as Ursina has them; ui is the glass in front of everything."""
    def __init__(self):
        self.node = websg.Node('camera')
        self.ui = websg.Node('ui')
        self.ui.region = 'ui'
        self.lens = self.perspective_lens = websg.Lens()
        self._pos, self._rot = Vec3(0, 0, 0), Vec3(0, 0, 0)

    @property
    def position(self):
        return self._pos

    @position.setter
    def position(self, p):
        self._pos = Vec3(*p)
        self.node._pos = tuple(self._pos)
        self.node._loc = None

    @property
    def rotation(self):
        return self._rot

    @rotation.setter
    def rotation(self, r):
        self._rot = Vec3(*r)
        self.node._hpr = (-self._rot[1], -self._rot[0], self._rot[2])
        self.node._loc = None     # Entity.rotation_directions is (-1, -1, 1)

    @property
    def fov(self):
        return self.lens.fov

    @fov.setter
    def fov(self, v):
        self.lens.setFov(v)


camera = _Camera()
websg.ROOTS[:] = [scene, camera.ui]


class Entity:
    """The game's View is one of these: update() every picture, input(key) for every key and click."""
    def __init__(self, **k):
        self.name = k.get('name', '')
        ENTITIES.append(self)


ENTITIES = []


class Texture:
    """Ursina wraps a PIL picture; the game then takes ._texture."""
    def __init__(self, im, *a, **k):
        self._texture = websg.Tex(im.key, im.size, im.ops)


class Ursina:
    """The window. On the page there is nothing to open; the page calls step() and key() itself."""
    def __init__(self, **k):
        self.render, self.cam, self.camLens = scene, camera.node, camera.lens
        self.loader = Loader()

    def run(self, **k):
        pass

    def step(self):
        """One picture, for a driver: every entity is told the time, and the changes are worked out as the page would have them."""
        for e in ENTITIES:
            e.update()
        websg.flush().take()


class Loader:
    def loadMusic(self, f):
        return Sound(str(f), True)
    loadSfx = lambda self, f: Sound(str(f), False)


class Sound:
    """A sound on the page, by file. Every call becomes one word to the page."""
    n = 0

    def __init__(self, path, music):
        Sound.n += 1
        self.id, self.path = Sound.n, path
        websg.OUT.ops.append(['snd', self.id, websg.rel(path), 1 if music else 0])

    def length(self):
        return 1.0

    def setPlayRate(self, r):
        websg.OUT.ops.append(['srate', self.id, float(r)])

    def setVolume(self, v):
        v = round(float(v), 3)
        if v != getattr(self, '_v', None):
            self._v = v
            websg.OUT.ops.append(['svol', self.id, v])

    def setLoop(self, on):
        websg.OUT.ops.append(['sloop', self.id, 1 if on else 0])

    def play(self):
        websg.OUT.ops.append(['splay', self.id])

    def stop(self):
        websg.OUT.ops.append(['sstop', self.id])
