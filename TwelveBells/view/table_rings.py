#!/usr/bin/env python3
"""Twelve Bells: the table window (0.2.0, GEM-810).

A painted board seen from above, three places (the Road, the Undercroft, the Heart), a brass
spinner, hero standees and a d20. Everything is played with the mouse.
  - 0.1.0 to 0.1.3: Codez (first window, standees, spinner, d20, text fitting).
  - 0.2.0: Duet. Oracle's board fit, three zoom steps on one camera, own dice, the new name
    and place words, a save that is whole or not written, and a guard on damaged saves.
The canvas is 1920x1080 and is scaled to the window, so every screen has the same layout.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(HERE)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ssgms_bg import VERSION, BUILD_TAG, engine as sbg
from ssgms_bg import table_helpers as th

W, H = 1920, 1080

SLATE_BG = (16, 20, 28)
SLATE_PANEL = (26, 32, 44)
SLATE_HI = (40, 48, 66)
PARCHMENT = (244, 236, 216)
PARCHMENT_DIM = (224, 214, 190)
BRASS = (186, 144, 64)
BRASS_DARK = (112, 82, 32)
GOLD = (244, 206, 102)
INK = (30, 26, 22)
CREAM_TEXT = (240, 236, 226)
MUTED_TEXT = (172, 180, 196)
EMERALD = (46, 172, 110)
AMBER = (222, 148, 48)
CRIMSON = (204, 68, 64)

SYMBOL_COLORS = {
    "iron": (176, 188, 208),
    "shadow": (138, 102, 194),
    "spark": (238, 170, 64),
    "hearth": (86, 184, 126),
    "any": (228, 208, 148),
}

SEAT_COLORS = (
    (218, 86, 78),
    (74, 140, 216),
    (84, 176, 106),
    (230, 166, 56),
    (158, 106, 206),
    (64, 178, 184),
)

SSGMS_CREDIT_TAIL = " | An SSGMS adventure"      # the credit to the campaign engine stays on every adventure
SEED_PRESETS = ("lampfall-1226", "braniaby-bell", "fenimoor-ford", "undercroft-09")

GAME_TITLE = th.GAME_TITLE
VERSION_LABEL = VERSION + ("-" + BUILD_TAG if BUILD_TAG else "")
RING_LABEL = th.RING_LABELS_SHORT      # "The Road", "The Undercroft", "The Heart"
RING_NAME = th.RING_DISPLAY_NAMES      # "the Road", "the Undercroft", "the Heart"
RING_COLORS = {"outer": (106, 146, 108), "middle": (134, 122, 174), "inner": (196, 124, 86)}
# Hand-over 2 (Dexter's find 1): the board takes the full height under the top bar and 60 percent of
# the width. Oracle's measures stay as they are, in "board units" (the 926 by 732 rectangle at 368, 100
# that he measured on). The camera turns board units into canvas pixels, BOARD_K to one at Whole Board.
BOARD_RECT = (16, 96, 1152, 972)       # where the board is drawn on the canvas
ORACLE_RECT = (368, 100, 926, 732)     # the rectangle Oracle's centres and radii were measured in
BOARD_K = BOARD_RECT[3] / float(ORACLE_RECT[3])
BOARD_SPACE = (ORACLE_RECT[0] + (ORACLE_RECT[2] - BOARD_RECT[2] / BOARD_K) / 2.0, float(ORACLE_RECT[1]),
               BOARD_RECT[2] / BOARD_K, float(ORACLE_RECT[3]))   # the part of his rectangle shown at Whole Board
BOARD_CX, BOARD_CY = 831, 466          # Oracle's measured centre of the painted board
HERO_STANDEE_H = 106                   # board units: 141 canvas pixels tall at Whole Board on a 1080 screen
# "over" is a finished game: NetRunner's find on 0.2.0-h1 (a finished game could be saved but not loaded)
VALID_PHASES = ("spin", "move", "encounter", "market", "over")

SHORT_SPACE_LABELS = {
    "The Black Giant Inn": "Black Inn",
    "East Postern": "Postern",
    "Braniaby Mill": "Mill",
    "Garrow at the Milestone": "Garrow",
    "Fenimoor Toll Bridge": "Bridge",
    "Scrub Hollow": "Hollow",
    "Safe Ford & Camp": "Ford",
    "The Safe Ford": "Ford",
    "Old Ditch Camp": "Ditch",
    "Undercroft Stair Gate": "Stair Gate",
    "Odo's Salt Cairn": "Odo",
    "Thicket Ambush": "Thicket",
    "Roadside Market": "Market",
    "Webbed Copse": "Copse",
    "Lysa's Counting Stile": "Lysa",
    "Questioning Shrine": "Shrine",
    "Yselle's River Watch": "Yselle",
    "The Tack Room": "Tack Rm",
    "The Side Chapel": "Chapel",
    "The Dormitory": "Dorm",
    "The Cistern": "Cistern",
    "The Kitchen": "Kitchen",
    "The Lamp Room": "Lamp Rm",
    "The Low Room Gate": "Vault Gate",
    "The Flooded Room": "Flood Rm",
    "The Bone Room": "Bone Rm",
    "The Stable": "Stable",
    "The Steward's Room": "Steward",
    "The Barracks": "Barracks",
    "Troll Toll Arch": "Troll Arch",
    "Vault Grave-Goods": "Vault",
    "Bell-Shaft Ledge": "Bell-Shaft",
    "Sten Quarry's Heart Vault": "Heart Lair",
    "Hoard & Counting Floor": "Hoard",
    "The Counting Floor": "Counting",
    "The Hour-Ago Mirror": "Mirror",
    # the second adventure, The Bargain of the Ashen Warrens
    "The Golden Lantern Inn": "Lantern Inn",
    "Selbarrow Toll Road": "Toll Road",
    "Mardale Mill": "Mill",
    "Bera at the Bridge Toll": "Bera",
    "Reed Beds": "Reed Beds",
    "Smugglers' Tussocks": "Tussocks",
    "The Old Road Causeway": "Causeway",
    "Black Ditch": "Ditch",
    "The Ashen Warrens Stair": "Stair Gate",
    "Wat at the Bad Well": "Wat",
    "Wolf Marsh": "Wolf Marsh",
    "Marsh-Edge Market": "Market",
    "Causeway Bend": "Bend",
    "Hesta at the Old Road Stone": "Hesta",
    "Shrine of One Question": "Shrine",
    "Quin on the Sea Road": "Quin",
    "The Sleeping Cells": "Cells",
    "The Mess": "Mess",
    "The Under-Hall": "Under-Hall",
    "The Shrine": "Shrine",
    "The Scriptorium": "Keyholes",
    "The Trophy Room": "Trophy Rm",
    "The Pantry": "Pantry",
    "The Watch Post": "Watch Post",
    "Ashen Arch": "Ashen Arch",
    "Heart Door": "Heart Door",
    "Bargain Hoard": "Hoard",
    "The Hag's Parlour": "Parlour",
    "The Bargain Floor": "Bargain",
    "Mirror of an Hour Ago": "Mirror",
}


def enable_windows_dpi_awareness() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        try:
            if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
                return True
        except (AttributeError, OSError):
            pass
        for lvl in (2, 1):
            try:
                if ctypes.windll.shcore.SetProcessDpiAwareness(lvl) == 0:
                    return True
            except (AttributeError, OSError):
                pass
        return bool(ctypes.windll.user32.SetProcessDPIAware())
    except Exception:
        return False


class SsgmsBoardView:
    """Flagship 3D Three-Ring Diorama & 100% Mouse-Only Tabletop UI (1920x1080 virtual canvas scaled cleanly)."""

    def __init__(self, screen, pg, base_dir: str | None = None, show_boot_splash: bool = False):
        self.win = screen
        self.text_faults: list[tuple[str, str]] = []   # text that did not fit its box in the last frame drawn
        self.pitch_mode: str | None = None              # "plus3" or "advantage" while the player picks a card to pitch
        self.pg = pg
        self.base_dir = base_dir or BASE_DIR
        self.data_dir = os.path.join(self.base_dir, "data")
        self.save_path = os.path.join(self.base_dir, "saves", "quicksave_v1.json")
        self.chronicle_path = os.path.join(self.base_dir, "saves", "chronicle_v1.json")
        self.autosave_path = os.path.join(self.base_dir, "saves", "autosave_v1.json")   # the game's own; F5 has its own file

        self.canvas = pg.Surface((W, H))
        self._font_cache: dict[tuple[int, bool], object] = {}

        if show_boot_splash:
            self.draw_loading_splash(0.20, "Lighting the hearth at the inn...")

        self.classes_doc = sbg.load_json_data("ssgms_classes_v1.json", self.data_dir)
        self.num_humans = 1
        self.num_ai = 3
        self.mode = "coop"
        self.difficulty = "thick"
        self.seed_idx = 0
        self.adventure_idx = 0                 # which adventure in the box (the welcome's first page picks)
        self.own_dice = False                  # the welcome asks who rolls
        self.dice_pad: dict | None = None      # open while a player enters their own d20
        self.zoom_step = 0                     # 0 whole board, 1 one ring, 2 one space
        self.zoom_shown_step = 0
        self.cam: tuple[float, float, float] | None = None   # (scale, left, top) of the board now shown
        self.session_salt = os.urandom(4).hex()   # so the rivals' classes differ from sitting to sitting
        self.hero_specs = sbg.SsgmsGame.default_hero_specs(
            self.num_humans, self.num_ai, self._seed_name(), self.data_dir, salt=self.session_salt
        )
        self.chargen_seat = 0
        self.chargen_step = "lineage"          # lineage, class, path, gear, name
        self.welcome_step = 0                  # 0 hello, 1 how hard, 2 the dice, 3 the table
        self.welcome_seen = 0                  # the furthest step reached, so the trail can go back and forth

        if show_boot_splash:
            self.draw_loading_splash(0.65, "Laying the table...")

        self.screen_name = "welcome"
        self.game: sbg.SsgmsGame | None = None
        self.folio_seat: int | None = None
        self.folio_tab = "stats"
        self.assist_seat = 0

        # 3D Diorama, Spinner, Glide & Tumbling d20 animation state
        self.spinner_angle = 0.0
        self.spinner_target_angle = 0.0
        self.glide: dict | None = None
        self.d20_tumble: dict | None = None  # {"t": 0..1, "raw": int, "ok": bool, "nat20": bool, "nat1": bool}
        self._diorama_cache: dict[int, object] = {}

        self.mouse_canvas = (-1, -1)
        self.scale_box = (0, 0, 1.0)
        self.buttons: list[dict] = []
        self.tooltips: list[tuple[object, str]] = []
        self._art_cache: dict[tuple[str, int, int], object] = {}
        self._art_raw: dict[str, object] = {}
        self.status_banner = "A mouse is all you need. F5 saves, F9 loads, F11 fills the screen."

        if show_boot_splash:
            self.draw_loading_splash(1.0, "Tabletop ready.")

    # ------------------------------------------------------------------ Dynamic Zero-Truncation Font & Wrap Helpers
    TEXT_FLOOR_PX = 11.0     # no word on the screen is smaller than this, in real window pixels

    def window_k(self) -> float:
        """Real window pixels per canvas pixel (1.0 at 1920 by 1080, two thirds at 1280 by 720)."""
        try:
            ww, wh = self.win.get_size()
            return max(0.25, min(ww / float(W), wh / float(H)))
        except Exception:
            return 1.0

    def eff_size(self, size: int) -> int:
        """Dexter's find 5: a small window is not a shrunk big one. A size that would come out under
        the text floor in the real window is lifted to the floor; larger sizes are left alone."""
        floor_canvas = int(math.ceil(self.TEXT_FLOOR_PX / self.window_k()))
        return max(int(size), floor_canvas)

    def line_h(self, size: int, bold: bool = False) -> int:
        """Height of one line of text at this size, as it will really be drawn."""
        return int(self.font(size, bold).get_linesize())

    def font(self, size: int, bold: bool = False):
        size = self.eff_size(size)
        key = (int(size), bool(bold))
        if key in self._font_cache:
            return self._font_cache[key]
        pg = self.pg
        for sub in (os.path.join("art", "fonts"), "fonts"):
            d = os.path.join(self.base_dir, sub)
            if os.path.isdir(d):
                for fn in sorted(os.listdir(d)):
                    if fn.lower().endswith((".ttf", ".otf")):
                        try:
                            f = pg.font.Font(os.path.join(d, fn), int(size))
                            self._font_cache[key] = f
                            return f
                        except Exception:
                            pass
        sys_font = getattr(pg.font, "SysFont", None)
        if callable(sys_font):
            try:
                f = sys_font("dejavusans", int(size), bold=bold)
                if f is not None:
                    self._font_cache[key] = f
                    return f
            except Exception:
                pass
        f = pg.font.Font(None, int(size))
        self._font_cache[key] = f
        return f

    def draw_fitted_text(
        self,
        surf,
        text: str,
        x: int,
        y: int,
        max_w: int,
        max_size: int = 22,
        min_size: int = 13,
        color=CREAM_TEXT,
        bold: bool = False,
        center: bool = False,
    ):
        """Render single-line text by shrinking font size to fit max_w before ever truncating."""
        s_txt = str(text)
        chosen = self.font(min_size, bold)
        for sz in range(int(max_size), int(min_size) - 1, -1):
            f = self.font(sz, bold)
            if f.size(s_txt)[0] <= max_w:
                chosen = f
                break
        else:
            # It does not fit at the floor. A word is never cut with dots (studio rule): go a little
            # under the floor instead, and note it so a test can find the line and its box.
            pg = self.pg
            floor_c = self.eff_size(min_size)
            for sz in range(floor_c - 1, max(8, int(floor_c * 0.72)) - 1, -1):
                key = ("raw", sz, bool(bold))
                if key not in self._font_cache:
                    try:
                        self._font_cache[key] = pg.font.SysFont("dejavusans", sz, bold=bold)
                    except Exception:
                        self._font_cache[key] = pg.font.Font(None, sz)
                chosen = self._font_cache[key]
                if chosen.size(s_txt)[0] <= max_w:
                    break
            self.text_faults.append((s_txt, "under the floor" if chosen.size(s_txt)[0] <= max_w else "too wide"))
        ts = chosen.render(s_txt, True, color)
        rx = x - ts.get_width() // 2 if center else x
        surf.blit(ts, (rx, y))
        return ts

    def first_fit(self, candidates, max_w: int, min_size: int = 13, bold: bool = False) -> str:
        """The first wording that fits max_w at the smallest size allowed; the last one if none does.
        Give the full wording first and shorter ones after it: nothing is cut with dots."""
        f = self.font(min_size, bold)
        for cand in candidates:
            if f.size(str(cand))[0] <= max_w:
                return str(cand)
        return str(candidates[-1])

    def _wrap_rows(self, f, text: str, max_w: int) -> list[str]:
        """Break a line at spaces so each row fits max_w. A row is never cut inside a word or with dots."""
        rows, cur = [], ""
        for w in str(text).split():
            cand = (cur + " " + w).strip()
            if f.size(cand)[0] <= max_w or not cur:
                cur = cand
            else:
                rows.append(cur)
                cur = w
        if cur:
            rows.append(cur)
        return rows

    def draw_wrapped_text(
        self,
        surf,
        text: str,
        x: int,
        y: int,
        max_w: int,
        size: int = 18,
        color=INK,
        bold: bool = False,
        max_lines: int = 2,
    ) -> int:
        """Word-wrap text within max_w across up to max_lines with zero raw mid-word slicing."""
        f = self.font(size, bold)
        words = str(text).split()
        lines: list[str] = []
        cur = ""
        for w in words:
            cand = (cur + " " + w).strip()
            if f.size(cand)[0] <= max_w:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        if not lines:
            return y
        if len(lines) > max_lines:
            # more lines than the box holds: note it (a test reads this) and show what fits, whole words only
            self.text_faults.append((str(text), f"{len(lines)} lines in a box for {max_lines}"))
            lines = lines[:max_lines]
        lh = max(int(size * 1.25), f.get_linesize())
        for i, ln in enumerate(lines):
            surf.blit(f.render(ln, True, color), (x, y + i * lh))
        return y + len(lines) * lh

    # ------------------------------------------------------------------ Illustrated Startup Loading Screen
    def draw_loading_splash(self, progress: float, caption: str):
        """Flagship Gate 2: Illustrated startup loading screen with brass emblem & progress bar."""
        pg, s = self.pg, self.canvas
        s.fill(SLATE_BG)
        card = pg.Rect(420, 260, 1080, 520)
        pg.draw.rect(s, SLATE_PANEL, card, border_radius=20)
        pg.draw.rect(s, BRASS, card, 4, border_radius=20)
        # Concentric 3D brass rings emblem
        for r_idx, (rx, ry, col) in enumerate(((160, 96, (92, 130, 96)), (110, 66, (124, 112, 162)), (60, 36, GOLD))):
            pg.draw.ellipse(s, col, pg.Rect(960 - rx, 430 - ry + r_idx * 4, rx * 2, ry * 2), 4)
        self.draw_fitted_text(s, GAME_TITLE.upper(), 960, 300, 960, 42, 24, GOLD, bold=True, center=True)
        self.draw_fitted_text(s, caption, 960, 580, 900, 24, 16, CREAM_TEXT, bold=False, center=True)
        bar_bg = pg.Rect(560, 640, 800, 30)
        pg.draw.rect(s, (14, 18, 24), bar_bg, border_radius=10)
        fill_w = max(12, int(792 * max(0.0, min(1.0, float(progress)))))
        pg.draw.rect(s, GOLD, pg.Rect(564, 644, fill_w, 22), border_radius=8)
        pg.draw.rect(s, BRASS, bar_bg, 2, border_radius=10)
        self.present()
        disp = getattr(pg, "display", None)
        if disp is not None and hasattr(disp, "flip"):
            try:
                disp.flip()
            except Exception:
                pass

    # ------------------------------------------------------------------ Coordinate & Art Helpers
    def window_to_canvas(self, pos: tuple[int, int]) -> tuple[int, int]:
        ox, oy, k = self.scale_box
        if k <= 0:
            return pos
        return (int((pos[0] - ox) / k), int((pos[1] - oy) / k))

    def resolve_art_path(self, filename: str) -> str | None:
        for sub in (os.path.join("art", "standees"), os.path.join("art", "ui"), "art"):
            cand = os.path.join(self.base_dir, sub, filename)
            if os.path.isfile(cand):
                return cand
        return None

    def load_art_raw(self, filename: str):
        """The picture as it is on disk, loaded once."""
        if filename in self._art_raw:
            return self._art_raw[filename]
        raw = None
        path = self.resolve_art_path(filename)
        if path:
            try:
                raw = self.pg.image.load(path)
                if hasattr(raw, "convert_alpha"):
                    raw = raw.convert_alpha()
            except Exception:
                raw = None
        self._art_raw[filename] = raw
        return raw

    def load_art_scaled(self, filename: str, w: int, h: int):
        key = (filename, int(w), int(h))
        if key in self._art_cache:
            return self._art_cache[key]
        raw = self.load_art_raw(filename)
        scaled = None
        if raw is not None:
            try:
                scaled = self.pg.transform.smoothscale(raw, (max(1, int(w)), max(1, int(h))))
            except Exception:
                scaled = None
        if len(self._art_cache) > 400:
            self._art_cache.clear()
        self._art_cache[key] = scaled
        return scaled

    def load_art_fit(self, filename: str, max_w: int, max_h: int):
        """Scaled to fit inside max_w x max_h without changing the picture's shape."""
        raw = self.load_art_raw(filename)
        if raw is None:
            return None
        rw, rh = raw.get_size()
        k = min(max_w / float(max(1, rw)), max_h / float(max(1, rh)))
        return self.load_art_scaled(filename, max(1, int(round(rw * k))), max(1, int(round(rh * k))))

    def fill_alpha(self, rect, rgba, radius: int = 0):
        """A see-through rounded box (for nameplates and glows)."""
        pg = self.pg
        if rect.w <= 0 or rect.h <= 0:
            return
        layer = pg.Surface((rect.w, rect.h), pg.SRCALPHA)
        pg.draw.rect(layer, rgba, pg.Rect(0, 0, rect.w, rect.h), border_radius=radius)
        self.canvas.blit(layer, rect.topleft)

    def disc_alpha(self, cx: int, cy: int, rad: int, rgba):
        pg = self.pg
        if rad <= 0:
            return
        layer = pg.Surface((rad * 2, rad * 2), pg.SRCALPHA)
        pg.draw.circle(layer, rgba, (rad, rad), rad)
        self.canvas.blit(layer, (cx - rad, cy - rad))

    def ellipse_alpha(self, rect, rgba, surf=None):
        """A see-through ellipse (pygame's own ellipse ignores alpha on an opaque surface)."""
        pg = self.pg
        if rect.w <= 0 or rect.h <= 0:
            return
        tmp = pg.Surface((rect.w, rect.h), pg.SRCALPHA)
        pg.draw.ellipse(tmp, rgba, tmp.get_rect())
        (surf or self.canvas).blit(tmp, rect.topleft)

    def _rim_light(self, standee_id: str, img, colour):
        """A thin lit edge round a painted figure, in the colour of the light where it stands. Cached."""
        pg = self.pg
        key = (standee_id, img.get_width(), img.get_height(), tuple(colour))
        cache = self.__dict__.setdefault("_rim_cache", {})
        if key not in cache:
            try:
                outline = pg.mask.from_surface(img, 60).outline(2)
                rl = pg.Surface(img.get_size(), pg.SRCALPHA)
                if len(outline) > 2:
                    pg.draw.lines(rl, (*colour[:3], 120), True, outline, 2)
                    # the light comes from above: fade the edge out toward the feet
                    hgt = img.get_height()
                    fade = pg.Surface(img.get_size(), pg.SRCALPHA)
                    for yy in range(hgt):
                        a = int(255 * max(0.0, 1.0 - (yy / float(hgt)) ** 1.6))
                        pg.draw.line(fade, (255, 255, 255, a), (0, yy), (img.get_width(), yy))
                    rl.blit(fade, (0, 0), special_flags=pg.BLEND_RGBA_MULT)
                cache[key] = rl
            except Exception:
                cache[key] = None
            if len(cache) > 400:
                cache.clear()
        return cache[key]

    def mask_buttons(self, rect):
        """Nothing under an open panel can be clicked or hovered through it."""
        self.buttons = [b for b in self.buttons if not b["rect"].colliderect(rect)]
        self.tooltips = [tp for tp in self.tooltips if not tp[0].colliderect(rect)]

    def draw_standee(
        self,
        surf,
        standee_id: str,
        cx: int,
        foot_y: int,
        height: int,
        ring_col=BRASS,
        label: str = "",
        active_glow: bool = False,
        base: bool = True,
        rim=None,
    ):
        """An upright standee: a soft ground shadow, a base disc in the seat's colour, the painted figure,
        and (rim) a thin edge of the light of the place it stands in."""
        pg = self.pg
        w = max(28, int(height * 0.64))
        if base:
            bh = max(12, int(height * 0.22))
            # soft oval shadow, thrown a little to the right and down
            self.ellipse_alpha(pg.Rect(cx - int(w * 0.62), foot_y - bh // 2 + 3, int(w * 1.62), int(bh * 1.25)), (4, 6, 10, 96), surf)
            pg.draw.ellipse(surf, (8, 10, 14), pg.Rect(cx - int(w * 0.60), foot_y - bh // 2 + 2, int(w * 1.20), bh))
            if active_glow:
                pg.draw.ellipse(surf, GOLD, pg.Rect(cx - int(w * 0.64), foot_y - bh // 2 - 1, int(w * 1.28), bh + 4), 3)
            base_r = pg.Rect(cx - w // 2, foot_y - bh // 2, w, max(10, bh - 4))
            pg.draw.ellipse(surf, (24, 28, 38), base_r)
            pg.draw.ellipse(surf, GOLD if active_glow else ring_col, base_r, 3)

        img = self.load_art_fit(standee_id, int(height * 0.9), height)
        if img is not None:
            surf.blit(img, (cx - img.get_width() // 2, foot_y - img.get_height()))
            if rim is not None and height >= 60:
                rl = self._rim_light(standee_id, img, rim)
                if rl is not None:
                    surf.blit(rl, (cx - img.get_width() // 2, foot_y - img.get_height()))
        else:
            # Faceted 3D-lit standee silhouette (split left-lit / right-shaded planes + rim highlight)
            base_c = (64, 86, 122)
            if "boss_" in standee_id:
                base_c = (138, 44, 38)
            elif "mob_" in standee_id:
                base_c = (56, 62, 82)
            elif "patron_" in standee_id:
                base_c = (64, 112, 86)
            lit_c = tuple(min(255, v + 28) for v in base_c)
            shd_c = tuple(max(12, v - 22) for v in base_c)

            top_y = foot_y - int(height * 0.75)
            sh_y = foot_y - int(height * 0.62)
            left_half = [(cx, foot_y - 6), (cx - w // 3, foot_y - 6), (cx - w // 2 + 3, sh_y), (cx, top_y)]
            right_half = [(cx, foot_y - 6), (cx, top_y), (cx + w // 2 - 3, sh_y), (cx + w // 3, foot_y - 6)]
            pg.draw.polygon(surf, lit_c, left_half)
            pg.draw.polygon(surf, shd_c, right_half)
            outline = [(cx - w // 3, foot_y - 6), (cx - w // 2 + 3, sh_y), (cx, top_y), (cx + w // 2 - 3, sh_y), (cx + w // 3, foot_y - 6)]
            pg.draw.polygon(surf, GOLD if (active_glow or "boss_" in standee_id) else ring_col, outline, 3)

            head_r = max(10, int(height * 0.14))
            head_y = foot_y - int(height * 0.84)
            pg.draw.circle(surf, PARCHMENT_DIM, (cx + 2, head_y + 1), head_r)
            pg.draw.circle(surf, PARCHMENT, (cx - 1, head_y - 1), max(4, head_r - 2))
            pg.draw.circle(surf, GOLD if active_glow else ring_col, (cx, head_y), head_r, 3)
            if "boss_" in standee_id:
                pg.draw.polygon(surf, GOLD, [(cx - head_r, head_y - 5), (cx - head_r - 15, head_y - 28), (cx - 4, head_y - head_r)])
                pg.draw.polygon(surf, GOLD, [(cx + head_r, head_y - 5), (cx + head_r + 15, head_y - 28), (cx + 4, head_y - head_r)])

        if label:
            # the plate grows to hold a long name (up to 290 wide); a longer one takes two rows. Never cut with dots.
            f_lab = self.font(12, True)
            rows = [str(label)]
            if f_lab.size(rows[0])[0] > 290 - 10:
                rows = self._wrap_rows(f_lab, rows[0], 290 - 10)[:2]
            max_lw = max(84, w + 32, min(290, max(self.font(13, True).size(r)[0] for r in rows) + 18))
            lh = f_lab.get_linesize()
            tag = pg.Rect(cx - max_lw // 2, foot_y + 7, max_lw, 24 if len(rows) == 1 else 2 * lh + 8)
            pg.draw.rect(surf, SLATE_PANEL, tag, border_radius=6)
            pg.draw.rect(surf, GOLD if active_glow else ring_col, tag, 1, border_radius=6)
            if len(rows) == 1:
                self.draw_fitted_text(surf, label, tag.centerx, tag.y + 3, max_lw - 10, 16, 12, CREAM_TEXT, bold=True, center=True)
            else:
                for i, row in enumerate(rows):
                    self.draw_fitted_text(surf, row, tag.centerx, tag.y + 4 + i * lh, max_lw - 10, 12, 12, CREAM_TEXT, bold=True, center=True)

    # ------------------------------------------------------------------ Mouse-Only Button Widget
    def add_button(
        self,
        rect_tuple: tuple[int, int, int, int],
        label: str,
        callback,
        enabled: bool = True,
        selected: bool = False,
        tooltip: str = "",
        disabled_reason: str = "",
        fill_override=None,
    ):
        assert not re.match(r"^\s*[\[\(]?\d+[\]\)\.]\s+", label), f"Numeric prefix forbidden on mouse-only button: {label}"
        pg, s = self.pg, self.canvas
        r = pg.Rect(*rect_tuple)
        hovered = r.collidepoint(self.mouse_canvas)

        if not enabled:
            bg, hi_bar, edge, fg = (40, 44, 54), (52, 56, 68), (86, 92, 106), (138, 142, 156)
        elif selected:
            bg, hi_bar, edge, fg = GOLD, (255, 232, 156), CREAM_TEXT, INK
        elif hovered:
            bg, hi_bar, edge, fg = (80, 66, 42), (112, 92, 58), GOLD, CREAM_TEXT
        else:
            bg = fill_override or SLATE_HI
            hi_bar = tuple(min(255, c + 16) for c in bg)
            edge, fg = BRASS, CREAM_TEXT

        # 3D drop bevel + top specular highlight strip
        pg.draw.rect(s, (10, 12, 18), pg.Rect(r.x, r.y + 3, r.w, r.h), border_radius=10)
        pg.draw.rect(s, bg, r, border_radius=10)
        if r.h >= 34:
            pg.draw.rect(s, hi_bar, pg.Rect(r.x + 4, r.y + 3, max(4, r.w - 8), max(6, r.h // 4)), border_radius=6)
        pg.draw.rect(s, edge, r, 3 if (selected or hovered) else 2, border_radius=10)

        max_sz = 21 if r.h >= 44 else 17
        ty = r.y + (r.h - max_sz) // 2 - 1
        self.draw_fitted_text(s, label, r.centerx, ty, max(24, r.w - 18), max_sz, 12, fg, bold=True, center=True)

        if enabled and callback is not None:
            self.buttons.append({"rect": r, "cb": callback, "label": label})

        tip_text = tooltip
        if not enabled and disabled_reason:
            tip_text = (tip_text + " | " if tip_text else "") + f"Unavailable: {disabled_reason}"
        if tip_text:
            self.tooltips.append((r, tip_text))
        return r

    # ------------------------------------------------------------------ 3D Stepped Diorama Geometry & Animations
    def ring_space_xy(self, ring_name: str, index: int) -> tuple[int, int]:
        """Centre of a place, in board units at the whole-board step, for the board picture in use."""
        return th.ring_space_xy(ring_name, index, self.board_layout)

    @property
    def board_layout(self) -> str:
        """Which board picture is in the art folder: a square one is Crystal's round board, a wide one the first mat."""
        if getattr(self, "_board_layout", None) is None:
            raw = self.load_art_raw("board_three_rings_mat.png")
            self._board_layout = "round" if (raw is not None and abs(raw.get_width() - raw.get_height()) <= raw.get_height() // 20) else "classic"
        return self._board_layout

    def _round_board_surface(self, sc: float):
        """Crystal's square board, 732 board units tall, set in the middle of the board's own rectangle; the
        strips left and right of it are its own flagstones mirrored, so the floor runs on to the frame."""
        key = ("round-board", int(round(ORACLE_RECT[2] * sc)), int(round(ORACLE_RECT[3] * sc)))
        if key in self._art_cache:
            return self._art_cache[key]
        pg = self.pg
        side = key[2]
        mat = self.load_art_scaled("board_three_rings_mat.png", side, side)
        surf = None
        if mat is not None:
            surf = pg.Surface((key[1], side))
            x0 = (key[1] - side) // 2
            surf.blit(mat, (x0, 0))
            strip_w = x0 + 1
            if strip_w > 0:
                # only the mat's corners are bare floor (the ring reaches almost to its edges), so the side
                # strips are laid from the two top corners, mirrored and stacked, then shaded toward the frame
                ph = max(8, int(side * 0.19))
                for is_left in (True, False):
                    src_x = 0 if is_left else side - strip_w
                    patch = pg.transform.flip(mat.subsurface(pg.Rect(src_x, 0, strip_w, ph)), True, False)
                    dst_x = x0 - strip_w if is_left else x0 + side
                    y, flip = 0, False
                    while y < side:
                        surf.blit(pg.transform.flip(patch, False, True) if flip else patch, (dst_x, y))
                        y += ph
                        flip = not flip
                shade = pg.Surface((strip_w, side), pg.SRCALPHA)
                for i in range(strip_w):
                    a = int(120 * (1.0 - i / float(strip_w)))
                    pg.draw.line(shade, (6, 8, 12, a), (i, 0), (i, side))
                surf.blit(shade, (x0 - strip_w, 0))
                surf.blit(pg.transform.flip(shade, True, False), (x0 + side, 0))
        if len(self._art_cache) > 400:
            self._art_cache.clear()
        self._art_cache[key] = surf
        return surf

    def load_art_cover(self, filename: str, w: int, h: int):
        """The picture scaled to cover w by h, its middle kept and the overhang cut off (never stretched)."""
        key = ("cover", filename, int(w), int(h))
        if key in self._art_cache:
            return self._art_cache[key]
        raw = self.load_art_raw(filename)
        out = None
        if raw is not None:
            k = max(w / raw.get_width(), h / raw.get_height())
            big = self.load_art_scaled(filename, int(math.ceil(raw.get_width() * k)), int(math.ceil(raw.get_height() * k)))
            if big is not None:
                out = big.subsurface(self.pg.Rect((big.get_width() - w) // 2, (big.get_height() - h) // 2, w, h)).copy()
        self._art_cache[key] = out
        return out

    def bp(self, x: float, y: float) -> tuple[int, int]:
        """Board point to canvas point through the camera. The board, the places, the standees
        and the click areas all go through this one function, so they cannot drift apart."""
        sc, left, top = self.cam or (1.0, BOARD_SPACE[0], BOARD_SPACE[1])
        k = sc * BOARD_K
        return (int(round(BOARD_RECT[0] + (x - left) * k)), int(round(BOARD_RECT[1] + (y - top) * k)))

    def hero_board_xy(self, h) -> tuple[float, float]:
        """Where a hero stands on the board (whole-board pixels), mid-glide included."""
        if self.glide and self.glide["seat"] == h.seat:
            tt = self.glide["t"]
            ease = tt * tt * (3 - 2 * tt)
            gx = self.glide["p0"][0] + (self.glide["p1"][0] - self.glide["p0"][0]) * ease
            gy = self.glide["p0"][1] + (self.glide["p1"][1] - self.glide["p0"][1]) * ease - 28 * math.sin(math.pi * tt)
            return (gx, gy)
        g = self.game
        bx, by = self.ring_space_xy(h.ring, h.space)
        mates = [o.seat for o in g.heroes if o.ring == h.ring and o.space == h.space] if g else [h.seat]
        k = mates.index(h.seat) if h.seat in mates else 0
        # Dexter's find 2: several heroes on one space stand side by side, clear of the space's name.
        # feet at the lower edge of the painted circle, so a tall hero keeps clear of the place behind
        if len(mates) <= 3:
            return (bx + (k - (len(mates) - 1) / 2.0) * 52, by + 32)
        # Dexter 19:21 Dec 28: four on one place overlapped. Two stand in front; the rest a step behind and above.
        if k < 2:
            return (bx + (k - 0.5) * 60, by + 34)
        back = len(mates) - 2
        return (bx + ((k - 2) - (back - 1) / 2.0) * (64 if back == 2 else 46), by + 34 - 46)

    def update_camera(self):
        """Follow the hero whose turn it is. While a player picks where to go, show every choice."""
        g = self.game
        bx, by, bw, bh = BOARD_SPACE
        step = max(0, min(len(th.ZOOM_SCALES) - 1, int(self.zoom_step)))
        cur = g.current_hero
        follow = cur
        if self.glide:
            follow = next((o for o in g.heroes if o.seat == self.glide["seat"]), cur)
        fx, fy = self.hero_board_xy(follow)
        fy -= HERO_STANDEE_H * 0.35
        if step > 0 and g.phase == "move" and g.legal_moves and cur.human and not self.glide:
            pts = [self.ring_space_xy(cur.ring, cur.space)] + [self.ring_space_xy(m["ring"], m["space"]) for m in g.legal_moves]
            x0, x1 = min(q[0] for q in pts) - 64, max(q[0] for q in pts) + 64
            y0, y1 = min(q[1] for q in pts) - (HERO_STANDEE_H + 16), max(q[1] for q in pts) + 56
            step = th.best_zoom_step_for_box(bw, bh, x1 - x0, y1 - y0, step)
            fx, fy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        sc, left, top = th.zoom_window(bx, by, bw, bh, fx, fy, step)
        if self.cam is None or abs(self.cam[0] - sc) > 1e-6:
            self.cam = (sc, left, top)
        else:
            cl = self.cam[1] + (left - self.cam[1]) * 0.30
            ct = self.cam[2] + (top - self.cam[2]) * 0.30
            if abs(cl - left) < 0.75:
                cl = left
            if abs(ct - top) < 0.75:
                ct = top
            self.cam = (sc, cl, ct)
        self.zoom_shown_step = step

    def set_zoom(self, step: int):
        self.zoom_step = max(0, min(len(th.ZOOM_SCALES) - 1, int(step)))
        self.status_banner = f"Zoom: {th.ZOOM_LABELS[self.zoom_step]}."

    def _draw_board_ground(self, board_r, doom_bell: int) -> bool:
        """The painted board (kept in its own shape), or a drawn one if the picture is missing.
        Returns True when the painted board was drawn."""
        pg, s = self.pg, self.canvas
        sc = (self.cam[0] if self.cam else 1.0) * BOARD_K
        doom_ratio = min(1.0, max(0.0, doom_bell / 12.0))
        amb = (int(20 + 28 * doom_ratio), int(24 + 6 * (1.0 - doom_ratio)), int(34 - 10 * doom_ratio))
        pg.draw.rect(s, amb, board_r, border_radius=16)

        cx, cy = self.bp(BOARD_CX, BOARD_CY)
        if self.board_layout == "round":
            mat, crop_x = self._round_board_surface(sc), 0
        else:
            mw, crop_x, _bh = th.painted_mat_crop_rect(ORACLE_RECT[2], ORACLE_RECT[3])
            mat = self.load_art_scaled("board_three_rings_mat.png", int(round(mw * sc)), int(round(ORACLE_RECT[3] * sc)))
        if mat is not None:
            s.blit(mat, self.bp(ORACLE_RECT[0] - crop_x, ORACLE_RECT[1]))
            # the Heart glows hotter as the bells climb
            if doom_bell > 0:
                self.disc_alpha(cx, cy, int(104 * sc), (236, 122, 44, int(18 + 70 * doom_ratio)))
            return True

        tiers = (
            (368, 350, 18, (36, 48, 42), (18, 24, 22), RING_COLORS["outer"]),
            (266, 254, 16, (28, 30, 46), (14, 15, 26), RING_COLORS["middle"]),
            (174, 168, 14, (int(52 + 64 * doom_ratio), int(30 + 18 * doom_ratio), 28), (28, 14, 14),
             (int(196 + 48 * doom_ratio), int(122 + 40 * doom_ratio), 76)),
        )
        for rx, ry, depth, top_c, wall_c, rim_c in tiers:
            rx, ry, depth = int(rx * sc), int(ry * sc), int(depth * sc)
            pg.draw.ellipse(s, (8, 10, 14), pg.Rect(cx - rx - 6, cy - ry + depth + 4, (rx + 6) * 2, ry * 2))
            pg.draw.ellipse(s, wall_c, pg.Rect(cx - rx, cy - ry + depth, rx * 2, ry * 2))
            pg.draw.ellipse(s, top_c, pg.Rect(cx - rx, cy - ry, rx * 2, ry * 2))
            pg.draw.ellipse(s, rim_c, pg.Rect(cx - rx, cy - ry, rx * 2, ry * 2), 4)
        glow_r = int((78 + 26 * doom_ratio) * sc)
        pg.draw.ellipse(s, (int(96 + 96 * doom_ratio), int(56 + 36 * doom_ratio), 32),
                        pg.Rect(cx - glow_r, cy - int(glow_r * 0.9), glow_r * 2, int(glow_r * 1.8)))
        return False

    def _draw_board(self):
        """The board, its places, the standees and then the nameplates, all through one camera."""
        pg, s = self.pg, self.canvas
        g = self.game
        board_r = pg.Rect(*BOARD_RECT)
        self.update_camera()
        sc = self.cam[0] * BOARD_K      # canvas pixels per board unit
        s.set_clip(board_r)
        has_mat = self._draw_board_ground(board_r, g.shown_bell)

        cur = g.current_hero
        legal_lookup = {(m["ring"], m["space"]): m for m in g.legal_moves} if (g.phase == "move" and cur.human) else {}
        places = []
        for ring_name in ("outer", "middle", "inner"):
            rcol = RING_COLORS[ring_name]
            for sp in g.ring_spaces(ring_name):
                sx, sy = self.bp(*self.ring_space_xy(ring_name, sp["index"]))
                is_legal = (ring_name, sp["index"]) in legal_lookup
                rad = max(10, int(34 * sc))
                if not has_mat:
                    pg.draw.circle(s, (10, 12, 18), (sx, sy + max(2, int(4 * sc))), rad)
                    pg.draw.circle(s, (64, 46, 36) if sp["kind"] in ("gate", "boss") else (30, 36, 50), (sx, sy), rad)
                    pg.draw.circle(s, rcol, (sx, sy), rad, 2)
                elif self.board_layout == "round":
                    # the round board has no painted places: a worn stone disc in a brass rim, a little see-through
                    # so the board's own lines carry on under it; gates and the drake's vault get a warmer stone
                    rad = max(9, int(30 * sc))
                    rim = max(2, int(3.5 * sc))
                    self.disc_alpha(sx, sy + max(2, int(5 * sc)), rad + rim, (4, 6, 10, 130))
                    warm = sp["kind"] in ("gate", "boss")
                    tint = {"outer": (84, 80, 72), "middle": (50, 70, 104), "inner": (112, 88, 44)}[ring_name]   # stone, blue, brass
                    glow = {"outer": (150, 142, 126), "middle": (104, 132, 176), "inner": (176, 144, 80)}[ring_name]
                    self.disc_alpha(sx, sy, rad, (70, 52, 40, 205) if warm else tint + (212,))
                    self.disc_alpha(sx, sy + max(1, int(4 * sc)), max(4, rad - rim - max(2, int(4 * sc))), (128, 108, 84, 60) if warm else glow + (64,))
                    pg.draw.circle(s, (56, 42, 20), (sx, sy), rad + 1, rim + 2)
                    pg.draw.circle(s, BRASS, (sx, sy), rad, rim)
                    pg.draw.circle(s, rcol, (sx, sy), rad - rim, max(1, int(1.5 * sc)))
                if is_legal:
                    self.disc_alpha(sx, sy, rad + max(4, int(6 * sc)), (244, 206, 102, 92))
                    pg.draw.circle(s, GOLD, (sx, sy), rad + max(4, int(6 * sc)), max(3, int(4 * sc)))
                    pg.draw.circle(s, CREAM_TEXT, (sx, sy), rad + max(4, int(6 * sc)) + 3, 1)
                places.append((ring_name, sp, sx, sy, is_legal, rcol))

        # the frame goes on before the standees: a hero on the top places stands a little over it
        s.set_clip(None)
        pg.draw.rect(s, BRASS, board_r, 3, border_radius=16)
        s.set_clip(pg.Rect(board_r.x, board_r.y - 44, board_r.w, board_r.h + 44))

        # the adventure's guardian waits in the middle of the Heart
        bcx, bcy = self.bp(BOARD_CX, BOARD_CY + 40)
        ember = (255, int(132 - 44 * min(1.0, g.shown_bell / 12.0)), 48)
        ring_light = {"outer": (255, 206, 138), "middle": (255, 158, 78), "inner": ember}
        self.draw_standee(s, str(g.pack.get("guardian", {}).get("standee_id") or "boss_sten_quarry.png"), bcx, bcy, int(128 * sc), GOLD, active_glow=g.heart_gate_open, rim=ember)

        # heroes, the far ones first
        order = sorted(((self.hero_board_xy(h), h) for h in g.heroes), key=lambda it: it[0][1])
        for (hx, hy), h in order:
            px, py = self.bp(hx, hy)
            self.draw_standee(s, h.standee_id, px, py, int(HERO_STANDEE_H * sc), SEAT_COLORS[h.seat],
                              active_glow=(h.seat == g.turn_seat and not g.finished), rim=ring_light[h.ring])

        # nameplates last, so a standee never hides the name of the place it stands on
        s.set_clip(board_r)
        f_sz = max(13, min(22, int(round(10.5 * sc))))   # Dexter's find 4: smaller plates, half see-through
        font = self.font(f_sz, True)
        for ring_name, sp, sx, sy, is_legal, rcol in places:
            raw_nm = sp.get("label") or sp["name"]
            short_nm = SHORT_SPACE_LABELS.get(raw_nm, raw_nm)
            tw = font.size(short_nm)[0]
            pill = pg.Rect(0, 0, tw + 16, f_sz + 9)
            pill.centerx = sx
            pill.y = sy + int(22 * sc)
            if is_legal:
                pg.draw.rect(s, GOLD, pill, border_radius=pill.h // 2)
                pg.draw.rect(s, INK, pill, 2, border_radius=pill.h // 2)
                s.blit(font.render(short_nm, True, INK), (pill.x + 8, pill.y + 3))
            else:
                self.fill_alpha(pill, (12, 14, 20, 150), radius=pill.h // 2)
                pg.draw.rect(s, rcol, pill, 1, border_radius=pill.h // 2)
                s.blit(font.render(short_nm, True, CREAM_TEXT), (pill.x + 8, pill.y + 3))
            hit = pg.Rect(sx - int(44 * sc), sy - int(44 * sc), int(88 * sc), int(88 * sc)).union(pill).clip(board_r)
            if hit.w <= 0 or hit.h <= 0:
                continue
            tip = (f"{g.pack['guardian']['name']} is met here." if sp["kind"] == "boss"
                   else f"{raw_nm} ({g.place_name(ring_name)}, {sp['kind']})")
            if is_legal:
                mv = legal_lookup[(ring_name, sp["index"])]
                self.buttons.append({
                    "rect": hit,
                    "cb": lambda rn=ring_name, si=sp["index"]: self._click_destination(rn, si),
                    "label": f"Glide to {mv['name']}",
                })
                tip += f". Click to move here ({mv['reason']})."
            self.tooltips.append((hit, tip))

        qx, qy = self.bp(BOARD_CX, BOARD_CY + 40)
        q_txt = g.words["guardian_short"]
        boss_sp = next((sp for sp in g.pack["rings"]["inner"] if sp.get("kind") == "boss"), None)
        if boss_sp:
            self.tooltips.append((pg.Rect(qx - int(60 * sc), qy - int(130 * sc), int(120 * sc), int(170 * sc)),
                                  f"{g.pack['guardian']['name']} waits in {g.place_name('inner')}. You meet on the place marked "
                                  f"{SHORT_SPACE_LABELS.get(boss_sp['name'], boss_sp['name'])}, and you must land on it exactly."))
        q_pill = pg.Rect(0, 0, font.size(q_txt)[0] + 16, f_sz + 9)
        q_pill.centerx, q_pill.y = qx, qy + int(8 * sc)
        self.fill_alpha(q_pill, (40, 16, 14, 224), radius=q_pill.h // 2)
        pg.draw.rect(s, GOLD, q_pill, 1, border_radius=q_pill.h // 2)
        s.blit(font.render(q_txt, True, GOLD), (q_pill.x + 8, q_pill.y + 3))

        s.set_clip(None)

        # three zoom steps (also the mouse wheel over the board)
        if g.phase != "encounter" and self.folio_seat is None and not g.finished:
            tips = ("See the whole board.", "Closer: about one ring around the hero whose turn it is.",
                    "Closest: the place the hero stands on and its neighbours.")
            for zi, zl in enumerate(th.ZOOM_LABELS):
                self.add_button((board_r.x + 12, board_r.bottom - 12 - (3 - zi) * 46 + 6, 164, 40), zl,
                                lambda k=zi: self.set_zoom(k), selected=(self.zoom_step == zi),
                                tooltip=tips[zi] + " The mouse wheel over the board does the same.")

    def start_glide(self, seat: int, from_ring: str, from_space: int, to_ring: str, to_space: int):
        p0 = self.ring_space_xy(from_ring, from_space)
        p1 = self.ring_space_xy(to_ring, to_space)
        self.glide = {"seat": seat, "p0": p0, "p1": p1, "t": 0.0}

    def start_d20_tumble(self, res: dict):
        self.d20_tumble = {
            "t": 0.0,
            "raw": int(res["raw"]),
            "ok": bool(res["ok"]),
            "nat20": bool(res.get("nat20")),
            "nat1": bool(res.get("nat1")),
        }

    def step_animations(self, dt: float = 0.08):
        if abs(self.spinner_target_angle - self.spinner_angle) > 0.5:
            self.spinner_angle += (self.spinner_target_angle - self.spinner_angle) * 0.28
        else:
            self.spinner_angle = self.spinner_target_angle
        if self.glide is not None:
            self.glide["t"] = min(1.0, self.glide["t"] + max(0.05, dt * 2.4))
            if self.glide["t"] >= 1.0:
                self.glide = None
        if self.d20_tumble is not None:
            self.d20_tumble["t"] = min(1.0, self.d20_tumble["t"] + max(0.08, dt * 2.8))

    def _draw_3d_d20(self, surf, cx: int, cy: int, radius: int, shown_val: str | int, ok: bool | None = None, nat20: bool = False, nat1: bool = False):
        """Flagship Gate 4: Faceted 3D icosahedron d20 with specular top facets & Nat 20/1 particle burst."""
        pg = self.pg
        pts = [
            (int(cx + radius * math.cos(-math.pi / 2 + i * math.pi / 3)), int(cy + radius * math.sin(-math.pi / 2 + i * math.pi / 3)))
            for i in range(6)
        ]
        # Drop shadow
        sh_pts = [(x + 4, y + 6) for x, y in pts]
        pg.draw.polygon(surf, (8, 10, 14), sh_pts)

        if nat20:
            face_hi, face_lo, rim = (255, 224, 112), (204, 152, 42), CREAM_TEXT
            for k in range(8):
                ang = k * math.pi / 4
                px = int(cx + (radius + 14) * math.cos(ang))
                py = int(cy + (radius + 14) * math.sin(ang))
                pg.draw.circle(surf, GOLD, (px, py), 4)
        elif nat1:
            face_hi, face_lo, rim = (224, 82, 74), (136, 34, 32), GOLD
            for k in range(6):
                ang = k * math.pi / 3 + 0.3
                px = int(cx + (radius + 12) * math.cos(ang))
                py = int(cy + (radius + 12) * math.sin(ang))
                pg.draw.circle(surf, CRIMSON, (px, py), 4)
        elif ok is True:
            face_hi, face_lo, rim = (72, 184, 122), (38, 118, 74), GOLD
        elif ok is False:
            face_hi, face_lo, rim = (206, 128, 52), (138, 78, 28), BRASS
        else:
            face_hi, face_lo, rim = (78, 92, 124), (44, 54, 76), GOLD

        pg.draw.polygon(surf, face_lo, pts)
        # Inner triangle facet (lit front face)
        inner = [
            (cx, cy - int(radius * 0.62)),
            (cx - int(radius * 0.56), cy + int(radius * 0.36)),
            (cx + int(radius * 0.56), cy + int(radius * 0.36)),
        ]
        pg.draw.polygon(surf, face_hi, inner)
        pg.draw.polygon(surf, rim, inner, 2)
        for vx, vy in ((pts[0], inner[0]), (pts[2], inner[2]), (pts[4], inner[1])):
            pg.draw.line(surf, rim, vx, vy, 2)
        pg.draw.polygon(surf, rim, pts, 3)
        self.draw_fitted_text(surf, str(shown_val), cx, cy - 12, int(radius * 0.95), 24, 14, INK if nat20 else CREAM_TEXT, bold=True, center=True)

    # ------------------------------------------------------------------ Setup & Save/Load Actions
    def _rebuild_specs(self):
        self.num_humans = max(1, min(4, self.num_humans))
        max_ai = min(5, 6 - self.num_humans)
        self.num_ai = max(1 if self.num_humans == 1 else 0, min(max_ai, self.num_ai))
        if self.num_humans + self.num_ai < 2:
            self.num_ai = 2 - self.num_humans
        self.hero_specs = sbg.SsgmsGame.default_hero_specs(
            self.num_humans, self.num_ai, self._seed_name(), self.data_dir, salt=self.session_salt
        )
        self.chargen_seat = min(self.chargen_seat, len(self.hero_specs) - 1)

    # ---- which adventure: the one in play, or the one the welcome is showing ----
    def _adventure_name(self) -> str:
        return sbg.ADVENTURE_ORDER[getattr(self, "adventure_idx", 0) % len(sbg.ADVENTURE_ORDER)]

    def _adventure_pack(self) -> dict:
        """The pack of the game in play; on the welcome and in hero-making, the pack that was picked there."""
        if getattr(self, "game", None) is not None and getattr(self, "screen_name", "") == "table":
            return self.game.pack
        name = self._adventure_name()
        cache = self.__dict__.setdefault("_pack_cache", {})
        if name not in cache:
            try:
                cache[name] = sbg.load_adventure_pack(name, self.data_dir)
            except Exception:
                cache[name] = {}
        return cache[name]

    def _adventure_words(self) -> dict:
        return sbg.adventure_words(self._adventure_pack())

    def _seed_name(self) -> str:
        seeds = self._adventure_words()["seeds"]
        return seeds[getattr(self, "seed_idx", 0) % len(seeds)]

    def _next_adventure(self):
        self.adventure_idx = (self.adventure_idx + 1) % len(sbg.ADVENTURE_ORDER)
        self.seed_idx = 0
        self._rebuild_specs()
        self.status_banner = f"On the table now: {self._adventure_pack().get('title', 'an adventure')}."

    def _adjust_humans(self, delta: int):
        self.num_humans = max(1, min(4, self.num_humans + delta))
        if self.num_humans + self.num_ai > 6:
            self.num_ai = 6 - self.num_humans
        self._rebuild_specs()

    def _adjust_ai(self, delta: int):
        max_ai = min(5, 6 - self.num_humans)
        min_ai = max(0, 2 - self.num_humans)
        self.num_ai = max(min_ai, min(max_ai, self.num_ai + delta))
        self._rebuild_specs()

    def auto_roll_seat(self, seat: int):
        fresh = sbg.SsgmsGame.default_hero_specs(
            self.num_humans, self.num_ai, f"{self._seed_name()}-{seat}-{len(self.buttons)}", self.data_dir
        )
        keep_human = self.hero_specs[seat]["human"]
        self.hero_specs[seat] = fresh[seat % len(fresh)]
        self.hero_specs[seat]["human"] = keep_human
        self.status_banner = f"Rolled a fresh lineage, class and gear for {self.hero_specs[seat]['name']}."

    def launch_expedition(self):
        self._settle_hero_names()
        self.game = sbg.SsgmsGame(
            hero_specs=self.hero_specs,
            mode=self.mode,
            difficulty=self.difficulty,
            seed=self._seed_name(),
            adventure=self._adventure_name(),
            data_dir=self.data_dir,
            chronicle_path=self.chronicle_path,
            own_dice=self.own_dice,
        )
        self.screen_name = "table"
        self.folio_seat = None
        self.assist_seat = 0
        self.d20_tumble = None
        self.dice_pad = None
        self.glide = None
        self.cam = None
        self.status_banner = f"{self.game.pack['title']} begins. Click Spin Brass Dial to move."

    def quick_save(self) -> bool:
        """The save is written to a side file and swapped in, so it is whole or the old one stays."""
        if not self.game:
            return False
        if self.game.finished:
            # the button is off on the ending; F5 follows the same rule, so an ending never replaces a game in play
            self.status_banner = "This game is over. Your last save is unchanged."
            return False
        try:
            th.atomic_quick_save(self.game.to_dict(), self.save_path)
        except (OSError, TypeError, ValueError):
            self.status_banner = "The game could not be saved. Your last save is unchanged."
            return False
        self.status_banner = "Game saved."
        return True

    @staticmethod
    def _loaded_game_is_sound(g) -> bool:
        """A save can be good JSON and still not be a game. Look before the table draws it."""
        try:
            if not g.heroes or not (2 <= len(g.heroes) <= 6):
                return False
            if g.phase not in VALID_PHASES or not (0 <= int(g.turn_seat) < len(g.heroes)):
                return False
            for i, h in enumerate(g.heroes):
                if h.seat != i or h.ring not in ("outer", "middle", "inner"):
                    return False
                if not (0 <= int(h.space) < len(g.ring_spaces(h.ring))):
                    return False
                _ = (h.name, h.hp, h.max_hp, h.coin, h.hand, h.draw_pile, h.discard_pile, h.mods["might"],
                     h.standee_id, h.subclass_name, h.effective_hand_size, h.quiet_ending_ready)
            if g.phase == "encounter":
                ae = g.active_encounter
                if not ae or not isinstance(ae.get("track"), list) or "dc" not in ae or "stat" not in ae or "kind" not in ae:
                    return False
            for m in g.legal_moves:
                if not (0 <= int(m["space"]) < len(g.ring_spaces(m["ring"]))):
                    return False
            _ = (g.market_row[:0], g.market_deck[:0], int(g.doom_bell), int(g.max_bells), int(g.round_num), list(g.log))
            for c in g.market_row:
                _ = (c["name"], c["symbols"], c["text"])
            return True
        except Exception:
            return False

    def toggle_full_screen(self) -> None:
        """F11: the window takes the whole screen at the screen's own size, and F11 again gives the window
        back. The screen's resolution is never changed (0.2.0-h2 changed it on Windows; Bosun's find)."""
        pg = self.pg
        try:
            if getattr(self, "_windowed_size", None):
                size, self._windowed_size = self._windowed_size, None
                self.win = pg.display.set_mode(size, pg.RESIZABLE)
            else:
                sizes = pg.display.get_desktop_sizes() if hasattr(pg.display, "get_desktop_sizes") else []
                if not sizes:
                    return
                self._windowed_size = tuple(self.win.get_size())
                self.win = pg.display.set_mode(tuple(sizes[0]), pg.FULLSCREEN)
        except Exception:
            self._windowed_size = None

    def keep_place(self) -> bool:
        """The game keeps your place by itself: at the end of every turn, and when you leave the table by
        the Welcome button, Esc or the window's X. It writes its own file and never touches your F5 save."""
        if not self.game:
            return False
        try:
            th.atomic_quick_save(self.game.to_dict(), self.autosave_path)
        except (OSError, TypeError, ValueError):
            return False
        return True

    def has_place_to_carry_on(self) -> bool:
        return os.path.isfile(self.save_path) or os.path.isfile(getattr(self, "autosave_path", ""))

    def carry_on(self) -> bool:
        """Carry on from the newer of the two: where you left the table, or your own F5 save."""
        paths = [p for p in (getattr(self, "autosave_path", ""), self.save_path) if p and os.path.isfile(p)]
        paths.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        for p in paths:
            if self.quick_load(p):
                if p != self.save_path:
                    self.status_banner = f"You are back where you left the table: round {self.game.round_num}, bell {self.game.shown_bell} of 12."
                return True
        if not paths:
            self.status_banner = "There is no saved game yet."
        return False

    def quick_load(self, path: str | None = None) -> bool:
        """Load the save. A missing, cut-off or damaged file is said plainly and nothing else changes."""
        path = path or self.save_path
        if not os.path.isfile(path):
            self.status_banner = "There is no saved game yet."
            return False
        doc, err = th.safe_quick_load(path)
        loaded = None
        if doc is not None:
            try:
                loaded = sbg.SsgmsGame.from_dict(doc, data_dir=self.data_dir, chronicle_path=self.chronicle_path)
            except Exception:
                loaded = None
        if loaded is None or not self._loaded_game_is_sound(loaded):
            self.status_banner = err or th.DAMAGED_SAVE_MESSAGE
            return False
        self.game = loaded
        self.own_dice = bool(getattr(loaded, "own_dice", False))
        self.screen_name = "table"
        self.folio_seat = None
        self.dice_pad = None
        self.d20_tumble = None
        self.glide = None
        self.cam = None
        self.assist_seat = loaded.turn_seat
        spun = getattr(self.game, "last_spin", None)
        self._point_needle_at(spun["index"] if spun else 0, turns=0)
        if not spun:
            self.spinner_angle = self.spinner_target_angle = 0.0
        self.status_banner = f"Game loaded: round {self.game.round_num}, bell {self.game.shown_bell} of 12."
        return True

    # ------------------------------------------------------------------ Screens: Welcome, CharGen, Table, Folios
    # ------------------------------------------------------------------ Shared pieces of the welcome and hero-making
    DIFFICULTY_WORDS = (
        ("story", "Story-heavy", "For the story.",
         ("Every check is one easier.",
          "Co-op: the bell is patient. It waits a full round after your first descent, and each hero starts with one more Coin.",
          "Competitive: every check is one easier.")),
        ("thick", "In the thick of it", "The game as it was made.",
         ("Checks as they are written.",
          "Co-op: the bell begins when a hero first goes below, or a few rounds in.",
          "Competitive: the same bell, and Trophies decide it at the twelfth.")),
        ("master", "Master", "For a table that knows the Road.",
         ("Co-op: the bell has already rung twice when you arrive, and checks are one harder below the Road.",
          "Competitive: every check is one harder, from the Road to the Heart.")),
    )
    STAT_SYMBOL = (("might", "Iron"), ("guile", "Shadow"), ("arcana", "Spark"), ("resolve", "Hearth"))

    def _choice_card(self, r, title: str, rows, cb, selected: bool = False, tooltip: str = "", pad_left: int = 0, size: int = 18):
        """A large choice the player clicks: a name and its words in full, never only in a tooltip.
        rows: (text, color, max_lines) each."""
        pg, s = self.pg, self.canvas
        hovered = r.collidepoint(self.mouse_canvas)
        pg.draw.rect(s, (10, 12, 18), r.move(0, 4), border_radius=12)
        pg.draw.rect(s, (62, 56, 44) if selected else ((52, 58, 76) if hovered else SLATE_HI), r, border_radius=12)
        pg.draw.rect(s, GOLD if (selected or hovered) else BRASS, r, 4 if selected else 2, border_radius=12)
        x, w = r.x + 16 + pad_left, r.w - 32 - pad_left
        self.draw_fitted_text(s, title, x, r.y + 10, w, size + 4, 18, GOLD if selected else CREAM_TEXT, bold=True)
        y = r.y + 14 + self.line_h(size + 4, True)
        for text, col, max_lines in rows:
            y = self.draw_wrapped_text(s, text, x, y, w, size, col, max_lines=max_lines) + (2 if size <= 18 else 10)
        self.buttons.append({"rect": r, "cb": cb, "label": title})
        if tooltip:
            self.tooltips.append((r, tooltip))

    def _draw_labelled(self, x: int, y: int, w: int, label: str, text: str, label_col, text_col, size: int = 18, max_lines: int = 3) -> int:
        """A bold label and its words running on after it, wrapped by whole words. Returns the y under it."""
        s = self.canvas
        fb, f = self.font(size, True), self.font(size)
        lab = fb.render(label + " ", True, label_col)
        lh = max(fb.get_linesize(), f.get_linesize())
        rows, cur, room = [], "", w - lab.get_width()
        for word in str(text).split():
            cand = (cur + " " + word).strip()
            if f.size(cand)[0] <= room:
                cur = cand
            else:
                rows.append(cur)
                cur, room = word, w
        if cur:
            rows.append(cur)
        if len(rows) > max_lines:
            self.text_faults.append((f"{label} {text}", f"{len(rows)} lines in a box for {max_lines}"))
            rows = rows[:max_lines]
        s.blit(lab, (x, y))
        for i, row in enumerate(rows):
            s.blit(f.render(row, True, text_col), (x + (lab.get_width() if i == 0 else 0), y + i * lh))
        return y + max(1, len(rows)) * lh + 4

    @staticmethod
    def _mods_words(mods: dict) -> str:
        parts = [f"{st.title()} {int(v):+d}" for st, v in mods.items() if int(v)]
        return ", ".join(parts) if parts else "no skill bonus"

    def _skill_parts(self, lin: dict, cdef: dict, gears) -> dict:
        """Where each skill's number comes from: lineage, class and gear."""
        out = {}
        for st, _sym in self.STAT_SYMBOL:
            parts = []
            if int(lin["mods"].get(st, 0)):
                parts.append(f"lineage {int(lin['mods'][st]):+d}")
            if int(cdef["base_mods"].get(st, 0)):
                parts.append(f"class {int(cdef['base_mods'][st]):+d}")
            gb = sum(int((g.get("stat_bonus") or {}).get(st, 0)) for g in gears)
            if gb:
                parts.append(f"gear {gb:+d}")
            out[st] = ", ".join(parts) if parts else "no bonus"
        return out

    def _skill_medals(self, x: int, y: int, w: int, mods: dict, parts: dict, cols: int = 4, h: int = 96) -> int:
        """The four skills as brass medals: name and symbol, the number, and where it comes from."""
        pg, s = self.pg, self.canvas
        gap = 10
        mw = (w - (cols - 1) * gap) // cols
        for idx, (st, sym) in enumerate(self.STAT_SYMBOL):
            med = pg.Rect(x + (idx % cols) * (mw + gap), y + (idx // cols) * (h + gap), mw, h)
            pg.draw.rect(s, SLATE_PANEL, med, border_radius=10)
            pg.draw.rect(s, SYMBOL_COLORS.get(sym.lower(), BRASS), med, 3, border_radius=10)
            f_n = self.font(19, True)
            name = f_n.render(f"{st.title()}", True, CREAM_TEXT)
            num = self.font(26, True).render(f"{mods[st]:+d}", True, GOLD)
            s.blit(name, (med.x + 12, med.y + 8))
            s.blit(num, (med.right - 12 - num.get_width(), med.y + 4))
            self.draw_fitted_text(s, f"clears {sym}", med.x + 12, med.y + 8 + f_n.get_linesize(), med.w - 24, 17, 13, MUTED_TEXT)
            self.draw_wrapped_text(s, parts.get(st, ""), med.x + 12, med.y + 8 + f_n.get_linesize() + self.line_h(17), med.w - 24, 17, CREAM_TEXT, max_lines=2)
            self.tooltips.append((med, f"{st.title()} is rolled on a d20 to clear {sym} symbols, and wherever a place tests {st.title()}. From: {parts.get(st, 'no bonus')}."))
        rows = (len(self.STAT_SYMBOL) + cols - 1) // cols
        return y + rows * (h + gap)

    # ------------------------------------------------------------------ The welcome, in steps
    def _to_welcome(self, step: int = 0):
        """Back to the welcome: its first page from a game (Carry on lives there), its last from hero-making."""
        if self.screen_name == "table":
            self.keep_place()
        self.screen_name = "welcome"
        self._welcome_go(step)

    def _welcome_go(self, step: int):
        self.welcome_step = max(0, min(3, step))
        self.welcome_seen = max(self.welcome_seen, self.welcome_step)

    def _draw_at_the_table(self, alcove):
        pg, s = self.pg, self.canvas
        pg.draw.rect(s, (20, 25, 36), alcove, border_radius=14)
        pg.draw.rect(s, BRASS_DARK, alcove, 2, border_radius=14)
        self.draw_fitted_text(s, "AT THE TABLE", alcove.centerx, alcove.y + 14, alcove.w - 40, 22, 18, GOLD, bold=True, center=True)
        shown_specs = self.hero_specs[:6]
        n = len(shown_specs)
        spacing = min(154, (alcove.w - 120) // max(1, n - 1)) if n > 1 else 0
        tall = 224 if n <= 4 else 190
        start_x = alcove.centerx - ((n - 1) * spacing) // 2
        for i, hs in enumerate(shown_specs):
            cdef = next(c for c in self.classes_doc["classes"] if c["id"] == hs["class_id"])
            sdef = next(sc for sc in cdef["subclasses"] if sc["id"] == hs["subclass_id"])
            self.draw_standee(s, sdef["standee_id"], start_x + i * spacing, alcove.bottom - 74 - (26 if (n > 4 and i % 2) else 0), tall,
                              SEAT_COLORS[i], hs["name"], active_glow=(i == 0))

    def draw_welcome(self):
        pg, s = self.pg, self.canvas
        s.fill(SLATE_BG)
        mat = self.load_art_cover("board_three_rings_mat.png", W, H)
        if mat is not None:
            s.blit(mat, (0, 0))

        card = pg.Rect(160, 76, W - 320, H - 152)
        pg.draw.rect(s, SLATE_PANEL, card, border_radius=18)
        pg.draw.rect(s, BRASS, card, 4, border_radius=18)

        self.draw_fitted_text(s, GAME_TITLE.upper(), 220, 104, 1020, 48, 28, GOLD, bold=True)
        self.draw_fitted_text(s, str(self._adventure_pack().get("title", "An adventure")) + SSGMS_CREDIT_TAIL, 220, 166, 1100, 25, 18, CREAM_TEXT, bold=True)
        self.draw_fitted_text(s, f"Version {VERSION_LABEL}", 1560, 112, 280, 18, 13, MUTED_TEXT, center=True)

        # the trail: where you are in the welcome, and what you have answered so far
        step = self.welcome_step
        diff_label = next(lbl for k, lbl, _a, _b in self.DIFFICULTY_WORDS if k == self.difficulty)
        trail = (
            "Welcome",
            f"How hard: {diff_label}" if self.welcome_seen >= 2 else "How hard",
            ("Dice: my own" if self.own_dice else "Dice: the table's") if self.welcome_seen >= 3 else "The dice",
            "The table",
        )
        tw = (1480 - 3 * 12) // 4
        for i, lbl in enumerate(trail):
            self.add_button((220 + i * (tw + 12), 214, tw, 46), lbl, lambda k=i: self._welcome_go(k),
                            enabled=i <= self.welcome_seen, selected=i == step,
                            disabled_reason="The table asks its questions in order. Answer the one before this first.",
                            tooltip="Go to this part of the welcome.")
        top = 286
        has_save = os.path.isfile(self.save_path)

        if step == 0:
            y = self.draw_wrapped_text(
                s, "Welcome to the table. Two to six heroes, one road, and a bell that will ring twelve times. Pull up a chair.",
                220, top + 8, 780, 24, CREAM_TEXT, bold=True, max_lines=4)
            y = self.draw_wrapped_text(s, str(self._adventure_pack().get("premise", "")), 220, y + 18, 780, 20, CREAM_TEXT, max_lines=7)
            self.draw_wrapped_text(
                s, "Before you take the Road, the table asks three things: how hard you like it, whose dice you roll, and who is sitting down. Then you make your heroes.",
                220, y + 18, 780, 20, MUTED_TEXT, max_lines=5)
            self._draw_at_the_table(pg.Rect(1030, top, 680, 500))
            self.draw_fitted_text(s, self.status_banner, 220, 800, 1460, 19, 14, MUTED_TEXT)
            self.add_button((220, 840, 340, 66), "Pull up a chair", lambda: self._welcome_go(1),
                            tooltip="Begin a new game. First: how hard do you like it?")
            self.add_button((584, 840, 340, 66), "Carry on", self.carry_on,
                            enabled=self.has_place_to_carry_on(), disabled_reason="There is no saved game yet.",
                            tooltip="Carry on where you left the table. Saved at the end of each turn. F5 makes a save of your own.")
            self.add_button((948, 840, 340, 66), "Another adventure", self._next_adventure,
                            tooltip=f"There are {len(sbg.ADVENTURE_ORDER)} adventures in the box. Each has its own town, road and guardian; the rules are the same.")

        elif step == 1:
            self.draw_fitted_text(s, "How do you like your adventures?", 220, top, 1200, 28, 20, GOLD, bold=True)
            cw = (1480 - 2 * 20) // 3
            for idx, (dk, dlabel, pitch, facts) in enumerate(self.DIFFICULTY_WORDS):
                def _pick(k=dk):
                    self.difficulty = k
                    self._welcome_go(2)
                rows = [(pitch, GOLD if self.difficulty == dk else CREAM_TEXT, 2)] + [(f, CREAM_TEXT if i == 0 and len(facts) == 3 else MUTED_TEXT, 5) for i, f in enumerate(facts)]
                self._choice_card(pg.Rect(220 + idx * (cw + 20), top + 52, cw, 440), dlabel, rows, _pick, selected=self.difficulty == dk, size=22)
            self.draw_fitted_text(s, "Click one to choose it. You can come back and change it until you take the Road.", 220, 800, 1460, 19, 14, MUTED_TEXT)
            self.add_button((220, 840, 240, 66), "Back", lambda: self._welcome_go(0))

        elif step == 2:
            self.draw_fitted_text(s, "Do you roll your own dice, or shall the table roll for you?", 220, top, 1400, 28, 20, GOLD, bold=True)
            cw = (1480 - 20) // 2
            def _dice(own: bool):
                self.own_dice = own
                self._welcome_go(3)
            self._choice_card(pg.Rect(220, top + 52, cw, 300), "The table rolls for me",
                              [("The d20 on screen is rolled for you. Nothing to fetch: sit down and play.", CREAM_TEXT, 4)],
                              lambda: _dice(False), selected=not self.own_dice, size=22)
            self._choice_card(pg.Rect(220 + cw + 20, top + 52, cw, 300), "I roll my own dice",
                              [("Roll a real d20 at your table and tell the game what it shows, by a click or by typing.", CREAM_TEXT, 4),
                               ("Heroes the game plays still roll on screen. The d20 is the only die this game uses.", MUTED_TEXT, 4)],
                              lambda: _dice(True), selected=self.own_dice, size=22)
            self.draw_fitted_text(s, "Click one to choose it.", 220, 800, 1460, 19, 14, MUTED_TEXT)
            self.add_button((220, 840, 240, 66), "Back", lambda: self._welcome_go(1))

        else:
            self.draw_fitted_text(s, f"Who is at the table? ({self.num_humans + self.num_ai} of 6 seats)", 220, top, 760, 28, 20, GOLD, bold=True)
            self.draw_fitted_text(s, f"Players: {self.num_humans}", 220, top + 60, 270, 22, 18, CREAM_TEXT, bold=True)
            self.add_button((500, top + 50, 184, 46), "Fewer Players", lambda: self._adjust_humans(-1),
                            enabled=self.num_humans > 1, disabled_reason="The table needs one player at least.",
                            tooltip="One fewer person at this screen.")
            self.add_button((698, top + 50, 184, 46), "More Players", lambda: self._adjust_humans(1),
                            enabled=self.num_humans < 4, disabled_reason="Four players at most.",
                            tooltip="One more person at this screen. You pass the mouse on each turn.")
            self.draw_fitted_text(s, f"Heroes the game plays: {self.num_ai}", 220, top + 122, 270, 22, 16, CREAM_TEXT, bold=True)
            min_ai = max(0, 2 - self.num_humans)
            max_ai = min(5, 6 - self.num_humans)
            self.add_button((500, top + 112, 184, 46), "Fewer", lambda: self._adjust_ai(-1),
                            enabled=self.num_ai > min_ai, disabled_reason="The table needs at least two heroes.",
                            tooltip="One fewer hero played by the game.")
            self.add_button((698, top + 112, 184, 46), "More", lambda: self._adjust_ai(1),
                            enabled=self.num_ai < max_ai, disabled_reason="The table holds six heroes at most.",
                            tooltip="One more hero played by the game. Their classes are dealt at random.")

            self.draw_fitted_text(s, "How do you want to play?", 220, top + 186, 760, 28, 20, GOLD, bold=True)
            self.add_button((220, top + 230, 326, 50), "Co-op", lambda: setattr(self, "mode", "coop"),
                            selected=self.mode == "coop", tooltip=f"You all win if any one of you beats {self._adventure_words()['guardian_short']} before the twelfth bell.")
            self.add_button((562, top + 230, 326, 50), "Competitive", lambda: setattr(self, "mode", "competitive"),
                            selected=self.mode == "competitive", tooltip=f"The first hero to beat {self._adventure_words()['guardian_short']} wins. At the twelfth bell, Trophies decide it.")
            self.draw_wrapped_text(
                s, f"You all win if any one of you beats {self._adventure_words()['guardian_short']} before the twelfth bell." if self.mode == "coop"
                else f"The first hero to beat {self._adventure_words()['guardian_short']} wins. At the twelfth bell, Trophies decide it.",
                220, top + 292, 668, 18, MUTED_TEXT, max_lines=3)

            cur_seed = self._seed_name()
            self.draw_fitted_text(s, f"SSGMS adventure seed: {cur_seed}", 220, top + 392, 400, 22, 16, CREAM_TEXT, bold=True)
            self.add_button((640, top + 382, 248, 46), "Another seed",
                            lambda: (setattr(self, "seed_idx", (self.seed_idx + 1) % len(self._adventure_words()["seeds"])), self._rebuild_specs()),
                            tooltip="Each name lays the same adventure out every time, so friends can play the same one.")
            self.draw_wrapped_text(s, "Each name lays the same adventure out every time, so friends can play the same one.",
                                   220, top + 438, 668, 18, MUTED_TEXT, max_lines=3)
            self._draw_at_the_table(pg.Rect(1030, top, 680, 500))

            self.draw_fitted_text(s, self.status_banner, 220, 800, 1460, 19, 14, MUTED_TEXT)
            self.add_button((220, 840, 200, 66), "Back", lambda: self._welcome_go(2))
            def _to_heroes():
                self.screen_name = "chargen"
                self.chargen_seat = 0
                self.chargen_step = "lineage"
                self.status_banner = "Five choices make a hero. The sheet fills in as you choose."
            self.add_button((440, 840, 360, 66), "Make Your Heroes", _to_heroes,
                            tooltip="Choose lineage, class, path, gear and a name for each hero.")
            self.add_button((820, 840, 300, 66), "Start now", self.launch_expedition,
                            tooltip="Take the Road now, with the heroes shown.")

    # ------------------------------------------------------------------ Hero-making, in steps
    CHARGEN_STEPS = (("lineage", "Lineage"), ("class", "Class"), ("path", "Path"), ("gear", "Gear"), ("name", "Name"))

    def _chargen_next(self):
        keys = [k for k, _l in self.CHARGEN_STEPS]
        self.chargen_step = keys[min(len(keys) - 1, keys.index(self.chargen_step) + 1)]

    def _type_hero_name(self, ch: str) -> None:
        spec = self.hero_specs[self.chargen_seat]
        # the name the inn's ledger dealt is a suggestion: the first letter typed starts a new name
        # (found in hand game 5: typing "Wren" gave "AldenWren"); Backspace edits the suggestion instead
        edited = self.__dict__.setdefault("_names_edited", {})
        if edited.get(self.chargen_seat) != spec["name"] and ch != "\b" and ch.isalpha() and ord(ch) < 0x180:
            spec["name"] = ""
        if ch == "\b":
            spec["name"] = spec["name"][:-1]
        elif len(spec["name"]) < 14 and ((ch.isalpha() and ord(ch) < 0x180) or (ch in " -'" and spec["name"] and not spec["name"].endswith(ch))):
            spec["name"] += ch
        edited[self.chargen_seat] = spec["name"]

    def _settle_hero_names(self) -> None:
        """No hero sets out without a name, and no two share one (the Chronicle is kept by name)."""
        seen: set[str] = set()
        for i, hs in enumerate(self.hero_specs):
            nm = " ".join(str(hs.get("name", "")).split())
            if not nm:
                nm = next((d for d in sbg.DEFAULT_HERO_NAMES if d.lower() not in seen), f"Hero {i + 1}")
            base, k = nm, 2
            while nm.lower() in seen:
                nm = f"{base[:11]} {k}"
                k += 1
            seen.add(nm.lower())
            hs["name"] = nm

    def draw_chargen(self):
        pg, s = self.pg, self.canvas
        s.fill(SLATE_BG)
        frame = pg.Rect(68, 36, W - 136, H - 72)
        pg.draw.rect(s, SLATE_PANEL, frame, border_radius=16)
        pg.draw.rect(s, BRASS, frame, 4, border_radius=16)

        self.draw_fitted_text(s, "MAKE YOUR HEROES", 108, 54, 900, 34, 24, GOLD, bold=True)
        tab_w = min(260, (W - 216) // max(1, len(self.hero_specs)) - 10)
        for i, hs in enumerate(self.hero_specs):
            role_tag = "You" if hs["human"] else "Game"
            def _seat(idx=i):
                self.chargen_seat = idx
                self.chargen_step = "lineage"
            self.add_button((108 + i * (tab_w + 10), 110, tab_w, 50), f"{hs['name'] or 'No name yet'} ({role_tag})", _seat,
                            selected=self.chargen_seat == i, tooltip="Make or look over this hero.")

        spec = self.hero_specs[self.chargen_seat]
        lin_list = self.classes_doc["lineages"]
        cls_list = self.classes_doc["classes"]
        gear_list = self.classes_doc["starting_gear"]
        cur_lin = next(l for l in lin_list if l["id"] == spec["lineage_id"])
        cur_cls = next(c for c in cls_list if c["id"] == spec["class_id"])
        cur_sub = next(sc for sc in cur_cls["subclasses"] if sc["id"] == spec["subclass_id"])
        cur_gear = next(g for g in gear_list if g["id"] == spec["gear_id"])
        who = spec["name"] or "this hero"

        x0, w0 = 108, 900
        step = self.chargen_step
        sw = (w0 - 4 * 8) // 5
        for i, (sk, slabel) in enumerate(self.CHARGEN_STEPS):
            self.add_button((x0 + i * (sw + 8), 176, sw, 46), slabel, lambda k=sk: setattr(self, "chargen_step", k),
                            selected=step == sk, tooltip=f"{slabel}: one of the five things that make a hero.")
        question = {
            "lineage": f"Where does {who} come from?",
            "class": f"What is {who}'s trade on the Road?",
            "path": f"Which path of the {cur_cls['name']} does {who} walk?",
            "gear": f"What does {who} carry out of the inn?",
            "name": "And what is this hero called?",
        }[step]
        self.draw_fitted_text(s, question, x0, 236, w0, 24, 18, GOLD, bold=True)
        top, area_h = 280, 560
        good, cost_col = (150, 222, 170), (244, 196, 120)

        if step in ("lineage", "class", "gear"):
            cw, ch = (w0 - 12) // 2, (area_h - 2 * 10) // 3
            if step == "lineage":
                for i, ldef in enumerate(lin_list):
                    def _pick(lid=ldef["id"]):
                        spec["lineage_id"] = lid
                        self._chargen_next()
                    self._choice_card(
                        pg.Rect(x0 + (i % 2) * (cw + 12), top + (i // 2) * (ch + 10), cw, ch), ldef["name"],
                        [(f"HP {ldef['max_hp']}  |  Hand {ldef['hand_size']}  |  Coin {ldef['start_coin']}  |  {self._mods_words(ldef['mods'])}", CREAM_TEXT, 2),
                         (f"{ldef['trait_name']}: {ldef['trait_text']}", good, 3)],
                        _pick, selected=spec["lineage_id"] == ldef["id"], tooltip=ldef.get("flavor", ""))
            elif step == "class":
                for i, cdef in enumerate(cls_list):
                    def _pick(cid=cdef["id"], first_sub=cdef["subclasses"][0]["id"]):
                        if spec["class_id"] != cid:
                            spec["class_id"] = cid
                            spec["subclass_id"] = first_sub
                        self._chargen_next()
                    counts: dict[str, int] = {}
                    for card in cdef["starter_deck"]:
                        for sym in card["symbols"]:
                            counts[sym] = counts.get(sym, 0) + 1
                    deck_words = ", ".join(f"{n} {sym.title()}" for sym, n in sorted(counts.items(), key=lambda kv: -kv[1]))
                    helps = sum(1 for card in cdef["starter_deck"] if card.get("assist"))
                    self._choice_card(
                        pg.Rect(x0 + (i % 2) * (cw + 12), top + (i // 2) * (ch + 10), cw, ch), cdef["name"],
                        [(f"Focus: {' and '.join(x.title() for x in cdef['focus'])}  |  {self._mods_words(cdef['base_mods'])}", CREAM_TEXT, 2),
                         (f"Deck of {len(cdef['starter_deck'])}: {deck_words}. {helps} can help an ally.", MUTED_TEXT, 2),
                         (f"Paths: {' or '.join(sc['name'] for sc in cdef['subclasses'])}", good, 1)],
                        _pick, selected=spec["class_id"] == cdef["id"])
            else:
                for i, gdef in enumerate(gear_list):
                    def _pick(gid=gdef["id"]):
                        spec["gear_id"] = gid
                        self._chargen_next()
                    self._choice_card(
                        pg.Rect(x0 + (i % 2) * (cw + 12), top + (i // 2) * (ch + 10), cw, ch), gdef["name"],
                        [(gdef["text"], CREAM_TEXT, 3), (gdef.get("flavor", ""), MUTED_TEXT, 2)],
                        _pick, selected=spec["gear_id"] == gdef["id"])
        elif step == "path":
            ch = (area_h - 10) // 2
            for j, sdef in enumerate(cur_cls["subclasses"]):
                def _pick(sid=sdef["id"]):
                    spec["subclass_id"] = sid
                    self._chargen_next()
                r = pg.Rect(x0, top + j * (ch + 10), w0, ch)
                self._choice_card(r, sdef["name"],
                                  [(sdef.get("flavor", ""), MUTED_TEXT, 2), (f"Gift: {sdef['bonus']}", good, 3), (f"Cost: {sdef['disadvantage']}", cost_col, 3)],
                                  _pick, selected=spec["subclass_id"] == sdef["id"], pad_left=190, size=20)
                self.draw_standee(s, sdef["standee_id"], r.x + 102, r.bottom - 30, ch - 56, SEAT_COLORS[self.chargen_seat], base=False)
        else:
            box = pg.Rect(x0, top, w0, 92)
            pg.draw.rect(s, (16, 20, 30), box, border_radius=12)
            pg.draw.rect(s, GOLD, box, 3, border_radius=12)
            caret = "|" if (pg.time.get_ticks() // 500) % 2 == 0 else " "
            self.draw_fitted_text(s, (spec["name"] or "") + caret, box.x + 24, box.y + 22, box.w - 48, 40, 24, CREAM_TEXT, bold=True)
            y = self.draw_wrapped_text(s, "Type a name of up to 14 letters, or take another from the inn's ledger. Backspace rubs letters out.",
                                       x0, box.bottom + 16, w0, 18, CREAM_TEXT, max_lines=3)
            y = self.draw_wrapped_text(s, "A hero keeps a Chronicle under their name: what they earn in one adventure, they carry into the next.",
                                       x0, y + 6, w0, 18, MUTED_TEXT, max_lines=3)
            rec = {}
            try:
                rec = (sbg.load_chronicle(self.chronicle_path).get("heroes") or {}).get(spec["name"]) or {}
            except Exception:
                rec = {}
            if rec:
                tmap = {t["id"]: t["name"] for t in self.classes_doc["chronicle_traits"]}
                held = ", ".join(tmap.get(t, t) for t in rec.get("traits", [])) or "no feats yet"
                y = self.draw_wrapped_text(s, f"The Chronicle knows {spec['name']}: {int(rec.get('xp', 0))} XP, {held}.", x0, y + 6, w0, 18, good, bold=True, max_lines=3)

            def _cycle_name():
                cur = spec["name"]
                idx = (sbg.DEFAULT_HERO_NAMES.index(cur) + 1) % len(sbg.DEFAULT_HERO_NAMES) if cur in sbg.DEFAULT_HERO_NAMES else 0
                spec["name"] = sbg.DEFAULT_HERO_NAMES[idx]
            self.add_button((x0, y + 20, 280, 56), "Another Name", _cycle_name, tooltip="Take the next name from the inn's ledger.")
            nxt = (self.chargen_seat + 1) % len(self.hero_specs)
            if len(self.hero_specs) > 1:
                def _next_hero(idx=nxt):
                    self.chargen_seat = idx
                    self.chargen_step = "lineage"
                self.add_button((x0 + 296, y + 20, 320, 56), "Next Hero", _next_hero,
                                tooltip=f"Go on to {self.hero_specs[nxt]['name'] or 'the next hero'}.")

        # the hero's sheet, filling in as you choose
        preview_hero = sbg.Hero(self.chargen_seat, spec["name"] or "No name yet", spec["human"], cur_lin, cur_cls, cur_sub, cur_gear, mode=self.mode)
        sheet = pg.Rect(1040, 176, 772, 664)
        pg.draw.rect(s, PARCHMENT, sheet, border_radius=14)
        pg.draw.rect(s, BRASS, sheet, 5, border_radius=14)
        self.draw_standee(s, cur_sub["standee_id"], sheet.x + 128, sheet.y + 322, 268, SEAT_COLORS[self.chargen_seat], preview_hero.name, active_glow=True)
        rx, rw = sheet.x + 262, sheet.w - 262 - 22
        self.draw_fitted_text(s, preview_hero.name, rx, sheet.y + 16, rw, 26, 18, INK, bold=True)
        self.draw_fitted_text(s, f"{cur_lin['name']} {cur_cls['name']} ({cur_sub['name']})", rx, sheet.y + 16 + self.line_h(26, True), rw, 19, 14, INK, bold=True)
        yv = sheet.y + 20 + self.line_h(26, True) + self.line_h(19, True)
        self.draw_fitted_text(s, f"HP {preview_hero.max_hp}  |  Hand {preview_hero.effective_hand_size}  |  Coin {preview_hero.coin}", rx, yv, rw, 19, 14, INK, bold=True)
        parts = self._skill_parts(cur_lin, cur_cls, [cur_gear])
        self._skill_medals(rx, yv + self.line_h(19, True) + 8, rw, preview_hero.mods, parts, cols=2, h=112)
        ya = sheet.y + 372
        ax, aw = sheet.x + 22, sheet.w - 44
        ya = self._draw_labelled(ax, ya, aw, f"{cur_lin['trait_name']} (lineage):", cur_lin["trait_text"], (22, 96, 58), INK)
        ya = self._draw_labelled(ax, ya, aw, f"{cur_sub['name']}'s gift:", cur_sub["bonus"], (22, 96, 58), INK)
        ya = self._draw_labelled(ax, ya, aw, f"{cur_sub['name']}'s cost:", cur_sub["disadvantage"], (140, 78, 10), INK)
        ya = self._draw_labelled(ax, ya, aw, f"{cur_gear['name']} (gear):", cur_gear["text"], INK, INK)
        deck = list(cur_cls["starter_deck"])[(1 if cur_sub["id"] == "tinker" and len(cur_cls["starter_deck"]) > 6 else 0):]
        self._draw_labelled(ax, ya, aw, f"In the satchel, {len(deck)} cards:", ", ".join(c["name"] for c in deck) + ".", INK, INK, max_lines=4)

        self.add_button((108, 868, 250, 62), "Back to Welcome", lambda: self._to_welcome(3))
        self.add_button((374, 868, 236, 62), "Auto-Roll Hero", lambda: self.auto_roll_seat(self.chargen_seat),
                        tooltip="Let the dice choose lineage, class, path and gear for this hero.")
        self.add_button((626, 868, 300, 62), "Roll All Other Heroes",
                        lambda: [self.auto_roll_seat(i) for i, h in enumerate(self.hero_specs) if not h["human"]],
                        tooltip="Roll a fresh hero for every seat the game plays.")
        self.draw_fitted_text(s, self.status_banner, 1040, 846, 772, 17, 13, MUTED_TEXT)
        self.add_button((1412, 868, 400, 62), "Take the Road", self.launch_expedition,
                        tooltip=f"These are your heroes. The game begins at {self._adventure_words()['inn']}.")

    # ------------------------------------------------------------------ Active Three-Ring Table & Overlays
    def draw_table(self):
        pg, s = self.pg, self.canvas
        g = self.game
        assert g is not None
        self.step_animations()
        s.fill(SLATE_BG)

        # Top Bar: strictly partitioned columns so Title (x=30..770), Doom Bells (x=790..1290), and Buttons (x=1316..1892) never overlap!
        top = pg.Rect(16, 12, W - 32, 76)
        pg.draw.rect(s, SLATE_PANEL, top, border_radius=12)
        pg.draw.rect(s, BRASS, top, 2, border_radius=12)
        if g.phase != "encounter":
            self.dice_pad = None
        self.draw_fitted_text(s, f"{GAME_TITLE}: {g.pack['title']}", 32, 20, 736, 26, 16, GOLD, bold=True)
        if g.bells_active:
            bell_sched = "ringing"
        elif getattr(g, "story_entered_round", None) is not None:
            bell_sched = "holds its breath one more round"
        elif g.mode == "coop" and g.difficulty == "story" and getattr(g, "rules_rev", 1) >= 2:
            bell_sched = f"from round {g.first_bell_schedule_round + 1}, or a round after the first descent"
        else:
            bell_sched = f"from round {g.first_bell_schedule_round + 1} or the first descent"
        gate_state = "open" if g.heart_gate_open else f"bell {g.shown_gate_bell} or {g.gate_tokens} Bell Tokens"
        mode_txt = "Co-op" if g.mode == "coop" else "Competitive"
        # the round line lives in the turn box now: heroes at the inn stand a little over the top bar's edge
        self._table_info = (f"Round {g.round_num}  |  {mode_txt}  |  The bell: {bell_sched}",
                            f"The Three Keyholes: {gate_state}")

        # 12-Bell Doom Track pips + Pending Quiet Ending pill
        bx0 = 796
        quiet_hero = g.any_quiet_ending_ready()
        bell_hdr = f"THE BELLS ({g.shown_bell} of 12)"
        if quiet_hero:
            # the longest wording that fits at the text floor: a long hero name in a small window takes a shorter one
            f_hdr = self.font(12, True)
            for cand in (f"{bell_hdr}  |  QUIET ENDING READY ({quiet_hero.name})",
                         f"{bell_hdr}  |  QUIET ENDING: {quiet_hero.name}",
                         f"BELLS {g.shown_bell} of 12  |  QUIET ENDING: {quiet_hero.name}",
                         f"QUIET ENDING READY: {quiet_hero.name}", "QUIET ENDING READY"):
                bell_hdr = cand
                if f_hdr.size(cand)[0] <= 496:
                    break
        self.draw_fitted_text(s, bell_hdr, bx0, 16, 496, 16, 12, EMERALD if quiet_hero else GOLD, bold=True)
        for b in range(1, 13):
            self._draw_bell(bx0 + (b - 1) * 40 + 18, 57, b, lit=(b <= g.shown_bell), gate=(b == g.shown_gate_bell),
                            newest=(b == g.shown_bell and g.shown_bell > 0))
        self.tooltips.append((pg.Rect(bx0, 14, 496, 66), f"{g.shown_bell} of 12 bells have rung. The Three Keyholes open by themselves at bell {g.shown_gate_bell}. At the twelfth the game ends."
                              + (f" {quiet_hero.name} holds what the quiet ending asks for." if quiet_hero else "")))

        self.add_button((1316, 22, 182, 54), "Save Game", self.quick_save,
                        enabled=not g.finished, disabled_reason="This game is over.",
                        tooltip="Save this game (also F5).")
        self.add_button((1510, 22, 182, 54), "Load Game", self.quick_load,
                        enabled=os.path.isfile(self.save_path), disabled_reason="There is no saved game yet.",
                        tooltip="Load your last saved game (also F9).")
        self.add_button((1704, 22, 184, 54), "Welcome", lambda: self._to_welcome(0),
                        tooltip="Back to the welcome. The game keeps your place: Carry on brings you back here.")

        # Hero plates at the top of the right-hand panel, two to a row
        panel_x, panel_w = 1184, 720
        y_cur = self._draw_hero_plates(panel_x, 96, panel_w)

        # The board: painted mat, places, standees and nameplates through one camera
        self._draw_board()

        # Right-hand panel, top to bottom: turn buttons, the Market, what just happened, the hand
        head_h = self.line_h(13, True) + 10          # one heading line in a panel
        # a hand card holds a two-row name, its symbols, three rows of words and its button: in a small
        # window the words are drawn larger (the text floor), so the card grows and the log gives way
        # 0.2.1 (Oracle 20:28): the hand is sized by the hand that is shown, not by the largest at the table,
        # and by the rows of words its own cards need. What it gives back goes to What Just Happened.
        shown = (g.heroes[self.assist_seat] if (g.phase == "encounter" and 0 <= self.assist_seat < len(g.heroes)) else g.current_hero).hand[:8]
        h_cols = 3 if len(shown) <= 6 else 4
        h_rows = 2 if len(shown) > h_cols else 1
        h_cw = (panel_w - 24 - (h_cols - 1) * 8) // h_cols
        f13, f13b = self.font(13), self.font(13, True)
        word_rows = max([len(self._wrap_rows(f13, c.get("text", ""), h_cw - 22)) for c in shown] or [2])
        name_rows = max([len(self._wrap_rows(f13b, c["name"], h_cw - 22)[:2]) for c in shown] or [1])
        word_rows = max(2, min(4 if h_cols == 4 else 3, word_rows))
        card_body = (name_rows * self.line_h(13, True) + 6 + 5 + self.line_h(12, True) + 2 + 4
                     + word_rows * self.line_h(13) + 12)
        self._hand_rows = h_rows
        turn_r = pg.Rect(panel_x, y_cur + 8, panel_w, 12 + 2 * self.line_h(13, True) + 2 * self.line_h(13) + 6 + 48 + 10)
        mkt_r = pg.Rect(panel_x, turn_r.bottom + 8, panel_w, head_h + 2 * self.line_h(12, True) + 2 * self.line_h(13, True) + 34)
        log_need = self.line_h(13, True) + 10 + 3 * self.font(14).get_linesize() + 6      # its heading and three whole lines

        def boxes(with_buttons: bool, with_market: bool):
            card_h = max(132 if with_buttons else 96, card_body + (38 if with_buttons else 0))
            hand_h = head_h + h_rows * card_h + 6 * (h_rows - 1) + 12
            hand_box = pg.Rect(panel_x, 96 + 972 - hand_h, panel_w, hand_h)
            top = (mkt_r.bottom if with_market else turn_r.bottom) + 8
            return hand_box, pg.Rect(panel_x, top, panel_w, hand_box.y - 8 - top)

        # A full hand in a small window used to leave What Just Happened one line (Oracle 20:28). When it would get
        # fewer than three: outside a meeting the cards drop their Play buttons (nothing can be played there), and
        # in a meeting the Market, which is shut until the meeting ends, gives its place to the log.
        in_meeting = g.phase == "encounter"
        self._hand_buttons, show_market = True, True
        hand_r, log_r = boxes(True, True)
        if log_r.h < log_need and not in_meeting and not g.finished:
            self._hand_buttons = False
            hand_r, log_r = boxes(False, True)
        if log_r.h < log_need and in_meeting:
            show_market = False
            hand_r, log_r = boxes(True, False)
        self._draw_turn_buttons(turn_r)
        if show_market:
            self._draw_market(mkt_r)
        self._draw_log(log_r)
        self._draw_bottom_stage(hand_r)

        # The brass dial sits on the table, in the board's lower right corner
        if g.phase != "encounter" or True:
            self._draw_dial(BOARD_RECT[0] + BOARD_RECT[2] - 112, BOARD_RECT[1] + BOARD_RECT[3] - 112, 96)

        # Encounter Face-to-Face Standee Vignette Modal + Tumbling 3D d20
        if g.phase == "encounter" and g.active_encounter:
            vr = pg.Rect(BOARD_RECT[0] + (BOARD_RECT[2] - 1060) // 2, BOARD_RECT[1] + (BOARD_RECT[3] - 800) // 2 - 20, 1060, 800)
            self.mask_buttons(vr)
            self._draw_encounter_vignette(vr)

        if self.folio_seat is not None:
            self._draw_character_folio(self.folio_seat)

        if g.finished and g.winner_summary:
            if getattr(self, "_ending_seen_for", None) is not g:
                # the ending comes up once, in front; an open folio steps aside for it
                self._ending_seen_for = g
                self.folio_seat = None
            if self.folio_seat is None:
                self._draw_victory_overlay()

    def _draw_bell(self, cx: int, cy: int, number: int, lit: bool, gate: bool, newest: bool = False):
        """One of the twelve bells. A bell that has rung is full of ember, redder as the twelfth comes.
        The bell that opens the Heart by itself carries a small key mark."""
        pg, s = self.pg, self.canvas
        body = [(-4, -13), (4, -13), (8, -7), (10, 3), (15, 10), (-15, 10), (-10, 3), (-8, -7)]
        pts = [(cx + dx, cy + dy) for dx, dy in body]
        shadow = [(x + 1, y + 2) for x, y in pts]
        pg.draw.polygon(s, (8, 10, 14), shadow)
        if lit:
            heat = min(1.0, max(0.0, (number - 1) / 11.0))
            fill = (int(246 - 30 * heat), int(196 - 128 * heat), int(86 - 30 * heat))
            if newest:
                self.disc_alpha(cx, cy, 20, (255, 170, 70, 70))
            pg.draw.polygon(s, fill, pts)
            pg.draw.polygon(s, (255, 236, 170), [(cx - 3, cy - 10), (cx + 1, cy - 10), (cx - 2, cy + 4), (cx - 7, cy + 4)])
            pg.draw.circle(s, fill, (cx, cy + 13), 3)
        else:
            pg.draw.polygon(s, (36, 42, 58), pts)
            pg.draw.circle(s, (36, 42, 58), (cx, cy + 13), 3)
        edge = CREAM_TEXT if gate else (BRASS if lit else BRASS_DARK)
        pg.draw.polygon(s, edge, pts, 2)
        pg.draw.circle(s, edge, (cx, cy - 15), 3, 2)
        if gate:
            pg.draw.circle(s, INK if lit else CREAM_TEXT, (cx, cy - 1), 3)
            pg.draw.line(s, INK if lit else CREAM_TEXT, (cx, cy), (cx, cy + 6), 2)

    def _panel(self, r, edge=BRASS, width: int = 2):
        pg, s = self.pg, self.canvas
        pg.draw.rect(s, SLATE_PANEL, r, border_radius=12)
        pg.draw.rect(s, edge, r, width, border_radius=12)

    def _stat_icon(self, kind: str, x: int, y: int, h: int):
        """A small drawn mark for a hero's numbers: heart (HP), coin, bell (Bell Tokens), cup (Trophies)."""
        pg, s = self.pg, self.canvas
        r = max(4, h // 2 - 1)
        cx, cy = x + r, y + h // 2
        if kind == "hp":
            pg.draw.circle(s, CRIMSON, (cx - r // 2, cy - r // 3), r // 2 + 1)
            pg.draw.circle(s, CRIMSON, (cx + r // 2, cy - r // 3), r // 2 + 1)
            pg.draw.polygon(s, CRIMSON, [(cx - r, cy - r // 4), (cx + r, cy - r // 4), (cx, cy + r)])
        elif kind == "coin":
            pg.draw.circle(s, GOLD, (cx, cy), r)
            pg.draw.circle(s, BRASS_DARK, (cx, cy), r, 2)
            pg.draw.circle(s, BRASS_DARK, (cx, cy), max(1, r // 3))
        elif kind == "token":
            pts = [(cx - r // 3, cy - r), (cx + r // 3, cy - r), (cx + r * 2 // 3, cy), (cx + r, cy + r * 2 // 3), (cx - r, cy + r * 2 // 3), (cx - r * 2 // 3, cy)]
            pg.draw.polygon(s, (120, 200, 232), pts)
            pg.draw.polygon(s, (30, 70, 96), pts, 2)
            pg.draw.circle(s, (120, 200, 232), (cx, cy + r), 2)
        else:
            pg.draw.polygon(s, AMBER, [(cx - r, cy - r), (cx + r, cy - r), (cx + r // 2, cy + r // 4), (cx - r // 2, cy + r // 4)])
            pg.draw.rect(s, AMBER, pg.Rect(cx - 1, cy + r // 4, 3, r // 2))
            pg.draw.rect(s, AMBER, pg.Rect(cx - r // 2, cy + r * 3 // 4, r + 1, 3))
        return r * 2

    def _hero_numbers(self, h, x: int, y: int, max_w: int, size: int = 13, right_edge: int | None = None):
        """HP, Coin, Bell Tokens and Trophies on one line: in words where they fit, as marks and numbers where not."""
        s = self.canvas
        f = self.font(size, True)
        words = f"HP {h.hp}/{h.max_hp} | Coin {h.coin} | Tokens {h.bell_tokens} | Trophies {h.trophies}"
        if right_edge is None and f.size(words)[0] <= max_w:
            s.blit(f.render(words, True, CREAM_TEXT), (x, y))
            return x
        lh = f.get_linesize()
        vals = (("hp", f"{h.hp}/{h.max_hp}"), ("coin", str(h.coin)), ("token", str(h.bell_tokens)), ("trophy", str(h.trophies)))
        if right_edge is not None:      # set against the plate's right edge, so the place name gets the rest
            r_icon = max(4, (lh - 2) // 2 - 1)
            x = right_edge - sum(r_icon * 2 + 5 + f.size(val)[0] for _k, val in vals) - 3 * 10
        cx = x
        for kind, val in vals:
            cx += self._stat_icon(kind, cx, y, lh - 2) + 5
            ts = f.render(val, True, CREAM_TEXT)
            s.blit(ts, (cx, y))
            cx += ts.get_width() + (10 if right_edge is not None else 14)
        return x

    def _draw_hero_plates(self, x0: int, y0: int, w: int) -> int:
        """One plate a hero, two to a row. Up to four heroes get three lines each; five or six get two.
        Returns the y just under the last row."""
        pg, s = self.pg, self.canvas
        g = self.game
        roomy = len(g.heroes) <= 4
        l_name, l_txt = self.line_h(13, True), self.line_h(13)
        pw, gap = (w - 6) // 2, 6
        ph = (l_name + 2 * l_txt + 12) if roomy else (l_name + l_txt + 12)
        bottom = y0
        for h in g.heroes:
            col, row = h.seat % 2, h.seat // 2
            plate = pg.Rect(x0 + col * (pw + 6), y0 + row * (ph + gap), pw, ph)
            bottom = max(bottom, plate.bottom)
            is_turn = h.seat == g.turn_seat and not g.finished
            pg.draw.rect(s, (44, 54, 76) if is_turn else SLATE_PANEL, plate, border_radius=10)
            pg.draw.rect(s, GOLD if is_turn else SEAT_COLORS[h.seat], plate, 3 if is_turn else 2, border_radius=10)
            # two or more players at one screen: "You" would be all of them, so each is numbered
            humans = [x.seat for x in g.heroes if x.human]
            role = ("You" if len(humans) == 1 else f"Player {humans.index(h.seat) + 1}") if h.human else "Game"
            sp_now = g.space_info(h.ring, h.space)
            raw_now = sp_now.get("label") or sp_now["name"]
            ring_word = g.place_name(h.ring, True).replace("The ", "")
            where = f"{ring_word}: {SHORT_SPACE_LABELS.get(raw_now, raw_now)}"
            badge = "  [PLEDGE]" if h.pledge_ring else ""
            fol_w, fol_h = 76, l_name + 4
            # a long name with a long path does not fit a small window: the name stays, the path is in the note and the folio
            name_line = self.first_fit((f"{h.name} ({h.subclass_name})", h.name), pw - fol_w - 26, 13, True)
            self.draw_fitted_text(s, name_line, plate.x + 10, plate.y + 5, pw - fol_w - 26, 15, 13,
                                  GOLD if is_turn else CREAM_TEXT, bold=True)
            y2 = plate.y + 5 + l_name + 1
            where_col = EMERALD if h.quiet_ending_ready else MUTED_TEXT
            if roomy:
                where_w = pw - fol_w - 26
                where_line = self.first_fit((f"{role}  |  {where}{badge}", f"{where}{badge}", where), where_w, 13)
                self.draw_fitted_text(s, where_line, plate.x + 10, y2, where_w, 13, 13, where_col)
                self._hero_numbers(h, plate.x + 10, y2 + l_txt, pw - 20)
            else:
                # five or six heroes: one line under the name. Numbers as marks at the right; the place (its ring
                # as a coloured pip, its short name in words) takes the room that is left.
                nx = self._hero_numbers(h, 0, y2, 0, right_edge=plate.right - 10)
                pip_r = max(4, l_txt // 3)
                pg.draw.circle(s, RING_COLORS[h.ring], (plate.x + 10 + pip_r, y2 + l_txt // 2), pip_r)
                pg.draw.circle(s, INK, (plate.x + 10 + pip_r, y2 + l_txt // 2), pip_r, 1)
                place = SHORT_SPACE_LABELS.get(raw_now, raw_now)
                if h.pledge_ring:     # the Pledge Ring: a gold ring round the pip (the words are in the tooltip and the folio)
                    pg.draw.circle(s, GOLD, (plate.x + 10 + pip_r, y2 + l_txt // 2), pip_r + 2, 2)
                self.draw_fitted_text(s, place, plate.x + 14 + 2 * pip_r, y2, nx - 8 - (plate.x + 14 + 2 * pip_r), 13, 13, where_col)
            self.add_button((plate.right - fol_w - 8, plate.y + 5, fol_w, fol_h), "Folio",
                            lambda st=h.seat: setattr(self, "folio_seat", None if self.folio_seat == st else st),
                            selected=self.folio_seat == h.seat,
                            tooltip=f"Open {h.name}'s folio: skills, gear, deck and chronicle.")
            self.tooltips.append((plate, f"{h.name} the {h.subclass_name}, played by {'you' if h.human else 'the game'}: {h.hp} of {h.max_hp} HP, {h.coin} Coin, "
                                         f"{h.bell_tokens} Bell Tokens, {h.trophies} Trophies. On {g.place_name(h.ring)}: {raw_now}."
                                         + (" Carries the Pledge Ring." if h.pledge_ring else "")))
        return bottom

    def _draw_turn_buttons(self, r):
        """What to do now, the round and the bell in two short lines, and the three buttons of a turn."""
        pg, s = self.pg, self.canvas
        g = self.game
        self._panel(r)
        cur = g.current_hero
        l_b, l_t = self.line_h(13, True), self.line_h(13)
        self.draw_wrapped_text(s, self.status_banner, r.x + 14, r.y + 6, r.w - 28, 13, GOLD, bold=True, max_lines=2)
        info_a, info_b = getattr(self, "_table_info", ("", ""))
        self.draw_fitted_text(s, info_a, r.x + 14, r.y + 6 + 2 * l_b, r.w - 28, 13, 13, MUTED_TEXT)
        self.draw_fitted_text(s, info_b, r.x + 14, r.y + 6 + 2 * l_b + l_t, r.w - 28, 13, 13, MUTED_TEXT)
        by, bh = r.y + 12 + 2 * l_b + 2 * l_t, 48
        if not cur.human and not g.finished:
            self.add_button((r.x + 12, by, 262, bh), f"Play {cur.name}'s Turn", self._click_ai_turn,
                            tooltip="The game plays this hero's turn in one move.")
        else:
            can_spin = not g.finished and g.phase == "spin" and cur.human
            why = (
                "This game is over." if g.finished else
                "Choose a gold space." if g.phase == "move" else
                "Finish what you met on this place first." if g.phase == "encounter" else
                "Buy from the Market or click End Turn."
            )
            self.add_button((r.x + 12, by, 262, bh), "Spin Brass Dial", self._click_spin, enabled=can_spin,
                            disabled_reason=why,
                            tooltip="Spin the eight-wedge movement dial (strides, Tailwind, or Crossroads).")
        ok_rev, why_rev = g.can_unlock_reverse_step()
        if cur.human and g.can_stand_ground():
            here = g.space_info(cur.ring, cur.space)
            here_nm = SHORT_SPACE_LABELS.get(here.get("label") or here["name"], here.get("label") or here["name"])
            self.add_button((r.x + 282, by, 268, bh), "Stand Your Ground", self._click_stand_ground,
                            tooltip=f"Stay where you are and face {here_nm} again, without spinning.")
        else:
            self.add_button((r.x + 282, by, 268, bh), "Reverse Step (1 Coin)", self._click_reverse_step,
                            enabled=cur.human and ok_rev,
                            disabled_reason="The game moves this hero." if not cur.human else why_rev,
                            tooltip="Spend 1 Coin during movement to unlock counter-clockwise destinations on this spin.")
        can_end = not g.finished and cur.human and g.phase == "market"
        self.add_button((r.x + 558, by, r.w - 570, bh), "End Turn", self._click_end_turn, enabled=can_end,
                        disabled_reason="Spin, move and finish your place before you end your turn.",
                        tooltip="Draw back up to hand size and pass the turn.")

    def _card_frame(self, cr, scol, lit: bool = True, band_h: int = 28):
        """Brass-and-slate card frame around a cream face (Gamerz's line 4), drawn until Crystal's frames land."""
        pg, s = self.pg, self.canvas
        pg.draw.rect(s, (8, 10, 14), cr.move(0, 3), border_radius=10)
        pg.draw.rect(s, (34, 40, 54), cr, border_radius=10)
        pg.draw.rect(s, BRASS if lit else BRASS_DARK, cr, 2, border_radius=10)
        face = cr.inflate(-10, -10)
        pg.draw.rect(s, PARCHMENT if lit else PARCHMENT_DIM, face, border_radius=6)
        band = pg.Rect(face.x, face.y, face.w, band_h)
        pg.draw.rect(s, scol, band, border_top_left_radius=6, border_top_right_radius=6)
        pg.draw.line(s, BRASS_DARK, (face.x, band.bottom), (face.right - 1, band.bottom), 2)
        for cx, cy in ((cr.x + 6, cr.y + 6), (cr.right - 7, cr.y + 6), (cr.x + 6, cr.bottom - 7), (cr.right - 7, cr.bottom - 7)):
            pg.draw.circle(s, GOLD if lit else BRASS_DARK, (cx, cy), 3)
        return face, band

    def _symbol_chips(self, x: int, y: int, syms, assist: bool, max_w: int):
        """Small coloured chips so a card's symbols read at a glance. Two of one symbol share a chip ("IRON x2").
        If the chips still do not fit in words they shrink to first letters; none is ever dropped unseen."""
        pg, s = self.pg, self.canvas
        f = self.font(12, True)
        chip_h = f.get_linesize() + 2
        counted: list[list] = []
        for sym in syms:
            if counted and counted[-1][0] == sym:
                counted[-1][1] += 1
            else:
                counted.append([sym, 1])
        def words(short: bool):
            out = [((sym[:2].upper() if short else sym.upper()) + (f" x{n}" if n > 1 else ""), sym) for sym, n in counted]
            if assist:
                out.append(("+" if short else "+ALLY", "+assist"))
            return out
        chips = words(False)
        if sum(f.size(w)[0] + 12 for w, _k in chips) + 5 * (len(chips) - 1) > max_w:
            chips = words(True)
            if sum(f.size(w)[0] + 12 for w, _k in chips) + 5 * (len(chips) - 1) > max_w:
                self.text_faults.append((" ".join(w for w, _k in chips), "symbol chips too wide"))
        cx = x
        for word, sym in chips:
            tw = f.size(word)[0] + 12
            chip = pg.Rect(cx, y, tw, chip_h)
            col = SYMBOL_COLORS.get(sym, (70, 78, 96))
            pg.draw.rect(s, col, chip, border_radius=5)
            pg.draw.rect(s, INK, chip, 1, border_radius=5)
            bright = sum(col) / 3.0
            s.blit(f.render(word, True, INK if bright > 120 else CREAM_TEXT), (chip.x + 6, chip.y + 1))
            cx += tw + 5

    def _card_name(self, face, band, name: str, size: int = 12):
        """A card's name in its band: one line if it fits, two if not. Never cut."""
        s = self.canvas
        f = self.font(size, True)
        rows = self._wrap_rows(f, name, face.w - 12)[:2]
        lh = f.get_linesize()
        y = band.y + max(2, (band.h - lh * len(rows)) // 2)
        for row in rows:
            s.blit(f.render(row, True, INK), (face.x + 6, y))
            y += lh

    def _draw_market(self, r):
        """Four Market cards in a row. Click one to buy it in your Market step."""
        pg, s = self.pg, self.canvas
        g = self.game
        self._panel(r)
        head_h = self.line_h(13, True) + 10
        self.draw_fitted_text(s, f"The Market ({len(g.market_deck)} more in the deck). Click a card to buy it.",
                              r.x + 14, r.y + 6, r.w - 28, 15, 13, GOLD, bold=True)
        cur_h = g.current_hero
        cw = (r.w - 24 - 3 * 8) // 4
        f_name = self.font(12, True)
        band_h = 2 * f_name.get_linesize() + 6
        for mi, mcard in enumerate(g.market_row[:4]):
            cr = pg.Rect(r.x + 12 + mi * (cw + 8), r.y + head_h, cw, r.h - head_h - 8)
            cost, ban = g.market_card_cost(cur_h, mcard, to_top=False)
            can_buy = g.phase == "market" and cur_h.human and not g.market_bought_turn and ban is None and cur_h.coin >= cost
            why_no = (
                ban if ban else
                "Finish your move and your place first." if g.phase != "market" else
                "It is another hero's turn." if not cur_h.human else
                "Already bought a Market card this turn." if g.market_bought_turn else
                f"Need {cost} Coin (you carry {cur_h.coin})."
            )
            syms = mcard.get("symbols") or ["any"]
            hovered = cr.collidepoint(self.mouse_canvas)
            if hovered:
                self._hover_card = (mcard, "market", cr, (f"{cost} Coin. Click to buy." if can_buy else f"Not now: {why_no}"))
            face, band = self._card_frame(cr, SYMBOL_COLORS.get(syms[0], BRASS), lit=can_buy, band_h=band_h)
            if can_buy and hovered:
                pg.draw.rect(s, GOLD, cr, 3, border_radius=10)
            self._card_name(face, band, mcard["name"])
            self._symbol_chips(face.x + 6, band.bottom + 5, syms, bool(mcard.get("assist")), face.w - 12)
            price_tag = "Blocked" if ban else f"{cost} Coin"
            f_p = self.font(13, True)
            s.blit(f_p.render(price_tag, True, (128, 44, 40) if ban else (INK if can_buy else (96, 88, 74))),
                   (face.x + 6, face.bottom - f_p.get_linesize() - 1))
            label = f"{mcard['name']} [{'/'.join(x.title() for x in syms)}]: " + (f"Blocked ({ban})" if ban else f"{cost} Coin")
            tip = f"{mcard['text']} ({mcard['flavor']})"
            if can_buy:
                self.buttons.append({"rect": cr, "cb": lambda idx=mi: self._click_buy_market(idx), "label": label})
            self.card_notes.append((cr, tip + (f" | Click to buy for {cost} Coin." if can_buy else f" | Not now: {why_no}")))

    def _draw_log(self, r):
        """What just happened: as many whole lines as fit, newest at the bottom, wrapped, never cut with dots."""
        pg, s = self.pg, self.canvas
        g = self.game
        self._panel(r)
        self.draw_fitted_text(s, "What Just Happened", r.x + 14, r.y + 6, r.w - 28, 15, 13, GOLD, bold=True)
        f_log = self.font(14)
        l_log = f_log.get_linesize()
        y_log = r.y + self.line_h(13, True) + 10
        rows_left = max(1, (r.bottom - 6 - y_log) // l_log)
        picked = []
        for line in reversed(g.log[-14:]):
            rows = self._wrap_rows(f_log, line, r.w - 28)[:2]
            if len(rows) > rows_left:
                break
            picked.append(rows)
            rows_left -= len(rows)
        ly = y_log
        for li, rows in enumerate(reversed(picked)):
            newest = li == len(picked) - 1
            for row in rows:
                s.blit(f_log.render(row, True, CREAM_TEXT if newest else MUTED_TEXT), (r.x + 14, ly))
                ly += l_log

    DIAL_WORDS = ("1", "2", "3", "Tail", "4", "5", "Cross", "6")

    def _draw_dial(self, cx: int, cy: int, rad: int):
        """The brass movement dial, on the table. Each wedge carries its word; the wedge that was spun glows."""
        pg, s = self.pg, self.canvas
        g = self.game
        self.disc_alpha(cx + 3, cy + 5, rad + 10, (6, 8, 12, 150))
        pg.draw.circle(s, (20, 24, 32), (cx, cy), rad + 8)
        pg.draw.circle(s, BRASS, (cx, cy), rad + 8, 3)
        dial_img = self.load_art_scaled("ui_brass_spinner_dial.png", rad * 2, rad * 2)
        if dial_img is not None:
            s.blit(dial_img, (cx - rad, cy - rad))
        else:
            for idx in range(8):
                a0 = -math.pi / 2 + idx * (math.pi / 4)
                pts = [(cx, cy)] + [(int(cx + rad * math.cos(a0 + (math.pi / 4) * k / 6.0)),
                                     int(cy + rad * math.sin(a0 + (math.pi / 4) * k / 6.0))) for k in range(7)]
                pg.draw.polygon(s, (104, 80, 38) if idx % 2 == 0 else (76, 58, 28), pts)
                pg.draw.line(s, GOLD, (cx, cy), pts[1], 2)
            pg.draw.circle(s, GOLD, (cx, cy), rad, 4)

        landed = g.last_spin["index"] if (g.last_spin and abs(self.spinner_target_angle - self.spinner_angle) < 0.6) else None
        if landed is not None:
            a0 = -math.pi / 2 + landed * (math.pi / 4)
            glow = pg.Surface((rad * 2 + 4, rad * 2 + 4), pg.SRCALPHA)
            pts = [(rad + 2, rad + 2)] + [(rad + 2 + (rad - 2) * math.cos(a0 + (math.pi / 4) * k / 8.0),
                                           rad + 2 + (rad - 2) * math.sin(a0 + (math.pi / 4) * k / 8.0)) for k in range(9)]
            pg.draw.polygon(glow, (255, 224, 128, 96), pts)
            pg.draw.lines(glow, (255, 236, 168, 230), True, pts, 3)
            s.blit(glow, (cx - rad - 2, cy - rad - 2))
        f = self.font(13, True)
        for idx, word in enumerate(self.DIAL_WORDS):
            am = -math.pi / 2 + (idx + 0.5) * (math.pi / 4)
            wx, wy = int(cx + rad * 0.66 * math.cos(am)), int(cy + rad * 0.66 * math.sin(am))
            tw = f.size(word)[0]
            tag = pg.Rect(0, 0, tw + 10, 19)
            tag.center = (wx, wy)
            lit = landed == idx
            self.fill_alpha(tag, (244, 206, 102, 240) if lit else (14, 16, 22, 200), radius=8)
            s.blit(f.render(word, True, INK if lit else CREAM_TEXT), (tag.x + 5, tag.y + 1))

        n_ang = math.radians(self.spinner_angle - 90)
        nx, ny = int(cx + (rad * 0.46) * math.cos(n_ang)), int(cy + (rad * 0.46) * math.sin(n_ang))
        pg.draw.line(s, (10, 12, 16), (cx + 2, cy + 3), (nx + 2, ny + 3), 6)
        pg.draw.line(s, CRIMSON, (cx, cy), (nx, ny), 5)
        pg.draw.circle(s, BRASS_DARK, (cx, cy), 12)
        pg.draw.circle(s, GOLD, (cx - 1, cy - 1), 9)

        last_lbl = g.last_spin["label"] if g.last_spin else "Ready to spin"
        f2 = self.font(15, True)
        tw = f2.size(last_lbl)[0]
        plate = pg.Rect(0, 0, tw + 20, 24)
        plate.centerx, plate.bottom = cx, cy - rad - 12
        self.fill_alpha(plate, (12, 14, 20, 214), radius=12)
        pg.draw.rect(s, GOLD, plate, 1, border_radius=12)
        s.blit(f2.render(last_lbl, True, GOLD), (plate.x + 10, plate.y + 3))
        self.tooltips.append((pg.Rect(cx - rad - 8, cy - rad - 8, rad * 2 + 16, rad * 2 + 16),
                              "The brass dial: 1 to 6 strides, Tailwind (2 strides, either way), Crossroads (3 strides either way, or stop sooner at a patron, a gate or the guardian)."))

    def _draw_bottom_stage(self, dock_r):
        """The hand of the hero whose cards are shown: up to eight framed cards in two rows."""
        pg, s = self.pg, self.canvas
        g = self.game
        assert g is not None
        self._panel(dock_r)
        view_hero = g.heroes[self.assist_seat] if (g.phase == "encounter" and 0 <= self.assist_seat < len(g.heroes)) else g.current_hero
        hand = view_hero.hand[:8]
        head_h = self.line_h(13, True) + 10
        self.draw_fitted_text(s, f"{view_hero.name}'s Hand ({len(view_hero.hand)} card{'' if len(view_hero.hand) == 1 else 's'})",
                              dock_r.x + 14, dock_r.y + 6, dock_r.w - 28, 15, 13, GOLD, bold=True)
        needed = g.next_needed_symbol() if g.phase == "encounter" else None
        cols = 3 if len(hand) <= 6 else 4
        cw = (dock_r.w - 24 - (cols - 1) * 8) // cols
        rows_n = int(getattr(self, "_hand_rows", 2))
        ch = (dock_r.h - head_h - 12 - 6 * (rows_n - 1)) // rows_n
        f_name = self.font(13, True)
        l_txt = self.line_h(13)
        chip_h = self.line_h(12, True) + 2
        for ci, card in enumerate(hand):
            cr = pg.Rect(dock_r.x + 12 + (ci % cols) * (cw + 8), dock_r.y + head_h + (ci // cols) * (ch + 6), cw, ch)
            syms = card.get("symbols") or ["any"]
            can_play, why = (False, "Cards are played when you meet something on a space.")
            if g.phase == "encounter" and needed is not None:
                can_play, why = g.can_card_be_played_by_seat(view_hero.seat, card, needed)
            if cr.collidepoint(self.mouse_canvas):
                self._hover_card = (card, "hand", cr, f"In {view_hero.name}'s hand")
            name_rows = len(self._wrap_rows(f_name, card["name"], face_w := cr.w - 10 - 12)[:2])
            band_h = name_rows * f_name.get_linesize() + 6
            face, band = self._card_frame(cr, SYMBOL_COLORS.get(syms[0], BRASS), lit=True, band_h=band_h)
            if can_play:
                pg.draw.rect(s, GOLD, cr, 3, border_radius=10)
            self._card_name(face, band, card["name"], size=13)
            self._symbol_chips(face.x + 6, band.bottom + 5, syms, bool(card.get("assist")), face.w - 12)
            y_txt = band.bottom + 5 + chip_h + 4
            with_btn = bool(getattr(self, "_hand_buttons", True))
            btn_h = 30 if with_btn else -6      # no button: the words run to the foot of the card
            room = (face.bottom - btn_h - 8) - y_txt
            self.draw_wrapped_text(s, card["text"], face.x + 6, y_txt, face.w - 12, 13, INK, max_lines=max(1, room // l_txt))
            self.card_notes.append((pg.Rect(face.x, face.y, face.w, face.h - btn_h - 8), f"{card['name']}: {card['text']}"))
            mode = getattr(self, "pitch_mode", None) if g.phase == "encounter" else None
            if g.finished or not with_btn:
                pass      # the game is over, or no card can be played here: the hand is shown, with nothing to press
            elif mode:
                ok_pitch = self._can_pitch_card(view_hero, card)
                self.add_button(
                    (face.x + 6, face.bottom - btn_h - 5, face.w - 12, btn_h),
                    "Pitch This Card",
                    lambda st=view_hero.seat, idx=ci, m=mode: self._click_boost(st, idx, m),
                    enabled=ok_pitch,
                    disabled_reason="This card cannot reach the hero from where its owner stands.",
                    tooltip=f"Give up {card['name']} to " + ("add 3 to the d20." if mode == "plus3" else "roll two d20 and keep the higher."),
                )
            else:
                self.add_button(
                    (face.x + 6, face.bottom - btn_h - 5, face.w - 12, btn_h),
                    "Play to Track",
                    lambda st=view_hero.seat, idx=ci: self._click_play_card(st, idx),
                    enabled=can_play,
                    disabled_reason=why,
                    tooltip=f"Clear matching [{needed.upper() if needed else 'TRACK'}] symbol with {card['name']}.",
                )

    def _can_pitch_card(self, helper, card) -> bool:
        """May this card be pitched for the hero whose turn it is? (The rule's own reach test.)"""
        g = self.game
        hero = g.current_hero
        return bool(helper.seat == g.turn_seat or helper.ring == hero.ring or helper.subclass_id == "rift_caller" or card.get("any_ring"))

    @staticmethod
    def _stakes_line(ae) -> str:
        """What clearing this meeting gives and what a miss costs, in Shakespeare's short words (19:27 Dec 28).
        Empty for a patron (their own lines say it) and when there is nothing to say."""
        if ae.get("kind") == "patron":
            return ""
        rew, haz = ae.get("reward") or {}, ae.get("hazard") or {}
        wins = []
        if rew.get("coin"):
            wins.append(f"{int(rew['coin'])} Coin")
        if rew.get("trophy"):
            wins.append("1 Trophy" if int(rew["trophy"]) == 1 else f"{int(rew['trophy'])} Trophies")
        if rew.get("bell"):
            wins.append("a Bell Token" if int(rew["bell"]) == 1 else f"{int(rew['bell'])} Bell Tokens")
        if rew.get("draw"):
            wins.append(f"draw {int(rew['draw'])}")
        if rew.get("heal"):
            wins.append(f"heal {int(rew['heal'])}")
        if rew.get("pledge_ring"):
            wins.append("the Pledge Ring")
        if rew.get("enter_ring") or ae.get("kind") == "gate":
            wins.append("the way down")
        parts = []
        if wins:
            parts.append("Win: " + ", ".join(wins) + ("; the bell rings once." if haz.get("bell_tick") else "."))
        elif haz.get("bell_tick"):
            parts.append("Taking it rings the bell once.")
        costs = []
        if haz.get("hp"):
            costs.append("1 wound" if int(haz["hp"]) == 1 else f"{int(haz['hp'])} wounds")
        if haz.get("coin"):
            costs.append(f"lose {int(haz['coin'])} Coin")
        miss = ", ".join(costs)
        if ae.get("kind") in ("gate", "boss"):
            # Gandor 18:56: say it before the roll. A miss ends the attempt, and the track starts over next time.
            miss += ("; " if miss else "") + "the attempt ends and the track starts over"
        if miss:
            parts.append("Miss: " + miss + ".")
        return " ".join(parts)

    def _draw_encounter_vignette(self, vr):
        """The meeting stage: hero and what they met, face to face; the symbols to clear; the d20; the pitch."""
        pg, s = self.pg, self.canvas
        g = self.game
        assert g is not None and g.active_encounter is not None
        ae = g.active_encounter
        hero = g.current_hero
        pg.draw.rect(s, (8, 10, 14), vr.move(0, 6), border_radius=18)
        pg.draw.rect(s, (18, 22, 32), vr, border_radius=18)
        pg.draw.rect(s, GOLD, vr, 4, border_radius=18)

        sub_tag = ae.get("room_feature") or ae.get("patron_lore") or ""
        stakes = self._stakes_line(ae)
        stake_w = 400 if stakes else 0
        self.draw_fitted_text(s, f"{ae['name']}  ({ae['kind'].upper()})", vr.x + 28, vr.y + 16, vr.w - 56 - stake_w, 28, 18, GOLD, bold=True)
        stakes_foot = vr.y
        if stakes:
            stakes_foot = self.draw_wrapped_text(s, stakes, vr.right - 28 - stake_w + 16, vr.y + 14, stake_w - 16, 14, CREAM_TEXT, max_lines=3)
        y_fl = vr.y + 22 + self.line_h(28, True)
        if sub_tag:
            self.draw_fitted_text(s, sub_tag, vr.x + 28, y_fl, vr.w - 56, 15, 13, CREAM_TEXT, bold=True)
            y_fl += self.line_h(15, True)
        # 0.2.1 (Bosun 19:52): a long Win line ran into the story line. The story keeps to its own side beside it.
        beside = stakes_foot > y_fl + 2
        self.draw_wrapped_text(s, ae.get("flavor", ""), vr.x + 28, y_fl, vr.w - 56 - (stake_w if beside else 0), 14, MUTED_TEXT,
                               max_lines=3 if beside else 2)

        # face to face, as tall as the stage allows
        foot_y = vr.y + 486
        self.draw_standee(s, hero.standee_id, vr.x + 168, foot_y, 300, SEAT_COLORS[hero.seat], hero.name, active_glow=True)
        foe_h = 356 if ae.get("double_height") else 300
        self.draw_standee(s, ae["standee_id"], vr.right - 178, foot_y, foe_h,
                          CRIMSON if ae["kind"] in ("fight", "boss") else GOLD, ae["name"])

        tx0 = vr.x + 356
        self.draw_fitted_text(s, "Clear these in order:", tx0, vr.y + 142, 352, 20, 15, CREAM_TEXT, bold=True)
        f_sym = self.font(13, True)
        for ti, sym in enumerate(ae["track"]):
            sr = pg.Rect(tx0 + (ti % 4) * 88, vr.y + 176 + (ti // 4) * 58, 80, 48)
            done = ti < ae["cleared"]
            active = ti == ae["cleared"]
            pg.draw.rect(s, EMERALD if done else SYMBOL_COLORS.get(sym, BRASS), sr, border_radius=8)
            pg.draw.rect(s, GOLD if active else INK, sr, 4 if active else 2, border_radius=8)
            lbl = "DONE" if done else sym.upper()
            ts = f_sym.render(lbl, True, INK)
            if ts.get_width() > sr.w - 8:
                ts = pg.transform.smoothscale(ts, (sr.w - 8, ts.get_height()))
            s.blit(ts, (sr.centerx - ts.get_width() // 2, sr.centery - ts.get_height() // 2))

        d20_cx, d20_cy = vr.centerx, vr.y + 432
        if self.d20_tumble is not None:
            tb = self.d20_tumble
            t_done = tb["t"] >= 1.0
            shown_n = tb["raw"] if t_done else ((int(tb["t"] * 17) + tb["raw"]) % 20) + 1
            self._draw_3d_d20(s, d20_cx, d20_cy, 54, shown_n, ok=tb["ok"] if t_done else None,
                              nat20=tb["nat20"] and t_done, nat1=tb["nat1"] and t_done)
        else:
            self._draw_3d_d20(s, d20_cx, d20_cy, 48, "d20")

        y_row = vr.y + 536
        self.draw_fitted_text(s, "Whose hand is shown, to play or pitch from:", vr.x + 28, y_row, 620, 15, 13, MUTED_TEXT)
        y_row += self.line_h(15) + 4
        btn_w = min(164, (vr.w - 56) // max(1, len(g.heroes)) - 8)
        for h in g.heroes:
            ok_a, why_a = g.can_seat_assist(h.seat)
            self.add_button(
                (vr.x + 28 + h.seat * (btn_w + 8), y_row, btn_w, 44),
                h.name,
                lambda st=h.seat: (setattr(self, "assist_seat", st), setattr(self, "pitch_mode", None)),
                enabled=ok_a,
                selected=self.assist_seat == h.seat,
                disabled_reason=why_a,
                tooltip=f"Show {h.name}'s hand, to play or pitch from it.",
            )

        stat_nm = ae["stat"].title()
        bonus_parts = g.d20_bonus_parts(hero, ae)
        mod = sum(val for _label, val in bonus_parts)
        adv_txt = " [ADV]" if ae.get("advantage") else ""
        own = bool(self.own_dice and hero.human)
        y_act = y_row + 56
        act_h = 52 if ae["kind"] == "gate" else 64      # Bosun 19:52: at a gate the pay button sat on the d20 line
        self.add_button(
            (vr.x + 28, y_act, 400, act_h),
            (f"Enter My d20: {stat_nm} ({mod:+d} vs DC {ae['dc']}){adv_txt}" if own
             else f"Roll d20 {stat_nm} ({mod:+d} vs DC {ae['dc']}){adv_txt}"),
            self._click_roll_d20,
            enabled=hero.human,
            disabled_reason="The table rolls for this hero.",
            tooltip=("Roll your own d20 at the table, then enter what it shows. " if own else "Roll a d20 and add the bonus. ")
                    + "Meet the DC to clear the next symbol. A natural 20 clears two.",
        )

        # The pitch: the player picks the card (found in the first hand game: the game used to pick it).
        helper = g.heroes[self.assist_seat] if 0 <= self.assist_seat < len(g.heroes) else hero
        ok_seat, seat_why = g.can_seat_assist(helper.seat)
        reachable = [i for i, c in enumerate(helper.hand) if self._can_pitch_card(helper, c)]
        can_boost = hero.human and ok_seat and bool(reachable)
        why_boost = seat_why if not ok_seat else f"{helper.name} has no card left that can be pitched here."
        if not can_boost or g.phase != "encounter":
            self.pitch_mode = None
        self.add_button(
            (vr.x + 440, y_act, 300, act_h),
            "Pitch Any Card (+3)",
            lambda: setattr(self, "pitch_mode", None if self.pitch_mode == "plus3" else "plus3"),
            enabled=can_boost,
            selected=self.pitch_mode == "plus3",
            disabled_reason=why_boost,
            tooltip="Give up one card from the hand shown to add 3 to the d20. You pick the card.",
        )
        self.add_button(
            (vr.x + 752, y_act, vr.w - 752 - 28, act_h),
            "Pitch Advantage",
            lambda: setattr(self, "pitch_mode", None if self.pitch_mode == "advantage" else "advantage"),
            enabled=can_boost and not ae.get("advantage"),
            selected=self.pitch_mode == "advantage",
            disabled_reason="You already have Advantage." if ae.get("advantage") else why_boost,
            tooltip="Give up one card from the hand shown to roll two d20 and keep the higher. You pick the card.",
        )

        y_low = y_act + act_h + (10 if ae["kind"] == "gate" else 12)
        if ae["kind"] == "gate":
            self.add_button(
                (vr.x + 28, y_low, 400, 46),
                self._gate_pay_label(ae, hero),
                self._click_gate_pay,
                enabled=hero.human,
                tooltip="Pay 2 Coin or show 2 Trophies at the Stair Gate. At the Three Keyholes: enough Bell Tokens for your company, or 1 HP for each one you lack.",
            )
        msg, msg_col = "", CREAM_TEXT
        if self.pitch_mode:
            what = "add 3 to the d20" if self.pitch_mode == "plus3" else "roll two d20 and keep the higher"
            msg, msg_col = f"Now pick the card to give up in {helper.name}'s hand, on the right, to {what}.", GOLD
        elif g.last_d20 and ae.get("rolled"):
            d = g.last_d20
            verdict = "NATURAL 20" if d.get("nat20") else "NATURAL 1" if d.get("nat1") else "PASS" if d["ok"] else "SETBACK"
            msg, msg_col = f"d20 showed {d['raw']}: {d['total']} against DC {d['dc']}. {verdict}", (EMERALD if d["ok"] else AMBER)
        if msg:
            self.draw_wrapped_text(s, msg, vr.x + 440, y_low + 6, vr.w - 440 - 28, 15, msg_col, bold=True, max_lines=2)
        # where the number on the d20 button comes from, part by part
        need = int(ae["dc"]) - mod + (1 if ("troll" in ae["name"].lower() and not hero.has_fire()) else 0)
        need_txt = ("Anything but a 1 will do" if need <= 2 else "Only a 20 will do" if need >= 20 else f"You need {need} or more on the die")
        adds = ", ".join(f"{label} {val:+d}" for label, val in bonus_parts)
        dc_why = (f"DC {ae['dc']}: " + ", ".join(ae["dc_notes"]) + ". ") if ae.get("dc_notes") else ""
        self.draw_wrapped_text(s, f"{dc_why}Your d20 gets {adds}. {need_txt}. A 1 always fails; a 20 always clears two.",
                               vr.x + 28, vr.bottom - 14 - 2 * self.line_h(14), vr.w - 56, 14, MUTED_TEXT, max_lines=2)

        if self.dice_pad is not None and self.own_dice and hero.human:
            self._draw_dice_pad(vr, ae, stat_nm, mod)

    def _draw_dice_pad(self, vr, ae, stat_nm: str, mod: int):
        """Own dice: the player rolls a real d20 and clicks or types what it shows."""
        pg, s = self.pg, self.canvas
        pad = pg.Rect(vr.x + 14, vr.y + 84, vr.w - 28, vr.h - 98)
        self.mask_buttons(pad)
        pg.draw.rect(s, (10, 12, 18), pad.move(0, 5), border_radius=16)
        pg.draw.rect(s, SLATE_PANEL, pad, border_radius=16)
        pg.draw.rect(s, GOLD, pad, 3, border_radius=16)
        self.draw_fitted_text(s, "Roll your d20 and tell the table what it shows", pad.x + 24, pad.y + 18, pad.w - 48, 26, 18, GOLD, bold=True)
        hint = f"{stat_nm} check: your die {mod:+d} against DC {ae['dc']}."
        if ae.get("advantage"):
            hint += " You have Advantage: roll two d20 and enter the higher."
        self.draw_fitted_text(s, hint, pad.x + 24, pad.y + 58, pad.w - 48, 19, 14, CREAM_TEXT)

        picked = self.dice_pad.get("picked")
        bw, bh, gap = 70, 58, 8
        x0 = pad.centerx - (10 * bw + 9 * gap) // 2
        for n in range(1, 21):
            col, row = (n - 1) % 10, (n - 1) // 10
            self.add_button((x0 + col * (bw + gap), pad.y + 112 + row * (bh + gap), bw, bh), str(n),
                            lambda v=n: self._pick_own_die(v), selected=(picked == n),
                            tooltip=f"My d20 shows {n}.")
        typed = self.dice_pad.get("typed", "")
        self.draw_fitted_text(s, "Or type the number and press Enter. Backspace clears it.", pad.x + 24, pad.y + 268, pad.w - 48, 19, 15, MUTED_TEXT)
        shown = f"Your roll: {picked}" if picked else (f"Typed: {typed} (a d20 shows 1 to 20)" if typed else "Your roll: not entered yet")
        self.draw_fitted_text(s, shown, pad.x + 24, pad.y + 312, pad.w - 48, 30, 20, GOLD if picked else CREAM_TEXT, bold=True)
        self.add_button((pad.x + 24, pad.y + 388, 360, 66), "Use This Roll", self._submit_own_die,
                        enabled=picked is not None, disabled_reason="Click a number or type one first.",
                        tooltip="Play the roll you entered.")
        self.add_button((pad.x + 404, pad.y + 388, 240, 66), "Not Yet", lambda: setattr(self, "dice_pad", None),
                        tooltip="Close this without rolling. You can pitch a card first.")

    def _draw_character_folio(self, seat: int):
        """The hero's folio: skills with where each number comes from, abilities, gear, feats and the whole deck."""
        pg, s = self.pg, self.canvas
        g = self.game
        assert g is not None
        h = g.heroes[seat]
        doc = g.classes_doc
        lin = next((l for l in doc["lineages"] if l["id"] == h.lineage_id), {"mods": {}})
        cdef = next((c for c in doc["classes"] if c["id"] == h.class_id), {"base_mods": {}, "focus": []})

        folio = pg.Rect(220, 84, 1480, 916)
        self.mask_buttons(folio)
        pg.draw.rect(s, SLATE_BG, folio.inflate(12, 12), border_radius=18)
        pg.draw.rect(s, PARCHMENT, folio, border_radius=16)
        pg.draw.rect(s, BRASS, folio, 5, border_radius=16)

        self.draw_fitted_text(s, f"{h.name}: {h.lineage_name} {h.class_name} ({h.subclass_name})", folio.x + 28, folio.y + 20, folio.w - 230, 32, 20, INK, bold=True)
        self.add_button((folio.x + 28, folio.y + 76, 280, 46), "Skills & Abilities", lambda: setattr(self, "folio_tab", "stats"),
                        selected=self.folio_tab == "stats")
        self.add_button((folio.x + 322, folio.y + 76, 280, 46), "Deck & Chronicle", lambda: setattr(self, "folio_tab", "chronicle"),
                        selected=self.folio_tab == "chronicle")
        self.add_button((folio.right - 190, folio.y + 18, 162, 48), "Close Folio", lambda: setattr(self, "folio_seat", None))

        green, amber_ink = (22, 96, 58), (140, 78, 10)
        cx, cw = folio.x + 320, folio.w - 320 - 28
        top = folio.y + 140

        if self.folio_tab == "stats":
            # the hero's portrait in Crystal's slate-and-brass frame, in the frame's own 3 to 4 shape
            fr = pg.Rect(folio.x + 22, top, 276, 368)
            pg.draw.rect(s, (30, 36, 50), fr.inflate(-28, -28))
            self.draw_standee(s, h.standee_id, fr.centerx, fr.bottom - 26, 300, SEAT_COLORS[h.seat], base=False)
            frame_img = self.load_art_fit("ui_character_folio_frame.png", fr.w, fr.h)
            if frame_img is not None:
                s.blit(frame_img, (fr.centerx - frame_img.get_width() // 2, fr.y))
            else:
                pg.draw.rect(s, BRASS, fr, 4, border_radius=8)
            tag = pg.Rect(fr.x + 8, fr.bottom + 10, fr.w - 16, self.line_h(20, True) + 10)
            pg.draw.rect(s, SLATE_PANEL, tag, border_radius=8)
            pg.draw.rect(s, SEAT_COLORS[h.seat], tag, 2, border_radius=8)
            self.draw_fitted_text(s, h.name, tag.centerx, tag.y + 5, tag.w - 12, 20, 14, CREAM_TEXT, bold=True, center=True)
            where = g.space_info(h.ring, h.space)
            yl = tag.bottom + 10
            for line in (f"On {g.place_name(h.ring)}:", str(where.get("label") or where["name"]), "Played by you" if h.human else "Played by the game"):
                self.draw_fitted_text(s, line, fr.x + 8, yl, fr.w - 16, 18, 14, INK, bold=line.endswith(":"))
                yl += self.line_h(18)

            y = top
            vitals = f"HP {h.hp} of {h.max_hp}   |   Coin {h.coin}   |   Bell Tokens {h.bell_tokens}   |   Trophies {h.trophies}   |   Pledge Ring: {'yes' if h.pledge_ring else 'no'}"
            self.draw_fitted_text(s, vitals, cx, y, cw, 20, 14, INK, bold=True)
            y += self.line_h(20, True) + 4
            self.draw_fitted_text(s, f"Hand {len(h.hand)} of {h.effective_hand_size}   |   Deck {len(h.draw_pile)}   |   Discards {len(h.discard_pile)}   |   Chronicle XP {h.chronicle_xp}",
                                  cx, y, cw, 18, 14, INK)
            y += self.line_h(18) + 2
            # Oracle 20:28 and Gandor: say the hand rule as the game plays it
            y = self.draw_wrapped_text(s, f"Hand limit {h.effective_hand_size}: at the end of your turn you draw back up to it. Cards won in a turn "
                                          "(a natural 20, a reward, a lent card) can take you over, and none are thrown away.",
                                       cx, y, cw, 13, INK, max_lines=2) + 8
            if h.quiet_ending_ready:
                y = self._draw_labelled(cx, y, cw, "Quiet Ending ready:", "3 Bell Tokens and the Pledge Ring win the game at the twelfth bell.", green, INK)

            self.draw_fitted_text(s, "SKILLS", cx, y, cw, 18, 14, amber_ink, bold=True)
            y += self.line_h(18, True) + 2
            y = self._skill_medals(cx, y, cw, h.mods, self._skill_parts(lin, cdef, h.gear), cols=4, h=112) + 6

            self.draw_fitted_text(s, "ABILITIES", cx, y, cw, 18, 14, amber_ink, bold=True)
            y += self.line_h(18, True) + 2
            y = self._draw_labelled(cx, y, cw, f"{h.lineage_trait_name} ({h.lineage_name}):", h.lineage_trait_text, green, INK)
            if cdef.get("focus"):
                y = self._draw_labelled(cx, y, cw, f"{h.class_name}'s focus:",
                                        f"{' and '.join(x.title() for x in cdef['focus'])}. Most of this deck clears those symbols.", INK, INK)
            y = self._draw_labelled(cx, y, cw, f"{h.subclass_name}'s gift:", h.bonus_text, green, INK)
            y = self._draw_labelled(cx, y, cw, f"{h.subclass_name}'s cost:", h.disadvantage_text, amber_ink, INK)

            self.draw_fitted_text(s, "GEAR", cx, y + 4, cw, 18, 14, amber_ink, bold=True)
            y += self.line_h(18, True) + 6
            for gr in h.gear:
                y = self._draw_labelled(cx, y, cw, f"{gr['name']}:", gr["text"], INK, INK)
            tested: dict[str, int] = {}
            for enc in (g.pack.get("encounters") or []):
                if isinstance(enc, dict) and enc.get("stat"):
                    tested[enc["stat"]] = tested.get(enc["stat"], 0) + 1
            if tested:
                self.draw_fitted_text(s, "IN THIS ADVENTURE", cx, y + 4, cw, 18, 14, amber_ink, bold=True)
                y += self.line_h(18, True) + 6
                words = ", ".join(f"{st.title()} {tested.get(st, 0)}" for st, _sym in self.STAT_SYMBOL)
                y = self._draw_labelled(cx, y, cw, f"Of {sum(tested.values())} meetings, how many test each skill:", words + ".", INK, INK)
            tmap = {t["id"]: t for t in doc["chronicle_traits"]}
            if h.chronicle_traits:
                self.draw_fitted_text(s, "FEATS FROM THE CHRONICLE", cx, y + 4, cw, 18, 14, amber_ink, bold=True)
                y += self.line_h(18, True) + 6
                for tid in h.chronicle_traits[:4]:
                    td = tmap.get(tid, {"name": tid, "text": ""})
                    y = self._draw_labelled(cx, y, cw, f"{td['name']}:", td["text"], green, INK, max_lines=1)

            if h.subclass_id == "oathkeeper":
                can_ok = h.oathkeeper_used_round != g.round_num and any(a.ring == h.ring and a.hp < a.max_hp for a in g.heroes)
                self.add_button(
                    (folio.x + 22, folio.bottom - 74, 276, 52),
                    "Oathkeeper Blessing",
                    lambda: self._click_oathkeeper(h.seat),
                    enabled=can_ok,
                    disabled_reason="Already used this round, or nobody here is hurt.",
                    tooltip="Once a round, heal 1 wound on an ally where you are.",
                )
        else:
            lx, lw = folio.x + 28, 700
            rx, rw = folio.x + 756, folio.w - 756 - 28
            # the deck, every card, by where it is now
            self.draw_fitted_text(s, f"THE DECK ({len(h.hand) + len(h.draw_pile) + len(h.discard_pile)} cards)", lx, top, lw, 18, 14, amber_ink, bold=True)
            y = top + self.line_h(18, True) + 4
            f_c, lh = self.font(17), self.line_h(17)
            def _card_rows(title: str, cards, y: int, sort: bool) -> int:
                self.draw_fitted_text(s, f"{title} ({len(cards)})", lx, y, lw, 18, 14, INK, bold=True)
                y += self.line_h(18, True)
                shown = sorted(cards, key=lambda c: c["name"]) if sort else list(cards)
                if not shown:
                    s.blit(f_c.render("none", True, (96, 88, 74)), (lx + 10, y))
                    return y + lh + 6
                counted: dict[str, list] = {}
                for c in shown:
                    counted.setdefault(c["name"], [c, 0])[1] += 1
                roomy = len(h.hand) + len(h.draw_pile) + len(h.discard_pile) <= 12
                for nm, (c, n) in counted.items():
                    syms = "/".join(x.title() for x in (c.get("symbols") or ["any"]))
                    head = f"{nm}{' x' + str(n) if n > 1 else ''} [{syms}]:"
                    if y + lh > folio.bottom - 16:
                        self.text_faults.append((head, "no room left in the deck list"))
                        break
                    y0 = y
                    y = self._draw_labelled(lx + 10, y, lw - 10, head, c["text"], INK, (72, 66, 56), size=17, max_lines=2 if roomy else 1) - 4
                    self.tooltips.append((pg.Rect(lx, y0, lw, y - y0), f"{c['name']}: {c['text']} ({c.get('flavor', '')})"))
                return y + 6
            y = _card_rows("In hand", h.hand, y, sort=False)
            y = _card_rows("Still to draw, in no order", h.draw_pile, y, sort=True)
            y = _card_rows("Discards", h.discard_pile, y, sort=True)

            # the chronicle: what this hero has earned, and every feat there is to earn
            self.draw_fitted_text(s, f"THE CHRONICLE ({h.chronicle_xp} XP)", rx, top, rw, 18, 14, amber_ink, bold=True)
            y = top + self.line_h(18, True) + 4
            y = self.draw_wrapped_text(s, "A hero earns XP when an adventure ends and keeps it under their name. Each ending, XP buys one feat: the first on this list the hero can pay for. Feats stay.",
                                       rx, y, rw, 17, INK, max_lines=3) + 6
            for td in doc["chronicle_traits"]:
                held = td["id"] in h.chronicle_traits
                mark = "Held" if held else f"{td['xp_cost']} XP"
                y = self._draw_labelled(rx, y, rw, f"{td['name']} ({mark}):", td["text"], green if held else INK,
                                        INK if held else (72, 66, 56), size=17, max_lines=2)

    def _draw_victory_overlay(self):
        """The ending: the headline, one warm line, who struck the last blow and when, and the whole company in a row."""
        pg, s = self.pg, self.canvas
        g = self.game
        assert g is not None and g.winner_summary is not None
        ws = g.winner_summary
        ov = pg.Rect(360, 150, 1200, 700)
        self.mask_buttons(ov)
        pg.draw.rect(s, (8, 10, 14), ov.move(0, 6), border_radius=18)
        pg.draw.rect(s, SLATE_PANEL, ov, border_radius=18)
        pg.draw.rect(s, GOLD, ov, 5, border_radius=18)
        head = self.game.words["win_head"] if ws["won"] else "THE TWELFTH BELL HAS RUNG"
        self.draw_fitted_text(s, head, ov.x + 40, ov.y + 30, ov.w - 80, 42, 24, EMERALD if ws["won"] else AMBER, bold=True)
        y = ov.y + 36 + self.line_h(42, True)
        self.draw_fitted_text(s, self._ending_line(ws), ov.x + 40, y, ov.w - 80, 28, 18, CREAM_TEXT, bold=True)
        y += self.line_h(28, True) + 6
        nth = sbg.ORDINALS[g.shown_bell] if 0 < g.shown_bell < len(sbg.ORDINALS) else str(g.shown_bell)
        when = f"round {g.round_num}, on the {nth} bell" if g.shown_bell else f"round {g.round_num}, before the first bell"
        lead = ws.get("lead_hero") or ws.get("winner_name")
        tale = (f"It was won in {lead}'s fight, in {when}. {ws['reason']}." if ws["won"] else f"It ended in {when}. {ws['reason']}.").replace("..", ".")
        y = self.draw_wrapped_text(s, tale, ov.x + 40, y, ov.w - 80, 20, CREAM_TEXT, max_lines=3) + 8

        # the company, side by side, with what each carried out
        n = len(g.heroes)
        step = (ov.w - 120) // n
        l17 = self.line_h(17)
        foot = ov.bottom - 88 - 16 - 3 * l17 - 56
        tall = max(140, min(230, foot - y - 20))
        for i, h in enumerate(g.heroes):
            cx = ov.x + 60 + step // 2 + i * step
            is_lead = bool(ws["won"]) and h.name == lead
            self.draw_standee(s, h.standee_id, cx, foot, tall, GOLD if is_lead else SEAT_COLORS[h.seat], h.name, active_glow=is_lead)
            self.draw_fitted_text(s, f"{h.trophies} Trophies", cx, foot + 44, step - 10, 17, 13, GOLD if is_lead else CREAM_TEXT, bold=is_lead, center=True)
            feats = len(h.chronicle_traits)
            self.draw_fitted_text(s, f"{h.chronicle_xp} XP, {feats} feat{'' if feats == 1 else 's'}", cx, foot + 44 + l17, step - 10, 17, 13, MUTED_TEXT, center=True)
        self.draw_fitted_text(s, "What your heroes earned is written in their Chronicle and comes with them to the next game.",
                              ov.x + 40, ov.bottom - 96 - l17, ov.w - 80, 17, 13, MUTED_TEXT)
        self.add_button((ov.x + 40, ov.bottom - 88, 330, 64), "Play Again", lambda: self._to_welcome(0))
        self.add_button((ov.x + 400, ov.bottom - 88, 330, 64), "Look at the Heroes", lambda: setattr(self, "folio_seat", 0))

    # Crystal's card frames (GEM-810), 416 by 624: where the art window and the words window are, measured on the pictures
    CARD_FRAME_WINDOWS = {
        "hand": ("ui_hand_card_frame.png", (59, 67, 298, 283), (55, 416, 306, 150), (349, 416)),
        "market": ("ui_market_card_frame.png", (48, 60, 320, 308), (48, 431, 320, 145), (367, 431)),
    }

    def _draw_card_preview(self, card: dict, kind: str, anchor, note: str = ""):
        """The card the mouse rests on, shown large in Crystal's frame beside the panel: its symbols in the
        art window (the cards have no pictures of their own yet), its name on the bar, all its words below."""
        pg, s = self.pg, self.canvas
        fname, art, words, bar = self.CARD_FRAME_WINDOWS["market" if kind == "market" else "hand"]
        fw, fh = 416, 624
        x = BOARD_RECT[0] + BOARD_RECT[2] - fw - 14
        y = max(BOARD_RECT[1] + 8, min(H - fh - 14, anchor.centery - fh // 2))
        frame = self.load_art_scaled(fname, fw, fh)
        pg.draw.rect(s, (6, 8, 12), pg.Rect(x + 6, y + 8, fw, fh), border_radius=14)
        if frame is not None:
            s.blit(frame, (x, y))
        else:
            pg.draw.rect(s, (22, 26, 36), pg.Rect(x, y, fw, fh), border_radius=14)
            pg.draw.rect(s, BRASS, pg.Rect(x, y, fw, fh), 4, border_radius=14)
        # symbols, large, in the art window
        syms = list(card.get("symbols") or ["any"])[:3]
        ar = pg.Rect(x + art[0], y + art[1], art[2], art[3])
        rad = min(58, (ar.w - 20) // (2 * len(syms)) - 6)
        step = ar.w // len(syms)
        f_sym = self.font(20, True)
        for i, sym in enumerate(syms):
            cx, cy = ar.x + step // 2 + i * step, ar.centery - 14
            col = SYMBOL_COLORS.get(sym, BRASS)
            self.disc_alpha(cx, cy + 5, rad + 4, (0, 0, 0, 120))
            pg.draw.circle(s, col, (cx, cy), rad)
            pg.draw.circle(s, tuple(min(255, c + 40) for c in col), (cx, cy - rad // 6), rad - rad // 4, max(2, rad // 10))
            pg.draw.circle(s, BRASS, (cx, cy), rad, 4)
            word = f_sym.render(sym.title(), True, CREAM_TEXT)
            s.blit(word, (cx - word.get_width() // 2, cy + rad + 8))
        if card.get("assist"):
            self.draw_fitted_text(s, "Can help an ally", ar.centerx, ar.bottom - self.line_h(17) - 6, ar.w - 16, 17, 13, GOLD, bold=True, center=True)
        # the name on the bar between the windows
        f_nm = self.font(22, True)
        rows = self._wrap_rows(f_nm, card["name"], fw - 2 * 52)[:2]
        ny = y + (bar[0] + bar[1]) // 2 - (len(rows) * f_nm.get_linesize()) // 2
        plate_w = max(f_nm.size(r)[0] for r in rows) + 28
        self.fill_alpha(pg.Rect(x + fw // 2 - plate_w // 2, ny - 3, plate_w, len(rows) * f_nm.get_linesize() + 6), (10, 12, 18, 215), radius=8)
        for row in rows:
            for dx, dy, colr in ((2, 2, (10, 10, 12)), (0, 0, GOLD)):
                ts = f_nm.render(row, True, colr)
                s.blit(ts, (x + fw // 2 - ts.get_width() // 2 + dx, ny + dy))
            ny += f_nm.get_linesize()
        # every word of the card
        wr = pg.Rect(x + words[0] + 12, y + words[1] + 8, words[2] - 24, words[3] - 16)
        note_rows = self._wrap_rows(self.font(16, True), note, wr.w)[:2] if note else []
        note_h = len(note_rows) * self.line_h(16, True)
        ty = self.draw_wrapped_text(s, card.get("text", ""), wr.x, wr.y, wr.w, 18, CREAM_TEXT, bold=True, max_lines=3)
        room = max(0, (wr.bottom - note_h - ty) // max(1, self.line_h(16)))
        if card.get("flavor") and room >= 1:
            fl_rows = self._wrap_rows(self.font(16), card["flavor"], wr.w)
            if len(fl_rows) <= room:
                ty = self.draw_wrapped_text(s, card["flavor"], wr.x, ty + 2, wr.w, 16, MUTED_TEXT, max_lines=room)
        ny2 = wr.bottom - note_h + 2
        for row in note_rows:
            s.blit(self.font(16, True).render(row, True, GOLD), (wr.x, ny2))
            ny2 += self.line_h(16, True)

    def _draw_tooltip(self):
        """A line or two about what the mouse is over, set above it (or below when there is no room),
        so it never covers the words it explains. A long note wraps; it is never shrunk under the floor."""
        pg, s = self.pg, self.canvas
        for rect, text in reversed(self.tooltips):
            if rect.collidepoint(self.mouse_canvas):
                f = self.font(17, False)
                lh = f.get_linesize()
                tw = min(1100, f.size(text)[0] + 28)
                rows = self._wrap_rows(f, text, tw - 24)
                tw = min(1100, max(f.size(r)[0] for r in rows) + 28) if rows else tw
                bh = len(rows) * lh + 16
                tx = min(W - tw - 16, max(16, self.mouse_canvas[0] - tw // 2))
                ty = rect.top - bh - 6
                if ty < 8 or (getattr(self, "_hover_card", None) and rect.bottom + 8 + bh < H - 4):
                    ty = min(H - bh - 6, rect.bottom + 8)
                box = pg.Rect(tx, ty, tw, bh)
                pg.draw.rect(s, PARCHMENT, box, border_radius=8)
                pg.draw.rect(s, INK, box, 2, border_radius=8)
                for i, row in enumerate(rows):
                    s.blit(f.render(row, True, INK), (box.x + 12, box.y + 8 + i * lh))
                break

    # ------------------------------------------------------------------ Click Handlers
    def _ending_line(self, ws) -> str:
        """One warm line under the ending's headline."""
        if ws.get("won"):
            if ws.get("mode") == "coop":
                return "The whole company wins together."
            return f"{ws['winner_name']} wins the day."
        return self.game.words["loss_line"] if self.game else "The twelfth bell has the last word, this time."

    def _point_needle_at(self, wedge_index: int, turns: int = 0):
        """Turn the needle so it comes to rest on the middle of the wedge that was spun."""
        rest = (int(wedge_index) % 8) * 45.0 + 22.5
        if turns <= 0:
            self.spinner_angle = self.spinner_target_angle = rest
            return
        whole = math.floor(self.spinner_target_angle / 360.0) + turns
        self.spinner_target_angle = whole * 360.0 + rest

    def _click_spin(self):
        if not self.game:
            return
        w = self.game.spin_wheel()
        self._point_needle_at(w["index"], turns=2)
        eff = int(w.get("effective_steps", w["steps"]))
        steps_txt = f" ({eff} step{'' if eff == 1 else 's'}{w.get('steps_note', '')})" if w.get("steps_note") else ""
        self.status_banner = f"The dial shows {w['label']}{steps_txt}. Now click any gold space."

    def _click_stand_ground(self):
        if not self.game:
            return
        try:
            ae = self.game.stand_ground()
        except ValueError as exc:
            self.status_banner = str(exc)
            return
        self.pitch_mode = None
        self.assist_seat = self.game.turn_seat
        self.status_banner = f"You stand your ground: {ae['name'] if ae else 'the way is open'}."

    def _click_reverse_step(self):
        if not self.game:
            return
        try:
            self.game.unlock_reverse_step()
            self.status_banner = "Reverse Step paid (1 Coin): the spaces behind you now glow gold."
        except ValueError as exc:
            self.status_banner = str(exc)

    def _click_destination(self, ring_name: str, space_index: int):
        if not self.game:
            return
        h = self.game.current_hero
        r0, s0 = h.ring, h.space
        ae = self.game.move_to_space(ring_name, space_index)
        self.start_glide(h.seat, r0, s0, h.ring, h.space)
        self.assist_seat = h.seat
        self.d20_tumble = None
        if ae:
            self.status_banner = f"{ae['name']}. Play matching cards, or pitch a card to help the d20."

    def _click_play_card(self, seat: int, hand_idx: int):
        if not self.game:
            return
        actor = self.game.heroes[seat]
        use_pyre = actor.subclass_id == "pyre_weaver"
        self.game.play_track_card(seat, hand_idx, pyre_double=use_pyre)
        if self.game.phase == "market":
            self.status_banner = "Done here. Buy from the Market or click End Turn."

    def _click_boost(self, seat: int, hand_idx: int | None, mode: str):
        if not self.game or hand_idx is None:
            return
        self.game.boost_d20_with_card(seat, hand_idx, mode=mode)
        self.pitch_mode = None
        self.status_banner = "Card pitched. Now roll the d20."

    def _click_roll_d20(self):
        if not self.game:
            return
        if self.own_dice and self.game.current_hero.human:
            self.dice_pad = {"picked": None, "typed": ""}
            self.status_banner = "Roll your own d20, then click the number it shows or type it."
            return
        res = self.game.roll_d20_gambit()
        self.start_d20_tumble(res)
        self.status_banner = f"The d20 shows {res['raw']} ({res['total']} against DC {res['dc']}): {'cleared' if res['ok'] else 'a setback'}."

    def _pick_own_die(self, value):
        if self.dice_pad is None:
            return
        v = th.validate_own_dice_roll(value)
        self.dice_pad["picked"] = v
        self.dice_pad["typed"] = str(v) if v else ""

    def _type_own_die(self, ch: str):
        """Keys while the own-dice pad is open: digits, Backspace."""
        if self.dice_pad is None:
            return
        typed = self.dice_pad.get("typed", "")
        if ch == "\b":
            typed = typed[:-1]
        elif ch.isdigit() and len(typed) < 2:
            typed = (typed + ch).lstrip("0")
        self.dice_pad["typed"] = typed
        self.dice_pad["picked"] = th.validate_own_dice_roll(typed)

    def _submit_own_die(self):
        if not self.game or self.dice_pad is None:
            return
        v = th.validate_own_dice_roll(self.dice_pad.get("picked"))
        if v is None:
            self.status_banner = "A d20 shows a number from 1 to 20."
            return
        self.dice_pad = None
        if self.game.phase != "encounter" or not self.game.active_encounter:
            return
        res = self.game.roll_d20_gambit(forced_rolls=(v, v))
        self.start_d20_tumble(res)
        self.status_banner = f"You rolled {res['raw']} ({res['total']} against DC {res['dc']}): {'cleared' if res['ok'] else 'a setback'}."

    def _gate_pay_label(self, ae, hero) -> str:
        """Say on the button what the click will cost right now."""
        g = self.game
        if ae.get("target_ring") == "middle":
            toll = 0 if getattr(hero, "free_tolls", False) else int(ae.get("toll_coin") or 2)
            if hero.coin >= toll:
                return "Open the Gate: free passage" if toll == 0 else f"Open the Gate: pay {toll} Coin"
            if hero.trophies >= int(ae.get("min_trophy") or 2):
                return "Open the Gate: show your Trophies"
            return f"Open the Gate: needs {toll} Coin or 2 Trophies"
        if getattr(g, "heart_gate_open", False):
            return "Walk Through: the Keyholes stand open"
        need = int(getattr(g, "gate_tokens", 3))
        if hero.bell_tokens >= need:
            return f"Open the Keyholes: {need} Bell Tokens"
        missing = need - hero.bell_tokens
        return f"Force the Keyholes: lose {missing} HP"

    def _click_gate_pay(self):
        if not self.game:
            return
        try:
            self.game.pay_gate_or_patron()
            self.status_banner = "The gate is open."
        except ValueError as exc:
            self.status_banner = str(exc)

    def _click_buy_market(self, row_idx: int):
        if not self.game:
            return
        bought = self.game.buy_market_card(row_idx)
        self.status_banner = f"Bought {bought['name']}. Click End Turn when ready."

    def _click_oathkeeper(self, ward_seat: int):
        if not self.game:
            return
        w = self.game.heroes[ward_seat]
        tgt = next((a for a in self.game.heroes if a.ring == w.ring and a.hp < a.max_hp), None)
        if tgt:
            self.game.use_oathkeeper_heal(ward_seat, tgt.seat)
            self.status_banner = f"{w.name} healed 1 HP on {tgt.name}."

    def _click_end_turn(self):
        if not self.game:
            return
        self.game.end_turn()
        self.keep_place()
        nxt = self.game.current_hero
        self.assist_seat = nxt.seat
        self.d20_tumble = None
        self.status_banner = f"{nxt.name}'s turn. " + ("Click Spin Brass Dial." if nxt.human else f"Click Play {nxt.name}'s Turn.")

    def _click_ai_turn(self):
        if not self.game:
            return
        mv = self.game.play_ai_turn()
        self.start_glide(mv["seat"], mv["from"][0], mv["from"][1], mv["to"][0], mv["to"][1])
        spun = getattr(self.game, "last_spin", None)
        if spun:
            self._point_needle_at(spun["index"], turns=1)
        nxt = self.game.current_hero
        self.assist_seat = nxt.seat
        self.d20_tumble = None
        if self.game.finished:
            self.status_banner = "The game is over."
        else:
            self.status_banner = f"{mv['name']} has played. Next: {nxt.name}."

    # ------------------------------------------------------------------ Render & Event Loop
    def draw(self):
        self.buttons = []
        self.tooltips = []
        self.text_faults = []
        self._hover_card = None
        self.card_notes: list[tuple[object, str]] = []    # what each card on the table says (shown large on hover; read by tests and the driver)
        if self.screen_name == "welcome":
            self.draw_welcome()
        elif self.screen_name == "chargen":
            self.draw_chargen()
        else:
            self.draw_table()
            if self._hover_card is not None and self.folio_seat is None and self.dice_pad is None:
                self._draw_card_preview(*self._hover_card)
        self._draw_tooltip()
        self.present()

    def present(self):
        ww, wh = self.win.get_size()
        k = min(ww / float(W), wh / float(H))
        sw, sh = max(1, int(W * k)), max(1, int(H * k))
        ox, oy = (ww - sw) // 2, (wh - sh) // 2
        self.scale_box = (ox, oy, k)
        if (sw, sh) == (W, H) and (ox, oy) == (0, 0):
            self.win.blit(self.canvas, (0, 0))
        else:
            self.win.fill((10, 12, 16))
            self.win.blit(self.pg.transform.smoothscale(self.canvas, (sw, sh)), (ox, oy))

    def handle_event(self, ev) -> bool:
        pg = self.pg
        if ev.type == getattr(pg, "QUIT", 256):
            return False
        if ev.type == getattr(pg, "MOUSEMOTION", 1024):
            self.mouse_canvas = self.window_to_canvas(ev.pos)
            return True
        if ev.type == getattr(pg, "MOUSEBUTTONDOWN", 1025) and getattr(ev, "button", 1) == 1:
            self.mouse_canvas = self.window_to_canvas(ev.pos)
            for b in reversed(self.buttons):
                if b["rect"].collidepoint(self.mouse_canvas):
                    b["cb"]()
                    break
            return True
        if ev.type == getattr(pg, "MOUSEWHEEL", 1027):
            if self.screen_name == "table" and self.game and pg.Rect(*BOARD_RECT).collidepoint(self.mouse_canvas) \
                    and self.game.phase != "encounter" and self.folio_seat is None:
                self.set_zoom(self.zoom_step + (1 if getattr(ev, "y", 0) > 0 else -1))
            return True
        if ev.type == getattr(pg, "KEYDOWN", 768):
            if self.dice_pad is not None and self.screen_name == "table":
                if ev.key in (getattr(pg, "K_RETURN", 13), getattr(pg, "K_KP_ENTER", 1073741912)):
                    self._submit_own_die()
                elif ev.key == getattr(pg, "K_BACKSPACE", 8):
                    self._type_own_die("\b")
                elif ev.key == getattr(pg, "K_ESCAPE", 27):
                    self.dice_pad = None
                else:
                    ch = getattr(ev, "unicode", "") or ""
                    if len(ch) == 1 and ch.isdigit():
                        self._type_own_die(ch)
                return True
            if self.screen_name == "chargen" and getattr(self, "chargen_step", "") == "name":
                if ev.key == getattr(pg, "K_BACKSPACE", 8):
                    self._type_hero_name("\b")
                    return True
                ch = getattr(ev, "unicode", "") or ""
                if len(ch) == 1 and (ch.isalpha() or ch in " -'"):
                    self._type_hero_name(ch)
                    return True
            if ev.key == getattr(pg, "K_F5", 286):
                self.quick_save()
            elif ev.key == getattr(pg, "K_F9", 290):
                self.quick_load()
            elif ev.key == getattr(pg, "K_F11", 292):
                self.toggle_full_screen()
            elif ev.key == getattr(pg, "K_ESCAPE", 27):
                if self.folio_seat is not None:
                    self.folio_seat = None
                elif self.screen_name != "welcome":
                    self._to_welcome(0 if self.screen_name == "table" else 3)
                else:
                    return False
        return True


def bring_old_saves(base_dir: str) -> str:
    """First run only: if this folder has no save yet and an older copy of the game sits beside it
    (it was called SsgmsBoardgame until 0.1.4), copy that save and chronicle in. Nothing is moved
    or deleted. Returns a line to show, or an empty string."""
    try:
        import shutil
        saves = os.path.join(base_dir, "saves")
        if os.path.isfile(os.path.join(saves, "quicksave_v1.json")) or os.path.isfile(os.path.join(saves, "chronicle_v1.json")):
            return ""
        parent = os.path.dirname(os.path.abspath(base_dir))
        found = []
        for name in sorted(os.listdir(parent)):
            cand = os.path.join(parent, name, "saves")
            if name.lower().startswith("ssgmsboardgame") and os.path.isdir(cand) and os.path.abspath(cand) != os.path.abspath(saves):
                stamps = [os.path.getmtime(os.path.join(cand, fn)) for fn in ("quicksave_v1.json", "chronicle_v1.json")
                          if os.path.isfile(os.path.join(cand, fn))]
                if stamps:
                    found.append((max(stamps), name, cand))
        if not found:
            return ""
        _stamp, name, cand = max(found)
        os.makedirs(saves, exist_ok=True)
        for fn in ("quicksave_v1.json", "chronicle_v1.json"):
            src = os.path.join(cand, fn)
            if os.path.isfile(src):
                shutil.copyfile(src, os.path.join(saves, fn))
        return f"Your save from the folder {name} was copied in. The old one is untouched."
    except Exception:
        return ""


def name_this_app_to_windows() -> None:
    """Windows groups a window under python.exe's icon unless the program names itself (Bosun's find 12)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SimulacrumStudios.TwelveBells")
    except Exception:
        pass


def main() -> int:
    enable_windows_dpi_awareness()
    name_this_app_to_windows()
    import pygame
    pygame.init()
    pygame.display.set_caption(f"{GAME_TITLE} ({VERSION_LABEL})")
    try:
        icon_path = os.path.join(BASE_DIR, "art", "ui", "icon_twelve_bells.png")
        if os.path.isfile(icon_path):
            pygame.display.set_icon(pygame.image.load(icon_path))
    except Exception:
        pass
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    brought = bring_old_saves(BASE_DIR)
    view = SsgmsBoardView(screen, pygame, show_boot_splash=True)
    if brought:
        view.status_banner = brought
    clock = pygame.time.Clock()
    running = True
    while running:
        for ev in pygame.event.get():
            if not view.handle_event(ev):
                if view.screen_name == "table":
                    view.keep_place()          # the window's X: your place is kept
                running = False
                break
        view.draw()
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
