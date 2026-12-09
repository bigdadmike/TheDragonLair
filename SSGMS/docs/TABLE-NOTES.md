# SSGMS Table: notes (v0.6, Gandor, 2026-12-07)
Owner 19:42-19:46: put the suite where everyone can launch it, and let the tools push and pull. Built tonight: the first working pipe.

## What is here
- `ssgms_table.py` + `Start-Table.cmd`: the DM's computer as the table server. Python 3.8+, no installs, no internet. Serves the tools in this folder and keeps the shared files in `table\`.
- `SSGMS_Table.html`: one page, three roles.
  - DM: the scene clock (turns, a line a turn), the party's hit points live, every player's rolls as they make them, tonight's places and people, Publish the party.
  - Player (phone is fine): pick your hero, hit points, tap a skill or save to roll with the right bonus, Normal / Advantage / Disadvantage.
  - Table screen: the clock, the party and the rolls, big, for a TV.
- `SSGMS_Journey_Forge.html` v0.7: **Send tonight to the table** (places, read-aloud, DM notes, fights with numbers, people, the clock) and **Save battlemaps for a VTT**.

## New in v0.2 (owner 19:56 "ok go")
- **Attacks with rolled damage.** A player's attacks (from the Party Tracker sheet) are buttons: tap one and it rolls to hit, then the damage dice (2d6+3, shown die by die). A natural 20 doubles the dice.
- **Help.** A player picks an ally under "Help an ally"; that ally's next roll is made with advantage, says who helped, and the help is spent.
- **Call for a roll** (DM): pick a skill or save and a DC. Every player gets a Roll button on their page. The DM sees who made it, who has not rolled, and the group-check result (at least half). The DC is not shown to players.
- **End of the night** (DM): the clock's lines become a paragraph you can change, Copy, or Send to the Campaign Tracker log. Send writes one line into the live campaign in this browser (the Tracker's own shape: day, text, place), keeps it as `ssgms_night`, and puts `night.json` on the table.

## How to run a table
1. Double-click `Start-Table.cmd`. It prints an address and a four-digit table code.
2. Everybody on the same Wi-Fi opens the address. The page asks for the code before it shows anything.
3. DM: Journey Forge (from that address), make the adventure, Send tonight to the table. Then SSGMS Table, DM, Publish the party, Start the clock.

## The files (one per writer, so nobody overwrites anybody)
| file | written by | holds |
|---|---|---|
| `table.json` | the DM's Table page | clock {name,total,now}, lines [{turn,text,at}] |
| `party.json` | the DM (Publish) | chars [{id,name,cls,level,ac,hp,max,abil,skillProf,saveProf,initBonus}] |
| `pc-<id>.json` | that player | hp, max, last roll, last 12 rolls |
| `tonight.json` | Journey Forge | title, clock, places[], people[], rumours |
`SSGMSLink` (in the Table page) is the whole put / get layer: `put(name,obj)`, `get(name)`, `list()`. Over http it talks to the server; from a file it can use a picked folder (Chrome / Edge) for the synced-folder way.

## For a D&D Beyond Maps game (or any VTT that takes pictures)
Save battlemaps for a VTT gives: each battlemap as a PNG with no tokens, starting exactly on a grid corner, 70 pixels a square (the file name has the square count); a round token PNG for each kind of foe and one for the party; a notes file with the numbers. Beyond Maps takes jpg, png and webp, and is lined up by eye in its scaling step. It has no import for monsters or encounters: the numbers have to be typed into a home-made monster there. Hosting a Maps game needs their Master Tier.

## Two codes (v0.4, after NetRunner's review of 20:33)
- The server prints a four-digit TABLE code (say it aloud) and a six-digit DM code (keep it).
- A player's code can read the table and write that player's own `pc-<id>.json`. Only the DM code can write `table`, `party`, `tonight` and `night`. The DM's page asks for it the first time it has to.
- The server now serves only top-level `.html` pages; no `.txt`, no names with a colon, no Windows device names (con, nul, com1...); a silent connection is dropped after 15 seconds; a client that leaves mid-answer no longer prints an error in the DM's window.
- Opened as a file, the Table page shows the adventure the Journey Forge kept in this browser.

## Seats (v0.5) and the house look (v0.6), 2026-12-08
- A hero belongs to the device that sat down as that hero. Another device sees "taken" in the list and is refused. The DM's party list has **Free seat** beside a seated hero; a seat also frees itself 12 hours after its last change. This is the page's rule, not the server's: a player's code can still write any `pc-` file by hand.
- Dark / Light is now the suite's shared switch (key `ssgms_dark`), the same one the Map Forge, Tracker, Journey Forge and Card Forge use.

## Known limits
- Saved data belongs to the address. Tools opened from the server address do not see what was saved when the same tool was opened as a file. Move it across once with each tool's Save / Load.
- Publish the party reads the Party Tracker saved in the DM's browser at this address; if there is none it asks the Party Tracker page for the heroes it opens with.
- The Party Tracker and the Shield do not talk to the table yet. Hit points and rolls made on the Table page do not change the Party Tracker sheet. That wiring is next.
- The table code (v0.3, after NetRunner's first read): everything under /table/ needs it, reading too; eight wrong codes from one device and that device waits five minutes; a table holds at most 64 files of 1 MB. The pages themselves are served to anyone on the Wi-Fi. It is still a house-Wi-Fi tool: the code travels in the clear.
- Updates arrive within about two seconds (four in a synced folder, plus the sync).

## Tested / not tested
Tested in headless Chromium against the real server (v0.2: a helped attack with advantage and rolled damage, the help spent after one roll; a Stealth call with two of four rolled; the night line read back in the Campaign Tracker's Log tab; the dice reader on 2d6+3, a critical 1d10, 1d4-1, 3d6 and a flat 5): Journey Forge send and VTT save; DM publish, clock, a line; a phone-sized player picking Torin, rolling Athletics (+5), losing 5 hit points; the DM and the table screen showing both within the poll; a wrong code refused (403); the server will not hand out its own script or anything outside the folder.
NOT tested: Windows, `Start-Table.cmd`, the Windows firewall prompt, a real phone on real Wi-Fi, the synced-folder way (the folder picker cannot be driven headless), more than two people at once, D&D Beyond Maps itself.
