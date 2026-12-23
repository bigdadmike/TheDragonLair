# Standees (GEM-721)

`standee_<name>.png`, 768 by 1024, clear background, the figure whole, an oval base under the feet. `<name>` is the figure's name in the
game in small letters with dashes: `standee_the-shepherd.png`. A file put here is shown at once, in fights and in talks. Until there is
one, the game stands its own drawn figure on a base.

- A number at the end is dropped: every "a soldier of the Host 3" uses `standee_a-soldier-of-the-host.png`. For a crowd with several faces,
  `standee_owed-dead-2.png` is tried first, then `standee_owed-dead.png`.
- The three rats: `standee_a-giant-rat.png`; the game tints the second and the third.
- A hero with a picture from `portraits`: `standee_hero_old-soldier.png`. A hero with a picture of the player's own keeps the drawn figure.
- The ready four use theirs only while the player has not changed their looks, class or people.
- Somebody younger in one chapter: `standee_ysmay-ch09.png`. Without it the drawn figure stands there, not the older one.
- `lines.json`: `{"the-shepherd": "one line"}`, shown when the mouse rests on the figure.

`art/backdrops/backdrop_<place>.png`, 1920 by 1080, the lower third quiet and dark: wickmere, aldersford, lamphouse, riverroad, tollbridge,
sevengates, kelpmouth, patience, house-of-arrears, coldbrook, kingsroad, oldcapital, oldestlamp, arrears. Until there is one, the place's own
map picture is used, darkened.
`backdrop_<place>-lit` is the same place with its great lamp burning: it is shown while that lamp is lit, and the plain one while it is dark.
The top two thirds show behind the table; the ground is hidden by it. png or jpg.
