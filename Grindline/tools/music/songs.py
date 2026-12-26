"""GRINDLINE music, the scores (GEM-235 and GEM-236).

The seven GRINDLINE tracks are original tunes written by Duet for this game in December 2026: melodies,
chords and arrangements. The three holiday tracks are Duet's own arrangements of traditional carols whose
melodies are in the public domain (published long before 1929): Jingle Bells (James Lord Pierpont, 1857),
Deck the Halls (traditional Welsh melody, "Nos Galan", 1700s) and We Wish You a Merry Christmas (traditional
English, West Country). No recording, sheet-music arrangement or sound-alike was used: only the old tunes,
re-harmonised and orchestrated here for the kawaii flute band in synth.py.

Melody tokens: NOTE/BEATS, e.g. E5/0.5. 'r' is a rest, a trailing '.' plays the note short (E5./0.5),
'+' plays two notes at once. Chords: one bar per '|', several chords in a bar split it evenly.
"""

SONGS = []


def song(**kw):
    SONGS.append(kw)
    return kw


# ---------------------------------------------------------------------------------------------------------
# 1. Title theme
# ---------------------------------------------------------------------------------------------------------
song(
    id="title_good_morning_crosstown", title="Good Morning, Crosstown", role="title", bpm=104, meter=4,
    style="uke",
    sections={
        "intro": {"chords": "C | G"},
        "A": {"chords": "C | Am | F | G | C | Am | Dm G | C",
              "melody": ("E5/0.5 G5/0.5 C6/1 B5/0.5 A5/0.5 G5/1 "
                         "A5/0.5 C6/0.5 E6/1 D6/0.5 C6/0.5 A5/1 "
                         "F5/0.5 A5/0.5 C6/0.5 A5/0.5 G5/1 F5/1 "
                         "G5/1.5 A5/0.5 B5/1 D6/1 "
                         "E6/0.5 D6/0.5 C6/0.5 G5/0.5 E5/1 G5/1 "
                         "A5/0.5 B5/0.5 C6/0.5 E6/0.5 D6/2 "
                         "F5/0.5 A5/0.5 D6/1 B5/0.5 G5/0.5 D6/1 "
                         "C6/3 r/1")},
        "A2": {"chords": "C | Am | F | G | C | Am | Dm G | C",
               "melody": ("E5/0.5 G5/0.5 C6/1 B5/0.5 A5/0.5 G5/1 "
                          "A5/0.5 C6/0.5 E6/1 D6/0.5 C6/0.5 A5/1 "
                          "F5/0.5 A5/0.5 C6/0.5 A5/0.5 G5/1 F5/1 "
                          "G5/1.5 A5/0.5 B5/1 D6/1 "
                          "E6/0.5 D6/0.5 C6/0.5 G5/0.5 E5/1 G5/1 "
                          "A5/0.5 B5/0.5 C6/0.5 E6/0.5 D6/2 "
                          "F6/0.5 E6/0.5 D6/0.5 C6/0.5 B5/1 D6/1 "
                          "C6/2 G5/0.5 E5/0.5 C5/1")},
        "B": {"chords": "F | G | Em | Am | Dm | G | F G | C",
              "melody": ("A5/1.5 G5/0.5 F5/1 A5/1 "
                         "B5/1.5 A5/0.5 G5/2 "
                         "G5/0.5 A5/0.5 B5/1 E6/1 D6/1 "
                         "C6/3 r/1 "
                         "D6/0.5 E6/0.5 F6/1 E6/0.5 D6/0.5 C6/1 "
                         "B5/1 D6/1 G5/2 "
                         "A5/0.5 B5/0.5 C6/0.5 D6/0.5 E6/1 F6/1 "
                         "G6/2 r/2")},
    },
    form=[("intro", {"band": 0, "sparkle": True}), ("A", {"band": 1}), ("A2", {"band": 2, "harm": True}),
          ("B", {"band": 1, "glock_double": True}), ("A2", {"band": 2, "harm": True, "sparkle": True})],
)

