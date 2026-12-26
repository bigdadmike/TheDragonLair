#!/usr/bin/env python3
"""GRINDLINE 0.7.15 / 0.7.13.3 Universal Card Art Resolver (20+ Prism Folders), Unified Banner-Title Ribbon,
10-Chapter Help [F1], Shakespeare Fixes & Multi-Expansion HUD [V] (P1_GEM-292 + P1_GEM-293 + P2_GEM-281 + P1_GEM-318).
"""
from __future__ import annotations

import json
import os
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))

ART_RESOLVER_PRIORITY = (
    os.path.join("art", "cards_banner_v3"),
    os.path.join("art", "cards_base_v2"),
    os.path.join("art", "holiday"),
    os.path.join("art", "ui_0715"),
    os.path.join("art", "ui_0714"),
    os.path.join("art", "exp_council"),
    os.path.join("art", "exp_seasons"),
    os.path.join("art", "exp_coop"),
    os.path.join("art", "exp_rail"),
    os.path.join("art", "074"),
    os.path.join("art", "ui_076"),
    os.path.join("art", "ui_077"),
    os.path.join("art", "board_kawaii", "property"),
    os.path.join("art", "property"),
    os.path.join("art", "standees"),
    os.path.join("art", "ui_0710"),
    os.path.join("art", "exp_nightmarket"),
    os.path.join("art", "homes"),
    os.path.join("art", "herald"),
    os.path.join("art", "char_creation"),
    os.path.join("art", "board_kawaii", "squares"),
    os.path.join("art", "cards_kawaii"),
    os.path.join("art", "cards"),
)

KEEPSAKE_STEM_ALIASES = {
    "ks_tune_up_kit": ("proj_tuneup_kit", "proj_tune_up_kit", "proj_corner_truck"),
    "proj_tuneup_kit": ("ks_tune_up_kit", "proj_corner_truck"),
    "ks_fresh_basket": ("proj_fresh_basket", "proj_backyard_greenhouse"),
    "proj_fresh_basket": ("ks_fresh_basket", "proj_backyard_greenhouse"),
    "ks_press_clippings": ("proj_press_clippings", "proj_neighborhood_zine"),
    "proj_press_clippings": ("ks_press_clippings", "proj_neighborhood_zine"),
    "ks_festival_pass": ("proj_festival_pass", "proj_harbor_lanterns"),
    "proj_festival_pass": ("ks_festival_pass", "proj_harbor_lanterns"),
    "care": ("policy_care", "ins_care"),
    "shield": ("policy_shield", "ins_shield"),
    "continuity": ("policy_continuity", "ins_continuity"),
    "xtwn": ("ticker_xtwn", "stk_xtwn"),
    "beco": ("ticker_beco", "stk_beco"),
    "mdlp": ("ticker_mdlp", "stk_mdlp"),
    "clbx": ("ticker_clbx", "stk_clbx"),
    "crsc": ("ticker_crsc", "stk_crsc"),
}

EXPANSION_HOTKEYS = {
    "nightmarket": ("L", "Night Market [L]"),
    "council": ("C", "Council [C]"),
    "seasons": ("F", "Festival [F]"),
    "coop": ("O", "Co-Op [O]"),
    "rail": ("T", "Express [T]"),
}

DEFAULT_SYNERGIES = {
    "council_plus_coop": {"partner_rank_civic_pull_add": 1, "max_per_act": 1},
    "council_plus_seasons": {"chair_festival_cash_fee_override": 0, "hours_unchanged": True},
    "nightmarket_plus_coop": {"harborline_partner_nm02_refund": 5, "max_per_week": 1},
    "seasons_plus_rail": {"summer_bayview_extra_cash": 10, "winter_oak_hollow_extra_burnout_clear": 1, "max_per_week": 1},
    "living0714_plus_rail": {"year_commute_remote_rail_entry_hours": 0, "endless_year_min": 2},
}

_HELP_CACHE = {"doc": None}


def load_help_and_library_doc(base_dir=None):
    if _HELP_CACHE["doc"] is not None and base_dir is None:
        return _HELP_CACHE["doc"]
    root = base_dir or HERE
    p = os.path.join(root, "grindline_help_and_library_text_QUILL_v1.json")
    doc = {}
    if os.path.isfile(p):
        try:
            with open(p, "r", encoding="utf-8") as fh:
                doc = json.load(fh) or {}
        except Exception:
            doc = {}
    if base_dir is None:
        _HELP_CACHE["doc"] = doc
    return doc


