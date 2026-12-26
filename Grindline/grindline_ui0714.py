"""GRINDLINE 0.7.14 3D: music, the Sound & Music panel, and the Holiday Event (GEM-235, GEM-236).

- Music: grindline_music0714.MusicPlayer through Panda3D's music manager. The title theme on the title screen,
  a shuffled playlist of board tracks in a season, a 1 s crossfade between tracks, and a duck under the
  Herald and cut-ins.
- The speaker icon on the top bar now opens "Sound & Music": Music and Effects sliders with their own on/off,
  Now playing, Skip, Shuffle, and the Holiday Event switch. Y opens it too. The Sound button mutes everything (0.8.0: U opens You, as in the text game).
- Title screen: two small buttons in the corner, "Sound & Music" and "Holiday Event: On/Off".
- Holiday Event: Prism's holiday standees (art/holiday, or drawn stand-ins until they land) placed from
  holiday_layout.json, the Christmas tree at the town Clock. The switch shows or hides the whole group and
  takes the carols out of the playlist. On by itself from Dec 1 to Jan 6.

Everything here is optional: no music files or no sound card means silence, and nothing here can stop a
season. Installed last by grindline3d.py with its globals().
"""
import json
import os
import sys

from ursina import Button, Entity, Text, Texture, color, mouse, time

import grindline_music0714 as GM

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"player": None, "panel": None, "title_btns": None, "holiday": {"built": False, "ents": [], "shown": None},
       "drag": None, "checks": {}, "frame": 0, "title_ctx": True}
TITLE_IDS = ("title_screen", "field_guide", "title_mode", "title_expansions")


def _g(k, d=None):
    return _G.get(k, d)


def _sfx(cue="ui_click"):
    try:
        _g("play_sfx")(cue)
    except Exception:
        pass


# --------------------------------------------------------------------------------------------------
# music
# --------------------------------------------------------------------------------------------------
def _sound_loader():
    """A function that loads an .ogg as a Panda3D music sound, or None when there is no sound device."""
    if not _audio_allowed():
        return None
    try:
        from ursina import application
        base = getattr(application, "base", None)
        mgrs = getattr(base, "musicManager", None) if base is not None else None
        if base is None or mgrs is None:
            return None
        from panda3d.core import Filename

        def _load(path):
            return base.loader.loadMusic(Filename.fromOsSpecific(os.path.abspath(path)))
        return _load
    except Exception:
        return None


def _audio_allowed():
    if _g("BOT_WEEKS") is not None or _g("ANY_SHOT") or _g("CLI_NO_AUDIO"):
        return False
    au = _g("AUDIO")
    return au is None or bool(getattr(au, "enabled", True))


def player():
    return _ST["player"]


def _context():
    ls = _g("LATEST_STATE", {}) or {}
    meta = ls.get("modal_meta") or {}
    mid = str(meta.get("id") or "")
    mr = _g("modal_root")
    open_modal = bool(getattr(mr, "enabled", False)) if mr is not None else False
    if open_modal and (mid in TITLE_IDS or mid.startswith(("welcome_", "cc_", "title_"))):
        _ST["title_ctx"] = True
    elif ls.get("players"):
        _ST["title_ctx"] = False
    return "title" if _ST["title_ctx"] else "board"


def _act():
    gp = _g("gp")
    try:
        dk = getattr(gp, "DECK", None)
        if dk is not None and getattr(dk, "week", None):
            return int(dk.act(dk.week))
    except Exception:
        pass
    return 1


def _ducking():
    for nm in ("herald_paper_root", "cutin_root"):
        e = _g(nm)
        if e is not None and getattr(e, "enabled", False):
            return True
    return False


def _step_music(dt):
    mp = _ST["player"]
    if mp is None:
        return
    ctx = _context()
    mp.set_context(ctx, act=_act(), expansions=_g("EXPANSIONS_CHOICE") or [])
    mp.set_duck(_ducking())
    mp.update(dt)


# --------------------------------------------------------------------------------------------------
# Sound & Music panel
# --------------------------------------------------------------------------------------------------
PANEL_W, PANEL_H = 0.66, 0.56


def _round(w, h, r=0.32):
    """0.7.17: a rounded white pill with a brown edge; the button's own colour tints it."""
    try:
        pr = sys.modules["grindline_ui0717_projects"]
        k = ("sound", round(w, 3), round(h, 3), r)
        t = _ST.setdefault("round", {})
        if k not in t:
            t[k] = pr._tex(pr._round_pil(w, h, (255, 255, 255), r))
        return t[k]
    except Exception:
        return None


