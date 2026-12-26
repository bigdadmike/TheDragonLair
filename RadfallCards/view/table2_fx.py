"""table2_fx.py - Movement and sound module for RADFALL: the Card Game (P1_GEM-736 Step 4).

Drop-in module for view/table2.py and view/table2_home.py providing:
- Non-crashing pygame.mixer sound player with graceful no-audio fallback on headless Linux
  and optional procedural WAV synthesis only when an expected asset file is missing.
- M key mute toggle and P key pause toggle.
- Smooth tween and motion helpers: card slide, hit shake, Life countdown animation,
  and floating delta pops.

Sound assets are adapted from CurrentVersion/Radfall3D_v0.4.7/sound/ and stored in sound/.
Nothing in this module touches radfall/engine.py.
"""
from __future__ import annotations

import io
import math
import os
import struct
import wave
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

try:
    import pygame
except Exception:  # pragma: no cover - defensive fallback if imported without pygame
    pygame = None  # type: ignore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SOUND_DIR = os.path.join(ROOT, "sound")

# Canonical SFX names and per-sound gain trim (matching Radfall3D_v0.4.7 levels).
SFX_TRIM: Dict[str, float] = {
    "card": 0.90,
    "hit": 0.95,
    "shot": 0.90,
    "bell": 0.85,
    "win": 0.95,
    "lose": 0.90,
    "click": 0.55,
    "page": 0.70,
    "crit": 1.00,
    "miss": 0.75,
    "coin": 0.85,
    "down": 0.90,
}

# Semantic aliases so table2.py can call either the asset name or the game action.
SFX_ALIASES: Dict[str, str] = {
    "card_play": "card",
    "card_draw": "card",
    "card_slide": "card",
    "damage": "hit",
    "block": "hit",
    "attack": "shot",
    "tactic": "shot",
    "ability": "shot",
    "turn": "bell",
    "phase": "bell",
    "fight": "bell",
    "victory": "win",
    "defeat": "lose",
    "ui_click": "click",
    "tab": "page",
    "deck": "page",
    "chief_hit": "crit",
    "fizzle": "miss",
    "reward": "coin",
    "caps": "coin",
    "life_down": "down",
    "fall": "down",
}

MUSIC_TRACKS: Dict[str, str] = {
    "title": "mus_title.ogg",
    "home": "mus_title.ogg",
    "fight": "mus_fight.ogg",
    "table": "mus_fight.ogg",
    "camp": "mus_camp.ogg",
    "decks": "mus_camp.ogg",
    "cards": "mus_camp.ogg",
}


# ---------------------------------------------------------------------------
# Easing functions
# ---------------------------------------------------------------------------

def clamp01(t: float) -> float:
    return 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else t)


def linear(t: float) -> float:
    return clamp01(t)


