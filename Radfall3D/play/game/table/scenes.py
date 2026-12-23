"""scenes.py - what stands on the table: the crew at the welcome, Cinder Hollow, the hex road, the fight board.
Everything is a piece on a wooden table. A scene draws and points; it never decides anything."""
import math
import random

from panda3d.core import TextureStage
from ursina import Vec3, camera

from . import board as B
from .common import M
from .draw import CREAM, GOLD, GREY, INK, RUST, WHITE, Soup, card, flat, painted, world

UP = 1.0                                                    # one tier of deck
SKY = {'still': (.44, .37, .29), 'dust': (.50, .35, .20), 'ash': (.33, .32, .33), 'acid': (.30, .34, .20)}
LIGHT = {'still': (1, 1, 1, 1), 'dust': (1, .88, .74, 1), 'ash': (.80, .80, .84, 1), 'acid': (.84, .94, .74, 1)}


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Piece:
    """A standee: a white die-cut card on a round base. Gold bases are the party, rust is trouble, grey is everybody else."""
    def __init__(self, parent, name, side, h=1.45, size=1):
        self.np = parent.attachNewNode('piece')
        self.side, self.size, self.h = side, size, h
        col = {'hero': GOLD, 'foe': RUST, 'other': GREY}[side]
        r, own = .40 * size, painted(name)
        if not own:
            Soup().drum(0, 0, 0, r, .09, col, 24, top=(col[0] * 1.12, col[1] * 1.12, col[2] * 1.12, 1)).node(self.np)
        self.shadow = flat(self.np, 'shadow', .1, .012, -.08, r * 3.0, (1, 1, 1, .8))
        self.ring = flat(self.np, 'ring', 0, .02, 0, r * (3.0 if own else 2.75), WHITE)
        self.ring.hide()
        self.turn = self.np.attachNewNode('turn')
        self.turn.setPos(0, -.02 if own else .07, -.22 * size if own else 0)
        self.card = card(self.turn, name, h * (1.12 if own else 1), h * (1.12 if own else 1))
        self.tip = 0.0                                      # 0 up, 1 flat on the board
        self.fall = 0.0
        self.lunge = None
        self.flash = 0.0
        self.rest = False                                   # still standing, with its lamp turned down

    def face(self, yaw, pitch, dt):
        self.fall += (self.tip - self.fall) * min(1, dt * 9)
        lean = pitch * .42
        self.turn.setHpr(-yaw, -(lean + (86 - lean) * self.fall), 0)
        if self.flash > 0:
            self.flash = max(0, self.flash - dt * 3)
            k = 1 - self.flash * .6
            self.card.setColorScale(1, k, k, 1)
        elif self.tip:
            self.card.setColorScale(.66, .62, .6, 1)
        elif self.rest:
            self.card.setColorScale(.44, .44, .50, 1)
        else:
            self.card.setColorScale(1, 1, 1, 1)


class Scene:
    kind = ''
    offset = 0.0                                            # how far the picture slides left to leave room for a panel

    def __init__(self, view):
        self.v = view
        self.root = world(self.kind)
        self.t = 0.0
        self.pieces = {}
        self.extra = None
        self.hover = None
        r = 34
        self.wood = Soup().quad((-r, -.62, -r), (r, -.62, -r), (r, -.62, r), (-r, -.62, r), WHITE, ((0, 0), (9, 0), (9, 9), (0, 9))).node(self.root, 'table_wood')
        self.wood.setColorScale(.62, .58, .56, 1)

    air = None

    def drop(self):
        if self.air:
            self.air.drop()
        self.root.removeNode()

    def fresh(self):
        """The layer that is drawn again whenever the pointer or the state moves."""
        if self.extra:
            self.extra.removeNode()
        self.extra = self.root.attachNewNode('extra')
        return self.extra

    def update(self, dt):
        self.t += dt
        yaw, pitch = self.v.cam.yaw, self.v.cam.pitch
        for p in self.pieces.values():
            p.face(yaw, pitch, dt)

    def point(self, ray):
        return None

    def click(self):
        return False

    def tray(self, w, d, col=(.36, .25, .17, 1), y=-.6):
        Soup().box(-w / 2, y, -d / 2, w / 2, -.12, d / 2, col).node(self.root)


class Weather:
    """Dexter's overlay, drawn between the board and the paper on the glass, sliding: dust sideways, ash slowly down, rain fast."""
    ART = {'still': 'weather_still_air', 'dust': 'weather_dust', 'ash': 'weather_ash_fall', 'acid': 'weather_acid_rain'}
    GO = {'still': (.006, .004), 'dust': (-.16, .004), 'ash': (.012, .07), 'acid': (.10, 1.1)}

    def __init__(self, layer, kind):
        self.kind, self.t = kind, 0.0
        self.np = None
        if painted(self.ART[kind]):
            k = 1.35
            self.np = Soup().quad((-1.4, -.52, 0), (1.4, -.52, 0), (1.4, .52, 0), (-1.4, .52, 0), WHITE, ((0, 0), (2.8 * k, 0), (2.8 * k, 1.04 * k), (0, 1.04 * k))).node(layer, self.ART[kind], clear=True)

    def update(self, dt):
        self.t += dt
        if self.np:
            u, v = self.GO[self.kind]
            self.np.setTexOffset(TextureStage.getDefault(), (u * self.t) % 1.0, (v * self.t) % 1.0)

    def drop(self):
        if self.np:
            self.np.removeNode()


# ---------------------------------------------------------------- the welcome, the crew, and the end
class Crew(Scene):
    kind, offset = 'crew', .34

    def __init__(self, view):
        super().__init__(view)
        self.tray(9.4, 5.4)
        Soup().quad((-4.5, -.11, -2.5), (4.5, -.11, -2.5), (4.5, -.11, 2.5), (-4.5, -.11, 2.5), WHITE, ((0, 0), (4, 0), (4, 2.4), (0, 2.4))).node(self.root, 'floor_flats')
        Soup().quad((-4.5, -.105, -.75), (4.5, -.105, -.75), (4.5, -.105, .45), (-4.5, -.105, .45), WHITE, ((0, .36), (4, .36), (4, .64), (0, .64))).node(self.root, 'floor_road')
        self.names = []
        self.view_goal = ((.62, .9, 0), 12.8, 15, 0)
        self.show(['torvi', 'bix', 'juniper', 'sable', 'tally'])

    def show(self, names, big=None):
        if names == self.names:
            return
        for p in self.pieces.values():
            p.np.removeNode()
        self.pieces, self.names = {}, list(names)
        n = len(names)
        for i, k in enumerate(names):
            p = Piece(self.root, 'standee_' + k, 'hero', 2.1 if n > 1 else 2.7)
            p.np.setPos((i - (n - 1) / 2) * 1.62, -.1, (.5 if i % 2 else -.35) if n > 1 else -.2)
            self.pieces[k] = p

    def update(self, dt):
        super().update(dt)
        self.v.cam.goal(*self.view_goal[:3], math.sin(self.t * .22) * 7)


# ---------------------------------------------------------------- Cinder Hollow
class Hub(Scene):
    kind, offset, town = 'hub', .34, 'hollow'
    HIGHSIGN = {'gate': 1.6}
    SPOTS = {'lamp': (-3.7, 1.5), 'clinic': (-1.3, 2.6), 'tin': (1.5, 1.9), 'yard': (3.5, -.4), 'gate': (.9, -2.3)}

    def __init__(self, view):
        super().__init__(view)
        self.tray(11.2, 8.4)
        Soup().quad((-5.4, -.11, -4.0), (5.4, -.11, -4.0), (5.4, -.11, 4.0), (-5.4, -.11, 4.0), WHITE, ((0, 0), (4, 0), (4, 3), (0, 3))).node(self.root, 'floor_flats')
        s = Soup()
        wall, tin, blue, dark, pale = (.62, .52, .42, 1), (.62, .36, .22, 1), (.36, .50, .52, 1), (.30, .26, .25, 1), (.86, .83, .75, 1)

        def ribs(x0, z0, x1, z1, y0, y1, col):
            s.box(x0, y0, z0, x1, y1, z1, col)
            n = max(2, int((x1 - x0) / .16))
            for i in range(n):
                x = x0 + (i + .5) * (x1 - x0) / n
                s.box(x - .025, y0, z0 - .03, x + .025, y1, z0, (col[0] * .9, col[1] * .9, col[2] * .9, 1))
        # The Last Lamp: a long bar under a tin roof, one lamp on a pole
        ribs(-4.7, 1.2, -2.7, 2.3, -.1, .85, wall)
        s.quad((-4.85, .82, 1.0), (-2.55, .82, 1.0), (-2.55, 1.25, 2.4), (-4.85, 1.25, 2.4), tin)
        s.box(-3.9, -.1, 1.14, -3.5, .5, 1.22, dark)
        s.box(-2.45, -.1, 1.0, -2.38, 1.7, 1.07, dark)
        s.box(-2.55, 1.5, .9, -2.28, 1.78, 1.17, (1, .82, .42, 1))
        # Doc Sallow's: a white cargo box with a porch, a green drip sign
        ribs(-2.2, 2.4, -.4, 3.4, -.1, .95, pale)
        s.box(-2.3, .95, 2.3, -.3, 1.02, 3.5, (.70, .67, .60, 1))
        s.box(-1.5, -.1, 2.36, -1.1, .62, 2.42, (.35, .46, .45, 1))
        s.box(-.9, .45, 2.32, -.55, .8, 2.38, (.42, .66, .40, 1))
        # The Tin Exchange: stalls under striped awnings
        for i, (x, z, c) in enumerate(((.8, 1.6, tin), (1.7, 2.1, blue), (2.5, 1.5, (.72, .56, .26, 1)))):
            s.box(x - .4, -.1, z - .2, x + .4, .3, z + .25, wall)
            for k in range(6):
                xx = x - .48 + k * .16
                s.quad((xx, .75, z - .42), (xx + .16, .75, z - .42), (xx + .16, .98, z + .3), (xx, .98, z + .3), c if k % 2 else pale)
            for dx in (-.44, .42):
                s.box(x + dx, -.1, z - .38, x + dx + .04, .75, z - .34, dark)
        # Bardon's Yard: a shed, a cart, stacked crates
        ribs(3.4, -.2, 4.9, .9, -.1, .8, blue)
        s.quad((3.3, .78, -.35), (5.0, .78, -.35), (5.0, 1.1, 1.0), (3.3, 1.1, 1.0), dark)
        s.box(2.6, .08, -.9, 3.5, .3, -.45, (.55, .38, .24, 1))
        for x in (2.75, 3.35):
            s.drum(x, -.1, -.95, .14, .06, dark, 12)
        for x, y, z in ((4.0, -.1, -.8), (4.35, -.1, -.75), (4.15, .2, -.78)):
            s.box(x, y, z, x + .3, y + .3, z + .3, (.60, .44, .28, 1))
        # The East Gate: two towers of tyres and a bus door
        for x in (.1, 1.5):
            for k in range(5):
                s.drum(x + .1, -.1 + k * .22, -2.3, .26 - (k % 2) * .02, .2, dark, 14)
            s.box(x - .15, 1.0, -2.55, x + .35, 1.1, -2.05, wall)
        s.box(.38, 0, -2.34, 1.32, .8, -2.26, (.72, .52, .20, 1))
        for x in (.55, .85, 1.12):
            s.box(x - .08, .3, -2.36, x + .1, .62, -2.34, (.40, .50, .54, 1))
        s.node(self.root)
        # the wall of scrap round the rim
        r = random.Random(3)
        w = Soup()
        for i in range(44):
            a = 2 * math.pi * i / 44
            x, z = math.cos(a) * 5.1, math.sin(a) * 3.75
            if z < -2.2 and -.6 < x < 2.4:
                continue
            c = r.choice([(.50, .34, .24, 1), (.42, .40, .39, 1), (.36, .42, .42, 1), (.58, .46, .32, 1)])
            w.box(x - .3, -.1, z - .08, x + .3, r.uniform(.2, .55), z + .08, c)
        w.node(self.root)
        for k, x, z in (('standee_doc_sallow', -.15, 2.0), ('standee_bardon', 2.75, -.15)):
            p = Piece(self.root, k, 'other', 1.15)
            p.np.setPos(x, -.1, z)
            self.pieces[k] = p
        self.view_goal = ((-.45, .1, -.1), 16.0, 42, 0)
        self.spots()

    CREW, LEVEL = (-1.5, .66, .0), -.1                     # in the open: clear of the plates on the left and of the East Gate in front

    def spots(self):
        """The party stands in the middle of town."""
        for i, c in enumerate(self.v.g.living()):
            k = 'hero' + c['Id']
            if k not in self.pieces:
                self.pieces[k] = Piece(self.root, 'standee_' + c['Standee'], 'hero', 1.1)
            x, step, z = self.CREW
            self.pieces[k].np.setPos(x + i * step, self.LEVEL, z + (i % 2) * .65)

    def update(self, dt):
        super().update(dt)
        p = self.v.g.state['Place'] if self.v.g.state['Mode'] == 'hub' else None
        if p in self.SPOTS:                                     # the rules can be in the next town already while this one is still on the screen
            x, z = self.SPOTS[p]
            self.v.cam.goal((x * .8, .3, z * .8 - .3), 9.4, 28, 0)
        else:
            self.v.cam.goal(*self.view_goal)


