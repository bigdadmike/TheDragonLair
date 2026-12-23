"""sound.py - music, weather and noises. It can fail in every way a PC can fail at sound, and the game goes on without it.

Music fades from one tune to the next; the weather has a bed of its own under it. All of it is made by tools/make_sound.py."""
import os
import random

from .common import HERE

DIR = os.path.join(HERE, 'sound')
FADE = 1.6                                                  # seconds from one tune to the next
MUSIC = {'title': 'mus_title', 'hollow': 'mus_hollow', 'glass': 'mus_road', 'salt': 'mus_salt', 'limewash': 'mus_limewash', 'saltpan': 'mus_saltpan', 'fight': 'mus_fight', 'big': 'mus_canopy', 'seam': 'mus_seam', 'garden': 'mus_garden', 'basin': 'mus_basin', 'camp': 'mus_camp', 'crown': 'mus_rise', 'hall': 'mus_hall'}
QUIET = {'hiss': .7, 'step': .5, 'click': .55, 'page': .7}


class Sound:
    def __init__(self, base, music=.7, noise=.8):
        self.base, self.music, self.noise = base, music, noise
        self.ok = bool(getattr(base, 'loader', None)) and os.path.isdir(DIR)
        self.now, self.bed, self.old, self.got = None, None, [], {}
        self.playing, self.sky = '', ''

    def _load(self, name, music=False):
        if name in self.got:
            return self.got[name]
        s = None
        try:
            from panda3d.core import Filename
            p = os.path.join(DIR, name + '.ogg')
            if self.ok and os.path.exists(p):
                f = Filename.fromOsSpecific(p)
                s = self.base.loader.loadMusic(f) if music else self.base.loader.loadSfx(f)
                if s is not None and not s.length() > 0:
                    s = None                                 # no sound device: Panda hands back a silent stand-in
        except Exception:                                    # a broken driver is no reason to stop the game
            s = None
        self.got[name] = s
        return s

    def play(self, name, vol=1.0, rate=0.0):
        """A noise, once. rate: how far it may wander, so that ten footsteps are not one footstep ten times."""
        if self.noise <= 0:
            return
        s = self._load(name)
        if s:
            try:
                s.setPlayRate(1 + random.uniform(-rate, rate))
                s.setVolume(self.noise * vol * QUIET.get(name, 1.0))
                s.play()
            except Exception:
                self.got[name] = None

    def tune(self, key):
        """Change the music. The one that was on fades out under it."""
        if key == self.playing:
            return
        self.playing = key
        s = self._load(MUSIC.get(key, ''), True) if key else None
        if self.now and self.now[0] is not s:
            self.old.append([self.now[0], self.now[1]])
        self.old = [o for o in self.old if o[0] is not s]
        self.now = None
        if s:
            s.setLoop(True)
            s.setVolume(0)
            s.play()
            self.now = [s, 0.0]

    def weather(self, key):
        """The sky's own noise: still, dust, ash, acid, or '' under a roof."""
        if key == self.sky:
            return
        self.sky = key
        s = self._load('amb_' + key) if key else None
        if self.bed and self.bed[0] is not s:
            self.old.append([self.bed[0], self.bed[1]])
        self.old = [o for o in self.old if o[0] is not s]
        self.bed = None
        if s:
            s.setLoop(True)
            s.setVolume(0)
            s.play()
            self.bed = [s, 0.0]

    def update(self, dt):
        k = dt / FADE
        for x, top in ((self.now, self.music * .55), (self.bed, self.noise * .6)):
            if x:
                x[1] = min(top, x[1] + k * top) if x[1] < top else max(top, x[1] - k)
                x[0].setVolume(x[1])
        for x in self.old[:]:
            x[1] -= k * .6
            if x[1] <= 0:
                x[0].stop()
                self.old.remove(x)
            else:
                x[0].setVolume(x[1])
