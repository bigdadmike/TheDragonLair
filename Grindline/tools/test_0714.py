#!/usr/bin/env python3
"""0.7.14 tests: GRINDLINE's music (GEM-235) and the Holiday Event (GEM-236).

Checks the music files and their manifest, the playlist rules (title theme, shuffled board tracks, Night
Market and Act 3 tracks, carols only while the event is on), crossfade and ducking, settings that keep the
sound-effect keys, the Dec 1 to Jan 6 window, silence with no files, the holiday layout and the drawn
stand-ins. Runs without Ursina or a sound card.
"""
import datetime as dt
import json
import math
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import grindline_music0714 as GM  # noqa: E402

FAILS = []


def check(name, ok, info=""):
    print(("PASS: " if ok else "FAIL: ") + name + (f"  ({info})" if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def test_files():
    tracks = GM.load_manifest()
    roles = [t["role"] for t in tracks]
    check("10 tracks on disk: 1 title, 6 board, 3 holiday",
          roles.count("title") == 1 and roles.count("board") == 6 and roles.count("holiday") == 3, str(roles))
    ok = all(open(t["path"], "rb").read(4) == b"OggS" for t in tracks)
    check("every track is an Ogg file", ok)
    check("every track has a rights note", all("Ours to use" in t.get("rights", "") for t in tracks))
    check("carols name their public-domain melody",
          all("public domain" in t["rights"] for t in tracks if t["role"] == "holiday"))
    check("tracks run 60 s to 2 min 10 s", all(55 <= t["seconds"] <= 130 for t in tracks),
          str([(t["id"], t["seconds"]) for t in tracks]))
    check("levels match (all within 1 dB)", max(t["rms_dbfs"] for t in tracks) - min(t["rms_dbfs"] for t in tracks) <= 1.0)
    check("no track clips", all(t["peak"] < 0.95 for t in tracks))
    check("one board track is for the Night Market and one for Act 3",
          sum("nightmarket" in t["tags"] for t in tracks) == 1 and sum("tension" in t["tags"] for t in tracks) == 1)


def _player(tmp, today=dt.date(2026, 12, 20), seed=5):
    return GM.MusicPlayer(base_dir=tmp, tracks=GM.load_manifest(), today=today, seed=seed)


def test_playlist(tmp):
    mp = _player(tmp, today=dt.date(2026, 3, 3))
    mp.update(0.016)
    check("title screen plays the title theme", mp.now_playing() == "Good Morning, Crosstown")
    mp.update(200.0) if False else [mp.update(0.5) for _ in range(400)]
    check("out of season the title theme just loops", {h[1] for h in mp.history} == {"title_good_morning_crosstown"}
          and len(mp.history) == 1, str(mp.history))
    mp.set_context("board", act=1, expansions=[])
    ids = {t["id"] for t in mp.pool()}
    check("act 1 board pool: 4 tunes, no Night Market, no Act 3 track, no carols",
          ids == {"board_lazy8_stroll", "board_bodega_cat_nap", "board_payday_sunshine", "board_rainy_window_cafe",
                  "board_lantern_alley"} - {"board_lantern_alley"} | set(), str(sorted(ids)))
    mp.set_context("board", act=1, expansions=["nightmarket"])
    check("Night Market joins with its expansion", "board_lantern_alley" in {t["id"] for t in mp.pool()})
    mp.set_context("board", act=3, expansions=["nightmarket"])
    check("Brink of Payday joins in Act 3", "board_brink_of_payday" in {t["id"] for t in mp.pool()})
    # play an hour of a season and look at the rotation
    for _ in range(int(3600 / 0.5)):
        mp.update(0.5)
    seq = [h[1] for h in mp.history if h[1].startswith("board_")]
    check("an hour of play rotates through every board tune", set(seq) >= {t["id"] for t in mp.pool()}, str(set(seq)))
    check("never the same tune twice in a row", all(a != b for a, b in zip(seq, seq[1:])), str(seq))


def test_holiday(tmp):
    win = [(dt.date(2026, 11, 30), False), (dt.date(2026, 12, 1), True), (dt.date(2026, 12, 25), True),
           (dt.date(2027, 1, 6), True), (dt.date(2027, 1, 7), False), (dt.date(2027, 7, 4), False)]
    check("Holiday Event window is Dec 1 to Jan 6", all(GM.holiday_in_season(d) == want for d, want in win))
    mp = _player(tmp)
    mp.set_context("board", act=1)
    check("in season the carols join the board playlist", sum(t["role"] == "holiday" for t in mp.pool()) == 3)
    check("a season opens on a GRINDLINE tune, not a carol", mp.history[-1][1].startswith("board_"), str(mp.history))
    for _ in range(int(5400 / 0.5)):
        mp.update(0.5)
    seq = [h[1] for h in mp.history]
    pairs = sum(1 for a, b in zip(seq, seq[1:]) if a.startswith("holiday_") and b.startswith("holiday_"))
    check("in season the carols are spread between the tunes, never two in a row", pairs == 0 and
          sum(x.startswith("holiday_") for x in seq) >= 6, str(seq))
    mp.set_holiday(False)
    check("switching the event off takes the carols out", not any(t["role"] == "holiday" for t in mp.pool()))
    check("off in season is saved as off (false, which the Santa traveller reads too)", GM.load_settings(tmp)["holiday_event"] == "off"
          and json.load(open(os.path.join(tmp, GM.SETTINGS_FILENAME)))["holiday_event"] is False)
    mp.set_holiday(True)
    check("on again in season goes back to automatic (null)", GM.load_settings(tmp)["holiday_event"] == "auto"
          and json.load(open(os.path.join(tmp, GM.SETTINGS_FILENAME)))["holiday_event"] is None)
    mp2 = _player(tmp, today=dt.date(2027, 3, 1))
    mp2.set_holiday(True)
    check("turned on out of season stays on", mp2.holiday_on() and GM.load_settings(tmp)["holiday_event"] == "on")
    mp2.set_holiday("auto")
    # a carol that is playing when the event is switched off is skipped
    mp3 = _player(tmp)
    mp3.set_context("board")
    carol = [t for t in mp3.tracks if t["role"] == "holiday"][0]
    mp3._start(carol)
    mp3.set_holiday(False)
    check("the carol playing stops when the event goes off", mp3.current().track["role"] != "holiday")
    mp3.set_holiday(True)
    lay = json.load(open(os.path.join(HERE, "holiday_layout.json"), encoding="utf-8"))
    ids = [s["id"] for s in lay["standees"]]
    check("holiday layout: 12 standees with the tree at the Clock",
          len(ids) == 12 and ids[0] == "tree" and math.hypot(lay["standees"][0]["x"], lay["standees"][0]["z"] + 2.85) < 4)
    lots = json.load(open(os.path.join(HERE, "grindline_lots.json"), encoding="utf-8"))["lots"]
    near = [(s["id"], k) for s in lay["standees"] for k, v in lots.items()
            if math.hypot(s["x"] - v["xyz"][0], s["z"] - v["xyz"][2]) < 2.0]
    check("no decoration stands on a lot", not near, str(near))
    check("every decoration is on the table", all(abs(s["x"]) <= 21.5 and abs(s["z"]) <= 13.9 for s in lay["standees"]))
    import grindline_holiday_art as HA
    ok = True
    for s in lay["standees"]:
        im = HA.standin(s["id"])
        ok = ok and im.mode == "RGBA" and im.getbbox() is not None and s["id"] in HA.DRAWERS
    check("every decoration has a drawn stand-in until Prism's art lands", ok)


def test_fades_and_settings(tmp):
    open(os.path.join(tmp, GM.SETTINGS_FILENAME), "w").write(json.dumps({"audio_muted": True, "audio_volume": 0.3}))
    mp = _player(tmp)
    mp.update(0.016)
    mp.set_volume(0.6)
    d = json.load(open(os.path.join(tmp, GM.SETTINGS_FILENAME)))
    check("music settings keep the sound-effect keys", d.get("audio_volume") == 0.3 and d.get("audio_muted") is True
          and d.get("music_volume") == 0.6, str(d))
    import grindline_audio as GA
    au = GA.GrindlineAudio(settings_dir=tmp, enabled=False, cache_dir=os.path.join(tmp, "c"))
    au.set_volume(0.5)
    d = json.load(open(os.path.join(tmp, GM.SETTINGS_FILENAME)))
    check("saving sound effects keeps the music keys", d.get("music_volume") == 0.6 and d.get("audio_volume") == 0.5, str(d))

    class Snd:
        def __init__(self):
            self.vol, self.playing, self.loop = 0.0, False, None

        def setVolume(self, v):
            self.vol = v

        def setLoop(self, v):
            self.loop = v

        def play(self):
            self.playing = True

        def stop(self):
            self.playing = False

        def length(self):
            return 30.0

        def status(self):
            return 2 if self.playing else 1
    made = []

    def loader(path):
        made.append(Snd())
        return made[-1]
    mp = GM.MusicPlayer(base_dir=tmp, loader=loader, tracks=GM.load_manifest(), today=dt.date(2026, 3, 1), seed=1)
    mp.set_context("board")
    for _ in range(20):
        mp.update(0.05)
    check("a track fades in over about a second", abs(made[-1].vol - 0.6) < 1e-6, f"{made[-1].vol}")
    mp.skip()
    for _ in range(10):
        mp.update(0.05)
    a, b = made[-2], made[-1]
    check("skip crossfades: old track half down, new half up", 0.2 < a.vol < 0.4 and 0.2 < b.vol < 0.4, f"{a.vol} {b.vol}")
    for _ in range(20):
        mp.update(0.05)
    check("the old track stops after the fade", not a.playing and b.playing)
    mp.set_duck(True)
    for _ in range(20):
        mp.update(0.05)
    check("music ducks under the Herald and cut-ins", abs(b.vol - 0.6 * GM.DUCK_LEVEL) < 1e-6, f"{b.vol}")
    mp.set_duck(False)
    mp.toggle_mute()
    mp.update(0.05)
    check("music mute silences it", b.vol == 0.0)
    mp.toggle_mute()
    for _ in range(int(40 / 0.25)):
        mp.update(0.25)
    check("a track that ends moves on to the next", len(made) >= 3)
    mp.set_context("title")
    check("title screen sets the theme to loop", made[-1].loop is True)


def test_no_files(tmp):
    mp = GM.MusicPlayer(base_dir=tmp, loader=lambda p: None, tracks=[])
    try:
        mp.set_context("board", act=3)
        for _ in range(50):
            mp.update(0.1)
        mp.skip()
        ok = mp.now_playing() == ""
    except Exception as exc:
        ok = False
        print(exc)
    check("no music files: silence and no error", ok)

    def bad_loader(path):
        raise RuntimeError("no device")
    mp = GM.MusicPlayer(base_dir=tmp, loader=bad_loader, tracks=GM.load_manifest())
    try:
        mp.update(0.1)
        mp.set_context("board")
        mp.update(0.1)
        ok = True
    except Exception:
        ok = False
    check("a broken sound device never stops the game", ok)


def main():
    tmp = tempfile.mkdtemp(prefix="gl0714_")
    try:
        test_files()
        test_playlist(tmp)
        test_holiday(tmp)
        test_fades_and_settings(tmp)
        test_no_files(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