class Town(Hub):
    """The Act 2 towns share the Hollow's manners: a tray, five places, the crew standing in the middle."""
    FOLK = ()

    def __init__(self, view):
        Scene.__init__(self, view)
        self.tray(11.2, 8.4)
        Soup().quad((-5.4, -.11, -4.0), (5.4, -.11, -4.0), (5.4, -.11, 4.0), (-5.4, -.11, 4.0), WHITE, ((0, 0), (4, 0), (4, 3), (0, 3))).node(self.root, self.floor)
        s = Soup()
        self.raise_town(s)
        s.node(self.root)
        for k, x, z, h in self.FOLK:
            p = Piece(self.root, k, 'other', h)
            p.np.setPos(x, self.LEVEL, z)
            self.pieces[k + str(x)] = p
        self.view_goal = ((-.45, .1, -.1), 16.0, 42, 0)
        self.spots()


def dim(c, f):
    return (min(1, c[0] * f), min(1, c[1] * f), min(1, c[2] * f), c[3])


class Limewash(Town):
    """Bleached blast walls, chalk-white arches, towers with somebody in them, and very clean tents."""
    town, floor = 'limewash', 'floor_chalk'
    SPOTS = {'office': (1.2, 2.3), 'cots': (-1.7, 2.1), 'stores': (3.6, .7), 'shanty': (-3.9, -1.0), 'arch': (1.1, -1.9)}
    HIGHSIGN = {'arch': 2.1, 'office': 2.3}
    CREW = (-2.95, .64, -.75)                                 # clear of the arches, so that nobody is hidden
    FOLK = (('standee_suttner', 2.3, 1.3, 1.15), ('standee_interceptor', -.2, -2.3, 1.15), ('standee_interceptor', 2.5, -2.3, 1.15))

    def raise_town(self, s):
        bone, chalk, grey, dark, tank = (.90, .885, .85, 1), (.97, .96, .93, 1), (.66, .65, .63, 1), (.26, .26, .28, 1), (.50, .62, .66, 1)
        # the blast wall round the back and sides, in slabs that lean a little
        r = random.Random(11)
        for i in range(15):
            x = -5.2 + i * .74
            s.box(x, -.1, 3.55, x + .70, 1.25 + r.uniform(-.05, .08), 3.8, dim(bone, r.uniform(.94, 1.03)))
            s.box(x + .28, .95, 3.53, x + .42, 1.08, 3.56, dark)
        for z in (2.7, 1.9, 1.1, .3):
            s.box(4.95, -.1, z, 5.15, 1.15, z + .74, dim(bone, r.uniform(.94, 1.03)))
        # two towers with a lamp in each
        for x, z in ((-5.0, 3.1), (4.65, 3.1)):
            for dx in (0, .5):
                for dz in (0, .5):
                    s.box(x + dx, -.1, z + dz - .3, x + dx + .07, 1.9, z + dz - .23, grey)
            s.box(x - .12, 1.9, z - .42, x + .70, 2.0, z + .40, bone)
            s.box(x - .12, 2.0, z - .42, x + .70, 2.3, z - .36, bone)
            s.box(x - .02, 2.0, z - .3, x + .60, 2.62, z + .3, chalk)
            s.box(x - .16, 2.62, z - .46, x + .74, 2.70, z + .44, grey)
            s.box(x + .16, 2.2, z - .48, x + .42, 2.42, z - .30, (1, .95, .66, 1))
        # the Magistrate's office: two floors, one window that looks at the water tanks
        s.box(.3, -.1, 2.0, 2.1, 1.75, 3.2, chalk)
        s.box(.2, 1.75, 1.9, 2.2, 1.85, 3.3, grey)
        s.box(1.0, -.1, 1.96, 1.4, .62, 2.0, dark)
        for x in (.5, 1.62):
            s.box(x, .95, 1.96, x + .3, 1.4, 2.0, (.42, .52, .58, 1))
        for x in (2.75, 3.65):                                # the tanks
            s.drum(x, -.1, 2.75, .42, 1.35, tank, 20, (.72, .80, .82, 1))
            s.drum(x, .75, 2.75, .44, .07, (.80, .66, .30, 1), 20)
        # the cots: three white tents
        for x in (-3.3, -2.2, -1.1):
            a, b, z0, z1 = x - .48, x + .48, 1.7, 2.9
            s.quad((a, .35, z0), (x, 1.05, z0), (x, 1.05, z1), (a, .35, z1), dim(chalk, .86))
            s.quad((x, 1.05, z0), (b, .35, z0), (b, .35, z1), (x, 1.05, z1), chalk)
            s.quad((a, -.1, z0), (b, -.1, z0), (b, .35, z0), (a, .35, z0), dim(chalk, .92))
            s.quad((a, .35, z0), (b, .35, z0), (x, 1.05, z0), (x, 1.05, z0), dim(chalk, .90))
            s.box(x - .12, -.1, z0 - .02, x + .12, .5, z0 - .01, dark)
            s.box(x + .20, .42, z0 - .02, x + .34, .56, z0 - .01, (.70, .22, .18, 1))
        # the counting stores: shelves under a clean awning
        s.box(3.1, -.1, .5, 4.5, .9, 1.4, bone)
        for i in range(8):
            x = 3.0 + i * .2
            s.quad((x, .82, .05), (x + .2, .82, .05), (x + .2, 1.1, .6), (x, 1.1, .6), chalk if i % 2 else (.62, .70, .72, 1))
        for x in (3.2, 3.6, 4.0, 4.3):
            s.box(x, -.1, .1, x + .26, .16, .4, (.74, .70, .60, 1))
        # the arches: three ribs across the way in
        for k, z in enumerate((-1.5, -2.1, -2.7)):
            n, rr, w = 12, .92, .17
            for i in range(n):
                a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
                p = [(1.1 - math.cos(a) * q, .35 + math.sin(a) * q * 1.15) for a in (a0, a1) for q in (rr, rr + w)]
                c = dim(chalk, .84 + .16 * math.sin((a0 + a1) / 2))
                s.quad((p[0][0], p[0][1], z), (p[2][0], p[2][1], z), (p[3][0], p[3][1], z), (p[1][0], p[1][1], z), c)
                s.quad((p[1][0], p[1][1], z), (p[3][0], p[3][1], z), (p[3][0], p[3][1], z + .2), (p[1][0], p[1][1], z + .2), dim(chalk, .97))
                s.quad((p[0][0], p[0][1], z), (p[2][0], p[2][1], z), (p[2][0], p[2][1], z + .2), (p[0][0], p[0][1], z + .2), (.60, .72, .76, 1))
            for x in (1.1 - rr - w, 1.1 + rr):
                s.box(x, -.1, z, x + w, .36, z + .2, chalk)
        s.quad((.25, -.095, -2.9), (1.95, -.095, -2.9), (1.95, -.095, -1.2), (.25, -.095, -1.2), (.62, .72, .74, 1))
        # the clerk's table
        s.box(2.35, .2, -1.5, 3.1, .28, -1.1, (.56, .42, .30, 1))
        for x in (2.4, 3.0):
            s.box(x, -.1, -1.45, x + .06, .2, -1.15, (.44, .33, .24, 1))
        s.box(2.55, .28, -1.42, 2.80, .30, -1.20, chalk)
        # outside the line: chalk on the ground, and lean-tos with doors
        s.quad((-2.75, -.094, -3.8), (-2.62, -.094, -3.8), (-2.62, -.094, 1.1), (-2.75, -.094, 1.1), chalk)
        for x, z, c in ((-4.9, .1, (.52, .38, .28, 1)), (-4.0, -.1, (.40, .46, .46, 1)), (-4.9, -1.3, (.60, .46, .30, 1)), (-3.9, -1.7, (.48, .34, .28, 1)), (-4.8, -2.7, (.42, .44, .40, 1))):
            s.box(x, -.1, z, x + .7, .42, z + .55, c)
            s.quad((x - .08, .36, z - .1), (x + .78, .36, z - .1), (x + .78, .60, z + .6), (x - .08, .60, z + .6), dim(c, .75))
            s.box(x + .22, -.1, z - .02, x + .44, .30, z, dark)
        s.box(-3.1, -.1, -2.7, -2.95, .28, -2.55, (.50, .62, .66, 1))


class Saltpan(Town):
    """Railcars lying where they fell, dust-catchers, tarps on the salt, and the crane over all of it."""
    town, floor = 'saltpan', 'floor_salt'
    SPOTS = {'crane': (.4, 2.5), 'bunk': (-3.3, 1.7), 'bourse': (-1.6, -1.6), 'shed': (3.5, 1.0), 'flats': (2.7, -2.1)}
    HIGHSIGN = {'crane': 3.0, 'flats': 1.3, 'bourse': 1.5}
    FOLK = (('standee_crake', 1.5, 1.5, 1.2), ('standee_eleven', 2.6, .3, 1.15), ('standee_outrider', 4.2, -1.9, 1.15))

    def raise_town(self, s):
        rust, blue, sand, dark, bone, gold = (.60, .33, .20, 1), (.36, .47, .50, 1), (.76, .60, .36, 1), (.24, .20, .19, 1), (.86, .84, .78, 1), (1, .82, .42, 1)
        # railcars on their sides, welded end to end, windows lit
        for x, z, c, w in ((-4.9, 1.3, rust, 1.9), (-2.9, 1.5, blue, 1.8), (-4.6, 2.6, dim(rust, .85), 2.2), (-2.2, 2.8, sand, 1.4)):
            s.box(x, -.1, z, x + w, .95, z + .9, c)
            for i in range(int(w / .3)):
                xx = x + .12 + i * .3
                s.box(xx, .52, z - .02, xx + .16, .72, z, gold if (i * 7 + int(x * 3)) % 3 else dark)
                s.box(xx + .2, -.1, z - .03, xx + .24, .95, z, dim(c, .7))
            for i in (0, 1):                                  # the wheels, in the air
                s.drum(x + .4 + i * (w - .8), .95, z + .3, .17, .08, dark, 12)
                s.drum(x + .4 + i * (w - .8), .95, z + .65, .17, .08, dark, 12)
        # the gantry crane
        for x in (-1.0, 1.9):
            for z in (2.0, 3.0):
                s.box(x, -.1, z, x + .14, 2.5, z + .14, rust)
            for k in range(4):
                y = .2 + k * .56
                s.quad((x + .05, y, 2.0), (x + .12, y, 2.0), (x + .12, y + .5, 3.1), (x + .05, y + .5, 3.1), dim(rust, .8))
        s.box(-1.5, 2.5, 2.0, 2.5, 2.72, 2.16, rust)
        s.box(-1.5, 2.5, 3.0, 2.5, 2.72, 3.16, dim(rust, .9))
        for i in range(9):
            x = -1.4 + i * .45
            s.box(x, 2.52, 2.1, x + .06, 2.66, 3.1, dim(rust, .75))
        s.box(-.1, 1.95, 2.2, .75, 2.5, 2.9, sand)            # the cab, with the stove lit
        s.box(.02, 2.12, 2.17, .62, 2.38, 2.2, gold)
        s.box(1.35, .9, 2.5, 1.38, 2.5, 2.53, dark)
        s.box(1.26, .72, 2.44, 1.48, .9, 2.6, dark)
        # dust-catchers: posts with sails
        for x, z, h in ((-5.0, -.4, 1.7), (-.6, .7, 1.5), (4.9, 2.7, 1.9), (4.6, -.6, 1.6), (-4.9, -2.9, 1.5)):
            s.box(x, -.1, z, x + .05, h, z + .05, dark)
            for a, b in ((.28, 0), (-.28, 0), (0, .28), (0, -.28)):
                s.quad((x, h - .1, z), (x + a, h - .06, z + b), (x + a, h - .5, z + b), (x, h - .45, z), bone if a else sand)
        # the Bourse: goods on tarps, and a board of work
        for x, z, c in ((-3.2, -2.4, blue), (-2.0, -2.0, (.66, .30, .22, 1)), (-1.0, -2.5, sand), (-2.6, -1.1, (.46, .52, .36, 1))):
            s.box(x, -.1, z, x + .95, -.07, z + .7, c)
            r = random.Random(int(x * 10))
            for _ in range(5):
                a, b, hh = r.uniform(.05, .7), r.uniform(.05, .5), r.uniform(.08, .3)
                s.box(x + a, -.07, z + b, x + a + .16, hh - .07, z + b + .13, r.choice([rust, dark, bone, gold]))
        s.box(-1.2, -.1, -1.1, -1.15, .9, -1.05, dark)
        s.box(-.35, -.1, -1.1, -.30, .9, -1.05, dark)
        s.box(-1.25, .35, -1.12, -.25, .92, -1.08, (.62, .48, .32, 1))
        for x, y in ((-1.15, .62), (-.86, .70), (-.55, .60), (-.95, .42)):
            s.box(x, y, -1.14, x + .2, y + .2, -1.12, bone)
        # the Hands Shed: half a tank car, open at the front, sparks inside
        n = 12
        for i in range(n):
            a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
            p, q = (3.6 - math.cos(a0) * 1.0, math.sin(a0) * 1.15 - .1), (3.6 - math.cos(a1) * 1.0, math.sin(a1) * 1.15 - .1)
            s.quad((p[0], p[1], .7), (q[0], q[1], .7), (q[0], q[1], 2.0), (p[0], p[1], 2.0), dim(blue, .7 + .4 * math.sin((a0 + a1) / 2)))
            s.quad((3.6, -.1, 1.98), (p[0], p[1], 1.98), (q[0], q[1], 1.98), (3.6, -.1, 1.98), dark)
        s.box(3.0, -.1, 1.2, 4.2, .28, 1.6, (.50, .37, .26, 1))
        for x, c in ((3.1, rust), (3.45, gold), (3.8, bone)):
            s.box(x, .28, 1.3, x + .2, .44, 1.5, c)
        # the weighbridge: planks, a mast and a dial
        for i in range(7):
            s.box(1.9 + i * .24, -.1, -2.7, 2.1 + i * .24, -.03, -1.6, dim((.56, .42, .30, 1), .9 + .1 * (i % 2)))
        s.box(3.75, -.1, -1.9, 3.83, 1.1, -1.82, dark)
        s.drum(3.79, .9, -1.86, .24, .1, bone, 16)
        # rails, half under the salt
        for z in (.05, .32):
            s.box(-5.3, -.1, z, 5.3, -.05, z + .05, (.44, .36, .32, 1))


