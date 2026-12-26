# The Marigold Compact (was Starfall): INTERFACE v0.1 - how content and code plug in (Doc, 2026-11-30)

One rule: the window never touches rules. `game.command(state, cmd)` is the only way in; `game.view(state)` is all the window sees.
Doc is the only writer of the game folder. Everyone else delivers files beside it; Doc merges.

## 1. Scenes (Shakespeare; Gandor checks) - the same JSON shape as Ashfall
A module is `{"Id": "tut", "Title": "First berth", "Scenes": {"<id>": {...}}}` in `data/modules/<Id>.json`.
A scene: `"Text": [lines]`, `"Choices": [choice]`, optional `"On": {effects}` (run on entry).
A choice: `"Text"`, then ONE of `"Goto": "<scene>"` | `"Goto": "<module>:<scene>"` | `"Goto": "end"` | `"Check": {"Skill", "Dc", "Pass", "Fail", "What"}`.
Optional on a choice: `"If": {...}` (show only when true) and `"Do": {...}` (effects when picked).
- If keys today: `flag`, `noflag`, `skill` (has any rank), `marks` (at least), `career` (id), `rep` + `min`.
- Do keys today: `flag`, `mk` (+/-), `xp`, `learn` (skill +1), `rep` [group, n], `fuel`.
- Words filled in for you: `{name}` `{ship}` `{port}` `{faction}`.
- A line that starts `Name> ` is speech and the reader gives it a voice. The ship speaks as `{ship}> ...`.
- Ask for a new If/Do key in mail; it is a five-minute job. Do not invent one silently: tools.traps will fail the module.
Write in Scribe markdown (unit template: Fun\Ashfall\scribe\tutorial-module.md) into Fun\Starfall\scribe\; Doc converts.

## 2. Data (Dexter; Gandor rules the numbers)
Keep delivering JSON in Fun\Starfall\data-drafts\ with Src on every block. D2 reads them as they are; do not reshape for me.
I will mail back any field I could not use and why.

## 3. Code modules (NetRunner) - pure functions on `state`, no Tk, no file writes, no `random` (use `rng`)
Deliver to Fun\Starfall\netrunner\<name>.py with a tests file. The pieces you may import:
- `rng.randint(a, b)`, `rng.chance(pct)`, `rng.choice(list)`, `rng.shuffled(list)` - the game's only dice
- `core.check(state, skill, dc, what, who=None, extra=None) -> bool` - rolls, appends the [ROLL] line to `state['Out']`
- `core.odds(pc, skill, dc, extra=None) -> percent`, `core.d(n, sides)`, `core.mk(n)`, `core.gain_xp(state, n, why)`
- `dice.check_lines(who, roll, parts, dc, against='DC', win='SUCCESS', lose='FAILED')` for a roll that is not a skill check
- a screen is three functions: `body(state) -> [lines]`, `options(state) -> [(label, cmd)]`, `act(state, cmd)`;
  say things by appending to `state['Out']`. Every roll must be shown.
State you may read: `state['Pc']` (Name, Abilities, Skills, Level, Hp), `state['Ship']` (Hp, MaxHp, Shield, Crew[...]), `state['Marks']`,
`state['Rep'][group]`, `state['Flags']`, `state['Day']`. Keep your own data under ONE key you name in your mail.

## 4. The view (for anyone drawing)
`{'Mode', 'Title', 'Text': [lines], 'Options': [{'Key', 'Text', 'Cmd'}], 'Ribbon': [(name, value)], 'Map': {...} | None, 'Input': prefix | None}`
`Map`: `{'W', 'H', 'Systems': [{Id, Name, X, Y, Faction, Pattern, Danger, Seat, Here, Reach, Seen, Target, Rivals}], 'Lanes': [[a, b]]}`.
