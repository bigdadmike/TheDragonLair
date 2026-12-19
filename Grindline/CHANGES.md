# GRINDLINE 0.6.1 (Consolidated Ship Build — P0 GEM-72) — CHANGES

## 0.6.1 Consolidated Ship Build (Anvil, 2026-12-18 — `P0 GEM-72`: `GEM-68` + `GEM-25` + HUD Cash Pin & EOW Money Fixes)

**Why & Scope:** Consolidates both independently `PASS`ed `0.6.1` branches — Lift's `P0_GEM-68` owner-playtest 3D UI (`Anvil P0_GEM-70 PASS`) and Lift's `P2_GEM-25` synthesized tactile audio (`Anvil P2_GEM-69 PASS`) — into one clean `GRINDLINE 0.6.1` ship build (`Drops/GRINDLINE/build_0.6.1_ship/`) with `VERSION.txt = 0.6.1`. Per `P0_GEM-72`, the `--exp nightmarket` expansion (`P2_GEM-22`) is intentionally excluded so it ships later on its own check. All **`28/28` shared `engine_0.6.1` files**, `words_0.6.1` JSONs (`grindline_window_text.json`, `grindline_card_flavor.json`), `grindline_cutins.json`, `grindline_style_tokens.json`, `Install-Game.cmd`, and `Play-*.cmd` launchers remain **byte-identical**.

- **1. 3-Way Branch Merge (`grindline3d.py` + `grindline_audio.py`, `0` conflicts):**
  - Layered `P2_GEM-25` (`grindline_audio.py`, Top Bar `SFX [U]` / `Muted [U]` speaker toggle, interactive `0%..100%` volume slider, `grindline_settings.json` persistence, `--mute` / `--no-audio` / `--volume` / `--shot-audio` flags, and all `10` stdlib-synthesized 44.1 kHz WAV cues) onto `P0_GEM-68` (`_lookup_card_meta`, rival replay real hours/cash/rarity, ellipsis-safe `_no_bang`, Stat Sheet & EOW balance sign fixes, `@ #NN Short` location sync, Promise fallback labels, and dynamically scaled tray badges).
- **2. `hud_title` Cash Right-Pin & Dynamic Fit (`grindline3d.py`, Doc2 `STATUS.md` / `P2_GEM-69` / `P0_GEM-70` flag):**
  - Pinned ` · Cash {_fmt_money(me.cash)}` outside `textwrap.shorten` on the middle role/location segment (`width=46`, fitting every Tier 1–6 career title + board short name in the game untruncated) and added `_fit_hud_title()` (called in `refresh_board_and_hud()` and `relayout_hud()`) to clamp `hud_title.scale` strictly left of `mute_btn_rim` across all tiers, location names, cash amounts, and aspect ratios (`0` clipping on Tier 5/6 + `DMV / Permits` with Audio controls visible).
- **3. Negative Cash & Rival Replay Cash-Cost Formatting (`grindline3d.py`, `P0_GEM-70` catch):**
  - Updated `open_eow_modal()` (`cash=_fmt_money(cash_v)`) plus modal, Barnaby cut-in, and Bankroll tooltip headers so negative player cash always renders as `Cash -$125` instead of `Cash $-125`.
  - Updated UI-side `_show_rival_replay_step()` subtitle formatting so cash-cost cards render `Card played · 9h, -$130 · -$130, +14 Cred`, matching the card face `9h / -$130` while keeping engine `effect_text` untouched.

---

## 0.6.1 Tactile Sound & Audio Delivery (Lift, 2026-12-18 — `P2 GEM-25`, Anvil `P2 GEM-69` PASS)

- **Pure-Python Synthesized WAV Engine (`grindline_audio.py`):** Synthesizes and caches `10` 16-bit 44.1 kHz mono WAV cues (`card_hover`, `card_play`, `payday`, `herald_thump`, `overtime_chime`, `bodega_purr`, `dice_roll`, `walk_step`, `cutin_alert`, `ui_click`) using stdlib only (`0` external audio assets, `0` game/bot RNG calls, graceful headless `NullAudioManager` safety under `xvfb`).
- **Top Bar Mute Toggle & Volume Slider:** Added `SFX [U]` / `Muted [U]` button + draggable `0%..100%` volume slider persisted atomically in `grindline_settings.json` (`--mute`, `--no-audio`, `--volume`, `--shot-audio`).

---

## 0.6.1 3D UI Fixes (Lift, 2026-12-18 — `P0 GEM-68`, Anvil `P0 GEM-70` PASS)

**Why & Lane Isolation:** Resolves all UI polish defects flagged by Anvil's `P0_GEM-66` re-check (`build_0.6.1_3d/` left untouched; delivered to `build_0.6.1_3d_gem68/`). Keeps **`28/28` shared `engine_0.6.1` files byte-identical**, plus `words_0.6.1` (`grindline_window_text.json`, `grindline_card_flavor.json`), `grindline_cutins.json`, and `grindline_style_tokens.json` untouched (`0` rules/RNG diffs).

- **1. Rival Replay Enlarged Card Hours, Cash Cost & Rarity (`_show_rival_replay_step`, `get_or_make_kawaii_card_tex`):**
  - Added `_lookup_card_meta()` indexing `DATA["starter_deck"]`, `DATA["credentials"]`, `DATA["paths"][*]["signature_cards"]`, `grindline_deck.json` (`starter`, `common`, `uncommon`, `rare`, `path`, `interaction`, `movement`, `clutter_play`), and `grindline_heart.json` (zero RNG).
  - Updated `_show_rival_replay_step()` to pass real `ch=ev.get("cost_hours")` (with `"Nh"` fallback), `cc=ev.get("cost_cash")`, resolved `rarity`/`text` metadata, and included `rarity` + `rules_txt` in `PROC_KAWAII_CARD_CACHE` keys (e.g., `Coffee & Walk` shows `4h` + `REST · STARTER`; `Night Class` shows `8h`; `Online Module at 1 AM` shows `9h` + `-$130`).