class Garden(Town):
    """A piece of overpass that forgot to fall down: tarps, tanks, hammocks between the lettuces, and green light hanging off the edge."""
    town, floor = 'garden', 'floor_basin'
    SPOTS = {'tanks': (-1.35, 2.3), 'beds': (-4.0, 1.9), 'barrow': (1.6, 2.2), 'watch': (4.1, 1.5), 'stair': (1.1, -1.9)}
    HIGHSIGN = {'stair': .55, 'watch': 1.55, 'tanks': 2.75, 'beds': 1.75, 'barrow': 2.7}
    CREW, LEVEL = (-2.45, .70, -.15), .55                    # clear of the party's plates (Dexter: the leader stood under them)
    FOLK = (('standee_wenna', -.35, 1.45, 1.2), ('standee_hespa', 2.55, 1.6, 1.15), ('standee_peck', 4.55, .55, 1.15))

    def raise_town(self, s):
        conc, dark, green, leaf, bead, rust, gold = (.60, .58, .54, 1), (.24, .21, .20, 1), (.26, .44, .26, 1), (.44, .66, .36, 1), (.80, 1, .62, 1), (.60, .36, .22, 1), (1, .82, .42, 1)
        top, r = .55, random.Random(17)
        # the deck, broken off at the east end, with a yellow line down the middle that nobody has driven on for a hundred years
        Soup().quad((-5.4, top + .001, -.7), (4.7, top + .001, -.7), (5.1, top + .001, 3.6), (-5.4, top + .001, 3.6), WHITE, ((0, 0), (9, 0), (9, 4), (0, 4))).node(self.root, 'floor_garden')
        s.box(-5.4, .22, -.7, 4.7, top - .01, 3.6, conc)
        s.quad((4.7, .22, -.7), (5.1, .22, 3.6), (5.1, top, 3.6), (4.7, top, -.7), dim(conc, .7))
        for i in range(8):
            s.box(-5.2 + i * 1.25, top, .92, -4.6 + i * 1.25, top + .008, 1.0, (.80, .66, .32, 1))
        for x in (-4.6, -1.3, 3.6):                          # what it stands on
            s.box(x, -.1, -.3, x + .5, .22, .3, dim(conc, .8))
        for i in range(17):                                  # the rail, with gaps
            x = -5.3 + i * .6
            if .2 < x < 1.9 or i in (5, 13):
                continue
            s.box(x, top, -.68, x + .04, top + .34, -.64, dark)
            s.box(x, top + .30, -.68, x + .6, top + .34, -.64, dark)
        for _ in range(46):                                  # vines over the edge, with a bead of light on each
            x, l = r.uniform(-5.3, 4.6), r.uniform(.18, .60)
            if .3 < x < 1.8:
                continue
            s.box(x, top - l, -.74, x + .035, top + .02, -.71, green)
            s.box(x - .035, top - l * .6, -.77, x + .07, top - l * .6 + .05, -.72, leaf)
            s.box(x - .015, top - l - .05, -.77, x + .05, top - l + .01, -.72, bead)

        def tarp(x0, x1, z0, z1, y, c):
            m = (x0 + x1) / 2
            for q in (x0 + .05, x1 - .09):
                for z in (z0 + .05, z1 - .09):
                    s.box(q, top, z, q + .05, y, z + .05, dark)
            s.quad((x0, y, z0), (m, y - .16, z0), (m, y - .16, z1), (x0, y, z1), c)          # it sags in the middle, where the water goes
            s.quad((m, y - .16, z0), (x1, y, z0), (x1, y, z1), (m, y - .16, z1), dim(c, .9))
        tarp(-2.75, -.05, 2.0, 3.5, 1.95, (.78, .72, .56, 1))
        for x in (-2.25, -1.4, -.55):                        # three tanks, and the vines going down into them
            s.drum(x, top, 2.75, .36, .92, (.44, .54, .54, 1), 18, (.30, .52, .56, 1))
            for y in (.16, .66):
                s.drum(x, top + y, 2.75, .375, .05, dark, 18)
            for a in (.5, 2.2, 4.1):
                s.box(x + math.cos(a) * .30 - .02, top + .5, 2.75 + math.sin(a) * .30 - .02, x + math.cos(a) * .30 + .02, 1.80, 2.75 + math.sin(a) * .30 + .02, green)
        s.box(-1.15, top, 1.75, -.95, top + .22, 1.95, rust)  # the stool
        tarp(-5.3, -3.0, 1.3, 3.4, 1.75, (.52, .62, .54, 1))
        for z in (1.45, 2.25, 3.05):                         # crates of lettuce, and hammocks slung between them
            for x in (-5.15, -3.45):
                s.box(x, top, z - .16, x + .42, top + .26, z + .16, (.52, .40, .26, 1))
                for k in range(3):
                    s.drum(x + .08 + k * .13, top + .26, z, .075, .09, leaf, 7, (.66, .86, .48, 1), .03)
            for i in range(6):
                a, b = i / 6, (i + 1) / 6
                sag = lambda t: top + .52 - math.sin(t * math.pi) * .26
                s.quad((-4.75 + a * 1.32, sag(a), z - .13), (-4.75 + b * 1.32, sag(b), z - .13), (-4.75 + b * 1.32, sag(b), z + .13), (-4.75 + a * 1.32, sag(a), z + .13), (.78, .62, .46, 1) if z != 2.25 else (.56, .52, .66, 1))
        tarp(.7, 2.6, 1.9, 3.4, 1.85, (.74, .48, .30, 1))    # the barrow: one wheel and a counter
        s.box(.95, top + .22, 2.1, 2.3, top + .46, 2.75, (.58, .42, .28, 1))
        s.drum(1.0, top, 2.05, .24, .07, dark, 14)
        for i, c in enumerate((rust, leaf, (.84, .80, .62, 1), gold, (.62, .30, .26, 1))):
            s.box(1.05 + i * .24, top + .46, 2.2, 1.22 + i * .24, top + .60 + (i % 2) * .08, 2.45, c)
        s.box(2.75, top, 2.6, 2.80, top + .95, 2.65, dark)
        s.box(3.45, top, 2.6, 3.50, top + .95, 2.65, dark)
        s.box(2.70, top + .35, 2.57, 3.55, top + 1.0, 2.60, (.60, .47, .32, 1))
        for x, y in ((2.78, .72), (3.08, .78), (3.30, .56), (2.90, .46)):
            s.box(x, top + y, 2.55, x + .17, top + y + .17, 2.57, (.92, .88, .76, 1))
        for x, z in ((3.7, 2.6), (4.2, 2.9), (4.5, 1.9)):    # the parapet: sandbags, a pole, and the pan
            for k in range(3):
                s.box(x, top + k * .13, z, x + .42, top + .12 + k * .13, z + .22, (.66, .60, .46, 1))
        s.box(4.05, top, 1.35, 4.10, top + 1.25, 1.40, dark)
        s.drum(4.075, top + 1.0, 1.30, .17, .05, (.56, .54, .50, 1), 16)
        for i in range(9):                                   # the stair, down to the basin
            s.box(.45, -.1, -1.0 - i * .16, 1.75, top - .06 - i * .068, -.84 - i * .16, dim(conc, 1.02 - i * .03))
        s.box(2.4, .10, -2.5, 3.5, .34, -1.8, (.55, .38, .24, 1))      # the cart, and most of a mule
        for x in (2.6, 3.3):
            s.drum(x, -.1, -2.56, .18, .06, dark, 14)
        s.box(3.9, .16, -2.3, 4.6, .46, -2.0, (.44, .36, .31, 1))
        s.box(4.5, .36, -2.26, 4.80, .60, -2.04, (.40, .32, .28, 1))
        for x in (3.95, 4.45):
            for z in (-2.28, -2.08):
                s.box(x, -.1, z, x + .07, .18, z + .06, (.34, .28, .25, 1))
        for x in (4.56, 4.66):
            s.box(x, .60, -2.2, x + .04, .74, -2.15, (.34, .28, .25, 1))
        for _ in range(60):                                  # and the basin, which shines
            x, z = r.uniform(-5.3, 5.3), r.uniform(-3.9, -1.0)
            if .2 < x < 2.0 and z > -2.6 or 2.2 < x < 4.9 and z > -2.9:
                continue
            h = r.uniform(.05, .24)
            s.drum(x, -.1, z, .03, h, (.50, .80, .36, 1), 6, bead, .055)


