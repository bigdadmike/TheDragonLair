"""table2_home.py - Arena-style Home Page, Deck Shelf, and Card Collection (P1_GEM-736 Step 5).

Standalone, drop-in view module for view/table2.py matching Doc's approved mockup
(RADFALL_home_DOC_v1.jpg). Reads real card, deck, faction, story, and wall data
from RadfallCards_v0.4.35 without touching radfall/engine.py.

Design rules:
- Logical 1920x1080 canvas scaled smoothly to 1280x720, 150% DPI, and any window size.
- Dark text on light surfaces (gold CTA buttons, parchment card boxes, active pills).
- Own IP only (Sites, Survivors, Citadel, Stockpile, Rads, Life, Caps, Rigs, Gear).
- Zero exclamation marks in UI copy.

Usage:
    python view/table2_home.py                 interactive preview window
    python view/table2_home.py --shots DIR     render home, decks, cards PNGs at 1920x1080 and 1280x720
"""
from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
VIEW_DIR = os.path.dirname(os.path.abspath(__file__))
if VIEW_DIR not in sys.path:
    sys.path.insert(0, VIEW_DIR)

if os.name == "nt":
    try:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

import pygame

import dress as D
import pictures as P
import table2_fx as FX
from radfall import cards as C, story as T, wall as WALL

BASE_W, BASE_H = 1920, 1080

# Palette - high contrast, dark ink on light surfaces, cream ink on dark surfaces.
COL_BG = (16, 15, 14)
COL_PANEL = (22, 20, 18, 224)
COL_PANEL_SOLID = (24, 22, 20)
COL_PANEL_BORDER = (118, 104, 84)
COL_CREAM = (240, 234, 220)
COL_MUTED = (176, 168, 152)
COL_GOLD = (240, 190, 82)
COL_GOLD_TOP = (246, 198, 98)
COL_GOLD_BOT = (212, 134, 42)
COL_GOLD_EDGE = (255, 226, 150)
COL_TEAL = (126, 206, 214)
COL_PARCHMENT = (228, 216, 190)
COL_PARCHMENT_ALT = (214, 200, 172)
COL_SOOT = (30, 23, 17)
COL_SOOT_SOFT = (74, 58, 42)
COL_DARK_TRACK = (56, 50, 44)
COL_LIT = (150, 220, 90)
COL_WARN = (255, 176, 140)
COL_RULE = (210, 196, 172, 48)

TABS = [
    ("home", "Home"),
    ("decks", "Decks"),
    ("cards", "Cards"),
    ("story", "The story"),
    ("wall", "The wall"),
]

DIFFICULTIES = [
    ("story", "Story-heavy", "35 Life, one free mulligan, and a rival that takes it easy."),
    ("thick", "In the thick of it", "30 Life. The rival plans its fights."),
    ("master", "Master", "25 Life, and a rival that saves up to cancel your cards."),
]

PLAYS_BLURB = {
    "Weirborn": "Grow, heal, purge Rads, and stand behind walls.",
    "Raiders": "Hit fast, ride Rigs, and take what you can.",
    "The Sealed": "Hold the gate and charge a toll at every checkpoint.",
    "Collectors": "Lend, collect Debt, and recycle Gear twice.",
    "The Changed": "Build Rads on the rival until ten puts them out.",
    "The Lens": "Save Shards, read ahead, and cast big answers.",
    "The Rusted": "Jam Gear, Rigs, and Outposts with Rust counters.",
    "The Choir": "Play a Refrain once and hear it repeat next turn.",
}

# Order matching Doc's approved home mockup (4 featured decks on Home shelf).
FEATURED_DECK_ORDER = ["glass", "rust", "hollow", "road"]
ALL_DECK_ORDER = ["glass", "rust", "hollow", "road", "spire", "ring", "glow", "choir"]

CARD_KINDS = ["All", "Survivor", "Legend", "Site", "Tactic", "Gear", "Rig", "Outpost", "Icon"]


# ---------------------------------------------------------------------------
# Font & Drawing Helpers
# ---------------------------------------------------------------------------

def _find_font_path(bold: bool = False) -> Optional[str]:
    candidates = []
    if bold:
        candidates.extend([
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
            os.path.join(ROOT, "fonts", "OpenSans-Regular.ttf"),
        ])
    else:
        candidates.extend([
            os.path.join(ROOT, "fonts", "OpenSans-Regular.ttf"),
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ])
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


class FontRack:
    """Lazy-cached font loader using OpenSans / DejaVu with clean fallback."""

    def __init__(self) -> None:
        self._reg_path = _find_font_path(bold=False)
        self._bold_path = _find_font_path(bold=True)
        self._cache: Dict[Tuple[int, bool], pygame.font.Font] = {}

    def get(self, size: int, bold: bool = False) -> pygame.font.Font:
        key = (size, bold)
        if key not in self._cache:
            path = self._bold_path if bold else self._reg_path
            try:
                # pygame's own letters are a third smaller at the same number. Windows has none of the files above, so every word on the home was tiny there
                f = pygame.font.Font(path, size if path else round(size * 1.35))
                if bold and path == self._reg_path:
                    f.set_bold(True)
            except Exception:
                f = pygame.font.Font(None, round(size * 1.35))
                if bold:
                    f.set_bold(True)
            self._cache[key] = f
        return self._cache[key]


def wrap_lines(text: str, font: pygame.font.Font, max_w: int, max_lines: Optional[int] = None) -> List[str]:
    """Word-wrap text cleanly without breaking words unless needed."""
    lines: List[str] = []
    for raw_para in (text or "").splitlines():
        words = raw_para.split()
        if not words:
            if lines:
                lines.append("")
            continue
        cur = words[0]
        for w in words[1:]:
            trial = cur + " " + w
            if font.size(trial)[0] <= max_w:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    if max_lines is not None and len(lines) > max_lines:
        trimmed = lines[:max_lines]
        last = trimmed[-1]
        while last and font.size(last + "...")[0] > max_w:
            last = last[:-1].rstrip()
        trimmed[-1] = (last + "...") if last else "..."
        return trimmed
    return lines


def draw_panel(
    surf: pygame.Surface,
    rect: pygame.Rect,
    fill_rgba: Tuple[int, int, int, int] = COL_PANEL,
    border_col: Tuple[int, int, int] = COL_PANEL_BORDER,
    border_w: int = 2,
    radius: int = 14,
) -> None:
    box = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(box, fill_rgba, (0, 0, rect.w, rect.h), border_radius=radius)
    if border_w > 0:
        pygame.draw.rect(box, border_col + (210,), (0, 0, rect.w, rect.h), width=border_w, border_radius=radius)
    surf.blit(box, rect.topleft)