# ---------------------------------------------------------------------------------------------------------
# 2-7. Board tracks (shuffled playlist during a season)
# ---------------------------------------------------------------------------------------------------------
song(
    id="board_lazy8_stroll", title="Lazy-8 Stroll", role="board", bpm=96, meter=4, style="bounce",
    sections={
        "intro": {"chords": "F | C"},
        "A": {"chords": "F | Dm | Bb | C | F | Dm | Gm C | F",
              "melody": ("C5/0.5 F5/0.5 A5/0.5 C6/0.5 A5/1 F5/1 "
                         "D5/0.5 F5/0.5 A5/0.5 D6/0.5 C6/1 A5/1 "
                         "Bb5/1 A5/0.5 G5/0.5 F5/1 D5/1 "
                         "E5/0.5 G5/0.5 C6/1 E5/1.5 r/0.5 "
                         "C6/0.5 C6/0.5 A5/0.5 C6/0.5 F6/1 E6/1 "
                         "D6/1 C6/0.5 A5/0.5 F5/2 "
                         "G5/0.5 Bb5/0.5 D6/1 C6/0.5 Bb5/0.5 E5/1 "
                         "F5/3 r/1")},
        "B": {"chords": "Bb | C | Am | Dm | Gm | C | Bb C | F",
              "melody": ("D6/1.5 C6/0.5 Bb5/1 F5/1 "
                         "E5/0.5 F5/0.5 G5/0.5 A5/0.5 G5/2 "
                         "C6/1.5 Bb5/0.5 A5/1 E5/1 "
                         "F5/0.5 E5/0.5 D5/1 A5/2 "
                         "Bb5/1 A5/0.5 G5/0.5 D6/2 "
                         "C6/0.5 Bb5/0.5 A5/0.5 G5/0.5 E5/2 "
                         "F5/0.5 G5/0.5 A5/0.5 Bb5/0.5 C6/1 E6/1 "
                         "F6/2 r/2")},
    },
    form=[("intro", {"band": 1}), ("A", {"band": 1}), ("A", {"band": 2, "harm": True}),
          ("B", {"band": 1, "glock_double": True}), ("A", {"band": 2, "lead": "both"}),
          ("B", {"band": 2, "harm": True, "sparkle": True}), ("A", {"band": 1})],
)

song(
    id="board_bodega_cat_nap", title="Bodega Cat Nap", role="board", bpm=138, meter=3, style="waltz",
    sections={
        "intro": {"chords": "G | G"},
        "A": {"chords": "G | G | C | G | Em | Am | D | D",
              "melody": ("D5/1 G5/1 B5/1 "
                         "D6/2 B5/1 "
                         "C6/1 E6/1 C6/1 "
                         "B5/2 G5/1 "
                         "E5/1 G5/1 B5/1 "
                         "A5/1 C6/1 E6/1 "
                         "D6/1 C6/1 A5/1 "
                         "F#5/2 r/1")},
        "A2": {"chords": "G | G | C | Cm | G | Em | D | G",
               "melody": ("D5/1 G5/1 B5/1 "
                          "D6/1.5 E6/0.5 D6/1 "
                          "C6/1 G5/1 E5/1 "
                          "Eb5/1 G5/1 C6/1 "
                          "B5/1 A5/1 G5/1 "
                          "E5/1 G5/1 B5/1 "
                          "A5/1 C6/1 F#5/1 "
                          "G5/2 r/1")},
        "B": {"chords": "Em | C | G | D | Em | C | Am | D",
              "melody": ("B5/2 E6/1 "
                         "E6/1 D6/1 C6/1 "
                         "D6/2 B5/1 "
                         "A5/2 F#5/1 "
                         "G5/1 B5/1 E6/1 "
                         "G6/2 E6/1 "
                         "E6/1 D6/1 C6/1 "
                         "D6/1 C6/1 A5/1")},
    },
    form=[("intro", {"band": 1}), ("A", {"band": 1}), ("A2", {"band": 1, "harm": True}),
          ("B", {"band": 2, "glock_double": True}), ("A2", {"band": 2, "lead": "both"}),
          ("A", {"band": 1, "lead": "glock"}), ("B", {"band": 1, "harm": True}),
          ("A2", {"band": 2, "harm": True, "sparkle": True})],
)