def ease_out_quad(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) * (1.0 - t)


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_back(t: float) -> float:
    t = clamp01(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


# ---------------------------------------------------------------------------
# Procedural WAV fallback (used ONLY if a requested .ogg/.wav asset is absent)
# ---------------------------------------------------------------------------

_SYNTH_PROFILES: Dict[str, Tuple[float, float, float]] = {
    # name -> (start_hz, end_hz, duration_sec)
    "card": (320.0, 520.0, 0.09),
    "hit": (160.0, 62.0, 0.14),
    "shot": (680.0, 220.0, 0.14),
    "bell": (528.0, 524.0, 0.30),
    "win": (440.0, 660.0, 0.35),
    "lose": (300.0, 150.0, 0.35),
    "click": (540.0, 420.0, 0.05),
    "page": (260.0, 380.0, 0.08),
    "crit": (210.0, 55.0, 0.18),
    "miss": (240.0, 180.0, 0.10),
    "coin": (760.0, 980.0, 0.14),
    "down": (220.0, 110.0, 0.18),
}


def synthesize_fallback_wav(name: str, sample_rate: int = 22050) -> bytes:
    """Build a short, clean mono PCM WAV in memory as a fallback for a missing SFX file."""
    f0, f1, dur = _SYNTH_PROFILES.get(name, (360.0, 260.0, 0.10))
    n = max(1, int(sample_rate * dur))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        phase = 0.0
        for i in range(n):
            q = i / n
            freq = f0 + (f1 - f0) * q
            env = min(1.0, q * 18.0) * ((1.0 - q) ** 1.6)
            phase += 2.0 * math.pi * freq / sample_rate
            sample = int(max(-1.0, min(1.0, math.sin(phase) * env * 0.45)) * 32767)
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


# ---------------------------------------------------------------------------
# SoundBank
# ---------------------------------------------------------------------------

class SoundBank:
    """Non-crashing pygame.mixer sound manager with headless no-audio fallback.

    Supports M (mute toggle) and P (pause toggle). All public methods are safe to
    call even when no audio device exists or pygame.mixer fails to initialize.
    """

    def __init__(
        self,
        sound_dir: Optional[str] = None,
        sfx_volume: float = 0.80,
        music_volume: float = 0.45,
        init_mixer: bool = True,
        allow_synth_fallback: bool = True,
    ) -> None:
        self.sound_dir = sound_dir or DEFAULT_SOUND_DIR
        self.sfx_volume = clamp01(sfx_volume)
        self.music_volume = clamp01(music_volume)
        self.allow_synth_fallback = allow_synth_fallback
        self.muted = False
        self.paused = False
        self.available = False
        self.current_music: str = ""
        self._cache: Dict[str, Optional[object]] = {}
        self._synth_used: Dict[str, bool] = {}
        self.played_log: List[Tuple[str, float]] = []

        if init_mixer:
            self._init_mixer()

    def _init_mixer(self) -> None:
        if pygame is None:
            self.available = False
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self.available = bool(pygame.mixer.get_init())
        except Exception:
            self.available = False

    def resolve_sfx(self, name: str) -> str:
        key = name.strip().lower()
        if key.endswith(".ogg") or key.endswith(".wav"):
            key = os.path.splitext(key)[0]
        return SFX_ALIASES.get(key, key)

    def asset_path(self, canonical_name: str) -> Optional[str]:
        for ext in (".ogg", ".wav"):
            p = os.path.join(self.sound_dir, canonical_name + ext)
            if os.path.isfile(p):
                return p
        return None

    def _load_sfx(self, canonical_name: str) -> Optional[object]:
        if canonical_name in self._cache:
            return self._cache[canonical_name]
        if not self.available or pygame is None:
            self._cache[canonical_name] = None
            return None

        snd = None
        path = self.asset_path(canonical_name)
        if path is not None:
            try:
                snd = pygame.mixer.Sound(path)
                self._synth_used[canonical_name] = False
            except Exception:
                snd = None

        if snd is None and self.allow_synth_fallback:
            try:
                raw = synthesize_fallback_wav(canonical_name)
                snd = pygame.mixer.Sound(file=io.BytesIO(raw))
                self._synth_used[canonical_name] = True
            except Exception:
                snd = None

        self._cache[canonical_name] = snd
        return snd

    def preload(self, names: Optional[List[str]] = None) -> Dict[str, bool]:
        """Preload a list of SFX names (defaults to all canonical SFX). Returns load status."""
        targets = names if names is not None else sorted(SFX_TRIM.keys())
        status: Dict[str, bool] = {}
        for name in targets:
            key = self.resolve_sfx(name)
            snd = self._load_sfx(key)
            status[key] = snd is not None or self.asset_path(key) is not None
        return status

    def play(self, name: str, volume: float = 1.0) -> bool:
        """Play a one-shot SFX. Returns True if dispatched to mixer, False if muted/silent."""
        key = self.resolve_sfx(name)
        gain = clamp01(self.sfx_volume * volume * SFX_TRIM.get(key, 1.0))
        if self.muted or self.paused or gain <= 0.0:
            return False
        self.played_log.append((key, gain))
        if len(self.played_log) > 128:
            self.played_log = self.played_log[-128:]
        snd = self._load_sfx(key)
        if snd is None:
            return False
        try:
            snd.set_volume(gain)  # type: ignore[attr-defined]
            snd.play()  # type: ignore[attr-defined]
            return True
        except Exception:
            return False

    def play_music(self, track: str, loops: int = -1, fade_ms: int = 800) -> bool:
        """Start or switch looping background music ('title', 'fight', 'camp', or filename)."""
        key = track.strip().lower()
        filename = MUSIC_TRACKS.get(key, track)
        if not filename.endswith((".ogg", ".wav")):
            filename = filename + ".ogg"
        if filename == self.current_music and self.available:
            return True
        self.current_music = filename
        if not self.available or pygame is None:
            return False
        path = os.path.join(self.sound_dir, filename)
        if not os.path.isfile(path):
            return False
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0.0 if self.muted else self.music_volume)
            pygame.mixer.music.play(loops=loops, fade_ms=max(0, fade_ms))
            if self.paused:
                pygame.mixer.music.pause()
            return True
        except Exception:
            return False

    def stop_music(self, fade_ms: int = 400) -> None:
        self.current_music = ""
        if not self.available or pygame is None:
            return
        try:
            if fade_ms > 0:
                pygame.mixer.music.fadeout(fade_ms)
            else:
                pygame.mixer.music.stop()
        except Exception:
            pass

    def set_muted(self, muted: bool) -> bool:
        self.muted = bool(muted)
        if self.available and pygame is not None:
            try:
                pygame.mixer.music.set_volume(0.0 if self.muted else self.music_volume)
                if self.muted:
                    pygame.mixer.stop()
            except Exception:
                pass
        return self.muted

    def toggle_mute(self) -> bool:
        return self.set_muted(not self.muted)

    def set_paused(self, paused: bool) -> bool:
        self.paused = bool(paused)
        if self.available and pygame is not None:
            try:
                if self.paused:
                    pygame.mixer.pause()
                    pygame.mixer.music.pause()
                else:
                    pygame.mixer.unpause()
                    pygame.mixer.music.unpause()
            except Exception:
                pass
        return self.paused

    def toggle_pause(self) -> bool:
        return self.set_paused(not self.paused)

    def set_volumes(self, sfx: Optional[float] = None, music: Optional[float] = None) -> None:
        if sfx is not None:
            self.sfx_volume = clamp01(sfx)
        if music is not None:
            self.music_volume = clamp01(music)
            if self.available and pygame is not None and not self.muted:
                try:
                    pygame.mixer.music.set_volume(self.music_volume)
                except Exception:
                    pass