def help_topics(base_dir=None):
    doc = load_help_and_library_doc(base_dir)
    return _only_what_this_build_has(list(doc.get("help_topics") or []))


def _only_what_this_build_has(topics):
    """Leave out help for rules no season runs yet: Living Crosstown, and expansions that aren't on the list."""
    on = {"nightmarket"}
    try:
        import grindline_expansions as gx
        on |= {str(e.get("id")) for e in gx.available()}
    except Exception:
        pass
    by_no = {"The Night M": "nightmarket", "Expansion 2": "council", "Expansion 3": "seasons", "Expansion 4": "coop", "Expansion 5": "rail"}
    out = []
    for t in topics:
        if t.get("id") == "living_crosstown_and_projects":
            continue
        if t.get("id") == "expansions_guide" and "council" not in on:
            t = dict(t, summary="You can add the Night Market when you start a new game.",
                     bullets=[b for b in (t.get("bullets") or []) if by_no.get(str(b)[:11], "nightmarket") in on])
        out.append(t)
    return out


def search_help_topics(query="", base_dir=None):
    topics = help_topics(base_dir)
    q = str(query or "").strip().lower()
    if not q:
        return topics
    matched = []
    for t in topics:
        hay = " ".join(
            [str(t.get("title", "")), str(t.get("tab_label", "")), str(t.get("summary", ""))]
            + [str(b) for b in (t.get("bullets") or [])]
        ).lower()
        if q in hay:
            matched.append(t)
    return matched


def library_groups(base_dir=None):
    doc = load_help_and_library_doc(base_dir)
    upd = doc.get("card_library_updates") or {}
    return list(upd.get("new_library_groups") or [])


def resolve_library_art(item_id, base_dir=None):
    """Return (abs_path, is_native_banner_v3) across all 20+ Prism art folders with keepsake/role/074 aliases."""
    root = base_dir or HERE
    raw = str(item_id or "").strip()
    if not raw:
        return None, False
    stem = os.path.splitext(os.path.basename(raw))[0]
    stems = [stem, stem.lower()]
    for alt in KEEPSAKE_STEM_ALIASES.get(stem.lower(), ()):
        if alt not in stems:
            stems.append(alt)
    if stem.startswith("hlth_r"):
        stems.append("med_r" + stem[6:])
    elif stem.startswith("med_r"):
        stems.append("hlth_r" + stem[5:])
    for prefix in ("gear_", "policy_", "ins_", "ticker_", "stk_", "standee_", "standee_prop_", "icon_", "store_"):
        if not stem.lower().startswith(prefix):
            stems.append(prefix + stem.lower())

    doc = load_help_and_library_doc(root)
    prio = list(((doc.get("card_library_updates") or {}).get("art_resolver_priority")) or [])
    folders = []
    for rel in [p.replace(os.sep, "/") for p in ART_RESOLVER_PRIORITY] + prio:
        norm = os.path.normpath(rel)
        if norm not in folders:
            folders.append(norm)

    banner_norm = os.path.normpath(os.path.join("art", "cards_banner_v3"))
    for folder in folders:
        full_dir = os.path.join(root, folder)
        if not os.path.isdir(full_dir):
            continue
        is_banner = (folder == banner_norm)
        for st in stems:
            cand = os.path.join(full_dir, st + ".png")
            if os.path.isfile(cand):
                return cand, is_banner
    return None, False