class Camp(Town):
    """Halfway Fire: wagons from three towns drawn up nose to tail, one fire, a telescope, and the road going on up without you."""
    town, floor = 'camp', 'floor_rise'
    SPOTS = {'fire': (-.2, .9), 'wagons': (-3.5, 2.2), 'cart': (3.4, 1.5), 'scope': (1.9, -.9), 'rise': (.6, 3.0)}
    HIGHSIGN = {'fire': 1.25, 'rise': 2.0, 'scope': 1.75, 'wagons': 1.75, 'cart': 1.7}
    CREW, LEVEL = (-2.5, .72, -1.45), -.1
    FOLK = (('standee_bardon', 2.45, -.75, 1.15), ('standee_doc_sallow', -2.75, 1.25, 1.15), ('standee_suttner', -1.25, 1.55, 1.1), ('standee_wenna', -.75, 1.95, 1.1), ('standee_crake', .75, 1.55, 1.1))

    def raise_town(self, s):
        dark, wood, rust, bone, blue, leaf, gold = (.24, .21, .20, 1), (.52, .38, .26, 1), (.58, .33, .22, 1), (.88, .86, .80, 1), (.38, .48, .52, 1), (.40, .54, .32, 1), (1, .82, .42, 1)
        r = random.Random(23)

        def wagon(x, z, c, top):
            s.box(x, .12, z, x + 1.35, .52, z + .75, c)
            for i in range(6):                               # the tilt, in two slopes with ribs on it
                a = x + .02 + i * .22
                s.quad((a, .52, z - .02), (a + .22, .52, z - .02), (a + .22, .98, z + .37), (a, .98, z + .37), dim(top, 1 - .06 * (i % 2)))
                s.quad((a, .98, z + .37), (a + .22, .98, z + .37), (a + .22, .52, z + .78), (a, .52, z + .78), dim(top, .8))
            for a in (.22, 1.12):
                for b in (-.06, .75):
                    s.box(x + a - .17, -.1, z + b, x + a + .17, .22, z + b + .06, dark)
                    s.box(x + a - .06, .02, z + b - .01, x + a + .06, .12, z + b + .07, wood)
        for x, z, c, t in ((-5.1, 2.6, rust, bone), (-3.6, 3.0, blue, (.78, .72, .56, 1)), (-5.2, 1.0, leaf, (.60, .66, .48, 1)), (-2.0, 3.1, bone, (.95, .94, .90, 1)), (2.6, 2.9, rust, (.74, .48, .30, 1))):
            wagon(x, z, c, t)
        for x0, x1, z, c in ((-3.72, -3.6, 1.9, bone), (-3.3, -2.2, 2.75, (.62, .52, .60, 1))):      # blankets hung between them
            s.box(x0, .78, z, x1, .80, z + .02, dark)
            s.box(x0 + .1, .30, z, x1 - .1, .79, z + .02, c)
        for a in range(12):                                  # one fire, in a ring of stones, and logs to sit on
            q = math.pi * 2 * a / 12
            s.drum(-.2 + math.cos(q) * .46, -.1, .9 + math.sin(q) * .40, .10, .10, (.46, .44, .44, 1), 6, None, .02)
        for a, h, c in ((0, .62, (.92, .42, .16, 1)), (2.1, .50, (.98, .62, .22, 1)), (4.2, .44, (.98, .62, .22, 1)), (1, .34, (1, .90, .56, 1))):
            s.drum(-.2 + math.cos(a) * .10, -.05, .9 + math.sin(a) * .10, .16, h, c, 6, (1, .92, .60, 1), .15)
        for x, z, w, d in ((-1.35, .60, .5, .16), (.55, .55, .5, .16), (-.55, 1.55, .7, .16), (-.55, .1, .7, .16)):
            s.box(x, -.1, z, x + w, .06, z + d, wood)
        s.box(2.7, .10, 1.2, 4.3, .46, 1.95, wood)           # the quartermaster's cart: a tailboard with prices on it
        for x in (2.95, 4.0):
            s.box(x - .16, -.1, 1.14, x + .16, .20, 1.20, dark)
        s.box(2.75, .46, 1.14, 4.25, .78, 1.18, (.26, .30, .28, 1))
        for i in range(5):
            s.box(2.85 + i * .27, .54, 1.12, 3.02 + i * .27, .57 + (i % 2) * .08, 1.14, bone)
        for i, c in enumerate((rust, leaf, gold, bone, blue)):
            s.box(2.8 + i * .28, .46, 1.4, 3.02 + i * .28, .62 + (i % 2) * .10, 1.75, c)
        for x in (2.7, 4.24):
            s.box(x, .46, 1.9, x + .05, 1.25, 1.95, dark)
        for i in range(8):
            s.quad((2.62 + i * .21, 1.10, 1.0), (2.83 + i * .21, 1.10, 1.0), (2.83 + i * .21, 1.28, 2.0), (2.62 + i * .21, 1.28, 2.0), rust if i % 2 else bone)
        for a in (.4, 2.5, 4.6):                             # the telescope, on three legs
            s.quad((1.9, .78, -.9), (1.94, .78, -.9), (1.94 + math.cos(a) * .32, -.1, -.9 + math.sin(a) * .30), (1.90 + math.cos(a) * .32, -.1, -.9 + math.sin(a) * .30), dark)
        s.quad((1.45, .68, -1.02), (2.35, 1.10, -1.02), (2.35, 1.26, -1.02), (1.45, .80, -1.02), (.80, .58, .28, 1))
        s.quad((1.45, .80, -1.02), (2.35, 1.26, -1.02), (2.35, 1.26, -.86), (1.45, .80, -.90), (.92, .72, .40, 1))
        s.box(2.3, 1.06, -1.05, 2.42, 1.30, -.84, dark)
        for i in range(7):                                   # the road going up, and the tower a long way off at the end of it
            k = i / 6
            s.box(.6 - .42 * (1 - k * .55), -.09 + k * .34, 2.0 + i * .28, .6 + .42 * (1 - k * .55), -.06 + k * .34, 2.28 + i * .28, (.60, .57, .56, 1))
            if i % 2 == 0:
                s.box(.6 + .50 * (1 - k * .5), -.1 + k * .34, 2.1 + i * .28, .64 + .50 * (1 - k * .5), .34 + k * .34, 2.14 + i * .28, dark)
                s.box(.58 + .50 * (1 - k * .5), .34 + k * .34, 2.08 + i * .28, .66 + .50 * (1 - k * .5), .44 + k * .34, 2.16 + i * .28, gold)
        for x, z, w, h in ((-.6, 3.5, 1.0, .42), (1.2, 3.4, 1.1, .50), (-1.4, 3.75, .9, .30), (2.2, 3.8, 1.4, .34)):
            s.drum(x, -.1, z, w * .5, h, (.46, .44, .46, 1), 7, (.58, .56, .58, 1), .16)
        s.drum(.6, .25, 3.85, .34, .30, (.30, .28, .32, 1), 8, None, .14)
        s.drum(.6, .55, 3.85, .15, 1.05, (.26, .24, .28, 1), 8, None, .05)
        for y in (.85, 1.12, 1.40):
            s.drum(.6, y, 3.85, .21, .05, (.36, .34, .38, 1), 8)
        s.box(.55, 1.22, 3.68, .65, 1.34, 3.72, (1, .86, .50, 1))
        for x, z, c in ((-4.4, -3.0, (.62, .56, .46, 1)), (3.4, -2.9, (.50, .54, .56, 1)), (-1.2, -3.3, (.60, .46, .36, 1))):      # the ones who came late, in tents
            s.quad((x - .55, -.1, z - .4), (x, .62, z - .4), (x, .62, z + .5), (x - .55, -.1, z + .5), c)
            s.quad((x, .62, z - .4), (x + .55, -.1, z - .4), (x + .55, -.1, z + .5), (x, .62, z + .5), dim(c, .82))
            s.quad((x - .55, -.1, z - .4), (x + .55, -.1, z - .4), (x, .62, z - .4), (x, .62, z - .4), dark)
        for _ in range(60):                                  # stones, and the snow that is not snow
            x, z = r.uniform(-5.3, 5.3), r.uniform(-3.9, 3.9)
            if -3.2 < x < 1.6 and -2.2 < z < 2 or 1.2 < x < 4.6 and -1.4 < z < 2.2:
                continue
            s.drum(x, -.1, z, r.uniform(.04, .15), r.uniform(.03, .10), r.choice([(.80, .78, .78, 1), (.44, .42, .43, 1)]), 6, None, .03)


TOWNS = {'hollow': Hub, 'limewash': Limewash, 'saltpan': Saltpan, 'garden': Garden, 'camp': Camp}


# ---------------------------------------------------------------- the hex road
R = 1.0


def hex_at(h):
    q, r = h
    return 1.5 * R * (q - 6), -math.sqrt(3) * R * (r - 3 + .5 * (q & 1) - .25)


def hex_rim(x, y, z, k=.965):
    return [(x + math.cos(math.radians(60 * i)) * R * k, y, z + math.sin(math.radians(60 * i)) * R * k) for i in range(6)]


HEX_TEX = {'R': 'hex_ash_flats', 'F': 'hex_ash_flats', 'S': 'hex_glass_shelf', 'U': 'hex_ruins', 'G': 'hex_glow_field', 'H': 'hex_settlement_hollow', 'T': 'hex_ash_flats', 'L': 'hex_ash_flats', 'A': 'hex_salt_flats', 'D': 'hex_salt_flats', 'Y': 'hex_salt_flats', 'C': 'hex_salt_flats'}
BASIN_TEX = dict(HEX_TEX, R='hex_basin', M='hex_basin', W='hex_basin', X='hex_basin', Q='hex_basin')
CROWN_TEX = dict(HEX_TEX, **{k: 'hex_rise' for k in 'NRKEZ'})
SALT_TEX = dict(HEX_TEX, R='hex_salt_flats', L='hex_salt_flats', S='hex_glass_shelf')
HIGH = {'E': .10, 'Z': .30, 'S': .22, 'U': .10, 'G': -.03, 'H': .06, 'W': .04}