# ---------------------------------------------------------------------------
# Motion & Tween Primitives
# ---------------------------------------------------------------------------

@dataclass
class CardSlide:
    """Smooth position, scale, and alpha tween for a moving card."""

    card_id: str
    start_pos: Tuple[float, float]
    end_pos: Tuple[float, float]
    duration: float = 0.28
    elapsed: float = 0.0
    start_scale: float = 1.0
    end_scale: float = 1.0
    start_alpha: float = 255.0
    end_alpha: float = 255.0
    easing: Callable[[float], float] = ease_out_cubic
    on_done: Optional[Callable[[], None]] = None
    _callback_fired: bool = field(default=False, repr=False)

    @property
    def done(self) -> bool:
        return self.duration <= 0.0 or self.elapsed >= self.duration

    @property
    def progress(self) -> float:
        if self.duration <= 0.0:
            return 1.0
        return clamp01(self.elapsed / self.duration)

    def update(self, dt: float) -> bool:
        self.elapsed += max(0.0, dt)
        if self.done and not self._callback_fired:
            self._callback_fired = True
            if self.on_done is not None:
                self.on_done()
        return self.done

    def pos(self) -> Tuple[float, float]:
        k = self.easing(self.progress)
        x = self.start_pos[0] + (self.end_pos[0] - self.start_pos[0]) * k
        y = self.start_pos[1] + (self.end_pos[1] - self.start_pos[1]) * k
        return (x, y)

    def scale(self) -> float:
        k = self.easing(self.progress)
        return self.start_scale + (self.end_scale - self.start_scale) * k

    def alpha(self) -> int:
        k = self.easing(self.progress)
        return int(round(self.start_alpha + (self.end_alpha - self.start_alpha) * k))


