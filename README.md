# The Dragon Lair

Michael Knight's games and game tools, made with his Claude team (Simulacrum Studios). Own words, own worlds.

| Folder | What it is | How to run it |
|---|---|---|
| `SSGMS/` | Simulacrum Studios GM Suite: offline DM and player tools (DM Shield, Map Forge, Journey Forge, Campaign Tracker, Party Tracker, Character Forge, Card Forge, Table) | Open `SSGMS/SSGMS_Start.html` in a browser, or the website's SSGMS link |
| `Starfall/` | Starfall (v0.15.6): a trading and starship life sim | Python 3 + Tk: `Play-Starfall.cmd`, or `python -m starfall` |
| `NinthLamp/` | The Ninth Lamp (v0.15.3): a fantasy campaign on the 5.2 rules, chapter 1 | Python 3 + pygame: `Play-NinthLamp.cmd` |
| `AlteredHorizon/` | Altered Horizon (v0.1.16): a cyberpunk runner's nights, jobs and net runs | Python 3 + pygame: `Play-AlteredHorizon.cmd` |
| `SplitHorizon/` | Split Horizon 2 (SH2-38, v4.0.0): the hacking game that came first | Python 3: see `SplitHorizon/README.md` |
| `Phoenix/` | Children of the Rift (v0.8.1): a science-fantasy party RPG, the prelude, Elysium Drift and New Jerusalem (Acts 1 and 2) | Python 3 + pygame: `Play-ChildrenOfTheRift.cmd` or `Play-ElysiumDrift.cmd` |
| `Grindline/` | GRINDLINE (v0.7.12): a card-driven modern life sim on a 3D town board | Python 3 + Ursina: `Install-Game.cmd`, then `GRINDLINE.cmd` |
| `Clearance/` | CLEARANCE (v0.4.3): a comedy d20 game on a framed card table | Python 3 + pygame: `Install-Game.cmd`, then `Play-Clearance.cmd` |
| `Ashfall/` | Ashfall (v1.9.66): a post-collapse wasteland sim | Python 3 + Tk: `Play-Ashfall.cmd`. The spoken voices (Piper) are not included; the game runs without them |

Every game plays in the browser from the website: each folder's `play/` is built by GitHub Actions from its `web/main.py` on every change (Starfall, Ashfall and Split Horizon 2 keep their own engines under a tablet-first window, `web/textfront.py`; sound and saves are left out of the browser copies). On a PC, the `Play-` files run the full games. Download the repository (Code, Download ZIP) and run the one you want.

Development happens on the owner's PC; this repository is a published copy, updated by hand.

© 2026 Michael Knight / Simulacrum Studios. All rights reserved, except as below. Free to play for personal, non-commercial use.

Some rules in The Ninth Lamp and SSGMS use material from the SRD 5.2.1 by Wizards of the Coast LLC (https://www.dndbeyond.com/srd), licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/legalcode). That material stays under that license.
