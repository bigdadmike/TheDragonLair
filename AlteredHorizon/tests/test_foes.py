"""Dexter, for 0.1.11: the fight mat shows who the words say came."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
import pygame  # noqa: E402
import figures  # noqa: E402
import fightmat  # noqa: E402
from altered import fight, looks, trouble  # noqa: E402

pygame.init()


class Foes(unittest.TestCase):
    def test_every_opener_has_its_own_people(self):
        for kind, words in trouble.WORDS.items():
            self.assertEqual(len(trouble.WHO[kind]), len(words['Open']))
            for n, line in enumerate(words['Open']):
                foe = trouble.who({'Kind': kind, 'Open': n})
                self.assertIn(foe, fightmat.FOES)
                self.assertNotRegex(line.lower(), r'\b(kid|kids|child|children|boy|girl)\b')
                for word, must in (('Drones', 'drones'), ('pipe each', 'pipes'), ('riot shields', 'shields'), ('grey armour', 'armour')):
                    if word in line:
                        self.assertEqual(foe, must)
        self.assertEqual(trouble.who(None), 'heavies')
        self.assertIn(trouble.who({'Kind': 'A corp sweep that is not about you'}), fightmat.FOES)      # a life saved before this build

    def test_a_look_only_asks_for_what_can_be_drawn(self):
        known = {name: options for name, options in looks.LAYERS}
        for people in fightmat.FOES.values():
            for look in people:
                self.assertNotEqual(look['Build'], 'small')                            # everyone in a fight is grown, and looks it
                for layer, value in look.items():
                    self.assertIn(value, list(known[layer]) + ['none', 'pipe'], (layer, value))
        self.assertNotEqual(pygame.image.tobytes(figures.figure(fightmat.FOES['heavies'][0]), 'RGBA'),
                            pygame.image.tobytes(figures.figure(dict(fightmat.FOES['heavies'][0], Weapon='nothing')), 'RGBA'))

    def test_they_all_draw_standing_and_down_and_a_rival_is_one_person(self):
        page, rect, font = pygame.Surface((700, 480)), pygame.Rect(16, 56, 660, 420), pygame.font.Font(None, 16)
        me = [{'Look': looks.default_look({'Edge': 'runner'}), 'Name': 'Dex', 'Hurt': 0, 'HurtMax': 3, 'Way': 'jam', 'Result': 'pass'}]
        drawn, real = [], fightmat.foe_figure
        fightmat.foe_figure = lambda *a: (drawn.append(a[1]), real(*a))
        try:
            for foe in fightmat.FOES:
                for start in range(1, 7):
                    for threat in range(start + 1):
                        del drawn[:]
                        cards = fightmat.draw(page, rect, me, threat, start, [('jam', 'Jam 60%')] * 3, font, 1.0, foe=foe)
                        self.assertEqual(len(cards), 3)
                        self.assertEqual(len(drawn), 1 if foe == 'rival' else start)
        finally:
            fightmat.foe_figure = real

    def test_the_mat_is_told(self):
        st = {'Fight': {'Trouble': {'Kind': 'A mugger crew', 'Open': 0}, 'Last': ['', ''], 'Threat': 2, 'Start': 3, 'Dealt': [], 'Tier': 2},
              'C': {'Name': 'Dex', 'Look': None}, 'Hurt': 0}
        self.assertEqual(fight.mat(st)['foe'], 'pipes')


if __name__ == '__main__':
    unittest.main()
