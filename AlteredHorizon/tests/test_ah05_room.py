"""AH-05 (Shakespeare, 2026-12-08): master seed 28 left the careful bot on the room screen for 6000 commands. The game
was not stuck (the street spends the last watch and the night turns); the bot was. Also the room's WHY NOT now names
that way out."""
import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from altered import game
import bot


class Room(unittest.TestCase):
    def test_seed_28_master_never_stalls(self):
        st = game.new(bot.person(28, 'master'))
        n, night, since = 0, st['Night'], 0
        while not st['Over'] and st['Night'] <= 29 and n < 4000:
            game.command(st, bot.pick(st))
            n += 1
            since = 0 if st['Night'] != night else since + 1
            night = st['Night']
            self.assertLess(since, 300, 'night %d did not move' % night)
        self.assertTrue(st['Over'] or st['Night'] > 28)

    def test_room_with_no_bed_names_the_street(self):
        st = game.new(bot.person(28, 'master'))
        st['MissedRun'], st['Creds'], st['Screen'] = 3, 0, 'room'
        lines = [t for t, c in game.options(st) if c == 'no']
        self.assertTrue(any('walk the street till the night turns' in t for t in lines), lines)


if __name__ == '__main__':
    unittest.main()