song(
    id="board_payday_sunshine", title="Payday Sunshine", role="board", bpm=116, meter=4, style="bounce",
    tags=["payday"],
    sections={
        "intro": {"chords": "D | A"},
        "A": {"chords": "D | Bm | G | A | D | Bm | Em A | D",
              "melody": ("F#5/0.5 A5/0.5 D6/0.5 F#6/0.5 E6/1 D6/1 "
                         "B5/0.5 D6/0.5 F#6/1 E6/0.5 D6/0.5 B5/1 "
                         "G5/0.5 B5/0.5 D6/0.5 G6/0.5 F#6/1 E6/1 "
                         "E6/1.5 F#6/0.5 E6/0.5 C#6/0.5 A5/1 "
                         "D6/0.5 D6/0.5 F#6/0.5 A6/0.5 F#6/1 D6/1 "
                         "F#6/0.5 E6/0.5 D6/0.5 B5/0.5 D6/2 "
                         "E6/0.5 G6/0.5 F#6/0.5 E6/0.5 C#6/1 E6/1 "
                         "D6/3 r/1")},
        "B": {"chords": "G | A | F#m | Bm | G | A | Em | A7",
              "melody": ("B5/1 D6/1 G6/1.5 F#6/0.5 "
                         "E6/1 C#6/1 A5/2 "
                         "A5/0.5 C#6/0.5 F#6/1 E6/0.5 C#6/0.5 A5/1 "
                         "B5/1.5 C#6/0.5 D6/2 "
                         "G6/1 F#6/0.5 E6/0.5 D6/1 B5/1 "
                         "C#6/1 E6/1 A6/2 "
                         "G6/0.5 F#6/0.5 E6/0.5 D6/0.5 B5/1 G5/1 "
                         "A5/1 C#6/1 E6/1 G6/1")},
    },
    form=[("intro", {"band": 1, "sparkle": True}), ("A", {"band": 2}), ("B", {"band": 1, "glock_double": True}),
          ("A", {"band": 2, "harm": True}), ("B", {"band": 2, "lead": "both"}), ("A", {"band": 2, "harm": True, "sparkle": True})],
)

song(
    id="board_rainy_window_cafe", title="Rainy Window Cafe", role="board", bpm=84, meter=4, style="lofi",
    swing=0.18, rain=True,
    sections={
        "intro": {"chords": "Am | E"},
        "A": {"chords": "Am | F | C | G | Am | F | Dm | E",
              "melody": ("E5/1 A5/1 C6/1 B5/0.5 A5/0.5 "
                         "A5/2 G5/0.5 F5/0.5 E5/1 "
                         "G5/1 C6/1 E6/1.5 D6/0.5 "
                         "D6/2 B5/1 G5/1 "
                         "C6/1 B5/0.5 A5/0.5 E6/2 "
                         "F6/1 E6/0.5 D6/0.5 C6/2 "
                         "D6/0.5 C6/0.5 A5/1 F5/1 A5/1 "
                         "G#5/2 B5/1 E5/1")},
        "B": {"chords": "F | G | Em | Am | Dm | G | C | E",
              "melody": ("A5/1.5 C6/0.5 F6/2 "
                         "D6/1.5 E6/0.5 D6/1 B5/1 "
                         "G5/1 B5/1 E6/1.5 D6/0.5 "
                         "C6/3 r/1 "
                         "F5/0.5 A5/0.5 D6/1 F6/1 E6/1 "
                         "D6/1 B5/1 G5/2 "
                         "E6/1 G6/1 E6/1 C6/1 "
                         "B5/2 G#5/1 E5/1")},
    },
    form=[("intro", {"band": 1}), ("A", {"band": 1}), ("B", {"band": 1, "harm": True}),
          ("A", {"band": 1, "lead": "both"}), ("B", {"band": 1, "glock_double": True}), ("A", {"band": 1, "harm": True})],
)

song(
    id="board_lantern_alley", title="Lantern Alley", role="board", bpm=92, meter=4, style="uke",
    tags=["nightmarket"],
    sections={
        "intro": {"chords": "Em | B7"},
        "A": {"chords": "Em | C | D | Bm | Em | C | Am B | Em",
              "melody": ("B4/0.5 E5/0.5 G5/0.5 B5/0.5 A5/1 G5/1 "
                         "E5/0.5 G5/0.5 C6/1 B5/0.5 G5/0.5 E5/1 "
                         "F#5/0.5 A5/0.5 D6/1 C6/0.5 A5/0.5 F#5/1 "
                         "B5/2 D6/1 B5/1 "
                         "E6/0.5 D6/0.5 B5/0.5 A5/0.5 G5/1 B5/1 "
                         "C6/1.5 B5/0.5 G5/1 E5/1 "
                         "A5/0.5 C6/0.5 E6/1 D#6/0.5 F#6/0.5 B5/1 "
                         "E6/3 r/1")},
        "B": {"chords": "G | D | C | G | Am | D | C B | Em",
              "melody": ("D6/1 B5/0.5 D6/0.5 G6/2 "
                         "F#6/1 E6/0.5 D6/0.5 A5/2 "
                         "E6/1 D6/0.5 C6/0.5 G5/1 E5/1 "
                         "D5/0.5 G5/0.5 B5/1 D6/2 "
                         "C6/1 B5/0.5 A5/0.5 E6/1 C6/1 "
                         "D6/1.5 E6/0.5 F#6/1 A6/1 "
                         "G6/0.5 F#6/0.5 E6/0.5 D6/0.5 D#6/1 F#6/1 "
                         "E6/2 B5/1 G5/1")},
    },
    form=[("intro", {"band": 0, "sparkle": True}), ("A", {"band": 1}), ("A", {"band": 1, "harm": True}),
          ("B", {"band": 1, "glock_double": True}), ("A", {"band": 1, "lead": "both"}), ("B", {"band": 1, "harm": True, "sparkle": True})],
)

