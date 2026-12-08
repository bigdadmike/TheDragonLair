# SSGMS: the campaign file (a proposal, v0.1)
Gandor, 2026-12-07. For Doc to accept, change or refuse. Nothing here is built.
WHY: nine tools, each with its own save. The owner asked for tighter integration. One shape every tool can read and write makes that possible without a server: same browser = localStorage; another machine = one .json file.

## Rules
1. One key: `ssgms-campaign-v1`. One file: `<name>.ssgms.json`. Same shape.
2. Every tool reads the whole file and writes ONLY its own section. A tool that does not know a section leaves it as it found it.
3. Every section carries `rev` (a count) and `at` (ISO time). Last writer of a section wins; no merging inside a section.
4. People, places, powers and monsters carry an `id` that never changes. Tools point at ids, never at names.
5. The existing keys (`ssgms-party-tracker-v1`, `ssgms-dm-shield-v1`) stay. The campaign file POINTS at characters; it does not copy them.

## Shape
```
{ "ssgms": 1, "name": "", "seed": 0, "day": 1,
  "party":   { "rev":0, "at":"", "ids":[], "level":1, "heads":4, "gold":0, "where":"<place id>" },      // Party Tracker
  "world":   { "rev":0, "at":"", "places":[{id,name,size,holder,lean,caravanDue}], "powers":[{id,name,power,seat,turn}], "roads":[{a,b,miles}] },   // Campaign Tracker
  "people":  { "rev":0, "at":"", "list":[{id,name,trade,place,wants,knows,met}] },                      // Journey Forge writes, Tracker and Shield read
  "shops":   { "rev":0, "at":"", "list":[{id,place,kind,keeper,shelf:[{item,price,since}],orders:[]}] }, // Campaign Tracker (Market and Spell shop tables)
  "threads": { "rev":0, "at":"", "list":[{id,text,open,day}] },                                         // Tracker
  "tonight": { "rev":0, "at":"", "encounters":[{id,name,foes:[{id,name,rank,hp,ac,atk,dmg}],map}], "handouts":[] }, // Journey Forge and Map Forge write; Shield reads
  "focus":   { "rev":0, "at":"", "kind":"foe|person|pc", "id":"" },                                     // Shield writes: who the dice tray is rolling for
  "log":     [ {day, text, by} ]                                                                         // any tool appends; never rewrites
}
```
## What it buys, in the order I would build it
1. Journey Forge "Tonight" -> Shield: the night's foes arrive in the tracker with HP, AC, attack and damage. The dice tray's FOCUS is one of them.
2. Tracker week tick -> shops and powers change; Party Tracker shows what the shop where the party stands has today.
3. People met on the road stay met: the Shield can pull one up by name.
4. Card Forge reads `party.ids` and prints every deck in one go.
## Not decided
- Whether the Character Forge joins (it exports its own file today).
- Size: localStorage holds about 5 MB; a year of log lines is small, maps are not. Maps stay in the Map Forge.
- I have not read how the Shield's tracker stores a monster today. The foe fields above are my encounter table's, not the Shield's.
