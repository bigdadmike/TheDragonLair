# SSGMS Journey Forge: notes (Gandor, 2026-12-07, v0.6, md5 1dedc241)

One file, offline, no libraries: `SSGMS_Journey_Forge.html`. Built on the owner's word of 18:05 and 18:25 (12-07). Every word and table is our own.

## The ten tabs
| Tab | What it gives |
|---|---|
| Adventure | Eight kinds above ground (trek, hunt, siege, fair, mystery, escort, wreck, rescue). A whole module and its player scroll: hooks, rumours true on the map, a clock, a map and a player map, keyed places with read-aloud, who is there with numbers and a measured difficulty word, a battlemap for every fight, treasure, three endings, threads, the people. |
| Journey | Up to three legs by country and miles; on foot, mounted or with a cart. Day by day: a line to read, weather that carries on, miles, the DC to keep the way, food, camp, meetings by day and night. |
| Weather | Thirty days for a season and a country. |
| Meetings | Day and night tables for one kind of country, scaled to the party. |
| People | Five lines each, tied to one another. |
| Beasts | Thirty-two creatures by rank with their numbers, and what is fair for this party. |
| The year | Our calendar: twelve months, a festival in each, a dated event in each town. |
| Going under | Light in hours, noise, the place's own clock, hazards, climbing and digging, what moved in behind. Five kinds of place. |
| Handouts | Eight kinds of scrap with the truth for the DM; prints without the DM lines. |
| Tonight | A run sheet: the adventure cut to the hours you have. |

## Functions another tool can lift (plain, no page in them)
`RNG`, `Cast` and `personHtml`, `stats(rank)`, `COST`, `FAIRHEAD`, `HARDHEAD`, `wordFor`, `group`, `oneBeast`, `BEASTS`, `Weather`, `TERR`, `MODE`, `MEET`, `HAZ`, `meeting`, `battlemap`, `stripMap`, `sitePlan`, `wizard`.

## Rules in it
- A fight's word comes from points: a creature costs by rank (1, 2, 3, 4, 6, 8, 11, 16, 23, 32, 45); FAIR and HARD lines a head by level are in the review, section 5.1.
- A meeting on the road: by day on a 1 or 2 on a d6, by night on a 1. Measured over 1,102 days: 0.50 a day. None twice in a journey.
- The wandering wizard (Mad Milange): at most once a journey; in 18 journeys of 120.
- No two people in one adventure share a trade, want, fear, secret or way of speaking.

## Checked
- 384 adventures (8 kinds x 4 levels x 6 countries x 2 seeds) and 12 runs of each other tab in headless Chromium: no page error, no "undefined".
- Read as a DM: the trek, the siege, the fair's DM notes, the mystery's suspects, the escort, the rescue, the wreck's DM notes, the hunt, ten days of a journey, three months of a year, the ruin kit, five handouts, one run sheet.
- Printing to PDF: a whole adventure is five pages; "scroll only" prints only the scroll.

## Not checked
- Windows, a real mouse, a real printer; the JSON file.
- The caves, crypt, mine and cellars kits read whole; months 4 to 12 of a year.
- Nothing here is simmed except the encounter budget. The light, noise, digging, travel and weather numbers are first numbers for a table to try.
- It does not yet hand anything to the Campaign Tracker.
