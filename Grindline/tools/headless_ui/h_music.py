"""0.7.14 headless run: the h_play season plus the music player, the Sound & Music panel, the title-screen
buttons and the Holiday Event switch. Renders go to RENDER_DIR with names starting music_."""
import os, json
import ursina
import h_play
import ui_render

RDIR = os.environ.get("RENDER_DIR")
EXTRA = {}


def _render(name):
    if RDIR:
        os.makedirs(RDIR, exist_ok=True)
        ui_render.render(os.path.join(RDIR, f"music_{name}.png"))


def _pump(U, n=12):
    drv = U._ST.get("driver")
    for _ in range(n):
        type(drv).__dict__["update"](drv)


def run(mod):
    g = mod.__dict__
    import grindline_ui0714 as U
    orig_answer = g["answer_modal"]
    done = {"title": False, "board": False}

    def answer_modal(val):
        meta = g["LATEST_STATE"].get("modal_meta") or {}
        if meta.get("id") == "title_screen" and not done["title"]:
            done["title"] = True
            _pump(U, 12)
            tb = U._ST.get("title_btns")
            EXTRA["title_buttons"] = bool(tb and tb["root"].enabled)
            EXTRA["title_music"] = U.player().now_playing() if U.player() else None
            _render("title_buttons")
            tb["sound"]["btn"].on_click()
            _pump(U, 12)
            EXTRA["panel_from_title"] = bool(U._ST["panel"]["root"].enabled)
            EXTRA["panel_now_playing"] = U._ST["panel"]["now"].text
            _render("panel_on_title")
            U.close_panel()
        return orig_answer(val)
    g["answer_modal"] = answer_modal

    orig_update = g["update"]

    def update():
        orig_update()
        ls = g["LATEST_STATE"]
        if not done["board"] and ls.get("week") == 2 and ls.get("waiting_pick"):
            done["board"] = True
            mp = U.player()
            EXTRA["board_track"] = mp.now_playing()
            EXTRA["board_pool"] = [t["id"] for t in mp.pool()]
            ents = U._ST["holiday"]["ents"]
            EXTRA["holiday_on_before"] = mp.holiday_on() and all(e.enabled for e in ents) and len(ents) == 12
            # the speaker icon opens the panel
            import grindline_ui072 as U2
            ic = [i for i in U2._STATE["icons"] if i["kind"] == "sound"][0]
            ic["btn"].on_click()
            _pump(U, 12)
            _render("panel_board")
            EXTRA["panel_from_speaker"] = bool(U._ST["panel"]["root"].enabled)
            U._ST["panel"]["holiday"]["btn"].on_click()          # Holiday Event: Off
            _pump(U, 12)
            EXTRA["holiday_off_hides_all"] = (not mp.holiday_on()) and not any(e.enabled for e in ents)
            EXTRA["holiday_off_pool_no_carols"] = not any(t.get("role") == "holiday" for t in mp.pool())
            EXTRA["holiday_off_button"] = U._ST["panel"]["holiday"]["txt"].text
            _render("panel_holiday_off")
            U._ST["panel"]["holiday"]["btn"].on_click()          # back on
            _pump(U, 12)
            EXTRA["holiday_back_on"] = mp.holiday_on() and all(e.enabled for e in ents)
            before = mp.now_playing()
            U._ST["panel"]["skip"]["btn"].on_click()
            _pump(U, 80)
            EXTRA["skip_changes_track"] = mp.now_playing() != before
            # music volume slider: click at the right end of the track
            sl = U._ST["panel"]["music_sl"]
            ursina.mouse.x = float(U._ST["panel"]["root"].x) + sl["x"] + U.TRACK_W / 2 - 0.001
            sl["bg"].on_click()
            U._end_drag()
            EXTRA["music_slider_full"] = mp.settings["music_volume"]
            ursina.mouse.x = float(U._ST["panel"]["root"].x) + sl["x"] - U.TRACK_W / 2 + U.TRACK_W * 0.45
            sl["bg"].on_click()
            U._end_drag()
            EXTRA["music_slider_45"] = mp.settings["music_volume"]
            g["toggle_audio_mute"](True, False)                   # U mutes everything
            EXTRA["u_mutes_music"] = bool(mp.settings["music_muted"]) and bool(g["AUDIO"].muted)
            g["toggle_audio_mute"](True, False)
            EXTRA["u_unmutes_music"] = (not mp.settings["music_muted"]) and not g["AUDIO"].muted
            settings = json.load(open(os.path.join(g["HERE"], "grindline_settings.json"), encoding="utf-8"))
            EXTRA["settings_keys"] = sorted(settings)
            U.close_panel()
            g["herald_paper_root"].enabled = True
            for _ in range(30):
                type(U._ST["driver"]).__dict__["update"](U._ST["driver"])
            EXTRA["duck_under_herald"] = round(mp.duck, 2)
            g["herald_paper_root"].enabled = False
            _render("board_week2")
    g["update"] = update

    orig_finish = h_play.finish

    def finish(g2, checks, error=False):
        checks["music_run"] = EXTRA
        return orig_finish(g2, checks, error)
    h_play.finish = finish
    return h_play.run(mod)
