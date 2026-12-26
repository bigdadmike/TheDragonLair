"""RADFALL: the Card Game - Arena-Style Table & Home (P1_GEM-736 Steps 2-5, view/table2.py).

Launched via `python view/play.py --table2` (or directly `python view/table2.py`).
The rules live untouched in radfall/engine.py; this module draws on an internal
1920x1080 canvas fitted cleanly to the desktop (1280x720 & 150% DPI safe,
RESIZABLE + F11 fullscreen), integrates card drag-to-table, live combat/block
preview arrows, large right-side waiting card, table2_fx movement/sound, and
table2_home (Home, Deck Shelf, Card Collection).
"""
import math
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
VIEW_DIR = os.path.dirname(os.path.abspath(__file__))
if VIEW_DIR not in sys.path:
    sys.path.insert(0, VIEW_DIR)

if "--shots" in sys.argv:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
elif os.name == "nt":
    try:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
os.environ.setdefault("SDL_VIDEO_CENTERED", "1")

import pygame
import dress as D
import pictures as P
import play as V
import table2_fx as FX
import table2_home as HOME
from radfall import bots as B, cards as C, coach as K, engine as E, explain as X, saves as S

TW, TH = 1920, 1080
ROAD_Y = 452


def fit_window_size(margin_w=40, margin_h=100):
    """Largest 16:9 window that fits cleanly inside the current desktop (1280x720 & 150% DPI safe)."""
    try:
        dw, dh = pygame.display.get_desktop_sizes()[0]
    except Exception:
        return (1280, 720)
    k = min(1.0, (dw - margin_w) / TW, (dh - margin_h) / TH)
    if k <= 0.25:
        return (1024, 576)
    return (max(640, int(TW * k)), max(360, int(TH * k)))

# Palette: strict contrast (dark ink on light surfaces, cream/gold only on solid dark)
DARK_BG = (16, 18, 20)
DARK_PANEL = (26, 28, 30)
DARK_BTN = (30, 30, 29)
DARK_BTN_HOT = (46, 44, 40)
DARK_BORDER = (96, 90, 78)
DARK_RED = (118, 34, 28)
DARK_RED_BORDER = (212, 108, 92)
CREAM = (242, 236, 222)
DIM_TXT = (176, 170, 156)
GOLD_TXT = (236, 196, 102)
GOLD_BTN_TOP = (236, 182, 74)
GOLD_BTN_BOT = (206, 134, 42)
GOLD_BORDER = (246, 212, 132)
CYAN_GLOW = (118, 224, 236)
AMBER_GLOW = (242, 154, 72)
RAD_GREEN = (172, 218, 76)
RAD_WARN = (242, 114, 78)
PURPLE_BADGE = (182, 128, 226)
PARCH_BG = (244, 236, 214)
PARCH_BORDER = (168, 146, 106)
DARK_INK = (26, 20, 15)
DARK_SUB = (72, 56, 38)
FREE_PILL = (236, 194, 84)
NEW_PILL = (128, 214, 206)
USE_PILL = (124, 218, 226)

NUM_KW_RE = re.compile(r"^([A-Za-z][A-Za-z -]*?)\s+(\d+)$")


def _parse_num_keywords(keywords):
    """Return {keyword_name_lower: (display_name, max_val)} for numbered keywords."""
    out = {}
    for kw in (keywords or ()):
        m = NUM_KW_RE.match(str(kw).strip())
        if m:
            name, val = m.group(1).strip(), int(m.group(2))
            key = name.lower()
            if key not in out or val > out[key][1]:
                out[key] = (name, val)
    return out


def _merged_keyword_badge(g, gear_card, survivor_perm):
    """Gamerz Fix 2: when Gear shares a numbered keyword with a Survivor, show the real max."""
    if not gear_card or not survivor_perm:
        return None
    g_kw = _parse_num_keywords(gear_card.get("keywords"))
    if not g_kw:
        return None
    s_all = list(survivor_perm.card.get("keywords") or [])
    for eq in getattr(g, "board", []):
        if eq.att == survivor_perm.uid:
            s_all.extend(eq.card.get("keywords") or [])
    s_kw = _parse_num_keywords(s_all)
    shared = []
    for k, (gname, gval) in g_kw.items():
        if k in s_kw:
            best = max(gval, s_kw[k][1])
            shared.append("%s %d (highest counts)" % (gname, best))
    return ", ".join(shared) if shared else None


def _clean_target_label(g, o, me):
    """Gamerz Fix 2: prefix Rival Chief vs Survivor and drop trailing faction names."""
    lab = o["label"].replace("(1 Rads", "(1 Rad")
    pm = g.perm(o["uid"]) if o.get("uid") is not None else None
    if pm is not None:
        p, t = g.stats(pm)
        base = pm.name.split(",")[0]
        if pm.kind == "Icon":
            return "Icon: %s (%d/%d)" % (base, p, max(0, t - pm.damage))
        if pm.kind in ("Survivor", "Rig"):
            return "Survivor: %s (%d/%d)" % (base, p, max(0, t - pm.damage))
        return "%s: %s" % (pm.kind, base)
    val = o.get("value")
    if isinstance(val, tuple) and len(val) == 2 and val[0] == "player":
        pid = val[1]
        pl = g.p[pid]
        if pid == 1 - me:
            return "Rival Chief: %s (%d)" % (pl.name, pl.life)
        return "Your Chief: %s (%d)" % (pl.name, pl.life)
    if "(the player)" in lab:
        rival = g.p[1 - me]
        if rival.name in lab:
            return "Rival Chief: %s (%d)" % (rival.name, rival.life)
        mine = g.p[me]
        return "Your Chief: %s (%d)" % (mine.name, mine.life)
    return lab


def _is_haul_prompt(d):
    if not d:
        return False
    kind = str(d.get("kind") or "").lower()
    prompt = str(d.get("prompt") or "").lower()
    if "haul" in kind or "haul" in prompt:
        return True
    opts = d.get("options") or []
    return any("leave it" in str(o.get("label") or "").lower() and "gear" in prompt for o in opts)


def _draw_arrow(surf, start, end, col, width=7, head=18):
    """Draw a crisp angled/curved combat arrow from start to end."""
    sx, sy = start
    ex, ey = end
    dx, dy = ex - sx, ey - sy
    dist = math.hypot(dx, dy)
    if dist < 8:
        return
    ux, uy = dx / dist, dy / dist
    # Slight graceful curve midpoint
    mx = (sx + ex) * 0.5 - uy * min(26.0, dist * 0.08)
    my = (sy + ey) * 0.5 + ux * min(26.0, dist * 0.08)
    pts = []
    steps = 14
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * sx + 2 * (1 - t) * t * mx + t ** 2 * ex
        y = (1 - t) ** 2 * sy + 2 * (1 - t) * t * my + t ** 2 * ey
        pts.append((int(x), int(y)))
    # Dark outline for readability over any battlefield
    pygame.draw.lines(surf, (12, 14, 16), False, pts[:-1], width + 4)
    pygame.draw.lines(surf, col, False, pts[:-1], width)
    # Arrowhead tangent from last segment
    tx = ex - pts[-2][0]
    ty = ey - pts[-2][1]
    td = math.hypot(tx, ty) or 1.0
    tx, ty = tx / td, ty / td
    px, py = -ty, tx
    tip = (int(ex), int(ey))
    left = (int(ex - tx * head + px * head * 0.62), int(ey - ty * head + py * head * 0.62))
    right = (int(ex - tx * head - px * head * 0.62), int(ey - ty * head - py * head * 0.62))
    pygame.draw.polygon(surf, (12, 14, 16), [tip, left, right], 3)
    pygame.draw.polygon(surf, col, [tip, left, right])


_BTN_CACHE = {}


def _draw_gradient_button(surf, rect, top_col, bot_col, border_col, radius=10):
    r = pygame.Rect(rect)
    key = (r.w, r.h, top_col, bot_col, radius)
    btn = _BTN_CACHE.get(key)
    if btn is None:
        if len(_BTN_CACHE) > 64:
            _BTN_CACHE.clear()
        btn = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        for y in range(r.h):
            t = y / max(1, r.h - 1)
            c = tuple(int(top_col[i] * (1 - t) + bot_col[i] * t) for i in range(3))
            pygame.draw.line(btn, c, (0, y), (r.w, y))
        mask = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, r.w, r.h), border_radius=radius)
        btn.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        _BTN_CACHE[key] = btn
    surf.blit(btn, r.topleft)
    pygame.draw.rect(surf, border_col, r, 2, border_radius=radius)


