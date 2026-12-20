# Headless UI rig (0.7.2)

Runs the real `grindline3d.py` with a stand-in `ursina` module (no window, no GPU), drives the welcome flow,
character creation and a few weeks of play, checks the GEM-156 items, and can write approximate 2D renders
of the interface (quads, textures and text; the 3D board itself is not drawn).

    cd Grindline
    set PYTHONPATH=tools\headless_ui
    set URSINA_STUB_RUN_HOOK=h_play|run
    set PLAY_WEEKS=3
    set RENDER_DIR=renders
    py -3 grindline3d.py --turn-speed instant --seed 3

Or run `py -3 tools/test_072_ui_headless.py`. Answers for each menu can be overridden with
`PLAY_OVERRIDE="welcome_players=2;welcome_difficulty=master"`.
The stub is not Ursina: it catches crashes, missing names and layout overlaps, not how things really look.
