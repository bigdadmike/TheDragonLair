#!/usr/bin/env python3
"""GRINDLINE 0.7.15 / 0.7.13.3 Rotating 16:9 Launch Loading Screens + Zero-Hang Win32 Pump (P0_GEM-302).

Fixes:
  - Calibrates window.update_aspect_ratio() + base.taskMgr.step() before and during LoadingOverlay
    so Ursina 8.3 camera.ui is never 2-2.5x zoomed in after fullscreen initialization.
  - Uses an unlit Entity(model="quad") instead of Button and dynamically aspect-fits (bg_w, bg_h)
    to window.aspect_ratio and the loaded image's pixel aspect ratio (contain/exact-fit, zero over-zoom).
  - Pumps base.taskMgr.step() + graphicsEngine.renderFrame() and exposes maybe_pump(frac, label, min_dt=0.05)
    so heavy texture loops yield smoothly to Windows with zero 8-10s hang.
  - Auto-skips cleanly under --auto, --bot, --shot*, --parity-only, --no-setup.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LOADING_DIRS = (
    os.path.join(HERE, "art", "loading"),
    os.path.join(HERE, "art", "loading_screens"),
)
HEADLESS_FLAGS = frozenset({"--auto", "--bot", "--shot", "--shot-suite", "--shot-hand", "--parity-only", "--no-setup"})

DEFAULT_CAPTIONS = {
    "loading_01_morning_commute": "Morning tramcar rolling past the Corner Bodega and Clock Tower.",
    "loading_02_harborline_sunset": "Golden hour along the Harborline boardwalk and lighthouse pier.",
    "loading_03_night_market": "Lanterns warming up down the Night Market alley.",
    "loading_04_midtown_plaza": "Midtown City Hall and plaza fountains waking up for Monday.",
}


def should_skip_loading(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    for a in args:
        low = str(a).strip().lower()
        if low in HEADLESS_FLAGS or low.startswith("--shot"):
            return True
    return False


def discover_loading_screens(base_dir=None):
    dirs = (
        (os.path.join(base_dir, "art", "loading"), os.path.join(base_dir, "art", "loading_screens"))
        if base_dir
        else LOADING_DIRS
    )
    found, seen = [], set()
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.lower().endswith(".png") and "_ARCHIVED" not in fn and fn not in seen:
                seen.add(fn)
                found.append(os.path.join(d, fn))
    return found


def load_loading_copy(base_dir=None):
    root = base_dir or HERE
    copy = {
        "loading_status": "Loading Crosstown...",
        "press_any_key": "Press any key or click to continue",
        "captions": dict(DEFAULT_CAPTIONS),
    }
    for fn in ("grindline_text_polish_0713_QUILL_v3.json", "grindline_text_polish_0713_QUILL_v2.json"):
        p = os.path.join(root, fn)
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as fh:
                    doc = json.load(fh) or {}
                blk = (
                    doc.get("loading_screen_0713_1")
                    or doc.get("loading_screen_0713")
                    or doc.get("loading_screen")
                    or {}
                )
                st = blk.get("loading_status") or blk.get("loading_label")
                if st:
                    copy["loading_status"] = str(st)
                pr = blk.get("press_any_key") or blk.get("continue_prompt")
                if pr:
                    copy["press_any_key"] = str(pr)
                if isinstance(blk.get("captions"), dict):
                    for k, v in blk["captions"].items():
                        stem = os.path.splitext(str(k))[0]
                        copy["captions"][stem] = str(v)
                        copy["captions"][str(k)] = str(v)
                break
            except Exception:
                pass
    return copy


def _next_rotation_index(count, state_path=None):
    if count <= 1:
        return 0
    sp = state_path or os.path.join(HERE, "saves", ".loading_idx")
    idx = 0
    try:
        if os.path.isfile(sp):
            with open(sp, "r", encoding="utf-8") as fh:
                idx = (int(fh.read().strip()) + 1) % count
        else:
            idx = random.randrange(count)
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        with open(sp, "w", encoding="utf-8") as fh:
            fh.write(str(idx))
    except Exception:
        idx = random.randrange(count)
    return idx


def compute_contain_scale(win_aspect, img_aspect=16.0 / 9.0):
    """Compute exact contain-fit (bg_w, bg_h) in Ursina camera.ui units (height == 1.0, width == win_aspect)
    so 16:9 art fills the screen cleanly with zero over-zoom cropping on any monitor aspect ratio.
    """
    wa = max(1.2, min(3.6, float(win_aspect or (16.0 / 9.0))))
    ia = max(1.2, min(3.6, float(img_aspect or (16.0 / 9.0))))
    if wa >= ia:
        # Ultrawide or 16:9: fit height = 1.0, width = ia
        return round(ia, 4), 1.0
    # 16:10 or 4:3: fit width = wa, height = wa / ia
    return round(wa, 4), round(wa / ia, 4)


def _calibrate_and_render(times=1):
    """Pump Panda3D taskMgr (Win32 message loop), update window aspect ratio, and render frame(s)."""
    rendered = False
    try:
        from ursina import application, window
        try:
            window.update_aspect_ratio()
        except Exception:
            pass
        base = getattr(application, "base", None)
        tm = getattr(base, "taskMgr", None) if base is not None else None
        ge = getattr(base, "graphicsEngine", None) if base is not None else None
        for _ in range(max(1, int(times))):
            if tm is not None:
                try:
                    tm.step()
                except Exception:
                    pass
            try:
                window.update_aspect_ratio()
            except Exception:
                pass
            if ge is not None:
                ge.renderFrame()
                rendered = True
    except Exception:
        pass
    return rendered


class LoadingOverlay:
    def __init__(self, base_dir=None, argv=None):
        self.base_dir = base_dir or HERE
        self.skipped = should_skip_loading(argv)
        self.screens = discover_loading_screens(self.base_dir)
        self.copy = load_loading_copy(self.base_dir)
        self.index = _next_rotation_index(len(self.screens)) if self.screens else 0
        self.ready = False
        self.dismissed = bool(self.skipped)
        self.progress = 0.0
        self.started_at = time.monotonic()
        self.last_rotate_at = self.started_at
        self.last_pump_at = 0.0
        self.rotate_interval = 4.5
        self.img_aspect = 16.0 / 9.0
        self.root = None
        self._backdrop = None
        self._bg = None
        self._bar_fill = None
        self._status_txt = None
        self._caption_txt = None
        self._prompt_txt = None
        self._pumped_steps = []

    def current_screen(self):
        if not self.screens:
            return None
        return self.screens[self.index % len(self.screens)]

    def current_caption(self):
        cur = self.current_screen()
        if not cur:
            return "Waking up Crosstown storefronts and tram lines..."
        fn = os.path.basename(cur)
        stem = os.path.splitext(fn)[0]
        return self.copy["captions"].get(stem) or self.copy["captions"].get(fn, "")

    def _load_tex(self, path):
        if not path or not os.path.isfile(path):
            return None
        try:
            from PIL import Image
            from ursina import Texture
            with Image.open(path) as im:
                rgba = im.convert("RGBA")
                w, h = rgba.size
                if w > 0 and h > 0:
                    self.img_aspect = float(w) / float(h)
                tx = Texture(rgba)
                try:
                    tx.filtering = "mipmap"
                except Exception:
                    pass
                return tx
        except Exception:
            return None

    def _fit_bg_scale(self):
        if self._bg is None:
            return
        try:
            from ursina import window
            wa = float(getattr(window, "aspect_ratio", 16.0 / 9.0) or (16.0 / 9.0))
            if self._backdrop is not None:
                self._backdrop.scale = (max(2.4, wa + 0.4), 1.4)
            bw, bh = compute_contain_scale(wa, self.img_aspect)
            self._bg.scale = (bw, bh)
        except Exception:
            self._bg.scale = (1.7778, 1.0)

    def show(self):
        if self.dismissed:
            return False
        if self.root is not None:
            self._fit_bg_scale()
            return True
        try:
            from ursina import Entity, Text, camera, color
        except Exception:
            self.dismissed = True
            return False

        # Step Panda3D / Ursina window once BEFORE creating UI entities so fullscreen aspect_ratio is live!
        _calibrate_and_render(2)

        self.root = Entity(parent=camera.ui, z=-0.45)
        self._backdrop = Entity(
            parent=self.root,
            model="quad",
            color=color.rgb32(44, 66, 94),
            scale=(2.6, 1.4),
            position=(0, 0, 0.03),
            unlit=True,
            collider="box",          # the dismissing click must not reach the title buttons underneath
        )
        bg_tex = self._load_tex(self.current_screen())
        self._bg = Entity(
            parent=self.root,
            model="quad",
            texture=bg_tex,
            color=color.white if bg_tex else color.rgb32(44, 66, 94),
            scale=(1.7778, 1.0),
            position=(0, 0, 0.02),
            unlit=True,
        )
        self._fit_bg_scale()

        frame_p = os.path.join(self.base_dir, "art", "ui_chrome_v4", "frame_meter_bar.png")
        saved_asp = self.img_aspect
        frame_tex = self._load_tex(frame_p)
        self.img_aspect = saved_asp

        bar_w, bar_h = 0.70, 0.064
        bar_y = -0.34

        # Subtle dark translucent scrim behind lower caption + bar + prompt for crisp readability
        Entity(
            parent=self.root,
            model="quad",
            color=color.rgba32(20, 28, 42, 178),
            scale=(0.96, 0.225),
            position=(0, bar_y - 0.004, 0.015),
            unlit=True,
        )
        Entity(
            parent=self.root,
            model="quad",
            color=color.rgba32(28, 38, 52, 232),
            scale=(bar_w * 0.92, bar_h * 0.54),
            position=(0, bar_y, 0.012),
            unlit=True,
        )
        # 0.7.16 (GEM-613 item 16, seen on Windows): Prism's bar frame is cream right through its middle and was
        # drawn in front of the dark bar and its fill, so the white status line sat on cream and the bar never
        # seemed to move. With the frame present it now goes behind; the fill is drawn inside it and the status
        # line is dark ink. Without the frame the bar stays dark with light text, as before.
        if frame_tex is not None:
            Entity(
                parent=self.root,
                model="quad",
                texture=frame_tex,
                color=color.white,
                scale=(bar_w, bar_h),
                position=(0, bar_y, 0.010),
                unlit=True,
            )
        self._bar_fill = Entity(
            parent=self.root,
            model="quad",
            color=color.rgb32(118, 198, 126) if frame_tex is None else color.rgb32(132, 204, 140),
            scale=(0.02, bar_h * 0.44),
            position=(-bar_w * 0.44, bar_y, 0.008),
            origin=(-0.5, 0),
            unlit=True,
        )

        self._caption_txt = Text(
            text=self.current_caption(),
            parent=self.root,
            position=(0, bar_y + 0.066, -0.01),
            origin=(0, 0),
            scale=0.68,
            color=color.rgb32(252, 246, 232),
        )
        self._status_txt = Text(
            text=self.copy["loading_status"],
            parent=self.root,
            position=(0, bar_y, -0.012),
            origin=(0, 0),
            scale=0.66,
            color=color.rgb32(255, 250, 238) if frame_tex is None else color.rgb32(45, 31, 26),
        )
        self._prompt_txt = Text(
            text="",
            parent=self.root,
            position=(0, bar_y - 0.068, -0.012),
            origin=(0, 0),
            scale=0.78,
            color=color.rgb32(255, 236, 168),
        )
        _calibrate_and_render(2)
        self.last_pump_at = time.monotonic()
        return True

    def set_progress(self, frac, label=None):
        self.progress = max(0.0, min(1.0, float(frac)))
        self._pumped_steps.append((self.progress, str(label or "")))
        if label:
            try:                                  # 0.7.16: each loading stage goes to boot.log with its time
                import grindline_bootlog as _bl
                _bl.mark(f"loading: {label}")
            except Exception:
                pass
        if self._bar_fill is not None:
            try:
                self._bar_fill.scale_x = max(0.01, 0.616 * self.progress)
            except Exception:
                pass
        if label and self._status_txt is not None:
            try:
                self._status_txt.text = str(label)
            except Exception:
                pass

    def pump_frame(self, frac, label=None):
        if self.dismissed:
            return False
        self.set_progress(frac, label=label)
        self._fit_bg_scale()
        self.tick()
        self.last_pump_at = time.monotonic()
        return _calibrate_and_render(1)

    def maybe_pump(self, frac, label=None, min_dt=0.05):
        if self.dismissed:
            return False
        now = time.monotonic()
        if (now - self.last_pump_at) < float(min_dt):
            return False
        return self.pump_frame(frac, label=label)

    def mark_ready(self):
        self.ready = True
        self.set_progress(1.0, "Crosstown Ready")
        if self.skipped or not self.screens:
            self.dismiss()
            return
        self._fit_bg_scale()
        # 0.7.16 (seen on Windows, 12-21): "Press any key" was shown here, while the start-up code still had
        # layers to install and the game could not take a key yet. The line now appears from loop_started(),
        # which the main loop calls on its first turn, so it is true the moment it shows.
        self._prompt_pending = True
        if self._prompt_txt is not None:
            try:
                self._prompt_txt.text = self.copy.get("finishing") or "Opening the doors..."
            except Exception:
                pass
        _calibrate_and_render(1)

    def loop_started(self):
        if not getattr(self, "_prompt_pending", False) or self.dismissed:
            return
        self._prompt_pending = False
        self.input_ready = True
        if self._prompt_txt is not None:
            try:
                self._prompt_txt.text = self.copy["press_any_key"]
            except Exception:
                pass

    def tick(self, now=None):
        if self.dismissed or self.root is None:
            return
        self._fit_bg_scale()
        t = time.monotonic() if now is None else float(now)
        if not self.ready and len(self.screens) > 1 and (t - self.last_rotate_at) >= self.rotate_interval:
            self.index = (self.index + 1) % len(self.screens)
            self.last_rotate_at = t
            tex = self._load_tex(self.current_screen())
            if tex is not None and self._bg is not None:
                try:
                    self._bg.texture = tex
                    self._fit_bg_scale()
                except Exception:
                    pass
            if self._caption_txt is not None:
                try:
                    self._caption_txt.text = self.current_caption()
                except Exception:
                    pass
        if self.ready and self._prompt_txt is not None:
            try:
                pulse = 0.78 + 0.05 * math.sin((t - self.started_at) * 4.2)
                self._prompt_txt.scale = pulse
            except Exception:
                pass

    def handle_input(self, key):
        if self.dismissed or not self.ready:
            return False
        if getattr(self, "_prompt_pending", False):
            return False                              # not asked yet: the prompt is not on screen
        k = str(key or "").strip().lower()
        if not k or k.endswith(" up") or k.startswith("scroll"):
            return False
        if "mouse" in k:                          # the click only closes this picture, not the button under it
            from ursina import mouse
            mouse.hovered_entity = None
        self.dismiss()
        return True

    def try_dismiss(self):
        if self.ready and not self.dismissed:
            self.dismiss()
            return True
        return False

    def dismiss(self):
        if self.dismissed:
            return
        self.dismissed = True
        if self.root is not None:
            try:
                from ursina import destroy
                destroy(self.root)
            except Exception:
                pass
            self.root = None


_ACTIVE_OVERLAY = None


def early_boot(g, base_dir=None, argv=None):
    """Mount loading screen immediately after Ursina() window creation (<1s first paint, zero zoom bug)."""
    global _ACTIVE_OVERLAY
    ov = g.get("LOADING_OVERLAY_0713")
    if ov is None:
        ov = LoadingOverlay(base_dir=base_dir, argv=argv)
        g["LOADING_OVERLAY_0713"] = ov
    _ACTIVE_OVERLAY = ov
    if ov.dismissed:
        return False
    ov.show()
    ov.pump_frame(0.06, ov.copy["loading_status"])
    return True


def pump(frac, label=None):
    ov = _ACTIVE_OVERLAY
    if ov is None or ov.dismissed:
        return False
    return ov.pump_frame(frac, label=label)


def maybe_pump(frac, label=None, min_dt=0.05):
    ov = _ACTIVE_OVERLAY
    if ov is None or ov.dismissed:
        return False
    return ov.maybe_pump(frac, label=label, min_dt=min_dt)


def install(g):
    global _ACTIVE_OVERLAY
    ov = g.get("LOADING_OVERLAY_0713")
    if ov is None:
        ov = LoadingOverlay()
        g["LOADING_OVERLAY_0713"] = ov
    _ACTIVE_OVERLAY = ov
    if ov.dismissed:
        return False
    if ov.root is None:
        ov.show()
    ov.mark_ready()

    orig_update = g.get("update")
    if callable(orig_update) and not getattr(orig_update, "_loading0713", False):
        def _upd(*a, **kw):
            ov.loop_started()
            ov.tick()
            return orig_update(*a, **kw)
        _upd._loading0713 = True
        g["update"] = _upd

    orig_input = g.get("input")
    if callable(orig_input) and not getattr(orig_input, "_loading0713", False):
        def _inp(key, *a, **kw):
            if not ov.dismissed:
                ov.handle_input(key)
                return
            return orig_input(key, *a, **kw)
        _inp._loading0713 = True
        g["input"] = _inp
    return True