class Road(Scene):
    kind, offset = 'road', .34

    def __init__(self, view):
        super().__init__(view)
        self.tray(22.5, 15.2)
        self.known, self.tiles, self.sky = None, None, None
        self.walk = []
        g = view.g
        lead = g.living()[0] if g.living() else None
        self.pieces['me'] = Piece(self.root, 'standee_' + (lead['Standee'] if lead else 'torvi'), 'hero', 1.7)
        self.at = Vec3(*self.spot(tuple(g.state['Hex'])))
        self.near = 0
        self.sync()

    def spot(self, h):
        x, z = hex_at(h)
        return x, HIGH.get(self.v.g.ground(h), 0) + .02, z

    def sync(self):
        g = self.v.g
        key = (g.state['Map'], g.flag('convoy-done'), g.flag('yard-done'), len(g.state['Known']), tuple(sorted(g.cards())), g.flag('toll-clear'), g.flag('fence-done'), g.flag('spire-done'), str(g.state['Job']), str(g.state.get('Cracks')))
        if key != self.known:
            self.known = key
            self.lay()
        if g.state['Weather'] != self.sky:
            self.weather(g.state['Weather'])
        self.dim()
        self.lines()

    def weather(self, w):
        if self.air:
            self.air.drop()
        self.sky = w
        self.air = Weather(self.v.sky, w)
        self.dim()

    def dim(self):
        """The weather's light on the board, and lamplight after dark."""
        a, night = LIGHT[self.sky], self.v.g.state['Night']
        k = (.42, .46, .66) if night else (1, 1, 1)
        self.tiles.setColorScale(a[0] * k[0], a[1] * k[1], a[2] * k[2], 1)
        self.wood.setColorScale(.62 * k[0], .58 * k[1], .56 * k[2], 1)

    def lay(self):
        """Every hex as a tile with thickness: known ones face up, the rest face down in the dark."""
        g = self.v.g
        if self.tiles:
            self.tiles.removeNode()
        self.tiles = self.root.attachNewNode('tiles')
        salt, basin, crown = (g.state['Map'] == k for k in ('salt', 'basin', 'crown'))
        road = 'RTLHDC' + ('W' if basin else 'KEZ' if crown else '')
        print_ = lambda h: g.mx()['Rows'][h[1]][h[0]]            # the road is still there where the Glow has got into it
        known = {tuple(h) for h in g.state['Known']}
        tops, side, deco = {}, Soup(), Soup()
        uv = [(.5 + math.cos(math.radians(60 * i + 30)) * .496, .5 + math.sin(math.radians(60 * i + 30)) * .496) for i in range(6)]     # the art is drawn point up: a turn of 30 degrees
        for h in g.hexes():
            x, z = hex_at(h)
            k = g.ground(h)
            up = h in known
            y = HIGH.get(k, 0) if up else -.05
            name = (SALT_TEX if salt else BASIN_TEX if basin else CROWN_TEX if crown else HEX_TEX)[k] if up else 'fog'
            rim = hex_rim(x, y, z)
            f = random.Random(h[0] * 31 + h[1]).uniform(.93, 1.05)
            tops.setdefault(name, Soup()).fan((x, y, z), rim, ((.86 * f, .80 * f, .72 * f, 1) if k in 'RTL' and not salt and not basin and not crown else (f, f, f, 1)) if up else (.22 * f, .20 * f, .205 * f, 1), uv)
            low = hex_rim(x, -.13, z)
            for i in range(6):
                j = (i + 1) % 6
                c = ((.62, .59, .55, 1) if salt else (.40, .37, .28, 1) if basin else (.40, .38, .40, 1) if crown else (.40, .31, .24, 1)) if up else (.15, .13, .13, 1)
                m = .75 + .25 * -math.sin(math.radians(60 * i + 30))
                side.quad(low[i], low[j], rim[j], rim[i], (c[0] * m, c[1] * m, c[2] * m, 1))
            if up:
                self.now = h
                self.dress(deco, k, x, y, z, random.Random(h[0] * 7 + h[1] * 13))
        for h in g.hexes():                                 # the road, joined hex to hex, in Dexter's road colours
            if h in known and print_(h) in road:
                self.tar(deco, h, [n for n in B.hex_near(h) if g.ground(n) != '.' and print_(n) in road and (self.joins(h, n) or {print_(h), print_(n)} == {'E', 'Z'})])
        side.node(self.tiles)
        deco.node(self.tiles)
        for name, s in tops.items():
            s.node(self.tiles, None if name == 'fog' else name)
        for h, ident in g.cards().items():                  # a card face down wherever somebody has told you there is one
            if h in known:
                x, y, z = self.spot(h)
                c = card(self.tiles, 'card_back', .52, .74, (.5, .5))
                c.setPos(x + .42, y + .36, z + .1)
                c.setHpr(-16, -28, 5)
        j = g.state['Job']
        if salt and g.flag('convoy-done'):
            self.seam()
        if j and not j.get('Ready') and j['Map'] == g.state['Map']:
            h = tuple(int(v) for v in j['At'].split(','))
            x, y, z = self.spot(h)
            s = Soup()
            s.box(x - .5, y, z - .02, x - .46, y + 1.0, z + .02, INK)
            s.quad((x - .46, y + .62, z), (x - .46, y + 1.0, z), (x + .02, y + .81, z), (x + .02, y + .81, z), (.95, .72, .22, 1))
            s.node(self.tiles)
        if self.sky:
            self.dim()

    def hole(self, s, x, y, z, key, r):
        """A Seam on its hex: open, and wider with its clock; propped, if you hold it; or shut, with grass on it."""
        c = (self.v.g.state.get('Cracks') or {}).get(key) or {'Clock': 1, 'Shut': False, 'Held': False}
        pts = [(x - .74 + i * .185, z + math.sin(i * 1.7) * .16 + r.uniform(-.05, .05)) for i in range(9)]
        k = 1 + c['Clock'] * .22
        for w, col, up in (((.05, (.40, .36, .28, 1), .010),) if c['Shut'] else ((.15 * k, (.14, .11, .10, 1), .010), (.095 * k, (.50, .84, .28, 1), .014), (.04 * k, (.95, 1, .74, 1), .018))):
            for i, ((a, b), (e, d)) in enumerate(zip(pts, pts[1:])):
                t0, t1 = (w * min(1, .25 + .3 * min(j, 8 - j)) for j in (i, i + 1))
                s.quad((a, y + up, b - t0), (e, y + up, d - t1), (e, y + up, d + t1), (a, y + up, b + t0), col)
        if c['Shut']:
            for a, b in pts:
                for q in (-.05, .02, .07):
                    s.box(a + q, y, b + q * .8, a + q + .018, y + r.uniform(.07, .16), b + q * .8 + .018, (.42, .62, .30, 1))
        else:
            for a, b in pts[1:8]:
                h = r.uniform(.05, .10) * k
                s.drum(a, y, b + .16 * k + r.uniform(0, .1), .035, h, (.24, .20, .18, 1), 5, None, .01)
        if c['Held']:
            for a in (-.30, .30):
                s.box(x + a, y, z - .02, x + a + .05, y + .60, z + .03, (.56, .40, .26, 1))
            s.box(x - .34, y + .56, z - .02, x + .39, y + .62, z + .03, (.56, .40, .26, 1))
            s.box(x, y + .06, z, x + .018, y + .56, z + .018, (.86, .80, .66, 1))
            s.drum(x + .01, y + .40, z, .05, .08, (.86, .66, .26, 1), 10, None, .03)

    def seam(self):
        """The first Seam: a crack across the salt with light in it."""
        r = random.Random(5)
        pts = [(hex_at((4, 0))[0] + i * .62 + r.uniform(-.16, .16), hex_at((5, 0))[1] - i * .88 + r.uniform(-.2, .2)) for i in range(11)]
        s = Soup()
        for w, col, y in ((.24, (.16, .12, .12, 1), .075), (.13, (.56, .86, .30, 1), .08), (.05, (.95, 1, .74, 1), .085)):
            for (a, b), (c, d) in zip(pts, pts[1:]):
                n = math.hypot(c - a, d - b)
                px, pz = -(d - b) / n * w, (c - a) / n * w
                s.quad((a - px, y, b - pz), (c - px, y, d - pz), (c + px, y, d + pz), (a + px, y, b + pz), col)
        s.node(self.tiles)

    @staticmethod
    def joins(a, b):
        """Road hexes side by side are one road, but it only runs onward: no short cuts across a corner."""
        return abs(a[0] - b[0]) == 1

    def tar(self, s, h, near):
        x, z = hex_at(h)
        y = HIGH.get(self.v.g.ground(h), 0) + .008
        for lift, w, col in ((0, .30, INK), (.004, .255, (.30, .285, .275, 1))):
            s.fan((x, y + lift, z), [(x + math.cos(math.pi * i / 8) * w, y + lift, z + math.sin(math.pi * i / 8) * w) for i in range(16)], col)
            for n in near:
                a, b = hex_at(n)
                dx, dz = (a - x) / 2, (b - z) / 2
                k = math.hypot(dx, dz)
                px, pz = -dz / k * w, dx / k * w
                s.quad((x - px, y + lift, z - pz), (x + px, y + lift, z + pz), (x + dx + px, y + lift, z + dz + pz), (x + dx - px, y + lift, z + dz - pz), col)
        for n in near:
            a, b = hex_at(n)
            dx, dz = (a - x) / 2, (b - z) / 2
            k = math.hypot(dx, dz)
            px, pz = -dz / k * .03, dx / k * .03
            for t0, t1 in ((.18, .45), (.68, .95)):
                s.quad((x + dx * t0 - px, y + .008, z + dz * t0 - pz), (x + dx * t0 + px, y + .008, z + dz * t0 + pz), (x + dx * t1 + px, y + .008, z + dz * t1 + pz), (x + dx * t1 - px, y + .008, z + dz * t1 - pz), (.88, .77, .40, 1))

    def dress(self, s, k, x, y, z, r):
        if k == 'U':
            for _ in range(4):
                a, b, hh = r.uniform(-.55, .35), r.uniform(-.5, .3), r.uniform(.14, .55)
                s.box(x + a, y, z + b, x + a + r.uniform(.14, .32), y + hh, z + b + r.uniform(.08, .24), (.60, .56, .51, 1))
        elif k == 'S':
            for _ in range(5):
                a, b, hh = r.uniform(-.6, .5), r.uniform(-.5, .5), r.uniform(.12, .5)
                s.drum(x + a, y, z + b, r.uniform(.05, .12), hh, (.26, .30, .40, 1), 5, (.62, .74, .84, 1), .02)
        elif k == 'G':
            for _ in range(6):
                a, b = r.uniform(-.6, .5), r.uniform(-.5, .5)
                s.drum(x + a, y, z + b, .05, r.uniform(.1, .34), (.62, .95, .42, 1), 6, (.88, 1, .70, 1), .08)
        elif k == 'M':
            for _ in range(3):
                a, b = r.uniform(-.65, .55), r.uniform(-.55, .5)
                if r.random() < .3:
                    s.drum(x + a, y, z + b, .03, r.uniform(.06, .16), (.50, .80, .36, 1), 6, (.80, 1, .62, 1), .05)
                else:
                    s.drum(x + a, y, z + b, r.uniform(.05, .14), r.uniform(.03, .09), (.46, .42, .32, 1), 6, None, .04)
        elif k == 'W':                                       # a piece of road in the air, with green light off it; set back, so that you stand in front of it
            for a in (-.55, .38):
                s.box(x + a, y, z + .26, x + a + .16, y + .46, z + .50, (.50, .48, .45, 1))
            s.box(x - .82, y + .46, z + .14, x + .74, y + .58, z + .66, (.62, .60, .56, 1))
            for i in range(12):
                a, l = -.78 + i * .125, .10 + .16 * ((i * 7) % 5) / 5
                s.box(x + a, y + .50 - l, z + .11, x + a + .03, y + .56, z + .14, (.30, .52, .30, 1))
                s.box(x + a - .01, y + .46 - l, z + .10, x + a + .04, y + .51 - l, z + .14, (.80, 1, .62, 1))
            for a, c in ((-.7, (.78, .72, .56, 1)), (-.2, (.52, .62, .54, 1)), (.3, (.74, .48, .30, 1))):
                s.box(x + a + .03, y + .58, z + .30, x + a + .06, y + .86, z + .33, INK)
                s.box(x + a + .32, y + .58, z + .30, x + a + .35, y + .86, z + .33, INK)
                s.quad((x + a, y + .86, z + .18), (x + a + .38, y + .86, z + .18), (x + a + .38, y + .94, z + .60), (x + a, y + .94, z + .60), c)
        elif k == 'X':
            self.hole(s, x, y, z, next((i for i, v in M['Seams'].items() if v['At'] == list(self.now)), None), r)
        elif k == 'Q':                                       # three steps down
            shut = (self.v.g.state.get('Cracks') or {}).get('relay', {}).get('Shut')
            dry = self.v.g.flag('capacitor')
            for i, (q, c) in enumerate(((.80, (.60, .54, .47, 1)), (.60, (.48, .43, .38, 1)), (.42, (.34, .31, .29, 1)), (.26, (.56, .54, .52, 1) if dry else (.24, .23, .23, 1) if shut else (.62, .95, .42, 1)))):
                s.fan((x, y + .012 + i * .004, z), [(x + math.cos(math.pi * j / 12) * q, y + .012 + i * .004, z + math.sin(math.pi * j / 12) * q * .86) for j in range(24)], c)
            for j in range(9):
                a = math.radians(20 + j * 40)
                s.box(x + math.cos(a) * .80 - .03, y, z + math.sin(a) * .70 - .03, x + math.cos(a) * .80 + .03, y + .20, z + math.sin(a) * .70 + .03, (.42, .36, .32, 1))
            s.box(x - .60, y, z + .50, x - .54, y + .95, z + .56, (.52, .34, .22, 1))
            s.box(x - .60, y + .89, z + .50, x + .22, y + .95, z + .56, (.52, .34, .22, 1))
            s.box(x + .10, y + .55, z + .52, x + .12, y + .89, z + .54, INK)
        elif k == 'N':
            for _ in range(4):
                a, b = r.uniform(-.65, .55), r.uniform(-.55, .5)
                s.drum(x + a, y, z + b, r.uniform(.05, .17), r.uniform(.04, .16), r.choice([(.44, .42, .44, 1), (.52, .50, .51, 1), (.82, .80, .80, 1)]), 6, None, .04)
        elif k == 'K':                                       # wagons round a fire, set back so that you stand in front of it
            for a, b, c, t in ((-.72, .30, (.58, .33, .22, 1), CREAM), (-.18, .50, (.38, .48, .52, 1), (.78, .72, .56, 1)), (.34, .28, (.40, .54, .32, 1), (.66, .70, .52, 1))):
                s.box(x + a, y + .05, z + b, x + a + .42, y + .22, z + b + .22, c)
                s.quad((x + a, y + .22, z + b), (x + a + .42, y + .22, z + b), (x + a + .42, y + .40, z + b + .12), (x + a, y + .40, z + b + .12), t)
            s.drum(x + .02, y, z + .22, .09, .26, (.95, .56, .18, 1), 6, (1, .90, .56, 1), .10)
        elif k == 'E':                                       # posts, wire, and a gap; the wire is down when you have been through
            for a in (-.80, -.54, .34, .60, .84):
                s.box(x + a, y, z + .30, x + a + .06, y + .62, z + .36, (.64, .61, .59, 1))
                s.box(x + a, y + .60, z + .16, x + a + .06, y + .66, z + .36, (.64, .61, .59, 1))
            for q in (.16, .34, .52):
                s.box(x - .80, y + q, z + .32, x - .48, y + q + .02, z + .34, INK)
                s.box(x + .34, y + q, z + .32, x + .90, y + q + .02, z + .34, INK)
            if not self.v.g.flag('fence-done'):
                s.box(x - .48, y + .12, z + .32, x + .34, y + .145, z + .34, (1, .82, .30, 1))
        elif k == 'Z':                                       # the lid of something, with one lamp in it
            for q, h0, h1, w0, w1 in ((0, 0, .34, .58, .34), (0, .34, 1.34, .20, .10)):
                s.drum(x, y + h0, z + .34, w0, h1 - h0, (.34, .32, .36, 1), 10, (.44, .42, .46, 1), w1)
            for q in (.62, .86, 1.10):
                s.drum(x, y + q, z + .34, .22, .04, (.44, .42, .46, 1), 10)
            for a in (-.16, .16):
                s.box(x + a - .012, y + 1.30, z + .33, x + a + .012, y + 1.62, z + .35, INK)
            if not self.v.g.flag('spire-done'):
                s.box(x - .05, y + .96, z + .16, x + .05, y + 1.08, z + .20, (1, .86, .50, 1))
        elif k == 'F':
            for _ in range(2):
                a, b = r.uniform(-.6, .5), r.uniform(-.5, .5)
                s.drum(x + a, y, z + b, r.uniform(.05, .13), r.uniform(.05, .13), (.56, .47, .38, 1), 6, None, .04)
        elif k == 'H':
            for a, b, c in ((-.5, .1, (.62, .36, .22, 1)), (.05, .35, (.58, .56, .52, 1)), (.2, -.3, (.36, .50, .52, 1)), (-.35, -.4, (.62, .36, .22, 1))):
                s.box(x + a, y, z + b, x + a + .36, y + .3, z + b + .26, c)
                s.quad((x + a - .03, y + .28, z + b - .04), (x + a + .39, y + .28, z + b - .04), (x + a + .39, y + .44, z + b + .3), (x + a - .03, y + .44, z + b + .3), (.42, .34, .29, 1))
            s.box(x + .52, y, z + .0, x + .56, y + .9, z + .04, INK)
            s.box(x + .48, y + .82, z - .04, x + .60, y + .96, z + .08, (1, .82, .42, 1))
        elif k == 'T':
            shut = not self.v.g.flag('toll-clear')
            for a in (-.68, .36):                            # a booth on either side of the lane and the bar across it, all behind whoever stands here
                s.box(x + a, y, z + .30, x + a + .32, y + .55, z + .56, (.66, .63, .60, 1))
                s.box(x + a - .05, y + .55, z + .25, x + a + .37, y + .62, z + .61, (.62, .36, .22, 1))
            s.box(x - .7, y, z + .72, x + .7, y + .62, z + .78, (.50, .49, .50, 1))
            if shut:
                for i in range(6):
                    s.box(x - .36 + i * .12, y + .28, z + .38, x - .24 + i * .12, y + .35, z + .44, (.80, .24, .16, 1) if i % 2 else CREAM)
        elif k == 'A':
            for _ in range(2):
                a, b = r.uniform(-.6, .5), r.uniform(-.5, .5)
                s.drum(x + a, y, z + b, r.uniform(.06, .16), r.uniform(.03, .09), (.92, .90, .86, 1), 6, None, .03)
        elif k == 'D':                                       # the same
            for a, b, c in ((-.6, .30, (.60, .33, .20, 1)), (-.05, .52, (.36, .47, .50, 1)), (-.72, .02, (.76, .60, .36, 1))):
                s.box(x + a, y, z + b, x + a + .5, y + .26, z + b + .24, c)
            for dx in (.1, .62):
                s.box(x + dx, y, z + .30, x + dx + .05, y + .95, z + .35, (.60, .33, .20, 1))
            s.box(x - .1, y + .95, z + .28, x + .82, y + 1.03, z + .37, (.60, .33, .20, 1))
            s.box(x + .28, y + .74, z + .24, x + .5, y + .95, z + .42, (1, .82, .42, 1))
        elif k == 'Y':
            for i in range(3):
                b = -.02 + i * .27
                s.box(x - .7, y, z + b, x + .7, y + .02, z + b + .04, (.42, .34, .30, 1))
                s.box(x - .5 + i * .3, y + .02, z + b - .05, x + .1 + i * .3, y + .24, z + b + .12, ((.50, .30, .22, 1), (.34, .40, .42, 1), (.42, .28, .22, 1))[i])
            s.box(x + .5, y, z + .3, x + .56, y + 1.0, z + .36, (.52, .30, .20, 1))
            s.box(x - .1, y + .94, z + .3, x + .66, y + 1.0, z + .36, (.52, .30, .20, 1))
        elif k == 'C':                                       # set back in its hex, so that whoever stands here is in front of it
            for dx in (-.5, .35):
                s.box(x + dx, y, z + .38, x + dx + .08, y + .62, z + .46, (.60, .57, .53, 1))
            s.box(x - .66, y + .62, z + .12, x + .56, y + .70, z + .72, (.72, .42, .28, 1))
            s.quad((x + .5, y + .68, z + .12), (x + .85, y, z + .12), (x + .85, y, z + .70), (x + .5, y + .68, z + .70), (.62, .36, .24, 1))
            s.box(x - .35, y, z + .20, x + .2, y + .34, z + .46, (.46, .30, .24, 1))
        elif k == 'L' and self.v.g.state['Map'] == 'salt':
            for a in (-.62, -.2, .22):
                s.box(x + a, y, z + .3, x + a + .38, y + .5, z + .42, (.92, .90, .87, 1))
            for a in (-.66, .56):
                s.box(x + a, y, z + .2, x + a + .16, y + .85, z + .36, (.97, .96, .93, 1))
                s.box(x + a + .02, y + .66, z + .17, x + a + .14, y + .78, z + .2, (1, .95, .66, 1))
            for a in (-.4, .05):
                s.drum(x + a + .15, y, z - .1, .15, .3, (.97, .96, .93, 1), 4, None, .02)
        elif k == 'L':
            s.box(x - .02, y, z + .6, x + .02, y + .7, z + .64, INK)
            s.box(x - .35, y + .5, z + .58, x + .35, y + .78, z + .62, (.36, .50, .52, 1))

    def point(self, ray):
        g = self.v.g
        p = ray(0.0)
        if p is None:
            return None
        h = min(g.hexes(), key=lambda c: (hex_at(c)[0] - p[0]) ** 2 + (hex_at(c)[1] - p[2]) ** 2)
        x, z = hex_at(h)
        return h if (x - p[0]) ** 2 + (z - p[2]) ** 2 < R * R else None

    def lines(self):
        """The hex you picked, the one under the pointer, and the way there."""
        g = self.v.g
        ex = self.fresh()
        if g.state['Mode'] != 'travel' or self.walk:
            return
        sel = tuple(g.state['Sel']) if g.state['Sel'] else None
        ps = g.paths()
        for h in ps:
            if 0 < ps[h][0] <= g.state['Steps']:
                x, y, z = self.spot(h)
                self.ring(ex, x, y + .015, z, (.98, .92, .72, .55), .93, .045)
        for h, col in ((self.hover, WHITE), (sel, (1, .80, .30, 1))):
            if h:
                x, y, z = self.spot(h)
                self.ring(ex, x, y + .02, z, col, .97, .09)
        go = sel or self.hover
        if go and go in ps:
            pr = g.preview(go)
            for i, h in enumerate(pr['path'][1:], 1):
                x, y, z = self.spot(h)
                ok = ps[h][0] <= g.state['Steps']
                Soup().drum(x, y + .02, z, .15, .05, (.96, .86, .52, 1) if ok else (.75, .34, .26, 1), 14).node(ex)

    @staticmethod
    def ring(parent, x, y, z, col, k, w):
        a, b = hex_rim(x, y, z, k), hex_rim(x, y, z, k - w)
        s = Soup()
        for i in range(6):
            j = (i + 1) % 6
            s.quad(a[i], a[j], b[j], b[i], col)
        s.node(parent, clear=True)

    def label(self, h):
        x, y, z = self.spot(h)
        return x, y + .1, z

    def update(self, dt):
        super().update(dt)
        me = self.pieces['me']
        if self.walk:
            goal = Vec3(*self.spot(self.walk[0]))
            d = goal - self.at
            step = dt * 5.2 * self.v.speed()
            if d.length() <= step or self.v.speed() > 50:
                self.at = goal
                self.walk.pop(0)
                if not self.walk:
                    self.sync()
            else:
                self.at += d.normalized() * step
        hop = abs(math.sin(self.t * 11)) * .1 if self.walk else 0
        me.np.setPos(self.at.x - .1, self.at.y + hop, self.at.z)
        me.ring.show()
        self.air.update(dt)
        x, z = max(-7.6, min(6.6, self.at.x + .3)), max(-2.6, min(2.6, self.at.z * .6))
        self.v.cam.goal((x + self.v.cam.pan[0], 0, z + self.v.cam.pan[1]), [13.2, 21.5][self.v.cam.high] * self.v.cam.zoom, [42, 62][self.v.cam.high], self.v.cam.spin)


