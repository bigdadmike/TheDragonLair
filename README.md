# The Dragon Lair

Michael Knight's games and game tools, made with his Claude team (Simulacrum Studios). Own words, own worlds.

| Folder | What it is | How to run it |
|---|---|---|
| `SSGMS/` | Simulacrum Studios GM Suite: offline DM and player tools (DM Shield, Map Forge, Journey Forge, Campaign Tracker, Party Tracker, Character Forge, Card Forge, Table) | Open `SSGMS/SSGMS_Start.html` in a browser, or the website's SSGMS link |
| `Starfall/` | Starfall (v0.14.8, SF-67): a Traveller-style trading and starship life sim | Python 3 + Tk: `Play-Starfall.cmd`, or `python -m starfall` |
| `NinthLamp/` | The Ninth Lamp (v0.5.4): a fantasy campaign on the 5.2 rules, chapter 1 | Python 3 + pygame: `Play-NinthLamp.cmd` |
| `AlteredHorizon/` | Altered Horizon (AH-9, v0.0.9): a cyberpunk runner's nights, jobs and net runs | Python 3 + pygame: `Play-AlteredHorizon.cmd` |
| `SplitHorizon/` | Split Horizon 2 (SH2-31, v4.0.0): the netrunner game that came first | Python 3: see `SplitHorizon/README.md` |
| `Ashfall/` | Ashfall (v1.9.61): a post-collapse wasteland sim | Python 3 + Tk: `Play-Ashfall.cmd`. The spoken voices (Piper) are not included; the game runs without them |

Every game plays in the browser from the website: each folder's `play/` is built by GitHub Actions from its `web/main.py` on every change (Starfall, Ashfall and Split Horizon 2 keep their own engines under a tablet-first window, `web/textfront.py`; sound and saves are left out of the browser copies). On a PC, the `Play-` files run the full games. Download the repository (Code, Download ZIP) and run the one you want.

Development happens on the owner's PC; this repository is a published copy, updated by hand.
