#!/usr/bin/env python3
r"""
grindline3d.py — GRINDLINE 0.6.1 (P0 GEM-55 Board-Game 3D UI + P0 GEM-56 Engine Hooks + P0 GEM-57 Words)
Cards: P0 GEM-55 + P1 GEM-24 + P1 GEM-23 + P0 GEM-18 + P0 GEM-15 + P1 GEM-43 | Owner: Lift (Antigravity), built on Coro's (Gemini) M1–M12, Anvil's 0.6.1 GEM-56 engine & Archimedes' GEM-57 words | Date: 2026-12-18

0.6.1 Board-Game 3D UI Suite (Lift — Antigravity, P0 GEM-55 on engine_0.6.1 + words_0.6.1 + build_0.6.0_3d_gem24):
- GEM-55.1 (Real Clickable Buttons & Structured Framed Modals — 0.6.1 Items 1, 2, 5): Replaces raw terminal text dumps
  with Prism GEM-16 framed 3-section windows backed by Anvil's gp.current_menu() and Archimedes' GEM-57 text kit
  (shops, events, Heart dilemmas, Barnaby, Herald counters, packs, commute/interview rolls, end-of-week, help), using
  clickable Action · Cost · Effect buttons with [key] hints, green gains, red losses, disabled reasons, and zero '!'.
- GEM-55.2 (Live Rival Turn Replay + Skip / Speed — 0.6.1 Item 3): Replays each rival's weekly turns chronologically
  from gp.week_events(seat, week) after You end your week: standees walk square-by-square, played cards pop face-up
  and readable, one-line captions narrate purchases/moves/promotions, skippable via Skip [Space] or 1x/2x/Instant [V].
- GEM-55.3 (Stat Sheets for Everyone + Colored 0–100 Stat Meters — 0.6.1 Items 4 & 8): Replaces top-bar stat chips
  with a clean Stat Panel holding headline Tier/Job/Cash above 5 colored meter bars (Bankroll, Clout, Credentials, Joy,
  Hours) with icons, promotion target ticks, and animated weekly delta arrows. Clicking any 3D standee, standings seat,
  or pressing Tab opens a full 3-section Stat Sheet (Meters, Gear & Holdings + Herald effect + hand count, Last 3 Plays).
- GEM-55.4 (Visible d6 Commute Roll, Square-by-Square Walk & Own-Dice Support — 0.6.1 Item 6): Splits commute into
  Roll Commute (or own-dice 1–6 entry chosen at game start) -> big d6 display -> square-by-square walk with camera
  follow, lit passed squares, and shortcut/movement-card hops before landing panels open.
- GEM-55.5 (Click-to-Select Card Inspection + Flavor & Effect Faces — 0.6.1 Item 7 + Doc2 GEM-23 Polish): Clicking or
  hovering a tray card only selects and enlarges it; playing requires clicking Play Card [Enter] on the enlarged card.
  Card faces & inspector show cost icons, green/red effect line, italic GEM-57 flavor text, and exact disabled reasons.

0.6.0 3D Deck Viewer, Turn Speed & Crosstown Herald Finale (Lift — Antigravity, P1 GEM-24 on build_0.6.0_gem19 + build_0.6.0_3d_gem23):
- GEM-24.1 (Clickable Deck & Discard Counts + Framed Sorted-List Modal): Adds clickable `Deck (N)` and `Disc (M)` pills
  in the bottom card tray/dock (plus `[` / `]` hotkeys and clicking the draw-pile stack). Opening either displays a
  framed sorted-list modal (`pile_modal_root`) grouped by Clutter / Counters & Rival / Movement / Signature & Perks /
  Core & Work and sorted alphabetically with draw order hidden and zero RNG touches.
- GEM-24.2 (Top-Bar Turn Speed Toggle `1x / 2x / Instant` + Compact "What Rivals Did" Summary Card): Adds a top-bar
  `Speed: 1x / 2x / Instant [V]` toggle (`--turn-speed`) controlling standee glide, camera transitions, and animation
  timings, paired with a top-bar `What Rivals Did [R]` button and framed top-right summary card built from real
  start-vs-end-of-week state diffs (zero RNG touch, zero engine edits).
- GEM-24.3 (End-of-Season Crosstown Herald Front Page + Play Again / Replay Same Seed): Replaces the plain finale modal
  with a full broadsheet Crosstown Herald Front Page matching Quill's `GEM-13` Crosstown Paper look (`#f6f0e1` newsprint,
  district accent bar, double-rule masthead, dateline, 2-column chronicle + Standings & Roz Ticker boxes, CTSE closing tape)
  with working `Play Again (New Seed) [N]` and `Replay Same Seed [R]` in-process season restarts, plus Anvil's `GEM-52`
  `_capture_herald_snapshot()` `saved_lines` alignment.

0.6.0 3D Cut-In Upgrades (Lift — Antigravity, P1 GEM-23 + Archimedes GEM-44 words on passed build_0.6.0_3d):
- GEM-23.1 (Framed "INCOMING!" Rival Cut-In Modal): Pops a Prism GEM-16 framed kawaii comic cut-in panel (`cutin_root`)
  whenever a rival aims an attack/deal card at You, featuring rival standee portrait, speed-line comic backdrop,
  Archimedes' voice-passed `grindline_cutins.json` (`GRL_cutin-quips_ARCHIMEDES_v1.json`) + `grindline_voice_hd.json`
  1-line quips, and full card impact summary.
- GEM-23.2 (Glowing "SLAM COUNTER CARD" Reaction CTA): Whenever You hold 1+ live Reaction counters (`HR Was CC'd`,
  `Reply-All Back`, `Not Today`, `Out of Office`), surfaces pulsing emerald/gold glowing `"SLAM COUNTER CARD"` buttons
  (`[1..4]` or click) with Reaction card thumbnails and slam toast/reaction popups, plus `"Take the Hit [Enter / Esc]"`.
- GEM-23.3 (Barnaby Quill "PURVEYOR ON THE CORNER" Cut-In + `--bot` Auto-Dismiss): Pops Barnaby's kawaii cutout
  cut-in when Barnaby arrives on/adjacent to Your stop (with his 5 suitcase deals wired directly to `[1..5]` buttons and
  `"Walk On [Enter]"`), auto-dismisses cleanly in `--bot` mode (zero RNG touch, 100% parity), and adds `--shot-cutin` /
  `--shot-barnaby` screenshot flags (also bundled in `--shot-suite`).

0.6.0 3D Upgrades (Lift — Antigravity, layering M13 UI polish & full P0 GEM-18 Herald 3D onto Anvil's GEM-37 0.6.0 engine):
- GEM-18.1 (Framed Crosstown Herald Broadsheet Panel): Dedicated newspaper panel (`herald_paper_root`) slides onto the table
  at Monday open (`Fold the Paper [Enter]`) using the shared `grindline_news.py` rules module (`--no-news` / `--legacy-053`
  keep 100% parity with `grindline_play.py` / `0.5.3`). Shows masthead, category emblem, headline, dek, exact effect summary,
  duration carry-over (`Still Running`), and emerald `COUNTER SAVED YOU` protection callouts when an owned counter blocks negatives.
- GEM-18.2 (Persistent Top-Bar Herald Icon + Detailed Hover Tooltip): Displays a kawaii newspaper icon badge in the top bar
  while active headlines last (with active count & shield indicator; click or press `N` anytime during play to re-read the paper).
  Hovering the top-bar icon or the Ticker's `HERALD:` band opens a framed tooltip explaining every active change & your net mods.
- GEM-18.3 (M13 UI Polish Preserved): Clean emerald `Play Card [Enter]` & amber `End Week` pills (zero baked sprite overlap),
  15/15 Prism GEM-16 9-slice UI kit, kawaii standees, billboarded & HUD-clamped street plaques, fast sticker chroma-keying,
  and chained headless `xvfb` multi-shot capture (`--shot-suite`, `--shot-herald`, `--shot-herald-tip`, `--shot-inspect N`).

Milestone 13 Upgrades (Lift — Antigravity, built on Coro's Passed M12; 0.5.3 seed parity preserved):
- M13.1 (Zero Button Text Collision & Crisp Play Card CTA): Dedicated emerald kawaii pill (`play_normal`) for Big Card
  Inspector's `Play Card [Enter]` and clean amber kawaii pills for dynamic `End Week [Space] (Xh left)` / modals so
  Prism's baked-in `"End Week"` bitmap never collides with UI text or labels Play Card as "End Week".
- M13.2 (Prism GEM-16 15/15 Auto-Loader + 9-Slice Framing): Maps all 15/15 `Drops/Art/GRINDLINE/ui/*.png` assets
  (`frame_panel_large.png`, `frame_panel_small.png`, `card_tray_backing.png`, `big_card_highlight.png`, `icon_clock_hours.png`,
  etc.) and 9-slices square frames to target panel aspect ratios so corners stay crisp and `"Wk X/24"` has clean contrast.
- M13.3 (Kawaii Character Standees + Street Plaque Billboard & HUD Clamp + Zero U+25D0 Warnings): Paints distinct
  procedural kawaii standees for You, Tanner, Sloane, and Devon when external `ref_*.png` sheets are absent; billboards
  street plaques and hides plaques projecting into the top bar or bottom tray; replaces `U+25D0` with ASCII `*`; frames
  the open-tray hint bar in a cream pill.
- M13.4 (Fast Pre-Resize + Interior-Green Sticker Keyer & Bulletproof xvfb Shots): Resizes stickers to <=320px before
  chroma-keying (~10x faster startup) and keys interior bright-green holes (`sticker_doodle-donut.png`). Steps Panda3D
  `taskMgr` + `window.update_aspect_ratio()` before and between screenshots so `--view street --shot ... --shot-hand ...`
  always captures full 2D HUD and distinct frames, plus adds `--shot-inspect <N>` (1-based tray slot).

Milestone 12 Upgrades (Folding P0 `GEM-15` + P1 `GEM-07` into One Single Clean Build on Passed M11 — Coro):
- M12.1 (Framed Kawaii Card Tray & Full-Hand Miniature Rack — `GEM-15` #1, #3, #4b):
  * The player's hand lives inside a dedicated framed kawaii tray along the bottom-left/center (`UI_LEFT .. UI_RIGHT - 0.252`),
    never overlapping the framed `8-MAP` minimap or the 4-state `End Week [Space]` button.
  * Cards in the tray are crisp miniatures showing art, bold title, hours cost, and `+$pay`/effect at a glance, including
    dimmed unplayable cards (`Not enough hours`, `Reaction`, `Movement`, `Cash short`) so your whole hand is visible.
- M12.2 (Procedural Kawaii Card Faces for All Non-PNG Cards — `GEM-07` #2):
  * Any card without an external `art/cards_kawaii/<id>.png` (`Industry Mixer`, `Burnout`, `Hangry`, `Overdue Bill`,
    `Chores`, `Counterfeit Watch`, `Sunday Reset`, `Coffee & Walk`, `Weekend Flip`, `Double Down`, `Margin Gamble`,
    Shop Items, Heart Promises, Dream Milestones) renders a cached `480x670` (`63:88`) Pillow-painted kawaii card face
    in Dexter's exact pastel-and-cream frame (hours clock, wrapped title, custom kawaii mascot art, rules box, stat chips).
- M12.3 (Hover / Arrow / `1-8` Highlight = Full-Size Readable Big Card Inspector — `GEM-15` #2):
  * Hovering a miniature card, stepping with `Left`/`Right` arrows, or pressing `1-8` lifts the full-size card above the tray
    with a golden highlight glow (`big_card_glow.png` or procedural aura) + a `>=20px` 1080p readable Rules & Stats card
    (big art, full rules text, exact computed pay, hours, tags, & unplayable reason). Click or `Enter` plays; `Esc` puts it back!
- M12.4 (Unified Kawaii 9-Slice Frames + `GEM-16` Auto-Loader + >=18px 1080p Typography — `GEM-15` #3, #4g):
  * Auto-loads Prism's `GEM-16` UI kit from `art/ui/` or `Drops/Art/GRINDLINE/ui/` (`top_bar.png`, `panel_large.png`,
    `panel_small.png`, `tray.png`, `card_tray_strip.png`, `btn_end_week_*.png`, `icon_*.png`, `big_card_glow.png`),
    backed by supersampled Pillow kawaii cream-parchment & warm-outline frames. Zero bare floating text; all text >=18px at 1080p.
- M12.5 (First-Time-Player QOL Suite — `GEM-15` #4a–4f & #5):
  * Hours Bar Ghost Fill (`#4a`): previews exact base + overtime hours (`+Burnout` warning) of the highlighted card.
  * End Week Unused-Hours Prompt (`#4c`): asks `'End with N hours unused?'` before wasting base hours.
  * Life Meter Tooltips (`#4d`): hovering Bankroll, Clout, Credentials, or Joy explains rules + `'This week: +N'` delta.
  * Fading Action Toast (`#4e`): `'What just happened'` pill banner after every played card, fading cleanly after 3.5s.
  * Smooth Camera Zoom, `[Home]` Button, & Hard Floor Clamp (`#4f`): camera never dips under the board.
- M12.6 (Mini-View Hover/Click-to-Zoom Tile Inspector & Clear `NORTHGATE` Banner — `GEM-07` #3, #4, #5):
  * Relocates Northgate park trees around the park perimeter so `'NORTHGATE'` is 100% unobstructed in `--view mini`,
    and adds cursor hover tile inspection + click-to-zoom on all 28 illustrated squares.

Milestone 11 Upgrades (Card `GEM-06`, built directly on M10):
- M11.1 (`board_mat_v02_nobuildings.png` Priority Mat Loader — 3D Pastel Buildings Only):
  * Loads `art/board_kawaii/board_mat_v02_nobuildings.png` first (also checks `Drops/Art/GRINDLINE/ref/`),
    keeping `board_mat_v01.png` as automatic fallback at the exact `43.0 x 27.75` world-unit scale centered on `(0, 0)`
    so our 28 sculpted pastel 3D kawaii miniatures & Grand Kawaii Station Clock Tower are the ONLY buildings on the table!
- M11.2 (28 Flat Rounded-Square Illustrated Board-Game Tiles on the Road — `square_<NN>.png` + `stop_<NN>.png` Fallback):
  * Each of the 28 spaces is now a `1.44 x 1.44u` flat rounded-square board-game tile lying cleanly on the Lazy-8 road
    (`>= 1.13u` of visible asphalt road & brass stripe between tiles, local road segments clamped under each tile footprint
    + slim district-trimmed tile wafer so uphill Midtown/Northgate road slopes never poke through or z-fight, and all 4
    rival standees standing flush on top of their tile at `ry + 0.086`).
  * Auto-loads Prism's (`GEM-05`) `art/board_kawaii/squares/square_<00..27>.png` (also checks `Drops/Art/GRINDLINE/squares/`)
    via Pillow `.convert('RGBA')` (seamlessly supporting JPEG-encoded `.png` files!) with a die-cut rounded-square corner
    alpha mask; when any `square_<NN>.png` is not yet on disk, wraps Dexter's `tiles/stop_<NN>.png` onto a matching
    rounded-square kawaii board-game tile card so all 28 spaces read as proper rounded-square board tiles right away!
- M11.3 (20 Seeded `#00FF00`-Chroma-Keyed Kawaii Stickers on Blank Mat Areas — `sticker_*.png` + Procedural Fallbacks):
  * Loads `art/board_kawaii/stickers/sticker_*.png` (and `Drops/Art/GRINDLINE/stickers/sticker_*.png`) with a JPEG-tolerant
    `#00FF00` border-flood + green-spill-removal chroma keyer, topped up by 22 procedural die-cut kawaii vinyl stickers
    (thick white border, espresso ink, cute critters, slogans & doodles) whenever fewer than 20 external stickers exist.
  * Scatters 20 flat decals across 22 mathematically verified blank-mat anchors (`>= 4.1u` clear of the road, tiles, pads,
    station, bay water, district banners, & copyright line), deterministically seeded via isolated `random.Random(SEED * 173 + 29)`
    with slight tabletop rotations (`-17°..+17°`) and zero impact on any game RNG!

Milestone 10 Fix (built directly on Passed M9):
- M10.1 (`_show_preview_hand_fan` Career Dict Key Fix — Fixes Doc 14:15 PT `KeyError: 'pay'`):
  * Reads `me_p.path['shift_pay']` (handling both per-tier list `[145, 225, ...]` and scalar fallback)
    and `me_p.path['shift_hours']` (via `gp.DECK.shift_hours(c, shift_h)` for shift cards and credential
    hours/tuition for study cards, touching zero RNG) so `--shot-hand` renders all 7 kawaii cards cleanly!

Milestone 9 Upgrades (built directly on M8, replacing all medieval voxel kit buildings with 28 bespoke 3D Kawaii Tabletop Miniatures):
- M9.1 (28 Bespoke 3D Kawaii Tabletop Buildings + Sculpted Coaster Bases + 3D Pitched Roof Meshes):
  * Every stop (`00..27`) stands on a beveled cream-stone & district-trimmed tabletop miniature coaster plinth
    (`1.58 x 1.30u`, grounded down to `y = -0.01` on hillside Midtown/Northgate pads so nothing floats).
  * Custom procedural 3D pitched roof `Mesh`es (`ROOF_EAVE_GABLE`, `ROOF_FRONT_PEDIMENT`, `ROOF_HIP_PYRAMID`) with
    outward unit normals + painted `192x192` scalloped terracotta clay tiles, royal slate-blue storybook shingles,
    verdigris seafoam-patina ribbed copper domes, and carnival striped canopies.
  * High-res `256x256` PIL-painted cel-outlined wrap-around walls (apricot brick, artisan half-timber, collegiate
    ashlar stone, neoclassical fluted marble, pastel sky-glass Art-Deco curtain walls, sunlit coastal villas) paired
    with 28 unique road-facing kawaii front-facade paintings (stop-reactive eye/blush/mouth expressions, arched
    doorways, shop windows, flower pots, and bespoke 3D tabletop rooftop & porch accents).
  * Warm tabletop bounce-light (`glow = 0.44` on `kit_light.SHADER`) so pastel walls and pitched roofs take warm
    directional lamp shading while staying bright and inviting on shaded sides.
  * Optional CLI overrides: auto-loads `art/board_kawaii/buildings/bldg_<00..27>.png` if Dexter drops custom facade art;
    `--flat-mat` hides 3D pad buildings for a bare-mat view; `--voxel-buildings` restores legacy M4 voxel blocks.
- M9.2 (Redone Kawaii Grand Crosstown Station & `7.4u` 4-Faced Clock Tower + Matching Loop Scenery):
  * Replaces `k_lamp_house` at `(0, 0.02, -2.85)` with a cream-limestone, terracotta & metro-brass Grand Kawaii
    Station Hall (welcoming station-master kawaii face, arched golden windows, Dexter's `clock_dial.png` on all 4
    belfry faces, and a steep royal-slate & gold pitched pyramid spire rising to `7.5u`).
  * Replaces loop infill with matching kawaii 3D tabletop accents that leave Dexter's bay & banner unobstructed:
    pastel puffball park trees in Northgate, 3D pastel sailboats + bobbing golden 3D harbor ducks in Harborline Bay,
    2 pitched-roof terracotta courtyard cottages + pastel laundry line in Southside, and warm cream-sandstone retaining
    walls under Midtown's `+0.85y` climb.
- M9.3 (Cream-Parchment & Brass Storefront Ribbon Signs — Crisp at Street Level, Auto-Hidden in `--view mini`):
  * Replaces black floating signbars with warm cream-parchment (`#FFFDF7`) & district-ribbon storefront plaques in
    street view (`dist <= 28u`), automatically hiding them in `--view mini` so miniature overview displays pure
    sculpted 3D rooftops, stop medallions, and rival standee beacons.

Milestone 8 Upgrades (built directly on Passed M7, addressing all 4 of Doc's 13:05 PT look notes):
- M8.a (Unified Kawaii Tabletop Style — No Dark Voxel Blocks Fighting Dexter's Pastel Mat):
  * Whenever Dexter's `board_mat_v01.png` loads (`BOARD_MAT_TEX is not None`, unless `--voxel-buildings` is passed):
    - Hides the 28 dark voxel kit pad buildings, floating black pad signbars, and dark grey sidewalk spurs so Dexter's
      painted kawaii faced buildings on every pad read cleanly with zero visual clash!
    - Hides the `9.8 x 4.8` dark charcoal Midtown granite block (`rgb(40,48,60)`) + its 3 dark towers, the Southside
      voxel rowhouses, the stone well, and the dark harbour wall/pier slab that sat over Dexter's painted bay & pads.
    - Keeps the 3D raised Lazy-8 road & brass viaduct overpass, the 28 kawaii stop medallions, the 3D Northgate trees,
      the 3D bobbing Harborline boats, the warm streetlamps, deed ownership flags (on a slim brass pin when owned),
      and the `7.4u` Crosstown Station & 4-Faced Clock Tower (`clock_dial.png`)!
- M8.b (Clean Stop Medallions — No Road Centre Stripe Cutting Across `#16` or Any Stop Disc):
  * Skips spawning the brass road centre stripe within `0.92u` of any stop center AND raises the stop medallion quad
    to `ry + 0.082` (above the `ym + 0.065` stripe top and `ym + 0.050` asphalt top) so `#00..#27` never get bisected!
- M8.c (Confirmed Zero Hard-Coded Stock Tickers + Self-Proving Startup Print):
  * Zero `CTIX` or `BYTC` literals exist anywhere in executable code — tickers come 100% from `grindline_data.json`
    `DATA["stocks"]` and live `prices`. Prints `[grindline3d] Tickers (from data): ...` during `--bot` / `--shot`.
- M8.d (`--shot-hand` Headless Card-Fan Verification Mode):
  * Supports `--shot-hand <file.png>` (standalone or alongside `--shot <board.png>`) AND boolean `--shot-hand`
    (with `--shot <file.png>`), plus optional `--shot-cards id1,id2,...`: renders a full 7-card kawaii hand fan
    from the player's live season cards (`art/cards_kawaii/<id>.png` + `card_back.png` draw stack) with zero RNG touch!

Milestone 7 Upgrades (built directly on M6, which PASSED all 0.5.3 seed-parity, frame-0 beacon, & Ticker checks):
- M7.1 (Wired All 181 of Dexter's `art/cards_kawaii/` & `art/board_kawaii/` Assets — Fixes Doc's 12:40 PT Art-Path Gap):
  1) `art/cards_kawaii/<card_id>.png` (`744x1039` full painted kawaii cards, NO `card_` prefix required!) and
     `art/cards_kawaii/card_back.png` (also keeps `art/cards/` fallback): rendered as full-bleed `63:88` poker-aspect
     tabletop cards in the bottom hand fan with bilinear mipmap filtering so Dexter's pastel frames, mascot faces,
     hours clocks, rules text, and stat chips read razor-sharp, topped only by a slim `[1]..[7]` hotkey + live `$pay/OT` pill!
  2) `art/board_kawaii/board_mat_v01.png` (`3440x2220`, `80 px/u` = exact `43.0 x 27.75` world units centered on `(0, 0)`):
     mapped onto a dedicated horizontal tabletop mat quad (`scale=(43.0, 27.75)`, framed by a `45.2 x 29.8` walnut & brass
     plinth, with automatic North/South quadrant orientation check against Southside rust-orange vs. Northgate park green),
     suppressing the 3 flat ground-slab cubes when present so Dexter's painted kawaii ducks, bay, park paths, and pads show!
  3) `art/board_kawaii/tiles/stop_00.png .. stop_27.png` (`256x256` kawaii stop medallions) mapped directly onto all 28
     camera-upright (`rotation_z=0`) roadbed stop tiles!
  4) `art/board_kawaii/clock_dial.png` (`512x512` painted tower clock face) mapped onto all 4 faces of the `7.4u`
     Crosstown Station Clock Tower!
- M7.2 (Removed Hard-Coded `CTIX` / `BYTC` Ticker Filter — Doc & Paralegal 12:45 PT Legal Screen):
  * `ctse_txt` initial text and `refresh_board_and_hud()` now iterate `prices.items()` dynamically from `grindline_data.json`
    instead of filtering against `("CTIX", "BECO", "MDLP", "CLBX", "BYTC")`, so Shakespeare/Gandor's legal-clean renames
    (`XTWN`, `CRSC` / CrossCoin, and `"Calendar Jigsaw"`) flow straight onto the 3D HUD with zero hard-coded tickers!
- M7.3 (Startup Kawaii Asset Audit Line in `--bot` / `--shot`):
  * Prints `[grindline3d] Kawaii Art: cards=<N> back=<bool> mat=<bool> stops=<N>/28 dial=<bool>` so Doc can verify all
    assets loaded at a glance in headless runs.

Milestone 6 Upgrades (built directly on M5-053):
- M6.1 (Exact 0.5.3 Text-Game Seed Parity — Fixes Doc's 12:40 PT $223 Sloane Cash Diff):
  1) Loads `grindline_voice_hd.json` into `DECK.V` and `HEART.V` identically to `grindline_play.main()`,
     AND resets `VUSED`/`SEEN`/`VHD_USED` at season start so 0.5.3's season-wide no-repeat voice picker
     consumes the exact same `DECK.rng` calls during `DECK.vl(...)` aimed/salesman lines as the text game!
  2) Resets `gp.TUNE` cleanly and calls `gp.apply_deck_tuning(data, DIFF_CHOICE)` (with 0.5.1/0.5.2 fallback).
  3) Keeps `ticker_close` RNG-neutral in `--bot` mode (skips `news_for` during `--bot` while `PLAY["auto"]` is True,
     matching `grindline_play.ticker_close` early-return so `VRNG` / `DECK.rng` never drift on any seed).
- M6.2 (Always-Live Miniature Beacons from Frame 0 — Fixes Doc's 12:40 PT Item 4):
  * `CAM` is initialized before `Standee3D` creation, `apply_mini_visuals()` runs on `__init__`, every `update()`,
    every `refresh_board_and_hud()`, and inside `_take_shot()`, with bold unlit beacon poles + `0.95u` white-rimmed
    colored beacon discs at `y = 3.10` + enlarged `1.65 x 0.40` overhead nameplates at `y = 3.85` so all 4 seats +
    Barnaby are impossible to miss when starting directly in `--view mini`.
- M6.3 (Lighter Street-View Ticker Backdrop — Doc's 12:40 PT Item 3):
  * Newsprint backdrop alpha softened further (`136 -> 96`, subtle cool cream-wash) with crisp dark ink text so
    the street-level 3D town reads clearly right through the panel.
- M6.4 (Zero-Code Auto-Discovery for Dexter's Anime/Kawaii Card & Board Art Updates):
  * Automatically discovers and hot-loads Dexter's new anime/kawaii assets from `art/`, `art/cards/`,
    `art/board/`, and `art/tokens/` whenever present (with graceful fallback to procedural/kit art):
    - Card art & frames: `art/cards/card_<id>.png`, `art/cards/type_<type>.png`, `art/cards/frame_<rarity>.png`,
      and `art/cards/card_back.png` (renders illustrated anime/kawaii card portraits & frames in the bottom hand fan!),
    - Board & stop art: `art/board/board_mat.png` / `plinth_mat.png` (tabletop mat texture), `art/board/stop_<idx:02d>.png`
      or `tile_<kind>.png` (custom kawaii stop tiles), `art/board/district_<name>.png` (district emblems),
      `art/ref_barnaby.png` / `ref_purveyor.png` (custom Barnaby standee), and `art/tokens/token_react_*.png`
      (kawaii manga reaction popups over standees on aimed cards/promotions!).

Milestone 5 Polish Additions (built directly on the passed 98.5 KB M4-Fix Lazy-8 Town):
- M5.1 (Upright Stop-Tile Numbers): Asphalt stop medallions (`00..27` + kind glyphs) now align upright
  to the default camera (`rotation_z=0`) so numbers like `#16` never read upside down on either loop.
- M5.2 (Miniature Standee Beacons): Soft rival-colored overhead beacon pin + glowing halo ring + scaled
  nameplate activate automatically in `--view mini` (and when zoomed out >= 30u) so all 4 seats + Barnaby
  are unmistakable across the full figure-eight tabletop.
- M5.3 (Full Wrapped Ticker + Tight Auto-Fit Height + More Translucent Stock):
  * Newsprint Ticker backdrop alpha lowered (`190 -> 136`) so the 3D town shines through behind Roz's lines.
  * Auto-folds to its slim header bar whenever entering `--view mini` (`M` / `Tab` or `--view mini`), and
    remembers manual `T` unfolds/folds cleanly.
  * Full sentence wrapping (removed the `[:2]` mid-sentence slice that clipped `"Tanner's promoted..."`)
    and dynamic `fit_ticker_panel()` height calculation so the panel hugs its exact line count with zero dead paper.

Upgrades the bespoke M4 Lazy-8 Town with ALL 7 fixes from Doc's 09:05 PT review + ALL 10 of Dexter's 08:50 PT look-pass items:
1. BLOCKER 1 FIXED (`kit/kit.json` & `kit_light.py` Discovery):
   `_discover_search_dirs()` walks `../NinthLamp3D` (PC `Fun/Grindline` next to `Fun/NinthLamp3D`),
   `../NinthLamp3D_frame/NinthLamp3D` (Drops `phase3/m4-fix`), and up to 4 ancestor directories,
   setting `application.asset_folder` before loading `.obj`/`.png` kit pieces and printing
   `[grindline3d] Kit: <N> pieces` during `--bot` / `--shot`.
2. BLOCKER 2 FIXED (`--view mini` True Tabletop Miniature Framing):
   Accounts for Ursina's horizontal `camera.fov = 46`, placing miniature overview (`--view mini` or `M`/`Tab`)
   at `dist = 56.0, tilt = 60°, pivot = (0, 0.25, -0.35)` (`47.5u` horizontal span across the `44.6 x 26.6`
   walnut/brass plinth) so the entire figure-eight town, Clock Tower, and all 4 standees sit on screen with margin.
3. ITEM 3 FIXED (Street Follow-Cam Pull-Back, Sightline Hide/Fade, & Non-Billboard Facade Signs):
   Street view pulled back and up (`dist = 11.4, tilt = 38°`); any roadside lot sitting inside the
   camera-to-active-standee sightline corridor hides/fades cleanly; building signs are compact
   `billboard=False` facade plaques facing the road rather than giant camera-facing billboards in the lens.
4. ITEM 4 FIXED (Lighter, See-Through Foldable HUD):
   Roz's Ticker is narrower and translucent (`rgba(..., 192)`), with `T` (or clicking its header) folding it
   down to a slim `0.032` title strip; the bottom dock collapses automatically to a thin `0.040` hint strip
   whenever no human card pick is waiting.
5. ITEM 5 FIXED (Painted 2D Purveyor Cutout Standee — Barnaby Quill):
   Replaces the yellow cube with a procedural `96x144` painted 2D cutout standee (fedora, long coat,
   brass-clasped suitcase) on a white-rimmed brass disc, reading `DECK.sname` (`"Barnaby"` in 0.5.2) dynamically.
6. ITEM 6 FIXED (Removed Ground Cyan Shortcut Ribbon) & ITEM 7 FIXED (Stop #15 Tiered White-Marble Fountain).
7. DEXTER'S 10-POINT CANON LOOK-PASS:
   - Tanner moved to rose-red `#F43F5E` + crisp white outer rings on all 4 standee base discs & `∞` minimap dots.
   - Darkened slate Midtown curbs (`#3E4756`), stone retaining walls supporting the `+0.85y` Midtown ridge, and
     tall blue-white lit glass Midtown towers (`4.3-5.6u`) with brass roof caps.
   - Procedural `128x128` inset asphalt stop medallions (`00..27`) painted flush in the roadbed with district
     trim, bold stop number, and board-mock kind glyph (`?`, `!`, `$`, `♥`, `%`, `§`, `★`, `◐`).
   - Standees scaled to `1.12u` tall against the `7.4u` 4-faced Crosstown Station Clock Tower (`z = -2.85`,
     clear of the viaduct deck).
   - IP-clean teal circular medallion with plain white `+` at Stop #11 Crosstown Clinic.
   - Dusk slate-indigo room backdrop (`#161B28`), water shimmer on Harborline Bay, and peak `1.0` glow reserved
     for the active standee's turn ring.
"""

import collections
import json
import math
import os
import pathlib
import queue
import random
import re
import sys
import textwrap
import threading

HERE = os.path.dirname(os.path.abspath(__file__))


def _discover_search_dirs():
    candidates = [
        HERE,
        os.path.join(HERE, "NinthLamp3D"),  # 0.7.2: Install-Game.cmd copies the kit here when none is next door
        os.path.join(HERE, ".."),
        os.path.join(HERE, "..", "NinthLamp3D"),
        os.path.join(HERE, "..", "NinthLamp3D_frame", "NinthLamp3D"),
        os.path.join(HERE, "..", "NinthLamp3D_frame"),
        os.path.join(HERE, "..", "..", "NinthLamp3D"),
        os.path.join(HERE, "..", "..", "NinthLamp3D_frame", "NinthLamp3D"),
        os.path.join(HERE, "..", "Grindline_0.5.1_live"),
        os.path.join(HERE, "..", "..", "Grindline_0.5.1_live"),
        os.path.join(HERE, "..", "..", "ai", "v3"),
        os.path.join(HERE, "..", "..", "ai", "v2"),
        os.path.join(HERE, "..", "..", "ai", "v1"),
        os.path.join(HERE, "..", "ai", "v3"),
        os.path.join(HERE, "..", "ai", "v2"),
        os.path.join(HERE, "..", "..", "..", "Fun", "Grindline"),
        os.path.join(HERE, "..", "..", "..", "Fun", "NinthLamp3D"),
    ]
    anc = HERE
    for _ in range(4):
        anc = os.path.dirname(anc)
        if not anc or anc == os.path.dirname(anc):
            break
        for sub in (
            "NinthLamp3D",
            os.path.join("NinthLamp3D_frame", "NinthLamp3D"),
            os.path.join("Fun", "NinthLamp3D"),
            "Grindline_0.5.1_live",
            os.path.join("Fun", "Grindline"),
            os.path.join("Drops", "Art", "GRINDLINE"),
            os.path.join("Art", "GRINDLINE"),
        ):
            candidates.append(os.path.join(anc, sub))

    out, seen = [], set()
    for d in candidates:
        ad = os.path.abspath(d)
        if ad not in seen and os.path.isdir(ad):
            seen.add(ad)
            out.append(ad)
    return out


SEARCH_DIRS = _discover_search_dirs()
if HERE in sys.path:
    sys.path.remove(HERE)
sys.path.insert(0, HERE)                          # this folder's own code always wins
for _d in SEARCH_DIRS:                            # art and old working folders only fill gaps
    if _d not in sys.path:
        sys.path.append(_d)

import grindline_play as gp

_ORIG_GP_HOOKS = {
    "ticker_open": gp.ticker_open,
    "human_pick": gp.human_pick,
    "ticker_close": gp.ticker_close,
    "say": gp.say,
    "ask": gp.ask,
}

ARG = sys.argv[1:]
SEED = int(ARG[ARG.index("--seed") + 1]) if "--seed" in ARG else 1
BOT_WEEKS = int(ARG[ARG.index("--bot") + 1]) if "--bot" in ARG else None
SHOT = ARG[ARG.index("--shot") + 1] if "--shot" in ARG else None
SHOT_HAND_PATH = None
SHOW_HAND_IN_SHOT = False
if "--shot-hand" in ARG:
    _shi = ARG.index("--shot-hand")
    if _shi + 1 < len(ARG) and not ARG[_shi + 1].startswith("--"):
        SHOT_HAND_PATH = ARG[_shi + 1]
    else:
        SHOW_HAND_IN_SHOT = True
    if BOT_WEEKS is None:
        BOT_WEEKS = 4
SHOT_CARDS_LIST = [x.strip() for x in ARG[ARG.index("--shot-cards") + 1].split(",") if x.strip()] if "--shot-cards" in ARG else []
SHOT_HIGHLIGHT_PATH = ARG[ARG.index("--shot-highlight") + 1] if ("--shot-highlight" in ARG and ARG.index("--shot-highlight") + 1 < len(ARG)) else None
SHOT_INSPECT_IDX = max(0, int(ARG[ARG.index("--shot-inspect") + 1]) - 1) if ("--shot-inspect" in ARG and ARG.index("--shot-inspect") + 1 < len(ARG)) else 0
SHOT_ENDWEEK_PATH = ARG[ARG.index("--shot-endweek") + 1] if ("--shot-endweek" in ARG and ARG.index("--shot-endweek") + 1 < len(ARG)) else None
SHOT_HERALD_PATH = ARG[ARG.index("--shot-herald") + 1] if ("--shot-herald" in ARG and ARG.index("--shot-herald") + 1 < len(ARG)) else None
SHOT_HERALD_TIP_PATH = ARG[ARG.index("--shot-herald-tip") + 1] if ("--shot-herald-tip" in ARG and ARG.index("--shot-herald-tip") + 1 < len(ARG)) else None
SHOT_CUTIN_PATH = ARG[ARG.index("--shot-cutin") + 1] if ("--shot-cutin" in ARG and ARG.index("--shot-cutin") + 1 < len(ARG)) else None
SHOT_BARNABY_PATH = ARG[ARG.index("--shot-barnaby") + 1] if ("--shot-barnaby" in ARG and ARG.index("--shot-barnaby") + 1 < len(ARG)) else None
SHOT_DECK_PATH = ARG[ARG.index("--shot-deck") + 1] if ("--shot-deck" in ARG and ARG.index("--shot-deck") + 1 < len(ARG)) else None
SHOT_RIVALS_PATH = ARG[ARG.index("--shot-rivals") + 1] if ("--shot-rivals" in ARG and ARG.index("--shot-rivals") + 1 < len(ARG)) else None
SHOT_FINALE_PATH = ARG[ARG.index("--shot-finale") + 1] if ("--shot-finale" in ARG and ARG.index("--shot-finale") + 1 < len(ARG)) else None
SHOT_SHOP_PATH = ARG[ARG.index("--shot-shop") + 1] if ("--shot-shop" in ARG and ARG.index("--shot-shop") + 1 < len(ARG)) else None
SHOT_DILEMMA_PATH = ARG[ARG.index("--shot-dilemma") + 1] if ("--shot-dilemma" in ARG and ARG.index("--shot-dilemma") + 1 < len(ARG)) else None
SHOT_ROLL_PATH = ARG[ARG.index("--shot-roll") + 1] if ("--shot-roll" in ARG and ARG.index("--shot-roll") + 1 < len(ARG)) else None
SHOT_RIVAL_TURN_PATH = ARG[ARG.index("--shot-rival-turn") + 1] if ("--shot-rival-turn" in ARG and ARG.index("--shot-rival-turn") + 1 < len(ARG)) else None
SHOT_RIVAL_SHEET_PATH = ARG[ARG.index("--shot-rival-sheet") + 1] if ("--shot-rival-sheet" in ARG and ARG.index("--shot-rival-sheet") + 1 < len(ARG)) else None
SHOT_STAT_SHEET_PATH = ARG[ARG.index("--shot-stat-sheet") + 1] if ("--shot-stat-sheet" in ARG and ARG.index("--shot-stat-sheet") + 1 < len(ARG)) else None
SHOT_END_OF_WEEK_PATH = ARG[ARG.index("--shot-end-of-week") + 1] if ("--shot-end-of-week" in ARG and ARG.index("--shot-end-of-week") + 1 < len(ARG)) else None
SHOT_HELP_PATH = ARG[ARG.index("--shot-help") + 1] if ("--shot-help" in ARG and ARG.index("--shot-help") + 1 < len(ARG)) else None
SHOT_AUDIO_PATH = ARG[ARG.index("--shot-audio") + 1] if ("--shot-audio" in ARG and ARG.index("--shot-audio") + 1 < len(ARG)) else None
SHOT_SUITE_DIR = ARG[ARG.index("--shot-suite") + 1] if ("--shot-suite" in ARG and ARG.index("--shot-suite") + 1 < len(ARG)) else None
LEGACY_053 = ("--legacy-053" in ARG)                    # 0.6.0: 0.5.3 rules (no Herald, no GEM-20; GEM-09 fixes stay on)
NO_NEWS = "--no-news" in ARG or LEGACY_053            # 0.6.0: no Crosstown Herald
LEGACY_061 = ("--legacy-061" in ARG)                    # 0.7.3: 0.6.1 rules (no 0.6.2 insurance/exchange/idle pay)
NO_PROPERTY = ("--no-property" in ARG)                  # 0.7.5 property: no lots
NO_TRAVELLERS = ("--no-travellers" in ARG)              # 0.7.10: no Postman, Clown, Tax Collector, Bandit, Ice Cream Man
NO_ROLE_DECKS = ("--no-role-decks" in ARG)              # 0.7.6: no role decks or Experience
NO_SQUARES = ("--no-squares" in ARG)                    # 0.7.3: squares keep only their pre-0.7.3 rules (no landing events, no bump)
_ts_raw = ARG[ARG.index("--turn-speed") + 1].lower() if ("--turn-speed" in ARG and ARG.index("--turn-speed") + 1 < len(ARG)) else "1x"
TURN_SPEED_MODE = {"1x": "1x", "2x": "2x", "instant": "Instant"}.get(_ts_raw, "1x")
CLI_MUTE = ("--mute" in ARG) or ("--no-audio" in ARG)
CLI_NO_AUDIO = ("--no-audio" in ARG)
CLI_VOLUME = None
if "--volume" in ARG and ARG.index("--volume") + 1 < len(ARG):
    try:
        _cv = float(ARG[ARG.index("--volume") + 1])
        CLI_VOLUME = (_cv / 100.0) if _cv > 1.0 else _cv
    except ValueError:
        CLI_VOLUME = None
if SHOT_SUITE_DIR:
    os.makedirs(SHOT_SUITE_DIR, exist_ok=True)
    SHOT = SHOT or os.path.join(SHOT_SUITE_DIR, "m12_board.png")
    SHOT_HAND_PATH = SHOT_HAND_PATH or os.path.join(SHOT_SUITE_DIR, "m12_tray_at_rest.png")
    SHOT_HIGHLIGHT_PATH = SHOT_HIGHLIGHT_PATH or os.path.join(SHOT_SUITE_DIR, "m12_card_highlighted_and_ghost.png")
    SHOT_ENDWEEK_PATH = SHOT_ENDWEEK_PATH or os.path.join(SHOT_SUITE_DIR, "m12_end_week_prompt.png")
    if not NO_NEWS:
        SHOT_HERALD_PATH = SHOT_HERALD_PATH or os.path.join(SHOT_SUITE_DIR, "060_herald_modal.png")
        SHOT_HERALD_TIP_PATH = SHOT_HERALD_TIP_PATH or os.path.join(SHOT_SUITE_DIR, "060_herald_tooltip.png")
    SHOT_CUTIN_PATH = SHOT_CUTIN_PATH or os.path.join(SHOT_SUITE_DIR, "060_cutin_incoming.png")
    SHOT_BARNABY_PATH = SHOT_BARNABY_PATH or os.path.join(SHOT_SUITE_DIR, "060_cutin_barnaby.png")
    SHOT_DECK_PATH = SHOT_DECK_PATH or os.path.join(SHOT_SUITE_DIR, "060_deck_modal.png")
    SHOT_RIVALS_PATH = SHOT_RIVALS_PATH or os.path.join(SHOT_SUITE_DIR, "060_rivals_summary.png")
    SHOT_FINALE_PATH = SHOT_FINALE_PATH or os.path.join(SHOT_SUITE_DIR, "060_herald_finale.png")
    SHOT_SHOP_PATH = SHOT_SHOP_PATH or os.path.join(SHOT_SUITE_DIR, "061_shop_buttons.png")
    SHOT_DILEMMA_PATH = SHOT_DILEMMA_PATH or os.path.join(SHOT_SUITE_DIR, "061_dilemma_buttons.png")
    SHOT_ROLL_PATH = SHOT_ROLL_PATH or os.path.join(SHOT_SUITE_DIR, "061_commute_roll.png")
    SHOT_RIVAL_TURN_PATH = SHOT_RIVAL_TURN_PATH or os.path.join(SHOT_SUITE_DIR, "061_rival_turn.png")
    SHOT_RIVAL_SHEET_PATH = SHOT_RIVAL_SHEET_PATH or os.path.join(SHOT_SUITE_DIR, "061_stat_sheet_rival.png")
    SHOT_STAT_SHEET_PATH = SHOT_STAT_SHEET_PATH or os.path.join(SHOT_SUITE_DIR, "061_stat_sheet_you.png")
    SHOT_END_OF_WEEK_PATH = SHOT_END_OF_WEEK_PATH or os.path.join(SHOT_SUITE_DIR, "061_end_of_week.png")
    SHOT_HELP_PATH = SHOT_HELP_PATH or os.path.join(SHOT_SUITE_DIR, "061_help_modal.png")
    SHOT_AUDIO_PATH = SHOT_AUDIO_PATH or os.path.join(SHOT_SUITE_DIR, "061_audio_muted.png")
_EXTRA_SHOTS = (
    SHOT_HIGHLIGHT_PATH or SHOT_ENDWEEK_PATH or SHOT_HERALD_PATH or SHOT_HERALD_TIP_PATH
    or SHOT_CUTIN_PATH or SHOT_BARNABY_PATH or SHOT_DECK_PATH or SHOT_RIVALS_PATH or SHOT_FINALE_PATH
    or SHOT_SHOP_PATH or SHOT_DILEMMA_PATH or SHOT_ROLL_PATH or SHOT_RIVAL_TURN_PATH
    or SHOT_RIVAL_SHEET_PATH or SHOT_STAT_SHEET_PATH or SHOT_END_OF_WEEK_PATH or SHOT_HELP_PATH
    or SHOT_AUDIO_PATH
)
if _EXTRA_SHOTS and BOT_WEEKS is None:
    BOT_WEEKS = 4
ANY_SHOT = bool(SHOT or SHOT_HAND_PATH or _EXTRA_SHOTS)
FORCE_VOXEL_BUILDINGS = "--voxel-buildings" in ARG
FLAT_MAT_ONLY = "--flat-mat" in ARG
PATH_CHOICE = ARG[ARG.index("--path") + 1] if "--path" in ARG else "corporate"
DIFF_CHOICE = ARG[ARG.index("--difficulty") + 1] if "--difficulty" in ARG else "thick"
DICE_CHOICE = ARG[ARG.index("--dice") + 1].lower() if ("--dice" in ARG and ARG.index("--dice") + 1 < len(ARG)) else None
if DICE_CHOICE not in ("own", "system"):
    DICE_CHOICE = None
PLAYERS_COUNT = 0
MULTIPLAYER_LAUNCH = "--multiplayer" in sys.argv
if "--players" in sys.argv:
    try:
        _pi = sys.argv.index("--players")
        PLAYERS_COUNT = max(1, min(4, int(sys.argv[_pi + 1])))
    except Exception:
        PLAYERS_COUNT = 2
SKIP_SETUP = ("--no-setup" in ARG) or (BOT_WEEKS is not None) or ANY_SHOT or (DICE_CHOICE is not None)
# 0.7.4: game modes (grindline_modes.json) and a fresh seed for every real game started without --seed
MODE_CHOICE = ARG[ARG.index("--mode") + 1] if ("--mode" in ARG and ARG.index("--mode") + 1 < len(ARG)) else None
EXPANSIONS_CHOICE = None    # 0.7.4: ticked expansions (grindline_expansions.json); None = not asked yet
if "--expansions" in ARG and ARG.index("--expansions") + 1 < len(ARG):
    import grindline_expansions as _gx_arg
    EXPANSIONS_CHOICE = _gx_arg.parse(ARG[ARG.index("--expansions") + 1])
if "--exp" in ARG and ARG.index("--exp") + 1 < len(ARG) and ARG[ARG.index("--exp") + 1].lower() == "nightmarket":
    EXPANSIONS_CHOICE = sorted(set((EXPANSIONS_CHOICE or []) + ["nightmarket"]))   # the 0.6.1 launcher's flag
if MODE_CHOICE == "nightmarket":           # 0.7.4 early builds: Night Market was a mode; it is an expansion now
    MODE_CHOICE = "standard_36"
    EXPANSIONS_CHOICE = sorted(set((EXPANSIONS_CHOICE or []) + ["nightmarket"]))
if "--seed" not in ARG and not SKIP_SETUP:
    SEED = random.randrange(1, 999999)
VIEW_INIT = ARG[ARG.index("--view") + 1].lower() if "--view" in ARG else "street"
AI_MODE = ARG[ARG.index("--ai-mode") + 1] if "--ai-mode" in ARG else None
CLASSIC_DECK = "--classic-deck" in ARG
NO_HEART = "--no-heart" in ARG
NO_SHOP = "--no-shop" in ARG
USE_AI = "--ai-v3" in ARG or "--ai-v2" in ARG or "--ai-v1" in ARG or bool(AI_MODE) or os.environ.get("GRINDLINE_AI") == "1"

if USE_AI:
    try:
        import grindline_ai
        import grindline_deck as _gd_ai
        grindline_ai.install(gp, _gd_ai, mode=AI_MODE)
    except Exception as _exc:
        print(f"[grindline3d] Note: AI plugin requested but not loaded: {_exc}")

try:
    import grindline_audio
except Exception:
    grindline_audio = None

try:
    import grindline_clean_hud as _CLEAN_HUD_MOD
except Exception:
    _CLEAN_HUD_MOD = None


def _ui_clean(label):
    if _CLEAN_HUD_MOD is not None:
        return _CLEAN_HUD_MOD.clean_button_label(label)
    return str(label or '')

from ursina import *

try:
    import kit_light
    HAS_KIT_LIGHT = True
except Exception:
    HAS_KIT_LIGHT = False


def find_file(*rel_candidates):
    for base_d in SEARCH_DIRS:
        for rel in rel_candidates:
            p = os.path.abspath(os.path.join(base_d, rel))
            if os.path.exists(p):
                return p
    return None


# Load Ninth Lamp 3D Kit (`Pieces` & `Ground` from kit/kit.json) across BOTH PC & Drops layouts!
KIT_JSON = find_file(os.path.join("kit", "kit.json"))
KIT_PIECES = {}
KIT_GROUND = {}
KIT_ROOT = None
if KIT_JSON:
    try:
        with open(KIT_JSON, encoding="utf-8") as _kf:
            _kd = json.load(_kf)
            KIT_PIECES = _kd.get("Pieces") or _kd.get("pieces") or {}
            KIT_GROUND = _kd.get("Ground") or {}
        KIT_ROOT = os.path.dirname(os.path.dirname(KIT_JSON))
    except Exception:
        KIT_PIECES = {}

Texture.default_filtering = None
app = Ursina(title="GRINDLINE 3D — The Lazy-8 of Crosstown", borderless=False, fullscreen=(not ANY_SHOT and "--window" not in ARG), development_mode=False)
import grindline_fonts as _FONTS16
_FONTS16.install_default()          # 0.7.16 r2: the game's own typeface for all window text
if KIT_ROOT:
    application.asset_folder = pathlib.Path(KIT_ROOT)

# 0.7.13.3_immediate_early_boot: paint 16:9 loading screen BEFORE WAV synthesis!
window.color = color.rgb32(44, 66, 94)
window.exit_button.visible = False
window.input_entity.ignore_input = True          # Ursina's own F10 / F11 / F12 developer keys stay off; F11 is ours
try:
    import grindline_loading0713 as _GL_LOAD0713
    _GL_LOAD0713.early_boot(globals())
except Exception as _e_boot0713:
    _GL_LOAD0713 = None
    print(f'[grindline_loading0713] early_boot: {_e_boot0713}')
_BOOTLOG = None
if BOT_WEEKS is None and not ANY_SHOT:
    try:                                          # 0.7.16 (GEM-613 item 17): boot.log says where a stuck start-up is standing
        import grindline_bootlog as _BOOTLOG
        _BOOTLOG.arm()
        _BOOTLOG.mark("window open, loading screen up")
    except Exception as _e_bootlog:
        _BOOTLOG = None
        print(f"[grindline3d] boot log off: {_e_bootlog}")
AUDIO = None
if grindline_audio is not None:
    try:
        AUDIO = grindline_audio.GrindlineAudio(
            settings_dir=HERE,
            enabled=(BOT_WEEKS is None and not ANY_SHOT and not CLI_NO_AUDIO),
            cli_muted=CLI_MUTE,
            cli_volume=CLI_VOLUME,
        )
        _sfx_mgr = (application.base.sfxManagerList[0]
                    if getattr(application, "base", None) and getattr(application.base, "sfxManagerList", None)
                    else None)
        AUDIO.bind_panda_audio(_sfx_mgr)
    except Exception as _a_exc:
        print(f"[grindline3d] Audio disabled: {_a_exc}")
        AUDIO = None


def play_sfx(cue_id, pitch=1.0, min_interval=0.03):
    if AUDIO is not None:
        return AUDIO.play(cue_id, pitch=pitch, min_interval=min_interval)
    return False

# Dusk slate-indigo room backdrop over the walnut table (Dexter #9)
window.color = color.rgb32(22, 27, 40)
window.exit_button.visible = False
if not ANY_SHOT and "--window" not in ARG:
    try:
        window.fullscreen = True
    except Exception:
        pass
window.fps_counter.enabled = not ANY_SHOT

if BOT_WEEKS is not None or SHOT or SHOT_HAND_PATH:
    print(f"[grindline3d] Kit: {len(KIT_PIECES)} pieces ({KIT_JSON or 'fallback'}) | kit_light={HAS_KIT_LIGHT}")


def ui_bounds():
    asp = float(getattr(window, "aspect_ratio", 1.6) or 1.6)
    asp = max(1.25, min(2.4, asp))
    half_w = 0.5 * asp
    return -half_w + 0.028, half_w - 0.028, asp


UI_LEFT, UI_RIGHT, UI_ASPECT = ui_bounds()

LIT = dict(shader=kit_light.SHADER) if HAS_KIT_LIGHT else {}
_TEX_CACHE = {}


def kit_tex(tex_name):
    if not tex_name:
        return None
    if tex_name in _TEX_CACHE:
        return _TEX_CACHE[tex_name]
    p = find_file(os.path.join("kit", tex_name), tex_name)
    if not p:
        return None
    try:
        t = load_texture(os.path.relpath(p, KIT_ROOT).replace(chr(92), "/")) if KIT_ROOT and p.startswith(KIT_ROOT) else Texture(p)
        if t:
            t.filtering = None
            _TEX_CACHE[tex_name] = t
            return t
    except Exception:
        pass
    try:
        t = Texture(p)
        t.filtering = None
        _TEX_CACHE[tex_name] = t
        return t
    except Exception:
        return None


def kit_ent(piece_key, parent=None, position=(0, 0, 0), scale=1.0, rotation_y=0.0,
            tint=color.white, tex_override=None, unlit_glow=False, fb_scale=(1, 1, 1)):
    """Spawn a Ninth Lamp kit `.obj` mesh with pixel-art texture, or a clean primitive fallback."""
    spec = KIT_PIECES.get(piece_key)
    kw = {} if unlit_glow else dict(LIT)
    if spec and KIT_ROOT:
        mfile = spec.get("Model") or spec.get("file") or spec.get("obj")
        tfile = tex_override or spec.get("Texture")
        mp = find_file(os.path.join("kit", mfile)) if mfile else None
        if mp:
            rel_m = os.path.relpath(mp, KIT_ROOT).replace(chr(92), "/")
            tx = kit_tex(tfile)
            e = Entity(parent=parent, model=rel_m, texture=tx, position=position,
                       scale=scale, rotation_y=rotation_y, color=tint, **kw)
            if unlit_glow:
                e.unlit = True
            return e
    sc = (
        (fb_scale[0] * scale, fb_scale[1] * scale, fb_scale[2] * scale)
        if isinstance(scale, (int, float))
        else (fb_scale[0] * scale[0], fb_scale[1] * scale[1], fb_scale[2] * scale[2])
    )
    py_off = position[1] + sc[1] * 0.5
    e = Entity(parent=parent, model="cube", position=(position[0], py_off, position[2]),
               scale=sc, rotation_y=rotation_y, color=tint, **kw)
    if unlit_glow:
        e.unlit = True
    return e


# Canonical Studio District & Rival Palette (Dexter 08:50 PT Canon)
DCOL = {
    "Southside":  (color.rgb32(217, 107, 39),  color.rgb32(242, 159, 88), color.rgb32(52, 32, 22),  (217, 107, 39)),
    "Northgate":  (color.rgb32(59, 110, 140),  color.rgb32(108, 166, 200), color.rgb32(23, 39, 52), (59, 110, 140)),
    "Midtown":    (color.rgb32(122, 139, 153), color.rgb32(184, 199, 212), color.rgb32(34, 41, 50), (122, 139, 153)),
    "Harborline": (color.rgb32(212, 160, 36),  color.rgb32(245, 203, 92),  color.rgb32(46, 36, 18), (212, 160, 36)),
}
RIVAL_COL = {
    "You":           color.rgb32(56, 189, 248),
    "Tanner Vance":  color.rgb32(244, 63, 94),   # Dexter #2: Rose-Red #F43F5E (pops cleanly off Southside orange)
    "Sloane Mercer": color.rgb32(168, 85, 247),
    "Devon Cho":     color.rgb32(16, 185, 129),
}
SHOP_SPACES = {4, 6, 23, 27}
BRASS = color.rgb32(201, 162, 77)
BRASS_HI = color.rgb32(245, 203, 92)
PAPER = color.rgb32(244, 239, 230)
INK = color.rgb32(28, 25, 23)

DEFAULT_LAZY8_SPACES = [
  {
    "idx": 0,
    "district": "Southside",
    "name": "Walk-Up Apts",
    "short": "Walk-Up Apts",
    "kind": "building",
    "deed": "d_ss_1",
    "prop": "Brick Walk-Up & Laundry Line",
    "u_rad": 0.4398,
    "x": -7.664,
    "y": 0.085,
    "z": -6.935,
    "building_xyz": [
      -6.599,
      0.085,
      -8.447
    ],
    "heading_deg": -125.2,
    "loop": "west_grind_loop"
  },
  {
    "idx": 1,
    "district": "Southside",
    "name": "Life Crossroads",
    "short": "Crossroads",
    "kind": "crossroads",
    "prop": "Canal St. Crosswalk & Bus Shelter",
    "u_rad": 0.5843,
    "x": -9.93,
    "y": 0.054,
    "z": -8.282,
    "building_xyz": [
      -9.144,
      0.054,
      -9.957
    ],
    "heading_deg": -115.1,
    "loop": "west_grind_loop"
  },
  {
    "idx": 2,
    "district": "Southside",
    "name": "QuickCup Coffee",
    "short": "QuickCup",
    "kind": "building",
    "deed": "d_ss_2",
    "prop": "Neon Coffee Corner & Steam Sign",
    "u_rad": 0.7634,
    "x": -12.445,
    "y": 0.05,
    "z": -8.991,
    "building_xyz": [
      -12.333,
      0.05,
      -10.838
    ],
    "heading_deg": -93.5,
    "loop": "west_grind_loop"
  },
  {
    "idx": 3,
    "district": "Southside",
    "name": "Gridlock Zone",
    "short": "Gridlock",
    "kind": "sticky_trap",
    "prop": "Traffic Cones & Sawhorse Barrier",
    "u_rad": 0.9786,
    "x": -14.935,
    "y": 0.05,
    "z": -8.336,
    "building_xyz": [
      -15.97,
      0.05,
      -9.87
    ],
    "heading_deg": -56.0,
    "loop": "west_grind_loop"
  },
  {
    "idx": 4,
    "district": "Southside",
    "name": "Pawn & Refurb",
    "short": "Pawn Shop",
    "kind": "shop",
    "prop": "Three-Ball Awning & Neon \u25d0 Sign",
    "u_rad": 1.1797,
    "x": -16.641,
    "y": 0.05,
    "z": -6.344,
    "building_xyz": [
      -18.27,
      0.05,
      -7.22
    ],
    "heading_deg": -28.3,
    "loop": "west_grind_loop"
  },
  {
    "idx": 5,
    "district": "Southside",
    "name": "Payday / Hustle",
    "short": "Payday",
    "kind": "payday",
    "shortcut_to": 21,
    "prop": "Check-Cashing Kiosk & Alley Arch",
    "u_rad": 1.3477,
    "x": -17.554,
    "y": 0.05,
    "z": -3.883,
    "building_xyz": [
      -19.351,
      0.05,
      -4.324
    ],
    "heading_deg": -13.8,
    "loop": "west_grind_loop"
  },
  {
    "idx": 6,
    "district": "Southside",
    "name": "Corner Bodega",
    "short": "Bodega",
    "kind": "shop",
    "deed": "d_ss_3",
    "prop": "Striped Awning & Sleeping Cat Crate",
    "u_rad": 1.4985,
    "x": -17.953,
    "y": 0.053,
    "z": -1.296,
    "building_xyz": [
      -19.798,
      0.053,
      -1.431
    ],
    "heading_deg": -4.2,
    "loop": "west_grind_loop"
  },
  {
    "idx": 7,
    "district": "Northgate",
    "name": "Northgate Campus",
    "short": "Campus",
    "kind": "building",
    "shortcut_to": 14,
    "prop": "Wrought-Iron Campus Gate & Quad",
    "u_rad": 1.6446,
    "x": -17.951,
    "y": 0.063,
    "z": 1.324,
    "building_xyz": [
      -19.796,
      0.063,
      1.462
    ],
    "heading_deg": 4.3,
    "loop": "west_grind_loop"
  },
  {
    "idx": 8,
    "district": "Northgate",
    "name": "Family Milestone",
    "short": "Park Gazebo",
    "kind": "family",
    "prop": "Park Gazebo & Elm Trees",
    "u_rad": 1.797,
    "x": -17.541,
    "y": 0.101,
    "z": 3.934,
    "building_xyz": [
      -19.337,
      0.101,
      4.382
    ],
    "heading_deg": 14.0,
    "loop": "west_grind_loop"
  },
  {
    "idx": 9,
    "district": "Northgate",
    "name": "Trades Hall",
    "short": "Trades Hall",
    "kind": "building",
    "deed": "d_ng_2",
    "prop": "Stone Union Hall & Banner",
    "u_rad": 1.9651,
    "x": -16.619,
    "y": 0.196,
    "z": 6.384,
    "building_xyz": [
      -18.243,
      0.196,
      7.269
    ],
    "heading_deg": 28.6,
    "loop": "west_grind_loop"
  },
  {
    "idx": 10,
    "district": "Northgate",
    "name": "DMV / Permit Office",
    "short": "DMV / Permits",
    "kind": "sticky_trap",
    "prop": "Brutalist Queue Stanchions",
    "u_rad": 2.1646,
    "x": -14.919,
    "y": 0.328,
    "z": 8.347,
    "building_xyz": [
      -15.947,
      0.328,
      9.885
    ],
    "heading_deg": 56.2,
    "loop": "west_grind_loop"
  },
  {
    "idx": 11,
    "district": "Northgate",
    "name": "Crosstown Clinic",
    "short": "Clinic",
    "kind": "building",
    "deed": "d_ng_1",
    "prop": "Teal Plus (+) Clinic Medallion & Stone Facade",
    "u_rad": 2.3798,
    "x": -12.425,
    "y": 0.318,
    "z": 8.99,
    "building_xyz": [
      -12.304,
      0.318,
      10.836
    ],
    "heading_deg": 93.7,
    "loop": "west_grind_loop"
  },
  {
    "idx": 12,
    "district": "Northgate",
    "name": "Market Pulse",
    "short": "Market Pulse",
    "kind": "market_pulse",
    "prop": "Street Ticker Kiosk",
    "u_rad": 2.5588,
    "x": -9.906,
    "y": 0.196,
    "z": 8.271,
    "building_xyz": [
      -9.116,
      0.196,
      9.944
    ],
    "heading_deg": 115.3,
    "loop": "west_grind_loop"
  },
  {
    "idx": 13,
    "district": "Northgate",
    "name": "Gym & Sauna",
    "short": "Gym & Sauna",
    "kind": "building",
    "deed": "d_ng_3",
    "prop": "Glass Atrium & Cedar Steam Vent",
    "u_rad": 2.7018,
    "x": -7.664,
    "y": 0.112,
    "z": 6.935,
    "building_xyz": [
      -6.599,
      0.112,
      8.447
    ],
    "heading_deg": 125.2,
    "loop": "west_grind_loop"
  },
  {
    "idx": 14,
    "district": "Midtown",
    "name": "Midtown Towers",
    "short": "Midtown Twrs",
    "kind": "building",
    "deed": "d_mt_1",
    "prop": "Twin Steel-Glass Skyscraper",
    "u_rad": 3.5814,
    "x": 7.664,
    "y": 0.273,
    "z": -6.935,
    "building_xyz": [
      6.599,
      0.273,
      -8.447
    ],
    "heading_deg": 125.2,
    "loop": "east_spire_loop"
  },
  {
    "idx": 15,
    "district": "Midtown",
    "name": "Life Crossroads",
    "short": "Plaza Fntn",
    "kind": "crossroads",
    "prop": "Tiered White-Marble Fountain & Water Plume",
    "u_rad": 3.7259,
    "x": 9.93,
    "y": 0.515,
    "z": -8.282,
    "building_xyz": [
      9.144,
      0.515,
      -9.957
    ],
    "heading_deg": 115.1,
    "loop": "east_spire_loop"
  },
  {
    "idx": 16,
    "district": "Midtown",
    "name": "CTSE Exchange",
    "short": "CTSE Exch.",
    "kind": "building",
    "deed": "d_mt_3",
    "prop": "Columned Exchange & LED Ribbon",
    "u_rad": 3.9034,
    "x": 12.425,
    "y": 0.822,
    "z": -8.99,
    "building_xyz": [
      12.304,
      0.822,
      -10.836
    ],
    "heading_deg": 93.7,
    "loop": "east_spire_loop"
  },
  {
    "idx": 17,
    "district": "Midtown",
    "name": "Audit / Legal",
    "short": "Audit/Legal",
    "kind": "audit",
    "prop": "Marble Steps & Brass Scales",
    "u_rad": 4.1186,
    "x": 14.919,
    "y": 0.846,
    "z": -8.347,
    "building_xyz": [
      15.947,
      0.846,
      -9.885
    ],
    "heading_deg": 56.2,
    "loop": "east_spire_loop"
  },
  {
    "idx": 18,
    "district": "Midtown",
    "name": "FinePrint Mutual",
    "short": "FinePrint",
    "kind": "building",
    "deed": "d_mt_2",
    "prop": "Granite Insurance Tower",
    "u_rad": 4.3181,
    "x": 16.619,
    "y": 0.512,
    "z": -6.384,
    "building_xyz": [
      18.243,
      0.512,
      -7.269
    ],
    "heading_deg": 28.6,
    "loop": "east_spire_loop"
  },
  {
    "idx": 19,
    "district": "Midtown",
    "name": "Market Pulse",
    "short": "Market Pulse",
    "kind": "market_pulse",
    "prop": "Financial Plaza Ticker Pillar",
    "u_rad": 4.4862,
    "x": 17.541,
    "y": 0.24,
    "z": -3.934,
    "building_xyz": [
      19.337,
      0.24,
      -4.382
    ],
    "heading_deg": 14.0,
    "loop": "east_spire_loop"
  },
  {
    "idx": 20,
    "district": "Midtown",
    "name": "City Hall / Courts",
    "short": "City Hall",
    "kind": "building",
    "prop": "Domed Civic Rotunda",
    "u_rad": 4.637,
    "x": 17.949,
    "y": 0.112,
    "z": -1.352,
    "building_xyz": [
      19.794,
      0.112,
      -1.493
    ],
    "heading_deg": 4.4,
    "loop": "east_spire_loop"
  },
  {
    "idx": 21,
    "district": "Harborline",
    "name": "Harborline Lofts",
    "short": "Harbor Lofts",
    "kind": "building",
    "deed": "d_hl_1",
    "prop": "Penthouse Terraces & Marina",
    "u_rad": 4.7846,
    "x": 17.953,
    "y": 0.065,
    "z": 1.296,
    "building_xyz": [
      19.798,
      0.065,
      1.431
    ],
    "heading_deg": -4.2,
    "loop": "east_spire_loop"
  },
  {
    "idx": 22,
    "district": "Harborline",
    "name": "Family Milestone",
    "short": "Harbor Pier",
    "kind": "family",
    "prop": "Harbor Overlook Bench & Lamps",
    "u_rad": 4.9354,
    "x": 17.554,
    "y": 0.053,
    "z": 3.883,
    "building_xyz": [
      19.351,
      0.053,
      4.324
    ],
    "heading_deg": -13.8,
    "loop": "east_spire_loop"
  },
  {
    "idx": 23,
    "district": "Harborline",
    "name": "Auto & Tech",
    "short": "Auto & Tech",
    "kind": "shop",
    "deed": "d_hl_2",
    "prop": "Glass Showroom & EV Charger",
    "u_rad": 5.1051,
    "x": 16.63,
    "y": 0.05,
    "z": 6.364,
    "building_xyz": [
      18.257,
      0.05,
      7.245
    ],
    "heading_deg": -28.4,
    "loop": "east_spire_loop"
  },
  {
    "idx": 24,
    "district": "Harborline",
    "name": "Street Wildcard",
    "short": "Wildcard",
    "kind": "wildcard",
    "prop": "Busker Stage & Neon Signpost",
    "u_rad": 5.3046,
    "x": 14.935,
    "y": 0.05,
    "z": 8.336,
    "building_xyz": [
      15.97,
      0.05,
      9.87
    ],
    "heading_deg": -56.0,
    "loop": "east_spire_loop"
  },
  {
    "idx": 25,
    "district": "Harborline",
    "name": "Media Studio",
    "short": "Media Studio",
    "kind": "building",
    "deed": "d_hl_3",
    "prop": "Broadcast Dish & ON-AIR Marquee",
    "u_rad": 5.5198,
    "x": 12.445,
    "y": 0.05,
    "z": 8.991,
    "building_xyz": [
      12.333,
      0.05,
      10.838
    ],
    "heading_deg": -93.5,
    "loop": "east_spire_loop"
  },
  {
    "idx": 26,
    "district": "Harborline",
    "name": "Payday / Hustle",
    "short": "Pier Payday",
    "kind": "payday",
    "prop": "Harbor Pier Tollhouse",
    "u_rad": 5.7004,
    "x": 9.906,
    "y": 0.054,
    "z": 8.271,
    "building_xyz": [
      9.116,
      0.054,
      9.944
    ],
    "heading_deg": -115.3,
    "loop": "east_spire_loop"
  },
  {
    "idx": 27,
    "district": "Harborline",
    "name": "The Boardwalk",
    "short": "Boardwalk",
    "kind": "shop",
    "prop": "Prize Wheel Arch & String Lights",
    "u_rad": 5.8434,
    "x": 7.664,
    "y": 0.085,
    "z": 6.935,
    "building_xyz": [
      6.599,
      0.085,
      8.447
    ],
    "heading_deg": -125.2,
    "loop": "east_spire_loop"
  }
]

TOKENS_PATH = find_file("grindline_style_tokens.json")
LAZY8_SPACES = DEFAULT_LAZY8_SPACES
if TOKENS_PATH:
    try:
        with open(TOKENS_PATH, encoding="utf-8") as _tf:
            _td = json.load(_tf)
            if "lazy8_track" in _td and len(_td["lazy8_track"].get("spaces", [])) >= 28:
                for _k, _sp_t in enumerate(_td["lazy8_track"]["spaces"]):
                    if "short" not in _sp_t:
                        _sp_t["short"] = (DEFAULT_LAZY8_SPACES[_k]["short"] if _k < len(DEFAULT_LAZY8_SPACES)
                                          else _sp_t.get("name", ""))
                LAZY8_SPACES = _td["lazy8_track"]["spaces"]
    except Exception:
        pass

SPACE_BY_IDX = {s["idx"]: s for s in LAZY8_SPACES}
import grindline_board as _GB   # 0.7.5 board: BOARD_N = squares in the road order from grindline_squares.json
BOARD_N = max(_GB.BOARD.size, len(LAZY8_SPACES))


def _spaces_for_expansions_075(docs):
    """Give squares that an expansion adds a place on the 3D road: between their neighbours on the track, with a
    stand-in pad beside it. The painted mat has no tile for them until the expansion ships its own art."""
    global BOARD_N
    order = _GB.BOARD.order
    named = {}
    for d in docs or []:
        for sq in d.get("squares") or []:
            named[int(sq["idx"])] = sq
    for k, sid in enumerate(order):
        if sid in SPACE_BY_IDX:
            continue
        prev = next((order[(k - j) % len(order)] for j in range(1, len(order)) if order[(k - j) % len(order)] in SPACE_BY_IDX), None)
        nxt = next((order[(k + j) % len(order)] for j in range(1, len(order)) if order[(k + j) % len(order)] in SPACE_BY_IDX), None)
        if prev is None or nxt is None:
            continue
        run_a = [x for x in order[order.index(prev) + 1:] if x not in SPACE_BY_IDX]
        run = []
        for x in run_a:
            if x in SPACE_BY_IDX:
                break
            run.append(x)
        pos_in = run.index(sid) + 1 if sid in run else 1
        u0 = float(SPACE_BY_IDX[prev].get("u_rad", 0.0))
        u1 = float(SPACE_BY_IDX[nxt].get("u_rad", 0.0))
        if u1 <= u0:
            u1 += 2.0 * math.pi
        u = u0 + (u1 - u0) * pos_in / (len(run) + 1)
        x, y, z = lazy8_point(u)
        tx, tz = lazy8_tangent(u)
        info = named.get(sid, {})
        sp = {"idx": sid, "u_rad": u % (2.0 * math.pi), "x": round(x, 3), "z": round(z, 3),
              "name": info.get("name", f"Square {sid}"), "short": info.get("short", info.get("name", f"#{sid}"))[:12],
              "district": info.get("district", SPACE_BY_IDX[prev].get("district", "Southside")),
              "kind": info.get("type", "event"),
              "building_xyz": [round(x - tz * 2.4, 3), 0.05, round(z + tx * 2.4, 3)]}
        if BOARD082:
            _BD82.level([sp])
        LAZY8_SPACES.append(sp)
        SPACE_BY_IDX[sid] = sp
    BOARD_N = max(_GB.BOARD.size, len(LAZY8_SPACES))

# 0.7.4: lots from art/make_board_art_v03.py. Buildings stand back from the road on their own yards, face the camera,
# and never cover the name labels painted on the mat (grindline_lots.json; --legacy-lots keeps the 0.7.3 pads).
LOTS074 = {}
if "--legacy-lots" not in ARG:
    try:
        _lots_p = find_file("grindline_lots.json")
        if _lots_p:
            with open(_lots_p, encoding="utf-8") as _lf:
                LOTS074 = json.load(_lf)
            for _k, _lot in (LOTS074.get("lots") or {}).items():
                _sp_l = SPACE_BY_IDX.get(int(_k))
                if _sp_l is not None:
                    _sp_l["building_xyz"] = list(_lot["xyz"])
                    _sp_l["lot_yaw"] = float(_lot.get("yaw", 180.0))
                    _sp_l["lot_scale"] = float(_lot.get("scale", 1.0))
                    _sp_l["label_xz"] = list(_lot.get("label_xz") or [])
    except Exception as _le:
        print(f"[grindline3d] lots: {_le}")
        LOTS074 = {}

# 0.8.2 (Michael, 12-22 22:08): the redrawn board. Level road and plots, so no square is cut (grindline_board082.py).
import grindline_board082 as _BD82
BOARD082 = bool(LOTS074) and _BD82.ready() and not ({"--voxel-buildings", "--flat-mat"} & set(ARG))
if BOARD082:
    _BD82.level(LAZY8_SPACES)

ROAD_A = 18.0
ROAD_B = 9.0


def lazy8_point(u):
    um = u % (2.0 * math.pi)
    x = -ROAD_A * math.sin(um)
    z = -ROAD_B * math.sin(2.0 * um)
    if BOARD082:
        return x, _BD82.ROAD_Y, z
    bridge_arch = 0.62 * math.exp(-((min(um, 2.0 * math.pi - um)) / 0.26) ** 2)
    campus_hill = 0.30 * math.exp(-((um - 0.72 * math.pi) / 0.35) ** 2)
    midtown_hill = 0.85 * math.exp(-((um - 1.28 * math.pi) / 0.38) ** 2)
    y = 0.05 + bridge_arch + campus_hill + midtown_hill
    return x, y, z


def lazy8_tangent(u):
    eps = 0.006
    x0, _, z0 = lazy8_point(u - eps)
    x1, _, z1 = lazy8_point(u + eps)
    l = math.hypot(x1 - x0, z1 - z0) or 1.0
    return (x1 - x0) / l, (z1 - z0) / l


# ---------------------------------------------------------------------
# Procedural & Standee Cutout Textures (Standees, Barnaby Purveyor, Stop Tiles, Clinic +)
# ---------------------------------------------------------------------
REF_FILES = {
    "You":           "ref_player.png",
    "Tanner Vance":  "ref_tanner_vance.png",
    "Sloane Mercer": "ref_sloane_mercer.png",
    "Devon Cho":     "ref_devon_cho.png",
}
STANDEE_TEX = {}
BADGE_TEX = {}
REACT_TEX = {}
KAWAII_FULL_CARD_TEX = {}
CARD_BACK_TEX = None
CARD_ART_TEX = {}
CARD_FRAME_TEX = {}
STOP_TILE_TEX = {}
SQUARE_TILE_TEX = {}
STICKER_TEX_LIST = []
BOARD_MAT_TEX = None
BOARD_MAT_NAME = "none"
CLOCK_DIAL_TEX = None
PURVEYOR_TEX = None
CLINIC_PLUS_TEX = None

KIND_GLYPH = {
    "crossroads":   "?",
    "sticky_trap":  "!",
    "payday":       "$",
    "family":       "♥",
    "market_pulse": "%",
    "audit":        "§",
    "wildcard":     "★",
    "shop":         "*",
    "building":     "■",
    "property":     "$",
    "event":        "★",
}


def key_out_sheet_background(crop_im):
    im = crop_im.convert("RGBA")
    w, h = im.size
    px = im.load()
    samples = []
    for x in range(0, w, max(1, w // 12)):
        samples.append(px[x, 0][:3])
        samples.append(px[x, h - 1][:3])
    for y in range(0, h, max(1, h // 12)):
        samples.append(px[0, y][:3])
        samples.append(px[w - 1, y][:3])
    samples.sort(key=lambda c: c[0] + c[1] + c[2], reverse=True)
    bg_r, bg_g, bg_b = samples[len(samples) // 4]

    def is_bg(x, y):
        r, g, b, a = px[x, y]
        if a < 16:
            return True
        dist = abs(r - bg_r) + abs(g - bg_g) + abs(b - bg_b)
        bright_neutral = (r > 212 and g > 208 and b > 200 and max(r, g, b) - min(r, g, b) < 28)
        return dist < 58 or bright_neutral

    visited = bytearray(w * h)
    q = collections.deque()
    for x in range(w):
        for y in (0, h - 1):
            idx = y * w + x
            if not visited[idx] and is_bg(x, y):
                visited[idx] = 1
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            idx = y * w + x
            if not visited[idx] and is_bg(x, y):
                visited[idx] = 1
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        px[cx, cy] = (0, 0, 0, 0)
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                nidx = ny * w + nx
                if not visited[nidx] and is_bg(nx, ny):
                    visited[nidx] = 1
                    q.append((nx, ny))

    bbox = im.getbbox()
    return im.crop(bbox) if bbox else im


def make_purveyor_texture():
    """Doc Item #5: Painted 96x144 2D cutout standee for Barnaby Quill, Purveyor (fedora, coat, brass suitcase)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (96, 144), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = (22, 19, 26, 255)
    coat = (58, 44, 74, 255)
    lapel = (92, 68, 114, 255)
    vest = (212, 160, 36, 255)
    skin = (246, 214, 186, 255)
    case_c = (124, 70, 34, 255)
    brass_c = (245, 203, 92, 255)

    d.rounded_rectangle([32, 104, 45, 138], radius=4, fill=ink)
    d.rounded_rectangle([50, 104, 63, 138], radius=4, fill=ink)
    d.polygon([(22, 114), (30, 50), (66, 50), (74, 114)], fill=coat, outline=ink)
    d.polygon([(38, 52), (48, 84), (58, 52)], fill=vest, outline=ink)
    d.line([(34, 52), (44, 82)], fill=lapel, width=3)
    d.line([(62, 52), (52, 82)], fill=lapel, width=3)
    d.ellipse([35, 24, 61, 50], fill=skin, outline=ink, width=2)
    d.ellipse([41, 34, 44, 37], fill=ink)
    d.ellipse([52, 34, 55, 37], fill=ink)
    d.ellipse([22, 20, 74, 30], fill=coat, outline=ink, width=2)
    d.rounded_rectangle([33, 8, 63, 25], radius=6, fill=coat, outline=ink, width=2)
    d.rectangle([34, 20, 62, 24], fill=brass_c)
    d.rounded_rectangle([64, 82, 92, 122], radius=5, fill=case_c, outline=ink, width=2)
    d.arc([72, 74, 84, 86], 180, 360, fill=ink, width=3)
    d.rectangle([66, 98, 90, 102], fill=brass_c)
    d.rectangle([76, 95, 80, 105], fill=brass_c)
    t = Texture(im)
    t.filtering = None
    return t


def make_kawaii_standee_texture(who):
    """M13.3: Crisp 128x192 painted kawaii standee fallback for player & rivals when external ref_*.png sheets are absent."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (128, 192), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = (30, 24, 28, 255)
    specs = {
        "You":           dict(coat=(37, 150, 230), trim=(186, 230, 253), hair=(58, 40, 34), skin=(248, 218, 192), acc="bag",     tie=(245, 196, 66)),
        "Tanner Vance":  dict(coat=(220, 62, 78),  trim=(254, 215, 170), hair=(92, 54, 32), skin=(242, 206, 178), acc="helmet",  tie=(250, 204, 21)),
        "Sloane Mercer": dict(coat=(132, 68, 224), trim=(233, 213, 255), hair=(36, 30, 48), skin=(232, 194, 166), acc="glasses", tie=(245, 158, 11)),
        "Devon Cho":     dict(coat=(16, 168, 112), trim=(167, 243, 208), hair=(44, 34, 30), skin=(220, 174, 140), acc="scarf",   tie=(251, 146, 60)),
    }
    sp = specs.get(who, specs["You"])
    coat, trim = sp["coat"] + (255,), sp["trim"] + (255,)
    hair, skin = sp["hair"] + (255,), sp["skin"] + (255,)
    tie, cream = sp["tie"] + (255,), (254, 250, 242, 255)

    d.rounded_rectangle([24, 14, 104, 184], radius=34, fill=(255, 252, 245, 220), outline=ink, width=4)
    d.rounded_rectangle([42, 142, 60, 178], radius=6, fill=(44, 48, 60, 255), outline=ink, width=3)
    d.rounded_rectangle([68, 142, 86, 178], radius=6, fill=(44, 48, 60, 255), outline=ink, width=3)
    d.rounded_rectangle([34, 80, 94, 148], radius=16, fill=coat, outline=ink, width=3)
    d.polygon([(50, 82), (64, 116), (78, 82)], fill=cream, outline=ink)
    d.polygon([(60, 88), (68, 88), (66, 118), (64, 124), (62, 118)], fill=tie, outline=ink)
    d.line([(48, 82), (56, 110)], fill=trim, width=3)
    d.line([(80, 82), (72, 110)], fill=trim, width=3)
    d.rounded_rectangle([24, 86, 38, 134], radius=7, fill=coat, outline=ink, width=3)
    d.rounded_rectangle([90, 86, 104, 134], radius=7, fill=coat, outline=ink, width=3)
    d.ellipse([36, 26, 92, 82], fill=skin, outline=ink, width=3)
    d.pieslice([34, 20, 94, 72], 180, 360, fill=hair, outline=ink, width=3)
    d.ellipse([34, 34, 46, 56], fill=hair, outline=ink, width=2)
    d.ellipse([82, 34, 94, 56], fill=hair, outline=ink, width=2)
    d.ellipse([48, 50, 56, 59], fill=ink)
    d.ellipse([72, 50, 80, 59], fill=ink)
    d.ellipse([50, 52, 53, 55], fill=(255, 255, 255, 255))
    d.ellipse([74, 52, 77, 55], fill=(255, 255, 255, 255))
    d.ellipse([42, 60, 52, 66], fill=(255, 160, 175, 185))
    d.ellipse([76, 60, 86, 66], fill=(255, 160, 175, 185))
    d.arc([56, 58, 72, 70], 15, 165, fill=ink, width=3)
    if sp["acc"] == "helmet":
        d.pieslice([34, 14, 94, 52], 180, 360, fill=(250, 204, 21, 255), outline=ink, width=3)
        d.rectangle([30, 32, 98, 38], fill=(245, 158, 11, 255), outline=ink, width=2)
    elif sp["acc"] == "glasses":
        d.rounded_rectangle([44, 47, 61, 61], radius=4, outline=ink, width=3)
        d.rounded_rectangle([67, 47, 84, 61], radius=4, outline=ink, width=3)
        d.line([(61, 54), (67, 54)], fill=ink, width=3)
    elif sp["acc"] == "scarf":
        d.rounded_rectangle([42, 76, 86, 90], radius=6, fill=tie, outline=ink, width=3)
        d.rounded_rectangle([68, 86, 80, 112], radius=4, fill=tie, outline=ink, width=3)
    else:
        d.line([(40, 84), (88, 134)], fill=(120, 74, 40, 255), width=4)
        d.rounded_rectangle([92, 118, 112, 144], radius=4, fill=cream, outline=ink, width=2)
        d.rectangle([90, 114, 114, 120], fill=tie, outline=ink, width=2)
    t = Texture(im)
    try:
        t.filtering = "mipmap"
    except Exception:
        t.filtering = "bilinear"
    return t


def make_clinic_plus_texture():
    """Dexter #8: IP-clean teal circular medallion with plain white '+' medical symbol."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([6, 6, 90, 90], fill=(13, 148, 136, 255), outline=(255, 255, 255, 255), width=4)
    d.rectangle([40, 22, 56, 74], fill=(255, 255, 255, 255))
    d.rectangle([22, 40, 74, 56], fill=(255, 255, 255, 255))
    t = Texture(im)
    t.filtering = None
    return t


def make_stop_tile_textures():
    """Dexter #5: Procedural 128x128 inset asphalt stop tiles with district trim, stop #, and kind glyph."""
    from PIL import Image, ImageDraw, ImageFont
    f_num = ImageFont.load_default()
    f_gl = ImageFont.load_default()
    for p in _FONTS16.first("symbols", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/seguisym.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/consolab.ttf"):
        if os.path.exists(p):
            try:
                f_num = ImageFont.truetype(p, 38)
                f_gl = ImageFont.truetype(p, 34)
                break
            except Exception:
                pass
    for sp in LAZY8_SPACES:
        idx = sp["idx"]
        rgb = DCOL[sp["district"]][3]
        im = Image.new("RGBA", (128, 128), (30, 35, 44, 255))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4, 4, 123, 123], radius=18, fill=(33, 39, 49, 255), outline=rgb + (255,), width=9)
        d.rounded_rectangle([14, 14, 113, 113], radius=12, outline=(245, 203, 92, 185), width=2)
        kind_key = "shop" if idx in SHOP_SPACES else sp["kind"]
        glyph = KIND_GLYPH.get(kind_key, "■")
        d.text((20, 18), f"{idx:02d}", fill=(248, 250, 252, 255), font=f_num)
        d.text((46, 68), glyph, fill=rgb + (255,), font=f_gl)
        t = Texture(im)
        t.filtering = None
        STOP_TILE_TEX[idx] = t



# ---------------------------------------------------------------------
# M9 Kawaii Tabletop 3D Building Textures (256x256) & Custom Pitched Roof Meshes
# ---------------------------------------------------------------------
KAWAII_WALL_TEX = {}
KAWAII_FACADE_TEX = {}
KAWAII_ROOF_TEX = {}
STATION_FACADE_TEX = None
ROOF_EAVE_GABLE = None
ROOF_FRONT_PEDIMENT = None
ROOF_HIP_PYRAMID = None
STREET_SIGNS = []
HARBOR_DUCKS = []

INK_RGB = (42, 31, 29)

KAWAII_DIST_THEME = {
    "Southside": {
        "wall_base": (253, 241, 226), "wall_alt": (242, 198, 162),
        "accent": (217, 107, 39),     "trim": (245, 166, 96),
        "roof": (208, 92, 48),        "roof_hi": (242, 142, 88),
        "shutter": (94, 158, 122),    "win_glow": (255, 238, 184),
        "blush": (249, 138, 148),     "roof_key": "terracotta",
    },
    "Northgate": {
        "wall_base": (247, 245, 238), "wall_alt": (218, 229, 238),
        "accent": (59, 110, 140),     "trim": (112, 170, 204),
        "roof": (58, 100, 148),       "roof_hi": (106, 154, 202),
        "shutter": (82, 158, 144),    "win_glow": (255, 243, 196),
        "blush": (244, 148, 168),     "roof_key": "slate_blue",
    },
    "Midtown": {
        "wall_base": (245, 248, 252), "wall_alt": (214, 226, 239),
        "accent": (92, 116, 144),     "trim": (176, 202, 226),
        "roof": (68, 98, 146),        "roof_hi": (218, 178, 88),
        "shutter": (201, 162, 77),    "win_glow": (254, 244, 198),
        "blush": (246, 152, 176),     "roof_key": "royal_gold",
    },
    "Harborline": {
        "wall_base": (254, 249, 232), "wall_alt": (246, 224, 176),
        "accent": (212, 160, 36),     "trim": (245, 203, 92),
        "roof": (66, 156, 140),       "roof_hi": (120, 202, 184),
        "shutter": (228, 118, 78),    "win_glow": (255, 242, 186),
        "blush": (251, 142, 152),     "roof_key": "verdigris",
    },
}

KAWAII_STOP_STYLE = {
    0:  ("brick",   "happy",   "door_arch"),
    1:  ("cottage", "happy",   "open_arch"),
    2:  ("brick",   "wink",    "cafe_window"),
    3:  ("timber",  "sleepy",  "door_arch"),
    4:  ("timber",  "wink",    "shop_front"),
    5:  ("brick",   "money",   "teller"),
    6:  ("brick",   "cat",     "shop_front"),
    7:  ("stone",   "scholar", "open_arch"),
    8:  ("cottage", "happy",   "open_arch"),
    9:  ("stone",   "scholar", "door_arch"),
    10: ("stone",   "sigh",    "teller"),
    11: ("cottage", "caring",  "clinic_door"),
    12: ("stone",   "curious", "teller"),
    13: ("glass",   "happy",   "cafe_window"),
    14: ("glass",   "starry",  "lobby_gold"),
    15: ("fluted",  "joy",     "open_arch"),
    16: ("fluted",  "money",   "lobby_gold"),
    17: ("fluted",  "specs",   "door_arch"),
    18: ("glass",   "specs",   "lobby_gold"),
    19: ("fluted",  "curious", "teller"),
    20: ("fluted",  "happy",   "lobby_gold"),
    21: ("villa",   "starry",  "cafe_window"),
    22: ("timber",  "happy",   "open_arch"),
    23: ("glass",   "starry",  "shop_front"),
    24: ("villa",   "joy",     "open_arch"),
    25: ("glass",   "wink",    "lobby_gold"),
    26: ("villa",   "money",   "door_arch"),
    27: ("villa",   "joy",     "shop_front"),
}


def _build_convex_roof_mesh(quads, tris):
    """Build an unindexed Ursina triangle Mesh with verified outward unit normals around interior point (0, 0.25, 0)."""
    verts, norms, uvs = [], [], []
    cx, cy, cz = 0.0, 0.25, 0.0

    def _emit_tri(p0, p1, p2, uv0, uv1, uv2):
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = nx / ln, ny / ln, nz / ln
        mx = (p0[0] + p1[0] + p2[0]) / 3.0 - cx
        my = (p0[1] + p1[1] + p2[1]) / 3.0 - cy
        mz = (p0[2] + p1[2] + p2[2]) / 3.0 - cz
        if nx * mx + ny * my + nz * mz < 0.0:
            nx, ny, nz = -nx, -ny, -nz
            p1, p2 = p2, p1
            uv1, uv2 = uv2, uv1
        verts.extend([p0, p1, p2])
        norms.extend([(nx, ny, nz), (nx, ny, nz), (nx, ny, nz)])
        uvs.extend([uv0, uv1, uv2])

    for p0, p1, p2, p3 in quads:
        _emit_tri(p0, p1, p2, (0.0, 0.0), (1.0, 0.0), (1.0, 1.0))
        _emit_tri(p0, p2, p3, (0.0, 0.0), (1.0, 1.0), (0.0, 1.0))
    for p0, p1, p2 in tris:
        _emit_tri(p0, p1, p2, (0.0, 0.0), (1.0, 0.0), (0.5, 1.0))
    return Mesh(vertices=verts, normals=norms, uvs=uvs, mode="triangle")


def init_kawaii_roof_meshes():
    global ROOF_EAVE_GABLE, ROOF_FRONT_PEDIMENT, ROOF_HIP_PYRAMID
    ROOF_EAVE_GABLE = _build_convex_roof_mesh(
        quads=[
            ((-0.5, 0.0,  0.5), ( 0.5, 0.0,  0.5), ( 0.5, 1.0,  0.0), (-0.5, 1.0,  0.0)),
            (( 0.5, 0.0, -0.5), (-0.5, 0.0, -0.5), (-0.5, 1.0,  0.0), ( 0.5, 1.0,  0.0)),
            ((-0.5, 0.0, -0.5), ( 0.5, 0.0, -0.5), ( 0.5, 0.0,  0.5), (-0.5, 0.0,  0.5)),
        ],
        tris=[
            ((-0.5, 0.0, -0.5), (-0.5, 0.0,  0.5), (-0.5, 1.0,  0.0)),
            (( 0.5, 0.0,  0.5), ( 0.5, 0.0, -0.5), ( 0.5, 1.0,  0.0)),
        ],
    )
    ROOF_FRONT_PEDIMENT = _build_convex_roof_mesh(
        quads=[
            ((-0.5, 0.0, -0.5), (-0.5, 0.0,  0.5), ( 0.0, 1.0,  0.5), ( 0.0, 1.0, -0.5)),
            (( 0.5, 0.0,  0.5), ( 0.5, 0.0, -0.5), ( 0.0, 1.0, -0.5), ( 0.0, 1.0,  0.5)),
            ((-0.5, 0.0, -0.5), ( 0.5, 0.0, -0.5), ( 0.5, 0.0,  0.5), (-0.5, 0.0,  0.5)),
        ],
        tris=[
            ((-0.5, 0.0,  0.5), ( 0.5, 0.0,  0.5), ( 0.0, 1.0,  0.5)),
            (( 0.5, 0.0, -0.5), (-0.5, 0.0, -0.5), ( 0.0, 1.0, -0.5)),
        ],
    )
    ROOF_HIP_PYRAMID = _build_convex_roof_mesh(
        quads=[
            ((-0.5, 0.0, -0.5), ( 0.5, 0.0, -0.5), ( 0.5, 0.0,  0.5), (-0.5, 0.0,  0.5)),
        ],
        tris=[
            ((-0.5, 0.0,  0.5), ( 0.5, 0.0,  0.5), ( 0.0, 1.0,  0.0)),
            (( 0.5, 0.0, -0.5), (-0.5, 0.0, -0.5), ( 0.0, 1.0,  0.0)),
            ((-0.5, 0.0, -0.5), (-0.5, 0.0,  0.5), ( 0.0, 1.0,  0.0)),
            (( 0.5, 0.0,  0.5), ( 0.5, 0.0, -0.5), ( 0.0, 1.0,  0.0)),
        ],
    )


def _paint_kawaii_wall_surface(d, style_key, th, with_side_windows=True):
    wb, wa, acc, sh, wg = th["wall_base"], th["wall_alt"], th["accent"], th["shutter"], th["win_glow"]
    d.rectangle([0, 208, 255, 255], fill=wa + (255,))
    d.rectangle([0, 0, 255, 22], fill=acc + (255,))
    d.line([(0, 23), (255, 23)], fill=INK_RGB + (255,), width=4)
    d.line([(0, 207), (255, 207)], fill=INK_RGB + (255,), width=3)

    if style_key == "brick":
        for row, y in enumerate(range(32, 202, 22)):
            off = 18 if (row % 2) else 0
            for x in range(-16 + off, 256, 46):
                d.rounded_rectangle([x, y, x + 36, y + 14], radius=4, fill=wa + (150,))
    elif style_key == "timber":
        for x in (10, 238):
            d.rectangle([x, 23, x + 8, 207], fill=(108, 70, 46, 255))
        if with_side_windows:
            d.rectangle([124, 23, 132, 207], fill=(108, 70, 46, 255))
        d.rectangle([0, 122, 255, 130], fill=(108, 70, 46, 255))
        d.line([(14, 124), (72, 26)], fill=(108, 70, 46, 255), width=6)
        d.line([(242, 124), (184, 26)], fill=(108, 70, 46, 255), width=6)
    elif style_key in ("stone", "fluted"):
        for y in range(28, 204, 28):
            w_q = 24 if ((y // 28) % 2 == 0) else 16
            d.rectangle([5, y, 5 + w_q, y + 22], fill=wa + (225,), outline=INK_RGB + (85,), width=2)
            d.rectangle([251 - w_q, y, 251, y + 22], fill=wa + (225,), outline=INK_RGB + (85,), width=2)
        if style_key == "fluted":
            cols = (46, 124, 202) if with_side_windows else (24, 224)
            for px in cols:
                d.rectangle([px, 26, px + 10, 206], fill=wa + (210,), outline=INK_RGB + (90,), width=2)
    elif style_key == "glass":
        d.rectangle([14, 28, 242, 202], fill=(186, 218, 242, 255), outline=INK_RGB + (255,), width=4)
        for gx in range(24, 230, 36):
            for gy in range(38, 192, 32):
                pane_c = wg if ((gx + gy) % 3 != 0) else (218, 238, 252)
                d.rounded_rectangle([gx, gy, gx + 26, gy + 22], radius=4, fill=pane_c + (255,), outline=acc + (195,), width=2)
    elif style_key == "villa":
        for y in range(38, 202, 18):
            d.line([(8, y), (248, y)], fill=wa + (185,), width=3)

    if with_side_windows and style_key != "glass":
        for wx in (44, 158):
            d.rounded_rectangle([wx - 10, 56, wx + 64, 132], radius=14, fill=sh + (255,), outline=INK_RGB + (255,), width=3)
            d.rounded_rectangle([wx, 54, wx + 54, 130], radius=14, fill=wg + (255,), outline=INK_RGB + (255,), width=4)
            d.line([(wx + 27, 56), (wx + 27, 128)], fill=INK_RGB + (220,), width=3)
            d.line([(wx + 2, 94), (wx + 52, 94)], fill=INK_RGB + (220,), width=3)
            d.rounded_rectangle([wx - 4, 126, wx + 58, 140], radius=5, fill=acc + (255,), outline=INK_RGB + (255,), width=3)


def _draw_kawaii_face(d, cx, cy, mood, blush_rgb):
    ink = INK_RGB + (255,)
    d.ellipse([cx - 58, cy + 4, cx - 32, cy + 20], fill=blush_rgb + (215,))
    d.ellipse([cx + 32, cy + 4, cx + 58, cy + 20], fill=blush_rgb + (215,))

    for side in (-1, 1):
        ex = cx + side * 30
        ey = cy - 4
        if mood in ("happy", "caring"):
            d.arc([ex - 13, ey - 11, ex + 13, ey + 13], 195, 345, fill=ink, width=5)
        elif mood == "wink" and side == 1:
            d.line([(ex - 11, ey - 6), (ex + 8, ey + 1)], fill=ink, width=5)
            d.line([(ex - 11, ey + 8), (ex + 8, ey + 1)], fill=ink, width=5)
        elif mood in ("sleepy", "sigh"):
            d.line([(ex - 13, ey), (ex + 13, ey + (3 if mood == "sigh" else 0))], fill=ink, width=5)
            if side == 1:
                d.polygon([(ex + 22, ey - 18), (ex + 15, ey - 2), (ex + 29, ey - 2)], fill=(125, 211, 252, 255))
                d.ellipse([ex + 15, ey - 6, ex + 29, ey + 8], fill=(125, 211, 252, 255), outline=ink, width=2)
        elif mood in ("starry", "joy"):
            d.ellipse([ex - 12, ey - 13, ex + 12, ey + 13], fill=ink)
            d.polygon([(ex, ey - 9), (ex + 3, ey - 3), (ex + 9, ey), (ex + 3, ey + 3),
                       (ex, ey + 9), (ex - 3, ey + 3), (ex - 9, ey), (ex - 3, ey - 3)], fill=(255, 248, 196, 255))
            d.ellipse([ex + 3, ey + 3, ex + 7, ey + 7], fill=(255, 255, 255, 255))
        elif mood == "money":
            d.ellipse([ex - 12, ey - 13, ex + 12, ey + 13], fill=(245, 203, 92, 255), outline=ink, width=3)
            d.line([(ex, ey - 8), (ex, ey + 8)], fill=ink, width=3)
            d.arc([ex - 6, ey - 6, ex + 6, ey + 1], 90, 300, fill=ink, width=3)
            d.arc([ex - 6, ey - 1, ex + 6, ey + 6], 270, 120, fill=ink, width=3)
        elif mood in ("specs", "scholar"):
            d.ellipse([ex - 10, ey - 10, ex + 10, ey + 10], fill=ink)
            d.ellipse([ex - 6, ey - 7, ex - 1, ey - 2], fill=(255, 255, 255, 255))
            d.ellipse([ex - 16, ey - 16, ex + 16, ey + 16], outline=(201, 162, 77, 255) if mood == "specs" else ink, width=3)
        else:
            d.ellipse([ex - 11, ey - 12, ex + 11, ey + 12], fill=ink)
            d.ellipse([ex - 7, ey - 8, ex - 1, ey - 2], fill=(255, 255, 255, 255))
            d.ellipse([ex + 2, ey + 2, ex + 6, ey + 6], fill=(255, 255, 255, 255))

    if mood in ("specs", "scholar"):
        d.line([(cx - 14, cy - 4), (cx + 14, cy - 4)], fill=ink, width=3)

    if mood == "cat":
        d.arc([cx - 14, cy + 2, cx, cy + 16], 0, 180, fill=ink, width=4)
        d.arc([cx, cy + 2, cx + 14, cy + 16], 0, 180, fill=ink, width=4)
    elif mood in ("joy", "starry"):
        d.chord([cx - 13, cy + 3, cx + 13, cy + 22], 0, 180, fill=(238, 108, 124, 255), outline=ink, width=3)
    elif mood == "sigh":
        d.arc([cx - 11, cy + 8, cx + 11, cy + 22], 195, 345, fill=ink, width=4)
    elif mood == "sleepy":
        d.ellipse([cx - 6, cy + 8, cx + 6, cy + 18], outline=ink, width=3)
    elif mood == "specs":
        d.line([(cx - 10, cy + 11), (cx + 10, cy + 11)], fill=ink, width=4)
    else:
        d.arc([cx - 12, cy + 1, cx + 12, cy + 18], 10, 170, fill=ink, width=4)


def build_kawaii_building_textures():
    """Generate all 28 kawaii stop facades, Station facade, 28 wall variants, & 7 roof shingle textures (~30 ms)."""
    global STATION_FACADE_TEX
    from PIL import Image, ImageDraw

    def _mip_tex(pil_im):
        tx = Texture(pil_im)
        try:
            tx.filtering = "mipmap"
        except Exception:
            tx.filtering = "bilinear"
        return tx

    for rname, b_rgb, h_rgb, rstyle in [
        ("terracotta", (208, 92, 48),  (242, 146, 92),  "scallop"),
        ("slate_blue", (58, 98, 148),  (106, 154, 204), "scallop"),
        ("royal_gold", (52, 86, 142),  (235, 192, 88),  "scallop"),
        ("verdigris",  (66, 156, 140), (122, 204, 186), "ribbed"),
        ("carnival",   (217, 70, 168), (253, 236, 166), "stripes"),
        ("bodega_awn", (34, 166, 92),  (252, 246, 232), "stripes"),
        ("cafe_awn",   (232, 102, 62), (252, 246, 232), "stripes"),
    ]:
        rim = Image.new("RGBA", (192, 192), b_rgb + (255,))
        rd = ImageDraw.Draw(rim)
        if rstyle == "scallop":
            for row, y in enumerate(range(-12, 192, 24)):
                off = 16 if (row % 2) else 0
                for x in range(-16 + off, 196, 32):
                    rd.chord([x, y, x + 32, y + 32], 0, 180, fill=h_rgb + (190,), outline=INK_RGB + (175,), width=2)
        elif rstyle == "ribbed":
            for x in range(12, 192, 24):
                rd.rectangle([x, 0, x + 8, 192], fill=h_rgb + (200,))
                rd.line([(x, 0), (x, 192)], fill=INK_RGB + (150,), width=2)
        elif rstyle == "stripes":
            for i, x in enumerate(range(0, 192, 24)):
                if i % 2 == 0:
                    rd.rectangle([x, 0, x + 24, 192], fill=h_rgb + (255,))
        rd.rectangle([2, 2, 189, 189], outline=INK_RGB + (235,), width=4)
        KAWAII_ROOF_TEX[rname] = _mip_tex(rim)

    for dist_name, th in KAWAII_DIST_THEME.items():
        for sk in ("brick", "cottage", "timber", "stone", "fluted", "glass", "villa"):
            wim = Image.new("RGBA", (256, 256), th["wall_base"] + (255,))
            wd = ImageDraw.Draw(wim)
            _paint_kawaii_wall_surface(wd, sk, th, with_side_windows=True)
            wd.rectangle([2, 2, 253, 253], outline=INK_RGB + (255,), width=5)
            KAWAII_WALL_TEX[(sk, dist_name)] = _mip_tex(wim)

    ink = INK_RGB + (255,)
    for sp in LAZY8_SPACES:
        idx = sp["idx"]
        ext_b = find_file(
            os.path.join("art", "board_kawaii", "buildings", f"bldg_{idx:02d}.png"),
            os.path.join("Grindline", "art", "board_kawaii", "buildings", f"bldg_{idx:02d}.png"),
        )
        if ext_b:
            try:
                KAWAII_FACADE_TEX[idx] = _mip_tex(Image.open(ext_b).convert("RGBA"))
                continue
            except Exception:
                pass

        dist_name = sp["district"]
        th = KAWAII_DIST_THEME[dist_name]
        style_key, mood, door_kind = KAWAII_STOP_STYLE.get(idx, ("brick", "happy", "door_arch"))
        fim = Image.new("RGBA", (256, 256), th["wall_base"] + (255,))
        fd = ImageDraw.Draw(fim)
        _paint_kawaii_wall_surface(fd, style_key, th, with_side_windows=False)

        for sx in (18, 224):
            fd.rounded_rectangle([sx, 50, sx + 14, 108], radius=5, fill=th["shutter"] + (255,), outline=ink, width=3)
        fd.rounded_rectangle([36, 36, 220, 118], radius=24, fill=th["wall_base"] + (255,), outline=ink, width=4)
        fd.rounded_rectangle([42, 42, 214, 112], radius=19, outline=th["trim"] + (255,), width=3)
        _draw_kawaii_face(fd, 128, 78, mood, th["blush"])
        fd.rounded_rectangle([24, 124, 232, 138], radius=6, fill=th["trim"] + (255,), outline=ink, width=3)

        if door_kind in ("shop_front", "cafe_window"):
            fd.rounded_rectangle([26, 148, 150, 234], radius=12, fill=th["win_glow"] + (255,), outline=ink, width=4)
            fd.line([(88, 150), (88, 232)], fill=th["accent"] + (220,), width=3)
            fd.rounded_rectangle([22, 230, 154, 242], radius=4, fill=th["shutter"] + (255,), outline=ink, width=3)
            fd.rounded_rectangle([162, 146, 228, 252], radius=14, fill=th["accent"] + (255,), outline=ink, width=4)
            fd.rounded_rectangle([174, 158, 216, 198], radius=8, fill=th["win_glow"] + (255,), outline=ink, width=3)
            fd.ellipse([210, 208, 218, 216], fill=(245, 203, 92, 255))
        elif door_kind == "lobby_gold":
            fd.rounded_rectangle([68, 142, 188, 252], radius=18, fill=(201, 162, 77, 255), outline=ink, width=4)
            fd.rounded_rectangle([80, 154, 176, 250], radius=12, fill=th["win_glow"] + (255,), outline=ink, width=3)
            fd.line([(128, 154), (128, 250)], fill=ink, width=4)
        elif door_kind == "clinic_door":
            fd.rounded_rectangle([74, 146, 182, 252], radius=16, fill=(224, 248, 244, 255), outline=(13, 148, 136, 255), width=5)
            fd.line([(128, 148), (128, 250)], fill=(13, 148, 136, 255), width=3)
        elif door_kind == "open_arch":
            fd.rounded_rectangle([74, 144, 182, 252], radius=46, fill=(68, 54, 50, 235), outline=th["accent"] + (255,), width=5)
            fd.rounded_rectangle([86, 156, 170, 252], radius=38, fill=th["win_glow"] + (145,))
        elif door_kind == "teller":
            fd.rounded_rectangle([48, 150, 208, 226], radius=12, fill=th["win_glow"] + (255,), outline=ink, width=4)
            for bx in (88, 128, 168):
                fd.line([(bx, 152), (bx, 224)], fill=(201, 162, 77, 255), width=3)
            fd.rounded_rectangle([40, 222, 216, 236], radius=5, fill=th["accent"] + (255,), outline=ink, width=3)
        else:
            fd.rounded_rectangle([86, 144, 170, 252], radius=36, fill=th["accent"] + (255,), outline=ink, width=4)
            fd.rounded_rectangle([100, 158, 156, 198], radius=18, fill=th["win_glow"] + (255,), outline=ink, width=3)
            fd.ellipse([150, 208, 158, 216], fill=(245, 203, 92, 255))
            for px in (46, 210):
                fd.rounded_rectangle([px - 16, 216, px + 16, 248], radius=6, fill=th["roof"] + (255,), outline=ink, width=3)
                fd.ellipse([px - 18, 194, px + 18, 224], fill=th["shutter"] + (255,), outline=ink, width=3)

        fd.rectangle([2, 2, 253, 253], outline=ink, width=5)
        KAWAII_FACADE_TEX[idx] = _mip_tex(fim)

    stim = Image.new("RGBA", (256, 256), (252, 244, 228, 255))
    std = ImageDraw.Draw(stim)
    _paint_kawaii_wall_surface(std, "fluted", KAWAII_DIST_THEME["Harborline"], with_side_windows=False)
    std.rounded_rectangle([38, 34, 218, 114], radius=22, fill=(254, 250, 238, 255), outline=ink, width=4)
    _draw_kawaii_face(std, 128, 74, "happy", (249, 138, 148))
    std.rounded_rectangle([56, 134, 200, 252], radius=54, fill=(201, 162, 77, 255), outline=ink, width=5)
    std.rounded_rectangle([70, 148, 186, 252], radius=44, fill=(255, 240, 184, 255), outline=ink, width=4)
    std.line([(128, 150), (128, 250)], fill=ink, width=4)
    std.rectangle([2, 2, 253, 253], outline=ink, width=5)
    STATION_FACADE_TEX = _mip_tex(stim)
    if BOT_WEEKS is not None or SHOT or SHOT_HAND_PATH:
        print(f"[grindline3d] Kawaii 3D Miniatures: facades={len(KAWAII_FACADE_TEX)}/{len(LAZY8_SPACES)} roofs={len(KAWAII_ROOF_TEX)} station=True")


def klit(ent, glow=0.44):
    """Apply warm tabletop bounce-light so pastel kawaii buildings take soft lamp shading without turning black."""
    if HAS_KIT_LIGHT and ent is not None:
        try:
            ent.set_shader_input("glow", glow)
        except Exception:
            pass
    return ent



def apply_rounded_square_mask(pil_im, radius_frac=0.135):
    """Clip a square tile image (including JPEG-encoded .png files) to a crisp die-cut rounded-square RGBA alpha mask."""
    from PIL import Image, ImageDraw
    im = pil_im.convert("RGBA")
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    rad = max(8, int(min(w, h) * radius_frac))
    md.rounded_rectangle([2, 2, w - 3, h - 3], radius=rad, fill=255)
    r, g, b, a = im.split()
    # Combine existing alpha with rounded-square die-cut mask
    out_a = Image.composite(a, Image.new("L", (w, h), 0), mask)
    im.putalpha(out_a)
    return im


def frame_stop_disc_as_board_square(disc_pil, sp_meta):
    """GEM-06 Fallback: Wrap Dexter's circular `stop_<NN>.png` onto a proper 256x256 rounded-square board-game tile!"""
    from PIL import Image, ImageDraw, ImageFont
    idx = sp_meta["idx"]
    dist = sp_meta["district"]
    th = KAWAII_DIST_THEME[dist]
    rgb = DCOL[dist][3]
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Die-cut rounded square board tile with district border, dark ink outline, & pastel cream illustration field
    d.rounded_rectangle([3, 3, 252, 252], radius=34, fill=rgb + (255,), outline=INK_RGB + (255,), width=6)
    d.rounded_rectangle([15, 15, 240, 240], radius=24, fill=th["wall_base"] + (255,), outline=INK_RGB + (220,), width=3)
    # Subtle pastel polka/corner accents inside the square
    for cx_c, cy_c in ((30, 30), (225, 30), (30, 225), (225, 225)):
        d.ellipse([cx_c - 6, cy_c - 6, cx_c + 6, cy_c + 6], fill=th["trim"] + (190,))
    if disc_pil is not None:
        disc_r = disc_pil.convert("RGBA").resize((176, 176))
        im.alpha_composite(disc_r, (40, 18))
    else:
        # 0.7.16 (GEM-613 item 11): with neither Prism's square picture nor a stop disc on this PC the tile was an
        # empty frame. It now carries the square's number, large, so the picture box in the square window is filled.
        try:
            f_big = None
            for fp in _FONTS16.first("bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
                       "C:/Windows/Fonts/segoeuib.ttf"):
                if os.path.exists(fp):
                    f_big = ImageFont.truetype(fp, 104)
                    break
            if f_big is None:
                raise RuntimeError("no large font")
            num_s = f"{idx:02d}"
            tbn = d.textbbox((0, 0), num_s, font=f_big)
            d.ellipse([58, 28, 198, 168], fill=(255, 252, 244, 235), outline=th["trim"] + (255,), width=5)
            d.text((128 - (tbn[2] - tbn[0]) // 2 - tbn[0], 98 - (tbn[3] - tbn[1]) // 2 - tbn[1]), num_s, fill=INK_RGB + (255,), font=f_big)
        except Exception:
            pass
    # Cute bottom name banner pill on the board square
    d.rounded_rectangle([22, 198, 234, 234], radius=12, fill=(255, 252, 244, 248), outline=INK_RGB + (255,), width=3)
    f_lbl = ImageFont.load_default()
    for fp in _FONTS16.first("bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(fp):
            try:
                f_lbl = ImageFont.truetype(fp, 17)
                break
            except Exception:
                pass
    short_nm = (sp_meta.get("short") or sp_meta["name"])[:14]
    lbl_txt = f"{idx:02d} · {short_nm}"
    try:
        tb = d.textbbox((0, 0), lbl_txt, font=f_lbl)
        tw, th_t = tb[2] - tb[0], tb[3] - tb[1]
    except Exception:
        tw, th_t = len(lbl_txt) * 7, 12
    d.text((128 - tw // 2, 215 - th_t // 2 - 2), lbl_txt, fill=INK_RGB + (255,), font=f_lbl)
    return im


def key_out_green_sticker(pil_im):
    """GEM-06 Sticker Chroma-Keyer: Keys out pure green `#00FF00` (including JPEG compression ringing) around white die-cut borders."""
    im = pil_im.convert("RGBA")
    w, h = im.size
    px = im.load()

    def is_chroma_green(r, g, b, a):
        if a < 16:
            return True
        # Handles pure (0,255,0) and JPEG-compressed green edges up to bright lime while sparing white/ink/pastel art
        return (g >= 115 and (g - max(r, b)) >= 44 and r < 185 and b < 185)

    visited = bytearray(w * h)
    q = collections.deque()
    for x in range(w):
        for y in (0, h - 1):
            i = y * w + x
            if not visited[i] and is_chroma_green(*px[x, y]):
                visited[i] = 1
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            i = y * w + x
            if not visited[i] and is_chroma_green(*px[x, y]):
                visited[i] = 1
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        px[cx, cy] = (0, 0, 0, 0)
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                ni = ny * w + nx
                if not visited[ni] and is_chroma_green(*px[nx, ny]):
                    visited[ni] = 1
                    q.append((nx, ny))

    # M13.4 (GEM-19 #5): Key interior pure-chroma-green holes (e.g. donut center) while sparing pastel/olive art
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            r, g, b, a = px[x, y]
            if a > 0 and g >= 180 and g > r * 1.45 and g > b * 1.45 and r < 145 and b < 145:
                px[x, y] = (0, 0, 0, 0)

    # De-spill 1-2px JPEG green halo on outer/inner boundary of the white die-cut sticker border
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            r, g, b, a = px[x, y]
            if a > 0 and g > max(r, b) + 18:
                if px[x - 1, y][3] == 0 or px[x + 1, y][3] == 0 or px[x, y - 1][3] == 0 or px[x, y + 1][3] == 0:
                    hi = max(r, b)
                    soft_a = max(0, min(255, 255 - (g - hi) * 3))
                    px[x, y] = (min(255, hi + 18), min(255, hi + 18), min(255, hi + 18), soft_a)

    bbox = im.getbbox()
    return im.crop(bbox) if bbox else im


def make_procedural_kawaii_stickers():
    """22 Die-Cut Kawaii Vinyl Fallback Stickers (thick white border, espresso ink, critters, funnies & doodles) until all GEM-05 stickers land!"""
    from PIL import Image, ImageDraw, ImageFont
    f_big = ImageFont.load_default()
    f_sm = ImageFont.load_default()
    for fp in _FONTS16.first("bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(fp):
            try:
                f_big = ImageFont.truetype(fp, 24)
                f_sm = ImageFont.truetype(fp, 19)
                break
            except Exception:
                pass

    ink = INK_RGB + (255,)
    white = (255, 255, 255, 255)
    specs = [
        ("badge", "INBOX", "ZERO!", (167, 243, 208), (16, 185, 129)),
        ("badge", "PAYDAY!", "$$$", (254, 240, 138), (217, 119, 6)),
        ("badge", "IS IT", "FRIDAY?", (254, 205, 211), (244, 63, 94)),
        ("badge", "GRIND", "MODE!", (254, 215, 170), (234, 88, 12)),
        ("badge", "OUT OF", "OFFICE", (186, 230, 253), (2, 132, 199)),
        ("badge", "HUSTLE", "& HEART", (233, 213, 255), (147, 51, 234)),
        ("critter_cat", "HARD-HAT", "CAT", (253, 186, 116), (245, 158, 11)),
        ("critter_pigeon", "COFFEE", "PIGEON", (186, 200, 218), (71, 85, 105)),
        ("critter_raccoon", "BRIEFCASE", "BANDIT", (203, 213, 225), (100, 116, 139)),
        ("doodle_coffee", "3RD CUP", "CLUB", (253, 230, 196), (180, 83, 9)),
        ("doodle_heart", "KEEP", "PROMISES", (251, 207, 232), (219, 39, 119)),
        ("doodle_star", "LUCKY", "SPIN!", (254, 240, 138), (202, 138, 4)),
        ("doodle_bus", "EXPRESS", "BUS", (165, 243, 252), (8, 145, 178)),
        ("doodle_coin", "CROSS", "COIN", (253, 224, 71), (180, 83, 9)),
        ("badge", "NO OT", "TODAY!", (199, 210, 254), (79, 70, 229)),
        ("doodle_coffee", "SIP &", "STUDY", (221, 214, 254), (124, 58, 237)),
        ("doodle_heart", "SUNDAY", "RESET", (187, 247, 208), (22, 163, 74)),
        ("doodle_star", "CORNER", "OFFICE", (254, 215, 170), (194, 65, 12)),
        ("critter_cat", "BODEGA", "BOSS", (254, 240, 138), (217, 107, 39)),
        ("doodle_bus", "NEXT", "STOP!", (191, 219, 254), (37, 99, 235)),
    ]
    out = []
    for kind, l1, l2, fill_rgb, rim_rgb in specs:
        im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if kind == "badge":
            # Thick white die-cut pill/burst sticker
            d.rounded_rectangle([10, 34, 210, 186], radius=46, fill=white)
            d.rounded_rectangle([22, 46, 198, 174], radius=36, fill=fill_rgb + (255,), outline=ink, width=5)
            d.rounded_rectangle([30, 54, 190, 166], radius=28, outline=rim_rgb + (255,), width=3)
            for idx_l, (txt, yy) in enumerate(((l1, 78), (l2, 114))):
                fn = f_big if idx_l == 1 else f_sm
                try:
                    tb = d.textbbox((0, 0), txt, font=fn)
                    tw = tb[2] - tb[0]
                except Exception:
                    tw = len(txt) * 11
                d.text((110 - tw // 2, yy), txt, fill=ink, font=fn)
        elif kind.startswith("critter"):
            # Cute round die-cut kawaii mascot head sticker with ears & rosy cheeks!
            d.ellipse([20, 26, 200, 198], fill=white)
            d.polygon([(34, 82), (48, 18), (94, 52)], fill=white)
            d.polygon([(186, 82), (172, 18), (126, 52)], fill=white)
            if kind != "critter_pigeon":
                d.polygon([(44, 78), (54, 30), (88, 56)], fill=fill_rgb + (255,), outline=ink)
                d.polygon([(176, 78), (166, 30), (132, 56)], fill=fill_rgb + (255,), outline=ink)
            d.ellipse([34, 42, 186, 184], fill=fill_rgb + (255,), outline=ink, width=5)
            if kind == "critter_cat":
                # Yellow safety hard-hat!
                d.chord([42, 24, 178, 108], 180, 360, fill=(250, 204, 21, 255), outline=ink, width=4)
                d.rounded_rectangle([34, 62, 186, 74], radius=6, fill=(245, 158, 11, 255), outline=ink, width=3)
            elif kind == "critter_pigeon":
                # Cute coffee cup beside pigeon beak!
                d.polygon([(102, 114), (118, 114), (110, 130)], fill=(245, 158, 11, 255), outline=ink)
                d.rounded_rectangle([138, 118, 178, 172], radius=8, fill=white, outline=ink, width=4)
                d.rectangle([138, 134, 178, 154], fill=(217, 107, 39, 255))
            elif kind == "critter_raccoon":
                # Raccoon mask + tiny briefcase
                d.rounded_rectangle([46, 86, 98, 122], radius=14, fill=(71, 85, 105, 255))
                d.rounded_rectangle([122, 86, 174, 122], radius=14, fill=(71, 85, 105, 255))
            _draw_kawaii_face(d, 110, 116, "happy" if kind != "critter_raccoon" else "wink", (249, 138, 148))
        elif kind == "doodle_heart":
            d.ellipse([20, 28, 124, 132], fill=white)
            d.ellipse([96, 28, 200, 132], fill=white)
            d.polygon([(26, 96), (194, 96), (110, 198)], fill=white)
            d.ellipse([34, 42, 116, 122], fill=fill_rgb + (255,), outline=ink, width=4)
            d.ellipse([104, 42, 186, 122], fill=fill_rgb + (255,), outline=ink, width=4)
            d.polygon([(38, 94), (182, 94), (110, 182)], fill=fill_rgb + (255,))
            d.line([(37, 94), (110, 182), (183, 94)], fill=ink, width=5)
            _draw_kawaii_face(d, 110, 108, "happy", (244, 114, 182))
        elif kind == "doodle_star":
            pts_w = []
            pts_f = []
            for k in range(10):
                ang = math.radians(-90 + k * 36)
                rw = 98 if k % 2 == 0 else 54
                rf = 84 if k % 2 == 0 else 44
                pts_w.append((110 + math.cos(ang) * rw, 112 + math.sin(ang) * rw))
                pts_f.append((110 + math.cos(ang) * rf, 112 + math.sin(ang) * rf))
            d.polygon(pts_w, fill=white)
            d.polygon(pts_f, fill=fill_rgb + (255,), outline=ink)
            _draw_kawaii_face(d, 110, 116, "starry", (249, 138, 148))
        else:
            # Cute coffee cup / bus / coin die-cut sticker
            d.rounded_rectangle([24, 24, 196, 196], radius=48, fill=white)
            d.rounded_rectangle([36, 36, 184, 184], radius=38, fill=fill_rgb + (255,), outline=ink, width=5)
            _draw_kawaii_face(d, 110, 100, "money" if kind == "doodle_coin" else "joy", (249, 138, 148))
            try:
                tb = d.textbbox((0, 0), l1, font=f_sm)
                tw = tb[2] - tb[0]
            except Exception:
                tw = len(l1) * 9
            d.text((110 - tw // 2, 144), l1, fill=ink, font=f_sm)

        tx = Texture(im)
        try:
            tx.filtering = "mipmap"
        except Exception:
            tx.filtering = "bilinear"
        out.append(tx)
    return out


def load_all_textures():
    global PURVEYOR_TEX, CLINIC_PLUS_TEX
    try:
        from PIL import Image
    except Exception:
        return
    PURVEYOR_TEX = make_purveyor_texture()
    CLINIC_PLUS_TEX = make_clinic_plus_texture()
    make_stop_tile_textures()

    for who, fname in REF_FILES.items():
        p = find_file(os.path.join("Grindline", "art", fname), os.path.join("art", fname), fname)
        if not p:
            _fb_st = make_kawaii_standee_texture(who)
            STANDEE_TEX[who] = [_fb_st, _fb_st, _fb_st, _fb_st]
            continue
        im = Image.open(p).convert("RGBA")
        w, h = im.size
        crops = []
        if w >= h * 1.45:
            top_y, bot_y = int(h * 0.17), int(h * 0.85)
            cw = w // 4
            for i in range(4):
                raw_c = im.crop((i * cw + int(cw * 0.07), top_y, (i + 1) * cw - int(cw * 0.07), bot_y))
                crops.append(key_out_sheet_background(raw_c))
        else:
            y0, y1 = int(h * 0.16), int(h * 0.90)
            ym, xm = (y0 + y1) // 2, w // 2
            for bx0, by0, bx1, by1 in [(0, y0, xm, ym), (xm, y0, w, ym), (0, ym, xm, y1), (xm, ym, w, y1)]:
                px_m, py_m = int((bx1 - bx0) * 0.10), int((by1 - by0) * 0.08)
                raw_c = im.crop((bx0 + px_m, by0 + py_m, bx1 - px_m, by1 - int(py_m * 1.4)))
                crops.append(key_out_sheet_background(raw_c))
        STANDEE_TEX[who] = [Texture(c) for c in crops]
        for tx in STANDEE_TEX[who]:
            tx.filtering = None
    for _seat_who in ("You", "Tanner Vance", "Sloane Mercer", "Devon Cho"):
        if _seat_who not in STANDEE_TEX:
            _fb_st = make_kawaii_standee_texture(_seat_who)
            STANDEE_TEX[_seat_who] = [_fb_st, _fb_st, _fb_st, _fb_st]

    for bkey, bfile in [
        ("burnout", "token_badge_burnout.png"),
        ("hangry", "token_badge_hangry.png"),
        ("audit", "token_badge_audit.png"),
    ]:
        bp = find_file(os.path.join("Grindline", "art", "tokens", bfile), os.path.join("art", "tokens", bfile), bfile)
        if bp:
            tx_b = Texture(key_out_sheet_background(Image.open(bp)))
            tx_b.filtering = None
            BADGE_TEX[bkey] = tx_b

    # M6.4: Auto-discover Dexter's kawaii reaction tokens (`token_react_starry/shock/sweat/noodles.png` + any new `token_react_*.png`)
    for rkey, rfile in [
        ("starry", "token_react_starry.png"),
        ("shock", "token_react_shock.png"),
        ("sweat", "token_react_sweat.png"),
        ("noodles", "token_react_noodles.png"),
    ]:
        rp = find_file(os.path.join("Grindline", "art", "tokens", rfile), os.path.join("art", "tokens", rfile), rfile)
        if rp:
            tx_r = Texture(key_out_sheet_background(Image.open(rp)))
            tx_r.filtering = None
            REACT_TEX[rkey] = tx_r

    # M6.4: Auto-discover optional custom Barnaby/Purveyor anime/kawaii standee if Dexter drops one
    purv_p = find_file(
        os.path.join("art", "ref_barnaby.png"), os.path.join("art", "ref_purveyor.png"),
        os.path.join("Grindline", "art", "ref_barnaby.png"), "ref_barnaby.png"
    )
    if purv_p:
        try:
            PURVEYOR_TEX = Texture(key_out_sheet_background(Image.open(purv_p)))
            PURVEYOR_TEX.filtering = None
        except Exception:
            pass

    # M11 (GEM-06): Priority-load `board_mat_v02_nobuildings.png` (fallback `board_mat_v01.png`),
    # Prism's `squares/square_<00..27>.png` (fallback Dexter's `tiles/stop_<00..27>.png` framed as rounded squares),
    # and Prism's `#00FF00`-keyed `stickers/sticker_*.png` (fallback procedural die-cut kawaii stickers)!
    global BOARD_MAT_TEX, BOARD_MAT_NAME, CLOCK_DIAL_TEX, CARD_BACK_TEX

    def _hires_tex(pil_im):
        """Use smooth mipmap/bilinear filtering on 300-dpi Cairo & Prism illustrated art."""
        tx = Texture(pil_im)
        try:
            tx.filtering = "mipmap"
        except Exception:
            tx.filtering = "bilinear"
        return tx

    mat_p = find_file(
        *((os.path.join("art", "board_kawaii", "board_mat_v05.jpg"),) if BOARD082 else ()),
        *(() if not LOTS074 else (os.path.join("art", "board_kawaii", "board_mat_v04.jpg"),   # 0.7.17: the painted town
                                  os.path.join("art", "board_kawaii", "board_mat_v04.png"),
                                  os.path.join("art", "board_kawaii", "board_mat_v03.png"),
                                  os.path.join("art", "board_kawaii", "board_mat_v03.jpg"))),
        os.path.join("art", "board_kawaii", "board_mat_v02_nobuildings.png"),
        os.path.join("Grindline", "art", "board_kawaii", "board_mat_v02_nobuildings.png"),
        os.path.join("art", "board_kawaii", "board_mat_v02_nobuildings.jpg"),   # 0.7.3: shipped in the zip as JPEG
        os.path.join("ref", "board_mat_v02_nobuildings.png"),
        os.path.join("Drops", "Art", "GRINDLINE", "ref", "board_mat_v02_nobuildings.png"),
        os.path.join("art", "board_kawaii", "board_mat_v02_nobuildings_half.png"),
        os.path.join("art", "board_kawaii", "board_mat_v01.png"),
        os.path.join("Grindline", "art", "board_kawaii", "board_mat_v01.png"),
        os.path.join("art", "board_kawaii", "board_mat_v01_half.png"),
        os.path.join("art", "board_kawaii", "board_mat.png"),
        os.path.join("art", "board", "board_mat.png"),
        os.path.join("art", "board_mat.png"),
        os.path.join("Grindline", "art", "board", "board_mat.png"),
    )
    if mat_p:
        try:
            BOARD_MAT_TEX = _hires_tex(Image.open(mat_p).convert("RGBA"))
            BOARD_MAT_NAME = os.path.basename(mat_p)
            if BOARD_MAT_NAME.startswith(("board_mat_v04", "board_mat_v05")) and LOTS074:
                LOTS074["trees"] = []        # 0.7.17: the painting has its own trees; the old dots land on names
        except Exception:
            pass

    dial_p = find_file(
        os.path.join("art", "board_kawaii", "clock_dial.png"),
        os.path.join("Grindline", "art", "board_kawaii", "clock_dial.png"),
        os.path.join("art", "board", "clock_dial.png"),
    )
    if dial_p:
        try:
            CLOCK_DIAL_TEX = _hires_tex(Image.open(dial_p).convert("RGBA"))
        except Exception:
            pass

    prism_squares_loaded = 0
    kawaii_stops_loaded = 0
    for sp in LAZY8_SPACES:
        if globals().get('_GL_LOAD0713') and hasattr(_GL_LOAD0713, 'maybe_pump'): _GL_LOAD0713.maybe_pump(0.22, 'Painting Crosstown board squares...')
        idx = sp["idx"]
        kind_k = "shop" if idx in SHOP_SPACES else sp["kind"]
        # 1. Check Prism's illustrated board-game square (`art/board_kawaii/squares/square_<NN>.png`) first!
        sq_p = find_file(
            os.path.join("art", "board_kawaii", "squares", f"square_{idx:02d}.png"),
            os.path.join("Grindline", "art", "board_kawaii", "squares", f"square_{idx:02d}.png"),
            os.path.join("squares", f"square_{idx:02d}.png"),
            os.path.join("Drops", "Art", "GRINDLINE", "squares", f"square_{idx:02d}.png"),
            os.path.join("art", "squares", f"square_{idx:02d}.png"),
        )
        custom_sp = find_file(
            os.path.join("art", "board_kawaii", "tiles", f"stop_{idx:02d}.png"),
            os.path.join("Grindline", "art", "board_kawaii", "tiles", f"stop_{idx:02d}.png"),
            os.path.join("art", "board_kawaii", f"stop_{idx:02d}.png"),
            os.path.join("art", "board", f"stop_{idx:02d}.png"),
            os.path.join("art", "stops", f"stop_{idx:02d}.png"),
            os.path.join("art", "board", f"tile_{kind_k}.png"),
            os.path.join("Grindline", "art", "board", f"stop_{idx:02d}.png"),
        )
        disc_im = None
        if custom_sp:
            try:
                disc_im = Image.open(custom_sp).convert("RGBA")
                STOP_TILE_TEX[idx] = _hires_tex(disc_im)
                kawaii_stops_loaded += 1
            except Exception:
                disc_im = None
        if sq_p:
            try:
                _sq_raw = Image.open(sq_p).convert("RGBA")
                if max(_sq_raw.size) > 512:
                    _sq_raw = _sq_raw.resize((512, 512))
                SQUARE_TILE_TEX[idx] = _hires_tex(apply_rounded_square_mask(_sq_raw))
                prism_squares_loaded += 1
                continue
            except Exception:
                pass
        # Fallback: frame Dexter's `tiles/stop_<NN>.png` (or procedural glyph) onto a rounded-square board-game tile!
        SQUARE_TILE_TEX[idx] = _hires_tex(frame_stop_disc_as_board_square(disc_im, sp))

    # 2. Load Prism's `#00FF00`-chroma-keyed kawaii stickers (`art/board_kawaii/stickers/sticker_*.png`)
    STICKER_TEX_LIST.clear()
    _seen_sticker_names = set()
    for base_d in SEARCH_DIRS:
        for sub_rel in (
            os.path.join("art", "board_kawaii", "stickers"),
            os.path.join("Grindline", "art", "board_kawaii", "stickers"),
            "stickers",
            os.path.join("Drops", "Art", "GRINDLINE", "stickers"),
        ):
            st_dir = os.path.join(base_d, sub_rel)
            if os.path.isdir(st_dir):
                for fn in sorted(os.listdir(st_dir)):
                    low = fn.lower()
                    if not (low.startswith("sticker_") and (low.endswith(".png") or low.endswith(".jpg") or low.endswith(".jpeg"))):
                        continue
                    stem = os.path.splitext(low)[0]
                    if stem in _seen_sticker_names:
                        continue
                    try:
                        _raw_st = Image.open(os.path.join(st_dir, fn)).convert("RGBA")
                        if max(_raw_st.size) > 320:
                            _ratio = 320.0 / max(_raw_st.size)
                            _raw_st = _raw_st.resize((max(16, int(_raw_st.width * _ratio)), max(16, int(_raw_st.height * _ratio))))
                        _st_im = key_out_green_sticker(_raw_st)
                        STICKER_TEX_LIST.append(_hires_tex(_st_im))
                        _seen_sticker_names.add(stem)
                    except Exception:
                        pass
    ext_stickers_loaded = len(STICKER_TEX_LIST)
    if len(STICKER_TEX_LIST) < 20:
        for _fb_st in make_procedural_kawaii_stickers():
            STICKER_TEX_LIST.append(_fb_st)
            if len(STICKER_TEX_LIST) >= 24:
                break

    # Load Dexter's 138 + 5 full painted kawaii cards (`art/cards_kawaii/<card_id>.png` + `card_back.png`)
    _skip_sheets = {"sampler"}
    for base_d in SEARCH_DIRS:
        for sub_rel in (
            os.path.join("art", "cards_banner_v3"),
            os.path.join("art", "cards_base_v2"),
            os.path.join("Grindline", "art", "cards_base_v2"),
            os.path.join("Drops", "Art", "GRINDLINE", "cards_base_v2"),
            os.path.join("art", "cards_role"),
            os.path.join("Drops", "Art", "GRINDLINE", "cards_role"),
            # 0.8.2 (Michael: "some of the art has a different style, like dots not anime eyes"): the old drawn cards stood
            # before 220 newer paintings; they come last now, only where no painting is
            os.path.join("art", "cards_kawaii"),
            os.path.join("Grindline", "art", "cards_kawaii"),
        ):
            kc_dir = os.path.join(base_d, sub_rel)
            if os.path.isdir(kc_dir):
                for fn in sorted(os.listdir(kc_dir)):
                    if not fn.lower().endswith(".png"):
                        continue
                    stem = os.path.splitext(fn)[0].lower()
                    if stem in _skip_sheets or stem.startswith("sheet_"):
                        continue
                    if globals().get('_GL_LOAD0713') and hasattr(_GL_LOAD0713, 'maybe_pump'): _GL_LOAD0713.maybe_pump(0.34, 'Unpacking Crosstown card deck art...')
                    full_p = os.path.join(kc_dir, fn)
                    if stem == "card_back":
                        if CARD_BACK_TEX is None:
                            try:
                                CARD_BACK_TEX = _hires_tex(Image.open(full_p).convert("RGBA"))
                            except Exception:
                                pass
                        continue
                    cid_clean = stem[5:] if stem.startswith("card_") else stem
                    if cid_clean not in KAWAII_FULL_CARD_TEX:
                        try:
                            KAWAII_FULL_CARD_TEX[cid_clean] = _hires_tex(Image.open(full_p).convert("RGBA"))
                        except Exception:
                            pass

        for sub_rel in (os.path.join("art", "cards"), os.path.join("Grindline", "art", "cards")):
            cdir = os.path.join(base_d, sub_rel)
            if os.path.isdir(cdir):
                for fn in sorted(os.listdir(cdir)):
                    if not fn.lower().endswith(".png"):
                        continue
                    stem = os.path.splitext(fn)[0].lower()
                    full_p = os.path.join(cdir, fn)
                    try:
                        tx_c = _hires_tex(Image.open(full_p).convert("RGBA"))
                        if stem == "card_back" and CARD_BACK_TEX is None:
                            CARD_BACK_TEX = tx_c
                        elif stem.startswith("frame_"):
                            CARD_FRAME_TEX[stem[6:]] = tx_c
                        elif stem.startswith("card_"):
                            CARD_ART_TEX[stem[5:]] = tx_c
                        else:
                            CARD_ART_TEX[stem] = tx_c
                    except Exception:
                        pass

    alias_full_art_cards(KAWAII_FULL_CARD_TEX)

    if BOT_WEEKS is not None or SHOT or SHOT_HAND_PATH:
        print(
            f"[grindline3d] Kawaii Art: mat={BOARD_MAT_NAME} squares={prism_squares_loaded}/{len(LAZY8_SPACES)} "
            f"(+fallback={len(LAZY8_SPACES) - prism_squares_loaded}) stickers={ext_stickers_loaded} "
            f"(+fallback={len(STICKER_TEX_LIST) - ext_stickers_loaded}) cards={len(KAWAII_FULL_CARD_TEX)} "
            f"back={CARD_BACK_TEX is not None} stops={kawaii_stops_loaded}/{len(LAZY8_SPACES)} dial={CLOCK_DIAL_TEX is not None}"
        )



# ---------------------------------------------------------------------
# M12 (`GEM-15` + `GEM-07` + `GEM-16`): Kawaii UI Frame Kit & Procedural Kawaii Card Face Generator
# ---------------------------------------------------------------------
UI_KIT_TEX = {}
PROC_KAWAII_CARD_CACHE = {}

CARD_TYPE_PALETTE = {
    "shift":     {"frame": (253, 186, 140), "band": (234, 108,  48), "chip": (255, 237, 213), "tag": "SHIFT"},
    "study":     {"frame": (216, 196, 252), "band": (139,  92, 246), "chip": (243, 232, 255), "tag": "STUDY"},
    "rest":      {"frame": (167, 243, 208), "band": ( 16, 185, 129), "chip": (209, 250, 229), "tag": "REST"},
    "hustle":    {"frame": (253, 230, 138), "band": (217, 119,   6), "chip": (254, 249, 195), "tag": "HUSTLE"},
    "network":   {"frame": (165, 226, 252), "band": (  2, 132, 199), "chip": (224, 242, 254), "tag": "NETWORK"},
    "reckless":  {"frame": (253, 176, 202), "band": (225,  29,  72), "chip": (255, 228, 236), "tag": "RECKLESS"},
    "perk":      {"frame": (153, 246, 228), "band": ( 13, 148, 136), "chip": (204, 251, 241), "tag": "PERK"},
    "signature": {"frame": (245, 208, 122), "band": (180, 120,  28), "chip": (254, 243, 199), "tag": "SIGNATURE"},
    "rival":     {"frame": (254, 178, 162), "band": (220,  62,  48), "chip": (254, 226, 226), "tag": "RIVAL · AIM"},
    "aim":       {"frame": (254, 178, 162), "band": (220,  62,  48), "chip": (254, 226, 226), "tag": "RIVAL · AIM"},
    "move":      {"frame": (199, 210, 254), "band": ( 79,  70, 229), "chip": (224, 231, 255), "tag": "MOVEMENT"},
    "clutter":   {"frame": (198, 192, 204), "band": (124,  58,  78), "chip": (241, 236, 244), "tag": "CLUTTER"},
    "promise":   {"frame": (251, 196, 222), "band": (219,  39, 119), "chip": (252, 231, 243), "tag": "PROMISE"},
    "milestone": {"frame": (253, 224, 132), "band": (202, 138,   4), "chip": (254, 249, 195), "tag": "DREAM"},
    "item":      {"frame": (167, 243, 208), "band": (  5, 150, 105), "chip": (209, 250, 229), "tag": "SHOP ITEM"},
    "skip":      {"frame": (167, 243, 208), "band": ( 16, 185, 129), "chip": (209, 250, 229), "tag": "SABBATICAL"},
}


def _load_ui_font(sz, bold=True, italic=False, symbols=False):
    from PIL import ImageFont
    if symbols:                       # 0.7.16 r2: star, heart, diamond, clock and cup come from the bundled symbol face
        cands = _FONTS16.first("symbols") + (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "C:/Windows/Fonts/seguisym.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        )
    elif italic:
        cands = _FONTS16.first("italic") + (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansOblique.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Oblique.ttf",
            "C:/Windows/Fonts/ariali.ttf",
            "C:/Windows/Fonts/segoeuii.ttf",
        )
    elif bold:
        cands = _FONTS16.first("bold") + (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
        )
    else:
        cands = _FONTS16.first("rules") + (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
        )
    for fp in cands:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _load_panda_font(bold=False, italic=False):
    from panda3d.core import FontPool, Filename
    cands = (
        _FONTS16.first("italic") + (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansOblique.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Oblique.ttf",
            "C:/Windows/Fonts/ariali.ttf",
            "C:/Windows/Fonts/segoeuii.ttf",
        ) if italic else _FONTS16.first("bold") + (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
        )
    )
    for fp in cands:
        if os.path.exists(fp):
            try:
                f = FontPool.loadFont(Filename.fromOsSpecific(fp).getFullpath())
                if f:
                    try:
                        f.setPixelsPerUnit(64)
                    except Exception:
                        pass
                    return f
            except Exception:
                pass
    return None


ITALIC_PANDA_FONT = _load_panda_font(italic=True)
BOLD_PANDA_FONT = _load_panda_font(bold=True)
WINDOW_TEXT_061 = gp.window_text_061() if hasattr(gp, "window_text_061") else {}


def _card_info_061(card_id, card_name=""):
    if hasattr(gp, "card_text_info"):
        return gp.card_text_info(card_id, card_name)
    return {"flavor": "", "effect_line": ""}


def _no_bang(s):
    if not s:
        return ""
    s = str(s)
    s = re.sub(r"!+(\.{1,3})", r"\1", s)
    s = re.sub(r"!+", ".", s)
    s = re.sub(r"\.{4,}", "...", s)
    s = re.sub(r"(?<!\.)\.\.(?!\.)", ".", s)
    return s


def _fmt_money(v):
    v = float(v or 0.0)
    return f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"


_CARD_META_CACHE = {"by_id": None, "by_name": None, "heart_asks": None}


def _ensure_card_meta_index():
    if _CARD_META_CACHE["by_id"] is not None:
        return _CARD_META_CACHE
    by_id, by_name, heart_asks = {}, {}, {}

    def _reg(obj, default_rarity="", default_type=""):
        if not isinstance(obj, dict):
            return
        entry = dict(obj)
        if default_type and not entry.get("type"):
            entry["type"] = default_type
        if default_rarity and not entry.get("rarity"):
            entry["rarity"] = default_rarity
        cid = str(entry.get("id") or "").strip().lower()
        cname = str(entry.get("name") or "").strip().lower()
        ctype = str(entry.get("type") or "").strip().lower()
        if cid and cid not in by_id:
            by_id[cid] = entry
        if cname:
            by_name.setdefault((cname, ctype), entry)
            by_name.setdefault((cname, ""), entry)

    data_ref = globals().get("DATA") or LATEST_STATE.get("data") or {}
    for c in data_ref.get("starter_deck") or []:
        _reg(c, default_rarity="starter")
    for c in data_ref.get("credentials") or []:
        _reg(c, default_rarity="starter", default_type="study")
    for _pid, pinfo in (data_ref.get("paths") or {}).items():
        for _tier_k, sig in (pinfo.get("signature_cards") or {}).items():
            _reg(sig, default_rarity="signature", default_type="signature")

    dk_data = getattr(gp.DECK, "D", None) if gp.DECK is not None else None
    if not dk_data:
        dk_p = find_file("grindline_deck.json")
        if dk_p:
            try:
                with open(dk_p, encoding="utf-8") as _f:
                    dk_data = json.load(_f)
            except Exception:
                dk_data = {}
    if isinstance(dk_data, dict):
        for bucket in ("starter", "common", "uncommon", "rare", "path", "interaction", "movement"):
            for c in dk_data.get(bucket) or []:
                _reg(c, default_rarity=c.get("rarity") or bucket)
        for cl_id, cl_info in (dk_data.get("clutter_play") or {}).items():
            if isinstance(cl_info, dict):
                _reg({"id": cl_id, "name": cl_info.get("name") or cl_id.replace("_", " ").title(),
                      "type": "clutter", "rarity": "clutter", "text": cl_info.get("play", "")})

    ht_data = getattr(gp.HEART, "d", None) if gp.HEART is not None else None
    if not ht_data:
        ht_p = find_file("grindline_heart.json")
        if ht_p:
            try:
                with open(ht_p, encoding="utf-8") as _f:
                    ht_data = json.load(_f)
            except Exception:
                ht_data = {}
    if isinstance(ht_data, dict):
        for cast in ht_data.get("cast") or []:
            who_id = cast.get("id", "")
            who_def = str(cast.get("default_name") or who_id).split(" (")[0]
            for ask in cast.get("asks") or []:
                ask_copy = dict(ask)
                ask_copy["who_id"] = who_id
                ask_copy["who_default"] = who_def
                _reg(ask_copy, default_rarity="heart", default_type="promise")
                aid = str(ask.get("id") or "").strip().lower()
                anm = str(ask.get("name") or "").strip().lower()
                if aid:
                    heart_asks[aid] = ask_copy
                if anm:
                    heart_asks.setdefault(anm, ask_copy)

    _CARD_META_CACHE["by_id"] = by_id
    _CARD_META_CACHE["by_name"] = by_name
    _CARD_META_CACHE["heart_asks"] = heart_asks
    return _CARD_META_CACHE


def _lookup_card_meta(card_id="", card_name="", act=""):
    idx = _ensure_card_meta_index()
    cid = str(card_id or "").strip().lower()
    if cid and cid in idx["by_id"]:
        return idx["by_id"][cid]
    nm = str(card_name or "").strip().lower()
    act_l = str(act or "").strip().lower()
    if nm:
        return idx["by_name"].get((nm, act_l)) or idx["by_name"].get((nm, ""))
    return None


def _describe_promise_fallback_061(card_id="", card_name=""):
    idx = _ensure_card_meta_index()
    asks = idx["heart_asks"] or {}
    ask = asks.get(str(card_id or "").strip().lower()) or asks.get(str(card_name or "").strip().lower())
    if ask:
        who_id = ask.get("who_id", "")
        if gp.HEART is not None and who_id:
            who_nm = str(gp.HEART.nm(who_id)).split(" (")[0]
        else:
            who_nm = ask.get("who_default") or "Friend"
        keep = ask.get("keep") or {}
        cl = int(keep.get("closeness", 0) or 0)
        if cl > 0:
            return f"Keep Promise ({who_nm} +{cl})"
        if keep.get("joy"):
            return f"Keep Promise (+{int(keep['joy'])} Joy)"
    return "Keep Promise"


def _esc_tags(s):
    # 0.7.16: "Barista -> Hospitality Group" used to print as "Barista -) Hospitality Group"
    return re.sub(r"\s*-+>\s*", " to ", str(s or "")).replace("<", "(").replace(">", ")")


_GAIN_RE = re.compile(
    r"(\+\$[0-9,]+(?:\s*x\s*roll)?|\+[0-9]+(?:\.[0-9]+)?%?(?:h|/[a-z]+)?(?:\s+(?:Joy|Clout|Credentials|Cred|Legacy|Tier|Step|Dream step|Interview|dividends|shift pay))?|"
    r"shred\s+\d+|shields?(?:\s+one)?(?:\s+flood)?|25%\s+off|Keep\s+Promise|Free(?:\s+\w+)?)",
    re.IGNORECASE,
)
_LOSS_RE = re.compile(
    r"(-\$[0-9,]+|-[0-9]+h(?:/wk)?(?:\s*\(\d+w\))?|-[0-9]+\s+(?:Joy|Clout|Cred|Credentials|Interview|Tier)|"
    r"\+[0-9]+\s+Burnout|\+\$[0-9,]+\s+debt|1-in-6\s+flaw|lock\s+dream|Break\s+Promise|missed\s+rent|Need\s+\$[0-9,]+\s+more)",
    re.IGNORECASE,
)


def _colorize_ui_text(s, base_tag="ink"):
    txt = _esc_tags(_no_bang(s))
    # Tag negative phrases first (so -$ or -Nh match loss before anything else), avoiding nested tags
    tokens = []
    pos = 0
    combined = re.compile(f"({_LOSS_RE.pattern})|({_GAIN_RE.pattern})", re.IGNORECASE)
    for m in combined.finditer(txt):
        if m.start() > pos:
            tokens.append(txt[pos:m.start()])
        seg = m.group(0)
        tag = "loss" if m.group(1) is not None else "gain"
        tokens.append(f"<{tag}>{seg}<{base_tag}>")
        pos = m.end()
    if pos < len(txt):
        tokens.append(txt[pos:])
    return "".join(tokens)


def _apply_rich_text(txt_ent, text_str, base_color=None, bold=False, italic=False, colorize=True):
    bc = base_color or color.rgb32(36, 26, 24)
    if italic and ITALIC_PANDA_FONT is not None:
        try:
            txt_ent._font = ITALIC_PANDA_FONT
        except Exception:
            pass
    elif bold and BOLD_PANDA_FONT is not None:
        try:
            txt_ent._font = BOLD_PANDA_FONT
        except Exception:
            pass
    txt_ent.text_colors.update({
        "default": bc,
        "ink": color.rgb32(36, 26, 24),
        "gain": color.rgb32(9, 88, 82),          # 0.7.16: the three accents are darker, so they read on gold pills too
        "loss": color.rgb32(157, 23, 77),
        "muted": color.rgb32(92, 74, 68),
        "gold": color.rgb32(140, 82, 8),
        "cream": color.rgb32(254, 250, 242),
    })
    txt_ent.color = bc
    if colorize:
        base_tag = "muted" if bc == color.rgb32(92, 74, 68) else ("cream" if bc == color.rgb32(254, 250, 242) else "ink")
        txt_ent.text = _colorize_ui_text(text_str, base_tag=base_tag)
    else:
        txt_ent.text = _esc_tags(_no_bang(text_str))


DIE_TEX_CACHE = {}
ARROW_TEX_CACHE = {}


def make_die_face_tex(pip_n=6):
    """Paint a crisp 128x128 ivory kawaii d6 die face for commute rolls."""
    k = max(0, min(6, int(pip_n or 0)))
    if k in DIE_TEX_CACHE:
        return DIE_TEX_CACHE[k]
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK_RGB + (255,)
    d.rounded_rectangle([8, 10, 120, 122], radius=24, fill=(22, 18, 16, 120))
    d.rounded_rectangle([6, 6, 116, 116], radius=24, fill=(254, 250, 242, 255), outline=ink, width=5)
    d.rounded_rectangle([14, 14, 108, 108], radius=18, outline=(201, 162, 77, 220), width=3)
    pts_map = {
        1: [(61, 61)],
        2: [(36, 36), (86, 86)],
        3: [(36, 36), (61, 61), (86, 86)],
        4: [(36, 36), (86, 36), (36, 86), (86, 86)],
        5: [(36, 36), (86, 36), (61, 61), (36, 86), (86, 86)],
        6: [(36, 34), (86, 34), (36, 61), (86, 61), (36, 88), (86, 88)],
    }
    if k == 0:
        f_q = _load_ui_font(56, bold=True)
        d.text((44, 30), "?", fill=(217, 107, 39, 255), font=f_q)
    else:
        col = (217, 107, 39, 255) if k in (1, 6) else ink
        for px, py in pts_map[k]:
            d.ellipse([px - 10, py - 10, px + 10, py + 10], fill=col)
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    DIE_TEX_CACHE[k] = tx
    return tx


def make_arrow_tex(up=True):
    k = bool(up)
    if k in ARROW_TEX_CACHE:
        return ARROW_TEX_CACHE[k]
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if k:
        d.polygon([(16, 4), (29, 26), (3, 26)], fill=(15, 118, 110, 255))
    else:
        d.polygon([(3, 6), (29, 6), (16, 28)], fill=(190, 24, 93, 255))
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    ARROW_TEX_CACHE[k] = tx
    return tx


SPEAKER_TEX_CACHE = {}


def make_speaker_icon_tex(muted=False):
    k = bool(muted)
    if k in SPEAKER_TEX_CACHE:
        return SPEAKER_TEX_CACHE[k]
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = (36, 26, 24, 255)
    body_col = (244, 63, 94, 255) if k else (15, 118, 110, 255)
    # Speaker box + cone
    d.rounded_rectangle([10, 23, 21, 41], radius=3, fill=body_col, outline=ink, width=2)
    d.polygon([(19, 23), (33, 13), (33, 51), (19, 41)], fill=body_col, outline=ink)
    d.line([(19, 23), (33, 13), (33, 51), (19, 41)], fill=ink, width=2)
    if k:
        # Crisp slash + X for muted
        d.line([(39, 22), (54, 42)], fill=(190, 24, 93, 255), width=5)
        d.line([(54, 22), (39, 42)], fill=(190, 24, 93, 255), width=5)
    else:
        # Two crisp soundwave arcs
        d.arc([31, 20, 46, 44], start=-55, end=55, fill=ink, width=4)
        d.arc([36, 13, 56, 51], start=-55, end=55, fill=body_col, width=4)
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    SPEAKER_TEX_CACHE[k] = tx
    return tx


WALK_RING_TEX = None
WIDE_BTN_TEX_CACHE = {}


def make_walk_ring_tex():
    global WALK_RING_TEX
    if WALK_RING_TEX is not None:
        return WALK_RING_TEX
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, 121, 121], radius=22, outline=(255, 255, 255, 245), width=12)
    d.rounded_rectangle([14, 14, 113, 113], radius=16, outline=(255, 255, 255, 160), width=4)
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    WALK_RING_TEX = tx
    return tx


def make_wide_btn_tex(kind="normal"):
    if kind in WIDE_BTN_TEX_CACHE:
        return WIDE_BTN_TEX_CACHE[kind]
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (960, 88), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK_RGB + (255,)
    if kind == "primary":
        fill = (167, 243, 208, 255)
        edge = (15, 118, 110, 255)
    elif kind == "disabled":
        fill = (226, 232, 240, 235)
        edge = (148, 163, 184, 255)
    else:
        fill = (254, 249, 238, 255)
        edge = ink
    d.rounded_rectangle([4, 6, 956, 84], radius=18, fill=(22, 18, 16, 85))
    d.rounded_rectangle([2, 2, 952, 80], radius=18, fill=fill, outline=edge, width=4)
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    WIDE_BTN_TEX_CACHE[kind] = tx
    return tx


def make_kawaii_panel_pil(w_px, h_px, fill_rgb=(252, 247, 237), fill_alpha=244,
                          accent_rgb=(201, 162, 77), header_px=0, radius_px=26, border_px=5):
    """Paint a crisp kawaii cream-paper rounded panel with warm espresso ink outline & accent inner trim."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK_RGB + (255,)
    # Soft warm tabletop drop-shadow
    d.rounded_rectangle([5, 7, w_px - 2, h_px - 1], radius=radius_px, fill=(22, 18, 16, 110))
    # Outer espresso ink frame + warm cream paper body
    d.rounded_rectangle([2, 2, w_px - 5, h_px - 5], radius=radius_px, fill=fill_rgb + (fill_alpha,), outline=ink, width=border_px)
    if header_px > 0:
        # Top colored header band clipped inside rounded rect
        hdr_im = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
        hd = ImageDraw.Draw(hdr_im)
        hd.rounded_rectangle([2 + border_px, 2 + border_px, w_px - 5 - border_px, header_px], radius=max(8, radius_px - 8),
                             fill=accent_rgb + (248,))
        hd.rectangle([2 + border_px, max(2 + border_px, header_px - 14), w_px - 5 - border_px, header_px], fill=accent_rgb + (248,))
        im.alpha_composite(hdr_im)
        d.line([(4 + border_px, header_px), (w_px - 7 - border_px, header_px)], fill=ink, width=max(3, border_px - 1))
    # Inner accent stitch rim
    d.rounded_rectangle([2 + border_px + 3, 2 + border_px + 3, w_px - 8 - border_px, h_px - 8 - border_px],
                        radius=max(8, radius_px - 7), outline=accent_rgb + (215,), width=2)
    return im


def make_kawaii_meter_icon_pil(kind):
    """256x256 kawaii Life Meter & Hours icons (fallback until Prism's GEM-16 `Drops/Art/GRINDLINE/ui/icon_*.png` land)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK_RGB + (255,)
    pal = {
        "bankroll":    ((253, 224,  71), (202, 138,   4)),
        "clout":       ((165, 226, 252), (  2, 132, 199)),
        "credentials": ((216, 196, 252), (124,  58, 237)),
        "joy":         ((253, 186, 202), (225,  29,  72)),
        "hours":       ((167, 243, 208), ( 13, 148, 136)),
    }.get(kind, ((253, 224, 71), (202, 138, 4)))
    d.ellipse([6, 6, 122, 122], fill=(255, 255, 255, 255), outline=ink, width=5)
    d.ellipse([15, 15, 113, 113], fill=pal[0] + (255,), outline=pal[1] + (255,), width=4)
    f_ic = _load_ui_font(54, bold=True, symbols=True)
    sym = {"bankroll": "$", "clout": "★", "credentials": "◆", "joy": "♥", "hours": "◷"}.get(kind, "★")
    try:
        tb = d.textbbox((0, 0), sym, font=f_ic)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
    except Exception:
        tw, th = 34, 42
    d.text((64 - tw // 2, 58 - th // 2), sym, fill=ink, font=f_ic)
    return im


def make_kawaii_endweek_btn_pil(state="normal"):
    """512x160 4-state Kawaii pill button (`normal`, `hover`, `pressed`, `disabled`, `play_normal`, `play_hover`)."""
    from PIL import Image, ImageDraw
    pal = {
        "normal":      ((245, 166,  56), (254, 215, 130)),
        "hover":       ((252, 196,  72), (255, 240, 178)),
        "pressed":     ((217, 119,   6), (245, 158,  11)),
        "disabled":    ((168, 172, 184), (210, 214, 222)),
        "play_normal": (( 52, 196, 142), (144, 240, 198)),
        "play_hover":  (( 72, 214, 158), (176, 248, 214)),
    }.get(state, ((245, 166, 56), (254, 215, 130)))
    im = Image.new("RGBA", (512, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK_RGB + (255,)
    y_off = 4 if state == "pressed" else 0
    d.rounded_rectangle([8, 12, 504, 154], radius=38, fill=(22, 18, 16, 115))
    d.rounded_rectangle([6, 6 + y_off, 502, 148 + y_off], radius=38, fill=pal[0] + (255,), outline=ink, width=6)
    d.rounded_rectangle([16, 16 + y_off, 492, 74 + y_off], radius=26, fill=pal[1] + (155,))
    d.rounded_rectangle([16, 16 + y_off, 492, 138 + y_off], radius=28, outline=(255, 252, 240, 210), width=3)
    return im


def make_big_card_glow_pil():
    """420x580 warm golden kawaii highlight aura behind the lifted Big Card Inspector (`GEM-15` #2 & `GEM-16`)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (420, 580), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for pad, alpha in ((4, 42), (12, 76), (20, 118), (28, 175)):
        d.rounded_rectangle([pad, pad, 419 - pad, 579 - pad], radius=48 - pad // 2,
                            fill=(253, 224, 114, alpha), outline=(245, 203, 92, min(255, alpha + 55)), width=4)
    return im


def _draw_colored_pil_line(d, x, y, text_s, font):
    ink = INK_RGB + (255,)
    gain_c = (15, 118, 110, 255)
    loss_c = (190, 24, 93, 255)
    combined = re.compile(f"({_LOSS_RE.pattern})|({_GAIN_RE.pattern})", re.IGNORECASE)
    pos = 0
    cx = x
    for m in combined.finditer(text_s):
        if m.start() > pos:
            seg = text_s[pos:m.start()]
            d.text((cx, y), seg, fill=ink, font=font)
            cx += d.textlength(seg, font=font)
        seg = m.group(0)
        col = loss_c if m.group(1) is not None else gain_c
        d.text((cx, y), seg, fill=col, font=font)
        cx += d.textlength(seg, font=font)
        pos = m.end()
    if pos < len(text_s):
        d.text((cx, y), text_s[pos:], fill=ink, font=font)


CARD_FIT_0716 = {}


def paint_procedural_kawaii_card_pil(card, act="shift", ch=4, eff_str="", rules_txt="", cc=0, flavor_txt="", painted=None):
    """GEM-07 #2 + GEM-55: Paint a 480x670 (63:88) kawaii card face with cost icons, green/red effect & italic flavor."""
    from PIL import Image, ImageDraw
    ctype = str(card.get("type") or act or "shift").lower()
    if act in ("promise", "milestone", "item", "clutter", "aim"):
        ctype = act
    pal = CARD_TYPE_PALETTE.get(ctype, CARD_TYPE_PALETTE["perk"])
    W, H = 480, 670
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK_RGB + (255,)
    cream = (254, 250, 242, 255)

    # 1. Outer rounded card body + pastel type border + cream inner sheet
    d.rounded_rectangle([4, 4, W - 5, H - 5], radius=36, fill=(255, 255, 255, 255), outline=ink, width=6)
    d.rounded_rectangle([14, 14, W - 15, H - 15], radius=28, fill=pal["frame"] + (255,), outline=ink, width=4)
    d.rounded_rectangle([26, 26, W - 27, H - 27], radius=22, fill=cream, outline=pal["band"] + (220,), width=3)

    # 2. Top Title Pill + Top-Left Hours Clock Medallion (+ Cash coin badge when cc > 0)
    d.rounded_rectangle([88, 36, W - 36, 102], radius=18, fill=pal["chip"] + (255,), outline=ink, width=4)
    d.ellipse([24, 24, 104, 104], fill=(255, 252, 240, 255), outline=ink, width=5)
    d.ellipse([32, 32, 96, 96], fill=pal["band"] + (255,))
    f_hr = _load_ui_font(27, bold=True)
    hr_s = f"{ch}h"
    try:
        tb = d.textbbox((0, 0), hr_s, font=f_hr)
        d.text((64 - (tb[2] - tb[0]) // 2, 62 - (tb[3] - tb[1]) // 2 - 2), hr_s, fill=(255, 255, 255, 255), font=f_hr)
    except Exception:
        d.text((46, 50), hr_s, fill=(255, 255, 255, 255), font=f_hr)

    if cc and int(cc) > 0:
        d.rounded_rectangle([W - 118, 44, W - 44, 94], radius=14, fill=(253, 224, 71, 255), outline=ink, width=3)
        f_cc = _load_ui_font(20, bold=True)
        d.text((W - 108, 57), f"-${int(cc)}", fill=(190, 24, 93, 255), font=f_cc)

    cname = _no_bang(str(card.get("name") or act.title()))

    def _wrap_px(text_s, font, max_w):
        out_l, cur = [], ""
        for word in str(text_s).split():
            trial = word if not cur else cur + " " + word
            if cur and d.textlength(trial, font=font) > max_w:
                out_l.append(cur)
                cur = word
            else:
                cur = trial
        if cur:
            out_l.append(cur)
        return out_l

    # 0.7.16: the title is fitted by its measured width (was a fixed 13 or 18 letters a line at 23 or 19 px):
    # one line at up to 27 px when it fits, else two lines at the largest size that holds the whole name.
    title_w = (W - 130 if (cc and int(cc) > 0) else W - 56) - 116
    f_title, t_lines = None, []
    for tsz in (27, 25, 23):
        f_title = _load_ui_font(tsz, bold=True)
        if d.textlength(cname, font=f_title) <= title_w:
            t_lines = [cname]
            break
    if not t_lines:
        for tsz in (24, 22, 20, 18, 16):
            f_title = _load_ui_font(tsz, bold=True)
            t_lines = _wrap_px(cname, f_title, title_w)
            if len(t_lines) <= 2:
                break
        t_lines = t_lines[:2]
    for li, tln in enumerate(t_lines):
        yy = (52 if len(t_lines) == 1 else 41 + li * 25)
        d.text((114, yy), tln, fill=ink, font=f_title)

    # GEM-716 (Michael: "the art is not centered in the card frame when you hover"): a painted card's window was a thin
    # strip cut across a tall painting, so heads and hands were cut off. The words now take only the room they need,
    # and the painting gets the rest: up to 2.2 times as tall, with the people in its middle.
    more = 0
    if painted is not None:
        _b16 = _no_bang(rules_txt or str(card.get("text") or eff_str or cname))
        for sz in (28, 26, 24):                      # the words stay at 24 or more: the picture never costs them size
            _fe, _ff = _load_ui_font(sz, bold=True), _load_ui_font(max(15, min(22, sz - 5)), bold=False, italic=True)
            _nl = len(_wrap_px(_b16, _fe, W - 112)) * (sz + 6)
            if flavor_txt:
                _nl += 14 + len(_wrap_px(f"\"{_no_bang(flavor_txt)}\"", _ff, W - 112)) * (max(15, min(22, sz - 5)) + 5)
            more = max(more, min(150, 236 - _nl))
            if more >= 76:
                break

    # 3. Kawaii Art Window. 0.7.16 (Michael, 12-21: "the writing needs to be larger so folks dont struggle to read
    # the cards"): the mascot window is 44 px shorter (y = 112..270) and the text box 44 px taller, so the rules
    # text goes from 20 px to as much as 28 px on the 480-wide face, the flavor line from 17 to 22, the title from
    # 23 to 26 and the bottom pill from 21 to 24. The mascot is painted on a scratch layer and set in at 78%.
    d.rounded_rectangle([40, 112, W - 41, 270], radius=20, fill=pal["chip"] + (255,), outline=ink, width=4)
    scratch = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(scratch)
    ds.ellipse([136, 126, 344, 304], fill=(255, 255, 255, 185))
    mood_map = {
        "clutter": "sigh", "reckless": "starry", "rival": "wink", "aim": "wink",
        "rest": "happy", "network": "joy", "study": "scholar", "hustle": "money",
        "promise": "happy", "milestone": "starry", "item": "joy", "move": "curious",
    }
    mood = mood_map.get(ctype, "happy")
    body_c = pal["frame"] + (255,)
    if ctype == "clutter":
        for bx_o, by_o, br in ((200, 224, 48), (280, 224, 48), (240, 192, 56), (240, 242, 50)):
            ds.ellipse([bx_o - br, by_o - br, bx_o + br, by_o + br], fill=(214, 206, 222, 255), outline=ink, width=4)
        ds.ellipse([184, 174, 296, 268], fill=(228, 222, 235, 255))
        _draw_kawaii_face(ds, 240, 222, "sigh", (244, 138, 158))
        ds.rounded_rectangle([198, 126, 282, 160], radius=12, fill=pal["band"] + (255,), outline=ink, width=3)
        f_tag_s = _load_ui_font(17, bold=True)
        ds.text((212, 133), "SHRED", fill=(255, 255, 255, 255), font=f_tag_s)
    else:
        ds.polygon([(174, 188), (188, 136), (224, 164)], fill=body_c, outline=ink)
        ds.polygon([(306, 188), (292, 136), (256, 164)], fill=body_c, outline=ink)
        ds.ellipse([170, 158, 310, 286], fill=body_c, outline=ink, width=5)
        _draw_kawaii_face(ds, 240, 222, mood, (249, 138, 148))
        ds.ellipse([306, 232, 370, 296], fill=(255, 252, 240, 255), outline=ink, width=4)
        f_em = _load_ui_font(28, bold=True, symbols=True)
        prop_sym = {
            "network": "★", "rest": "☕", "hustle": "$", "study": "◆",
            "promise": "♥", "milestone": "★", "move": "»", "item": "*",
        }.get(ctype, "★")
        ds.text((324, 246), prop_sym, fill=pal["band"] + (255,), font=f_em)

    _m = scratch.crop((120, 116, 380, 312))
    _m = _m.resize((int(_m.width * 0.78), int(_m.height * 0.78)), Image.LANCZOS)
    if painted is None:
        im.alpha_composite(_m, (W // 2 - _m.width // 2, 191 - _m.height // 2))
    else:
        d.rounded_rectangle([40, 112, W - 41, 270 + more], radius=20, fill=pal["chip"] + (255,), outline=ink, width=4)
        _pw, _ph = W - 88, 151 + more                # inside the frame's line: x 44..435, y 116..266 + more
        _pm = Image.new("L", (_pw, _ph), 0)
        ImageDraw.Draw(_pm).rounded_rectangle([0, 0, _pw - 1, _ph - 1], 17, fill=255)
        im.paste(painted(_pw, _ph).convert("RGBA"), (44, 116), _pm)

    # 4. Type & Rarity Ribbon (y = 278..316)
    rar = str(card.get("rarity", "starter" if ctype != "clutter" else "clutter")).upper()
    d.rounded_rectangle([40, 278 + more, W - 41, 316 + more], radius=12, fill=pal["band"] + (255,), outline=ink, width=3)
    f_rib = _load_ui_font(19, bold=True)
    rib_txt = f"{pal['tag']}  ·  {rar}"
    try:
        tb = d.textbbox((0, 0), rib_txt, font=f_rib)
        d.text((W // 2 - (tb[2] - tb[0]) // 2, 286 + more), rib_txt, fill=(255, 255, 255, 255), font=f_rib)
    except Exception:
        d.text((90, 286 + more), rib_txt, fill=(255, 255, 255, 255), font=f_rib)

    # 5. Effect + Italic Flavor Text Box (y = 324..578): the largest type that shows the whole rules text
    d.rounded_rectangle([40, 324 + more, W - 41, 578], radius=16, fill=(255, 253, 248, 255), outline=ink, width=3)
    body_s = _no_bang(rules_txt or str(card.get("text") or eff_str or cname))
    box_w, box_h = W - 112, 236 - more
    eff_lines, fl_lines, f_eff, f_flav, eff_step, fl_step = [], [], None, None, 30, 24

    for sz in (28, 26, 24, 22, 20, 18, 16):
        f_eff = _load_ui_font(sz, bold=True)
        eff_step = sz + 6
        eff_lines = _wrap_px(body_s, f_eff, box_w)
        fl_sz = max(15, min(22, sz - 5))
        f_flav = _load_ui_font(fl_sz, bold=False, italic=True)
        fl_step = fl_sz + 5
        fl_lines = _wrap_px(f"\"{ _no_bang(flavor_txt) }\"", f_flav, box_w) if flavor_txt else []
        need = len(eff_lines) * eff_step + ((14 + len(fl_lines) * fl_step) if fl_lines else 0)
        if need <= box_h:
            break
        if sz <= 20 and fl_lines:                    # small type and still too long: the rules outrank the flavor
            room = box_h - len(eff_lines) * eff_step - 14
            fl_lines = fl_lines[:max(0, room // fl_step)]
            if len(eff_lines) * eff_step + ((14 + len(fl_lines) * fl_step) if fl_lines else 0) <= box_h:
                break
    try:                                             # kept for tools/test_0716_text.py: type size and whether all of it fits
        CARD_FIT_0716[cname] = (int(getattr(f_eff, "size", 0) or 0), len(eff_lines),
                                len(eff_lines) * eff_step <= box_h, len(fl_lines))
    except Exception:
        pass
    for li, rln in enumerate(eff_lines):
        _draw_colored_pil_line(d, 56, 336 + more + li * eff_step, rln, f_eff)
    if fl_lines:
        fy = 336 + more + len(eff_lines) * eff_step + 6
        d.line([(56, fy), (W - 56, fy)], fill=(214, 204, 186, 255), width=2)
        for li, fln in enumerate(fl_lines):
            d.text((56, fy + 8 + li * fl_step), fln, fill=(92, 74, 68, 255), font=f_flav)

    # 6. Bottom Cost & Effect Pill (y = 588..634)
    d.rounded_rectangle([40, 588, W - 41, 634], radius=14, fill=pal["chip"] + (255,), outline=ink, width=4)
    f_chip = _load_ui_font(24, bold=True)
    cost_bits = [f"{ch}h"] + ([f"-${int(cc)}"] if cc and int(cc) > 0 else [])
    chip_s = _no_bang(f"{' / '.join(cost_bits)}  ·  {eff_str}" if eff_str else " / ".join(cost_bits))
    try:
        tb = d.textbbox((0, 0), chip_s, font=f_chip)
        cx_p = max(52, W // 2 - (tb[2] - tb[0]) // 2)
    except Exception:
        cx_p = 72
    try:                                             # a long cost line steps down in size before it leaves the pill
        for _csz in (24, 22, 20, 18, 16):
            f_chip = _load_ui_font(_csz, bold=True)
            _cw = d.textlength(chip_s, font=f_chip)
            if _cw <= W - 104:
                break
        cx_p = max(52, int(W // 2 - _cw // 2))
    except Exception:
        pass
    _draw_colored_pil_line(d, cx_p, 597, chip_s, f_chip)
    return im


# 0.7.8 (GEM-208 / Prism GEM-168): the legacy starter ids are the same cards as the new starters,
# so they borrow Prism's full art instead of falling back to a painted card.
FULL_ART_ALIASES = {"shift_1": "st_standard", "shift_2": "st_standard", "shift_3": "st_standard",
                    "shift_4": "st_standard", "shift_5": "st_standard",
                    "study_1": "st_class", "study_2": "st_class",
                    # 0.7.9 (GEM-209): ten of Prism's pictures carry working names; point them at their cards
                    "c_birthday": "c_bday", "c_dogs": "c_dogwalk", "c_doubleback": "c_double",
                    "c_assembly": "c_ikea", "c_linkedup": "c_linkedin", "c_trainee": "c_train_new",
                    "i_hr": "i_hr_cc", "i_bounce": "i_reply_back", "i_spreadsheet": "i_leak", "i_monitor": "i_unplug"}


def alias_full_art_cards(table):
    n = 0
    for alias, src in FULL_ART_ALIASES.items():
        if src in table and alias not in table:
            table[alias] = table[src]
            n += 1
    return n


RACK_FACE_CACHE_0716 = {}


def paint_rack_face_0716(card, act="shift", ch=4, cc=0):
    """0.7.16 r2 (Michael: "the text is not a good size"; Dexter's design point of 12-21): the small card in the
    hand rack. The rack card is about 140 px wide, so the full face's rules text came out at 6 px and nobody
    could read it. The rack face carries only what can be read at that size: the hours, the name in large
    letters, and the picture. The rules are one hover away, on the large card."""
    from PIL import Image, ImageDraw
    ctype = str(card.get("type") or act or "shift").lower()
    if act in ("promise", "milestone", "item", "clutter", "aim"):
        ctype = act
    pal = CARD_TYPE_PALETTE.get(ctype, CARD_TYPE_PALETTE["perk"])
    W, H = 480, 670
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK_RGB + (255,)
    cream = (254, 250, 242, 255)
    d.rounded_rectangle([4, 4, W - 5, H - 5], radius=36, fill=(255, 255, 255, 255), outline=ink, width=6)
    d.rounded_rectangle([14, 14, W - 15, H - 15], radius=28, fill=pal["frame"] + (255,), outline=ink, width=4)
    d.rounded_rectangle([26, 26, W - 27, H - 27], radius=22, fill=cream, outline=pal["band"] + (220,), width=3)
    # the name: up to three lines, as large as holds the whole name
    cname = _no_bang(str(card.get("name") or act.title()))
    box_w, box_top, box_bot = W - 84, 40, 262
    d.rounded_rectangle([36, box_top - 6, W - 37, box_bot], radius=20, fill=pal["chip"] + (255,), outline=ink, width=4)

    def _wrap(font):
        out_l, cur = [], ""
        for word in cname.split():
            trial = word if not cur else cur + " " + word
            if cur and d.textlength(trial, font=font) > box_w:
                out_l.append(cur)
                cur = word
            else:
                cur = trial
        if cur:
            out_l.append(cur)
        return out_l

    f_t, lines = None, [cname]
    for tsz in (66, 62, 58, 54, 50, 46, 42, 38):
        f_t = _load_ui_font(tsz, bold=True)
        lines = _wrap(f_t)
        if len(lines) <= 3 and all(d.textlength(ln, font=f_t) <= box_w for ln in lines) and len(lines) * (tsz + 6) <= (box_bot - box_top - 8):
            break
    lh = f_t.size + 6
    y0 = box_top + ((box_bot - box_top) - lh * len(lines)) // 2 - 4
    for li, ln in enumerate(lines[:3]):
        tw = d.textlength(ln, font=f_t)
        d.text((W // 2 - tw // 2, y0 + li * lh), ln, fill=ink, font=f_t)
    # the picture: the type's mascot, large
    scratch = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(scratch)
    mood_map = {
        "clutter": "sigh", "reckless": "starry", "rival": "wink", "aim": "wink",
        "rest": "happy", "network": "joy", "study": "scholar", "hustle": "money",
        "promise": "happy", "milestone": "starry", "item": "joy", "move": "curious",
    }
    body_c = pal["frame"] + (255,)
    if ctype == "clutter":
        for bx_o, by_o, br in ((200, 224, 48), (280, 224, 48), (240, 192, 56), (240, 242, 50)):
            ds.ellipse([bx_o - br, by_o - br, bx_o + br, by_o + br], fill=(214, 206, 222, 255), outline=ink, width=4)
        ds.ellipse([184, 174, 296, 268], fill=(228, 222, 235, 255))
        _draw_kawaii_face(ds, 240, 222, "sigh", (244, 138, 158))
    else:
        ds.polygon([(174, 188), (188, 136), (224, 164)], fill=body_c, outline=ink)
        ds.polygon([(306, 188), (292, 136), (256, 164)], fill=body_c, outline=ink)
        ds.ellipse([170, 158, 310, 286], fill=body_c, outline=ink, width=5)
        _draw_kawaii_face(ds, 240, 222, mood_map.get(ctype, "happy"), (249, 138, 148))
    _m = scratch.crop((120, 116, 380, 312))
    _m = _m.resize((int(_m.width * 1.02), int(_m.height * 1.02)), Image.LANCZOS)
    im.alpha_composite(_m, (W // 2 - _m.width // 2, 372 - _m.height // 2))
    # the kind of card, as a coloured band (the words are on the large card)
    d.rounded_rectangle([36, 478, W - 37, 520], radius=14, fill=pal["band"] + (255,), outline=ink, width=3)
    f_rib = _load_ui_font(30, bold=True)
    rib = str(pal.get("tag") or ctype).upper()
    tw = d.textlength(rib, font=f_rib)
    d.text((W // 2 - tw // 2, 481), rib, fill=(255, 255, 255, 255), font=f_rib)
    return im


def get_rack_face_tex_0716(card, act="shift", ch=4, cc=0):
    key = (str(card.get("id", "")).lower() or str(card.get("name", "")), act, str(card.get("rarity", "")))
    if key not in RACK_FACE_CACHE_0716:
        tx = Texture(paint_rack_face_0716(card, act=act, ch=ch, cc=cc))
        try:
            tx.filtering = "mipmap"
        except Exception:
            tx.filtering = "bilinear"
        RACK_FACE_CACHE_0716[key] = tx
    return RACK_FACE_CACHE_0716[key]


def get_or_make_kawaii_card_tex(card, act="shift", ch=4, eff_str="", rules_txt="", cc=0, flavor_txt=""):
    """Return Dexter's `art/cards_kawaii/<id>.png` if present, else a cached procedural kawaii card texture!"""
    cid_key = str(card.get("id", "")).lower()
    if cid_key in KAWAII_FULL_CARD_TEX:
        return KAWAII_FULL_CARD_TEX[cid_key], True
    if not flavor_txt:
        _inf = _card_info_061(card.get("id", ""), card.get("name", ""))
        flavor_txt = _inf.get("flavor", "")
        if not rules_txt and _inf.get("effect_line"):
            rules_txt = _inf["effect_line"]
    cache_k = (
        cid_key or str(card.get("name", "")), act, str(card.get("rarity", "")),
        int(ch), int(cc or 0), str(eff_str), str(rules_txt)[:24], str(flavor_txt)[:24],
    )
    if cache_k not in PROC_KAWAII_CARD_CACHE:
        pil_c = paint_procedural_kawaii_card_pil(
            card, act=act, ch=ch, eff_str=eff_str, rules_txt=rules_txt, cc=cc, flavor_txt=flavor_txt,
        )
        tx = Texture(pil_c)
        try:
            tx.filtering = "mipmap"
        except Exception:
            tx.filtering = "bilinear"
        PROC_KAWAII_CARD_CACHE[cache_k] = tx
    return PROC_KAWAII_CARD_CACHE[cache_k], False


HERALD_CAT_STYLE = {
    "market":       {"accent": (202, 138,   4), "fill": (254, 243, 199), "tag": "MARKET BOARD"},
    "weather_city": {"accent": (  2, 132, 199), "fill": (224, 242, 254), "tag": "WEATHER & CITY"},
    "work":         {"accent": (217, 107,  39), "fill": (255, 237, 213), "tag": "WORK & CAREER"},
    "gossip":       {"accent": (124,  58, 237), "fill": (243, 232, 255), "tag": "CROSSTOWN GOSSIP"},
}
HERALD_ICON_CACHE = {}
HERALD_SHEET_CACHE = {}


def make_herald_icon_tex(category="market", protected=False, count=1):
    """GEM-18: Crisp 128x128 kawaii Crosstown Herald icon for the top bar (category stripe, optional shield & 2x pip)."""
    k = (str(category or "market"), bool(protected), max(1, int(count or 1)))
    if k in HERALD_ICON_CACHE:
        return HERALD_ICON_CACHE[k]
    from PIL import Image, ImageDraw
    st = HERALD_CAT_STYLE.get(k[0], HERALD_CAT_STYLE["market"])
    acc, fill = st["accent"] + (255,), st["fill"] + (255,)
    ink = INK_RGB + (255,)
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Soft circular medallion backing
    d.ellipse([6, 6, 122, 122], fill=(255, 252, 244, 255), outline=ink, width=5)
    d.ellipse([13, 13, 115, 115], fill=fill, outline=acc, width=3)
    # Folded newsprint sheet
    d.rounded_rectangle([24, 28, 96, 102], radius=8, fill=(254, 250, 242, 255), outline=ink, width=4)
    d.rounded_rectangle([88, 38, 104, 100], radius=6, fill=(238, 230, 214, 255), outline=ink, width=3)
    d.rectangle([28, 32, 92, 48], fill=acc)
    d.line([(28, 49), (92, 49)], fill=ink, width=3)
    # Mini headline & columns
    d.rectangle([33, 56, 86, 64], fill=ink)
    d.rectangle([33, 70, 56, 92], fill=acc)
    d.line([(62, 72), (86, 72)], fill=ink, width=4)
    d.line([(62, 81), (86, 81)], fill=ink, width=4)
    d.line([(62, 90), (80, 90)], fill=ink, width=4)
    if k[2] >= 2:
        d.ellipse([84, 6, 122, 44], fill=(245, 158, 11, 255), outline=ink, width=4)
        f_num = _load_ui_font(22, bold=True)
        d.text((96, 12), str(k[2]), fill=(255, 255, 255, 255), font=f_num)
    if k[1]:
        # Emerald shield pip when player owns a matching counter!
        d.polygon([(88, 76), (118, 76), (118, 100), (103, 120), (88, 100)],
                  fill=(16, 185, 129, 255), outline=ink)
        d.line([(95, 96), (102, 104), (112, 88)], fill=(255, 255, 255, 255), width=4)
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    HERALD_ICON_CACHE[k] = tx
    return tx


def make_herald_broadsheet_tex(category="market", protected=False):
    """GEM-18: Crisp 1120x630 Crosstown Herald newspaper broadsheet backdrop matching 1:1 camera.ui coordinates."""
    k = (str(category or "market"), bool(protected))
    if k in HERALD_SHEET_CACHE:
        return HERALD_SHEET_CACHE[k]
    from PIL import Image, ImageDraw
    st = HERALD_CAT_STYLE.get(k[0], HERALD_CAT_STYLE["market"])
    acc, chip = st["accent"] + (255,), st["fill"] + (255,)
    ink = INK_RGB + (255,)
    W, H = 1120, 630
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Warm broadsheet newsprint body
    d.rounded_rectangle([4, 4, W - 5, H - 5], radius=22, fill=(253, 248, 236, 252), outline=ink, width=6)
    # Dark ink newspaper masthead bar (`py = 16..94`)
    d.rounded_rectangle([18, 16, W - 19, 94], radius=14, fill=(36, 26, 24, 255), outline=ink, width=4)
    d.line([(26, 102), (W - 27, 102)], fill=acc, width=4)
    d.line([(26, 108), (W - 27, 108)], fill=ink, width=2)
    # Left editorial illustration medallion (`px = 34..216, py = 122..298`)
    d.rounded_rectangle([34, 122, 216, 298], radius=22, fill=chip, outline=ink, width=5)
    d.ellipse([54, 140, 196, 280], fill=(255, 252, 244, 225), outline=acc, width=3)
    if k[0] == "market":
        # Kawaii rising/moving chart bars + coin
        for bx, bh, bc in ((82, 34, (56, 189, 248)), (110, 56, st["accent"]), (138, 74, (16, 185, 129))):
            d.rounded_rectangle([bx, 246 - bh, bx + 20, 246], radius=4, fill=bc + (255,), outline=ink, width=3)
        d.ellipse([134, 152, 174, 192], fill=(253, 224, 71, 255), outline=ink, width=3)
    elif k[0] == "weather_city":
        # Kawaii rain cloud + umbrella motif
        for cx, cy, cr in ((96, 190, 24), (124, 178, 30), (154, 192, 22)):
            d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(186, 230, 253, 255), outline=ink, width=3)
        d.pieslice([82, 206, 168, 274], 180, 360, fill=acc, outline=ink, width=3)
        d.line([(125, 206), (125, 260)], fill=ink, width=4)
    elif k[0] == "work":
        # Kawaii briefcase + star badge
        d.rounded_rectangle([82, 186, 168, 248], radius=12, fill=acc, outline=ink, width=4)
        d.rounded_rectangle([108, 170, 142, 190], radius=6, fill=chip, outline=ink, width=3)
        d.line([(84, 212), (166, 212)], fill=ink, width=3)
    else:
        # Gossip spotlight / star burst
        d.ellipse([90, 174, 160, 244], fill=acc, outline=ink, width=4)
        d.ellipse([108, 192, 142, 226], fill=(253, 224, 71, 255), outline=ink, width=3)
    # Right story frame (`px = 232..1086, py = 122..298`)
    d.rounded_rectangle([232, 122, W - 34, 298], radius=16, fill=(255, 253, 248, 245), outline=(214, 204, 186, 255), width=3)
    # What-Changed Effect Callout Box (`px = 34..1086, py = 312..424`)
    d.rounded_rectangle([34, 312, W - 34, 424], radius=16, fill=(254, 243, 199, 235), outline=acc, width=4)
    # Carry-over / Counter Shield Strip (`px = 34..1086, py = 436..522`)
    sh_fill = (209, 250, 229, 240) if k[1] else (241, 245, 249, 235)
    sh_out  = (16, 185, 129, 255) if k[1] else (148, 163, 184, 255)
    d.rounded_rectangle([34, 436, W - 34, 522], radius=14, fill=sh_fill, outline=sh_out, width=3)
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    HERALD_SHEET_CACHE[k] = tx
    return tx


# ---------------------------------------------------------------------
# P1 GEM-23: Framed "INCOMING!" Rival & Barnaby Quill Kawaii Cut-In Assets
# ---------------------------------------------------------------------
CUTIN_THEME_STYLE = {
    "sabotage": {"accent": (220,  38,  38), "fill": (254, 226, 226), "header_bg": (127,  29,  29)},
    "steal":    {"accent": (217, 107,  39), "fill": (255, 237, 213), "header_bg": (124,  45,  18)},
    "move":     {"accent": ( 37,  99, 235), "fill": (219, 234, 254), "header_bg": ( 30,  58, 138)},
    "con":      {"accent": (124,  58, 237), "fill": (243, 232, 255), "header_bg": ( 76,  29, 149)},
    "pay":      {"accent": ( 13, 148, 136), "fill": (204, 251, 241), "header_bg": ( 19,  78,  74)},
    "barnaby":  {"accent": (202, 138,   4), "fill": (254, 243, 199), "header_bg": ( 58,  38,  74)},
}
CUTIN_SHEET_CACHE = {}
CUTIN_EMBLEM_CACHE = {}


def load_cutin_data():
    """Load Archimedes GEM-44 cut-in quips (`grindline_cutins.json` / `GRL_cutin-quips_ARCHIMEDES_v1.json`) with clean fallbacks."""
    cp = find_file(
        "grindline_cutins.json",
        "GRL_cutin-quips_ARCHIMEDES_v1.json",
        os.path.join("words_0.6.0", "GRL_cutin-quips_ARCHIMEDES_v1.json"),
        os.path.join("Drops", "GRINDLINE", "words_0.6.0", "GRL_cutin-quips_ARCHIMEDES_v1.json"),
    )
    if cp:
        try:
            with open(cp, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict) and "incoming_headers" in d:
                return d
        except Exception:
            pass
    return {
        "incoming_headers": {
            "sabotage": "INCOMING: OFFICE SABOTAGE",
            "steal": "INCOMING: RIVAL POACH",
            "move": "INCOMING: COMMUTE DETOUR",
            "con": "INCOMING: 'SURE THING' ALERT",
            "barnaby": "PURVEYOR ON THE CORNER",
        },
        "rival_incoming_quips": {},
        "barnaby_arrival_cutins": [
            "Friend! Step closer—not too close, the suitcase is shy.",
            "Ah, my favorite customer. Don't tell Tanner. Or Sloane. Especially Sloane.",
        ],
        "counter_slam_lines": {
            "i_not_today": {"button_label": "SLAM: NOT TODAY", "quip": "Not today. You shut the door cleanly."},
            "i_bounce": {"button_label": "SLAM: REPLY-ALL BACK", "quip": "Reply-All Back. Straight onto {from}'s desk."},
            "i_hr": {"button_label": "SLAM: HR WAS CC'D", "quip": "HR was copied in. {from} is invited to a quiet chat."},
            "i_ooo": {"button_label": "SLAM: OUT OF OFFICE", "quip": "Out of Office engaged. Smug and untouchable."},
        },
    }


def load_voice_hd_for_cutins():
    vp = find_file("grindline_voice_hd.json")
    if vp:
        try:
            with open(vp, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


CUTIN_DATA = load_cutin_data()
CUTIN_VHD = load_voice_hd_for_cutins()


def make_cutin_emblem_tex(theme_key="sabotage"):
    """96x96 crisp kawaii cut-in corner emblem (warning burst for rival incoming, brass coin/suitcase for Barnaby)."""
    k = str(theme_key or "sabotage")
    if k in CUTIN_EMBLEM_CACHE:
        return CUTIN_EMBLEM_CACHE[k]
    from PIL import Image, ImageDraw
    st = CUTIN_THEME_STYLE.get(k, CUTIN_THEME_STYLE["sabotage"])
    acc, fill = st["accent"] + (255,), st["fill"] + (255,)
    ink = INK_RGB + (255,)
    im = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if k == "barnaby":
        d.ellipse([6, 6, 90, 90], fill=(254, 243, 199, 255), outline=ink, width=4)
        d.rounded_rectangle([24, 34, 72, 68], radius=8, fill=(124, 70, 34, 255), outline=ink, width=4)
        d.arc([36, 22, 60, 38], 180, 360, fill=ink, width=4)
        d.rectangle([26, 48, 70, 54], fill=(245, 203, 92, 255))
    else:
        pts = []
        for idx_p in range(16):
            ang = math.radians(-90 + idx_p * 22.5)
            rad = 43 if idx_p % 2 == 0 else 29
            pts.append((48 + math.cos(ang) * rad, 48 + math.sin(ang) * rad))
        d.polygon(pts, fill=acc, outline=ink)
        d.ellipse([24, 24, 72, 72], fill=fill, outline=ink, width=3)
        f_ex = _load_ui_font(36, bold=True)
        d.text((40, 26), "!", fill=acc, font=f_ex)
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    CUTIN_EMBLEM_CACHE[k] = tx
    return tx


_CUTIN_GLOW_TEX = {}


def make_cutin_glow_tex():
    """GEM-23: Cached 640x128 rounded-pill emerald-gold highlight aura behind SLAM COUNTER CARD button(s)."""
    if "pill" in _CUTIN_GLOW_TEX:
        return _CUTIN_GLOW_TEX["pill"]
    from PIL import Image, ImageDraw
    W, H = 640, 128
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for pad, alpha, fill_rgb, out_rgb in (
        (2, 55, (52, 211, 153), (110, 231, 183)),
        (8, 105, (110, 231, 183), (253, 224, 114)),
        (14, 165, (253, 224, 114), (16, 185, 129)),
        (20, 225, (167, 243, 208), (245, 158, 11)),
    ):
        r = max(14, (H - 2 * pad) // 2)
        d.rounded_rectangle(
            [pad, pad, W - 1 - pad, H - 1 - pad],
            radius=r,
            fill=fill_rgb + (alpha,),
            outline=out_rgb + (min(255, alpha + 45),),
            width=3,
        )
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    _CUTIN_GLOW_TEX["pill"] = tx
    return tx


def make_cutin_sheet_tex(theme_key="sabotage", has_counter=False):
    """GEM-23: Crisp 1140x640 (1px = 0.001 UI units) kawaii comic cut-in backdrop with speed-lines & speech bubble."""
    k = (str(theme_key or "sabotage"), bool(has_counter))
    if k in CUTIN_SHEET_CACHE:
        return CUTIN_SHEET_CACHE[k]
    from PIL import Image, ImageDraw
    st = CUTIN_THEME_STYLE.get(k[0], CUTIN_THEME_STYLE["sabotage"])
    acc, fill, hdr = st["accent"] + (255,), st["fill"] + (255,), st["header_bg"] + (255,)
    ink = INK_RGB + (255,)
    W, H = 1140, 640
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Outer warm cream card body
    d.rounded_rectangle([4, 4, W - 5, H - 5], radius=22, fill=(253, 248, 236, 252), outline=ink, width=6)
    # Top comic header bar (`py = 16..86`)
    d.rounded_rectangle([18, 16, W - 19, 86], radius=14, fill=hdr, outline=ink, width=4)
    d.line([(24, 92), (W - 25, 92)], fill=acc, width=4)

    # Left portrait stage (`px = 26..292, py = 100..444`) with clipped radial manga speed-lines!
    stage_w, stage_h = 266, 344
    stage_im = Image.new("RGBA", (stage_w, stage_h), fill)
    sd = ImageDraw.Draw(stage_im)
    cx_s, cy_s = stage_w // 2, 152
    for ray_i in range(16):
        a0 = math.radians(ray_i * 22.5)
        a1 = math.radians(ray_i * 22.5 + 8.5)
        poly = [
            (cx_s, cy_s),
            (cx_s + math.cos(a0) * 320, cy_s + math.sin(a0) * 320),
            (cx_s + math.cos(a1) * 320, cy_s + math.sin(a1) * 320),
        ]
        sd.polygon(poly, fill=(255, 252, 244, 155))
    sd.ellipse([cx_s - 94, cy_s - 94, cx_s + 94, cy_s + 94], fill=(255, 252, 246, 230), outline=acc, width=4)
    mask_st = Image.new("L", (stage_w, stage_h), 0)
    ImageDraw.Draw(mask_st).rounded_rectangle([0, 0, stage_w - 1, stage_h - 1], radius=20, fill=255)
    stage_im.putalpha(Image.composite(stage_im.getchannel("A"), Image.new("L", (stage_w, stage_h), 0), mask_st))
    im.alpha_composite(stage_im, (26, 100))
    d.rounded_rectangle([26, 100, 292, 444], radius=20, outline=ink, width=5)
    # Portrait speaker nameplate pill (`px = 38..280, py = 396..434`)
    d.rounded_rectangle([38, 396, 280, 434], radius=14, fill=(255, 252, 244, 250), outline=ink, width=3)

    # Right Comic Speech Bubble (`px = 310..1114, py = 100..218`) with pointer tail to portrait
    d.rounded_rectangle([310, 100, W - 26, 218], radius=18, fill=(255, 253, 248, 252), outline=ink, width=4)
    d.polygon([(284, 174), (313, 150), (313, 188)], fill=(255, 253, 248, 252))
    d.line([(312, 150), (284, 174), (312, 188)], fill=ink, width=4)

    # Right Card / Deal Details Box (`px = 310..1114, py = 230..444`)
    d.rounded_rectangle([310, 230, W - 26, 444], radius=18, fill=(255, 252, 244, 250), outline=acc, width=4)
    d.rounded_rectangle([318, 238, W - 34, 284], radius=12, fill=fill)

    # Bottom CTA Strip (`px = 26..1114, py = 456..622`)
    if k[1]:
        cta_fill, cta_out = (209, 250, 229, 248), (16, 185, 129, 255)
    else:
        cta_fill, cta_out = (244, 239, 228, 245), (180, 168, 148, 255)
    d.rounded_rectangle([26, 456, W - 26, 622], radius=18, fill=cta_fill, outline=cta_out, width=4)

    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    CUTIN_SHEET_CACHE[k] = tx
    return tx


FINALE_DIST_ACCENT = {
    "Southside":  (217, 107,  39),
    "Northgate":  ( 59, 110, 140),
    "Midtown":    ( 92, 107, 120),
    "Harborline": (184, 135,  24),
}
FINALE_SHEET_CACHE = {}


def make_finale_broadsheet_tex(district="Southside"):
    """GEM-24: Crisp 1280x740 Crosstown Herald Front Page backdrop matching Quill's GEM-13 Crosstown Paper look."""
    dk = str(district or "Southside")
    if dk in FINALE_SHEET_CACHE:
        return FINALE_SHEET_CACHE[dk]
    from PIL import Image, ImageDraw
    acc = FINALE_DIST_ACCENT.get(dk, (217, 107, 39)) + (255,)
    paper = (246, 240, 225, 254)
    paper_dark = (235, 226, 204, 252)
    box_border = (191, 180, 156, 255)
    rule_col = (45, 41, 37, 255)
    ink = (30, 28, 26, 255)
    W, H = 1280, 740
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Drop shadow + warm newsprint broadsheet with top district accent bar
    d.rounded_rectangle([6, 8, W - 2, H - 2], radius=16, fill=(14, 12, 10, 135))
    d.rounded_rectangle([2, 2, W - 6, H - 6], radius=16, fill=paper, outline=ink, width=4)
    d.rounded_rectangle([4, 4, W - 8, 18], radius=12, fill=acc)
    d.rectangle([4, 12, W - 8, 20], fill=acc)

    # Double-rule masthead underline (`py = 96, 102`) + Dateline rules (`py = 108, 140`)
    d.line([(32, 95), (W - 36, 95)], fill=rule_col, width=4)
    d.line([(32, 102), (W - 36, 102)], fill=rule_col, width=2)
    d.line([(32, 110), (W - 36, 110)], fill=rule_col, width=1)
    d.rounded_rectangle([470, 114, 810, 137], radius=4, fill=acc)
    d.line([(32, 142), (W - 36, 142)], fill=rule_col, width=3)

    # Lead headline separator (`py = 250`)
    d.line([(32, 250), (W - 36, 250)], fill=rule_col, width=2)

    # Left Story Column subtle rule + Right Column Sidebar Boxes (`#EBE2CC`)
    d.rectangle([32, 262, 728, 576], fill=(250, 246, 236, 230), outline=(215, 206, 188, 255), width=2)
    d.rectangle([746, 262, W - 34, 424], fill=paper_dark, outline=box_border, width=2)
    d.line([(762, 294), (W - 50, 294)], fill=(157, 146, 124, 255), width=2)
    d.rectangle([746, 434, W - 34, 576], fill=paper_dark, outline=box_border, width=2)
    d.line([(762, 466), (W - 50, 466)], fill=(157, 146, 124, 255), width=2)

    # Dark CTSE Closing Tape Bar (`py = 584..622`)
    d.rounded_rectangle([32, 584, W - 34, 622], radius=6, fill=ink)
    d.line([(32, 632), (W - 34, 632)], fill=box_border, width=2)

    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        tx.filtering = "bilinear"
    FINALE_SHEET_CACHE[dk] = tx
    return tx


def load_ui_frame_kit():
    """Load all 15/15 Prism `GEM-16` UI kit PNGs from `Drops/Art/GRINDLINE/ui/` or `art/ui/`, 9-slicing square frames cleanly."""
    from PIL import Image

    def _mk_tx(pil_im):
        tx = Texture(pil_im)
        try:
            tx.filtering = "mipmap"
        except Exception:
            tx.filtering = "bilinear"
        return tx

    def _alpha_bbox(im_rgba, thresh=24):
        try:
            return im_rgba.getchannel("A").point(lambda a: 255 if a >= thresh else 0).getbbox()
        except Exception:
            return im_rgba.getbbox()

    def _nine_slice(pil_im, out_w, out_h, slice_frac=0.18):
        """Trim outer transparent/faint-alpha margin and 9-slice a square Prism frame cleanly to (out_w, out_h)."""
        im = pil_im.convert("RGBA")
        bb = _alpha_bbox(im, 24)
        if bb:
            im = im.crop(bb)
        sw, sh = im.size
        if sw < 32 or sh < 32:
            return im.resize((out_w, out_h), Image.Resampling.LANCZOS)
        sb = max(8, int(min(sw, sh) * slice_frac))
        db = max(8, min(int(min(out_w, out_h) * 0.22), out_w // 3, out_h // 3))
        out = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        L = Image.Resampling.LANCZOS
        # Corners
        out.paste(im.crop((0, 0, sb, sb)).resize((db, db), L), (0, 0))
        out.paste(im.crop((sw - sb, 0, sw, sb)).resize((db, db), L), (out_w - db, 0))
        out.paste(im.crop((0, sh - sb, sb, sh)).resize((db, db), L), (0, out_h - db))
        out.paste(im.crop((sw - sb, sh - sb, sw, sh)).resize((db, db), L), (out_w - db, out_h - db))
        # Edges & center
        mw, mh = max(1, out_w - 2 * db), max(1, out_h - 2 * db)
        out.paste(im.crop((sb, 0, sw - sb, sb)).resize((mw, db), L), (db, 0))
        out.paste(im.crop((sb, sh - sb, sw - sb, sh)).resize((mw, db), L), (db, out_h - db))
        out.paste(im.crop((0, sb, sb, sh - sb)).resize((db, mh), L), (0, db))
        out.paste(im.crop((sw - sb, sb, sw, sh - sb)).resize((db, mh), L), (out_w - db, db))
        out.paste(im.crop((sb, sb, sw - sb, sh - sb)).resize((mw, mh), L), (db, db))
        return out

    ext_hits = 0
    # (filenames, procedural_fallback, optional_9slice_size)
    ui_slots = {
        "top_bar":          (["top_bar.png", "frame_top_bar.png"],
                             lambda: make_kawaii_panel_pil(1400, 128, (251, 246, 235), 246, (201, 162, 77), radius_px=24, border_px=5),
                             (1600, 128)),
        "panel_large":      (["panel_large.png", "frame_panel_large.png", "large_panel.png"],
                             lambda: make_kawaii_panel_pil(640, 440, (252, 248, 239), 238, (201, 162, 77), header_px=58, radius_px=26, border_px=5),
                             (760, 540)),
        "panel_small":      (["panel_small.png", "frame_panel_small.png", "small_panel.png"],
                             lambda: make_kawaii_panel_pil(540, 220, (254, 250, 242), 246, (217, 107, 39), radius_px=24, border_px=5),
                             (680, 260)),
        "minimap_frame":    (["minimap_frame.png"],
                             lambda: make_kawaii_panel_pil(380, 220, (24, 30, 42), 242, (201, 162, 77), header_px=42, radius_px=22, border_px=5),
                             None),
        "tray":             (["card_tray_strip.png", "card_tray_backing.png", "frame_tray.png", "tray.png", "tray_backing.png"],
                             lambda: make_kawaii_panel_pil(1600, 260, (246, 237, 222), 246, (201, 162, 77), radius_px=30, border_px=6),
                             (1600, 240)),
        "tray_alt":         (["frame_tray.png"],
                             lambda: make_kawaii_panel_pil(640, 640, (246, 237, 222), 246, (201, 162, 77), radius_px=30, border_px=6),
                             (640, 640)),
        "toast":            (["toast_frame.png"],
                             lambda: make_kawaii_panel_pil(760, 88, (255, 250, 235), 248, (16, 185, 129), radius_px=32, border_px=5),
                             None),
        "hint_pill":        (["hint_pill.png"],
                             lambda: make_kawaii_panel_pil(1120, 64, (254, 249, 236), 244, (201, 162, 77), radius_px=24, border_px=4),
                             None),
        "big_card_glow":    (["big_card_glow.png", "big_card_highlight.png", "card_highlight_glow.png"],
                             make_big_card_glow_pil,
                             None),
        # Keep Prism's baked-"End Week" button PNGs loaded under `end_art_*`, while dynamic text buttons use clean blank kawaii pills!
        "end_art_normal":   (["btn_end_week_normal.png", "end_week_normal.png"], lambda: make_kawaii_endweek_btn_pil("normal"), None),
        "end_art_hover":    (["btn_end_week_hover.png", "end_week_hover.png"], lambda: make_kawaii_endweek_btn_pil("hover"), None),
        "end_art_pressed":  (["btn_end_week_pressed.png", "end_week_pressed.png"], lambda: make_kawaii_endweek_btn_pil("pressed"), None),
        "end_art_disabled": (["btn_end_week_disabled.png", "end_week_disabled.png"], lambda: make_kawaii_endweek_btn_pil("disabled"), None),
        "icon_bankroll":    (["icon_bankroll.png", "meter_bankroll.png"], lambda: make_kawaii_meter_icon_pil("bankroll"), None),
        "icon_clout":       (["icon_clout.png", "meter_clout.png"], lambda: make_kawaii_meter_icon_pil("clout"), None),
        "icon_credentials": (["icon_credentials.png", "meter_credentials.png"], lambda: make_kawaii_meter_icon_pil("credentials"), None),
        "icon_joy":         (["icon_joy.png", "meter_joy.png"], lambda: make_kawaii_meter_icon_pil("joy"), None),
        "icon_hours":       (["icon_hours.png", "icon_clock_hours.png", "icon_clock.png", "meter_hours.png"], lambda: make_kawaii_meter_icon_pil("hours"), None),
    }
    for slot_k, (fnames, fb_fn, ns_sz) in ui_slots.items():
        rel_list = []
        for fn in fnames:
            rel_list.extend([
                os.path.join("art", "ui", fn),
                os.path.join("art", "board_kawaii", "ui", fn),
                os.path.join("Grindline", "art", "ui", fn),
                os.path.join("ui", fn),
                os.path.join("Drops", "Art", "GRINDLINE", "ui", fn),
            ])
        found_p = find_file(*rel_list)
        if found_p:
            try:
                _im = Image.open(found_p).convert("RGBA")
                if ns_sz is not None:
                    # Only 9-slice if source is nearly square (1024x1024); keep wide strips like card_tray_backing (2048x320) trimmed cleanly
                    sw, sh = _im.size
                    if 0.75 <= (sw / max(1, sh)) <= 1.35:
                        _im = _nine_slice(_im, ns_sz[0], ns_sz[1])
                    else:
                        bb = _im.getbbox()
                        if bb:
                            _im = _im.crop(bb)
                UI_KIT_TEX[slot_k] = _mk_tx(_im)
                ext_hits += 1
                continue
            except Exception:
                pass
        UI_KIT_TEX[slot_k] = _mk_tx(fb_fn())
    # M13.1: Clean blank kawaii pill buttons (zero baked-in "End Week" text collision on Play Card / dynamic End Week / modals!)
    for _pk in ("normal", "hover", "pressed", "disabled"):
        UI_KIT_TEX[f"end_{_pk}"] = _mk_tx(make_kawaii_endweek_btn_pil(_pk))
    UI_KIT_TEX["play_normal"] = _mk_tx(make_kawaii_endweek_btn_pil("play_normal"))
    UI_KIT_TEX["play_hover"]  = _mk_tx(make_kawaii_endweek_btn_pil("play_hover"))
    if BOT_WEEKS is not None or ANY_SHOT:
        print(f"[grindline3d] Kawaii UI Frame Kit: {ext_hits} external GEM-16 PNGs + {len(UI_KIT_TEX) - ext_hits} procedural kawaii frames")

init_kawaii_roof_meshes()
if globals().get('_GL_LOAD0713'): _GL_LOAD0713.pump(0.18, 'Loading Crosstown cards and standees...')
load_all_textures()
if globals().get('_GL_LOAD0713'): _GL_LOAD0713.pump(0.46, 'Painting Crosstown storefronts and roofs...')
build_kawaii_building_textures()
if globals().get('_GL_LOAD0713'): _GL_LOAD0713.pump(0.62, 'Mounting carved wood and brass frames...')
load_ui_frame_kit()

DATA_PATH = find_file("grindline_data.json")
DATA = gp.load_data(DATA_PATH)
if BOT_WEEKS is not None or SHOT or SHOT_HAND_PATH:
    _live_tks = [s.get("ticker", s.get("id", "?")) for s in DATA.get("stocks", [])] or list((DATA.get("market", {}).get("tickers") or {}).keys())
    print(f"[grindline3d] Tickers (from data, 0 hard-coded): {_live_tks}")

# ---------------------------------------------------------------------
# Build Miniature 3D Crosstown Table, Lazy-8 Road, 7.4u Station Clock Tower, & 28 Bespoke Landmarks
# ---------------------------------------------------------------------
town_root = Entity()
SIGHTLINE_LOTS = []  # (lot_entity, world_x, world_z) hidden cleanly when sitting directly between lens and active standee!

# Beveled Dark-Walnut & Metro-Brass Tabletop Plinth (`45.2 x 29.8` framing Dexter's `43.0 x 27.75` Kawaii Board Mat!)
Entity(parent=town_root, model="cube", position=(0, -0.34, 0), scale=(45.2, 0.24, 29.8), color=BRASS, **LIT)
Entity(parent=town_root, model="cube", position=(0, -0.22, 0), scale=(44.4, 0.22, 29.0), color=color.rgb32(26, 20, 16), **LIT)
Entity(parent=town_root, model="cube", position=(0, -0.08, 0), scale=(43.2, 0.12, 27.95), color=color.rgb32(23, 27, 34), **LIT)
if BOARD_MAT_TEX is not None:
    # Dexter 12:24 PT & Doc 12:40 PT: `board_mat_v01.png` (`3440x2220` at `80 px/u` = exact `43.0 x 27.75` world units centered on `0,0`)!
    board_mat_ent = Entity(parent=town_root, model="quad", texture=BOARD_MAT_TEX,
                           position=(0, -0.012, 0), rotation_x=90, scale=(43.0, 27.75),
                           color=color.white, **LIT)
    if HAS_KIT_LIGHT:
        board_mat_ent.set_shader_input("glow", 0.52)
    if BOARD082:
        board_mat_ent.shader = None
        board_mat_ent.unlit = True

KAWAII_3D_ACTIVE = (not FORCE_VOXEL_BUILDINGS) and (not FLAT_MAT_ONLY)
KAWAII_MAT_ACTIVE = (BOARD_MAT_TEX is not None) and (not FORCE_VOXEL_BUILDINGS)

# Scenic Loop Infill Zones — M9 Kawaii Tabletop Scenery (complements Dexter's pastel mat without covering bay or banners!)
park_tex = kit_tex("k_grass_0.png")
cob_tex = kit_tex("k_cobble_0.png")
wat_tex = kit_tex("k_water_0.png")
plank_tex = kit_tex("k_planks_0.png")

harbor_water = Entity(parent=town_root, model="cube", texture=wat_tex, position=(9.6, -0.02, 2.9), scale=(11.2, 0.06, 6.6),
                      color=color.rgb32(22, 74, 116) if not wat_tex else color.rgb32(120, 195, 245),
                      enabled=(BOARD_MAT_TEX is None), **LIT)
harbor_boats = []
spinning_props = []

if str(BOARD_MAT_NAME).startswith(("board_mat_v04", "board_mat_v05")) and not FORCE_VOXEL_BUILDINGS:
    pass        # 0.7.17: trees, cottages, boats and ducks are painted; the old 3D ones stand on streets and names
elif not FORCE_VOXEL_BUILDINGS:
    # 1. Northgate Kawaii Puffball Park Trees + Cherry Blossom Accent (M12 / GEM-07 #4: Perimeter-placed so "NORTHGATE" mat banner is 100% unobstructed!)
    for _tx, _tz, _ts, _cfol in [
        (-15.0, 2.5, 0.98, color.rgb32(118, 204, 148)),
        (-15.0, 4.5, 1.04, color.rgb32(142, 216, 158)),
        (-12.5, 6.4, 0.92, color.rgb32(108, 196, 154)),
        (-15.0, 0.6, 0.88, color.rgb32(152, 220, 162)),
        ( -6.0, 2.5, 0.96, color.rgb32(122, 208, 150)),
        ( -6.0, 0.6, 0.86, color.rgb32(248, 184, 202)),
    ]:
        _tr_root = Entity(parent=town_root, position=(_tx, 0.02, _tz), scale=_ts)
        klit(Entity(parent=_tr_root, model="cube", position=(0, 0.04, 0), scale=(0.56, 0.08, 0.56), color=color.rgb32(236, 228, 212), **LIT))
        klit(Entity(parent=_tr_root, model="cube", position=(0, 0.42, 0), scale=(0.20, 0.72, 0.20), color=color.rgb32(138, 92, 58), **LIT))
        klit(Entity(parent=_tr_root, model="sphere", position=(0, 1.02, 0), scale=(0.94, 0.86, 0.94), color=_cfol, **LIT), 0.48)
        klit(Entity(parent=_tr_root, model="sphere", position=(0.24, 1.26, 0.14), scale=(0.58, 0.54, 0.58),
                    color=color.rgb32(255, 250, 240) if _cfol == color.rgb32(248, 184, 202) else _cfol, **LIT), 0.50)

    # 2. Southside Cozy Pitched-Roof Courtyard Cottages & Pastel Laundry Line
    for _hx, _hz, _hr in [(-11.0, -3.25, 12), (-7.8, -3.05, -14)]:
        _cot = Entity(parent=town_root, position=(_hx, 0.02, _hz), rotation_y=_hr)
        klit(Entity(parent=_cot, model="cube", position=(0, 0.05, 0), scale=(1.12, 0.10, 0.96), color=color.rgb32(244, 232, 214), **LIT))
        klit(Entity(parent=_cot, model="cube", texture=KAWAII_WALL_TEX.get(("brick", "Southside")),
                    position=(0, 0.52, 0), scale=(0.94, 0.84, 0.78), color=color.white, **LIT))
        klit(Entity(parent=_cot, model=ROOF_EAVE_GABLE, texture=KAWAII_ROOF_TEX.get("terracotta"),
                    position=(0, 0.94, 0), scale=(1.08, 0.46, 0.92), color=color.white, **LIT))
    Entity(parent=town_root, model="cube", position=(-9.4, 1.24, -3.15), scale=(3.1, 0.025, 0.025), color=PAPER, unlit=True)
    for _li, _lc in enumerate([color.rgb32(251, 146, 160), color.rgb32(253, 224, 114), color.rgb32(147, 218, 252), PAPER]):
        Entity(parent=town_root, model="quad", position=(-10.45 + _li * 0.7, 1.11, -3.15), scale=(0.24, 0.22),
               color=_lc, double_sided=True, unlit=True)

    # 3. Harborline Kawaii Pastel Sailboats & Bobbing 3D Golden Rubber Ducks on Dexter's Painted Bay!
    for _bx, _bz, _br, _scol in [
        (7.7,  2.45,  20, color.rgb32(252, 165, 165)),
        (11.0, 3.55, -32, color.rgb32(147, 218, 252)),
    ]:
        _bt = Entity(parent=town_root, position=(_bx, 0.04, _bz), rotation_y=_br)
        klit(Entity(parent=_bt, model="cube", position=(0, 0.10, 0), scale=(1.05, 0.20, 0.48), color=color.rgb32(250, 242, 224), **LIT), 0.48)
        klit(Entity(parent=_bt, model="cube", position=(0, 0.21, 0), scale=(1.12, 0.06, 0.54), color=DCOL["Harborline"][0], **LIT), 0.48)
        Entity(parent=_bt, model="cube", position=(0, 0.62, 0), scale=(0.05, 0.82, 0.05), color=BRASS_HI, unlit=True)
        klit(Entity(parent=_bt, model=ROOF_FRONT_PEDIMENT, position=(0.08, 0.30, 0), rotation_z=-90,
                    scale=(0.68, 0.52, 0.06), color=_scol, **LIT), 0.58)
        harbor_boats.append((_bt, _bx, _bz))

    for _dx, _dz, _dr in [(9.2, 2.15, 35), (9.85, 2.75, -20), (12.25, 2.05, 65)]:
        _dk = Entity(parent=town_root, position=(_dx, 0.04, _dz), rotation_y=_dr)
        Entity(parent=_dk, model="sphere", position=(0, 0.11, 0), scale=(0.30, 0.22, 0.38), color=color.rgb32(253, 216, 72), unlit=True)
        Entity(parent=_dk, model="sphere", position=(0, 0.26, 0.11), scale=0.20, color=color.rgb32(253, 216, 72), unlit=True)
        Entity(parent=_dk, model="cube", position=(0, 0.25, 0.22), scale=(0.10, 0.05, 0.10), color=color.rgb32(249, 115, 22), unlit=True)
        HARBOR_DUCKS.append((_dk, _dx, _dz))
else:
    Entity(parent=town_root, model="cube", texture=park_tex, position=(-9.2, -0.01, 2.8), scale=(10.5, 0.08, 6.2),
           color=color.rgb32(42, 88, 62) if not park_tex else color.rgb32(170, 225, 185), **LIT)
    for _tx, _tz, _ts, _tr in [
        (-11.8, 3.8, 1.05, 15), (-9.6, 4.4, 1.15, 80), (-7.2, 3.6, 0.95, 145),
        (-12.4, 1.6, 0.90, 210), (-6.8, 1.8, 1.10, 295), (-9.4, 1.4, 0.88, 45),
    ]:
        kit_ent("k_tree", parent=town_root, position=(_tx, 0.03, _tz), scale=_ts, rotation_y=_tr,
                tint=color.rgb32(180, 230, 190), fb_scale=(0.9, 2.0, 0.9))
    kit_ent("k_well", parent=town_root, position=(-9.2, 0.03, 2.9), scale=0.95, tint=color.rgb32(180, 200, 215), fb_scale=(1.0, 1.1, 1.0))
    Entity(parent=town_root, model="cube", texture=cob_tex, position=(-9.4, -0.01, -3.1), scale=(9.6, 0.08, 4.8),
           color=color.rgb32(58, 36, 26) if not cob_tex else color.rgb32(220, 155, 115), **LIT)
    for _hx, _hz, _hr in [(-11.2, -3.2, 0), (-9.4, -3.5, 90), (-7.6, -2.9, 180)]:
        kit_ent("k_far_house", parent=town_root, position=(_hx, 0.03, _hz), scale=1.15, rotation_y=_hr,
                tint=color.rgb32(225, 130, 75), fb_scale=(0.9, 1.1, 0.8))
    for _bx, _bz, _br in [(7.6, 2.4, 22), (10.8, 3.6, -35), (12.4, 1.9, 110)]:
        _bt = kit_ent("k_boat", parent=town_root, position=(_bx, 0.03, _bz), scale=1.25, rotation_y=_br,
                      tint=color.rgb32(235, 200, 135), fb_scale=(1.1, 0.35, 0.5))
        harbor_boats.append((_bt, _bx, _bz))

# ---------------------------------------------------------------------
# Continuous Raised Lazy-8 Road Ribbon (168 Segments + Warm Cream-Sandstone Retaining Walls + Brass Overpass)
# ---------------------------------------------------------------------
N_ROAD = 0 if BOARD082 else 168
if BOARD082:
    _BD82.install(globals())
    _BD82.build_road(town_root, lazy8_point, lazy8_tangent)
for i in range(N_ROAD):
    u0 = 2.0 * math.pi * i / N_ROAD
    u1 = 2.0 * math.pi * (i + 1) / N_ROAD
    um = 0.5 * (u0 + u1)
    x0, y0, z0 = lazy8_point(u0)
    x1, y1, z1 = lazy8_point(u1)
    xm, ym, zm = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    seg_len = math.hypot(x1 - x0, z1 - z0) + 0.09
    yaw_deg = math.degrees(math.atan2(x1 - x0, z1 - z0))

    if um < 0.5 * math.pi:
        curb_c = DCOL["Southside"][0]
    elif um < math.pi:
        curb_c = DCOL["Northgate"][0]
    elif um < 1.5 * math.pi:
        curb_c = color.rgb32(104, 126, 152) if not FORCE_VOXEL_BUILDINGS else color.rgb32(62, 71, 86)
    else:
        curb_c = DCOL["Harborline"][0]

    _near_sp = min(LAZY8_SPACES, key=lambda _s: math.hypot(xm - _s["x"], zm - _s["z"]))
    _near_d = math.hypot(xm - _near_sp["x"], zm - _near_sp["z"])
    # Clamp road height directly underneath each 1.44u flat board-game square so uphill slopes never clip through the tile!
    _ym_seg = min(ym, _near_sp["y"] + 0.012) if _near_d < 1.06 else ym
    klit(Entity(parent=town_root, model="cube", position=(xm, _ym_seg - 0.04, zm), scale=(1.58, 0.12, seg_len),
                rotation_y=yaw_deg, color=curb_c, **LIT), 0.32)
    Entity(parent=town_root, model="cube", position=(xm, _ym_seg + 0.01, zm), scale=(1.28, 0.08, seg_len),
           rotation_y=yaw_deg, color=color.rgb32(44, 50, 62) if not FORCE_VOXEL_BUILDINGS else color.rgb32(34, 39, 49), **LIT)
    if i % 2 == 0 and _near_d >= 1.02:
        Entity(parent=town_root, model="cube", position=(xm, _ym_seg + 0.052, zm), scale=(0.08, 0.016, seg_len * 0.52),
               rotation_y=yaw_deg, color=BRASS_HI, unlit=True)

    # Warm cream-limestone retaining walls under the +0.85y Midtown & Northgate climbs!
    if ym > 0.18 and min(um, 2.0 * math.pi - um) >= 0.24 and i % 2 == 0:
        wh = ym - 0.03
        klit(Entity(parent=town_root, model="cube",
                    texture=KAWAII_WALL_TEX.get(("stone", "Midtown")) if not FORCE_VOXEL_BUILDINGS else cob_tex,
                    position=(xm, wh * 0.5 - 0.05, zm), scale=(1.48, wh, seg_len * 1.98),
                    rotation_y=yaw_deg, color=color.rgb32(228, 222, 210) if not FORCE_VOXEL_BUILDINGS else color.rgb32(78, 90, 106), **LIT), 0.38)

    if min(um, 2.0 * math.pi - um) < 0.24:
        for side_s in (-0.74, 0.74):
            rad = math.radians(yaw_deg + 90)
            px = xm + math.sin(rad) * side_s
            pz = zm + math.cos(rad) * side_s
            klit(Entity(parent=town_root, model="cube", position=(px, ym + 0.18, pz),
                        scale=(0.10, 0.24, seg_len * 0.95), rotation_y=yaw_deg, color=BRASS_HI, **LIT), 0.55)

# ---------------------------------------------------------------------
# Center Crossing (z = -2.85): M9 Grand Kawaii Crosstown Station & 7.5u 4-Faced Clock Tower
# ---------------------------------------------------------------------
station_root = Entity(parent=town_root, position=(0, 0.02, -2.85))
if not (BOARD082 and _BD82.build_station()):
    SIGHTLINE_LOTS.append((station_root, 0.0, -2.85))

if BOARD082 and len(SIGHTLINE_LOTS):
    pass                                       # 0.8.2: the painted clock tower stands there
elif not FORCE_VOXEL_BUILDINGS:
    klit(Entity(parent=station_root, model="cube", position=(0, 0.06, 0), scale=(2.85, 0.12, 2.15), color=BRASS, **LIT), 0.45)
    klit(Entity(parent=station_root, model="cube", position=(0, 0.15, 0), scale=(2.68, 0.10, 1.98), color=color.rgb32(250, 243, 228), **LIT), 0.48)
    klit(Entity(parent=station_root, model="cube", texture=KAWAII_WALL_TEX.get(("fluted", "Harborline")),
                position=(0, 1.08, 0), scale=(2.36, 1.76, 1.62), color=color.white, **LIT), 0.44)
    for _sry, _sz in [(0, -0.822), (180, 0.822)]:
        klit(Entity(parent=station_root, model="quad", texture=STATION_FACADE_TEX,
                    position=(0, 1.08, _sz), rotation_y=_sry, scale=(1.54, 1.72), color=color.white, **LIT), 0.48)
    klit(Entity(parent=station_root, model=ROOF_EAVE_GABLE, texture=KAWAII_ROOF_TEX.get("terracotta"),
                position=(0, 1.96, 0), scale=(2.56, 0.72, 1.84), color=color.white, **LIT), 0.45)
    klit(Entity(parent=station_root, model="cube", texture=KAWAII_WALL_TEX.get(("fluted", "Midtown")),
                position=(0, 4.05, 0), scale=(1.04, 3.60, 1.04), color=color.rgb32(252, 246, 234), **LIT), 0.46)
    klit(Entity(parent=station_root, model="cube", position=(0, 4.92, 0), scale=(1.18, 0.16, 1.18), color=BRASS, **LIT), 0.50)
    klit(Entity(parent=station_root, model="cube", position=(0, 5.45, 0), scale=(1.10, 0.94, 1.10), color=color.rgb32(252, 248, 238), **LIT), 0.50)
    klit(Entity(parent=station_root, model="cube", position=(0, 5.98, 0), scale=(1.24, 0.16, 1.24), color=BRASS_HI, **LIT), 0.55)
    klit(Entity(parent=station_root, model=ROOF_HIP_PYRAMID, texture=KAWAII_ROOF_TEX.get("royal_gold"),
                position=(0, 6.06, 0), scale=(1.32, 1.26, 1.32), color=color.white, **LIT), 0.48)
    Entity(parent=station_root, model="sphere", position=(0, 7.36, 0), scale=0.22, color=BRASS_HI, unlit=True)
    Entity(parent=station_root, model="cube", position=(0, 7.56, 0), scale=(0.07, 0.36, 0.07), color=BRASS_HI, unlit=True)
    for _ry, _ox, _oz in [(0, 0, -0.565), (180, 0, 0.565), (90, -0.565, 0), (-90, 0.565, 0)]:
        if CLOCK_DIAL_TEX is not None:
            Entity(parent=station_root, model="quad", texture=CLOCK_DIAL_TEX, position=(_ox, 5.45, _oz), rotation_y=_ry,
                   scale=0.76, color=color.white, unlit=True)
        else:
            dial = Entity(parent=station_root, model="quad", position=(_ox, 5.45, _oz), rotation_y=_ry,
                          scale=0.68, color=color.rgb32(254, 249, 195), unlit=True)
            Entity(parent=dial, model="quad", position=(0, 0.11, -0.02), scale=(0.06, 0.28), color=INK, unlit=True)
            Entity(parent=dial, model="quad", position=(0.10, 0, -0.02), scale=(0.24, 0.06), color=INK, unlit=True)
    station_plaque = Entity(parent=station_root, model="quad", position=(0, 2.38, -0.94),
                            scale=(2.10, 0.40), color=color.rgba32(254, 250, 240, 242), double_sided=True, unlit=True)
    Entity(parent=station_plaque, model="quad", position=(0, 0, 0.01), scale=(1.03, 1.12), color=BRASS, double_sided=True, unlit=True)
    Text("CROSSTOWN STATION", parent=station_plaque, position=(0, 0, -0.02), scale=(3.8, 17.5), origin=(0, 0), color=INK, double_sided=True)
    STREET_SIGNS.append(station_plaque)
else:
    kit_ent("k_lamp_house", parent=station_root, position=(0, 0, 0), scale=1.05,
            tint=color.rgb32(230, 205, 155), fb_scale=(1.7, 2.8, 1.7))
    kit_ent("k_lamp_house_glass", parent=station_root, position=(0, 0, 0), scale=1.05,
            tint=color.rgb32(255, 230, 150), unlit_glow=True, fb_scale=(0.55, 0.85, 0.55))
    Entity(parent=station_root, model="cube", position=(0, 4.45, 0), scale=(0.88, 3.3, 0.88), color=color.rgb32(58, 48, 36), **LIT)
    Entity(parent=station_root, model="cube", position=(0, 6.22, 0), scale=(1.06, 0.26, 1.06), color=BRASS, **LIT)
    Entity(parent=station_root, model="cube", position=(0, 6.95, 0), scale=(0.26, 1.25, 0.26), color=BRASS_HI, unlit=True)
    for _ry, _ox, _oz in [(0, 0, -0.46), (180, 0, 0.46), (90, -0.46, 0), (-90, 0.46, 0)]:
        if CLOCK_DIAL_TEX is not None:
            Entity(parent=station_root, model="quad", texture=CLOCK_DIAL_TEX, position=(_ox, 5.45, _oz), rotation_y=_ry,
                   scale=0.68, color=color.white, unlit=True)

# ---------------------------------------------------------------------
# 28 Bespoke 3D Kawaii Tabletop Miniature Buildings (`KAWAII_3D_ACTIVE = True` by default!)
# ---------------------------------------------------------------------
deed_flags = {}


def build_kawaii_3d_stop_building(lot, sp_meta):
    """Build a sculpted 3D kawaii tabletop miniature piece on a beveled coaster plinth matching Dexter's board."""
    idx = sp_meta["idx"]
    bx, by, bz = sp_meta["building_xyz"]
    dist = sp_meta["district"]
    pri, trim, _, _ = DCOL[dist]
    th = KAWAII_DIST_THEME[dist]
    style_key, _, _ = KAWAII_STOP_STYLE.get(idx, ("brick", "happy", "door_arch"))
    w_tex = KAWAII_WALL_TEX.get((style_key, dist))
    f_tex = KAWAII_FACADE_TEX.get(idx)
    r_tex = KAWAII_ROOF_TEX.get(th["roof_key"])
    cream_stone = color.rgb32(248, 241, 228)

    # 1. Hillside Foundation Skirt + Beveled Tabletop Miniature Coaster Base (`1.58 x 1.30u`)
    if by > 0.04:
        klit(Entity(parent=lot, model="cube", texture=KAWAII_WALL_TEX.get(("stone", dist)),
                    position=(0, -by * 0.5, 0), scale=(1.54, by + 0.04, 1.26),
                    color=color.rgb32(236, 228, 214), **LIT), 0.38)
    klit(Entity(parent=lot, model="cube", position=(0, 0.035, 0), scale=(1.58, 0.07, 1.30), color=pri, **LIT), 0.42)
    klit(Entity(parent=lot, model="cube", position=(0, 0.085, 0), scale=(1.46, 0.06, 1.18), color=cream_stone, **LIT), 0.48)
    klit(Entity(parent=lot, model="cube", position=(0, 0.04, 0.65), scale=(0.62, 0.06, 0.22), color=cream_stone, **LIT), 0.48)

    base_y = 0.115

    def _add_body(w, h, d_z, ox=0.0, oy=0.0, oz=0.0, wall_override=None, with_face=True):
        cy = base_y + oy + h * 0.5
        klit(Entity(parent=lot, model="cube", texture=wall_override or w_tex,
                    position=(ox, cy, oz), scale=(w, h, d_z), color=color.white, **LIT), 0.44)
        if with_face and f_tex is not None:
            klit(Entity(parent=lot, model="quad", texture=f_tex,
                        position=(ox, cy, oz + d_z * 0.5 + 0.012), rotation_y=180,
                        scale=(w * 0.98, h * 0.98), color=color.white, **LIT), 0.48)
        return base_y + oy + h

    def _add_roof(mesh_obj, w, h, d_z, top_y, ox=0.0, oz=0.0, r_override=None):
        klit(Entity(parent=lot, model=mesh_obj, texture=r_override or r_tex,
                    position=(ox, top_y - 0.01, oz), scale=(w, h, d_z), color=color.white, **LIT), 0.44)
        return top_y + h

    def _add_chimney(top_y, ox=0.36, oz=-0.18):
        klit(Entity(parent=lot, model="cube", position=(ox, top_y + 0.14, oz), scale=(0.18, 0.34, 0.18),
                    color=color.rgb32(214, 108, 72), **LIT), 0.45)
        Entity(parent=lot, model="sphere", position=(ox, top_y + 0.42, oz), scale=0.14,
               color=color.rgba32(255, 252, 246, 215), unlit=True)

    sign_h = 2.15
    sign_z = 0.58

    if idx == 0:  # Walk-Up Apts
        t1 = _add_body(0.86, 1.38, 0.92, ox=-0.26, with_face=True)
        _add_roof(ROOF_EAVE_GABLE, 0.98, 0.54, 1.06, t1, ox=-0.26)
        t2 = _add_body(0.64, 1.16, 0.84, ox=0.42, oz=-0.04, with_face=False)
        _add_roof(ROOF_FRONT_PEDIMENT, 0.74, 0.46, 0.96, t2, ox=0.42, oz=-0.04)
        _add_chimney(t1 + 0.22, ox=-0.46)
        for _ci, _cc in enumerate([color.rgb32(251, 146, 160), color.rgb32(147, 218, 252), color.rgb32(253, 224, 114)]):
            Entity(parent=lot, model="quad", position=(0.14 + _ci * 0.18, 1.16, 0.50), scale=(0.14, 0.18),
                   color=_cc, double_sided=True, unlit=True)
        sign_h = 2.08
    elif idx == 1:  # Southside Crossroads
        t1 = _add_body(1.16, 1.04, 0.78)
        _add_roof(ROOF_EAVE_GABLE, 1.34, 0.48, 0.96, t1)
        Entity(parent=lot, model="cube", position=(0.62, 0.62, 0.36), scale=(0.07, 1.02, 0.07), color=BRASS, unlit=True)
        Entity(parent=lot, model="cube", position=(0.62, 1.04, 0.36), scale=(0.38, 0.13, 0.08), rotation_y=18, color=trim, unlit=True)
        sign_h = 1.78
    elif idx == 2:  # QuickCup Coffee
        t1 = _add_body(1.18, 1.24, 0.92)
        _add_roof(ROOF_EAVE_GABLE, 1.34, 0.48, 1.06, t1)
        klit(Entity(parent=lot, model="cube", texture=KAWAII_ROOF_TEX.get("cafe_awn"),
                    position=(-0.14, 0.82, 0.56), rotation_x=18, scale=(0.82, 0.08, 0.34), color=color.white, **LIT), 0.52)
        cup = Entity(parent=lot, model="cube", position=(0, t1 + 0.56, 0.04), scale=(0.38, 0.40, 0.38), color=PAPER, unlit=True)
        Entity(parent=cup, model="cube", position=(0.62, 0, 0), scale=(0.24, 0.56, 0.14), color=BRASS_HI, unlit=True)
        Entity(parent=lot, model="sphere", position=(0, t1 + 0.88, 0.04), scale=0.18, color=color.rgba32(255, 250, 244, 210), unlit=True)
        sign_h = 2.02
    elif idx == 3:  # Gridlock Zone
        t1 = _add_body(1.06, 1.08, 0.84, oz=-0.08)
        _add_roof(ROOF_FRONT_PEDIMENT, 1.22, 0.48, 0.98, t1, oz=-0.08)
        for _cx in (-0.48, -0.16, 0.16, 0.48):
            klit(Entity(parent=lot, model=ROOF_HIP_PYRAMID, position=(_cx, base_y, 0.52), scale=(0.18, 0.30, 0.18),
                        color=color.rgb32(251, 118, 36), **LIT), 0.58)
        sign_h = 1.82
    elif idx == 4:  # Pawn & Refurb [Shop]
        t1 = _add_body(1.20, 1.30, 0.94)
        _add_roof(ROOF_FRONT_PEDIMENT, 1.36, 0.62, 1.08, t1)
        for _px, _py in [(-0.18, 1.18), (0.04, 1.18), (-0.07, 1.36)]:
            Entity(parent=lot, model="sphere", position=(_px, _py, 0.56), scale=0.17, color=BRASS_HI, unlit=True)
        sign_h = 2.16
    elif idx == 5:  # Southside Payday
        t1 = _add_body(1.08, 1.22, 0.88, ox=-0.12)
        rt = _add_roof(ROOF_HIP_PYRAMID, 1.24, 0.56, 1.02, t1, ox=-0.12)
        Entity(parent=lot, model="sphere", position=(-0.12, rt + 0.08, 0), scale=(0.28, 0.28, 0.10), color=BRASS_HI, unlit=True)
        Entity(parent=lot, model="cube", position=(0.56, 0.72, 0.18), scale=(0.10, 1.24, 0.10), color=color.rgb32(56, 189, 248), unlit=True)
        Entity(parent=lot, model="cube", position=(0.56, 1.34, 0.18), scale=(0.34, 0.12, 0.14), color=BRASS_HI, unlit=True)
        sign_h = 2.04
    elif idx == 6:  # Corner Bodega [Shop]
        t1 = _add_body(1.22, 1.28, 0.94)
        _add_roof(ROOF_EAVE_GABLE, 1.38, 0.54, 1.08, t1)
        klit(Entity(parent=lot, model="cube", texture=KAWAII_ROOF_TEX.get("bodega_awn"),
                    position=(-0.12, 0.82, 0.58), rotation_x=18, scale=(0.86, 0.08, 0.36), color=color.white, **LIT), 0.52)
        klit(Entity(parent=lot, model="cube", position=(0.46, base_y + 0.10, 0.54), scale=(0.28, 0.18, 0.24),
                    color=color.rgb32(214, 152, 92), **LIT), 0.48)
        Entity(parent=lot, model="sphere", position=(0.46, base_y + 0.24, 0.54), scale=(0.20, 0.13, 0.16),
               color=color.rgb32(251, 146, 60), unlit=True)
        sign_h = 2.08
    elif idx == 7:  # Northgate Campus
        t1 = _add_body(1.16, 1.26, 0.88)
        _add_roof(ROOF_EAVE_GABLE, 1.30, 0.52, 1.02, t1)
        for _tx in (-0.56, 0.56):
            klit(Entity(parent=lot, model="cube", texture=w_tex, position=(_tx, base_y + 0.82, 0.18),
                        scale=(0.34, 1.64, 0.34), color=color.white, **LIT), 0.45)
            _add_roof(ROOF_HIP_PYRAMID, 0.46, 0.56, 0.46, base_y + 1.64, ox=_tx, oz=0.18)
        sign_h = 2.34
    elif idx == 8:  # Northgate Family Milestone
        t1 = _add_body(1.06, 1.04, 0.90)
        rt = _add_roof(ROOF_HIP_PYRAMID, 1.28, 0.58, 1.10, t1)
        Entity(parent=lot, model="sphere", position=(0, rt + 0.06, 0), scale=0.16, color=BRASS_HI, unlit=True)
        klit(Entity(parent=lot, model="sphere", position=(0.62, base_y + 0.56, -0.18), scale=0.52,
                    color=color.rgb32(126, 210, 154), **LIT), 0.48)
        sign_h = 1.92
    elif idx == 9:  # Trades Hall
        t1 = _add_body(1.26, 1.36, 0.96)
        _add_roof(ROOF_FRONT_PEDIMENT, 1.42, 0.60, 1.10, t1)
        Entity(parent=lot, model="cube", position=(0.66, base_y + 0.95, 0.42), scale=(0.06, 1.90, 0.06), color=BRASS_HI, unlit=True)
        Entity(parent=lot, model="quad", position=(0.82, base_y + 1.72, 0.42), scale=(0.30, 0.18), color=pri, double_sided=True, unlit=True)
        sign_h = 2.22
    elif idx == 10:  # DMV / Permit Office
        t1 = _add_body(1.24, 1.24, 0.92)
        _add_roof(ROOF_EAVE_GABLE, 1.36, 0.44, 1.04, t1)
        for _sx in (-0.36, 0.0, 0.36):
            Entity(parent=lot, model="cube", position=(_sx, base_y + 0.16, 0.56), scale=(0.05, 0.32, 0.05), color=BRASS_HI, unlit=True)
        Entity(parent=lot, model="cube", position=(0, base_y + 0.28, 0.56), scale=(0.74, 0.04, 0.04), color=color.rgb32(239, 68, 68), unlit=True)
        sign_h = 1.94
    elif idx == 11:  # Crosstown Clinic
        t1 = _add_body(1.22, 1.32, 0.94)
        _add_roof(ROOF_FRONT_PEDIMENT, 1.38, 0.56, 1.08, t1, r_override=KAWAII_ROOF_TEX.get("verdigris"))
        Entity(parent=lot, model="quad", texture=CLINIC_PLUS_TEX, position=(0, t1 + 0.24, 0.56), rotation_y=180,
               scale=(0.44, 0.44), double_sided=True, unlit=True)
        sign_h = 2.18
    elif idx == 12:  # Northgate Market Pulse
        t1 = _add_body(0.96, 1.28, 0.86)
        rt = _add_roof(ROOF_HIP_PYRAMID, 1.16, 0.64, 1.04, t1)
        Entity(parent=lot, model="cube", position=(0, t1 - 0.04, 0), scale=(1.04, 0.14, 0.94), color=color.rgb32(52, 211, 153), unlit=True)
        Entity(parent=lot, model="sphere", position=(0, rt + 0.06, 0), scale=0.15, color=BRASS_HI, unlit=True)
        sign_h = 2.14
    elif idx == 13:  # Gym & Sauna
        t1 = _add_body(0.92, 1.26, 0.90, ox=-0.22)
        _add_roof(ROOF_EAVE_GABLE, 1.04, 0.44, 1.02, t1, ox=-0.22, r_override=KAWAII_ROOF_TEX.get("verdigris"))
        t2 = _add_body(0.54, 0.96, 0.80, ox=0.46, with_face=False, wall_override=KAWAII_WALL_TEX.get(("timber", "Southside")))
        _add_roof(ROOF_HIP_PYRAMID, 0.66, 0.38, 0.90, t2, ox=0.46, r_override=KAWAII_ROOF_TEX.get("terracotta"))
        Entity(parent=lot, model="sphere", position=(0.46, t2 + 0.46, 0), scale=0.20, color=color.rgba32(255, 252, 248, 215), unlit=True)
        sign_h = 1.98
    elif idx == 14:  # Midtown Towers
        t1 = _add_body(0.76, 2.35, 0.82, ox=-0.34, with_face=True)
        rt1 = _add_roof(ROOF_HIP_PYRAMID, 0.90, 0.72, 0.94, t1, ox=-0.34)
        Entity(parent=lot, model="sphere", position=(-0.34, rt1 + 0.06, 0), scale=0.14, color=BRASS_HI, unlit=True)
        t2 = _add_body(0.68, 1.95, 0.78, ox=0.38, with_face=False)
        _add_roof(ROOF_HIP_PYRAMID, 0.82, 0.62, 0.90, t2, ox=0.38)
        Entity(parent=lot, model="cube", position=(0.04, base_y + 1.35, 0.05), scale=(0.56, 0.16, 0.28), color=BRASS_HI, unlit=True)
        sign_h = 2.42
    elif idx == 15:  # Midtown Plaza Fountain Crossroads
        t1 = _add_body(1.12, 1.06, 0.74, oz=-0.16)
        _add_roof(ROOF_FRONT_PEDIMENT, 1.26, 0.44, 0.88, t1, oz=-0.16)
        marble = color.rgb32(246, 248, 252)
        klit(Entity(parent=lot, model="cube", position=(0, base_y + 0.10, 0.42), scale=(0.86, 0.18, 0.54), color=marble, **LIT), 0.52)
        Entity(parent=lot, model="cube", position=(0, base_y + 0.21, 0.42), scale=(0.72, 0.05, 0.42), color=color.rgb32(125, 211, 252), unlit=True)
        Entity(parent=lot, model="sphere", position=(0, base_y + 0.42, 0.42), scale=(0.22, 0.38, 0.22), color=color.rgb32(186, 230, 253), unlit=True)
        sign_h = 1.82
    elif idx == 16:  # CTSE Exchange
        t1 = _add_body(1.28, 1.62, 0.92, oz=-0.06)
        _add_roof(ROOF_FRONT_PEDIMENT, 1.44, 0.62, 1.12, t1, oz=-0.02)
        for _cx in (-0.48, -0.18, 0.18, 0.48):
            klit(Entity(parent=lot, model="cube", position=(_cx, base_y + 0.78, 0.48), scale=(0.11, 1.52, 0.11), color=PAPER, **LIT), 0.52)
        Entity(parent=lot, model="cube", position=(0, t1 - 0.06, 0.48), scale=(1.34, 0.16, 0.12), color=color.rgb32(16, 185, 129), unlit=True)
        sign_h = 2.46
    elif idx == 17:  # Audit / Legal
        t1 = _add_body(1.24, 1.54, 0.90)
        _add_roof(ROOF_FRONT_PEDIMENT, 1.40, 0.58, 1.06, t1)
        Entity(parent=lot, model="cube", position=(0, t1 + 0.18, 0.55), scale=(0.66, 0.05, 0.05), color=BRASS_HI, unlit=True)
        for _sx in (-0.26, 0.26):
            Entity(parent=lot, model="sphere", position=(_sx, t1 + 0.04, 0.55), scale=(0.18, 0.08, 0.18), color=BRASS_HI, unlit=True)
        sign_h = 2.34
    elif idx == 18:  # FinePrint Mutual
        t1 = _add_body(1.18, 1.56, 0.92)
        klit(Entity(parent=lot, model="cube", position=(0, t1 + 0.05, 0), scale=(1.26, 0.10, 1.00), color=BRASS, **LIT), 0.50)
        t2 = _add_body(0.84, 0.72, 0.72, oy=1.64, with_face=False)
        rt = _add_roof(ROOF_HIP_PYRAMID, 0.98, 0.68, 0.86, t2)
        Entity(parent=lot, model="cube", position=(0, rt + 0.18, 0), scale=(0.08, 0.42, 0.08), color=BRASS_HI, unlit=True)
        sign_h = 2.46
    elif idx == 19:  # Midtown Market Pulse
        t1 = _add_body(0.98, 1.48, 0.86)
        rt = _add_roof(ROOF_HIP_PYRAMID, 1.16, 0.68, 1.02, t1)
        Entity(parent=lot, model="cube", position=(0, t1 - 0.04, 0), scale=(1.06, 0.16, 0.94), color=BRASS_HI, unlit=True)
        Entity(parent=lot, model="sphere", position=(0, rt + 0.06, 0), scale=0.16, color=BRASS_HI, unlit=True)
        sign_h = 2.32
    elif idx == 20:  # City Hall / Courts
        t1 = _add_body(1.32, 1.32, 0.96)
        klit(Entity(parent=lot, model="cube", position=(0, t1 + 0.06, 0), scale=(1.40, 0.12, 1.04), color=BRASS, **LIT), 0.50)
        klit(Entity(parent=lot, model="sphere", texture=KAWAII_ROOF_TEX.get("verdigris"),
                    position=(0, t1 + 0.42, 0), scale=(1.04, 0.88, 0.96), color=color.white, **LIT), 0.48)
        Entity(parent=lot, model="sphere", position=(0, t1 + 0.92, 0), scale=0.20, color=BRASS_HI, unlit=True)
        sign_h = 2.36
    elif idx == 21:  # Harborline Lofts
        t1 = _add_body(1.24, 1.24, 0.94)
        klit(Entity(parent=lot, model="cube", position=(0, t1 + 0.04, 0.10), scale=(1.32, 0.08, 1.04), color=BRASS_HI, **LIT), 0.55)
        t2 = _add_body(0.92, 0.58, 0.74, oy=1.30, oz=-0.06, with_face=False)
        _add_roof(ROOF_EAVE_GABLE, 1.06, 0.48, 0.88, t2, oz=-0.06)
        sign_h = 2.42
    elif idx == 22:  # Harborline Pier Milestone
        t1 = _add_body(1.16, 1.12, 0.86)
        _add_roof(ROOF_EAVE_GABLE, 1.32, 0.50, 1.00, t1)
        for _lx in (-0.54, 0.54):
            Entity(parent=lot, model="sphere", position=(_lx, base_y + 0.86, 0.50), scale=0.14, color=BRASS_HI, unlit=True)
        sign_h = 1.88
    elif idx == 23:  # Auto & Tech [Shop]
        t1 = _add_body(1.20, 1.26, 0.92, ox=-0.08)
        _add_roof(ROOF_EAVE_GABLE, 1.34, 0.46, 1.04, t1, ox=-0.08)
        for _ez in (0.18, 0.46):
            Entity(parent=lot, model="cube", position=(0.64, base_y + 0.34, _ez), scale=(0.14, 0.68, 0.14),
                   color=color.rgb32(56, 189, 248), unlit=True)
        sign_h = 1.98
    elif idx == 24:  # Street Wildcard
        t1 = _add_body(1.16, 1.16, 0.88)
        rt = _add_roof(ROOF_HIP_PYRAMID, 1.36, 0.62, 1.06, t1, r_override=KAWAII_ROOF_TEX.get("carnival"))
        Entity(parent=lot, model="sphere", position=(0, rt + 0.08, 0), scale=0.22, color=BRASS_HI, unlit=True)
        sign_h = 2.08
    elif idx == 25:  # Media Studio
        t1 = _add_body(1.22, 1.30, 0.92)
        rt = _add_roof(ROOF_EAVE_GABLE, 1.36, 0.48, 1.04, t1)
        Entity(parent=lot, model="quad", position=(0, t1 + 0.08, 0.54), rotation_y=180, scale=(0.76, 0.20),
               color=color.rgb32(244, 63, 94), double_sided=True, unlit=True)
        dish = Entity(parent=lot, model="sphere", position=(0.32, rt + 0.16, 0), scale=(0.56, 0.20, 0.56),
                      rotation_x=-35, color=PAPER, unlit=True)
        spinning_props.append((dish, "y", 28.0))
        sign_h = 2.12
    elif idx == 26:  # Harborline Pier Payday
        t1 = _add_body(1.06, 1.22, 0.88, ox=-0.16)
        _add_roof(ROOF_EAVE_GABLE, 1.20, 0.48, 1.00, t1, ox=-0.16)
        klit(Entity(parent=lot, model="cube", texture=w_tex, position=(0.46, base_y + 0.96, 0.06),
                    scale=(0.44, 1.92, 0.44), color=color.white, **LIT), 0.46)
        Entity(parent=lot, model="sphere", position=(0.46, base_y + 2.04, 0.06), scale=0.32, color=BRASS_HI, unlit=True)
        _add_roof(ROOF_HIP_PYRAMID, 0.54, 0.42, 0.54, base_y + 2.18, ox=0.46, oz=0.06)
        sign_h = 2.38
    elif idx == 27:  # The Boardwalk [Shop]
        t1 = _add_body(1.22, 1.24, 0.90, oz=0.06)
        _add_roof(ROOF_EAVE_GABLE, 1.38, 0.50, 1.04, t1, oz=0.06, r_override=KAWAII_ROOF_TEX.get("carnival"))
        wheel_hub = Entity(parent=lot, position=(0, base_y + 1.62, -0.34))
        Entity(parent=wheel_hub, model="sphere", scale=0.22, color=BRASS_HI, unlit=True)
        for _wi in range(8):
            _wa = math.radians(_wi * 45)
            _wc = BRASS_HI if _wi % 2 == 0 else color.rgb32(244, 114, 182)
            Entity(parent=wheel_hub, model="cube", position=(math.cos(_wa) * 0.38, math.sin(_wa) * 0.38, 0),
                   rotation_z=-_wi * 45, scale=(0.05, 0.76, 0.05), color=PAPER, unlit=True)
            Entity(parent=wheel_hub, model="sphere", position=(math.cos(_wa) * 0.78, math.sin(_wa) * 0.78, 0),
                   scale=0.17, color=_wc, unlit=True)
        spinning_props.append((wheel_hub, "z", 36.0))
        sign_h = 2.46

    # 3. M9.3 / M13.3: Warm Cream-Parchment & District-Ribbon Storefront Plaque (billboarded in street view; auto-hidden in mini / HUD bands!)
    short_nm = sp_meta.get("short") or sp_meta["name"][:14]
    shop_tag = " · Shop" if idx in SHOP_SPACES else ""
    sign_card = Entity(parent=lot, model="quad", position=(0, sign_h, sign_z), billboard=True,
                       scale=(1.32, 0.31), color=color.rgba32(254, 250, 240, 244), double_sided=True, unlit=True)
    Entity(parent=sign_card, model="quad", position=(0, 0, 0.01), scale=(1.04, 1.14), color=pri, double_sided=True, unlit=True)
    Text(f"#{idx:02d} {short_nm}{shop_tag}", parent=sign_card, position=(0, -0.01, -0.03),
         scale=(5.1, 20.5), origin=(0, 0), color=INK, double_sided=True)
    sign_card.stop_idx = idx
    STREET_SIGNS.append(sign_card)

    # 4. Deed Ownership Flag Mast
    if sp_meta.get("deed"):
        fl = Entity(parent=lot, model="cube", position=(-0.74, base_y + 0.85, 0.46), scale=(0.10, 1.45, 0.10),
                    color=color.rgb32(90, 100, 115), enabled=False, unlit=True)
        Entity(parent=fl, model="quad", position=(1.8, 0.35, 0), scale=(3.0, 0.26), color=color.white, double_sided=True, unlit=True)
        deed_flags[sp_meta["deed"]] = fl


def build_bespoke_stop(sp_meta):
    if BOARD082:
        return _BD82.build_stop(sp_meta)
    idx = sp_meta["idx"]
    rx, ry, rz = sp_meta["x"], sp_meta["y"], sp_meta["z"]
    bx, by, bz = sp_meta["building_xyz"]
    dist = sp_meta["district"]
    pri, trim, dark_bg, _ = DCOL[dist]
    face_yaw = sp_meta.get("lot_yaw", math.degrees(math.atan2(rx - bx, rz - bz)))
    lot_sc = float(sp_meta.get("lot_scale", 1.0))

    # M11.2 (GEM-06): Flat Rounded-Square Illustrated Board-Game Tile lying on the road (`1.44 x 1.44u`, raised at `ry + 0.084`)
    # Supported by a recessed `1.22 x 1.22u` under-plinth on sloped spaces so neither uphill nor downhill edges clip or float!
    if ry > 0.08:
        klit(Entity(parent=town_root, model="cube", position=(rx, ry + 0.020, rz),
                    scale=(1.22, 0.11, 1.22), color=pri, **LIT), 0.40)
    _sq_tex = SQUARE_TILE_TEX.get(idx) or STOP_TILE_TEX.get(idx)
    _st_ent = Entity(parent=town_root, model="quad", texture=_sq_tex,
                     position=(rx, ry + 0.084, rz), rotation_x=90, rotation_z=0,
                     scale=(1.44, 1.44), color=color.white, **LIT)
    klit(_st_ent, 0.72)

    if idx % 2 == 0:
        lx = rx + (bx - rx) * 0.55 + math.cos(math.radians(face_yaw)) * 0.72
        lz = rz + (bz - rz) * 0.55 - math.sin(math.radians(face_yaw)) * 0.72
        if "lot_yaw" in sp_meta:
            # 0.7.4: the lamp stands at the yard's front corner on the road side, clear of the painted label
            _side = 1.0 if rx < bx else -1.0
            lx = bx + _side * -1.0 * (0.86 * lot_sc + 0.18)
            lz = bz - (0.72 * lot_sc + 0.16)
        if not FORCE_VOXEL_BUILDINGS:
            klit(Entity(parent=town_root, model="cube", position=(lx, ry + 0.54, lz), scale=(0.08, 1.08, 0.08), color=BRASS, **LIT), 0.50)
            Entity(parent=town_root, model="sphere", position=(lx, ry + 1.14, lz), scale=0.21,
                   color=color.rgb32(255, 240, 180), unlit=True)
            klit(Entity(parent=town_root, model=ROOF_HIP_PYRAMID, position=(lx, ry + 1.24, lz), scale=(0.24, 0.14, 0.24),
                        color=pri, **LIT), 0.50)
        else:
            kit_ent("k_lamp_post", parent=town_root, position=(lx, ry, lz), scale=0.62, tint=BRASS, fb_scale=(0.14, 1.55, 0.14))
            kit_ent("k_lamp_post_glass", parent=town_root, position=(lx, ry + 1.05 if "k_lamp_post_glass" not in KIT_PIECES else ry, lz),
                    scale=0.62, tint=color.rgb32(255, 232, 165), unlit_glow=True, fb_scale=(0.20, 0.22, 0.20))

    if FLAT_MAT_ONLY:
        if sp_meta.get("deed"):
            _fl_holder = Entity(parent=town_root, position=(bx, 0.02, bz), rotation_y=face_yaw)
            fl = Entity(parent=_fl_holder, model="cube", position=(-0.85, 0.75, 0.48), scale=(0.11, 1.25, 0.11),
                        color=color.rgb32(90, 100, 115), enabled=False, unlit=True)
            Entity(parent=fl, model="quad", position=(1.8, 0.35, 0), scale=(3.0, 0.26), color=color.white, double_sided=True, unlit=True)
            deed_flags[sp_meta["deed"]] = fl
        return

    lot = Entity(parent=town_root, position=(bx, by, bz), rotation_y=face_yaw, scale=lot_sc)
    SIGHTLINE_LOTS.append((lot, bx, bz))

    if KAWAII_3D_ACTIVE:
        build_kawaii_3d_stop_building(lot, sp_meta)
        return

    Entity(parent=town_root, model="cube", position=(0.5 * (rx + bx), by - 0.01, 0.5 * (rz + bz)),
           scale=(0.85, 0.08, 1.85), rotation_y=face_yaw, color=color.rgb32(62, 68, 78), **LIT)
    klit(Entity(parent=lot, model="cube", position=(0, 1.0, 0), scale=(1.35, 2.0, 1.0), color=pri, **LIT))
    if sp_meta.get("deed"):
        fl = Entity(parent=lot, model="cube", position=(-0.85, 1.05, 0.48), scale=(0.14, 1.65, 0.14),
                    color=color.rgb32(90, 100, 115), enabled=False, unlit=True)
        Entity(parent=fl, model="quad", position=(1.8, 0.35, 0), scale=(3.2, 0.28), color=color.white, double_sided=True, unlit=True)
        deed_flags[sp_meta["deed"]] = fl


if globals().get('_GL_LOAD0713'): _GL_LOAD0713.pump(0.76, 'Building the Lazy-8 road and arch bridge...')
for _sp in LAZY8_SPACES:
    if globals().get('_GL_LOAD0713') and hasattr(_GL_LOAD0713, 'maybe_pump'): _GL_LOAD0713.maybe_pump(0.82, 'Raising 3D Crosstown storefronts...')
    build_bespoke_stop(_sp)


# M11.3 (GEM-06): 22 Verified Blank-Mat Sticker Anchors (>= 4.1u clear of road, tiles, 3D building pads, station, bay, banners & legal text)
BLANK_MAT_STICKER_ANCHORS = [
    (-19.8,  12.1), (-16.6,  12.2), ( -5.2,  12.3), ( -2.4,  12.4), (  0.0,  12.4),
    (  2.4,  12.4), (  5.2,  12.3), ( 16.6,  12.2), ( 19.8,  12.1),
    ( -2.4,   9.8), (  0.0,   7.8), (  2.4,   9.8),
    (-19.8, -11.9), (-16.6, -12.0), ( -5.0, -11.9), ( -2.4, -11.9), (  0.0, -11.9),
    (  2.4, -11.9), (  5.0, -11.8),
    ( -2.1,  -8.2), (  0.0,  -9.5), (  2.1,  -8.2),
    (  8.8,  -1.2), ( 12.2,  -2.2),
]


def scatter_kawaii_board_stickers():
    """Scatter 20 seeded die-cut kawaii stickers on blank mat areas using an isolated RNG (never touches game dice!)."""
    if FLAT_MAT_ONLY or FORCE_VOXEL_BUILDINGS or not STICKER_TEX_LIST or str(BOARD_MAT_NAME).startswith(("board_mat_v04", "board_mat_v05")):
        return                              # 0.7.17: no loose stickers on the painted town
    st_rng = random.Random(SEED * 173 + 29)
    anchors = list(BLANK_MAT_STICKER_ANCHORS)
    if LOTS074:
        # 0.7.4: keep Prism's stickers off the new yards, labels and painted trees
        _busy = [(s_["building_xyz"][0], s_["building_xyz"][2], 1.7) for s_ in LAZY8_SPACES]
        _busy += [(s_["label_xz"][0], s_["label_xz"][1], 1.3) for s_ in LAZY8_SPACES if s_.get("label_xz")]
        _busy += [(t_[0], t_[1], 1.1) for t_ in (LOTS074.get("trees") or [])]
        anchors = [a_ for a_ in anchors if all(math.hypot(a_[0] - bx_, a_[1] - bz_) > r_ for bx_, bz_, r_ in _busy)]
    st_rng.shuffle(anchors)
    n_place = min(20, len(anchors))
    tex_order = list(range(len(STICKER_TEX_LIST)))
    st_rng.shuffle(tex_order)
    for k in range(n_place):
        ax, az = anchors[k]
        jx = ax + st_rng.uniform(-0.28, 0.28)
        jz = az + st_rng.uniform(-0.24, 0.24)
        rot_z = st_rng.uniform(-17.0, 17.0)
        sc_u = st_rng.uniform(1.22, 1.48)
        tx = STICKER_TEX_LIST[tex_order[k % len(tex_order)]]
        # Maintain sticker aspect ratio cleanly within `sc_u`
        tw = getattr(tx, "width", 220) or 220
        th = getattr(tx, "height", 220) or 220
        if tw >= th:
            sx, sy = sc_u, sc_u * (th / float(tw))
        else:
            sx, sy = sc_u * (tw / float(th)), sc_u
        decal = Entity(parent=town_root, model="quad", texture=tx,
                       position=(jx, 0.006 + (k % 5) * 0.0008, jz),
                       rotation_x=90, rotation_z=rot_z, scale=(sx, sy),
                       color=color.white, **LIT)
        klit(decal, 0.66)


scatter_kawaii_board_stickers()


# ---------------------------------------------------------------------
# 2D Cutout Standees (`1.12u` tall — Dexter #6) + White-Rimmed Base Discs (Dexter #2) + Barnaby Purveyor Standee (Doc #5)
# ---------------------------------------------------------------------
MINI_DIST, MINI_POS = 65.0, (-3.1, 0.25, 0.55)      # 0.7.17: whole-board view: every district name clear of the bars and roster
CAM = {
    "mini": VIEW_INIT.startswith("mini"),
    "dist": MINI_DIST if VIEW_INIT.startswith("mini") else 11.4,
    "tilt": 60.0 if VIEW_INIT.startswith("mini") else 38.0,
    "yaw_offset": 0.0,
    "active_who": "You",
}


class Standee3D(Entity):
    LANE_LAT = [-0.36, 0.36, -0.14, 0.14]
    LANE_FWD = [-0.18, -0.18, 0.20, 0.20]

    def __init__(self, who, slot_i):
        sp0 = SPACE_BY_IDX[0]
        super().__init__(position=(sp0["x"], sp0["y"] + 0.08, sp0["z"]))
        self.who = who
        self.slot_i = slot_i
        self.pos_idx = 0
        self.curr_u = sp0["u_rad"]
        self.goal_u = sp0["u_rad"]
        self.badge_name = "none"
        rcol = RIVAL_COL.get(who, color.azure)

        # Dexter #9: Brightest glow reserved for active turn halo!
        self.halo = Entity(parent=self, model="quad", rotation_x=90, position=(0, 0.016, 0), scale=0.86,
                           color=color.rgb32(56, 189, 248), enabled=(who == "You"), unlit=True)
        # Dexter #2: Crisp white outer rim around colored base disc!
        self.white_rim = Entity(parent=self, model="quad", rotation_x=90, position=(0, 0.024, 0), scale=0.66,
                                color=color.white, unlit=True)
        self.base_disc = Entity(parent=self, model="quad", rotation_x=90, position=(0, 0.032, 0), scale=0.56,
                                color=rcol, **LIT)
        self.pips = []
        for k in range(6):
            ang = math.radians(200 + k * 28)
            pip = Entity(parent=self, model="quad", rotation_x=90,
                         position=(math.cos(ang) * 0.22, 0.042, math.sin(ang) * 0.22),
                         scale=0.064, color=BRASS_HI if k == 0 else color.rgb32(60, 70, 85), unlit=True)
            self.pips.append(pip)

        tex0 = STANDEE_TEX.get(who, [None])[0]
        # Dexter #6: ~1.12u tall so 2.5u roadside buildings, 5.4u Midtown towers, and 7.4u Clock Tower tower above!
        self.figure = Entity(parent=self, model="quad", texture=tex0, position=(0, 0.60, 0),
                             scale=(0.68, 1.12), billboard=True, double_sided=True,
                             color=color.white if tex0 else rcol, **LIT)
        if HAS_KIT_LIGHT:
            self.base_disc.set_shader_input("glow", 0.78)
            self.figure.set_shader_input("glow", 0.90)

        self.name_pill = Entity(parent=self, model="quad", position=(0, 1.28, 0), scale=(0.74, 0.18),
                                color=color.rgba32(14, 18, 24, 238), billboard=True)
        Entity(parent=self.name_pill, model="quad", position=(0, -0.45, -0.01), scale=(1.0, 0.13), color=rcol, unlit=True)
        self.tag = Text(f"{who.split()[0]} T1", parent=self.name_pill, position=(0, 0.02, -0.03), scale=(5.8, 22.0),
                        origin=(0, 0), color=BRASS_HI if who != "You" else color.rgb32(125, 211, 252))

        self.badge = Entity(parent=self, model="quad", position=(0, 1.56, 0), scale=(0.30, 0.30),
                            billboard=True, enabled=False, unlit=True)
        # M6.4: Kawaii reaction popup quad (`token_react_starry/shock/sweat/noodles.png`)
        self.react_until = 0.0
        self.react_pop = Entity(parent=self, model="quad", position=(0.38, 1.58, 0), scale=(0.42, 0.42),
                                billboard=True, enabled=False, unlit=True)

        # Doc M6(4): Bold billboarded miniature beacons + halo rings guaranteed active from Frame 0 in `--view mini`!
        self.mini_stem = Entity(parent=self, model="cube", position=(0, 1.95, 0), scale=(0.14, 1.95, 0.14),
                                color=rcol, enabled=False, unlit=True)
        self.mini_pin_rim = Entity(parent=self, model="quad", position=(0, 3.10, 0), scale=(1.12, 1.12),
                                   color=color.white, billboard=True, enabled=False, unlit=True)
        self.mini_pin = Entity(parent=self, model="quad", position=(0, 3.12, -0.02), scale=(0.88, 0.88),
                               color=rcol, billboard=True, enabled=False, unlit=True)
        if BOARD082:
            _BD82.round_standee(self)
        self._apply_u(self.curr_u, walking=False)
        self.apply_mini_visuals()

    def pop_reaction(self, rkey, duration=2.6):
        tx = REACT_TEX.get(rkey)
        if tx:
            self.react_pop.texture = tx
            self.react_until = time.time() + duration
            self.react_pop.enabled = True

    def apply_mini_visuals(self):
        is_far = bool(CAM.get("mini") or CAM.get("dist", 11.4) >= 30.0)
        self.mini_stem.enabled = is_far
        self.mini_pin_rim.enabled = is_far
        self.mini_pin.enabled = is_far
        if is_far:
            bob_p = 3.10 + math.sin(time.time() * 3.6 + self.slot_i) * 0.10
            self.mini_pin_rim.y = bob_p
            self.mini_pin.y = bob_p
            self.name_pill.y = 3.92
            self.name_pill.scale = (1.72, 0.42)
            self.white_rim.scale = 1.36
            self.base_disc.scale = 1.16
            self.figure.scale = (0.92, 1.48)
        else:
            self.name_pill.y = 1.28
            self.name_pill.scale = (0.74, 0.18)
            self.white_rim.scale = 0.66
            self.base_disc.scale = 0.56
            self.figure.scale = (0.68, 1.12)
        if self.halo.enabled:
            base_h = 1.65 if is_far else 0.86
            s = base_h + math.sin(time.time() * 5.0) * 0.07
            self.halo.scale = (s, s, s)

    def _lane_pos_for_idx(self, idx, walking=False):
        idx = int(idx) % BOARD_N
        sp = SPACE_BY_IDX.get(idx)
        u_val = sp["u_rad"] if sp else 0.0
        rx, ry, rz = lazy8_point(u_val)
        tx, tz = lazy8_tangent(u_val)
        nx, nz = -tz, tx
        lat = self.LANE_LAT[self.slot_i % 4]
        fwd = self.LANE_FWD[self.slot_i % 4]
        tile_y = (sp["y"] + 0.086) if (sp and not walking) else (max(ry, sp["y"] if sp else ry) + 0.086)
        return Vec3(rx + nx * lat + tx * fwd, tile_y, rz + nz * lat + tz * fwd)

    def _apply_u(self, u_val, walking=False):
        rx, ry, rz = lazy8_point(u_val)
        tx, tz = lazy8_tangent(u_val)
        nx, nz = -tz, tx
        lat = self.LANE_LAT[self.slot_i % 4]
        fwd = self.LANE_FWD[self.slot_i % 4]
        _sp_here = SPACE_BY_IDX.get(self.pos_idx)
        _tile_y = (_sp_here["y"] + 0.086) if (_sp_here and not walking) else (max(ry, _sp_here["y"] if _sp_here else ry) + 0.086)
        self.position = Vec3(rx + nx * lat + tx * fwd, _tile_y, rz + nz * lat + tz * fwd)
        if walking:
            self.figure.y = 0.60 + abs(math.sin(time.time() * 15.0)) * 0.11
        else:
            self.figure.y = 0.60 + math.sin(time.time() * 2.4 + self.slot_i) * 0.02

    def walk_to_square(self, to_sq, jump=False):
        new_idx = int(to_sq) % BOARD_N
        target_u = SPACE_BY_IDX[new_idx]["u_rad"]
        self.hop_active = False
        if jump or globals().get("TURN_SPEED_MODE") == "Instant":
            self.pos_idx = new_idx
            self.curr_u = target_u
            self.goal_u = target_u
            self._apply_u(self.curr_u, walking=False)
        else:
            self.pos_idx = new_idx
            du = (target_u - (self.curr_u % (2.0 * math.pi))) % (2.0 * math.pi)
            if du > math.pi:
                du -= 2.0 * math.pi
            self.goal_u = self.curr_u + du

    def hop_to_square(self, to_sq, from_sq=None, arc_height=1.75, dur=0.44):
        new_idx = int(to_sq) % BOARD_N
        target_u = SPACE_BY_IDX[new_idx]["u_rad"]
        from_vec = self._lane_pos_for_idx(from_sq) if from_sq is not None else Vec3(self.position)
        to_vec = self._lane_pos_for_idx(new_idx)
        self.pos_idx = new_idx
        self.curr_u = target_u
        self.goal_u = target_u
        if globals().get("TURN_SPEED_MODE") == "Instant":
            self.hop_active = False
            self._apply_u(self.curr_u, walking=False)
        else:
            self.hop_from_vec = from_vec
            self.hop_to_vec = to_vec
            self.hop_t = 0.0
            self.hop_dur = float(dur)
            self.hop_arc = float(arc_height)
            self.hop_active = True

    def is_moving(self):
        return bool(getattr(self, "hop_active", False) or abs(self.goal_u - self.curr_u) > 0.008)

    def sync_from_player(self, p, active=False, jump=False, override_pos=None):
        new_idx = (int(override_pos) if override_pos is not None else p.pos) % BOARD_N
        target_u = SPACE_BY_IDX[new_idx]["u_rad"]
        if jump or globals().get("TURN_SPEED_MODE") == "Instant":
            self.hop_active = False
            self.pos_idx = new_idx
            self.curr_u = target_u
            self.goal_u = target_u
            self._apply_u(self.curr_u, walking=False)
        elif new_idx != self.pos_idx and not getattr(self, "hop_active", False):
            du = (target_u - (self.curr_u % (2.0 * math.pi))) % (2.0 * math.pi)
            if du > 1.85 * math.pi:
                du -= 2.0 * math.pi
            self.goal_u = self.curr_u + du
        self.pos_idx = new_idx
        self.halo.enabled = active
        for k, pip in enumerate(self.pips):
            pip.color = BRASS_HI if k < p.tier else color.rgb32(60, 70, 85)
        stage = 0 if p.tier <= 2 else (1 if p.tier == 3 else (2 if p.tier <= 5 else 3))
        if self.who in STANDEE_TEX:
            self.figure.texture = STANDEE_TEX[self.who][stage]
        short = "You" if getattr(p, "human", False) and gp.PLAY.get("table") is None else p.name.split()[0]
        self.tag.text = f"{short} T{p.tier}"

        hand_c = [c.get("id") for c in p.hand if c.get("type") == "clutter"]
        if p.audit_locked and "audit" in BADGE_TEX:
            self.badge.texture = BADGE_TEX["audit"]
            self.badge.enabled = True
            self.badge_name = "audit"
        elif "burnout" in hand_c and "burnout" in BADGE_TEX:
            self.badge.texture = BADGE_TEX["burnout"]
            self.badge.enabled = True
            self.badge_name = "burnout"
        elif "hangry" in hand_c and "hangry" in BADGE_TEX:
            self.badge.texture = BADGE_TEX["hangry"]
            self.badge.enabled = True
            self.badge_name = "hangry"
        else:
            self.badge.enabled = False
            self.badge_name = "none"
        self.apply_mini_visuals()

    def update(self):
        spd_mode = globals().get("TURN_SPEED_MODE", "1x")
        if getattr(self, "hop_active", False):
            if spd_mode == "Instant":
                self.hop_active = False
                self._apply_u(self.curr_u, walking=False)
            else:
                mult = 2.0 if spd_mode == "2x" else 1.0
                self.hop_t = min(1.0, self.hop_t + (time.dt * mult) / max(0.05, getattr(self, "hop_dur", 0.76)))
                t = self.hop_t
                s = t * t * (3.0 - 2.0 * t)
                fv = self.hop_from_vec
                tv = self.hop_to_vec
                arc = math.sin(t * math.pi) * getattr(self, "hop_arc", 1.75)
                self.position = Vec3(
                    fv.x + (tv.x - fv.x) * s,
                    fv.y + (tv.y - fv.y) * s + arc,
                    fv.z + (tv.z - fv.z) * s,
                )
                self.figure.y = 0.60 + abs(math.sin(t * math.pi * 2.0)) * 0.14
                if self.hop_t >= 1.0:
                    self.hop_active = False
                    self._apply_u(self.curr_u, walking=False)
        else:
            diff = self.goal_u - self.curr_u
            if spd_mode == "Instant":
                self.curr_u = self.goal_u
                self._apply_u(self.curr_u, walking=False)
            elif abs(diff) > 0.006:
                mult = 2.0 if spd_mode == "2x" else 1.0
                step = math.copysign(min(abs(diff), time.dt * 1.425 * mult), diff)
                self.curr_u += step
                self._apply_u(self.curr_u, walking=True)
            else:
                self.curr_u = self.goal_u
                self._apply_u(self.curr_u, walking=False)
        if self.react_pop.enabled:
            if time.time() > self.react_until:
                self.react_pop.enabled = False
            else:
                self.react_pop.y = 1.58 + abs(math.sin(time.time() * 7.0)) * 0.10
        self.apply_mini_visuals()


standees = {
    "Tanner Vance":  Standee3D("Tanner Vance", 1),
    "Sloane Mercer": Standee3D("Sloane Mercer", 2),
    "Devon Cho":     Standee3D("Devon Cho", 3),
    "You":           Standee3D("You", 0),
}

# Doc Item #5: Painted 2D Purveyor Cutout Standee (Barnaby Quill in 0.5.2 — reads DECK.sname dynamically!)
purveyor_tok = Entity(parent=town_root, position=(7.6, 0.14, 6.9))
Entity(parent=purveyor_tok, model="quad", rotation_x=90, position=(0, 0.02, 0), scale=0.58, color=color.white, unlit=True)
Entity(parent=purveyor_tok, model="quad", rotation_x=90, position=(0, 0.028, 0), scale=0.48, color=BRASS_HI, **LIT)
purveyor_fig = Entity(parent=purveyor_tok, model="quad", texture=PURVEYOR_TEX, position=(0, 0.58, 0),
                      scale=(0.72, 1.08), billboard=True, double_sided=True, color=color.white, **LIT)
if HAS_KIT_LIGHT:
    purveyor_fig.set_shader_input("glow", 0.88)
purveyor_pill = Entity(parent=purveyor_tok, model="quad", position=(0, 1.22, 0), scale=(0.76, 0.17),
                       color=color.rgba32(20, 16, 14, 236), billboard=True)
purveyor_lbl = Text("Barnaby", parent=purveyor_pill, position=(0, 0, -0.02), scale=(5.8, 22.0), origin=(0, 0), color=BRASS_HI)
purveyor_mini_stem = Entity(parent=purveyor_tok, model="cube", position=(0, 1.80, 0), scale=(0.12, 1.70, 0.12),
                            color=BRASS_HI, enabled=CAM["mini"], unlit=True)
purveyor_mini_rim = Entity(parent=purveyor_tok, model="quad", position=(0, 2.85, 0), scale=(0.94, 0.94),
                           color=color.white, billboard=True, enabled=CAM["mini"], unlit=True)
purveyor_mini_pin = Entity(parent=purveyor_tok, model="quad", position=(0, 2.87, -0.02), scale=(0.72, 0.72),
                           color=BRASS_HI, billboard=True, enabled=CAM["mini"], unlit=True)


if BOARD082:
    _BD82.round_quads(purveyor_mini_rim, purveyor_mini_pin, *[e for e in purveyor_tok.children if getattr(e, "rotation_x", 0) == 90])


def sync_purveyor_mini():
    _far = bool(CAM.get("mini") or CAM.get("dist", 11.4) >= 30.0)
    purveyor_mini_stem.enabled = _far
    purveyor_mini_rim.enabled = _far
    purveyor_mini_pin.enabled = _far
    purveyor_pill.y = 3.55 if _far else 1.22
    purveyor_pill.scale = (1.55, 0.36) if _far else (0.76, 0.17)


sync_purveyor_mini()

if HAS_KIT_LIGHT:
    kit_light.set_lights([
        (0.0, 6.2, -1.8, 20.0, kit_light.WARM),
        (-13.5, 3.8, -5.5, 14.0, (1.12, 0.78, 0.48)),
        (-13.5, 3.8,  5.5, 14.0, (0.72, 0.94, 1.12)),
        (13.5,  4.6, -5.5, 15.0, (0.85, 0.92, 1.12)),
        (13.5,  3.8,  5.5, 14.0, (1.08, 0.92, 0.58)),
    ], night=False)

# ---------------------------------------------------------------------
# M4-Fix Camera Rig: Street Follow-Cam (`dist=11.4, tilt=38°`) + True Miniature (`dist=56.0, tilt=60°, fov=46`)
# ---------------------------------------------------------------------
pivot = Entity(position=(SPACE_BY_IDX[0]["x"], 0.45, SPACE_BY_IDX[0]["z"]))
camera.parent = pivot
camera.fov = 46  # Horizontal FOV in Ursina/Panda3D -> dist=58 frames whole 45.2u plinth with comfortable margin!

CAM.update({
    "goal_dist": CAM["dist"],
    "goal_tilt": CAM["tilt"],
    "focus_tile_idx": None,
})

# M12 (GEM-07 #3): 3D Golden Selection Ring on the hovered board square in Mini View
tile_hover_ring = Entity(parent=town_root, model="quad", rotation_x=90, position=(0, -5, 0),
                         scale=(1.62, 1.62), color=color.rgba32(253, 224, 71, 215), enabled=False, unlit=True)


def update_sightline_occlusion():
    """Hide sightline-blocking lots in close street view, and auto-hide storefront plaques in miniature view or HUD bands."""
    _show_street_signs = not (CAM["mini"] or CAM["dist"] > 28.0)
    # 0.7.4: every name is painted on the mat in full, so a floating plaque shows only over the square the active
    # player stands on (or the square you zoomed to): one "you are here" sign instead of a forest of cut-off ones.
    _here = None
    if LOTS074:
        try:
            _here = CAM.get("focus_tile_idx")
            if _here is None:
                _here = int(standees.get(CAM["active_who"], standees["You"]).pos_idx) % BOARD_N
        except Exception:
            _here = None
    for _sg in STREET_SIGNS:
        _vis = _show_street_signs
        if _vis and LOTS074 and getattr(_sg, "stop_idx", None) is not None and _sg.stop_idx != _here:
            _vis = False
        if _vis:
            try:
                from panda3d.core import Point2, Point3
                p3 = camera.getRelativePoint(render, Point3(_sg.world_position.x, _sg.world_position.y, _sg.world_position.z))
                p2 = Point2()
                if p3.y <= 0.5 or not base.camLens.project(p3, p2):
                    _vis = False
                else:
                    ui_y = p2.y * 0.5
                    # Keep street plaques cleanly clear of Top Bar (> 0.32) and Bottom Tray/Help Band (< -0.24)
                    if ui_y > 0.32 or ui_y < -0.24:
                        _vis = False
            except Exception:
                pass
        if _sg.enabled != _vis:
            _sg.enabled = _vis
    if CAM["mini"] or CAM["dist"] > 28.0:
        for lot_e, _, _ in SIGHTLINE_LOTS:
            if not lot_e.enabled:
                lot_e.enabled = True
        return
    st = standees.get(CAM["active_who"], standees["You"])
    sx, sz = st.x, st.z
    cpos = camera.world_position
    cx, cz = cpos.x, cpos.z
    dx, dz = sx - cx, sz - cz
    seg_l2 = dx * dx + dz * dz
    if seg_l2 < 0.5:
        return
    for lot_e, lx, lz in SIGHTLINE_LOTS:
        t = ((lx - cx) * dx + (lz - cz) * dz) / seg_l2
        if 0.08 < t < 0.92:
            px, pz = cx + t * dx, cz + t * dz
            if math.hypot(lx - px, lz - pz) < (1.25 if BOARD082 else 2.65):      # 0.8.2: flat pictures hide less than houses did
                lot_e.enabled = False
                continue
        if not lot_e.enabled:
            lot_e.enabled = True


def apply_camera_transform():
    """GEM-15 #4f: Enforce hard tilt & world-Y floor (`y >= 1.35`) so the camera NEVER dips under or into the board!"""
    CAM["dist"] = max(7.0, min(68.0, float(CAM["dist"])))
    min_sin = max(math.sin(math.radians(24.0)), (1.35 - float(pivot.y)) / max(7.0, CAM["dist"]))
    min_tilt_deg = math.degrees(math.asin(min(0.95, max(0.35, min_sin))))
    CAM["tilt"] = max(min_tilt_deg, min(78.0, float(CAM["tilt"])))
    a = math.radians(CAM["tilt"])
    cam_y = max(1.35 - float(pivot.y), CAM["dist"] * math.sin(a))
    camera.position = (0, cam_y, -CAM["dist"] * math.cos(a))
    camera.look_at(pivot)
    update_sightline_occlusion()


def toggle_miniature(force=None):
    was_mini = CAM["mini"]
    CAM["mini"] = (not CAM["mini"]) if force is None else bool(force)
    CAM["focus_tile_idx"] = None
    if CAM["mini"]:
        CAM["goal_dist"], CAM["goal_tilt"], CAM["yaw_offset"] = MINI_DIST, 60.0, 0.0
        CAM["dist"], CAM["tilt"] = MINI_DIST, 60.0
        if "set_ticker_folded" in globals() and not was_mini:
            set_ticker_folded(True)
    else:
        CAM["goal_dist"], CAM["goal_tilt"] = 11.4, 38.0
        CAM["dist"], CAM["tilt"] = 11.4, 38.0
        if "set_ticker_folded" in globals() and was_mini:
            set_ticker_folded(False)
    for _st in standees.values():
        _st.apply_mini_visuals()
    sync_purveyor_mini()
    if "view_btn_txt" in globals() and view_btn_txt:
        view_btn_txt.text = "Board" if CAM["mini"] else "Street"
    apply_camera_transform()


def snap_to_active():
    """GEM-15 #4f: Dedicated Home action — snaps smoothly back to the active standee in crisp Street view."""
    if CAM["mini"] and "set_ticker_folded" in globals():
        set_ticker_folded(False)
    CAM["mini"] = False
    CAM["focus_tile_idx"] = None
    CAM["dist"] = CAM["goal_dist"] = 11.4
    CAM["tilt"] = CAM["goal_tilt"] = 38.0
    CAM["yaw_offset"] = 0.0
    st = standees.get(CAM["active_who"], standees["You"])
    tx, tz = lazy8_tangent(st.curr_u)
    pivot.position = Vec3(st.x + tx * 0.85, max(0.45, st.y + 0.55), st.z + tz * 0.85)
    pivot.rotation_y = 0.0
    for _st in standees.values():
        _st.apply_mini_visuals()
    sync_purveyor_mini()
    apply_camera_transform()
    if "view_btn_txt" in globals() and view_btn_txt:
        view_btn_txt.text = "Street"


def focus_on_tile(sp_idx):
    """GEM-07 #3: Smoothly zoom from Mini View right onto a clicked board square to inspect its art & 3D miniature!"""
    if sp_idx not in SPACE_BY_IDX:
        return
    CAM["focus_tile_idx"] = int(sp_idx)
    CAM["mini"] = False
    CAM["goal_dist"] = 13.5
    CAM["goal_tilt"] = 44.0
    for _st in standees.values():
        _st.apply_mini_visuals()
    sync_purveyor_mini()
    if "view_btn_txt" in globals() and view_btn_txt:
        view_btn_txt.text = "Focus"


def zoom_camera(factor):
    """GEM-15 #4f: Smooth interpolated zoom target (`goal_dist`, `goal_tilt`) clamped safely above the board."""
    CAM["goal_dist"] = max(7.2, min(MINI_DIST, CAM.get("goal_dist", CAM["dist"]) * factor))
    t = max(0.0, min(1.0, (CAM["goal_dist"] - 11.4) / 44.6))
    CAM["goal_tilt"] = 36.0 + t * 24.0
    if CAM["goal_dist"] >= 44.0:
        CAM["focus_tile_idx"] = None
    now_mini = (CAM["goal_dist"] >= 44.0)
    if now_mini != CAM["mini"] and "set_ticker_folded" in globals():
        set_ticker_folded(now_mini)
    CAM["mini"] = now_mini
    for _st in standees.values():
        _st.apply_mini_visuals()
    sync_purveyor_mini()
    if "view_btn_txt" in globals() and view_btn_txt:
        view_btn_txt.text = "Board" if CAM["mini"] else "Street"


def update_camera_rig(dt):
    z_lerp = min(1.0, dt * 10.5)
    CAM["dist"] = CAM["dist"] + (CAM.get("goal_dist", CAM["dist"]) - CAM["dist"]) * z_lerp
    CAM["tilt"] = CAM["tilt"] + (CAM.get("goal_tilt", CAM["tilt"]) - CAM["tilt"]) * z_lerp

    if CAM["mini"] or CAM["dist"] >= 44.0:
        goal_pos = Vec3(*MINI_POS)
        goal_yaw = CAM["yaw_offset"]
    elif CAM.get("focus_tile_idx") is not None:
        fsp = SPACE_BY_IDX[CAM["focus_tile_idx"]]
        goal_pos = Vec3(fsp["x"], max(0.35, fsp["y"] + 0.40), fsp["z"])
        goal_yaw = CAM["yaw_offset"]
    else:
        st = standees.get(CAM["active_who"], standees["You"])
        tx, tz = lazy8_tangent(st.curr_u)
        blend = max(0.0, min(1.0, (CAM["dist"] - 16.0) / 26.0))
        street_pos = Vec3(st.x + tx * 0.85, max(0.45, st.y + 0.55), st.z + tz * 0.85)
        goal_pos = street_pos * (1.0 - blend) + Vec3(*MINI_POS) * blend
        goal_yaw = CAM["yaw_offset"]

    spd_mode = globals().get("TURN_SPEED_MODE", "1x")
    if spd_mode == "Instant":
        lerp_k = 1.0
    else:
        mult = 2.0 if spd_mode == "2x" else 1.0
        lerp_k = min(1.0, dt * 7.0 * mult)
    pivot.position = pivot.position + (goal_pos - pivot.position) * lerp_k
    pivot.rotation_y = goal_yaw
    apply_camera_transform()


if CAM["mini"]:
    pivot.position = Vec3(*MINI_POS)
apply_camera_transform()

# ---------------------------------------------------------------------
# M12 (`GEM-15` + `GEM-07`): Clean, Crisp Framed Kawaii Interface (All Text >= 18px at 1080p, Zero Overlap!)
# Note: Every `Text` lives on a `1:1` parent (`camera.ui` or `scale=1` root) at `scale >= 0.68` (`>=18.4px` @ 1080p)
#       so Ursina never squashes font proportions!
# ---------------------------------------------------------------------
INK_DARK = color.rgb32(36, 26, 24)
CREAM_HI = color.rgb32(254, 250, 242)
MUTED_INK = color.rgb32(92, 74, 68)

# 1. Framed Kawaii Top Stat Panel (`y` in `[+0.376 .. +0.498]`, Row 1 headline+buttons, Row 2 five 0-100 meter bars)
top_bar = Entity(parent=camera.ui, model="quad", texture=UI_KIT_TEX.get("top_bar"),
                 color=color.white, scale=(UI_ASPECT - 0.02, 0.122), position=(0, 0.437), z=0.05)
hud_title = Text("GRINDLINE · Crosstown",      # r2: no made-up tier and cash before a game exists
                 parent=camera.ui, position=(UI_LEFT + 0.024, 0.479), scale=0.64, color=INK_DARK, z=-0.01)


def _fit_hud_title():
    """Keep hud_title strictly left of mute_btn_rim across all aspect ratios and long Tier 5/6 role+location strings."""
    try:
        _m_rim = globals().get("mute_btn_rim")
        _m_left = (float(_m_rim.x) - float(_m_rim.scale_x) * 0.5 - 0.016) if _m_rim is not None else (UI_RIGHT - 1.035)
        _avail_w = max(0.28, _m_left - float(hud_title.x))
        _raw_w = float(getattr(hud_title, "width", 0.0) or 0.0)
        if _raw_w > 0 and _raw_w * 0.64 > _avail_w:
            hud_title.scale = max(0.44, min(0.64, _avail_w / _raw_w))
        else:
            hud_title.scale = 0.64
    except Exception:
        hud_title.scale = 0.64

# Row 2: Five Labelled 0-100 Stat Meter Bars (`Bankroll`, `Clout`, `Cred`, `Joy`, `Hours`) + target ticks + animated delta arrows
METER_SPECS = [
    ("bankroll",    "Bankroll",    "icon_bankroll",    color.rgb32(254, 243, 199), color.rgb32(217, 119, 6),  "Net Worth / $130 per pt · Win at 100 (80 Corner Office, 85 Polymath)."),
    ("clout",       "Clout",       "icon_clout",       color.rgb32(224, 242, 254), color.rgb32(2, 132, 199),  "Tier floor + Standing + Suit · Unlocks promotions & 100 Corner Office."),
    ("credentials", "Credentials", "icon_credentials", color.rgb32(243, 232, 255), color.rgb32(126, 34, 206), "Night classes & study · Unlocks Tier interviews & 100 Polymath (3 tracks)."),
    ("joy",         "Joy",         "icon_joy",         color.rgb32(252, 231, 243), color.rgb32(13, 148, 136), "Base 20 + Home + Gear + Heart - 5 per Burnout/Hangry · Win at 82-100."),
]
METER_ANIM = {}  # mkey -> {"last": val, "until": ts, "up": True}


def _meter_slot_geom(idx):
    span = (UI_RIGHT - UI_LEFT) - 0.024
    step = span / 5.0
    mw = step - 0.012
    cx = UI_LEFT + 0.012 + (idx + 0.5) * step
    tw = max(0.14, mw - 0.056)
    tl = cx - mw * 0.5 + 0.044
    return cx, mw, tl, tw


meter_widgets = {}
for _mi_idx, (_mkey, _mlab, _micon, _mbg, _mfill, _mdesc) in enumerate(METER_SPECS):
    _mx_c, _mw, _tl, _tw = _meter_slot_geom(_mi_idx)
    _mrim = Entity(parent=camera.ui, model="quad", scale=(_mw + 0.005, 0.051), position=(_mx_c, 0.410, 0.02),
                   color=INK_DARK, unlit=True)
    _mpill = Button(text="", parent=camera.ui, model="quad", scale=(_mw, 0.047),
                    position=(_mx_c, 0.410, 0.01), color=_mbg, highlight_color=color.rgb32(255, 252, 235))
    _mic = Entity(parent=camera.ui, model="quad", texture=UI_KIT_TEX.get(_micon), scale=(0.028, 0.028),
                  position=(_mx_c - _mw * 0.5 + 0.020, 0.410, -0.01), color=color.white, unlit=True)
    _mtxt = Text(f"{_mlab}  0", parent=camera.ui, position=(_tl, 0.431), scale=0.62, color=INK_DARK, z=-0.02)
    _marrow = Entity(parent=camera.ui, model="quad", texture=make_arrow_tex(True), scale=(0.014, 0.014),
                     position=(_mx_c + _mw * 0.5 - 0.058, 0.422, -0.015), color=color.white, enabled=False, unlit=True)
    _mdelta = Text("", parent=camera.ui, position=(_mx_c + _mw * 0.5 - 0.046, 0.431), scale=0.60,
                   color=color.rgb32(15, 118, 110), z=-0.02)
    _mtrack = Entity(parent=camera.ui, model="quad", color=color.rgb32(34, 38, 48), scale=(_tw, 0.013),
                     position=(_tl + _tw * 0.5, 0.397, 0.006), unlit=True)
    _mbar = Entity(parent=camera.ui, model="quad", color=_mfill, scale=(0.002, 0.010),
                   position=(_tl, 0.397, 0.002), origin=(-0.5, 0), unlit=True)
    _mtick = Entity(parent=camera.ui, model="quad", color=CREAM_HI, scale=(0.003, 0.017),
                    position=(_tl, 0.397, -0.002), enabled=False, unlit=True)
    meter_widgets[_mkey] = {
        "btn": _mpill, "rim": _mrim, "icon": _mic, "txt": _mtxt,
        "arrow": _marrow, "delta_txt": _mdelta, "track": _mtrack, "bar": _mbar, "tick": _mtick,
        "fill_col": _mfill, "label": _mlab, "desc": _mdesc, "idx": _mi_idx,
    }

# 5th Meter Slot on Row 2: Weekly Hours + Overtime + Ghost Fill Preview
_hx_c, _hmw, BAR_LEFT, BAR_W = _meter_slot_geom(4)
hrs_rim_pill = Entity(parent=camera.ui, model="quad", scale=(_hmw + 0.005, 0.051), position=(_hx_c, 0.410, 0.02),
                      color=INK_DARK, unlit=True)
hrs_pill_bg  = Entity(parent=camera.ui, model="quad", scale=(_hmw, 0.047), position=(_hx_c, 0.410, 0.01),
                      color=color.rgb32(236, 245, 255), unlit=True)
hrs_icon = Entity(parent=camera.ui, model="quad", texture=UI_KIT_TEX.get("icon_hours"),
                  scale=(0.028, 0.028), position=(_hx_c - _hmw * 0.5 + 0.020, 0.410, -0.01), color=color.white, unlit=True)
hrs_rim   = Entity(parent=camera.ui, model="quad", color=INK_DARK, scale=(BAR_W + 0.004, 0.017), position=(BAR_LEFT + BAR_W * 0.5, 0.397), z=0.008)
hrs_bg    = Entity(parent=camera.ui, model="quad", color=color.rgb32(30, 36, 48), scale=(BAR_W, 0.013), position=(BAR_LEFT + BAR_W * 0.5, 0.397), z=0.005)
hrs_std   = Entity(parent=camera.ui, model="quad", color=color.rgb32(56, 189, 248), scale=(0.002, 0.010), position=(BAR_LEFT, 0.397), origin=(-0.5, 0), z=0.002)
hrs_ot    = Entity(parent=camera.ui, model="quad", color=color.rgb32(245, 158, 11), scale=(0.001, 0.010), position=(BAR_LEFT + BAR_W * 0.833, 0.397), origin=(-0.5, 0), z=0.001)
hrs_ghost = Entity(parent=camera.ui, model="quad", color=color.rgba32(253, 224, 71, 225), scale=(0.001, 0.012),
                   position=(BAR_LEFT, 0.397), origin=(-0.5, 0), z=-0.001, enabled=False, unlit=True)
hrs_divider = Entity(parent=camera.ui, model="quad", color=CREAM_HI, scale=(0.003, 0.017),
                     position=(BAR_LEFT + BAR_W * 0.833, 0.397), z=-0.003, unlit=True)
hrs_txt = Text("Hours: set after your move", parent=camera.ui, position=(BAR_LEFT, 0.431), scale=0.61, color=INK_DARK, z=-0.02)

# Row 1 Right-Aligned Utility Cluster (`y = 0.469`): Mute [U], Volume Slider, News, Speed, Rivals, Stats [Tab], Help [?], Home, Street/Mini [M]
BTN_ROW1_Y = 0.469
MUTE_BTN_W = 0.098
MUTE_BTN_X = UI_RIGHT - 0.967
mute_btn_rim = Entity(parent=camera.ui, model="quad", scale=(MUTE_BTN_W + 0.005, 0.040),
                      position=(MUTE_BTN_X, BTN_ROW1_Y, 0.02), color=INK_DARK, unlit=True)
mute_btn = Button(text="", parent=camera.ui, model="quad", scale=(MUTE_BTN_W, 0.036),
                  position=(MUTE_BTN_X, BTN_ROW1_Y, 0.01), color=color.rgb32(220, 252, 231),
                  highlight_color=CREAM_HI)
mute_icon = Entity(parent=camera.ui, model="quad", texture=make_speaker_icon_tex(False),
                   scale=(0.024, 0.024), position=(MUTE_BTN_X - MUTE_BTN_W * 0.5 + 0.016, BTN_ROW1_Y, -0.01),
                   color=color.white, unlit=True)
mute_txt = Text("SFX", parent=camera.ui, position=(MUTE_BTN_X + 0.012, BTN_ROW1_Y),
                origin=(0, 0), scale=0.56, color=INK_DARK, z=-0.02)

VOL_BTN_W = 0.146
VOL_BTN_X = UI_RIGHT - 0.841
VOL_TRACK_W = 0.068
VOL_TRACK_OFF = 0.026
vol_btn_rim = Entity(parent=camera.ui, model="quad", scale=(VOL_BTN_W + 0.005, 0.040),
                     position=(VOL_BTN_X, BTN_ROW1_Y, 0.02), color=INK_DARK, unlit=True)
vol_btn = Button(text="", parent=camera.ui, model="quad", scale=(VOL_BTN_W, 0.036),
                 position=(VOL_BTN_X, BTN_ROW1_Y, 0.01), color=color.rgb32(254, 250, 242),
                 highlight_color=CREAM_HI)
vol_txt = Text("70%", parent=camera.ui, position=(VOL_BTN_X - 0.042, BTN_ROW1_Y),
               origin=(0, 0), scale=0.54, color=INK_DARK, z=-0.02)
vol_track_bg = Entity(parent=camera.ui, model="quad", scale=(VOL_TRACK_W, 0.009),
                      position=(VOL_BTN_X + VOL_TRACK_OFF, BTN_ROW1_Y, -0.005),
                      color=color.rgb32(34, 38, 48), unlit=True)
vol_track_fill = Entity(parent=camera.ui, model="quad", scale=(VOL_TRACK_W * 0.7, 0.007),
                        position=(VOL_BTN_X + VOL_TRACK_OFF - VOL_TRACK_W * 0.5, BTN_ROW1_Y, -0.010),
                        origin=(-0.5, 0), color=color.rgb32(13, 148, 136), unlit=True)
vol_knob_rim = Entity(parent=camera.ui, model="quad", scale=(0.016, 0.022),
                      position=(VOL_BTN_X + VOL_TRACK_OFF - VOL_TRACK_W * 0.5 + VOL_TRACK_W * 0.7, BTN_ROW1_Y, -0.015),
                      color=INK_DARK, unlit=True)
vol_knob = Entity(parent=camera.ui, model="quad", scale=(0.012, 0.018),
                  position=(VOL_BTN_X + VOL_TRACK_OFF - VOL_TRACK_W * 0.5 + VOL_TRACK_W * 0.7, BTN_ROW1_Y, -0.020),
                  color=BRASS_HI, unlit=True)
AUDIO_DRAG_ACTIVE = False

herald_top_w = 0.150
herald_top_x = UI_RIGHT - 0.689
herald_top_rim = Entity(parent=camera.ui, model="quad", scale=(herald_top_w + 0.006, 0.040),
                        position=(herald_top_x, BTN_ROW1_Y, 0.02), color=INK_DARK, enabled=False, unlit=True)
herald_top_btn = Button(text="", parent=camera.ui, model="quad", scale=(herald_top_w, 0.036),
                        position=(herald_top_x, BTN_ROW1_Y, 0.01), color=color.rgb32(254, 243, 199),
                        highlight_color=CREAM_HI, enabled=False)
herald_top_icon = Entity(parent=camera.ui, model="quad", texture=make_herald_icon_tex("market", False, 1),
                         scale=(0.026, 0.026), position=(herald_top_x - herald_top_w * 0.5 + 0.018, BTN_ROW1_Y, -0.01),
                         color=color.white, enabled=False, unlit=True)
herald_top_txt = Text("News", parent=camera.ui, position=(herald_top_x - herald_top_w * 0.5 + 0.034, BTN_ROW1_Y + 0.009),
                      scale=0.56, color=INK_DARK, z=-0.02, enabled=False)

SPEED_BTN_W = 0.124
SPEED_BTN_X = UI_RIGHT - 0.548
speed_btn_rim = Entity(parent=camera.ui, model="quad", scale=(SPEED_BTN_W + 0.005, 0.040),
                       position=(SPEED_BTN_X, BTN_ROW1_Y, 0.02), color=INK_DARK, unlit=True)
speed_btn = Button(text="", parent=camera.ui, model="quad", scale=(SPEED_BTN_W, 0.036),
                   position=(SPEED_BTN_X, BTN_ROW1_Y, 0.01), color=color.rgb32(254, 243, 199),
                   highlight_color=CREAM_HI)
speed_txt = Text(f"Speed: {TURN_SPEED_MODE}", parent=camera.ui, position=(SPEED_BTN_X, BTN_ROW1_Y, -0.02),
                 origin=(0, 0), scale=0.56, color=INK_DARK)

RIVALS_BTN_W = 0.104
RIVALS_BTN_X = UI_RIGHT - 0.430
rivals_btn_rim = Entity(parent=camera.ui, model="quad", scale=(RIVALS_BTN_W + 0.005, 0.040),
                        position=(RIVALS_BTN_X, BTN_ROW1_Y, 0.02), color=INK_DARK, unlit=True)
rivals_btn = Button(text="", parent=camera.ui, model="quad", scale=(RIVALS_BTN_W, 0.036),
                    position=(RIVALS_BTN_X, BTN_ROW1_Y, 0.01), color=color.rgb32(224, 242, 254),
                    highlight_color=CREAM_HI)
rivals_txt = Text("Rivals", parent=camera.ui, position=(RIVALS_BTN_X, BTN_ROW1_Y, -0.02),
                  origin=(0, 0), scale=0.56, color=INK_DARK)

STATS_BTN_W = 0.102
STATS_BTN_X = UI_RIGHT - 0.323
stats_btn_rim = Entity(parent=camera.ui, model="quad", scale=(STATS_BTN_W + 0.005, 0.040),
                       position=(STATS_BTN_X, BTN_ROW1_Y, 0.02), color=INK_DARK, unlit=True)
stats_btn = Button(text="", parent=camera.ui, model="quad", scale=(STATS_BTN_W, 0.036),
                   position=(STATS_BTN_X, BTN_ROW1_Y, 0.01), color=color.rgb32(220, 252, 231),
                   highlight_color=CREAM_HI)
stats_txt = Text("Stats", parent=camera.ui, position=(STATS_BTN_X, BTN_ROW1_Y, -0.02),
                 origin=(0, 0), scale=0.56, color=INK_DARK)

HELP_BTN_W = 0.084
HELP_BTN_X = UI_RIGHT - 0.226
help_btn_rim = Entity(parent=camera.ui, model="quad", scale=(HELP_BTN_W + 0.005, 0.040),
                      position=(HELP_BTN_X, BTN_ROW1_Y, 0.02), color=INK_DARK, unlit=True)
help_btn = Button(text="", parent=camera.ui, model="quad", scale=(HELP_BTN_W, 0.036),
                  position=(HELP_BTN_X, BTN_ROW1_Y, 0.01), color=color.rgb32(243, 232, 255),
                  highlight_color=CREAM_HI)
help_txt = Text("Help", parent=camera.ui, position=(HELP_BTN_X, BTN_ROW1_Y, -0.02),
                origin=(0, 0), scale=0.56, color=INK_DARK)

HOME_BTN_W = 0.068
HOME_BTN_X = UI_RIGHT - 0.146
home_btn_rim = Entity(parent=camera.ui, model="quad", scale=(HOME_BTN_W + 0.005, 0.040),
                      position=(HOME_BTN_X, BTN_ROW1_Y, 0.015), color=INK_DARK, unlit=True)
home_btn = Button(text="", parent=camera.ui, model="quad", scale=(HOME_BTN_W, 0.036),
                  position=(HOME_BTN_X, BTN_ROW1_Y, 0.01), color=color.rgb32(254, 243, 199),
                  highlight_color=BRASS_HI)
home_btn_txt = Text("Home", parent=camera.ui, position=(HOME_BTN_X, BTN_ROW1_Y, -0.02), origin=(0, 0), scale=0.56, color=INK_DARK)
home_btn.on_click = lambda: (play_sfx("ui_click"), snap_to_active())

VIEW_BTN_W = 0.104
VIEW_BTN_X = UI_RIGHT - 0.056
view_btn_rim = Entity(parent=camera.ui, model="quad", scale=(VIEW_BTN_W + 0.005, 0.040),
                      position=(VIEW_BTN_X, BTN_ROW1_Y, 0.015), color=INK_DARK, unlit=True)
view_btn = Button(text="", parent=camera.ui, model="quad", scale=(VIEW_BTN_W, 0.036),
                  position=(VIEW_BTN_X, BTN_ROW1_Y, 0.01), color=color.rgb32(224, 242, 254),
                  highlight_color=BRASS_HI)
view_btn_txt = Text("Board" if CAM["mini"] else "Street", parent=camera.ui,
                    position=(VIEW_BTN_X, BTN_ROW1_Y, -0.02), origin=(0, 0), scale=0.56, color=INK_DARK)
view_btn.on_click = lambda: (play_sfx("ui_click"), toggle_miniature(None))


def sync_audio_controls():
    muted = bool(AUDIO.muted) if AUDIO is not None else True
    vol = float(AUDIO.volume) if AUDIO is not None else 0.70
    eff = 0.0 if muted else max(0.0, min(1.0, vol))
    pct = int(round(vol * 100))

    mute_icon.texture = make_speaker_icon_tex(muted)
    mute_btn.color = color.rgb32(254, 226, 226) if muted else color.rgb32(220, 252, 231)
    mute_txt.text = "Muted" if muted else "SFX"
    mute_txt.scale = 0.52 if muted else 0.56

    track_left = VOL_BTN_X + VOL_TRACK_OFF - VOL_TRACK_W * 0.5
    vol_txt.x = VOL_BTN_X - 0.042
    vol_txt.text = "Mute" if muted else f"{pct}%"
    vol_txt.color = color.rgb32(190, 24, 93) if muted else INK_DARK
    vol_track_bg.x = VOL_BTN_X + VOL_TRACK_OFF
    vol_track_fill.x = track_left
    vol_track_fill.scale_x = max(0.002, VOL_TRACK_W * eff)
    vol_track_fill.color = color.rgb32(148, 163, 184) if muted else color.rgb32(13, 148, 136)
    knob_x = track_left + VOL_TRACK_W * max(0.0, min(1.0, vol))
    vol_knob_rim.x = vol_knob.x = knob_x
    vol_knob.color = color.rgb32(203, 213, 225) if muted else BRASS_HI


def toggle_audio_mute(persist=True, show_toast=True):
    if AUDIO is None:
        return
    now_m = AUDIO.toggle_mute(persist=persist)
    sync_audio_controls()
    if not now_m:
        play_sfx("ui_click", min_interval=0.0)
    if show_toast and "show_action_toast" in globals():
        show_action_toast("Audio muted" if now_m else f"Audio unmuted ({int(round(AUDIO.volume * 100))}%)", 1.6)


def set_audio_volume(vol, persist=True, preview_sfx=False, auto_unmute=True):
    if AUDIO is None:
        return
    new_v = AUDIO.set_volume(vol, persist=persist, auto_unmute=auto_unmute)
    sync_audio_controls()
    if preview_sfx and not AUDIO.muted and new_v > 0.0:
        play_sfx("ui_click", min_interval=0.0)


def _audio_vol_from_mouse_x(mx):
    track_left = VOL_BTN_X + VOL_TRACK_OFF - VOL_TRACK_W * 0.5
    return max(0.0, min(1.0, (float(mx) - track_left) / VOL_TRACK_W))


def _on_vol_slider_click():
    global AUDIO_DRAG_ACTIVE
    AUDIO_DRAG_ACTIVE = True
    mx = float(getattr(mouse, "x", VOL_BTN_X) or VOL_BTN_X)
    set_audio_volume(_audio_vol_from_mouse_x(mx), persist=True, preview_sfx=True)


mute_btn.on_click = Func(toggle_audio_mute, True, True)
vol_btn.on_click = _on_vol_slider_click
sync_audio_controls()

# 2. Framed Life Meter Hover Tooltip Card (`GEM-15` #4d) + Crosstown Herald Hover Tooltip (`GEM-18` #2)
tooltip_root = Entity(parent=camera.ui, enabled=False, z=-0.06)
tooltip_bg   = Entity(parent=tooltip_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                      scale=(0.50, 0.145), position=(UI_LEFT + 0.25, 0.292, 0.02), color=color.white, unlit=True)
tooltip_txt  = Text("", parent=tooltip_root, position=(UI_LEFT + 0.028, 0.344, -0.01), scale=0.66, color=INK_DARK)

herald_tooltip_root  = Entity(parent=camera.ui, enabled=False, z=-0.075)
herald_tip_bg        = Entity(parent=herald_tooltip_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                              scale=(0.86, 0.26), position=(0.0, 0.218, 0.02), color=color.white, unlit=True)
herald_tip_title     = Text("THE CROSSTOWN HERALD — WHAT CHANGED", parent=herald_tooltip_root,
                              position=(-0.39, 0.322, -0.01), scale=0.72, color=INK_DARK)
herald_tip_body      = Text("", parent=herald_tooltip_root,
                              position=(-0.39, 0.284, -0.01), scale=0.68, color=INK_DARK)

# Compact "What Rivals Did" Top-Right Summary Card (click any row for Rival Stat Sheet)
RIVALS_CARD_W = 0.62
RIVALS_CARD_H = 0.205
RIVALS_CARD_X = UI_RIGHT - RIVALS_CARD_W * 0.5 - 0.012
RIVALS_CARD_Y = 0.254
RIVALS_CARD_OPEN = False
RIVALS_USER_PINNED = None

rivals_summary_root = Entity(parent=camera.ui, enabled=False, z=0.045)
rivals_summary_bg = Entity(parent=rivals_summary_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                           scale=(RIVALS_CARD_W, RIVALS_CARD_H), position=(RIVALS_CARD_X, RIVALS_CARD_Y, 0.02),
                           color=color.white, unlit=True)
rivals_summary_hd = Entity(parent=rivals_summary_root, model="quad",
                           scale=(RIVALS_CARD_W - 0.040, 0.036),
                           position=(RIVALS_CARD_X, RIVALS_CARD_Y + RIVALS_CARD_H * 0.5 - 0.028, 0.01),
                           color=color.rgba32(201, 162, 77, 55), unlit=True)
rivals_summary_title = Text("WHAT RIVALS DID · WEEK 1", parent=rivals_summary_root,
                            position=(RIVALS_CARD_X - RIVALS_CARD_W * 0.5 + 0.024, RIVALS_CARD_Y + RIVALS_CARD_H * 0.5 - 0.019, -0.01),
                            scale=0.66, color=INK_DARK)
rivals_row_btns = []
rivals_row_dots = []
rivals_row_txts = []
for _ri_idx, _rnm in enumerate(("Tanner Vance", "Sloane Mercer", "Devon Cho")):
    _ry = RIVALS_CARD_Y + 0.030 - _ri_idx * 0.048
    _rx = RIVALS_CARD_X - RIVALS_CARD_W * 0.5 + 0.032
    _rbtn = Button(text="", parent=rivals_summary_root, model="quad",
                   scale=(RIVALS_CARD_W - 0.044, 0.040), position=(RIVALS_CARD_X, _ry - 0.008, 0.006),
                   color=color.rgba32(255, 255, 255, 40), highlight_color=color.rgba32(254, 243, 199, 175))
    _rdot = Entity(parent=rivals_summary_root, model="quad", scale=(0.014, 0.014),
                   position=(_rx, _ry - 0.008, -0.01), color=RIVAL_COL.get(_rnm, BRASS_HI), unlit=True)
    _rtxt = Text(f"{_rnm.split()[0]}: Ready on Crosstown.", parent=rivals_summary_root,
                 position=(_rx + 0.018, _ry, -0.01), scale=0.64, color=INK_DARK)
    rivals_row_btns.append(_rbtn)
    rivals_row_dots.append(_rdot)
    rivals_row_txts.append(_rtxt)

# 3. Framed Roz's Ticker & Standings + CTSE Ribbon + Clickable Seat Sheet Chips
TICKER_W = UI_ASPECT * 0.98
TICKER_TOP_Y = 0.362
TICKER_HD_H = 0.036
TICKER_SCROLL_X = 0.0
TICKER_PAUSED = False
TICKER_STREAM_TEXT = "CTSE: Market Open  ·  Click ticker to open The Crosstown Herald"
TICKER_FOLDED = bool(CAM["mini"])
TICKER_BODY_LINES = 8

ticker_bg = Entity(parent=camera.ui, model="quad", texture=UI_KIT_TEX.get("panel_large"),
                   color=color.white, scale=(TICKER_W, 0.25), position=(UI_LEFT + TICKER_W * 0.5, 0.24), z=0.05)
ticker_hd = Button(text="", parent=camera.ui, model="quad", scale=(TICKER_W - 0.044, TICKER_HD_H),
                   position=(UI_LEFT + TICKER_W * 0.5, TICKER_TOP_Y - 0.002, 0.01),
                   color=color.rgba32(201, 162, 77, 45), highlight_color=color.rgba32(245, 203, 92, 120))
ticker_hd_txt = Text("Crosstown Ticker", parent=camera.ui,
                     position=(UI_LEFT + 0.036, TICKER_TOP_Y + 0.006), scale=0.68, color=INK_DARK, z=-0.01)
_init_tks = DATA.get("stocks") or [{"ticker": k, "start_price": v.get("base", 100)} for k, v in (DATA.get("market", {}).get("tickers") or {}).items()]
_init_stocks = "  ".join(f"{s.get('ticker', s.get('id', '?'))} ${s.get('start_price', s.get('price', 100))}" for s in _init_tks)
ctse_txt = Text(f"CTSE: {_init_stocks}" if _init_stocks else "CTSE: Market Open",
                parent=camera.ui, position=(UI_LEFT + 0.036, 0.302), scale=0.64, color=MUTED_INK, z=-0.01)
ticker_body = Text("Spinning up season...", parent=camera.ui, position=(UI_LEFT + 0.032, 0.276),
                   scale=0.58, color=INK_DARK, z=-0.01, enabled=(not TICKER_FOLDED))

seat_chip_widgets = []
for _sci, (_swho, _slbl) in enumerate([("You", "You"), ("Tanner Vance", "Tanner"), ("Sloane Mercer", "Sloane"), ("Devon Cho", "Devon")]):
    _sc_w = (TICKER_W - 0.068) / 4.0
    _sc_x = UI_LEFT + 0.028 + _sc_w * 0.5 + _sci * (_sc_w + 0.004)
    _sc_rim = Entity(parent=camera.ui, model="quad", scale=(_sc_w + 0.003, 0.028), position=(_sc_x, 0.145, 0.008),
                     color=RIVAL_COL.get(_swho, INK_DARK), unlit=True, enabled=(not TICKER_FOLDED))
    _sc_btn = Button(text="", parent=camera.ui, model="quad", scale=(_sc_w, 0.025), position=(_sc_x, 0.145, 0.002),
                     color=color.rgb32(252, 247, 237), highlight_color=CREAM_HI, enabled=(not TICKER_FOLDED))
    _sc_txt = Text(f"Stats: {_slbl}", parent=camera.ui, position=(_sc_x, 0.145, -0.01), origin=(0, 0),
                   scale=0.50, color=INK_DARK, enabled=(not TICKER_FOLDED))
    seat_chip_widgets.append({"who": _swho, "label": _slbl, "rim": _sc_rim, "btn": _sc_btn, "txt": _sc_txt})


def fit_ticker_panel():
    top_edge = TICKER_TOP_Y + TICKER_HD_H * 0.5 + 0.016
    if TICKER_FOLDED:
        ticker_body.enabled = False
        ctse_txt.enabled = False
        for _sw in seat_chip_widgets:
            _sw["rim"].enabled = _sw["btn"].enabled = _sw["txt"].enabled = False
        ticker_bg.texture = UI_KIT_TEX.get("hint_pill")
        ticker_bg.scale_y = TICKER_HD_H + 0.012
        ticker_bg.y = TICKER_TOP_Y
        ticker_hd_txt.y = TICKER_TOP_Y + 0.008
        ticker_hd_txt.text = "Show Ticker"
    else:
        ticker_body.enabled = True
        ctse_txt.enabled = True
        ticker_bg.texture = UI_KIT_TEX.get("panel_large")
        body_h = max(0.155, TICKER_BODY_LINES * 0.024 + 0.104)
        total_h = TICKER_HD_H + body_h
        ticker_bg.scale_y = total_h
        ticker_bg.y = top_edge - total_h * 0.5
        ticker_hd_txt.y = TICKER_TOP_Y + 0.004
        ticker_hd_txt.text = "Hide Ticker"
        chip_y = top_edge - total_h + 0.032
        _sc_w = (TICKER_W - 0.068) / 4.0
        for _sci, _sw in enumerate(seat_chip_widgets):
            _sc_x = UI_LEFT + 0.028 + _sc_w * 0.5 + _sci * (_sc_w + 0.004)
            _sw["rim"].scale_x = _sc_w + 0.003
            _sw["btn"].scale_x = _sc_w
            _sw["rim"].x = _sw["btn"].x = _sw["txt"].x = _sc_x
            _sw["rim"].y = _sw["btn"].y = _sw["txt"].y = chip_y
            _sw["rim"].enabled = _sw["btn"].enabled = _sw["txt"].enabled = True


def set_ticker_folded(folded):
    global TICKER_FOLDED
    TICKER_FOLDED = bool(folded)
    fit_ticker_panel()


def toggle_ticker_fold():
    set_ticker_folded(not TICKER_FOLDED)


fit_ticker_panel()
ticker_hd.on_click = toggle_ticker_fold

# 4. Framed Fading "What Just Happened" Action Toast (`GEM-15` #4e) + Mini-View Tile Hover Pill (`GEM-07` #3)
toast_root = Entity(parent=camera.ui, enabled=False, z=-0.05)
toast_bg   = Entity(parent=toast_root, model="quad", texture=UI_KIT_TEX.get("hint_pill") or UI_KIT_TEX.get("toast"),      # r2: dark ink needs the cream pill
                    scale=(0.66, 0.062), position=(0.12, 0.328, 0.02), color=color.white, unlit=True)
toast_txt  = Text("", parent=toast_root, position=(0.12, 0.328, -0.01), origin=(0, 0), scale=0.70, color=INK_DARK)
TOAST_STATE = {"until": 0.0, "fade_dur": 0.65, "queue": (gch.ToastQueueState(max_visible=2, fade_dur=0.65) if "gch" in globals() and hasattr(gch, "ToastQueueState") else None)}


def show_action_toast(msg, hold_sec=3.2):
    if not msg:
        return
    spd = globals().get("TURN_SPEED_MODE", "1x")
    scale_t = 0.42 if spd == "Instant" else (0.62 if spd == "2x" else 1.0)
    # 0.8.0 step 3, hand play: a long line was made so small that nobody could read it, and then cut. Two lines at one size now.
    _tl = wrap_to_width_0716(" ".join(_no_bang(str(msg)).split()), 0.72, 0.86)
    toast_txt.text = chr(10).join(_tl[:2]) if len(_tl) < 3 else chr(10).join(wrap_to_width_0716(" ".join(_no_bang(str(msg)).split()), 0.80, 0.76)[:2])
    toast_txt.scale = 0.86 if len(_tl) < 3 else 0.76
    _tw = text_width_0716(toast_txt.text, toast_txt.scale[0])
    TOAST_STATE["until"] = time.time() + max(0.8, hold_sec * scale_t)
    toast_bg.color = color.white
    toast_txt.color = INK_DARK
    # r2, hand play: "Pick one of the choices to go on." lay unseen behind the window it was about
    _over = bool(globals().get("modal_root") is not None and modal_root.enabled)
    if _over:                                # 0.7.18, hand play: at the Instant speed this hint was gone in under a second
        TOAST_STATE["until"] = time.time() + max(3.0, hold_sec)
    if _over and len(_tl) == 1:              # 0.8.0 (Dexter): over a window in large print the hint is large too
        toast_txt.scale, toast_bg.scale = 1.05, (0.86, 0.084, 1)
    else:
        toast_bg.scale = (max(0.40, _tw + 0.11), 0.062 if len(_tl) == 1 else 0.092, 1)
    toast_root.z, toast_root.y = (-0.50, 0.048) if _over else (-0.05, 0.0)
    toast_root.enabled = True


tile_inspect_root = Entity(parent=camera.ui, enabled=False, z=-0.05)
tile_inspect_bg   = Entity(parent=tile_inspect_root, model="quad", texture=UI_KIT_TEX.get("hint_pill") or UI_KIT_TEX.get("toast"),
                           scale=(0.62, 0.058), position=(0.0, -0.268, 0.02), color=color.white, unlit=True)
tile_inspect_txt  = Text("", parent=tile_inspect_root, position=(0.0, -0.268, -0.01), origin=(0, 0), scale=0.68, color=INK_DARK)
HOVERED_TILE_IDX = None

# 5. Framed `∞` Minimap (Anchored above the End Week wing so it NEVER overlaps the Card Tray!)
MM_W, MM_H = 0.244, 0.142
mm_root  = Entity(parent=camera.ui, position=(UI_RIGHT - MM_W * 0.5, -0.228), z=0.04)
mm_frame = Entity(parent=mm_root, model="quad", texture=UI_KIT_TEX.get("minimap_frame"),
                  scale=(MM_W + 0.012, MM_H + 0.014), color=color.white, z=0.02, unlit=True)
# 0.7.16: the title sits on its own dark strip (cream on the amber frame was contrast 2.5, dark ink 3.8)
# 0.7.16 r2: the dark strip did not line up with the frame's own gold header, so the title is now dark ink on the header
mm_title_bg = Entity(parent=camera.ui, model="quad", color=color.rgb32(36, 26, 24), unlit=True, visible=False,
                     scale=(0.128, 0.026), position=(UI_RIGHT - MM_W + 0.014 + 0.058, -0.170 - 0.0125, -0.005))
mm_title = Text("BOARD MAP", parent=camera.ui, position=(UI_RIGHT - MM_W + 0.014, -0.170), scale=0.62, color=INK_DARK, z=-0.01)

for _mi in range(52):
    _mu = 2.0 * math.pi * _mi / 52.0
    _mx = -0.096 * math.sin(_mu)
    _my = -0.036 * math.sin(2.0 * _mu) - 0.012
    _mc = DCOL["Southside"][0] if _mu < 0.5 * math.pi else (
          DCOL["Northgate"][0] if _mu < math.pi else (
          DCOL["Midtown"][0] if _mu < 1.5 * math.pi else DCOL["Harborline"][0]))
    Entity(parent=mm_root, model="quad", position=(_mx, _my, -0.005), scale=(0.007, 0.007), color=_mc, unlit=True)

Entity(parent=mm_root, model="quad", position=(0, -0.012, -0.01), scale=(0.012, 0.012), color=BRASS_HI, unlit=True)
mm_dots = {}
for _who, _col in RIVAL_COL.items():
    _dot_wrap = Entity(parent=mm_root, position=(0, -0.012, -0.02))
    Entity(parent=_dot_wrap, model="quad", scale=(0.020, 0.020), color=color.white, z=0.002, unlit=True)
    Entity(parent=_dot_wrap, model="quad", scale=(0.014, 0.014), color=_col, z=-0.002, unlit=True)
    mm_dots[_who] = _dot_wrap
mm_purveyor = Entity(parent=mm_root, model="quad", position=(0, -0.012, -0.018), rotation_z=45, scale=(0.012, 0.012), color=BRASS_HI, unlit=True)

# 6. Framed Kawaii Card Tray (`UI_LEFT` .. `UI_RIGHT - 0.254`) + Framed 4-State End Week Wing
RIGHT_WING_W = 0.244
TRAY_W = (UI_RIGHT - UI_LEFT) - RIGHT_WING_W - 0.012
dock_bg = Entity(parent=camera.ui, model="quad", texture=UI_KIT_TEX.get("tray"),
                 color=color.white, scale=(TRAY_W, 0.056), position=(UI_LEFT + TRAY_W * 0.5, -0.466), z=0.05)
dock_hint_bg = Entity(parent=camera.ui, model="quad", texture=UI_KIT_TEX.get("hint_pill"),
                      color=color.white, scale=(1.02, 0.036), position=(UI_LEFT + 0.525, -0.466), z=0.01, enabled=False, unlit=True)
DOCK_HINT_OPEN_0716 = "Hover a card to read it  ·  Click to open  ·  Double-click to play  ·  End Week when done"
DOCK_HINT_SHUT_0716 = "Your cards are put away for now  ·  They come back when it is your turn to play"
dock_hint = Text(DOCK_HINT_OPEN_0716,
                 parent=camera.ui, position=(UI_LEFT + 0.022, -0.456), scale=0.66, color=INK_DARK, z=-0.01)

deck_back_pile = Entity(parent=camera.ui, model="quad", texture=CARD_BACK_TEX,
                        scale=(0.056, 0.078), position=(UI_LEFT + 0.058, -0.360, -0.012),
                        color=color.white, enabled=False, unlit=True)
deck_pile_btn = Button(text="", parent=camera.ui, model="quad",
                       scale=(0.062, 0.082), position=(UI_LEFT + 0.058, -0.360, -0.014),
                       color=color.rgba32(0, 0, 0, 0), highlight_color=color.rgba32(253, 224, 71, 60), enabled=False)

deck_count_rim = Entity(parent=camera.ui, model="quad", scale=(0.112, 0.036),
                        position=(UI_RIGHT - RIGHT_WING_W - 0.194, -0.466, -0.008), color=INK_DARK, unlit=True)
deck_count_btn = Button(text="", parent=camera.ui, model="quad", scale=(0.108, 0.032),
                        position=(UI_RIGHT - RIGHT_WING_W - 0.194, -0.466, -0.012),
                        color=color.rgb32(254, 243, 199), highlight_color=CREAM_HI)
deck_count_txt = Text("Deck (0)", parent=camera.ui, position=(UI_RIGHT - RIGHT_WING_W - 0.194, -0.466, -0.02),
                      origin=(0, 0), scale=0.64, color=INK_DARK)

discard_count_rim = Entity(parent=camera.ui, model="quad", scale=(0.112, 0.036),
                           position=(UI_RIGHT - RIGHT_WING_W - 0.074, -0.466, -0.008), color=INK_DARK, unlit=True)
discard_count_btn = Button(text="", parent=camera.ui, model="quad", scale=(0.108, 0.032),
                           position=(UI_RIGHT - RIGHT_WING_W - 0.074, -0.466, -0.012),
                           color=color.rgb32(224, 242, 254), highlight_color=CREAM_HI)
discard_count_txt = Text("Disc (0)", parent=camera.ui, position=(UI_RIGHT - RIGHT_WING_W - 0.074, -0.466, -0.02),
                         origin=(0, 0), scale=0.64, color=INK_DARK)

# 7. Full-Size 3-Section Big Card Inspector (Select to Inspect -> Press Play Card to Use)
big_card_root = Entity(parent=camera.ui, enabled=False, z=-0.07)
big_card_glow = Entity(parent=big_card_root, model="quad", texture=UI_KIT_TEX.get("big_card_glow"),
                       scale=(0.340, 0.472), position=(-0.235, 0.018, 0.03), color=color.white, unlit=True)
big_card_art  = Button(text="", parent=big_card_root, model="quad",
                       scale=(0.300, 0.420), position=(-0.235, 0.018, 0.01),
                       color=color.white, highlight_color=color.rgb32(255, 252, 236))
big_info_bg   = Entity(parent=big_card_root, model="quad", texture=UI_KIT_TEX.get("panel_large"),
                       scale=(0.66, 0.585), position=(0.275, 0.034, 0.02), color=color.white, unlit=True)
big_title_txt = Text("", parent=big_card_root, position=(-0.018, 0.286, -0.01), scale=1.12, color=INK_DARK)
big_tags_txt  = Text("", parent=big_card_root, position=(-0.018, 0.236, -0.01), scale=0.92, color=MUTED_INK)
big_stats_txt = Text("", parent=big_card_root, position=(-0.018, 0.188, -0.01), scale=1.08, color=INK_DARK)
big_rules_txt = Text("", parent=big_card_root, position=(-0.018, 0.104, -0.01), scale=1.02, color=INK_DARK)
big_flavor_txt = Text("", parent=big_card_root, position=(-0.018, -0.050, -0.01), scale=0.92, color=MUTED_INK)
big_warn_txt  = Text("", parent=big_card_root, position=(-0.018, -0.126, -0.01), scale=0.94, color=color.rgb32(190, 24, 93))
big_play_btn  = Button(text="", parent=big_card_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                       scale=(0.330, 0.070), position=(0.150, -0.198, -0.01), color=color.white, highlight_color=CREAM_HI)
big_play_txt  = Text("Play Card", parent=big_card_root, position=(0.150, -0.198, -0.02), origin=(0, 0), scale=0.90, color=INK_DARK)
big_close_btn = Button(text="", parent=big_card_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                       scale=(0.225, 0.068), position=(0.452, -0.198, -0.01), color=color.white, highlight_color=CREAM_HI)
big_close_txt = Text("Put Back", parent=big_card_root, position=(0.452, -0.198, -0.02), origin=(0, 0), scale=0.84, color=INK_DARK)

# 8. Unused-Hours End Week Confirmation Prompt (`GEM-15` #4c: "End with 12 hours unused?")
endweek_confirm_root = Entity(parent=camera.ui, enabled=False, z=-0.12)
Entity(parent=endweek_confirm_root, model="quad", color=color.rgba32(12, 16, 24, 175), scale=(2.4, 1.4), position=(0, 0, 0.04))
Entity(parent=endweek_confirm_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
       scale=(0.78, 0.33), position=(0, 0.02, 0.02), color=color.white, unlit=True)      # 0.8.0 r2 (PC-Ops): larger words
endweek_confirm_title = Text("End with 12 hours unused?", parent=endweek_confirm_root,
                             position=(0, 0.122, -0.01), origin=(0, 0), scale=1.16, color=INK_DARK)
endweek_confirm_sub   = Text("You still have playable cards that fit in your regular 40-hour week.",
                             parent=endweek_confirm_root, position=(0, 0.044, -0.01), origin=(0, 0), scale=0.92, color=INK_DARK)
endweek_yes_btn = Button(text="", parent=endweek_confirm_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                         scale=(0.30, 0.082), position=(-0.168, -0.070, -0.01), color=color.white, highlight_color=CREAM_HI)
Text("End Week", parent=endweek_confirm_root, position=(-0.168, -0.070, -0.02), origin=(0, 0), scale=0.92, color=INK_DARK)
endweek_no_btn  = Button(text="", parent=endweek_confirm_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                         scale=(0.30, 0.082), position=(0.168, -0.070, -0.01), color=color.white, highlight_color=CREAM_HI)
Text("Keep Playing", parent=endweek_confirm_root, position=(0.168, -0.070, -0.02), origin=(0, 0), scale=0.92, color=INK_DARK)


def _sync_pile_badges_pos(expanded):
    if expanded:
        deck_back_pile.enabled = (CARD_BACK_TEX is not None)
        deck_pile_btn.enabled = (CARD_BACK_TEX is not None)
        deck_back_pile.position = (UI_LEFT + 0.058, -0.358, -0.012)
        deck_pile_btn.position = (UI_LEFT + 0.058, -0.358, -0.014)
        dx, dy_d, dy_x = UI_LEFT + 0.058, -0.422, -0.462
        deck_count_rim.position = (dx, dy_d, -0.008)
        deck_count_btn.position = (dx, dy_d, -0.012)
        deck_count_txt.position = (dx, dy_d, -0.020)
        discard_count_rim.position = (dx, dy_x, -0.008)
        discard_count_btn.position = (dx, dy_x, -0.012)
        discard_count_txt.position = (dx, dy_x, -0.020)
    else:
        deck_back_pile.enabled = False
        deck_pile_btn.enabled = False
        dx1 = UI_RIGHT - RIGHT_WING_W - 0.194
        dx2 = UI_RIGHT - RIGHT_WING_W - 0.074
        deck_count_rim.position = (dx1, -0.466, -0.008)
        deck_count_btn.position = (dx1, -0.466, -0.012)
        deck_count_txt.position = (dx1, -0.466, -0.020)
        discard_count_rim.position = (dx2, -0.466, -0.008)
        discard_count_btn.position = (dx2, -0.466, -0.012)
        discard_count_txt.position = (dx2, -0.466, -0.020)


def set_dock_expanded(expanded):
    TRAY_W_NOW = (UI_RIGHT - UI_LEFT) - RIGHT_WING_W - 0.012
    dock_bg.scale_x = TRAY_W_NOW
    dock_bg.x = UI_LEFT + TRAY_W_NOW * 0.5
    if expanded:
        dock_bg.scale_y = 0.194
        dock_bg.y = -0.398
        dock_hint_bg.enabled = True
        dock_hint_bg.x = UI_LEFT + 0.485
        dock_hint_bg.y = -0.278
        dock_hint.y = -0.269
        if getattr(dock_hint, "_mode0716", "") not in ("open", "promo"):
            dock_hint._mode0716 = "open"
            dock_hint.text = DOCK_HINT_OPEN_0716
        mm_root.y = -0.224
        mm_title.y = -0.1605
        mm_title_bg.y = mm_title.y - 0.0125
    else:
        dock_bg.scale_y = 0.056
        dock_bg.y = -0.466
        # 0.7.16 r2 (hand play): with the hand put away the hint lay straight on the wooden shelf, hard to read, and
        # still told you to hover cards that were not there. It keeps its pill and says what is going on.
        dock_hint_bg.enabled = True
        dock_hint_bg.x = UI_LEFT + 0.485
        dock_hint_bg.y = -0.465
        dock_hint.y = -0.456
        if getattr(dock_hint, "_mode0716", "") != "shut":
            dock_hint._mode0716 = "shut"
            dock_hint.text = DOCK_HINT_SHUT_0716
        mm_root.y = -0.365
        mm_title.y = -0.3015
        mm_title_bg.y = mm_title.y - 0.0125
    _sync_pile_badges_pos(expanded)


set_dock_expanded(False)

# 9. Framed Kawaii Choice Modal (`GEM-15` #3 & #4g — >=18.4px readable text at 1080p!)
# 0.7.16 r2: windows sit 65 px lower so they no longer cover the top bar's meters (cash, hours) while they are open
MODAL_Y_0716 = -0.060
modal_root  = Entity(parent=camera.ui, enabled=False, z=-0.10, y=MODAL_Y_0716)
Entity(parent=modal_root, model="quad", color=color.rgba32(10, 14, 22, 192), scale=(2.4, 1.4), position=(0, 0, 0.04))
Entity(parent=modal_root, model="quad", texture=UI_KIT_TEX.get("panel_large"),
       scale=(1.14, 0.68), position=(0, 0.03, 0.02), color=color.white, unlit=True)
modal_title = Text("CROSSTOWN CHOICE", parent=modal_root, position=(-0.52, 0.326, -0.02), scale=0.84, color=INK_DARK)
modal_body  = Text("", parent=modal_root, position=(-0.52, 0.258, -0.02), scale=0.70, color=INK_DARK)
modal_btns  = []

# 9b. Framed Sorted-List Deck / Discard Viewer Modal (`P1 GEM-24` #1 — alphabetical/grouped, zero draw-order peek, 0 RNG!)
pile_modal_root = Entity(parent=camera.ui, enabled=False, z=-0.108)
Entity(parent=pile_modal_root, model="quad", color=color.rgba32(10, 14, 22, 190), scale=(2.8, 1.6), position=(0, 0, 0.05))
Entity(parent=pile_modal_root, model="quad", texture=UI_KIT_TEX.get("panel_large"),
       scale=(1.22, 0.74), position=(0, 0.015, 0.03), color=color.white, unlit=True)
Entity(parent=pile_modal_root, model="quad", scale=(1.14, 0.062), position=(0, 0.330, 0.015),
       color=color.rgb32(36, 26, 24), unlit=True)
pile_title_txt = Text("DRAW PILE", parent=pile_modal_root, position=(-0.545, 0.340, -0.01), scale=0.82, color=CREAM_HI)
pile_sub_txt = Text("Sorted alphabetically by group · Draw order hidden", parent=pile_modal_root,
                    position=(-0.545, 0.278, -0.01), scale=0.68, color=MUTED_INK)
Entity(parent=pile_modal_root, model="quad", scale=(1.13, 0.450), position=(0, 0.020, 0.02),
       color=color.rgba32(255, 253, 246, 242), unlit=True)
pile_col_left = Text("", parent=pile_modal_root, position=(-0.542, 0.226, -0.01), scale=0.68, color=INK_DARK)
pile_col_right = Text("", parent=pile_modal_root, position=(0.022, 0.226, -0.01), scale=0.68, color=INK_DARK)
pile_tab_deck_btn = Button(text="", parent=pile_modal_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                           scale=(0.20, 0.054), position=(-0.43, -0.268, -0.01), color=color.white, highlight_color=CREAM_HI)
pile_tab_deck_txt = Text("Draw Pile (0)", parent=pile_modal_root, position=(-0.43, -0.268, -0.02), origin=(0, 0), scale=0.68, color=INK_DARK)
pile_tab_disc_btn = Button(text="", parent=pile_modal_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                           scale=(0.20, 0.054), position=(-0.21, -0.268, -0.01), color=color.white, highlight_color=CREAM_HI)
pile_tab_disc_txt = Text("Discard (0)", parent=pile_modal_root, position=(-0.21, -0.268, -0.02), origin=(0, 0), scale=0.68, color=INK_DARK)
pile_tab_hand_btn = Button(text="", parent=pile_modal_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                           scale=(0.18, 0.054), position=(-0.00, -0.268, -0.01), color=color.white, highlight_color=CREAM_HI)
pile_tab_hand_txt = Text("Hand (0)", parent=pile_modal_root, position=(-0.00, -0.268, -0.02), origin=(0, 0), scale=0.68, color=INK_DARK)
pile_prev_btn = Button(text="", parent=pile_modal_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                       scale=(0.11, 0.052), position=(0.165, -0.268, -0.01), color=color.white, highlight_color=CREAM_HI, enabled=False)
pile_prev_txt = Text("Prev", parent=pile_modal_root, position=(0.165, -0.268, -0.02), origin=(0, 0), scale=0.66, color=INK_DARK, enabled=False)
pile_next_btn = Button(text="", parent=pile_modal_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                       scale=(0.11, 0.052), position=(0.285, -0.268, -0.01), color=color.white, highlight_color=CREAM_HI, enabled=False)
pile_next_txt = Text("Next", parent=pile_modal_root, position=(0.285, -0.268, -0.02), origin=(0, 0), scale=0.66, color=INK_DARK, enabled=False)
pile_close_btn = Button(text="", parent=pile_modal_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                        scale=(0.20, 0.056), position=(0.455, -0.268, -0.01), color=color.white, highlight_color=CREAM_HI)
pile_close_txt = Text("Close", parent=pile_modal_root, position=(0.455, -0.268, -0.02), origin=(0, 0), scale=0.68, color=INK_DARK)
PILE_VIEW_STATE = {"kind": "deck", "page": 0}

# 10. Dedicated Framed Crosstown Herald Broadsheet Panel (`GEM-18` #2 — "the paper lands on the table")
herald_paper_root = Entity(parent=camera.ui, enabled=False, z=-0.11)
Entity(parent=herald_paper_root, model="quad", color=color.rgba32(10, 14, 22, 188), scale=(2.8, 1.6), position=(0, 0, 0.05))
Entity(parent=herald_paper_root, model="quad", texture=UI_KIT_TEX.get("panel_large"),
       scale=(1.22, 0.72), position=(0, 0.02, 0.03), color=color.white, unlit=True)
herald_sheet_ent  = Entity(parent=herald_paper_root, model="quad", texture=make_herald_broadsheet_tex("market", False),
                           scale=(1.12, 0.63), position=(0, 0.02, 0.02), color=color.white, unlit=True)
herald_mast_txt   = Text("THE CROSSTOWN HERALD", parent=herald_paper_root,
                         position=(-0.518, 0.280, -0.02), origin=(-0.5, 0), scale=0.86, color=CREAM_HI)
herald_edition_txt = Text("WEEK 1 · ACT 1 · CROSSTOWN EDITION", parent=herald_paper_root,
                          position=(0.518, 0.280, -0.02), origin=(0.5, 0), scale=0.68, color=BRASS_HI)
herald_cat_txt    = Text("[MARKET BOARD] · 1 WEEK EDITION", parent=herald_paper_root,
                         position=(-0.312, 0.205, -0.02), scale=0.68, color=color.rgb32(180, 120, 4))
herald_head_txt   = Text("", parent=herald_paper_root, position=(-0.312, 0.172, -0.02), scale=0.82, color=INK_DARK)
herald_dek_txt    = Text("", parent=herald_paper_root, position=(-0.312, 0.100, -0.02), scale=0.68, color=MUTED_INK)
herald_eff_txt    = Text("", parent=herald_paper_root, position=(-0.506, 0.012, -0.02), scale=0.68, color=INK_DARK)
herald_shield_txt = Text("", parent=herald_paper_root, position=(-0.506, -0.112, -0.02), scale=0.68, color=MUTED_INK)
herald_fold_btn   = Button(text="", parent=herald_paper_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                           scale=(0.35, 0.062), position=(0.0, -0.236, -0.01), color=color.white, highlight_color=CREAM_HI)
herald_fold_txt   = Text("Fold the Paper", parent=herald_paper_root,
                         position=(0.0, -0.236, -0.02), origin=(0, 0), scale=0.70, color=INK_DARK)
HERALD_ANIM = {"active": False, "start": 0.0, "dur": 0.26}

# 11. Dedicated Framed "INCOMING!" Rival & Barnaby Quill Kawaii Cut-In Panel (`P1 GEM-23`)
cutin_root = Entity(parent=camera.ui, enabled=False, z=-0.115, y=-0.030)      # r2: clear of the meters
Entity(parent=cutin_root, model="quad", color=color.rgba32(10, 14, 22, 196), scale=(2.8, 1.6), position=(0, 0, 0.06))
# r2 (Dexter): a second gold frame stood behind this window's own frame, and its header line poked out at both sides
cutin_sheet_ent = Entity(parent=cutin_root, model="quad", texture=make_cutin_sheet_tex("sabotage", False),
                         scale=(1.14, 0.64), position=(0, 0.02, 0.02), color=color.white, unlit=True)
cutin_portrait_ent = Entity(parent=cutin_root, model="quad", texture=STANDEE_TEX.get("Tanner Vance", [None])[0],
                            scale=(0.175, 0.270), position=(-0.411, 0.095, -0.01), color=color.white, unlit=True)
cutin_badge_ent = Entity(parent=cutin_root, model="quad", texture=make_cutin_emblem_tex("sabotage"),
                         scale=(0.070, 0.070), position=(-0.314, 0.205, -0.02), color=color.white, unlit=True)
cutin_header_txt = Text("INCOMING: OFFICE SABOTAGE", parent=cutin_root,
                        position=(-0.532, 0.289, -0.02), origin=(-0.5, 0), scale=0.84, color=CREAM_HI)
cutin_sub_txt = Text("WEEK 1 · RIVAL ACTION", parent=cutin_root,
                     position=(0.532, 0.289, -0.02), origin=(0.5, 0), scale=0.68, color=BRASS_HI)
cutin_speaker_txt = Text("Tanner Vance", parent=cutin_root,
                         position=(-0.411, -0.075, -0.02), origin=(0, 0), scale=0.68, color=INK_DARK)
cutin_quip_txt = Text("", parent=cutin_root, position=(-0.240, 0.224, -0.02), scale=0.72, color=INK_DARK)
cutin_card_title_txt = Text("", parent=cutin_root, position=(-0.240, 0.094, -0.02), scale=0.76, color=INK_DARK)
cutin_card_body_txt = Text("", parent=cutin_root, position=(-0.240, 0.054, -0.02), scale=0.68, color=MUTED_INK)
cutin_cta_hint_txt = Text("", parent=cutin_root, position=(-0.526, -0.126, -0.02), scale=0.68, color=INK_DARK)
cutin_btns = []
CUTIN_GLOW_RIMS = []
CUTIN_ANIM = {"active": False, "start": 0.0, "dur": 0.20}

# 12. Dedicated End-of-Season Crosstown Herald Front Page (`P1 GEM-24` #3 — matches Quill's GEM-13 Crosstown Paper look)
finale_root = Entity(parent=camera.ui, enabled=False, z=-0.122)
Entity(parent=finale_root, model="quad", color=color.rgba32(10, 12, 16, 208), scale=(2.8, 1.6), position=(0, 0, 0.06))
finale_sheet_ent = Entity(parent=finale_root, model="quad", texture=make_finale_broadsheet_tex("Southside"),
                          scale=(1.28, 0.74), position=(0, 0.015, 0.02), color=color.white, unlit=True)
finale_ear_l_txt = Text('"TOLD MOSTLY THROUGH RECEIPTS"', parent=finale_root,
                        position=(-0.606, 0.348, -0.02), origin=(-0.5, 0), scale=0.62, color=MUTED_INK)
finale_ear_r_txt = Text("SEASON FINALE · CROSSTOWN", parent=finale_root,
                        position=(0.604, 0.348, -0.02), origin=(0.5, 0), scale=0.62, color=MUTED_INK)
finale_mast_txt  = Text("THE CROSSTOWN HERALD", parent=finale_root,
                        position=(0.0, 0.318, -0.02), origin=(0, 0), scale=1.24, color=INK_DARK)
finale_date_l_txt = Text("WEEK 24 · ACT FOUR", parent=finale_root,
                         position=(-0.606, 0.268, -0.02), scale=0.64, color=INK_DARK)
finale_dist_txt   = Text("SOUTHSIDE EDITION", parent=finale_root,
                         position=(0.0, 0.258, -0.02), origin=(0, 0), scale=0.68, color=CREAM_HI)
finale_date_r_txt = Text("SEED #1 · PRICE: ONE SMILE OR $2", parent=finale_root,
                         position=(0.604, 0.258, -0.02), origin=(0.5, 0), scale=0.64, color=INK_DARK)
finale_kicker_txt = Text("CROSSTOWN SPECIAL EDITION", parent=finale_root,
                         position=(-0.606, 0.228, -0.02), scale=0.68, color=color.rgb32(180, 75, 22))
finale_head_txt   = Text("", parent=finale_root, position=(-0.606, 0.200, -0.02), scale=0.92, color=INK_DARK)
finale_deck_txt   = Text("", parent=finale_root, position=(-0.606, 0.160, -0.02), scale=0.68, color=MUTED_INK)
finale_byline_txt = Text("BY THE HERALD DESK · REPORTING FROM CROSSTOWN", parent=finale_root,
                         position=(-0.594, 0.114, -0.02), scale=0.64, color=MUTED_INK)
finale_story_txt  = Text("", parent=finale_root, position=(-0.594, 0.088, -0.02), scale=0.66, color=INK_DARK)
finale_box1_hd    = Text("FINAL STANDINGS", parent=finale_root, position=(0.122, 0.114, -0.02), scale=0.68, color=INK_DARK)
finale_standings_txt = Text("", parent=finale_root, position=(0.122, 0.082, -0.02), scale=0.64, color=INK_DARK)
finale_box2_hd    = Text("ROZ TUTTLE'S SUNDAY TICKER", parent=finale_root, position=(0.122, -0.058, -0.02), scale=0.68, color=INK_DARK)
finale_roz_txt    = Text("", parent=finale_root, position=(0.122, -0.090, -0.02), scale=0.64, color=INK_DARK)
finale_ctse_txt   = Text("CTSE CLOSING TAPE:", parent=finale_root, position=(-0.594, -0.208, -0.02), scale=0.66, color=BRASS_HI)

finale_new_btn    = Button(text="", parent=finale_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                           scale=(0.34, 0.064), position=(-0.34, -0.292, -0.01), color=color.white, highlight_color=CREAM_HI)
finale_new_txt    = Text("Play Again", parent=finale_root,
                         position=(-0.34, -0.292, -0.02), origin=(0, 0), scale=0.68, color=INK_DARK)
finale_same_btn   = Button(text="", parent=finale_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                           scale=(0.34, 0.064), position=(0.02, -0.292, -0.01), color=color.white, highlight_color=CREAM_HI)
finale_same_txt   = Text("Same Town Again", parent=finale_root,
                         position=(0.02, -0.292, -0.02), origin=(0, 0), scale=0.68, color=INK_DARK)
finale_quit_btn   = Button(text="", parent=finale_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                           scale=(0.24, 0.062), position=(0.36, -0.292, -0.01), color=color.white, highlight_color=CREAM_HI)
finale_quit_txt   = Text("Quit to Desktop", parent=finale_root,
                         position=(0.36, -0.292, -0.02), origin=(0, 0), scale=0.68, color=INK_DARK)

# 13. Start-of-Game Dice Mode Setup Panel (0.6.1 Interactive Setup)
setup_modal_root = Entity(parent=camera.ui, enabled=False, z=-0.125)
Entity(parent=setup_modal_root, model="quad", color=color.rgba32(10, 14, 22, 200), scale=(2.8, 1.6), position=(0, 0, 0.06))
Entity(parent=setup_modal_root, model="quad", texture=UI_KIT_TEX.get("panel_large"),
       scale=(1.12, 0.62), position=(0, 0.01, 0.03), color=color.white, unlit=True)
Entity(parent=setup_modal_root, model="quad", scale=(1.04, 0.056), position=(0, 0.275, 0.015),
       color=color.rgb32(36, 26, 24), unlit=True)
setup_title_txt = Text("CROSSTOWN SETUP · DICE RULES", parent=setup_modal_root,
                       position=(-0.495, 0.286, -0.01), scale=0.80, color=CREAM_HI)
setup_sec1_hd = Text("TABLE SESSION", parent=setup_modal_root,
                     position=(-0.495, 0.222, -0.01), scale=0.68, color=MUTED_INK)
setup_info_txt = Text("", parent=setup_modal_root,
                      position=(-0.495, 0.192, -0.01), scale=0.70, color=INK_DARK)
setup_sec2_hd = Text("CHOOSE HOW DICE ROLL", parent=setup_modal_root,
                     position=(-0.495, 0.118, -0.01), scale=0.68, color=MUTED_INK)

setup_sys_btn = Button(text="", parent=setup_modal_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                       scale=(0.48, 0.165), position=(-0.255, -0.018, -0.01), color=color.white, highlight_color=CREAM_HI)
setup_sys_hd  = Text("The Game Rolls", parent=setup_modal_root,
                     position=(-0.255, 0.025, -0.02), origin=(0, 0), scale=0.74, color=INK_DARK)
setup_sys_sub = Text("Animated d6 commute & d20 interview\nrolls handled on screen automatically.",
                     parent=setup_modal_root, position=(-0.255, -0.036, -0.02), origin=(0, 0), scale=0.62, color=INK_DARK)

setup_own_btn = Button(text="", parent=setup_modal_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                       scale=(0.48, 0.165), position=(0.255, -0.018, -0.01), color=color.white, highlight_color=CREAM_HI)
setup_own_hd  = Text("I Roll My Own Dice", parent=setup_modal_root,
                     position=(0.255, 0.025, -0.02), origin=(0, 0), scale=0.74, color=INK_DARK)
setup_own_sub = Text("Enter rolls from your own physical dice\nwith 1-6 commute and 1-20 interview keys.",
                     parent=setup_modal_root, position=(0.255, -0.036, -0.02), origin=(0, 0), scale=0.62, color=INK_DARK)

setup_sec3_txt = Text("Tip: You can press Tab for your Stats or ? for Help at any time.",
                      parent=setup_modal_root, position=(0, -0.185, -0.01), origin=(0, 0), scale=0.66, color=MUTED_INK)

# 14. Animated Commute Die Display & Step-by-Step Board Square Highlight Rings
roll_banner_root = Entity(parent=camera.ui, enabled=False, z=-0.085)
roll_banner_bg   = Entity(parent=roll_banner_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                          scale=(0.64, 0.145), position=(0.0, 0.235, 0.02), color=color.white, unlit=True)
roll_die_ent     = Entity(parent=roll_banner_root, model="quad", texture=make_die_face_tex(6),
                          scale=(0.095, 0.095), position=(-0.240, 0.235, -0.01), color=color.white, unlit=True)
roll_title_txt   = Text("COMMUTE ROLL", parent=roll_banner_root, position=(-0.172, 0.272, -0.01), scale=0.70, color=MUTED_INK)
roll_main_txt    = Text("Rolling d6 across Crosstown...", parent=roll_banner_root, position=(-0.172, 0.238, -0.01), scale=0.76, color=INK_DARK)
roll_sub_txt     = Text("Square-by-square step along the ring.", parent=roll_banner_root, position=(-0.172, 0.200, -0.01), scale=0.64, color=INK_DARK)

WALK_HIGHLIGHT_RINGS = []
for _wri in range(10):
    _wr_ent = Entity(model="quad", texture=make_walk_ring_tex(), rotation_x=90, scale=(1.22, 1.22), position=(0, 0.2, 0),
                     color=color.rgba32(250, 204, 21, 230), enabled=False, unlit=True)
    WALK_HIGHLIGHT_RINGS.append(_wr_ent)
ANIM_WALK_STATE = {"active": False, "who": "You", "path": [], "step_i": 0, "kind": "move", "next_t": 0.0, "to_sq": 0, "caption": "", "blocking": False}
ROLL_ANIM_STATE = {"active": False, "target": 1, "until": 0.0, "flip_t": 0.0, "caption": "", "blocking": False}

# 15. Designed 3-Section Stat Sheet Modal (Player + Any Rival via Standee / Chip / Tab)
stat_sheet_root = Entity(parent=camera.ui, enabled=False, z=-0.118)
Entity(parent=stat_sheet_root, model="quad", color=color.rgba32(10, 14, 22, 196), scale=(2.8, 1.6), position=(0, 0, 0.06))
Entity(parent=stat_sheet_root, model="quad", texture=UI_KIT_TEX.get("panel_large"),
       scale=(1.32, 0.78), position=(0, 0.005, 0.03), color=color.white, unlit=True)
# 0.7.16 r2: the dark title bar lay on the frame's top edge and poked out of its notched corners (same as Week Closed).
Entity(parent=stat_sheet_root, model="quad", scale=(1.21, 0.048), position=(0, 0.337, 0.015),
       color=color.rgb32(36, 26, 24), unlit=True)
ss_title_txt = Text("STAT SHEET", parent=stat_sheet_root, position=(-0.590, 0.349, -0.01), scale=0.78, color=CREAM_HI)
ss_hand_txt  = Text("0 cards in hand", parent=stat_sheet_root, position=(0.590, 0.338, -0.01), origin=(0.5, 0), scale=0.66, color=BRASS_HI)

ss_seat_tabs = []
for _sti, (_stwho, _stlbl) in enumerate([("You", "You"), ("Tanner Vance", "Tanner"), ("Sloane Mercer", "Sloane"), ("Devon Cho", "Devon")]):
    _tx = -0.455 + _sti * 0.215
    _tbtn = Button(text="", parent=stat_sheet_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                   scale=(0.195, 0.042), position=(_tx, 0.292, -0.01), color=color.white, highlight_color=CREAM_HI)
    _ttxt = Text(_stlbl, parent=stat_sheet_root, position=(_tx, 0.292, -0.02), origin=(0, 0), scale=0.64, color=INK_DARK)
    ss_seat_tabs.append({"who": _stwho, "lbl": _stlbl, "btn": _tbtn, "txt": _ttxt})

ss_sub_txt = Text("", parent=stat_sheet_root, position=(-0.596, 0.256, -0.01), scale=0.68, color=INK_DARK)
# Section 1: METERS (Left half: 4 visual meter bars + promo target + weekly delta)
ss_sec1_hd = Text("METERS", parent=stat_sheet_root, position=(-0.596, 0.214, -0.01), scale=0.66, color=MUTED_INK)
Entity(parent=stat_sheet_root, model="quad", scale=(0.590, 0.255), position=(-0.310, 0.068, 0.018),
       color=color.rgba32(255, 253, 246, 238), unlit=True)
ss_meter_rows = {}
for _smi, (_smk, _sml, _, _, _smf, _) in enumerate(METER_SPECS):
    _sry = 0.168 - _smi * 0.054
    # r2: the labels sat on their bars once the type grew; they stand 8 thousandths higher
    _slbl = Text(f"{_sml}: 0", parent=stat_sheet_root, position=(-0.580, _sry + 0.023, -0.01), scale=0.64, color=INK_DARK)
    _sdelt = Text("", parent=stat_sheet_root, position=(-0.036, _sry + 0.014, -0.01), origin=(0.5, 0), scale=0.62, color=color.rgb32(15, 118, 110))
    _strk = Entity(parent=stat_sheet_root, model="quad", scale=(0.540, 0.015), position=(-0.310, _sry - 0.008, 0.006),
                   color=color.rgb32(34, 38, 48), unlit=True)
    _sbar = Entity(parent=stat_sheet_root, model="quad", scale=(0.002, 0.011), position=(-0.580, _sry - 0.008, 0.002),
                   origin=(-0.5, 0), color=_smf, unlit=True)
    _stick = Entity(parent=stat_sheet_root, model="quad", scale=(0.003, 0.019), position=(-0.580, _sry - 0.008, -0.002),
                    color=CREAM_HI, enabled=False, unlit=True)
    ss_meter_rows[_smk] = {"lbl": _slbl, "delta": _sdelt, "bar": _sbar, "tick": _stick, "fill": _smf, "label": _sml}
ss_promo_txt = Text("", parent=stat_sheet_root, position=(-0.580, -0.038, -0.01), scale=0.62, color=MUTED_INK)

# Section 2: GEAR & HOLDINGS (Right half)
ss_sec2_hd = Text("GEAR & HOLDINGS", parent=stat_sheet_root, position=(0.025, 0.214, -0.01), scale=0.66, color=MUTED_INK)
Entity(parent=stat_sheet_root, model="quad", scale=(0.595, 0.255), position=(0.315, 0.068, 0.018),
       color=color.rgba32(255, 253, 246, 238), unlit=True)
ss_gear_txt = Text("", parent=stat_sheet_root, position=(0.038, 0.178, -0.01), scale=0.63, color=INK_DARK)
ss_news_txt = Text("", parent=stat_sheet_root, position=(0.038, -0.015, -0.01), scale=0.62, color=MUTED_INK)

# Section 3: LAST 3 PLAYS (Bottom full width)
ss_sec3_hd = Text("LAST 3 PLAYS", parent=stat_sheet_root, position=(-0.596, -0.072, -0.01), scale=0.66, color=MUTED_INK)
Entity(parent=stat_sheet_root, model="quad", scale=(1.220, 0.165), position=(0.0, -0.172, 0.018),
       color=color.rgba32(255, 253, 246, 238), unlit=True)
ss_plays_txt = Text("", parent=stat_sheet_root, position=(-0.580, -0.102, -0.01), scale=0.64, color=INK_DARK)

ss_close_btn = Button(text="", parent=stat_sheet_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                      scale=(0.24, 0.056), position=(0.48, -0.310, -0.01), color=color.white, highlight_color=CREAM_HI)
ss_close_txt = Text("Close", parent=stat_sheet_root, position=(0.48, -0.310, -0.02),
                    origin=(0, 0), scale=0.66, color=INK_DARK)

# 16. Rival Turn Chronological Replay Overlay + Face-Up Played Card Inset (placed center-right clear of Ticker)
rival_replay_root = Entity(parent=camera.ui, enabled=False, z=-0.088)
rival_replay_bg   = Entity(parent=rival_replay_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                           scale=(0.76, 0.160), position=(0.35, 0.258, 0.02), color=color.white, unlit=True)
rival_replay_dot  = Entity(parent=rival_replay_root, model="quad", scale=(0.022, 0.022),
                           position=(0.010, 0.305, -0.01), color=BRASS_HI, unlit=True)
rival_replay_hd   = Text("TANNER'S TURN · WEEK 1", parent=rival_replay_root,
                         position=(0.034, 0.314, -0.01), scale=0.70, color=INK_DARK)
rival_replay_cap  = Text("", parent=rival_replay_root,
                         position=(0.010, 0.270, -0.01), scale=0.66, color=INK_DARK)
rival_replay_sub  = Text("", parent=rival_replay_root,
                         position=(0.010, 0.214, -0.01), scale=0.62, color=MUTED_INK)
rival_replay_spd_btn = Button(text="", parent=rival_replay_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                              scale=(0.145, 0.044), position=(0.465, 0.304, -0.01), color=color.white, highlight_color=CREAM_HI)
rival_replay_spd_txt = Text("Speed: 1x", parent=rival_replay_root, position=(0.465, 0.304, -0.02),
                            origin=(0, 0), scale=0.60, color=INK_DARK)
rival_replay_skip_btn = Button(text="", parent=rival_replay_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                               scale=(0.160, 0.044), position=(0.630, 0.304, -0.01), color=color.white, highlight_color=CREAM_HI)
rival_replay_skip_txt = Text("Skip", parent=rival_replay_root, position=(0.630, 0.304, -0.02),
                             origin=(0, 0), scale=0.60, color=INK_DARK)

rival_card_inset = Entity(parent=rival_replay_root, enabled=False, z=-0.02)
Entity(parent=rival_card_inset, model="quad", texture=UI_KIT_TEX.get("big_card_glow"),
       scale=(0.245, 0.335), position=(-0.155, 0.165, 0.02), color=color.white, unlit=True)
rival_inset_art  = Entity(parent=rival_card_inset, model="quad",
                          scale=(0.215, 0.300), position=(-0.155, 0.165, 0.0), color=color.white, unlit=True)
RIVAL_REPLAY_STATE = {
    "active": False, "blocking": False, "week": 1, "steps": [], "idx": 0, "next_t": 0.0,
    "walk_path": [], "walk_i": 0, "eow_payload": None, "st_lines": [], "b_audit": "", "who_key": "",
}

# 17. Designed 3-Section End-of-Week Summary Modal (`end_of_week` text)
eow_modal_root = Entity(parent=camera.ui, enabled=False, z=-0.116)
Entity(parent=eow_modal_root, model="quad", color=color.rgba32(10, 14, 22, 194), scale=(2.8, 1.6), position=(0, 0, 0.06))
Entity(parent=eow_modal_root, model="quad", texture=UI_KIT_TEX.get("panel_large"),
       scale=(1.14, 0.68), position=(0, 0.01, 0.03), color=color.white, unlit=True)
# 0.7.16 r2: the dark title bar sat on the frame's top edge and poked out of its notched corners; it is a little
# narrower and lower so it lies inside the frame.
Entity(parent=eow_modal_root, model="quad", scale=(1.045, 0.052), position=(0, 0.292, 0.015),
       color=color.rgb32(36, 26, 24), unlit=True)
eow_title_txt = Text("WEEK 1 CLOSED", parent=eow_modal_root, position=(-0.505, 0.304, -0.01), scale=0.80, color=CREAM_HI)
eow_sec1_hd   = Text("ROZ'S LINE", parent=eow_modal_root, position=(-0.505, 0.250, -0.01), scale=0.66, color=MUTED_INK)
eow_roz_txt   = Text("", parent=eow_modal_root, position=(-0.505, 0.220, -0.01), scale=0.68, color=INK_DARK)
eow_sec2_hd   = Text("THIS WEEK'S NUMBERS", parent=eow_modal_root, position=(-0.505, 0.118, -0.01), scale=0.66, color=MUTED_INK)
Entity(parent=eow_modal_root, model="quad", scale=(1.04, 0.245), position=(0, -0.025, 0.018),
       color=color.rgba32(255, 253, 246, 240), unlit=True)
eow_nums_txt  = Text("", parent=eow_modal_root, position=(-0.490, 0.080, -0.01), scale=0.70, color=INK_DARK)
eow_sec3_hd   = Text("NEXT", parent=eow_modal_root, position=(-0.505, -0.172, -0.01), scale=0.66, color=MUTED_INK)
eow_stat_btn  = Button(text="", parent=eow_modal_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                       scale=(0.28, 0.064), position=(-0.30, -0.248, -0.01), color=color.white, highlight_color=CREAM_HI)
eow_stat_txt  = Text("My Stats", parent=eow_modal_root, position=(-0.30, -0.248, -0.02), origin=(0, 0), scale=0.68, color=INK_DARK)
eow_cont_btn  = Button(text="", parent=eow_modal_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                       scale=(0.40, 0.066), position=(0.24, -0.248, -0.01), color=color.white, highlight_color=CREAM_HI)
eow_cont_txt  = Text("Start Week 2", parent=eow_modal_root, position=(0.24, -0.248, -0.02), origin=(0, 0), scale=0.70, color=INK_DARK)

# 18. Designed 3-Section Help Modal (`How Crosstown Works`)
help_modal_root = Entity(parent=camera.ui, enabled=False, z=-0.122)
Entity(parent=help_modal_root, model="quad", color=color.rgba32(10, 14, 22, 198), scale=(2.8, 1.6), position=(0, 0, 0.06))
Entity(parent=help_modal_root, model="quad", texture=UI_KIT_TEX.get("panel_large"),
       scale=(1.20, 0.74), position=(0, 0.005, 0.03), color=color.white, unlit=True)
Entity(parent=help_modal_root, model="quad", scale=(1.12, 0.060), position=(0, 0.326, 0.015),
       color=color.rgb32(36, 26, 24), unlit=True)
help_title_txt = Text("How Crosstown Works", parent=help_modal_root, position=(-0.535, 0.336, -0.01), scale=0.82, color=CREAM_HI)
help_sec_widgets = []
for _hi in range(3):
    _hy = 0.258 - _hi * 0.165
    Entity(parent=help_modal_root, model="quad", scale=(1.10, 0.145), position=(0, _hy - 0.052, 0.018),
           color=color.rgba32(255, 253, 246, 238), unlit=True)
    _hhd = Text("", parent=help_modal_root, position=(-0.525, _hy + 0.014, -0.01), scale=0.66, color=MUTED_INK)
    _hbd = Text("", parent=help_modal_root, position=(-0.525, _hy - 0.020, -0.01), scale=0.66, color=INK_DARK)
    help_sec_widgets.append((_hhd, _hbd))
help_close_btn = Button(text="", parent=help_modal_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                        scale=(0.34, 0.060), position=(0.0, -0.290, -0.01), color=color.white, highlight_color=CREAM_HI)
help_close_txt = Text("Back to Crosstown", parent=help_modal_root, position=(0.0, -0.290, -0.02),
                      origin=(0, 0), scale=0.68, color=INK_DARK)

card_buttons = []
tray_entries = []  # list of dicts for EVERY miniature card in the tray (playable + dimmed unplayable)
HIGHLIGHT_IDX = None
end_wk_btn = None
end_wk_txt = None

REQ_Q = queue.Queue()
ANS_Q = queue.Queue()
# 0.7.4: save and load. Every answer the engine takes is recorded; a save is the options plus those answers.
try:
    import grindline_save074 as SAVE074
    SAVE_REC = SAVE074.Recorder(REQ_Q, ANS_Q)
except Exception as _sv_exc:
    print(f"[grindline3d] save/load unavailable: {_sv_exc}")
    SAVE074 = None
    SAVE_REC = None
GAME_VERSION = "0.7.12"
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSION.txt"), encoding="utf-8") as _vf:
        GAME_VERSION = _vf.read().strip() or GAME_VERSION
except OSError:
    pass
WORKER_THREAD = None
SEASON_PLAYERS = []
SAY_BUFFER = []
RIVAL_WEEK_START = {}
RIVAL_SUMMARY_LINES = []

LATEST_STATE = {
    "week": 1, "players": [], "data": DATA, "prices": {}, "deeds_by_id": {},
    "hours": 40, "hours_spent": 0, "max_spendable": 48, "shift_pay": 145,
    "ticker_lines": [], "standings_lines": [], "badge_audit_line": "",
    "herald_lines": [], "herald_entries": [], "herald_eff": {}, "herald_counters_owned": [],
    "waiting_pick": False, "waiting_modal": False, "waiting_herald": False, "herald_blocking": False,
    "waiting_cutin": False, "cutin_blocking": False, "cutin_tokens": [], "cutin_meta": {},
    "shot_herald_tip": False, "modal_tokens": [], "modal_meta": {},
    "candidates": [], "done": False, "result": None,
    "week_open_meters": None, "week_open_num": 0, "pending_play_snap": None,
    "last_bot_incoming": None, "last_bot_barnaby": None, "last_counter_slam": None,
    "barnaby_outcome_toast": None, "week_rival_aims": {}, "rival_summary": [],
    "dice_mode": DICE_CHOICE or ("system" if BOT_WEEKS is not None else "system"),
    "waiting_setup": False, "waiting_eow": False, "eow_blocking": False,
    "rival_hold_pos": {}, "rivals_held": False,
    "waiting_city_event": False, "city_event_blocking": False,
    "heart_text_input": "", "heart_text_active": False, "stat_seat": "You",
}

_orig_rival_init = gp.RivalState.__init__
def _tracked_rival_init(self, cfg, d_obj):
    _orig_rival_init(self, cfg, d_obj)
    SEASON_PLAYERS.append(self)
gp.RivalState.__init__ = _tracked_rival_init


def relayout_hud():
    global UI_LEFT, UI_RIGHT, UI_ASPECT, BAR_LEFT, BAR_W, TICKER_W, TRAY_W
    global MUTE_BTN_X, VOL_BTN_X, SPEED_BTN_X, RIVALS_BTN_X, STATS_BTN_X, HELP_BTN_X, HOME_BTN_X, VIEW_BTN_X, RIVALS_CARD_X
    l, r, asp = ui_bounds()
    if abs(l - UI_LEFT) < 0.002:
        return
    UI_LEFT, UI_RIGHT, UI_ASPECT = l, r, asp
    top_bar.scale_x = UI_ASPECT - 0.02
    hud_title.x = UI_LEFT + 0.024
    for _mkey, _mw in meter_widgets.items():
        _mx_c, _mw_sz, _tl, _tw = _meter_slot_geom(_mw["idx"])
        _mw["rim"].scale_x = _mw_sz + 0.005
        _mw["btn"].scale_x = _mw_sz
        _mw["btn"].x = _mw["rim"].x = _mx_c
        _mw["icon"].x = _mx_c - _mw_sz * 0.5 + 0.020
        _mw["txt"].x = _tl
        _mw["arrow"].x = _mx_c + _mw_sz * 0.5 - 0.058
        _mw["delta_txt"].x = _mx_c + _mw_sz * 0.5 - 0.046
        _mw["track"].scale_x = _tw
        _mw["track"].x = _tl + _tw * 0.5
        _mw["bar"].x = _tl
        _mw["_tl"] = _tl
        _mw["_tw"] = _tw

    _hx_c, _hmw, BAR_LEFT, BAR_W = _meter_slot_geom(4)
    hrs_rim_pill.scale_x = _hmw + 0.005
    hrs_pill_bg.scale_x = _hmw
    hrs_rim_pill.x = hrs_pill_bg.x = _hx_c
    hrs_icon.x = _hx_c - _hmw * 0.5 + 0.020
    hrs_rim.scale_x = BAR_W + 0.004
    hrs_bg.scale_x = BAR_W
    hrs_rim.x = hrs_bg.x = BAR_LEFT + BAR_W * 0.5
    hrs_std.x = BAR_LEFT
    hrs_ot.x = BAR_LEFT + BAR_W * 0.833
    hrs_divider.x = BAR_LEFT + BAR_W * 0.833
    hrs_txt.x = BAR_LEFT

    MUTE_BTN_X = UI_RIGHT - 0.967
    mute_btn_rim.x = mute_btn.x = MUTE_BTN_X
    mute_icon.x = MUTE_BTN_X - MUTE_BTN_W * 0.5 + 0.016
    mute_txt.x = MUTE_BTN_X + 0.012
    VOL_BTN_X = UI_RIGHT - 0.841
    vol_btn_rim.x = vol_btn.x = VOL_BTN_X
    sync_audio_controls()
    _fit_hud_title()

    herald_top_x = UI_RIGHT - 0.689
    herald_top_rim.x = herald_top_btn.x = herald_top_x
    herald_top_icon.x = herald_top_x - herald_top_w * 0.5 + 0.018
    herald_top_txt.x = herald_top_x - herald_top_w * 0.5 + 0.034
    SPEED_BTN_X = UI_RIGHT - 0.548
    speed_btn_rim.x = speed_btn.x = speed_txt.x = SPEED_BTN_X
    RIVALS_BTN_X = UI_RIGHT - 0.430
    rivals_btn_rim.x = rivals_btn.x = rivals_txt.x = RIVALS_BTN_X
    STATS_BTN_X = UI_RIGHT - 0.323
    stats_btn_rim.x = stats_btn.x = stats_txt.x = STATS_BTN_X
    HELP_BTN_X = UI_RIGHT - 0.226
    help_btn_rim.x = help_btn.x = help_txt.x = HELP_BTN_X
    HOME_BTN_X = UI_RIGHT - 0.146
    home_btn_rim.x = home_btn.x = home_btn_txt.x = HOME_BTN_X
    VIEW_BTN_X = UI_RIGHT - 0.056
    view_btn_rim.x = view_btn.x = view_btn_txt.x = VIEW_BTN_X

    RIVALS_CARD_X = UI_RIGHT - RIVALS_CARD_W * 0.5 - 0.012
    rivals_summary_bg.x = rivals_summary_hd.x = RIVALS_CARD_X
    rivals_summary_title.x = RIVALS_CARD_X - RIVALS_CARD_W * 0.5 + 0.024
    for _ri_idx in range(len(rivals_row_dots)):
        _rx = RIVALS_CARD_X - RIVALS_CARD_W * 0.5 + 0.032
        rivals_row_btns[_ri_idx].x = RIVALS_CARD_X
        rivals_row_dots[_ri_idx].x = _rx
        rivals_row_txts[_ri_idx].x = _rx + 0.018

    TICKER_W = min(0.46, UI_ASPECT * 0.29)
    ticker_bg.scale_x = TICKER_W
    ticker_bg.x = UI_LEFT + TICKER_W * 0.5
    ticker_hd.scale_x = TICKER_W - 0.044
    ticker_hd.x = UI_LEFT + TICKER_W * 0.5
    ticker_hd_txt.x = UI_LEFT + 0.036
    ctse_txt.x = UI_LEFT + 0.036
    ticker_body.x = UI_LEFT + 0.036
    fit_ticker_panel()
    mm_root.x = UI_RIGHT - MM_W * 0.5
    mm_title.x = UI_RIGHT - MM_W + 0.014
    mm_title_bg.x = mm_title.x + 0.058
    TRAY_W = (UI_RIGHT - UI_LEFT) - RIGHT_WING_W - 0.012
    dock_bg.scale_x = TRAY_W
    dock_bg.x = UI_LEFT + TRAY_W * 0.5
    dock_hint_bg.x = UI_LEFT + 0.525
    dock_hint.x = UI_LEFT + 0.022
    _sync_pile_badges_pos(bool(LATEST_STATE.get("waiting_pick")) or dock_bg.scale_y > 0.1)     # 0.7.18: they lay on the eighth card between two plays


def update_minimap():
    for who, st in standees.items():
        if who in mm_dots:
            u = st.curr_u
            mm_dots[who].x = -0.096 * math.sin(u)
            mm_dots[who].y = -0.036 * math.sin(2.0 * u) - 0.012
    if gp.DECK:
        vu = SPACE_BY_IDX[gp.DECK.vance % BOARD_N]["u_rad"]
        mm_purveyor.x = -0.096 * math.sin(vu)
        mm_purveyor.y = -0.036 * math.sin(2.0 * vu) - 0.012


def format_standings(week, players, data, prices, deeds_by_id):
    lines = [f"WEEK {week} STANDINGS | {'Seat':<11}{'T':>2}{'Bnk':>4}{'Clt':>4}{'Crd':>4}{'Joy':>4}{'Cash':>8}"]
    for p in players:
        m = p.meters(data, prices, deeds_by_id)
        nm = ("You" if getattr(p, "human", False) else p.name.split()[0])[:11]
        lines.append(f"{nm:<11}{p.tier:>2}{m['bankroll']:>4}{m['clout']:>4}{m['credentials']:>4}{m['joy']:>4}{p.cash:>8,.0f}")
    return lines


def format_badge_audit(week, players):
    parts = []
    for p in players:
        nm = "You" if getattr(p, "human", False) else p.name.split()[0]
        hc = [c.get("id") for c in p.hand if c.get("type") == "clutter"]
        b_expect = "audit" if p.audit_locked else ("burnout" if "burnout" in hc else ("hangry" if "hangry" in hc else "none"))
        parts.append(f"{nm}(pos={p.pos:02d},hand_clutter={hc},audit={p.audit_locked}->badge={b_expect})")
    return f"WEEK {week} BADGE CHECK | " + " ; ".join(parts)


import grindline_rules0717 as _R17M
# 0.7.17: which rules this season is played with. A season saved in 0.7.16 is continued with the 0.7.16 rules.
NEW_SEASON_RULES = ("0.7.16" if "--rules-0716" in ARG else _R17M.FIRST_0717 if "--rules-0717" in ARG else _R17M.R0718 if "--rules-0718" in ARG else _R17M.EDITION)
RULES_EDITION = NEW_SEASON_RULES          # a season saved in the first 0.7.17 keeps that one's numbers


def _save_options():
    return {"seed": int(SEED), "path": PATH_CHOICE, "difficulty": DIFF_CHOICE, "dice": DICE_CHOICE,
            "players": int(globals().get("PLAYERS_COUNT", 0) or 0), "multiplayer": bool(globals().get("MULTIPLAYER_LAUNCH")),
            "mode": MODE_CHOICE, "expansions": list(EXPANSIONS_CHOICE or []), "skip_setup": bool(SKIP_SETUP), "no_news": bool(NO_NEWS), "no_squares": bool(NO_SQUARES),
            "legacy_053": bool(LEGACY_053), "legacy_061": bool(LEGACY_061), "rules": RULES_EDITION}


def _begin_continue(doc):
    """Title screen Continue: restore the saved options, then replay the saved answers from the first screen."""
    global SEED, PATH_CHOICE, DIFF_CHOICE, DICE_CHOICE, PLAYERS_COUNT, MULTIPLAYER_LAUNCH, MODE_CHOICE, EXPANSIONS_CHOICE
    global NO_NEWS, NO_SQUARES, LEGACY_053, LEGACY_061
    global RULES_EDITION
    if not _R17M.can_continue(doc, GAME_VERSION):
        LATEST_STATE["save_notice"] = (f"That save was made with GRINDLINE {doc.get('game_version', '?')} and can't be "
                                       f"continued in {GAME_VERSION}. Starting a new game.")
        return False
    o = doc.get("options") or {}
    RULES_EDITION = _R17M.edition_of_save(doc)
    # r2: a season saved before r2 keeps its old event price rule, so its replay lands on the saved numbers
    gp.PLAY["boost_per_seat"] = bool(o.get("boost_per_seat", True))
    SEED = int(o.get("seed", SEED))
    PATH_CHOICE = o.get("path") or PATH_CHOICE
    DIFF_CHOICE = o.get("difficulty") or DIFF_CHOICE
    DICE_CHOICE = o.get("dice")
    PLAYERS_COUNT = int(o.get("players", 0) or 0)
    MULTIPLAYER_LAUNCH = bool(o.get("multiplayer"))
    MODE_CHOICE = o.get("mode")
    # The new-game screens are replayed too (their ticks toggle the list), so start them from scratch like a new game;
    # games started without the screens (--no-setup / --expansions) keep the list saved with them.
    EXPANSIONS_CHOICE = list(o.get("expansions") or []) if o.get("skip_setup") else None
    NO_NEWS = bool(o.get("no_news")); NO_SQUARES = bool(o.get("no_squares"))
    LEGACY_053 = bool(o.get("legacy_053")); LEGACY_061 = bool(o.get("legacy_061"))
    SAVE_REC.start_replay(doc.get("answers") or [])
    LATEST_STATE["restore_fp"] = doc.get("fingerprint")
    LATEST_STATE["restore_holiday"] = o.get("holiday_event")
    LATEST_STATE["restore_label"] = doc.get("label") or ""
    LATEST_STATE["restoring"] = True
    return True


def _season_fp():
    pl = list(SEASON_PLAYERS) or list(LATEST_STATE.get("players") or [])
    return {"week": int(LATEST_STATE.get("week") or 0),
            "players": [[q.name, round(float(q.cash), 2), int(q.tier), int(q.pos) % BOARD_N] for q in pl]}


def _save_label():
    me_p = gp.PLAY.get("me") if hasattr(gp, "PLAY") else None
    wk = int(LATEST_STATE.get("week") or 1)
    mode = LATEST_STATE.get("mode")
    try:
        import grindline_modes as _gm_s
        wl = _gm_s.label_week(mode, wk) if mode else f"Wk {wk}/24"
        ml = (mode or {}).get("label", "Classic")
    except Exception:
        wl, ml = f"Week {wk}", ""
    nm = LATEST_STATE.get("player_display_name") or "You"
    cash = f" · ${int(me_p.cash):,}" if me_p is not None else ""
    _t81 = gp.PLAY.get("table") if hasattr(gp, "PLAY") else None
    if _t81 is not None:                                   # everybody's names, and nobody's money
        ns = [q.name.split()[0] for q in _t81.seats]
        nm, cash = ", ".join(ns[:-1]) + " and " + ns[-1], ""
    return f"{nm} · {ml} · {wl}{cash}"


def save_game(slot="slot1", quiet=False):
    """Write the season so far. Returns (ok, message)."""
    if SAVE074 is None or SAVE_REC is None:
        return False, "Saving isn't available in this build."
    if SAVE_REC.replaying or BOT_WEEKS is not None:
        return False, "Not now: the season is still loading."
    if not SAVE_REC.answers or not (gp.PLAY.get("me") is not None):
        return False, "Nothing to save yet: start the season first."
    try:
        SAVE_REC.options["boost_per_seat"] = bool(gp.PLAY.get("boost_per_seat"))
        SAVE074.write(SAVE074.slot_path(slot), SAVE_REC, _save_label(), LATEST_STATE.get("week"),
                      SAVE_REC.fp_last or _season_fp(), GAME_VERSION)
        LATEST_STATE["last_save"] = (slot, time.time())
        return True, ("Autosaved" if slot == "autosave" else "Saved") + f": {_save_label()}"
    except Exception as exc:
        return False, f"Couldn't save: {exc}"


def _on_live_put(kind):
    if LATEST_STATE.get("restore_check_pending"):
        LATEST_STATE["restore_check_pending"] = False
        ok = SAVE074.same_fp(LATEST_STATE.get("restore_fp"), _season_fp())
        LATEST_STATE["restore_result"] = "ok" if ok else "mismatch"
    if kind in ("sunday_replay_and_eow", "sunday") and BOT_WEEKS is None and not SKIP_SETUP:
        ok, msg = save_game("autosave", quiet=True)
        LATEST_STATE["autosave_msg"] = msg if ok else None


def _on_replay_done():
    if gp.PLAY.get("table") is not None and globals().get("_UI081") is not None:
        _UI081.coming_back()                     # opened in the middle of somebody's turn: their page comes first
    LATEST_STATE["restoring"] = False
    LATEST_STATE["restore_check_pending"] = True
    LATEST_STATE["restore_done"] = True


if SAVE_REC is not None:
    SAVE_REC.fp_fn = _season_fp
    SAVE_REC.on_live_put = _on_live_put
    SAVE_REC.on_replay_done = _on_replay_done


SAME_PEOPLE_081 = {}


def _people_081(ask_menu, data, n, first_flow, wf, deck_json, mode):
    """0.8.1: two to four people at one computer. Everybody makes a character; the first one also says how hard it is. Back on a first page goes back a person.
    Returns {"rivals": bool, "people": [{"name", "path", "person", "character", "token", "got", "flow"}]}."""
    import grindline_table081 as _t81
    import grindline_welcome080 as _w8
    fam = "family_table" in (EXPANSIONS_CHOICE or [])
    rivals = True
    if n < 4:
        k = 4 - n
        rivals = str(ask_menu({"id": "table_rivals", "title": "Who takes the empty chairs?", "input_mode": "buttons",
                               "subtitle": f"{n} of you are playing. " + ("A rival can take the last chair." if k == 1 else f"Rivals can take the other {k} chairs."),
                               "options": [{"key": "y", "label": "Rivals play too", "button_label": "Rivals play too: " + ("Tanner" if k == 1 else "Tanner and Sloane"),
                                            "cost": "", "effect": "", "disabled": False, "disabled_reason": None},
                                           {"key": "n", "label": "Only the people here", "button_label": "Only the people here", "cost": "", "effect": "", "disabled": False,
                                            "disabled_reason": None}, {"key": "back", "label": "Back", "button_label": "Back", "cost": "", "effect": "", "disabled": False,
                                                                       "disabled_reason": None}]}) or "y")
        if rivals == "back":
            return None
        rivals = rivals != "n"
    flows, pages, out = [first_flow], [], []
    again = SAME_PEOPLE_081.pop("go", None) and list(SAME_PEOPLE_081.get("p") or [])     # "Same People Again" on the last page
    again = again if again and len(again) == n else None
    i = 0
    while i < n:
        if i == len(flows):
            f = wf.WelcomeFlow(data, deck_json, seed=_t81.seed_for(SEED, i), default_path=PATH_CHOICE, default_diff=first_flow.difficulty)
            f.mode_id, f.expansions = first_flow.mode_id, list(first_flow.expansions or [])
            flows.append(f)
        if i:
            ask_menu({"id": "pass_new", "title": "Pass the mouse", "people": {"i": i, "of": n, "rivals": rivals and n < 4, "names": [q["name"].split()[0] for q in out]}, "options": []})
        taken = {q["character"] for q in out}
        if i == len(pages):
            pages.append(_w8.Welcome(flows[i], data, _t81.seed_for(SEED, i), people=n, family=fam, dice="game", difficulty=DIFF_CHOICE if i == 0 else first_flow.difficulty,
                                     table=mode.get("short") or mode.get("label") or "", skills_on="--no-skills" not in ARG, nth=i, taken=taken))
            if again:
                pages[i].recall(again[i])
        pages[i].taken = taken
        if pages[i].p["character"] in taken:
            pages[i].p["character"] = next(c["id"] for c in flows[i].wiz.characters() if c["id"] not in taken)
        ans = str(ask_menu({"id": "welcome080", "title": "Welcome to Crosstown", "page": pages[i], "options": []}) or "")
        if not ans:
            if not i:
                return _people_081(ask_menu, data, n, first_flow, wf, deck_json, mode) if n < 4 else None
            i -= 1
            out.pop()
            continue
        got = _w8.Welcome.take(flows[i], ans)
        st = flows[i].wiz.state
        if i == 0:
            first_flow.difficulty = st["difficulty"] = "story" if fam else first_flow.difficulty
        out.append({"name": st.get("player_name") or f"Player {i + 1}", "path": st["path"], "person": {k: got[k] for k in ("skills_on", "skills", "feats", "dream")},
                    "character": st.get("character_id"), "token": st.get("token_id"), "got": got, "flow": flows[i]})
        i += 1
    SAME_PEOPLE_081.update(n=n, p=[dict(q.p) for q in pages[:n]])
    return {"rivals": rivals, "people": out}


class _ContinueGame(Exception):
    """Raised by the title screen's Continue so the worker restarts cleanly with the saved options."""


def engine_worker():
    global PATH_CHOICE, DIFF_CHOICE
    SEASON_PLAYERS.clear()
    if SAVE_REC is not None:
        if not SAVE_REC.replaying:
            SAVE_REC.reset()
            gp.PLAY["boost_per_seat"] = False
            globals()["RULES_EDITION"] = NEW_SEASON_RULES     # a new season after an old save
        SAVE_REC.options = _save_options()
    data = gp.load_data(DATA_PATH)
    layers = gp.parse_layers("all")
    is_bot = BOT_WEEKS is not None
    dice_choice = DICE_CHOICE or "system"
    human_count = int(globals().get("PLAYERS_COUNT", 0) or 0)
    CC_FLOW = TABLE81 = None
    LATEST_STATE["cc_flow"] = None
    gp.PLAY["person"] = {"skills_on": "--no-skills" not in ARG}
    _new80 = _R17M.at_least(RULES_EDITION, "0.8.0") and not (LEGACY_053 or LEGACY_061)     # 0.8.0: nine pages in place of the old questions
    if (not is_bot) and (not SKIP_SETUP):
        import grindline_hotseat as _hs
        # 0.7.2 (GEM-145/156): Title screen -> friendly welcome + difficulty -> players -> dice -> character creation.
        try:
            import grindline_welcome072 as _wf

            def _ask_menu(menu):
                REQ_Q.put(("menu_modal", dict(menu), [], ""))
                return ANS_Q.get()
            try:
                with open(os.path.join(os.path.dirname(os.path.abspath(gp.__file__)), "grindline_deck.json"), encoding="utf-8") as _dkf:
                    _deck_json = json.load(_dkf)
            except OSError:
                _deck_json = {}
            CC_FLOW = _wf.WelcomeFlow(data, _deck_json, seed=SEED, default_path=PATH_CHOICE, default_diff=DIFF_CHOICE)
            _save_info = None
            if SAVE074 is not None and SAVE_REC is not None and not SAVE_REC.replaying:
                _sp, _sdoc = SAVE074.newest()
                if _sdoc:
                    _save_info = {"path": _sp, "doc": _sdoc, "label": _sdoc.get("label") or f"Week {_sdoc.get('week', '?')}",
                                  "ok": _R17M.can_continue(_sdoc, GAME_VERSION), "from": _R17M.edition_of_save(_sdoc)}
            _title_ans = "new" if SAME_PEOPLE_081.get("go") else CC_FLOW.run_title(_ask_menu, save_info=_save_info)
            if _title_ans == "quit":
                REQ_Q.put(("quit_game",))
                return
            if _title_ans == "new" and _save_info and not _save_info["ok"]:
                SAVE074.keep_old(_save_info["from"])          # a new season writes to the same file: the old one gets a name of its own first
            if _title_ans == "continue" and _save_info:
                if _begin_continue(_save_info["doc"]):
                    raise _ContinueGame()
            # 0.7.4: new-game setup, Talisman style: season length, then tick the expansions
            try:
                import grindline_modes as _gmodes
                import grindline_expansions as _gx
                def _season_pages(_step):                # 0.8.1: a function, because Back on the players page comes here again
                    while True:
                        if _step == "season":
                            _mans = str(_ask_menu(_gmodes.menu(MODE_CHOICE)) or "").strip()
                            if _mans and _gmodes.get(_mans):
                                globals()["MODE_CHOICE"] = _mans
                                CC_FLOW.mode_id = _mans
                                _step = "expansions" if _gx.available() else "done"
                                continue
                            _t2 = CC_FLOW.run_title(_ask_menu, save_info=_save_info)
                            if _t2 == "quit":
                                REQ_Q.put(("quit_game",))
                                return "quit"
                            if _t2 == "continue" and _save_info and _begin_continue(_save_info["doc"]):
                                raise _ContinueGame()
                            continue
                        if _step == "expansions":
                            _m = _gmodes.get(MODE_CHOICE) or {}
                            _xs = _gx.choose(_ask_menu, EXPANSIONS_CHOICE,
                                             f"{_m.get('label', '')} ({_m.get('short', '')})".strip())
                            if _xs is None:
                                _step = "season"
                                continue
                            globals()["EXPANSIONS_CHOICE"] = _xs
                            CC_FLOW.expansions = list(_xs)
                        break
                    return "ok"
                if _season_pages("season") == "quit":
                    return
            except _ContinueGame:
                raise
            except Exception as _md_exc:
                print(f"[grindline3d] new-game setup menu: {_md_exc}")
            if _new80:
                pass                                    # 0.8.0: how hard is the first of the nine pages
            elif "family_table" in (EXPANSIONS_CHOICE or []):
                # 0.7.6 Family Table plays at Story pace (Clock GEM-185): no difficulty question
                CC_FLOW.difficulty = "story"
                CC_FLOW.wiz.state["difficulty"] = "story"
                DIFF_CHOICE = "story"
            else:
                DIFF_CHOICE = CC_FLOW.run_difficulty(_ask_menu)
        except _ContinueGame:
            return engine_worker()          # Continue: restart the worker with the saved options, outside this try
        except Exception as _cc_exc:
            print(f"[grindline3d] Welcome flow unavailable, using classic setup: {_cc_exc}")
            CC_FLOW = None
        if human_count <= 0 and SAME_PEOPLE_081.get("go"):
            human_count = int(SAME_PEOPLE_081.get("n") or 1)

        def _ask_players():
            """How many people. 0 is Back: the expansions page again."""
            REQ_Q.put(("setup_players", {
                "title": _hs.WELCOME_PLAYERS_PROMPT,
                "default_multiplayer": bool(globals().get("MULTIPLAYER_LAUNCH", False)),
                "difficulty": DIFF_CHOICE,
                "seed": SEED,
                "back": _new80 and CC_FLOW is not None,
            }))
            ans_p = str(ANS_Q.get() or "1").strip()
            return 0 if ans_p == "back" else int(ans_p) if ans_p in ("1", "2", "3", "4") else (2 if globals().get("MULTIPLAYER_LAUNCH", False) else 1)
        try:
            while human_count <= 0:
                human_count = _ask_players()
                if human_count <= 0 and _season_pages("expansions") == "quit":
                    return
        except _ContinueGame:
            return engine_worker()
        if not _new80:
            human_count = 1
        LATEST_STATE["human_count"] = human_count
        TABLE81 = None
        _page8 = _ans8 = None
        if _new80 and CC_FLOW is not None:         # 0.8.1: everybody makes their own character. Back on the first page goes back to how many you are
            import grindline_welcome080 as _w8
            try:
                while True:
                    _m8 = _gmodes.get(MODE_CHOICE) or {}
                    if human_count >= 2:
                        TABLE81 = _people_081(_ask_menu, data, human_count, CC_FLOW, _wf, _deck_json, _m8)
                        if TABLE81 is not None:
                            break
                    elif human_count == 1:
                        if _page8 is None:
                            _page8 = _w8.Welcome(CC_FLOW, data, SEED, people=1, family="family_table" in (EXPANSIONS_CHOICE or []), dice="own" if DICE_CHOICE == "own" else "game",
                                                 difficulty=DIFF_CHOICE, table=_m8.get("short") or _m8.get("label") or "", skills_on="--no-skills" not in ARG)
                        else:
                            _page8.table = _m8.get("short") or _m8.get("label") or ""
                            _page8.set_family("family_table" in (EXPANSIONS_CHOICE or []))
                        _ans8 = str(_ask_menu({"id": "welcome080", "title": "Welcome to Crosstown", "page": _page8, "options": []}) or "")
                        if _ans8:
                            break
                    human_count = _ask_players()
                    if human_count <= 0 and _season_pages("expansions") == "quit":
                        return
            except _ContinueGame:
                return engine_worker()
            LATEST_STATE["human_count"] = human_count
        if TABLE81 is not None:
            _got8 = TABLE81["people"][0]["got"]
            DIFF_CHOICE = CC_FLOW.difficulty
            dice_choice = "system"
            gp.PLAY["person"] = TABLE81["people"][0]["person"]
            PATH_CHOICE = CC_FLOW.wiz.state.get("path", PATH_CHOICE)
            LATEST_STATE["cc_flow"] = CC_FLOW
        elif _new80 and CC_FLOW is not None:
            _got8 = _w8.Welcome.take(CC_FLOW, _ans8)
            DIFF_CHOICE = "story" if "family_table" in (EXPANSIONS_CHOICE or []) else CC_FLOW.difficulty
            CC_FLOW.difficulty = CC_FLOW.wiz.state["difficulty"] = DIFF_CHOICE
            dice_choice = "system" if human_count >= 2 else _got8["dice"]
            gp.PLAY["person"] = {k: _got8[k] for k in ("skills_on", "skills", "feats", "dream")}
            PATH_CHOICE = CC_FLOW.wiz.state.get("path", PATH_CHOICE)
            LATEST_STATE["player_display_name"] = CC_FLOW.wiz.state.get("player_name") or "You"
            LATEST_STATE["cc_token"] = CC_FLOW.wiz.state.get("token_id")
            LATEST_STATE["cc_character"] = CC_FLOW.wiz.state.get("character_id")
            LATEST_STATE["cc_flow"] = CC_FLOW
        else:
            REQ_Q.put(("setup_dice", {
                "path": PATH_CHOICE,
                # 0.7.5: character creation picks the path after this screen, so name no path here yet
                "path_name": ("" if CC_FLOW is not None else
                              (data.get("paths", {}).get(PATH_CHOICE, {}) or {}).get("name", PATH_CHOICE.title())),
                "path_pending": CC_FLOW is not None,
                "difficulty": DIFF_CHOICE,
                "seed": SEED,
                "human_count": human_count,
                "dice_options": _hs.build_dice_options(human_count),
                "dice_lock_reason": _hs.DICE_LOCK_REASON if human_count >= 2 else None,
            }))
            ans_dice = str(ANS_Q.get() or "system").strip().lower()
            dice_choice = "system" if human_count >= 2 else ("own" if ans_dice == "own" else "system")
            if CC_FLOW is not None:
                try:
                    CC_FLOW.run_character(_ask_menu)
                    PATH_CHOICE = CC_FLOW.wiz.state.get("path", PATH_CHOICE)
                    LATEST_STATE["player_display_name"] = CC_FLOW.wiz.state.get("player_name") or "You"
                    LATEST_STATE["cc_token"] = CC_FLOW.wiz.state.get("token_id")
                    LATEST_STATE["cc_character"] = CC_FLOW.wiz.state.get("character_id")   # 0.7.10 standee pick
                    LATEST_STATE["cc_flow"] = CC_FLOW
                except Exception as _cc_exc2:
                    print(f"[grindline3d] Character creation skipped: {_cc_exc2}")
                    CC_FLOW = None
    LATEST_STATE["dice_mode"] = dice_choice

    gp.PLAY.update({
        "on": True,
        "auto": is_bot,
        "path": PATH_CHOICE,
        "dice": dice_choice,
        "split_commute": (not is_bot),
        "start_bonus": {"story": 400, "thick": 0, "master": -100}.get(DIFF_CHOICE, 0),   # 0.7.13 (Clock v2)
        "me": None, "log": [], "events": [], "snap": {}, "win": None, "table": None,
    })
    gp.PLAY["gear_names"] = {g["id"]: g["name"] for g in data["gear"]}
    gp.BRINK_ON = not (LEGACY_053 or LEGACY_061)     # as grindline_play.main() does

    here_live = os.path.dirname(os.path.abspath(gp.__file__))
    # 0.7.5 (Clock GEM-191): #5 and #7 resolve first, then the shortcut is a choice; legacy rules keep the old order
    gp.SHORTCUT_RULE = None if (LEGACY_053 or LEGACY_061) else _GB.shortcut_rule(here_live)
    gp.SC_RNG = random.Random(SEED * 733 + 5)
    # 0.7.5: squares that ticked expansions add to the road (board_add in their data file); none in Night Market
    _XDOCS075 = []
    try:
        if EXPANSIONS_CHOICE and not (LEGACY_053 or LEGACY_061):
            _XDOCS075 = _GB.use_expansions(here_live, list(EXPANSIONS_CHOICE))
            if _XDOCS075:
                _spaces_for_expansions_075(_XDOCS075)
        elif not (LEGACY_053 or LEGACY_061):
            _GB.use_expansions(here_live, [])
        else:
            _GB.set_board(_GB.Board())      # legacy rules keep the classic 28-square road
    except Exception as _xb_exc:
        print(f"[grindline3d] expansion squares not added: {_xb_exc}")
        _XDOCS075 = []
    try:
        with open(os.path.join(here_live, "grindline_voice.json"), encoding="utf-8") as f:
            gp.VOICE = json.load(f)
    except OSError:
        gp.VOICE = {}
    gp.VRNG = random.Random(SEED * 31 + 7)

    def gui_on_event(seat_name, ev_dict):
        if is_bot or not isinstance(ev_dict, dict):
            return
        me_p = gp.PLAY.get("me")
        me_nm = getattr(me_p, "name", "You") if me_p is not None else "You"
        is_me = (seat_name == "You") or (seat_name == me_nm)
        ev_type = ev_dict.get("type", "")
        if not is_me:
            if LATEST_STATE.get("human_turn_active") and LATEST_STATE.get("rivals_held"):
                if ev_type in ("move", "shortcut") and ev_dict.get("to_sq") is not None:
                    pass  # 0.7.15_r2: keep start-of-week hold_pos until forward rival replay
            return
        LATEST_STATE["human_turn_active"] = True
        if ev_type == "roll":
            REQ_Q.put(("commute_rolled", dict(ev_dict)))
            ANS_Q.get()
        elif ev_type in ("move", "shortcut"):
            if ev_dict.get("kind") == "detour" and ev_dict.get("event_id"):
                # hand play, week 16: Mom Needs Help Moving, the Off-Site Retreat and Wrong Train took hours and moved the
                # piece, but are recorded as a move, so the window written for them never opened
                REQ_Q.put(("city_event", dict(ev_dict, unsaved16=True), int(LATEST_STATE.get("week", 1) or 1)))
                ANS_Q.get()
            REQ_Q.put(("walk_seq", "You", dict(ev_dict)))
            ANS_Q.get()
        elif ev_type == "event" and ev_dict.get("event_id"):
            REQ_Q.put(("city_event", dict(ev_dict), int(LATEST_STATE.get("week", 1) or 1)))
            ANS_Q.get()

    gp.PLAY["on_event"] = gui_on_event

    def gui_say(*args, **kwargs):
        if is_bot:
            return
        msg = " ".join(str(a) for a in args).strip()
        if msg:
            SAY_BUFFER.extend(msg.splitlines())
            if len(SAY_BUFFER) > 32:
                del SAY_BUFFER[:-32]

    def gui_ask(prompt=""):
        if is_bot:
            return ""
        p_str = str(prompt)
        lines = list(SAY_BUFFER[-16:])
        SAY_BUFFER.clear()
        menu = gp.current_menu() if hasattr(gp, "current_menu") else None
        if isinstance(menu, dict) and menu.get("id") == "deck_barnaby" and gp.DECK is not None and gp.PLAY.get("me") is not None:
            me_p = gp.PLAY["me"]
            s_dk = gp.DECK.S(me_p)
            notices = [
                ln.strip() for ln in lines
                if ln.strip() and not ln.strip().startswith(("BARNABY", "Cash ", "1.", "2.", "3.", "4.", "5.", "\"", "'"))
                and "good coat" not in ln
            ]
            REQ_Q.put(("cutin", "barnaby", {
                "week": int(gp.DECK.week or LATEST_STATE.get("week", 1)),
                "sname": gp.DECK.sname,
                "vance": int(gp.DECK.vance),
                "space_name": data["board_spaces"][gp.DECK.vance % BOARD_N]["name"],
                "player_pos": int(me_p.pos),
                "cash": float(me_p.cash),
                "act": int(gp.DECK.act(gp.DECK.week or 1)),
                "tip_used": bool(s_dk.get("tip_used")),
                "look": (gp.DECK.D.get("salesman") or {}).get("look", ""),
                "deals": list((gp.DECK.D.get("salesman") or {}).get("deals", [])),
                "options": list(menu.get("options") or []),
                "notice": notices[-1] if notices else "",
            }))
            return ANS_Q.get()
        if isinstance(menu, dict) and menu.get("id"):
            REQ_Q.put(("menu_modal", dict(menu), lines, p_str))
            return ANS_Q.get()
        if "Deal (number)" in p_str and gp.DECK is not None and gp.PLAY.get("me") is not None:
            me_p = gp.PLAY["me"]
            s_dk = gp.DECK.S(me_p)
            notices = [
                ln.strip() for ln in lines
                if ln.strip() and not ln.strip().startswith(("BARNABY", "Cash ", "1.", "2.", "3.", "4.", "5.", "\"", "'"))
                and "good coat" not in ln
            ]
            REQ_Q.put(("cutin", "barnaby", {
                "week": int(gp.DECK.week or LATEST_STATE.get("week", 1)),
                "sname": gp.DECK.sname,
                "vance": int(gp.DECK.vance),
                "space_name": data["board_spaces"][gp.DECK.vance % BOARD_N]["name"],
                "player_pos": int(me_p.pos),
                "cash": float(me_p.cash),
                "act": int(gp.DECK.act(gp.DECK.week or 1)),
                "tip_used": bool(s_dk.get("tip_used")),
                "look": (gp.DECK.D.get("salesman") or {}).get("look", ""),
                "deals": list((gp.DECK.D.get("salesman") or {}).get("deals", [])),
                "notice": notices[-1] if notices else "",
            }))
            return ANS_Q.get()
        REQ_Q.put(("modal", lines, p_str))
        return ANS_Q.get()

    # M6.1: Reset season-wide voice no-repeat sets identically to fresh `grindline_play.py` process!
    for _set_attr in ("VUSED", "SEEN", "VHD_USED"):
        if hasattr(gp, _set_attr) and isinstance(getattr(gp, _set_attr), set):
            getattr(gp, _set_attr).clear()

    gp.HEART = None
    if not NO_HEART and os.path.exists(os.path.join(here_live, "grindline_heart.json")):
        import grindline_heart as gh
        gp.HEART = gh.Heart(gh.load(os.path.join(here_live, "grindline_heart.json")), SEED, DIFF_CHOICE,
                            say=gui_say, ask=gui_ask, auto=is_bot)
    gp.SHOP = None
    if not NO_SHOP and os.path.exists(os.path.join(here_live, "grindline_shop.json")):
        import grindline_shop as gs
        with open(os.path.join(here_live, "grindline_shop.json"), encoding="utf-8") as f:
            gp.SHOP = gs.Shop(json.load(f), SEED, say=gui_say, ask=gui_ask, auto=is_bot)
    gp.DECK = None
    gp.TUNE.clear()
    if not CLASSIC_DECK and os.path.exists(os.path.join(here_live, "grindline_deck.json")):
        import grindline_deck as gd
        with open(os.path.join(here_live, "grindline_deck.json"), encoding="utf-8") as f:
            gp.DECK = gd.Deck(json.load(f), data, SEED, say=gui_say, ask=gui_ask, auto=is_bot)
        try:
            gp.apply_deck_tuning(data, DIFF_CHOICE)
        except TypeError:
            gp.apply_deck_tuning(data)
    if CC_FLOW is not None and gp.DECK is not None and TABLE81 is None:
        import grindline_welcome072 as _wf2
        _orig_deck_setup = gp.DECK.setup

        def _cc_deck_setup(players, _orig=_orig_deck_setup, _flow=CC_FLOW):
            _orig(players)
            _me = next((q for q in players if getattr(q, "human", False)), None)
            if _me is not None:
                LATEST_STATE["cc_applied"] = _wf2.apply_to_human(_me, _flow.wiz, deck_obj=gp.DECK, shop_obj=gp.SHOP)
                _wf2.wrap_interview_bonus(gp.SHOP, _me)
        gp.DECK.setup = _cc_deck_setup

    # M6.1 (Doc 12:40 PT Find): Wire `grindline_voice_hd.json` into `HEART.V` and `DECK.V`!
    # In 0.5.3, `DECK.vl(...)` rolls `DECK.rng` when choosing aimed-card / salesman voice lines from `DECK.V`!
    # Without `DECK.V = VHD`, `DECK.rng` skipped those rolls and drifted Sloane's week-4 cash by $223 on Seed 1.
    try:
        with open(os.path.join(here_live, "grindline_voice_hd.json"), encoding="utf-8") as f:
            _vhd = json.load(f)
    except OSError:
        _vhd = {}
    if gp.HEART is not None:
        gp.HEART.V = _vhd
    if gp.DECK is not None:
        gp.DECK.V = _vhd
    if TABLE81 is not None:
        import grindline_table081 as _t81
        gp.PLAY["rival_docs"] = data["rivals"]
        gp.PLAY["table"] = _t81.Table(gp, _t81.belongings(gp, TABLE81["people"], SEED, DIFF_CHOICE, gui_say, gui_ask, is_bot, here_live, _vhd, [q["flow"] for q in TABLE81["people"]]),
                                      rivals=TABLE81["rivals"], state=LATEST_STATE)

    # 0.6.0 (Anvil + Lift GEM-18): GEM-20 rules and The Crosstown Herald, the exact shared rules module!
    if hasattr(gp, "apply_060_rules"):
        gp.apply_060_rules(data, on=not LEGACY_053)
        import grindline_news as gnews
        gp.NEWS = gnews.NewsEngine(gnews.load_herald(here_live), None, SEED, enabled=not NO_NEWS,
                                   say=gui_say, ask=gui_ask, auto=is_bot)

    # 0.7.3: the 0.6.2 rules module (insurance, exchange unlock, idle pay) was never switched on in the 3D game;
    # the City Desk (Shop / Insurance / Stocks windows) and the landing squares + 1d6 bump come with it.
    gp.SYS062 = None
    gp.DESK = None
    gp.SQUARES = None
    try:
        import grindline_062_systems as _g062
        gp.SYS062 = _g062.Systems062(seed=SEED, enabled=not (LEGACY_053 or LEGACY_061), say=gui_say, ask=gui_ask,
                                     auto=is_bot)
        if gp.SYS062.enabled and not is_bot:
            import grindline_desk as _gdesk
            gp.DESK = _gdesk.Desk(data, sys062=gp.SYS062, shop=gp.SHOP, say=gui_say, ask=gui_ask)
        if not (NO_SQUARES or LEGACY_053 or LEGACY_061):
            import grindline_squares as _gsq
            _sq_doc = _gsq.load(here_live)
            if _sq_doc and _XDOCS075:
                _sq_doc = _GB.merge_squares(_sq_doc, _XDOCS075)   # 0.7.5: squares added by ticked expansions
            if _sq_doc:
                gp.SQUARES = _gsq.Squares(_sq_doc, SEED, say=gui_say, ask=gui_ask, auto=is_bot,
                                          difficulty=DIFF_CHOICE, desk=gp.DESK)
    except Exception as _e073:
        print(f"[grindline3d] 0.7.3 desk/squares not started: {_e073}")
    gp.PROPERTY = None
    try:
        if not (NO_PROPERTY or LEGACY_053 or LEGACY_061):
            import grindline_property as _gpr
            _pr_doc = _gpr.load(here_live)
            if _pr_doc and _XDOCS075:
                _pr_doc = _gpr.merge_expansions(_pr_doc, _XDOCS075)
            if _pr_doc:
                gp.PROPERTY = _gpr.Property(_pr_doc, SEED, say=gui_say, ask=gui_ask, auto=is_bot,
                                            difficulty=DIFF_CHOICE)
    except Exception as _e075:
        print(f"[grindline3d] 0.7.5 property not started: {_e075}")
    gp.TRAVELLERS = None
    gp.LOTTERY = None
    try:
        if not (NO_TRAVELLERS or LEGACY_053 or LEGACY_061):
            import grindline_travellers as _gtv
            _hol = LATEST_STATE.pop("restore_holiday", None)
            _gtv.SEASON_HOLIDAY = bool(_gtv.holiday_event_enabled(here_live) if _hol is None else _hol)
            if SAVE_REC is not None:
                SAVE_REC.options["holiday_event"] = _gtv.SEASON_HOLIDAY   # Santa is part of the season, so the save keeps it
            _tv_doc = _gtv.load(here_live)
            if _tv_doc:
                gp.TRAVELLERS = _gtv.Travellers(_tv_doc, SEED, say=gui_say, ask=gui_ask, auto=is_bot,
                                                difficulty=DIFF_CHOICE)   # 0.7.10: the five travellers
    except Exception as _e0710:
        print(f"[grindline3d] 0.7.10 travellers not started: {_e0710}")
    gp.LOTTERY = None
    try:
        if not (("--no-lottery" in ARG) or LEGACY_053 or LEGACY_061):
            import grindline_lottery as _glt
            _lt_doc = _glt.load(here_live)
            if _lt_doc:
                gp.LOTTERY = _glt.Lottery(_lt_doc, SEED, say=gui_say, ask=gui_ask, auto=is_bot)   # 0.7.11: Weekly Draw
    except Exception as _e0711:
        print(f"[grindline3d] 0.7.11 lottery not started: {_e0711}")
    # 0.7.4: the game mode chosen on the title screen (tests and bots keep the classic 24 weeks unless --mode)
    LATEST_STATE["mode"] = None
    try:
        import grindline_modes as _gmodes
        _mid = MODE_CHOICE or (None if SKIP_SETUP else _gmodes.default_id())
        if _mid and not (LEGACY_053 or LEGACY_061):
            LATEST_STATE["mode"] = _gmodes.apply_mode(gp, data, _mid)
            if SAVE_REC is not None:
                SAVE_REC.options["mode"] = _mid
    except Exception as _md_exc2:
        print(f"[grindline3d] game mode not applied: {_md_exc2}")
    # 0.7.4: the expansions ticked on the new-game screen (Night Market is expansion 1)
    gp.EXPANSIONS = {}
    LATEST_STATE["expansions"] = []
    try:
        import grindline_expansions as _gx2
        _xids = list(EXPANSIONS_CHOICE if EXPANSIONS_CHOICE is not None else ([] if SKIP_SETUP else _gx2.defaults()))
        if _xids and not (LEGACY_053 or LEGACY_061):
            gp.EXPANSIONS = _gx2.start(_xids, here=here_live, seed=SEED, desk=gp.DESK, squares=gp.SQUARES,
                                       say=gui_say, ask=gui_ask, auto=is_bot,
                                       season_mode=(data.get("meta") or {}).get("mode_id"))
            LATEST_STATE["expansions"] = list(gp.EXPANSIONS.keys())
            if SAVE_REC is not None:
                SAVE_REC.options["expansions"] = list(_xids)
        gp.NIGHTMARKET = gp.EXPANSIONS.get("nightmarket")
    except Exception as _gx_exc:
        print(f"[grindline3d] expansions not started: {_gx_exc}")
    # 0.7.6 (GEM-184): role decks, grudges, race strip, Family Table, the game not buying for you, GRL-10 levers
    gp.G076 = None
    LATEST_STATE["family_table"] = False
    try:
        import grindline076 as _g076
        _fam076 = _g076.is_family(list((gp.EXPANSIONS or {}).keys()))
        gp.G076 = _g076.install(gp, data=data, here=here_live, seed=SEED, diff=DIFF_CHOICE, auto=is_bot, say=gui_say,
                                ask=gui_ask, legacy=(LEGACY_053 or LEGACY_061), family=_fam076,
                                roles=not (CLASSIC_DECK or NO_ROLE_DECKS))
        if gp.G076 is not None:
            gp.G076.iron_grind = ("--iron-grind" in ARG) and DIFF_CHOICE == "master"   # 0.7.11: opt-in hard Clinic
        LATEST_STATE["family_table"] = _fam076
    except Exception as _g076_exc:
        print(f"[grindline3d] 0.7.6 rules not started: {_g076_exc}")
    # 0.7.17: 8 stocks, 4 funds, the 401k, Weekend Projects and the other new rules; None for an older season
    _R17M.install(gp, data, SEED, DIFF_CHOICE, family=LATEST_STATE["family_table"], auto=is_bot, say=gui_say, ask=gui_ask,
                  here=here_live, on=(_R17M.has_new_rules(RULES_EDITION) and not (LEGACY_053 or LEGACY_061)), edition=RULES_EDITION)

    def _capture_herald_snapshot():
        _nw = getattr(gp, "NEWS", None)
        if not (_nw and _nw.enabled):
            LATEST_STATE["herald_lines"] = []
            LATEST_STATE["herald_entries"] = []
            LATEST_STATE["herald_eff"] = {}
            LATEST_STATE["herald_counters_owned"] = []
            return
        me_p = gp.PLAY.get("me")
        owned_ids = set(_nw.player_counters(me_p)) if me_p is not None else set()
        owned_names = [_nw.counters[cid].get("name", cid) for cid in sorted(owned_ids) if cid in _nw.counters]
        entries = []
        for en in reversed(_nw.active):
            it = en.get("item") or {}
            hid = it.get("id", "")
            matched = []
            for cid in owned_ids:
                c = _nw.counters.get(cid, {})
                if cid in (it.get("counter_ids") or []) or hid in (c.get("counters_headlines") or []):
                    matched.append(c)
            needed_names = []
            for cid, c in _nw.counters.items():
                if cid in (it.get("counter_ids") or []) or hid in (c.get("counters_headlines") or []):
                    nm = c.get("name", cid)
                    if nm not in needed_names:
                        needed_names.append(nm)
            # GEM-52 / GEM-19 alignment: read saved_lines directly from _nw.eff(me_p, [en]) so positive headlines never claim shield
            _eff_en = _nw.eff(me_p, [en]) if me_p is not None else {}
            saved_lines = list(_eff_en.get("saved_lines") or [])
            entries.append({
                "id": hid,
                "category": it.get("category", "market"),
                "headline": it.get("headline", ""),
                "dek": it.get("dek", ""),
                "tooltip": it.get("tooltip", ""),
                "roz_ticker_line": it.get("roz_ticker_line", ""),
                "icon": it.get("icon", ""),
                "weeks_left": int(en.get("weeks_left", 1)),
                "duration": int(it.get("duration", 1)),
                "is_ripple": bool(en.get("is_ripple")),
                "protected_by": [c.get("name", c.get("id", "")) for c in matched] if saved_lines else [],
                "saved_lines": saved_lines,
                "needed_counters": needed_names,
            })
        eff_snap = dict(_nw.eff(me_p)) if me_p is not None else {}
        if "saved_lines" in eff_snap:
            eff_snap["saved_lines"] = list(eff_snap["saved_lines"])
        LATEST_STATE["herald_lines"] = _nw.short()
        LATEST_STATE["herald_entries"] = entries
        LATEST_STATE["herald_eff"] = eff_snap
        LATEST_STATE["herald_counters_owned"] = owned_names

    def _snap_rival_state(q):
        return {
            "pos": int(getattr(q, "pos", 0)),
            "tier": int(getattr(q, "tier", 1)),
            "cash": float(getattr(q, "cash", 0.0)),
            "gear": set(getattr(q, "gear", {}).keys()),
            "deeds": set(getattr(q, "deeds", {}).keys()),
            "portfolio": dict(getattr(q, "portfolio", {})),
            "house": int(getattr(q, "housing_idx", 0)),
            "loft": bool(getattr(q, "loft_owned", False)),
            "tracks": set(getattr(q, "completed_tracks", set())),
            "standing": int(getattr(q, "standing", 0)),
            "bh": int(q.count_burnout_hangry()),
            "bank": int(getattr(q, "bankruptcies", 0)),
            "burnout_lost": bool(getattr(q, "burnout_lost", False)),
        }

    def hooked_ticker_open(week, d_obj):
        SAY_BUFFER.clear()
        LATEST_STATE["week"] = week
        T81 = gp.PLAY.get("table")
        if T81 is not None:
            T81.on_turn = lambda s, w, d: _my_monday(w)
        else:
            _my_gear(week)
        LATEST_STATE["players"] = list(SEASON_PLAYERS)
        LATEST_STATE["week_rival_aims"] = {}
        LATEST_STATE["human_turn_active"] = False
        LATEST_STATE["rival_hold_pos"] = {
            q.name: int(q.pos) for q in SEASON_PLAYERS if not getattr(q, "person", False)
        }
        LATEST_STATE["rivals_held"] = (not is_bot)
        RIVAL_WEEK_START.clear()
        for q in SEASON_PLAYERS:
            if not getattr(q, "human", False):
                RIVAL_WEEK_START[q.name] = _snap_rival_state(q)
        if T81 is None:
            _my_paper(week)

    def _my_monday(week):
        """0.8.1: Monday as one person at the table sees it, when the mouse comes round."""
        SAY_BUFFER.clear()
        LATEST_STATE["cc_rebate_note"] = None
        _my_gear(week)
        _my_paper(week)

    def _my_gear(week):
        _me_cc = gp.PLAY.get("me")
        if _me_cc is not None and getattr(_me_cc, "cc_state", None):
            import grindline_welcome072 as _wf3
            _wf3.rescale_starting_rares(_me_cc, week)
            _reb = int(getattr(_me_cc, "cc_weekly_rebate", 0) or 0)
            if _reb and week > 1:
                _me_cc.cash = float(_me_cc.cash) + _reb
                LATEST_STATE["cc_rebate_note"] = f"Starter gear saved you ${_reb} this week."
            try:                     # 0.7.4: wire every starter gear item (grindline_gear074.py)
                import grindline_gear074 as _gg74
                _gg74.install(gp, _me_cc, live=(BOT_WEEKS is None))
                # 0.7.8: the earbuds' Sunday +1 Joy moved into the engine's Sunday (grindline_play), so the text game gets it too
            except Exception as _gg_exc:
                print(f"[grindline3d] starter gear hooks: {_gg_exc}")

    def _my_paper(week):
        me_p = gp.PLAY.get("me")
        LATEST_STATE["week_open_cash"] = float(getattr(me_p, "cash", 0.0) or 0.0) if me_p is not None else 0.0
        _capture_herald_snapshot()
        _nw = getattr(gp, "NEWS", None)
        if _nw and _nw.enabled and _nw.active and not is_bot:
            REQ_Q.put(("herald", week, list(LATEST_STATE["herald_entries"]),
                       dict(LATEST_STATE["herald_eff"]), list(LATEST_STATE["herald_counters_owned"])))
            ANS_Q.get()

    def hooked_human_pick(p, candidates, hours, hours_spent, max_spendable, d_obj, prices, deeds_by_id, shift_pay):
        SAY_BUFFER.clear()
        LATEST_STATE["human_turn_active"] = True
        LATEST_STATE.update({
            "players": list(SEASON_PLAYERS) or [p],
            "data": d_obj, "prices": dict(prices), "deeds_by_id": deeds_by_id,
            "hours": hours, "hours_spent": hours_spent, "max_spendable": max_spendable,
            "hours_week": LATEST_STATE.get("week"),
        })
        _capture_herald_snapshot()
        REQ_Q.put(("pick", p, list(candidates), hours, hours_spent, max_spendable, shift_pay))
        while True:                    # r2: only a card, a desk or End Week answers a pick; a stray Continue press is dropped
            ans = ANS_Q.get()
            if ans is None or (isinstance(ans, tuple) and len(ans) == 6):
                return ans

    def _summarize_rivals_week(players, d_obj):
        gear_names = gp.PLAY.get("gear_names") or {g["id"]: g["name"] for g in d_obj.get("gear", [])}
        aims = LATEST_STATE.get("week_rival_aims") or {}
        rows = []
        for q in players:
            if getattr(q, "human", False):
                continue
            old = RIVAL_WEEK_START.get(q.name) or {}
            short_nm = q.name.split()[0]
            sp_short = SPACE_BY_IDX[q.pos % BOARD_N]["short"]
            acts = []
            if q.burnout_lost and not old.get("burnout_lost"):
                acts.append("Burned out")
            elif q.bankruptcies > old.get("bank", 0):
                acts.append("Bankrupt")
            if q.tier > old.get("tier", q.tier):
                acts.append(f"Promoted T{q.tier}")
            if q.loft_owned and not old.get("loft", False):
                acts.append("Bought Loft")
            elif q.housing_idx > old.get("house", q.housing_idx):
                acts.append(f"Moved {gp.HOUSE_NAME[q.housing_idx].split()[0]}")
            for g in sorted(set(q.gear.keys()) - set(old.get("gear", set()))):
                acts.append(f"Bought {gear_names.get(g, g)}")
            new_deeds = set(q.deeds.keys()) - set(old.get("deeds", set()))
            if new_deeds:
                acts.append(f"Bought Deed x{len(new_deeds)}")
            old_pf = old.get("portfolio", {})
            for tk, qty in q.portfolio.items():
                dq = qty - old_pf.get(tk, 0)
                if dq > 0:
                    acts.append(f"+{dq} {tk}")
                elif dq < 0:
                    acts.append(f"Sold {tk}")
            if q.name in aims:
                acts.append(f"Aimed {aims[q.name]}")
            dc = int(round(q.cash - old.get("cash", q.cash)))
            if not acts:
                acts.append(f"@{sp_short}")
            c_str = f"+${dc:,}" if dc >= 0 else f"-${-dc:,}"
            summary = f"{short_nm} (T{q.tier} #{q.pos:02d}): {', '.join(acts[:2])} ({c_str})"
            rows.append((q.name, summary))
        return rows

    def hooked_ticker_close(week, players, d_obj, prices, deeds_by_id, market_swing):
        SAY_BUFFER.clear()
        LATEST_STATE["human_turn_active"] = False
        news = []
        react_events = []
        me_rent_lines = []
        for q in players:
            old = gp.PLAY["snap"].get(id(q))
            if not old:
                continue
            new_s = gp.snap(q, d_obj, prices, deeds_by_id)
            q_key = "You" if getattr(q, "human", False) else q.name
            if new_s["tier"] > old["tier"] or new_s["loft"] > old["loft"]:
                react_events.append((q_key, "starry"))
            elif new_s["bank"] > old["bank"] or new_s["burnout_lost"] > old["burnout_lost"]:
                react_events.append((q_key, "shock"))
            elif new_s.get("bh", 0) > old.get("bh", 0):
                react_events.append((q_key, "sweat"))
            lines = gp.news_for(q, old, new_s, week)
            if getattr(q, "human", False):
                for l in lines:
                    if not l.startswith(" "):
                        gp.PLAY["log"].append((week, l))
                    if "rent" in l.lower():
                        me_rent_lines.append(l.strip())
            news.extend(lines)

        deck_notes = []
        if not is_bot and gp.DECK is not None:
            deck_notes = [l.strip() for l in gp.DECK.ticker[-2:]]
            gp.DECK.ticker = []
        if not is_bot and gp.SHOP is not None:
            gp.SHOP.ticker = []

        _in80 = gp.PLAY.get("instead_me") or {}                       # the one that came, not the one that fell through (Oracle, week 4)
        ev_names = [_in80.get((week, e.get("id"))) or e.get("name", "?") for e in gp.PLAY.get("events", [])]
        st_lines = format_standings(week, players, d_obj, prices, deeds_by_id)
        b_audit = format_badge_audit(week, players)
        combined_news = ([f"Events: {', '.join(ev_names)}"] if ev_names else []) + deck_notes + [l.strip() for l in news[:2]]
        try:
            import grindline_deck as _gd16
            combined_news = [_gd16.fix_you(x) for x in combined_news]      # "Mind the hallway, You.", "You waves from ..."
        except Exception:
            pass
        rival_rows = _summarize_rivals_week(players, d_obj)
        _capture_herald_snapshot()
        LATEST_STATE.update({
            "week": week, "players": list(players), "data": d_obj,
            "prices": dict(prices), "deeds_by_id": deeds_by_id,
            "ticker_lines": combined_news[-3:],
            "standings_lines": st_lines,
            "badge_audit_line": b_audit,
            "react_events": react_events,
            "rival_summary": rival_rows,
        })
        if (not is_bot) and (not ANY_SHOT):
            me_p = gp.PLAY.get("me")
            rival_queues = [
                (q.name, list(gp.week_events(q, week) or []))
                for q in players if not getattr(q, "person", False) and hasattr(gp, "week_events")
            ]
            if gp.PLAY.get("table") is not None and gp.PLAY["table"].seat(me_p).i > 0:
                rival_queues = []                     # the table saw the rivals' week with the first page
            open_cash = float(LATEST_STATE.get("week_open_cash", getattr(me_p, "cash", 0.0) if me_p else 0.0))
            cur_cash = float(getattr(me_p, "cash", 0.0) or 0.0) if me_p else 0.0
            nw_val = float(me_p.net_worth(prices, deeds_by_id)) if me_p else 0.0
            h_spent = int(LATEST_STATE.get("hours_spent", 0) or 0)
            h_max = int(LATEST_STATE.get("max_spendable", 48) or 48)
            loft_sold = sum(1 for _q in players if getattr(_q, "loft_owned", False))
            sched_rent = int(me_p.monthly_rent(d_obj, loft_sold)) if me_p else 0
            rent_s = "; ".join(me_rent_lines) if me_rent_lines else (
                "$0 (Loft owned)" if (me_p and getattr(me_p, "loft_owned", False))
                else f"Schedule ${sched_rent:,}/mo (due Wk {((week - 1)//4 + 1)*4})" if me_p else "$0"
            )
            roz_s = " ".join(x.strip() if re.search(r"[.!?)][\"'\u201d\u2019]?$", x.strip()) else x.strip() + "." for x in combined_news if x.strip()) if combined_news else f"Week {week} settles across Crosstown."
            season_over = (week >= int(data["meta"].get("max_weeks", 24)))
            season_may_end = False           # someone meets a goal this Sunday: there may be no next week to start
            try:
                season_may_end = not gp.finishing() and any(gp.check_win(q, d_obj, prices, deeds_by_id, week, int(gp.PLAY.get("market_swing") or 6), gp.parse_layers("all"))[0]
                                     for q in players if not getattr(q, "burnout_lost", False))
            except Exception:
                pass
            eow_payload = {
                "week": int(week),
                "cash": cur_cash,
                "cash_delta": cur_cash - open_cash,
                "net_worth": nw_val,
                "rent_str": rent_s,
                "hours_spent": h_spent,
                "hours_max": h_max,
                "roz_line": roz_s,
                "is_final": bool(season_over),
                "may_end": bool(season_may_end),
                "herald_line": (LATEST_STATE.get("herald_lines") or [""])[0],
            }
            REQ_Q.put(("sunday_replay_and_eow", week, rival_queues, eow_payload, st_lines, b_audit))
            ANS_Q.get()
        else:
            REQ_Q.put(("sunday", week, st_lines, b_audit))
            if BOT_WEEKS is not None and week >= BOT_WEEKS:
                ANS_Q.get()

    gp.ticker_open = hooked_ticker_open
    gp.human_pick = hooked_human_pick
    gp.ticker_close = hooked_ticker_close
    gp.say = gui_say
    gp.ask = gui_ask

    if gp.DECK is not None:
        _orig_deck_react = gp.DECK._react
        _orig_deck_aim = gp.DECK._aim
        _orig_vance_visit = gp.DECK.vance_visit

        def _hooked_deck_react(t, src, card, depth):
            if gp.DECK.human(t) and src is not t:
                LATEST_STATE.setdefault("week_rival_aims", {})[src.name] = card.get("name", "Rival")
            if is_bot or not gp.DECK.show(t):
                if gp.DECK.human(t):
                    _cnts = [c for c in t.hand if c.get("type") == "rival" and c.get("aim") == "counter"]
                    LATEST_STATE["last_bot_incoming"] = {
                        "week": int(gp.DECK.week), "src_name": src.name, "src_tier": int(src.tier),
                        "card": dict(card), "counters": [dict(c) for c in _cnts],
                    }
                return _orig_deck_react(t, src, card, depth)
            counters = [c for c in t.hand if c.get("type") == "rival" and c.get("aim") == "counter"]
            if not counters:
                return None
            SAY_BUFFER.clear()
            REQ_Q.put(("cutin", "incoming", {
                "week": int(gp.DECK.week or LATEST_STATE.get("week", 1)),
                "src_name": src.name,
                "src_tier": int(src.tier),
                "card": dict(card),
                "counters": [dict(c) for c in counters],
            }))
            ans = str(ANS_Q.get() or "").strip()
            if ans.isdigit() and 1 <= int(ans) <= len(counters):
                chosen = counters[int(ans) - 1]
                LATEST_STATE["last_counter_slam"] = {"card_id": chosen.get("id", ""), "src_name": src.name}
                return chosen
            return None

        def _hooked_deck_aim(src, t, card, depth=0):
            if gp.DECK.human(t) and src is not t:
                LATEST_STATE.setdefault("week_rival_aims", {})[src.name] = card.get("name", "Rival")
                _ts = gp.DECK.S(t)
                _blocked = (_ts.get("ooo") == gp.DECK.week) or (src in _ts.get("shield_from", set()))
                _cnts = [c for c in t.hand if c.get("type") == "rival" and c.get("aim") == "counter"]
                if is_bot:
                    if not _blocked:
                        LATEST_STATE["last_bot_incoming"] = {
                            "week": int(gp.DECK.week), "src_name": src.name, "src_tier": int(src.tier),
                            "card": dict(card), "counters": [dict(c) for c in _cnts],
                        }
                elif depth == 0 and not _blocked and not _cnts:
                    SAY_BUFFER.clear()
                    REQ_Q.put(("cutin", "incoming", {
                        "week": int(gp.DECK.week or LATEST_STATE.get("week", 1)),
                        "src_name": src.name,
                        "src_tier": int(src.tier),
                        "card": dict(card),
                        "counters": [],
                    }))
                    ANS_Q.get()
            return _orig_deck_aim(src, t, card, depth)

        def _hooked_vance_visit(p, ctx):
            if gp.DECK.human(p) and gp.DECK.S(p).get("dealt") != gp.DECK.week and gp.DECK._dist(p.pos, gp.DECK.vance) <= 1:
                if is_bot:
                    LATEST_STATE["last_bot_barnaby"] = {
                        "week": int(gp.DECK.week), "sname": gp.DECK.sname, "vance": int(gp.DECK.vance),
                        "space_name": data["board_spaces"][gp.DECK.vance % BOARD_N]["name"],
                        "player_pos": int(p.pos), "cash": float(p.cash),
                        "act": int(gp.DECK.act(gp.DECK.week or 1)),
                        "tip_used": bool(gp.DECK.S(p).get("tip_used")),
                    }
            def _pack16():
                return (round(float(p.cash)), bool(gp.DECK.S(p).get("tip_used")),
                        sorted(id(c) for pile in ("hand", "deck", "discard") for c in getattr(p, pile, []) or []))
            _before16 = _pack16() if gp.DECK.human(p) else None
            _orig_vance_visit(p, ctx)
            if (not is_bot) and gp.DECK.human(p) and SAY_BUFFER:
                _tail = [ln.strip() for ln in SAY_BUFFER if ln.strip()]
                # only when a deal was really made: the picture tour showed a square's own line under his name
                if _tail and _pack16() != _before16:
                    # hand play, week 17: the toast was gone before the hand came up, so his free tip said nothing
                    gp.tell(p, gp.DECK.sname, [_tail[-1]], menu_id="notice_r2")
                SAY_BUFFER.clear()

        gp.DECK._react = _hooked_deck_react
        gp.DECK._aim = _hooked_deck_aim
        gp.DECK.vance_visit = _hooked_vance_visit

    try:
        res = gp.run_season(data, layers, random.Random(SEED))
    except Exception:
        if SAVE_REC is not None and (SAVE_REC.replaying or LATEST_STATE.get("restoring")):
            import traceback as _tb_r
            _tb_r.print_exc()
            LATEST_STATE["restoring"] = False
            _kept = ""
            try:                                       # the new game's autosave would write over it
                import shutil as _sh, time as _tm
                _src = SAVE074.slot_path("autosave")
                if os.path.isfile(_src):
                    _kept = "kept_" + _tm.strftime("%Y%m%d-%H%M%S") + ".json"
                    _sh.copyfile(_src, os.path.join(os.path.dirname(_src), _kept))
            except Exception:
                _kept = ""
            gp.PLAY["me"] = None                       # no "Cash $1,574" of the old season on the title screen
            gp.PLAY["table"] = None                    # 0.8.1: and no player's name tag
            LATEST_STATE["save_notice"] = ("The game has changed too much to open your saved season, so this is the start screen for a new one."
                                           + (f" Nothing is lost: a copy of the old season is in the saves folder, named {_kept}." if _kept else ""))
            SAVE_REC.reset()
            globals()["MODE_CHOICE"] = None
            globals()["EXPANSIONS_CHOICE"] = None
            return engine_worker()
        raise
    LATEST_STATE["done"] = True
    LATEST_STATE["result"] = res
    REQ_Q.put(("done", res))


def _engine_worker_guarded():
    """A rules error must never freeze the table: log it, then the window says so and names the save."""
    try:
        engine_worker()
    except Exception:
        import traceback as _tb_w
        _txt = _tb_w.format_exc()
        print(_txt)
        try:
            with open(os.path.join(HERE, "grindline_error.log"), "a", encoding="utf-8") as _fh:
                _fh.write(time.strftime("%Y-%m-%d %H:%M:%S ") + f"v{GAME_VERSION} seed {SEED} week {LATEST_STATE.get('week')}\n{_txt}\n")
        except Exception:
            pass
        LATEST_STATE["engine_error"] = _txt.strip().splitlines()[-1][:120]


def _show_engine_error():
    LATEST_STATE["engine_error_shown"] = True
    LATEST_STATE["waiting_pick"] = False
    show_action_toast("Something broke. Your autosave is safe: press Esc, then pick Continue.", 36000.0)


def clear_hand_ui():
    global end_wk_btn, end_wk_txt, HIGHLIGHT_IDX
    for b in card_buttons:
        _destroy_quiet(b)
    card_buttons.clear()
    tray_entries.clear()
    HIGHLIGHT_IDX = None
    big_card_root.enabled = False
    hrs_ghost.enabled = False
    endweek_confirm_root.enabled = False
    if end_wk_btn:
        destroy(end_wk_btn)
        end_wk_btn = None
    if end_wk_txt:
        destroy(end_wk_txt)
        end_wk_txt = None
    set_dock_expanded(False)


def _same_words(a, b):
    """True when two lines say the same thing (one holds the other, or they are near copies), so a window
    shows it once instead of joining it to itself with " | "."""
    import difflib
    na = re.sub(r"[^a-z0-9]+", " ", str(a or "").lower()).strip()
    nb = re.sub(r"[^a-z0-9]+", " ", str(b or "").lower()).strip()
    if not na or not nb:
        return False
    if na in nb or nb in na:
        return True
    return difflib.SequenceMatcher(None, na, nb).ratio() >= 0.80


def _destroy_quiet(e):
    """Destroy a UI entity without letting Ursina send it a late on_mouse_exit (GEM-200: a pack card clicked
    while hovered got on_mouse_exit after it was gone, and its hover code touched an empty NodePath)."""
    try:
        e.hovered = False
    except Exception:
        pass
    destroy(e)


def clear_modal_ui():
    for b in modal_btns:
        _destroy_quiet(b)
    modal_btns.clear()
    modal_root.enabled = False
    modal_root.y = MODAL_Y_0716
    LATEST_STATE["waiting_modal"] = False
    LATEST_STATE["waiting_city_event"] = False
    LATEST_STATE["city_event_blocking"] = False
    LATEST_STATE["heart_text_active"] = False
    LATEST_STATE["shop_bargain_prefix"] = False
    LATEST_STATE["modal_tokens"] = []
    LATEST_STATE["modal_meta"] = {}


def answer_modal(val):
    LATEST_STATE["answered_at"] = time.time()
    meta = dict(LATEST_STATE.get("modal_meta") or {})
    mid = meta.get("id")
    if mid == "city_event" or val == "__CE_OK__":
        play_sfx("ui_click")
        blk = bool(meta.get("blocking", True))
        clear_modal_ui()
        if blk:
            ANS_Q.put(None)
        return
    if val == "__TEXT__":
        val = str(LATEST_STATE.get("heart_text_input") or "")
    tok_map = meta.get("tok_map") or {}
    if isinstance(val, str) and val.lower() in tok_map:
        val = tok_map[val.lower()]
    sval = str(val or "").strip().lower()
    if mid == "shop_visit":
        if meta.get("shop") == "Corner Bodega" and sval == "p":
            play_sfx("bodega_purr", min_interval=0.1)
        elif sval and sval != "e":
            play_sfx("payday", min_interval=0.05)
        else:
            play_sfx("ui_click")
    elif mid == "commute_roll":
        play_sfx("dice_roll", min_interval=0.05)
    else:
        play_sfx("ui_click")
    clear_modal_ui()
    ANS_Q.put(val)


def _herald_stock_bits_0716():
    """hand play, week 16: "All five stocks +12%. On You: nothing changes for you" to a player holding 20 shares."""
    out = []
    try:
        me = gp.PLAY.get("me")
        held = [t for t, q in (getattr(me, "portfolio", {}) or {}).items() if int(q) > 0]
        if not held or gp.NEWS is None:
            return out
        pct, div = {}, 0.0
        _tk = ((gp.PLAY.get("data") or {}).get("market") or {}).get("tickers") or {}
        for en in gp.NEWS.active or []:
            it = en.get("item") or {}
            if int(en.get("weeks_left", 1)) != max(1, int(it.get("duration", 1))):    # a price moves once, in the first week
                continue
            e = it.get("effect") or {}
            for t in held:
                v = float(e.get("ticker_pct_all") or 0) + float((e.get("ticker_pct") or {}).get(t) or 0)
                mk17 = gp.R17.get("market") if getattr(gp, "R17", None) is not None else None
                if mk17 is not None:                    # 0.7.17: the paper moves a price by the signed part of it
                    v *= float(mk17.m["news_strength"])
                if v:
                    pct[t] = pct.get(t, 0.0) + v
                if float(e.get("dividend_mult") or 1) != 1 and t in (e.get("tickers") or []):
                    div += int(me.portfolio[t]) * float(_tk[t]["dividend"]) * (float(e["dividend_mult"]) - 1.0)
        if pct and len(pct) == len(held) and len(set(pct.values())) == 1:
            out.append(f"Your stocks {list(pct.values())[0] * 100:+.0f}%")
        else:
            out.extend(f"Your {t} {v * 100:+.0f}%" for t, v in pct.items())
        if div:
            out.append(f"Extra dividends +${div:,.0f}")
    except Exception:
        return []
    return out


def _paper_is_bad_17(eff):
    """True when this week's paper takes something away (a shop item only helps then)."""
    e = eff or {}
    down = any(float(e.get(k) or 0) < 0 for k in ("hours", "shift_pay", "joy", "clout", "cash", "interview"))
    up = any(float(v or 0) > 0 for k, v in e.items() if (k in ("rent", "shift_hours") or str(k).startswith("move_hours")) and isinstance(v, (int, float)))
    return down or up


def _format_herald_net_mods(eff):
    if not eff:
        return "Applies citywide rules from the current paper."
    bits = []
    money16 = lambda v: ("+$" if int(v) >= 0 else "-$") + str(abs(int(v)))      # r2: was "Cash -45$"
    if eff.get("hours"):
        bits.append(f"Hours this week {int(eff['hours']):+d}")
    if eff.get("shift_pay"):
        bits.append(f"Pay per shift {money16(eff['shift_pay'])}")
    if eff.get("shift_hours"):
        bits.append(f"Each shift {int(eff['shift_hours']):+d}h")
    if eff.get("move_hours"):
        bits.append(f"Commute {int(eff['move_hours']):+d}h")
    for dk in ("Southside", "Northgate", "Midtown", "Harborline"):
        mv = eff.get("move_hours_" + dk)
        if mv:
            bits.append(f"{dk} commute {int(mv):+d}h")
    if eff.get("rent"):
        bits.append(f"Rent {money16(eff['rent'])}")
    if eff.get("joy"):
        bits.append(f"Joy {int(eff['joy']):+d}")
    if eff.get("clout"):
        bits.append(f"Clout {int(eff['clout']):+d}")
    if eff.get("cash"):
        bits.append(f"Cash {money16(eff['cash'])}")
    if eff.get("interview"):
        bits.append(f"Interview roll {int(eff['interview']):+d}")
    if eff.get("rest_joy"):
        bits.append(f"Rest +{int(eff['rest_joy'])} Joy")
    if eff.get("study_cred"):
        bits.append(f"Study +{int(eff['study_cred'])} Cred")
    if eff.get("hustle_cash"):
        bits.append(f"Hustle +${int(eff['hustle_cash'])}")
    if eff.get("network_clout"):
        bits.append(f"Networking +{int(eff['network_clout'])} Clout")
    if eff.get("tuition_mult"):
        bits.append(f"Study costs {abs(round((1 - eff['tuition_mult']) * 100))}% " + ("less" if eff['tuition_mult'] < 1 else "more"))
    if eff.get("deed_income_mult"):
        bits.append(f"Property income {abs(round((1 - eff['deed_income_mult']) * 100))}% " + ("less" if eff['deed_income_mult'] < 1 else "more"))
    if eff.get("free_trade"):
        bits.append("Stock trades take 0h")
    if eff.get("max_ot") is not None:
        bits.append(f"Overtime at most {int(eff['max_ot'])}h" if int(eff['max_ot']) else "No overtime")
    if eff.get("extra_ot_burnout"):
        bits.append(f"Overtime +{int(eff['extra_ot_burnout'])} Burnout")
    bits.extend(_herald_stock_bits_0716())
    return " · ".join(bits) if bits else "no change this week"


def _update_herald_top_badge():
    entries = LATEST_STATE.get("herald_entries") or []
    vis = bool(entries)
    for ent in (herald_top_rim, herald_top_btn, herald_top_icon, herald_top_txt):
        ent.enabled = vis
    if not vis:
        return
    lead = entries[0]
    cat = lead.get("category", "market")
    protected = any(e.get("protected_by") for e in entries)
    cnt = len(entries)
    st = HERALD_CAT_STYLE.get(cat, HERALD_CAT_STYLE["market"])
    herald_top_icon.texture = make_herald_icon_tex(cat, protected, cnt)
    herald_top_rim.color = color.rgb32(16, 185, 129) if protected else INK_DARK
    herald_top_btn.color = color.rgb32(209, 250, 229) if protected else color.rgb32(*st["fill"])
    short_hd = (lead.get("headline") or "Crosstown Herald").title()
    if len(short_hd) > 9:
        short_hd = short_hd[:8].rstrip() + "."
    cnt_tag = f" ({cnt})" if cnt > 1 else ""
    herald_top_txt.scale = 0.56
    herald_top_txt.text = f"News{cnt_tag}: {short_hd}"


def _show_herald_tooltip(tx=None, ty=0.235):
    entries = LATEST_STATE.get("herald_entries") or []
    if not entries:
        herald_tooltip_root.enabled = False
        return
    wk = LATEST_STATE.get("week", 1)
    lines = []
    for i, en in enumerate(entries[:2]):
        st = HERALD_CAT_STYLE.get(en.get("category", "market"), HERALD_CAT_STYLE["market"])
        wk_lbl = f"{en.get('weeks_left', 1)}w left"
        prefix = "STILL UP" if i > 0 else st["tag"].split()[0]
        lines.extend(textwrap.wrap(f"[{prefix} · {wk_lbl}] {en.get('headline', '')}", width=58)[:2])
        if en.get("tooltip"):
            lines.extend(textwrap.wrap(f"  Changed: {en['tooltip']}", width=58)[:2])
        if en.get("protected_by"):
            lines.append(f"  SHIELDED by {', '.join(en['protected_by'])} (negatives blocked)")
    eff = LATEST_STATE.get("herald_eff") or {}
    lines.extend(textwrap.wrap(f"For you now: {_format_herald_net_mods(eff)}", width=58)[:2])
    owned = LATEST_STATE.get("herald_counters_owned") or []
    if owned:
        lines.append(f"Counters owned: {', '.join(owned)}")
    lines.append("[Click Herald badge or press N to open paper]")
    shown_lines = lines[:10]
    th = max(0.24, len(shown_lines) * 0.026 + 0.112)
    if tx is None:
        tx = max(UI_LEFT + 0.45, min(UI_RIGHT - 0.45, herald_top_btn.x + 0.08))
    else:
        tx = max(UI_LEFT + 0.45, min(UI_RIGHT - 0.45, tx))
    cy = min(0.378 - th * 0.5, max(-0.18 + th * 0.5, ty))
    herald_tip_bg.scale = (0.88, th)
    herald_tip_bg.position = (tx, cy, 0.02)
    herald_tip_title.text = f"THE CROSSTOWN HERALD — WEEK {wk} CHANGES"
    herald_tip_title.position = (tx - 0.395, cy + th * 0.5 - 0.040, -0.01)
    herald_tip_body.text = chr(10).join(shown_lines)
    herald_tip_body.position = (tx - 0.395, cy + th * 0.5 - 0.078, -0.01)
    herald_tooltip_root.enabled = True


def open_herald_paper_ui(week, entries, eff=None, owned_counters=None, blocking=True):
    entries = entries or LATEST_STATE.get("herald_entries") or []
    if not entries:
        if blocking:
            ANS_Q.put("")
        return
    lead = entries[0]
    cat = lead.get("category", "market")
    st = HERALD_CAT_STYLE.get(cat, HERALD_CAT_STYLE["market"])
    protected = any(e.get("protected_by") for e in entries)
    herald_sheet_ent.texture = make_herald_broadsheet_tex(cat, protected)
    act_n = min(4, 1 + (max(1, int(week)) - 1) // 6)
    dur = int(lead.get("duration", 1))
    wk_left = int(lead.get("weeks_left", dur))
    tag = "RIPPLE EXTRA" if lead.get("is_ripple") else st["tag"]
    herald_edition_txt.text = f"WEEK {week} · ACT {act_n} · CROSSTOWN EDITION"
    herald_cat_txt.text = f"[{tag}]  ·  {dur}-WEEK STORY ({wk_left}w LEFT)"
    herald_cat_txt.color = color.rgb32(*st["accent"])
    herald_head_txt.text = chr(10).join(textwrap.wrap(lead.get("headline", "THE CROSSTOWN HERALD"), width=40)[:2])
    herald_dek_txt.text = chr(10).join(textwrap.wrap(f"\"{lead.get('dek', '')}\"", width=56)[:2])

    eff_lines = textwrap.wrap(f"WHAT CHANGED: {lead.get('tooltip', '')}", width=68)[:2]
    net_s = _format_herald_net_mods(eff if eff is not None else LATEST_STATE.get("herald_eff"))
    roz_q = lead.get("roz_ticker_line", "")
    sub_ln = f"For you: {net_s}" + (f"  |  Roz: \"{roz_q}\"" if roz_q else "")
    eff_lines.extend(textwrap.wrap(sub_ln, width=68)[:2])
    herald_eff_txt.text = chr(10).join(eff_lines[:3])

    sh_lines = []
    if len(entries) > 1:
        prev = entries[1]
        sh_lines.extend(textwrap.wrap(
            f"STILL RUNNING ({prev.get('weeks_left', 1)}w left): {prev.get('headline', '')} — {prev.get('tooltip', '')}",
            width=68,
        )[:1])
    saved_all = []
    for e in entries:
        saved_all.extend(e.get("saved_lines") or [])
    if not saved_all and eff:
        saved_all.extend(eff.get("saved_lines") or [])
    if saved_all:
        sh_lines.extend(textwrap.wrap(f"COUNTER SAVED YOU: {saved_all[0]}", width=68)[:2])
        herald_shield_txt.color = color.rgb32(6, 95, 70)
    else:
        needed = lead.get("needed_counters") or []
        owned = owned_counters if owned_counters is not None else (LATEST_STATE.get("herald_counters_owned") or [])
        c_msg = f"The shops sell something for bad weeks like this: {', '.join(needed)}." if needed and _paper_is_bad_17(eff) else ""
        if owned:
            c_msg = f"You own {', '.join(owned)}."
        sh_lines.extend(textwrap.wrap(c_msg, width=68)[:2])
        herald_shield_txt.color = MUTED_INK
    herald_shield_txt.text = chr(10).join(sh_lines[:2])

    LATEST_STATE["waiting_herald"] = True
    LATEST_STATE["herald_blocking"] = bool(blocking)
    herald_fold_txt.text = "Fold the Paper" if blocking else "Close Paper"
    herald_fold_btn.on_click = Func(dismiss_herald_paper, bool(blocking))
    _spd_h = {"1x": 1.0, "2x": 0.5, "Instant": 0.0}.get(TURN_SPEED_MODE, 1.0)
    if ANY_SHOT or not blocking or _spd_h <= 0.0:
        herald_paper_root.position = (0, 0, -0.11)
        herald_paper_root.rotation_z = 0
        HERALD_ANIM["active"] = False
    else:
        herald_paper_root.position = (0, 0.52, -0.11)
        herald_paper_root.rotation_z = -2.4
        HERALD_ANIM["dur"] = max(0.04, 0.26 * _spd_h)
        HERALD_ANIM["active"] = True
        HERALD_ANIM["start"] = time.time()
    tooltip_root.enabled = False
    herald_tooltip_root.enabled = False
    herald_paper_root.enabled = True
    play_sfx("herald_thump" if blocking else "ui_click", min_interval=0.05)


def dismiss_herald_paper(send_ans=None):
    was_blocking = LATEST_STATE.get("herald_blocking", False)
    if send_ans is None:
        send_ans = was_blocking
    herald_paper_root.enabled = False
    herald_paper_root.position = (0, 0, -0.11)
    herald_paper_root.rotation_z = 0
    HERALD_ANIM["active"] = False
    LATEST_STATE["waiting_herald"] = False
    LATEST_STATE["herald_blocking"] = False
    play_sfx("ui_click")
    if send_ans and was_blocking:
        ANS_Q.put("")


def toggle_herald_inspect():
    if herald_paper_root.enabled:
        if not LATEST_STATE.get("herald_blocking"):
            dismiss_herald_paper(False)
        return
    if LATEST_STATE.get("waiting_modal") or endweek_confirm_root.enabled or cutin_root.enabled:
        return
    if LATEST_STATE.get("herald_entries"):
        open_herald_paper_ui(
            LATEST_STATE.get("week", 1),
            LATEST_STATE.get("herald_entries"),
            LATEST_STATE.get("herald_eff"),
            LATEST_STATE.get("herald_counters_owned"),
            blocking=False,
        )


herald_top_btn.on_click = toggle_herald_inspect
herald_fold_btn.on_click = Func(dismiss_herald_paper, None)


def clear_cutin_ui():
    for b in cutin_btns:
        _destroy_quiet(b)
    cutin_btns.clear()
    CUTIN_GLOW_RIMS.clear()
    CUTIN_ANIM["active"] = False
    cutin_root.enabled = False
    cutin_root.scale = 1.0
    LATEST_STATE["waiting_cutin"] = False
    LATEST_STATE["cutin_blocking"] = False
    LATEST_STATE["cutin_tokens"] = []
    LATEST_STATE["cutin_meta"] = {}


def answer_cutin(val):
    was_blocking = bool(LATEST_STATE.get("cutin_blocking"))
    m_info = dict(LATEST_STATE.get("cutin_meta") or {})
    clear_cutin_ui()
    if m_info.get("mode") == "incoming" and str(val).isdigit():
        play_sfx("card_play", min_interval=0.05)
        counters = m_info.get("counters") or []
        idx = int(val) - 1
        if 0 <= idx < len(counters):
            chosen = counters[idx]
            cid = chosen.get("id", "")
            src_nm = m_info.get("src_name", "Rival")
            src_short = src_nm.split()[0]
            slam_info = (CUTIN_DATA.get("counter_slam_lines") or {}).get(cid, {})
            raw_q = slam_info.get("quip") or f"Slammed {chosen.get('name', 'Reaction')} against {{from}}."
            try:
                slam_q = raw_q.format(**{"from": src_short})
            except Exception:
                slam_q = raw_q
            show_action_toast(_no_bang(f"Counter Slam · {slam_q}"), 3.8)
            if "You" in standees:
                standees["You"].pop_reaction("starry", 2.8)
            if src_nm in standees:
                standees[src_nm].pop_reaction("shock", 2.8)
    elif m_info.get("mode") == "barnaby" and str(val).isdigit():
        play_sfx("payday" if str(val) in ("1", "2") else "ui_click", min_interval=0.05)
    else:
        play_sfx("ui_click")
    if was_blocking:
        ANS_Q.put(str(val))


def _pick_cutin_quip(mode, src_name, aim_cat, week, key_seed=""):
    """Select deterministic voice-passed quip from grindline_cutins.json + grindline_voice_hd.json (0 RNG touch)."""
    headers = CUTIN_DATA.get("incoming_headers") or {}
    if mode == "barnaby":
        hdr = _no_bang(headers.get("barnaby") or "PURVEYOR ON THE CORNER")
        pool = CUTIN_DATA.get("barnaby_arrival_cutins") or (CUTIN_VHD.get("salesman") or {}).get("greeting") or [
            "Step closer, friend — the suitcase is open."
        ]
        idx = (int(week) * 7 + sum(ord(ch) for ch in str(key_seed))) % len(pool)
        return hdr, _no_bang(str(pool[idx]).strip('"'))
    if aim_cat == "pay":
        hdr = "INCOMING: RIVAL DEAL" if key_seed == "gift" else "INCOMING: TABLE MOVE"
    else:
        hdr = _no_bang(headers.get(aim_cat) or "INCOMING: RIVAL PLAY")
    rq = (CUTIN_DATA.get("rival_incoming_quips") or {}).get(src_name, {})
    pool = rq.get(aim_cat) or (rq.get("steal") if aim_cat == "con" else None) or rq.get("generic") or []
    if not pool:
        vhd_aim = (CUTIN_VHD.get("aimed") or {}).get(str(key_seed))
        if vhd_aim:
            pool = [vhd_aim.format(**{"from": src_name.split()[0], "to": "You", "you": "you"})]
        else:
            pool = [f"{src_name.split()[0]} slid an action card across your lane."]
    idx = (int(week) * 13 + sum(ord(ch) for ch in str(key_seed)) + len(src_name)) % len(pool)
    return hdr, _no_bang(str(pool[idx]))


def _describe_incoming_card_impact(card, src_name):
    cid = str(card.get("id", ""))
    st, pay, sab = card.get("steal") or {}, card.get("pay") or {}, card.get("sabotage") or {}
    bits = []
    if st.get("clout"):
        bits.append(f"Steals {st['clout']} Clout")
    if st.get("cash"):
        bits.append(f"Steals ${st['cash']}")
    if st.get("joy"):
        bits.append(f"Steals {st['joy']} Joy")
    if st.get("passive"):
        bits.append(f"Poaches ${st['passive']}/wk ({st.get('passive_weeks', 3)}w)")
    if st.get("card_swap"):
        bits.append("Swaps 1 random hand card")
    if pay.get("both"):
        bits.append(f"Both pay ${pay['both']} (+3 Clout)")
    if pay.get("to_target"):
        bits.append(f"Pays you +${pay['to_target']}")
    if pay.get("from_all"):
        bits.append(f"Everyone pays ${pay['from_all']}")
    if card.get("toll_double"):
        bits.append("Doubles rival deed tolls this week")
    if sab.get("clutter"):
        bits.append(f"+{sab.get('n', 1)} {str(sab['clutter']).replace('_', ' ').title()}")
    if sab.get("hours_next_week"):
        bits.append(f"{sab['hours_next_week']}h next week")
    if sab.get("discard"):
        bits.append(f"Discards {sab['discard']} card from hand")
    if sab.get("all_clout"):
        bits.append(f"{sab['all_clout']} Clout to all others")
    if sab.get("interview"):
        bits.append(f"Interview roll {sab['interview']:+d}")
    if card.get("risk_d6"):
        bits.append("1-2 on d6 catches the con (+4 Clout to You)")

    lines = []
    raw_txt = _no_bang(str(card.get("text") or "").strip())
    if raw_txt:
        lines.extend(textwrap.wrap(raw_txt, width=58)[:2])
    if bits:
        lines.extend(textwrap.wrap("Effect: " + " · ".join(bits), width=58)[:2])
    vhd_ln = (CUTIN_VHD.get("aimed") or {}).get(cid, "")
    if vhd_ln:
        try:
            fmt_v = _no_bang(vhd_ln.format(**{"from": src_name.split()[0], "to": "You", "you": "you"}))
            if gp.DECK is not None:
                fmt_v = sys.modules[type(gp.DECK).__module__].fix_you(fmt_v)
            lines.extend(textwrap.wrap(f"{fmt_v}", width=58)[:2])
        except Exception:
            pass
    return chr(10).join(lines[:5])


def open_cutin_ui(mode, payload, blocking=True):
    clear_cutin_ui()
    tooltip_root.enabled = False
    herald_tooltip_root.enabled = False
    set_highlighted_card(None)

    wk = int(payload.get("week", 1) or 1)
    if mode == "barnaby":
        sname = payload.get("sname") or "Barnaby Quill"
        vance = int(payload.get("vance", 27))
        sp_name = payload.get("space_name") or f"Stop #{vance:02d}"
        p_pos = int(payload.get("player_pos", vance))
        cash = float(payload.get("cash", 0.0))
        act = int(payload.get("act", min(4, 1 + (wk - 1) // 6)))
        tip_used = bool(payload.get("tip_used", False))
        hdr, quip = _pick_cutin_quip("barnaby", sname, "barnaby", wk, vance)

        cutin_sheet_ent.texture = make_cutin_sheet_tex("barnaby", has_counter=False)
        cutin_portrait_ent.texture = PURVEYOR_TEX
        cutin_portrait_ent.scale = (0.185, 0.270)
        cutin_badge_ent.texture = make_cutin_emblem_tex("barnaby")
        where_s = "ON YOUR STOP" if (p_pos % BOARD_N) == (vance % BOARD_N) else "1 STOP AWAY"
        cutin_header_txt.text = _no_bang(hdr)
        cutin_sub_txt.text = f"WEEK {wk} · #{vance:02d} {sp_name} ({where_s})"
        cutin_speaker_txt.text = sname
        cutin_quip_txt.text = chr(10).join(textwrap.wrap(f"\"{_no_bang(quip)}\"", width=52)[:2])

        price = 300 * act
        cutin_card_title_txt.text = f"SUITCASE DEALS · CASH {_fmt_money(cash)} · ACT {act}"
        summary_lines = [
            f"Genuine Article · -${price:,} · Choose 1 of 2 rare cards",
            "Mystery Sealed · -$120 · 1-3 knockoff, 4-6 rare card",
            "Trade-In · Swap 1 hand card · Gain 1 uncommon card",
            f"Free Tip: {'Already claimed this season' if tip_used else 'Available now (next week market)'}",
        ]
        _apply_rich_text(cutin_card_body_txt, chr(10).join(summary_lines), base_color=MUTED_INK, colorize=True)

        notice = _no_bang(str(payload.get("notice") or "").strip())
        _apply_rich_text(
            cutin_cta_hint_txt,
            notice if notice else "SELECT A SUITCASE DEAL OR WALK ON [ENTER / ESC]:",
            base_color=color.rgb32(190, 24, 93) if notice else INK_DARK,
            colorize=False,
        )

        # Build structured clickable deal buttons (using menu options if passed, keeping exact token compatibility)
        menu_opts = [o for o in (payload.get("options") or []) if o.get("key") != ""]
        if menu_opts:
            deal_specs = []
            for o in menu_opts[:5]:
                tok = str(o.get("key", ""))
                lbl_s = f"{o.get('label', '')}"
                if o.get("cost"):
                    lbl_s += f" · {o['cost']}"
                dis = bool(o.get("disabled"))
                d_rsn = o.get("disabled_reason") or ""
                deal_specs.append((tok, lbl_s, dis, d_rsn))
        else:
            dis1 = f"Need ${price - cash:,.0f} more" if cash < price else ""
            dis2 = f"Need ${120 - cash:,.0f} more" if cash < 120 else ""
            deal_specs = [
                ("1", f"Genuine ${price:,}", bool(dis1), dis1),
                ("2", "Sealed $120", bool(dis2), dis2),
                ("3", "Trade-In", False, ""),
                ("4", "Sell Card", False, ""),
            ]
            if not tip_used:
                deal_specs.append(("5", "Free Tip", False, ""))
            else:
                deal_specs.append(("5", "Tip Used", True, "Already claimed"))

        toks = [t for t, _, dis, _ in deal_specs if not dis]
        n_d = len(deal_specs)
        left_w = 0.77
        bw = (left_w - (n_d - 1) * 0.012) / max(1, n_d)
        for i, (tok, lbl_s, dis, d_rsn) in enumerate(deal_specs):
            bx = -0.535 + bw * 0.5 + i * (bw + 0.012)
            btn_tex = UI_KIT_TEX.get("end_disabled" if dis else ("play_normal" if tok in ("1", "5") else "panel_small"))
            btn = Button(text="", parent=cutin_root, model="quad", texture=btn_tex,
                         scale=(bw, 0.072), position=(bx, -0.214, -0.01),
                         color=color.rgb32(210, 214, 224) if dis else color.white,
                         highlight_color=color.rgb32(220, 224, 232) if dis else BRASS_HI)
            if dis:
                btn.on_click = Func(show_action_toast, d_rsn or "Unavailable right now", 2.2)
            else:
                btn.on_click = Func(answer_cutin, tok)
            # 0.7.16 r2 (Dexter's tested patch): Barnaby's buttons fit their whole words and prices; they were chopped at 22 characters
            short_b, _sb = fit_label_0716((d_rsn or lbl_s) if dis else lbl_s, bw, 0.072, 0.56, room=bw * 0.86)
            lbl = Text(short_b, parent=cutin_root, position=(bx, -0.214, -0.02),
                       origin=(0, 0), scale=_sb,
                       color=color.rgb32(100, 116, 139) if dis else INK_DARK)
            cutin_btns.extend([btn, lbl])

        walk_btn = Button(text="", parent=cutin_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                          scale=(0.245, 0.072), position=(0.410, -0.214, -0.01),
                          color=color.white, highlight_color=CREAM_HI)
        walk_btn.on_click = Func(answer_cutin, "")
        walk_lbl = Text("Walk On", parent=cutin_root, position=(0.410, -0.214, -0.02),
                        origin=(0, 0), scale=0.66, color=INK_DARK)
        cutin_btns.extend([walk_btn, walk_lbl])
        LATEST_STATE["cutin_tokens"] = toks
        LATEST_STATE["cutin_meta"] = {"mode": "barnaby"}
    else:
        src_name = payload.get("src_name") or "Tanner Vance"
        src_tier = int(payload.get("src_tier", 1) or 1)
        card = payload.get("card") or {}
        counters = list(payload.get("counters") or [])
        aim_raw = str(card.get("aim") or "sabotage").lower()
        aim_cat = "con" if card.get("risk_d6") else (aim_raw if aim_raw in ("sabotage", "steal", "move", "pay") else "sabotage")
        seed_k = "gift" if (aim_cat == "pay" and (card.get("pay") or {}).get("to_target", 0) > 0) else card.get("id", card.get("name", ""))
        hdr, quip = _pick_cutin_quip("incoming", src_name, aim_cat, wk, seed_k)

        has_cnt = bool(counters)
        cutin_sheet_ent.texture = make_cutin_sheet_tex(aim_cat, has_counter=has_cnt)
        st_list = STANDEE_TEX.get(src_name) or STANDEE_TEX.get("You") or [None]
        stage = 0 if src_tier <= 2 else (1 if src_tier == 3 else (2 if src_tier <= 5 else 3))
        cutin_portrait_ent.texture = st_list[min(stage, len(st_list) - 1)]
        cutin_portrait_ent.scale = (0.175, 0.270)
        cutin_badge_ent.texture = REACT_TEX.get("shock" if aim_cat in ("sabotage", "steal", "con") else "sweat") or make_cutin_emblem_tex(aim_cat)

        cutin_header_txt.text = _no_bang(hdr)
        cutin_sub_txt.text = f"WEEK {wk} · {src_name.upper()} (TIER {src_tier})"
        cutin_speaker_txt.text = f"{src_name.split()[0]} · T{src_tier}"
        cutin_quip_txt.text = chr(10).join(textwrap.wrap(f"\"{_no_bang(quip)}\"", width=52)[:2])

        cname = _no_bang(str(card.get("name") or "Rival Action"))
        cutin_card_title_txt.text = f"INCOMING CARD: {cname} ({aim_cat.upper()})"
        _apply_rich_text(cutin_card_body_txt, _describe_incoming_card_impact(card, src_name), base_color=INK_DARK, colorize=True)

        if has_cnt:
            shown_c = counters[:4]
            n_s = len(shown_c)
            cutin_cta_hint_txt.text = (
                "REACTION READY — SLAM COUNTER [1] OR TAKE THE HIT:"
                if n_s == 1 else
                f"REACTION READY — SLAM COUNTER [1..{n_s}] OR TAKE THE HIT:"
            )
            cutin_cta_hint_txt.color = color.rgb32(6, 95, 70)
            toks = []
            if n_s == 1:
                c0 = shown_c[0]
                c_tex, _ = get_or_make_kawaii_card_tex(c0, act="rival", ch=0, eff_str="REACTION", rules_txt=c0.get("text", ""))
                thumb = Entity(parent=cutin_root, model="quad", texture=c_tex,
                               scale=(0.064, 0.088), position=(-0.502, -0.214, -0.02), color=color.white, unlit=True)
                glow_r = Entity(parent=cutin_root, model="quad", texture=make_cutin_glow_tex(),
                                color=color.rgba32(255, 255, 255, 235),
                                scale=(0.664, 0.104), position=(-0.125, -0.214, -0.004), unlit=True)
                btn = Button(text="", parent=cutin_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                             scale=(0.628, 0.074), position=(-0.125, -0.214, -0.01),
                             color=color.white, highlight_color=CREAM_HI)
                btn.on_click = Func(answer_cutin, "1")
                lbl = Text(_no_bang(f"Slam Counter: {c0.get('name', 'Reaction')}"), parent=cutin_root,
                           position=(-0.125, -0.214, -0.02), origin=(0, 0), scale=0.70, color=INK_DARK)
                CUTIN_GLOW_RIMS.append(glow_r)
                cutin_btns.extend([thumb, glow_r, btn, lbl])
                toks.append("1")
            elif n_s == 2:
                left_w = 0.76
                bw = (left_w - 0.018) / 2.0
                for i, c_obj in enumerate(shown_c):
                    tok = str(i + 1)
                    toks.append(tok)
                    bx = -0.535 + bw * 0.5 + i * (bw + 0.018)
                    glow_r = Entity(parent=cutin_root, model="quad", texture=make_cutin_glow_tex(),
                                    color=color.rgba32(255, 255, 255, 235),
                                    scale=(bw + 0.016, 0.096), position=(bx, -0.214, -0.004), unlit=True)
                    btn = Button(text="", parent=cutin_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                                 scale=(bw, 0.072), position=(bx, -0.214, -0.01),
                                 color=color.white, highlight_color=CREAM_HI)
                    btn.on_click = Func(answer_cutin, tok)
                    full_nm = _no_bang(str(c_obj.get("name", "Counter")))
                    lbl = Text(f"Slam: {full_nm}", parent=cutin_root, position=(bx, -0.214, -0.02),
                               origin=(0, 0), scale=0.64, color=INK_DARK)
                    CUTIN_GLOW_RIMS.append(glow_r)
                    cutin_btns.extend([glow_r, btn, lbl])
            else:
                # GEM-23 Doc2 Fix: 2x2 roomy pill grid for 3 or 4 counters so full card names NEVER truncate!
                bw = 0.372
                bh = 0.048
                for i, c_obj in enumerate(shown_c):
                    tok = str(i + 1)
                    toks.append(tok)
                    col_i = i % 2
                    row_i = i // 2
                    bx = -0.348 + col_i * (bw + 0.016)
                    by = -0.184 - row_i * 0.056
                    glow_r = Entity(parent=cutin_root, model="quad", texture=make_cutin_glow_tex(),
                                    color=color.rgba32(255, 255, 255, 235),
                                    scale=(bw + 0.014, bh + 0.016), position=(bx, by, -0.004), unlit=True)
                    btn = Button(text="", parent=cutin_root, model="quad", texture=UI_KIT_TEX.get("play_normal"),
                                 scale=(bw, bh), position=(bx, by, -0.01),
                                 color=color.white, highlight_color=CREAM_HI)
                    btn.on_click = Func(answer_cutin, tok)
                    full_nm = _no_bang(str(c_obj.get("name", "Counter")))
                    lbl = Text(f"{full_nm}", parent=cutin_root, position=(bx, by, -0.02),
                               origin=(0, 0), scale=0.62, color=INK_DARK)
                    CUTIN_GLOW_RIMS.append(glow_r)
                    cutin_btns.extend([glow_r, btn, lbl])

            pass_btn = Button(text="", parent=cutin_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                              scale=(0.255, 0.072), position=(0.405, -0.214, -0.01),
                              color=color.white, highlight_color=CREAM_HI)
            pass_btn.on_click = Func(answer_cutin, "")
            pass_lbl = Text("Take the Hit", parent=cutin_root, position=(0.405, -0.214, -0.02),
                            origin=(0, 0), scale=0.68, color=INK_DARK)
            cutin_btns.extend([pass_btn, pass_lbl])
            LATEST_STATE["cutin_tokens"] = toks
        else:
            # r2: "no card can stop this" and "Brace for Impact" also greeted a rival who was paying you
            _good16 = seed_k == "gift"
            cutin_cta_hint_txt.text = ("Good news for once. Nothing to do here." if _good16 else
                                       "You have no card that can stop this. (Not Today, Reply-All Back, HR Was CC'd and Out of Office can.)")
            cutin_cta_hint_txt.color = MUTED_INK
            ok_btn = Button(text="", parent=cutin_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                            scale=(0.38, 0.072), position=(0.0, -0.214, -0.01),
                            color=color.white, highlight_color=CREAM_HI)
            ok_btn.on_click = Func(answer_cutin, "")
            ok_lbl = Text("Thank You" if _good16 else "Brace for Impact", parent=cutin_root, position=(0.0, -0.214, -0.02),
                          origin=(0, 0), scale=0.70, color=INK_DARK)
            cutin_btns.extend([ok_btn, ok_lbl])
            LATEST_STATE["cutin_tokens"] = []

        LATEST_STATE["cutin_meta"] = {"mode": "incoming", "src_name": src_name, "counters": counters}

    LATEST_STATE["waiting_cutin"] = True
    LATEST_STATE["cutin_blocking"] = bool(blocking)
    _spd_c = {"1x": 1.0, "2x": 0.5, "Instant": 0.0}.get(TURN_SPEED_MODE, 1.0)
    if ANY_SHOT or not blocking or _spd_c <= 0.0:
        cutin_root.scale = 1.0
        CUTIN_ANIM["active"] = False
    else:
        cutin_root.scale = 0.92
        CUTIN_ANIM["dur"] = max(0.04, 0.20 * _spd_c)
        CUTIN_ANIM["active"] = True
        CUTIN_ANIM["start"] = time.time()
    cutin_root.enabled = True
    if blocking:
        play_sfx("cutin_alert", min_interval=0.08)


def _window_note_0716(note, subtitle, opts=None):
    """0.7.16 (GEM-385): the line the text game printed before a prompt is shown in a window only when it is news.
    Key instructions ("y = take it, Enter = stay"), option lists ("m. All I can afford"), a repeat of the
    subtitle, and a repeat of a button are dropped; a leading console tag ("MOVE ") is removed."""
    n = " ".join(str(note or "").split())
    if not n:
        return ""
    if re.search(r"\b(?:Enter|Esc|Space)\b\s*(?:=|to\b|/)|\b[a-z0-9]\s*=\s*[A-Za-z]", n) or re.match(r"^[a-z0-9_]{1,12}[.)]\s", n):
        return ""
    if re.search(r"\(\s*y\s*[,/]\s*n|\[[A-Za-z0-9]\]", n):
        return ""
    n = re.sub(r"^[A-Z]{3,}(?:\s+[A-Z]{3,})*\s+(?=[A-Z][a-z])", "", n)
    def _w(s):
        return set(re.findall(r"[a-z0-9']+", str(s or "").lower()))
    wn, ws = _w(n), _w(subtitle)
    if wn and len(wn & ws) >= 0.6 * len(wn):
        return ""
    if len(ws) >= 4 and len(wn & ws) >= 0.8 * len(ws):       # the note is the subtitle said again at more length
        return ""
    for o in (opts or []):
        wl = _w(o.get("button_label") or o.get("label") or "")
        if wn and wl and len(wn & wl) >= 0.8 * len(wn):
            return ""
    return n


def news_lines_0716(say_lines, subtitle="", opts=None, keep=2):
    """The outcome lines the game printed since the last window (a roll, a purchase, a refusal), newest last,
    with prompts and option lists removed. Windows that draw themselves use this to show what just happened."""
    out = []
    for ln in (say_lines or []):
        s_ln = _no_bang(str(ln or "").strip())
        if not s_ln or re.match(r"^\d+\.", s_ln) or s_ln.startswith(("Buy:", "Play a ", "Pick a")) or s_ln.endswith(":"):
            continue                                 # a list number, a typing hint, or a heading for the list that follows
        s_ln = _window_note_0716(s_ln, subtitle, opts)
        if s_ln and s_ln not in out:
            out.append(s_ln)
    # "You land on Corner Bodega. Corner Bodega (Midnight Markdown: 25% off)." says the name twice
    out = [x for x in out if not (x.startswith("You land on ") and any(y.startswith(x[12:].rstrip(". ")) for y in out + [str(subtitle or "")]))]
    return out[-int(keep):]


def _add_modal_box(w, h, x=0.0, y=0.01, z=0.016, fill=None, tex=None):
    ent = Entity(parent=modal_root, model="quad", scale=(w, h), position=(x, y, z),
                 color=fill or color.rgba32(255, 253, 246, 242), unlit=True)
    if tex:
        ent.texture = tex
    modal_btns.append(ent)
    return ent


def _add_modal_txt(text_str, x, y, scale=0.66, origin=(-0.5, 0), col=None, bold=False, italic=False, colorize=True, z=-0.02):
    t = Text("", parent=modal_root, position=(x, y, z), origin=origin, scale=scale, color=col or INK_DARK)
    _apply_rich_text(t, text_str, base_color=col or INK_DARK, bold=bold, italic=italic, colorize=colorize)
    if x <= -0.55 and y > 0.24 and str(text_str).count(chr(10)) <= 1:
        # 0.7.16 r2 (Dexter's tested patch; Michael: "the text is not a good size"): window titles and one or two
        # line intros a fifth larger, never wider than the window (all text is already a tenth larger in r2)
        try:
            wide = text_width_0716(text_str, 1.0, bold)
            t.scale = max(scale, min(scale * 1.2, 0.92 / wide if wide > 0 else scale))
        except Exception:
            pass
    modal_btns.append(t)
    return t


DISABLED_INK_0716 = color.rgb32(45, 55, 72)       # 0.7.16: greyed labels still read (was 100,116,139: under 3 to 1 on the grey pill)
_FIT_NODE_0716 = {}


def text_width_0716(text_str, scale=1.0, bold=False):
    """Width, in interface units, of the widest line of text_str at this scale (tags ignored)."""
    try:
        from panda3d.core import TextNode as _TN
        key = "b" if (bold and BOLD_PANDA_FONT is not None) else "r"
        nd = _FIT_NODE_0716.get(key)
        if nd is None:
            nd = _TN("fit0716")
            fnt = BOLD_PANDA_FONT if key == "b" else getattr(Text(""), "_font", None)
            if fnt is None:
                fnt = loader.loadFont(Text.default_font)
            nd.setFont(fnt)
            _FIT_NODE_0716[key] = nd
        plain = re.sub(r"<[^>]*>", "", str(text_str or ""))
        return max((nd.calcWidth(ln) for ln in plain.split(chr(10))), default=0.0) * Text.size * float(scale)
    except Exception:
        plain = re.sub(r"<[^>]*>", "", str(text_str or ""))
        return max((len(ln) for ln in plain.split(chr(10))), default=0) * 0.0125 * float(scale)


PLAY_ROOM = 0.575                    # the play window's words, from its left margin to its frame


def _play_note(words):
    """The line above Play Card, made to fit: smaller first, then two lines in the place of the card's joke. Hand play, week 24:
    "You are at the top already: this only takes a rival's Clout." ran out of the frame."""
    big_warn_txt.scale, big_warn_txt.y = 0.94, -0.126
    if text_width_0716(words, 0.94) <= PLAY_ROOM:
        return words
    ls = wrap_to_width_0716(words, PLAY_ROOM, 0.90)
    big_warn_txt.scale, big_warn_txt.y = 0.90, -0.126 + 0.030 * (len(ls) - 1)
    if len(ls) > 1:
        big_flavor_txt.text = ""
    return chr(10).join(ls[:3])


def wrap_to_width_0716(text_str, max_w, scale, bold=False):
    """Greedy word wrap by measured width. Returns the list of lines."""
    out = []
    for para in str(text_str or "").split(chr(10)):
        cur = ""
        for word in para.split(" "):
            trial = word if not cur else cur + " " + word
            if cur and text_width_0716(trial, scale, bold) > max_w:
                out.append(cur)
                cur = word
            else:
                cur = trial
        out.append(cur)
    return out


def fit_label_0716(text_str, w, h, base_scale, bold=False, min_scale=0.40, room=None):
    """Fit a button label inside its pill: whole text, wrapped then shrunk. Returns (text, scale)."""
    s_txt = " ".join(str(text_str or "").split())
    face_w = room if room is not None else max(float(w) * 0.62, float(w) - 1.5 * float(h))
    sc = float(base_scale)
    if len(s_txt) <= 16:                                          # "Buy $120", "Leave Shop": one line, made smaller if need be
        w_now = text_width_0716(s_txt, sc, bold)
        if w_now > face_w > 0:
            sc = max(0.30, sc * face_w / w_now)
        return s_txt, sc
    while True:
        line_h = Text.size * sc * 1.05
        max_lines = max(1, int((float(h) * 0.64) / line_h))
        lines = wrap_to_width_0716(s_txt, face_w, sc, bold)
        widest = max((text_width_0716(ln, sc, bold) for ln in lines), default=0.0)
        if (len(lines) <= max_lines and widest <= face_w * 1.02) or sc <= min_scale:
            break
        sc = max(min_scale, sc - 0.03)
    if len(lines) > max_lines or widest > face_w * 1.02:          # still too long at the smallest size: keep shrinking
        while sc > 0.28:
            sc -= 0.02
            line_h = Text.size * sc * 1.05
            max_lines = max(1, int((float(h) * 0.70) / line_h))
            lines = wrap_to_width_0716(s_txt, face_w, sc, bold)
            if len(lines) <= max_lines and max((text_width_0716(ln, sc, bold) for ln in lines), default=0.0) <= face_w * 1.02:
                break
    return chr(10).join(lines), sc


def wrap_lines_0716(text, width, max_lines=2):
    """0.7.16 (GEM-613 item 5): show the whole line on up to max_lines lines instead of cutting it with "...".
    Only a text too long for max_lines lines is still cut, and it then ends with an ellipsis."""
    t = " ".join(str(text or "").split())
    if len(t) <= width:
        return t
    parts = textwrap.wrap(t, width=width)
    if len(parts) > max_lines:
        parts = parts[:max_lines]
        parts[-1] = parts[-1][:max(1, width - 2)].rstrip(" ,;:.") + " …"     # 0.7.16 r2: no padding left in the text
    return chr(10).join(parts)


def jump_note_0716(card):
    """hand play, week 13: The Poach said "Skip one Tier now" and only after it was spent said tier 6 opens in week 19."""
    try:
        if not (card or {}).get("tier_jump"):
            return ""
        me = gp.PLAY.get("me")
        if me.tier >= 6:
            return "You are at the top already: this only takes a rival's Clout."
        r = (gp.PLAY.get("data") or data)["meta"].get("rules_060") or {}
        w = int((r.get("tier_open_week") or {}).get(str(me.tier + 1), 0) or 0)
        if int(LATEST_STATE.get("week") or 1) < w:
            return f"Tier {me.tier + 1} opens in week {w}. Save this card until then."
    except Exception:
        pass
    return ""


def set_fitted_0716(ent, text, max_chars, floor=0.62):
    """0.7.16 (GEM-613 item 5): put the whole text on a one-line label by making long text smaller (never below
    floor x its normal size; past that it goes onto two lines) instead of cutting it with "..."."""
    t = " ".join(str(text or "").split())
    try:
        base = getattr(ent, "_base_sc_0716", None)
        if base is None:
            sc = ent.scale
            base = float(sc[0] if hasattr(sc, "__getitem__") else sc)
            ent._base_sc_0716 = base
        n = max(1, len(t))
        ratio = min(1.0, float(max_chars) / n)
        if ratio < floor:
            parts = textwrap.wrap(t, width=max(8, (n + 1) // 2 + 2))[:2]
            longest = max(len(x) for x in parts) if parts else 1
            ratio = max(floor * 0.9, min(1.0, float(max_chars) / max(1, longest)))
            t = chr(10).join(parts)
        ent.text = t
        ent.scale = base * ratio
    except Exception:
        ent.text = t
    return t



def _strip_hotkey_hint(label_s):
    """GEM-156 A3: keys still work, but labels no longer show [1], [B2], [Enter / Esc] style hints."""
    s_l = re.sub(r"^\s*\[[A-Za-z0-9_]{1,10}\]\s*", "", str(label_s or ""))
    s_l = re.sub(r"\s*\[(?:[A-Za-z0-9]{1,3}|Enter|Esc|Space|Tab|Enter\s*/\s*(?:Esc|Space)|Esc\s*/\s*N)\]\s*$", "", s_l, flags=re.I)
    return s_l.strip()


def _add_modal_btn(label, tok, x, y, w, h, disabled=False, reason="", primary=False, secondary_txt=""):
    if w >= 0.45:
        tex = make_wide_btn_tex("disabled" if disabled else ("primary" if primary else "normal"))
    else:
        tex = UI_KIT_TEX.get("end_disabled" if disabled else ("play_normal" if primary else "panel_small"))
    if (not disabled) and (not primary) and UI_KIT_TEX.get("v3_btn_cream") is not None:
        tex = UI_KIT_TEX.get("v3_btn_cream")
    col = color.rgb32(215, 220, 230) if disabled else color.white
    hcol = color.rgb32(224, 228, 236) if disabled else BRASS_HI
    btn = Button(text="", parent=modal_root, model="quad", texture=tex, scale=(w, h),
                 position=(x, y, -0.01), color=col, highlight_color=hcol)
    if disabled:
        btn.on_click = Func(show_action_toast, _no_bang(reason or "Not available right now"), 2.2)
    else:
        btn.on_click = Func(answer_modal, tok)
    modal_btns.append(btn)
    main_s = _strip_hotkey_hint(_ui_clean(_no_bang(label)))
    if disabled and reason:
        txt_s = f"{main_s}  ({ _no_bang(reason) })"
    elif secondary_txt:
        txt_s = f"{main_s}  ·  { _no_bang(secondary_txt) }"
    else:
        txt_s = main_s
    # 0.7.16 (GEM-385): a label is never cut with "...". It is measured with the real font, wrapped onto as many
    # lines as the pill is tall, and only then made smaller, so every choice can be read without a hover.
    # r2 (Dexter's tested patch): button words about 45 percent larger than 0.7.16; fit_label_0716 still wraps and
    # shrinks them to the pill. (0.74 here x the r2 text size of 1.10 = Dexter's 0.80.)
    base_sc = 0.74 if w < 0.45 else (0.80 if w < 0.55 else 0.86)
    shown_s, fit_sc = fit_label_0716(txt_s, w, h, base_sc, bold=primary and not disabled)
    lbl = _add_modal_txt(
        shown_s, x, y, scale=fit_sc, origin=(0, 0),
        col=DISABLED_INK_0716 if disabled else INK_DARK,
        bold=primary and not disabled, colorize=(not disabled) and (not primary), z=-0.025,
    )
    try:
        lbl._fit_0716 = True
        btn._full_label_0716 = txt_s
    except Exception:
        pass
    return btn, lbl


def open_structured_menu_ui(menu, say_lines=None, prompt=""):
    clear_modal_ui()
    LATEST_STATE["waiting_modal"] = True
    LATEST_STATE["heart_text_active"] = False
    LATEST_STATE["shop_bargain_prefix"] = False
    LATEST_STATE["num_input_buf"] = ""

    mid = str(menu.get("id") or "")
    opts = list(menu.get("options") or [])
    input_mode = str(menu.get("input_mode") or "buttons")
    me_p = gp.PLAY.get("me")
    cash_str = f"Cash {_fmt_money(me_p.cash)}" if me_p is not None else ""

    if mid in ("notice_0716", "notice_r2", "square_bumped_notice"):
        # 0.7.16: a notice (a roll's result, "a rival moved your piece") is a small window with one button
        modal_title.text = ""
        modal_body.text = ""
        n_lines = [ln for t in (menu.get("story_lines") or [menu.get("subtitle") or ""]) for ln in wrap_to_width_0716(_no_bang(t), 0.80, 0.70)][:10]
        n_h = 0.30 + 0.0185 * max(0, len(n_lines) - 1)
        _add_modal_box(0.98, n_h, 0.0, 0.02, z=0.018, fill=color.white, tex=UI_KIT_TEX.get("panel_large"))
        _add_modal_txt(_no_bang(menu.get("title") or "Crosstown"), -0.41, 0.02 + n_h * 0.5 - 0.062, scale=0.82, origin=(-0.5, 0),
                       col=INK_DARK, bold=True, colorize=False)
        _add_modal_txt(chr(10).join(n_lines), -0.41, 0.02 + n_h * 0.5 - 0.108, scale=0.70, origin=(-0.5, 0.5), col=INK_DARK)
        _add_modal_btn(str((opts[0].get("button_label") if opts else "") or "Continue"), "", 0.0, 0.02 - n_h * 0.5 + 0.068, 0.36, 0.066, primary=True)
        LATEST_STATE["modal_tokens"] = []
        LATEST_STATE["modal_meta"] = {"id": mid, "tok_map": {}, "enter_val": "", "input_mode": "buttons"}
        modal_root.enabled = True
        return

    # Clean large framed card over modal_root base
    modal_title.text = ""
    modal_body.text = ""
    _add_modal_box(1.30, 0.78, 0.0, 0.01, z=0.018, fill=color.white, tex=UI_KIT_TEX.get("panel_large"))
    _add_modal_box(1.22, 0.060, 0.0, 0.348, z=0.008, fill=color.rgb32(36, 26, 24))

    wt_shops = WINDOW_TEXT_061.get("shops") or {}
    wt_dl_all = WINDOW_TEXT_061.get("dilemmas") or {}
    title_raw = _no_bang(menu.get("title") or "Crosstown Decision")
    sub_raw = _no_bang(menu.get("subtitle") or "")

    # Recent outcome toast/note from say_lines (ignoring numbered terminal list noise!)
    note_lines = [
        _no_bang(ln.strip()) for ln in (say_lines or [])
        if ln and ln.strip() and not re.match(r"^\s*\d+\.", ln) and not ln.strip().startswith(("Buy:", "Play a ", "Pick a"))
    ]
    top_note = note_lines[-1] if note_lines else ""
    if _same_words(top_note, sub_raw):
        top_note = ""                    # GEM-200 follow-up: the say line often repeats the subtitle word for word
    top_note = _window_note_0716(top_note, sub_raw, opts)
    if top_note and any(top_note.strip() == " ".join(str(b).split()) for b in (menu.get("body_lines") or [])):
        top_note = ""                              # 0.7.16: the window already lists this line in its own panel

    # --- CASE 1: SHOP VISIT (`shop_visit`) ---
    if mid == "shop_visit":
        shop_nm = menu.get("shop") or title_raw
        s_wt = wt_shops.get(shop_nm, {})
        ui_wt = wt_shops.get("ui", {})
        secs = ui_wt.get("sections") or ["TODAY'S SPECIALS", "SHOP ACTION", "EXIT"]
        _add_modal_txt(s_wt.get("title") or shop_nm, -0.575, 0.348, scale=0.80, origin=(-0.5, 0), col=CREAM_HI, bold=True, colorize=False)
        _add_modal_txt(cash_str, 0.575, 0.348, scale=0.70, origin=(0.5, 0), col=BRASS_HI, bold=True, colorize=False)

        quirk = s_wt.get("quirk_caption") or ""
        md_tag = "Midnight Markdown: 25% off tonight. " if menu.get("markdown") else ""
        story_s = chr(10).join(textwrap.wrap(f"{md_tag}{quirk}", width=84)[:2] + (textwrap.wrap(top_note, width=84)[:2] if top_note else []))
        _add_modal_txt(story_s or sub_raw, -0.575, 0.285, scale=0.62, origin=(-0.5, 0), col=MUTED_INK)

        _add_modal_txt(secs[0], -0.575, 0.236, scale=0.62, origin=(-0.5, 0), col=MUTED_INK, bold=True, colorize=False)
        _add_modal_box(1.19, 0.335, 0.0, 0.056, z=0.010, fill=color.rgba32(255, 253, 246, 238))

        retail_opts = [o for o in opts if o.get("category") in ("buy", "upgrade")]
        bargain_by_id = {o.get("item_id"): o for o in opts if o.get("category") == "bargain"}
        action_opts = [o for o in opts if o.get("category") == "action"]
        leave_opt = next((o for o in opts if o.get("category") == "leave" or o.get("key") == ""), None)

        tok_map = {}
        for r_i, o in enumerate(retail_opts[:5]):
            ry = 0.184 - r_i * 0.062
            tok = str(o.get("key", ""))
            dis = bool(o.get("disabled"))
            rsn = o.get("disabled_reason") or ""
            bg_o = bargain_by_id.get(o.get("item_id"))
            btn_lbl = f"[{tok}] {o.get('button_label') or o.get('label', '')}"
            if bg_o is not None:
                _add_modal_btn(btn_lbl, tok, -0.195, ry, 0.750, 0.054, disabled=dis, reason=rsn, primary=(not dis))
                btok = str(bg_o.get("key", ""))
                bdis = bool(bg_o.get("disabled"))
                brsn = bg_o.get("disabled_reason") or ""
                b_lbl = f"[{btok}] Bargain {bg_o.get('cost', '')} · 1-in-6 flaw"
                _add_modal_btn(b_lbl, btok, 0.388, ry, 0.380, 0.054, disabled=bdis, reason=brsn, primary=False)
                if not bdis:
                    tok_map[btok.lower()] = btok
            else:
                _add_modal_btn(btn_lbl, tok, 0.0, ry, 1.150, 0.054, disabled=dis, reason=rsn, primary=(not dis))
            if not dis and tok:
                tok_map[tok.lower()] = tok

        _add_modal_txt(secs[1], -0.575, -0.130, scale=0.62, origin=(-0.5, 0), col=MUTED_INK, bold=True, colorize=False)
        for a_i, ao in enumerate(action_opts[:2]):
            atok = str(ao.get("key", ""))
            adis = bool(ao.get("disabled"))
            arsn = ao.get("disabled_reason") or ""
            ax = -0.29 + a_i * 0.58 if len(action_opts) > 1 else -0.195
            aw = 0.56 if len(action_opts) > 1 else 0.75
            _add_modal_btn(f"[{atok.upper()}] {ao.get('button_label') or ao.get('label', '')}", atok, ax, -0.178, aw, 0.056,
                           disabled=adis, reason=arsn, primary=False)
            if not adis and atok:
                tok_map[atok.lower()] = atok

        _add_modal_txt(secs[2], -0.575, -0.232, scale=0.62, origin=(-0.5, 0), col=MUTED_INK, bold=True, colorize=False)
        l_lbl = f"{(leave_opt.get('button_label') if leave_opt else 'Leave Shop')} [Enter / Esc]"
        _add_modal_btn(l_lbl, "", 0.0, -0.285, 0.52, 0.062, primary=True)

        LATEST_STATE["modal_tokens"] = list(tok_map.keys())
        LATEST_STATE["modal_meta"] = {"id": mid, "shop": shop_nm, "tok_map": tok_map, "enter_val": "", "input_mode": "shop"}
        if shop_nm == "Corner Bodega" and any(
            (o.get("key") == "p" or "cat" in str(o.get("disabled_reason") or "").lower())
            for o in opts
        ):
            play_sfx("bodega_purr", min_interval=1.2)

    # --- CASE 2: COMMUTE ROLL (`commute_roll`) ---
    elif mid == "commute_roll":
        _add_modal_txt(title_raw, -0.575, 0.348, scale=0.82, origin=(-0.5, 0), col=CREAM_HI, bold=True, colorize=False)
        _add_modal_txt(cash_str, 0.575, 0.348, scale=0.70, origin=(0.5, 0), col=BRASS_HI, bold=True, colorize=False)
        _add_modal_txt(sub_raw or "Step cleanly around the Crosstown ring.", -0.575, 0.275, scale=0.68, origin=(-0.5, 0), col=MUTED_INK)
        _add_modal_box(1.18, 0.36, 0.0, 0.04, z=0.010, fill=color.rgba32(255, 253, 246, 240))

        if menu.get("mode") == "own":
            _add_modal_txt("ENTER YOUR PHYSICAL DIE ROLL [1-6]", 0.0, 0.190, scale=0.68, origin=(0, 0), col=INK_DARK, bold=True, colorize=False)
            tok_map = {}
            for d_val in range(1, 7):
                dx = -0.45 + (d_val - 1) * 0.18
                die_e = Entity(parent=modal_root, model="quad", texture=make_die_face_tex(d_val),
                               scale=(0.125, 0.125), position=(dx, 0.068, -0.01), color=color.white, unlit=True)
                modal_btns.append(die_e)
                _add_modal_btn(f"Roll {d_val} [{d_val}]", str(d_val), dx, -0.058, 0.156, 0.062, primary=(d_val == 6))
                tok_map[str(d_val)] = str(d_val)
            LATEST_STATE["modal_tokens"] = list(tok_map.keys())
            LATEST_STATE["modal_meta"] = {"id": mid, "tok_map": tok_map, "enter_val": None, "input_mode": "number", "range": [1, 6]}   # Enter was a 1 (0.8.0, hand play)
        else:
            die_e = Entity(parent=modal_root, model="quad", texture=make_die_face_tex(0),
                           scale=(0.185, 0.185), position=(0.0, 0.088, -0.01), color=color.white, unlit=True)
            modal_btns.append(die_e)
            _add_modal_txt("Your token steps square-by-square along Crosstown.", 0.0, -0.045, scale=0.66, origin=(0, 0), col=MUTED_INK)
            _add_modal_btn("Roll Commute · d6 [Enter / Space]", "", 0.0, -0.235, 0.56, 0.078, primary=True)
            LATEST_STATE["modal_tokens"] = []
            LATEST_STATE["modal_meta"] = {"id": mid, "tok_map": {}, "enter_val": "", "input_mode": "buttons"}

    # --- CASE 3: INTERVIEW D20 ROLL (`interview_roll`) ---
    elif mid == "interview_roll":
        _add_modal_txt(title_raw, -0.575, 0.348, scale=0.80, origin=(-0.5, 0), col=CREAM_HI, bold=True, colorize=False)
        # 0.7.16: the same window takes any die the player rolls (haggle d20, Prize Wheel d12): plain_roll menus
        # show the bare numbers, the interview keeps its Pass / Fail labels.
        n_sides = int((menu.get("input_range") or [1, 20])[1])
        plain_roll = bool(menu.get("plain_roll"))
        _add_modal_txt(f"OWN DICE · D{n_sides}", 0.575, 0.348, scale=0.70, origin=(0.5, 0), col=BRASS_HI, bold=True, colorize=False)
        strip = None
        if menu.get("helps"):                     # 0.7.17 (Dexter): what to roll, the odds, and every bonus by name
            try:
                import grindline_bonus_strip as _bs
                strip = _bs.paint(menu["helps"])
            except Exception as exc:
                print("[dice window] strip:", repr(exc))
        top_y, pitch_y, b_h = 0.165, 0.094, 0.072
        if strip is not None:
            s_h = 1.18 * strip.height / strip.width
            s_e = Entity(parent=modal_root, model="quad", texture=Texture(strip), scale=(1.18, s_h), position=(0.0, 0.292 - s_h * 0.5, -0.01),
                         color=color.white, unlit=True)
            modal_btns.append(s_e)
            top_y = 0.292 - s_h - 0.050
            pitch_y = min(0.094, (top_y + 0.222) / 3.0)
            b_h = min(0.072, pitch_y - 0.012)
        else:
            sub_fit = chr(10).join(textwrap.wrap(sub_raw or f"Pick your natural d{n_sides} roll (1-{n_sides}).", width=84)[:3])
            _add_modal_txt(sub_fit, -0.575, 0.268, scale=0.66, origin=(-0.5, 0), col=INK_DARK)
            _add_modal_box(1.18, 0.44, 0.0, 0.01, z=0.010, fill=color.rgba32(255, 253, 246, 240))
        for k_i, o in enumerate(opts[:20]):
            c_i = k_i % 5
            r_i = k_i // 5
            bx = -0.46 + c_i * 0.23
            by = top_y - r_i * pitch_y
            is_pass = "Pass" in str(o.get("effect", ""))
            lbl = str(o.get("key")) if plain_roll else f"{o.get('key')} · {'Pass' if is_pass else 'Fail'}"
            _add_modal_btn(lbl, str(o.get("key")), bx, by, 0.208, b_h, primary=is_pass)
        _add_modal_txt("Roll your own die, then press its number. We add the rest." if strip is not None else f"Type 1-{n_sides} then Enter, or click your rolled die value.", 0.0, -0.285, scale=0.64, origin=(0, 0), col=MUTED_INK)
        LATEST_STATE["modal_tokens"] = []
        LATEST_STATE["modal_meta"] = {"id": mid, "tok_map": {}, "enter_val": None, "input_mode": "number", "range": [1, n_sides]}

    # --- CASE 4: TEXT INPUT (`heart_rename_input`) ---
    elif input_mode == "text":
        LATEST_STATE["heart_text_input"] = ""
        LATEST_STATE["heart_text_active"] = True
        _add_modal_txt(title_raw, -0.575, 0.348, scale=0.80, origin=(-0.5, 0), col=CREAM_HI, bold=True, colorize=False)
        _add_modal_txt(sub_raw, -0.575, 0.258, scale=0.70, origin=(-0.5, 0), col=INK_DARK)
        _add_modal_box(0.84, 0.11, 0.0, 0.08, z=0.010, fill=color.rgba32(255, 253, 246, 248))
        typed_t = _add_modal_txt("(Type a name, or press Enter for default)", 0.0, 0.08, scale=0.78, origin=(0, 0), col=MUTED_INK, colorize=False)
        LATEST_STATE["modal_text_widget"] = typed_t
        _add_modal_btn("Save Name [Enter]", "__TEXT__", -0.22, -0.15, 0.36, 0.072, primary=True)
        keep_lbl = opts[0].get("button_label") if opts else "Keep Default [Esc]"
        keep_tok = str(opts[0].get("key", "")) if opts else ""
        _add_modal_btn(keep_lbl, keep_tok, 0.22, -0.15, 0.36, 0.072, primary=False)
        LATEST_STATE["modal_tokens"] = []
        LATEST_STATE["modal_meta"] = {"id": mid, "tok_map": {}, "enter_val": "__TEXT__", "input_mode": "text"}

    # --- CASE 5: ALL OTHER STRUCTURED BUTTON MENUS (Heart dilemmas, Packs, Barnaby sub-picks, Movement, Counter shop, Target, etc.) ---
    else:
        if mid == "heart_dilemma" and menu.get("dilemma_id") in wt_dl_all:
            d_wt = wt_dl_all[menu["dilemma_id"]]
            title_raw = _no_bang(d_wt.get("title") or title_raw)
            sub_raw = _no_bang(menu.get("subtitle") or d_wt.get("story") or sub_raw)
        _add_modal_txt(title_raw, -0.575, 0.348, scale=0.80, origin=(-0.5, 0), col=CREAM_HI, bold=True, colorize=False)
        if cash_str:
            _add_modal_txt(cash_str, 0.575, 0.348, scale=0.70, origin=(0.5, 0), col=BRASS_HI, bold=True, colorize=False)

        if _same_words(top_note, sub_raw):
            top_note = ""
        story_lines = textwrap.wrap(sub_raw, width=80)[:4]
        if top_note:                                           # 0.7.16: news goes on its own line, never after " | "
            story_lines = story_lines[:3] + textwrap.wrap(top_note, width=80)[:2]
        _add_modal_txt(chr(10).join(story_lines) or "Choose how to handle this.", -0.575, 0.262, scale=0.66, origin=(-0.5, 0), col=INK_DARK)

        leave_opts = [o for o in opts if str(o.get("key", "")) == ""]
        pick_opts = [o for o in opts if str(o.get("key", "")) != ""]
        _add_modal_box(1.19, 0.340, 0.0, -0.042, z=0.010, fill=color.rgba32(255, 253, 246, 238))

        tok_map = {}
        first_enabled_tok = None
        # 0.7.16 (GEM-385): a window may carry body_lines, shown whole inside the panel above its one or two buttons
        # (Your People lists all five people this way; before, only the last line the text game printed was shown).
        by0 = 0.088
        body_lines = [_no_bang(str(x)) for x in (menu.get("body_lines") or []) if x]
        if body_lines and len(pick_opts) <= 2:
            yy = 0.112
            for bl in body_lines[:6]:
                wl = textwrap.wrap(bl, width=104)[:2]
                _add_modal_txt(chr(10).join(wl), -0.565, yy, scale=0.56, origin=(-0.5, 0.5), col=INK_DARK)
                yy -= 0.0150 * len(wl) + 0.011
            by0 = min(0.088, yy - 0.048)
        if len(pick_opts) <= 4:
            for idx_o, o in enumerate(pick_opts):
                tok = str(o.get("key", ""))
                dis = bool(o.get("disabled"))
                rsn = o.get("disabled_reason") or ""
                b_lbl = o.get("button_label") or f"{o.get('label', '')} · {o.get('cost', '')} · {o.get('effect', '')}".strip(" ·")
                by = by0 - idx_o * 0.082
                _add_modal_btn(f"[{tok.upper()}] {b_lbl}", tok, 0.0, by, 1.13, 0.068,
                               disabled=dis, reason=rsn, primary=(idx_o == 0 and not dis))
                if not dis and tok:
                    tok_map[tok.lower()] = tok
                    if first_enabled_tok is None:
                        first_enabled_tok = tok
        else:
            shown_o = pick_opts[:12]
            for idx_o, o in enumerate(shown_o):
                col_i = idx_o % 2
                row_i = idx_o // 2
                bx = -0.292 + col_i * 0.584
                _rows = max(1, (len(shown_o) + 1) // 2)      # r2 (Dexter): taller pills when there are few rows
                _pitch = min(0.102, 0.326 / _rows)   # 0.7.17: three rows get room for two lines
                _ph = _pitch - 0.010
                by = 0.119 - _ph * 0.5 - row_i * _pitch
                tok = str(o.get("key", ""))
                dis = bool(o.get("disabled"))
                rsn = o.get("disabled_reason") or ""
                b_lbl = o.get("button_label") or f"{o.get('label', '')} · {o.get('effect', '')}".strip(" ·")
                _add_modal_btn(f"[{tok.upper()}] {b_lbl}", tok, bx, by, 0.555, _ph,
                               disabled=dis, reason=rsn, primary=(idx_o == 0 and not dis))
                if not dis and tok:
                    tok_map[tok.lower()] = tok
                    if first_enabled_tok is None:
                        first_enabled_tok = tok

        enter_val = None
        if leave_opts:
            lo = leave_opts[0]
            l_txt = f"{lo.get('button_label') or lo.get('label') or 'Skip'} [Enter / Esc]"
            _add_modal_btn(l_txt, "", 0.0, -0.285, 0.54, 0.062, primary=False)
            enter_val = ""
        elif first_enabled_tok is not None and len(pick_opts) == 1:
            enter_val = first_enabled_tok
        elif first_enabled_tok is not None and mid not in ("heart_dilemma", "heart_intake_dream", "deck_pack"):
            enter_val = ""
        LATEST_STATE["modal_tokens"] = list(tok_map.keys())
        LATEST_STATE["modal_meta"] = {"id": mid, "tok_map": tok_map, "enter_val": enter_val, "input_mode": "buttons"}

    modal_root.enabled = True


def open_modal_ui(lines, prompt):
    clear_modal_ui()
    LATEST_STATE["waiting_modal"] = True
    clean_lines = [_no_bang(ln.strip()) for ln in lines if ln and ln.strip()]
    full_text = chr(10).join(clean_lines[-10:] + ([_no_bang(prompt.strip())] if prompt and prompt.strip() else []))
    if not full_text:
        full_text = _no_bang(prompt) or "Choose an option to continue."

    wrapped = []
    for ln in full_text.splitlines():
        wrapped.extend(textwrap.wrap(ln, width=62) or [""])
    modal_title.text = "CROSSTOWN CHOICE"
    _apply_rich_text(modal_body, chr(10).join(wrapped[-10:]), base_color=INK_DARK, colorize=True)

    tokens = []
    for m in re.finditer(r"\[(\d+|[a-zA-Z])\]", full_text):
        tok = m.group(1).lower()
        if tok not in tokens:
            tokens.append(tok)
    if not tokens:
        for m in re.finditer(r"(?:^|\n)\s*(\d+)\.", full_text):
            tok = m.group(1)
            if tok not in tokens:
                tokens.append(tok)
    if not tokens and ("(y," in full_text.lower() or "y/n" in full_text.lower()):
        tokens = ["y", "n"]
    if not tokens:
        tokens = ["1", "2", "3"]
    tokens = tokens[:6]
    LATEST_STATE["modal_tokens"] = tokens
    LATEST_STATE["modal_meta"] = {"id": "fallback", "tok_map": {t: t for t in tokens}, "enter_val": ""}

    start_x = -0.46
    for i, tok in enumerate(tokens):
        btn = Button(text="", parent=modal_root, model="quad", texture=UI_KIT_TEX.get("panel_small"),
                     scale=(0.115, 0.068), position=(start_x + i * 0.128, -0.225, -0.01),
                     color=color.white, highlight_color=BRASS_HI)
        btn.on_click = Func(answer_modal, tok)
        modal_btns.append(btn)
        lbl = Text(f"[{tok.upper()}]", parent=modal_root, position=(start_x + i * 0.128, -0.225, -0.02),
                   origin=(0, 0), scale=0.72, color=INK_DARK)
        modal_btns.append(lbl)

    pass_btn = Button(text="", parent=modal_root, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                      scale=(0.27, 0.068), position=(0.37, -0.225, -0.01),
                      color=color.white, highlight_color=CREAM_HI)
    pass_btn.on_click = Func(answer_modal, "")
    modal_btns.append(pass_btn)
    pass_lbl = Text("Continue [Enter]", parent=modal_root, position=(0.37, -0.225, -0.02),
                    origin=(0, 0), scale=0.70, color=INK_DARK)
    modal_btns.append(pass_lbl)
    modal_root.enabled = True


def open_city_event_modal(ev_dict, week=1, blocking=True):
    clear_modal_ui()
    LATEST_STATE["waiting_modal"] = True
    LATEST_STATE["waiting_city_event"] = True
    LATEST_STATE["city_event_blocking"] = bool(blocking)
    ev_id = str(ev_dict.get("event_id") or "")
    wt = (WINDOW_TEXT_061.get("events") or {}).get(ev_id, {})
    title = _no_bang(wt.get("title") or ev_dict.get("name") or "Crosstown Event")
    caption = _no_bang(wt.get("caption") or ev_dict.get("caption") or "Crosstown had a surprise in store.")
    eff_s = _no_bang(wt.get("effect_line") or ev_dict.get("effect_short") or "Applied to your week.")
    btn_s = _no_bang(wt.get("button_label") or "Continue")

    modal_title.text = ""
    modal_body.text = ""
    _add_modal_box(1.10, 0.60, 0.0, 0.01, z=0.018, fill=color.white, tex=UI_KIT_TEX.get("panel_large"))
    _add_modal_box(1.02, 0.060, 0.0, 0.258, z=0.008, fill=color.rgb32(36, 26, 24))
    _add_modal_txt(f"WEEK {week} · {title}", -0.485, 0.258, scale=0.80, origin=(-0.5, 0), col=CREAM_HI, bold=True, colorize=False)

    _add_modal_txt("WHAT HAPPENED", -0.485, 0.185, scale=0.64, origin=(-0.5, 0), col=MUTED_INK, bold=True, colorize=False)
    cap_w = chr(10).join(textwrap.wrap(caption, width=62)[:3])
    _add_modal_txt(cap_w, -0.485, 0.130, scale=0.70, origin=(-0.5, 0), col=INK_DARK, colorize=False)

    _add_modal_txt("EFFECT", -0.485, 0.010, scale=0.64, origin=(-0.5, 0), col=MUTED_INK, bold=True, colorize=False)
    _add_modal_box(0.98, 0.11, 0.0, -0.065, z=0.010, fill=color.rgba32(255, 253, 246, 242))
    eff_w = chr(10).join(textwrap.wrap(eff_s, width=60)[:2])
    _add_modal_txt(eff_w, 0.0, -0.065, scale=0.74, origin=(0, 0), col=INK_DARK, bold=True, colorize=True)

    _add_modal_btn(f"{btn_s} [Enter]", "__CE_OK__", 0.0, -0.205, 0.56, 0.068, primary=True)
    LATEST_STATE["modal_tokens"] = []
    LATEST_STATE["modal_meta"] = {"id": "city_event", "blocking": bool(blocking), "enter_val": "__CE_OK__"}
    modal_root.enabled = True


def close_setup_modal(choice=None):
    setup_modal_root.enabled = False
    was_waiting = LATEST_STATE.get("waiting_setup", False)
    LATEST_STATE["waiting_setup"] = False
    if choice in ("system", "own"):
        LATEST_STATE["dice_mode"] = choice
    if was_waiting and choice in ("system", "own"):
        ANS_Q.put(choice)


def open_setup_modal(info_dict=None):
    info = info_dict or {}
    diff = str(info.get("difficulty") or DIFF_CHOICE).title()
    sd = info.get("seed") or SEED
    if info.get("path_pending"):
        # 0.7.5: the path is chosen in character creation, next; don't name one before the player picks it
        setup_info_txt.text = f"Difficulty: {diff}   ·   Seed #{sd}   ·   Path: you pick it next"
    else:
        pnm = _no_bang(info.get("path_name") or PATH_CHOICE.title())
        setup_info_txt.text = f"Path: {pnm}   ·   Difficulty: {diff}   ·   Seed #{sd}"
    setup_sys_btn.on_click = Func(close_setup_modal, "system")
    setup_own_btn.on_click = Func(close_setup_modal, "own")
    LATEST_STATE["waiting_setup"] = True
    setup_modal_root.enabled = True


def close_stat_sheet():
    stat_sheet_root.enabled = False


def open_stat_sheet(seat_name="You"):
    tooltip_root.enabled = False
    herald_tooltip_root.enabled = False
    try:
        ss = gp.stat_sheet(seat_name) if hasattr(gp, "stat_sheet") else None
    except Exception:
        ss = None

    if not ss:
        players = LATEST_STATE.get("players") or SEASON_PLAYERS or []
        target_p = None
        for q in players:
            if (seat_name == "You" and getattr(q, "human", False)) or q.name == seat_name:
                target_p = q
                break
        if target_p is None and players:
            target_p = players[-1]
        if target_p is None:
            return
        m = target_p.meters(LATEST_STATE["data"], LATEST_STATE["prices"], LATEST_STATE["deeds_by_id"]) if LATEST_STATE.get("prices") else {"bankroll": 0, "clout": 0, "credentials": 0, "joy": 20, "net_worth": target_p.cash}
        ss = {
            "name": "You" if getattr(target_p, "human", False) else target_p.name,
            "tier": target_p.tier,
            "job": target_p.path["titles"][target_p.tier - 1],
            "cash": target_p.cash,
            "net_worth": m["net_worth"],
            "pos": target_p.pos % BOARD_N,
            "space_name": SPACE_BY_IDX[target_p.pos % BOARD_N]["name"],
            "housing": gp.HOUSE_NAME[target_p.housing_idx] if hasattr(gp, "HOUSE_NAME") else "Room",
            "meters": m,
            "promo_targets": {},
            "week_deltas": {},
            "items": [],
            "deeds": list(target_p.deeds.keys()),
            "holdings": dict(getattr(target_p, "portfolio", {})),
            "hand_count": len(target_p.hand),
            "news_effect": {"summary": ""},
            "last_plays": [],
        }

    wt_ss = WINDOW_TEXT_061.get("stat_sheet") or {}
    LATEST_STATE["stat_seat"] = seat_name
    for st_tab in ss_seat_tabs:
        is_sel = (st_tab["who"] == seat_name) or (seat_name == "You" and st_tab["who"] == "You")
        st_tab["btn"].texture = UI_KIT_TEX.get("play_normal" if is_sel else "panel_small")
        st_tab["btn"].on_click = lambda w=st_tab["who"]: open_stat_sheet(w)

    title_tmpl = wt_ss.get("title") or "{name} · Tier {tier} {job}"
    ss_title_txt.text = _no_bang(title_tmpl.format(name=ss.get("name", seat_name), tier=ss.get("tier", 1), job=ss.get("job", "")))
    _hc = int(ss.get("hand_count", 0) or 0)
    try:                                   # r2 (Dexter: "7 cards in hand" with more on the table): count what is shown
        if str(seat_name) == "You" and tray_entries:
            _hc = max(_hc, len(tray_entries))
    except Exception:
        pass
    ss_hand_txt.text = _no_bang((wt_ss.get("hand_count") or "{count} cards in hand").format(count=_hc))
    pos_i = ss.get("pos")
    if pos_i is not None and (int(pos_i) % BOARD_N) in SPACE_BY_IDX:
        _sp_m = SPACE_BY_IDX[int(pos_i) % BOARD_N]
        loc_s = f"@ #{int(pos_i) % BOARD_N:02d} {_sp_m['short']}"
    else:
        loc_s = f"@ {ss.get('space_name', 'Crosstown')}"
    sub_s = f"{loc_s}  ·  Cash {_fmt_money(ss.get('cash', 0))}  ·  Net Worth {_fmt_money(ss.get('net_worth', 0))}  ·  {ss.get('housing', '')}"
    _apply_rich_text(ss_sub_txt, sub_s, base_color=INK_DARK, colorize=True)

    secs = wt_ss.get("sections") or ["METERS", "GEAR & HOLDINGS", "LAST 3 PLAYS"]
    ss_sec1_hd.text = secs[0]
    ss_sec2_hd.text = secs[1]
    ss_sec3_hd.text = secs[2]

    m_vals = ss.get("meters") or {}
    w_dlts = ss.get("week_deltas") or {}
    pt = ss.get("promo_targets") or {}
    for mk, row in ss_meter_rows.items():
        val = max(0, min(100, int(m_vals.get(mk, 0))))
        dlt = int(w_dlts.get(mk, 0) or 0)
        tgt = pt.get(mk) if mk in ("clout", "credentials") else None
        tgt_s = f" / {tgt}" if tgt else ""
        row["lbl"].text = f"{row['label']}: {val}{tgt_s}"
        if dlt > 0:
            row["delta"].text = f"+{dlt} wk"
            row["delta"].color = color.rgb32(15, 118, 110)
        elif dlt < 0:
            row["delta"].text = f"{dlt} wk"
            row["delta"].color = color.rgb32(190, 24, 93)
        else:
            row["delta"].text = "--"
            row["delta"].color = MUTED_INK
        row["bar"].scale_x = max(0.002, 0.540 * (val / 100.0))
        if tgt and 0 < int(tgt) <= 100:
            row["tick"].x = -0.580 + 0.540 * (int(tgt) / 100.0)
            row["tick"].enabled = True
        else:
            row["tick"].enabled = False

    if pt and pt.get("next_tier"):
        lock_s = f" (Opens Wk {pt['open_week']})" if pt.get("gate_locked") else ""
        # r2: in words a new player can follow (was "Next: T2 Editor · Clout 20 · Cred 15 · DC 12")
        lock_s = f" (from week {pt['open_week']})" if pt.get("gate_locked") else ""
        ss_promo_txt.text = (f"Next job: {pt.get('next_job', '')}. Needs Clout {pt.get('clout', 0)}, "
                             f"Credentials {pt.get('credentials', 0)}, roll {pt.get('interview_dc', 10)}+{lock_s}")
        ss_promo_txt.scale = 0.62
        try:
            _w16 = ss_promo_txt.width * 0.62           # keep it inside the left panel, whatever the job is called
            if _w16 > 0.585:
                ss_promo_txt.scale = 0.62 * 0.585 / _w16
        except Exception:
            pass
    else:
        ss_promo_txt.text = "Top career tier reached."

    # Section 2: Owned gear, deeds, subscriptions, holdings + active Herald effect
    gear_lines = []
    it_names = [
        (it.get("label") or it.get("name") or it.get("id") or "") if isinstance(it, dict) else str(it)
        for it in (ss.get("items") or [])
    ]
    it_names = [x for x in it_names if x]
    if it_names:
        gear_lines.extend(textwrap.wrap("Gear: " + ", ".join(it_names), width=46)[:2])
    subs = [
        (s_it.get("name") or s_it.get("id") or "") if isinstance(s_it, dict) else str(s_it)
        for s_it in (ss.get("subscriptions") or [])
    ]
    subs = [x for x in subs if x]
    if subs:
        gear_lines.append("Plans: " + ", ".join(subs))
    deeds = [
        (d_it.get("name") or d_it.get("id") or "") if isinstance(d_it, dict) else str(d_it)
        for d_it in (ss.get("deeds") or [])
    ]
    deeds = [x for x in deeds if x]
    if deeds:
        gear_lines.extend(textwrap.wrap("Deeds: " + ", ".join(deeds), width=46)[:2])
    # 0.7.16 r2 (Dexter: the starter item was not listed): the item chosen at the start leads the list
    try:
        _who_obj = gp.PLAY.get("me") if str(seat_name) == "You" else None
        _sg = (getattr(_who_obj, "starter_gear_item", None) or {}).get("name") if _who_obj is not None else None
        if _sg:
            gear_lines.insert(0, f"Starter item: {_sg}")
    except Exception:
        pass
    holds = ss.get("holdings") or {}
    h_bits = [f"{qty} {tk}" for tk, qty in holds.items() if qty]
    if h_bits:
        # r2 (Michael: "stock market stuff is not updated"): the shares with what they are worth at today's prices
        try:
            _prs = gp.PLAY.get("prices") or {}
            _val = sum(int(q) * float(_prs.get(t, 0)) for t, q in holds.items() if q)
            gear_lines.append("Stocks: " + ", ".join(h_bits) + (f", worth ${_val:,.0f} today" if _val else ""))
        except Exception:
            gear_lines.append("Stocks: " + ", ".join(h_bits))
    if not gear_lines:
        gear_lines = [wt_ss.get("no_items") or "No gear or stocks yet."]
    _apply_rich_text(ss_gear_txt, chr(10).join(gear_lines[:5]), base_color=INK_DARK, colorize=False)

    ne = (ss.get("news_effect") or {}).get("summary") or ""
    ne_line = ne if ne else (wt_ss.get("news_none") or "No active Herald effect.")
    _apply_rich_text(ss_news_txt, chr(10).join(textwrap.wrap(f"Herald: {ne_line}", width=46)[:2]), base_color=MUTED_INK, colorize=True)

    # Section 3: Last 3 plays
    plays = list(ss.get("last_plays") or [])
    if plays:
        p_lines = []
        for pl in plays[-3:]:
            wk_p = pl.get("week", "")
            nm_p = pl.get("name") or pl.get("card_id") or "Play"
            act_p = str(pl.get("act") or "").lower()
            cid_p = str(pl.get("card_id") or "")
            cost_p = pl.get("cost") or ""
            eff_p = pl.get("effect_text") or pl.get("caption") or ""
            if eff_p == "worked":
                if act_p == "promise" or cid_p.startswith(("pr_", "coach_")):
                    eff_p = _describe_promise_fallback_061(cid_p, nm_p)
                elif act_p == "milestone" or cid_p.startswith("ms_"):
                    eff_p = "Dream step"
                elif act_p == "item":
                    eff_p = "Item used"
                elif act_p == "move":
                    eff_p = "Board move"
            line = f"Wk {wk_p} · {nm_p}" + (f" · {cost_p}" if cost_p else "") + (f" · {eff_p}" if eff_p else "")
            p_lines.append(wrap_lines_0716(_no_bang(line), 88, 2))
        _apply_rich_text(ss_plays_txt, chr(10).join(p_lines), base_color=INK_DARK, colorize=True)
    else:
        ss_plays_txt.text = wt_ss.get("no_plays") or "No plays recorded yet."

    ss_close_txt.text = f"{wt_ss.get('close_button') or 'Close'}"
    ss_close_btn.on_click = close_stat_sheet
    stat_sheet_root.enabled = True


def close_help_modal():
    play_sfx("ui_click")
    help_modal_root.enabled = False


def open_help_modal():
    wt_h = WINDOW_TEXT_061.get("help") or {}
    help_title_txt.text = _no_bang(wt_h.get("title") or "How Crosstown Works")
    secs = list(wt_h.get("sections") or [])
    for idx_h, (hhd, hbd) in enumerate(help_sec_widgets):
        if idx_h < len(secs):
            sc = secs[idx_h]
            hhd.text = _no_bang(sc.get("heading", ""))
            raw_lines = list((sc.get("lines") or [])[:3])
            if idx_h == 2 and len(raw_lines) >= 2 and "U:" not in " ".join(raw_lines):
                raw_lines[1] = raw_lines[1].replace("Tab: toggle stat sheet.", "Tab: your Stats. U: mute SFX.")
            lines = [textwrap.shorten(_no_bang(ln), width=78, placeholder="...") for ln in raw_lines]
            _apply_rich_text(hbd, chr(10).join(lines), base_color=INK_DARK, colorize=False)
        else:
            hhd.text = hbd.text = ""
    help_close_txt.text = f"{_no_bang(wt_h.get('close_button') or 'Back to Crosstown')}"
    help_close_btn.on_click = close_help_modal
    help_modal_root.enabled = True


stats_btn.on_click = lambda: (play_sfx("ui_click"), open_stat_sheet("You"))
help_btn.on_click = lambda: (play_sfx("ui_click"), open_help_modal())
for _mw_key, _mw_obj in meter_widgets.items():
    _mw_obj["btn"].on_click = Func(open_stat_sheet, "You")
for _sw_obj in seat_chip_widgets:
    _sw_obj["btn"].on_click = Func(open_stat_sheet, _sw_obj["who"])
for _rb_i, _rname in enumerate(("Tanner Vance", "Sloane Mercer", "Devon Cho")):
    rivals_row_btns[_rb_i].on_click = Func(open_stat_sheet, _rname)


def close_eow_modal(send_ans=True):
    was_blocking = bool(LATEST_STATE.get("eow_blocking"))
    eow_modal_root.enabled = False
    LATEST_STATE["waiting_eow"] = False
    LATEST_STATE["eow_blocking"] = False
    if send_ans and was_blocking:
        ANS_Q.put(None)


EOW_HELD_0716 = {}          # week -> {ticker: shares} at that week's close, for "up $40 this week" on shares held


def open_eow_modal(eow_payload, blocking=True):
    wt_eow = WINDOW_TEXT_061.get("end_of_week") or {}
    wk = int(eow_payload.get("week", 1) or 1)
    secs = wt_eow.get("sections") or ["ROZ'S LINE", "THIS WEEK'S NUMBERS", "NEXT"]
    eow_title_txt.text = _no_bang((wt_eow.get("title") or "Week {week} Closed").format(week=wk)).upper()
    _me_eow = getattr(gp.PLAY.get("me"), "name", "You")
    _t81 = gp.PLAY.get("table")
    eow_sec1_hd.text = secs[0]
    eow_sec2_hd.text = secs[1]
    eow_sec3_hd.text = secs[2]

    # hand play: three narrow lines cut Roz in mid-sentence while half the window stood empty
    _roz16 = re.sub(r"([.!?)])?\s{2,}", lambda m: (m.group(1) or ".") + " ", _no_bang(eow_payload.get("roz_line") or f"Week {wk} settles across Crosstown.").strip())
    roz_wrap = wrap_lines_0716(_roz16, 98, 3)
    _apply_rich_text(eow_roz_txt, roz_wrap, base_color=INK_DARK, colorize=True)

    cash_v = float(eow_payload.get("cash", 0.0) or 0.0)
    cdlt = float(eow_payload.get("cash_delta", 0.0) or 0.0)
    cd_str = f"+${cdlt:,.0f}" if cdlt >= 0 else f"-${-cdlt:,.0f}"
    cash_row = _no_bang((wt_eow.get("cash_row") or "Cash {cash} ({delta})").format(cash=_fmt_money(cash_v), delta=cd_str))
    raw_rent = str(eow_payload.get("rent_str") or "$0").strip()
    if raw_rent.startswith("$") and raw_rent[1:].replace(",", "").isdigit():
        rent_row = _no_bang((wt_eow.get("rent_due_row") or "Rent paid: -{rent}").format(rent=raw_rent))
    else:
        rent_row = _no_bang(raw_rent if raw_rent.lower().startswith("rent") else f"Rent: {raw_rent}")
    hrs_row = _no_bang((wt_eow.get("hours_row") or "Hours spent: {spent} / {max}h").format(
        spent=int(eow_payload.get("hours_spent", 0)),
        max=int(eow_payload.get("hours_max", 48)),
    ))
    nw_row = f"Net Worth: {_fmt_money(eow_payload.get('net_worth', 0.0))}"
    hl_raw = str(eow_payload.get("herald_line") or "").strip()
    if hl_raw.upper().startswith("HERALD:"):
        hl_raw = hl_raw[7:].strip()
    # 0.7.16 r2 (hand play as a 12-year-old; Michael: "stock market stuff is not updated"): the week's numbers in
    # plain words, with the shares and the regular/overtime hours that the window left out.
    hl_raw = hl_raw.rstrip(" |").replace(" | ", ": ")
    hl_row = f"Herald: {_no_bang(hl_raw)}" if hl_raw else ""
    m_rent = re.match(r"^Rent:\s*Schedule\s*(\$[0-9,]+)/mo\s*\(due Wk (\d+)\)", rent_row)
    if m_rent:
        rent_row = (f"Rent: {m_rent.group(1)}, paid this week" if int(m_rent.group(2)) == wk
                    else f"Rent: {m_rent.group(1)} a month, next due in week {m_rent.group(2)}")
    try:
        _sp = int(eow_payload.get("hours_spent", 0))
        _reg = int(LATEST_STATE.get("hours") or 0)
        if _reg > 0:
            hrs_row = (f"Hours worked: {_sp} ({_sp - _reg} of them overtime, which adds Burnout)" if _sp > _reg
                       else f"Hours worked: {_sp} of your {_reg}")
    except Exception:
        pass
    # r2: on a rent week some $200 more than the rent left the purse and no window said for what
    bills_row = ""
    try:
        _bl = dict(getattr(gp.PLAY.get("me"), "sunday_bills16", None) or {})
        _out = [f"{k} ${-v:,}" for k, v in _bl.items() if v < 0]
        _in = [f"{k} ${v:,}" for k, v in _bl.items() if v > 0]
        # one row each: joined up, a rent week ran past two lines and lost what Sunday paid you
        bills_row = chr(10).join(x for x in (
            wrap_lines_0716("Sunday's bills: " + ", ".join(_out), 98, 3) if _out else "",
            wrap_lines_0716("Sunday paid you: " + ", ".join(_in), 98, 2) if _in else "") if x)
    except Exception:
        bills_row = ""
    stock_row = ""
    try:
        _me = gp.PLAY.get("me")
        _pr = gp.PLAY.get("prices") or {}
        _pv = gp.PLAY.get("prices_prev") or {}
        _held = {t: int(q) for t, q in (getattr(_me, "portfolio", {}) or {}).items() if int(q) > 0}
        if _held:
            _now = sum(q * float(_pr.get(t, 0)) for t, q in _held.items())
            # only shares you already held last Sunday can have gained or lost this week (shares bought this
            # week were bought at this week's price)
            _old = EOW_HELD_0716.get((_me_eow, wk - 1)) or {}
            _d = sum(min(q, int(_old.get(t, 0))) * (float(_pr.get(t, 0)) - float(_pv.get(t, _pr.get(t, 0))))
                     for t, q in _held.items())
            _mv = (f" (up ${_d:,.0f} this week)" if _d > 0.5 else (f" (down ${-_d:,.0f} this week)" if _d < -0.5 else ""))
            stock_row = "Stocks: " + ", ".join(f"{q} {t}" for t, q in _held.items()) + f", worth ${_now:,.0f}{_mv}"
        EOW_HELD_0716[(_me_eow, wk)] = dict(_held)
    except Exception:
        stock_row = ""
    _debt16 = float(getattr(gp.PLAY.get("me"), "debt", 0) or 0)
    nw_row = (f"Everything you own: {_fmt_money(eow_payload.get('net_worth', 0.0))}"
              + (f", after ${_debt16:,.0f} of debt" if _debt16 > 0 else ""))
    # r2 (Dexter; hand play): Roz tells the rivals' promotions and never yours
    promo_row = ""
    try:
        for _ev in (gp.PLAY.get("week_events_by_week") or {}).get(wk, {}).get(getattr(gp.PLAY.get("me"), "name", "You"), []) or []:
            if _ev.get("type") == "promo":
                promo_row = f"Your promotion: Tier {_ev.get('tier')}, {_ev.get('job')}"
    except Exception:
        promo_row = ""
    # 0.7.17: the 401k's Sunday line and what Auto-Invest did on Monday
    r17_row = ""
    try:
        if gp.R17 is not None:
            _ls17 = gp.R17.sunday_lines(gp.PLAY.get("me"))
            r17_row = chr(10).join(wrap_lines_0716(x, 98, 2) for x in _ls17 if x)
    except Exception:
        r17_row = ""
    num_lines = (([promo_row] if promo_row else []) + [cash_row] + ([bills_row] if bills_row else [])
                 + ([] if bills_row and "rent $" in bills_row else [rent_row]) + [hrs_row] + ([wrap_lines_0716(stock_row, 98, 2)] if stock_row else []) + ([r17_row] if r17_row else []) + [nw_row]
                 + ([wrap_lines_0716(hl_row, 98, 2)] if hl_row else []))
    _apply_rich_text(eow_nums_txt, chr(10).join(num_lines), base_color=INK_DARK, colorize=True)

    eow_stat_txt.text = _no_bang(wt_eow.get("stat_sheet_button") or "Stat Sheet")
    eow_stat_btn.on_click = Func(open_stat_sheet, "You")

    is_fin = bool(eow_payload.get("is_final"))
    if is_fin:
        c_lbl = wt_eow.get("finish_season_button") or "Read Final Herald"
    else:
        c_lbl = (wt_eow.get("continue_button") or "Start Week {next_week}").format(next_week=wk + 1)
        if eow_payload.get("may_end"):
            c_lbl = "See What Happens"       # Dexter: "Start Week 15" was a promise the game did not keep
    if _t81 is not None:                                    # everybody reads their own week, one after the other
        _left = [q for q in _t81.people() if not getattr(q, "burnout_lost", False)]
        _i = next((i for i, q in enumerate(_left) if q.name == _me_eow), len(_left))
        if _i + 1 < len(_left):
            c_lbl = f"Next: {_left[_i + 1].name.split()[0]}"
    eow_cont_txt.text = f"{_no_bang(c_lbl)}"
    eow_cont_btn.on_click = Func(close_eow_modal, True)

    LATEST_STATE["waiting_eow"] = True
    LATEST_STATE["eow_blocking"] = bool(blocking)
    eow_modal_root.enabled = True


def _format_rival_event_caption(who_short, ev):
    wt_r = (WINDOW_TEXT_061.get("rival_turn_captions") or {}).get("templates") or {}
    et = str(ev.get("type") or "")
    raw_cap = _no_bang(str(ev.get("caption") or ""))
    if raw_cap:                                      # 0.8.0 r2 (PC-Ops): "Sloane landed on Market Pulse: You rolled 2" was Sloane's roll
        raw_cap = re.sub(r"\bYou rolled\b", f"{who_short} rolled", raw_cap)
        return wrap_lines_0716(raw_cap, 62, 2)
    if et == "move":
        t = wt_r.get("move") or "{name} walked to {space}."
        return wrap_lines_0716(_no_bang(t.format(name=who_short, roll=ev.get("roll", "?"), space=ev.get("space", "Crosstown"))), 62, 2)
    if et == "shortcut":
        t = wt_r.get("shortcut") or "{name} cut across Crosstown Station to {space}."
        return wrap_lines_0716(_no_bang(t.format(name=who_short, space=ev.get("space", "Crosstown"))), 62, 2)
    if et == "card":
        t = wt_r.get("card_played") or "{name} played {card} ({effect_short})."
        return wrap_lines_0716(_no_bang(t.format(name=who_short, card=ev.get("name", "Card"), effect_short=ev.get("effect_text", "resolved"))), 62, 2)
    if et == "promo":
        t = wt_r.get("promoted") or "{name} promoted to Tier {tier}: {job}."
        return wrap_lines_0716(_no_bang(t.format(name=who_short, tier=ev.get("tier", ""), job=ev.get("job", ""))), 62, 2)
    return f"{who_short} took a turn in Crosstown."


def _show_rival_replay_step(step_info):
    who = step_info["who"]
    short_nm = who.split()[0]
    ev = step_info["ev"]
    wk = RIVAL_REPLAY_STATE["week"]
    rival_replay_dot.color = RIVAL_COL.get(who, BRASS_HI)
    hdr_tmpl = (WINDOW_TEXT_061.get("rival_turn_captions") or {}).get("banner_title") or "{name}'s Turn"
    rival_replay_hd.text = f"{_no_bang(hdr_tmpl.format(name=short_nm)).upper()} · WEEK {wk}"
    cap = _format_rival_event_caption(short_nm, ev)
    _apply_rich_text(rival_replay_cap, cap, base_color=INK_DARK, bold=True, colorize=True)
    rival_replay_spd_txt.text = f"Speed: {TURN_SPEED_MODE}"
    skip_w = (WINDOW_TEXT_061.get("rival_turn_captions") or {}).get("skip_button") or "Skip"
    rival_replay_skip_txt.text = f"{skip_w}"
    CAM["active_who"] = who

    et = str(ev.get("type") or "")
    if et == "card":
        cid = str(ev.get("card_id") or "")
        cname = str(ev.get("name") or cid or "Card")
        act_ev = str(ev.get("act") or "perk")
        c_meta = _lookup_card_meta(cid, cname, act_ev)
        c_dict = dict(c_meta) if c_meta else {}
        c_dict["id"] = cid or c_dict.get("id", "")
        c_dict["name"] = cname or c_dict.get("name") or cid
        c_dict["type"] = act_ev or c_dict.get("type") or "perk"
        if not c_dict.get("rarity"):
            if act_ev in ("promise", "milestone"):
                c_dict["rarity"] = "heart"
            elif act_ev == "clutter":
                c_dict["rarity"] = "clutter"
            elif act_ev == "signature" or cid.startswith("sig_"):
                c_dict["rarity"] = "signature"
            elif cid.startswith(("st_", "shift_", "study_", "rest_", "hustle_", "network_", "reckless_", "s_")):
                c_dict["rarity"] = "starter"
            else:
                c_dict["rarity"] = "common"

        raw_ch = ev.get("cost_hours")
        if raw_ch is None:
            _m_ch = re.search(r"(\d+)\s*h\b", str(ev.get("cost") or ""))
            ch_val = int(_m_ch.group(1)) if _m_ch else int(c_dict.get("hours", 0) or 0)
        else:
            ch_val = int(raw_ch or 0)
        cc_val = int(ev.get("cost_cash", 0) or 0)
        if not cc_val and isinstance(c_dict.get("cash"), (int, float)) and c_dict["cash"] < 0:
            cc_val = max(0, -int(c_dict["cash"]))
        eff_s = ev.get("effect_text") or ev.get("cost") or ""
        _inf_ev = _card_info_061(cid, cname)
        rules_s = c_dict.get("text") or _inf_ev.get("effect_line") or ev.get("caption") or eff_s
        c_tex, _ = get_or_make_kawaii_card_tex(c_dict, act=act_ev, ch=ch_val, eff_str=eff_s, rules_txt=rules_s, cc=cc_val)
        rival_inset_art.texture = c_tex
        rival_card_inset.enabled = True
        try:                                                     # 0.8.2: the same whole card you see beside your own play window
            import grindline_fullart080 as _fa82
            _f_tx, _f_ratio = _fa82.texture(c_dict, act_ev, cname)
            rival_inset_art.texture = _f_tx
            rival_inset_art.scale = (0.330 * _f_ratio, 0.330)
        except Exception as _f_exc:
            print(f"[grindline3d] rival's whole card: {_f_exc}")
        _raw_cost_s = str(ev.get("cost") or "").strip()
        if cc_val > 0 and _raw_cost_s:
            _cost_disp = re.sub(r"(?<![+-])\$(\d)", r"-$\1", _raw_cost_s)
        elif _raw_cost_s:
            _cost_disp = _raw_cost_s
        else:
            _cost_disp = f"{ch_val}h" + (f", -${cc_val:,}" if cc_val > 0 else "")
        rival_replay_sub.text = _no_bang(f"Card played · {_cost_disp} · {ev.get('effect_text', '')}")
    elif et == "roll":
        rival_inset_art.texture = make_die_face_tex(ev.get("roll", 1))
        rival_card_inset.enabled = True
        rival_replay_sub.text = f"Commute roll: {ev.get('roll', '?')}"
    else:
        rival_card_inset.enabled = False
        rival_replay_sub.text = _no_bang(ev.get("effect_short") or ev.get("item") or ev.get("space") or "")

    # Sync token movement for move / shortcut events
    if et == "move" and who in standees:
        path = list(ev.get("path") or [])
        if path:
            RIVAL_REPLAY_STATE["walk_path"] = [int(x) % BOARD_N for x in path]
            RIVAL_REPLAY_STATE["walk_i"] = 0
            LATEST_STATE["rival_hold_pos"][who] = int(path[0]) % BOARD_N
            standees[who].walk_to_square(int(path[0]) % BOARD_N)
        elif ev.get("to_sq") is not None:
            to_sq = int(ev["to_sq"]) % BOARD_N
            LATEST_STATE["rival_hold_pos"][who] = to_sq
            standees[who].walk_to_square(to_sq)
    elif et == "shortcut" and who in standees and ev.get("to_sq") is not None:
        to_sq = int(ev["to_sq"]) % BOARD_N
        from_sq = int(ev.get("from_sq", standees[who].pos_idx)) % BOARD_N
        LATEST_STATE["rival_hold_pos"][who] = to_sq
        standees[who].hop_to_square(to_sq, from_sq=from_sq)


def skip_rival_replay():
    if not RIVAL_REPLAY_STATE.get("active"):
        return
    RIVAL_REPLAY_STATE["active"] = False
    RIVAL_REPLAY_STATE["walk_path"] = []
    LATEST_STATE["rivals_held"] = False
    CAM["active_who"] = "You"
    for _wr in WALK_HIGHLIGHT_RINGS:
        _wr.enabled = False
    rival_card_inset.enabled = False
    rival_replay_root.enabled = False
    refresh_board_and_hud(jump=True)
    eow = RIVAL_REPLAY_STATE.get("eow_payload")
    blk = bool(RIVAL_REPLAY_STATE.get("blocking", True))
    if eow:
        open_eow_modal(eow, blocking=blk)


def start_rival_replay(week, rival_queues, eow_payload, st_lines, b_audit, blocking=True):
    steps = []
    for rname, evs in (rival_queues or []):
        for ev in evs:
            steps.append({"who": rname, "ev": ev})
    if (not steps) or (TURN_SPEED_MODE == "Instant" and blocking):
        LATEST_STATE["rivals_held"] = False
        CAM["active_who"] = "You"
        refresh_board_and_hud(jump=(TURN_SPEED_MODE == "Instant"))
        if eow_payload:
            open_eow_modal(eow_payload, blocking=blocking)
        return

    RIVAL_REPLAY_STATE.update({
        "active": True,
        "blocking": bool(blocking),
        "week": int(week),
        "steps": steps,
        "idx": 0,
        "walk_path": [],
        "walk_i": 0,
        "next_t": time.time() + (0.85 if TURN_SPEED_MODE == "1x" else 0.42),
        "eow_payload": eow_payload,
        "st_lines": st_lines,
        "b_audit": b_audit,
    })
    rival_replay_spd_btn.on_click = Func(cycle_turn_speed, None)
    rival_replay_skip_btn.on_click = skip_rival_replay
    _show_rival_replay_step(steps[0])
    rival_replay_root.enabled = True


_PILE_GROUP_ORDER = [
    ("CLUTTER & BURNOUT", 0),
    ("COUNTERS & RIVAL", 1),
    ("MOVEMENT", 2),
    ("SIGNATURE & PERKS", 3),
    ("CORE & WORK", 4),
]


def _classify_pile_card(card):
    ctype = str(card.get("type") or "work").lower()
    cid = str(card.get("id") or "").lower()
    if ctype == "clutter" or any(k in cid for k in ("burnout", "hangry", "late", "exhaust")):
        return 0, "CLUTTER & BURNOUT"
    if ctype == "rival":
        return 1, "COUNTERS & RIVAL"
    if ctype == "move":
        return 2, "MOVEMENT"
    if ctype in ("signature", "perk", "reckless", "item", "shop"):
        return 3, "SIGNATURE & PERKS"
    return 4, "CORE & WORK"


def _summarize_pile_sorted(pile):
    """Build grouped, alphabetically sorted card inventory rows with ZERO RNG calls and ZERO draw-order exposure."""
    counts = {}
    for c in (pile or ()):
        if not isinstance(c, dict):
            continue
        g_idx, g_name = _classify_pile_card(c)
        cid = str(c.get("id") or "")
        cname = str(c.get("name") or cid or "Card")
        ch = int(c.get("hours") or 0)
        cc = max(0, -int(c.get("cash") or 0))
        aim = str(c.get("aim") or "")
        key = (g_idx, g_name, cname.lower(), cname, cid.lower(), cid, ch, cc, aim)
        counts[key] = counts.get(key, 0) + 1

    grouped = {}
    for key, qty in counts.items():
        g_idx, g_name, _nm_l, cname, _id_l, cid, ch, cc, aim = key
        bits = []
        if ch:
            bits.append(f"{ch}h")
        if cc:
            bits.append(f"${cc}")
        if g_idx == 1 and aim:
            bits.append("Counter" if aim == "counter" else aim.title())
        tag = f" ({', '.join(bits)})" if bits else ""
        row_txt = textwrap.shorten(f"  {qty}x {cname}{tag}", width=41, placeholder="...")
        grouped.setdefault((g_idx, g_name), []).append((cname.lower(), cid.lower(), row_txt))

    lines = []
    for g_key in sorted(grouped.keys()):
        _idx, g_name = g_key
        rows = sorted(grouped[g_key], key=lambda x: (x[0], x[1], x[2]))
        total_g = sum(
            qty for k, qty in counts.items()
            if k[0] == _idx
        )
        lines.append(f"[{g_name} · {total_g}]")
        for _a, _b, rtxt in rows:
            lines.append(rtxt)
    return lines, len(pile or ()), len(counts)


def cycle_turn_speed(target=None):
    global TURN_SPEED_MODE
    modes = ("1x", "2x", "Instant")
    if target in modes:
        TURN_SPEED_MODE = target
    else:
        idx = modes.index(TURN_SPEED_MODE) if TURN_SPEED_MODE in modes else 0
        TURN_SPEED_MODE = modes[(idx + 1) % len(modes)]
    speed_txt.text = f"Speed: {TURN_SPEED_MODE}"
    if TURN_SPEED_MODE == "Instant":
        speed_btn.color = color.rgb32(221, 214, 254)
        for _st in standees.values():
            _st.curr_u = _st.goal_u
            _st._apply_u(_st.curr_u, walking=False)
        if HERALD_ANIM["active"] and herald_paper_root.enabled:
            herald_paper_root.position = (0, 0, -0.11)
            herald_paper_root.rotation_z = 0
            HERALD_ANIM["active"] = False
        if CUTIN_ANIM["active"] and cutin_root.enabled:
            cutin_root.scale = 1.0
            CUTIN_ANIM["active"] = False
    elif TURN_SPEED_MODE == "2x":
        speed_btn.color = color.rgb32(187, 247, 208)
    else:
        speed_btn.color = color.rgb32(254, 243, 199)
    if not ANY_SHOT:
        show_action_toast(f"Turn Speed: {TURN_SPEED_MODE}", 1.4)


speed_btn.on_click = Func(cycle_turn_speed, None)
if TURN_SPEED_MODE != "1x":
    cycle_turn_speed(TURN_SPEED_MODE)


def _refresh_rivals_card():
    wk = max(1, int(LATEST_STATE.get("week") or 1))
    rivals_summary_title.text = f"WHAT RIVALS DID · WEEK {wk}"
    rows = list(LATEST_STATE.get("rival_summary") or [])
    if not rows:
        fallback_rows = []
        for q in (LATEST_STATE.get("players") or SEASON_PLAYERS or []):
            if getattr(q, "human", False):
                continue
            sp_nm = SPACE_BY_IDX[int(getattr(q, "pos", 0)) % BOARD_N]["short"]
            fallback_rows.append((q.name, f"{q.name.split()[0]}: Opening moves around {sp_nm}."))
        rows = fallback_rows
    for i in range(len(rivals_row_txts)):
        if i < len(rows):
            who_nm, line = rows[i]
            rivals_row_dots[i].color = RIVAL_COL.get(who_nm, BRASS_HI)
            rivals_row_dots[i].enabled = True
            set_fitted_0716(rivals_row_txts[i], str(line), 53)
            rivals_row_txts[i].enabled = True
        else:
            rivals_row_dots[i].enabled = False
            rivals_row_txts[i].enabled = False
    rivals_txt.text = "Rivals: On" if RIVALS_CARD_OPEN else "Rivals"
    rivals_btn.color = color.rgb32(186, 230, 253) if RIVALS_CARD_OPEN else color.rgb32(224, 242, 254)


def set_rivals_card_open(open_flag=None, user_action=False):
    global RIVALS_CARD_OPEN, RIVALS_USER_PINNED
    if open_flag is None:
        RIVALS_CARD_OPEN = not RIVALS_CARD_OPEN
    else:
        RIVALS_CARD_OPEN = bool(open_flag)
    if user_action:
        RIVALS_USER_PINNED = RIVALS_CARD_OPEN
    _refresh_rivals_card()
    rivals_summary_root.enabled = RIVALS_CARD_OPEN
    rivals_txt.text = "Rivals: On" if RIVALS_CARD_OPEN else "Rivals"
    rivals_btn.color = color.rgb32(186, 230, 253) if RIVALS_CARD_OPEN else color.rgb32(224, 242, 254)


rivals_btn.on_click = Func(set_rivals_card_open, None, True)


def open_pile_modal(kind=None, page=0):
    me = gp.PLAY.get("me")
    if me is None:
        return
    if kind is None:
        kind = PILE_VIEW_STATE.get("kind", "deck")
    kind = kind if kind in ("deck", "discard", "hand") else "deck"

    if kind == "deck":
        pile = list(getattr(me, "deck", []))
        title = "DRAW PILE INVENTORY"
        note = "Sorted alphabetically by group · Draw order intentionally hidden"
    elif kind == "discard":
        pile = list(getattr(me, "discard", []))
        title = "DISCARD PILE INVENTORY"
        note = "Sorted alphabetically by group · Already played or discarded this cycle"
    else:
        pile = list(getattr(me, "hand", []))
        title = "CURRENT HAND INVENTORY"
        note = "Sorted alphabetically by group · Mirrors cards currently held"

    lines, total_cards, uniq_cards = _summarize_pile_sorted(pile)
    per_col = 13
    per_page = per_col * 2
    total_pages = max(1, (len(lines) + per_page - 1) // per_page) if lines else 1
    page = max(0, min(int(page or 0), total_pages - 1))
    PILE_VIEW_STATE["kind"] = kind
    PILE_VIEW_STATE["page"] = page

    if lines:
        sl = lines[page * per_page:(page + 1) * per_page]
        left_lines = sl[:per_col]
        right_lines = sl[per_col:per_page]
    else:
        left_lines = ["(Empty — 0 cards in this pile right now.)"]
        right_lines = []

    pile_title_txt.text = f"{title} ({total_cards} cards · {uniq_cards} distinct)"
    pg_str = f" · Page {page + 1}/{total_pages}" if total_pages > 1 else ""
    pile_sub_txt.text = f"{note}{pg_str}"
    pile_col_left.text = chr(10).join(left_lines)
    pile_col_right.text = chr(10).join(right_lines)

    deck_n = len(getattr(me, "deck", []))
    disc_n = len(getattr(me, "discard", []))
    hand_n = len(getattr(me, "hand", []))
    pile_tab_deck_txt.text = f"Draw Pile ({deck_n})"
    pile_tab_disc_txt.text = f"Discard ({disc_n})"
    pile_tab_hand_txt.text = f"Hand ({hand_n})"
    pile_tab_deck_btn.texture = UI_KIT_TEX.get("play_normal" if kind == "deck" else "panel_small")
    pile_tab_disc_btn.texture = UI_KIT_TEX.get("play_normal" if kind == "discard" else "panel_small")
    pile_tab_hand_btn.texture = UI_KIT_TEX.get("play_normal" if kind == "hand" else "panel_small")

    has_prev = page > 0
    has_next = (page + 1) < total_pages
    pile_prev_btn.enabled = pile_prev_txt.enabled = has_prev
    pile_next_btn.enabled = pile_next_txt.enabled = has_next

    set_highlighted_card(None)
    tooltip_root.enabled = False
    herald_tooltip_root.enabled = False
    pile_modal_root.enabled = True


def close_pile_modal():
    pile_modal_root.enabled = False


deck_pile_btn.on_click = Func(open_pile_modal, "deck", 0)
deck_count_btn.on_click = Func(open_pile_modal, "deck", 0)
discard_count_btn.on_click = Func(open_pile_modal, "discard", 0)
pile_tab_deck_btn.on_click = Func(open_pile_modal, "deck", 0)
pile_tab_disc_btn.on_click = Func(open_pile_modal, "discard", 0)
pile_tab_hand_btn.on_click = Func(open_pile_modal, "hand", 0)
pile_prev_btn.on_click = Func(lambda: open_pile_modal(PILE_VIEW_STATE["kind"], PILE_VIEW_STATE["page"] - 1))
pile_next_btn.on_click = Func(lambda: open_pile_modal(PILE_VIEW_STATE["kind"], PILE_VIEW_STATE["page"] + 1))
pile_close_btn.on_click = close_pile_modal


def _extract_heart_finale(heart_obj, money):
    """Read Heart ending shape and lines cleanly with ZERO side-effects and ZERO RNG calls."""
    if not heart_obj:
        return None
    e = heart_obj.d["ending"]
    total = sum(heart_obj.close.values())
    band = "broke" if money < 2000 else "steady" if money < 15000 else "comfortable" if money < 40000 else "rich"
    ms = int(getattr(heart_obj, "milestone", 0))
    f = set(getattr(heart_obj, "flags", []))
    if "followed_sam" in f or "walked_out" in f:
        shape = "The Long Way Home"
    elif ms == 2 and "stayed_one_more" in f:
        shape = "Almost"
    elif band == "rich" and total >= 12 and ms >= 2:
        shape = "Rich and Loved"
    elif total >= 15 and ms >= 2:
        shape = "The Full Table"
    elif ms == 3 and band != "broke":
        shape = "The One Who Did It"
    elif band in ("rich", "comfortable") and total < 3 and ms <= 1:
        shape = "The Corner Office, Alone"
    elif band in ("broke", "steady") and total >= 10:
        shape = "The Good Neighbor"
    else:
        shape = "The Grind"
    sh = next((s for s in e["shapes"] if s["title"] == shape), {"title": shape, "line": ""})
    amb = getattr(heart_obj, "amb", None)
    dream_line = f"{amb['name']}: {amb['ending_line'][str(ms)]}" if amb else ""
    mb = e["money_bands"][band]
    money_line = mb.split(": ", 1)[1] if ": " in mb else mb
    cast_lines = []
    for cid, c in heart_obj.cast.items():
        v = heart_obj.close[cid]
        key = max((int(k) for k in c["ending"] if int(k) <= v), default=min(int(k) for k in c["ending"]))
        cast_lines.append(heart_obj._names_in(c["ending"][str(key)]))
    mem_lines = [
        heart_obj._names_in(e["memory_lines"][x])
        for x in heart_obj.flags
        if x in e["memory_lines"] and not (x == "cosigned" and "cosign_settled" not in heart_obj.flags)
    ][:2]
    return {
        "shape": shape,
        "shape_line": sh.get("line", "").replace("Twenty-four weeks", f"{int(LATEST_STATE.get('week') or 24)} weeks"),
        "milestones": ms,
        "dream_line": dream_line,
        "money_line": money_line,
        "cast_lines": cast_lines,
        "mem_lines": mem_lines,
    }


_FINALE_WORDS = {                                        # Shakespeare, grindline_brink-and-last-page_words_SHK_v1.json
    "buttons": {"new": "Play Again", "same": "Same Town Again", "quit": "Quit to Desktop"},
    "how_won": {"Four-Meter Finish": "Money, Clout, Study and Joy, all at the top at once.",
                "Early Retirement": "The Loft, no debt, plenty put by, and happy about it.",
                "Corner Office": "The top job, the name to go with it, and the money.",
                "Polymath": "Top marks in {tracks} subjects, and a life besides.",
                "Market Singularity": "A fortune in shares, and one very good week."}}


def _tie_words(tie, my_name):
    """r2: two got there on the same Sunday. One line for the last page, in Shakespeare's words; "" when you were not in it."""
    rows = (tie or {}).get("rows") or []
    if len(rows) < 2 or my_name not in [r[0] for r in rows]:
        return ""
    win = rows[0]
    you = win[0] == my_name
    other = max(rows[1:], key=lambda r: (-r[1], r[2])) if you else win
    who, (_n, week_w, money_w), (_m, week_l, money_l) = str(other[0]).split()[0], win, (other if you else next(r for r in rows if r[0] == my_name))
    if tie.get("brink_first") and week_w < week_l:
        return f"{who} got there too, but you were On the Brink first." if you else f"You got there too, but {who} was On the Brink first."
    n = int(round(money_w - money_l))
    end = f"{'You' if you else who} had ${n:,} more, not counting keepsakes." if n >= 1 else f"{'Your' if you else who + chr(39) + 's'} four meters were better."
    return (f"You and {who} got there the same week. " + end)


def _paint_finale_page(res, me, nw, prices, deeds_by_id, district, win_wk, win_name, heart):
    """0.7.17 (Dexter): the last page is painted as one picture: who you became, the people, then who won. If anything
    is missing the old page stays, so a season always gets an ending."""
    old = [finale_ear_l_txt, finale_ear_r_txt, finale_mast_txt, finale_date_l_txt, finale_dist_txt, finale_date_r_txt,
           finale_kicker_txt, finale_head_txt, finale_deck_txt, finale_byline_txt, finale_story_txt, finale_box1_hd,
           finale_standings_txt, finale_box2_hd, finale_roz_txt, finale_ctse_txt]
    try:
        import grindline_finale_page as _fp
        data = LATEST_STATE.get("data") or gp.PLAY.get("data") or DATA
        seats = []
        for q in (LATEST_STATE.get("players") or SEASON_PLAYERS or []):
            m = q.meters(data, prices, deeds_by_id)               # Gandor 12-22: the same numbers as the top bar ...
            jk = max(0, q.meters(data, prices, deeds_by_id, include_legacy=True)["joy"] - m["joy"])     # ... and the keepsakes beside them
            job = ""
            try:
                job = q.path["titles"][q.tier - 1]
            except Exception:
                pass
            seats.append(dict(name=str(q.name).split()[0], you=q is me, job=job, worth=q.net_worth(prices, deeds_by_id, include_legacy=True),
                              meters=[m["bankroll"], m["clout"], m["credentials"], m["joy"]], joy_keep=int(jk)))
        cash, stocks = float(me.cash), float(me.portfolio_value(prices))
        keep = float(sum(v for k, v in me.legacy_tiles if k == "cash")); debt = float(me.debt)
        k401 = float(gp.R17.net_worth(me)) if gp.R17 is not None else 0.0
        rest = nw - cash - stocks - keep - k401 + debt
        parts = [("cash", cash)] + [(n, v) for n, v in (("stocks", stocks), ("401k", k401), ("home and property", rest), ("keepsakes", keep), ("debt", -debt)) if abs(v) >= 1]
        how = str((res or {}).get("win_cond") or "")
        why = ""
        n_tr = int(((data.get("win_conditions") or {}).get("polymath") or {}).get("min_tracks") or 3)
        how_line = str(_FINALE_WORDS["how_won"].get(how, how)).replace("{tracks}", {2: "two", 3: "three", 4: "four"}.get(n_tr, str(n_tr)))
        you = bool(win_name) and me is not None and win_name == me.name
        part = (lambda k: gp.R17.get(k) if gp.R17 is not None else None)
        story18, fin18 = part("story"), part("finish")                                # 0.7.18: how the story came out, and the weeks after the win
        gp.PLAY["player_name"] = str(LATEST_STATE.get("player_display_name") or "You")
        lines18 = story18.last_page() if story18 is not None else []
        two18 = fin18.last_page(int(getattr(gp.HEART, "milestone", 0) or 0) >= 3) if fin18 is not None else None
        why = _tie_words(gp.PLAY.get("tie"), me.name if me is not None else "")
        h = heart or {"shape": how or "The Season Is Over", "shape_line": "Every receipt tells the story."}
        im = _fp.paint(dict(week=win_wk, weeks=int((LATEST_STATE.get("mode") or {}).get("weeks") or 0), district=district,
                            shape=h["shape"], shape_line=h.get("shape_line") or "", dream=h.get("dream_line"), people=list(h.get("cast_lines") or []) + lines18[1:], story=(lines18 or [None])[0],
                            memory=None if lines18 else (h.get("mem_lines") or [None])[0], headline=(two18 or {}).get("headline"), under=(two18 or {}).get("under"),
                            now=int(LATEST_STATE.get("week") or win_wk) if two18 else win_wk, money_line=h.get("money_line"), winner=win_name, win_how=how_line, win_why=why,
                            you_won=you, reader=(str(me.name).split()[0] if gp.PLAY.get("table") is not None and me is not None else None), worth=nw, worth_parts=parts, seats=seats))
        finale_sheet_ent.texture = Texture(im)
        for t in old:
            t.enabled = False
        for e in FINALE_CELLS_0716:                  # hand play, week 22: the old table of numbers lay on top of the new page
            destroy(e)
        FINALE_CELLS_0716.clear()
    except Exception as exc:
        print("[finale page] kept the old page:", repr(exc))
        for t in old:
            t.enabled = True


def show_herald_finale(res, preview_mode=False):
    clear_modal_ui()
    close_pile_modal()
    set_highlighted_card(None)
    me = gp.PLAY.get("me")
    if me is None and (LATEST_STATE.get("players") or SEASON_PLAYERS):
        cands_me = [q for q in (LATEST_STATE.get("players") or SEASON_PLAYERS) if getattr(q, "human", False)]
        me = cands_me[0] if cands_me else (LATEST_STATE.get("players") or SEASON_PLAYERS)[-1]
    prices = LATEST_STATE.get("prices") or {}
    deeds_by_id = LATEST_STATE.get("deeds_by_id") or {}
    nw = me.net_worth(prices, deeds_by_id, include_legacy=True) if me is not None else 0.0

    # Match accent band to winner / player district
    win_name = (res or {}).get("winner")
    win_player = None
    for q in (LATEST_STATE.get("players") or SEASON_PLAYERS or []):
        if win_name and q.name == win_name:
            win_player = q
            break
    dist_player = win_player or me
    dist_idx = int(getattr(dist_player, "pos", 0)) % BOARD_N if dist_player is not None else 0
    district = SPACE_BY_IDX[dist_idx]["district"]
    finale_sheet_ent.texture = make_finale_broadsheet_tex(district)

    win_wk = int((res or {}).get("win_week") or LATEST_STATE.get("week") or 24)
    act_num = min(4, 1 + (max(1, win_wk) - 1) // 6)
    _md_f = LATEST_STATE.get("mode")
    if _md_f:
        import grindline_modes as _gm_f
        act_num = _gm_f.act_of(_md_f, win_wk)
    finale_date_l_txt.text = f"WEEK {win_wk} · ACT {act_num}"
    finale_dist_txt.text = f"{district.upper()} EDITION"
    finale_date_r_txt.text = f"SEED #{SEED} · PRICE: ONE SMILE OR $2"

    if win_name:
        win_cond = str((res or {}).get("win_cond") or "Finish").upper()
        claim_v = "CLAIM" if win_name.upper() == "YOU" else "CLAIMS"
        finale_kicker_txt.text = f"CROSSTOWN SPECIAL EDITION · {win_cond} VICTORY"
        headline = f"{win_name.upper()} {claim_v} CROSSTOWN IN WEEK {win_wk}"
    else:
        finale_kicker_txt.text = (
            "CROSSTOWN SPECIAL EDITION · SEASON FINALE CHRONICLE"
            if not preview_mode else
            "CROSSTOWN SPECIAL EDITION · SUNDAY FINALE PREVIEW"
        )
        headline = f"WEEK {win_wk} EDITION — EVERY RECEIPT TELLS THE STORY"
    set_fitted_0716(finale_head_txt, headline, 54)

    heart_info = _extract_heart_finale(getattr(gp, "HEART", None), nw)
    if heart_info:
        dek = f"Life Shape: {heart_info['shape']}  ·  Dream: {heart_info['milestones']}/3  ·  Your Net Worth: ${nw:,.0f}"
    else:
        dek = f"Season Standings Sealed  ·  Your Net Worth: ${nw:,.0f}"
    set_fitted_0716(finale_deck_txt, dek, 82)
    finale_byline_txt.text = f"BY THE HERALD DESK · REPORTED FROM {district.upper()}, CROSSTOWN"

    story_paras = []
    if win_name:
        story_paras.extend(_finale_why_0716(win_name, str((res or {}).get("win_cond") or ""), win_wk))
    else:
        _n_f = int((LATEST_STATE.get("mode") or {}).get("weeks") or 24) or win_wk
        story_paras.append(f"{_n_f} weeks across Crosstown closed with ledgers stamped and lights on along the avenue.")
    if heart_info:
        if heart_info["shape_line"]:
            story_paras.append(f"{heart_info['shape'].upper()}: {heart_info['shape_line']}")
        if heart_info["dream_line"]:
            story_paras.append(heart_info["dream_line"])
        if heart_info["money_line"]:
            story_paras.append(heart_info["money_line"])
        if heart_info["cast_lines"]:
            story_paras.append(heart_info["cast_lines"][0])
        if gp.R17 is not None and gp.R17.get("story") is not None:
            story_paras.extend(gp.R17.get("story").last_page()[:1])
        for mline in heart_info["mem_lines"][:1]:
            story_paras.append(f"* {mline}")

    wrapped_story = []
    for para in story_paras:
        _w16 = textwrap.wrap(para, width=66) or [""]
        if len(wrapped_story) + len(_w16) <= 13:            # a paragraph goes in whole or not at all
            wrapped_story.extend(_w16)
    finale_story_txt.scale = 0.72
    finale_story_txt.text = chr(10).join(wrapped_story)

    st_lines = list(LATEST_STATE.get("standings_lines") or [])
    compact_st = []
    for i_st, sl in enumerate(st_lines):
        if i_st == 0 and "|" in sl:
            compact_st.append(sl.split("|", 1)[1].strip())
        else:
            compact_st.append(sl.strip())
    finale_standings_txt.scale = 0.62
    finale_standings_txt.text = "" if _finale_table_0716(compact_st) else (chr(10).join(compact_st[:5]) or "Standings sealed.")

    roz_bits = []
    for _hl in list(LATEST_STATE.get("herald_lines") or [])[:1]:
        roz_bits.append(_hl)
    for _tl in list(LATEST_STATE.get("ticker_lines") or [])[-1:]:
        roz_bits.append(_tl)
    if not roz_bits:
        roz_bits.append("Roz Tuttle on the Sunday desk: Crosstown remembers every errand, every late shift, every kept promise.")
    wrapped_roz = []
    for rb in roz_bits:
        wrapped_roz.append(wrap_lines_0716(str(rb).replace(" | ", ": "), 44, 3 if len(roz_bits) == 1 else 2))
    finale_roz_txt.text = chr(10).join(wrapped_roz)

    stock_bits = []
    for s_obj in (LATEST_STATE.get("data", DATA).get("stocks") or []):
        tk = s_obj.get("ticker") or s_obj.get("id")
        if tk and tk in prices:
            stock_bits.append(f"{tk} ${prices[tk]:,.0f}")
    if not stock_bits and prices:
        for tk, pv in list(prices.items())[:5]:
            stock_bits.append(f"{tk} ${pv:,.0f}")
    ctse_line = "CTSE CLOSING TAPE:  " + ("   ·   ".join(stock_bits) if stock_bits else "EXCHANGE CLOSED")
    finale_ctse_txt.position = (-0.594, -0.214, -0.02)
    set_fitted_0716(finale_ctse_txt, ctse_line, 86)

    _paint_finale_page(res, me, nw, prices, deeds_by_id, district, win_wk, win_name, heart_info)
    finale_new_btn.on_click = Func(restart_season, None)
    finale_same_btn.on_click = Func(restart_season, SEED)
    finale_quit_btn.on_click = application.quit
    tooltip_root.enabled = False
    herald_tooltip_root.enabled = False
    finale_root.enabled = True


FINALE_CELLS_0716 = []
WIN_WHY_0716 = {
    "Four-Meter Finish": "That takes Bankroll, Clout, Credentials and Joy all full in the same week.",
    "Early Retirement": "That takes a full Bankroll, a lot of Joy, no debt, and the Harborline Loft paid for.",
    "Corner Office": "That takes a Tier 6 job, top Clout, and a high Bankroll and Joy.",
    "Polymath": "That takes full Credentials, three study tracks, and a high Bankroll and Joy.",
    "Market Singularity": "That takes a fortune in stocks, cashed in on a boom week.",
}


def _finale_why_0716(win_name, win_cond, win_wk):
    """Hand play, week 18: the season ended on "crossed the tape via Early Retirement" with no word on what that is or
    how close the player had been."""
    you = win_name.upper() == "YOU"
    nice = win_cond or "the best season"
    out = [f"{'You win' if you else win_name + ' wins'} the season in week {win_wk} with {nice}. "
           + next((v for k, v in WIN_WHY_0716.items() if k.lower().replace("-", " ") in nice.lower().replace("-", " ")), "")]
    if not you:
        try:
            import grindline_ui076 as _u76
            mine = next((x for x in _u76._rows() if x.get("is_you")), None)
            if mine:
                b = _u76._badge_words(mine.get("badge"))
                out.append(f"You were {mine['pct']}% of the way to {mine['label']}" + (f" ({b})." if b else "."))
        except Exception:
            pass
    return [x.strip() for x in out]


def _finale_table_0716(rows):
    """The final standings in real columns: they were one text with spaces, so no number stood under its heading."""
    for e in FINALE_CELLS_0716:
        destroy(e)
    FINALE_CELLS_0716.clear()
    got = []
    for ln in rows:
        m = re.match(r"^(.+?)\s+(\d)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(-?\$?-?[\d,]+)\s*$", str(ln))
        if m:
            got.append(m.groups())
    if not got:
        return False
    xs = (0.122, 0.262, 0.330, 0.392, 0.448, 0.504, 0.592)
    heads = ("", "Tier", "Bankroll", "Clout", "Cred", "Joy", "Cash")

    def cell(t, x, y, right, sc, col):
        FINALE_CELLS_0716.append(Text(str(t), parent=finale_root, position=(x, y, -0.02), origin=(0.5 if right else -0.5, 0),
                                      scale=sc, color=col))
    for x, h in zip(xs, heads):
        cell(h, x, 0.072, h != "", 0.54, MUTED_INK)
    for i, g_ in enumerate(got[:5]):
        y = 0.048 - i * (0.024 if len(got) <= 4 else 0.0195)
        cash = str(g_[6]).replace("$", "")
        for j, (x, v) in enumerate(zip(xs, g_[:6] + ((f"-${cash[1:]}" if cash.startswith("-") else f"${cash}"),))):
            cell(v, x, y, j > 0, 0.64, INK_DARK)
    return True


def _drain_queue(q_obj):
    while True:
        try:
            q_obj.get_nowait()
        except Exception:
            break


def restart_season(new_seed=None):
    """Launch a clean fresh season from the Finale without restarting the Python/Ursina process."""
    global SEED, WORKER_THREAD, bot_done_printed, RIVALS_CARD_OPEN, RIVALS_USER_PINNED
    if WORKER_THREAD is not None and WORKER_THREAD is not threading.current_thread():
        try:
            WORKER_THREAD.join(timeout=0.5)
        except Exception:
            pass

    old_seed = int(SEED)
    if new_seed is not None:
        SEED = int(new_seed)
    else:
        nxt_seed = ((old_seed * 1103515245 + int(time.time() * 1000) + 12345) % 999999) + 1
        if nxt_seed == old_seed:
            nxt_seed = (nxt_seed % 999999) + 1
        SEED = nxt_seed

    _drain_queue(REQ_Q)
    _drain_queue(ANS_Q)

    gp.ticker_open = _ORIG_GP_HOOKS["ticker_open"]
    gp.human_pick = _ORIG_GP_HOOKS["human_pick"]
    gp.ticker_close = _ORIG_GP_HOOKS["ticker_close"]
    gp.say = _ORIG_GP_HOOKS["say"]
    gp.PLAY.clear()
    gp.HEART = None
    gp.SHOP = None
    gp.DECK = None
    gp.NEWS = None
    gp.SYS062 = None
    gp.DESK = None
    gp.SQUARES = None
    gp.PROPERTY = None
    gp.TRAVELLERS = None
    gp.LOTTERY = None
    for _seen in ((globals().get("UI073_STATE") or {}).get("seen_bumps"), (globals().get("UI075_STATE") or {}).get("seen")):
        if _seen is not None:
            _seen.clear()                    # weeks start again: last season's bumps and rents are not these

    SEASON_PLAYERS.clear()
    SAY_BUFFER.clear()
    RIVAL_WEEK_START.clear()
    RIVAL_SUMMARY_LINES.clear()
    bot_done_printed = False
    RIVALS_CARD_OPEN = False
    RIVALS_USER_PINNED = None
    rivals_summary_root.enabled = False
    PILE_VIEW_STATE.update({"kind": "deck", "page": 0})
    METER_ANIM.clear()
    ANIM_WALK_STATE["active"] = False
    ROLL_ANIM_STATE["active"] = False
    RIVAL_REPLAY_STATE["active"] = False
    for _wr in WALK_HIGHLIGHT_RINGS:
        _wr.enabled = False

    LATEST_STATE.update({
        "week": 1, "players": [], "data": DATA, "prices": {}, "deeds_by_id": {},
        "hours": 40, "hours_spent": 0, "max_spendable": 48, "shift_pay": 145,
        "ticker_lines": [], "standings_lines": [], "badge_audit_line": "",
        "herald_lines": [], "herald_entries": [], "herald_eff": {}, "herald_counters_owned": [],
        "waiting_pick": False, "waiting_modal": False, "waiting_herald": False, "herald_blocking": False,
        "waiting_cutin": False, "cutin_blocking": False, "cutin_tokens": [], "cutin_meta": {},
        "shot_herald_tip": False, "modal_tokens": [], "modal_meta": {},
        "candidates": [], "done": False, "result": None,
        "week_open_meters": None, "week_open_num": 0, "pending_play_snap": None,
        "last_bot_incoming": None, "last_bot_barnaby": None, "last_counter_slam": None,
        "barnaby_outcome_toast": None, "week_rival_aims": {}, "rival_summary": [],
        "dice_mode": DICE_CHOICE or ("system" if BOT_WEEKS is not None else "system"),
        "waiting_setup": False, "waiting_eow": False, "eow_blocking": False,
        "rival_hold_pos": {}, "rivals_held": False,
        "waiting_city_event": False, "city_event_blocking": False,
        "heart_text_input": "", "heart_text_active": False, "stat_seat": "You",
    })

    for _fl in deed_flags.values():
        _fl.enabled = False
    for _st in standees.values():
        _st.hop_active = False
        _st.pos_idx = 0
        _st.curr_u = _st.goal_u = SPACE_BY_IDX[0]["u_rad"]
        _st.badge.enabled = False
        _st._apply_u(_st.curr_u, walking=False)

    clear_hand_ui()
    clear_modal_ui()
    clear_cutin_ui()
    close_pile_modal()
    close_stat_sheet()
    close_help_modal()
    eow_modal_root.enabled = False
    setup_modal_root.enabled = False
    rival_replay_root.enabled = False
    roll_banner_root.enabled = False
    herald_paper_root.enabled = False
    finale_root.enabled = False
    tooltip_root.enabled = False
    herald_tooltip_root.enabled = False
    toast_root.enabled = False

    hud_title.text = f"GRINDLINE · WK 1 · S{SEED}"
    WORKER_THREAD = threading.Thread(target=_engine_worker_guarded, daemon=True)
    WORKER_THREAD.start()


def _snapshot_player_for_toast(p):
    """Read-only snapshot (0 RNG calls) before playing a card so we can announce exact deltas after resolution."""
    if not p or not LATEST_STATE.get("prices") or not LATEST_STATE.get("deeds_by_id"):
        return None
    m = p.meters(LATEST_STATE["data"], LATEST_STATE["prices"], LATEST_STATE["deeds_by_id"])
    return {
        "cash": float(p.cash),
        "hours_spent": int(LATEST_STATE.get("hours_spent", 0)),
        "clout": int(m["clout"]),
        "cred": int(m["credentials"]),
        "joy": int(m["joy"]),
        "clutter": int(p.count_clutter()),
    }


def _emit_post_play_toast(p):
    snap_old = LATEST_STATE.get("pending_play_snap")
    if not snap_old or not p or not LATEST_STATE.get("prices"):
        return
    LATEST_STATE["pending_play_snap"] = None
    cname, ch_est = snap_old.get("card_name", "Card"), snap_old.get("ch", 0)
    m = p.meters(LATEST_STATE["data"], LATEST_STATE["prices"], LATEST_STATE["deeds_by_id"])
    dcash = int(round(p.cash - snap_old["cash"]))
    dclt  = int(m["clout"] - snap_old["clout"])
    dcrd  = int(m["credentials"] - snap_old["cred"])
    djoy  = int(m["joy"] - snap_old["joy"])
    dclut = int(p.count_clutter() - snap_old["clutter"])
    dh    = int(LATEST_STATE.get("hours_spent", snap_old["hours_spent"] + ch_est) - snap_old["hours_spent"])
    bits = []
    if dh > 0:
        bits.append(f"-{dh}h")
    if dcash != 0:
        bits.append(f"+${dcash:,}" if dcash > 0 else f"-${-dcash:,}")
    k80 = int((getattr(p, "k401", None) or {}).get("you_total", 0) or 0) - int(snap_old.get("k401", 0) or 0)
    if k80 > 0 and dcash > 0:                                 # Oracle, week 4: the card said +$224 and $217 came
        bits[-1] += f" after ${k80:,} into your 401k"
    if dclt != 0:
        bits.append(f"Clout {dclt:+d}")
    if dcrd != 0:
        bits.append(f"Cred {dcrd:+d}")
    if djoy != 0:
        bits.append(f"Joy {djoy:+d}")
    if dclut < 0:
        bits.append(f"Shredded {-dclut}")
    elif dclut > 0:
        bits.append(f"+{dclut} Clutter")
    summary = " · ".join(bits) if bits else "Resolved."
    if dcash >= 150:
        play_sfx("payday", min_interval=0.15)
    if "CLEAN_HUD" in globals() and CLEAN_HUD is not None:
        CLEAN_HUD.spawn_deltas(cash=dcash, joy=djoy, clout=dclt, cred=dcrd, x=0.0, y=0.12)
    _ov80 = ""
    if gp.RL.on() is not None and gp.RL.on().new080:                      # 0.8.0 (Oracle): points over the top were paid in cash without a word
        _e80, _w80 = gp.RL.on().take_over()
        _ov80 = ". " + " and ".join(f"{n} {dict(joy='Joy', clout='Clout', cred='Cred')[k]}" for k, n in _e80.items()) + " didn't fit, so you got cash instead" if _w80 else ""
    show_action_toast(f"Played {cname}: {summary}{_ov80}", 4.2 if _ov80 else 3.2)


def choose_candidate(cand):
    if cand is not None:
        me_p = gp.PLAY.get("me")
        _, idx, act, payload, ch, _ = cand
        card = me_p.hand[idx] if (me_p and idx >= 0 and idx < len(me_p.hand)) else payload
        sn = _snapshot_player_for_toast(me_p) or {}
        sn["card_name"] = card.get("name") or act.title()
        sn["ch"] = ch
        sn["k401"] = (getattr(me_p, "k401", None) or {}).get("you_total", 0) if me_p else 0
        LATEST_STATE["pending_play_snap"] = sn
        play_sfx("card_play", min_interval=0.04)
        _hb = int(LATEST_STATE.get("hours", 40) or 40)
        _hs = int(LATEST_STATE.get("hours_spent", 0) or 0)
        if _hs <= _hb < (_hs + int(ch or 0)):
            play_sfx("overtime_chime", min_interval=0.15)
    else:
        LATEST_STATE["pending_play_snap"] = None
        play_sfx("ui_click")
    LATEST_STATE["waiting_pick"] = False
    clear_hand_ui()
    ANS_Q.put(cand)


def spare_hours_words_0717(spare, lead=True):
    import grindline_ux0713 as _ux
    me_p, wk = gp.PLAY.get("me"), int(LATEST_STATE.get("week", 1) or 1)
    part = gp.R17.get("projects") if gp.R17 is not None else None
    ap = part.active(me_p) if part is not None and me_p is not None else None
    return _ux.spare_hours_line(spare, idle_cap=getattr(gp.SYS062, "idle_cap", None),
                                extra_shift=getattr(me_p, "extra_shift_week", 0) != wk,
                                project=bool(ap and part.why_not_work(me_p, spare) is None), lead=lead,
                                spent=LATEST_STATE.get("hours_spent"))


def request_end_week(force=False):
    """GEM-15 #4c: Ask 'End with N hours unused?' before wasting regular base hours when playable cards remain!"""
    if not LATEST_STATE["waiting_pick"]:
        return
    hrs = int(LATEST_STATE.get("hours", 40))
    h_spent = int(LATEST_STATE.get("hours_spent", 0))
    unused_base = max(0, hrs - h_spent)
    has_playable_in_base = any(
        e["playable"] and e["act"] != "clutter" and (h_spent + e["ch"] <= hrs)
        for e in tray_entries
    )
    if (not force) and unused_base > 0 and (has_playable_in_base or unused_base >= 4):
        endweek_confirm_title.text = f"End with {unused_base} hours unused?"
        sub_s = ("You can still play a card. " if has_playable_in_base else "") + spare_hours_words_0717(unused_base, lead=False)
        endweek_confirm_sub.scale = 0.92
        endweek_confirm_sub.text = chr(10).join(wrap_to_width_0716(sub_s, 0.68, 0.92))
        endweek_confirm_root.enabled = True
        return
    if (not force) and unused_base > 0 and not endweek_confirm_root.enabled:
        show_action_toast(spare_hours_words_0717(unused_base), 2.6)        # a hint on the way out, no question
    endweek_confirm_root.enabled = False
    choose_candidate(None)


def cancel_end_week_prompt():
    endweek_confirm_root.enabled = False


endweek_yes_btn.on_click = Func(request_end_week, True)
endweek_no_btn.on_click = cancel_end_week_prompt


def _overtime_facts_0717(ch):
    """The numbers the engine will judge this card by (grindline_play keeps them in PLAY["overtime"])."""
    o = gp.PLAY.get("overtime") or {}
    me_p = gp.PLAY.get("me")
    st = getattr(me_p, "gear074", None) or {}
    ear = "earbuds" if getattr(me_p, "_gear074", None) == "sg_earbuds" and not st.get("earbud_block_used") else ""
    return dict(new_total=int(LATEST_STATE.get("hours_spent", 0)) + int(ch), reg_hours=int(LATEST_STATE.get("hours", 28)),
                burnout_cards=int(o.get("cards", 0)), free_hours=int(o.get("free", 0)),
                family_table=bool(getattr(getattr(gp, "G076", None), "family", False))), ear, bool(o.get("off"))


def overtime_burnout_0717(ch):
    import grindline_ux0713 as _ux
    kw, ear, off = _overtime_facts_0717(ch)
    return 0 if (off or ear) else _ux.overtime_burnout(**kw)[1]


def overtime_words_0717(ch):
    import grindline_ux0713 as _ux
    kw, ear, off = _overtime_facts_0717(ch)
    return "Overtime, and no Burnout this week." if off else _ux.overtime_note(blocked=ear, **kw)


def update_hours_bar_and_ghost(preview_ch=0, playable=True):
    """GEM-15 #4a: Update Hours Bar + Ghost Fill preview showing what the highlighted card costs BEFORE playing it!"""
    hs = int(LATEST_STATE.get("hours_spent", 0))
    hb = max(1, int(LATEST_STATE.get("hours", 40)))
    hm = max(hb, int(LATEST_STATE.get("max_spendable", 48)))
    std_frac = BAR_W * 0.833
    ot_frac  = BAR_W * 0.167
    ot_cap   = max(1.0, float(hm - hb))

    if "CLEAN_HUD" in globals() and CLEAN_HUD is not None:
        CLEAN_HUD.update_clock_dial(hs, base_hours=hb, overtime_max=max(0, hm - hb))
    hrs_std.scale_x = max(0.002, std_frac * min(1.0, hs / float(hb)))
    hrs_ot.scale_x  = max(0.001, ot_frac * min(1.0, max(0.0, (hs - hb) / ot_cap)))

    def _x_for_h(h_val):
        if h_val <= hb:
            return BAR_LEFT + std_frac * (max(0.0, float(h_val)) / float(hb))
        return BAR_LEFT + std_frac + ot_frac * min(1.0, (float(h_val) - hb) / ot_cap)

    if preview_ch and preview_ch > 0:
        x0 = _x_for_h(hs)
        x1 = _x_for_h(min(hm, hs + preview_ch))
        gw = max(0.006, x1 - x0)
        hrs_ghost.x = x0
        hrs_ghost.scale_x = gw
        enters_ot = (hs + preview_ch) > hb
        if not playable:
            hrs_ghost.color = color.rgba32(244, 63, 94, 210)
        elif enters_ot:
            hrs_ghost.color = color.rgba32(251, 113, 133, 235)
        else:
            hrs_ghost.color = color.rgba32(253, 224, 71, 235)
        hrs_ghost.enabled = True
        new_tot = hs + preview_ch
        ot_added = max(0, new_tot - max(hb, hs))
        if not playable:
            hrs_txt.text = f"{hs} -> {new_tot} / {hb}h (Needs {preview_ch}h)"
        elif enters_ot:
            b_add = overtime_burnout_0717(preview_ch)         # 0.7.17: one Burnout a card, not one for every two hours
            hrs_txt.text = f"{hs} + {preview_ch} of {hb} hours: overtime, " + (f"+{b_add} Burnout" if b_add else "no Burnout")
        else:
            hrs_txt.text = f"{hs} -> {new_tot} / {hb}h (Cost: {preview_ch}h)"
    else:
        hrs_ghost.enabled = False
        hrs_txt.text = f"Hours: {hs} of {hb} (+{max(0, hm - hb)} overtime)"
    if LATEST_STATE.get("hours_week") != LATEST_STATE.get("week"):
        # 0.7.16 (GEM-613 item 10, NetRunner): before the week's cards are dealt the bar read "0/40h" and then
        # changed to the real figure (28h, 29h...) once the commute and the headline had taken their hours.
        hrs_ghost.enabled = False
        hrs_std.scale_x = 0.002
        hrs_ot.scale_x = 0.001
        hrs_txt.text = "Hours: set after your move"


def set_highlighted_card(slot_i):
    """Select miniature card `slot_i` in tray to inspect it; Play Card CTA button executes it."""
    global HIGHLIGHT_IDX
    if slot_i is None or slot_i < 0 or slot_i >= len(tray_entries):
        HIGHLIGHT_IDX = None
        big_card_root.enabled = False
        for ent in tray_entries:
            ent["btn"].y = ent["base_y"]
            ent["rim"].y = ent["base_y"]
            ent["rim"].color = INK_DARK if ent["playable"] else color.rgb32(120, 124, 138)
        update_hours_bar_and_ghost(0, True)
        return

    prev_slot = HIGHLIGHT_IDX
    HIGHLIGHT_IDX = int(slot_i)
    for k, ent in enumerate(tray_entries):
        lifted = (k == HIGHLIGHT_IDX)
        ny = ent["base_y"] + (0.026 if lifted else 0.0)
        ent["btn"].y = ny
        ent["rim"].y = ny
        ent["rim"].color = BRASS_HI if lifted else (INK_DARK if ent["playable"] else color.rgb32(120, 124, 138))

    sel = tray_entries[HIGHLIGHT_IDX]
    if prev_slot != HIGHLIGHT_IDX and not ANY_SHOT:
        if sel["playable"] and sel["ot"]:
            play_sfx("overtime_chime", min_interval=0.22)
        else:
            play_sfx("card_hover", min_interval=0.045)
    card_obj = sel.get("card") or {}
    c_inf = _card_info_061(card_obj.get("id", ""), sel["name"])
    eff_061 = c_inf.get("effect_line") or sel["eff"]
    # hand play: a starting rare pays half in Act 1 and three quarters in Act 2; the written line kept the full price
    # (Competing Offer Match read "+$600" here, "+$450" in the hand, and paid $450)
    try:
        _pay16 = int(card_obj.get("cash") or 0)
        if _pay16 > 0 and eff_061.count("+$") == 1:
            eff_061 = re.sub(r"\+\$[0-9,]*[0-9]", f"+${_pay16:,}", eff_061)
    except Exception:
        pass
    flav_061 = c_inf.get("flavor") or ""

    big_card_art.texture = sel["tex"]
    big_card_art.color = color.white if sel["playable"] else color.rgb32(205, 208, 218)
    _apply_rich_text(big_title_txt, sel['name'], base_color=INK_DARK, bold=True, colorize=False)
    big_tags_txt.text = _no_bang(sel["tag_line"])

    cost_bits = [f"{sel['ch']}h"]
    if sel.get("cc", 0) > 0:
        cost_bits.append(f"-${sel['cc']:,}")
    # 0.7.16 r2 (hand play; Dexter saw the same on Night Class): the written card lines assume an 8-hour shift, so
    # Closing Shift read "10h" here while the hand card said 8h and the game took 8h. A shift now shows the hours and
    # pay the game will really use; any other card whose written line starts with hours gets its real hours.
    if sel.get("act") == "shift" and sel.get("eff"):
        eff_061 = f"{sel['ch']}h · {sel['eff']}"
    elif eff_061 and re.match(r"^\d+h\b", eff_061):
        eff_061 = re.sub(r"^\d+h\b", f"{sel['ch']}h", eff_061)
    if eff_061 and re.match(r"^\d+h\b", eff_061):
        stats_line = eff_061
    else:
        stats_line = f"Cost: {' · '.join(cost_bits)}" + (f"  ·  {eff_061}" if eff_061 else "")
    # 0.7.17: a long effect goes onto a second line (it ran out of the frame), and is not said twice
    _st_lines = wrap_to_width_0716(stats_line, PLAY_ROOM, 1.08, bold=True)[:3]
    _apply_rich_text(big_stats_txt, chr(10).join(_st_lines), base_color=INK_DARK, bold=True, colorize=True)

    wrapped_rules = chr(10).join(wrap_to_width_0716(" ".join(_no_bang(sel["rules"]).split()), PLAY_ROOM, 1.02)[:4])
    if len(_st_lines) > 1 and " ".join(str(sel["rules"]).split()) in " ".join(_st_lines):
        wrapped_rules = ""
    big_rules_txt.y = 0.104 - 0.036 * max(0, len(_st_lines) - 2)
    _apply_rich_text(big_rules_txt, wrapped_rules, base_color=INK_DARK, colorize=True)

    if flav_061:
        wrapped_flav = chr(10).join(wrap_to_width_0716(f"\"{_no_bang(flav_061)}\"", PLAY_ROOM, 0.92)[:2])
        _apply_rich_text(big_flavor_txt, wrapped_flav, base_color=MUTED_INK, italic=True, colorize=False)
    else:
        big_flavor_txt.text = ""

    if sel["playable"]:
        warn_s = (overtime_words_0717(sel["ch"]) or "Overtime") if sel["ot"] else "Ready to play · Click Play Card"
        _jump16 = jump_note_0716(card_obj)
        if _jump16:
            warn_s = _jump16
        _apply_rich_text(
            big_warn_txt, _play_note(warn_s),
            base_color=color.rgb32(150, 66, 0) if (sel["ot"] or _jump16) else color.rgb32(15, 118, 110),
            colorize=False,
        )
        big_play_btn.texture = UI_KIT_TEX.get("play_normal")
        big_play_btn.color = color.white
        set_fitted_0716(big_play_txt, "Play Card", 21)
        big_play_txt.color = INK_DARK
        big_play_btn.on_click = Func(choose_candidate, sel["cand"])
        big_card_art.on_click = Func(choose_candidate, sel["cand"])
    else:
        rsn_s = _no_bang(sel.get("reason") or "Not playable right now")
        _apply_rich_text(big_warn_txt, _play_note(f"Cannot play: {rsn_s}"), base_color=color.rgb32(190, 24, 93), colorize=False)
        big_play_btn.texture = UI_KIT_TEX.get("end_disabled")
        big_play_btn.color = color.rgb32(215, 220, 230)
        short_rsn = rsn_s.split(":")[0].split("(")[0].strip()
        set_fitted_0716(big_play_txt, short_rsn or "Locked", 21)
        big_play_txt.color = color.rgb32(100, 116, 139)
        big_play_btn.on_click = Func(show_action_toast, f"Cannot play {sel['name']}: {rsn_s}", 2.2)
        big_card_art.on_click = big_play_btn.on_click

    big_card_root.enabled = True
    update_hours_bar_and_ghost(sel["ch"], sel["playable"])


big_close_btn.on_click = lambda: set_highlighted_card(None)      # live lookup: later layers wrap it


def _describe_card_for_ui(p, card, act, payload, ch, cc, shift_pay, playable=True, reason=""):
    """Compute human-readable effect summary, full rules text, and tags without touching any RNG."""
    ctype = str(card.get("type") or act or "shift").lower()
    rar = str(card.get("rarity", "starter" if ctype != "clutter" else "clutter")).title()
    act_num = card.get("act")
    tag_bits = [CARD_TYPE_PALETTE.get(act if act in CARD_TYPE_PALETTE else ctype, CARD_TYPE_PALETTE["perk"])["tag"], rar]
    if act_num:
        tag_bits.append(f"Act {act_num}")

    if act == "shift" or (not playable and ctype == "shift"):
        pay_v = gp.DECK.shift_pay(p, card, shift_pay) if gp.DECK else shift_pay
        eff = f"+${pay_v}"
        rules = card.get("text") or f"Work a {ch}h shift on your {p.path['name']} ladder for +${pay_v} (+1 Clout)."
    elif act == "study" or (not playable and ctype == "study"):
        cr_gain = payload.get("cred", 6) if isinstance(payload, dict) and "cred" in payload else card.get("cred", 6)
        try:                                 # r2 (Dexter; traced in hand play): the Credentials the game really adds
            if playable and isinstance(payload, dict) and "cred" in payload and hasattr(gp, "study_gain_shown"):
                cr_gain = int(gp.study_gain_shown(p, payload))
        except Exception:
            pass
        tr_nm = f" ({payload.get('track')} track)" if isinstance(payload, dict) and payload.get("track") else ""
        eff = f"+{cr_gain} Cred" + (f" -${cc}" if cc > 0 else "")
        rules = (card.get("text") or "Complete a night class step.") + f" Gains +{cr_gain} Credentials{tr_nm}" + (f", tuition ${cc}." if cc else ".")
    elif act == "promise":
        who_nm = gp.HEART.nm(payload["who"]).split(" (")[0] if gp.HEART else "Friend"
        due_wk = payload.get("due", LATEST_STATE["week"])
        eff = f"{who_nm} +Close"
        rules = gp.HEART.label("promise", payload, LATEST_STATE["week"]) if gp.HEART else f"Keep promise '{card.get('name')}' (due Wk {due_wk})."
    elif act == "milestone":
        ms = payload.get("ms", card)
        eff = f"Dream {payload.get('part', 1)}/{payload.get('of', 1)}" if int(payload.get("of", 1) or 1) > 1 else "Dream step"
        rules = gp.HEART.label("milestone", payload, LATEST_STATE["week"]) if gp.HEART else f"Advance your secret Ambition: {ms.get('name', 'Milestone')}."
    elif act == "item" or ctype == "item":
        eff = "USE ITEM"
        rules = gp.SHOP.label(card) if gp.SHOP else (card.get("text") or "Play purchased shop item from your Life Deck.")
    elif act == "clutter" or ctype == "clutter":
        cid = card.get("id", "burnout")
        cp = (gp.DECK.cp.get(cid, {}) if gp.DECK else {})
        eff = f"-${cc} Shred" if cc > 0 else "Shred Self"
        rules = cp.get("play") or ("Sell watch: 1h, shred it, +$20." if cid == "knockoff" else "Spend time or cash to shred this clutter card from your deck.")
    elif ctype == "reckless":
        bc = int(card.get("burnout_cost", 0 if card.get("text") else 1) or 0)
        ca = int(card.get("cash") or (0 if card.get("text") else 240))     # 0.7.17: "+6 hours" said "+$240" on its face
        ebits = ([f"+${ca}" if ca > 0 else f"-${-ca}"] if ca else []) + ([f"+{card['bonus_hours']}h"] if card.get("bonus_hours") else []) \
            + ([f"+{card['clout']} Clout"] if card.get("clout") else [])
        eff = " ".join(ebits[:2] + ([f"+{bc}Burn"] if bc else []))
        rules = card.get("text") or f"Fast cash (+${ca}), but adds {bc} Burnout (-{5*bc} Joy until shredded)."
    else:
        ebits = []
        if card.get("cash", 0) > 0:
            ebits.append(f"+${card['cash']}")
        elif cc > 0 or card.get("cash", 0) < 0:                # 0.8.1, hand play: A Good Hour took $80 and its face didn't say so
            ebits.append(f"-${cc if cc > 0 else -int(card['cash'])}")
        if card.get("clout"):
            ebits.append(f"+{card['clout']} Clout")
        if card.get("joy"):
            ebits.append(f"{card['joy']:+d} Joy")
        if card.get("cred"):
            ebits.append(f"+{card['cred']} Cred")
        if card.get("bonus_hours"):
            ebits.append(f"+{card['bonus_hours']}h")
        if card.get("shred"):
            ebits.append(f"Shred {card['shred']}")
        eff = " ".join(ebits[:2]) or act.upper()
        rules = card.get("text") or f"{card.get('name', act.title())}: {eff}."

    if playable and act in ("study", "rest", "network"):      # 0.7.17, hand play week 13: "+6 Clout" with Clout full paid $60
        try:
            _rl17 = gp.RL.on()
            line17 = gp._full_meter_line(p, act, card, payload) if _rl17 is not None and _rl17.pays_when_full() else None
            if line17:
                pay17 = re.search(r"\$[\d,]+", line17)
                eff = f"+{pay17.group(0)} Full" if pay17 else eff
                st17 = re.search(r"step (\d) of 2 on the (.+?) study", line17)
                if st17 and pay17:
                    eff = f"+{pay17.group(0)} Track {st17.group(1)}/2"
                rules = line17.rstrip(".") + "."
        except Exception as exc:
            print(f"[full meter words] {exc}")
    return eff, rules, "  ·  ".join(tag_bits)


def _explain_unplayable_hand_card(p, card, rem_h, shift_h):
    """GEM-15 #4b: Explain clearly why a hand card is dimmed right now so a first-time player never wonders!"""
    ctype = str(card.get("type", "shift")).lower()
    if ctype == "rival" and card.get("aim") == "counter":
        ch = 0
        reason = "Reaction card — triggers automatically (0h) when a rival aims a card at you."
    elif ctype == "rival":
        ch = int(card.get("hours", 1) or 1)
        if gp.DECK and gp.DECK.S(p).get("aimed_week") == LATEST_STATE["week"]:
            reason = "Limit 1 aimed rival card per week (already aimed one this week)."
        else:
            reason = f"Needs {ch}h (only {rem_h}h left including Overtime)."
    elif ctype == "move":
        ch = int(card.get("hours", 0) or 0)
        reason = "Movement card — played at the start of the week before your commute spin."
    elif ctype == "shift":
        ch = int(gp.DECK.shift_hours(card, shift_h) if gp.DECK else shift_h)
        reason = f"Not enough hours: needs {ch}h ({rem_h}h left incl. Overtime)."
        if gp.HEART and "no_shift" in getattr(gp.HEART, "week_acts", ()):       # r2: 12h left and "needs 8h" read as a lie
            reason = "You are away on your dream this week, so no shifts."
    elif ctype == "study":
        ch = 8
        if p.credentials >= 100:
            reason = "Your Credentials are already full."
        else:
            reason = "One study card a week, and it needs enough hours and money." if rem_h >= 6 else f"Not enough hours ({rem_h}h left)."
    elif ctype == "clutter":
        cid = card.get("id", "burnout")
        cp = (gp.DECK.cp.get(cid, {}) if gp.DECK else {})
        ch = int(cp.get("hours", 1 if cid == "knockoff" else 0) or 0)
        cc = int(cp.get("cash", 0) or 0)
        if cc > p.cash:
            reason = f"Needs ${cc} cash to pay/clear (you have ${p.cash:,.0f})."
        else:
            reason = f"Not enough hours to clear: needs {ch}h ({rem_h}h left)."
    elif ctype == "reckless":
        ch = int(card["hours"] if card.get("hours") is not None else 4) + 4
        reason = f"Not enough hours (needs {ch}h) or clutter ratio too high."
    elif ctype == "rest":
        ch = int(card["hours"] if card.get("hours") is not None else 4)
        reason = f"Not enough hours: needs {ch}h ({rem_h}h left)." if rem_h < ch else "Joy is already 100 with 0 clutter."
    elif ctype == "network":
        ch = int(card["hours"] if card.get("hours") is not None else 4)
        reason = f"Not enough hours: needs {ch}h ({rem_h}h left)." if rem_h < ch else "Not enough hours."
    else:
        ch = int(card["hours"] if card.get("hours") is not None else 4)
        cc = max(0, -int(card.get("cash", 0) or 0))
        reason = ("Needs cash in hand: you owe the bank." if cc <= 0 else f"Needs ${cc} cash.") if cc > p.cash else f"Not enough hours: needs {ch}h ({rem_h}h left)."
    if card.get("tier_jump") and rem_h >= ch and gp.DECK is not None:         # The Poach plays as a perk, whatever its file says
        reason = gp.DECK.jump_needs(p, card) or reason
    return ch, reason


def build_hand_ui(p, candidates, hours, hours_spent, max_spendable, shift_pay):
    """M12 (`GEM-15` #1, #2, #3, #4b): Framed Kawaii Card Tray with Miniature Rack Cards + Dimmed Unplayable Cards + End Week Wing."""
    global end_wk_btn, end_wk_txt
    _emit_post_play_toast(p)
    _w80 = gp.RL.on().take_over()[1] if gp.RL.on() is not None and not LATEST_STATE.get("barnaby_outcome_toast") else ""      # 0.8.0: what did not fit since the last hand, and nobody has said
    if _w80 and not toast_root.enabled:
        show_action_toast(_w80, 4.2)
    elif LATEST_STATE.get("barnaby_outcome_toast") and not toast_root.enabled:
        show_action_toast(LATEST_STATE.pop("barnaby_outcome_toast"), 4.2)
    else:
        LATEST_STATE["barnaby_outcome_toast"] = None
    clear_hand_ui()
    relayout_hud()
    set_dock_expanded(True)
    LATEST_STATE.update({
        "waiting_pick": True,
        "candidates": candidates,
        "hours": hours,
        "hours_spent": hours_spent,
        "max_spendable": max_spendable,
        "shift_pay": shift_pay,
    })

    rem_h = max(0, max_spendable - hours_spent)
    _pdict = getattr(p, "path", None) or {}
    _tier_i = max(0, int(getattr(p, "tier", 1) or 1) - 1)
    _sh_raw = _pdict.get("shift_hours", 8)
    s_hrs = int(_sh_raw[min(len(_sh_raw) - 1, _tier_i)]) if isinstance(_sh_raw, (list, tuple)) and _sh_raw else int(_sh_raw or 8)

    # Map playable candidates by hand index + collect external Heart Promise/Dream cards (`idx == -1`)
    by_hand_idx = {}
    special_cands = []
    for cand in candidates:
        _, idx, act, payload, ch, cc = cand
        if idx >= 0:
            if idx not in by_hand_idx:
                by_hand_idx[idx] = cand
        else:
            special_cands.append(cand)

    # Assemble tray items in stable human-friendly order: playable hand cards, special Promise/Dream cards, then dimmed unplayable hand cards!
    raw_items = []
    if all(c[1] < 0 for c in candidates) and candidates and not getattr(p, "hand", None):
        for cand in candidates[:8]:
            _, idx, act, payload, ch, cc = cand
            raw_items.append((payload, act, payload, ch, cc, True, "", cand))
    else:
        # In `--shot-hand` preview mode `candidates` all have `idx == -1` synthetic cards: preserve them directly!
        is_preview_fan = bool(candidates) and all(c[1] == -1 and c[2] not in ("promise", "milestone") for c in candidates)
        if is_preview_fan:
            for cand in candidates[:8]:
                _, idx, act, payload, ch, cc = cand
                raw_items.append((payload, act, payload, ch, cc, True, "", cand))
        else:
            for h_i, h_card in enumerate(getattr(p, "hand", [])):
                if h_i in by_hand_idx:
                    cand = by_hand_idx[h_i]
                    _, _, act, payload, ch, cc = cand
                    raw_items.append((h_card, act, payload, ch, cc, True, "", cand))
                else:
                    # Check if this card was already played earlier this week (if its id is in discard/used, skip; if still unplayed in hand, show dimmed!)
                    uch, ureason = _explain_unplayable_hand_card(p, h_card, rem_h, s_hrs)
                    if h_card.get("_played_week") == LATEST_STATE["week"]:
                        ureason = "Already played this week"     # 0.7.16 (GEM-613 item 12): it said "Not enough hours"
                    ucc = max(0, -int(h_card.get("cash", 0) or 0))
                    raw_items.append((h_card, str(h_card.get("type", "perk")), h_card, uch, ucc, False, ureason, None))
            for cand in special_cands:
                _, _, act, payload, ch, cc = cand
                p_card = {"id": payload.get("id", act), "name": payload.get("name") or payload.get("ms", {}).get("name", act.title()), "type": act, "rarity": "heart"}
                raw_items.append((p_card, act, payload, ch, cc, True, "", cand))

    # 0.7.16 (GEM-385): every card in hand is drawn. The tray stopped at 8, so a ninth card (a Dream, a promise)
    # was invisible until another card was played. Past 8 the cards sit a little closer together.
    shown = raw_items[:14]
    n = max(1, len(shown))
    left_pad = 0.124 if (CARD_BACK_TEX is not None or gp.PLAY.get("me") is not None) else 0.018
    TRAY_W_NOW = (UI_RIGHT - UI_LEFT) - RIGHT_WING_W - 0.012
    avail_w = TRAY_W_NOW - left_pad - 0.024
    step_x = min(0.146, avail_w / max(1, n))
    card_w = min(0.128, step_x * 0.91)
    card_h = min(0.178, card_w / 0.716)  # True 63:88 miniature card aspect inside the tray!
    start_x = UI_LEFT + left_pad + card_w * 0.5
    base_y = -0.398

    for i, (card, act, payload, ch, cc, playable, reason, cand) in enumerate(shown):
        cname = str(card.get("name") or act.title())
        if act == "reckless" and playable:
            # 0.7.16 r2 (hand play): a reckless card takes its printed hours plus 4 (the engine's own display figure),
            # but the hand, the card window and the overtime warning all used the printed 4h. Margin Gamble read "4h",
            # took 8h and ran into overtime with no warning.
            ch = int(ch) + 4
        eff, rules, tag_line = _describe_card_for_ui(p, card, act, payload, ch, cc, shift_pay, playable=playable, reason=reason)
        tx, _tx_full = get_or_make_kawaii_card_tex(card, act=act, ch=ch, eff_str=eff, rules_txt=rules)
        rack_tx = tx
        if not _tx_full:                      # 0.7.16 r2: a drawn card shows its large-print rack face in the hand
            try:
                rack_tx = get_rack_face_tex_0716(card, act=act, ch=ch, cc=cc)
            except Exception:
                rack_tx = tx
        ot_flag = playable and ((hours_spent + ch) > hours)
        bx = start_x + i * step_x

        rim = Entity(parent=camera.ui, model="quad", scale=(card_w + 0.008, card_h + 0.008),
                     position=(bx, base_y, -0.005),
                     color=INK_DARK if playable else color.rgb32(120, 124, 138), unlit=True)
        btn = Button(text="", parent=camera.ui, model="quad", texture=rack_tx,
                     scale=(card_w, card_h), position=(bx, base_y, -0.01),
                     color=color.white if playable else color.rgb32(148, 152, 166),
                     highlight_color=color.rgb32(255, 252, 235) if playable else color.rgb32(175, 180, 194))

        # Crisp 18px+ miniature top badge (`[1] 8h +$225` or `[4] LOCK`) on 1:1 camera.ui!
        badge_w = card_w * 1.02
        _two_line = playable and len(f"{ch}h " + _no_bang(eff).strip()) > 16 and _no_bang(eff).strip() != "Shred Self"
        badge_bg = Entity(parent=camera.ui, model="quad", scale=(badge_w, 0.046 if _two_line else 0.029),
                          position=(bx, base_y - card_h * 0.5 + (0.023 if _two_line else 0.015), -0.015),
                          color=color.rgba32(28, 22, 20, 236) if playable else color.rgba32(71, 85, 105, 232), unlit=True)
        _b_prefix = f"{ch}h "
        if not playable:
            # 0.7.16 r2 (hand play): "8h LOCK" on a card I had just played told a child nothing. The strip now says
            # what is true: PLAYED, or how many hours it needs.
            if "already played" in str(reason).lower():
                _b_label, _b_scale = "PLAYED", 0.68
            elif "hours" in str(reason).lower():
                _b_label, _b_scale = f"needs {ch}h", 0.66
            else:
                _b_label, _b_scale = "not now", 0.66
        else:
            _eff_clean = _no_bang(eff).strip()
            if _eff_clean == "Shred Self":
                _eff_clean = "Shred"
            _b_full = _b_prefix + _eff_clean
            if len(_b_full) <= 13:
                _b_label, _b_scale = _b_full, 0.68
            elif len(_b_full) <= 16:
                _b_label, _b_scale = _b_full, 0.58
            else:
                # 0.7.4: never cut the effect off with "..."; wrap it onto two lines in a taller badge
                _words = _b_full.split()
                _l1 = ""
                while _words and len((_l1 + " " + _words[0]).strip()) <= max(11, (len(_b_full) + 1) // 2):
                    _l1 = (_l1 + " " + _words.pop(0)).strip()
                _b_label = _l1 + chr(10) + " ".join(_words) if _words else _l1
                _b_scale = 0.52
        badge_col = (color.rgb32(251, 146, 60) if ot_flag else BRASS_HI) if playable else color.rgb32(226, 232, 240)
        badge_txt = Text(_b_label, parent=camera.ui,
                         position=(bx, base_y - card_h * 0.5 + (0.023 if _two_line else 0.015), -0.02),
                         origin=(0, 0), scale=_b_scale, color=badge_col)
        try:
            _tw_now = float(getattr(badge_txt, "width", 0.0) or 0.0) * float(_b_scale)
            if _tw_now > badge_w * 0.94 and _tw_now > 0:
                badge_txt.scale = max(0.48, _b_scale * ((badge_w * 0.94) / _tw_now))
        except Exception:
            pass

        btn.on_click = Func(set_highlighted_card, i)
        btn.on_mouse_enter = Func(set_highlighted_card, i)

        card_buttons.extend([rim, btn, badge_bg, badge_txt])
        tray_entries.append({
            "slot": i, "btn": btn, "rim": rim, "base_y": base_y,
            "name": cname, "card": card, "act": act, "payload": payload,
            "ch": ch, "cc": cc, "eff": eff, "rules": rules, "tag_line": tag_line,
            "ot": ot_flag, "playable": playable, "reason": reason, "cand": cand, "tex": tx, "badge_bg": badge_bg, "badge_txt": badge_txt, "badge_off_y": (-card_h * 0.5 + (0.023 if _two_line else 0.015)),
        })

    # Framed 4-State Kawaii End Week Button in the dedicated Right Wing (`UI_RIGHT - 0.120`) — Zero overlap!
    unused_b = max(0, hours - hours_spent)
    end_wk_btn = Button(text="", parent=camera.ui, model="quad", texture=UI_KIT_TEX.get("end_normal"),
                        scale=(RIGHT_WING_W - 0.012, 0.126), position=(UI_RIGHT - RIGHT_WING_W * 0.5, -0.412, -0.01),
                        color=color.white, highlight_color=CREAM_HI)
    end_wk_btn.on_click = Func(request_end_week, False)
    end_wk_txt = Text("End Week" + chr(10) + f"({unused_b}h left)",
                      parent=camera.ui, position=(UI_RIGHT - RIGHT_WING_W * 0.5, -0.412, -0.02),
                      origin=(0, 0), scale=0.76, color=INK_DARK)
    update_hours_bar_and_ghost(0, True)


def refresh_board_and_hud(jump=False):
    relayout_hud()
    players = LATEST_STATE["players"] or list(SEASON_PLAYERS)
    data = LATEST_STATE["data"]
    prices = LATEST_STATE["prices"]
    deeds_by_id = LATEST_STATE["deeds_by_id"]
    wk = LATEST_STATE["week"]

    held_on = bool(LATEST_STATE.get("rivals_held"))
    hold_map = LATEST_STATE.get("rival_hold_pos") or {}
    for p in players:
        key = "You" if getattr(p, "human", False) else p.name
        if key in standees:
            if RIVAL_REPLAY_STATE.get("active") and key != "You":
                continue
            if ANIM_WALK_STATE.get("active") and key == ANIM_WALK_STATE.get("who"):
                continue
            ov_pos = hold_map.get(key) if (held_on and key != "You" and key in hold_map) else None
            standees[key].sync_from_player(p, active=(key == CAM["active_who"]), jump=jump, override_pos=ov_pos)
        for did in p.deeds:
            if did in deed_flags:
                deed_flags[did].enabled = True
                deed_flags[did].color = RIVAL_COL.get(key, BRASS_HI)

    if gp.DECK:
        vsp = SPACE_BY_IDX[gp.DECK.vance % BOARD_N]
        purveyor_tok.position = (vsp["x"] + 0.48, vsp["y"] + 0.086, vsp["z"] - 0.34)
        sname_short = (getattr(gp.DECK, "sname", None) or "Barnaby").split()[0]
        purveyor_lbl.text = sname_short

    update_minimap()

    if prices:
        _src_d = data or DATA
        _stock_order = [s.get("ticker") or s.get("id") for s in _src_d.get("stocks", [])] or list((_src_d.get("market", {}).get("tickers") or {}).keys())
        _tks = [tk for tk in _stock_order if tk in prices] + [tk for tk in prices if tk not in _stock_order]
        ctse_txt.text = "CTSE: " + "  ".join(f"{tk} ${prices[tk]}" for tk in _tks)

    me = gp.PLAY.get("me")
    if me and prices and deeds_by_id:
        m = me.meters(data, prices, deeds_by_id)
        if LATEST_STATE.get("week_open_num") != wk or LATEST_STATE.get("week_open_meters") is None:
            LATEST_STATE["week_open_num"] = wk
            LATEST_STATE["week_open_meters"] = dict(m)
        sp_meta = SPACE_BY_IDX[me.pos % BOARD_N]
        act_n = min(4, 1 + (wk - 1) // 6)
        _mode074 = LATEST_STATE.get("mode")
        _wk_lbl = f"Wk {wk}/24"
        if _mode074:
            import grindline_modes as _gm_h
            act_n = _gm_h.act_of(_mode074, wk)
            _wk_lbl = _gm_h.label_week(_mode074, wk)
            if _gm_h.is_endless(_mode074):
                _wk_lbl += f" · Score {_gm_h.score(me, data, prices, deeds_by_id)}"
        _ht_mid = textwrap.shorten(
            f"T{me.tier} {me.path['titles'][me.tier-1]} @ #{me.pos:02d} {sp_meta['short']}",
            width=46, placeholder="...",
        )
        _ht_raw = f"{_wk_lbl} (Act {act_n}) · {_ht_mid} · Cash {_fmt_money(me.cash)}"
        _apply_rich_text(
            hud_title,
            _ht_raw,
            base_color=INK_DARK, bold=True, colorize=False,
        )
        _fit_hud_title()
        pt = {}
        try:
            if hasattr(gp, "stat_sheet"):
                pt = (gp.stat_sheet("You") or {}).get("promo_targets") or {}
        except Exception:
            pt = {}
        w0 = LATEST_STATE.get("week_open_meters") or m
        t_now = time.time()
        for _mk, _mw in meter_widgets.items():
            _val = max(0, min(100, int(m[_mk])))
            _dlt = _val - int(w0.get(_mk, _val))
            prev_rec = METER_ANIM.get(_mk)
            if prev_rec is None:
                METER_ANIM[_mk] = {"last": _val, "until": 0.0}
            elif prev_rec["last"] != _val:
                prev_rec["last"] = _val
                prev_rec["until"] = t_now + 1.8

            _tl = _mw.get("_tl")
            _tw = _mw.get("_tw")
            if _tl is None or _tw is None:
                _, _, _tl, _tw = _meter_slot_geom(_mw["idx"])
                _mw["_tl"], _mw["_tw"] = _tl, _tw

            tgt = pt.get(_mk) if _mk in ("clout", "credentials") else None
            # r2: a meter that cannot rise any further says so (a +10 Clout card used to do nothing, with no word why)
            _full16 = _val >= 100
            if _mk == "clout" and not _full16:
                try:
                    _full16 = int(getattr(gp.PLAY.get("me"), "standing", 0) or 0) >= 30
                except Exception:
                    _full16 = False
            _mw["txt"].text = (f"{_mw['label']}: {_val}/{tgt}" if tgt else f"{_mw['label']}: {_val}") + (" · full" if _full16 else "")
            _mw["bar"].scale_x = max(0.002, _tw * (_val / 100.0))
            if _mk == "joy" and _val < 25:
                _mw["bar"].color = color.rgb32(190, 24, 93)
            else:
                _mw["bar"].color = _mw["fill_col"]
            if tgt and 0 < int(tgt) <= 100:
                _mw["tick"].x = _tl + _tw * (int(tgt) / 100.0)
                _mw["tick"].enabled = True
            else:
                _mw["tick"].enabled = False
            if _dlt != 0:
                _mw["arrow"].texture = make_arrow_tex(_dlt > 0)
                _mw["arrow"].enabled = True
                _mw["delta_txt"].text = f"{_dlt:+d}"
                _mw["delta_txt"].color = color.rgb32(15, 118, 110) if _dlt > 0 else color.rgb32(190, 24, 93)
            else:
                _mw["arrow"].enabled = False
                _mw["delta_txt"].text = ""

    if HIGHLIGHT_IDX is not None and 0 <= HIGHLIGHT_IDX < len(tray_entries):
        _sel = tray_entries[HIGHLIGHT_IDX]
        update_hours_bar_and_ghost(_sel["ch"], _sel["playable"])
    else:
        update_hours_bar_and_ghost(0, True)

    _update_herald_top_badge()
    if me is not None:
        deck_count_txt.text = f"Deck ({len(getattr(me, 'deck', []))})"
        discard_count_txt.text = f"Disc ({len(getattr(me, 'discard', []))})"
        _sync_pile_badges_pos(bool(LATEST_STATE.get("waiting_pick")) or dock_bg.scale_y > 0.1)     # 0.7.18: they lay on the eighth card between two plays
    else:
        deck_count_txt.text = "Deck (0)"
        discard_count_txt.text = "Disc (0)"
    if pile_modal_root.enabled:
        open_pile_modal(PILE_VIEW_STATE.get("kind", "deck"), PILE_VIEW_STATE.get("page", 0))
    if (not ANY_SHOT) and LATEST_STATE.get("rival_summary") and (RIVALS_USER_PINNED is not False):
        set_rivals_card_open(True, user_action=False)
    else:
        _refresh_rivals_card()

    global TICKER_BODY_LINES
    wrap_cols = max(36, int(TICKER_W * 74))
    raw_t = [_no_bang(ln) for ln in (list(LATEST_STATE.get("herald_lines", []))[:1] + LATEST_STATE["ticker_lines"][-2:])]
    wrapped_t = []
    for ln in raw_t:
        wrapped_t.extend(textwrap.wrap(ln, width=wrap_cols))
    t_lines = wrapped_t + ([""] if wrapped_t else []) + LATEST_STATE["standings_lines"]
    final_txt = chr(10).join(t_lines).strip() or f"Week {wk} underway in Crosstown..."
    ticker_body.text = final_txt
    TICKER_BODY_LINES = len(final_txt.splitlines())
    fit_ticker_panel()


def _update_hover_tooltips_and_tiles():
    """Poll Herald & Life Meter hover tooltips, End Week button art, & Tile Hover."""
    global HOVERED_TILE_IDX
    mx = float(getattr(mouse, "x", 0.0) or 0.0)
    my = float(getattr(mouse, "y", 0.0) or 0.0)

    if LATEST_STATE.get("shot_herald_tip"):
        tooltip_root.enabled = False
        _show_herald_tooltip()
        return

    if (herald_paper_root.enabled or cutin_root.enabled or LATEST_STATE.get("waiting_modal")
            or endweek_confirm_root.enabled or pile_modal_root.enabled or finale_root.enabled
            or setup_modal_root.enabled or stat_sheet_root.enabled or eow_modal_root.enabled
            or help_modal_root.enabled or rival_replay_root.enabled or roll_banner_root.enabled):
        tooltip_root.enabled = False
        herald_tooltip_root.enabled = False
        return

    # 1a. Crosstown Herald Top-Bar Icon & Ticker Hover Tooltip
    hit_herald = False
    if herald_top_btn.enabled and (0.445 <= my <= 0.494) and abs(mx - herald_top_btn.x) <= (herald_top_btn.scale_x * 0.52):
        hit_herald = True
        _show_herald_tooltip(tx=herald_top_btn.x + 0.08, ty=0.220)
    elif (not TICKER_FOLDED) and ticker_bg.enabled and LATEST_STATE.get("herald_entries"):   # 0.7.17: not over a hidden ticker
        if (UI_LEFT <= mx <= UI_LEFT + TICKER_W) and ((TICKER_TOP_Y - 0.085) <= my <= (TICKER_TOP_Y - 0.015)):
            hit_herald = True
            _show_herald_tooltip(tx=UI_LEFT + TICKER_W + 0.46, ty=0.220)
    if not hit_herald:
        herald_tooltip_root.enabled = False

    # 1b. Life Meter Hover Tooltips (Row 2 meters band: y in [0.382 .. 0.438])
    hit_meter = None
    if not hit_herald and (0.382 <= my <= 0.438):
        for _mk, _mw in meter_widgets.items():
            if abs(mx - _mw["btn"].x) <= (_mw["btn"].scale_x * 0.50):
                hit_meter = (_mk, _mw)
                break
    if hit_meter and gp.PLAY.get("me") and LATEST_STATE.get("prices"):
        _mk, _mw = hit_meter
        me = gp.PLAY["me"]
        m_now = me.meters(LATEST_STATE["data"], LATEST_STATE["prices"], LATEST_STATE["deeds_by_id"])
        w0 = LATEST_STATE.get("week_open_meters") or m_now
        cur_v = int(m_now[_mk])
        d_v = cur_v - int(w0.get(_mk, cur_v))
        chg = f"{d_v:+d} this week" if d_v != 0 else "No change yet this week"
        extra = ""
        if _mk == "bankroll":
            extra = f"Net Worth: {_fmt_money(m_now['net_worth'])} (Cash {_fmt_money(me.cash)}, Debt {_fmt_money(me.debt)})"
        elif _mk == "joy":
            bh = me.count_burnout_hangry()
            extra = f"Burnout/Hangry in deck: {bh} (-{5*bh} Joy penalty)"
        elif _mk == "credentials":
            extra = f"Completed tracks: {len(me.completed_tracks)}/3 ({', '.join(sorted(me.completed_tracks)) or 'none yet'})"
        else:
            extra = f"Workplace Standing: {me.standing}/30 · Tier {me.tier} floor"
        tooltip_bg.x = max(UI_LEFT + 0.25, min(UI_RIGHT - 0.25, _mw["btn"].x + 0.10))
        tooltip_txt.x = tooltip_bg.x - 0.222
        tooltip_txt.text = (
            f"{_mw['label'].upper()}: {cur_v} / 100  ({chg})" + chr(10) +
            f"{_mw['desc']}" + chr(10) + f"{extra}"
        )
        tooltip_root.enabled = True
    else:
        tooltip_root.enabled = False

    # 2. 4-State End Week Button Texture (`GEM-16` / `GEM-15` #3)
    if end_wk_btn is not None:
        in_end = (abs(mx - end_wk_btn.x) <= (RIGHT_WING_W * 0.48) and abs(my - end_wk_btn.y) <= 0.065)
        # 0.7.16 r2 (Michael: "the end turn button constantly flickers"): this line put the old picture back on
        # every frame and the bubble skin put its own back on every tenth, so the button blinked between two looks
        # six times a second. The picture is now set only when the pointer enters or leaves, and never while the
        # bubble skin owns the button (its hover is the button's own highlight).
        if getattr(end_wk_btn, "_hover0716", None) != in_end:
            end_wk_btn._hover0716 = in_end
            _bub16 = sys.modules.get("grindline_bubble")
            if not (_bub16 is not None and end_wk_btn in (_bub16._ST.get("styled") or [])):
                end_wk_btn.texture = UI_KIT_TEX.get("end_hover" if in_end else "end_normal")

    # 3. Tray Card Mouse Hover (fallback for environments where `on_mouse_enter` only fires on collider tick)
    _thh = globals().get("TRAY_HOVER_HOOK")
    if callable(_thh):
        # 0.7.9 (Michael): hovering the rack only previews the card's normal side; a click opens the Play window
        _slot = None
        if tray_entries and not endweek_confirm_root.enabled and not LATEST_STATE["waiting_modal"] and not herald_paper_root.enabled and not cutin_root.enabled and not big_card_root.enabled and -0.495 <= my <= -0.295:
            for ent in tray_entries:
                if abs(mx - ent["btn"].x) <= 0.064:
                    _slot = ent["slot"]
                    break
        try:
            _thh(_slot)
        except Exception:
            pass
    elif LATEST_STATE["waiting_pick"] and tray_entries and not endweek_confirm_root.enabled and not LATEST_STATE["waiting_modal"] and not herald_paper_root.enabled and not cutin_root.enabled:
        if -0.495 <= my <= -0.295:
            for ent in tray_entries:
                if abs(mx - ent["btn"].x) <= 0.064:
                    if HIGHLIGHT_IDX != ent["slot"]:
                        set_highlighted_card(ent["slot"])
                    break

    # 4. Mini-View Board Square Hover Inspection (`GEM-07` #3)
    HOVERED_TILE_IDX = None
    if (CAM["mini"] or CAM["dist"] >= 32.0) and not LATEST_STATE["waiting_modal"] and not endweek_confirm_root.enabled and not big_card_root.enabled and not herald_paper_root.enabled and not cutin_root.enabled:
        if -0.25 <= my <= 0.37:
            # Project each of the 28 squares into `camera.ui` coordinates `(sx, sy)` and pick nearest within `0.048`!
            asp = UI_ASPECT
            tilt_r = math.radians(CAM["tilt"])
            px, py, pz = float(pivot.x), float(pivot.y), float(pivot.z)
            cam_x = px
            cam_y = py + CAM["dist"] * math.sin(tilt_r)
            cam_z = pz - CAM["dist"] * math.cos(tilt_r)
            half_tan_h = math.tan(math.radians(camera.fov * 0.5))
            best_d, best_idx = 0.052, None
            cy_r, sy_r = math.cos(math.radians(-pivot.rotation_y)), math.sin(math.radians(-pivot.rotation_y))
            for sp in LAZY8_SPACES:
                dx0, dy, dz0 = sp["x"] - px, (sp["y"] + 0.084) - cam_y, sp["z"] - pz
                rx_w = px + dx0 * cy_r - dz0 * sy_r - cam_x
                rz_w = pz + dx0 * sy_r + dz0 * cy_r - cam_z
                fwd = -dy * math.sin(tilt_r) + rz_w * math.cos(tilt_r)
                if fwd <= 1.0:
                    continue
                up_v = dy * math.cos(tilt_r) + rz_w * math.sin(tilt_r)
                ui_x = (rx_w / fwd) / half_tan_h * (0.5 * asp)
                ui_y = (up_v / fwd) / (half_tan_h / asp) * 0.5
                dd = math.hypot(mx - ui_x, my - ui_y)
                if dd < best_d:
                    best_d, best_idx = dd, sp["idx"]
            if best_idx is not None:
                HOVERED_TILE_IDX = best_idx
                hsp = SPACE_BY_IDX[best_idx]
                tile_hover_ring.position = (hsp["x"], hsp["y"] + 0.090, hsp["z"])
                tile_hover_ring.enabled = True
                kind_lbl = "SHOP" if best_idx in SHOP_SPACES else hsp["kind"].replace("_", " ").upper()
                deed_info = ""
                if hsp.get("deed"):
                    d_obj = (LATEST_STATE.get("deeds_by_id") or {}).get(hsp["deed"])
                    if d_obj:
                        deed_info = f" · Deed ${d_obj['cost']}"
                tile_inspect_txt.text = f"#{best_idx:02d} {hsp['name']}  ·  {hsp['district']} ({kind_lbl}{deed_info})  [Click: Zoom]"
                tile_inspect_root.enabled = True
                return
    tile_hover_ring.enabled = False
    tile_inspect_root.enabled = False


bot_done_printed = False


def update():
    global bot_done_printed, AUDIO_DRAG_ACTIVE
    if globals().get("_UI081") is not None:
        _UI081.step()
    if globals().get("_TIPS082") is not None:
        _TIPS082.step()
    relayout_hud()
    if LATEST_STATE.get("engine_error") and not LATEST_STATE.get("engine_error_shown"):
        _show_engine_error()

    if AUDIO_DRAG_ACTIVE:
        if mouse.left:
            _mx_v = float(getattr(mouse, "x", VOL_BTN_X) or VOL_BTN_X)
            set_audio_volume(_audio_vol_from_mouse_x(_mx_v), persist=False, preview_sfx=False)
        else:
            AUDIO_DRAG_ACTIVE = False
            if AUDIO is not None:
                AUDIO.save_settings()
            play_sfx("ui_click", min_interval=0.0)

    t_now = time.time()
    for ent, axis, spd in spinning_props:
        if axis == "z":
            ent.rotation_z += time.dt * spd
        else:
            ent.rotation_y += time.dt * spd
    for i, (bt, bx, bz) in enumerate(harbor_boats):
        bt.y = 0.04 + math.sin(t_now * 1.8 + i * 2.1) * 0.022
    for i, (dk, dx, dz) in enumerate(HARBOR_DUCKS):
        dk.y = 0.04 + math.sin(t_now * 2.5 + i * 1.7) * 0.018
    purveyor_fig.y = 0.58 + math.sin(t_now * 2.2) * 0.02
    sync_purveyor_mini()
    if wat_tex:
        sh = int(185 + math.sin(t_now * 1.5) * 18)
        harbor_water.color = color.rgb32(115, sh, 245)

    # Ease Crosstown Herald broadsheet onto the table (`GEM-18` #2)
    if HERALD_ANIM["active"] and herald_paper_root.enabled:
        u = min(1.0, max(0.0, (t_now - HERALD_ANIM["start"]) / HERALD_ANIM["dur"]))
        ease = 1.0 - (1.0 - u) ** 3
        herald_paper_root.y = 0.52 * (1.0 - ease)
        herald_paper_root.rotation_z = -2.4 * (1.0 - ease)
        if u >= 1.0:
            HERALD_ANIM["active"] = False

    # Pop Cut-In Panel & Pulse Glowing "SLAM COUNTER CARD" Rims (`GEM-23`)
    if CUTIN_ANIM["active"] and cutin_root.enabled:
        u_c = min(1.0, max(0.0, (t_now - CUTIN_ANIM["start"]) / CUTIN_ANIM["dur"]))
        ease_c = 1.0 - (1.0 - u_c) ** 3
        cutin_root.scale = 0.92 + 0.08 * ease_c
        if u_c >= 1.0:
            CUTIN_ANIM["active"] = False
    if cutin_root.enabled and CUTIN_GLOW_RIMS:
        glow_a = int(195 + math.sin(t_now * 7.5) * 55)
        for _gr in CUTIN_GLOW_RIMS:
            _gr.color = color.rgba32(255, 255, 255, glow_a)

    # Fading "What Just Happened" Toast (`GEM-15` #4e)
    if toast_root.enabled:
        rem_t = TOAST_STATE["until"] - t_now
        if rem_t <= -TOAST_STATE["fade_dur"]:
            toast_root.enabled = False
        elif rem_t < 0:
            a_f = max(0, min(255, int(255 * (1.0 + rem_t / TOAST_STATE["fade_dur"]))))
            toast_bg.color = color.rgba32(255, 255, 255, a_f)
            toast_txt.color = color.rgba32(36, 26, 24, a_f)

    # Pulse meter delta arrows briefly after stat changes
    for _amk, _amw in meter_widgets.items():
        _rec = METER_ANIM.get(_amk)
        if _rec and t_now < _rec.get("until", 0.0) and _amw["arrow"].enabled:
            _sc = 0.017 + abs(math.sin(t_now * 13.0)) * 0.004
            _amw["arrow"].scale = (_sc, _sc)
        else:
            _amw["arrow"].scale = (0.014, 0.014)

    # Animate big commute die banner
    if ROLL_ANIM_STATE.get("active"):
        spd_m = TURN_SPEED_MODE
        if spd_m == "Instant" or t_now >= ROLL_ANIM_STATE["until"]:
            ROLL_ANIM_STATE["active"] = False
            roll_banner_root.enabled = False
            if ROLL_ANIM_STATE.get("blocking"):
                ANS_Q.put(None)
        elif t_now < (ROLL_ANIM_STATE["until"] - (0.50 if spd_m == "1x" else 0.24)):
            if t_now >= ROLL_ANIM_STATE.get("flip_t", 0.0):
                ROLL_ANIM_STATE["flip_t"] = t_now + 0.06
                _cur_f = int(((t_now * 29) % 6) + 1)
                roll_die_ent.texture = make_die_face_tex(_cur_f)
        else:
            roll_die_ent.texture = make_die_face_tex(ROLL_ANIM_STATE.get("target", 1))

    # Animate step-by-step walk or shortcut hop + lit passed squares
    if ANIM_WALK_STATE.get("active"):
        who_w = ANIM_WALK_STATE.get("who", "You")
        st_w = standees.get(who_w)
        spd_m = TURN_SPEED_MODE
        if st_w is None or spd_m == "Instant":
            if st_w is not None:
                st_w.walk_to_square(ANIM_WALK_STATE.get("to_sq", 0), jump=True)
            for _wr in WALK_HIGHLIGHT_RINGS:
                _wr.enabled = False
            roll_banner_root.enabled = False
            ANIM_WALK_STATE["active"] = False
            if who_w == "You" and SPACE_BY_IDX[int(ANIM_WALK_STATE.get("to_sq", 0)) % BOARD_N]["kind"] in ("payday", "audit"):
                play_sfx("payday", min_interval=0.1)
            if ANIM_WALK_STATE.get("blocking"):
                ANS_Q.put(None)
        elif ANIM_WALK_STATE.get("kind") == "shortcut":
            if (not st_w.is_moving()) and t_now >= ANIM_WALK_STATE.get("next_t", 0.0):
                for _wr in WALK_HIGHLIGHT_RINGS:
                    _wr.enabled = False
                roll_banner_root.enabled = False
                ANIM_WALK_STATE["active"] = False
                if who_w == "You" and SPACE_BY_IDX[int(ANIM_WALK_STATE.get("to_sq", 0)) % BOARD_N]["kind"] in ("payday", "audit"):
                    play_sfx("payday", min_interval=0.1)
                if ANIM_WALK_STATE.get("blocking"):
                    ANS_Q.put(None)
        else:
            path = ANIM_WALK_STATE.get("path") or []
            si = ANIM_WALK_STATE.get("step_i", 0)
            step_dt = 0.32 if spd_m == "1x" else 0.16
            if si < len(path):
                if t_now >= ANIM_WALK_STATE.get("next_t", 0.0):
                    sq_i = int(path[si]) % BOARD_N
                    st_w.walk_to_square(sq_i)
                    if who_w == "You":
                        play_sfx("walk_step", pitch=0.94 + (si % 3) * 0.06, min_interval=0.04)
                    _sp = SPACE_BY_IDX[sq_i]
                    _wr = WALK_HIGHLIGHT_RINGS[si % len(WALK_HIGHLIGHT_RINGS)]
                    _wr.position = (_sp["x"], _sp["y"] + 0.095, _sp["z"])
                    _wr.color = color.rgba32(250, 204, 21, 215)
                    _wr.enabled = True
                    ANIM_WALK_STATE["step_i"] = si + 1
                    ANIM_WALK_STATE["next_t"] = t_now + step_dt
            else:
                if (not st_w.is_moving()) and t_now >= ANIM_WALK_STATE.get("next_t", 0.0):
                    for _wr in WALK_HIGHLIGHT_RINGS:
                        _wr.enabled = False
                    roll_banner_root.enabled = False
                    ANIM_WALK_STATE["active"] = False
                    if who_w == "You" and SPACE_BY_IDX[int(ANIM_WALK_STATE.get("to_sq", 0)) % BOARD_N]["kind"] in ("payday", "audit"):
                        play_sfx("payday", min_interval=0.1)
                    if ANIM_WALK_STATE.get("blocking"):
                        ANS_Q.put(None)

    # Animate chronological Rival Turn Replay (`Tanner`, `Sloane`, `Devon`) after End Week
    if RIVAL_REPLAY_STATE.get("active"):
        if TURN_SPEED_MODE == "Instant":
            skip_rival_replay()
        else:
            steps = RIVAL_REPLAY_STATE.get("steps") or []
            ridx = RIVAL_REPLAY_STATE.get("idx", 0)
            cur_step = steps[ridx] if ridx < len(steps) else None
            rwho = cur_step["who"] if cur_step else "Tanner Vance"
            rst = standees.get(rwho)
            wpath = RIVAL_REPLAY_STATE.get("walk_path") or []
            wi = RIVAL_REPLAY_STATE.get("walk_i", 0)
            w_dt = 0.24 if TURN_SPEED_MODE == "1x" else 0.12
            if wpath and wi < len(wpath) and rst is not None:
                if t_now >= RIVAL_REPLAY_STATE.get("next_t", 0.0):
                    sq_r = int(wpath[wi]) % BOARD_N
                    LATEST_STATE["rival_hold_pos"][rwho] = sq_r
                    rst.walk_to_square(sq_r)
                    _sp = SPACE_BY_IDX[sq_r]
                    _wr = WALK_HIGHLIGHT_RINGS[wi % len(WALK_HIGHLIGHT_RINGS)]
                    _wr.position = (_sp["x"], _sp["y"] + 0.095, _sp["z"])
                    _wr.color = RIVAL_COL.get(rwho, BRASS_HI)
                    _wr.enabled = True
                    RIVAL_REPLAY_STATE["walk_i"] = wi + 1
                    RIVAL_REPLAY_STATE["next_t"] = t_now + w_dt
            elif t_now >= RIVAL_REPLAY_STATE.get("next_t", 0.0) and (rst is None or not rst.is_moving()):
                for _wr in WALK_HIGHLIGHT_RINGS:
                    _wr.enabled = False
                RIVAL_REPLAY_STATE["walk_path"] = []
                RIVAL_REPLAY_STATE["walk_i"] = 0
                nxt_i = ridx + 1
                if nxt_i >= len(steps):
                    skip_rival_replay()
                else:
                    RIVAL_REPLAY_STATE["idx"] = nxt_i
                    _show_rival_replay_step(steps[nxt_i])
                    _et = str(steps[nxt_i]["ev"].get("type") or "")
                    base_d = 1.25 if _et in ("card", "promo", "bankrupt", "news") else 0.78
                    RIVAL_REPLAY_STATE["next_t"] = t_now + (base_d if TURN_SPEED_MODE == "1x" else base_d * 0.5)

    # Pulse Ghost Hours bar gently when active
    if hrs_ghost.enabled:
        pulse_a = int(195 + math.sin(t_now * 7.5) * 45)
        if HIGHLIGHT_IDX is not None and 0 <= HIGHLIGHT_IDX < len(tray_entries):
            _se = tray_entries[HIGHLIGHT_IDX]
            if not _se["playable"]:
                hrs_ghost.color = color.rgba32(244, 63, 94, pulse_a)
            elif _se["ot"]:
                hrs_ghost.color = color.rgba32(251, 113, 133, pulse_a)
            else:
                hrs_ghost.color = color.rgba32(253, 224, 71, pulse_a)

    if not (cutin_root.enabled or herald_paper_root.enabled or pile_modal_root.enabled
            or finale_root.enabled or endweek_confirm_root.enabled or LATEST_STATE.get("waiting_modal")
            or setup_modal_root.enabled or stat_sheet_root.enabled or eow_modal_root.enabled or help_modal_root.enabled):
        turn = (held_keys["e"] - held_keys["q"]) * 75.0
        tilt = (held_keys["w"] - held_keys["s"]) * 38.0
        if mouse.right:
            turn += mouse.velocity[0] * 8500
            tilt -= mouse.velocity[1] * 5500
        if turn:
            CAM["yaw_offset"] += turn * time.dt
        if tilt:
            CAM["goal_tilt"] = max(24.0, min(78.0, CAM.get("goal_tilt", CAM["tilt"]) + tilt * time.dt))

    if "CLEAN_HUD" in globals() and CLEAN_HUD is not None:
        CLEAN_HUD.step_popups(time.dt)
    update_camera_rig(time.dt)
    update_minimap()
    _update_hover_tooltips_and_tiles()

    while not REQ_Q.empty():
        msg = REQ_Q.get_nowait()
        kind = msg[0]
        if kind == "quit_game":
            application.quit()
            break
        if kind == "setup_players":
            _, sp_info = msg
            refresh_board_and_hud(jump=True)
            import grindline_hotseat as _hs
            _wm = _hs.build_welcome_players_menu(bool(sp_info.get("default_multiplayer")))
            _solo_words = "Everybody makes a character and plays their own week, then passes the mouse. The game rolls the dice when there are two or more of you."
            _n_words = {"1": "Just me, with three rivals", "2": "2 people", "3": "3 people", "4": "4 people"}
            open_structured_menu_ui(
                {
                    "id": "welcome_players",
                    "title": _wm["title"],
                    "subtitle": _solo_words,
                    "input_mode": "buttons",
                    "options": [
                        {"key": o["key"], "label": _n_words[o["key"]], "cost": "", "effect": "", "button_label": _n_words[o["key"]], "disabled": False,
                         "disabled_reason": None}
                        for o in _wm["options"]
                    ] + ([{"key": "back", "label": "Back", "cost": "", "effect": "", "button_label": "Back", "disabled": False, "disabled_reason": None}] if sp_info.get("back") else []),
                },
                [_solo_words],
                _wm["title"],
            )
            break
        elif kind == "setup_dice":
            _, s_info = msg
            refresh_board_and_hud(jump=True)
            open_setup_modal(s_info)
            break
        elif kind == "herald":
            _, h_wk, h_entries, h_eff, h_owned = msg
            refresh_board_and_hud()
            open_herald_paper_ui(h_wk, h_entries, h_eff, h_owned, blocking=True)
            break
        elif kind == "cutin":
            _, c_mode, c_payload = msg
            refresh_board_and_hud()
            open_cutin_ui(c_mode, c_payload, blocking=True)
            break
        elif kind == "menu_modal":
            _, m_dict, m_lines, m_prompt = msg
            refresh_board_and_hud()
            open_structured_menu_ui(m_dict, m_lines, m_prompt)
            break
        elif kind == "city_event":
            _, ev_dict, wk_ev = msg
            refresh_board_and_hud()
            if ev_dict.get("event_id") in ("ev_windfall", "ev_tax", "ev_inherit"):
                play_sfx("payday", min_interval=0.1)
            open_city_event_modal(ev_dict, wk_ev, blocking=True)
            break
        elif kind == "commute_rolled":
            _, r_ev = msg
            r_val = int(r_ev.get("roll", 1) or 1)
            refresh_board_and_hud()
            if TURN_SPEED_MODE == "Instant" or ANY_SHOT:
                ANS_Q.put(None)
            else:
                play_sfx("dice_roll", min_interval=0.05)
                roll_title_txt.text = "COMMUTE DIE"
                roll_main_txt.text = f"You rolled {r_val}"
                roll_sub_txt.text = _no_bang(r_ev.get("caption") or f"Walking {r_val} spaces along Crosstown.")
                roll_die_ent.texture = make_die_face_tex(r_val)
                roll_banner_root.enabled = True
                dur_r = 0.85 if TURN_SPEED_MODE == "1x" else 0.40
                ROLL_ANIM_STATE.update({"active": True, "target": r_val, "flip_t": t_now, "until": t_now + dur_r, "blocking": True})
            break
        elif kind == "walk_seq":
            _, who_w, w_ev = msg
            CAM["active_who"] = "You"
            to_sq = int(w_ev.get("to_sq", 0) or 0) % BOARD_N
            from_sq = int(w_ev.get("from_sq", standees["You"].pos_idx) or 0) % BOARD_N
            w_path = [int(x) % BOARD_N for x in (w_ev.get("path") or [])]
            ev_kind = str(w_ev.get("type") or "move")
            if TURN_SPEED_MODE == "Instant" or ANY_SHOT:
                standees["You"].walk_to_square(to_sq, jump=True)
                refresh_board_and_hud()
                if SPACE_BY_IDX[to_sq]["kind"] in ("payday", "audit"):
                    play_sfx("payday", min_interval=0.1)
                ANS_Q.put(None)
            elif ev_kind == "shortcut" or len(w_path) <= 1:
                standees["You"].hop_to_square(to_sq, from_sq=from_sq)
                sp_d = SPACE_BY_IDX[to_sq]
                WALK_HIGHLIGHT_RINGS[0].position = (sp_d["x"], sp_d["y"] + 0.095, sp_d["z"])
                WALK_HIGHLIGHT_RINGS[0].color = color.rgba32(56, 189, 248, 225)
                WALK_HIGHLIGHT_RINGS[0].enabled = True
                roll_title_txt.text = "SHORTCUT HOP"
                roll_main_txt.text = _no_bang(w_ev.get("space") or sp_d["name"])
                roll_sub_txt.text = _no_bang(w_ev.get("caption") or f"Hopping to #{to_sq:02d} {sp_d['short']}.")
                roll_banner_root.enabled = True
                ANIM_WALK_STATE.update({"active": True, "who": "You", "path": [], "step_i": 0, "kind": "shortcut", "next_t": t_now + 0.14, "to_sq": to_sq, "blocking": True})
            else:
                roll_title_txt.text = "WALKING CROSSTOWN"
                roll_main_txt.text = f"To #{to_sq:02d} {SPACE_BY_IDX[to_sq]['name']}"
                roll_sub_txt.text = _no_bang(w_ev.get("caption") or "")
                roll_banner_root.enabled = True
                ANIM_WALK_STATE.update({"active": True, "who": "You", "path": w_path, "step_i": 0, "kind": "move", "next_t": t_now, "to_sq": to_sq, "blocking": True})
            break
        elif kind == "modal":
            _, lines, prompt = msg
            refresh_board_and_hud()
            open_modal_ui(lines, prompt)
            break
        elif kind == "pick":
            _, p, cands, hrs, h_spent, max_sp, s_pay = msg
            CAM["active_who"] = "You"
            refresh_board_and_hud()
            build_hand_ui(p, cands, hrs, h_spent, max_sp, s_pay)
            break
        elif kind == "sunday_replay_and_eow":
            _, wk_s, rq_list, eow_p, st_lines, b_audit = msg
            if gp.PLAY.get("me"):
                _emit_post_play_toast(gp.PLAY["me"])
            refresh_board_and_hud(jump=(wk_s == 1))
            for _rwho, _rkey in LATEST_STATE.get("react_events", []):
                if _rwho in standees:
                    standees[_rwho].pop_reaction(_rkey)
            start_rival_replay(wk_s, rq_list, eow_p, st_lines, b_audit, blocking=True)
            break
        elif kind == "sunday":
            _, wk, st_lines, b_audit = msg
            if gp.PLAY.get("me"):
                _emit_post_play_toast(gp.PLAY["me"])
            refresh_board_and_hud(jump=(wk == 1 or (BOT_WEEKS is not None and wk >= BOT_WEEKS)))
            for _rwho, _rkey in LATEST_STATE.get("react_events", []):
                if _rwho in standees:
                    standees[_rwho].pop_reaction(_rkey)
            if BOT_WEEKS is not None and wk >= BOT_WEEKS and not bot_done_printed:
                bot_done_printed = True
                for ln in st_lines:
                    print(ln)
                print(b_audit)
                for ln in LATEST_STATE.get("herald_lines", []):
                    print(f"[grindline3d] {ln}")
                if ANY_SHOT:
                    def _show_preview_hand_fan():
                        """Populate the 7-card kawaii tray in `--bot` screenshot mode without touching any RNG!"""
                        players = LATEST_STATE["players"] or list(SEASON_PLAYERS)
                        me_p = gp.PLAY.get("me") or (players[-1] if players else None)
                        if me_p is None:
                            return
                        pool = []
                        seen_ids = set()
                        if SHOT_CARDS_LIST:
                            for cid in SHOT_CARDS_LIST[:7]:
                                pool.append({"id": cid, "name": cid, "type": "shift", "hours": 6, "rarity": "common"})
                        else:
                            for src_pile in (
                                list(getattr(me_p, "hand", [])),
                                list(reversed(getattr(me_p, "discard", []))),
                                list(getattr(me_p, "deck", [])),
                            ):
                                for c in src_pile:
                                    cid = c.get("id")
                                    if cid and cid not in seen_ids:
                                        seen_ids.add(cid)
                                        pool.append(c)
                                    if len(pool) >= 7:
                                        break
                                if len(pool) >= 7:
                                    break
                        _pdict = getattr(me_p, "path", None) or {}
                        _tier_i = max(0, int(getattr(me_p, "tier", 1) or 1) - 1)
                        _sp_raw = _pdict.get("shift_pay", 145)
                        s_pay = int(_sp_raw[min(len(_sp_raw) - 1, _tier_i)]) if isinstance(_sp_raw, (list, tuple)) and _sp_raw else int(_sp_raw or 145)
                        _sh_raw = _pdict.get("shift_hours", 8)
                        s_hrs = int(_sh_raw[min(len(_sh_raw) - 1, _tier_i)]) if isinstance(_sh_raw, (list, tuple)) and _sh_raw else int(_sh_raw or 8)
                        cands = []
                        for c in pool[:7]:
                            ctype = str(c.get("type", "shift"))
                            if ctype == "clutter":
                                _cp = (gp.DECK.cp.get(c.get("id"), {}) if gp.DECK else {})
                                act = "clutter"
                                ch = int(_cp.get("hours", 1 if c.get("id") == "knockoff" else 0) or 0)
                                cc = int(_cp.get("cash", 0) or 0)
                            elif ctype == "shift":
                                act = "shift"
                                ch = int(gp.DECK.shift_hours(c, s_hrs) if gp.DECK else (c.get("hours") or s_hrs))
                                cc = 0
                            elif ctype == "study":
                                act = "study"
                                ch = int(c.get("hours") or 8)
                                cc = int(round(180 * float(c.get("tuition_mult", 1.0))))
                            else:
                                act = ctype if ctype in ("hustle", "network", "rest", "perk", "rival", "move", "signature", "reckless") else "perk"
                                ch = int(c.get("hours", 0) if "hours" in c else 4)
                                cc = max(0, -int(c.get("cash", 0) or 0))
                            cands.append((1.0, -1, act, c, ch, cc))
                        build_hand_ui(me_p, cands, 40, 24, 48, s_pay)
                        shown_ids = [c[3].get("id", "?") for c in cands]
                        ext_hits = sum(1 for cid in shown_ids if str(cid).lower() in KAWAII_FULL_CARD_TEX)
                        proc_hits = len(shown_ids) - ext_hits
                        print(f"[grindline3d] Tray Preview: {shown_ids} ({ext_hits} kawaii PNGs + {proc_hits} procedural kawaii faces, 0 blank.)")

                    def _save_frame(out_p):
                        from panda3d.core import Filename as F
                        try:
                            window.update_aspect_ratio()
                        except Exception:
                            pass
                        relayout_hud()
                        base.graphicsEngine.renderFrame()
                        base.graphicsEngine.renderFrame()
                        base.win.saveScreenshot(F.fromOsSpecific(os.path.abspath(out_p)))

                    def _prep_camera():
                        try:
                            window.update_aspect_ratio()
                        except Exception:
                            pass
                        refresh_board_and_hud(jump=True)
                        for _st in standees.values():
                            _st.apply_mini_visuals()
                        sync_purveyor_mini()
                        if CAM["mini"]:
                            pivot.position = Vec3(*MINI_POS)
                        else:
                            st_you = standees["You"]
                            tx, tz = lazy8_tangent(st_you.curr_u)
                            pivot.position = Vec3(st_you.x + tx * 0.85, max(0.45, st_you.y + 0.55), st_you.z + tz * 0.85)
                        apply_camera_transform()
                        update_sightline_occlusion()

                    _shot_steps = []
                    _shot_steps.append(_prep_camera)
                    if SHOT and not SHOW_HAND_IN_SHOT:
                        _shot_steps.append(lambda _p=SHOT: _save_frame(_p))
                    if SHOW_HAND_IN_SHOT or SHOT_HAND_PATH or SHOT_HIGHLIGHT_PATH or SHOT_ENDWEEK_PATH:
                        def _open_hand():
                            _show_preview_hand_fan()
                            set_highlighted_card(None)
                        _shot_steps.append(_open_hand)
                        out_hp = SHOT_HAND_PATH or (SHOT if SHOW_HAND_IN_SHOT else None)
                        if out_hp:
                            _shot_steps.append(lambda _p=out_hp: _save_frame(_p))
                        if SHOT_HIGHLIGHT_PATH:
                            def _open_hi():
                                if tray_entries:
                                    _ins_i = min(SHOT_INSPECT_IDX, len(tray_entries) - 1)
                                    set_highlighted_card(_ins_i)
                            _shot_steps.append(_open_hi)
                            _shot_steps.append(lambda _p=SHOT_HIGHLIGHT_PATH: _save_frame(_p))
                        if SHOT_ENDWEEK_PATH:
                            def _open_ew():
                                set_highlighted_card(None)
                                request_end_week(force=False)
                            _shot_steps.append(_open_ew)
                            _shot_steps.append(lambda _p=SHOT_ENDWEEK_PATH: (_save_frame(_p), cancel_end_week_prompt()))
                    if SHOT_HERALD_PATH and getattr(gp, "NEWS", None) and gp.NEWS.enabled and gp.NEWS.active:
                        def _open_herald():
                            set_highlighted_card(None)
                            open_herald_paper_ui(
                                LATEST_STATE.get("week") or 1,
                                LATEST_STATE.get("herald_entries"),
                                LATEST_STATE.get("herald_eff"),
                                LATEST_STATE.get("herald_counters_owned"),
                                blocking=False,
                            )
                        _shot_steps.append(_open_herald)
                        _shot_steps.append(lambda _p=SHOT_HERALD_PATH: (_save_frame(_p), dismiss_herald_paper(False)))
                    if SHOT_HERALD_TIP_PATH and getattr(gp, "NEWS", None) and gp.NEWS.enabled and gp.NEWS.active:
                        def _open_herald_tip():
                            set_highlighted_card(None)
                            LATEST_STATE["shot_herald_tip"] = True
                            _show_herald_tooltip()
                        _shot_steps.append(_open_herald_tip)
                        _shot_steps.append(lambda _p=SHOT_HERALD_TIP_PATH: (
                            _save_frame(_p),
                            LATEST_STATE.__setitem__("shot_herald_tip", False),
                            setattr(herald_tooltip_root, "enabled", False),
                        ))
                    if SHOT_CUTIN_PATH:
                        def _open_cutin_shot():
                            set_highlighted_card(None)
                            _all_inter = []
                            if gp.DECK is not None:
                                for _rl in gp.DECK.rivalp.values():
                                    _all_inter.extend(_rl)
                            _by_id = {c.get("id"): c for c in _all_inter if c.get("id")}
                            _last_inc = LATEST_STATE.get("last_bot_incoming") or {}
                            _atk = _last_inc.get("card") or _by_id.get("i_replyall") or _by_id.get("i_459") or {
                                "id": "i_replyall", "name": "Reply-All", "aim": "sabotage",
                                "text": "Target gains 1 Burnout.", "sabotage": {"clutter": "burnout", "n": 1},
                            }
                            # Force at least 3 counters in preview if shot needed to showcase GEM-23 2x2 fix or use live counters
                            _cnts = list(_last_inc.get("counters") or [])
                            if len(_cnts) < 3:
                                _cands = [c for c in _all_inter if c.get("aim") == "counter"]
                                _cnts = _cands[:3] if len(_cands) >= 3 else (_cnts or [{
                                    "id": "i_hr", "name": "HR Was CC'd", "type": "rival", "aim": "counter",
                                    "counter": "cancel_punish", "punish": {"clout": -4},
                                    "text": "Cancel the rival card aimed at you, and the sender loses 4 Clout.",
                                }])
                            _src_nm = _last_inc.get("src_name") or "Sloane Mercer"
                            _src_tr = int(_last_inc.get("src_tier") or 2)
                            open_cutin_ui("incoming", {
                                "week": LATEST_STATE.get("week") or 4,
                                "src_name": _src_nm,
                                "src_tier": _src_tr,
                                "card": _atk,
                                "counters": _cnts,
                            }, blocking=False)
                        _shot_steps.append(_open_cutin_shot)
                        _shot_steps.append(lambda _p=SHOT_CUTIN_PATH: (_save_frame(_p), clear_cutin_ui()))
                    if SHOT_BARNABY_PATH:
                        def _open_barnaby_shot():
                            set_highlighted_card(None)
                            _me = gp.PLAY.get("me")
                            _lb = dict(LATEST_STATE.get("last_bot_barnaby") or {})
                            if not _lb:
                                _vi = int(getattr(gp.DECK, "vance", 27) if gp.DECK else 27)
                                _wk = int(LATEST_STATE.get("week") or 4)
                                _lb = {
                                    "week": _wk,
                                    "sname": getattr(gp.DECK, "sname", "Barnaby Quill"),
                                    "vance": _vi,
                                    "space_name": DATA["board_spaces"][_vi % BOARD_N]["name"],
                                    "player_pos": int(getattr(_me, "pos", _vi) if _me else _vi),
                                    "cash": float(getattr(_me, "cash", 650.0) if _me else 650.0),
                                    "act": min(4, 1 + (_wk - 1) // 6),
                                    "tip_used": bool(gp.DECK.S(_me).get("tip_used")) if (gp.DECK and _me) else False,
                                }
                            elif _me is not None:
                                _lb["cash"] = float(getattr(_me, "cash", _lb.get("cash", 0.0)))
                            open_cutin_ui("barnaby", _lb, blocking=False)
                        _shot_steps.append(_open_barnaby_shot)
                        _shot_steps.append(lambda _p=SHOT_BARNABY_PATH: (_save_frame(_p), clear_cutin_ui()))
                    if SHOT_SHOP_PATH:
                        def _open_shop_shot():
                            set_highlighted_card(None)
                            _me = gp.PLAY.get("me")
                            _cash_s = _fmt_money(_me.cash) if _me is not None else "$350"
                            open_structured_menu_ui({
                                "id": "shop_visit",
                                "title": "Corner Bodega",
                                "shop": "Corner Bodega",
                                "subtitle": f"Cash: {_cash_s}",
                                "markdown": False,
                                "input_mode": "buttons",
                                "options": [
                                    {"key": "1", "label": "Buy Thermos of Espresso", "cost": "$180", "effect": "+2h/wk (4w)",
                                     "button_label": "Buy Thermos of Espresso · $180 · +2h/wk", "disabled": False, "disabled_reason": None, "category": "buy", "item_id": "thermos"},
                                    {"key": "b1", "label": "Bargain Thermos", "cost": "$135", "effect": "1-in-6 flaw",
                                     "button_label": "Bargain Thermos · $135 · 1-in-6 flaw", "disabled": False, "disabled_reason": None, "category": "bargain", "item_id": "thermos"},
                                    {"key": "2", "label": "Buy Noise-Cancel Buds", "cost": "$420", "effect": "+4 Joy/wk",
                                     "button_label": "Buy Noise-Cancel Buds · $420 · +4 Joy/wk", "disabled": False, "disabled_reason": None, "category": "buy", "item_id": "buds"},
                                    {"key": "b2", "label": "Bargain Buds", "cost": "$315", "effect": "1-in-6 flaw",
                                     "button_label": "Bargain Buds · $315 · 1-in-6 flaw", "disabled": False, "disabled_reason": None, "category": "bargain", "item_id": "buds"},
                                    {"key": "3", "label": "Buy City Scooter", "cost": "$1,400", "effect": "Move +2 sq",
                                     "button_label": "Buy City Scooter · $1,400 · Move +2 sq", "disabled": True, "disabled_reason": "Need $750 more", "category": "buy", "item_id": "scooter"},
                                    {"key": "p", "label": "Pet the Cat", "cost": "1 Rest card", "effect": "+2 Joy",
                                     "button_label": "Pet the Cat · 1 Rest card · +2 Joy", "disabled": False, "disabled_reason": None, "category": "action"},
                                    {"key": "", "label": "Leave Shop", "cost": "", "effect": "", "button_label": "Leave Shop", "disabled": False, "disabled_reason": None, "category": "leave"},
                                ],
                            })
                        _shot_steps.append(_open_shop_shot)
                        _shot_steps.append(lambda _p=SHOT_SHOP_PATH: (_save_frame(_p), clear_modal_ui()))
                    if SHOT_DILEMMA_PATH:
                        def _open_dilemma_shot():
                            set_highlighted_card(None)
                            _dl_wt = (WINDOW_TEXT_061.get("dilemmas") or {}).get("dl_cosign", {})
                            _d_opts = _dl_wt.get("options") or [
                                {"label": "Sign", "button_label": "Sign · Marcus +3, Act 3 risk"},
                                {"label": "Say no, kindly", "button_label": "Say No · Marcus -1, no debt risk"},
                            ]
                            open_structured_menu_ui({
                                "id": "heart_dilemma",
                                "dilemma_id": "dl_cosign",
                                "title": _dl_wt.get("title") or "Marcus Needs a Co-Signer",
                                "subtitle": _dl_wt.get("story") or "His startup needs a loan, and the bank wants your name under his.",
                                "input_mode": "buttons",
                                "options": [
                                    {"key": str(i), "label": o.get("label", ""), "cost": "", "effect": "",
                                     "button_label": o.get("button_label", o.get("label", "")), "disabled": False, "disabled_reason": None}
                                    for i, o in enumerate(_d_opts, 1)
                                ],
                            })
                        _shot_steps.append(_open_dilemma_shot)
                        _shot_steps.append(lambda _p=SHOT_DILEMMA_PATH: (_save_frame(_p), clear_modal_ui()))
                    if SHOT_ROLL_PATH:
                        def _open_roll_shot():
                            set_highlighted_card(None)
                            _me = gp.PLAY.get("me")
                            _pos = int(getattr(_me, "pos", 0) or 0) % BOARD_N
                            for _si in range(4):
                                _sq = _GB.BOARD.step(_pos, _si)
                                _sp = SPACE_BY_IDX[_sq]
                                WALK_HIGHLIGHT_RINGS[_si].position = (_sp["x"], _sp["y"] + 0.095, _sp["z"])
                                WALK_HIGHLIGHT_RINGS[_si].color = color.rgba32(250, 204, 21, 225)
                                WALK_HIGHLIGHT_RINGS[_si].enabled = True
                            roll_die_ent.texture = make_die_face_tex(4)
                            roll_title_txt.text = "COMMUTE DIE"
                            roll_main_txt.text = "You rolled 4"
                            roll_sub_txt.text = f"Stepping 4 squares to #{_GB.BOARD.step(_pos, 4):02d} {SPACE_BY_IDX[_GB.BOARD.step(_pos, 4)]['name']}."
                            roll_banner_root.enabled = True
                        _shot_steps.append(_open_roll_shot)
                        _shot_steps.append(lambda _p=SHOT_ROLL_PATH: (
                            _save_frame(_p),
                            setattr(roll_banner_root, "enabled", False),
                            [setattr(_wr, "enabled", False) for _wr in WALK_HIGHLIGHT_RINGS],
                        ))
                    if SHOT_RIVAL_TURN_PATH:
                        def _open_rival_turn_shot():
                            set_highlighted_card(None)
                            _wk_r = LATEST_STATE.get("week") or 4
                            RIVAL_REPLAY_STATE["week"] = _wk_r
                            _r_evs = gp.week_events("Tanner Vance", _wk_r) if hasattr(gp, "week_events") else []
                            _card_ev = next((e for e in _r_evs if e.get("type") == "card"), None)
                            if not _card_ev:
                                _card_ev = {"type": "card", "card_id": "s_morning", "name": "Morning Floor Shift", "act": "shift",
                                            "cost_hours": 8, "cost_cash": 0, "cost": "8h", "effect_text": "+$210 cash, +1 Clout", "caption": "Tanner worked Morning Floor Shift (+$210)."}
                            _show_rival_replay_step({"who": "Tanner Vance", "ev": _card_ev})
                            rival_replay_root.enabled = True
                        _shot_steps.append(_open_rival_turn_shot)
                        _shot_steps.append(lambda _p=SHOT_RIVAL_TURN_PATH: (
                            _save_frame(_p),
                            setattr(rival_card_inset, "enabled", False),
                            setattr(rival_replay_root, "enabled", False),
                            CAM.__setitem__("active_who", "You"),
                        ))
                    if SHOT_RIVAL_SHEET_PATH:
                        _shot_steps.append(lambda: (set_highlighted_card(None), open_stat_sheet("Tanner Vance")))
                        _shot_steps.append(lambda _p=SHOT_RIVAL_SHEET_PATH: (_save_frame(_p), close_stat_sheet()))
                    if SHOT_STAT_SHEET_PATH:
                        _shot_steps.append(lambda: (set_highlighted_card(None), open_stat_sheet("You")))
                        _shot_steps.append(lambda _p=SHOT_STAT_SHEET_PATH: (_save_frame(_p), close_stat_sheet()))
                    if SHOT_END_OF_WEEK_PATH:
                        def _open_eow_shot():
                            set_highlighted_card(None)
                            _me = gp.PLAY.get("me")
                            _wk_e = LATEST_STATE.get("week") or 4
                            open_eow_modal({
                                "week": _wk_e,
                                "cash": float(getattr(_me, "cash", 640.0) if _me else 640.0),
                                "cash_delta": 290.0,
                                "net_worth": float(_me.net_worth(LATEST_STATE["prices"], LATEST_STATE["deeds_by_id"])) if _me else 840.0,
                                "rent_str": "$320",
                                "hours_spent": 40,
                                "hours_max": 48,
                                "roz_line": f"Week {_wk_e} wrapped across Crosstown with steady shifts and active Herald market headlines.",
                                "herald_line": (LATEST_STATE.get("herald_lines") or [""])[0],
                                "is_final": False,
                            }, blocking=False)
                        _shot_steps.append(_open_eow_shot)
                        _shot_steps.append(lambda _p=SHOT_END_OF_WEEK_PATH: (_save_frame(_p), close_eow_modal(False)))
                    if SHOT_HELP_PATH:
                        _shot_steps.append(lambda: (set_highlighted_card(None), open_help_modal()))
                        _shot_steps.append(lambda _p=SHOT_HELP_PATH: (_save_frame(_p), close_help_modal()))
                    if SHOT_DECK_PATH:
                        _shot_steps.append(lambda: (set_highlighted_card(None), open_pile_modal("deck", 0)))
                        _shot_steps.append(lambda _p=SHOT_DECK_PATH: (_save_frame(_p), close_pile_modal()))
                    if SHOT_RIVALS_PATH:
                        _shot_steps.append(lambda: (set_highlighted_card(None), set_rivals_card_open(True, user_action=False)))
                        _shot_steps.append(lambda _p=SHOT_RIVALS_PATH: (_save_frame(_p), set_rivals_card_open(False, user_action=False)))
                    if SHOT_AUDIO_PATH:
                        _audio_prev = {"m": False, "v": 0.70}
                        def _open_audio_shot():
                            set_highlighted_card(None)
                            if AUDIO is not None:
                                _audio_prev["m"] = bool(AUDIO.muted)
                                _audio_prev["v"] = float(AUDIO.volume)
                                AUDIO.set_volume(0.45, persist=False, auto_unmute=False)
                                AUDIO.set_muted(True, persist=False)
                            sync_audio_controls()
                            show_action_toast("Audio muted (click Sound to unmute · Slider 45%)", 2.4)
                        def _close_audio_shot(_p=SHOT_AUDIO_PATH):
                            _save_frame(_p)
                            toast_root.enabled = False
                            if AUDIO is not None:
                                AUDIO.set_volume(_audio_prev["v"], persist=False, auto_unmute=False)
                                AUDIO.set_muted(_audio_prev["m"], persist=False)
                            sync_audio_controls()
                        _shot_steps.append(_open_audio_shot)
                        _shot_steps.append(_close_audio_shot)
                    _wait_done_for_finale = bool(SHOT_FINALE_PATH and BOT_WEEKS is not None and BOT_WEEKS >= 24)
                    if SHOT_FINALE_PATH and not _wait_done_for_finale:
                        def _open_finale_preview():
                            me_p = gp.PLAY.get("me") or (LATEST_STATE.get("players") or [None])[-1]
                            _prev_res = {
                                "winner": me_p.name if me_p else "You",
                                "win_cond": "Executive Chronicle Preview",
                                "win_week": int(LATEST_STATE.get("week") or 4),
                            }
                            show_herald_finale(_prev_res, preview_mode=True)
                        _shot_steps.append(_open_finale_preview)
                        _shot_steps.append(lambda _p=SHOT_FINALE_PATH: (_save_frame(_p), setattr(finale_root, "enabled", False)))
                    if _wait_done_for_finale:
                        _shot_steps.append(lambda: ANS_Q.put(None))
                    else:
                        _shot_steps.append(application.quit)

                    def _run_shot_step(idx=0):
                        if idx < len(_shot_steps):
                            _shot_steps[idx]()
                            if idx + 1 < len(_shot_steps):
                                invoke(_run_shot_step, idx + 1, delay=0.22)

                    invoke(_run_shot_step, 0, delay=1.2)
                else:
                    ANS_Q.put(None)
        elif kind == "done":
            _, res = msg
            refresh_board_and_hud()
            if SHOT_FINALE_PATH:
                show_herald_finale(res)
                def _save_and_quit_finale():
                    from panda3d.core import Filename as F
                    try:
                        window.update_aspect_ratio()
                    except Exception:
                        pass
                    relayout_hud()
                    base.graphicsEngine.renderFrame()
                    base.graphicsEngine.renderFrame()
                    base.win.saveScreenshot(F.fromOsSpecific(os.path.abspath(SHOT_FINALE_PATH)))
                    application.quit()
                invoke(_save_and_quit_finale, delay=0.25)
            elif BOT_WEEKS is None:
                show_herald_finale(res)
            elif not ANY_SHOT and not bot_done_printed:
                bot_done_printed = True
                for ln in LATEST_STATE["standings_lines"]:
                    print(ln)
                if LATEST_STATE["badge_audit_line"]:
                    print(LATEST_STATE["badge_audit_line"])
                for ln in LATEST_STATE.get("herald_lines", []):
                    print(f"[grindline3d] {ln}")


def _pick_standee_under_mouse():
    mx = float(getattr(mouse, "x", 0.0) or 0.0)
    my = float(getattr(mouse, "y", 0.0) or 0.0)
    if my > 0.376 or my < -0.45:
        return None
    if LATEST_STATE.get("waiting_pick") and my < -0.25:
        return None
    if big_card_root.enabled and (-0.52 <= mx <= 0.61) and (-0.26 <= my <= 0.33):
        return None
    asp = UI_ASPECT
    tilt_r = math.radians(CAM["tilt"])
    px, py, pz = float(pivot.x), float(pivot.y), float(pivot.z)
    cam_x = px
    cam_y = py + CAM["dist"] * math.sin(tilt_r)
    cam_z = pz - CAM["dist"] * math.cos(tilt_r)
    half_tan_h = math.tan(math.radians(camera.fov * 0.5))
    cy_r, sy_r = math.cos(math.radians(-pivot.rotation_y)), math.sin(math.radians(-pivot.rotation_y))
    best_d, best_who = 0.072, None
    for who, st in standees.items():
        dx0 = float(st.x) - px
        dy = (float(st.y) + 0.60) - cam_y
        dz0 = float(st.z) - pz
        rx_w = px + dx0 * cy_r - dz0 * sy_r - cam_x
        rz_w = pz + dx0 * sy_r + dz0 * cy_r - cam_z
        fwd = -dy * math.sin(tilt_r) + rz_w * math.cos(tilt_r)
        if fwd <= 1.0:
            continue
        up_v = dy * math.cos(tilt_r) + rz_w * math.sin(tilt_r)
        ui_x = (rx_w / fwd) / half_tan_h * (0.5 * asp)
        ui_y = (up_v / fwd) / (half_tan_h / asp) * 0.5
        dd = math.hypot(mx - ui_x, my - ui_y)
        if dd < best_d:
            best_d, best_who = dd, who
    return best_who


def input(key):
    global AUDIO_DRAG_ACTIVE
    if key == "left mouse up" and AUDIO_DRAG_ACTIVE:
        AUDIO_DRAG_ACTIVE = False
        if AUDIO is not None:
            AUDIO.save_settings()
        play_sfx("ui_click", min_interval=0.0)
        return
    if help_modal_root.enabled:
        if key in ("escape", "enter", "?", "f1", "/"):
            close_help_modal()
        return
    if stat_sheet_root.enabled:
        if key in ("escape", "tab", "enter"):
            close_stat_sheet()
        elif key in ("1", "2", "3", "4"):
            seats = ("You", "Tanner Vance", "Sloane Mercer", "Devon Cho") if gp.PLAY.get("table") is None else tuple(q.name for q in gp.PLAY["players"])
            if int(key) <= len(seats):
                open_stat_sheet(seats[int(key) - 1])
        return
    if setup_modal_root.enabled:
        if key in ("1", "enter", "space"):
            close_setup_modal("system")
        elif key == "2":
            close_setup_modal("own")
        return
    if eow_modal_root.enabled:
        if key in ("enter", "space", "escape"):
            close_eow_modal(True)
        elif key in ("s", "tab"):
            open_stat_sheet("You")
        return
    if RIVAL_REPLAY_STATE.get("active"):
        if key in ("space", "escape", "enter"):
            skip_rival_replay()
        elif key == "v":
            cycle_turn_speed()
        return
    if ROLL_ANIM_STATE.get("active"):
        if key in ("space", "enter", "escape"):
            ROLL_ANIM_STATE["until"] = time.time()
        return

    _no_blocker = not (
        cutin_root.enabled or herald_paper_root.enabled or pile_modal_root.enabled
        or finale_root.enabled or modal_root.enabled or endweek_confirm_root.enabled
    )
    if _panel_over_table():                         # Standings or the Market sit on top: the table under them is off
        return
    if key == "left mouse down" and _no_blocker:
        _hit_who = _pick_standee_under_mouse()
        if _hit_who is not None:
            open_stat_sheet(_hit_who)
            return
        if HOVERED_TILE_IDX is not None:
            focus_on_tile(HOVERED_TILE_IDX)
            return

    if finale_root.enabled:
        if key == "n":
            restart_season(None)
        elif key == "r":
            restart_season(SEED)
        elif key in ("escape", "q"):
            application.quit()
        return
    if pile_modal_root.enabled:
        if key == "escape":
            close_pile_modal()
        elif key == "1":
            open_pile_modal("deck", 0)
        elif key == "2":
            open_pile_modal("discard", 0)
        elif key == "3":
            open_pile_modal("hand", 0)
        elif key in ("left arrow", "a") and pile_prev_btn.enabled:
            open_pile_modal(PILE_VIEW_STATE["kind"], PILE_VIEW_STATE["page"] - 1)
        elif key in ("right arrow", "d") and pile_next_btn.enabled:
            open_pile_modal(PILE_VIEW_STATE["kind"], PILE_VIEW_STATE["page"] + 1)
        return
    if cutin_root.enabled:
        if key in ("escape", "enter", "space"):
            answer_cutin("")
        elif len(key) == 1 and key.lower() in LATEST_STATE.get("cutin_tokens", []):
            answer_cutin(key.lower())
        return

    _overlay_blocked = (LATEST_STATE["waiting_modal"] or endweek_confirm_root.enabled
                        or herald_paper_root.enabled or cutin_root.enabled)
    if key == "tab" and not LATEST_STATE.get("heart_text_active"):
        open_stat_sheet("You")
        return
    if key in ("f1", "?") and not LATEST_STATE.get("heart_text_active"):
        open_help_modal()
        return
    if key in ("scroll up", "+", "=") and not LATEST_STATE.get("heart_text_active"):
        zoom_camera(0.88)
    elif key in ("scroll down", "-", "_") and not LATEST_STATE.get("heart_text_active"):
        zoom_camera(1.13)
    elif key == "m" and not LATEST_STATE.get("heart_text_active") and not _overlay_blocked:
        toggle_miniature()
    elif key == "t" and not _overlay_blocked:
        toggle_ticker_fold()
    elif key == "v" and not _overlay_blocked:
        cycle_turn_speed()
    elif key == "r" and not _overlay_blocked:
        set_rivals_card_open(None, True)
    elif key == "[" and not _overlay_blocked and gp.PLAY.get("me") is not None:
        open_pile_modal("deck", 0)
    elif key == "]" and not _overlay_blocked and gp.PLAY.get("me") is not None:
        open_pile_modal("discard", 0)
    elif key == "home" and not _overlay_blocked:
        snap_to_active()
    elif key == "f11" or (key == "f" and not _overlay_blocked):
        window.fullscreen = not window.fullscreen
    elif endweek_confirm_root.enabled:
        if key == "escape":
            cancel_end_week_prompt()
        elif key in ("enter", "space", "y"):
            request_end_week(force=True)
    elif herald_paper_root.enabled:
        if key in ("escape", "enter", "space") or (key == "n" and not LATEST_STATE.get("herald_blocking")):
            dismiss_herald_paper()
    elif LATEST_STATE["waiting_modal"]:
        meta = LATEST_STATE.get("modal_meta") or {}
        imode = meta.get("input_mode", "buttons")
        if imode == "text":
            cur = str(LATEST_STATE.get("heart_text_input") or "")
            if key == "escape":
                answer_modal("")
            elif key == "enter":
                answer_modal("__TEXT__")
            elif key == "backspace":
                cur = cur[:-1]
                LATEST_STATE["heart_text_input"] = cur
                tw = LATEST_STATE.get("modal_text_widget")
                if tw is not None:
                    tw.text = cur if cur else "(Type a name, or press Enter for default)"
                    tw.color = INK_DARK if cur else MUTED_INK
            elif key == "space" or (len(key) == 1 and key.isprintable()):
                ch = " " if key == "space" else (key.upper() if held_keys["shift"] else key)
                if len(cur) < 24:
                    cur += ch
                    LATEST_STATE["heart_text_input"] = cur
                    tw = LATEST_STATE.get("modal_text_widget")
                    if tw is not None:
                        tw.text = cur
                        tw.color = INK_DARK
            return
        if imode == "shop":
            if key in ("escape", "enter"):
                answer_modal("")
                return
            if key == "b":
                LATEST_STATE["shop_bargain_prefix"] = True
                show_action_toast("Bargain: press item number [1..5] now", 1.8)
                return
            if LATEST_STATE.get("shop_bargain_prefix") and len(key) == 1 and key in "12345":
                LATEST_STATE["shop_bargain_prefix"] = False
                btok = f"b{key}"
                if btok in LATEST_STATE["modal_tokens"]:
                    answer_modal(btok)
                else:
                    show_action_toast(f"Cannot bargain item {key}", 1.8)
                return
            LATEST_STATE["shop_bargain_prefix"] = False
            if len(key) == 1 and key.lower() in LATEST_STATE["modal_tokens"]:
                answer_modal(key.lower())
            return
        _top80 = int((meta.get("range") or [1, 0])[1])
        if imode == "number" and _top80 > 6:                        # 0.8.0 (Oracle): the d12 page said "type it" and only the d20 listened
            buf = str(LATEST_STATE.get("num_input_buf") or "")
            if len(key) == 1 and key.isdigit():
                nb = (buf + key)[-2:]
                if int(nb) > _top80:
                    nb = key
                LATEST_STATE["num_input_buf"] = nb
                show_action_toast(f"You rolled {nb}? Press Enter.", 1.5)
            elif key == "backspace":
                LATEST_STATE["num_input_buf"] = buf[:-1]
            elif key == "enter" and buf.isdigit() and 1 <= int(buf) <= _top80:
                answer_modal(buf)
            return
        if key in ("enter", "escape") and meta.get("range") == [1, 6]:
            show_action_toast("Roll your die and press its number, 1 to 6.", 2.5)
            return
        if key == "escape":
            # 0.7.7 (Michael: "Esc did not work"): Esc leaves any window that can be left; a forced choice says so
            ev = meta.get("enter_val")
            if "" in (meta.get("tok_map") or {}):
                ev = ""                                  # the window has a Back / Leave: Esc is that button
            elif meta.get("id") in ESC_FORCED_CHOICE or (enter_must_ask(meta) and meta.get("id") != "shop_haggle_pick"):   # Esc swapped hands with Tanner too
                ev = None
            elif ev is None:
                ev = ""
            if ev is not None:
                answer_modal(ev)
            else:
                show_action_toast("Pick one of the choices to go on.", 2.0)
        elif key == "enter":
            ev = meta.get("enter_val")
            if ev == "" and str(meta.get("id") or "").startswith("cc_step_"):
                show_action_toast("Pick one of the choices to go on. Esc goes back a step.", 2.0)   # Enter was Back here
            elif enter_must_ask(meta) or ev is None:                 # 0.8.0, hand play: Enter said nothing at a story choice
                show_action_toast("Pick one of the choices to go on.", 2.0)
            elif ev is not None:
                answer_modal(ev)
        elif key == "space" and meta.get("id") in ("commute_roll", "city_event", "fallback"):
            answer_modal(meta.get("enter_val", ""))
        elif len(key) == 1 and key.lower() in LATEST_STATE["modal_tokens"]:
            answer_modal(key.lower())
    elif LATEST_STATE["waiting_pick"]:
        # Esc puts back the lifted Big Card; tray numbers/arrows/clicks ONLY select & inspect
        if key == "escape":
            if HIGHLIGHT_IDX is not None:
                set_highlighted_card(None)
            elif CAM.get("focus_tile_idx") is not None:
                toggle_miniature(True)
        elif key == "n" and LATEST_STATE.get("herald_entries"):
            toggle_herald_inspect()
        elif key in ("left arrow", "a"):
            if tray_entries:
                nxt = (len(tray_entries) - 1) if HIGHLIGHT_IDX is None else ((HIGHLIGHT_IDX - 1) % len(tray_entries))
                set_highlighted_card(nxt)
        elif key in ("right arrow", "d"):
            if tray_entries:
                nxt = 0 if HIGHLIGHT_IDX is None else ((HIGHLIGHT_IDX + 1) % len(tray_entries))
                set_highlighted_card(nxt)
        elif key == "enter":
            if HIGHLIGHT_IDX is not None and 0 <= HIGHLIGHT_IDX < len(tray_entries):
                sel = tray_entries[HIGHLIGHT_IDX]
                if sel["playable"]:
                    choose_candidate(sel["cand"])
                else:
                    show_action_toast(f"Cannot play {sel['name']}: {sel['reason']}", 2.2)
            else:
                request_end_week(force=False)
        elif key == "space":
            request_end_week(force=False)
        elif len(key) == 1 and key in "12345678":
            idx = int(key) - 1
            if idx < len(tray_entries):
                set_highlighted_card(idx)
    elif key == "escape":
        if time.time() < ESC_QUIT["until"]:
            application.quit()
        else:
            ESC_QUIT["until"] = time.time() + 3.0
            show_action_toast("Press Esc again to quit.", 3.0)


ESC_QUIT = {"until": 0.0}


def _panel_over_table():
    """True while the Standings window or the Market is open (their own layers handle the keys and clicks)."""
    m072, m0710 = sys.modules.get("grindline_ui072"), sys.modules.get("grindline_ui0710")
    return bool((m072 is not None and m072._STATE.get("standings") is not None)
                or (m0710 is not None and m0710._ST.get("hub") is not None))


CLEAN_HUD = None
ESC_FORCED_CHOICE = ("heart_dilemma", "heart_intake_dream", "deck_pack", "title_screen", "title_mode", "title_expansions",
                     "welcome_difficulty", "welcome_players", "career_offer", "cc_receipt",
                     "role_retire", "role_draft", "deck_target", "deck_replay")      # these need a pick; Esc tells you so instead
# r2 (Dexter): Esc or Enter on these four quietly took the first one: a card thrown away, a card kept, a rival aimed at, a card copied
# 0.7.18 (Oracle, week 5: Enter chose a career track for the season; Dexter read every window that asks): seven more. Enter used to take the
# Prestige Track, swap your hand with the first rival (the Clown), spend a won haggle, turn a favor down for the act, pick who comes with
# you, sell a repair for cash, and choose a square.
ENTER_FORCED_CHOICE = ("role_retire", "role_draft", "deck_target", "deck_replay",
                       "career_offer", "traveller_meet", "shop_haggle_pick", "favor_offer", "heart_bring_one", "keepsake_choice", "deck_space")


def enter_must_ask(meta):
    """True when Enter would choose for you. A window with one answer ("Carry on") still takes Enter."""
    toks = {str(v) for v in (meta.get("tok_map") or {}).values() if str(v)}
    return meta.get("id") in ENTER_FORCED_CHOICE and (len(toks) > 1 or (meta.get("id") == "shop_haggle_pick" and len(toks) == 1) or
                                                      (meta.get("id") in ("role_retire", "role_draft", "deck_target", "deck_replay") and meta.get("enter_val") in ("", None)))


if _CLEAN_HUD_MOD is not None:
    try:
        CLEAN_HUD = _CLEAN_HUD_MOD.CleanHudOverlay(camera.ui, ui_right=UI_RIGHT)
        CLEAN_HUD.mount_ursina()
    except Exception:
        CLEAN_HUD = None

if globals().get('_GL_LOAD0713'): _GL_LOAD0713.pump(0.90, 'Laying out town backdrop and table HUD...')
try:
    import grindline_ui072 as _UI072
    _UI072.install(globals())
except Exception as _ui072_exc:
    import traceback as _tb072
    _tb072.print_exc()
    print(f"[grindline3d] 0.7.2 interface layer failed to load, using the 0.7.1 layout: {_ui072_exc}")

try:
    import grindline_ui073 as _UI073
    _UI073.install(globals())
except Exception as _ui073_exc:
    import traceback as _tb073
    _tb073.print_exc()
    print(f"[grindline3d] 0.7.3 interface layer failed to load: {_ui073_exc}")
try:
    import grindline_ui074 as _UI074
    _UI074.install(globals())
except Exception as _ui074_exc:
    import traceback as _tb074
    _tb074.print_exc()
    print(f"[grindline3d] 0.7.4 interface layer failed to load: {_ui074_exc}")

try:
    import grindline_ui075 as _UI075
    _UI075.install(globals())
except Exception as _ui075_exc:
    import traceback as _tb075
    _tb075.print_exc()
    print(f"[grindline3d] 0.7.5 property layer failed to load: {_ui075_exc}")
try:
    import grindline_ui076 as _UI076
    _UI076.install(globals())
except Exception as _ui076_exc:
    import traceback as _tb076
    _tb076.print_exc()
    print(f"[grindline3d] 0.7.6 race strip and role layer failed to load: {_ui076_exc}")
try:
    import grindline_ui0710 as _UI0710
    _UI0710.install(globals())
except Exception as _ui0710_exc:
    import traceback as _tb0710
    _tb0710.print_exc()
    print(f"[grindline3d] 0.7.10 standees and travellers layer failed to load: {_ui0710_exc}")
try:
    import grindline_libhelp.screens as _LIBHELP   # 0.7.10.1: Card Library (C, F2) and Help (F1, ?)
    _LIBHELP.install(globals())
except Exception as _lh_exc:
    import traceback as _tblh
    _tblh.print_exc()
    print(f"[grindline3d] Card Library and Help failed to load: {_lh_exc}")
try:
    import grindline_ui0711 as _UI0711           # 0.7.11: add-on and signature standees on the lots
    _UI0711.install(globals())
except Exception as _u11_exc:
    print(f"[grindline3d] 0.7.11 lot standees failed to load: {_u11_exc}")

# --- GRINDLINE 0.7.15 / 0.7.13.3 UI Chrome, Shop Cards, LibHelp, Music & Loading Gate ---
import importlib as _il0713
for _m0713, _alias0713 in (("grindline_ui0713_shopcards", "_UI0713_CARDS"), ("grindline_ui0713_chrome", "_UI0713_CHROME"),
                           ("grindline_libhelp0713", "_UI0713_LIBHELP"), ("grindline_loading0713", "_UI0713_LOAD"),
                           ("grindline_music", "_UI0713_MUSIC")):
    try:                                          # each layer on its own: one failure must not stop the others
        if _BOOTLOG is not None:
            _BOOTLOG.mark(f"layer {_m0713}")
        globals()[_alias0713] = _il0713.import_module(_m0713)
        globals()[_alias0713].install(globals())
    except Exception as _e0713:
        import traceback as _tb0713
        _tb0713.print_exc()
        print(f"[grindline3d] {_m0713} failed to load: {_e0713}")
if _BOOTLOG is not None:
    _BOOTLOG.mark("layer grindline_ui0714 (music player, Sound & Music, Holiday Event)")
try:
    import grindline_ui0714 as _UI0714           # 0.7.14: music, Sound & Music panel, Holiday Event (GEM-235/236)
    _UI0714.install(globals())
except Exception as _u14_exc:
    print(f"[grindline3d] 0.7.14 music and Holiday Event failed to load: {_u14_exc}")

try:
    import grindline_ui0716 as _UI0716           # 0.7.16: one owner for window depth (no window draws through another), Pause
    _UI0716.install(globals())
except Exception as _u16_exc:
    print(f"[grindline3d] 0.7.16 window order failed to load: {_u16_exc}")
try:
    import grindline_ui0717_projects as _UI0717P     # 0.7.17: Weekend Projects, Rival Favors, the signposts
    _UI0717P.install(globals())
except Exception as _u17p_exc:
    print(f"[grindline3d] 0.7.17 projects and signposts failed to load: {_u17p_exc}")
try:
    import grindline_ui0717_market as _UI0717M      # 0.7.17: the exchange, the 401k, Auto-Invest, the Market window
    _UI0717M.install(globals())
except Exception as _u17m_exc:
    print(f"[grindline3d] 0.7.17 exchange windows failed to load: {_u17m_exc}")
try:
    import grindline_art0717 as _ART0717         # 0.7.17: every painted picture in its place
    _ART0717.install(globals())
except Exception as _a17_exc:
    print(f"[grindline3d] 0.7.17 art failed to load: {_a17_exc}")
try:
    import grindline_ui0717_table as _UI0717T       # 0.7.17: the big top bar and the picture cards in the hand (Dexter)
    _UI0717T.install(globals())
except Exception as _t17_exc:
    print(f"[grindline3d] 0.7.17 top bar and hand cards failed to load: {_t17_exc}")
try:
    import grindline_ui0717_pages as _UI0717G       # 0.7.17: the Goals and Stats windows in large print
    _UI0717G.install(globals())
except Exception as _g17_exc:
    print(f"[grindline3d] 0.7.17 Goals and Stats windows failed to load: {_g17_exc}")
try:
    import grindline_ui0718 as _UI0718           # 0.7.18: Finish My Season in the window
    _UI0718.install(globals())
except Exception as _u18_exc:
    print(f"[grindline3d] 0.7.18 Finish My Season windows failed to load: {_u18_exc}")
try:
    import grindline_bigprint as _BIGPRINT          # 0.7.18: the windows in large print, with the paintings (Dexter)
    _BIGPRINT.install(globals())
except Exception as _bp_exc:
    print(f"[grindline3d] 0.7.18 large print windows failed to load: {_bp_exc}")
try:
    import grindline_fullart080 as _FULLART080       # GEM-716: the whole painted card beside the play window
    _FULLART080.install(globals())
except Exception as _fa_exc:
    print(f"[grindline3d] full card beside the play window failed to load: {_fa_exc}")
try:
    import grindline_ui080 as _UI080             # 0.8.0: the welcome, feats and your own page
    _UI080.install(globals())
except Exception as _u80_exc:
    print(f"[grindline3d] 0.8.0 welcome and skills windows failed to load: {_u80_exc}")
try:
    import grindline_ui081 as _UI081             # 0.8.1: two to four people at one computer
    _UI081.install(globals())
except Exception as _u81_exc:
    _UI081 = None
    print(f"[grindline3d] 0.8.1 table for more people failed to load: {_u81_exc}")
try:
    import grindline_keys081 as _KEYS081         # 0.8.1: the keyboard works every first screen
    _KEYS081.install(globals())
except Exception as _k81_exc:
    print(f"[grindline3d] 0.8.1 keys failed to load: {_k81_exc}")
try:
    import grindline_tips082 as _TIPS082         # 0.8.2: a note on every button the pointer rests on
    _TIPS082.install(globals())
except Exception as _t82_exc:
    _TIPS082 = None
    print(f"[grindline3d] 0.8.2 button notes failed to load: {_t82_exc}")
if _BOOTLOG is not None:
    _BOOTLOG.mark("layers loaded; freezing the town's props")
    _BOOTLOG.install(globals())


def _still(ent):
    """The town's props never move by themselves: spare Ursina from visiting each of them every frame."""
    for _c in ent.children:
        if type(_c) in (Entity, Text) and not callable(getattr(_c, "update", None)):
            _c.ignore = True
        _still(_c)


_still(town_root)
WORKER_THREAD = threading.Thread(target=_engine_worker_guarded, daemon=True)
WORKER_THREAD.start()
if _BOOTLOG is not None:
    _BOOTLOG.mark("start-up code finished, entering the main loop")
app.run()

# 0.7.2: the 0.6.3 "UI Kit v3 hooks" that sat here, after app.run(), never executed. Their work now lives in
# grindline_ui072.py, which is installed above, before app.run().