def draw_gold_button(
    surf: pygame.Surface,
    rect: pygame.Rect,
    title: str,
    subtitle: str,
    fonts: FontRack,
    hovered: bool = False,
    radius: int = 12,
    title_size: int = 52,
) -> None:
    """Warm amber/gold gradient button with dark soot text (dark text on light surface)."""
    btn = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    top = tuple(min(255, c + (14 if hovered else 0)) for c in COL_GOLD_TOP)
    bot = tuple(min(255, c + (14 if hovered else 0)) for c in COL_GOLD_BOT)
    grad = pygame.Surface((1, rect.h))
    for y in range(rect.h):
        q = y / max(1, rect.h - 1)
        col = tuple(int(top[i] + (bot[i] - top[i]) * q) for i in range(3))
        grad.set_at((0, y), col)
    grad = pygame.transform.scale(grad, (rect.w, rect.h)).convert_alpha()
    mask = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, rect.w, rect.h), border_radius=radius)
    grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    btn.blit(grad, (0, 0))
    pygame.draw.rect(btn, COL_GOLD_EDGE, (0, 0, rect.w, rect.h), width=2, border_radius=radius)
    surf.blit(btn, rect.topleft)

    ft = fonts.get(title_size, bold=True)
    ts = ft.render(title, True, COL_SOOT)
    if subtitle:
        fs = fonts.get(19, bold=False)
        ss = fs.render(subtitle, True, COL_SOOT)
        total_h = ts.get_height() + 4 + ss.get_height()
        ty = rect.y + (rect.h - total_h) // 2 - 2
        surf.blit(ts, (rect.centerx - ts.get_width() // 2, ty))
        surf.blit(ss, (rect.centerx - ss.get_width() // 2, ty + ts.get_height() + 4))
    else:
        surf.blit(ts, (rect.centerx - ts.get_width() // 2, rect.centery - ts.get_height() // 2))


def draw_dashed_rect(
    surf: pygame.Surface,
    rect: pygame.Rect,
    color: Tuple[int, int, int],
    dash: int = 12,
    gap: int = 8,
    width: int = 2,
) -> None:
    x0, y0, x1, y1 = rect.left, rect.top, rect.right, rect.bottom
    for x in range(x0 + 10, x1 - 10, dash + gap):
        pygame.draw.line(surf, color, (x, y0), (min(x + dash, x1 - 10), y0), width)
        pygame.draw.line(surf, color, (x, y1), (min(x + dash, x1 - 10), y1), width)
    for y in range(y0 + 10, y1 - 10, dash + gap):
        pygame.draw.line(surf, color, (x0, y), (x0, min(y + dash, y1 - 10)), width)
        pygame.draw.line(surf, color, (x1, y), (x1, min(y + dash, y1 - 10)), width)


def round_clip(im: pygame.Surface, radius: int) -> pygame.Surface:
    w, h = im.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.blit(im, (0, 0))
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=radius)
    out.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return out


def bottom_scrim(w: int, h: int, start_ratio: float = 0.45, max_alpha: int = 235) -> pygame.Surface:
    s = pygame.Surface((1, h), pygame.SRCALPHA)
    y_start = int(h * start_ratio)
    for y in range(y_start, h):
        q = (y - y_start) / max(1, h - y_start - 1)
        a = int(max_alpha * (q ** 1.35))
        s.set_at((0, y), (12, 11, 10, a))
    return pygame.transform.scale(s, (w, h))


def format_cost(card: Dict[str, Any]) -> str:
    cost = card.get("cost") or {}
    if card.get("vault"):
        k = cost.get("keys", 1)
        return f"{k} Key" if k == 1 else f"{k} Keys"
    if card.get("kind") == "Site":
        return "Site"
    gen = cost.get("generic", 0)
    pips = cost.get("pips") or {}
    parts: List[str] = []
    if gen:
        parts.append(str(gen))
    if cost.get("x"):
        parts.append("X")
    for fac_name, count in pips.items():
        if count:
            parts.append(f"{count} {fac_name[:1]}" if len(pips) > 1 else str(count))
    mv = card.get("mv", card.get("cost_total", 0))
    return str(mv)


# ---------------------------------------------------------------------------
# HomeScreen Controller
# ---------------------------------------------------------------------------

class HomeScreen:
    """Arena-style Home, Deck Shelf, Card Collection, Story, and Wall screen.

    Draws onto an internal 1920x1080 surface and scales smoothly to any window size.
    """

    def __init__(
        self,
        cards: Optional[Dict[str, Dict[str, Any]]] = None,
        factions: Optional[Dict[str, Dict[str, Any]]] = None,
        decks: Optional[Dict[str, Dict[str, Any]]] = None,
        pairs: Optional[Dict[str, Dict[str, Any]]] = None,
        story_data: Optional[Dict[str, Any]] = None,
        wall_data: Optional[Dict[str, Any]] = None,
        table_cfg: Optional[Dict[str, Any]] = None,
        fx: Optional[FX.TableFX] = None,
    ) -> None:
        self.cards = cards if cards is not None else C.load_cards()
        self.factions = factions if factions is not None else C.derive_factions(self.cards)
        self.decks = decks if decks is not None else C.load_decks(self.cards, self.factions)
        self.pairs = pairs if pairs is not None else C.load_pairs(self.cards)
        self.story = story_data if story_data is not None else T.load()
        self.wall = wall_data if wall_data is not None else WALL.load()
        if table_cfg is None:
            tp = os.path.join(C.DATA, "table.json")
            self.table_cfg = json.load(open(tp, encoding="utf-8")) if os.path.exists(tp) else {}
        else:
            self.table_cfg = table_cfg
        self.table_cfg["faction_colour_names"] = {f: v.get("colour") for f, v in self.factions.items()}

        self.fx = fx
        # Nothing here is made up: what the page says of your story, your game and your wall comes in through sync()
        self.waiting, self.told, self.note, self.trouble, self.fresh = None, None, "", [], []
        self.marks: List[Dict[str, Any]] = []
        self.dice, self.two, self.rival_key = "game", False, None
        self.picked = False                                  # you chose a deck here yourself
        self.ask: Optional[Dict[str, Any]] = None            # a question over the page
        self.lit: Optional[Tuple[str, str]] = None           # the keyboard's place
        self.deck_view, self.deck_page = "one", 0

        self.fonts = FontRack()
        self.canvas = pygame.Surface((BASE_W, BASE_H))
        self.active_tab = "home"
        self.selected_deck_key = "glass" if "glass" in self.decks else next(iter(self.decks))
        self.last_played_deck_key = None
        self.difficulty_idx = 1  # "In the thick of it"
        self.show_diff_menu = False

        # Card collection state
        self.filter_faction = "All"
        self.filter_kind = "All"
        self.cards_page = 0
        self.cards_per_page = 12
        self._filtered_cards: List[Dict[str, Any]] = []
        self.selected_card_id: Optional[str] = None
        self._rebuild_card_filter()

        # Cached surfaces
        self._bg_cache: Dict[str, pygame.Surface] = {}
        self._portrait_cache: Dict[Tuple[str, int, int, int], pygame.Surface] = {}
        self._scrim_cache: Dict[Tuple[int, int], pygame.Surface] = {}
        self._hitboxes: List[Tuple[pygame.Rect, str, Any]] = []
        self._hover_pos: Tuple[int, int] = (-1, -1)

        self.sync()
        if self.fx is not None:
            self.fx.play_music("title")

    # -- Faction helpers --

    def _faction_colour(self, fac_name: str) -> Tuple[int, int, int]:
        if fac_name in self.table_cfg.get("colours", {}):
            return tuple(self.table_cfg["colours"][fac_name])
        cname = self.table_cfg.get("faction_colour_names", {}).get(fac_name)
        if cname in self.table_cfg.get("colour_names", {}):
            return tuple(self.table_cfg["colour_names"][cname])
        return (138, 128, 112)

    def _card_cols_and_fids(self, card: Dict[str, Any]) -> Tuple[List[Tuple[int, int, int]], List[str]]:
        facs = card.get("factions") or []
        cols = [self._faction_colour(f) for f in facs] or [(136, 126, 110)]
        fids = [self.factions[f]["group"] for f in facs if f in self.factions] or [card.get("group", "none")]
        return cols, fids

    def _deck_chief_card(self, deck_key: str) -> Dict[str, Any]:
        deck = self.deck(deck_key)
        cid = deck.get("citadel", {}).get("chief")
        if cid and cid in self.cards:
            return self.cards[cid]
        return {"id": deck_key, "name": deck.get("faction", deck_key), "factions": [deck.get("faction", "")], "group": deck_key, "kind": "Legend"}

    def _deck_portrait(self, deck_key: str, w: int, h: int, radius: int = 14) -> pygame.Surface:
        key = (deck_key, w, h, radius)
        if key not in self._portrait_cache:
            card = self._deck_chief_card(deck_key)
            cols, fids = self._card_cols_and_fids(card)
            im = P.cut(card, cols, fids, w, h)
            clipped = round_clip(im, radius)
            scrim = self._scrim_cache.get((w, h))
            if scrim is None:
                scrim = bottom_scrim(w, h, start_ratio=0.48, max_alpha=230)
                self._scrim_cache[(w, h)] = scrim
            clipped.blit(scrim, (0, 0))
            self._portrait_cache[key] = clipped
        return self._portrait_cache[key]

    def _backdrop(self, vista_name: str, dim_cap: int = 165) -> pygame.Surface:
        key = f"{vista_name}_{dim_cap}"
        if key not in self._bg_cache:
            im = D.load(vista_name + ".jpg")
            if im is not None:
                iw, ih = im.get_size()
                scale = max(BASE_W / iw, BASE_H / ih)
                nw, nh = max(BASE_W, round(iw * scale)), max(BASE_H, round(ih * scale))
                scaled = pygame.transform.smoothscale(im, (nw, nh))
                bg = pygame.Surface((BASE_W, BASE_H))
                bg.blit(scaled, ((BASE_W - nw) // 2, (BASE_H - nh) // 2))
                if dim_cap < 250:
                    bg = D.lum_cap(bg, dim_cap)
            else:
                bg = pygame.Surface((BASE_W, BASE_H))
                bg.fill((28, 25, 22))

            # Subtle atmospheric vignette at top, left, and bottom for clean typography.
            top_v = pygame.Surface((1, 200), pygame.SRCALPHA)
            for y in range(200):
                a = int(220 * ((1.0 - y / 199) ** 1.4))
                top_v.set_at((0, y), (10, 9, 8, a))
            bg.blit(pygame.transform.scale(top_v, (BASE_W, 200)), (0, 0))

            bot_v = bottom_scrim(BASE_W, 440, start_ratio=0.0, max_alpha=230)
            bg.blit(bot_v, (0, BASE_H - 440))

            left_v = pygame.Surface((780, 1), pygame.SRCALPHA)
            for x in range(780):
                a = int(150 * ((1.0 - x / 779) ** 1.7))
                left_v.set_at((x, 0), (10, 9, 8, a))
            bg.blit(pygame.transform.scale(left_v, (780, BASE_H)), (0, 0))

            self._bg_cache[key] = bg
        return self._bg_cache[key]

    def _rebuild_card_filter(self) -> None:
        all_list = [c for c in self.cards.values() if c.get("id") != "token"]
        filtered: List[Dict[str, Any]] = []
        for c in all_list:
            facs = c.get("factions") or []
            if self.filter_faction == "Neutral":
                if facs:
                    continue
            elif self.filter_faction != "All":
                if self.filter_faction not in facs:
                    continue
            if self.filter_kind != "All" and c.get("kind") != self.filter_kind:
                continue
            filtered.append(c)
        # Sort painted cards first within faction/mv so the collection looks rich right away.
        filtered.sort(key=lambda c: (0 if P.painted(c) else 1, c.get("group", "z"), c.get("mv", 0), c.get("name", "")))
        self._filtered_cards = filtered
        self.cards_page = 0
        if filtered:
            if not any(c["id"] == self.selected_card_id for c in filtered):
                self.selected_card_id = filtered[0]["id"]
        else:
            self.selected_card_id = None

    def _deck_curve(self, deck_key: str) -> List[int]:
        counts = [0] * 7  # 0, 1, 2, 3, 4, 5, 6+
        deck = self.deck(deck_key)
        for cid in deck.get("main", []):
            card = self.cards.get(cid)
            if not card or card.get("kind") == "Site":
                continue
            mv = max(0, min(6, int(card.get("mv", card.get("cost_total", 0)))))
            counts[mv] += 1
        return counts

    # -- Public Loop & Input API --

    def set_tab(self, tab_id: str) -> None:
        if tab_id == self.active_tab:
            return
        self.active_tab = tab_id
        self.show_diff_menu = False
        if self.fx is not None:
            self.fx.play("page")
            self.fx.play_music("title" if tab_id == "home" else "camp")

    def update(self, dt: float) -> None:
        if self.fx is not None:
            self.fx.update(dt)

    def window_to_logical(self, win_pos: Tuple[int, int], win_size: Tuple[int, int]) -> Tuple[int, int]:
        ww, wh = max(1, win_size[0]), max(1, win_size[1])
        scale = min(ww / BASE_W, wh / BASE_H)
        dw, dh = BASE_W * scale, BASE_H * scale
        ox, oy = (ww - dw) * 0.5, (wh - dh) * 0.5
        lx = int(round((win_pos[0] - ox) / max(1e-6, scale)))
        ly = int(round((win_pos[1] - oy) / max(1e-6, scale)))
        return (lx, ly)

    def handle_event(self, event: pygame.event.Event, win_size: Tuple[int, int] = (BASE_W, BASE_H)) -> Optional[Dict[str, Any]]:
        if event.type == pygame.MOUSEMOTION:
            self._hover_pos = self.window_to_logical(event.pos, win_size)
            if getattr(event, "rel", (0, 0)) != (0, 0):
                self.lit = None
            return None
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.show_diff_menu, self.ask, self.lit = False, None, None
                return None
            if event.key == pygame.K_F1:
                return {"action": "help"}
            if self.active_tab == "cards" and self.lit is None and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                return self._activate("page_next" if event.key == pygame.K_RIGHT else "page_prev", None)
            return self._key(event.key, bool(getattr(event, "mod", 0) & pygame.KMOD_SHIFT))[1]
        if event.type == pygame.MOUSEWHEEL and self.active_tab == "cards":
            return self._activate("page_next" if event.y < 0 else "page_prev", None)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.window_to_logical(event.pos, win_size)
            self._hover_pos, self.lit = pos, None
            for rect, kind, payload in reversed(self._hitboxes):
                if rect.collidepoint(pos):
                    if self.show_diff_menu and not kind.startswith("pick_") and kind not in ("noop", "toggle_diff", "classic"):
                        self.show_diff_menu = False
                    return self._activate(kind, payload)
            self.show_diff_menu = False
        return None

    def _activate(self, kind: str, payload: Any) -> Optional[Dict[str, Any]]:
        if kind == "noop":
            return None
        if kind == "answer":                                 # a button of the question that lies over the page
            self.ask, self.lit = None, None
            self._click("bell" if payload else "click")
            return payload
        if kind == "tab":
            self.lit = None
            self.set_tab(payload)
            return None
        if kind == "play":
            self.show_diff_menu = False
            if self.waiting is not None:                     # one press used to deal over the game you had left, and over its copy
                return self._ask_first(self.act_play())
            self._click("bell")
            return self.act_play()
        if kind == "resume":
            self._click("bell")
            return {"action": "resume"}
        if kind == "story_go":
            self._click("bell")
            return {"action": "story_go"} if self.told is not None else self.act_story()
        if kind == "story_new":
            if self.story_open():
                self.ask = {"title": "Begin the story again?", "lines": [self.told.short(), "Beginning again replaces the story you left."],
                            "buttons": [("Go on with the story", {"action": "story_go"}), ("Begin again", self.act_story()), ("Not now", None)]}
                self._click()
                return None
            self._click("bell")
            return self.act_story()
        if kind == "first" and self.waiting is not None:
            return self._ask_first({"action": "first"})
        if kind in ("first", "help", "classic"):
            self._click()
            return {"action": kind}
        if kind == "builder":
            self._click()
            return {"action": "builder", "deck_key": payload or self.selected_deck_key}
        if kind == "select_deck":
            self.selected_deck_key, self.picked = payload, True
        elif kind == "toggle_diff":
            self.show_diff_menu = not self.show_diff_menu
        elif kind == "pick_diff":
            self.difficulty_idx = int(payload)
        elif kind == "pick_dice":
            self.dice = payload
        elif kind == "pick_two":
            self.two = bool(payload)
        elif kind == "pick_rival":                           # None is a surprise; the arrows go through all of them
            keys = [None] + self.deck_list("one") + self.deck_list("two") + self.deck_list("mine")
            self.rival_key = keys[(keys.index(self.rival_key) + payload) % len(keys)] if self.rival_key in keys else None
        elif kind == "set_rival":
            self.rival_key = payload
            self.note = ""
        elif kind == "deck_view":
            self.deck_view, self.deck_page = payload, 0
        elif kind == "deck_page":
            self.deck_page += payload
        elif kind == "browse_faction":
            self.filter_faction, self.filter_kind = payload, "All"
            self._rebuild_card_filter()
            self.set_tab("cards")
            return None
        elif kind == "filter_faction":
            self.filter_faction = payload
            self._rebuild_card_filter()
        elif kind == "filter_kind":
            self.filter_kind = payload
            self._rebuild_card_filter()
        elif kind in ("page_prev", "page_next"):
            total = max(1, math.ceil(len(self._filtered_cards) / self.cards_per_page))
            self.cards_page = max(0, min(total - 1, self.cards_page + (1 if kind == "page_next" else -1)))
            self._click("page")
            return None
        elif kind == "select_card":
            self.selected_card_id = payload
        else:
            return None
        self._click()
        return None

    # -- Drawing --

    def draw(self, target: Optional[pygame.Surface] = None) -> pygame.Surface:
        """Render the current tab at 1920x1080 onto self.canvas (and optionally blit to target)."""
        self._hitboxes = []
        surf = self.canvas
        {"home": self._draw_home, "decks": self._draw_decks, "cards": self._draw_cards, "story": self._draw_story, "wall": self._draw_wall}[self.active_tab](surf)
        self._draw_topbar(surf)
        if self.show_diff_menu:
            self._draw_ways(surf)
        if self.ask is not None:
            self._draw_ask(surf)
        if self.lit is not None:
            r = next((r for r, k, p in reversed(self._hitboxes) if (k, repr(p)) == self.lit), None)
            if r is not None:
                pygame.draw.rect(surf, COL_LIT, r.inflate(10, 10), 4, border_radius=14)
        if target is not None:
            self.render_to_window(target)
        return surf

    def render_to_window(self, window: pygame.Surface) -> None:
        """Scale the 1920x1080 logical canvas smoothly to any window resolution (e.g. 1280x720, 150% DPI)."""
        ww, wh = window.get_size()
        if (ww, wh) == (BASE_W, BASE_H):
            window.blit(self.canvas, (0, 0))
            return
        scale = min(ww / BASE_W, wh / BASE_H)
        dw, dh = max(1, round(BASE_W * scale)), max(1, round(BASE_H * scale))
        scaled = pygame.transform.smoothscale(self.canvas, (dw, dh))
        if (dw, dh) != (ww, wh):
            window.fill(COL_BG)
        window.blit(scaled, ((ww - dw) // 2, (wh - dh) // 2))

    # -- Top Navigation Bar --

    def _draw_topbar(self, surf: pygame.Surface) -> None:
        bar = pygame.Surface((BASE_W, 88), pygame.SRCALPHA)
        bar.fill((14, 13, 12, 224))
        surf.blit(bar, (0, 0))
        pygame.draw.line(surf, (130, 118, 98), (0, 87), (BASE_W, 87), 1)
        logo_im = D.logo(50)
        if logo_im is not None:
            surf.blit(logo_im, (44, 19))
        else:
            surf.blit(self.fonts.get(44, bold=True).render("RADFALL", True, (186, 68, 52)), (44, 18))
        x = 332
        f_nav = self.fonts.get(25, bold=True)
        for tab_id, label in TABS:
            active = tab_id == self.active_tab
            w = f_nav.size(label)[0]
            rect = pygame.Rect(x - 10, 18, w + 20, 56)
            ts = f_nav.render(label, True, COL_CREAM if active or rect.collidepoint(self._hover_pos) else COL_MUTED)
            surf.blit(ts, (x, 29))
            if active:
                pygame.draw.rect(surf, COL_GOLD, (x, 66, w, 4), border_radius=2)
            self._hitboxes.append((rect, "tab", tab_id))
            x += w + 46
        self._btn(surf, pygame.Rect(BASE_W - 168, 22, 120, 44), "Help", "help", size=20)
        got = sum(m["got"] for m in self.marks)
        self._words(surf, "%d of %d marks" % (got, len(self.marks)), (BASE_W - 196, 29), 24, COL_GOLD, bold=True, right=True)
        if self.fx is not None and (self.fx.muted or self.fx.paused):
            self._words(surf, "Sound off", (BASE_W - 420, 34), 18, COL_MUTED, right=True)

    # -- Tab 1: Home (matching RADFALL_home_DOC_v1.jpg) --

    def _draw_home(self, surf: pygame.Surface) -> None:
        surf.blit(self._backdrop("vista_gate", dim_cap=195), (0, 0))

        # Left-upper: the story, as it stands
        book, going = self.story, self.story_open()
        if going:
            title = "The story, chapter %d" % (self.told.s["at"] + 1)
            blurb = "%s, against %s." % (self.told.chapter["title"], self.told.chief(self.told.fac)["name"].split(",")[0])
        elif self.told is not None:
            title, blurb = "The story, told", self.told.short()
        else:
            title, blurb = "The story", "Seven Chiefs, one road. Say who you are, and load the carts."
        wide = max(self.fonts.get(62, True).size(title)[0], self.fonts.get(26).size(blurb)[0])
        draw_panel(surf, pygame.Rect(36, 160, min(wide, 1200) + 48, 212), fill_rgba=(20, 18, 17, 190), border_col=(0, 0, 0), border_w=0, radius=14)
        self._words(surf, title, (60, 172), 62, (244, 212, 128), bold=True, shadow=True)
        self._words(surf, blurb, (60, 250), 26, COL_CREAM, maxw=1200, shadow=True)
        self._btn(surf, pygame.Rect(60, 300, 200 if going else 260, 54), "Go on" if going else "Read how it ended" if self.told is not None else "Begin the story", "story_go", size=23)
        if self.told is not None and not going:
            self._btn(surf, pygame.Rect(334, 300, 220, 54), "Begin again", "story_new", size=23)

        # The game you left
        if self.waiting is not None:
            box = pygame.Rect(60, 384, 760, 96)
            draw_panel(surf, box, fill_rgba=(22, 20, 18, 236), border_col=COL_GOLD, border_w=2, radius=12)
            self._words(surf, "%s v %s" % tuple(self.waiting["names"]), (84, 398), 26, COL_CREAM, bold=True, maxw=500)
            self._words(surf, self._waiting_line() + " Kept where you left it.", (84, 438), 20, COL_MUTED, maxw=520)
            self._btn(surf, pygame.Rect(630, 404, 170, 56), "Go on", "resume", on=True, size=24)
        y = 500 if self.waiting is not None else 384
        self._btn(surf, pygame.Rect(60, y, 330, 50), "New here? Your first game", "first", size=20)
        lines = ([(self.note, COL_WARN)] if self.note else []) + [(t, COL_WARN) for t in self.trouble[:2]]
        if self.fresh:
            lines.insert(0, ("New on the wall: " + ", ".join(self.fresh[:3]) + (" and %d more" % (len(self.fresh) - 3) if len(self.fresh) > 3 else ""), (168, 214, 122)))
        if lines:                                            # pale words on a pale castle wall, without something dark behind them
            wide = max(self.fonts.get(19, True).size(l)[0] for l, _ in lines[:3])
            draw_panel(surf, pygame.Rect(48, y + 56, min(wide, 1240) + 26, 12 + 26 * len(lines[:3])), fill_rgba=(20, 18, 17, 226), border_col=(0, 0, 0), border_w=0, radius=8)
        for i, (l, col) in enumerate(lines[:3]):
            self._words(surf, l, (60, y + 60 + 26 * i), 19, col, bold=True, maxw=1240, shadow=True)

        # Right-upper: what you could try for next, from the wall
        box = pygame.Rect(1418, 148, 464, 366)
        draw_panel(surf, box, fill_rgba=(20, 18, 17, 232), border_col=(104, 92, 76), border_w=2, radius=14)
        todo = sorted((m for m in self.marks if not m["got"]), key=lambda m: -(m["have"] / m["of"]))      # the nearest first
        self._words(surf, "Next on the wall" if todo else "Every mark is yours", (box.x + 26, box.y + 20), 28, COL_CREAM, bold=True)
        jy = box.y + 72
        for m in todo[:3]:
            self._words(surf, m["name"], (box.x + 26, jy), 21, COL_GOLD, bold=True, maxw=300)
            if m["of"] > 1:
                self._words(surf, "%d of %d" % (m["have"], m["of"]), (box.right - 26, jy + 1), 20, COL_CREAM, right=True)
            for i, l in enumerate(wrap_lines(m["how"], self.fonts.get(18), box.w - 52, max_lines=2)):
                self._words(surf, l, (box.x + 26, jy + 28 + 22 * i), 18, COL_CREAM)
            jy += 82
        self._btn(surf, pygame.Rect(box.x + 26, box.bottom - 54, 200, 40), "See the wall", "tab", "wall", size=19)

        # Bottom-left Deck Shelf (the one you chose or played last, three more, and a place to build your own)
        sel = self.selected_deck_key
        shelf = [k for k in FEATURED_DECK_ORDER if k in self.decks]
        for k in (self.last_played_deck_key, sel):
            if k is not None and self.has(k) and k not in shelf:
                shelf = [k] + shelf
        shelf = [k for k in shelf if k == sel or k in shelf[:4]][:4] if sel in shelf[:4] else [sel] + shelf[:3]
        card_w, card_h, gap, sx, sy = 236, 342, 22, 60, 642
        for idx, dkey in enumerate(shelf):
            rect = pygame.Rect(sx + idx * (card_w + gap), sy, card_w, card_h)
            selected, hovered = dkey == sel, rect.collidepoint(self._hover_pos)
            at = rect.move(0, -8 if hovered and not selected else 0)
            surf.blit(self._deck_portrait(dkey, card_w, card_h, radius=14), at.topleft)
            if selected:
                pygame.draw.rect(surf, COL_GOLD, at.inflate(4, 4), width=3, border_radius=16)
            else:
                pygame.draw.rect(surf, (176, 154, 118) if hovered else (96, 88, 76), at, width=2, border_radius=14)
            last = dkey == self.last_played_deck_key
            self._deck_name(surf, dkey, at.x + 18, at.bottom - (36 if last else 20), card_w - 32, 27)
            if last:
                self._words(surf, "last played", (at.x + 18, at.bottom - 34), 18, COL_GOLD if selected else COL_CREAM)
            self._hitboxes.append((rect, "select_deck", dkey))
        bx = pygame.Rect(sx + len(shelf) * (card_w + gap), sy, card_w, card_h)
        for i, (words, sub, kind, payload) in enumerate((("All the decks", "eight, and ten pairs", "tab", "decks"), ("Build a deck", "your own sixty cards", "builder", None))):
            r = pygame.Rect(bx.x, bx.y + i * 176, card_w, 166)
            hov = r.collidepoint(self._hover_pos)
            draw_panel(surf, r, fill_rgba=(32, 29, 25, 232) if hov else (20, 19, 18, 226), border_col=(0, 0, 0), border_w=0, radius=14)
            draw_dashed_rect(surf, r.inflate(-4, -4), COL_GOLD if hov else (112, 102, 88))
            self._words(surf, words, (r.centerx, r.centery - 30), 25, COL_CREAM, bold=True, center=True)
            self._words(surf, sub, (r.centerx, r.centery + 6), 17, COL_MUTED, center=True)
            self._hitboxes.append((r, kind, payload))

        # Bottom-right Play CTA block: every word on it is what Play will do
        rival = "a rival drawn by lot" if self.rival_key is None else self.label(self.rival_key)
        info = pygame.Rect(1454, 640, 428, 144)
        draw_panel(surf, info, fill_rgba=(20, 18, 17, 226), border_col=(104, 92, 76), border_w=2, radius=12)
        self._words(surf, self.label(sel), (info.x + 22, info.y + 14), 24, COL_GOLD, bold=True, maxw=386)
        self._words(surf, "against " + rival, (info.x + 22, info.y + 48), 20, COL_CREAM, maxw=386)
        for i, l in enumerate(wrap_lines(self.ways_line() + ".", self.fonts.get(18), 386, max_lines=2)):
            self._words(surf, l, (info.x + 22, info.y + 80 + 24 * i), 18, COL_CREAM)
        play = pygame.Rect(1454, 798, 428, 138)
        draw_gold_button(surf, play, "Play", "", self.fonts, hovered=play.collidepoint(self._hover_pos), radius=14, title_size=54)
        self._hitboxes.append((play, "play", None))
        self._btn(surf, pygame.Rect(1454, 952, 428, 52), "Change the way you play", "toggle_diff", size=21)

    # -- Tab 2: Decks (Full 8-Faction Deck Shelf + Inspector) --

    def _draw_decks(self, surf: pygame.Surface) -> None:
        surf.blit(self._backdrop("vista_spire", dim_cap=110), (0, 0))
        self._words(surf, "Deck shelf", (56, 108), 40, COL_CREAM, bold=True)
        mine = self.deck_list("mine")
        x = 330
        for view, words in (("one", "One faction"), ("two", "Two together"), ("mine", "Your own (%d)" % len(mine))):
            self._btn(surf, pygame.Rect(x, 114, 190, 44), words, "deck_view", view, on=self.deck_view == view, size=19)
            x += 202
        self._btn(surf, pygame.Rect(x, 114, 190, 44), "Build a deck", "builder", None, size=19)
        sub = {"one": "Eight starter decks. Pick one to see its Citadel and what its cards cost.", "two": "Ten pairs that work together, and the cards only they can play.",
               "mine": "The decks you saved in the builder." if mine else "None yet. Build one, save it, and it stands here."}[self.deck_view]
        self._words(surf, sub, (56, 170), 21, COL_CREAM)
        keys = self.deck_list(self.deck_view)
        cols = 4 if self.deck_view == "one" else 5
        per = cols * 2
        pages = max(1, (len(keys) + per - 1) // per)
        self.deck_page %= pages
        if pages > 1:
            self._btn(surf, pygame.Rect(1160, 164, 180, 40), "More (%d of %d)" % (self.deck_page + 1, pages), "deck_page", 1, size=18)
        gap = 22
        cw, ch = (1286 - gap * (cols - 1)) // cols, 384
        for idx, dkey in enumerate(keys[self.deck_page * per:(self.deck_page + 1) * per]):
            rect = pygame.Rect(56 + idx % cols * (cw + gap), 218 + idx // cols * (ch + gap), cw, ch)
            selected, hovered = dkey == self.selected_deck_key, rect.collidepoint(self._hover_pos)
            surf.blit(self._deck_portrait(dkey, cw, ch, radius=14), rect.topleft)
            d = self.deck(dkey)
            for i, f in enumerate((d.get("factions") or [d["faction"]])[:2]):
                pygame.draw.rect(surf, self._faction_colour(f), (rect.x + 14 + i * 70, rect.y + 12, 64, 6), border_radius=3)
            if selected:
                pygame.draw.rect(surf, COL_GOLD, rect.inflate(4, 4), width=3, border_radius=16)
            else:
                pygame.draw.rect(surf, (176, 156, 120) if hovered else (96, 88, 76), rect, width=2, border_radius=14)
            res = " and ".join(self.factions.get(f, {}).get("resource", "") for f in (d.get("factions") or [d["faction"]]))
            self._deck_name(surf, dkey, rect.x + 16, rect.bottom - 36, cw - 28, 26)
            self._words(surf, res, (rect.x + 16, rect.bottom - 34), 18, COL_GOLD if selected else COL_CREAM, maxw=cw - 28)
            self._hitboxes.append((rect, "select_deck", dkey))
        self._draw_inspector(surf)

    # -- Tab 3: Cards (Card Collection Browser) --

    def _draw_cards(self, surf: pygame.Surface) -> None:
        surf.blit(self._backdrop("vista_spire", dim_cap=95), (0, 0))

        # Filter Row 1: Factions
        fac_pills = ["All"] + [self.decks[k]["faction"] for k in ALL_DECK_ORDER if k in self.decks] + ["Neutral"]
        px, py = 56, 108
        f_pill = self.fonts.get(19, bold=True)
        for fname in fac_pills:
            active = fname == self.filter_faction
            ts = f_pill.render(fname, True, COL_SOOT if active else COL_CREAM)
            rect = pygame.Rect(px, py, ts.get_width() + 28, 38)
            hovered = rect.collidepoint(self._hover_pos)
            if active:
                pygame.draw.rect(surf, COL_GOLD, rect, border_radius=8)
            else:
                draw_panel(
                    surf,
                    rect,
                    fill_rgba=(42, 38, 33, 230) if hovered else (24, 22, 20, 210),
                    border_col=COL_GOLD if hovered else (94, 84, 70),
                    border_w=1,
                    radius=8,
                )
            surf.blit(ts, (rect.x + 14, rect.y + 8))
            self._hitboxes.append((rect, "filter_faction", fname))
            px += rect.w + 10

        # Filter Row 2: Card Kinds + Pagination
        px, py = 56, 158
        f_kpill = self.fonts.get(18, bold=True)
        for kname in CARD_KINDS:
            active = kname == self.filter_kind
            ts = f_kpill.render(kname, True, COL_SOOT if active else COL_MUTED)
            rect = pygame.Rect(px, py, ts.get_width() + 24, 34)
            hovered = rect.collidepoint(self._hover_pos)
            if active:
                pygame.draw.rect(surf, COL_PARCHMENT, rect, border_radius=7)
            else:
                draw_panel(
                    surf,
                    rect,
                    fill_rgba=(38, 34, 30, 220) if hovered else (22, 20, 18, 200),
                    border_col=(110, 98, 82),
                    border_w=1,
                    radius=7,
                )
            surf.blit(ts, (rect.x + 12, rect.y + 6))
            self._hitboxes.append((rect, "filter_kind", kname))
            px += rect.w + 8

        total = len(self._filtered_cards)
        total_pages = max(1, math.ceil(total / self.cards_per_page))
        self.cards_page = max(0, min(self.cards_page, total_pages - 1))

        # Pagination controls on top right of grid
        next_r = pygame.Rect(1264, 156, 88, 36)
        prev_r = pygame.Rect(1020, 156, 88, 36)
        for rect, lbl, action, enabled in (
            (prev_r, "Prev", "page_prev", self.cards_page > 0),
            (next_r, "Next", "page_next", self.cards_page + 1 < total_pages),
        ):
            hov = enabled and rect.collidepoint(self._hover_pos)
            draw_panel(
                surf,
                rect,
                fill_rgba=(44, 38, 30, 230) if hov else (24, 22, 20, 210),
                border_col=COL_GOLD if hov else (90, 82, 70),
                border_w=1,
                radius=8,
            )
            ts = f_kpill.render(lbl, True, COL_CREAM if enabled else (102, 96, 88))
            surf.blit(ts, (rect.centerx - ts.get_width() // 2, rect.centery - ts.get_height() // 2))
            if enabled:
                self._hitboxes.append((rect, action, None))

        page_txt = f"Page {self.cards_page + 1} of {total_pages}"
        ps = self.fonts.get(19, bold=True).render(page_txt, True, COL_CREAM)
        surf.blit(ps, ((prev_r.right + next_r.left) // 2 - ps.get_width() // 2, 163))

        cnt_txt = f"{total} cards"
        cs = self.fonts.get(20, bold=True).render(cnt_txt, True, COL_GOLD)
        surf.blit(cs, (1864 - cs.get_width(), 162))

        # Card Grid (4 cols x 3 rows = 12 cards per page)
        start_i = self.cards_page * self.cards_per_page
        page_cards = self._filtered_cards[start_i : start_i + self.cards_per_page]
        cw, ch = 308, 256
        gx, gy = 18, 18
        x0, y0 = 56, 214

        for idx, card in enumerate(page_cards):
            ci, ri = idx % 4, idx // 4
            rect = pygame.Rect(x0 + ci * (cw + gx), y0 + ri * (ch + gy), cw, ch)
            selected = card["id"] == self.selected_card_id
            hovered = rect.collidepoint(self._hover_pos)
            self._draw_card_tile(surf, rect, card, selected=selected, hovered=hovered)
            self._hitboxes.append((rect, "select_card", card["id"]))

        # Right-hand Card Detail Inspector
        detail_rect = pygame.Rect(1386, 214, 480, 804)
        self._draw_card_detail(surf, detail_rect)

    def _draw_card_tile(
        self,
        surf: pygame.Surface,
        rect: pygame.Rect,
        card: Dict[str, Any],
        selected: bool = False,
        hovered: bool = False,
    ) -> None:
        cols, fids = self._card_cols_and_fids(card)
        frame_im = D.frame(fids, rect.w, rect.h, rail=12, vault=bool(card.get("vault")))
        if frame_im is not None:
            surf.blit(frame_im, rect.topleft)
        else:
            pygame.draw.rect(surf, (38, 34, 30), rect, border_radius=10)

        # Artwork window
        art_rect = pygame.Rect(rect.x + 12, rect.y + 40, rect.w - 24, 128)
        art_im = P.cut(card, cols, fids, art_rect.w, art_rect.h)
        surf.blit(art_im, art_rect.topleft)

        # Header strip (dark obsidian with cream title + gold cost pill with dark text)
        hdr = pygame.Rect(rect.x + 10, rect.y + 8, rect.w - 20, 30)
        pygame.draw.rect(surf, (20, 18, 16), hdr, border_radius=5)

        cost_txt = format_cost(card)
        f_cost = self.fonts.get(16, bold=True)
        cost_s = f_cost.render(cost_txt, True, COL_SOOT)
        pill_w = max(28, cost_s.get_width() + 14)
        pill_r = pygame.Rect(hdr.right - pill_w - 4, hdr.y + 3, pill_w, 24)
        pygame.draw.rect(surf, COL_GOLD, pill_r, border_radius=5)
        surf.blit(cost_s, (pill_r.centerx - cost_s.get_width() // 2, pill_r.centery - cost_s.get_height() // 2))

        f_title = self.fonts.get(17, bold=True)
        name = card.get("name", "")
        max_nw = hdr.w - pill_w - 18
        while name and f_title.size(name)[0] > max_nw:
            name = name[:-1]
        surf.blit(f_title.render(name, True, COL_CREAM), (hdr.x + 8, hdr.y + 5))

        # Parchment text box (LIGHT surface -> DARK soot ink)
        parch_r = pygame.Rect(rect.x + 12, rect.y + 172, rect.w - 24, rect.h - 184)
        pygame.draw.rect(surf, COL_PARCHMENT, parch_r, border_radius=6)
        pygame.draw.rect(surf, (152, 136, 108), parch_r, width=1, border_radius=6)

        f_kind = self.fonts.get(15, bold=True)
        kind_line = card.get("kind", "")
        facs = card.get("factions") or []
        if facs:
            kind_line = f"{facs[0]}  |  {kind_line}"
        surf.blit(f_kind.render(kind_line, True, COL_SOOT_SOFT), (parch_r.x + 8, parch_r.y + 5))

        pw, tg = card.get("power"), card.get("toughness")
        has_pt = pw is not None and tg is not None and str(pw) != ""

        f_body = self.fonts.get(15, bold=False)
        body_text = (card.get("show") or card.get("text") or "").replace("\n", " ")
        text_max_w = parch_r.w - (76 if has_pt else 16)
        lines = wrap_lines(body_text, f_body, text_max_w, max_lines=2)
        ty = parch_r.y + 26
        for ln in lines:
            surf.blit(f_body.render(ln, True, COL_SOOT), (parch_r.x + 8, ty))
            ty += 19

        # Power / Toughness badge (bottom right of parchment: dark soot on warm cream/gold)
        if has_pt:
            pt_txt = f"{pw}/{tg}"
            pts = self.fonts.get(16, bold=True).render(pt_txt, True, COL_SOOT)
            ptr = pygame.Rect(parch_r.right - pts.get_width() - 18, parch_r.bottom - 26, pts.get_width() + 14, 22)
            pygame.draw.rect(surf, COL_GOLD_TOP, ptr, border_radius=5)
            pygame.draw.rect(surf, COL_SOOT_SOFT, ptr, width=1, border_radius=5)
            surf.blit(pts, (ptr.centerx - pts.get_width() // 2, ptr.centery - pts.get_height() // 2))

        if selected:
            pygame.draw.rect(surf, COL_GOLD, rect.inflate(4, 4), width=3, border_radius=10)
        elif hovered:
            pygame.draw.rect(surf, (214, 192, 146), rect.inflate(2, 2), width=2, border_radius=10)

    def _draw_card_detail(self, surf: pygame.Surface, rect: pygame.Rect) -> None:
        draw_panel(surf, rect, fill_rgba=(22, 20, 18, 240), border_col=(118, 104, 84), border_w=2, radius=16)
        card = self.cards.get(self.selected_card_id) if self.selected_card_id else None
        if card is None:
            ts = self.fonts.get(24, bold=True).render("No cards match this filter.", True, COL_MUTED)
            surf.blit(ts, (rect.centerx - ts.get_width() // 2, rect.centery - 14))
            return

        cols, fids = self._card_cols_and_fids(card)
        art_r = pygame.Rect(rect.x + 22, rect.y + 22, rect.w - 44, 300)
        art_im = P.cut(card, cols, fids, art_r.w, art_r.h)
        surf.blit(round_clip(art_im, 10), art_r.topleft)
        pygame.draw.rect(surf, cols[0], art_r, width=2, border_radius=10)

        # Large Parchment Card Plate (LIGHT surface -> DARK soot ink)
        plate = pygame.Rect(rect.x + 22, art_r.bottom + 18, rect.w - 44, rect.bottom - art_r.bottom - 40)
        pygame.draw.rect(surf, COL_PARCHMENT, plate, border_radius=12)
        pygame.draw.rect(surf, (148, 130, 100), plate, width=2, border_radius=12)

        y = plate.y + 20
        f_name = self.fonts.get(28, bold=True)
        for ln in wrap_lines(card.get("name", ""), f_name, plate.w - 110, max_lines=2):
            surf.blit(f_name.render(ln, True, COL_SOOT), (plate.x + 20, y))
            y += 32

        # Cost pill top-right of plate
        cost_txt = format_cost(card)
        f_c = self.fonts.get(22, bold=True)
        cs = f_c.render(cost_txt, True, COL_SOOT)
        cpill = pygame.Rect(plate.right - max(52, cs.get_width() + 24) - 18, plate.y + 18, max(52, cs.get_width() + 24), 38)
        pygame.draw.rect(surf, COL_GOLD, cpill, border_radius=8)
        pygame.draw.rect(surf, COL_SOOT_SOFT, cpill, width=1, border_radius=8)
        surf.blit(cs, (cpill.centerx - cs.get_width() // 2, cpill.centery - cs.get_height() // 2))

        # Meta line
        fac_str = " / ".join(card.get("factions") or ["Neutral"])
        rar_map = {"C": "Common", "U": "Uncommon", "R": "Rare", "M": "Mythic"}
        rar = rar_map.get(card.get("rarity", ""), card.get("rarity", ""))
        meta = f"{fac_str}  |  {card.get('kind', '')}  |  {rar}"
        y += 6
        surf.blit(self.fonts.get(18, bold=True).render(meta, True, COL_SOOT_SOFT), (plate.x + 20, y))
        y += 30
        pygame.draw.line(surf, (172, 156, 128), (plate.x + 20, y), (plate.right - 20, y), 1)
        y += 16

        # Rules text in dark soot
        f_rules = self.fonts.get(20, bold=False)
        rules_txt = card.get("show") or card.get("text") or "No rules text."
        for ln in wrap_lines(rules_txt, f_rules, plate.w - 40, max_lines=8):
            surf.blit(f_rules.render(ln, True, COL_SOOT), (plate.x + 20, y))
            y += 27

        # Flavor text
        flav = card.get("flavor") or ""
        if flav and y < plate.bottom - 90:
            y += 12
            f_flav = self.fonts.get(18, bold=False)
            for ln in wrap_lines(flav, f_flav, plate.w - 40, max_lines=3):
                surf.blit(f_flav.render(ln, True, COL_SOOT_SOFT), (plate.x + 20, y))
                y += 24

        # Footer: Card ID + Power/Toughness
        f_id = self.fonts.get(16, bold=False)
        art_status = "Painted art" if P.painted(card) else "Stand-in art"
        surf.blit(f_id.render(f"{card.get('id', '')}  |  {art_status}", True, COL_SOOT_SOFT), (plate.x + 20, plate.bottom - 34))

        pw, tg = card.get("power"), card.get("toughness")
        if pw is not None and tg is not None and str(pw) != "":
            pt_txt = f"{pw} / {tg}"
            pts = self.fonts.get(24, bold=True).render(pt_txt, True, COL_SOOT)
            ptr = pygame.Rect(plate.right - pts.get_width() - 36, plate.bottom - 48, pts.get_width() + 24, 36)
            pygame.draw.rect(surf, COL_GOLD_TOP, ptr, border_radius=8)
            pygame.draw.rect(surf, COL_SOOT_SOFT, ptr, width=1, border_radius=8)
            surf.blit(pts, (ptr.centerx - pts.get_width() // 2, ptr.centery - pts.get_height() // 2))

    # -- Tab 4: The story --

    def _draw_story(self, surf: pygame.Surface) -> None:
        surf.blit(self._backdrop("vista_gate", dim_cap=120), (0, 0))
        self._words(surf, self.story.get("title") or "The story", (60, 112), 44, COL_CREAM, bold=True)
        y = 176
        for para in (self.story.get("intro") or [])[:2]:
            for ln in wrap_lines(str(para), self.fonts.get(21), 1780, max_lines=3):
                self._words(surf, ln, (60, y), 21, COL_CREAM)
                y += 28
            y += 8
        going = self.told is not None
        order = list(self.told.s["order"]) if going else [k for k in (self.story.get("order") or list(self.story.get("chapters") or {})) if k != self.factions.get(self.deck(self.story_key())["faction"], {}).get("group")][:7]
        met, at = (self.told.s.get("met") or {}, self.told.s["at"]) if going else ({}, -1)
        cw, ch, gap = 432, 196, 24
        for idx, key in enumerate(order[:8]):
            rect = pygame.Rect(60 + idx % 4 * (cw + gap), 338 + idx // 4 * (ch + gap), cw, ch)
            here = idx == at and self.story_open()
            draw_panel(surf, rect, fill_rgba=(28, 25, 22, 236), border_col=COL_GOLD if here else COL_PANEL_BORDER, border_w=3 if here else 1, radius=12)
            chief = self.told.chief(key) if going else self._deck_chief_card(key) if key in self.decks else None
            if chief is not None:
                cols, fids = self._card_cols_and_fids(chief)
                surf.blit(round_clip(P.cut(chief, cols, fids, 150, ch - 20), 10), (rect.x + 10, rect.y + 10))
            data = (self.story.get("chapters") or {}).get(key) or {}
            how = {"share": "With you", "toll": "Beaten", "round": "Passed by"}.get((met.get(key) or {}).get("how")) or ("You are here" if here else "")
            tx, tw = rect.x + 174, cw - 188
            self._words(surf, "Chapter %d" % (idx + 1), (tx, rect.y + 14), 18, COL_GOLD, bold=True)
            yy = rect.y + 42
            for l in wrap_lines(data.get("title") or key.title(), self.fonts.get(22, bold=True), tw, max_lines=2):
                self._words(surf, l, (tx, yy), 22, COL_CREAM, bold=True)
                yy += 28
            self._words(surf, chief["name"].split(",")[0] if chief else "", (tx, rect.bottom - 62), 18, COL_CREAM, maxw=tw)
            self._words(surf, how or self.decks.get(key, {}).get("faction", ""), (tx, rect.bottom - 36), 18, COL_TEAL if how else COL_MUTED, bold=bool(how), maxw=tw)
        y = 338 + 2 * (ch + gap) + 14
        if going:
            self._words(surf, self.told.short(), (60, y), 24, COL_GOLD, bold=True)
        else:
            self._words(surf, "You walk it as %s. %s." % (C.deck_name(self.deck(self.story_key())), self.ways_line().replace(". Two players at this screen", "")), (60, y), 22, COL_CREAM)
        r = pygame.Rect(60, y + 48, 380, 76)
        words = "Go on with the story" if self.story_open() else "Read how it ended" if going else "Begin the story"
        draw_gold_button(surf, r, words, "", self.fonts, hovered=r.collidepoint(self._hover_pos), title_size=27)
        self._hitboxes.append((r, "story_go", None))
        x = 464
        if going:
            self._btn(surf, pygame.Rect(x, y + 48, 260, 76), "Begin again", "story_new", size=22)
            x += 284
        self._btn(surf, pygame.Rect(x, y + 48, 330, 76), "Change the way you play", "toggle_diff", size=21)
        self._btn(surf, pygame.Rect(x + 354, y + 48, 260, 76), "Pick another deck", "tab", "decks", size=21)

    # -- Tab 5: The wall --

    def _draw_wall(self, surf: pygame.Surface) -> None:
        """What you've won: chalk for every game as each of the eight, and the eighteen marks. The same wall as the old table's, from the same file."""
        surf.blit(self._backdrop("vista_spire", dim_cap=80), (0, 0))
        b = WALL.book()
        self._words(surf, b["title"], (60, 104), 42, COL_CREAM, bold=True)
        self._words(surf, b["text"], (60, 162), 21, COL_CREAM, maxw=1300)
        d = self.wall
        won = sum(1 for g in d["games"] if g.get("won"))
        self._words(surf, "%d game%s, %d won. The story told %d time%s." % (len(d["games"]), "" if len(d["games"]) == 1 else "s", won, len(d["stories"]), "" if len(d["stories"]) == 1 else "s") if d["games"] or d["stories"] else b["empty"], (1860, 112), 21, COL_GOLD, bold=True, right=True, maxw=1100)
        t = WALL.tally(d)
        x0, cols = 60, (300, 480, 660)
        for x, words in zip(cols, ("Story-heavy", "In the thick", "Master")):
            self._words(surf, words, (x0 + x, 208), 19, COL_GOLD, bold=True)
        for i, key in enumerate(self.deck_list("one")[:8]):
            r = pygame.Rect(x0, 240 + i * 96, 840, 88)
            draw_panel(surf, r, fill_rgba=(24, 22, 20, 238), border_col=(96, 86, 72), border_w=1, radius=8)
            f = self.decks[key].get("faction", key)
            pygame.draw.rect(surf, self._faction_colour(f), (r.x, r.y + 6, 6, r.h - 12), border_radius=3)
            chief = self._deck_chief_card(key)
            pic = P.cut(chief, *self._card_cols_and_fids(chief), 96, 72)
            surf.blit(round_clip(pic, 6), (r.x + 16, r.y + 8))
            self._words(surf, f, (r.x + 126, r.y + 28), 22, COL_CREAM, bold=True, maxw=164)
            for x, way in zip(cols, ("story", "thick", "master")):
                self._chalk(surf, t.get(f, {}).get(way, 0), x0 + x, r.y + 24)
        for i, m in enumerate(self.marks[:18]):
            r = pygame.Rect(930 + i % 2 * 472, 208 + i // 2 * 90, 458, 82)
            draw_panel(surf, r, fill_rgba=(64, 53, 28, 244) if m["got"] else (24, 22, 20, 238), border_col=COL_GOLD if m["got"] else (96, 86, 72), border_w=2 if m["got"] else 1, radius=8)
            self._words(surf, m["name"], (r.x + 14, r.y + 6), 20, COL_GOLD if m["got"] else COL_CREAM, bold=True, maxw=340)
            if m["of"] > 1:
                self._words(surf, "%d of %d" % (m["have"], m["of"]), (r.right - 14, r.y + 8), 17, COL_CREAM, right=True)
            for j, l in enumerate(wrap_lines(m["done"] if m["got"] else m["how"], self.fonts.get(16), r.w - 28, max_lines=2)):
                self._words(surf, l, (r.x + 14, r.y + 34 + 20 * j), 16, COL_CREAM)

    def deck(self, key: str) -> Dict[str, Any]:
        return self.decks[key] if key in self.decks else self.pairs[key]

    def has(self, key: Any) -> bool:
        return key in self.decks or key in self.pairs

    def deck_list(self, view: str) -> List[str]:
        two = lambda k: len(self.deck(k).get("factions") or ()) == 2
        if view == "mine":
            return sorted(k for k in self.decks if k.startswith("my-"))
        if view == "two":
            return sorted(self.pairs)
        one = [k for k in self.decks if not k.startswith("my-") and not two(k)]
        return [k for k in ALL_DECK_ORDER if k in one] + sorted(k for k in one if k not in ALL_DECK_ORDER)

    def label(self, key: str) -> str:
        return ("Yours: " if key.startswith("my-") else "") + C.deck_name(self.deck(key))

    def sync(self, waiting=None, told=None, wall=None, note="", trouble=(), fresh=(), last=None) -> None:
        """What the welcome has to know, given to it whenever it comes up."""
        self.waiting, self.told, self.note, self.trouble, self.fresh = waiting, told, note, list(trouble), list(fresh)
        self.wall = wall if wall is not None else WALL.load()
        self.marks = WALL.marks(self.wall)
        if last is None and self.wall["games"]:
            me = self.wall["games"][-1].get("me") or []
            last = next((k for k in self.deck_list("one") if len(me) == 1 and self.decks[k].get("faction") == me[0]), None)
        if last is not None and self.has(last):
            if not self.picked:                              # until you pick one yourself, the one you played last
                self.selected_deck_key = last
            self.last_played_deck_key = last
        if not self.has(self.selected_deck_key):
            self.selected_deck_key = self.deck_list("one")[0]
        if self.rival_key is not None and not self.has(self.rival_key):
            self.rival_key = None
        self.ask, self.lit = None, None

    def story_open(self) -> bool:
        return self.told is not None and self.told.s["page"] not in ("end", "after")

    def story_key(self) -> str:
        """The story is walked with one faction: the deck you picked, or the first faction of a pair."""
        k = self.selected_deck_key
        d = self.deck(k)
        if len(d.get("factions") or ()) != 2:
            return k
        f = d["factions"][0]
        return next((q for q in self.deck_list("one") if self.decks[q].get("faction") == f), self.deck_list("one")[0])

    def ways_line(self) -> str:
        return "%s. %s%s" % (DIFFICULTIES[self.difficulty_idx][1], "You roll your own dice" if self.dice == "own" else "The game rolls the dice", ". Two players at this screen" if self.two else "")

    def act_play(self) -> Dict[str, Any]:
        return {"action": "play", "deck_key": self.selected_deck_key, "difficulty": DIFFICULTIES[self.difficulty_idx][0], "dice": self.dice, "two": self.two, "rival": self.rival_key}

    def act_story(self) -> Dict[str, Any]:
        return {"action": "story_begin", "deck_key": self.story_key(), "difficulty": DIFFICULTIES[self.difficulty_idx][0], "dice": self.dice}

    def _waiting_line(self) -> str:
        d = self.waiting
        return "Round %s, Life %s to %s%s." % (d.get("round", "?"), d["life"][0], d["life"][1], ", two players" if all(d.get("humans") or [False]) else "")

    def _ask_first(self, act: Dict[str, Any]) -> None:
        self.ask = {"title": "You have a game waiting", "lines": ["%s v %s. %s" % (tuple(self.waiting["names"]) + (self._waiting_line(),)), "A new game takes its place."],
                    "buttons": [("Go on with it", {"action": "resume"}), ("Deal a new game", act), ("Not now", None)]}
        self._click()

    def _click(self, name: str = "click") -> None:
        if self.fx is not None:
            self.fx.play(name)

    def _key(self, key: int, back: bool = False) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Arrows and Tab move a light over the buttons, Enter or Space takes the lit one. (did the key do something, what it asks for)"""
        stops, seen = [], set()
        for r, k, p in self._hitboxes:
            tag = (k, repr(p))
            if k != "noop" and tag not in seen:
                seen.add(tag)
                stops.append((r, k, p))
        if not stops:
            return False, None
        at = next((i for i, (r, k, p) in enumerate(stops) if (k, repr(p)) == self.lit), None)
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if at is not None:
                return True, self._activate(stops[at][1], stops[at][2])
            if key == pygame.K_SPACE:
                return False, None
            if self.ask is not None:
                self.lit = (stops[0][1], repr(stops[0][2]))  # Enter lights the first answer, and takes nothing yet
                return True, None
            return True, self._activate("resume" if self.waiting is not None and self.active_tab == "home" else "story_go" if self.active_tab == "story" else "play", None)
        if key == pygame.K_TAB:
            at = 0 if at is None else (at + (-1 if back else 1)) % len(stops)
        elif key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            if at is None:
                at = next((i for i, q in enumerate(stops) if q[1] == ("answer" if self.ask else "play")), 0)
            else:
                r, best = stops[at][0], None
                for i, (q, _k, _p) in enumerate(stops):
                    dx, dy = q.centerx - r.centerx, q.centery - r.centery
                    if key in (pygame.K_LEFT, pygame.K_RIGHT):
                        along, off = (dx if key == pygame.K_RIGHT else -dx), max(0, max(q.top - r.bottom, r.top - q.bottom)) + abs(dy) // 20
                    else:
                        along, off = (dy if key == pygame.K_DOWN else -dy), max(0, max(q.left - r.right, r.left - q.right)) + abs(dx) // 20
                    if i != at and along > 4 and (best is None or along + off * 3 < best[0]):
                        best = (along + off * 3, i)
                at = best[1] if best else at
        else:
            return False, None
        self.lit = (stops[at][1], repr(stops[at][2]))
        return True, None

    def _words(self, surf: pygame.Surface, s: str, pos: Tuple[int, int], size: int, col=COL_CREAM, bold: bool = False, maxw: Optional[int] = None, center: bool = False, right: bool = False, shadow: bool = False) -> int:
        f = self.fonts.get(size, bold=bold)
        s = str(s)
        while maxw is not None and size > 13 and f.size(s)[0] > maxw:      # smaller letters before a cut word
            size -= 1
            f = self.fonts.get(size, bold=bold)
        im = f.render(s, True, col)
        x = pos[0] - (im.get_width() // 2 if center else im.get_width() if right else 0)
        if shadow:
            surf.blit(f.render(s, True, (12, 10, 8)), (x + 2, pos[1] + 2))
        surf.blit(im, (x, pos[1]))
        return im.get_height()

    def _deck_name(self, surf: pygame.Surface, key: str, x: int, bottom: int, w: int, size: int) -> None:
        """A deck's name over its picture, ending at bottom: a pair's on two lines, so it stays as large as the others."""
        name = self.label(key)
        lines = name.replace(" & ", " &\n").split("\n") if " & " in name else [name]
        size = size if len(lines) == 1 else size - 3
        h = self.fonts.get(size, bold=True).get_linesize()
        for i, l in enumerate(lines):
            self._words(surf, l, (x, bottom - h * (len(lines) - i)), size, COL_CREAM, bold=True, maxw=w)

    def _btn(self, surf: pygame.Surface, rect: pygame.Rect, label: str, kind: str, payload: Any = None, on: bool = False, size: int = 21) -> None:
        """A dark button with cream words, or a gold one with dark words when it is the one that is on."""
        hov = rect.collidepoint(self._hover_pos)
        if on:
            pygame.draw.rect(surf, COL_GOLD, rect, border_radius=9)
        else:
            draw_panel(surf, rect, fill_rgba=(42, 37, 31, 240) if hov else (24, 22, 20, 236), border_col=COL_GOLD if hov else (126, 114, 94), border_w=2, radius=9)
        f = self.fonts.get(size, bold=True)
        h = f.size(label)[1]
        self._words(surf, label, (rect.centerx, rect.centery - h // 2), size, COL_SOOT if on else COL_CREAM, bold=True, maxw=rect.w - 16, center=True)
        self._hitboxes.append((rect, kind, payload))

    def _draw_ways(self, surf: pygame.Surface) -> None:
        """How hard, whose dice, how many at the screen, and against whom."""
        pop = pygame.Rect(1330, 352, 552, 586)
        draw_panel(surf, pop, fill_rgba=(22, 20, 18, 252), border_col=COL_GOLD, border_w=2, radius=12)
        self._hitboxes.append((pop, "noop", None))
        x, w, y = pop.x + 20, pop.w - 40, pop.y + 14
        self._words(surf, "How do you want it?", (x, y), 21, COL_GOLD, bold=True)
        y += 34
        for i, (_k, name, desc) in enumerate(DIFFICULTIES):
            r, on = pygame.Rect(x, y, w, 58), i == self.difficulty_idx
            pygame.draw.rect(surf, COL_GOLD if on else (38, 34, 30), r, border_radius=8)
            self._words(surf, name, (r.x + 14, r.y + 5), 21, COL_SOOT if on else COL_CREAM, bold=True)
            self._words(surf, desc, (r.x + 14, r.y + 32), 16, COL_SOOT if on else COL_CREAM, maxw=w - 24)
            self._hitboxes.append((r, "pick_diff", i))
            y += 64
        half = (w - 10) // 2
        for head, kind, now, picks in (("Who rolls the dice?", "pick_dice", self.dice, (("game", "The game rolls them"), ("own", "I roll my own"))),
                                       ("Who plays?", "pick_two", self.two, ((False, "Me against the rival"), (True, "Two players here")))):
            self._words(surf, head, (x, y + 6), 21, COL_GOLD, bold=True)
            y += 38
            for i, (v, name) in enumerate(picks):
                self._btn(surf, pygame.Rect(x + i * (half + 10), y, half, 46), name, kind, v, on=now == v, size=19)
            y += 56
        self._words(surf, "Player two's deck" if self.two else "The rival's deck", (x, y + 6), 21, COL_GOLD, bold=True)
        y += 38
        self._btn(surf, pygame.Rect(x, y, 56, 46), "<", "pick_rival", -1, size=24)
        self._btn(surf, pygame.Rect(x + w - 56, y, 56, 46), ">", "pick_rival", 1, size=24)
        mid = pygame.Rect(x + 64, y, w - 128, 46)
        pygame.draw.rect(surf, (38, 34, 30), mid, border_radius=8)
        self._words(surf, "Drawn by lot" if self.rival_key is None else self.label(self.rival_key), (mid.centerx, mid.y + 10), 21, COL_CREAM, bold=True, maxw=mid.w - 16, center=True)
        y += 60
        self._btn(surf, pygame.Rect(x, y, half, 44), "Done", "toggle_diff", on=True, size=19)
        self._btn(surf, pygame.Rect(x + half + 10, y, half, 44), "Play on the old table", "classic", size=18)

    def _draw_ask(self, surf: pygame.Surface) -> None:
        veil = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        surf.blit(veil, (0, 0))
        self._hitboxes = []
        a = self.ask
        r = pygame.Rect(BASE_W // 2 - 420, 370, 840, 270)
        draw_panel(surf, r, fill_rgba=(24, 22, 20, 252), border_col=COL_GOLD, border_w=2, radius=14)
        self._words(surf, a["title"], (r.centerx, r.y + 26), 32, COL_GOLD, bold=True, center=True)
        for i, l in enumerate(a["lines"]):
            self._words(surf, l, (r.centerx, r.y + 88 + 34 * i), 22, COL_CREAM, maxw=780, center=True)
        for i, (words, act) in enumerate(a["buttons"]):
            self._btn(surf, pygame.Rect(r.x + 28 + i * 264, r.bottom - 86, 252, 56), words, "answer", act, on=i == 0, size=21)

    def _draw_inspector(self, surf: pygame.Surface) -> None:
        insp = pygame.Rect(1366, 118, 500, 892)
        draw_panel(surf, insp, fill_rgba=(22, 20, 18, 240), border_col=(118, 104, 84), border_w=2, radius=16)
        deck = self.deck(self.selected_deck_key)
        facs = (deck.get("factions") or [deck["faction"]])[:2]
        x, w = insp.x + 28, insp.w - 56
        for i, f in enumerate(facs):
            pygame.draw.rect(surf, self._faction_colour(f), (x + i * (w // len(facs)), insp.y + 26, w // len(facs), 6), border_radius=3)
        self._words(surf, self.label(self.selected_deck_key), (x, insp.y + 40), 32, COL_CREAM, bold=True, maxw=w)
        self._words(surf, " and ".join("%s (%s)" % (self.factions[f].get("resource", ""), self.factions[f].get("basic_name", "")) for f in facs if f in self.factions), (x, insp.y + 86), 20, COL_GOLD, maxw=w)
        blurb = " ".join(PLAYS_BLURB.get(f, "") for f in facs) if len(facs) == 1 else ""
        y = insp.y + 118
        for line in wrap_lines(blurb, self.fonts.get(19), w, max_lines=2):
            self._words(surf, line, (x, y), 19, COL_CREAM)
            y += 25
        y = insp.y + 176
        vc = deck.get("vault_chosen") or []
        px = x
        for words in ("%d main" % len(deck.get("main", [])), "%d Citadel" % len(deck.get("citadel", {})), "%d Stockpile, 3 rolled" % len(vc)):
            f = self.fonts.get(17, bold=True)
            pr = pygame.Rect(px, y, f.size(words)[0] + 22, 32)
            pygame.draw.rect(surf, COL_PARCHMENT, pr, border_radius=8)
            self._words(surf, words, (pr.x + 11, pr.y + 5), 17, COL_SOOT, bold=True)
            px += pr.w + 10
        y += 46
        self._words(surf, "The Citadel", (x, y), 22, COL_CREAM, bold=True)
        y += 32
        cit = dict(deck.get("citadel", {}), gate=deck.get("gate"), well=deck.get("well"))
        for label, slot in (("Chief", "chief"), ("Lieutenant", "lieutenant"), ("Warden", "warden"), ("Icon", "icon"), ("Relics", "relic1"), ("", "relic2"), ("Kit", "kit"), ("Rig", "rig"),
                            ("Banners", "banner1"), ("", "banner2"), ("Gate", "gate"), ("Well", "well")):
            c = self.cards.get(cit.get(slot))
            self._words(surf, label, (x, y), 17, COL_GOLD, bold=True)
            self._words(surf, c["name"] if c else "None", (x + 122, y), 17, COL_CREAM, maxw=w - 122)
            y += 25
        y += 12
        self._words(surf, "What its cards cost", (x, y), 20, COL_CREAM, bold=True)
        y += 32
        curve = self._deck_curve(self.selected_deck_key)
        chart = 92
        for i, n in enumerate(curve):
            bx, bh = x + 6 + i * 62, int(n / max(1, max(curve)) * (chart - 24))
            pygame.draw.rect(surf, COL_DARK_TRACK, (bx, y, 46, chart), border_radius=5)
            if bh:
                pygame.draw.rect(surf, COL_GOLD, (bx, y + chart - bh, 46, bh), border_radius=5)
            self._words(surf, n, (bx + 23, max(y + 1, y + chart - bh - 21)), 16, COL_CREAM, bold=True, center=True)
            self._words(surf, "6+" if i == 6 else i, (bx + 23, y + chart + 3), 16, COL_CREAM, bold=True, center=True)
        play_r = pygame.Rect(x, insp.bottom - 134, w, 62)
        draw_gold_button(surf, play_r, "Play this deck", "", self.fonts, hovered=play_r.collidepoint(self._hover_pos), radius=12, title_size=26)
        self._hitboxes.append((play_r, "play", None))
        third = (w - 20) // 3
        rival = self.rival_key == self.selected_deck_key
        for i, (words, kind, payload) in enumerate((("Its cards", "browse_faction", facs[0]), ("Your rival" if rival else "As my rival", "set_rival", None if rival else self.selected_deck_key), ("Change it", "builder", self.selected_deck_key))):
            self._btn(surf, pygame.Rect(x + i * (third + 10), insp.bottom - 60, third, 44), words, kind, payload, on=rival and kind == "set_rival", size=18)

    def _chalk(self, surf: pygame.Surface, n: int, x: int, y: int) -> None:
        """n as chalk marks, five to a bundle; from sixteen on, a number."""
        if n > 15:
            self._words(surf, n, (x, y), 28, COL_CREAM, bold=True)
            return
        for i in range(n):
            q, j = divmod(i, 5)
            a = x + q * 42
            s, e = ((a - 4, y + 32), (a + 32, y + 7)) if j == 4 else ((a + j * 8 + (i * 7 + q) % 3 - 1, y + 3 + i * 5 % 4), (a + j * 8, y + 36 - i * 3 % 4))
            pygame.draw.line(surf, COL_CREAM, s, e, 3)


# ---------------------------------------------------------------------------
# Standalone Runner & Screenshot Exporter
# ---------------------------------------------------------------------------

def render_shots(out_dir: str) -> List[str]:
    """Render Home, Deck Shelf, and Card Collection at 1920x1080 and 1280x720."""
    os.makedirs(out_dir, exist_ok=True)
    pygame.init()
    # Create a real display (works under xvfb-run or desktop) so convert()/convert_alpha() succeed.
    pygame.display.set_mode((BASE_W, BASE_H))
    fx = FX.TableFX(init_mixer=False)
    screen = HomeScreen(fx=fx)

    saved: List[str] = []
    views = [
        ("home", "home"),
        ("decks", "decks"),
        ("cards", "cards"),
        ("story", "story"),
        ("wall", "wall"),
    ]
    for tab_id, slug in views:
        screen.set_tab(tab_id)
        screen.draw()

        p_1080 = os.path.join(out_dir, f"table2_{slug}_1920x1080.png")
        pygame.image.save(screen.canvas, p_1080)
        saved.append(p_1080)

        surf_720 = pygame.Surface((1280, 720))
        screen.render_to_window(surf_720)
        p_720 = os.path.join(out_dir, f"table2_{slug}_1280x720.png")
        pygame.image.save(surf_720, p_720)
        saved.append(p_720)

    pygame.quit()
    return saved


def fit_window_size(margin_w: int = 40, margin_h: int = 100) -> Tuple[int, int]:
    """Largest 16:9 window that fits cleanly inside the current desktop (1280x720 & 150% DPI safe)."""
    try:
        dw, dh = pygame.display.get_desktop_sizes()[0]
    except Exception:
        return (1280, 720)
    k = min(1.0, (dw - margin_w) / BASE_W, (dh - margin_h) / BASE_H)
    if k <= 0.25:
        return (1024, 576)
    return (max(640, int(BASE_W * k)), max(360, int(BASE_H * k)))


def run_interactive() -> None:
    pygame.init()
    pygame.display.set_caption("RADFALL: the Card Game - Home Preview")
    size0 = fit_window_size()
    win = pygame.display.set_mode(size0, pygame.RESIZABLE)
    full = False
    fx = FX.TableFX(init_mixer=True)
    screen = HomeScreen(fx=fx)
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                full = not full
                win = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if full else pygame.display.set_mode(size0, pygame.RESIZABLE)
            elif ev.type == pygame.VIDEORESIZE and not full:
                win = pygame.display.set_mode((max(640, ev.w), max(360, ev.h)), pygame.RESIZABLE)
            else:
                act = screen.handle_event(ev, win.get_size())
                if act is not None:
                    print("Action:", act)
        screen.update(dt)
        screen.draw(win)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    if "--shots" in sys.argv:
        idx = sys.argv.index("--shots")
        target_dir = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else os.path.join(ROOT, "shots_home")
        paths = render_shots(target_dir)
        for p in paths:
            print("Saved:", p)
    else:
        run_interactive()
