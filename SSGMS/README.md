# SSGMS: Simulacrum Studios GM Suite

Open `SSGMS_Start.html`. Every tool is an offline HTML file. (As of 2026-12-21.)

- `ssgms_suite.js` puts the same bar on every tool, opens each tool in its own browser tab (and goes back to that tab if it is already open), and keeps one dark or light setting for the whole suite. Keep it beside the tools. A tool copied out on its own still works, with its own header.
- `ssgms_save.js` is used by the Start page: one backup file of every tool's saves, and the party and campaign as a spreadsheet (.xlsx) to edit in Google Sheets or Excel and load back. The Start page shows every change and asks before it makes them. Saves stay in the browser; nothing is sent anywhere.
- `img/` holds the Start page's pictures of the tools.

## For the DM
- `SSGMS_DM_Shield.html`: combat tracker, offline beasts, the Focus tray, notes, campaign tools.
- `SSGMS_Map_Forge.html`: square-grid dungeons and buildings, hex towns and worlds, a whole module with its player scroll in one step, campaigns.
- `SSGMS_Journey_Forge.html`: adventures above ground, travel, weather, meetings, people, beasts (Gandor).
- `SSGMS_Campaign_Tracker.html`: runs the living campaign day by day.
- `SSGMS_Campaign_Forge.html`: the first world and book generator.
- `SSGMS_Table.html` with `Start-Table.cmd` and `ssgms_table.py`: the DM's computer as a table server for players' phones and a TV (Gandor; read `docs\TABLE-NOTES.md`).

## For players
- `SSGMS_Character_Forge.html`: make a character.
- `SSGMS_Party_Tracker.html`: the party's sheets; Look Up Anything; Cards.
- `SSGMS_Card_Forge.html`: spell, item and attack cards from a character (Gandor).
- `SSGMS_Player_Scroll*.html` and the four `<Name>_Tracker.html` files: handouts and single-character sheets for the sample party.

## Folders
- `docs\`: Gandor's review, rulings and sims, the walkthrough, the campaign-file proposal, the generator catalogue.
- `_Delete\`: superseded files and leftovers, kept for the owner to review and delete. Nothing in it is used.

## Not checked
None of this has been run by hand in a real browser on Windows. Script-tested in headless Chromium.

## Rules and licence
Rules basis: SRD 5.2.1.

This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