def _frame17(root, w, h):
    """The gold frame of the other windows, when their layer is loaded."""
    try:
        return Entity(parent=root, model="quad", scale=(w, h), z=0.012, color=color.white,
                      texture=sys.modules["grindline_ui072"].frame_tex(w, h, 0.0))
    except Exception:
        return None


TRACK_W = 0.24


def _txt(parent, s, x, y, scale=0.62, origin=(-0.5, 0), col=None):
    return Text(s, parent=parent, position=(x, y, -0.02), origin=origin, scale=scale, color=col or _g("INK_DARK", color.black))


def _btn(parent, label, x, y, w, fn, fill=(254, 243, 199)):
    tex = _round(w, 0.050)
    rim = Entity(parent=parent, model="quad", position=(x, y, -0.005), scale=(w + 0.006, 0.046), color=_g("INK_DARK", color.black), enabled=tex is None)
    b = Button(text="", parent=parent, model="quad", position=(x, y, -0.01), scale=(w, 0.050 if tex else 0.040),
               color=color.rgb32(*fill), highlight_color=_g("CREAM_HI", color.white))
    if tex is not None:
        b.texture = tex
    t = Text(label, parent=parent, position=(x, y, -0.03), origin=(0, 0), scale=0.62, color=_g("INK_DARK", color.black))

    def _click():
        _sfx()
        fn()
    b.on_click = _click
    return {"rim": rim, "btn": b, "txt": t}


def _slider(parent, x, y, kind):
    bg = Button(text="", parent=parent, model="quad", position=(x, y, -0.01), scale=(TRACK_W, 0.026),
                color=color.rgb32(34, 38, 48), highlight_color=color.rgb32(52, 58, 72))
    fill = Entity(parent=parent, model="quad", position=(x - TRACK_W / 4, y, -0.015),
                  scale=(TRACK_W * 0.5, 0.018), color=color.rgb32(13, 148, 136))
    knob = Entity(parent=parent, model="quad", position=(x, y, -0.02), scale=(0.016, 0.040), color=_g("BRASS_HI", color.yellow))

    def _press():
        _ST["drag"] = kind
        _set_from_mouse(kind)
    bg.on_click = _press
    return {"bg": bg, "fill": fill, "knob": knob, "x": x, "kind": kind}


def _panel_x():
    return float(_g("UI_RIGHT", 0.88)) - PANEL_W / 2 - 0.02


def _build_panel():
    root = Entity(parent=_g("camera").ui if _g("camera") is not None else None, enabled=False, z=-0.32,
                  position=(_panel_x() - 0.05, 0.045))
    Entity(parent=root, model="quad", scale=(PANEL_W + 0.008, PANEL_H + 0.008), color=_g("INK_DARK", color.black), z=0.02)
    Entity(parent=root, model="quad", scale=(PANEL_W, PANEL_H), color=color.rgb32(254, 250, 242), z=0.015)
    _frame17(root, PANEL_W + 0.07, PANEL_H + 0.09)
    L = -PANEL_W / 2 + 0.03
    p = {"root": root}
    _txt(root, "Sound & Music", 0.0, 0.235, 0.9, origin=(0, 0))
    _txt(root, "Music", L, 0.165)
    p["music_sl"] = _slider(root, -0.03, 0.165, "music")
    p["music_pct"] = _txt(root, "45%", 0.105, 0.165, 0.58)
    p["music_on"] = _btn(root, "On", 0.255, 0.165, 0.10, _toggle_music, (220, 252, 231))
    _txt(root, "Effects", L, 0.095)
    p["fx_sl"] = _slider(root, -0.03, 0.095, "fx")
    p["fx_pct"] = _txt(root, "70%", 0.105, 0.095, 0.58)
    p["fx_on"] = _btn(root, "On", 0.255, 0.095, 0.10, _toggle_fx, (220, 252, 231))
    _txt(root, "Now playing", L, 0.025, 0.56, col=_g("MUTED_INK", color.gray))
    p["now"] = _txt(root, "", L, -0.015, 0.68)
    p["skip"] = _btn(root, "Skip track", -0.15, -0.085, 0.20, _skip)
    p["shuffle"] = _btn(root, "Shuffle: On", 0.10, -0.085, 0.24, _toggle_shuffle, (224, 242, 254))
    p["holiday"] = _btn(root, "Holiday Event: On", -0.065, -0.165, 0.37, _toggle_holiday, (254, 226, 226))
    p["hol_note"] = _txt(root, "", L, -0.215, 0.50, col=_g("MUTED_INK", color.gray))
    p["close"] = _btn(root, "Close", 0.235, -0.165, 0.12, close_panel, (226, 232, 240))
    _ST["panel"] = p
    return p


