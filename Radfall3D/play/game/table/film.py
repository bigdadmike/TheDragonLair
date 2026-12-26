"""film.py - the pictures between the pictures: a loading screen while a scene is laid out, and the drawn scenes (the opening, Act 2, the first
Seam), a slow eye moving over the studio's own comic art with a caption under it. Any key or click goes on; Esc leaves."""
import random

from panda3d.core import CardMaker, TextureStage, TransparencyAttrib
from ursina import window

from .common import M
from .draw import CREAM, GOLD, INK, PAPER, RUST, Words, find_art, measure, paper, tex

SHOT, CROSS = 6.0, .7                                       # seconds a picture stays, and to pass from one to the next
LAST = []                                                    # the tips already shown, so that none comes round again at once
HOLD, FADE = 1.7, .35                                       # a loading screen: at least this long, unless you click


class Eye:
    """A picture in a frame, looked at through a window that can move and close in."""
    def __init__(self, parent, name, x, y, w, h):
        t = tex(name)
        cm = CardMaker('eye')
        cm.setFrame(x, x + w, y - h, y)
        self.np = parent.attachNewNode(cm.generate())
        self.np.setTexture(t, 1)
        self.np.setTwoSided(True)
        self.np.setTransparency(TransparencyAttrib.MAlpha)
        a, f = t.getOrigFileXSize() or t.getXSize(), t.getOrigFileYSize() or t.getYSize()
        k = (a / max(1, f)) / (w / h)                        # wider or taller than its frame
        self.u, self.v = min(1, 1 / k), min(1, k)

    def at(self, cx, cy, zoom):
        u, v = self.u / zoom, self.v / zoom
        s = TextureStage.getDefault()
        self.np.setTexScale(s, u, v)
        self.np.setTexOffset(s, max(0, min(1 - u, cx - u / 2)), max(0, min(1 - v, 1 - cy - v / 2)))
        return self


class Cover:
    """The loading screen. then: what to do once it is on the glass."""
    def __init__(self, layer, key, then, fast, act=1):
        self.np, self.then, self.fast = layer.attachNewNode('cover'), then, fast
        self.frames, self.t, self.out = 0, 0.0, False
        self.np.setTransparency(TransparencyAttrib.MAlpha)
        a = window.aspect_ratio
        pic, title = M['Loading'].get(key, M['Loading']['table'])
        paper(self.np, -a / 2 - .1, .56, a + .2, 1.12, (.105, .082, .072, 1), None, shadow=0)
        if find_art(pic):
            back = Eye(self.np, pic, -a / 2, .5, a, 1.0).at(.5, .5, 1.25)
            back.np.setColorScale(.20, .17, .155, 1)
            h = .74
            w = min(a * .52, h * 1.28)
            n = self.np.attachNewNode('page')
            n.setPos(-a / 2 + .07 + w / 2, 0, 0)
            n.setR(-1.4)
            paper(n, -w / 2 - .022, h / 2 + .022, w + .044, h + .044, PAPER, INK, .003, .006, .012)
            paper(n, -w / 2 - .004, h / 2 + .004, w + .008, h + .008, INK, None, r=.002, shadow=0)
            self.eye = Eye(n, pic, -w / 2, h / 2, w, h).at(.5, .45, 1.0)
            x = -a / 2 + .07 + w + .085
        else:
            self.eye, x = None, -.4
        room = a / 2 - x - .06
        size = .075
        while measure(title, size)[0] > room and size > .034:
            size -= .003
        t = Words(self.np, title, x, .20, size, (.95, .60, .30, 1), room, bold=True)
        paper(self.np, x, .20 - t.h - .012, min(room, .30), .006, GOLD, None, r=.001, shadow=0)
        lines = M['LoadTips'] + (M['LoadTips4'] if act >= 4 else [])          # what is up the hill is not told before the hill
        tip = random.choice([s for s in lines if s not in LAST] or lines)
        LAST.append(tip)
        del LAST[:-max(1, len(lines) - 2)]
        Words(self.np, tip, x, .20 - t.h - .050, .030, CREAM, room)
        Words(self.np, 'Click to go on', x, -.40, .020, (.66, .60, .54, 1))

    def update(self, dt, busy=False):
        """False when it has gone."""
        self.frames += 1
        if self.frames == 3:                                 # the picture is on the glass now: lay the table behind it
            f, self.then = self.then, None
            f()
            return True
        if self.frames < 5:
            return True
        self.t += min(dt, .05)
        if self.eye:
            self.eye.at(.5, .45, 1 + .05 * min(1, self.t / 3))
        if not self.out and (self.t > HOLD or self.fast):
            self.out, self.t = True, 0.0
        if self.out:
            self.np.setAlphaScale(max(0, 1 - self.t / FADE))
            if self.t >= FADE:
                self.np.removeNode()
                return False
        return True

    def skip(self):
        if self.then is None and not self.out:
            self.out, self.t = True, 0.0


