"""SH-03 (board, 12-08): the seated crew's bonus shows on the button BEFORE the roll (Gandor GM-SH2 #6), and the button's
odds are the roll's odds. Before: 'talk past it' showed odds without the Fixer's contacts, which the roll then added."""
import re
import unittest

import test_crew
from splithorizon import console, crew, crewlife, dice, story


class TalkPastShowsTheCrew(unittest.TestCase):
    def setUp(self):
        self.game = test_crew.board_game(act=3)
        console.command(self.game, 'hire odile')
        st, content = self.game['State'], self.game['Content']
        self.fixer = crew._seated(st, content, 'Fixer')
        self.assertIsNotNone(self.fixer)
        if not crewlife.bonus(st, content, self.fixer['Id'], 'talk'):        # give her contacts, so the case is the one that was wrong
            crewlife.sheet(st, content, self.fixer['Id'])['Skills']['contacts'] = 2
        self.contacts = crewlife.bonus(st, content, self.fixer['Id'], 'talk')
        self.assertGreater(self.contacts, 0)
        finder = test_crew.ObstacleTests('test_the_board_offers_a_line_for_each_way')
        self.number, self.job = finder.find(self.game)

    def test_the_button_names_the_contacts_and_its_odds_are_the_rolls(self):
        st, content = self.game['State'], self.game['Content']
        way = next(w for w in crew.obstacle_ways(st, content, self.job) if w['Id'] == 'talk')
        self.assertIn("%s's contacts +%d" % (self.fixer['Name'], self.contacts), way['Label'])
        record = next(w for w in crew.data(content)['Obstacles']['Ways'] if w['Id'] == 'talk')
        parts, dc = story.talk_check(st, self.job['Tier'], crew._talk_past_extra(st, content, record, self.fixer))
        self.assertTrue(any(n == "%s's contacts" % self.fixer['Name'] for _, n in parts))
        m = re.search(r'\(DC (\d+), (\d+)%', way['Label'])
        self.assertEqual((int(m.group(1)), int(m.group(2))), (dc, dice.odds(parts, dc)))

    def test_the_roll_uses_the_same_parts(self):
        lines = console.command(self.game, '%d talk' % self.number)
        said = '\n'.join(lines)
        self.assertIn("%s's contacts" % self.fixer['Name'], said)


if __name__ == '__main__':
    unittest.main()