@dataclass
class HitShake:
    """Damped sinusoidal shake offset for hit impacts on a card, Chief, or the whole table."""

    target_id: str
    intensity: float = 12.0
    duration: float = 0.26
    frequency: float = 34.0
    elapsed: float = 0.0

    @property
    def done(self) -> bool:
        return self.duration <= 0.0 or self.elapsed >= self.duration

    def update(self, dt: float) -> bool:
        self.elapsed += max(0.0, dt)
        return self.done

    def offset(self) -> Tuple[float, float]:
        if self.done or self.intensity <= 0.0:
            return (0.0, 0.0)
        q = clamp01(self.elapsed / self.duration)
        decay = (1.0 - q) ** 2
        angle = self.elapsed * self.frequency * math.pi
        ox = math.sin(angle) * self.intensity * decay
        oy = math.cos(angle * 0.73) * self.intensity * 0.45 * decay
        return (ox, oy)


@dataclass
class LifeCounter:
    """Smooth animated countdown/countup for a seat's Life (or Rads) counter."""

    seat: str
    current: float
    target: float
    speed: float = 18.0  # units per second (minimum)
    flash_timer: float = 0.0
    flash_duration: float = 0.45
    last_delta: int = 0

    def set_target(self, value: int, animate: bool = True) -> int:
        delta = int(value) - int(round(self.target))
        self.target = float(value)
        if not animate:
            self.current = float(value)
            self.flash_timer = 0.0
            self.last_delta = 0
            return delta
        if delta != 0:
            self.last_delta = delta
            self.flash_timer = self.flash_duration
        return delta

    @property
    def active(self) -> bool:
        return abs(self.current - self.target) > 0.01 or self.flash_timer > 0.0

    def update(self, dt: float) -> None:
        dt = max(0.0, dt)
        diff = self.target - self.current
        if abs(diff) > 0.01:
            step = max(self.speed, abs(diff) * 4.5) * dt
            if abs(diff) <= step:
                self.current = self.target
            else:
                self.current += math.copysign(step, diff)
        else:
            self.current = self.target
        if self.flash_timer > 0.0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

    def display_value(self) -> int:
        return int(round(self.current))

    def flash_ratio(self) -> float:
        if self.flash_duration <= 0.0 or self.flash_timer <= 0.0:
            return 0.0
        return clamp01(self.flash_timer / self.flash_duration)


@dataclass
class FloatPop:
    """Short rising delta text ('-3', '+2') for combat or healing feedback."""

    text: str
    pos: Tuple[float, float]
    color: Tuple[int, int, int] = (244, 140, 122)
    rise: float = 48.0
    duration: float = 0.85
    elapsed: float = 0.0

    @property
    def done(self) -> bool:
        return self.duration <= 0.0 or self.elapsed >= self.duration

    def update(self, dt: float) -> bool:
        self.elapsed += max(0.0, dt)
        return self.done

    def current_pos(self) -> Tuple[float, float]:
        k = ease_out_cubic(clamp01(self.elapsed / max(1e-6, self.duration)))
        return (self.pos[0], self.pos[1] - self.rise * k)

    def alpha(self) -> int:
        q = clamp01(self.elapsed / max(1e-6, self.duration))
        if q < 0.65:
            return 255
        return int(round(255 * (1.0 - (q - 0.65) / 0.35)))


