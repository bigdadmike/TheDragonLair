# CLEARANCE, the game frame (CLR-03)

Built by NetRunner on the Ninth Lamp pattern: one `World` (clearance\world.py) whose `options()` lists what the player may do and whose `act(cmd)` does it and returns the lines; views only draw. Its own package; nothing in the Ninth Lamp is touched.

- `clearance\rules.py`: Gandor's numbers (core rules v0.1): check rounds, DCs by zone, foes by rank, Spares and the Gap table, Frowns and Smiles, Quirks, the Review.
- `clearance\sheet.py`: the intake form; a Volunteer is a plain dict.
- `clearance\data\book.json`: classes, Quirks, Clubs and skills, BUILT from the book by `tools\build_book.py` (do not edit by hand; edit the book and rebuild).
- `clearance\data\welcome.json`, `mission01.json`: Shakespeare's words, as written.
- `play_text.py`: the game in a console (`python play_text.py 7`).
- `tests\test_world.py`: Gandor's table, the band, Frowns at 10, Spares; every seed on every difficulty plays from the bell to the debrief; a save plays on the same.

v0.1: the welcome (difficulty, dice), the intake desk (name, class, standard array, two skills, sign), the plain envelope (Quirk, Club, secret order), mission 1 from the briefing to the debrief, a fight with Spares and the Gap table. Not yet: the window (pygame view), F5/F9 in it, Install-Game.cmd and the icon (Dexter), rolling your own dice by hand, reports at the debrief.

