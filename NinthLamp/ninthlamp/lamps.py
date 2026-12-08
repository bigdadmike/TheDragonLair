"""lamps.py - light and dark: the great lamps' reach, and the dark's tally in a fight (Doc, frame 0.0.1).

From the bible and Gandor's K5 rulings (12-01):
  - A great lamp every sixteen miles; eight miles of reach each way (CANON 6.2, ruled).
  - The lamp words, spoken to light one (bible 4.2): see LAMP_WORDS.
  - On the fight grid, squares in a lamp's reach are lit; the rest are dark.
  - The dark's tally (K5 ruling 2): +1 for each hero turn begun in a dark square; +3 when a hero goes down in the dark.
    At the fight's end the dark takes one journal line per three tally points, rounded up. A fight fought wholly in the
    light costs the journal nothing.
  - A foe attacks out of the dark with advantage ONLY if it is one of the owed dead; a living bandit in the dark is only
    a bandit.
  - A turn begun in the dark gives no penalty to the roll: the dread is in the words.
"""
import math

LAMP_WORDS = 'One for the road, and one for the door, and one for whoever comes after.'
MILES_BETWEEN_LAMPS = 16
REACH_MILES = 8
TURN_IN_DARK = 1
DOWN_IN_DARK = 3
POINTS_PER_LINE = 3


class DarkCount(object):
    """The dark's tally in one fight (a word, not a name: the class is not called by it)."""
    def __init__(self):
        self.points = 0

    def turn_begins(self, lit):
        if not lit:
            self.points += TURN_IN_DARK

    def hero_down(self, lit):
        if not lit:
            self.points += DOWN_IN_DARK

    def lines_owed(self):
        return int(math.ceil(self.points / float(POINTS_PER_LINE)))


def foe_advantage(foe, attacker_square_lit):
    """Advantage from the dark: only for the owed dead, only when they attack out of a dark square."""
    return bool(foe.get('Owed')) and not attacker_square_lit
