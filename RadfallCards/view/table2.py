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

CIT_WORDS = {"chief": "Chief", "lieutenant": "Lieut.", "warden": "Warden", "kit": "Kit", "rig": "Rig", "banner": "Banner", "icon": "Icon", "gate": "Gate", "well": "Well"}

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


SAID_HERE = (("read the lines under the list before you send them", "read this note before you send them"),
             ("Each line says who would fall if you block that way.", "Point at anybody with a bright blue edge to see who would fall if they block."),
             ("the cards with a green edge", "the cards with a bright blue edge"))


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
            "xs": pygame.font.Font(None, 22),
            "s": pygame.font.Font(None, 25),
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
            pairs=self.pairs,
            fx=self.fx,
        )
        self._home_key = None                                # what the home was last told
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
        self.t2_note_y = 742                                 # where the note beside the button begins
        self.t2_page, self.t2_page_of = 0, None              # which page of a long list, and whose
        self.t2_box = None                                   # the choice box, while one is open
        self._late = []                                      # small notes drawn over everything else
        self.switch = False                                  # the player asked for the old table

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
                return self.fac[f].get("group")            # "id" is no key of a faction, so none of the eight battlefields ever showed (Bosun, on Windows)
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
        if self.stage == "welcome":
            self._present_surface(self.home.canvas)
            return
        # Never refit here: that hands present() a new, empty page (0.4.42: the story, the wall and the builder were black in any window but 1920x1080).
        self._present_surface(self.screen.surf)

    def draw(self):
        if self.stage == "welcome":
            self.tell_home()
            self.home.draw()
            if self.help:
                self._draw_help_overlay(self.home.canvas)
            self.present()
            return
        if self.stage != "table":
            super().draw()
            return
        self.draw_table2()
        self.present()

    def tell_home(self):
        """The welcome came up, or something on it changed: tell it what there is to go on with."""
        key = (id(self.waiting), id(self.told), self.told.short() if self.told is not None else "", self.note, len(self.decks), tuple(self.fresh))
        if self._home_key != key:
            self._home_key = key
            last = self.pick.get("you") if self.pick.get("you") in self.decks or self.pick.get("you") in self.pairs else ((self.waiting or {}).get("view") or {}).get("you")
            self.home.sync(self.waiting, self.told, None, self.note, self.trouble, self.fresh, last)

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
        self.t2_box, self._late = None, []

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
        self._draw_sites_stack(surf, g, me, (292, 690), opts, act)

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
        floor = self._draw_callout_bubble(surf, g, me, d, opts)
        self._draw_side_notes(surf, g, me, foe)

        # 11. Zero-orphan WAIT strip & Large Right-Side Waiting Card + Modal prompts
        if not g.over and opts:
            self._draw_wait_strip(surf, g, me, d, opts, by_card, floor)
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

        for tip_r, det in self._late:
            pygame.draw.rect(surf, PARCH_BG, tip_r, border_radius=6)
            pygame.draw.rect(surf, PARCH_BORDER, tip_r, 2, border_radius=6)
            for li, ln in enumerate(det):
                self._txt(surf, ln, (tip_r.x + 8, tip_r.y + 7 + li * 18), "xs", DARK_INK)
        # Sync zones for keyboard/click resolution
        self.zones = list(self.t2_zones)
        if not self.help:                                    # the keyboard's light: it moved, and nobody could see where it was
            self.lit_new = False
            lit = self.lit_action()
            r = next((r for a, r in self.stops() if a == lit), None) if lit is not None else None
            if r is not None:
                pygame.draw.rect(surf, RAD_GREEN, r.inflate(8, 8), 4, border_radius=12)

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
        cx = 1310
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
        self._txt(surf, "%d Key%s" % (pl.keys, "" if pl.keys == 1 else "s"), (sx, sy), "s", PURPLE_BADGE if pl.keys else DIM_TXT)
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

    def _draw_sites_stack(self, surf, g, pid, pos, opts=(), act=None):
        sites = [x for x in g.mine(pid) if x.kind == "Site"]
        ready = sum(1 for s in sites if not s.tapped)
        total = len(sites)
        x, y = pos
        pl = g.p[pid]
        res = self.fac.get(pl.deckinfo.get("faction"), {}).get("resource", "Sites")
        col = self._primary_col(pl)
        uids = {s.uid for s in sites}
        uses = [i for i, o in enumerate(opts) if o.get("uid") in uids and o.get("tag") != "equip"]

        # Fanned card outlines (like Doc's mockup)
        vis = min(max(total, 1), 5)
        cw, ch = 58, 78
        for i in range(vis):
            is_ready = i >= (vis - min(vis, ready)) if total else False
            r = pygame.Rect(x + i * 11, y - i * 3, cw, ch)
            pygame.draw.rect(surf, (32, 36, 40) if is_ready else (22, 24, 26), r, border_radius=6)
            pygame.draw.rect(surf, CYAN_GLOW if uses else col if is_ready else (74, 70, 64), r, 2, border_radius=6)

        # Label next to stack
        lx = x + vis * 11 + cw + 8
        self._txt(surf, res, (lx, y + 2), "s", col if ready else DIM_TXT)
        self._txt(surf, "%d of %d ready" % (ready, total), (lx, y + 25), "s", CREAM if ready else DIM_TXT)
        scrap = sum(1 for q in g.mine(pid) if q.token and q.name == "Scrap")
        if uses:                                             # a Site with a use of its own had no button at all
            self._txt(surf, "Use a Site", (lx, y + 48), "s", CYAN_GLOW)
        elif scrap:
            self._txt(surf, "Scrap %d" % scrap, (lx, y + 48), "xs", DIM_TXT)
        if sites:
            stack_r = pygame.Rect(x, y - 15, vis * 11 + cw + 130, ch + 20)
            if uses:
                self.t2_zones.append((stack_r, act(uses[0] if len(uses) == 1 else tuple(uses))))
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

        # Citadel section: all of it. It showed six of twelve, and the Rig, the Icon, the Banners, the Gate and the Well could not be played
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

        cols, tw, th, gap = (2, 102, 86, 10) if len(cit_items) <= 6 else (3, 94, 63, 6)
        for idx, (zone_name, slot, card) in enumerate(cit_items):
            rx = x0 + idx % cols * (tw + gap)
            ry = cy + idx // cols * (th + gap)
            r = pygame.Rect(rx, ry, tw, th)
            oi = by_card.get((zone_name, slot))
            playable = oi is not None
            pic = self._art_cut(card, tw - 4, th - 4)
            pygame.draw.rect(surf, DARK_PANEL, r, border_radius=7)
            if pic is not None:
                surf.blit(pic, (rx + 2, ry + 2))
            surf.blit(self._tile_gradient(tw - 4, th - 4), (rx + 2, ry + 2))
            pygame.draw.rect(surf, CYAN_GLOW if playable else DARK_BORDER, r, 3 if playable else 1, border_radius=7)
            self._txt(surf, V.short_name(card), (rx + 6, ry + th - 21), "xs", CREAM, maxw=tw - 12)
            # What sort of piece it is, or what is special about it (dark ink on warm yellow)
            tag = "free" if slot in ("relic1", "relic2") else "Toll +%d" % pl.toll if slot == "chief" and pl.toll else CIT_WORDS.get(slot.rstrip("12"), "")
            if tag:
                pw = self._f2("xs").size(tag)[0] + 10
                pr = pygame.Rect(rx + 4, ry + 4, pw, 18)
                free = tag == "free"
                pygame.draw.rect(surf, FREE_PILL if free else DARK_PANEL, pr, border_radius=4)
                self._txt(surf, tag, (pr.x + 5, pr.y + 2), "xs", DARK_INK if free else GOLD_TXT)
            if playable:
                self.t2_zones.append((r, act(oi)))
            self.t2_zones.append((r, ("hover", card, None, (zone_name, slot))))

        rows_used = max(1, (len(cit_items) + cols - 1) // cols)
        ny = cy + rows_used * (th + gap) + 4

        # Gamerz Fix 3: Left-Dock Citadel Stands Progress Line
        prog = self._citadel_progress(g, me)
        self.citadel_focus = False
        if prog is not None:
            pr = pygame.Rect(x0, ny, 218, 46)
            hot = pr.collidepoint(self._mpos2()) if not V.SHOTS else False
            if hot:
                self.citadel_focus = True
            pygame.draw.rect(surf, PARCH_BG if hot else (42, 36, 24), pr, border_radius=6)
            pygame.draw.rect(surf, GOLD_BORDER, pr, 2, border_radius=6)
            lines = self._wrap2(prog["line"], "xs", 204)[:2]
            for li, ln in enumerate(lines):
                self._txt(surf, ln, (pr.x + 7, pr.y + 5 + li * 18), "xs", DARK_INK if hot else GOLD_TXT)
            if hot:
                # Hover detail pill beside the dock (dark ink on parchment), as tall as its words
                det = self._wrap2(prog["detail"], "xs", 344)
                tip_r = pygame.Rect(x0 + 226, ny - 6, 360, 14 + len(det) * 18)
                self._late.append((tip_r, det))
            self.t2_zones.append((pr, ("t2_citadel_focus",)))
            ny += 50

        # Stockpile section
        sy = max(ny + 4, 650)
        shut = g.stockpile_shut(me)
        vault_left = [v for v in pl.vault if not v["used"]]
        vault_playable = any(by_card.get(("vault", i)) is not None for i, v in enumerate(pl.vault) if not v["used"])
        self._txt(surf, "Stockpile", (x0, sy), "m", CREAM)
        status_txt = "open" if not shut else ("opens turn 5" if g.round_no() < 5 else "shut")
        self._txt(surf, status_txt, (x0 + 216, sy + 5), "xs", RAD_GREEN if not shut else DIM_TXT, right=True)
        sy += 32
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
        self._txt(surf, str(len(vault_left)), (x0 + 148, sy + 30), "xl", PURPLE_BADGE)
        self._txt(surf, "open it" if vault_playable else "look", (x0 + 148, sy + 74), "xs", CYAN_GLOW if vault_playable else DIM_TXT)
        self.t2_zones.append((vr, ("t2_vault",)))

    def _draw_battlefield_side(self, surf, g, pid, is_me, by_uid, carry, asked_about, d, act):
        me = self.viewer
        perms = [x for x in g.mine(pid) if x.kind not in ("Site", "Token") and x.att is None]
        rects = {}
        if not perms:
            return rects
        small = len(perms) > 7

        # Check if currently hovering/selecting Gear to equip (Gamerz Fix 2 live keyword preview)
        equip_gear_card = None
        if isinstance(self.sub, int):
            gp = g.perm(self.sub)
            if gp is not None:
                equip_gear_card = gp.card

        for pm, tx, ty, cw, ch in self._places(perms, is_me):
            if pm.attacking:
                step = 6 if small else 26 if is_me else 34
                ty = ty - step if is_me else ty + step
            sx, sy = self.fx.get_card_pos(str(pm.uid), (tx, ty))
            x, y = int(sx), int(sy)
            r = pygame.Rect(x, y, cw, ch)
            rects[pm.uid] = r

            oi = by_uid.get(pm.uid)
            selected = d is not None and d["multi"] and oi is not None and oi in self.multi
            playable = oi is not None or pm.uid in carry
            fcol = self.colour_of(pm.card)
            bcol, bw = fcol, 2 if small else 3
            if pm.uid == asked_about or selected or pm.attacking or (self.acting and pm.uid in self.lit):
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
            pt_w = (48 if small else 56) if has_stats else 0
            # The name whole: beside the numbers when it fits there, over them when it does not
            wide = self._f2("xs").size
            whole = lambda w: self._wrap2(" ".join(q if wide(q)[0] <= w else q.replace("-", "- ") for q in V.short_name(pm.card).split()), "xs", w - 2)
            most = 1 if ch < 70 else 2
            name_w = cw - pt_w - 12
            name_lines = whole(name_w)
            ny = y + ch - (6 if small else 10) - min(most, len(name_lines)) * 17
            if ch >= 100 and has_stats and (len(name_lines) > most or any(wide(ln)[0] > name_w for ln in name_lines)):
                name_w, most = cw - 12, 3 if ch >= 130 else 2
                name_lines = whole(name_w)
                ny = y + ch - 34 - min(most, len(name_lines)) * 17
            name_lines = name_lines[:most] if most > 1 else [V.short_name(pm.card)]
            for ln in name_lines:
                self._txt(surf, ln, (x + 7, ny), "xs", CREAM, maxw=name_w)
                ny += 17
            if has_stats:
                p, t = g.stats(pm)
                rem_t = max(0, t - pm.damage)
                pt_h = 24 if small else 28
                pt_r = pygame.Rect(x + cw - pt_w - 5, y + ch - pt_h - 5, pt_w, pt_h)
                pygame.draw.rect(surf, (18, 18, 20), pt_r, border_radius=5)
                pygame.draw.rect(surf, bcol, pt_r, 1, border_radius=5)
                self._txt(surf, "%d/%d" % (p, rem_t), (pt_r.centerx, pt_r.y + (4 if small else 5)), "s", RAD_WARN if pm.damage > 0 else CREAM, center=True)

            # What it wears, and its Rust: small dark plates under the top edge
            attached = [eq for eq in g.board if eq.att == pm.uid]
            plates = []
            if attached:
                attached.sort(key=lambda q: -q.rust)             # the one in trouble is named, with the word in front
                q = attached[0]
                rusty = "Seized: " if q.rust and g.seized(q) else "Rust %d: " % q.rust if q.rust else "+"
                plates.append((rusty + V.short_name(q.card) + (" +%d" % (len(attached) - 1) if len(attached) > 1 else ""), RAD_WARN if q.rust else GOLD_TXT))
            if pm.rust:
                plates.append(("Seized" if small and g.seized(pm) else "Seized, Rust %d" % pm.rust if g.seized(pm) else "Rust %d" % pm.rust, RAD_WARN))
            py = y + 10 if not small else y + 22 if (pm.tapped or is_me and playable or pm.sick and is_me) else y + 4
            for words, ink in plates[:1 if ch < 80 else 2]:
                gr = pygame.Rect(x + 6, py, cw - 12, 19)
                pygame.draw.rect(surf, (24, 24, 28), gr, border_radius=4)
                self._txt(surf, words, (gr.x + 5, gr.y + 2), "xs", ink, maxw=cw - 20)
                py += 21

            # Top status pills ("Use", "new", "spent") - DARK INK on light pills
            pill_txt, pill_col = None, None
            if is_me and pm.kind == "Survivor" and pm.sick and not pm.tapped:
                pill_txt, pill_col = "new", NEW_PILL
            elif is_me and playable and d and d["kind"] == "main":
                pill_txt, pill_col = "Equip" if pm.uid in carry and oi is None else "Use", USE_PILL
            elif pm.tapped:
                pill_txt = "spent"
            if pill_txt:
                pw = max(46 if small else 54, self._f2("xs").size(pill_txt)[0] + 18)
                pr = pygame.Rect(x + (cw - pw) // 2, y + 2 if small else y - 13, pw, 18 if small else 22)
                pygame.draw.rect(surf, pill_col or DARK_BTN, pr, border_radius=6)
                if pill_col is None:
                    pygame.draw.rect(surf, DARK_BORDER, pr, 1, border_radius=6)
                self._txt(surf, pill_txt, (pr.centerx, pr.y + (1 if small else 3)), "xs", DARK_INK if pill_col else DIM_TXT, center=True)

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
            attackers, late = [x for x in g.board if x.attacking], None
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
                        outcome = re.split(r"[,.]", outcome)[0]
                        pw = max(72, self._f2("xs").size(outcome)[0] + 18)
                        pr = pygame.Rect(br.centerx - pw // 2, br.y - 14, pw, 24)
                        pygame.draw.rect(surf, CYAN_GLOW, pr, border_radius=6)
                        self._txt(surf, outcome, (pr.centerx, pr.y + 4), "xs", DARK_INK, center=True)
                elif d and d["kind"] == "block" and d["pid"] == me and opts and opts[0].get("attacker") == att.uid:
                    tag = "Block this one? It hits for %d" % g.stats(att)[0]      # they are asked about one at a time
                    pw = self._f2("xs").size(tag)[0] + 20
                    pr = pygame.Rect(ar.centerx - pw // 2, ar.bottom + 6, pw, 26)
                    late = (pr, tag)
                elif att.ctrl == foe and len(attackers) <= 6:    # with a crowd the plates lay over each other; the note at the right has the sum
                    dmg = g.stats(att)[0]
                    tag = "nobody blocks: %d" % dmg
                    pw = self._f2("xs").size(tag)[0] + 20
                    pr = pygame.Rect(ar.centerx - pw // 2, ar.bottom + 8, pw, 24)
                    pygame.draw.rect(surf, DARK_RED, pr, border_radius=5)
                    pygame.draw.rect(surf, DARK_RED_BORDER, pr, 1, border_radius=5)
                    self._txt(surf, tag, (pr.centerx, pr.y + 4), "xs", CREAM, center=True)

            if late:                                             # over its neighbours' plates
                pr, tag = late
                pygame.draw.rect(surf, GOLD_TXT, pr, border_radius=6)
                pygame.draw.rect(surf, DARK_INK, pr, 1, border_radius=6)
                self._txt(surf, tag, (pr.centerx, pr.y + 5), "xs", DARK_INK, center=True)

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
                            pw = max(84, self._f2("xs").size(outcome)[0] + 20)     # one plate at a time, so it may say all of it
                            pr = pygame.Rect(br.centerx - pw // 2, br.y - 18, pw, 26)
                            pr.clamp_ip(pygame.Rect(400, 0, 1080, TH))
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

            self._draw_hand_card(surf, g, me, card, r, playable=playable, large=False, dearer=self._dearer(g, me, card))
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
            self._draw_hand_card(surf, g, me, card, big_r, playable=playable, large=True, dearer=self._dearer(g, me, card))
            if playable:
                action = act(oi)
                self.t2_zones.append((big_r, action))
                self._drag_sources.append((big_r, card, action, i))
            self.t2_zones.append((big_r, ("hover", card, None, ("hand", None))))

    def _draw_hand_card(self, surf, g, me, card, r, playable=False, large=False, dearer=0):
        fcol = self.colour_of(card)
        bcol = CYAN_GLOW if playable else fcol
        bw = 4 if playable else 2
        pygame.draw.rect(surf, (36, 38, 42), r, border_radius=12)
        iron = D.frame(self.fids(card), r.w, r.h, 10 if large else 6, vault=bool(card.get("vault")))
        if iron is not None:
            surf.blit(iron, r.topleft)
        pygame.draw.rect(surf, bcol, r, bw, border_radius=12)
        pad = 12 if large else 8
        body, art_part = [], 0.54
        if large:                                            # the picture gives way to the words: a long card used to stop in the middle of a sentence
            words = card.get("show") or card.get("text") or ""
            if not str(words).strip():
                words = card.get("flavor", "")
            body = self._wrap2(words, "xs", r.w - 2 * pad - 16)
            need = 34 + 19 * len(body) + (26 if card.get("power") is not None else 0)
            art_part = max(0.12, min(0.46, (r.h - 2 * pad - 40 - need) / r.h))
        art_r = pygame.Rect(r.x + pad, r.y + pad, r.w - pad * 2, int(r.h * art_part))
        pic = self._art_cut(card, art_r.w, art_r.h)
        if pic is not None:
            surf.blit(pic, art_r.topleft)
        pygame.draw.rect(surf, (20, 20, 22), art_r, 2)

        # Cost badge top-right
        cost_txt = V.keys_words(card) if card.get("vault") else self.short_cost(card)
        if dearer:
            cost_txt = "%s, %+d" % (cost_txt, dearer) if cost_txt else "%+d" % dearer
        if cost_txt:
            f = "s" if large else "xs"
            cw_b = max(34, self._f2(f).size(cost_txt)[0] + 14)
            cr = pygame.Rect(r.right - pad - cw_b if large else r.x + pad, r.y + pad, cw_b, 28 if large else 22)      # at the left in the hand: the next card lies over the right
            pygame.draw.rect(surf, (26, 26, 28), cr, border_radius=5)
            pygame.draw.rect(surf, RAD_WARN if dearer > 0 else bcol, cr, 1, border_radius=5)
            self._txt(surf, cost_txt, (cr.centerx, cr.y + (5 if large else 3)), f, RAD_WARN if dearer > 0 else RAD_GREEN if dearer else CREAM, center=True)

        # Title bar (solid dark)
        ty = art_r.bottom + 4
        th = 32 if large else 24
        tr = pygame.Rect(r.x + pad, ty, r.w - pad * 2, th)
        pygame.draw.rect(surf, (26, 28, 30), tr, border_radius=5)
        name = card["name"] if large else V.short_name(card)
        f = "s" if large and self._f2("s").size(name)[0] <= tr.w - 10 else "xs"
        if large:
            self._txt(surf, name, (tr.centerx, tr.y + (6 if f == "s" else 9)), f, CREAM, maxw=tr.w - 10, center=True)
        else:                                                # from the left: in the hand the next card lies over the right
            self._txt(surf, name, (tr.x + 5, tr.y + 4), f, CREAM, maxw=tr.w - 8)

        # Parchment rules box (STRICT DARK INK on warm parchment)
        py = tr.bottom + 4
        ph = r.bottom - py - pad
        if ph > 24:
            pr = pygame.Rect(r.x + pad, py, r.w - pad * 2, ph)
            pygame.draw.rect(surf, PARCH_BG, pr, border_radius=6)
            pygame.draw.rect(surf, PARCH_BORDER, pr, 1, border_radius=6)
            if large:
                self._txt(surf, card.get("type", card.get("kind", "")), (pr.x + 8, pr.y + 6), "xs", DARK_SUB, maxw=pr.w - 16)
                ly = pr.y + 26
                for ln in body:
                    self._txt(surf, ln, (pr.x + 8, ly), "xs", DARK_INK)
                    ly += 19
                self._body_end = (ly, pr.bottom - (26 if card.get("power") is not None else 0))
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
        sec_label, sec_act, third = None, None, None
        back_txt = self.can_go_back() if (d and not d["multi"]) else None

        if g.over:
            prim_label, prim_sub, prim_act = "End screen", "see the final tally", ("look",)
            sec_label, sec_act = ("Go on with the story", ("story_on",)) if self.in_story else ("Back to welcome", ("again",))
        elif self.acting:
            prim_label, prim_sub, prim_act = "Skip rival turn", "Space", ("skip",)
        elif d and opts and d["pid"] == me:
            kind = d["kind"]
            if kind == "main":
                fi = next((i for i, o in enumerate(opts) if o.get("tag") == "fight"), None)
                ei = next((i for i, o in enumerate(opts) if o.get("tag") == "end"), None)
                if fi is not None:
                    self._bound_opts.add(fi)
                    prim_label, prim_sub, prim_act = "Fight", "when your cards are down", ("opt", fi)
                    if ei is not None:
                        self._bound_opts.add(ei)
                        sec_label, sec_act = "End turn", ("opt", ei)
                elif ei is not None:
                    self._bound_opts.add(ei)
                    prim_label, prim_sub, prim_act = "End turn", "when you are done", ("opt", ei)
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
                    sec_label = "Clear all (A)" if len(self.multi) == len(opts) else "Pick all (A)"
                    sec_act = ("every",)
                if self.can_go_back():
                    if sec_act is None:
                        sec_label, sec_act = "Back to Main (Z)", ("back",)
                    else:
                        third = ("Back to Main (Z)", ("back",))
            elif kind == "at_icon":
                n_sel = len(self.multi)
                prim_label = "Hit the Icon" if n_sel else "Ignore Icon"
                prim_sub = "%d aimed at Icon" % n_sel if n_sel else "all go for %s" % g.p[1 - me].name
                prim_act = ("confirm",)
                if len(opts) > 2:
                    sec_label, sec_act = "Clear all (A)" if len(self.multi) == len(opts) else "Pick all (A)", ("every",)
                if self.can_go_back():
                    if sec_act is None:
                        sec_label, sec_act = "Back to Main (Z)", ("back",)
                    else:
                        third = ("Back to Main (Z)", ("back",))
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

            if back_txt:
                undo_map = {
                    "Back to your last block": "Undo last block",
                    "Back to who attacks": "Back to attackers",
                    "Back to your Main step": "Back to Main",
                    "Take the card back": "Take card back",
                }
                words = undo_map.get(back_txt, "Take card back") + " (Z)"
                if sec_act is None:
                    sec_label, sec_act = words, ("back",)
                else:
                    third = (words, ("back",))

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
        if third:
            r3 = pygame.Rect(1554, 1006, 336, 40)
            hot = r3.collidepoint(self._mpos2()) if not V.SHOTS else False
            pygame.draw.rect(surf, DARK_BTN_HOT if hot else DARK_BTN, r3, border_radius=8)
            pygame.draw.rect(surf, DARK_BORDER, r3, 1, border_radius=8)
            self._txt(surf, third[0], (r3.centerx, r3.y + 11), "s", CREAM, center=True)
            self.t2_zones.append((r3, third[1]))
            self.rows_at.append((third[1], None, 0, None, None))

    def _draw_wait_strip(self, surf, g, me, d, opts, by_card=None, floor=742):
        """The large waiting card at the right, and under it a button for every answer that has no spot on the table."""
        show_cards = list(d.get("show") or [])
        waiting_card = show_cards[0] if len(show_cards) == 1 else None
        if waiting_card is None and d["kind"] in ("counter", "toll", "ransom"):
            waiting_card = next((o.get("card") for o in opts if o.get("card")), None)
        rows = self._strip_rows(g, me, d, opts, by_card or {})
        if waiting_card is None and not rows:
            return
        wx, wy = 1594, 72
        if waiting_card is not None:
            title_map = {"counter": "Waiting to resolve", "toll": "Pay toll or cancel", "ransom": "Pay ransom or cancel", "look": "Revealed card",
                         "seer": "Top of deck", "swap": "Offered card", "yesno": "Rolled Stockpile"}
            hr = pygame.Rect(wx, wy, 296, 30)
            pygame.draw.rect(surf, DARK_PANEL, hr, border_radius=8)
            pygame.draw.rect(surf, AMBER_GLOW, hr, 2, border_radius=8)
            self._txt(surf, title_map.get(d["kind"], "Waiting card"), (hr.centerx, hr.y + 6), "s", GOLD_TXT, center=True)
            cr = pygame.Rect(wx, wy + 34, 296, 400)
            self._draw_hand_card(surf, g, me, waiting_card, cr, playable=False, large=True)
            pygame.draw.rect(surf, AMBER_GLOW, cr, 3, border_radius=12)
            self.t2_zones.append((cr, ("hover", waiting_card, None, None)))
            wy = cr.bottom + 8
        fit = max(1, (floor - wy) // 42)
        if len(rows) > fit:                                  # the rest is one click further, never lost
            rest = [a[1] for w, a, c in rows[fit - 1:] if a[0] == "opt"]
            more = [a[1] for w, a, c in rows[fit - 1:] if a[0] == "sub"]
            rest += [i for i, o in enumerate(opts) if o.get("tag") == "equip" and o.get("gear") in more]
            rows = rows[:fit - 1] + [("%d more you can do" % (len(rows) - fit + 1), ("sub", rest), None)]
        for lab, action, card in rows:
            br = pygame.Rect(wx, wy, 296, 38)
            hot = br.collidepoint(self._mpos2()) if not V.SHOTS else False
            pygame.draw.rect(surf, DARK_BTN_HOT if hot else DARK_BTN, br, border_radius=8)
            pygame.draw.rect(surf, CYAN_GLOW if hot else GOLD_BORDER, br, 1, border_radius=8)
            two = self._wrap2(lab, "xs", br.w - 20)
            if len(two) == 1:
                self._txt(surf, lab, (br.x + 10, br.y + 11), "xs", CREAM)
            else:
                self._txt(surf, two[0], (br.x + 10, br.y + 3), "xs", CREAM)
                self._txt(surf, " ".join(two[1:]), (br.x + 10, br.y + 20), "xs", CREAM, maxw=br.w - 20)
            self.t2_zones.append((br, action))
            self.rows_at.append((action, None, 0, card, None))
            if card is not None:
                self.t2_zones.append((br, ("hover", card, None, None)))
            wy += 42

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
        """Warm parchment callout with STRICT DARK INK for Wenna's tips, combat math, or why-not. Returns where it begins, so nothing is laid over it."""
        title, lines, tips = self._callout_lines(g, me, d, opts)
        self.t2_note_y = 742
        if not lines:
            return 742
        most = 12
        if len(lines) > most:
            lines = lines[:most - 1] + [("...", False)]
        small = len(lines) > 7
        step, font = (19, "xs") if small else (24, "s")
        if small and font == "xs":                           # the same words fill fewer lines in the smaller letters
            pass
        bh = 20 + (22 if title else 0) + len(lines) * step
        r = pygame.Rect(1482, 742 - bh, 408, bh)
        self.t2_note_y = r.y
        pygame.draw.rect(surf, PARCH_BG, r, border_radius=10)
        pygame.draw.rect(surf, PARCH_BORDER, r, 2, border_radius=10)
        yy = r.y + 10
        if title:
            self._txt(surf, title, (r.x + 14, yy), "xs", DARK_SUB)
            if tips:
                nt_r = pygame.Rect(r.right - 110, r.y + 7, 98, 22)
                pygame.draw.rect(surf, (224, 212, 184), nt_r, border_radius=5)
                pygame.draw.rect(surf, PARCH_BORDER, nt_r, 1, border_radius=5)
                self._txt(surf, "No more tips", (nt_r.centerx, nt_r.y + 3), "xs", DARK_INK, center=True)
                self.t2_zones.append((nt_r, ("tips_off",)))
            yy += 22
        for ln, bad in lines:
            self._txt(surf, ln, (r.x + 14, yy), font, DARK_RED if bad else DARK_INK)
            yy += step
        return r.y - 8

    def _draw_prompt_overlay(self, surf, g, me, d, opts):
        """Compact dark-slate choice box for prompts that need explicit selection (Haul, Target, Equip, Search, Die, Sure, Sub).
        All of its words and all of its lines: long ones take a second line, long lists a second column, and longer ones a page."""
        got = self._prompt_rows(g, me, d, opts)
        if got is None:
            return
        header, rows = got
        show = [c for c in d.get("show") or [] if not any(o.get("card") is c for o in opts)] if self.sub is None else []
        top = 150
        if len(show) > 1:                                    # the Stockpile, rolled in front of you: all three of it
            w = min(286, 1240 // len(show) - 14)
            x0 = (TW - len(show) * (w + 14) + 14) // 2
            for i, c in enumerate(show):
                cr = pygame.Rect(x0 + i * (w + 14), 72, w, 400)
                self._draw_hand_card(surf, g, me, c, cr, large=True)
                self.t2_zones.append((cr, ("hover", c, None, None)))
            top = 486
        die = d["kind"] == "die" and self.sub is None and len(rows) > 6
        per_page = 60 if die else 20
        pages = (len(rows) + per_page - 1) // per_page
        self.t2_page = self.t2_page % max(1, pages) if self.t2_page_of == (len(g.answers), str(self.sub)) else 0
        self.t2_page_of = (len(g.answers), str(self.sub))
        if pages > 1:
            last = [q for q in rows if q[1] == ("sub", None)]
            core = [q for q in rows if q[1] != ("sub", None)]
            rows = core[self.t2_page * per_page:(self.t2_page + 1) * per_page] + last
        # When everything to choose from lies on the table the box stands aside, and the cards themselves can be clicked
        on_table = self.sub is None and not show and len(rows) <= 8 and all(q[3] is not None and q[3].uid in self._board_rects or q[1][0] != "opt" or str(q[0]).startswith(("Rival Chief", "Your Chief")) or opts[q[1][1]].get("tag") == "pass" for q in rows)
        cols = 1 if die or len(rows) <= 9 else 2
        cw = 412 if on_table else 560
        mw = cw * cols + (12 if cols == 2 else 0)
        heads = self._wrap2(header, "m", mw - 40)[:5]
        shaped = []
        for idx, q in enumerate(rows):
            words = self._wrap2(("%d. " % (idx + 1) if idx < 9 and not q[0][:1].isdigit() else "") + q[0], "s", cw - 64)[:3]
            shaped.append((words, 26 + 22 * (len(words) - 1) + (12 if len(rows) <= 9 else 8)))
        half = (len(rows) + cols - 1) // cols
        if die:
            body = 62 * ((len(rows) + 4) // 5)
        else:
            body = max(sum(h + 6 for w, h in shaped[c * half:(c + 1) * half]) for c in range(cols)) if rows else 0
        mh = 26 + 28 * len(heads) + body + 16 + (48 if pages > 1 else 0)
        mx = 1478 if on_table else (TW - mw) // 2
        my = 72 if on_table else max(66, min(top, TH - 24 - mh)) if len(show) > 1 else max(66, min((TH - mh) // 2 - 40, 700 - mh) if mh < 620 else 66)
        mr = pygame.Rect(mx, my, mw, mh)
        self.t2_box = mr
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=12)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=12)
        self.t2_zones.append((mr, ("noop",)))                # a click beside a line must not play a card that lies under the box
        for i, l in enumerate(heads):
            self._txt(surf, l, (mr.x + 20, mr.y + 16 + 28 * i), "m", GOLD_TXT)
        y0 = mr.y + 22 + 28 * len(heads)
        mine = []
        mouse = self._mpos2() if not V.SHOTS else (-9, -9)
        for idx, ((lab, act_t, card, pm, is_def), (words, h)) in enumerate(zip(rows, shaped)):
            if die:
                rr = pygame.Rect(mr.x + 20 + idx % 5 * 105, y0 + idx // 5 * 62, 98, 54)
                words = [lab]
            else:
                c, k = divmod(idx, half)
                rr = pygame.Rect(mr.x + 18 + c * (cw + 6), y0 + sum(q[1] + 6 for q in shaped[c * half:idx]), cw - 36, h)
            hot = rr.collidepoint(mouse)
            if is_def:
                _draw_gradient_button(surf, rr, GOLD_BTN_TOP, GOLD_BTN_BOT, GOLD_BORDER, radius=8)
            else:
                pygame.draw.rect(surf, DARK_BTN_HOT if hot else DARK_BTN, rr, border_radius=8)
                pygame.draw.rect(surf, GOLD_TXT if hot else DARK_BORDER, rr, 1, border_radius=8)
            ink = DARK_INK if is_def else CREAM
            if die:
                self._txt(surf, lab, (rr.centerx, rr.y + 13), "l" if len(lab) < 5 else "xs", ink, maxw=90, center=True)
            else:
                yy = rr.y + (rr.h - 22 * len(words)) // 2 + 2
                for l in words:
                    self._txt(surf, l, (rr.x + 14, yy), "s", ink, maxw=rr.w - 20)
                    yy += 22
            self.t2_zones.append((rr, act_t))
            mine.append((act_t, None, 0, card, pm))
            if card is not None:
                self.t2_zones.append((rr, ("hover", card, pm, None)))
        if pages > 1:
            rr = pygame.Rect(mr.centerx - 150, mr.bottom - 54, 300, 40)
            pygame.draw.rect(surf, DARK_BTN, rr, border_radius=8)
            pygame.draw.rect(surf, GOLD_BORDER, rr, 1, border_radius=8)
            self._txt(surf, "More (page %d of %d)" % (self.t2_page + 1, pages), (rr.centerx, rr.y + 11), "s", CREAM, center=True)
            self.t2_zones.append((rr, ("t2_more",)))
            mine.append((("t2_more",), None, 0, None, None))
        self.rows_at = mine + self.rows_at                   # 1 to 9 are the lines you see numbered: 1 used to press the big button

    def _draw_hover_card(self, surf, g, me):
        if self.t2_hover is None or self.help or self.log_open or self.settings_open or (g.over and not self.look):
            return
        # Hand cards already rise large when hovered; what the table says of them stands beside them
        in_hand = self.t2_hover_spot == ("hand", None)
        card = self.t2_hover
        lw, lh = 286, 408
        mx, _my = self._mpos2()
        if in_hand:
            big_r = pygame.Rect(1180, 560, lw, 0)
        else:
            big_r = pygame.Rect(1580 if mx < 1200 else 258, 72, lw, lh)
            self._draw_hand_card(surf, g, me, card, big_r, playable=False, large=True)
        notes = []
        for line, ink in self.table_notes(card, self.t2_hover_perm, self.t2_hover_spot):
            for l in self._wrap2(line, "xs", lw - 20):
                notes.append((l, DARK_RED if ink == V.HURT else DARK_INK if ink == V.INK else DARK_SUB))
        if not notes:
            return
        room = 18 if in_hand else (TH - 60 - big_r.bottom) // 18
        notes = notes[:room]
        nr = pygame.Rect(big_r.x, big_r.bottom + 6, lw, 14 + 18 * len(notes))
        if not in_hand and big_r.x > 1200 and nr.bottom > self.t2_note_y - 6:      # it lay over the sum of the fight, just as you picked somebody
            nr.topleft = (big_r.x - lw - 8, big_r.y)
        if in_hand:                                          # left of the card that rose, or right of it when that is the first in the hand
            up = next((r for r, a in reversed(self.t2_zones) if a[0] == "hover" and a[1] is card and r.h > 300), None)
            if up is None:
                return
            nr = pygame.Rect(up.x - lw - 8 if up.x - lw - 8 >= 250 else up.right + 8, 0, lw, nr.h)
            nr.bottom = TH - 30
        pygame.draw.rect(surf, PARCH_BG, nr, border_radius=8)
        pygame.draw.rect(surf, PARCH_BORDER, nr, 2, border_radius=8)
        for i, (l, ink) in enumerate(notes):
            self._txt(surf, l, (nr.x + 10, nr.y + 7 + i * 18), "xs", ink)

    def _draw_vault_drawer(self, surf, g, me, by_card, act):
        pl = g.p[me]
        cards = [(i, g.cards[v["id"]]) for i, v in enumerate(pl.vault) if not v["used"]]
        mw = max(420, len(cards) * 250 + 40)
        mr = pygame.Rect((TW - mw) // 2, 250, mw, 440)
        self.t2_zones.append((mr, ("noop",)))
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=12)
        pygame.draw.rect(surf, PURPLE_BADGE, mr, 2, border_radius=12)
        shut = g.stockpile_shut(me)
        self._txt(surf, "Your Stockpile (%s). You have %d Key%s." % (shut or "open", pl.keys, "" if pl.keys == 1 else "s"), (mr.x + 22, mr.y + 18), "m" if mw > 700 else "s", CREAM, maxw=mw - 130)
        close_r = pygame.Rect(mr.right - 92, mr.y + 14, 74, 32)
        pygame.draw.rect(surf, DARK_BTN, close_r, border_radius=6)
        pygame.draw.rect(surf, DARK_BORDER, close_r, 1, border_radius=6)
        self._txt(surf, "Close", (close_r.centerx, close_r.y + 7), "xs", CREAM, center=True)
        self.t2_zones.append((close_r, ("t2_vault",)))
        cx = mr.x + 24
        for idx, card in cards:
            cr = pygame.Rect(cx, mr.y + 60, 236, 360)
            oi = by_card.get(("vault", idx))
            self._draw_hand_card(surf, g, me, card, cr, playable=(oi is not None), large=True)
            if oi is not None:
                self.t2_zones.append((cr, act(oi)))
            self.t2_zones.append((cr, ("hover", card, None, ("vault", None))))
            cx += 250

    def _draw_rival_citadel_drawer(self, surf, g, foe):
        pl = g.p[foe]
        cards = [g.cards[st["id"]] for slot, st in pl.cit.items() if st["state"] == "zone" and not (slot == "icon" and pl.icon_cast)]
        cards += [g.cards[v["id"]] for v in pl.vault if not v["used"]]
        mr = pygame.Rect(24, 64, 520, min(640, 86 + len(cards) * 32))
        self.t2_zones.append((mr, ("noop",)))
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
        self.t2_zones.append((mr, ("noop",)))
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
        btns = [
            ("Rival pace: %s (P)" % ("Quick" if self.quick else "Steady"), ("pace",)),
            ("Movement: %s (M)" % ("Off" if self.still else "On"), ("t2_still",)),
            ("Sound: %s" % ("Off" if self.fx.muted else "On"), ("t2_mute",)),
            ("Fullscreen (F11)", ("t2_full",)),
            ("Tips: %s" % ("Off" if self.tips is None else "On"), ("t2_tips_toggle",)),
            ("The old table", ("t2_classic",)),
            ("Leave game", ("leave",)),
        ]
        if self.hot:
            btns.pop(0)
        mr = pygame.Rect(TW - 330, 70, 310, 64 + 46 * len(btns))
        self.t2_zones.append((mr, ("noop",)))
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=12)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=12)
        self._txt(surf, "Settings", (mr.x + 18, mr.y + 16), "m", GOLD_TXT)
        by = mr.y + 54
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
        mr = pygame.Rect(160, 40, TW - 320, TH - 80)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=14)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=14)
        self._txt(surf, "How to play, in three minutes", (mr.x + 28, mr.y + 20), "l", GOLD_TXT)
        paras = [self._wrap2(C.shown(q).replace("The lines there say who would fall.", "Point at a blocker to see who would fall."), "s", mr.w - 56) for q in V.HELP]
        n = sum(len(q) for q in paras)
        step = min(24, (mr.h - 116 - 6 * len(paras)) // n)      # every line of it: the last ones used to fall off the page
        gap = min(12, (mr.h - 116 - step * n) // len(paras))
        yy = mr.y + 68
        for q in paras:
            for ln in q:
                self._txt(surf, ln, (mr.x + 28, yy), "s", CREAM)
                yy += step
            yy += gap
        self._help_end = (yy, mr.bottom - 36)
        self._txt(surf, "Click anywhere, or press F1 or Esc, to close.", (mr.centerx, mr.bottom - 32), "xs", DIM_TXT, center=True)

    def _draw_quit_overlay(self, surf):
        veil = pygame.Surface((TW, TH), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 170))
        surf.blit(veil, (0, 0))
        self.t2_zones = []
        mr = pygame.Rect(TW // 2 - 300, TH // 2 - 110, 600, 220)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=12)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=12)
        self._txt(surf, "Leave this game?", (mr.centerx, mr.y + 28), "l", GOLD_TXT, center=True)
        words = "This game could not be saved: the folder can't be written." if not self.kept else "The story keeps it. Press Go on to come back." if self.in_story else "Your game is kept. Press Go on to come back."
        self._txt(surf, words, (mr.centerx, mr.y + 84), "s", CREAM if self.kept else RAD_WARN, center=True)
        yes_r = pygame.Rect(mr.x + 60, mr.bottom - 74, 220, 48)
        no_r = pygame.Rect(mr.right - 280, mr.bottom - 74, 220, 48)
        pygame.draw.rect(surf, DARK_BTN, yes_r, border_radius=8)
        pygame.draw.rect(surf, DARK_BORDER, yes_r, 1, border_radius=8)
        self._txt(surf, "Leave", (yes_r.centerx, yes_r.y + 13), "m", CREAM, center=True)
        _draw_gradient_button(surf, no_r, GOLD_BTN_TOP, GOLD_BTN_BOT, GOLD_BORDER, radius=8)
        self._txt(surf, "Keep playing (Esc)", (no_r.centerx, no_r.y + 13), "m", DARK_INK, center=True)
        self.t2_zones.append((yes_r, ("quit_yes",)))
        self.t2_zones.append((no_r, ("quit_no",)))

    def _draw_curtain_overlay(self, surf, g):
        self.t2_zones, self.rows_at = [], []                 # the cards under it are the other player's
        surf.fill(DARK_BG)
        who = g.p[self.curtain]
        chief = self.cards.get(who.deckinfo["citadel"].get("chief"))
        if chief is not None:
            surf.blit(self._chief_portrait(chief, 130), (TW // 2 - 130, 190))
        self._txt(surf, "Pass the screen to %s" % who.name, (TW // 2, TH // 2 - 60), "xl", GOLD_TXT, center=True)
        r = pygame.Rect(TW // 2 - 260, TH // 2 + 20, 520, 68)
        _draw_gradient_button(surf, r, GOLD_BTN_TOP, GOLD_BTN_BOT, GOLD_BORDER, radius=10)
        self._txt(surf, "I am %s. Show me." % who.name, (r.centerx, r.y + 22), "m", DARK_INK, maxw=490, center=True)
        self.t2_zones.append((r, ("uncurtain",)))

    def _draw_end_overlay(self, surf, g):
        veil = pygame.Surface((TW, TH), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 175))
        surf.blit(veil, (0, 0))
        self.t2_zones, self.rows_at = [], []
        mr = pygame.Rect(TW // 2 - 560, 110, 1120, 830)
        pygame.draw.rect(surf, DARK_PANEL, mr, border_radius=14)
        pygame.draw.rect(surf, GOLD_BORDER, mr, 2, border_radius=14)
        win_pid, way = g.over.get("winner"), g.over.get("why", "").split(":")[0]
        if win_pid is None:
            title, desc = "Nobody wins", g.over.get("why", "").rstrip(".") + "."
        else:
            win, lose = g.p[win_pid], g.p[1 - win_pid]
            title = "You win" if win.human and not self.hot else C.many("%s wins" % win.name)
            desc = V.WINS.get(way, (way + ".",) * 2)[0 if win.human else 1].format(w=win.name, l=lose.name)
        self._txt(surf, title, (mr.x + 40, mr.y + 28), "xl", GOLD_TXT)
        self._txt(surf, C.shown(way[:1].upper() + way[1:]), (mr.x + 40, mr.y + 82), "l", CREAM)
        chief = self.cards.get(g.p[win_pid].deckinfo["citadel"].get("chief")) if win_pid is not None else None
        if chief is not None:
            surf.blit(self._chief_portrait(chief, 105), (mr.right - 250, mr.y + 26))
        yy = mr.y + 128
        for ln in self._wrap2(C.shown(desc), "s", 780)[:3]:
            self._txt(surf, ln, (mr.x + 40, yy), "s", CREAM)
            yy += 26
        if self.fresh:
            self._txt(surf, "New on the wall: " + ", ".join(self.fresh[:3]) + (" and %d more" % (len(self.fresh) - 3) if len(self.fresh) > 3 else ""), (mr.x + 40, yy + 4), "s", RAD_GREEN, maxw=800)
        yy = mr.y + 254
        cols = (40, 330, 430, 550, 700, 850, 960)
        for x, head in zip(cols, ("Round %d" % g.round_no(), "Life", "Rads", "Reckoning", "Survivors", "Hand", "Deck")):
            self._txt(surf, head, (mr.x + x, yy), "s", GOLD_TXT)
        for i, pl in enumerate(g.p):
            for x, v in zip(cols, (pl.name, max(0, pl.life), "%d of 10" % pl.rads, "%d of 15" % pl.reck, len(g.survivors(i)), len(pl.hand), len(pl.deck))):
                self._txt(surf, v, (mr.x + x, yy + 28 + 26 * i), "s", CREAM, maxw=280 if x == 40 else None)
        yy += 104
        self._txt(surf, "How it ended", (mr.x + 40, yy), "m", GOLD_TXT)
        yy += 34
        heads = [i for i, l in enumerate(g.log) if l.startswith("---")] or [0]
        at = heads[-1] if len(g.log) - heads[-1] > 3 or len(heads) < 2 else heads[-2]
        last = [w for l in g.log[at:] if l.strip("- ") for w in self._wrap2(l.strip("- ") if l.startswith("---") else l, "xs", mr.w - 80)]
        after = self._wrap2("%s: %s" % (K.VOICE, K.after(g)), "s", mr.w - 80) if self.tips is not None else []
        room = (mr.bottom - 96 - yy - 26 * len(after)) // 20
        for l in (["..."] + last[-(room - 1):] if len(last) > room else last):
            self._txt(surf, l, (mr.x + 40, yy), "xs", CREAM)
            yy += 20
        for i, l in enumerate(after):
            self._txt(surf, l, (mr.x + 40, mr.bottom - 92 - 26 * (len(after) - i)), "s", RAD_GREEN)
        btns = [("Go on with the story", ("story_on",)), ("Look at the table", ("look",))] if self.in_story else \
               [("Deal again, same decks", ("redeal",)), ("Look at the table", ("look",)), ("Back to the welcome", ("again",))]
        for i, (lab, a) in enumerate(btns):
            b = pygame.Rect(mr.x + 40 + i * 350, mr.bottom - 80, 330, 56)
            if i == 0:
                _draw_gradient_button(surf, b, GOLD_BTN_TOP, GOLD_BTN_BOT, GOLD_BORDER, radius=10)
            else:
                pygame.draw.rect(surf, DARK_BTN, b, border_radius=10)
                pygame.draw.rect(surf, DARK_BORDER, b, 1, border_radius=10)
            self._txt(surf, lab, (b.centerx, b.y + 18), "m", DARK_INK if i == 0 else CREAM, center=True)
            self.t2_zones.append((b, a))
            self.rows_at.append((a, None, 0, None, None))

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

    def _fresh_table(self):
        self._fx_life = {}
        self._fx_uids = set()
        self._fx_turn = None
        self._fx_over = False
        self.drag = None
        self.log_open = self.settings_open = self.vault_open = self.rival_cit_open = False
        self.fx.play_music("fight")

    def start(self, seed=None, tips=None):
        super().start(seed=seed, tips=tips)
        if self.stage == "table":
            self._fresh_table()

    def turn_page(self, i):
        super().turn_page(i)
        if self.stage == "table":                            # a chapter's game was dealt: its Life must not count down from the last one's
            self._fresh_table()

    def _handle_home_action(self, act):
        if not act:
            return
        kind = act.get("action")
        if kind == "play":
            you, two = act.get("deck_key") or "glass", bool(act.get("two"))
            rival = act.get("rival")
            if rival is None:
                rival = random.choice([k for k in self.home.deck_list("one") if k != you])
            self.hot, self.telling = two, False
            self.side = {"you": you in self.pairs, "rival": rival in self.pairs}
            self.pick.update(diff=act.get("difficulty") or "thick", dice=act.get("dice") or "game", you=you, rival=rival)
            self.start()
        elif kind == "resume" and self.waiting is not None:
            self.resume()
            if self.stage == "table":
                self._fresh_table()
        elif kind == "story_go" and self.told is not None:
            self.go_on_with_story()
            if self.stage == "table":
                self._fresh_table()
        elif kind == "story_begin":
            self.hot, self.telling = False, True
            self.pick.update(diff=act.get("difficulty") or "thick", dice=act.get("dice") or "game", you=act["deck_key"], rival=None)
            self.begin_story()
        elif kind == "first":
            self.first_game()
        elif kind == "builder":
            d = self.deck(act["deck_key"])
            fs = d.get("factions") or [d["faction"]]
            self.open_builder(d["faction"], next((f for f in fs if f != d["faction"]), None))
        elif kind == "help":
            self.help = not self.help
        elif kind == "classic":
            self.switch = True

    def click(self, action):
        if action[0] == "b_save":
            super().click(action)
            if self.b["note"].startswith("Saved."):    # you've just built it, so it's the one Play means now
                self.home._activate("select_deck", C.my_key(self.fac, self.b["deck"]))
            return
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
        if action[0] == "t2_more":
            self.t2_page += 1
            self.fx.play("ui_click")
            return
        if action[0] == "t2_classic":
            self.keep()
            self.switch = True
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
        if action[0] in ("opt", "sure", "back", "leave", "look", "again", "quit_yes", "uncurtain"):
            self.log_open = self.settings_open = self.vault_open = self.rival_cit_open = False
        super().click(action)
        if self.stage == "welcome":
            self.fx.play_music("title")

    def loop(self):
        while not self.switch:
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
                if self.stage == "welcome":
                    if self.help:                            # a page is open: any key or click closes it
                        if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                            self.help = False
                        continue
                    if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE and not self.home.show_diff_menu and self.home.ask is None:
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
                        elif ev.key == pygame.K_a:
                            self.click(("every",))
                        elif ev.key == pygame.K_m:
                            self.click(("t2_still",))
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
                        elif self.stage == "table" and self.sub is not None:
                            self.sub = None                  # an open list closes first; only then does Esc mean the game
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

    @staticmethod
    def _row(perms, x, w, y, cw, ch, gap):
        left = x + (w - len(perms) * cw - (len(perms) - 1) * gap) // 2
        return [(pm, left + i * (cw + gap), y, cw, ch) for i, pm in enumerate(perms)]

    def _places(self, perms, is_me):
        """[(who, x, y, width, height)]. Up to nine lie in one row. Above that those who fight stand in front, near the middle line, and Gear and
        Outposts lie behind them on low tiles; only a real crowd falls back on a plain grid. (Nineteen in one row ran off both edges.)"""
        n, x, w = len(perms), 460, 1010
        if n <= 9:
            gap = 22 if n <= 7 else 12
            cw = min(164, (w - gap * (n - 1)) // n)
            return self._row(perms, x, w, 490 if is_me else 258 if n <= 7 else 262, cw, max(138, int(cw * 0.96)), gap)
        front = [q for q in perms if q.kind not in ("Gear", "Outpost", "Banner")]
        back = [q for q in perms if q not in front]
        if front and back and len(front) <= 10 and len(back) <= 12:
            cw = min(132, (w - 10 * (len(front) - 1)) // len(front))
            low = min(118, (860 - 8 * (len(back) - 1)) // len(back))       # behind, clear of the Sites at the left
            return self._row(front, x, w, 490 if is_me else 308, cw, 138 if is_me else 130, 10) + \
                self._row(back, 570, 860, 640 if is_me else 238, low, 62, 8)
        perms = front + back if is_me else back + front
        rows = 2 if n <= 20 else 3
        per, tall = (n + rows - 1) // rows, 256 if is_me else 178
        cw = min(118, (w - 8 * (per - 1)) // per)
        ch = min(int(cw * 0.96), (tall - 8 * (rows - 1)) // rows)
        return [q for r in range(rows) for q in self._row(perms[r * per:(r + 1) * per], x, w, (480 if is_me else 262) + r * (ch + 8), cw, ch, 8)]

    def _reached(self, g, opts, by_card):
        """The answers some spot on the table already gives, read from the spots themselves and not from what was meant to be drawn."""
        got = {v for k, vs in by_card.items() if k[0] == "vault" for v in ((vs,) if isinstance(vs, int) else vs)}      # one click further, in the Stockpile's drawer
        for r, a in self.t2_zones:
            if a[0] == "opt":
                got.add(a[1])
            elif a[0] == "sub" and isinstance(a[1], list):
                got.update(a[1])
            elif a[0] == "sub" and isinstance(a[1], int):
                got.update(i for i, o in enumerate(opts) if o.get("tag") == "equip" and o.get("gear") == a[1])
        return got

    def _strip_rows(self, g, me, d, opts, by_card):
        """[(words, action, card)] for every answer that has no spot of its own."""
        rows, gear = [], []
        if self.sub is not None or d["kind"] not in ("main", "respond", "counter", "block", "mulligan"):
            return rows
        got = self._reached(g, opts, by_card)
        for i, o in sorted(enumerate(opts), key=lambda q: q[1].get("tag") not in ("own", "stand")):
            if i in got:
                continue
            tag, pm = o.get("tag"), g.perm(o["uid"]) if o.get("uid") is not None else None
            if tag == "equip":
                if o["gear"] not in gear:
                    gear.append(o["gear"])
                    q = g.perm(o["gear"])
                    on = g.perm(q.att) if q.att is not None else None
                    rows.append(("%s %s%s" % ("Move" if on else "Equip", V.short_name(q.card), " (on %s)" % V.short_name(on.card) if on else ""), ("sub", o["gear"]), q.card))
                continue
            lab = {"shard": "Break a Shard: Dig 1", "debtrad": "Take a Rad to clear 1 Debt"}.get(tag) or o["label"].replace("(1 Rads", "(1 Rad")
            rows.append((lab, ("opt", i), o.get("card") or (pm.card if pm else None)))
        return rows

    def _dearer(self, g, me, card):
        return 0 if card.get("vault") else sum(k for k, _ in g.cost_parts(me, card))

    def _prompt_rows(self, g, me, d, opts):
        """(header, [(words, action, card, perm, is default)]) of the list that lies open, or None when the table itself is the question."""
        kind, haul = d["kind"], _is_haul_prompt(d)
        # Main/attackers/at_icon/block/respond/mulligan play directly on the table unless a sub-menu is open
        if self.sub is None and not haul and kind in ("main", "attackers", "at_icon", "block", "respond", "mulligan"):
            return None
        rows, back = [], ("Back", ("sub", None), None, None, False)
        header = d["prompt"].replace("%s, your" % g.p[d["pid"]].name, "Your")
        where = lambda o: g.perm(o["uid"]) if o.get("uid") is not None else None
        if isinstance(self.sub, tuple) and self.sub[1] < len(opts):
            o = opts[self.sub[1]]
            bad = X.ends_you(g, d["pid"], o)
            who = o["card"]["name"].split(",")[0] if o.get("card") else "it"
            header = bad or "You hold nothing it would work on."
            rows = [("Keep %s" % who, ("sub", None), None, None, True),
                    ("Use %s and lose" % who if bad else "Use %s anyway" % who, ("sure", self.sub[1]), o.get("card"), None, False)]
        elif isinstance(self.sub, list):
            header = "Choose an action"
            seen = set()
            for i in self.sub:
                if i >= len(opts):
                    continue
                o = opts[i]
                if o.get("tag") == "equip":
                    if o["gear"] not in seen:
                        seen.add(o["gear"])
                        q = g.perm(o["gear"])
                        rows.append(("Equip %s" % q.name, ("sub", o["gear"]), q.card, q, False))
                    continue
                pm = where(o)
                rows.append((o["label"].replace("(1 Rads", "(1 Rad") + X.relic_words(g, d["pid"], o), ("opt", i), o.get("card") or (pm.card if pm else None), pm, False))
            rows.append(back)
        elif self.sub is not None:
            gear = g.perm(self.sub)
            header = "Equip %s onto:" % (gear.name if gear else "Gear")
            for i, o in enumerate(opts):
                if o.get("tag") == "equip" and o.get("gear") == self.sub and g.perm(o["uid"]):
                    pm = g.perm(o["uid"])
                    lab = _clean_target_label(g, o, me)
                    if "): " in o["label"]:                  # moving it would drop a hurt survivor
                        header += " " + o["label"].split("): ", 1)[1].rstrip("!.") + "."
                    badge = _merged_keyword_badge(g, gear.card if gear else None, pm)
                    if badge:
                        lab += "  [%s]" % badge
                    rows.append((lab, ("opt", i), pm.card, pm, False))
            rows.append(back)
        elif haul:
            # Gamerz Fix 1: One compact Haul box with "Keep Gear as is" lit default
            header = "Haul - Move Gear?"
            for i, o in enumerate(opts):
                low = o["label"].lower()
                if "leave" in low or "keep" in low:
                    rows.insert(0, ("Keep Gear as is", ("opt", i), None, None, True))
                else:
                    rows.append(("Move Gear: " + o["label"], ("opt", i), o.get("card"), where(o), False))
        else:
            for i, o in enumerate(opts):
                pm = where(o)
                lab = _clean_target_label(g, o, me)
                if kind == "search" and o.get("card"):
                    lab += X.in_the_deck(o["card"], self.cost_words(o["card"]))
                elif o.get("tag") == "x" and kind == "x":
                    lab += ": " + X.x_words(g, d["pid"], o["value"])
                rows.append((lab, ("opt", i), o.get("card") or (pm.card if pm else None), pm, bool(d["multi"]) and i in self.multi))
        return header, rows

    def _callout_lines(self, g, me, d, opts):
        """(who speaks, [(line, bad)], has it the tips button)."""
        coach = self.coach_line()
        if coach:
            for old, new in SAID_HERE:                       # the tips were written for the old table's list of lines
                coach = coach.replace(old, new)
            out = [(l, False) for l in self._wrap2(coach, "s", 376)]
            if d and opts and d["pid"] == me and self.multi and d["kind"] in ("attackers", "at_icon"):      # the sum, once somebody is picked
                notes = (X.attack_notes if d["kind"] == "attackers" else X.icon_notes)(g, me, [opts[i]["value"] for i in sorted(self.multi)])
                out = [(l, False) for n in notes for l in self._wrap2(n, "s", 376)] or out
            return K.VOICE, out, True
        out = []
        put = lambda words, bad=False: out.extend((l, bad) for l in self._wrap2(words, "s", 376))
        if self.tip and self.tip[0] == len(g.log) and d is self.tip[1]:      # why the card just clicked does nothing
            put(self.tip[2])
        if d and opts and d["pid"] == me:
            if d["kind"] == "attackers":
                notes = X.attack_notes(g, me, [opts[i]["value"] for i in sorted(self.multi)])
            elif d["kind"] == "at_icon":
                notes = X.icon_notes(g, me, [opts[i]["value"] for i in sorted(self.multi)])
            else:
                notes = self.fight_lines(d)
            for n in notes:
                put(n)
            gone = K.stopped(g, me) if d["kind"] == "main" else None
            if gone:
                put("They stopped %s: it did nothing, and it's spent." % gone, True)
            for l, bad in X.clock_notes(g, me):
                if d["kind"] != "main" and l.startswith("One more hit") and any("that ends it" in n for n in notes):
                    continue                                 # the line above says this very fight does it
                if d["kind"] == "main" or not l.startswith("To stop it"):
                    put(l, bad)
        elif self.acting:
            for l in self.step[-6:]:
                put(l.strip("- "))
            out = out[-9:]
        return None, out, False

    def _draw_side_notes(self, surf, g, me, foe):
        """What a card has left standing over a side: resources that wait, the weather, a top card that lies open."""
        for q, y in ((foe, 172), (me, 896)):
            x = 1100 if q == me else 1100
            got = X.side_notes(g, me, q)
            for l, c in got[:3]:
                w, h = self._txt(surf, l, (x, y), "xs", GOLD_TXT, maxw=460)
                if c is not None:
                    self.t2_zones.append((pygame.Rect(x, y, w, h), ("hover", c, None, None)))
                y += 18 if q == foe else -18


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
    return "switch" if app.switch else 0


if __name__ == "__main__":
    sys.exit(main())
