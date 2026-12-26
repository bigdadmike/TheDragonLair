"""Headless stand-in for Ursina so GRINDLINE's UI code can execute without a GPU.
Records every Entity/Text/Button so tests can inspect what is on screen."""
import math as _math, time as _time_mod, sys as _sys

ALL = []

class _Any:
    def __init__(self, *a, **k): pass
    def __call__(self, *a, **k): return _Any()
    def __getattr__(self, n):
        if n.startswith('__'): raise AttributeError(n)
        return _Any()
    def __iter__(self): return iter(())
    def __bool__(self): return True
    def __float__(self): return 0.0
    def __int__(self): return 0
    def __add__(self, o): return self
    __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __truediv__ = __add__
    def __getitem__(self, k): return 0.0
    def __setitem__(self, k, v): pass
    def __len__(self): return 0

class Vec3(tuple):
    def __new__(cls, x=0, y=0, z=0):
        if isinstance(x, (tuple, list)):
            t = tuple(x) + (0, 0, 0); x, y, z = t[0], t[1], t[2]
        return tuple.__new__(cls, (float(x), float(y), float(z)))
    x = property(lambda s: s[0]); y = property(lambda s: s[1]); z = property(lambda s: s[2])
    def __add__(s, o): o = Vec3(o); return Vec3(s[0]+o[0], s[1]+o[1], s[2]+o[2])
    def __sub__(s, o): o = Vec3(o); return Vec3(s[0]-o[0], s[1]-o[1], s[2]-o[2])
    def __mul__(s, k):
        if isinstance(k, (int, float)): return Vec3(s[0]*k, s[1]*k, s[2]*k)
        o = Vec3(k); return Vec3(s[0]*o[0], s[1]*o[1], s[2]*o[2])
    __rmul__ = __mul__
    def __truediv__(s, k): return Vec3(s[0]/k, s[1]/k, s[2]/k)
    def __neg__(s): return Vec3(-s[0], -s[1], -s[2])
    def normalized(s):
        l = _math.sqrt(sum(v*v for v in s)) or 1.0; return s / l
    def length(s): return _math.sqrt(sum(v*v for v in s))
Vec2 = Vec3
def Vec4(*a): return tuple(a)

class Color(tuple):
    def __new__(cls, r=1, g=1, b=1, a=1): return tuple.__new__(cls, (r, g, b, a))
    r = property(lambda s: s[0]); g = property(lambda s: s[1]); b = property(lambda s: s[2]); a = property(lambda s: s[3])
    def tint(self, *a): return self

class _ColorMod:
    def rgb32(self, r, g, b): return Color(r/255, g/255, b/255, 1)
    def rgba32(self, r, g, b, a=255): return Color(r/255, g/255, b/255, a/255)
    def rgb(self, r, g, b, a=255): return Color(r/255, g/255, b/255, a/255) if max(r, g, b) > 1 else Color(r, g, b, 1)
    def rgba(self, r, g, b, a=1): return Color(r, g, b, a)
    def hsv(self, h, s, v, a=1): return Color(v, v, v, a)
    def color(self, *a): return Color()
    def __getattr__(self, n):
        if n.startswith('__'): raise AttributeError(n)
        return Color(0.5, 0.5, 0.5, 1)
color = _ColorMod()

class _Transformish:
    def _init_tf(self, kw):
        self._pos = Vec3(0, 0, 0); self._scale = Vec3(1, 1, 1); self._rot = Vec3(0, 0, 0)
    def _get(self, i): return self._pos[i]
    @property
    def position(self): return self._pos
    @position.setter
    def position(self, v):
        v = tuple(v) + (0, 0, 0)
        self._pos = Vec3(v[0], v[1], v[2] if len(v) > 2 else self._pos[2])
    x = property(lambda s: s._pos[0], lambda s, v: setattr(s, '_pos', Vec3(v, s._pos[1], s._pos[2])))
    y = property(lambda s: s._pos[1], lambda s, v: setattr(s, '_pos', Vec3(s._pos[0], v, s._pos[2])))
    z = property(lambda s: s._pos[2], lambda s, v: setattr(s, '_pos', Vec3(s._pos[0], s._pos[1], v)))
    @property
    def scale(self): return self._scale
    @scale.setter
    def scale(self, v):
        if isinstance(v, (int, float)): self._scale = Vec3(v, v, v)
        else:
            v = tuple(v); self._scale = Vec3(v[0], v[1], v[2] if len(v) > 2 else self._scale[2])
    scale_x = property(lambda s: s._scale[0], lambda s, v: setattr(s, '_scale', Vec3(v, s._scale[1], s._scale[2])))
    scale_y = property(lambda s: s._scale[1], lambda s, v: setattr(s, '_scale', Vec3(s._scale[0], v, s._scale[2])))
    scale_z = property(lambda s: s._scale[2], lambda s, v: setattr(s, '_scale', Vec3(s._scale[0], s._scale[1], v)))
    @property
    def rotation(self): return self._rot
    @rotation.setter
    def rotation(self, v): v = tuple(v) + (0, 0, 0); self._rot = Vec3(v[0], v[1], v[2])
    rotation_x = property(lambda s: s._rot[0], lambda s, v: setattr(s, '_rot', Vec3(v, s._rot[1], s._rot[2])))
    rotation_y = property(lambda s: s._rot[1], lambda s, v: setattr(s, '_rot', Vec3(s._rot[0], v, s._rot[2])))
    rotation_z = property(lambda s: s._rot[2], lambda s, v: setattr(s, '_rot', Vec3(s._rot[0], s._rot[1], v)))
    world_position = property(lambda s: s._pos, lambda s, v: setattr(s, 'position', v))
    world_rotation_y = property(lambda s: s._rot[1], lambda s, v: None)
    forward = property(lambda s: Vec3(0, 0, 1)); right = property(lambda s: Vec3(1, 0, 0)); up = property(lambda s: Vec3(0, 1, 0))

