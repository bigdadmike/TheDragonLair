# GRINDLINE in the browser

`Grindline/play/` is built from this folder by `.github/workflows/web-builds.yml` (`bash Grindline/web/build.sh Grindline/play`).

- **Rules:** the game's own `grindline_play.py` and its modules run unchanged in Pyodide (Python in the browser), in a Web Worker (`engine-worker.js`).
- **How it waits for you:** a season is decided by its seed and your answers (the text edition's save design). Each answer replays the season from the start and stops at the next question (`bridge.py`). A whole season replays in about a quarter of a second, so late-season answers take ~0.3 s.
- **Board:** `game.js` draws the painted town (`web/board/board_ground_v04.jpg`, 43 x 27.75 units, lots and names but no road), the road and its numbered squares on top of it (`addRoad`), a building on every lot in `grindline_lots.json`, and a piece for every seat and Barnaby on the squares in `grindline_style_tokens.json`, with three.js.
- **Question:** the engine's structured menus (`set_menu`) become buttons and cards; anything else gets the numbered choices from the text, Yes/No, Continue and a text box.
- **Saves:** your seed and answers, in the browser's local storage, after every answer. Back one step takes back the last answer.
- three.js 0.187.0 and Pyodide 314.0.8 come from npm at build time (pinned in `build.sh`); the repo carries none of their files.
- Not in the browser copy yet: the PC 3D front's own screens (title art, character creation art, cut-ins) and sound. The PC game is unchanged.

Local test: `Grindline/web/build.sh /tmp/gl/Grindline/play && (cd /tmp/gl && python3 -m http.server)` then open http://localhost:8000/Grindline/play/

## Before a new version goes live
A season saved in the browser is replayed from its answers, so new rules would change it. Run `tools/keep_rules.sh` on the version that is live now, before it is replaced. It adds `rules/<version>.zip`, and the page carries older seasons on with the rules they began with. A season whose rules are not kept, or that lands on a different week or cash, is left untouched and the player is told.