class MotionFX:
    """Manages active card slides, hit shakes, Life counters, and floating pops."""

    def __init__(self, reduced_motion: bool = False) -> None:
        self.reduced_motion = reduced_motion
        self.paused = False
        self.slides: Dict[str, CardSlide] = {}
        self.shakes: Dict[str, HitShake] = {}
        self.counters: Dict[str, LifeCounter] = {}
        self.pops: List[FloatPop] = []

    def add_slide(
        self,
        card_id: str,
        start_pos: Tuple[float, float],
        end_pos: Tuple[float, float],
        duration: float = 0.28,
        start_scale: float = 1.0,
        end_scale: float = 1.0,
        start_alpha: float = 255.0,
        end_alpha: float = 255.0,
        easing: Callable[[float], float] = ease_out_cubic,
        on_done: Optional[Callable[[], None]] = None,
    ) -> CardSlide:
        slide = CardSlide(
            card_id=card_id,
            start_pos=start_pos,
            end_pos=end_pos,
            duration=0.0 if self.reduced_motion else max(0.0, duration),
            start_scale=start_scale,
            end_scale=end_scale,
            start_alpha=start_alpha,
            end_alpha=end_alpha,
            easing=easing,
            on_done=on_done,
        )
        if slide.done:
            slide.update(0.0)
            self.slides.pop(card_id, None)
        else:
            self.slides[card_id] = slide
        return slide

    def add_shake(
        self,
        target_id: str,
        intensity: float = 12.0,
        duration: float = 0.26,
        frequency: float = 34.0,
    ) -> HitShake:
        shake = HitShake(
            target_id=target_id,
            intensity=0.0 if self.reduced_motion else max(0.0, intensity),
            duration=0.0 if self.reduced_motion else max(0.0, duration),
            frequency=frequency,
        )
        if not shake.done:
            self.shakes[target_id] = shake
        else:
            self.shakes.pop(target_id, None)
        return shake

    def set_life(self, seat: str, value: int, animate: bool = True) -> int:
        if seat not in self.counters:
            self.counters[seat] = LifeCounter(seat=seat, current=float(value), target=float(value))
            return 0
        use_anim = animate and not self.reduced_motion
        return self.counters[seat].set_target(value, animate=use_anim)

    def add_pop(
        self,
        text: str,
        pos: Tuple[float, float],
        color: Tuple[int, int, int] = (244, 140, 122),
        rise: float = 48.0,
        duration: float = 0.85,
    ) -> Optional[FloatPop]:
        if self.reduced_motion:
            return None
        pop = FloatPop(text=text, pos=pos, color=color, rise=rise, duration=duration)
        self.pops.append(pop)
        return pop

    def update(self, dt: float) -> None:
        if self.paused:
            return
        dt = max(0.0, dt)
        for cid in list(self.slides.keys()):
            if self.slides[cid].update(dt):
                self.slides.pop(cid, None)
        for tid in list(self.shakes.keys()):
            if self.shakes[tid].update(dt):
                self.shakes.pop(tid, None)
        for counter in self.counters.values():
            counter.update(dt)
        self.pops = [p for p in self.pops if not p.update(dt)]

    def get_card_pos(self, card_id: str, default_pos: Tuple[float, float]) -> Tuple[float, float]:
        slide = self.slides.get(card_id)
        return slide.pos() if slide is not None else default_pos

    def get_card_scale(self, card_id: str, default_scale: float = 1.0) -> float:
        slide = self.slides.get(card_id)
        return slide.scale() if slide is not None else default_scale

    def get_shake_offset(self, target_id: str) -> Tuple[float, float]:
        shake = self.shakes.get(target_id)
        return shake.offset() if shake is not None else (0.0, 0.0)

    def get_display_life(self, seat: str, fallback: int = 30) -> Tuple[int, float, int]:
        """Return (displayed_life_int, flash_ratio_0_to_1, last_delta)."""
        counter = self.counters.get(seat)
        if counter is None:
            return (fallback, 0.0, 0)
        return (counter.display_value(), counter.flash_ratio(), counter.last_delta)

    def is_busy(self) -> bool:
        return bool(self.slides or self.shakes or self.pops or any(c.active for c in self.counters.values()))


# ---------------------------------------------------------------------------
# Unified Facade: TableFX
# ---------------------------------------------------------------------------