# ---------------------------------------------------------------- the fight board
class Floor(Scene):
    """A fight board and everybody on it. Fight plays on it; Hall only looks at it."""
    kind, offset = 'fight', -.12

    def __init__(self, view, snap):
        super().__init__(view)
        self.snap = snap
        self.bd = B.Board(M['Boards'][snap['Board']]['Rows'])
        self.cx, self.cz = self.bd.w / 2, -self.bd.h / 2
        self.under = bool(M['Boards'][snap['Board']].get('Roof'))
        self.floor = M['Boards'][snap['Board']].get('Floor', '')
        self.crates, self.crate_at, self.friends = {}, {}, set()
        self.doors_np = self.hiss_np = None
        self.puffs = []
        self.cut = snap.get('Cut', False)
        self.names, self.hp = {}, {}
        self.goal, self.at = {}, {}
        self.build()
        sky = 'still' if self.under else (M['Fights'][snap['Key']].get('Sky') or view.g.state['Weather'])
        self.sky = sky
        self.air = Weather(self.v.sky, sky)
        self.board.setColorScale(*((1, .95, .88, 1) if self.floor == 'hall' else (.72, .80, .84, 1) if self.under else LIGHT[sky]))
        for a in snap.get('Allies', []):                     # friends of yours: they stand on the board, and are nobody's target
            self.put(a['Id'], 'standee_' + a['Standee'], 'other', 1, a['At'], a['Name'], [1, 1])
            self.friends.add(a['Id'])
        self.turn_doors(snap.get('Doors', []))
        self.hiss(snap.get('Hiss', []))
        for c in view.g.state['Party']:
            if c['Id'] in snap['Pos']:
                self.put(c['Id'], 'standee_' + c['Standee'], 'hero', 1, snap['Pos'][c['Id']], c['Name'], snap['Hp'][c['Id']])
                if snap['Hp'][c['Id']][0] <= 0:
                    self.pieces[c['Id']].tip = 1
        for x in snap['Foes']:
            if x['Id'] in snap['Pos']:
                self.put(x['Id'], 'standee_' + x['Standee'], 'foe', x['Size'], snap['Pos'][x['Id']], x['Name'], [x['Hp'], x['Max']])
                if x['Hp'] <= 0 or (x.get('Status') or {}).get('fled'):
                    self.pieces[x['Id']].tip = 1
        for k in snap.get('Crates', []):
            self.put_crate(k)
        self.tanks, self.ash, self.ash_y, self.ash_np = {}, snap.get('Ash', 0), -.2, None
        for k in snap.get('Tanks', []):
            self.put_tank(k)
        self.valve(snap.get('Valve', ''))
        if self.ash:
            self.rise(self.ash)
            self.ash_y = self.ash_to
        self.focus = None
        self.eyes()

    def turn_doors(self, cells):
        """The bulkheads where they now stand: ribbed plates on a rail, taller than you are."""
        if self.doors_np:
            self.doors_np.removeNode()
            self.doors_np = None
        self.bd = B.Board([''.join('P' if [x, y] in [list(c) for c in cells] else ch for x, ch in enumerate(row)) for y, row in enumerate(M['Boards'][self.snap['Board']]['Rows'])])
        if not cells:
            return
        s = Soup()
        for x, y in cells:
            x0, z0 = self.corner(x, y)
            s.box(x0 + .02, 0, z0 + .22, x0 + .98, .10, z0 + .78, (.26, .23, .23, 1))
            s.box(x0 + .02, .10, z0 + .30, x0 + .98, 1.50, z0 + .70, (.52, .47, .45, 1))
            for i in (.08, .34, .60, .84):
                s.box(x0 + i, .12, z0 + .25, x0 + i + .09, 1.46, z0 + .30, (.62, .56, .52, 1))
            s.box(x0, 1.46, z0 + .24, x0 + 1, 1.58, z0 + .76, (.72, .50, .28, 1))
            for i in range(4):
                s.quad((x0 + .04 + i * .24, .12, z0 + .245), (x0 + .16 + i * .24, .12, z0 + .245), (x0 + .24 + i * .24, .28, z0 + .245), (x0 + .12 + i * .24, .28, z0 + .245), (.90, .70, .20, 1))
        self.doors_np = s.node(self.root)
        self.doors_np.setY(-1.5)                             # they come up out of the floor

    def hiss(self, cells):
        """Where the steam comes next: every square of it hatched, and a ring round the grate. Colour is not the only sign."""
        if self.hiss_np:
            self.hiss_np.removeNode()
            self.hiss_np = None
        s = Soup()
        zone = {(x + a, y + b) for x, y in cells for a in (-1, 0, 1) for b in (-1, 0, 1)}
        for c in zone:
            if self.bd.inside(*c) and self.bd.tier(*c) == 0 and self.bd.at(*c) not in '#C':
                x0, z0 = self.corner(*c)
                s.quad((x0 + .03, .022, z0 + .03), (x0 + .97, .022, z0 + .03), (x0 + .97, .022, z0 + .97), (x0 + .03, .022, z0 + .97), (1, .97, .92, .30))
                for k in (.2, .5, .8):
                    s.quad((x0 + k - .16, .026, z0 + .12), (x0 + k - .11, .026, z0 + .12), (x0 + k + .16, .026, z0 + .88), (x0 + k + .11, .026, z0 + .88), (1, .97, .92, .85))
        for x, y in cells:
            a, _, z = self.stand((x, y))
            for i in range(20):
                p, q = 2 * math.pi * i / 20, 2 * math.pi * (i + 1) / 20
                s.quad(*((a + math.cos(t) * w, .05, z + math.sin(t) * w) for t, w in ((p, .40), (q, .40), (q, .52), (p, .52))), (1, .62, .24, .95))
            for i in range(3):
                s.drum(a - .22 + i * .22, .02, z, .06, .34 + .1 * (i % 2), (1, 1, 1, .55), 6, None, .11)
        if s.v:
            self.hiss_np = s.node(self.root, clear=True)

    def blow(self, cells):
        for x, y in cells:
            a, _, z = self.stand((x, y))
            for i in range(9):
                s, q = Soup(), .34 + .10 * (i % 3)
                s.drum(0, 0, 0, q, q * 1.5, (1, .99, .96, .62), 9, None, q * .7)
                n = s.node(self.root, clear=True)
                n.setPos(a + (i % 3 - 1) * .8, .1, z + (i // 3 - 1) * .8)
                self.puffs.append([n, 0.0, 1.6 + .5 * (i % 2)])

    def put_crate(self, k):
        """A crate stands on the board like a piece: it can be hauled, and it can be lost."""
        s = Soup()
        c, w = ((.80, .84, .82, 1), .46) if k['Core'] else ((.62, .45, .28, 1), .34)
        s.box(-w, 0, -.30, w, .50, .30, c)
        for x in (-w + .02, w - .10):
            s.box(x, 0, -.32, x + .08, .53, .32, dim(c, .72))
        s.box(-w - .02, .20, -.33, w + .02, .28, .33, dim(c, .72))
        if k['Core']:
            s.box(-.10, .50, -.10, .10, .56, .10, (.55, .90, .95, 1))
        n = self.root.attachNewNode('crate')
        s.node(n)
        self.crates[k['N']] = n
        self.crate_at[k['N']] = [Vec3(*self.stand(k['At'])), Vec3(*self.stand(k['At']))]
        n.setPos(*self.crate_at[k['N']][0])
        if k['Gone']:
            self.lose_crate(k['N'])

    def put_tank(self, k):
        """A rain tank stands on the deck. It empties, and then it is only in the way."""
        s = Soup()
        s.drum(0, 0, 0, .40, .95, (.44, .56, .56, 1), 18, (.28, .56, .62, 1))
        for y in (.14, .72):
            s.drum(0, y, 0, .415, .06, (.26, .24, .24, 1), 18)
        s.box(-.05, .2, -.46, .05, .30, -.38, (.72, .52, .28, 1))
        for a in (.6, 2.4, 4.4):
            s.box(math.cos(a) * .36 - .02, .5, math.sin(a) * .36 - .02, math.cos(a) * .36 + .02, 1.02, math.sin(a) * .36 + .02, (.34, .58, .32, 1))
            s.box(math.cos(a) * .36 - .035, 1.0, math.sin(a) * .36 - .035, math.cos(a) * .36 + .035, 1.07, math.sin(a) * .36 + .035, (.80, 1, .62, 1))
        n = self.root.attachNewNode('tank')
        s.node(n)
        n.setPos(*self.stand(k['At']))
        self.tanks[k['N']] = n
        if k['Gone']:
            self.dry_tank(k['N'])

    def dry_tank(self, n):
        self.tanks[n].setScale(1.05, .72, 1.05)
        self.tanks[n].setColorScale(.62, .54, .48, 1)

    def valve(self, how):
        """The wheel over the Seam. how: '', 'shut' or 'taken'."""
        at = M['Boards'][self.snap['Board']].get('Valve')
        if not at:
            return
        if getattr(self, 'wheel', None):
            self.wheel.removeNode()
        x, _, z = self.stand(at)
        s = Soup()
        s.drum(x, 0, z, .49, .18, (.34, .31, .30, 1), 20, {'shut': (.20, .19, .19, 1), 'taken': (.72, .70, .68, 1)}.get(how, (.86, 1, .62, 1)))
        s.drum(x, .18, z, .07, .52, (.44, .36, .30, 1), 10)
        n, y = 16, .72
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p = [(x + math.cos(a) * q, z + math.sin(a) * q) for a in (a0, a1) for q in (.33, .46)]
            s.quad((p[0][0], y, p[0][1]), (p[1][0], y, p[1][1]), (p[3][0], y, p[3][1]), (p[2][0], y, p[2][1]), (.78, .56, .30, 1))
            s.quad((p[1][0], y - .09, p[1][1]), (p[3][0], y - .09, p[3][1]), (p[3][0], y, p[3][1]), (p[1][0], y, p[1][1]), (.56, .38, .20, 1))
        for a in (0, math.pi / 2):
            dx, dz = math.cos(a) * .36, math.sin(a) * .36
            s.box(x - abs(dx) - .03, y - .05, z - abs(dz) - .03, x + abs(dx) + .03, y - .01, z + abs(dz) + .03, (.70, .48, .26, 1))
        if how != 'taken':                                   # the capacitor in its cradle
            s.box(x + .30, .18, z - .46, x + .52, .24, z - .24, (.30, .26, .25, 1))
            s.drum(x + .41, .24, z - .35, .09, .22, (.86, .64, .28, 1), 12, (1, .86, .50, 1))
        self.wheel = s.node(self.root)
        if self.lit:
            self.lit.setColorScale(*((.62, .60, .58, 1) if how == 'shut' else WHITE))

    def rise(self, n):
        """The ash comes up: to over the floor, then to over the terrace."""
        self.ash, self.ash_to = n, UP * n - .62
        if self.ash_np is None:
            w, h = self.bd.w / 2, self.bd.h / 2
            self.ash_np = Soup().quad((-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h), (1, 1, 1, .90), ((0, 0), (5, 0), (5, 3), (0, 3))).node(self.root, 'sq_ash', clear=True)
            self.ash_y = 0.02
            self.ash_np.setY(self.ash_y)

    def lose_crate(self, n):
        self.crates[n].setScale(1, .28, 1)
        self.crates[n].setColorScale(.5, .52, .42, 1)

    def haul(self, n, to):
        self.crate_at[n][1] = Vec3(*self.stand(to))

    def spark(self):
        """The wire has gone off: it lies slack from now on."""
        self.cut = True
        if self.wire:
            self.wire.removeNode()
        self.wire = self.lay_wire()

    def lay_wire(self):
        s = Soup()
        cells = [c for c in self.bd.cells() if self.bd.at(*c) == 'w']
        if not cells:
            return None
        for x, y in cells:
            a, _, z = self.stand((x, y))
            h = .03 if self.cut else .30
            s.box(a - .015, h, z - .5, a + .015, h + .03, z + .5, (.45, .42, .40, 1) if self.cut else (1, .82, .30, 1))
            s.box(a - .03, 0, z - .03, a + .03, .36, z + .03, (.30, .26, .25, 1))
            if not self.cut:
                s.box(a - .05, .34, z - .05, a + .05, .42, z + .05, (.92, .26, .18, 1))
        return s.node(self.root)

    def put(self, ident, name, side, size, pos, who, hp):
        p = Piece(self.root, name, side, 1.5 if size == 1 else 2.35, size)
        self.pieces[ident] = p
        self.names[ident], self.hp[ident] = who, list(hp)
        self.at[ident] = self.goal[ident] = Vec3(*self.stand(pos, size))
        p.np.setPos(*self.at[ident])

    def top(self, x, y):
        k = self.bd.at(x, y)
        return UP * (self.bd.tier(x, y) + (.5 if k in '/%' else 0))

    def slope(self, x, y):
        """The four corners of a ramp: near left, near right, far right, far left."""
        lo = self.bd.tier(x, y)
        a = [UP * (lo + 1) if self.bd.tier(x + dx, y + dy) == lo + 1 and self.bd.at(x + dx, y + dy) != '%' else UP * lo for dx, dy in ((-1, 0), (1, 0), (0, 1), (0, -1))]      # left, right, near, far
        return [max(a[0], a[2]), max(a[1], a[2]), max(a[1], a[3]), max(a[0], a[3])]

    def stand(self, pos, size=1):
        x, y = pos
        return x + size / 2 - self.cx, max(self.top(*c) for c in B.body((x, y), size)) + .01, -(y + size / 2) - self.cz

    def corner(self, x, y):
        return x - self.cx, -(y + 1) - self.cz

    def build(self):
        bd = self.bd
        self.board = self.root.attachNewNode('board')
        Soup().box(-bd.w / 2 - .5, -.6, -bd.h / 2 - .5, bd.w / 2 + .5, -.05, bd.h / 2 + .5, (.36, .25, .17, 1)).node(self.board)
        tops, s = {}, Soup()
        ground = {'salt': 'sq_salt', 'rail': 'sq_rail', 'mud': 'sq_mud', 'road': 'sq_mud', 'pit': 'sq_mud', 'scree': 'sq_scree', 'hall': 'sq_hall'}.get(self.floor)
        deck = {'road': 'sq_road', 'pit': 'sq_step', 'hall': 'sq_grate'}.get(self.floor)
        done = set()
        conc, r = (.60, .585, .57, 1), random.Random(8)
        for x, y in bd.cells():
            k = bd.at(x, y)
            x0, z0 = self.corner(x, y)
            x1, z1 = x0 + 1, z0 + 1
            f = 1.0 if (x + y) % 2 else .93
            name = {'^': deck or 'sq_deck', 'B': deck or 'sq_deck', '=': 'sq_rim', 'J': 'sq_grate', '*': 'sq_lit', 'v': 'sq_vent', '%': 'sq_ramp', '/': 'sq_ramp', 'g': 'sq_glass', 'r': 'sq_wet' if self.under else 'sq_roof'}.get(k, ('sq_wet' if self.under else ('sq_open' if (x * 7 + y * 3) % 3 else 'sq_open2')))
            if ground and name in ('sq_open', 'sq_open2', 'sq_wet'):
                name = ground
            t = tops.setdefault(name, Soup())
            c = (f, f, f, 1)
            if k in '/%':
                h = self.slope(x, y)
                t.quad((x0, h[0], z0), (x1, h[1], z0), (x1, h[2], z1), (x0, h[3], z1), c)
                g = (.42, .41, .40, 1)
                s.quad((x0, 0, z0), (x1, 0, z0), (x1, h[1], z0), (x0, h[0], z0), g)
                s.quad((x1, 0, z1), (x0, 0, z1), (x0, h[3], z1), (x1, h[2], z1), g)
                continue
            h = self.top(x, y)
            if k == 'J':                                         # the gantry: planks on posts, and you can see under it
                t.quad((x0, h, z0), (x1, h, z0), (x1, h, z1), (x0, h, z1), c)
                s.box(x0, h - .10, z0, x1, h - .004, z1, (.42, .30, .22, 1))
                for a in (.04, .88):
                    s.box(x0 + a, 0, z0 + .06, x0 + a + .08, h - .1, z0 + .14, (.34, .26, .22, 1))
                s.box(x0 + .02, h, z0 + .02, x0 + .05, h + .30, z0 + .05, (.34, .26, .22, 1))
                s.box(x0 + .02, h + .27, z0 + .02, x0 + .05, h + .30, z1, (.34, .26, .22, 1))
                continue
            t.quad((x0, h, z0), (x1, h, z0), (x1, h, z1), (x0, h, z1), c)
            if h:
                col = (.40, .29, .21, 1) if self.floor == 'hall' else (.24, .27, .36, 1) if k == 'g' else ((.50, .45, .40, 1) if k == '=' else (.44, .40, .36, 1)) if self.floor == 'pit' else conc
                s.box(x0, 0, z0, x1, h - .004, z1, col)
                if k in '^B' and bd.at(x, y + 1) not in '^/B':        # a rail stub on the lip, and rebar
                    s.box(x0 + .1, h - .2, z0 - .02, x0 + .9, h - .12, z0 + .01, (.78, .62, .20, 1))
            if k == '#' and self.floor == 'rail':                # a railcar, one square at a time
                c = [(.52, .30, .20, 1), (.34, .43, .45, 1), (.58, .46, .28, 1)][(y * 5) % 3]
                s.box(x0, .22, z0 + .06, x1, 1.42, z1 - .06, c)
                s.box(x0, 1.42, z0 + .02, x1, 1.52, z1 - .02, dim(c, .78))
                for i in (.12, .46, .80):
                    s.box(x0 + i, .24, z0 + .03, x0 + i + .06, 1.40, z0 + .06, dim(c, .72))
                for i in (.18, .66):
                    s.box(x0 + i, 0, z0 + .10, x0 + i + .20, .24, z1 - .10, (.16, .14, .14, 1))
            elif k == '#' and self.floor == 'hall':              # the wall of the hall: ribbed iron, and a lamp in every other bay
                far = y < bd.h / 2
                top = 2.1 if far else .55                       # the near side is cut away, so that you can see in
                s.box(x0, 0, z0, x1, top, z1, (.40, .35, .34, 1))
                for i in (.08, .44, .80):
                    s.box(x0 + i, 0, z0 - .05, x0 + i + .12, top + .04, z0, (.50, .43, .40, 1))
                s.box(x0 - .03, top, z0 - .05, x1 + .03, top + .08, z1 + .03, (.56, .40, .26, 1))
                if far and (x + y) % 2:
                    s.box(x0 + .24, 1.1, z0 - .08, x0 + .42, 1.4, z0 - .02, (1, .82, .46, 1))
            elif k == '#' and self.floor == 'scree':             # a fence post, leaning out at the top, with wire to the next one
                s.box(x0 + .38, 0, z0 + .35, x0 + .62, 1.7, z0 + .60, (.66, .63, .60, 1))
                s.box(x0 + .38, 1.62, z0 + .35, x0 + .98, 1.80, z0 + .60, (.60, .57, .55, 1))
                s.box(x0 + .20, 0, z0 + .02, x0 + .80, .34, z1 - .02, (.54, .51, .50, 1))
                for q in (.55, .85, 1.15, 1.45):
                    s.box(x0 + .49, q, z0, x0 + .51, q + .025, z1, (.20, .18, .18, 1))
            elif k == 'C' and (x, y) not in done:                # the console: two squares by two, three levers, one chair
                done |= {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
                a, b = x0, z0 - 1
                s.box(a + .10, 0, b + .20, a + 1.90, .62, b + 1.80, (.46, .33, .24, 1))
                s.quad((a + .04, .62, b + .14), (a + 1.96, .62, b + .14), (a + 1.96, .86, b + 1.86), (a + .04, .86, b + 1.86), (.60, .44, .30, 1))
                for i, c in enumerate(((.80, .26, .18, 1), (.86, .66, .26, 1), (.36, .56, .62, 1))):
                    u = a + .52 + i * .48
                    s.box(u - .03, .70, b + 1.0, u + .03, 1.12 - i * .05, b + 1.06, (.24, .21, .20, 1))
                    s.box(u - .07, 1.10 - i * .05, b + .96, u + .07, 1.22 - i * .05, b + 1.10, c)
                for i in range(5):
                    s.box(a + .30 + i * .30, .665, b + .34, a + .48 + i * .30, .70, b + .50, (.92, .88, .76, 1))
                s.box(a + .70, 0, b - .10, a + 1.30, .30, b + .06, (.30, .22, .18, 1))
            elif k == 'C':
                pass
            elif k == '#':
                s.box(x0, 0, z0, x1, 1.55, z1, (.68, .65, .61, 1))
                s.box(x0 - .05, 1.55, z0 - .05, x1 + .05, 1.66, z1 + .05, (.62, .36, .22, 1))
                for i in range(5):
                    s.quad((x0 + i * .2, .06, z0 - .006), (x0 + i * .2 + .1, .06, z0 - .006), (x0 + i * .2 + .2, .26, z0 - .006), (x0 + i * .2 + .1, .26, z0 - .006), (.84, .66, .16, 1))
                s.box(x0 + .2, .75, z0 - .02, x1 - .2, 1.2, z0, (.20, .24, .28, 1))
            elif k == 'H' and (x, y) not in done:                # the hauler: two squares by two
                done |= {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
                self.hauler(s, x0, z0 - 1)
            elif k == 'H':
                pass
            elif k == 'P':
                s.drum(x0 + .5, 0, z0 + .5, .47, 1.9 if not self.under else 2.0, (.62, .60, .58, 1) if not self.under else (.52, .36, .30, 1), 12)
                s.box(x0 + .02, 1.9, z0 + .02, x1 - .02, 2.1, z1 - .02, (.56, .54, .53, 1))
            elif k == 'c':
                c = r.choice([(.58, .30, .18, 1), (.36, .46, .48, 1), (.62, .50, .28, 1)])
                s.box(x0 + .04, .10, z0 + .16, x1 - .04, .42, z1 - .16, c)
                s.box(x0 + .24, .42, z0 + .2, x1 - .2, .70, z1 - .2, (c[0] * .85, c[1] * .85, c[2] * .85, 1))
                s.box(x0 + .28, .46, z0 + .185, x1 - .24, .65, z0 + .2, (.14, .15, .18, 1))
                for a in (.2, .8):
                    for b in (.12, .80):
                        s.drum(x0 + a, 0, z0 + b, .11, .2, (.14, .12, .12, 1), 8)
            elif k in 'bB':
                s.box(x0 + .03, h, z0 + .30, x1 - .03, h + .58, z1 - .30, (.60, .57, .53, 1))
                s.box(x0 + .03, h + .58, z0 + .26, x1 - .03, h + .64, z1 - .26, (.70, .67, .62, 1))
        s.node(self.board)
        self.lit = None
        for name, t in tops.items():
            n = t.node(self.board, name)
            if name == 'sq_lit':
                self.lit = n
        roofs = Soup()                                       # a sheet of tin you can see through, on posts
        for x, y in bd.cells():
            if bd.roofed(x, y) and not self.under:
                x0, z0 = self.corner(x, y)
                roofs.quad((x0, 1.95, z0), (x0 + 1, 1.95, z0), (x0 + 1, 1.95, z0 + 1), (x0, 1.95, z0 + 1), (.74, .46, .30, .20))
        if roofs.v:
            roofs.node(self.board, clear=True)
        n = card(self.board, 'mote', .01, .01)
        n.hide()
        self.wire = self.lay_wire()

    @staticmethod
    def hauler(s, x, z):
        """A Saltpan armoured hauler from above: cab, stacked plate, eight wheels, one good lamp."""
        red, plate, dark = (.62, .27, .17, 1), (.52, .47, .43, 1), (.13, .11, .11, 1)
        for a in (.12, .62, 1.12, 1.62):
            for b in (.0, 1.82):
                s.box(x + a, 0, z + b, x + a + .34, .42, z + b + .18, dark)
        s.box(x + .04, .22, z + .10, x + 1.96, .62, z + 1.90, plate)
        s.box(x + .06, .62, z + .14, x + .66, 1.36, z + 1.86, red)
        s.box(x + .02, .86, z + .26, x + .07, 1.20, z + 1.74, (.20, .25, .30, 1))
        s.box(x + .10, 1.36, z + .24, x + .60, 1.44, z + 1.76, dim(red, .8))
        for i in range(3):
            a = x + .76 + i * .40
            s.box(a, .62, z + .16, a + .34, 1.16 - (i % 2) * .16, z + 1.84, dim(plate, 1.0 - i * .08))
            s.box(a + .02, .70, z + .12, a + .30, .78, z + .16, (.82, .66, .22, 1))
        s.box(x - .02, .48, z + .34, x + .06, .64, z + .54, (1, .93, .62, 1))
        s.box(x - .02, .48, z + 1.46, x + .06, .64, z + 1.66, (.25, .22, .20, 1))
        for b in (.30, 1.62):
            s.drum(x + .72, .62, z + b, .06, 1.05, dark, 8)

    # ------------------------------------------------ the changing part: squares, paths, shields, eyes
    def square(self, soup, cell, col, pad=.05, y=.016):
        x0, z0 = self.corner(*cell)
        if self.bd.at(*cell) in '/%':
            h = self.slope(*cell)
        else:
            h = [self.top(*cell)] * 4
        soup.quad((x0 + pad, h[0] + y, z0 + pad), (x0 + 1 - pad, h[1] + y, z0 + pad), (x0 + 1 - pad, h[2] + y, z0 + 1 - pad), (x0 + pad, h[3] + y, z0 + 1 - pad), col)

    def edge(self, soup, cell, col, w=.07, y=.02):
        x0, z0 = self.corner(*cell)
        h = self.top(*cell) + y
        for a, b, c, d in ((0, 0, 1, w), (0, 1 - w, 1, 1), (0, 0, w, 1), (1 - w, 0, 1, 1)):
            soup.quad((x0 + a, h, z0 + b), (x0 + c, h, z0 + b), (x0 + c, h, z0 + d), (x0 + a, h, z0 + d), col)

    def eyes(self, live=True):
        """Blue squares to walk, amber to run, red where somebody holds a shot, and what the pointer says."""
        g = self.v.g
        ex = self.fresh()
        f = g.state['Fight']
        self.look = None
        for i, p in self.pieces.items():
            p.ring.hide()
        if not f or not live:
            return
        s, red = Soup(), Soup()
        me = g.hero(f['Active'])
        for who, cells in f['Watch'].items():
            foe = g.hero(who) is None
            for c in cells:
                if foe:
                    self.square(red, c, (.86, .18, .12, .17), .0, .012)
            x, y, z = self.stand(f['Pos'][who])
        if me is not None and me['Hp']['cur'] > 0:
            self.pieces[me['Id']].ring.show()
            blue, amber = B.stops(g.reach_of(me)), B.stops(g.reach_of(me, True))
            for c in amber:
                if c in blue:
                    self.square(s, c, (.30, .58, .95, .30))
                    self.edge(s, c, (.36, .64, 1, .55), .05)
                else:                                        # amber squares are also hatched: colour is never the only sign
                    self.square(s, c, (.95, .62, .16, .17))
                    x0, z0 = self.corner(*c)
                    if self.bd.at(*c) not in '/%':
                        h = self.top(*c) + .02
                        for k in (.3, .7):
                            s.quad((x0 + k - .16, h, z0 + .3), (x0 + k - .1, h, z0 + .3), (x0 + k + .16, h, z0 + .7), (x0 + k + .1, h, z0 + .7), (.95, .62, .16, .5))
            if isinstance(self.hover, tuple):
                self.look = g.look_at(self.hover)
                if self.look:
                    for c in self.look['path'][1:]:
                        x, y, z = self.stand(c)
                        s.drum(x, y + .01, z, .11, .04, (1, .95, .80, 1), 10)
                    self.edge(s, self.hover, (1, 1, 1, .95))
                    x, y, z = self.stand(self.hover)
                    for ident, pct, _ in self.look['hits']:
                        a = self.at[ident]
                        n = 9
                        for i in range(1, n):
                            k = i / n
                            px, py, pz = x + (a.x - x) * k, y + .7 + (a.y + .5 - y - .7) * k, z + (a.z - z) * k
                            s.box(px - .03, py - .03, pz - .03, px + .03, py + .03, pz + .03, (.98, .90, .60, 1))
        if red.v:
            red.node(ex, clear=True)
        if s.v:
            s.node(ex, clear=True)
        if isinstance(self.hover, str) and self.hover in self.pieces:
            self.pieces[self.hover].ring.show()

    def point(self, ray):
        """A standing piece first, then the square under the pointer."""
        best = None
        p = ray(.74)                                         # the console is a table: pointing at its top is pointing at it, not at the floor behind (Dexter)
        if p is not None:
            x, y = int(math.floor(p[0] + self.cx)), int(math.floor(-(p[2] + self.cz)))
            if self.bd.inside(x, y) and self.bd.at(x, y) == 'C':
                return x, y
        for tier in (UP * 2, UP * 1.5, UP, UP / 2, 0.0):
            p = ray(tier)
            if p is None:
                continue
            x, y = int(math.floor(p[0] + self.cx)), int(math.floor(-(p[2] + self.cz)))
            if self.bd.inside(x, y) and abs(self.top(x, y) - tier) < .3:
                best = (x, y)
                break
        return best

    def body_at(self, sx, sy):
        """The piece whose card is under this point of the screen."""
        got = []
        for i, p in self.pieces.items():
            if p.tip:
                continue
            a = self.at[i]
            foot, head = self.v.screen((a.x, a.y, a.z)), self.v.screen((a.x, a.y + p.h * .95, a.z))
            if foot and head:
                h = max(.02, head[1] - foot[1])
                if foot[1] - h * .1 <= sy <= head[1] and abs(sx - foot[0]) < h * .30 * (1 if p.size == 1 else 1.3):
                    got.append((a.z, i))
        return min(got)[1] if got else None

    def moving(self):
        return any((self.goal[i] - self.at[i]).length() > .01 for i in self.pieces)

    def at_height(self, far, y, z, want):
        """The camera's look-at z that puts a point of the board (height y, depth z) at a height on the screen (-.5 to .5)."""
        p, t = math.radians(38), 2 * want * math.tan(math.radians(camera.perspective_lens.getVfov()) / 2)
        sn, cs, dy = math.sin(p), math.cos(p), y - 2.0
        return z - (t * (far - dy * sn) - dy * cs) / (sn - t * cs)

    def front(self, far):
        return self.at_height(far, 0, -self.bd.h / 2, -.325)

    def rear(self, far, z, y=0.0):
        return self.at_height(far, 1.9 + max(0, y - UP), z, .36)

    def update(self, dt):
        super().update(dt)
        for i, p in self.pieces.items():
            d = self.goal[i] - self.at[i]
            step = dt * 8.5 * self.v.speed()
            self.at[i] = Vec3(self.goal[i]) if d.length() <= step else self.at[i] + d.normalized() * step
            x, y, z = self.at[i]
            if d.length() > .01:
                y += abs(math.sin(self.t * 16)) * .08
            if p.lunge:
                to, t0 = p.lunge
                k = (self.t - t0) * 4.5 * min(6, self.v.speed())
                if k >= 1:
                    p.lunge = None
                else:
                    v = self.at[to] - self.at[i]
                    m = math.sin(k * math.pi) * .42 / max(1, v.length())
                    x, z = x + v.x * m, z + v.z * m
            p.np.setPos(x, y, z)
        for n, (a, b) in self.crate_at.items():
            d = b - a
            step = dt * 4.5 * self.v.speed()
            self.crate_at[n][0] = Vec3(b) if d.length() <= step else a + d.normalized() * step
            self.crates[n].setPos(*self.crate_at[n][0])
        if self.doors_np and self.doors_np.getY() < 0:
            self.doors_np.setY(min(0, self.doors_np.getY() + dt * 3.2 * self.v.speed()))
        if self.hiss_np:
            self.hiss_np.setAlphaScale(.72 + .28 * math.sin(self.t * 7))
        for p in self.puffs[:]:
            p[1] += dt * self.v.speed()
            k = p[1] / .9
            if k >= 1:
                p[0].removeNode()
                self.puffs.remove(p)
            else:
                p[0].setY(.1 + p[2] * k)
                p[0].setScale(1 + k * .9)
                p[0].setAlphaScale(1 - k)
        if self.ash_np and self.ash_y < self.ash_to:
            self.ash_y = min(self.ash_to, self.ash_y + dt * .7 * self.v.speed())
            self.ash_np.setY(self.ash_y)
        self.air.update(dt)
        cam = self.v.cam
        f = self.at.get(self.focus) if self.focus else None
        if f is None:
            f = Vec3(0, 0, 0)
        foes = [self.at[i] for i, p in self.pieces.items() if p.side == 'foe' and not p.tip]
        if foes and self.pieces.get(self.focus) and self.pieces[self.focus].side == 'hero':      # look past the hero, toward the trouble
            n = min(foes, key=lambda q: (q - f).length())
            f = f + (n - f) * .42
        lim, hi = self.bd.w / 2 - 3, cam.high
        x = max(-lim, min(lim, f.x * (.35 if hi else .85)))
        z = max(-self.bd.h / 2 + 2, min(self.bd.h / 2 - 2, f.z * (.2 if hi else .6))) - (.4 if hi else .5)
        far = [13.4, 16.4][hi]
        up = [self.at[i].x for i, p in self.pieces.items() if not p.tip]
        if up and foes and not hi:                           # everyone standing is in the picture, clear of the name plates on the left
            far = max(13.0, min(21.0, (max(up) - min(up) + 1.2) / .76))
            last = max((self.at[i] for i, p in self.pieces.items() if not p.tip), key=lambda q: q.z + q.y)
            back, tall = last.z, last.y
            while far < 22 and self.front(far) < self.rear(far, back, tall):
                far += .4
            z = min(max(z, self.rear(far, back, tall)), self.front(far))      # nothing on the board hides behind the bar, and nobody loses a head at the top
            x = (max(up) + min(up)) / 2 - .065 * far
        cam.goal((x + cam.pan[0], 2.0, z + cam.pan[1]), far * cam.zoom, [38, 60][hi], cam.spin)


class Fight(Floor):
    """The board while there is a fight on it."""


class Hall(Floor):
    """The Spire Floor when it is over: the same room, the same people where they stood, and the console in the middle. Dexter, by hand on 0.4.0: the
    Governor said "THEN I AM OFF SHIFT", and it was read outside, on the map, beside a picture of a dog on a hill."""
    offset = .34

    def __init__(self, view, snap):
        super().__init__(view, snap)
        for x in snap['Foes']:
            if snap.get('Relieved') and x['Hp'] > 0 and x['Id'] in self.pieces:      # nobody fell: they put their lamps down
                self.pieces[x['Id']].tip, self.pieces[x['Id']].rest = 0, True
        x, y = M['Boards'][snap['Board']]['Console']
        self.look_at = (x + .3 - self.cx, 1.0, -(y + 1) - self.cz)

    def eyes(self, live=True):
        pass

    def point(self, ray):
        return None

    def body_at(self, sx, sy):
        return None

    def update(self, dt):
        super().update(dt)
        x, y, z = self.look_at
        self.v.cam.goal((x, y, z - .3), 13.5, 27, math.sin(self.t * .16) * 9)