song(
    id="board_brink_of_payday", title="Brink of Payday", role="board", bpm=112, meter=4, style="pulse",
    tags=["tension"],
    sections={
        "intro": {"chords": "Dm | A"},
        "A": {"chords": "Dm | Bb | C | A | Dm | Bb | Gm A | Dm",
              "melody": ("D5./0.5 F5./0.5 A5./0.5 D6./0.5 C6/1 A5/1 "
                         "Bb5/1.5 A5/0.5 F5/1 D5/1 "
                         "C5./0.5 E5./0.5 G5./0.5 C6./0.5 Bb5/1 G5/1 "
                         "A5/1.5 G5/0.5 E5/1 C#5/1 "
                         "D6./0.5 D6./0.5 E6/0.5 F6/0.5 E6/1 D6/1 "
                         "F6/1 D6/0.5 Bb5/0.5 F5/2 "
                         "G5/0.5 Bb5/0.5 D6/1 C#6/0.5 E6/0.5 A5/1 "
                         "D6/3 r/1")},
        "B": {"chords": "F | C | Bb | F | Gm | A | Bb A | Dm",
              "melody": ("A5/1 C6/1 F6/1.5 E6/0.5 "
                         "E6/1 D6/0.5 C6/0.5 G5/2 "
                         "F5/0.5 Bb5/0.5 D6/1 C6/0.5 Bb5/0.5 A5/1 "
                         "A5/2 C6/1 F6/1 "
                         "G6/1 F6/0.5 E6/0.5 D6/1 Bb5/1 "
                         "C#6/1 E6/1 A6/2 "
                         "F6/0.5 E6/0.5 D6/0.5 C#6/0.5 E6/1 A5/1 "
                         "D6/2 r/2")},
    },
    form=[("intro", {"band": 1}), ("A", {"band": 1}), ("A", {"band": 2, "harm": True}),
          ("B", {"band": 1, "glock_double": True}), ("A", {"band": 2, "lead": "both"}), ("B", {"band": 2, "harm": True})],
)

# ---------------------------------------------------------------------------------------------------------
# Holiday Event (GEM-236): traditional carols, public domain melodies, our own arrangements
# ---------------------------------------------------------------------------------------------------------
JB_VERSE = ("G4/1 E5/1 D5/1 C5/1 G4/3 G4/0.5 G4/0.5 "
            "G4/1 E5/1 D5/1 C5/1 A4/4 "
            "A4/1 F5/1 E5/1 D5/1 B4/4 "
            "G5/1 G5/1 F5/1 D5/1 E5/4 "
            "G4/1 E5/1 D5/1 C5/1 G4/4 "
            "G4/1 E5/1 D5/1 C5/1 A4/3 A4/1 "
            "A4/1 F5/1 E5/1 D5/1 G5/1 G5/1 G5/1 G5/1 "
            "A5/1 G5/1 F5/1 D5/1 C5/2 G5/2")
JB_CHORUS = ("E5/1 E5/1 E5/2 E5/1 E5/1 E5/2 "
             "E5/1 G5/1 C5/1.5 D5/0.5 E5/4 "
             "F5/1 F5/1 F5/1.5 F5/0.5 F5/1 E5/1 E5/1 E5/0.5 E5/0.5 "
             "E5/1 D5/1 D5/1 E5/1 D5/2 G5/2 "
             "E5/1 E5/1 E5/2 E5/1 E5/1 E5/2 "
             "E5/1 G5/1 C5/1.5 D5/0.5 E5/4 "
             "F5/1 F5/1 F5/1.5 F5/0.5 F5/1 E5/1 E5/1 E5/0.5 E5/0.5 "
             "G5/1 G5/1 F5/1 D5/1 C5/4")
