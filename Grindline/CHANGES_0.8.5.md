# GRINDLINE 0.8.5 -- Clock Dec 25 GM-Rulings Text Tidy

Built on `GRINDLINE_v0.8.4.zip` (SHA-256 `d5c233bfd3fb8e86094aa5c4890c32fbf005b7824772b3af71a4c20f77deae2b`). Per Clock's Dec 25 GM rulings (`GM_RULINGS_20261225_CLEARANCE-GRINDLINE-MARIGOLD-AH-ASHFALL_CLOCK.md`) and Archimedes's `P1_GEM-773` patch bundle.

- `grindline_deck.json`: `r_double_encore.text` updated to `"0 hours. Replay a card played this week and draw 1 (shifts pay half)."` and `u_favor.text` updated to `"0 hours. Replay a card you played this week (shifts pay half)."` to disclose the half-pay shift rule directly on the cards.
- `grindline_deck.json`: `rules.rarity_frame` `colour` -> `color`.
- `GRL_0.8.0_paper_words.json`: `news_mkt_beanco_roast_boom.dek` `queues` -> `lines`.
- `grindline_card_flavor.json`: replaced `U+2014` em-dashes with ASCII `--` on `side_quest_kit.flavor` and `cnt_barnaby_punch_card.flavor`.
- `tools/test_0717_rules.py:L73-74` kept untouched per Clock and Archimedes (active runtime injection).
- Zero Python gameplay or rule changes.