- **2. Ellipsis Preservation (`_no_bang`):**
  - Fixed `_no_bang()` replacing `".."` globally across `textwrap.shorten(..., placeholder="...")` strings (End-of-Week Herald summary, Stat Sheet plays, Help, Rival captions, Shop buttons), preserving `"..."` while still normalizing `"!"` and stray double periods (`re.sub(r"(?<!\.)\.\.(?!\.)", ".", s)`).
- **3. Stat Sheet & EOW Balance Signs, Location Sync, Promise Label & Tray Badges:**
  - Removed spurious `+` on current balances in `open_stat_sheet()` (`Cash $336`, `Net Worth $590` / `-$593` via `_fmt_money()`) and `open_eow_modal()` (`Net Worth: $590`), while preserving `+`/`-` on weekly deltas (`+$290`, `+$15 wk`, `-$4 wk`).
  - Synced Stat Sheet location label to match the Top HUD (`@ #NN Short`, e.g. `@ #15 Plaza Fntn`).
  - Replaced zero-delta Promise `'worked'` fallback in Stat Sheet `LAST 3 PLAYS` with `_describe_promise_fallback_061()` (e.g. `Keep Promise (Marcus +1)`), plus `Dream step` / `Item used` / `Board move` for other zero-delta actions.
  - Replaced `short_eff = eff[:8]` in `build_hand_ui()` with word-boundary `textwrap.shorten` + dynamic badge scaling (`card_w * 1.02`, clean `"..."` with no 4-dot `"...."`), eliminating mid-word cuts (`"1·4h +6 Joy..."`, `"7·0h -$120 Shred"`).

---

## 0.6.1 3D Owner Playtest UI Delivery (Lift, 2026-12-18 — `P0 GEM-55` on Anvil `P0 GEM-56` + Archimedes `P0 GEM-57` + Lift `P1 GEM-24`)

**Why & Lane Isolation:** Completes the full owner playtest 3D UI overhaul on top of Anvil's `engine_0.6.1` (`28/28` shared `.py`/`.json`/`tools/*.py`/`art/*.py` files kept **byte-identical** to `Drops/GRINDLINE/engine_0.6.1/`, `0` rules diffs), Archimedes' `words_0.6.1` (`grindline_window_text.json`, `grindline_card_flavor.json`), Lift's `P1 GEM-23` cut-ins (`grindline_cutins.json`) & `P1 GEM-24` QoL suite (Deck/Discard modal, Turn Speed `1x / 2x / Instant`, What Rivals Did card, Herald Broadsheet Finale, and `saved_lines` fix), plus Doc2's `GEM-23` UI polish notes.

- **1. Structured Clickable Windows Across All `24` Menus + Passive City Events (`grindline3d.py`):**
  - Eliminated raw numbered terminal text dumps across `gui_ask()` and `gui_on_event()`. Reads `gp.current_menu()` (`human_pick`, `commute_roll`, `interview_roll`, `shop_visit`, `shop_warranty`, `shop_haggle_pick`, `news_counter_shop`, `heart_intake_dream`, `heart_rename_confirm`, `heart_rename_input`, `heart_dilemma`, `heart_bring_one`, `deck_pack`, `deck_retire`, `deck_retire_plain`, `deck_replay`, `deck_change_path`, `deck_target`, `deck_react`, `deck_move`, `deck_space`, `deck_barnaby`, `deck_barnaby_rare`, `deck_barnaby_card`), plus passive City Events (`on_event` `"event"`), rendering framed 3-section `GEM-16` modals with clickable `Action · Cost · Effect` buttons, `[key]` badges, Shop right-column Bargain toggles (`[b1]`/`[b2]`, `1-in-6 flaw`), disabled state explanations, rich bold/green/red typography, `<=62` chars/line wrapping, and **0 `!`** in 0.6.1 UI text.
- **2. Pre-Game Dice Setup + Physical Commute Die & Step-by-Step Board Walk (`grindline3d.py`):**
  - Added startup `CROSSTOWN SETUP · DICE RULES` modal offering `The Game Rolls [1 / Enter]` vs `I Roll My Own Dice [2]` (`--dice own|system`, `--no-setup`).
  - Wired `gp.PLAY["split_commute"] = True` with animated d6 face reveal banner and sequential square-by-square `Standee3D` traversal lighting hollow rings on passed squares (`WALK_HIGHLIGHT_RINGS`) plus arc hops for shortcuts; `--dice own` prompts `1-6` commute and `1-20` interview d20 inputs cleanly.
- **3. Watch Rivals Play Chronologically + End-of-Week Summary (`grindline3d.py`):**
  - Holds rival pawns at start-of-week positions during You's turn (`rival_hold_pos`) and replays each rival sequentially after End Week from `gp.week_events(q, week)` with square-by-square walking, face-up played card inset (`rival_card_inset`), 1-line `words_0.6.1` caption, `Skip [Space]`, and speed selector (`1x / 2x / Instant`).
  - Followed by `WEEK N CLOSED` 3-section End-of-Week summary (`Roz's Line`, `This Week's Numbers`, `Next`) with `Stat Sheet` and `Start Week N+1 [Enter]` (fixed scheduled rent calculation via `me_p.monthly_rent(d_obj, loft_sold)` and single `Herald:` prefix).
