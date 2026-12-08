"""FIRST LIGHT, the tutorial module (owner 2026-11-26 00:55): three acts with a story, and it makes you use the game."""
import unittest

from bot import Bot
from splithorizon import console, modules


def scene_ids(game):
    return [s for s in game['State']['Scenes'] if s.startswith('tut-')]


class TutorialModuleTests(unittest.TestCase):
    def test_it_loads_clean(self):
        content = console.load_content()
        module = modules.get_module(content, 'tut')
        self.assertIsNotNone(module)
        self.assertEqual(modules.check_module(module), [])
        self.assertEqual(sorted({s['Chapter'] for s in module['Scenes']}), [1, 2, 3])

    def test_it_plays_through_by_using_the_game(self):
        game, out = console.start('tutee', 21, difficulty_level='easy', tutorial=True)
        self.assertTrue(any('FIRST LIGHT' in str(l) for l in out))
        bot = Bot(game)
        bot.answer_pending()
        from splithorizon import jobs

        def run_tutorial_jobs():
            for _ in range(8):                            # retries, if a run goes wrong
                board = jobs.board(game)
                mine = [j for j in board if str(j.get('Module', '')) == 'tut']
                if not mine:
                    return
                bot.run_job(board.index(mine[0]) + 1)
                bot.answer_pending()

        steps = ['sheet', 'shop', 'buy DockMule', 'load RustKey TideGauge DockMule', 'phone', 'goods sites', 'goods go 1', 'goods buy synth-protein 1', 'chrome', 'crew']
        for step in steps:
            out += console.command(game, step)
            bot.answer_pending()
            run_tutorial_jobs()
        run_tutorial_jobs()
        self.assertIn('tut-done', game['State']['Flags'])
        self.assertIn('tut', game['State']['ModulesDone'])
        for did in ('sheet', 'buy', 'load', 'phone', 'goods:buy', 'chrome', 'crew', 'solved-circuit'):
            self.assertIn(did, game['State']['Did'])


if __name__ == '__main__':
    unittest.main()
