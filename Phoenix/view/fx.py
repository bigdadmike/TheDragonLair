"""POP-03 (NetRunner 12-09, owner 15:51 "I want Rift to really pop!"): motion and feedback for Children of the Rift.
Everything that moves lives here; view/play.py calls in with one-line hooks marked "# POP-03".
  - floating numbers: a foe or a crew member who loses HP / Integrity shows "-n" rising off them
  - a small screen shake when the crew is hit
  - the die shakes while it rolls; a natural 20 flashes white, a natural 1 flashes red
  - Breach and Strain rising: a green glow pulses round that crew member
  - a glow pulse on the node and on Breach lights
  - cutscene text types in
  - ONE setting, Motion (M toggles it; kept in saves/settings.json). Off: nothing moves, nothing is hidden.
Cheap on purpose: a few small surfaces a frame, so the browser holds 30 fps."""
import json
import math
import os
import random

import pygame

import typeface

INK = (236, 240, 245)
NEON = (255, 70, 170)
AMBER = (255, 170, 70)
GREEN = (110, 255, 165)
RED = (255, 80, 80)
CYAN = (70, 210, 255)

POP_SECONDS = 1.1        # a floating number rises and fades over this
SHAKE_SECONDS = 0.25     # a hit on the crew
SHAKE_PIXELS = 4
GLOW_SECONDS = 1.6       # Breach / Strain rising
FLASH_SECONDS = 0.6      # a natural 20 or 1, after the die stops
SPIN_SECONDS = 0.7       # play.py's die spins this long (draw_die)
TYPE_CPS = 55            # cutscene characters a second


def bars(st):
    """PX-93: (dive?, {name: the number on the crew's bar}). In a dive, the fight's or a dive Part's check round (Part 3), the
    bar is Integrity, and a hero not yet hurt there has their full Integrity; otherwise it is HP."""
    from phoenix import game
    f = st.get('Fight') or {}
    crew = st.get('Crew', [])
    if f:
        dive = bool(f.get('Dive'))
    else:
        try:
            dive = bool(crew and st.get('Screen') in ('part', 'assign', 'roll', 'outcome') and game.part(st).get('Dive'))
        except (IndexError, KeyError, TypeError):    # past the last Part, or before the first
            dive = False
    return dive, {h['Name']: (h.get('Integrity', game.integrity_max(h)) if dive else h['Hp']) for h in crew}