def _set_from_mouse(kind):
    p = _ST["panel"]
    if p is None:
        return
    sl = p["music_sl" if kind == "music" else "fx_sl"]
    mx = float(getattr(mouse, "x", 0.0) or 0.0) - float(p["root"].x)
    v = max(0.0, min(1.0, (mx - (sl["x"] - TRACK_W / 2)) / TRACK_W))
    if kind == "music":
        if _ST["player"] is not None:
            _ST["player"].set_volume(v, persist=False)
    else:
        fn = _g("set_audio_volume")
        if callable(fn):
            fn(v, persist=False, preview_sfx=False)
    sync_panel()


def _end_drag():
    kind = _ST["drag"]
    _ST["drag"] = None
    if kind == "music" and _ST["player"] is not None:
        mp = _ST["player"]
        GM.save_settings({"music_volume": mp.settings["music_volume"], "music_muted": mp.settings["music_muted"]}, HERE)
    elif kind == "fx":
        au = _g("AUDIO")
        if au is not None:
            au.save_settings()
        _sfx()


def _toggle_music():
    if _ST["player"] is not None:
        _ST["player"].toggle_mute()
    sync_panel()


def _toggle_fx():
    fn = _G.get("_orig_toggle_audio_mute") or _g("toggle_audio_mute")
    if callable(fn):
        fn(True, False)
    sync_panel()


def _skip():
    if _ST["player"] is not None:
        _ST["player"].skip()
    sync_panel()


def _toggle_shuffle():
    mp = _ST["player"]
    if mp is not None:
        mp.set_shuffle(not mp.settings.get("music_shuffle", True))
    sync_panel()


def holiday_on():
    mp = _ST["player"]
    if mp is not None:
        return mp.holiday_on()
    return GM.MusicPlayer(tracks=[]).holiday_on()


def _toggle_holiday():
    mp = _ST["player"]
    if mp is None:
        mp = _ST["player"] = GM.MusicPlayer(base_dir=HERE, loader=None)
    now_on = mp.set_holiday(not mp.holiday_on())
    apply_holiday()
    try:
        _g("show_action_toast")("Holiday Event on: the tree is up and the carols are in the playlist" if now_on
                                else "Holiday Event off: decorations and carols put away", 2.2)
    except Exception:
        pass
    sync_panel()


def _set_btn(b, label, on):
    b["txt"].text = label
    b["btn"].color = color.rgb32(220, 252, 231) if on else color.rgb32(254, 226, 226)


def _place_slider(sl, v, on):
    w = max(0.002, TRACK_W * v)
    sl["fill"].scale_x = w
    sl["fill"].x = sl["x"] - TRACK_W / 2 + w / 2
    sl["fill"].color = color.rgb32(13, 148, 136) if on else color.rgb32(148, 163, 184)
    sl["knob"].x = sl["x"] - TRACK_W / 2 + TRACK_W * v


def sync_panel():
    p = _ST["panel"]
    if p is None:
        return
    mp = _ST["player"]
    mv = float(mp.settings["music_volume"]) if mp else 0.0
    mon = bool(mp) and not mp.settings.get("music_muted")
    _place_slider(p["music_sl"], mv, mon)
    p["music_pct"].text = f"{int(round(mv * 100))}%"
    _set_btn(p["music_on"], "On" if mon else "Off", mon)
    au = _g("AUDIO")
    fv = float(getattr(au, "volume", 0.7)) if au is not None else 0.0
    fon = au is not None and not bool(getattr(au, "muted", False))
    _place_slider(p["fx_sl"], fv, fon)
    p["fx_pct"].text = f"{int(round(fv * 100))}%"
    _set_btn(p["fx_on"], "On" if fon else "Off", fon)
    if mp is None or not mp.tracks:
        p["now"].text = "No music files found in audio/music"
    elif mp.settings.get("music_muted"):
        p["now"].text = (mp.now_playing() or "-") + "  (music is off)"
    else:
        p["now"].text = mp.now_playing() or "-"
    sh = bool(mp.settings.get("music_shuffle", True)) if mp else True
    p["shuffle"]["txt"].text = "Shuffle: On" if sh else "Shuffle: Off"
    hon = holiday_on()
    _set_btn(p["holiday"], "Holiday Event: On" if hon else "Holiday Event: Off", hon)
    mode = mp.settings.get("holiday_event", "auto") if mp else "auto"
    p["hol_note"].text = ("On by itself Dec 1 to Jan 6" if mode == "auto" else
                          "You turned it on" if mode == "on" else "You turned it off")