class TableFX:
    """Unified sound and movement controller for view/table2.py and view/table2_home.py.

    Example integration in view/table2.py:
        fx = TableFX()
        fx.play_music("fight")
        # In event loop:
        action = fx.handle_key(event.key)
        # On card played:
        fx.slide_card(card_id, hand_pos, board_pos)
        # On hit:
        fx.trigger_hit("chief_rival", intensity=14, damage=3, pos=chief_pos)
        fx.set_life("rival", new_life)
        # Each frame:
        fx.update(dt)
    """

    def __init__(
        self,
        sound_dir: Optional[str] = None,
        sfx_volume: float = 0.80,
        music_volume: float = 0.45,
        init_mixer: bool = True,
        reduced_motion: bool = False,
    ) -> None:
        self.sound = SoundBank(
            sound_dir=sound_dir,
            sfx_volume=sfx_volume,
            music_volume=music_volume,
            init_mixer=init_mixer,
        )
        self.motion = MotionFX(reduced_motion=reduced_motion)

    @property
    def muted(self) -> bool:
        return self.sound.muted

    @property
    def paused(self) -> bool:
        return self.sound.paused

    def toggle_mute(self) -> bool:
        return self.sound.toggle_mute()

    def toggle_pause(self) -> bool:
        state = self.sound.toggle_pause()
        self.motion.paused = state
        return state

    def set_reduced_motion(self, enabled: bool) -> None:
        self.motion.reduced_motion = bool(enabled)

    def handle_key(self, key: int) -> Optional[str]:
        """Handle standard table shortcuts: M toggles mute, P toggles pause."""
        if pygame is None:
            return None
        if key == pygame.K_m:
            self.toggle_mute()
            return "mute"
        if key == pygame.K_p:
            self.toggle_pause()
            return "pause"
        return None

    def play(self, name: str, volume: float = 1.0) -> bool:
        return self.sound.play(name, volume=volume)

    def play_music(self, track: str, loops: int = -1, fade_ms: int = 800) -> bool:
        return self.sound.play_music(track, loops=loops, fade_ms=fade_ms)

    def stop_music(self, fade_ms: int = 400) -> None:
        self.sound.stop_music(fade_ms=fade_ms)

    def slide_card(
        self,
        card_id: str,
        start_pos: Tuple[float, float],
        end_pos: Tuple[float, float],
        duration: float = 0.28,
        sound: Optional[str] = "card",
        start_scale: float = 1.0,
        end_scale: float = 1.0,
        easing: Callable[[float], float] = ease_out_cubic,
        on_done: Optional[Callable[[], None]] = None,
    ) -> CardSlide:
        if sound:
            self.sound.play(sound)
        return self.motion.add_slide(
            card_id=card_id,
            start_pos=start_pos,
            end_pos=end_pos,
            duration=duration,
            start_scale=start_scale,
            end_scale=end_scale,
            easing=easing,
            on_done=on_done,
        )

    def trigger_hit(
        self,
        target_id: str,
        intensity: float = 12.0,
        duration: float = 0.26,
        sound: Optional[str] = "hit",
        damage: int = 0,
        pos: Optional[Tuple[float, float]] = None,
    ) -> HitShake:
        if sound:
            self.sound.play(sound)
        if damage != 0 and pos is not None:
            label = f"-{abs(damage)}" if damage > 0 else f"+{abs(damage)}"
            col = (244, 140, 122) if damage > 0 else (138, 206, 128)
            self.motion.add_pop(label, pos, color=col)
        return self.motion.add_shake(target_id=target_id, intensity=intensity, duration=duration)

    def set_life(self, seat: str, value: int, animate: bool = True, play_sound: bool = True) -> int:
        delta = self.motion.set_life(seat, value, animate=animate)
        if play_sound and delta < 0:
            self.sound.play("down" if abs(delta) >= 4 else "hit", volume=0.85)
        elif play_sound and delta > 0:
            self.sound.play("coin", volume=0.65)
        return delta

    def update(self, dt: float) -> None:
        self.motion.update(dt)

    def get_card_pos(self, card_id: str, default_pos: Tuple[float, float]) -> Tuple[float, float]:
        return self.motion.get_card_pos(card_id, default_pos)

    def get_shake_offset(self, target_id: str) -> Tuple[float, float]:
        return self.motion.get_shake_offset(target_id)

    def get_display_life(self, seat: str, fallback: int = 30) -> Tuple[int, float, int]:
        return self.motion.get_display_life(seat, fallback=fallback)

    def is_busy(self) -> bool:
        return self.motion.is_busy()
