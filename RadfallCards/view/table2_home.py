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

# Sample jobs matching RADFALL_home_DOC_v1.jpg (ready for Step 6 live wiring).
DEFAULT_JOBS = [
    {"title": "Win a fight with a Rig", "have": 2, "need": 3, "reward": "50 Caps"},
    {"title": "Play 10 Sites", "have": 7, "need": 10, "reward": "a Lens card"},
    {"title": "Finish a story chapter", "have": 0, "need": 1, "reward": "a new table"},
]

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
                f = pygame.font.Font(path, size)
                if bold and path == self._reg_path:
                    f.set_bold(True)
            except Exception:
                f = pygame.font.Font(None, size)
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
        caps: int = 340,
        jobs: Optional[List[Dict[str, Any]]] = None,
        story_chapter_index: int = 2,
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
        self.caps = caps
        self.jobs = jobs if jobs is not None else list(DEFAULT_JOBS)
        self.story_chapter_index = story_chapter_index

        self.fonts = FontRack()
        self.canvas = pygame.Surface((BASE_W, BASE_H))
        self.active_tab = "home"
        self.selected_deck_key = "glass" if "glass" in self.decks else next(iter(self.decks))
        self.last_played_deck_key = self.selected_deck_key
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
        deck = self.decks[deck_key]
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
        deck = self.decks[deck_key]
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
            return None

        if event.type == pygame.KEYDOWN:
            if self.fx is not None:
                self.fx.handle_key(event.key)
            if event.key == pygame.K_ESCAPE and self.show_diff_menu:
                self.show_diff_menu = False
                return None
            if self.active_tab == "cards":
                total_pages = max(1, math.ceil(len(self._filtered_cards) / self.cards_per_page))
                if event.key == pygame.K_RIGHT and self.cards_page + 1 < total_pages:
                    self.cards_page += 1
                    if self.fx:
                        self.fx.play("page")
                elif event.key == pygame.K_LEFT and self.cards_page > 0:
                    self.cards_page -= 1
                    if self.fx:
                        self.fx.play("page")
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.window_to_logical(event.pos, win_size)
            self._hover_pos = pos
            for rect, kind, payload in reversed(self._hitboxes):
                if rect.collidepoint(pos):
                    return self._activate(kind, payload)
            if self.show_diff_menu:
                self.show_diff_menu = False
        return None

    def _activate(self, kind: str, payload: Any) -> Optional[Dict[str, Any]]:
        if kind == "tab":
            self.set_tab(payload)
            return None
        if kind == "select_deck":
            self.selected_deck_key = payload
            if self.fx:
                self.fx.play("click")
            return None
        if kind == "play":
            if self.fx:
                self.fx.play("bell")
            return {
                "action": "play",
                "deck_key": self.selected_deck_key,
                "difficulty": DIFFICULTIES[self.difficulty_idx][0],
            }
        if kind == "toggle_diff":
            self.show_diff_menu = not self.show_diff_menu
            if self.fx:
                self.fx.play("click")
            return None
        if kind == "pick_diff":
            self.difficulty_idx = int(payload)
            self.show_diff_menu = False
            if self.fx:
                self.fx.play("click")
            return None
        if kind == "story_go":
            if self.fx:
                self.fx.play("bell")
            return {"action": "story", "chapter": self.story_chapter_index + 1}
        if kind == "browse_faction":
            self.filter_faction = payload
            self.filter_kind = "All"
            self._rebuild_card_filter()
            self.set_tab("cards")
            return None
        if kind == "filter_faction":
            self.filter_faction = payload
            self._rebuild_card_filter()
            if self.fx:
                self.fx.play("click")
            return None
        if kind == "filter_kind":
            self.filter_kind = payload
            self._rebuild_card_filter()
            if self.fx:
                self.fx.play("click")
            return None
        if kind == "page_prev":
            if self.cards_page > 0:
                self.cards_page -= 1
                if self.fx:
                    self.fx.play("page")
            return None
        if kind == "page_next":
            total_pages = max(1, math.ceil(len(self._filtered_cards) / self.cards_per_page))
            if self.cards_page + 1 < total_pages:
                self.cards_page += 1
                if self.fx:
                    self.fx.play("page")
            return None
        if kind == "select_card":
            self.selected_card_id = payload
            if self.fx:
                self.fx.play("click")
            return None
        return None

    # -- Drawing --

    def draw(self, target: Optional[pygame.Surface] = None) -> pygame.Surface:
        """Render the current tab at 1920x1080 onto self.canvas (and optionally blit to target)."""
        self._hitboxes = []
        surf = self.canvas

        if self.active_tab == "home":
            self._draw_home(surf)
        elif self.active_tab == "decks":
            self._draw_decks(surf)
        elif self.active_tab == "cards":
            self._draw_cards(surf)
        elif self.active_tab == "story":
            self._draw_story(surf)
        elif self.active_tab == "wall":
            self._draw_wall(surf)

        self._draw_topbar(surf)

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

        # Logo on left
        logo_im = D.logo(50)
        if logo_im is not None:
            surf.blit(logo_im, (44, 19))
        else:
            ft = self.fonts.get(44, bold=True)
            surf.blit(ft.render("RADFALL", True, (186, 68, 52)), (44, 18))

        # Navigation tabs
        x = 332
        f_nav = self.fonts.get(25, bold=True)
        for tab_id, label in TABS:
            active = tab_id == self.active_tab
            txt_col = COL_CREAM if active else COL_MUTED
            ts = f_nav.render(label, True, txt_col)
            rect = pygame.Rect(x - 10, 18, ts.get_width() + 20, 56)
            hovered = rect.collidepoint(self._hover_pos)
            if hovered and not active:
                ts = f_nav.render(label, True, COL_CREAM)
            surf.blit(ts, (x, 29))
            if active:
                pygame.draw.rect(surf, COL_GOLD, (x, 66, ts.get_width(), 4), border_radius=2)
            self._hitboxes.append((rect, "tab", tab_id))
            x += ts.get_width() + 46

        # Right-hand Caps counter (plus subtle audio state if muted/paused)
        f_caps = self.fonts.get(26, bold=True)
        caps_txt = f"{self.caps} Caps"
        cs = f_caps.render(caps_txt, True, COL_GOLD)
        surf.blit(cs, (BASE_W - 48 - cs.get_width(), 28))

        if self.fx is not None and (self.fx.muted or self.fx.paused):
            tag = "Muted" if self.fx.muted else "Paused"
            f_tag = self.fonts.get(18, bold=False)
            ts = f_tag.render(tag, True, COL_MUTED)
            surf.blit(ts, (BASE_W - 48 - cs.get_width() - 28 - ts.get_width(), 34))

    # -- Tab 1: Home (matching RADFALL_home_DOC_v1.jpg) --

    def _draw_home(self, surf: pygame.Surface) -> None:
        surf.blit(self._backdrop("vista_gate", dim_cap=195), (0, 0))

        # Left-upper Story Hero
        ch_num = self.story_chapter_index + 1
        hero_title = f"The story, chapter {ch_num}"
        hero_blurb = "Bramwel wants the bridge. You want what is under it."
        chapters = self.story.get("chapters")
        if isinstance(chapters, dict):
            order = self.story.get("order") or []
            if 0 <= self.story_chapter_index < len(order):
                ckey = order[self.story_chapter_index]
                cdata = chapters.get(ckey) or {}
                if ch_num != 3 and cdata.get("hook"):
                    hero_blurb = str(cdata["hook"]).replace("!", ".")

        f_hero = self.fonts.get(62, bold=True)
        f_sub = self.fonts.get(26, bold=False)
        # Subtle drop shadow for outdoor readability
        surf.blit(f_hero.render(hero_title, True, (12, 10, 8)), (62, 174))
        surf.blit(f_hero.render(hero_title, True, (244, 212, 128)), (60, 172))
        surf.blit(f_sub.render(hero_blurb, True, (12, 10, 8)), (62, 252))
        surf.blit(f_sub.render(hero_blurb, True, COL_CREAM), (60, 250))

        go_rect = pygame.Rect(60, 304, 132, 54)
        go_hover = go_rect.collidepoint(self._hover_pos)
        draw_panel(
            surf,
            go_rect,
            fill_rgba=(36, 32, 26, 230) if go_hover else (22, 20, 18, 210),
            border_col=COL_GOLD,
            border_w=2,
            radius=10,
        )
        f_btn = self.fonts.get(24, bold=True)
        gs = f_btn.render("Go on", True, COL_CREAM)
        surf.blit(gs, (go_rect.centerx - gs.get_width() // 2, go_rect.centery - gs.get_height() // 2))
        self._hitboxes.append((go_rect, "story_go", None))

        # Right-upper Jobs Panel
        jobs_rect = pygame.Rect(1418, 148, 464, 366)
        draw_panel(surf, jobs_rect, fill_rgba=(20, 18, 17, 224), border_col=(104, 92, 76), border_w=2, radius=14)
        f_jhead = self.fonts.get(28, bold=True)
        surf.blit(f_jhead.render("Jobs on the board", True, COL_CREAM), (jobs_rect.x + 26, jobs_rect.y + 24))

        f_jname = self.fonts.get(21, bold=True)
        f_jprog = self.fonts.get(20, bold=False)
        f_jrew = self.fonts.get(20, bold=False)
        jy = jobs_rect.y + 82
        for job in self.jobs[:3]:
            title_s = f_jname.render(job["title"], True, COL_CREAM)
            prog_s = f_jprog.render(f"{job['have']} of {job['need']}", True, COL_CREAM)
            rew_s = f_jrew.render(job["reward"], True, COL_TEAL)

            surf.blit(title_s, (jobs_rect.x + 26, jy))
            surf.blit(prog_s, (jobs_rect.right - 26 - prog_s.get_width(), jy + 1))

            bar_x = jobs_rect.x + 26
            bar_y = jy + 36
            bar_w = jobs_rect.w - 52 - max(100, rew_s.get_width() + 18)
            bar_h = 10
            pygame.draw.rect(surf, COL_DARK_TRACK, (bar_x, bar_y, bar_w, bar_h), border_radius=5)
            frac = max(0.0, min(1.0, job["have"] / max(1, job["need"])))
            if frac > 0.0:
                pygame.draw.rect(surf, COL_GOLD, (bar_x, bar_y, max(10, int(bar_w * frac)), bar_h), border_radius=5)
            surf.blit(rew_s, (jobs_rect.right - 26 - rew_s.get_width(), bar_y - 7))
            jy += 82

        f_jfoot = self.fonts.get(19, bold=False)
        surf.blit(f_jfoot.render("Jobs wait for you. They never run out.", True, COL_MUTED), (jobs_rect.x + 26, jobs_rect.bottom - 42))

        # Bottom-left Deck Shelf (4 featured decks + Build a deck slot)
        shelf_keys = [k for k in FEATURED_DECK_ORDER if k in self.decks]
        if len(shelf_keys) < 4:
            for k in self.decks:
                if k not in shelf_keys and len(shelf_keys) < 4:
                    shelf_keys.append(k)

        card_w, card_h = 236, 342
        gap = 22
        start_x, start_y = 60, 642
        f_dname = self.fonts.get(27, bold=True)
        f_dsub = self.fonts.get(18, bold=False)

        for idx, dkey in enumerate(shelf_keys):
            dx = start_x + idx * (card_w + gap)
            rect = pygame.Rect(dx, start_y, card_w, card_h)
            selected = dkey == self.selected_deck_key
            hovered = rect.collidepoint(self._hover_pos)
            lift = -8 if (hovered and not selected) else 0
            draw_rect = rect.move(0, lift)

            port = self._deck_portrait(dkey, card_w, card_h, radius=14)
            surf.blit(port, draw_rect.topleft)

            if selected:
                pygame.draw.rect(surf, COL_GOLD, draw_rect.inflate(4, 4), width=3, border_radius=16)
            else:
                border_c = (176, 154, 118) if hovered else (96, 88, 76)
                pygame.draw.rect(surf, border_c, draw_rect, width=2, border_radius=14)

            fac_label = self.decks[dkey].get("faction", dkey)
            ns = f_dname.render(fac_label, True, COL_CREAM)
            sub_y = draw_rect.bottom - 34
            if dkey == self.last_played_deck_key:
                surf.blit(ns, (draw_rect.x + 18, sub_y - ns.get_height() - 2))
                ss = f_dsub.render("last played", True, COL_GOLD if selected else COL_MUTED)
                surf.blit(ss, (draw_rect.x + 18, sub_y))
            else:
                surf.blit(ns, (draw_rect.x + 18, draw_rect.bottom - ns.get_height() - 20))

            self._hitboxes.append((rect, "select_deck", dkey))

        # 5th slot: Build a deck
        bx = start_x + len(shelf_keys) * (card_w + gap)
        build_rect = pygame.Rect(bx, start_y, card_w, card_h)
        b_hover = build_rect.collidepoint(self._hover_pos)
        draw_panel(
            surf,
            build_rect,
            fill_rgba=(32, 29, 25, 224) if b_hover else (20, 19, 18, 208),
            border_col=(0, 0, 0),
            border_w=0,
            radius=14,
        )
        draw_dashed_rect(surf, build_rect.inflate(-4, -4), COL_GOLD if b_hover else (112, 102, 88), dash=12, gap=8, width=2)
        f_build = self.fonts.get(25, bold=True)
        bs = f_build.render("Build a deck", True, COL_CREAM)
        surf.blit(bs, (build_rect.centerx - bs.get_width() // 2, build_rect.centery - bs.get_height() // 2))
        self._hitboxes.append((build_rect, "tab", "decks"))

        # Bottom-right Play CTA block
        sel_fac = self.decks[self.selected_deck_key].get("faction", self.selected_deck_key)
        diff_label = DIFFICULTIES[self.difficulty_idx][1]
        play_rect = pygame.Rect(1554, 798, 328, 138)
        draw_gold_button(
            surf,
            play_rect,
            "Play",
            f"{diff_label}, with {sel_fac}",
            self.fonts,
            hovered=play_rect.collidepoint(self._hover_pos),
            radius=14,
            title_size=54,
        )
        self._hitboxes.append((play_rect, "play", None))

        mode_rect = pygame.Rect(1554, 952, 328, 52)
        m_hover = mode_rect.collidepoint(self._hover_pos)
        draw_panel(
            surf,
            mode_rect,
            fill_rgba=(38, 34, 28, 232) if m_hover else (22, 20, 18, 218),
            border_col=COL_GOLD if m_hover else (126, 114, 94),
            border_w=2,
            radius=10,
        )
        f_mode = self.fonts.get(21, bold=False)
        ms = f_mode.render("Change the way you play", True, COL_CREAM)
        surf.blit(ms, (mode_rect.centerx - ms.get_width() // 2, mode_rect.centery - ms.get_height() // 2))
        self._hitboxes.append((mode_rect, "toggle_diff", None))

        # Inline difficulty chooser popover
        if self.show_diff_menu:
            pop = pygame.Rect(1426, 566, 456, 218)
            draw_panel(surf, pop, fill_rgba=(22, 20, 18, 246), border_col=COL_GOLD, border_w=2, radius=12)
            f_dt = self.fonts.get(22, bold=True)
            f_dd = self.fonts.get(17, bold=False)
            for idx, (_, label, desc) in enumerate(DIFFICULTIES):
                row = pygame.Rect(pop.x + 12, pop.y + 12 + idx * 66, pop.w - 24, 58)
                active = idx == self.difficulty_idx
                if active:
                    pygame.draw.rect(surf, COL_GOLD, row, border_radius=8)
                    surf.blit(f_dt.render(label, True, COL_SOOT), (row.x + 14, row.y + 6))
                    surf.blit(f_dd.render(desc, True, COL_SOOT_SOFT), (row.x + 14, row.y + 33))
                else:
                    pygame.draw.rect(surf, (38, 34, 30), row, border_radius=8)
                    surf.blit(f_dt.render(label, True, COL_CREAM), (row.x + 14, row.y + 6))
                    surf.blit(f_dd.render(desc, True, COL_MUTED), (row.x + 14, row.y + 33))
                self._hitboxes.append((row, "pick_diff", idx))

    # -- Tab 2: Decks (Full 8-Faction Deck Shelf + Inspector) --

    def _draw_decks(self, surf: pygame.Surface) -> None:
        surf.blit(self._backdrop("vista_spire", dim_cap=110), (0, 0))

        f_head = self.fonts.get(40, bold=True)
        f_sub = self.fonts.get(21, bold=False)
        surf.blit(f_head.render("Deck shelf", True, COL_CREAM), (56, 114))
        surf.blit(
            f_sub.render("Eight faction starter decks from the basin. Pick one to inspect its Citadel and Site curve.", True, COL_MUTED),
            (56, 166),
        )

        # 4x2 deck grid on the left
        ordered = [k for k in ALL_DECK_ORDER if k in self.decks] + [k for k in self.decks if k not in ALL_DECK_ORDER]
        cols_n = 4
        card_w, card_h = 296, 384
        gap_x, gap_y = 24, 24
        grid_x, grid_y = 56, 218

        f_name = self.fonts.get(26, bold=True)
        f_res = self.fonts.get(18, bold=False)

        for idx, dkey in enumerate(ordered[:8]):
            col_i, row_i = idx % cols_n, idx // cols_n
            rect = pygame.Rect(grid_x + col_i * (card_w + gap_x), grid_y + row_i * (card_h + gap_y), card_w, card_h)
            selected = dkey == self.selected_deck_key
            hovered = rect.collidepoint(self._hover_pos)

            port = self._deck_portrait(dkey, card_w, card_h, radius=14)
            surf.blit(port, rect.topleft)

            fac_name = self.decks[dkey].get("faction", dkey)
            fcol = self._faction_colour(fac_name)
            # Top faction color accent bar
            pygame.draw.rect(surf, fcol, (rect.x + 14, rect.y + 12, 64, 6), border_radius=3)

            if selected:
                pygame.draw.rect(surf, COL_GOLD, rect.inflate(4, 4), width=3, border_radius=16)
            else:
                pygame.draw.rect(surf, (176, 156, 120) if hovered else (96, 88, 76), rect, width=2, border_radius=14)

            res = self.factions.get(fac_name, {}).get("resource", "")
            ns = f_name.render(fac_name, True, COL_CREAM)
            rs = f_res.render(f"Resource: {res}  |  60 cards", True, COL_GOLD if selected else COL_MUTED)
            surf.blit(ns, (rect.x + 18, rect.bottom - 68))
            surf.blit(rs, (rect.x + 18, rect.bottom - 34))

            self._hitboxes.append((rect, "select_deck", dkey))

        # Right Inspector Panel
        insp = pygame.Rect(1366, 118, 500, 892)
        draw_panel(surf, insp, fill_rgba=(22, 20, 18, 236), border_col=(118, 104, 84), border_w=2, radius=16)

        deck = self.decks[self.selected_deck_key]
        fac_name = deck.get("faction", self.selected_deck_key)
        finfo = self.factions.get(fac_name, {})
        fcol = self._faction_colour(fac_name)

        pygame.draw.rect(surf, fcol, (insp.x + 28, insp.y + 26, insp.w - 56, 6), border_radius=3)
        surf.blit(self.fonts.get(34, bold=True).render(fac_name, True, COL_CREAM), (insp.x + 28, insp.y + 44))
        surf.blit(
            self.fonts.get(20, bold=False).render(
                f"{deck.get('name', '')}  |  {finfo.get('resource', '')} ({finfo.get('basic_name', '')})",
                True,
                COL_GOLD,
            ),
            (insp.x + 28, insp.y + 88),
        )

        # Playstyle blurb
        blurb = PLAYS_BLURB.get(fac_name, finfo.get("plays", ""))
        y = insp.y + 126
        for line in wrap_lines(blurb, self.fonts.get(20), insp.w - 56, max_lines=2):
            surf.blit(self.fonts.get(20).render(line, True, COL_MUTED), (insp.x + 28, y))
            y += 26

        # Deck counts pill row (parchment pill with dark text)
        y += 10
        vc = deck.get("vault_chosen", [])
        vc_count = len(vc) if isinstance(vc, (list, tuple, set)) else int(vc or 0)
        pills = [
            f"{len(deck.get('main', []))} Main",
            f"{len(deck.get('citadel', {}))} Citadel",
            f"{vc_count} Stockpile",
        ]
        px = insp.x + 28
        f_pill = self.fonts.get(18, bold=True)
        for ptxt in pills:
            ps = f_pill.render(ptxt, True, COL_SOOT)
            pr = pygame.Rect(px, y, ps.get_width() + 24, 34)
            pygame.draw.rect(surf, COL_PARCHMENT, pr, border_radius=8)
            surf.blit(ps, (pr.x + 12, pr.y + 6))
            px += pr.w + 12

        # Citadel Roster
        y += 54
        surf.blit(self.fonts.get(22, bold=True).render("Citadel roster", True, COL_CREAM), (insp.x + 28, y))
        y += 34
        citadel = deck.get("citadel", {})
        slots = [
            ("Chief", "chief"),
            ("Lieutenant", "lieutenant"),
            ("Warden", "warden"),
            ("Icon", "icon"),
            ("Relic 1", "relic1"),
            ("Relic 2", "relic2"),
            ("Kit", "kit"),
            ("Rig", "rig"),
        ]
        f_slot = self.fonts.get(18, bold=True)
        f_val = self.fonts.get(18, bold=False)
        for label, skey in slots:
            cid = citadel.get(skey)
            cname = self.cards[cid]["name"] if cid in self.cards else "-"
            if len(cname) > 30:
                cname = cname[:28] + "..."
            surf.blit(f_slot.render(label, True, COL_GOLD), (insp.x + 28, y))
            surf.blit(f_val.render(cname, True, COL_CREAM), (insp.x + 150, y))
            y += 29

        # Cost Curve Chart
        y += 18
        surf.blit(self.fonts.get(22, bold=True).render("Site cost curve", True, COL_CREAM), (insp.x + 28, y))
        y += 36
        curve = self._deck_curve(self.selected_deck_key)
        max_c = max(1, max(curve))
        chart_h = 110
        bar_w = 46
        bar_gap = 16
        bx0 = insp.x + 34
        f_num = self.fonts.get(17, bold=True)
        for i, cnt in enumerate(curve):
            bx = bx0 + i * (bar_w + bar_gap)
            bh = int((cnt / max_c) * (chart_h - 24))
            by = y + chart_h - bh
            pygame.draw.rect(surf, COL_DARK_TRACK, (bx, y, bar_w, chart_h), border_radius=5)
            if bh > 0:
                pygame.draw.rect(surf, COL_GOLD, (bx, by, bar_w, bh), border_radius=5)
            cs = f_num.render(str(cnt), True, COL_CREAM)
            surf.blit(cs, (bx + bar_w // 2 - cs.get_width() // 2, max(y + 2, by - 22)))
            lbl = "6+" if i == 6 else str(i)
            ls = f_num.render(lbl, True, COL_MUTED)
            surf.blit(ls, (bx + bar_w // 2 - ls.get_width() // 2, y + chart_h + 6))

        # Action Buttons
        play_r = pygame.Rect(insp.x + 28, insp.bottom - 146, insp.w - 56, 68)
        draw_gold_button(
            surf,
            play_r,
            "Play this deck",
            "",
            self.fonts,
            hovered=play_r.collidepoint(self._hover_pos),
            radius=12,
            title_size=28,
        )
        self._hitboxes.append((play_r, "play", None))

        browse_r = pygame.Rect(insp.x + 28, insp.bottom - 66, insp.w - 56, 46)
        bhov = browse_r.collidepoint(self._hover_pos)
        draw_panel(
            surf,
            browse_r,
            fill_rgba=(38, 34, 28, 230) if bhov else (26, 24, 21, 220),
            border_col=COL_GOLD if bhov else COL_PANEL_BORDER,
            border_w=2,
            radius=10,
        )
        bs = self.fonts.get(20, bold=True).render(f"Browse {fac_name} cards", True, COL_CREAM)
        surf.blit(bs, (browse_r.centerx - bs.get_width() // 2, browse_r.centery - bs.get_height() // 2))
        self._hitboxes.append((browse_r, "browse_faction", fac_name))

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
        surf.blit(self.fonts.get(44, bold=True).render("The story", True, COL_CREAM), (60, 122))
        intro = self.story.get("intro") or []
        y = 186
        for para in intro[:2]:
            for ln in wrap_lines(str(para).replace("!", "."), self.fonts.get(22), 1200, max_lines=3):
                surf.blit(self.fonts.get(22).render(ln, True, COL_MUTED), (60, y))
                y += 30
            y += 12

        order = self.story.get("order") or []
        chapters = self.story.get("chapters") or {}
        cx, cy = 60, 340
        cw, ch = 430, 146
        for idx, ckey in enumerate(order[:8]):
            col_i, row_i = idx % 4, idx // 4
            rect = pygame.Rect(cx + col_i * (cw + 26), cy + row_i * (ch + 24), cw, ch)
            active = idx == self.story_chapter_index
            draw_panel(
                surf,
                rect,
                fill_rgba=(28, 25, 22, 232),
                border_col=COL_GOLD if active else COL_PANEL_BORDER,
                border_w=2 if active else 1,
                radius=12,
            )
            cdata = chapters.get(ckey, {}) if isinstance(chapters, dict) else {}
            title = cdata.get("title") or ckey.title()
            surf.blit(self.fonts.get(18, bold=True).render(f"Chapter {idx + 1}", True, COL_GOLD), (rect.x + 18, rect.y + 16))
            surf.blit(self.fonts.get(24, bold=True).render(str(title), True, COL_CREAM), (rect.x + 18, rect.y + 44))
            fac_title = self.decks.get(ckey, {}).get("faction", ckey)
            surf.blit(self.fonts.get(18).render(f"Rival: {fac_title}", True, COL_MUTED), (rect.x + 18, rect.y + 84))

        go_r = pygame.Rect(60, 720, 320, 76)
        draw_gold_button(surf, go_r, f"Play chapter {self.story_chapter_index + 1}", "", self.fonts, hovered=go_r.collidepoint(self._hover_pos), title_size=28)
        self._hitboxes.append((go_r, "story_go", None))

    # -- Tab 5: The wall --

    def _draw_wall(self, surf: pygame.Surface) -> None:
        surf.blit(self._backdrop("vista_spire", dim_cap=110), (0, 0))
        surf.blit(self.fonts.get(44, bold=True).render("The wall", True, COL_CREAM), (60, 122))
        surf.blit(
            self.fonts.get(22).render("Your games and story runs across the basin.", True, COL_MUTED),
            (60, 182),
        )
        panel = pygame.Rect(60, 240, 1800, 680)
        draw_panel(surf, panel, fill_rgba=(22, 20, 18, 232), border_col=COL_PANEL_BORDER, border_w=2, radius=16)

        games = self.wall.get("games", []) if isinstance(self.wall, dict) else []
        stories = self.wall.get("stories", []) if isinstance(self.wall, dict) else []
        surf.blit(
            self.fonts.get(28, bold=True).render(
                f"Recorded games: {len(games)}    |    Completed story runs: {len(stories)}",
                True,
                COL_GOLD,
            ),
            (panel.x + 36, panel.y + 36),
        )
        if not games:
            surf.blit(
                self.fonts.get(22).render("No games recorded yet. Pick a deck on Home and play a match to mark the wall.", True, COL_MUTED),
                (panel.x + 36, panel.y + 104),
            )
        else:
            y = panel.y + 104
            for g in games[-10:][::-1]:
                line = f"{g.get('when', '')}  |  {g.get('you', '')} vs {g.get('rival', '')}  |  {g.get('result', '')}"
                surf.blit(self.fonts.get(21).render(line, True, COL_CREAM), (panel.x + 36, y))
                y += 40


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
