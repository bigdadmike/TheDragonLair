# Site tools

`build_shelf.py <Drops folder>` turns the studio's story manuscripts into reader pages in the storefront theme
(`stories/`, `adventures/`) and makes a titled stand-in cover for any piece that has no painted cover yet.
It also writes `_shelf_snippet.html` (not committed): the shelf rows to paste into the Read tab of `index.html`.

House rules it applies: no bold inside story prose, the (c) line stays on every page, and no internal paths,
card numbers or check notes reach a public page. When a painted cover lands, save it over the stand-in in
`covers/` under the same file name; the page and the shelf pick it up with no other change.

Pages share two stylesheets at the site root: `lair-theme.css` (the shop front) and `lair-pages.css`
(reader, comics, gallery and article pages), plus `lair-theme.js` for the holiday trimmings,
which switch themselves off after January 6.