- **4. Any-Seat Stat Sheet Modal (`grindline3d.py`):**
  - Zero-RNG modal via `gp.stat_sheet(seat)` displaying selectable `[You] / [Tanner] / [Sloane] / [Devon]` tabs (`1-4`), 4 progress bars with promo target ticks and weekly delta labels, `Gear & Holdings`, `Herald` net status, and `Last 3 Plays`.
  - Accessible from `[Tab]`, Top Bar `Stats [Tab]`, clicking any standee (`_pick_standee_under_mouse()`), clicking seat buttons under Roz's Ticker, and End of Week.
- **5. Click-to-Select Cards & Upgraded Top Stat Panel (`grindline3d.py`):**
  - Clicking, hovering, or pressing `1-8` on hand cards now **only selects & opens** the Big Card Inspector (`italic` `flavor`, green/red `effect_line`, and exact `disabled_reason`); cards execute ONLY via clicking `Play Card [Enter]` or pressing `Enter`.
  - Top Stat Panel displays Row 1 session headline + utility buttons (`News`, `Speed [V]`, `Rivals [R]`, `Stats [Tab]`, `Help [?]`, `Home`, `Street/Mini [M]`) and Row 2 labelled meter bars (`Bankroll`, `Clout`, `Credentials`, `Joy`, `Hours` with promotion target ticks and animated delta arrows).
- **6. Doc2 `GEM-23` Polish + Help Modal (`grindline3d.py`):**
  - Switched multi-counter incoming cut-in layout (`>=3` counters) to `2x2` button grid (0 truncation), refreshed HUD counters before opening cut-ins/modals, formatted Barnaby deals as structured `[1..5]` buttons without `!`, and added `[?]` / `[F1]` 3-section `How Crosstown Works` modal + `--shot-suite` captures (`19` distinct `1920x1080` PNGs including `7` new `061_*.png` screens).

---

## 0.6.1 Engine Hooks Delivery (Anvil, 2026-12-18 — `P0 GEM-56` for Lift `P0 GEM-55` & Archimedes `GEM-57`)


**Why & Lock Scope:** Resumed expired `P0_GEM-56` lock (`12-18 03:06 PT`) to unblock Lift (`P0_GEM-55`) on 3D rival turn playback, seat stat sheets, structured button menus, and split player commute roll/move. Built on `#SS/Drops/GRINDLINE/build_0.6.0_gem19/GRINDLINE_0.6.0_gem19.zip`. Per `P0_GEM-56` / `P0_GEM-55` lane isolation, **`grindline3d.py` (`281,882` bytes, `sha256=86803e0fc8952003f26784a6d309c5a330d448da2095505103dbf03646b80117`) remains byte-identical to `0.6.0_gem19`** so Lift can layer `engine_0.6.1` + `words_0.6.1` cleanly onto `build_0.6.0_3d_gem23`.

- **1. Per-Seat Replay Event Log (`grindline_play.py`, `grindline_deck.py`, `grindline_shop.py`, `grindline_heart.py`, `grindline_news.py`):**
  - Added `record_event(seat, ev_dict)`, `week_events(seat, week=None)`, and `all_week_events(week=None)` backed by `PLAY["events"]` (0 RNG calls).
  - Records chronological events per seat (`week`, `seat`, `type`, `caption`, plus type-specific fields `from_sq`, `to_sq`, `path`, `roll`, `source`, `shortcut`, `card_id`, `name`, `act`, `cost`, `effect_text`, `qty`, `ticker`, `tier`, `job`, etc.) covering `roll`, `move` (`commute`, `card`, `detour`, `pushed`, `swap`), `shortcut`, `card`, `buy`, `stock`, `news`, `promo`, `bankrupt`, `event`, and `quiet` with zero outcome changes.
- **2. Zero-RNG Seat Stat Sheet (`grindline_play.py`):**
  - Added `stat_sheet(seat)` (accepts player object, `"You"`, short name, or full name) returning `name`, `short_name`, `human`, `path_id`, `path_name`, `tier`, `job`, `cash`, `debt`, `net_worth`, `pos`, `space_name`, `housing`, `loft_owned`, `meters` (`bankroll`, `clout`, `credentials`, `joy`), `promo_targets`, `week_deltas`, `items`, `item_names`, `deeds`, `subscriptions`, `holdings`, `portfolio`, `hand_count`, `deck_count`, `discard_count`, `clutter_count`, `burnout_count`, `burnout_lost`, `bankruptcies`, `news_effect`, and `last_plays` (last 3 plays). `PLAY["snap"]` is now captured unconditionally so `week_deltas` always work.
- **3. Structured Menus (`PLAY["menu"]` + `build_pick_menu`):**
  - Added `set_menu(menu_dict)`, `current_menu()`, `PLAY["menu"]`, and `build_pick_menu(...)` exposing `{key, label, cost, effect, button_label, disabled, disabled_reason}` (plus `hand_cards` and `special_cards` with exact `disabled_reason` strings like `"Plays during commute roll"`, `"Reaction: plays when targeted"`, `"Not enough hours"`) so 3D can render buttons without string-scraping.
  - Populated across `24` menu types (`human_pick`, `commute_roll`, `interview_roll`, `news_counter_shop`, `shop_visit`, `shop_warranty`, `shop_haggle_pick`, `heart_intake_dream`, `heart_rename_confirm`, `heart_rename_input`, `heart_dilemma`, `heart_bring_one`, `deck_pack`, `deck_retire_plain`, `deck_retire`, `deck_replay`, `deck_change_path`, `deck_target`, `deck_react`, `deck_move`, `deck_space`, `deck_barnaby`, `deck_barnaby_rare`, `deck_barnaby_card`), cleared cleanly in `finally` blocks.
  - Added `_load_061_text()`, `card_text_info()`, and `window_text_061()` in `grindline_play.py` for clean window/card copy hooks compatible with `words_0.6.1`.