class FX(object):
    def __init__(self, folder):
        self.path = os.path.join(folder, 'settings.json')
        self.on = True
        try:
            self.on = bool(json.load(open(self.path, encoding='utf-8')).get('Motion', True))
        except Exception:
            pass
        self.pops = []           # [text, colour, anchor name, age]
        self.glows = {}          # anchor name -> age
        self.shake = 99.0
        self.anchors = {}        # name -> Rect, recorded while drawing this frame
        self.t = 0.0
        self.font = None

    # ------------------------------------------------------------------ the setting
    def toggle(self):
        self.on = not self.on
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            data = {}
            if os.path.exists(self.path):
                data = json.load(open(self.path, encoding='utf-8'))
            data['Motion'] = self.on
            json.dump(data, open(self.path, 'w', encoding='utf-8'), indent=1)
        except Exception:
            pass                                     # the browser may not keep files; the setting still holds for this visit
        if not self.on:
            self.pops, self.glows, self.shake = [], {}, 99.0
        return 'Motion %s (M).' % ('on' if self.on else 'off')

    # ------------------------------------------------------------------ what changed
    @staticmethod
    def snap(st):
        f = st.get('Fight') or {}
        dive, bar = bars(st)                         # PX-93
        crew = {h['Name']: (bar[h['Name']], h.get('Strain', 0), h.get('BpLeft', 0), h.get('Bp', 0), h.get('MaxHp')) for h in st.get('Crew', [])}
        foes = {x['Name']: x['Hp'] for x in f.get('Foes', [])} if f else {}
        return crew, foes, dive

    def changes(self, before, st):
        if not self.on:
            return
        (c0, f0, dive0), (c1, f1, dive1) = before, self.snap(st)
        if dive0 != dive1:                           # into or out of a dive: HP and Integrity are two different bars, not a hit
            c0 = {k: (c1[k][0],) + v[1:] for k, v in c0.items() if k in c1}
        for name, hp in f1.items():
            if name in f0 and hp < f0[name]:
                self.pops.append(['-%d' % (f0[name] - hp), NEON, name, 0.0])
        out = {h['Name'] for h in st.get('Crew', []) if 'Integrity' not in h} if dive1 else ()      # 0.9.5 (by hand): the rigs let go, and everybody was healed for 23
        hurt = False
        for name, (hp, strain, bpl, bp, top) in c1.items():
            if name not in c0:
                continue
            hp0, strain0, bpl0, bp0, top0 = c0[name]
            if top != top0:                          # a level, or a choice at one (played: whoever took a Trait was hit for 4)
                hp0 = hp
            if hp < hp0:
                self.pops.append(['-%d' % (hp0 - hp), AMBER, name, 0.0])
                hurt = True
            elif hp > hp0 and name not in out:
                self.pops.append(['+%d' % (hp - hp0), CYAN, name, 0.0])
            if strain > strain0 or bp > bp0 or bpl < bpl0:
                self.glows[name] = 0.0               # the Breach is used or rises, or Strain climbs: green, Gandor's light rule
        if hurt:
            self.shake = 0.0

    # ------------------------------------------------------------------ per frame
    def update(self, dt):
        self.t += dt
        self.shake += dt
        for p in self.pops:
            p[3] += dt
        self.pops = [p for p in self.pops if p[3] < POP_SECONDS]
        for k in list(self.glows):
            self.glows[k] += dt
            if self.glows[k] >= GLOW_SECONDS:
                del self.glows[k]

    def begin(self):
        self.anchors = {}

    def mark(self, name, rect):
        self.anchors[name] = pygame.Rect(rect)

    def finish(self, s):
        """After the frame is drawn: glows, floating numbers, then the shake (the whole picture moves a few pixels)."""
        if not self.on:
            return
        if self.font is None:
            self.font = typeface.font(34)
        for name, age in self.glows.items():
            r = self.anchors.get(name)
            if r is None:
                continue
            a = int(150 * (1.0 - age / GLOW_SECONDS) * (0.6 + 0.4 * math.sin(age * 12)))
            g = pygame.Surface((r.w + 16, r.h + 16), pygame.SRCALPHA)
            pygame.draw.rect(g, GREEN + (max(0, a) // 3,), g.get_rect(), 0, border_radius=10)
            pygame.draw.rect(g, GREEN + (max(0, a),), g.get_rect(), 3, border_radius=10)
            s.blit(g, (r.x - 8, r.y - 8))
        node = self.anchors.get('node')
        if node is not None:
            self.halo(s, node, CYAN, 0.5 + 0.5 * math.sin(self.t * 3))
        for text, col, name, age in self.pops:
            r = self.anchors.get(name)
            if r is None:                                      # 0.9.1: who it was for is not on this screen; it used to float over whatever was
                continue
            u = age / POP_SECONDS
            img = self.outlined(text, col)
            img.set_alpha(int(255 * (1.0 - u * u)))
            cx = r.x + 44 if r.w > 150 else r.centerx      # a crew row: over the portrait, not over the numbers
            s.blit(img, (cx - img.get_width() // 2, int(r.y + r.h * 0.3 - 46 * u)))
        if self.shake < SHAKE_SECONDS:
            k = 1.0 - self.shake / SHAKE_SECONDS
            dx, dy = int(random.uniform(-1, 1) * SHAKE_PIXELS * k), int(random.uniform(-1, 1) * SHAKE_PIXELS * k)
            s.scroll(dx, dy)

    def outlined(self, text, col):
        """The number in its colour with a dark rim, readable over a portrait or a board."""
        fg, bg = self.font.render(text, True, col), self.font.render(text, True, (0, 0, 0))
        img = pygame.Surface((fg.get_width() + 4, fg.get_height() + 4), pygame.SRCALPHA)
        for dx, dy in ((0, 2), (4, 2), (2, 0), (2, 4), (0, 0), (4, 4), (0, 4), (4, 0)):
            img.blit(bg, (dx, dy))
        img.blit(fg, (2, 2))
        return img

    def halo(self, s, r, col, k):
        """A soft glow round a rect (the node, a lit Breach light); k 0..1 how bright now."""
        if not self.on:
            return
        pad = 10
        g = pygame.Surface((r.w + 2 * pad, r.h + 2 * pad), pygame.SRCALPHA)
        for i in range(3):
            pygame.draw.ellipse(g, col + (int(28 * k) + 10,), g.get_rect().inflate(-i * 7, -i * 7), 0)
        s.blit(g, (r.x - pad, r.y - pad))

    # ------------------------------------------------------------------ the die
    def die_rect(self, r, die_t):
        if not self.on or die_t >= SPIN_SECONDS:
            return r
        k = 1.0 - die_t / SPIN_SECONDS
        return r.move(int(math.sin(die_t * 55) * 5 * k), int(math.cos(die_t * 47) * 4 * k))

    def die_flash(self, s, r, die_t, roll):
        face = roll.get('Face')
        if not self.on or face not in (1, 20) or not SPIN_SECONDS <= die_t < SPIN_SECONDS + FLASH_SECONDS:
            return
        u = (die_t - SPIN_SECONDS) / FLASH_SECONDS
        col = (255, 255, 255) if face == 20 else RED
        g = pygame.Surface((r.w + 24, r.h + 24), pygame.SRCALPHA)
        a = 1.0 - u
        pygame.draw.rect(g, col + (int(55 * a),), g.get_rect(), 0, border_radius=14)      # a wash, the die still readable
        for i in range(4):
            pygame.draw.rect(g, col + (int((200 - 45 * i) * a),), g.get_rect().inflate(-i * 3, -i * 3), 3, border_radius=14)
        s.blit(g, (r.x - 12, r.y - 12))
        if self.font is None:
            self.font = typeface.font(34)
        t = self.font.render('NATURAL 20' if face == 20 else 'NATURAL 1', True, col)
        t.set_alpha(int(255 * (1.0 - u * 0.6)))
        s.blit(t, (r.centerx - t.get_width() // 2, r.y - 30))

    # ------------------------------------------------------------------ cutscene text
    def typed(self, text, t):
        if not self.on:
            return text
        n = int(t * TYPE_CPS)
        return text if n >= len(text) else text[:n]
