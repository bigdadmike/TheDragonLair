"""SH-73 (NetRunner 12-09, Gandor 13:58): the a4-raid clock (4 days), Juno before the copy, heat shows its change."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from splithorizon import story  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_crew import board_game  # noqa: E402


class RaidClock(unittest.TestCase):
    def test_a4_open_starts_the_clock_and_the_raid_waits_four_days(self):
        game = board_game(act=4)
        state, content = game['State'], game['Content']
        scenes = story.scene_set(state, content)
        a4, raid = story.scene_by_id(scenes, 'a4-open'), story.scene_by_id(scenes, 'a4-raid')
        for c in a4['Choices']:
            self.assertEqual(c['Effects']['clocks']['act4-raid'], 4)
        state['Scenes'].append('a4-open')
        story.apply_effects(state, content, a4['Choices'][0]['Effects'])
        self.assertFalse(story.trigger(state, raid['Trigger']))
        state['Day'] = int(state['Day']) + 3
        self.assertFalse(story.trigger(state, raid['Trigger']))
        state['Day'] = int(state['Day']) + 1
        self.assertTrue(story.trigger(state, raid['Trigger']))

    def test_an_old_save_counts_from_its_act_4_day(self):
        game = board_game(act=4)
        state, content = game['State'], game['Content']
        raid = story.scene_by_id(story.scene_set(state, content), 'a4-raid')
        state['Scenes'].append('a4-open')
        state['Clocks'].pop('act4-raid', None)
        state['Act4Day'] = int(state['Day']) - 4
        self.assertTrue(story.trigger(state, raid['Trigger']), 'Act 4 began 4 days before the save loaded')


class JunoThenTheCopy(unittest.TestCase):
    def test_juno_two_days_after_wren_and_the_copy_waits_for_juno(self):
        game = board_game(act=3)
        state, content = game['State'], game['Content']
        scenes = story.scene_set(state, content)
        wren, juno, copy = (story.scene_by_id(scenes, i) for i in ('a3-wren', 'a3-juno', 'a3-nemesis'))
        state['Clocks']['act3-nemesis'] = 0
        state['Wins'] = 10
        self.assertFalse(story.trigger(state, copy['Trigger']), 'no copy before Juno')
        state['Scenes'].append('a3-wren')
        story.apply_effects(state, content, wren['Choices'][1]['Effects'])
        self.assertFalse(story.trigger(state, juno['Trigger']))
        state['Day'] = int(state['Day']) + 2
        self.assertTrue(story.trigger(state, juno['Trigger']))
        state['Scenes'].append('a3-juno')
        story.apply_effects(state, content, juno['Choices'][0]['Effects'])
        self.assertFalse(story.trigger(state, copy['Trigger']), 'SH-75 (Gandor 15:52): not the day Juno is seen')
        state['Day'] = int(state['Day']) + 3
        self.assertTrue(story.trigger(state, copy['Trigger']), 'three days after Juno')


class HeatShowsItsChange(unittest.TestCase):
    def test_the_line(self):
        game = board_game(act=1)
        state, content = game['State'], game['Content']
        state['Heat'] = 10
        lines = story.apply_effects(state, content, {'heat': -3})
        self.assertIn('Heat 10 -> 7 (-3).', lines)


class Act4FromJuno(unittest.TestCase):
    """SH-74 (Gandor 14:27): Act 4's 8-day fallback counts from the day Juno is answered."""
    def test_answering_juno_marks_the_day_and_the_count_starts_there(self):
        from splithorizon import jobs
        game = board_game(act=3)
        state, content = game['State'], game['Content']
        scenes = story.scene_set(state, content)
        state['Pending'] = 'a3-juno'
        story.resolve_scene_choice(state, content, scenes, 1)
        self.assertEqual(state['JunoDay'], int(state['Day']))
        self.assertFalse(jobs.act4_ready(state))
        state['Day'] = int(state['Day']) + 8
        self.assertTrue(jobs.act4_ready(state))

    def test_an_old_save_that_saw_juno_counts_from_the_first_look(self):
        from splithorizon import jobs
        state = {'Scenes': ['a3-juno'], 'Day': 30}
        self.assertFalse(jobs.act4_ready(state))
        self.assertEqual(state['JunoDay'], 30)


if __name__ == '__main__':
    unittest.main()