song(
    id="holiday_jingle_bells", title="Jingle Bells (traditional, arr. Duet)", role="holiday", bpm=168, meter=4,
    style="carol",
    sections={
        "intro": {"chords": "C | G7"},
        "verse": {"chords": "C | C | C | F | F | G | G7 | C | C | C | C | F | Dm | G | G7 | C", "melody": JB_VERSE},
        "chorus": {"chords": "C | C | C | C | F | C | D7 | G | C | C | C | C | F | C | G7 | C", "melody": JB_CHORUS},
    },
    form=[("intro", {"band": 1, "sparkle": True}), ("verse", {"band": 1, "lead_oct": 1}), ("chorus", {"band": 2, "lead_oct": 1, "harm": True}),
          ("verse", {"band": 1, "lead": "glock", "lead_oct": 0}), ("chorus", {"band": 2, "lead": "both", "lead_oct": 1, "harm": True})],
)

DECK = ("G5/1.5 F5/0.5 E5/1 D5/1 C5/1 D5/1 E5/1 C5/1 "
        "D5/0.5 E5/0.5 F5/0.5 D5/0.5 E5/1.5 D5/0.5 C5/1 B4/1 C5/2 "
        "G5/1.5 F5/0.5 E5/1 D5/1 C5/1 D5/1 E5/1 C5/1 "
        "D5/0.5 E5/0.5 F5/0.5 D5/0.5 E5/1.5 D5/0.5 C5/1 B4/1 C5/2 "
        "D5/1.5 E5/0.5 F5/1 D5/1 E5/1.5 F5/0.5 G5/1 D5/1 "
        "E5/0.5 F#5/0.5 G5/1 A5/0.5 B5/0.5 C6/1 B5/1 A5/1 G5/2 "
        "G5/1.5 F5/0.5 E5/1 D5/1 C5/1 D5/1 E5/1 C5/1 "
        "A5/0.5 A5/0.5 A5/0.5 A5/0.5 G5/1.5 F5/0.5 E5/1 D5/1 C5/2")
song(
    id="holiday_deck_the_halls", title="Deck the Halls (traditional, arr. Duet)", role="holiday", bpm=120, meter=4,
    style="bounce",
    sections={
        "intro": {"chords": "C | G"},
        "verse": {"chords": "C | F C | G7 C | G C | C | F C | G7 C | G C | G | C G | C D | G | C | F C | F C | G C",
                  "melody": DECK},
    },
    form=[("intro", {"band": 1, "sparkle": True}), ("verse", {"band": 1, "lead_oct": 1}),
          ("verse", {"band": 2, "lead_oct": 1, "harm": True, "glock_double": True}),
          ("verse", {"band": 2, "lead": "both", "lead_oct": 1, "sparkle": True})],
)

WISH = ("C5/1 C5/0.5 D5/0.5 C5/0.5 B4/0.5 A4/1 A4/1 A4/1 "
        "D5/1 D5/0.5 E5/0.5 D5/0.5 C5/0.5 B4/1 G4/1 G4/1 "
        "E5/1 E5/0.5 F5/0.5 E5/0.5 D5/0.5 C5/1 A4/1 G4/0.5 G4/0.5 "
        "A4/1 D5/1 B4/1 C5/2 G4/1")
WISH_END = ("C5/1 C5/0.5 D5/0.5 C5/0.5 B4/0.5 A4/1 A4/1 A4/1 "
            "D5/1 D5/0.5 E5/0.5 D5/0.5 C5/0.5 B4/1 G4/1 G4/1 "
            "E5/1 E5/0.5 F5/0.5 E5/0.5 D5/0.5 C5/1 A4/1 G4/0.5 G4/0.5 "
            "A4/1 D5/1 B4/1 C5/2 r/1")
song(
    id="holiday_we_wish_you", title="We Wish You a Merry Christmas (traditional, arr. Duet)", role="holiday",
    bpm=150, meter=3, style="carol",
    sections={
        "intro": {"chords": "C | G", "melody": "r/3 r/2 G4/1"},
        "verse": {"chords": "C | F | D7 | G | C | Am | F G | C", "melody": WISH},
        "end": {"chords": "C | F | D7 | G | C | Am | F G | C", "melody": WISH_END},
    },
    form=[("intro", {"band": 1, "sparkle": True, "lead_oct": 1}), ("verse", {"band": 1, "lead_oct": 1}),
          ("verse", {"band": 2, "lead_oct": 1, "harm": True}), ("verse", {"band": 1, "lead": "glock", "lead_oct": 1}),
          ("verse", {"band": 2, "lead": "both", "lead_oct": 1, "sparkle": True}), ("verse", {"band": 1, "lead_oct": 1, "glock_double": True}),
          ("end", {"band": 2, "lead": "both", "lead_oct": 1, "harm": True})],
)