def open_panel():
    p = _ST["panel"] or _build_panel()
    p["root"].x = _panel_x()
    p["root"].enabled = True
    sync_panel()
    _ST["checks"]["panel_opened"] = _ST["checks"].get("panel_opened", 0) + 1


def close_panel():
    p = _ST["panel"]
    if p is not None:
        p["root"].enabled = False
    _ST["drag"] = None


def toggle_panel():
    p = _ST["panel"]
    if p is not None and p["root"].enabled:
        close_panel()
    else:
        open_panel()


# --------------------------------------------------------------------------------------------------
# title screen corner buttons
# --------------------------------------------------------------------------------------------------
def _build_title_btns():
    cam = _g("camera")
    root = Entity(parent=cam.ui if cam is not None else None, enabled=False, z=-0.30)
    # 0.7.16 r2 (Michael: "the texts are not in the frames"): these two sat in the screen's corner, across the title
    # window's own corner and the board map. They now sit inside the window, side by side under its buttons.
    tb = {"root": root,
          "sound": _btn(root, "Sound & Music", -0.16, -0.305, 0.29, open_panel, (224, 242, 254)),
          "holiday": _btn(root, "Holiday Event: On", 0.16, -0.305, 0.29, _toggle_holiday, (220, 252, 231))}
    _ST["title_btns"] = tb
    return tb


def _step_title_btns():
    ls = _g("LATEST_STATE", {}) or {}
    mid = str((ls.get("modal_meta") or {}).get("id") or "")
    mr = _g("modal_root")
    show = mid == "title_screen" and bool(getattr(mr, "enabled", False))
    if show and (_g("LIBHELP", {}) or {}).get("open"):
        show = False                 # 0.7.16: not over the Card Library or Help when they are opened from the title
    pn = _ST.get("panel")
    if show and pn is not None and getattr(pn.get("root"), "enabled", False):
        show = False                 # 0.7.16: the two corner buttons step aside while their own panel is open
    tb = _ST["title_btns"]
    if tb is None:
        if not show:
            return
        tb = _build_title_btns()
    tb["root"].enabled = show
    if show:
        hon = holiday_on()
        _set_btn(tb["holiday"], "Holiday Event: On" if hon else "Holiday Event: Off", hon)
        _ST["checks"]["title_buttons_shown"] = True


# --------------------------------------------------------------------------------------------------
# Holiday Event standees
# --------------------------------------------------------------------------------------------------
def _layout():
    p = os.path.join(HERE, "holiday_layout.json")
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {"standees": []}


def _trim_solid(im):
    """0.8.2: the paintings carry faint specks out to their corners, so a plain getbbox() kept the whole empty
    margin and the piece floated above the grass. Rows and columns with something solid in them are what count."""
    from PIL import Image
    solid = im.getchannel("A").point(lambda v: 255 if v > 40 else 0)
    w, h = im.size
    cols = [i for i, v in enumerate(solid.resize((w, 1), Image.BOX).tobytes()) if v >= 4]
    rows = [i for i, v in enumerate(solid.resize((1, h), Image.BOX).tobytes()) if v >= 4]
    if not cols or not rows:
        return im
    return im.crop((max(0, cols[0] - 2), max(0, rows[0] - 2), min(w, cols[-1] + 3), min(h, rows[-1] + 3)))


def _holiday_pil(item):
    from PIL import Image
    fn = item.get("art")
    for rel in (os.path.join("art", "holiday", fn or ""), os.path.join("Grindline", "art", "holiday", fn or "")):
        pth = os.path.join(HERE, rel)
        if fn and os.path.isfile(pth):
            try:
                im = Image.open(pth).convert("RGBA")
                im = _trim_solid(im)
                if im.height > 640:
                    im = im.resize((max(1, int(im.width * 640 / im.height)), 640), Image.LANCZOS)
                return im, True
            except Exception:
                pass
    import grindline_holiday_art as HA
    return HA.standin(item.get("id")), False


