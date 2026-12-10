"""POP-05 (NetRunner 12-09): Children of the Rift's sound, PC and browser. The sounds are our own (tools/make_sounds.py).
  - the browser plays .ogg; the PC plays .ogg, or .wav if .ogg is missing
  - a browser will not play a sound before the player's first tap, so the mixer starts on the first key or click (wake())
  - N toggles Sound (kept in saves/settings.json beside Motion); no sound device at all = silent, never an error
What plays: the die (and a chime on a natural 20, a sour buzz on a natural 1, when the die stops), a hit on a foe, the crew
hit, someone down, into and out of a dive, the Breach, a pull at the node, a soft tick on a choice."""
import json
import os

import pygame

SPIN = 0.7          # play.py's die spins this long; the 20 / 1 sound waits for it


class Sfx(object):
    def __init__(self, folder, settings_folder):
        self.folder = folder
        self.path = os.path.join(settings_folder, 'settings.json')
        self.on = True
        try:
            self.on = bool(json.load(open(self.path, encoding='utf-8')).get('Sound', True))
        except Exception:
            pass
        self.ready = False
        self.failed = False
        self.sounds = {}
        self.later = []         # [seconds left, name]

    def wake(self):
        """First key or click: start the mixer (the browser allows it now)."""
        if self.ready or self.failed:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 2, 512)
            for f in sorted(os.listdir(self.folder)):
                name, ext = os.path.splitext(f)
                if ext == '.ogg' or (ext == '.wav' and name not in self.sounds):
                    self.sounds[name] = pygame.mixer.Sound(os.path.join(self.folder, f))
            for name, s in self.sounds.items():
                s.set_volume(0.5 if name in ('click', 'die') else 0.8)
            self.ready = True
        except Exception as e:        # no audio device, or the browser said no: play on in silence
            self.failed = True
            print('sound: off (%s)' % e)

    def toggle(self):
        self.on = not self.on
        try:
            data = json.load(open(self.path, encoding='utf-8')) if os.path.exists(self.path) else {}
            data['Sound'] = self.on
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            json.dump(data, open(self.path, 'w', encoding='utf-8'), indent=1)
        except Exception:
            pass
        if not self.on and self.ready:
            pygame.mixer.stop()
        return 'Sound %s (N).' % ('on' if self.on else 'off')

    def play(self, name):
        if self.on and self.ready and name in self.sounds:
            self.sounds[name].play()

    def update(self, dt):
        for item in self.later:
            item[0] -= dt
        for _, name in [x for x in self.later if x[0] <= 0]:
            self.play(name)
        self.later = [x for x in self.later if x[0] > 0]

    @staticmethod
    def snap(st):
        from fx import bars                          # PX-93: the same bar the screen shows
        f = st.get('Fight') or {}
        dive, bar = bars(st)
        crew = {h['Name']: (bar[h['Name']], bool(h.get('Down')), h.get('Strain', 0), h.get('BpLeft', 0)) for h in st.get('Crew', [])}
        foes = {x['Name']: x['Hp'] for x in f.get('Foes', [])}
        return crew, foes, dive, f.get('Pulls', 0), st.get('LastRoll'), bool(st.get('BreachNow'))

    def events(self, before, st):
        """What the last action did, heard. Called by play.py after every action with the snapshot taken before it."""
        if not (self.on and self.ready):
            return
        c0, f0, dive0, pulls0, roll0, br0 = before
        c1, f1, dive1, pulls1, roll1, br1 = self.snap(st)
        heard = []
        if roll1 and roll1 is not roll0:
            heard.append('die')
            if roll1.get('Face') == 20:
                self.later.append([SPIN, 'nat20'])
            elif roll1.get('Face') == 1:
                self.later.append([SPIN, 'nat1'])
        if dive1 and not dive0:
            heard.append('dive')
        elif dive0 and not dive1:
            heard.append('surface')
        if any(name in f0 and hp < f0[name] for name, hp in f1.items()):
            heard.append('hit')
        if dive0 == dive1:
            if any(n in c0 and v[1] and not c0[n][1] for n, v in c1.items()):
                heard.append('down')
            elif any(n in c0 and v[0] < c0[n][0] for n, v in c1.items()):
                heard.append('hurt')
        if any(n in c0 and (v[2] > c0[n][2] or v[3] < c0[n][3]) for n, v in c1.items()) or (br1 and not br0):   # Strain or Breach moves, or a Breach Cut begins
            heard.append('breach')
        if pulls1 > pulls0:
            heard.append('node')
        if not heard:
            heard.append('click')
        for name in heard[:3]:
            self.play(name)