def ensure_banner_card_pil(pil_im, title_text="", is_native_banner=False):
    from PIL import ImageDraw

    im = pil_im.convert("RGBA")
    if is_native_banner or not str(title_text or "").strip():
        return im
    w, h = im.size
    out = im.copy()
    d = ImageDraw.Draw(out)
    pad_x = max(8, int(w * 0.06))
    top_y = max(6, int(h * 0.035))
    ban_h = max(24, int(h * 0.16))
    bot_y = min(h - 6, top_y + ban_h)
    rad = max(6, ban_h // 3)

    d.rounded_rectangle((pad_x + 2, top_y + 3, w - pad_x + 2, bot_y + 3), radius=rad, fill=(38, 26, 18, 96))
    d.rounded_rectangle((pad_x, top_y, w - pad_x, bot_y), radius=rad, fill=(250, 242, 220, 246), outline=(201, 162, 77, 255), width=max(2, w // 95))
    lbl = str(title_text).strip().replace("!", "")[:26]
    d.text((w // 2, (top_y + bot_y) // 2), lbl, fill=(52, 34, 22, 255), anchor="mm")
    return out


def apply_shakespeare_fixes(target_dir):
    fx_path = os.path.join(target_dir, "grindline_shakespeare_screen_fixes_QUILL_v1.json")
    if not os.path.isfile(fx_path):
        fx_path = os.path.join(HERE, "grindline_shakespeare_screen_fixes_QUILL_v1.json")
    if not os.path.isfile(fx_path):
        return {"cutins": 0, "nightmarket": 0}
    try:
        with open(fx_path, "r", encoding="utf-8") as fh:
            fx = json.load(fh) or {}
    except Exception:
        return {"cutins": 0, "nightmarket": 0}

    applied = {"cutins": 0, "nightmarket": 0}
    c_path = os.path.join(target_dir, "grindline_cutins.json")
    if os.path.isfile(c_path):
        try:
            with open(c_path, "r", encoding="utf-8") as fh:
                raw = fh.read()
            g22 = fx.get("gem22_cutins") or {}
            dv = g22.get("devon_cho_steal_replace") or {}
            nt = g22.get("i_not_today_replace") or {}
            new_raw = raw
            if dv.get("old") and dv.get("new_in_steal") and dv["old"] in new_raw:
                new_raw = new_raw.replace(dv["old"], dv["new_in_steal"], 1)
                applied["cutins"] += 1
            if nt.get("old_phrase") and nt.get("new_phrase") and nt["old_phrase"] in new_raw:
                new_raw = new_raw.replace(nt["old_phrase"], nt["new_phrase"])
                applied["cutins"] += 1
            if new_raw != raw:
                with open(c_path, "w", encoding="utf-8") as fh:
                    fh.write(new_raw)
        except Exception:
            pass

    nm_path = os.path.join(target_dir, "exp_nightmarket.json")
    if os.path.isfile(nm_path):
        try:
            with open(nm_path, "r", encoding="utf-8") as fh:
                nmdoc = json.load(fh)
            roz_map = ((fx.get("gem23_nightmarket") or {}).get("roz_lines_restored")) or {}
            changed = False
            for sp in (nmdoc.get("spaces") or []):
                sid = sp.get("id") or sp.get("code") or ""
                for rk, rline in roz_map.items():
                    if sid == rk or rk in str(sid):
                        if sp.get("roz_ticker") != rline:
                            sp["roz_ticker"] = rline
                            changed = True
                            applied["nightmarket"] += 1
            if changed:
                with open(nm_path, "w", encoding="utf-8") as fh:
                    json.dump(nmdoc, fh, indent=2)
        except Exception:
            pass
    return applied


def adaptive_expansion_hud(active_exps, alert_flags=None):
    exps = [str(e).strip().lower() for e in (active_exps or ()) if str(e).strip().lower() in EXPANSION_HOTKEYS]
    alerts = dict(alert_flags or {})
    hotkeys = {EXPANSION_HOTKEYS[e][0].lower(): e for e in exps}
    drawer_items = [
        {
            "expansion_id": e,
            "hotkey": EXPANSION_HOTKEYS[e][0],
            "label": EXPANSION_HOTKEYS[e][1],
            "alert": bool(alerts.get(e)),
        }
        for e in exps
    ]
    any_alert = any(it["alert"] for it in drawer_items)
    if len(exps) <= 2:
        return {
            "mode": "individual_pills",
            "collapsed": False,
            "buttons": drawer_items,
            "drawer_button": None,
            "always_live_hotkeys": hotkeys,
        }
    return {
        "mode": "drawer_v",
        "collapsed": True,
        "buttons": [],
        "drawer_button": {
            "key": "v",
            "label": f"Expansions [V] ({len(exps)})",
            "style": "lilac",
            "alert_pip": any_alert,
            "items": drawer_items,
        },
        "always_live_hotkeys": hotkeys,
    }


def crosstown_pulse_pill(state=None, tick_index=0):
    st = dict(state or {})
    segments = []
    details = []
    if st.get("season"):
        s = str(st["season"])[:14]
        segments.append(f"Season: {s}")
        details.append(f"Active Season: {st['season']}")
    if st.get("ordinance"):
        o = str(st["ordinance"])[:18]
        segments.append(f"Law: {o}")
        details.append(f"Council Ordinance: {st['ordinance']}")
    if st.get("annual_theme"):
        t = str(st["annual_theme"])[:18]
        segments.append(f"Theme: {t}")
        details.append(f"Annual Theme: {st['annual_theme']}")
    if st.get("coop_pip"):
        c = str(st["coop_pip"])[:18]
        segments.append(f"Co-Op: {c}")
        details.append(f"Co-Op Stock: {st['coop_pip']}")
    if not segments:
        return {"pill_text": "Crosstown Pulse: Calm", "tooltip": "Base Crosstown rules active."}
    pill = segments[int(tick_index) % len(segments)]
    if len(pill) > 34:
        pill = pill[:34].rstrip()
    return {
        "pill_text": pill,
        "tooltip": " | ".join(details)[:140],
        "count": len(segments),
    }


def eval_cross_synergies(active_exps, legacy=False, context=None):
    if legacy:
        return {}
    active = {str(e).strip().lower() for e in (active_exps or ())}
    ctx = dict(context or {})
    out = {}
    if "council" in active and "coop" in active and ctx.get("achieved_partner_rank") and not ctx.get("partner_civic_used_act"):
        out["partner_rank_civic_pull_add"] = DEFAULT_SYNERGIES["council_plus_coop"]["partner_rank_civic_pull_add"]
    if "council" in active and "seasons" in active and ctx.get("is_council_chair"):
        out["festival_cash_fee_override"] = DEFAULT_SYNERGIES["council_plus_seasons"]["chair_festival_cash_fee_override"]
    if "nightmarket" in active and "coop" in active and ctx.get("harborline_partner") and not ctx.get("nm02_refund_used_wk"):
        out["nm02_cash_refund"] = DEFAULT_SYNERGIES["nightmarket_plus_coop"]["harborline_partner_nm02_refund"]
    if "seasons" in active and "rail" in active and not ctx.get("season_rail_bonus_used_wk"):
        season_id = str(ctx.get("season_id") or "").lower()
        stop_id = str(ctx.get("suburb_stop_id") or "").lower()
        if "summer" in season_id and stop_id == "sub_bayview_docks":
            out["extra_cash"] = DEFAULT_SYNERGIES["seasons_plus_rail"]["summer_bayview_extra_cash"]
        elif "winter" in season_id and stop_id == "sub_oak_hollow":
            out["extra_burnout_clear"] = DEFAULT_SYNERGIES["seasons_plus_rail"]["winter_oak_hollow_extra_burnout_clear"]
    if "rail" in active and str(ctx.get("annual_theme_id") or "") == "year_commute" and int(ctx.get("endless_year", 1)) >= 2:
        out["remote_rail_entry_hours"] = DEFAULT_SYNERGIES["living0714_plus_rail"]["year_commute_remote_rail_entry_hours"]
    return out


def build_help_menu(topic_idx=0, query="", base_dir=None):
    doc = load_help_and_library_doc(base_dir)
    topics = search_help_topics(query, base_dir) or help_topics(base_dir)
    if not topics:
        return {
            "id": "help_f1_0713",
            "title": "Crosstown Help & Rules",
            "subtitle": "Press K for Market, J for Career, P for Properties, F5 to Save.",
            "input_mode": "buttons",
            "options": [{"key": "", "label": "Close (Esc)", "button_label": "Close (Esc)", "disabled": False, "category": "leave"}],
        }
    idx = max(0, min(int(topic_idx), len(topics) - 1))
    cur = topics[idx]
    body_lines = [cur.get("summary", "")] + [f"- {b}" for b in (cur.get("bullets") or [])]
    opts = []
    for i, t in enumerate(topics):
        opts.append({
            "key": f"tab_{i}",
            "topic_id": t.get("id", ""),
            "label": t.get("tab_label") or t.get("title", f"Topic {i+1}"),
            "button_label": t.get("tab_label") or t.get("title", f"Topic {i+1}"),
            "active": (i == idx),
            "disabled": False,
        })
    opts.append({"key": "", "label": "Close (Esc)", "button_label": "Close (Esc)", "disabled": False, "category": "leave"})
    return {
        "id": "help_f1_0713",
        "title": (doc.get("help_ui") or {}).get("modal_crest_title", "Crosstown Help & Rules"),
        "topic_id": cur.get("id", ""),
        "topic_title": cur.get("title", ""),
        "subtitle": "\n".join([ln for ln in body_lines if ln]),
        "input_mode": "buttons",
        "options": opts,
    }


def open_help_modal_3d(g, topic_id=None, topic_idx=0):
    try:
        from ursina import Button, Func, color
    except Exception:
        return False
    topics = help_topics()
    if not topics:
        return False
    if topic_id:
        for i, t in enumerate(topics):
            if t.get("id") == topic_id:
                topic_idx = i
                break
    idx = max(0, min(int(topic_idx), len(topics) - 1))
    cur = topics[idx]

    g["clear_modal_ui"]()
    ls = g["LATEST_STATE"]
    ls["waiting_modal"] = True
    g["modal_title"].text = ""
    g["modal_body"].text = ""

    W, H = 1.54, 0.86
    tex_map = g.get("UI_CHROME_V4") or g.get("UI_KIT_TEX") or {}
    g["_add_modal_box"](W, H, 0.0, 0.0, z=0.018, fill=color.white, tex=tex_map.get("panel_large"))
    g["_add_modal_txt"]("Crosstown Help & Rules", 0.0, H * 0.398, scale=0.72, origin=(0, 0),
                       col=color.rgb32(52, 34, 22), bold=True, colorize=False)
    close_fn = g.get("add_modal_close_x")
    if callable(close_fn):
        close_fn(W=W, H=H, token="")

    tab_act = tex_map.get("tab_active")
    tab_inact = tex_map.get("tab_inactive")
    for i, t in enumerate(topics[:10]):
        row = i // 5
        col = i % 5
        tx = -0.52 + col * 0.26
        ty = 0.295 - row * 0.054
        is_cur = (i == idx)
        tb = Button(
            text=str(t.get("tab_label", ""))[:14],
            parent=g["modal_root"],
            model="quad",
            texture=tab_act if is_cur else tab_inact,
            color=color.white if (tab_act or tab_inact) else (color.rgb32(250, 236, 196) if is_cur else color.rgb32(228, 220, 202)),
            scale=(0.24, 0.044),
            position=(tx, ty, -0.006),
        )
        tb.text_color = color.rgb32(48, 32, 20)
        tb.on_click = Func(open_help_modal_3d, g, None, i)
        g["modal_btns"].append(tb)

    g["_add_modal_txt"](cur.get("title", ""), 0.0, 0.168, scale=0.66, origin=(0, 0),
                       col=color.rgb32(52, 34, 22), bold=True, colorize=False)
    g["_add_modal_txt"](cur.get("summary", "")[:92], 0.0, 0.120, scale=0.50, origin=(0, 0), col=g["INK_DARK"])

    y = 0.072
    for b in (cur.get("bullets") or [])[:5]:
        wrapped = "\n".join(textwrap.wrap(f"* {b}", width=86))
        g["_add_modal_txt"](wrapped, -W * 0.41, y, scale=0.45, origin=(-0.5, 0.5), col=g["INK_DARK"])
        y -= 0.034 * max(1, wrapped.count("\n") + 1) + 0.011

    g["_add_modal_btn"]("Close (Esc)", "", 0.50, -H * 0.375, 0.22, 0.046)
    ls["modal_tokens"] = [""]
    ls["modal_meta"] = {"id": "help_f1_0713", "tok_map": {"": ""}, "enter_val": "", "input_mode": "buttons"}
    g["modal_root"].enabled = True
    return True


def install(g):
    if not isinstance(g, dict):
        return False
    g["LIBHELP_0713"] = {
        "resolve_art": resolve_library_art,
        "ensure_banner": ensure_banner_card_pil,
        "help_topics": help_topics,
        "library_groups": library_groups,
        "open_help": lambda topic_id=None, idx=0: open_help_modal_3d(g, topic_id=topic_id, topic_idx=idx),
        "adaptive_expansion_hud": adaptive_expansion_hud,
        "crosstown_pulse_pill": crosstown_pulse_pill,
        "eval_cross_synergies": eval_cross_synergies,
    }
    if g.get("LIBHELP") is None and (callable(g.get("open_help_modal")) or "open_help_modal" in g):
        orig_help = g.get("open_help_modal")
        def _wrapped_help(*a, **kw):
            if open_help_modal_3d(g):
                return
            if callable(orig_help):
                return orig_help(*a, **kw)
        g["open_help_modal"] = _wrapped_help
    return True