def _build_holiday():
    st = _ST["holiday"]
    parent = _g("town_root")
    if parent is None:
        return False
    real = 0
    for item in _layout().get("standees", []):
        try:
            im, is_real = _holiday_pil(item)
            real += int(is_real)
            h = float(item.get("height", 1.0))
            tx = Texture(im)
            try:
                tx.filtering = "mipmap"
            except Exception:
                pass
            ent = Entity(parent=parent, model="quad", texture=tx, color=color.white, unlit=True, billboard=True,
                         double_sided=True, scale=(h * im.width / float(max(1, im.height)), h),
                         position=(float(item["x"]), 0.06 + h * 0.5, float(item["z"])), enabled=False)
            ent.holiday_id = item.get("id")
            st["ents"].append(ent)
        except Exception as exc:
            _ST["checks"]["holiday_error"] = str(exc)
    st["built"] = True
    _ST["checks"]["holiday_standees"] = len(st["ents"])
    _ST["checks"]["holiday_real_art"] = real
    return True


def _other_season():
    """0.8.3, Seasons & Festivals: the snowman and the tree wait for the game's own winter."""
    gp = _g("gp")
    sea = gp.seasons_on() if gp is not None and hasattr(gp, "seasons_on") else None
    return sea is not None and sea.key() != "season_winter"


def apply_holiday():
    st = _ST["holiday"]
    on = holiday_on() and not _other_season()
    if on and not st["built"]:
        if not _build_holiday():
            return
    if st["shown"] == on:
        return
    for e in st["ents"]:
        e.enabled = on
    st["shown"] = on
    _ST["checks"]["holiday_shown"] = on
    _swap_reporter(on)


def _swap_reporter(on):
    """Prism's Santa-hat reporter, while the event is on and the picture is on this PC."""
    try:
        import grindline_ui0710 as U
    except Exception:
        return
    orig = getattr(U, "_reporter_pil_plain", None)
    if orig is None:
        orig = U._reporter_pil
        U._reporter_pil_plain = orig
    fn = (_layout().get("swaps") or {}).get("herald_reporter")
    pth = os.path.join(HERE, "art", "holiday", fn) if fn else None
    if on and pth and os.path.isfile(pth):
        def _santa():
            try:
                from PIL import Image
                im = Image.open(pth).convert("RGBA")
                bb = im.getbbox()
                return (im.crop(bb) if bb else im), True
            except Exception:
                return orig()
        U._reporter_pil = _santa
    else:
        U._reporter_pil = orig


# --------------------------------------------------------------------------------------------------
# driver
# --------------------------------------------------------------------------------------------------
class _Driver(Entity):
    def update(self):
        _ST["frame"] += 1
        try:
            dt = float(getattr(time, "dt", 0.016) or 0.016)
        except Exception:
            dt = 0.016
        try:
            _step_music(dt)
        except Exception as exc:
            _ST["checks"]["music_error"] = str(exc)
        if _ST["drag"]:
            if getattr(mouse, "left", False):
                _set_from_mouse(_ST["drag"])
            else:
                _end_drag()
        if _ST["frame"] % 10 == 0:
            try:
                if _G is not None and not _ST["checks"].get("other_player_silenced") and _G.get("MUSIC_0713") is not None:
                    _stand_down_other_player(_G)      # the 0.7.13 controller was installed after this layer
                _step_title_btns()
                apply_holiday()
                p = _ST["panel"]
                if p is not None and p["root"].enabled:
                    sync_panel()
            except Exception as exc:
                _ST["checks"]["ui_error"] = str(exc)

    def input(self, key):
        if key == "left mouse up" and _ST["drag"]:
            _end_drag()
            return
        ls = _g("LATEST_STATE", {}) or {}
        if ls.get("heart_text_active") or (ls.get("modal_meta") or {}).get("input_mode") == "text":
            return
        if key == "y" and (ls.get("waiting_modal") or time.time() - float(ls.get("answered_at") or 0) < 0.3):
            return                          # hand play, week 13: "y" said yes to Devon and opened this panel as well
        if key == "y":                      # J is the Career Desk since 0.7.13
            toggle_panel()
        elif key == "escape" and _ST["panel"] is not None and _ST["panel"]["root"].enabled:
            close_panel()


def _wrap_mute():
    """U and the old mute button mute everything: the music follows the sound-effects mute."""
    orig = _G.get("toggle_audio_mute")
    if orig is None or getattr(orig, "_ui0714", False):
        return

    def toggle_audio_mute(persist=True, show_toast=True):
        orig(persist, False)
        au = _g("AUDIO")
        mp = _ST["player"]
        muted = bool(getattr(au, "muted", False)) if au is not None else None
        if mp is not None and muted is not None and bool(mp.settings.get("music_muted")) != muted:
            mp.toggle_mute()
        if show_toast:
            try:
                _g("show_action_toast")("Sound and music muted" if muted else "Sound and music on", 1.6)
            except Exception:
                pass
        sync_panel()
    toggle_audio_mute._ui0714 = True
    _G["_orig_toggle_audio_mute"] = orig
    _G["toggle_audio_mute"] = toggle_audio_mute


