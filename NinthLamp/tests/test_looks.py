"""NL 0.3.0 (owner 12-07): the house rule at the start, heroes you make, tokens, pictures, your own dice."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ninthlamp import fight, looks, party, rules, world  # noqa: E402


class Looks(unittest.TestCase):
    def tearDown(self):
        rules.STYLE = 'thick'
        del rules.OWN_D20[:]

    def test_house_rule_order_and_three_styles(self):
        self.assertEqual(looks.new_setup()['Step'], 'welcome')
        self.assertEqual([k for k, _, _ in looks.STYLES], ['story', 'thick', 'master'])
        self.assertEqual([k for k, _ in looks.DICE], ['game', 'mine', 'all'])

    def test_every_class_can_be_made_and_can_fight(self):
        for cls in rules.CLASSES:
            self.assertIn(cls, looks.CLASS_KIT)
            self.assertIn(cls, fight.KIT)
            for sk in looks.CLASS_KIT[cls][1]:
                self.assertIn(sk, rules.SKILLS)
            st = looks.new_setup()
            while st['Seats'][0]['Class'] != cls:
                looks.change(st, 'Class', 1)
            h = looks.build_party(st)[0]
            self.assertEqual(h['Class'], cls)
            self.assertGreater(h['MaxHp'], 0)

    def test_untouched_setup_is_the_ready_party(self):
        made, ready = looks.build_party(looks.new_setup()), party.ready_party(1)
        for a, b in zip(made, ready):
            for k in ('Name', 'Class', 'Species', 'Abilities', 'Skills', 'MaxHp', 'Threads'):
                self.assertEqual(a[k], b[k])
            self.assertEqual(set(a['Look']), {k for k, _ in looks.LAYERS})

    def test_every_layer_cycles_through_its_options(self):
        st = looks.new_setup()
        st['Seats'][0]['Figure'] = 'drawn'                       # a painted one is never bald
        for layer, options in looks.LAYERS:
            seen = set()
            for _ in options:
                seen.add(looks.change(st, layer, 1)['Look'][layer])
            self.assertEqual(seen, set(options))

    def test_names_unique_and_blank_name_falls_back(self):
        st = looks.new_setup()
        st['Seats'][0]['Name'] = ''
        st['Seats'][1]['Name'] = 'Celyn'
        names = [h['Name'] for h in looks.build_party(st)]
        self.assertEqual(len(set(names)), 4)
        self.assertEqual(names[0], 'Galen')

    def test_bring_your_own_picture(self):
        d = tempfile.mkdtemp()
        for f in ('mine.PNG', 'me.jpg', '_hidden.png', 'notes.txt'):
            open(os.path.join(d, f), 'w').close()
        self.assertEqual(looks.portraits(d), ['me.jpg', 'mine.PNG'])
        self.assertTrue(looks.portrait_path('me.jpg', d))
        self.assertIsNone(looks.portrait_path('gone.png', d))
        self.assertGreaterEqual(len(looks.portraits()), 12)          # the starter gallery ships

    def test_story_adds_two_and_own_die_is_used(self):
        st = looks.new_setup()
        w = world.World(seed=3, heroes=looks.build_party(st), style='story', own_dice=True)
        h, parts = w.best('Perception')
        self.assertIn((2, 'story setting'), parts)
        rules.OWN_D20.append(20)
        self.assertEqual(rules.d20(), 20)
        self.assertFalse(rules.OWN_D20)

    def test_a_made_company_plays_the_chapter(self):
        st = looks.new_setup()
        st['Seats'][0].update(Name='Maren')
        for _ in range(3):
            looks.change(st, 'Class', 1)
        w = world.World(seed=5, heroes=looks.build_party(st), style='master')
        for _ in range(900):
            if w.over:
                break
            if w.scene and w.scene['Stage'] == 'fight':
                w.auto('lamp')
            elif w.scene and w.scene['Stage'] == 'choose':
                w.choose_price(0)
            elif w.scene:
                w.pick(0) if w.scene['Stage'] == 'pick' else w.go_on()
            else:
                if w.talking:
                    w.ask('BYE')
                if w.map_id == 'wickmere':
                    w.step('E' if w.y == 8 else ('S' if w.y < 8 else 'N'))
                elif w.map_id == 'overworld':
                    w.step('E')
                else:
                    w.step('E' if w.x < 10 else ('N' if w.y > 6 else 'E'))
        self.assertTrue(w.over)


class K9(unittest.TestCase):
    def tearDown(self):
        rules.STYLE = 'thick'

    def test_one_swap_keeps_the_array(self):
        st = looks.new_setup()
        for _ in range(len(looks.SWAPS)):
            looks.change(st, 'Swap', 1)
            h = looks.build_party(st)[0]
            self.assertEqual(sorted(h['Base'].values()), sorted(rules.STANDARD_ARRAY))            # 0.18.0: and three points of the background on them

    def test_offered_threads_and_voice_lines(self):
        self.assertEqual({k: len(v) for k, v in looks.offered().items()}, {'Person': 6, 'Place': 6, 'Promise': 6, 'Memory': 6})
        st = looks.new_setup()
        looks.change(st, 'Promise', 3)
        looks.change(st, 'Memory', 1)
        h = looks.build_party(st)[0]
        self.assertIn('book', h['Threads']['promise'])
        self.assertNotIn('{name}', h['Threads']['promise'] + h['Memory'])
        self.assertEqual(looks.build_party(looks.new_setup())[0]['Threads'], party.ready_party(1)[0]['Threads'])
        for cls in rules.CLASSES:
            v = looks.voice_lines(cls)
            self.assertEqual((len(v['Select']), len(v['Order']), len(v['Low'])), (2, 2, 1))

    def test_bard_and_ranger_have_three_skills(self):
        self.assertEqual(len(looks.CLASS_KIT['Bard'][1]), 3)
        self.assertEqual(len(looks.CLASS_KIT['Ranger'][1]), 3)

    def test_a_lost_fight_costs_by_style(self):
        for style, want in (('story', 0), ('thick', 1), ('master', 4)):
            w = world.World(seed=3, style=style)
            before = sum(w.journal.memories(h['Name']) for h in w.party)

            class F(object):
                over, lighter = 'lost', ''

                def result(self, journal):
                    return []
            w.fight, w.scene = F(), {'Id': 'ch01:s09', 'Stage': 'fight'}
            w._fight_over()
            self.assertEqual(before - sum(w.journal.memories(h['Name']) for h in w.party), want, style)


if __name__ == '__main__':
    unittest.main()