class Table2App(V.App):
    """Arena-style 1920x1080 table + home screen inheriting all modes & rules wiring from play.App."""

    def __init__(self, win_size=None):
        super().__init__()
        self.t2_flags = pygame.RESIZABLE
        target_size = win_size or fit_window_size()
        self.t2_size0 = target_size
        self.full = False
        if not V.SHOTS:
            self.win = pygame.display.set_mode(target_size, self.t2_flags)
        else:
            self.win = pygame.display.set_mode(target_size, 0)
        self.canvas = pygame.Surface((TW, TH))
        self.f2 = {
            "xs": pygame.font.Font(None, 20),
            "s": pygame.font.Font(None, 24),
            "m": pygame.font.Font(None, 30),
            "l": pygame.font.Font(None, 42),
            "xl": pygame.font.Font(None, 54),
            "life": pygame.font.Font(None, 60),
        }
        self._art_cache = {}
        self._portrait_cache = {}
        self._tile_grad_cache = {}
        self.fx = FX.TableFX(init_mixer=(not V.SHOTS))
        self.home = HOME.HomeScreen(
            cards=self.cards,
            factions=self.fac,
            decks=self.decks,
            fx=self.fx,
        )
        self.fx.play_music("title")
        self._fx_life = {}
        self._fx_uids = set()
        self._fx_turn = None
        self._fx_over = False
        self.drag = None
        self._drag_sources = []
        self._board_rects = {}
        self.log_open = False
        self.settings_open = False
        self.vault_open = False
        self.rival_cit_open = False
        self.citadel_focus = False
        self.t2_zones = []
        self.t2_hover = None
        self.t2_hover_perm = None
        self.t2_hover_spot = None
        self.t2_hover_rect = None
        self.t2_log_scroll = 0

    def _f2(self, name):
        return self.f2.get(name, self.f2["s"])

    def _txt(self, surf, s, pos, font="s", col=CREAM, maxw=None, center=False, right=False):
        f = self._f2(font)
        s = str(s)
        if maxw is not None and f.size(s)[0] > maxw:
            while len(s) > 2 and f.size(s + "...")[0] > maxw:
                s = s[:-1]
            s = s.rstrip() + "..."
        im = f.render(s, True, col)
        x, y = pos
        if center:
            x -= im.get_width() // 2
        elif right:
            x -= im.get_width()
        surf.blit(im, (int(x), int(y)))
        return im.get_size()

    def _wrap2(self, s, font, maxw):
        f = self._f2(font)
        lines = []
        for para in str(s).split("\n"):
            cur = ""
            for w in para.split():
                test = (cur + " " + w).strip()
                if f.size(test)[0] <= maxw or not cur:
                    cur = test
                else:
                    lines.append(cur)
                    cur = w
            if cur or not para:
                lines.append(cur)
        return lines

    def _art_cut(self, card, w, h, dark=None):
        key = (card["id"], w, h, dark)
        if key not in self._art_cache:
            if len(self._art_cache) > 400:
                self._art_cache.clear()
            cols = [self.colour_of({"factions": [f]}) for f in card.get("factions", [])] or [self.colour_of(card)]
            self._art_cache[key] = P.cut(card, cols, self.fids(card), max(2, w), max(2, h), dark=dark)
        return self._art_cache[key]

    def _chief_portrait(self, card, radius):
        key = (card["id"] if card else None, radius)
        if key not in self._portrait_cache:
            d = radius * 2
            out = pygame.Surface((d, d), pygame.SRCALPHA)
            if card is not None:
                pic = self._art_cut(card, d, d)
                if pic is not None:
                    out.blit(pic.convert_alpha(), (0, 0))
            else:
                out.fill((48, 44, 40, 255))
            mask = pygame.Surface((d, d), pygame.SRCALPHA)
            pygame.draw.circle(mask, (255, 255, 255, 255), (radius, radius), radius)
            out.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            self._portrait_cache[key] = out
        return self._portrait_cache[key]

    def _tile_gradient(self, w, h):
        key = (w, h)
        if key not in self._tile_grad_cache:
            g = pygame.Surface((w, h), pygame.SRCALPHA)
            top = int(h * 0.45)
            for y in range(top, h):
                a = int(218 * ((y - top) / max(1, h - top)) ** 1.15)
                pygame.draw.line(g, (12, 12, 14, a), (0, y), (w, y))
            self._tile_grad_cache[key] = g
        return self._tile_grad_cache[key]

    def _faction_id(self, pl):
        fids = pl.deckinfo.get("factions") or [pl.deckinfo.get("faction")]
        for f in fids:
            if f in self.fac:
                return self.fac[f].get("id")
        return None

    def _primary_col(self, pl):
        return self.colour_of({"factions": pl.deckinfo.get("factions") or [pl.deckinfo["faction"]]})

    def _viewport(self):
        ww, wh = max(1, self.win.get_width()), max(1, self.win.get_height())
        scale = min(ww / TW, wh / TH)
        dw, dh = max(1, int(round(TW * scale))), max(1, int(round(TH * scale)))
        ox, oy = (ww - dw) // 2, (wh - dh) // 2
        return (ox, oy, dw, dh, scale)

    def _to_table2(self, pos):
        ox, oy, _dw, _dh, scale = self._viewport()
        return (int(round((pos[0] - ox) / max(1e-6, scale))), int(round((pos[1] - oy) / max(1e-6, scale))))

    def _mpos2(self):
        return self._to_table2(pygame.mouse.get_pos())

    def to_table(self, pos):
        if self.stage in ("table", "welcome"):
            return self._to_table2(pos)
        x, y = self._to_table2(pos)
        return (int(x * V.W / TW), int(y * V.H / TH))

    def mpos(self):
        if self.stage in ("table", "welcome"):
            return self._mpos2()
        x, y = self._mpos2()
        return (int(x * V.W / TW), int(y * V.H / TH))

    def _present_surface(self, src):
        ww, wh = self.win.get_size()
        if (ww, wh) == src.get_size():
            self.win.blit(src, (0, 0))
        else:
            ox, oy, dw, dh, _sc = self._viewport()
            if ox > 0 or oy > 0:
                self.win.fill(DARK_BG)
            self.win.blit(pygame.transform.smoothscale(src, (dw, dh)), (ox, oy))
        pygame.display.flip()

    def present(self):
        if self.stage == "table":
            self._present_surface(self.canvas)
            return
        if self.stage == "welcome" and not self.hot:
            self._present_surface(self.home.canvas)
            return
        self.refit(1.5)
        self._present_surface(self.screen.surf)

    def draw(self):
        if self.stage == "welcome" and not self.hot:
            self.home.draw()
            self.present()
            return
        if self.stage != "table":
            self.refit(1.5)
            super().draw()
            return
        self.draw_table2()
        self.present()

    def _sync_fx(self, g, me, foe, foe_chief_pos, me_chief_pos):
        """Drive Step 4 TableFX (life countdown, hit shake, card slide, turn/win SFX) from engine state."""
        for pid, seat, target, pos in ((me, "you", "chief_you", me_chief_pos), (foe, "rival", "chief_rival", foe_chief_pos)):
            cur_life = g.p[pid].life
            prev = self._fx_life.get(seat)
            if prev is None:
                self.fx.set_life(seat, cur_life, animate=False, play_sound=False)
            elif prev != cur_life:
                delta = prev - cur_life
                self.fx.set_life(seat, cur_life, animate=not self.still, play_sound=True)
                if delta > 0:
                    self.fx.trigger_hit(target, intensity=min(18.0, 8.0 + delta * 1.5), damage=delta, pos=pos,
                                        sound="chief_hit" if delta >= 4 else "hit")
                else:
                    self.fx.motion.add_pop("+%d" % abs(delta), pos, color=(138, 206, 128))
            self._fx_life[seat] = cur_life

        cur_uids = {x.uid for x in g.board if x.kind not in ("Site", "Token") and x.att is None}
        if self._fx_uids and not self.still:
            new_uids = cur_uids - self._fx_uids
            if len(new_uids) <= 2:
                for uid in new_uids:
                    pm = g.perm(uid)
                    if pm is not None:
                        start = (960, TH - 110) if pm.ctrl == me else (960, 180)
                        end = (960, 560) if pm.ctrl == me else (960, 290)
                        self.fx.slide_card(str(uid), start, end, duration=0.24, sound="card_play")
        self._fx_uids = cur_uids

        turn_sig = (g.turn_no, g.phase)
        if self._fx_turn is not None and self._fx_turn != turn_sig:
            self.fx.play("turn", volume=0.55)
        self._fx_turn = turn_sig

        if g.over and not self._fx_over:
            self._fx_over = True
            self.fx.play("victory" if g.over.get("winner") == me else "defeat")
        elif not g.over:
            self._fx_over = False

    # ---------- Table2 Drawing ----------

    def _citadel_progress(self, g, me):
        """Gamerz Fix 3: compute Citadel Stands piece count + Chief damage status."""
        want = X.citadel_missing(g, me)
        if g.over or not want or any("lost for good" in w for w in want):
            return None
        r = C.RULES["citadel_stands"]
        mine = g.mine(me)
        held = lambda slot: any(x.slot == slot and x.owner == me for x in mine)
        slots = [s for s, flag in (
            ("chief", r["chief_in_play"]),
            ("lieutenant", r["lieutenant_in_play"]),
            ("warden", r["warden_in_play"]),
            ("icon", r["icon_in_play"]),
            ("relic1", r["both_own_relics"]),
            ("relic2", r["both_own_relics"]),
            ("gate", r["gate_and_well"]),
            ("well", r["gate_and_well"]),
        ) if flag]
        have_pieces = sum(1 for s in slots if held(s))
        total_pieces = len(slots)
        hits_need = int(r.get("chief_reckoning_at_least", 3) or 3)
        hits_have = g.p[1 - me].reck
        # Show when within 2 pieces of completing (or <= 3 missing items total)
        if (total_pieces - have_pieces) > 2 and len(want) > 3:
            return None
        if hits_have < hits_need:
            line = "Citadel: %d/%d - Chief needs %d unblocked" % (have_pieces, total_pieces, hits_need - hits_have)
        else:
            line = "Citadel: %d/%d - %s" % (have_pieces, total_pieces, want[0])
        return {
            "line": line,
            "detail": "%d/%d Chief damage dealt. Still needed: %s" % (hits_have, hits_need, ", ".join(want)),
            "hits_have": hits_have,
            "hits_need": hits_need,
            "want": want,
        }

    def draw_table2(self):
        g = self.g
        d = g.pending
        me = self.viewer
        foe = 1 - me
        surf = self.canvas
        self.t2_zones = []
        self.zones = []
        self.rows_at = []

        # 1. Background: faction battlefield art -> glass fallback
        near_col = self._primary_col(g.p[me])
        far_col = self._primary_col(g.p[foe])
        fid = self._faction_id(g.p[me])
        bg = None
        if hasattr(D, "ground"):
            try:
                bg = D.ground(TW, TH, g.act(g.round_no()), near_col, far_col, fid=fid)
            except TypeError:
                bg = D.ground(TW, TH, g.act(g.round_no()), near_col, far_col)
        if bg is not None:
            surf.blit(bg, (0, 0))
        else:
            surf.fill(DARK_BG)

        # Subtle dark vignette along top/bottom for crisp readability
        top_veil = pygame.Surface((TW, 120), pygame.SRCALPHA)
        top_veil.fill((8, 10, 12, 115))
        surf.blit(top_veil, (0, 0))
        bot_veil = pygame.Surface((TW, 180), pygame.SRCALPHA)
        bot_veil.fill((8, 10, 12, 130))
        surf.blit(bot_veil, (0, TH - 180))

        # Horizontal road dividing line across the battlefield
        pygame.draw.line(surf, (132, 110, 68), (20, ROAD_Y), (TW - 20, ROAD_Y), 2)
        pygame.draw.line(surf, (62, 52, 34), (20, ROAD_Y + 2), (TW - 20, ROAD_Y + 2), 1)

        # Gather actionable options from engine
        opts = d["options"] if d and g.p[d["pid"]].human else []
        by_uid, by_card, by_player = {}, {}, {}
        for i, o in enumerate(opts):
            if o.get("uid") is not None and o.get("tag") not in ("equip",):
                by_uid.setdefault(o["uid"], []).append(i)
            if o.get("card") is not None and o["value"] is not None and o.get("tag") in ("cast", "site", "discard", "take"):
                key = (o["value"][1], o["value"][2]) if o.get("tag") in ("cast", "site") else ("pick", o["value"])
                by_card.setdefault(key, []).append(i)
            val = o.get("value")
            if isinstance(val, tuple) and len(val) == 2 and val[0] == "player":
                by_player.setdefault(val[1], []).append(i)
        by_uid = {k: (v[0] if len(v) == 1 else tuple(v)) for k, v in by_uid.items()}
        by_card = {k: (v[0] if len(v) == 1 else tuple(v)) for k, v in by_card.items()}
        carry = {o["gear"] for o in opts if o.get("tag") == "equip"}
        asked_about = opts[0].get("attacker" if d["kind"] == "block" else "icon") if opts and d["kind"] in ("block", "at_icon") else None

        def act(i):
            if i is None:
                return None
            return ("opt", i) if isinstance(i, int) else ("sub", list(i))

        self._bound_opts = set()
        for v in by_uid.values():
            if isinstance(v, int):
                self._bound_opts.add(v)
            else:
                self._bound_opts.update(v)
        for v in by_card.values():
            if isinstance(v, int):
                self._bound_opts.add(v)
            else:
                self._bound_opts.update(v)
        for v in by_player.values():
            self._bound_opts.update(v)
        for i, o in enumerate(opts):
            if o.get("tag") == "equip" and o.get("gear") in carry:
                self._bound_opts.add(i)

        # 2. Top-Right Utility Buttons (Log, Help, Settings)
        self._drag_sources = []
        self._draw_utility_bar(surf)

        # 3. Rival Hand Backs (top-right of rival Chief)
        self._draw_rival_hand(surf, g.p[foe])

        # 4. Two Chiefs (top center & bottom center) + Step 4 FX sync
        foe_chief_pos = (960, 92)
        me_chief_pos = (960, 818)
        self._sync_fx(g, me, foe, foe_chief_pos, me_chief_pos)
        self._draw_chief_hub(surf, g, foe, foe_chief_pos, is_me=False,
                             target_opt=by_player.get(foe), d=d)
        self._draw_chief_hub(surf, g, me, me_chief_pos, is_me=True,
                             target_opt=by_player.get(me), d=d)

        # 5. Sites Stacks (rival upper-left, yours lower-left)
        self._draw_sites_stack(surf, g, foe, (268, 178))
        self._draw_sites_stack(surf, g, me, (292, 690))

        # 6. Left Dock: Citadel & Stockpile + Gamerz Fix 3 Progress Strip
        self._draw_left_dock(surf, g, me, foe, by_card, act)

        # 7. Battlefield: Two sides facing across the road + Combat Arrows
        foe_rects = self._draw_battlefield_side(surf, g, foe, is_me=False, by_uid=by_uid, carry=carry, asked_about=asked_about, d=d, act=act)
        me_rects = self._draw_battlefield_side(surf, g, me, is_me=True, by_uid=by_uid, carry=carry, asked_about=asked_about, d=d, act=act)
        all_rects = {}
        all_rects.update(foe_rects)
        all_rects.update(me_rects)
        self._board_rects = all_rects

        # Combat arrows & live hover/drag block previews (attackers -> Chief/Icon; blockers -> attackers)
        self._draw_combat_arrows(surf, g, me, foe, d, opts, all_rects, foe_chief_pos, me_chief_pos)

        # 8. Bottom Hand Fan (with hover rise + playable glow + drag-to-table)
        self._draw_hand_fan(surf, g, me, d, opts, by_card, act)

        # 9. Bottom-Right Phase Bar + ONE Big Action Button + Smaller Undo/End Button
        self._draw_action_area(surf, g, me, d, opts)

        # 10. Wenna's Tips / Combat Preview / Why-Not Callout Bubble (dark ink on parchment)
        self._draw_callout_bubble(surf, g, me, d, opts)

        # 11. Zero-orphan WAIT strip & Large Right-Side Waiting Card + Modal prompts
        if not g.over and opts:
            self._draw_wait_strip(surf, g, me, d, opts)
            self._draw_prompt_overlay(surf, g, me, d, opts)

        # 12. Hovered Card Preview (big readable frame when hovering board/citadel/stockpile)
        if not (self.drag and self.drag.get("active")):
            self._draw_hover_card(surf, g, me)

        # 12b. Step 3 Active Card Drag Overlay & Table Drop Zone + Step 4 Float Pops
        self._draw_drag_overlay(surf, g, me)
        self._draw_fx_pops(surf)

        # 13. Utility Drawers / Overlays (Log, Settings, Stockpile viewer, Rival Citadel, Help, Quit, Curtain, End)
        if self.vault_open:
            self._draw_vault_drawer(surf, g, me, by_card, act)
        if self.rival_cit_open:
            self._draw_rival_citadel_drawer(surf, g, foe)
        if self.log_open or self.recap:
            self._draw_log_drawer(surf, g)
        if self.settings_open:
            self._draw_settings_drawer(surf)
        if self.help:
            self._draw_help_overlay(surf)
        if self.ask_quit:
            self._draw_quit_overlay(surf)
        if self.curtain is not None:
            self._draw_curtain_overlay(surf, g)
        if g.over and not self.look:
            self._draw_end_overlay(surf, g)

        # Sync zones for keyboard/click resolution
        self.zones = list(self.t2_zones)

    def _draw_utility_bar(self, surf):
        bx = TW - 270
        for label, act_tuple, active in (
            ("Log", ("t2_log",), self.log_open or self.recap),
            ("Help", ("help",), self.help),
            ("Settings", ("t2_settings",), self.settings_open),
        ):
            w = 78 if label != "Settings" else 92
            r = pygame.Rect(bx, 20, w, 38)
            hot = r.collidepoint(self._mpos2()) if not V.SHOTS else False
            bg = (68, 60, 44) if active else (DARK_BTN_HOT if hot else DARK_BTN)
            pygame.draw.rect(surf, bg, r, border_radius=6)
            pygame.draw.rect(surf, GOLD_TXT if active else DARK_BORDER, r, 1, border_radius=6)
            self._txt(surf, label, (r.centerx, r.y + 10), "s", CREAM, center=True)
            self.t2_zones.append((r, act_tuple))
            bx += w + 8

    def _draw_rival_hand(self, surf, foe_pl):
        n = min(len(foe_pl.hand), 8)
        if n <= 0:
            return
        cw, ch = 82, 114
        back = D.back("main", cw, ch)
        cx = 1230
        for i in range(n):
            ang = (i - (n - 1) / 2.0) * 6.5
            x = cx + (i - (n - 1) / 2.0) * 34
            y = -34 + abs(i - (n - 1) / 2.0) * 4
            if back is not None:
                rot = pygame.transform.rotozoom(back, -ang, 1.0)
                surf.blit(rot, rot.get_rect(center=(int(x), int(y + ch // 2))))
            else:
                pygame.draw.rect(surf, (48, 44, 38), (int(x - cw // 2), int(y), cw, ch), border_radius=6)
                pygame.draw.rect(surf, DARK_BORDER, (int(x - cw // 2), int(y), cw, ch), 1, border_radius=6)

    def _draw_chief_hub(self, surf, g, pid, center, is_me, target_opt=None, d=None):
        pl = g.p[pid]
        sx_off, sy_off = self.fx.get_shake_offset("chief_you" if is_me else "chief_rival")
        cx, cy = int(center[0] + sx_off), int(center[1] + sy_off)
        rad = 56
        chief_id = pl.cit.get("chief", {}).get("id")
        chief_card = g.cards.get(chief_id) if chief_id else None

        # Targetable highlight (Gamerz Fix 2: click Chief face directly)
        hit_r = pygame.Rect(cx - rad - 10, cy - rad - 10, (rad + 10) * 2, (rad + 10) * 2 + 24)
        is_target = target_opt is not None
        chief_highlight = is_me and self.citadel_focus

        # Outer glow ring if targetable or highlighted
        if is_target or chief_highlight:
            pygame.draw.circle(surf, AMBER_GLOW if is_target else GOLD_TXT, (cx, cy), rad + 9, 4)

        # Dark backing circle
        pygame.draw.circle(surf, (22, 24, 26), (cx, cy), rad + 5)
        port = self._chief_portrait(chief_card, rad)
        surf.blit(port, (cx - rad, cy - rad))
        pygame.draw.circle(surf, GOLD_BORDER if g.turn == pid else DARK_BORDER, (cx, cy), rad + 1, 3)

        # Rads dial arc around left side of portrait (from 120 deg to 240 deg)
        arc_rect = pygame.Rect(cx - rad - 10, cy - rad - 10, (rad + 10) * 2, (rad + 10) * 2)
        a_start = math.radians(125)
        a_end = math.radians(235)
        pygame.draw.arc(surf, (44, 48, 44), arc_rect, a_start, a_end, 7)
        if pl.rads > 0:
            frac = min(1.0, pl.rads / 10.0)
            rad_col = RAD_WARN if pl.rads >= 7 else RAD_GREEN
            pygame.draw.arc(surf, rad_col, arc_rect, a_start, a_start + (a_end - a_start) * frac, 7)

        # Big Life badge overlapping bottom of portrait (Step 4 animated countdown)
        disp_life, flash, last_delta = self.fx.get_display_life("you" if is_me else "rival", fallback=pl.life)
        life_r = pygame.Rect(cx - 42, cy + rad - 18, 84, 46)
        life_bg = (68, 26, 22) if (flash > 0.1 and last_delta < 0) else (28, 54, 32) if (flash > 0.1 and last_delta > 0) else (24, 22, 20)
        pygame.draw.rect(surf, life_bg, life_r, border_radius=8)
        pygame.draw.rect(surf, RAD_WARN if disp_life <= 10 else GOLD_BORDER, life_r, 2, border_radius=8)
        self._txt(surf, str(disp_life), (life_r.centerx, life_r.y + 4), "life",
                  RAD_WARN if disp_life <= 10 else CREAM, center=True)

        # Side name + status subtitle to the left of portrait
        name_x = cx - rad - 24
        self._txt(surf, pl.name, (name_x, cy - 28), "l", CREAM, maxw=320, right=True)
        if g.over:
            win_pid = g.over.get("winner")
            sub = "draw" if win_pid is None else ("winner" if win_pid == pid else "defeated")
        elif is_me:
            if d and d["pid"] == pid:
                sub = {"main": "your turn", "attackers": "choose attackers", "at_icon": "aim at Icon",
                       "block": "choose your blocks", "respond": "your response", "mulligan": "opening hand"}.get(d["kind"], "your choice")
            else:
                sub = "waiting"
        else:
            if g.turn == pid:
                sub = "attacking" if g.phase == "fight" else "playing"
            else:
                sub = "waiting"
        self._txt(surf, sub, (name_x, cy + 12), "s", GOLD_TXT if g.turn == pid else DIM_TXT, right=True)

        # Stats to the right of portrait: Keys, Rads, Reckoning (+ Shards/Debt)
        sx = cx + rad + 22
        sy = cy - 34
        self._txt(surf, "%d Keys" % pl.keys, (sx, sy), "s", PURPLE_BADGE if pl.keys else DIM_TXT)
        sy += 24
        self._txt(surf, "Rads %d/10" % pl.rads, (sx, sy), "s", RAD_WARN if pl.rads >= 7 else RAD_GREEN)
        sy += 24
        self._txt(surf, "Reckoning %d/15" % pl.reck, (sx, sy), "s", RAD_WARN if pl.reck >= 10 else CREAM)
        extras = []
        if pl.shards:
            extras.append("Shards %d" % pl.shards)
        if pl.debt:
            extras.append("Debt %d" % pl.debt)
        if pl.echoes:
            extras.append("%s: %d" % (C.shown("Echo"), len(pl.echoes)))
        if extras:
            self._txt(surf, "  ".join(extras), (sx, sy + 24), "xs", GOLD_TXT, maxw=260)

        # Click / hover zone on Chief portrait
        if is_target:
            act_t = ("opt", target_opt[0]) if isinstance(target_opt, list) and len(target_opt) == 1 else ("sub", list(target_opt))
            self.t2_zones.append((hit_r, act_t))
        if chief_card is not None:
            self.t2_zones.append((hit_r, ("hover", chief_card, g.chief(pid), None)))

    def _draw_sites_stack(self, surf, g, pid, pos):
        sites = [x for x in g.mine(pid) if x.kind == "Site"]
        ready = sum(1 for s in sites if not s.tapped)
        total = len(sites)
        x, y = pos
        pl = g.p[pid]
        res = self.fac.get(pl.deckinfo.get("faction"), {}).get("resource", "Sites")
        col = self._primary_col(pl)

        # Fanned card outlines (like Doc's mockup)
        vis = min(max(total, 1), 5)
        cw, ch = 58, 78
        for i in range(vis):
            sx = x + i * 11
            sy = y - i * 3
            is_ready = i >= (vis - min(vis, ready)) if total else False
            fill = (32, 36, 40) if is_ready else (22, 24, 26)
            bcol = col if is_ready else (74, 70, 64)
            r = pygame.Rect(sx, sy, cw, ch)
            pygame.draw.rect(surf, fill, r, border_radius=6)
            pygame.draw.rect(surf, bcol, r, 2, border_radius=6)

        # Label next to stack
        lx = x + vis * 11 + cw + 14
        self._txt(surf, res, (lx, y + 14), "s", col if ready else DIM_TXT)
        self._txt(surf, "%d of %d ready" % (ready, total), (lx, y + 40), "s", CREAM if ready else DIM_TXT)
        if sites:
            stack_r = pygame.Rect(x, y - 15, vis * 11 + cw + 130, ch + 20)
            self.t2_zones.append((stack_r, ("hover", sites[-1].card, sites[-1], None)))

    def _draw_left_dock(self, surf, g, me, foe, by_card, act):
        pl = g.p[me]
        x0 = 20

        # Compact Rival Citadel / Stockpile button at top-left
        rc_r = pygame.Rect(x0, 20, 224, 34)
        foe_cit_left = sum(1 for slot, st in g.p[foe].cit.items() if st["state"] == "zone" and not (slot == "icon" and g.p[foe].icon_cast))
        foe_v_left = sum(1 for v in g.p[foe].vault if not v["used"])
        pygame.draw.rect(surf, DARK_BTN_HOT if self.rival_cit_open else DARK_BTN, rc_r, border_radius=6)
        pygame.draw.rect(surf, GOLD_TXT if self.rival_cit_open else DARK_BORDER, rc_r, 1, border_radius=6)
        self._txt(surf, "Rival Citadel %d  Stock %d" % (foe_cit_left, foe_v_left), (rc_r.x + 10, rc_r.y + 8), "xs", CREAM, maxw=206)
        self.t2_zones.append((rc_r, ("t2_rival_cit",)))

        # Citadel section
        cy = 344
        cit_items = []
        for slot, st in pl.cit.items():
            if st["state"] != "zone" or (slot == "icon" and pl.icon_cast):
                continue
            cit_items.append(("citadel", slot, g.cards[st["id"]]))
        for slot in ("gate", "well"):
            if pl.ground.get(slot):
                cit_items.append(("ground", slot, g.cards[pl.ground[slot]]))

        self._txt(surf, "Citadel", (x0, cy), "m", CREAM)
        self._txt(surf, "%d left" % len(cit_items), (x0 + 216, cy + 5), "xs", DIM_TXT, right=True)
        cy += 34

        # 2-column grid of square art tiles
        tw, th = 102, 86
        gap = 10
        max_show = min(len(cit_items), 6)
        for idx in range(max_show):
            zone_name, slot, card = cit_items[idx]
            col_i = idx % 2
            row_i = idx // 2
            rx = x0 + col_i * (tw + gap)
            ry = cy + row_i * (th + gap)
            r = pygame.Rect(rx, ry, tw, th)
            oi = by_card.get((zone_name, slot))
            playable = oi is not None
            pic = self._art_cut(card, tw - 4, th - 4)
            pygame.draw.rect(surf, DARK_PANEL, r, border_radius=7)
            if pic is not None:
                surf.blit(pic, (rx + 2, ry + 2))
            surf.blit(self._tile_gradient(tw - 4, th - 4), (rx + 2, ry + 2))
            bcol = CYAN_GLOW if playable else DARK_BORDER
            pygame.draw.rect(surf, bcol, r, 3 if playable else 1, border_radius=7)
            self._txt(surf, V.short_name(card), (rx + 6, ry + th - 22), "xs", CREAM, maxw=tw - 12)
            # Free Relic tag (dark ink on warm yellow pill)
            if slot in ("relic1", "relic2"):
                pr = pygame.Rect(rx + tw - 44, ry + th - 42, 40, 19)
                pygame.draw.rect(surf, FREE_PILL, pr, border_radius=4)
                self._txt(surf, "free", (pr.centerx, pr.y + 2), "xs", DARK_INK, center=True)
            elif slot == "chief" and pl.toll:
                pr = pygame.Rect(rx + 4, ry + 4, 58, 19)
                pygame.draw.rect(surf, DARK_PANEL, pr, border_radius=4)
                self._txt(surf, "Toll +%d" % pl.toll, (pr.x + 5, pr.y + 2), "xs", GOLD_TXT)
            if playable:
                self.t2_zones.append((r, act(oi)))
            self.t2_zones.append((r, ("hover", card, None, (zone_name, slot))))

        rows_used = max(1, (max_show + 1) // 2)
        ny = cy + rows_used * (th + gap) + 6

        # Gamerz Fix 3: Left-Dock Citadel Stands Progress Line
        prog = self._citadel_progress(g, me)
        self.citadel_focus = False
        if prog is not None:
            pr = pygame.Rect(x0, ny, 218, 48)
            hot = pr.collidepoint(self._mpos2()) if not V.SHOTS else False
            if hot:
                self.citadel_focus = True
            pygame.draw.rect(surf, PARCH_BG if hot else (42, 36, 24), pr, border_radius=6)
            pygame.draw.rect(surf, GOLD_BORDER, pr, 2, border_radius=6)
            lines = self._wrap2(prog["line"], "xs", 204)[:2]
            for li, ln in enumerate(lines):
                self._txt(surf, ln, (pr.x + 7, pr.y + 6 + li * 18), "xs", DARK_INK if hot else GOLD_TXT)
            if hot:
                # Hover detail pill above dock (dark ink on parchment)
                tip_r = pygame.Rect(x0, ny - 54, 340, 48)
                pygame.draw.rect(surf, PARCH_BG, tip_r, border_radius=6)
                pygame.draw.rect(surf, PARCH_BORDER, tip_r, 2, border_radius=6)
                for li, ln in enumerate(self._wrap2(prog["detail"], "xs", 324)[:2]):
                    self._txt(surf, ln, (tip_r.x + 8, tip_r.y + 6 + li * 18), "xs", DARK_INK)
            self.t2_zones.append((pr, ("t2_citadel_focus",)))
            ny += 56

        # Stockpile section
        sy = max(ny + 6, 650)
        shut = g.stockpile_shut(me)
        vault_left = [v for v in pl.vault if not v["used"]]
        vault_playable = any(by_card.get(("vault", i)) is not None for i, v in enumerate(pl.vault) if not v["used"])
        self._txt(surf, "Stockpile", (x0, sy), "m", CREAM)
        status_txt = "open" if not shut else ("opens turn 5" if g.round_no() < 5 else "shut")
        self._txt(surf, status_txt, (x0 + 216, sy + 5), "xs",
                  RAD_GREEN if not shut else DIM_TXT, right=True)
        sy += 34

        vr = pygame.Rect(x0, sy, 214, 128)
        bw, bh = 86, 118
        vback = D.back("vault", bw, bh)
        for k in range(min(3, max(1, len(vault_left)))):
            vx = x0 + k * 14
            if vback is not None:
                surf.blit(vback, (vx, sy + 4))
            else:
                pygame.draw.rect(surf, (44, 34, 54), (vx, sy + 4, bw, bh), border_radius=6)
            pygame.draw.rect(surf, CYAN_GLOW if vault_playable else DARK_BORDER, (vx, sy + 4, bw, bh), 2 if vault_playable else 1, border_radius=6)
        self._txt(surf, str(len(vault_left)), (x0 + 148, sy + 44), "xl", PURPLE_BADGE)
        self.t2_zones.append((vr, ("t2_vault",)))

    def _draw_battlefield_side(self, surf, g, pid, is_me, by_uid, carry, asked_about, d, act):
        perms = [x for x in g.mine(pid) if x.kind not in ("Site", "Token") and x.att is None]
        rects = {}
        if not perms:
            return rects

        n = len(perms)
        # Centered across the battlefield (x = 480..1620, width 1140)
        area_x, area_w = 460, 1160
        gap = 22
        cw = min(164, max(108, (area_w - gap * max(0, n - 1)) // max(1, n)))
        ch = int(cw * 0.96)
        total_w = n * cw + (n - 1) * gap
        start_x = area_x + (area_w - total_w) // 2
        base_y = 490 if is_me else 258

        # Check if currently hovering/selecting Gear to equip (Gamerz Fix 2 live keyword preview)
        equip_gear_card = None
        if isinstance(self.sub, int):
            gp = g.perm(self.sub)
            if gp is not None:
                equip_gear_card = gp.card

        for i, pm in enumerate(perms):
            tx = start_x + i * (cw + gap)
            ty = base_y
            if pm.attacking:
                ty = base_y - 26 if is_me else base_y + 34
            sx, sy = self.fx.get_card_pos(str(pm.uid), (tx, ty))
            x, y = int(sx), int(sy)
            r = pygame.Rect(x, y, cw, ch)
            rects[pm.uid] = r

            oi = by_uid.get(pm.uid)
            selected = d is not None and d["multi"] and oi is not None and oi in self.multi
            playable = oi is not None or pm.uid in carry
            is_asked = pm.uid == asked_about

            # Border colour
            fcol = self.colour_of(pm.card)
            bcol = fcol
            bw = 3
            if is_asked:
                bcol, bw = AMBER_GLOW, 4
            elif selected:
                bcol, bw = AMBER_GLOW, 4
            elif pm.attacking:
                bcol, bw = AMBER_GLOW, 4
            elif playable:
                bcol, bw = CYAN_GLOW, 4

            # Draw rounded tile with painted art
            pygame.draw.rect(surf, DARK_PANEL, r, border_radius=10)
            pic = self._art_cut(pm.card, cw - 6, ch - 6)
            if pic is not None:
                surf.blit(pic, (x + 3, y + 3))
            surf.blit(self._tile_gradient(cw - 6, ch - 6), (x + 3, y + 3))
            if pm.tapped:
                dim = pygame.Surface((cw - 6, ch - 6), pygame.SRCALPHA)
                dim.fill((12, 12, 14, 115))
                surf.blit(dim, (x + 3, y + 3))
            pygame.draw.rect(surf, bcol, r, bw, border_radius=10)

            # Bottom name + P/T box (matching Doc's mockup)
            has_stats = pm.kind in ("Survivor", "Rig", "Icon") or pm.card.get("power") is not None
            pt_w = 56 if has_stats else 0
            name_lines = self._wrap2(V.short_name(pm.card), "xs", cw - pt_w - 14)[:2]
            ny = y + ch - 10 - len(name_lines) * 18
            for ln in name_lines:
                self._txt(surf, ln, (x + 8, ny), "xs", CREAM, maxw=cw - pt_w - 14)
                ny += 18

            if has_stats:
                p, t = g.stats(pm)
                rem_t = max(0, t - pm.damage)
                pt_r = pygame.Rect(x + cw - pt_w - 6, y + ch - 34, pt_w, 28)
                pygame.draw.rect(surf, (18, 18, 20), pt_r, border_radius=5)
                pygame.draw.rect(surf, bcol, pt_r, 1, border_radius=5)
                pt_col = RAD_WARN if pm.damage > 0 else CREAM
                self._txt(surf, "%d/%d" % (p, rem_t), (pt_r.centerx, pt_r.y + 5), "s", pt_col, center=True)

            # Attached Gear badge
            attached = [eq for eq in g.board if eq.att == pm.uid]
            if attached:
                gr = pygame.Rect(x + 6, y + 6, cw - 12, 20)
                pygame.draw.rect(surf, (24, 24, 28), gr, border_radius=4)
                self._txt(surf, "+%s" % V.short_name(attached[0].card), (gr.x + 5, gr.y + 2), "xs", GOLD_TXT, maxw=cw - 20)

            # Top status pills ("Use", "new", "spent") - DARK INK on light pills!
            pill_txt, pill_col = None, None
            if is_me and pm.kind == "Survivor" and pm.sick and not pm.tapped:
                pill_txt, pill_col = "new", NEW_PILL
            elif is_me and oi is not None and d and d["kind"] == "main":
                pill_txt, pill_col = "Use", USE_PILL
            elif pm.tapped:
                pill_txt, pill_col = "spent", None
            if pill_txt:
                pw = max(54, self._f2("xs").size(pill_txt)[0] + 18)
                pr = pygame.Rect(x + (cw - pw) // 2, y - 13, pw, 22)
                if pill_col is not None:
                    pygame.draw.rect(surf, pill_col, pr, border_radius=6)
                    self._txt(surf, pill_txt, (pr.centerx, pr.y + 3), "xs", DARK_INK, center=True)
                else:
                    pygame.draw.rect(surf, DARK_BTN, pr, border_radius=6)
                    pygame.draw.rect(surf, DARK_BORDER, pr, 1, border_radius=6)
                    self._txt(surf, pill_txt, (pr.centerx, pr.y + 3), "xs", DIM_TXT, center=True)

            # Gamerz Fix 2: Live keyword cap preview when equipping Gear onto this Survivor
            if equip_gear_card is not None and pm.ctrl == me and pm.kind == "Survivor":
                badge = _merged_keyword_badge(g, equip_gear_card, pm)
                if badge and r.collidepoint(self._mpos2()):
                    bw_p = self._f2("xs").size(badge)[0] + 18
                    br = pygame.Rect(x + (cw - bw_p) // 2, y - 40, bw_p, 24)
                    pygame.draw.rect(surf, PARCH_BG, br, border_radius=6)
                    pygame.draw.rect(surf, PARCH_BORDER, br, 2, border_radius=6)
                    self._txt(surf, badge, (br.centerx, br.y + 4), "xs", DARK_INK, center=True)

            # Click & hover zones
            if oi is not None:
                self.t2_zones.append((r, act(oi)))
            elif pm.uid in carry:
                self.t2_zones.append((r, ("sub", pm.uid)))
            self.t2_zones.append((r, ("hover", pm.card, pm, None)))

        return rects

    def _draw_combat_arrows(self, surf, g, me, foe, d, opts, rects, foe_chief_pos, me_chief_pos):
        mpos = self._mpos2()
        # 1. Active attackers selected during attackers / at_icon + live hover preview arrow
        if d and d["kind"] in ("attackers", "at_icon") and d["pid"] == me:
            icon_perm = next((x for x in g.mine(foe) if x.kind == "Icon"), None)
            drawn_uids = set()
            for i in sorted(self.multi):
                if i >= len(opts):
                    continue
                uid = opts[i].get("uid") or opts[i].get("value")
                ar = rects.get(uid)
                if ar is None:
                    continue
                drawn_uids.add(uid)
                if d["kind"] == "at_icon" and icon_perm and icon_perm.uid in rects:
                    ir = rects[icon_perm.uid]
                    _draw_arrow(surf, (ar.centerx, ar.y), (ir.centerx, ir.bottom), AMBER_GLOW, width=7)
                    tr = pygame.Rect(ar.centerx - 42, ar.y - 26, 84, 22)
                    pygame.draw.rect(surf, AMBER_GLOW, tr, border_radius=5)
                    self._txt(surf, "Hit Icon", (tr.centerx, tr.y + 3), "xs", DARK_INK, center=True)
                else:
                    _draw_arrow(surf, (ar.centerx, ar.y), (foe_chief_pos[0], foe_chief_pos[1] + 74), AMBER_GLOW, width=7)

            # Live hover preview arrow for unselected ready attacker
            if not V.SHOTS:
                for i, o in enumerate(opts):
                    uid = o.get("uid") or o.get("value")
                    ar = rects.get(uid)
                    if ar is not None and uid not in drawn_uids and ar.collidepoint(mpos):
                        if d["kind"] == "at_icon" and icon_perm and icon_perm.uid in rects:
                            ir = rects[icon_perm.uid]
                            _draw_arrow(surf, (ar.centerx, ar.y), (ir.centerx, ir.bottom), GOLD_TXT, width=5)
                        else:
                            _draw_arrow(surf, (ar.centerx, ar.y), (foe_chief_pos[0], foe_chief_pos[1] + 74), GOLD_TXT, width=5)
                        break

        # 2. Declared attackers & blockers during combat (block / respond) + live hover block preview BEFORE confirm
        if g.phase == "fight":
            attackers = [x for x in g.board if x.attacking]
            for att in attackers:
                ar = rects.get(att.uid)
                if ar is None:
                    continue
                blockers = [b for b in g.board if b.blocking == att.uid]
                if blockers:
                    for blk in blockers:
                        br = rects.get(blk.uid)
                        if br is None:
                            continue
                        start = (br.centerx, br.y) if br.y > ar.y else (br.centerx, br.bottom)
                        end = (ar.centerx, ar.bottom) if br.y > ar.y else (ar.centerx, ar.y)
                        _draw_arrow(surf, start, end, CYAN_GLOW, width=8)
                        outcome = X.block_words(g, att, blk)
                        if len(outcome) > 22:
                            outcome = outcome[:20] + ".."
                        pw = max(72, self._f2("xs").size(outcome)[0] + 18)
                        pr = pygame.Rect(br.centerx - pw // 2, br.y - 14, pw, 24)
                        pygame.draw.rect(surf, CYAN_GLOW, pr, border_radius=6)
                        self._txt(surf, outcome, (pr.centerx, pr.y + 4), "xs", DARK_INK, center=True)
                elif att.ctrl == foe:
                    dmg = g.stats(att)[0]
                    tag = "nobody blocks: %d" % dmg
                    pw = self._f2("xs").size(tag)[0] + 20
                    pr = pygame.Rect(ar.centerx - pw // 2, ar.bottom + 8, pw, 24)
                    pygame.draw.rect(surf, DARK_RED, pr, border_radius=5)
                    pygame.draw.rect(surf, DARK_RED_BORDER, pr, 1, border_radius=5)
                    self._txt(surf, tag, (pr.centerx, pr.y + 4), "xs", CREAM, center=True)

            # Live block outcome preview BEFORE confirm when hovering an eligible blocker!
            if d and d["kind"] == "block" and d["pid"] == me and opts:
                att_uid = opts[0].get("attacker")
                att_p = g.perm(att_uid) if att_uid is not None else None
                ar = rects.get(att_uid) if att_uid is not None else None
                if att_p is not None and ar is not None:
                    for o in opts:
                        buid = o.get("uid")
                        if buid is None:
                            continue
                        br = rects.get(buid)
                        blk = g.perm(buid)
                        if br is not None and blk is not None and br.collidepoint(mpos):
                            _draw_arrow(surf, (br.centerx, br.y), (ar.centerx, ar.bottom), GOLD_BORDER, width=7)
                            outcome = X.block_words(g, att_p, blk)
                            if len(outcome) > 24:
                                outcome = outcome[:22] + ".."
                            pw = max(84, self._f2("xs").size(outcome)[0] + 20)
                            pr = pygame.Rect(br.centerx - pw // 2, br.y - 18, pw, 26)
                            pygame.draw.rect(surf, PARCH_BG, pr, border_radius=6)
                            pygame.draw.rect(surf, GOLD_BORDER, pr, 2, border_radius=6)
                            self._txt(surf, outcome, (pr.centerx, pr.y + 4), "xs", DARK_INK, center=True)
                            break

    def _draw_hand_fan(self, surf, g, me, d, opts, by_card, act):
        pl = g.p[me]
        n = len(pl.hand)
        if n == 0:
            return
        first = {}
        for i, cid in enumerate(pl.hand):
            first.setdefault(cid, i)

        cw, ch = 152, 208
        step = min(132, max(78, 760 // max(1, n)))
        total_w = cw + (n - 1) * step
        start_x = 960 - total_w // 2
        # Raised 24px (NetScraper QA polish) so card titles sit cleanly above bottom edge
        base_y = TH - 172

        mpos = self._mpos2()
        dragging_card = self.drag["card"] if (self.drag and self.drag.get("active")) else None
        hovered_idx = None
        card_rects = []
        for i, cid in enumerate(pl.hand):
            arc = abs(i - (n - 1) / 2.0) * 6
            r = pygame.Rect(int(start_x + i * step), int(base_y + arc), cw, ch)
            card_rects.append((i, cid, r))
            if not V.SHOTS and not dragging_card and r.collidepoint(mpos):
                hovered_idx = i

        for i, cid, r in card_rects:
            card = g.cards[cid]
            oi = by_card.get(("hand", first[cid]))
            if d and d["kind"] == "discard" and opts:
                oi = by_card.get(("pick", i))
            playable = oi is not None

            if i == hovered_idx:
                continue
            if dragging_card is card and self.drag.get("hand_idx") == i:
                continue

            self._draw_hand_card(surf, g, me, card, r, playable=playable, large=False)
            if playable:
                action = act(oi)
                self.t2_zones.append((r, action))
                self._drag_sources.append((r, card, action, i))
            self.t2_zones.append((r, ("hover", card, None, ("hand", None))))

        if hovered_idx is not None:
            i, cid, orig_r = card_rects[hovered_idx]
            card = g.cards[cid]
            oi = by_card.get(("hand", first[cid]))
            if d and d["kind"] == "discard" and opts:
                oi = by_card.get(("pick", i))
            playable = oi is not None
            lw, lh = 286, 408
            lx = max(250, min(TW - 380 - lw, orig_r.centerx - lw // 2))
            ly = TH - lh - 26
            big_r = pygame.Rect(lx, ly, lw, lh)
            self._draw_hand_card(surf, g, me, card, big_r, playable=playable, large=True)
            if playable:
                action = act(oi)
                self.t2_zones.append((big_r, action))
                self._drag_sources.append((big_r, card, action, i))
            self.t2_zones.append((big_r, ("hover", card, None, ("hand", None))))

    def _draw_hand_card(self, surf, g, me, card, r, playable=False, large=False):
        fcol = self.colour_of(card)
        bcol = CYAN_GLOW if playable else fcol
        bw = 4 if playable else 2
        pygame.draw.rect(surf, (36, 38, 42), r, border_radius=12)
        iron = D.frame(self.fids(card), r.w, r.h, 10 if large else 6, vault=bool(card.get("vault")))
        if iron is not None:
            surf.blit(iron, r.topleft)
        pygame.draw.rect(surf, bcol, r, bw, border_radius=12)

        # Art window
        pad = 12 if large else 8
        art_h = int(r.h * (0.46 if large else 0.54))
        art_r = pygame.Rect(r.x + pad, r.y + pad, r.w - pad * 2, art_h)
        pic = self._art_cut(card, art_r.w, art_r.h)
        if pic is not None:
            surf.blit(pic, art_r.topleft)
        pygame.draw.rect(surf, (20, 20, 22), art_r, 2)

        # Cost badge top-right
        cost_txt = self.short_cost(card)
        if cost_txt:
            cw_b = max(34, self._f2("s" if large else "xs").size(cost_txt)[0] + 14)
            cr = pygame.Rect(r.right - pad - cw_b, r.y + pad, cw_b, 28 if large else 22)
            pygame.draw.rect(surf, (26, 26, 28), cr, border_radius=5)
            pygame.draw.rect(surf, bcol, cr, 1, border_radius=5)
            self._txt(surf, cost_txt, (cr.centerx, cr.y + (5 if large else 3)), "s" if large else "xs", CREAM, center=True)

        # Title bar (solid dark)
        ty = art_r.bottom + 4
        th = 32 if large else 24
        tr = pygame.Rect(r.x + pad, ty, r.w - pad * 2, th)
        pygame.draw.rect(surf, (26, 28, 30), tr, border_radius=5)
        self._txt(surf, card["name"] if large else V.short_name(card),
                  (tr.centerx, tr.y + (6 if large else 4)), "s" if large else "xs", CREAM, maxw=tr.w - 10, center=True)

        # Parchment rules box (STRICT DARK INK on warm parchment!)
        py = tr.bottom + 4
        ph = r.bottom - py - pad
        if ph > 24:
            pr = pygame.Rect(r.x + pad, py, r.w - pad * 2, ph)
            pygame.draw.rect(surf, PARCH_BG, pr, border_radius=6)
            pygame.draw.rect(surf, PARCH_BORDER, pr, 1, border_radius=6)
            if large:
                self._txt(surf, card.get("type", card.get("kind", "")), (pr.x + 8, pr.y + 6), "xs", DARK_SUB, maxw=pr.w - 16)
                body = card.get("show", "")
                ly = pr.y + 28
                for ln in self._wrap2(body, "xs", pr.w - 16):
                    if ly + 18 > pr.bottom - 6:
                        break
                    self._txt(surf, ln, (pr.x + 8, ly), "xs", DARK_INK)
                    ly += 19
                if card.get("power") is not None:
                    pt_s = "%s/%s" % (card["power"], card.get("toughness", 0))
                    pt_r = pygame.Rect(pr.right - 56, pr.bottom - 28, 50, 24)
                    pygame.draw.rect(surf, (26, 24, 22), pt_r, border_radius=4)
                    self._txt(surf, pt_s, (pt_r.centerx, pt_r.y + 4), "xs", CREAM, center=True)
            else:
                self._txt(surf, card.get("kind", ""), (pr.x + 6, pr.y + 4), "xs", DARK_SUB, maxw=pr.w - 12)

    def _draw_action_area(self, surf, g, me, d, opts):
        # Phase strip (Start / Main / Fight / Main 2 / End)
        px = 1554
        py = 768
        phases = [("Start", "start"), ("Main", "main"), ("Fight", "fight"), ("Main 2", "main2"), ("End", "end")]
        cur_phase = "main"
        if g.phase == "fight":
            cur_phase = "fight"
        elif g.phase == "end":
            cur_phase = "end"
        elif getattr(g, "fought", False) and g.phase == "main":
            cur_phase = "main2"
        elif g.phase in ("upkeep", "draw", "start"):
            cur_phase = "start"

        cx = px
        for label, key in phases:
            active = (key == cur_phase)
            sz = self._txt(surf, label, (cx, py), "s", GOLD_TXT if active else DIM_TXT)
            if active:
                pygame.draw.rect(surf, GOLD_TXT, (cx, py + 24, sz[0], 3), border_radius=2)
            cx += sz[0] + 22

        # Compute ONE big primary action button + smaller secondary button (all labels <= 5 words!)
        prim_label, prim_sub, prim_act = None, "", None
        sec_label, sec_act = None, None
        back_txt = self.can_go_back() if (d and not d["multi"]) else None

        if g.over:
            prim_label, prim_sub, prim_act = "End screen", "see the final tally", ("look",)
            sec_label, sec_act = ("Next story fight", ("story_on",)) if self.in_story else ("Back to welcome", ("again",))
        elif self.acting:
            prim_label, prim_sub, prim_act = "Skip rival turn", "Space", ("skip",)
        elif d and opts and d["pid"] == me:
            kind = d["kind"]
            if kind == "main":
                fi = next((i for i, o in enumerate(opts) if o.get("tag") == "fight"), None)
                ei = next((i for i, o in enumerate(opts) if o.get("tag") == "end"), None)
                if fi is not None:
                    self._bound_opts.add(fi)
                    prim_label, prim_sub, prim_act = "Fight", "or keep playing cards", ("opt", fi)
                    if ei is not None:
                        self._bound_opts.add(ei)
                        sec_label, sec_act = "End turn", ("opt", ei)
                elif ei is not None:
                    self._bound_opts.add(ei)
                    prim_label, prim_sub, prim_act = "End turn", "or keep playing cards", ("opt", ei)
            elif kind == "attackers":
                n_sel = len(self.multi)
                if n_sel:
                    prim_label = "Send attackers"
                    prim_sub = "%d picked" % n_sel
                else:
                    prim_label = "No attackers"
                    prim_sub = "skip the Fight"
                prim_act = ("confirm",)
                if len(opts) > 2:
                    sec_label = "Clear all" if len(self.multi) == len(opts) else "Pick all"
                    sec_act = ("every",)
                elif self.can_go_back():
                    sec_label, sec_act = "Back to Main", ("back",)
            elif kind == "at_icon":
                n_sel = len(self.multi)
                prim_label = "Hit the Icon" if n_sel else "Ignore Icon"
                prim_sub = "%d aimed at Icon" % n_sel if n_sel else "all hit Chief"
                prim_act = ("confirm",)
                if self.can_go_back():
                    sec_label, sec_act = "Back to Main", ("back",)
            elif kind == "block":
                no_i = next((i for i, o in enumerate(opts) if o.get("tag") == "pass" or o["label"].startswith("Nobody") or o["label"].startswith("Done")), None)
                att_uid = opts[0].get("attacker") if opts else None
                att_p = g.perm(att_uid) if att_uid is not None else None
                dmg = g.stats(att_p)[0] if att_p else 0
                if no_i is not None:
                    self._bound_opts.add(no_i)
                    already = any(b.blocking == att_uid for b in g.board) if att_uid is not None else False
                    prim_label = "Done blocking" if already else "No block"
                    prim_sub = "you take %d" % dmg if not already else "confirm blocks"
                    prim_act = ("opt", no_i)
                else:
                    prim_label, prim_sub, prim_act = "Done blocking", "", ("opt", 0)
            elif kind == "respond":
                q = self.quiet(d)
                pi = q if q is not None else len(opts) - 1
                self._bound_opts.add(pi)
                prim_label, prim_sub, prim_act = "Pass", "let it happen", ("opt", pi)
            elif kind == "counter":
                pi = next((i for i, o in enumerate(opts) if o.get("tag") == "pass"), len(opts) - 1)
                self._bound_opts.add(pi)
                prim_label, prim_sub, prim_act = "Let it land", "Enter", ("opt", pi)
            elif kind == "mulligan":
                self._bound_opts.add(0)
                prim_label, prim_sub, prim_act = "Keep hand", "start the game", ("opt", 0)
                if len(opts) > 1:
                    self._bound_opts.add(1)
                    sec_label, sec_act = "Redraw seven", ("opt", 1)
            elif _is_haul_prompt(d):
                keep_i = next((i for i, o in enumerate(opts) if o.get("tag") == "pass" or "leave" in o["label"].lower()), 0)
                self._bound_opts.add(keep_i)
                prim_label, prim_sub, prim_act = "Keep Gear as is", "Enter", ("opt", keep_i)
            elif kind == "dig" and d["multi"]:
                prim_label = "Bottom marked cards" if self.multi else "Keep all on top"
                prim_sub, prim_act = "Enter", ("confirm",)
            elif d["multi"]:
                prim_label, prim_sub, prim_act = "Confirm", "Enter", ("confirm",)
            else:
                pass_i = next((i for i, o in enumerate(opts) if o.get("tag") == "pass"), None)
                if pass_i is not None:
                    self._bound_opts.add(pass_i)
                    pass_map = {
                        "look": "Done looking", "crew": "Leave Rig parked", "stand": "Nobody yet",
                        "scrounge": "Take nothing", "offer": "No trade", "swap": "No trade",
                        "gift": "Give nothing", "seer": "Leave on top",
                    }
                    prim_label = pass_map.get(kind, "Pass")
                    prim_sub, prim_act = "Enter", ("opt", pass_i)
                else:
                    prim_label, prim_sub, prim_act = "Choose option", "pick from list", None

            if back_txt and sec_act is None:
                undo_map = {
                    "Back to your last block": "Undo last block",
                    "Back to who attacks": "Back to attackers",
                    "Back to your Main step": "Back to Main",
                    "Take the card back": "Take card back",
                }
                sec_label, sec_act = undo_map.get(back_txt, "Take card back"), ("back",)

        # Draw BIG primary action button (DARK INK on warm amber/gold)
        big_r = pygame.Rect(1554, 812, 336, 114)
        if prim_act is not None:
            _draw_gradient_button(surf, big_r, GOLD_BTN_TOP, GOLD_BTN_BOT, GOLD_BORDER, radius=12)
            self._txt(surf, prim_label, (big_r.centerx, big_r.y + (26 if prim_sub else 38)), "l", DARK_INK, maxw=312, center=True)
            if prim_sub:
                self._txt(surf, prim_sub, (big_r.centerx, big_r.y + 72), "s", DARK_SUB, maxw=312, center=True)
            self.t2_zones.append((big_r, prim_act))
            self.rows_at.append((prim_act, None, 0, None, None))
        else:
            pygame.draw.rect(surf, DARK_PANEL, big_r, border_radius=12)
            pygame.draw.rect(surf, DARK_BORDER, big_r, 1, border_radius=12)
            self._txt(surf, prim_label or "Waiting", (big_r.centerx, big_r.y + 42), "l", DIM_TXT, center=True)

        # Draw smaller secondary button (cream text on solid dark)
        if sec_label and sec_act:
            sec_r = pygame.Rect(1554, 942, 336, 56)
            hot = sec_r.collidepoint(self._mpos2()) if not V.SHOTS else False
            pygame.draw.rect(surf, DARK_BTN_HOT if hot else DARK_BTN, sec_r, border_radius=10)
            pygame.draw.rect(surf, DARK_BORDER, sec_r, 1, border_radius=10)
            self._txt(surf, sec_label, (sec_r.centerx, sec_r.y + 15), "m", CREAM, maxw=312, center=True)
            self.t2_zones.append((sec_r, sec_act))
            self.rows_at.append((sec_act, None, 0, None, None))

    def _draw_wait_strip(self, surf, g, me, d, opts):
        """Step 3 Large Right-Side Waiting Card + Archimedes zero-orphan WAIT strip."""
        show_cards = list(d.get("show") or [])
        waiting_card = show_cards[0] if show_cards else None
        if waiting_card is None and d["kind"] in ("counter", "toll", "ransom"):
            waiting_card = next((o.get("card") for o in opts if o.get("card")), None)

        unbound = []
        if self.sub is None and d["kind"] in ("main", "respond", "counter", "block"):
            for i, o in enumerate(opts):
                if i in self._bound_opts:
                    continue
                tag = o.get("tag")
                if tag == "shard":
                    lab = "Break Shard: Dig 1"
                elif tag == "stand":
                    lab = "Ready spent Survivor"
                elif tag == "own":
                    short = o["label"].split(":")[0].split(",")[0][:18]
                    lab = "%s (once)" % short
                elif tag == "debtrad":
                    lab = "Rad for 1 Debt"
                else:
                    lab = _clean_target_label(g, o, me)
                unbound.append((i, lab, o.get("card")))

        if waiting_card is None and not unbound:
            return

        wx = 1594
        wy = 128
        if waiting_card is not None:
            title_map = {
                "counter": "Waiting to resolve",
                "toll": "Pay toll or cancel",
                "ransom": "Pay ransom or cancel",
                "look": "Revealed card",
                "seer": "Top of deck",
                "swap": "Offered card",
                "yesno": "Rolled Stockpile",
            }
            hdr = title_map.get(d["kind"], "Waiting card")
            hr = pygame.Rect(wx, wy, 296, 32)
            pygame.draw.rect(surf, DARK_PANEL, hr, border_radius=8)
            pygame.draw.rect(surf, AMBER_GLOW, hr, 2, border_radius=8)
            self._txt(surf, hdr, (hr.centerx, hr.y + 6), "s", GOLD_TXT, center=True)
            cr = pygame.Rect(wx, wy + 38, 296, 418)
            self._draw_hand_card(surf, g, me, waiting_card, cr, playable=False, large=True)
            pygame.draw.rect(surf, AMBER_GLOW, cr, 3, border_radius=12)
            self.t2_zones.append((cr, ("hover", waiting_card, None, None)))
            wy = cr.bottom + 14

        for i, lab, card in unbound[:5]:
            br = pygame.Rect(wx, wy, 296, 40)
            hot = br.collidepoint(self._mpos2()) if not V.SHOTS else False
            pygame.draw.rect(surf, DARK_BTN_HOT if hot else DARK_BTN, br, border_radius=8)
            pygame.draw.rect(surf, CYAN_GLOW if hot else GOLD_BORDER, br, 1, border_radius=8)
            self._txt(surf, lab, (br.x + 12, br.y + 10), "xs", CREAM, maxw=br.w - 24)
            self.t2_zones.append((br, ("opt", i)))
            self.rows_at.append((("opt", i), None, 0, card, None))
            if card is not None:
                self.t2_zones.append((br, ("hover", card, None, None)))
            wy += 46

    def _draw_drag_overlay(self, surf, g, me):
        """Step 3: Draw table drop zone highlight + floating card while dragging from hand."""
        if not (self.drag and self.drag.get("active")):
            return
        card = self.drag["card"]
        px, py = self.drag["pos"]
        in_drop = py < 835
        # Glowing table drop zone
        dz = pygame.Rect(272, 470, 1260, 320) if card.get("kind") != "Site" else pygame.Rect(272, 650, 340, 170)
        zone_s = pygame.Surface((dz.w, dz.h), pygame.SRCALPHA)
        zone_s.fill((118, 224, 236, 36 if in_drop else 18))
        surf.blit(zone_s, dz.topleft)
        pygame.draw.rect(surf, CYAN_GLOW if in_drop else GOLD_BORDER, dz, 3 if in_drop else 2, border_radius=14)
        hint = "Drop to play Site" if card.get("kind") == "Site" else "Drop on the table to play"
        pr = pygame.Rect(dz.centerx - 130, dz.y + 12, 260, 30)
        pygame.draw.rect(surf, PARCH_BG, pr, border_radius=8)
        pygame.draw.rect(surf, PARCH_BORDER, pr, 1, border_radius=8)
        self._txt(surf, hint, (pr.centerx, pr.y + 6), "xs", DARK_INK, center=True)

        # Floating dragged card under cursor
        cw, ch = 220, 310
        cr = pygame.Rect(int(px - cw // 2), int(py - ch // 2), cw, ch)
        shadow = pygame.Surface((cw + 16, ch + 16), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 130), (0, 0, cw + 16, ch + 16), border_radius=16)
        surf.blit(shadow, (cr.x - 4, cr.y + 8))
        self._draw_hand_card(surf, g, me, card, cr, playable=True, large=True)

    def _draw_fx_pops(self, surf):
        """Step 4: Draw rising damage/heal float pops."""
        for pop in self.fx.motion.pops:
            px, py = pop.current_pos()
            im = self._f2("l").render(pop.text, True, pop.color)
            im.set_alpha(pop.alpha())
            surf.blit(im, (int(px - im.get_width() // 2), int(py - im.get_height() // 2)))

    def _draw_callout_bubble(self, surf, g, me, d, opts):
        """Warm parchment callout with STRICT DARK INK for Wenna's tips, combat math, or why-not."""
        msg_lines = []
        title = None
        show_no_tips = False

        # Priority 1: Wenna's first-game tip
        coach = self.coach_line()
        if coach:
            title = K.VOICE
            msg_lines = self._wrap2(coach, "s", 376)
            show_no_tips = True
        # Priority 2: Click feedback (why card didn't play / forgot)
        elif self.tip and self.tip[0] == len(g.log) and d is self.tip[1]:
            msg_lines = self._wrap2(self.tip[2], "s", 376)
        # Priority 3: Combat damage / blocking math summary (like Doc's blocking mockup)
        elif d and opts and d["pid"] == me and d["kind"] in ("block", "respond", "attackers", "at_icon"):
            notes = []
            if d["kind"] == "attackers":
                notes = X.attack_notes(g, me, [opts[i]["value"] for i in sorted(self.multi)])
            elif d["kind"] == "at_icon":
                notes = X.icon_notes(g, me, [opts[i]["value"] for i in sorted(self.multi)])
            else:
                notes = self.fight_lines(d)
            for n in notes[:3]:
                msg_lines.extend(self._wrap2(n, "s", 376))
        # Priority 4: Clock warnings (Citadel Stands / Glow Out / Reckoning)
        elif d and d["pid"] == me:
            clocks = X.clock_notes(g, me)
            if clocks:
                msg_lines = self._wrap2(clocks[0][0], "s", 376)

        if not msg_lines:
            return

        msg_lines = msg_lines[:4]
        bw = 408
        bh = 24 + (22 if title else 0) + len(msg_lines) * 24
        bx = 1482
        by = 752 - bh - 12
        r = pygame.Rect(bx, by, bw, bh)
        pygame.draw.rect(surf, PARCH_BG, r, border_radius=10)
        pygame.draw.rect(surf, PARCH_BORDER, r, 2, border_radius=10)
        yy = r.y + 10
        if title:
            self._txt(surf, title, (r.x + 14, yy), "xs", DARK_SUB)
            if show_no_tips:
                nt_r = pygame.Rect(r.right - 110, r.y + 7, 98, 22)
                pygame.draw.rect(surf, (224, 212, 184), nt_r, border_radius=5)
                pygame.draw.rect(surf, PARCH_BORDER, nt_r, 1, border_radius=5)
                self._txt(surf, "No more tips", (nt_r.centerx, nt_r.y + 3), "xs", DARK_INK, center=True)
                self.t2_zones.append((nt_r, ("tips_off",)))
            yy += 22
        for ln in msg_lines:
            self._txt(surf, ln, (r.x + 14, yy), "s", DARK_INK)
            yy += 24

    def _draw_prompt_overlay(self, surf, g, me, d, opts):
        """Compact dark-slate choice box for prompts that need explicit selection (Haul, Target, Equip, Search, Die, Sure, Sub)."""
        kind = d["kind"]
        haul = _is_haul_prompt(d)
        # Main/attackers/at_icon/block/respond/mulligan play directly on the table unless a sub-menu is open!
        needs_box = (
            self.sub is not None
            or haul
            or kind not in ("main", "attackers", "at_icon", "block", "respond", "mulligan")
        )
        if not needs_box:
            return

        rows = []  # (label, action, card, perm, is_default)
        header = d["prompt"].replace("%s, your" % g.p[d["pid"]].name, "Your")

        if isinstance(self.sub, tuple) and self.sub[1] < len(opts):
            o = opts[self.sub[1]]
            bad = X.ends_you(g, d["pid"], o)
            who = o["card"]["name"].split(",")[0] if o.get("card") else "it"
            header = bad or "You hold nothing it would work on."
            rows = [
                ("Keep %s" % who, ("sub", None), None, None, True),
                ("Use %s anyway" % who, ("sure", self.sub[1]), o.get("card"), None, False),
            ]
        elif isinstance(self.sub, list):
            header = "Choose an action"
            rows = [(opts[i]["label"], ("opt", i), opts[i].get("card"), None, False) for i in self.sub if i < len(opts)]
            rows.append(("Back", ("sub", None), None, None, False))
        elif self.sub is not None:
            gear = g.perm(self.sub)
            header = "Equip %s onto:" % (gear.name if gear else "Gear")
            for i, o in enumerate(opts):
                if o.get("tag") == "equip" and o.get("gear") == self.sub and g.perm(o["uid"]):
                    pm = g.perm(o["uid"])
                    lab = _clean_target_label(g, o, me)
                    badge = _merged_keyword_badge(g, gear.card if gear else None, pm)
                    if badge:
                        lab += "  [%s]" % badge
                    rows.append((lab, ("opt", i), pm.card, pm, False))
            rows.append(("Back", ("sub", None), None, None, False))
        elif haul:
            # Gamerz Fix 1: One compact Haul box with "Keep Gear as is" lit default
            header = "Haul - Move Gear?"
            for i, o in enumerate(opts):
                low = o["label"].lower()
                if "leave" in low or "keep" in low:
                    rows.insert(0, ("Keep Gear as is", ("opt", i), None, None, True))
                else:
                    rows.append(("Move Gear: " + o["label"], ("opt", i), o.get("card"), g.perm(o["uid"]) if o.get("uid") is not None else None, False))
        else:
            for i, o in enumerate(opts):
                pm = g.perm(o["uid"]) if o.get("uid") is not None else None
                lab = _clean_target_label(g, o, me)
                if kind == "search" and o.get("card"):
                    lab += X.in_the_deck(o["card"], self.cost_words(o["card"]))
                elif o.get("tag") == "x" and kind == "x":
                    lab += ": " + X.x_words(g, d["pid"], o["value"])
                rows.append((lab, ("opt", i), o.get("card") or (pm.card if pm else None), pm, False))

        # Centered modal card
        mw = 560
        row_h = 44
        max_vis = min(len(rows), 9)
        mh = 76 + max_vis * (row_h + 6)
        mx = (TW - mw) // 2
        my = max(170, (TH - mh) // 2 - 40)
        mr = pygame.Rect(mx, my, mw, mh)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=12)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=12)
        self._txt(surf, header, (mr.x + 20, mr.y + 18), "m", GOLD_TXT, maxw=mw - 40)

        ry = mr.y + 62
        for idx, (lab, act_t, card, pm, is_def) in enumerate(rows[:max_vis]):
            rr = pygame.Rect(mr.x + 18, ry, mw - 36, row_h)
            hot = rr.collidepoint(self._mpos2()) if not V.SHOTS else False
            if is_def:
                _draw_gradient_button(surf, rr, GOLD_BTN_TOP, GOLD_BTN_BOT, GOLD_BORDER, radius=8)
                self._txt(surf, "%d. %s" % (idx + 1, lab), (rr.x + 14, rr.y + 11), "s", DARK_INK, maxw=rr.w - 28)
            else:
                pygame.draw.rect(surf, DARK_BTN_HOT if hot else DARK_BTN, rr, border_radius=8)
                pygame.draw.rect(surf, GOLD_TXT if hot else DARK_BORDER, rr, 1, border_radius=8)
                self._txt(surf, "%d. %s" % (idx + 1, lab), (rr.x + 14, rr.y + 11), "s", CREAM, maxw=rr.w - 28)
            self.t2_zones.append((rr, act_t))
            self.rows_at.append((act_t, None, 0, card, pm))
            if card is not None:
                self.t2_zones.append((rr, ("hover", card, pm, None)))
            ry += row_h + 6

    def _draw_hover_card(self, surf, g, me):
        if self.t2_hover is None or self.help or self.log_open or self.settings_open or g.over:
            return
        # Hand cards already rise large when hovered; show big reader for board/citadel/stockpile cards
        if self.t2_hover_spot == ("hand", None):
            return
        card = self.t2_hover
        lw, lh = 286, 408
        mx, _my = self._mpos2()
        lx = 1580 if mx < 1200 else 258
        ly = 178
        big_r = pygame.Rect(lx, ly, lw, lh)
        self._draw_hand_card(surf, g, me, card, big_r, playable=False, large=True)

    def _draw_vault_drawer(self, surf, g, me, by_card, act):
        pl = g.p[me]
        cards = [(i, g.cards[v["id"]]) for i, v in enumerate(pl.vault) if not v["used"]]
        mw = min(1180, max(420, len(cards) * 210 + 48))
        mh = 350
        mr = pygame.Rect((TW - mw) // 2, 340, mw, mh)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=12)
        pygame.draw.rect(surf, PURPLE_BADGE, mr, 2, border_radius=12)
        shut = g.stockpile_shut(me)
        self._txt(surf, "Your Stockpile (%s)" % (shut or "open"), (mr.x + 22, mr.y + 18), "m", CREAM)
        close_r = pygame.Rect(mr.right - 92, mr.y + 14, 74, 32)
        pygame.draw.rect(surf, DARK_BTN, close_r, border_radius=6)
        pygame.draw.rect(surf, DARK_BORDER, close_r, 1, border_radius=6)
        self._txt(surf, "Close", (close_r.centerx, close_r.y + 7), "xs", CREAM, center=True)
        self.t2_zones.append((close_r, ("t2_vault",)))
        cx = mr.x + 24
        for idx, card in cards[:5]:
            cr = pygame.Rect(cx, mr.y + 62, 194, 266)
            oi = by_card.get(("vault", idx))
            self._draw_hand_card(surf, g, me, card, cr, playable=(oi is not None), large=False)
            if oi is not None:
                self.t2_zones.append((cr, act(oi)))
            self.t2_zones.append((cr, ("hover", card, None, ("vault", None))))
            cx += 208

    def _draw_rival_citadel_drawer(self, surf, g, foe):
        pl = g.p[foe]
        cards = [g.cards[st["id"]] for slot, st in pl.cit.items() if st["state"] == "zone" and not (slot == "icon" and pl.icon_cast)]
        cards += [g.cards[v["id"]] for v in pl.vault if not v["used"]]
        mr = pygame.Rect(24, 64, 520, min(640, 86 + len(cards) * 32))
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=10)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=10)
        self._txt(surf, "Rival Citadel and Stockpile", (mr.x + 16, mr.y + 14), "m", GOLD_TXT)
        ry = mr.y + 54
        for c in cards[:18]:
            rr = pygame.Rect(mr.x + 14, ry, mr.w - 28, 28)
            pygame.draw.rect(surf, DARK_BTN, rr, border_radius=5)
            self._txt(surf, "%s (%s)" % (c["name"], c.get("kind", "")), (rr.x + 8, rr.y + 5), "xs", CREAM, maxw=rr.w - 16)
            self.t2_zones.append((rr, ("hover", c, None, None)))
            ry += 30

    def _draw_log_drawer(self, surf, g):
        mr = pygame.Rect(TW - 520, 70, 500, TH - 110)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=12)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=12)
        self._txt(surf, "Game Log", (mr.x + 20, mr.y + 16), "m", GOLD_TXT)
        close_r = pygame.Rect(mr.right - 90, mr.y + 14, 72, 32)
        pygame.draw.rect(surf, DARK_BTN, close_r, border_radius=6)
        pygame.draw.rect(surf, DARK_BORDER, close_r, 1, border_radius=6)
        self._txt(surf, "Close", (close_r.centerx, close_r.y + 7), "xs", CREAM, center=True)
        self.t2_zones.append((close_r, ("t2_log",)))
        lines = []
        for l in g.log[-240:]:
            lines.extend(self._wrap2(l, "xs", mr.w - 36) if l else [""])
        maxl = (mr.h - 76) // 22
        self.t2_log_scroll = max(0, min(self.t2_log_scroll, max(0, len(lines) - maxl)))
        vis = lines[:len(lines) - self.t2_log_scroll] if self.t2_log_scroll else lines
        yy = mr.y + 58
        for ln in vis[-maxl:]:
            self._txt(surf, ln, (mr.x + 18, yy), "xs", GOLD_TXT if ln.startswith("---") else CREAM)
            yy += 22

    def _draw_settings_drawer(self, surf):
        mr = pygame.Rect(TW - 330, 70, 310, 300)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=12)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=12)
        self._txt(surf, "Settings", (mr.x + 18, mr.y + 16), "m", GOLD_TXT)
        btns = [
            ("Rival pace: %s (P)" % ("Quick" if self.quick else "Steady"), ("pace",)),
            ("Motion: %s (M)" % ("Still" if self.still else "On"), ("t2_still",)),
            ("Fullscreen (F11)", ("t2_full",)),
            ("Wenna tips: %s" % ("Off" if self.tips is None else "On"), ("t2_tips_toggle",)),
            ("Leave game", ("leave",)),
        ]
        by = mr.y + 58
        for lab, act_t in btns:
            br = pygame.Rect(mr.x + 16, by, mr.w - 32, 40)
            hot = br.collidepoint(self._mpos2()) if not V.SHOTS else False
            pygame.draw.rect(surf, DARK_BTN_HOT if hot else DARK_BTN, br, border_radius=8)
            pygame.draw.rect(surf, DARK_BORDER, br, 1, border_radius=8)
            self._txt(surf, lab, (br.x + 14, br.y + 10), "s", CREAM)
            self.t2_zones.append((br, act_t))
            by += 46

    def _draw_help_overlay(self, surf):
        veil = pygame.Surface((TW, TH), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 175))
        surf.blit(veil, (0, 0))
        mr = pygame.Rect(160, 70, TW - 320, TH - 140)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=14)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=14)
        self._txt(surf, "How to play RADFALL: the Card Game", (mr.x + 28, mr.y + 22), "l", GOLD_TXT)
        yy = mr.y + 74
        for item in V.HELP:
            for ln in self._wrap2(item, "s", mr.w - 56):
                if yy < mr.bottom - 36:
                    self._txt(surf, ln, (mr.x + 28, yy), "s", CREAM)
                    yy += 24
            yy += 8
        self._txt(surf, "Click anywhere or press F1 / Esc to close.", (mr.centerx, mr.bottom - 34), "xs", DIM_TXT, center=True)

    def _draw_quit_overlay(self, surf):
        veil = pygame.Surface((TW, TH), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 170))
        surf.blit(veil, (0, 0))
        mr = pygame.Rect(TW // 2 - 240, TH // 2 - 110, 480, 220)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=12)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=12)
        self._txt(surf, "Leave this game?", (mr.centerx, mr.y + 28), "l", GOLD_TXT, center=True)
        self._txt(surf, "Your game is kept so you can come back.", (mr.centerx, mr.y + 84), "s", CREAM, center=True)
        yes_r = pygame.Rect(mr.x + 36, mr.bottom - 74, 190, 48)
        no_r = pygame.Rect(mr.right - 226, mr.bottom - 74, 190, 48)
        _draw_gradient_button(surf, yes_r, GOLD_BTN_TOP, GOLD_BTN_BOT, GOLD_BORDER, radius=8)
        self._txt(surf, "Leave", (yes_r.centerx, yes_r.y + 11), "m", DARK_INK, center=True)
        pygame.draw.rect(surf, DARK_BTN, no_r, border_radius=8)
        pygame.draw.rect(surf, DARK_BORDER, no_r, 1, border_radius=8)
        self._txt(surf, "Stay", (no_r.centerx, no_r.y + 11), "m", CREAM, center=True)
        self.t2_zones.append((yes_r, ("quit_yes",)))
        self.t2_zones.append((no_r, ("quit_no",)))

    def _draw_curtain_overlay(self, surf, g):
        surf.fill(DARK_BG)
        who = g.p[self.curtain].name
        self._txt(surf, "Pass the seat to %s" % who, (TW // 2, TH // 2 - 60), "xl", GOLD_TXT, center=True)
        r = pygame.Rect(TW // 2 - 160, TH // 2 + 20, 320, 68)
        _draw_gradient_button(surf, r, GOLD_BTN_TOP, GOLD_BTN_BOT, GOLD_BORDER, radius=10)
        self._txt(surf, "Ready", (r.centerx, r.y + 18), "l", DARK_INK, center=True)
        self.t2_zones.append((r, ("uncurtain",)))

    def _draw_end_overlay(self, surf, g):
        veil = pygame.Surface((TW, TH), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 175))
        surf.blit(veil, (0, 0))
        mr = pygame.Rect(TW // 2 - 340, TH // 2 - 180, 680, 360)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=14)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=14)
        win_pid, way = g.over.get("winner"), g.over.get("why", "")
        if win_pid is None:
            self._txt(surf, "Game drawn", (mr.centerx, mr.y + 34), "xl", GOLD_TXT, center=True)
            self._txt(surf, way, (mr.centerx, mr.y + 102), "l", CREAM, center=True)
            desc = "Neither side walked away with the road."
        else:
            w_name = g.p[win_pid].name
            l_name = g.p[1 - win_pid].name
            self._txt(surf, "%s wins" % w_name, (mr.centerx, mr.y + 34), "xl", GOLD_TXT, center=True)
            self._txt(surf, way, (mr.centerx, mr.y + 102), "l", CREAM, center=True)
            desc = V.WINS.get(way, ("{w} won the game.", "{w} won the game."))[0].format(w=w_name, l=l_name)
        yy = mr.y + 160
        for ln in self._wrap2(desc, "s", mr.w - 64)[:3]:
            self._txt(surf, ln, (mr.centerx, yy), "s", DIM_TXT, center=True)
            yy += 26
        b1 = pygame.Rect(mr.x + 48, mr.bottom - 86, 268, 56)
        b2 = pygame.Rect(mr.right - 316, mr.bottom - 86, 268, 56)
        _draw_gradient_button(surf, b1, GOLD_BTN_TOP, GOLD_BTN_BOT, GOLD_BORDER, radius=10)
        self._txt(surf, "Go on with story" if self.in_story else "Back to welcome", (b1.centerx, b1.y + 14), "m", DARK_INK, center=True)
        pygame.draw.rect(surf, DARK_BTN, b2, border_radius=10)
        pygame.draw.rect(surf, DARK_BORDER, b2, 1, border_radius=10)
        self._txt(surf, "Look at table", (b2.centerx, b2.y + 14), "m", CREAM, center=True)
        self.t2_zones.append((b1, ("story_on",) if self.in_story else ("again",)))
        self.t2_zones.append((b2, ("look",)))

    # ---------- Input & Actions ----------

    def _toggle_fullscreen(self):
        try:
            self.full = not self.full
            if self.full:
                self.win = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                self.win = pygame.display.set_mode(self.t2_size0, pygame.RESIZABLE)
        except pygame.error:
            self.full = False
            self.win = pygame.display.set_mode(self.t2_size0, pygame.RESIZABLE)

    def start(self, seed=None, tips=None):
        self._fx_life = {}
        self._fx_uids = set()
        self._fx_turn = None
        self._fx_over = False
        self.drag = None
        super().start(seed=seed, tips=tips)
        self.fx.play_music("fight")

    def _handle_home_action(self, act):
        if not act:
            return
        kind = act.get("action")
        if kind == "play":
            you = act.get("deck_key") or "glass"
            diff = act.get("difficulty") or "thick"
            others = [k for k in HOME.ALL_DECK_ORDER if k in self.decks and k != you]
            rival = random.choice(others) if others else ("rust" if you != "rust" else "glass")
            self.hot = self.telling = False
            self.side = {"you": False, "rival": False}
            self.pick.update(diff=diff, dice="game", you=you, rival=rival)
            self.start()
        elif kind == "story":
            you = self.home.selected_deck_key or "glass"
            diff = HOME.DIFFICULTIES[self.home.difficulty_idx][0]
            self.hot = False
            self.telling = True
            self.pick.update(diff=diff, dice="game", you=you, rival=None)
            self.begin_story()

    def click(self, action):
        if action[0] == "t2_log":
            self.log_open = not self.log_open
            self.recap = False
            self.settings_open = False
            self.fx.play("ui_click")
            return
        if action[0] == "t2_settings":
            self.settings_open = not self.settings_open
            self.log_open = False
            self.fx.play("ui_click")
            return
        if action[0] == "t2_vault":
            self.vault_open = not self.vault_open
            self.fx.play("ui_click")
            return
        if action[0] == "t2_rival_cit":
            self.rival_cit_open = not self.rival_cit_open
            self.fx.play("ui_click")
            return
        if action[0] == "t2_citadel_focus":
            self.citadel_focus = not self.citadel_focus
            self.fx.play("ui_click")
            return
        if action[0] == "t2_still":
            self.still = not self.still
            self.fx.set_reduced_motion(self.still)
            self.fx.play("ui_click")
            return
        if action[0] == "t2_mute":
            self.fx.toggle_mute()
            return
        if action[0] == "t2_full":
            self._toggle_fullscreen()
            return
        if action[0] == "t2_tips_toggle":
            self.tips = [] if self.tips is None else None
            self.fx.play("ui_click")
            return
        if action[0] in ("opt", "confirm", "sure"):
            d = self.g.pending if self.g else None
            if d and d["kind"] == "attackers":
                self.fx.play("attack")
            elif d and d["kind"] == "block":
                self.fx.play("block")
            else:
                self.fx.play("ui_click")
        super().click(action)
        if self.stage == "welcome":
            self.fx.play_music("title")

    def loop(self):
        while True:
            dt = self.clock.tick(60 if (self.busy() or self.fx.is_busy() or (self.drag and self.drag.get("active"))) else 30) / 1000.0
            self.fx.update(dt)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    if self.stage == "table" and self.g is not None and not self.g.over and not self.ask_quit and not self.kept:
                        self.ask_quit = True
                        continue
                    self.keep()
                    return
                if ev.type == pygame.VIDEORESIZE and not self.full:
                    self.t2_size0 = (max(640, ev.w), max(360, ev.h))
                    self.win = pygame.display.set_mode(self.t2_size0, pygame.RESIZABLE)
                    continue
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                    self._toggle_fullscreen()
                    continue
                # Step 5: HomeScreen owns the welcome stage (Home, Decks, Cards, The story, The wall)
                if self.stage == "welcome" and not self.hot:
                    if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE and not self.home.show_diff_menu:
                        return
                    act = self.home.handle_event(ev, self.win.get_size())
                    if act is not None:
                        self._handle_home_action(act)
                    continue
                if ev.type == pygame.MOUSEWHEEL and self.stage == "builder":
                    self.b["scroll"] -= ev.y * 3
                if ev.type == pygame.MOUSEWHEEL and self.stage == "table" and (self.log_open or self.recap):
                    self.t2_log_scroll += ev.y * 3
                if ev.type == pygame.KEYDOWN:
                    if self.stage == "builder" and ev.key in (pygame.K_DOWN, pygame.K_UP, pygame.K_PAGEDOWN, pygame.K_PAGEUP):
                        self.b["scroll"] += {pygame.K_DOWN: 1, pygame.K_UP: -1, pygame.K_PAGEDOWN: 20, pygame.K_PAGEUP: -20}[ev.key]
                    if self.stage == "table" and ev.key == pygame.K_ESCAPE:
                        if self.drag:
                            self.drag = None
                            continue
                        if self.log_open or self.settings_open or self.vault_open or self.rival_cit_open:
                            self.log_open = self.settings_open = self.vault_open = self.rival_cit_open = False
                            continue
                    if self.key_move(ev.key):
                        continue
                    if self.stage == "table" and self.g is not None and not self.help and not self.ask_quit:
                        if ev.key == pygame.K_l and self.curtain is None:
                            self.log_open = not self.log_open
                        elif ev.key == pygame.K_p:
                            self.click(("pace",))
                            self.fx.toggle_pause()
                        elif ev.key == pygame.K_a:
                            self.click(("every",))
                        elif ev.key == pygame.K_m:
                            self.fx.toggle_mute()
                            self.still = not self.still
                            self.fx.set_reduced_motion(self.still)
                        elif ev.key == pygame.K_z and self.can_go_back():
                            self.click(("back",))
                        elif ev.key == pygame.K_SPACE and self.acting and not self.log_open:
                            self.click(("skip",))
                    if ev.key == pygame.K_F1:
                        self.help = not self.help
                    elif ev.key == pygame.K_ESCAPE:
                        if self.help or self.recap:
                            self.help = self.recap = False
                        elif self.ask_quit:
                            self.ask_quit = False
                        elif self.stage == "table" and self.g is not None and not self.g.over:
                            self.ask_quit = True
                        elif self.stage in ("table", "builder", "story", "wall"):
                            self.stage, self.g, self.in_story = "welcome", None, False
                            self.fx.play_music("title")
                        else:
                            return
                    if self.stage == "story" and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not self.help and not self.recap and len(self.story.page()["opts"]) == 1:
                        self.click(("turn", 0))
                        continue
                    if self.in_story and self.g is not None and self.g.over and not self.look and not self.help and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.click(("story_on",))
                        continue
                    if self.stage == "table" and self.g is not None and self.g.pending is not None and not self.help and not self.ask_quit and self.curtain is None and self.g.p[self.g.pending["pid"]].human:
                        d = self.g.pending
                        tag = {pygame.K_e: "end", pygame.K_f: "fight"}.get(ev.key)
                        if tag and d["kind"] == "main":
                            i = next((i for i, o in enumerate(d["options"]) if o.get("tag") == tag), None)
                            if i is not None:
                                self.click(("opt", i))
                        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and _is_haul_prompt(d):
                            keep_i = next((i for i, o in enumerate(d["options"]) if "leave" in o["label"].lower() or "keep" in o["label"].lower()), 0)
                            self.click(("opt", keep_i))
                        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and d["multi"]:
                            self.click(("confirm",))
                        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.quiet(d) is not None and not isinstance(self.sub, (tuple, list)):
                            self.click(("opt", self.quiet(d)))
                if ev.type == pygame.MOUSEMOTION:
                    if ev.rel != (0, 0):
                        self.key_at = None
                    if self.drag is not None and self.stage == "table":
                        pos = self._to_table2(ev.pos)
                        self.drag["pos"] = pos
                        if not self.drag["active"] and math.hypot(pos[0] - self.drag["start"][0], pos[1] - self.drag["start"][1]) > 14:
                            self.drag["active"] = True
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    self.key_at = None
                    pos = self.to_table(ev.pos)
                    if self.stage == "table" and not self.help and not self.ask_quit and not self.log_open and not self.settings_open and self.curtain is None:
                        picked = None
                        for dr, card, action, hidx in reversed(self._drag_sources):
                            if dr.collidepoint(pos):
                                picked = {"card": card, "action": action, "start": pos, "pos": pos, "active": False, "hand_idx": hidx}
                                break
                        if picked is not None:
                            self.drag = picked
                        else:
                            self.press(pos)
                    else:
                        self.press(pos)
                if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self.drag is not None:
                    pos = self._to_table2(ev.pos)
                    drag = self.drag
                    self.drag = None
                    if drag["active"]:
                        if pos[1] < 835:
                            self.fx.play("card_play")
                            self.click(drag["action"])
                    else:
                        self.press(pos)
            self.tick()
            self.t2_hover = self.t2_hover_perm = self.t2_hover_spot = None
            self.hover = self.hover_perm = self.hover_spot = None
            pos = self.mpos()
            for r, a in self.zones:
                if a[0] == "hover" and r.collidepoint(pos):
                    self.hover = self.t2_hover = a[1]
                    self.hover_perm = self.t2_hover_perm = a[2] if len(a) > 2 else None
                    self.hover_spot = self.t2_hover_spot = a[3] if len(a) > 3 else None
            self.note_ask()
            self.note_turn()
            self.draw()


def main():
    app = Table2App()
    if V.SHOTS:
        os.makedirs(V.SHOTS, exist_ok=True)
        # Quick smoke shot if --shots DIR is passed with --table2
        app.pick.update(diff="thick", dice="game", you="glass", rival="rust")
        app.start(seed=7)
        app.draw_table2()
        pygame.image.save(app.canvas, os.path.join(V.SHOTS, "table2_smoke.png"))
        pygame.quit()
        return 0
    try:
        app.loop()
    except Exception:
        V.stopped(app)
        pygame.quit()
        return 3
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