class Film:
    """A drawn scene: pictures, a moving eye, captions."""
    def __init__(self, layer, key):
        self.np, self.key = layer.attachNewNode('film'), key
        self.shots = [s for s in M['Scenes'][key]['Shots'] if find_art(s[0])]
        self.music = M['Scenes'][key].get('Music', '')
        self.i, self.t, self.now, self.old = -1, 0.0, None, None
        self.a = window.aspect_ratio
        paper(self.np, -self.a / 2 - .1, .56, self.a + .2, 1.12, (.05, .04, .035, 1), None, shadow=0)
        self.next()
        # 0.4.9 (P1_GEM-749): render skip cue above stage layer (74) and below curtain (80)
        cue = 'Press Esc to skip   |   Click or Space: next'
        cw, ch = measure(cue, .019)
        cx, cy = self.a / 2 - cw - .052, -.452
        pill = self.np.attachNewNode('skip_cue')
        pill.setDepthTest(False)
        pill.setDepthWrite(False)
        pill.setBin('fixed', 76)
        pill.setTwoSided(True)
        paper(pill, cx, cy, cw + .034, ch + .018, (.08, .07, .06, .88), GOLD, .002, .006, 0)
        Words(pill, cue, cx + .017, cy - .007, .019, CREAM)

    def next(self):
        """The next picture, or False when that was the last."""
        self.i, self.t = self.i + 1, 0.0
        if self.old:
            self.old[0].removeNode()
        self.old = self.now
        if self.i >= len(self.shots):
            return False
        a, (pic, move, words) = self.a, self.shots[self.i]
        n = self.np.attachNewNode('shot')
        n.setTransparency(TransparencyAttrib.MAlpha)
        back = Eye(n, pic, -a / 2, .5, a, 1.0)
        back.np.setColorScale(.26, .22, .20, 1)
        t = tex(pic)
        tw, th = measure(words, .030, min(a - .3, 1.18))
        y = .455
        h = y - (-.318 + (th - .04) / 2) - .012                  # the picture ends where its words begin: what is drawn at its foot is not under them
        w = min(a - .10, h * max(.86, min(1.75, 1.12 * t.getXSize() / max(1, t.getYSize()))))
        paper(n, -w / 2 - .016, y + .016, w + .032, h + .032, PAPER, INK, .003, .004, .012)
        eye = Eye(n, pic, -w / 2, y, w, h)
        paper(n, -tw / 2 - .035, -.318 + (th - .04) / 2, tw + .07, th + .040, (.98, .94, .80, 1), INK, .003, .003, .008)
        Words(n, words, 0, -.334 + (th - .04) / 2, .030, INK, min(a - .3, 1.18), 'c')
        self.now = (n, eye, back, move)
        self.draw()
        return True

    def draw(self):
        n, eye, back, m = self.now
        k = min(1, self.t / SHOT)
        k = k * k * (3 - 2 * k)
        x, y, z = (m[i] + (m[i + 3] - m[i]) * k for i in range(3))
        eye.at(x, y, z)
        back.at(x, y, 1.3)
        n.setAlphaScale(min(1, self.t / CROSS) if self.i else min(1, self.t / .4))

    def update(self, dt):
        if self.now is None:                                 # no picture of it was found: it is over before it starts (the window stopped on the first frame)
            self.np.removeNode()
            return False
        self.t += min(dt, .1)
        if self.t > CROSS and self.old:
            self.old[0].removeNode()
            self.old = None
        if self.t > SHOT:
            return self.go()
        self.draw()
        return True

    def go(self):
        if self.next():
            return True
        self.np.removeNode()
        return False

    def drop(self):
        self.np.removeNode()