class Entity(_Transformish):
    def __init__(self, *args, **kw):
        self._init_tf(kw)
        self.children = []
        self.enabled = True
        self.parent = None
        self.texture = None; self.color = Color(); self.model = None
        self.text = ''
        self.on_click = None
        self.hovered = False
        self.visible = True
        self.ignore = False
        self.collider = None
        self.alpha = 1.0
        self.highlight_color = Color(); self.pressed_color = Color(); self.billboard = False
        self.double_sided = False; self.unlit = False; self.shader = None; self.origin = (0, 0)
        self.world_scale = Vec3(1, 1, 1); self.texture_scale = (1, 1); self.texture_offset = (0, 0)
        self.on_mouse_enter = None; self.on_mouse_exit = None; self.tooltip = None; self.render_queue = 0
        self.always_on_top = False; self.eternal = False; self.ignore_paused = False; self.name = ''
        for k, v in kw.items():
            try: setattr(self, k, v)
            except Exception: pass
        if self.parent is not None and hasattr(self.parent, 'children'):
            self.parent.children.append(self)
        ALL.append(self)
    def __getattr__(self, n):
        raise AttributeError(n)
    def animate_position(self, v, *a, **k): self.position = v
    def animate_scale(self, v, *a, **k): self.scale = v
    def animate_rotation(self, v, *a, **k): self.rotation = v
    def animate_color(self, v, *a, **k): self.color = v
    def animate(self, name, v, *a, **k):
        try: setattr(self, name, v)
        except Exception: pass
    def fade_out(self, *a, **k): pass
    def fade_in(self, *a, **k): pass
    def look_at(self, *a, **k): pass
    def look_at_2d(self, *a, **k): pass
    def lookAt(self, *a, **k): pass
    def setDepthOffset(self, *a, **k): pass
    def setBin(self, *a, **k): pass
    def isEmpty(self): return False
    def isHidden(self): return False
    def setShaderInput(self, *a, **k): pass
    def set_shader_input(self, *a, **k): pass
    def get_position(self, relative_to=None): return self._pos
    def screen_position_fn(self): return Vec3()
    def is_on_screen(self): return True
    def combine(self, *a, **k): pass
    def blink(self, *a, **k): pass
    def shake(self, *a, **k): pass
    def disable(self): self.enabled = False
    def enable(self): self.enabled = True
    def setTransparency(self, *a): pass
    def setDepthTest(self, *a): pass
    def setDepthWrite(self, *a): pass
    def setBin(self, *a): pass
    def setLightOff(self, *a): pass
    def setTwoSided(self, *a): pass
    def setColorScale(self, *a): pass
    def setAttrib(self, *a): pass
    def setTexture(self, *a): pass
    def find(self, *a): return _Any()
    def attachNewNode(self, *a): return Entity()
    def removeNode(self): pass
    @property
    def screen_position(self): return Vec3(self.x, self.y, 0)

class Text(Entity):
    size = 0.025
    default_font = 'stub'
    default_resolution = 100
    def __init__(self, text='', *a, **kw):
        self.font = 'stub'; self.resolution = 100; self.line_height = 1.0
        self.text_colors = {'default': Color(1, 1, 1, 1)}
        self.origin = (-0.5, 0.5); self.wordwrap = 0
        super().__init__(**kw)
        if 'origin' not in kw: self.origin = (-0.5, 0.5)
        self.text = text if text is not None else ''
    @property
    def width(self):
        lines = str(self.text).split('\n')
        return max((len(l) for l in lines), default=0) * 0.0125
    @property
    def height(self): return (str(self.text).count('\n') + 1) * 0.025
    def create_background(self, *a, **k): pass
    def appear(self, *a, **k): pass

class Button(Entity):
    def __init__(self, text='', *a, **kw):
        self.highlight_color = Color(); self.pressed_color = Color()
        super().__init__(**kw)
        self.text = text
        self.text_entity = Text(text)