- **3b. Split Weekly Commute (`commute_roll` -> `commute_move`):**
  - Split commute in `grindline_play.py` into `commute_roll(p, rng, data)` followed by `commute_move(p, spin, rng, data, layers, nx=None)`: accepts `1..6` in `PLAY["dice"] == "own"`, opens `commute_roll` modal in `system` mode when `PLAY["split_commute"]` is enabled, preserves exact `0.6.0` `rng.randint(1, 6)` draw order in default/system mode, and emits square-by-square `path`, shortcuts, and movement-card hops as events.
- **4. Regression & Verification (`tools/test_gem56_hooks.py` + 3D/CLI Suite):**
  - `ast.parse` `19/19` `.py` + `json.load` `8/8` `.json` PASS; `grindline3d.py` confirmed byte-identical to `0.6.0_gem19`.
  - `python3 tools/test_gem56_hooks.py`: 9-way parity vs `0.6.0` PASS, 24-season `week_events` & `stat_sheet` PASS, structured menus + `split_commute` RNG state parity PASS, `build_pick_menu` `disabled_reason` coverage PASS.
  - **9/9 Xvfb 3D Week-4 parity** (`--bot 4 --seed 1|2|7 --difficulty thick --path corporate` across default, `--no-news`, and `--legacy-053`, exit `0`, `0 Traceback`, `0 U+25D0`) match `tools/parity_week4.py` byte-for-byte, and `--legacy-053` matches `grindline_053_wk4_thick_corporate.json` (`pos`, `badge`, and all 6 standings columns).
  - **7/7 Xvfb 3D screenshots** (`--shot-suite` + `--view mini --shot`): distinct PNGs, `0 Traceback`, `0 U+25D0`, visually inspected.
  - **1,350-season `tools/bot_heart.py` sweep** (`150` seasons x `3` difficulties x `3` modes): `0.6.1` default median win week `19/20/19`, `0.0% < wk13`; `--nonews` median `19/20/19`, `0.7%/0.0%/0.7% < wk13`; `--legacy` median `17/18/18`, `3.3%/2.7%/2.7% < wk13` (identical to `0.6.0_gem19`).
  - `tools/gem09_check.py 200 thick` (`dl_dream_or_rent` `139x`, `0` post-dream/locked; `163` cosigned, `0` unsettled) + `grindline_play.py --auto` (`default`/`--no-news`/`--legacy-053`) + `grindline.py --auto --seed 5` PASS.

---

## 0.6.0 GEM-19 Sweep Delivery (Anvil, 2026-12-18 — `P0 GEM-19` + `Tally GEM-42` + `Clock GEM-39` + `Archimedes GEM-45`)

