"""NetRunner N8 (2026-11-30, Doc 19:59): the title screen's heist demo starts in act 3 with no story behind it, so
crewjobs.offer(demo=True) does not ask a finale's When. Everywhere else the When is asked (test_n7)."""
import json
import os
import unittest

from helpers import ROOT  # noqa: F401  (puts the game on the path)
from splithorizon import console, crewjobs

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, 'fixtures', 'sh2_finales_batch3.json'), encoding='utf-8') as _handle:
    BATCH3 = json.load(_handle)


def start(when):
    game, _ = console.start('michael', 7, role='gun')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['Content']['Finales'] = {int(f['Act']): dict(f) for f in BATCH3['Finales']}
    game['Content']['Finales'][3]['When'] = when
    game['State']['Act'] = 3
    return game


class Demo(unittest.TestCase):
    def test_the_game_waits_for_when_and_the_demo_does_not(self):
        game = start('flag:a3-nemesis-seen')
        state, content = game['State'], game['Content']
        self.assertNotIn('a3-nemesis', state['Scenes'])
        for _ in range(3):
            job = crewjobs.offer(state, content)
            self.assertFalse(job and job.get('Finale'), 'the game: not until the scene has played')
        self.assertEqual(crewjobs.finale_for(state, content), (None, None))
        self.assertEqual(crewjobs.finale_for(state, content, ignore_when=True)[0]['Act'], 3)
        job = crewjobs.offer(state, content, demo=True)
        self.assertEqual((job['CrewJob'], job['Finale']['Act']), ('heist', 3), 'the demo: the act-3 heist, at once')
        self.assertIn('heist-offered-3', state['Flags'])

    def test_with_no_finales_file_the_demo_is_the_plain_heist(self):
        game = start('wins:99')
        game['Content']['Finales'] = {}
        job = crewjobs.offer(game['State'], game['Content'], demo=True)
        self.assertEqual((job['CrewJob'], 'Finale' in job), ('heist', False))

    def test_the_window_asks_for_the_demo(self):
        with open(os.path.join(os.path.dirname(HERE), 'splithorizon', 'window.py'), encoding='utf-8') as handle:
            text = handle.read()
        self.assertEqual(text.count("crewjobs.offer(state, game['Content'], demo=True)"), 1, 'the title screen\'s demo, and only it')
        self.assertEqual(text.count('crewjobs.offer('), 1)


if __name__ == '__main__':
    unittest.main()
