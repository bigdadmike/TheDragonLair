# What donjon offers, and where SSGMS stands (Doc, 2026-12-07; owner: "lets fully explore Donjon, it is a wealth for us")

Read from donjon.bin.sh's own pages on 2026-12-07 (the index, the 5.5 dungeon form, the town, world and inn forms).
This is a checklist of FUNCTIONS to have in our own tools, in our own code, words and tables. Nothing is copied from it.
I read the forms, not the generated output of every tool: where a line says "not read", I did not open that tool.

## The owner's map rule (12-07 17:20)
- HEX: world maps and towns.
- SQUARE: dungeons, inns, shrines, temples and every other place with a roof or a ceiling.

## 1. Maps
| donjon tool | Its options (as read) | SSGMS Map Forge v0.1 |
|---|---|---|
| Random Dungeon Generator (one per rules set) | name, level, party size, motif (abandoned, monstrous, undead, vermin, aquatic, arcane, fire, cold ...), seed, dungeon size (Fine to Colossal, custom), room layout (sparse, scattered, dense, symmetric), room size, polymorph rooms, doors (none, basic, secure, standard, deathtrap), corridors (labyrinth, errant, straight), remove dead ends, stairs, peripheral egress, map style (standard, classic, crosshatch, graph paper, parchment, marble, sandstone, slate, aquatic, infernal, glacial, wooden ...), grid (none, square, hex). Downloads: map, player map without secrets or labels, print-scaled map, HTML, PDF, JSON. | BUILT: all of those options except polymorph (non-rectangular) rooms and custom size; five styles; PNG, player PNG, JSON, print. Room key with contents by level, party and motif, and a battlemap for any room. NOT YET: PDF, round and cave rooms, wandering monster table, a level above and below that line up at the stairs. |
| Five Room Dungeon Generator | not read | NOT YET: a five-room adventure outline (entrance and guardian, puzzle, setback, climax, reward) tied to a small map. |
| The Endless Oubliette | not read | NOT YET. |
| Random Inn Generator | type (poor, common, good), patrons (townsfolk, adventurers). Output: location, description, innkeeper, menu, patrons, rumours. No map. | BUILT, with a square-grid floor plan as well: keeper, quality and prices, menu, patrons, rumours. Also tavern, shrine, temple, keep, shop. |
| Random Town Generator | name, environment (arctic, desert, forest, grassland, mountain, subterranean), topography (inland, coastal, island), river, size (thorp to metropolis), walled, label map, race, culture (many). | BUILT on HEXES: all of those but race and culture. Districts, walls and gates, roads, river, docks, numbered places with keepers. NOT YET: names by culture, a shop list with stock, population by trade. |
| Fantasy World Generator | name, seed, % water, % ice, map style (atlas, antique), font, geography, rivers, cities and castles, hex grid, labels. | BUILT on HEXES: all but the fonts. Terrain marks, coasts, rivers downhill to the sea, roads between towns, cities, towns, castles, ruins. NOT YET: political borders, region names, zoom into one hex. |
| Fractal World Generator, Treasure Map Generator | not read | NOT YET. |

## 2. Generators with no map (all NOT YET in Map Forge; some exist in Campaign Forge - to be checked one by one)
- Names: fantasy names by culture; a Markov name maker.
- Random Generator (per rules set): a bank of small tables (NPCs, books, traps, potions, rumours, plots ...). Not read item by item.
- Random Adventure Generator; My Random Campaign.
- Random Encounter Generator and Encounter Size Calculator; Initiative Tracker; XP Calculator.
- Random Treasure Generator; Random Magic Shop Generator.
- Fantasy Calendar Generator; Random Weather Generator; Medieval Demographics Calculator.
- Quick Reference, Spell Sheet, Monster List, Magic Items (rules reference: ours must come from the SRD we are licensed to use).
- Science fiction: star system and world generators, names. (Starfall and Altered Horizon could use our own.)

## 3. Next, in my order
1. Play the Map Forge by hand in a real browser and fix what looks wrong (it has only been driven by script so far).
2. Dungeons: round and cave rooms; stacked levels; wandering monsters; PDF.
3. Buildings: better floor plans (the inn's back rooms are plain boxes), an upper floor and a cellar.
4. Towns: culture names, shops with stock, a click on a numbered place that opens its square-grid interior.
5. Worlds: borders and region names; a click on a town hex that opens its hex town; a click on a ruin that opens its dungeon.
6. Wire it to Campaign Forge and the DM Shield (the JSON it saves is the bridge), and make one shared file of the five tracker copies.

## Update 12-07 17:45 (Doc)
- Map Forge v0.3: Module tab (hook, rumours, DM map, wandering table, every room with read-aloud / DM note / encounter / treasure / ways on, ending, campaign threads, and the player scroll with a secrets-free map). Town tab now has shops with stock and prices, people with wants and secrets, rumours, a road table. Campaign tab: hex world, every town populated, powers, adventures at each ruin (each opens as a module), d20 road table.
- SSGMS_Campaign_Tracker.html v0.1: takes the campaign; days, weather, travel by hex distance, the world moves by itself (powers, people, prices, threads), attitudes, notes, log, save/load file.
- DM Shield: "Create Module + Player Scroll (one step)" and piecemeal buttons open the Map Forge. The old text module is kept as "Classic text module".
- Not done yet: module inside the DM Shield's own combat deploy; round rooms and caves; stacked levels; treasure by the book; one file for the five tracker copies; hand play on Windows.