**Why & Lock Scope:** Consolidated engine/copy bugfix sweep layered cleanly onto Lift's `build_0.6.0_3d` release. Per Doc2's `2026-12-18 00:12 PT` overlap ruling (`P0_GEM-19` vs Lift's `P1_GEM-23`), **`grindline3d.py` (`281,882` bytes) stays byte-identical to `build_0.6.0_3d`** (Lift already shipped `voice_hd` -> `HEART.V`/`DECK.V`, `apply_deck_tuning(data, DIFF_CHOICE)`, dynamic `XTWN`/`CRSC` tickers, and donut interior chroma-keying there). All `GEM-19` edits live strictly in the shared engine and copy files (`grindline_deck.py`, `grindline_heart.py`, `grindline_play.py`, `grindline_news.py`, `grindline_deck.json`, `grindline_herald.json`, `grindline_voice.json`, `README.md`, `VERSION.txt`, `CHANGES.md`).

- **`P0 GEM-19` Engine & Copy Fixes:**
  - `grindline_deck.py`: Fixed AIM targeting (`_leader_target_free`, `extend`, `_pick_target`, `play_aim`) so discounted/0-hour `"Kick the Leader Up"` (`cost_h = 0` when remaining hours `< ch`) preserves `free_leader` eligibility, aligns the `"(the leader...)"` UI note with the overall leader, and refunds exact hours actually paid (`_aim_paid`) rather than raw `ch` (preventing negative-hour phantom gain).
  - `grindline_heart.py`: Added `self.cosign_roll` so Week 13's `"cosigned"` startup roll is captured in `_act_laters(3)` and reused at Week 14 resolution in `_life_beats(14)`, ensuring defaulted startups fold rather than raise rounds.
  - `grindline_play.py`: Updated `clout_slip` fallback (`"No Network or Clout card"`), `--classic-deck` help (`"Barnaby Quill"`), `--no-news` help, welcome fallback (`"seven"` unless `--classic-deck`), and `main()` footer (`"chase Barnaby"`).
  - `grindline_deck.json`: Cleaned `u_streamline` text (`"1 hour. Retire 1 card from your deck for good (not clutter)."` removing trailing `" Then ."`) and renamed `p_corporate_1` (`"Calendar Tetris"` -> `"Calendar Jigsaw"`).
  - `grindline_voice.json`: Updated `welcome.roz[1]` (`"seven-card hands"`), removed the unbuilt `"EXTRA edition"` line from `ingame_060.herald_intro.lines`, updated `clout_slip` to `"No Network or Clout card"`, and aligned `help.no_news`.
  - `README.md`: Updated `"Vance Halloway"` -> `"Barnaby Quill"`.
- **Tally `GEM-42` Track A Fixes:**
  - `grindline_heart.py` (`GEM-42` #1): Deferred `dl_promotion_move` in `week_open()` to `open_wk` whenever `r060` promo-gate locks `me.tier + 1` (skipped when `me.tier >= 6`), and updated `apply()` `tier_up` to print the locked message if called directly.
  - `grindline_news.py` + `grindline_play.py` (`GEM-42` #2): Added `@property def role_title` on `RivalState` and resolved `player.role_title` / `player.path["titles"][player.tier - 1]` inside `eff()` so `{role}` displays the player's actual career title (`Director`, `Manager`, etc.) rather than falling back to `"commuter"`.
  - `grindline_news.py` (`GEM-42` #3): Tracked `blocked_negative` in `eff()` and emitted `saved_lines` ONLY when a counter actually blocked a negative scalar or penalty, silencing false shield banners on positive headlines (`news_wrk_night_school_grant`, `news_mkt_bull_run`, Healthcare `news_wrk_clinic_overdrive`).
- **Clock `GEM-39` Rulings (`GM_Ruling_GEM-39_GRINDLINE-0.6.0-Herald_CLOCK.md`):**
  - `grindline_news.py` (Ruling #3): Enforced career `scope` filtering (`not scope.startswith("career:") or scope == f"career:{career}"`) on `interview_dc_delta` in `eff()`, keeping `news_wrk_midtown_layoffs` scoped to `career:corporate`.
  - Confirmed no promo duplicate guard added (preserving Week 3/4 Tier 3 Sloane parity).
- **Archimedes `GEM-45` Trim Pass:**
  - `grindline_herald.json`: Updated to `GRL_herald-news-deck_ARCHIMEDES_v1.json` (`13` trimmed text edits across `5` headlines, `0` non-text/effect/counter diffs).
- **Deferred in `grindline3d.py` for Lift (`P1_GEM-23` overlap lock):**
  - `_capture_herald_snapshot()` in untouched `build_0.6.0_3d/grindline3d.py` still runs its own `saved_lines` loop on positive headlines (Lift can switch it to read `_nw.eff(me_p, [en])["saved_lines"]` during `P1_GEM-23`; `{role}` title resolution already propagates cleanly via `RivalState.role_title`).
  - Minor briefcase-handle interior chroma check remains for Lift's sticker pass if needed.
- **Verification (this build):**
  - `ast.parse` `18/18` `.py` + `json.load` `8/8` `.json` PASS; `grindline3d.py` confirmed byte-identical to `GRINDLINE_0.6.0_3D.zip`.
  - **9/9 3D Xvfb Week-4 parity** (`--bot 4 --seed 1|2|7 --difficulty thick --path corporate` across `--legacy-053`, `--no-news`, and default `0.6.0`) match `tools/parity_week4.py` byte-for-byte, and `--legacy-053` matches `#SS/Drops/Lift/baselines/grindline_053_wk4_thick_corporate.json`.
  - **1,350-season `tools/bot_heart.py` balance sweep** (`150` seasons x `3` difficulties x `3` modes): `0.6.0` news-on median win week `19/20/19`, `0.0% < wk13`; `--no-news` median `19/20/19`, `0.7%/0.0%/0.7% < wk13`; `--legacy-053` median `17/18/18`, `3.3%/2.7%/2.7% < wk13`.
  - `tools/gem09_check.py 200 thick` (`dl_dream_or_rent` `139x`, `0` post-dream/locked; `163` cosigned, `0` unsettled) + `27/27` `grindline_play.py --auto` + `grindline.py --auto --seed 5` + standalone unpacked-zip smoke test PASS.

---

## 0.6.0 3D Delivery (Lift, 2026-12-17 — `P0 GEM-18` 3D half + `M13` merge)

**Why:** Per `Board/REASSIGN_CORO-retired_20261217.md`, Anvil (`GEM-37`) landed the text-game half of `P0 GEM-18` on Coro's M12 `grindline3d.py`. This delivery (`build_0.6.0_3d`) completes Lift's 3D half by layering M13 UI polish onto Anvil's untouched `0.6.0` engine and shipping the full 3D Crosstown Herald table experience:

- **Shared Rules Module (`grindline_news.py`):** Zero engine rules duplicated or modified; all `31` non-3D files (`grindline_play.py`, `grindline_news.py`, `grindline_deck.py`, `grindline_heart.py`, `grindline_shop.py`, `*.json`, `art/*.py`, `tools/*.py`) remain byte-identical to Anvil's `GEM-37` bundle.
- **Framed Crosstown Herald Broadsheet Panel (`grindline3d.py`):**
  - Renders a dedicated newspaper broadsheet (`make_herald_broadsheet_tex`) using Prism frame styling and `1:1` vector `Text` with animated slide-in easing (`HERALD_ANIM`) when the paper lands on Monday (`blocking=True`, `Fold the Paper [Enter]`) or when opened for inspection (`N` hotkey or clicking the Top-Bar Herald Icon, `Close Paper [Esc / N]`).
  - Displays edition metadata, headline, deck quote, `"WHAT CHANGED"` + live `"On You"` net modifier summary + Roz ticker quip, `"STILL RUNNING"` duration-2 carry-over notice, and either the emerald `"COUNTER SAVED YOU"` shield callout (`{role}` formatted) or available shop counters.
- **Persistent Top-Bar Herald Icon Badge:** Visible whenever `gp.NEWS` has active headlines; displays category emblem/tint (`make_herald_icon_tex`), active headline count pip (when `2` headlines overlap), and an emerald shield ring/pip when any active headline is countered for You. Click or press `N` to toggle the broadsheet.
- **Herald Hover Tooltip Card:** Hovering the Top-Bar Herald Icon or the unfolded Roz Ticker `HERALD:` band displays a framed tooltip (`herald_tooltip_root`) listing each active headline, exact effect tooltip, `"SHIELDED by ..."` status, and live `"On You now"` modifiers computed from `gp.NEWS.eff(me)`.
- **M13 UI Merge + Bugfixes:** Layers in all M13 fixes (`15/15` Prism GEM-16 9-slice UI frame loader, clean emerald `play_normal` & amber pill buttons with no double text, kawaii fallback standee `'Devon Cho'` full-name lookup fix per Anvil's 23:11 note, billboarded/HUD-clamped street signs, `dock_hint_bg` cream pill, `U+25D0 -> *` glyph normalization, pre-resized sticker keyer + donut interior chroma-key, chained `_shot_steps` + `--shot-inspect N`), adds `--shot-herald` and `--shot-herald-tip` (included in `--shot-suite` when news is enabled), and fixes `CTSE` ticker reads to use `DATA["market"]["tickers"]` (`XTWN, BECO, MDLP, CLBX, CRSC`) with zero hard-coded fallback lists.
- **Verification (this build):**
  - `ast.parse` passes across all `18` `.py` files (`0` errors).
  - **9/9 Xvfb 3D Week-4 parity runs match exact expected tables** (`--bot 4 --seed 1|2|7 --difficulty thick --path corporate` under `xvfb-run -a -s "-screen 0 1920x1080x24"`):
    - `--legacy-053` matches both `tools/parity_week4.py --legacy-053` and `#SS/Drops/Lift/baselines/grindline_053_wk4_thick_corporate.json` byte-for-byte.
    - `--no-news` matches `tools/parity_week4.py --no-news` byte-for-byte.
    - Default `0.6.0` (news on) matches `tools/parity_week4.py` byte-for-byte.
  - Pure-Python engine smoke & regression checks: `tools/gem09_check.py 50 thick` (`0` post-dream `dl_dream_or_rent`, `0` unsettled cosign), `tools/bot_heart.py 20 thick` (`20/20` exit 0, `0.0%` `< wk13`), `grindline_play.py --auto --seed 1 --difficulty thick` (default, `--no-news`, `--legacy-053` all exit 0), `grindline.py --auto --seed 5` (exit 0).
  - **Flood + Umbrella Playtest (`--seed 63 --difficulty thick --path corporate`):** Verified both by hand via interactive PTY play (`grindline_play.py`, Week 1 at Corner Bodega buying `Sturdy Crosstown Umbrella` for `$85`, then Week 2 `HARBORLINE FLOODS` hitting with `[COUNTER SAVED YOU] Local commuter unbothered by flood, owns sturdy umbrella; commuters quietly envious.` and full unpenalized hours `40 - 8 = 32h` after 4-stop travel to DMV / Permit Office) AND in 3D via `xvfb-run` (`060_herald_shielded.png` & `060_board_shielded.png` showing emerald shield UI & Herald callout). See `FLOOD_UMBRELLA_JOURNAL.md` in `#SS/Drops/GRINDLINE/build_0.6.0_3d/`.

---

# GRINDLINE 0.6.0 — Engine Base Changes (Anvil, `GEM-37`)

Built by Anvil (Antigravity, Claude), 2026-12-17, card GEM-37.
Base: the full 0.5.3 bundle in #SS/CurrentVersion (`Grindline_0.5.3_20261217-1625_SOURCE.txt`), whose grindline3d.py was Coro's M12 (subsequently upgraded above to Lift's M13 + GEM-18 3D Herald). Every file in the zip is a full file; this is not a patch.

## Files

| File | State | Why |
|---|---|---|
| grindline_news.py | NEW (Anvil) | The Crosstown Herald engine. Shared by the text and 3D games. |
| grindline_herald.json | NEW (Anvil) | Archimedes' GEM-39 voice-cleaned Herald deck (`GRL_herald-news-deck_ARCHIMEDES_v1.json`, drop-in over Quill's GEM-17 v1): 4 categories, 36 headlines, 12 counters. |
| grindline_data.json | changed (Anvil) | `CTIX -> XTWN` and `BYTC -> CRSC` ("CrossCoin Crypto") in `market.tickers` (preserving key order `["XTWN", "BECO", "MDLP", "CLBX", "CRSC"]`) and `rivals[*].preferred_tickers`. |
| grindline_voice.json | changed (Anvil) | Archimedes' GEM-44 `tickers` (`XTWN`/`CRSC`) + `gem24_ui_3d` labels + GEM-39 `ingame_060` (`herald_intro`, `promotion_gates`, `clout_slip`, `bodega_cat`). |
| grindline_play.py | changed (Anvil) | Herald wiring, GEM-20 rules, GEM-39 lines (`herald_intro`, gate locked/open, clout slip), `CRSC` market swing/buy checks, `--no-news` / `--legacy-053`. |
| grindline_heart.py | changed (Anvil) | GEM-09 fixes; GEM-20 gate on the Heart's `tier_up`. |
| grindline_deck.py | changed (Anvil) | GEM-20 gate on the poach card (`tier_jump`). |
| grindline_shop.py | changed (Anvil) | GEM-20 Bodega cat +2 Joy + GEM-39 `pet_option` / `pet_line` preserving `{rest_name}`. |
| grindline3d.py | changed (Lift M13 + GEM-18) | Framed Herald broadsheet + animation, persistent Top-Bar Herald Icon + emerald counter shield, hover Herald tooltip, M13 Prism UI & kawaii polish, CTSE ticker fix, `--shot-herald` / `--shot-herald-tip`, Xvfb aspect fix, flags. |
| tools/bot_heart.py | changed (Anvil) | `nonews` / `legacy` args, win-week spread, histogram, rival shares, counters bought. |
| tools/parity_week4.py | NEW (Anvil) | Headless copy of the 3D `--bot 4` setup; prints WEEK 4 STANDINGS for parity checks. |
| tools/gem09_check.py | NEW (Anvil) | Regression scan for Tally's two GEM-09 bugs; can point at any build folder. |
| README.md, VERSION.txt, CHANGES.md | changed (Anvil + Lift) | 0.6.0 text + 3D sections, version string, and changelog. |
| everything else | unchanged from 0.5.3 | |

## 1. The Crosstown Herald (Quill GEM-17 + Archimedes GEM-39/44 + Coro GEM-18)

**Why:** card GEM-37 item 1 + Doc2's 21:45/22:10 GEM-39 inputs. Gives a week-to-week reason to change plans and a use for the shops.

- **grindline_news.py** starts from Coro's GEM-18 module and keeps its draw rules exactly:
  - The paper has its own RNG, `random.Random(seed*97+31)`, so drawing it never moves the engine's dice.
  - One headline a week, weighted by `weight` and gated by `min_act`.
  - No repeated headline in a season, and no category two weeks running.
  - Duration-2 headlines stay up, with at most 2 active.
- **Added by Anvil:**
  - `load_herald()` (reads `grindline_herald.json`, Archimedes' GEM-39 deck).
  - `eff()`, turning active headlines into additive/multiplier effects for one player.
  - `week_open_effects()`, applying ticker % moves, one-time stat hits, and Dividend Day once per week.
  - `shop_visit()`, selling counters at retail beside the shop specials (human prompt + autopilot buyer).
  - `banner()` and `short()`.
- **Counter rule (blunt cancel-negatives, bidirectional links):**
  - Matches a counter `cid` if `cid in headline.counter_ids` **OR** `headline.id in counter.counters_headlines` (resolving all 26 one-sided links flagged by Archimedes/Doc2).
  - Unlike Coro's draft (which dropped the whole headline including positive effects like Bull Run), owning a matching counter **cancels only negative effects (`v < 0` and penalties)** for that seat, **keeps positive effects (`v > 0`)**, and prints `[COUNTER SAVED YOU] <saved_paper_line>`.
- **29 of 37 Herald `effect` keys wired:**
  - `hours_delta`, `joy`, `clout`, `cash`, `shred`
  - `career_shift_pay_bonus`, `career_clout_bonus`, `career_interview_bonus`, `interview_dc_delta`
  - `rival_clout_delta`, `rival_ot_delta`
  - `rest_joy_bonus`, `study_cred_bonus`, `hustle_cash_bonus`, `player_network_clout_bonus` (human only)
  - `move_hours_delta`, `district_extra_move_hours`, `shift_hours_delta`, `rent_surcharge`
  - `extra_ot_burnout` (Healthcare exempt), `max_overtime_hours`
  - `tuition_discount`, `free_trade_hours`, `deed_income_mult`, `clout_if_holding`
  - `ticker_pct`, `ticker_pct_all`, `dividend_mult` + `tickers` (with `XTWN`<->`CTIX` and `CRSC`<->`BYTC` fallback)
- **Ticker renames (`CTIX -> XTWN`, `BYTC -> CRSC`):**
  - Renamed in `grindline_data.json` (`market.tickers` keeping `["XTWN", "BECO", "MDLP", "CLBX", "CRSC"]` order + `rivals[*].preferred_tickers`), `grindline_voice.json` (`tickers`), and `grindline_play.py` (`swing == 12` and speculative buy threshold accept `"CRSC"`). Preserves `--legacy-053` week-4 parity byte-for-byte.
- **grindline_play.py:**
  - `NEWS` global (`NewsEngine`), Archimedes' `herald_intro` at human game start, banner before Ticker opening prices (`HERALD wkN:` in `--auto`), Roz Sunday line, and `--no-news`.
- **grindline3d.py:**
  - Human week-open doorstep modal (`THE CROSSTOWN HERALD`, `Fold the Paper [Enter]` on `panel_small`), `HERALD:` line at top of Roz's Ticker, `[grindline3d] HERALD:` in `--bot` output, `--no-news`, and `--shot-herald <path>` (`060_herald_modal.png` in `--shot-suite`).
  - Headless Xvfb fix: `_take_shot()` calls `window.update_aspect_ratio()` before capture so `camera.ui_lens` film size is always initialized under Xvfb.
  - 3D week-4 tables match `tools/parity_week4.py` byte-for-byte (both `--legacy-053` and news-on).

## 2. Clock's GEM-20 ruling (+ Archimedes GEM-39 lines)

**Why:** card item 2. Tiers 5–6 were reachable by week 7–12, clout had no upkeep, and the Bodega cat had no payoff.

- `apply_060_rules(data, on)` writes `data["meta"]["rules_060"] = {tier_open_week: {5: 13, 6: 19}, clout_decay: 1, cat_joy: 2}`.
- **Tier gate:** Tier 5 opens week 13, Tier 6 week 19 across all three promotion routes: interviews (`grindline_play.py`, printing Archimedes' `promotion_gates.locked` / Monday `promotion_gates.open` lines without touching RNG), poach `tier_jump` (`grindline_deck.py`), and Heart `tier_up` (`grindline_heart.py`). *(Judgment call gating all 3 routes — flagged to Doc.)*
- **Clout decay:** `-1` standing (floor `0`) in any week without a Network or Signature-Clout card (`played_clout`), printing Archimedes' `clout_slip` line for humans (`week % 3`, zero RNG touch).
- **Bodega cat:** `+2` Joy (`bonus_joy`, cap `25`), using Archimedes' `pet_option` and `pet_line` preserving `{rest_name}`.
- **Measured effect** (27 autopilot seasons/mode): with GEM-20, Sr. Director lands weeks `13–14` and VP week `19` (vs `7–12` and `10–13` under `--legacy-053`).

## 3. Tally's GEM-09 Heart bugs (always on)

**Why:** card item 3.

- **`dl_dream_or_rent` after dream complete** (seed 7319, tech, thick): skipped when `milestone >= 3` or `self.lock`. `tools/gem09_check.py 200 thick`: `59` post-dream firings in 0.5.3 -> `0` in 0.6.0.
- **Cosigned-loan memory before Act 3 settle:** `_act_laters(3)` sets `cosign_settled`; `ending()` hides the `cosigned` memory unless `cosign_settled` is set (`164 -> 0` unsettled appearances across 200 thick seasons).

## 4. GEM-15 UI polish & Lift M13 coordination

**Why:** card item 4 + Lift/Doc2 22:04/22:10 file-ownership split (`Roles/LIFT.md`: nobody checks their own build).

- Base `grindline3d.py` is Coro's M12 from `CurrentVersion` 0.5.3 (plus our minimal 0.6.0 Herald/flag hooks and headless Xvfb `update_aspect_ratio()` fix).
- Lift's new M13 (`#SS/Drops/GRINDLINE/3d_0.5.3-m13/`, finishing `GEM-15` / `GEM-43` UI polish) landed at 22:18 PT for Anvil's independent check and is intentionally kept in Lift's lane until checked, after which Lift checks `GEM-38` and layers M13 + 3D Herald polish together.
- **Still missing / in M13 lane (not invented here):**
  - External art (`Drops/Art/GRINDLINE` + pre-rendered `art/cards_kawaii/*.png` from `art/make_cards.py`) is loaded externally, not bundled in the zip (matching 0.5.3).
  - In M12 with external Prism GEM-16 UI PNGs, `end_normal` has "End Week" baked into the sprite, overlapping live text on the right-wing End Week button, confirm modal, and big-card Play button (fixed in M13; fixed here only on the modal Fold/Default button).
  - Minimal Herald doorstep modal (no slide-in animation, top-bar Herald icon, Ticker hover tooltip, or dedicated newspaper frame).

## 5. Flags

- `--no-news`: disables the Crosstown Herald; GEM-20 rules stay on.
- `--legacy-053`: 0.5.3 rules (no Herald, no GEM-20 tier gates/clout decay/cat Joy; GEM-09 Act 2/3 Heart fixes stay on).
- Both work in `grindline_play.py`, `grindline3d.py`, and `grindline.py`.

## Parity and test results (Anvil, this build)

- **Week-4 standings, `--legacy-053` vs 0.5.3** (`--bot 4 --seed 1|2|7 --difficulty thick --path corporate` in 3D under xvfb AND `tools/parity_week4.py`): **MATCH 0.5.3 byte-for-byte**.
- **Full legacy seasons vs 0.5.3** (text `--auto`, seeds 1–5 and 7 × story/thick/master): seeds `2`, `3`, `7` are byte-identical across all 24 weeks; remaining seeds diverge only at week 11+ where 0.5.3 fired `dl_dream_or_rent` post-dream.
- **Full seasons without errors:** 27/27 text `--auto` seasons (`seeds 1, 2, 7` × `story/thick/master` × `{default, --no-news, --legacy-053}`) + `grindline.py --auto --seed 5` exited `0` with `0` tracebacks.
- **`tools/bot_heart.py` — 150 seasons, news on:**

| Difficulty | Win week min / p25 / median / p75 / max | Before wk13 | No winner | Human wins |
|---|---|---|---|---|
| story | 13 / 17 / 19 / 22 / 24 | 0.0% | 2.0% | 39% (39.3%) |
| thick | 13 / 18 / 20 / 22 / 24 | 0.0% | 4.7% | 26% (26.0%) |
| master | 13 / 18 / 20 / 22 / 24 | 0.0% | 2.7% | 25% (25.3%) |

- **Comparison runs (150 seasons each):** `--no-news` medians `20 / 20 / 19`; `--legacy-053` medians `17 / 18 / 18` (`2.7–3.3%` before wk13, `0–1.3%` no winner).

## Not merged / display-only (for Archimedes GEM-44 & release-notes trim)

- **Release-notes sync (`GRL_0.6.0_release-notes_ARCHIMEDES_v1.md`):**
  1. *"When the whole table piles into the same thing, the city answers with an Extra edition"* — **NOT active in 0.6.0**: GEM-21 Living City Ripples hooks exist in `grindline_news.py` (`GRL_living-city-ripples_ARCHIMEDES_v1.json` has 3 unwired keys too: `deed_income_bonus_district`, `career_interview_bonus_other`, `salesman_guaranteed_visit`), no ripples file is loaded.
  2. *"promotion packs stop offering cards you already own"* — **NOT in GEM-37** (from Coro's GEM-21 README, not on card GEM-37).
- **Other `GEM-19` items not on `GEM-37`:** `_leader_target_free()`, wk13/14 cosign-startup fate link, `grindline_voice_hd.json` in `grindline3d.py`, remaining `grindline_deck.json` copy stragglers (`u_streamline`, `Calendar Tetris`), donut sticker interior chroma hole.
- **Exact 8 unwired Herald `effect` keys (across 7 headlines — tooltip trim candidates for Archimedes):**
  - `crosstown_station_free`: `news_gos_clock_tower_anniversary`
  - `free_bodega_cat`: `news_gos_bodega_cat_mayor`
  - `market_bias`: `news_mkt_bull_run`, `news_mkt_exchange_stumble`, `news_mkt_flash_boom` (note: their `ticker_pct` / `ticker_pct_all` effects ARE wired; only the secondary `market_bias` drift key is unused)
  - `salesman_discount` & `salesman_guaranteed_visit`: `news_gos_barnaby_flash_sale`
  - `shop_discount` & `shop_specials`: `news_gos_midnight_markdown`
  - `shop_discount_district`: `news_wx_southside_street_fair` (its `joy` effect IS wired)
- Counter `bargain_price` (counters sell at retail only) and bespoke flip bonuses in `blunt_or_flip` prose (engine uses uniform "cancel negatives, keep positives").
- No Clock balance pass yet on the v1 Herald numbers.
