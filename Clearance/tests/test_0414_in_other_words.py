"""0.4.14: a line that a campaign says again is said in other words (data/again.json), and never one line twice running."""
import json
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tests')]
from clearance import sheet               # noqa: E402
from clearance import world as W          # noqa: E402
from test_0412_in_a_fight_too import team  # noqa: E402


class InOtherWords(unittest.TestCase):
    def test_the_first_time_a_line_is_itself_and_then_each_of_the_others(self):
        w = team()
        for k, more in W.again().items():
            if '{' in k:
                continue
            said = [w._vary([k])[0] for _ in range(len(more) + 2)]
            self.assertEqual(said, [k] + more + [k])

    def test_a_name_and_a_quirk(self):
        w = team()
        v = w.team[1]
        v['quirk'] = 'Lucky'
        k = '%s uses Lucky. Nobody seems to notice.' % v['name']
        self.assertEqual(w._vary([k]), [k])
        x = w._vary([k])[0]
        self.assertNotEqual(x, k)
        self.assertIn('%s uses Lucky' % v['name'], x)
        self.assertNotIn('{', x)

    def test_every_line_can_be_heard(self):
        """Each of them is written somewhere in the game."""
        text = ''
        for d, _, fs in os.walk(os.path.join(ROOT, 'clearance')):
            for f in fs:
                if f.endswith(('.py', '.json')) and f != 'again.json':
                    with open(os.path.join(d, f), encoding='utf-8') as h:
                        text += h.read().replace('\\"', '"')
        for k in W.again():
            self.assertIn(k.replace('{who}', '%s').replace('{quirk}', '%s').strip(), text)

    def test_it_is_kept_in_the_save_and_an_older_save_opens(self):
        w = team()
        k = 'You go back down to level 38. The lamp in the debriefing room is still on.'
        w._vary([k])
        j = json.loads(json.dumps(w.to_json()))
        self.assertNotEqual(W.World.from_json(j)._vary([k]), [k])
        j.pop('heard')
        self.assertEqual(W.World.from_json(j)._vary([k]), [k])

    def test_a_smile_asked_for_in_the_middle_reads_nothing_twice(self):
        """The card is tried on a copy, stops at the question, and is played out after it: the words must be the same ones."""
        asked = 0
        for s in range(40):
            r = random.Random(s)
            w = team(r.choice([c['Name'] for c in sheet.book()['Classes']]), seed=s + 5)
            w.asks_smiles = True
            for _ in range(160):
                o = [c for _, c in w.options()]
                if not o:
                    break
                w.team[0]['smiles'] = max(3, w.team[0]['smiles'])
                before = len(w.log)
                held = bool(w.hold)
                lines = list(w.hold['lines']) if held else []
                out = w.act(r.choice(o))
                if held and lines and 'opinion' not in str(w.hold):
                    asked += 1
                    self.assertFalse(any(x in lines for x in out if len(x) > 40 and '[ROLL]' not in x), (lines, out))
                self.assertGreaterEqual(len(w.log), before)
        self.assertGreater(asked, 30)

    def test_the_hand_does_not_say_one_line_twice_running(self):
        w = team()
        said = []
        for _ in range(6):
            w.done = set(x for x in w.done if x[1] != 'hand')
            if 'hand up' not in [c['cmd'] for c in w._yours()]:
                self.skipTest('no hand here')
            said.append(w.act('hand up')[-1])
            w.act('hand down')
        self.assertTrue(all(a != b for a, b in zip(said, said[1:])))


if __name__ == '__main__':
    unittest.main()
