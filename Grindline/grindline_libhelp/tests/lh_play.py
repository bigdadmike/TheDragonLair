"""Headless play-test of the Card Library and Help inside the real grindline3d.py (stand-in Ursina).

Run by tests/test_libhelp_screens.py. Installs the screens the way WIRING.md tells the build to, then:
  1. at the title screen: opens the Library with C, searches, filters, flips a card; opens Help with F1, searches,
     uses the A to Z index, follows a Related link and a Card Library link, closes both with Esc
  2. plays the game into week 2 with h_play's normal driver
  3. in the week: opens both again, checks the game ignored typed letters while they were up, renders each step
Writes CHECKS_LIBHELP {json} on stdout and renders into RENDER_DIR.
"""
import json
import os
import sys
import traceback

import ursina
import h_play
import ui_render

RDIR = os.environ.get("RENDER_DIR")
C = {}
SEQ = [0]


def R(name):
    if RDIR:
        SEQ[0] += 1
        os.makedirs(RDIR, exist_ok=True)
        ui_render.render(os.path.join(RDIR, f"lh_{SEQ[0]:02d}_{name}.png"))


def keys(S, s):
    for ch in s:
        S._ST["driver"].input("space" if ch == " " else ch)


def texts(root):
    out = []
    for e in ursina.ALL:
        p = e
        on = True
        while p is not None and p is not root:
            if not getattr(p, "enabled", True):
                on = False
                break
            p = getattr(p, "parent", None)
        if p is root and on and getattr(p, "enabled", True) and type(e).__name__ == "Text" and str(e.text).strip():
            out.append(str(e.text))
    return out


def library_pass(S, g, where):
    drv = S._ST["driver"]
    drv.input("c")
    lib = S._ST["lib"]
    C[f"{where}_lib_opens_on_c"] = S.is_open() and lib.f.root.enabled
    C[f"{where}_lib_total"] = len(lib.cat.entries)
    R(f"{where}_library_all")
    keys(S, "bike")
    C[f"{where}_search_bike"] = [e["name"] for e in lib.results[:5]]
    R(f"{where}_library_search_bike")
    for _ in range(4):
        drv.input("backspace")
    # Cards tab, then a deck group
    tab = next(b for b, k in lib.tabs if k == "Card")
    tab.btn.on_click()
    C[f"{where}_cards_tab"] = len(lib.results)
    gl = lib._group_list()
    gi = next(i for i, (gid, _, _) in enumerate(gl) if gid == "Payday Pack")
    lib.gbtns[gi - lib.gtop].btn.on_click()
    C[f"{where}_payday_group"] = len(lib.results)
    lib.rows[2]["bg"].on_click()
    e = lib.results[lib.sel]
    C[f"{where}_picked"] = e["name"]
    C[f"{where}_front_is_art"] = S.front_tex(e)[1]
    C[f"{where}_detail_text"] = lib.d_body.text[:160]
    R(f"{where}_library_payday_card")
    # a card with Prism's art
    keys(S, "double back")
    if lib.results:
        C[f"{where}_double_back_art"] = S.front_tex(lib.results[0])[1]
    R(f"{where}_library_art_card")
    lib.card_front.on_click()
    C[f"{where}_zoom_open"] = lib.zroot.enabled
    R(f"{where}_library_zoom_front")
    drv.input("escape")
    C[f"{where}_zoom_closed_lib_still_open"] = (not lib.zroot.enabled) and lib.f.root.enabled
    for _ in range(len("double back")):
        drv.input("backspace")
    # Items, a herald counter, its rules link
    next(b for b, k in lib.tabs if k == "Item").btn.on_click()
    keys(S, "umbrella")
    R(f"{where}_library_item_umbrella")
    C[f"{where}_umbrella"] = [x["name"] for x in lib.results[:3]]
    C[f"{where}_help_link_label"] = lib.help_link.label.text if lib.help_link.btn.enabled else ""
    # step through with arrows, Tab to the next kind
    for k in ("down arrow", "down arrow", "up arrow", "tab"):
        drv.input(k)
    C[f"{where}_tab_key_kind"] = lib.kind
    # the game must not see letters typed into the search
    LS = g["LATEST_STATE"]
    before = (LS.get("waiting_modal"), g["modal_root"].enabled if g.get("modal_root") is not None else None)
    g["input"]("b")
    g["input"]("p")
    after = (LS.get("waiting_modal"), g["modal_root"].enabled if g.get("modal_root") is not None else None)
    C[f"{where}_game_ignored_keys"] = before == after
    drv.input("escape")
    C[f"{where}_lib_closed_on_esc"] = not S.is_open()


def help_pass(S, g, where):
    drv = S._ST["driver"]
    S._ST["opened_at"] = 0
    drv.input("f1")
    hs = S._ST["help"]
    C[f"{where}_help_opens_on_f1"] = S.is_open() and hs.f.root.enabled
    R(f"{where}_help_topics")
    keys(S, "rent")
    C[f"{where}_help_search_rent"] = [it[0] for it in hs.items[:5]]
    R(f"{where}_help_search_rent")
    for _ in range(4):
        drv.input("backspace")
    hs.tab_az.btn.on_click()
    C[f"{where}_az_rows"] = len(hs.items)
    R(f"{where}_help_a_to_z")
    hs.tab_topics.btn.on_click()
    hs.jump("travellers")
    C[f"{where}_travellers_badge"] = hs.badge_t.text
    R(f"{where}_help_travellers")
    hs.jump("lottery")
    C[f"{where}_lottery_badge"] = hs.badge_t.text
    R(f"{where}_help_lottery_soon")
    hs.jump("property")
    R(f"{where}_help_property")
    rel = hs.rel[0]
    rel.btn.on_click()
    C[f"{where}_related_jump"] = hs.topic
    hs.jump("burnout")
    cl = hs.cardl[0]
    C[f"{where}_card_link_label"] = cl.label.text
    cl.btn.on_click()
    lib = S._ST["lib"]
    C[f"{where}_card_link_opens_library"] = S._ST["open"][-1] == "library" and lib.f.root.enabled
    C[f"{where}_card_link_group"] = lib.group
    R(f"{where}_help_to_library_clutter")
    drv.input("escape")
    C[f"{where}_esc_returns_to_help"] = S._ST["open"] == ["help"] and hs.f.root.enabled
    drv.input("escape")
    C[f"{where}_help_closed"] = not S.is_open()
    # the game's own Help entry points now open the new Help
    g["open_help_modal"]()
    C[f"{where}_game_help_button_opens_new_help"] = S._ST["open"] == ["help"]
    drv.input("escape")


def run(mod):
    g = mod.__dict__
    try:
        sys.path.insert(0, g["HERE"])
        import grindline_libhelp.screens as S
        S.install(g)
        C["installed"] = "open_card_library" in g
        R("title_before")
        library_pass(S, g, "title")
        help_pass(S, g, "title")
    except Exception:
        traceback.print_exc()
        C["error_title"] = traceback.format_exc()[-600:]
    orig_finish = h_play.finish

    def finish(g2, checks, error=False):
        try:
            import grindline_libhelp.screens as S
            C["play_week"] = g2["LATEST_STATE"].get("week")
            library_pass(S, g2, "week")
            help_pass(S, g2, "week")
        except Exception:
            traceback.print_exc()
            C["error_week"] = traceback.format_exc()[-600:]
        C["play_error"] = error
        print("CHECKS_LIBHELP " + json.dumps(C, default=str))
        sys.stdout.flush()
        return orig_finish(g2, checks, error)
    h_play.finish = finish
    h_play.run(mod)
