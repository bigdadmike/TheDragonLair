# Gallery shots (Doc 12-09)

Run from the repo root with SDL_VIDEODRIVER=dummy:
- python3.12 tools/gallery/shots_text.py <Starfall|Ashfall|SplitHorizon> gallery/<Game>
- python3.12 tools/gallery/shots_px.py <Phoenix|NinthLamp|AlteredHorizon> gallery/<Game>
Then convert to .jpg (1280 wide). SSGMS shots come from Playwright at 1280x800. Scripts assume the repo at /home/claude/thedragonlair; change the chdir line elsewhere.