class Texture:
    def __init__(self, img=None, *a, **k):
        self._img = img
        self.width = getattr(img, 'width', 64); self.height = getattr(img, 'height', 64)
        self.filtering = None; self.wrap_mode = None
        self.size = (self.width, self.height)
        self._texture = _Any()
    def apply(self): pass
    def __getattr__(self, n):
        if n.startswith('__'): raise AttributeError(n)
        return _Any()

class Func:
    def __init__(self, fn, *args, **kw): self.fn, self.args, self.kw = fn, args, kw
    def __call__(self, *a, **k): return self.fn(*self.args, **self.kw)

class Sequence:
    def __init__(self, *a, **k): self.items = a
    def start(self): pass
    def append(self, x): pass
    def kill(self): pass
    def finish(self): pass

def Wait(t): return ('wait', t)
def invoke(fn, *args, delay=0, **kw):
    try: return fn(*args, **kw)
    except Exception: raise
def destroy(e, delay=0):
    e.enabled = False
    try: ALL.remove(e)
    except ValueError: pass
    try:
        if e.parent is not None: e.parent.children.remove(e)
    except Exception: pass
def lerp(a, b, t):
    if isinstance(a, tuple): return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t
def clamp(v, lo, hi): return max(lo, min(hi, v))
def distance(a, b): return Vec3(a).__sub__(b).length()
def distance_xz(a, b): return _math.hypot(a[0]-b[0], a[2]-b[2])
def load_texture(*a, **k): return None
def load_model(*a, **k): return None
def raycast(*a, **k): return _Any()

class _Held(dict):
    def __missing__(self, k): return 0
held_keys = _Held()

class _Mouse:
    def __init__(self):
        self.hovered_entity = None; self.left = False; self.right = False
        self.velocity = (0.0, 0.0, 0.0); self.position = Vec3(); self.x = 0.0; self.y = 0.0
        self.locked = False; self.visible = True; self.world_point = None; self.collision = None
        self.point = None
mouse = _Mouse()

class _Camera(Entity):
    pass
camera = _Camera()
camera.ui = Entity()
camera.fov = 40; camera.orthographic = False
scene = Entity()

class _Window:
    def __init__(self):
        self.aspect_ratio = 16/9; self.size = (1920, 1080); self.fullscreen = False
        self.borderless = False; self.title = ''; self.color = Color(); self.fps_counter = Entity()
        self.exit_button = Entity(); self.cog_button = Entity(); self.entity_counter = Entity()
        self.collider_counter = Entity(); self.vsync = True; self.icon = None; self.top_left = Vec3(-0.88, 0.5)
        self.top_right = Vec3(0.88, 0.5); self.bottom_left = Vec3(-0.88, -0.5); self.bottom_right = Vec3(0.88, -0.5)
        self.left = Vec3(-0.88, 0); self.right = Vec3(0.88, 0); self.top = Vec3(0, 0.5); self.bottom = Vec3(0, -0.5)
    def __getattr__(self, n):
        if n.startswith('__'): raise AttributeError(n)
        return _Any()
window = _Window()

class _Time:
    dt = 1/60
    def time(self): return _time_mod.time()
    def __getattr__(self, n): return getattr(_time_mod, n)
time = _Time()

class _App:
    def __init__(self): self.update_hooks = []
    def __getattr__(self, n):
        if n.startswith('__'): raise AttributeError(n)
        return _Any()
application = _App()
application.paused = False
application.quit = lambda *a: None
application.base = _Any()

UPDATE_PUMP = {"fn": None, "frames": 0}
class Ursina:
    def __init__(self, *a, **k): pass
    def run(self):
        import os as _os
        hook = _os.environ.get("URSINA_STUB_RUN_HOOK")
        mod = _sys.modules.get("__main__")
        if hook and "|" in hook:
            mname, fname = hook.split("|", 1)
            m = __import__(mname)
            getattr(m, fname)(mod)
    def __getattr__(self, n):
        if n.startswith('__'): raise AttributeError(n)
        return _Any()

class Sky(Entity): pass
class DirectionalLight(Entity): pass
class AmbientLight(Entity): pass
class PointLight(Entity): pass
class SpotLight(Entity): pass
class EditorCamera(Entity): pass
class Audio(Entity):
    def play(self): pass
    def stop(self, *a): pass
class Mesh:
    def __init__(self, *a, **k): pass
    def generate(self): pass
class Quad(Mesh): pass
class Circle(Mesh): pass
class Cylinder(Mesh): pass
class Cone(Mesh): pass
class Plane(Mesh): pass
class Grid(Mesh): pass
class Shader:
    def __init__(self, *a, **k): pass
lit_with_shadows_shader = Shader(); unlit_shader = Shader()
class curve:
    linear = out_expo = in_expo = in_out_expo = out_back = in_out_sine = out_sine = in_sine = out_quad = in_out_quad = out_bounce = staticmethod(lambda t: t)
class Draggable(Button): pass
class Slider(Entity): pass
class InputField(Entity): pass
class Tooltip(Text): pass
def print_on_screen(*a, **k): pass
def color_hex(*a): return Color()
def rgb(*a): return Color()
def hsv(*a): return Color()
def Vec(*a): return Vec3(*a)
