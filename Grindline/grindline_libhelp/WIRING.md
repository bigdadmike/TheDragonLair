# Card Library and Help: wiring note for the 0.7.10 build

Folder: `grindline_libhelp/` (drop it into the Grindline folder as is). Nothing else in the game changes until
the build adds the lines below. Michael asked for: a searchable Card Library showing every card's front, back,
description and what it is (deck, item, upgrade, event...), and a help system with a searchable index.

## Files
| File | What it is |
|---|---|
| `catalog.py` | Reads every data file and builds one list of 696 entries (cards, items, upgrades, events, headlines, travellers, places, Market offerings, the Heart, setup). No card text is copied: it is read from the game's JSON each time. Stdlib only. |
| `helpdex.py` | Help topics, search, A to Z index, links into the Library. Numbers are `{@file.path}` tokens read from the data files. Stdlib only. |
| `help_topics.json` | The Help words: 42 topics in 9 groups. Topics not yet in a build carry a status and flip to "in build" on their own (`live_if`) when their file or key appears. |
| `screens.py` | The two Ursina screens (pastel bubble buttons from `grindline_bubble`, the game's own card painter for the normal side, Prism's art for the front). |
| `tests/test_libhelp.py` | 35 data checks: every id in every data file is in the Library, search and filters, every Help number and link, the 0.7.10 adapters. |
| `tests/test_libhelp_screens.py` + `tests/lh_play.py` | 41 checks driving both screens inside the real `grindline3d.py` (stand-in Ursina), at the title screen and in week 2. Set RENDER_DIR to keep pictures. |
| `tests/preview/` | Quill's `grindline_travellers_text.json` and `grindline_market_text.json`, only so the adapter test can run before 0.7.10 ships. Not loaded by the game. |

## The one required change (grindline3d.py)
After the `grindline_ui076` install block, before `WORKER_THREAD` starts:

```python
try:
    import grindline_libhelp.screens as _LIBHELP
    _LIBHELP.install(globals())
except Exception as _lh_exc:
    import traceback as _tblh
    _tblh.print_exc()
    print(f"[grindline3d] Card Library and Help failed to load: {_lh_exc}")
```

`install()` does this, and nothing more:
- C or F2 opens the Library, F1 or ? opens Help (while nobody is typing a name).
- Replaces `open_help_modal` so the existing Help icon, F1 and ? open the new Help. The old one stays as `open_help_modal_061`.
- Wraps the main `input()` so the game ignores every key while either screen is up (typing "bike" never opens the Shop), and sets `LATEST_STATE["heart_text_active"]` while open so the B/I/X/L/P/T hotkeys in the other layers stay quiet; it puts the old value back on close.
- Adds `open_card_library(query="", kind=None, group=None, select=None)` and `open_help_index(topic=None, query="")` to the game's globals, for buttons.
- Adds two colour families (`event`, `headline`) to `CARD_TYPE_PALETTE` with setdefault.

## Buttons to add (pastel bubbles, like every other button)
1. Title screen: add **Card Library** and **Help** beside Field Guide. Their answers call `open_card_library()` and `open_help_index()` and keep the title menu open behind (the screens sit in front at z -0.30 and close with Esc).
2. In game: add a **Library** icon next to the Help icon in the top-right row (book or card-fan icon), `on_click = lambda: (play_sfx("ui_click"), open_card_library())`. The Help icon needs nothing: it already calls `open_help_modal`, which now opens the new Help.
3. Optional: in the card window (click a card in the rack), a small "In the Library" link: `open_card_library(select=card_id)`.
4. Optional, Market hub (0.7.10): a "?" on each Market window: `open_help_index("insurance")`, `"stocks"`, `"shop"`, `"property"`, `"herald"`.

## Keys inside the screens
Type to search · Backspace · Up/Down · Page Up/Page Down · wheel · Tab = next tab · Enter = zoom the selected card ·
Esc closes the top screen (Library opened from Help goes back to Help).

## Data the 0.7.10 build adds: what the Library picks up by itself
- `grindline_market_text.json` (Quill GEM-222, in Drops/GRINDLINE/design): copy it into the game folder. The Library then shows Quill's plain description for all 55 Market items (insurance, stocks, big buys, shop items, counters) instead of the design notes.
- `grindline_travellers.json` (Clock GEM-214) and `grindline_travellers_text.json` (Quill GEM-215): the five travellers appear under Travellers with Quill's names and hellos. The adapter reads Clock's file as `{"travellers": {id: {...}}}` or a list of `{id: ...}`, and shows a `desc`, `effect_line` or `text` field as the effect. Please give each traveller a one-line `desc` in plain words. Once `grindline_travellers.json` exists, Help's Travellers topic drops its "Coming in the next build" badge.
- Standee art in `art/standees/` (postman.png, clown.png, bandit.png, tax_man.png, ice_cream_man.png, barnaby.png, standee_prop_*.png) shows as the front picture.
- When the Market hub ships as `grindline_market.py`, Help's Market topic drops its badge. If the file has another name, change `live_if` on the `market_hub` topic in help_topics.json.
- When the improvements land as `signature_builds`, `improvements`, `visits` and `lottery` blocks in `grindline_property.json` (the shape in Gandor's DRAFT json), the Library lists the Villa, B&B and add-ons, and those Help topics drop their badges.

## Packaging
Ship the folder without `tests/preview/` if you like (tests skip that check when it's missing). Nothing writes to disk.

## Checked / not checked
Checked: both test files pass on 0.7.9 (35/35, 41/41); tools/test_074_suite, test_078_fixes and test_079_art still pass with the folder present; stand-in renders of every screen state.
Not checked: the real Ursina window (not installed in the cloud seat), so text sizes, the bubble textures and the
wheel/keys should get one look on Michael's PC.