def _hook_speaker_icon():
    """The speaker on the top bar opens Sound & Music (it used to only mute)."""
    try:
        import grindline_ui072 as U2
        for ic in U2._STATE.get("icons", []):
            if ic.get("kind") == "sound":
                def _open():
                    _sfx()
                    toggle_panel()
                ic["btn"].on_click = _open
                ic["label"] = "Sound & Music (Y)"
                _ST["checks"]["speaker_hooked"] = True
    except Exception as exc:
        _ST["checks"]["speaker_error"] = str(exc)


def checks():
    out = dict(_ST["checks"])
    mp = _ST["player"]
    if mp is not None:
        out["now_playing"] = mp.now_playing()
        out["context"] = mp.context
        out["tracks"] = len(mp.tracks)
        out["history"] = list(mp.history[-12:])
        out["holiday_on"] = mp.holiday_on()
        out["clock"] = round(mp.clock, 1)
    return out


def _stand_down_other_player(g):
    """0.7.13.3 ships its own simpler music controller (g["MUSIC_0713"]). Only one player may play, so when this
    layer's player is up, that one is silenced and stopped. Its U-key and volume hooks stay harmless."""
    mc = g.get("MUSIC_0713")
    if mc is None or _ST.get("player") is None or not _ST["player"].tracks:
        return False                               # no manifest: the simpler player finds bare .ogg files, let it play
    try:
        mc.silenced = True
        mc._stop_current()
        _ST["checks"]["other_player_silenced"] = True
        return True
    except Exception as exc:
        _ST["checks"]["other_player_error"] = str(exc)
        return False


def _keep_settings_keys(g):
    """GrindlineAudio.save_settings rewrites grindline_settings.json with only its two keys. Wrap it so the music and
    Holiday Event keys survive, without editing grindline_audio.py (a no-op where that file already merges)."""
    au = g.get("AUDIO")
    orig = getattr(au, "save_settings", None)
    if au is None or not callable(orig) or getattr(orig, "_ui0714_keep", False):
        return
    import json as _json

    def _save(*a, **kw):
        keep = {}
        paths = [p for p in (getattr(au, "settings_path", None), getattr(au, "fallback_settings_path", None)) if p]
        for p in paths:
            try:
                with open(p, encoding="utf-8") as f:
                    d = _json.load(f)
                if isinstance(d, dict):
                    keep = {k: v for k, v in d.items() if not str(k).startswith("audio_")}
                    break
            except Exception:
                continue
        res = orig(*a, **kw)
        if keep and res:
            try:
                with open(res, encoding="utf-8") as f:
                    d = _json.load(f)
                if isinstance(d, dict) and any(k not in d for k in keep):
                    for k, v in keep.items():
                        d.setdefault(k, v)
                    tmp = f"{res}.ui0714.tmp"
                    with open(tmp, "w", encoding="utf-8") as f:
                        _json.dump(d, f, indent=2, sort_keys=True)
                        f.write("\n")
                    os.replace(tmp, res)
            except Exception:
                pass
        return res

    _save._ui0714_keep = True
    try:
        au.save_settings = _save
    except Exception:
        pass


def install(g):
    """Called once by grindline3d.py with its globals(), after every other interface layer."""
    global _G
    _G = g
    try:
        _ST["player"] = GM.MusicPlayer(base_dir=HERE, loader=_sound_loader())
        _ST["checks"]["music_tracks"] = len(_ST["player"].tracks)
        if g.get("CLI_MUTE"):
            _ST["player"].settings["music_muted"] = True      # --mute: this session only, not saved
        _ST["checks"]["music_device"] = _ST["player"]._load_sound is not None
    except Exception as exc:
        _ST["checks"]["music_error"] = str(exc)
        _ST["player"] = None
    _stand_down_other_player(g)
    _keep_settings_keys(g)
    _wrap_mute()
    _hook_speaker_icon()
    try:
        _ST["driver"] = _Driver()
    except Exception as exc:
        print(f"[grindline_ui0714] {exc}")
    g["UI0714_CHECKS"] = checks
    g["UI0714_PANEL"] = toggle_panel
    g["MUSIC"] = _ST["player"]
