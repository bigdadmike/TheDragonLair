"""Studio rule (Oracle, 2026-12-22 09:15): no children in a fight, in any game."""
import json
import os
import re
import unittest


DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
YOUNG = re.compile(r"\b(child|children|kid|kids|boy|boys|girl|girls|teen\w*|toddler|baby|babies|schoolboy|schoolgirl|infant)\b", re.I)


class NoChildrenInAFight(unittest.TestCase):
    def test_nobody_you_can_hire_is_a_child(self):
        with open(os.path.join(DATA, 'crew.json'), encoding='utf-8-sig') as fh:
            crew = json.load(fh)
        self.assertGreater(len(crew['Members']), 3)
        for m in crew['Members']:
            words = ' '.join(str(v) for v in m.values())
            self.assertIsNone(YOUNG.search(words), '%s: %s' % (m['Name'], words))
            self.assertFalse(isinstance(m.get('Age'), int) and m['Age'] < 18, m['Name'])

    def test_what_a_fight_says_names_no_child(self):
        with open(os.path.join(DATA, 'crew.json'), encoding='utf-8-sig') as fh:
            crew = json.load(fh)
        for part in ('Fight', 'Hunter', 'Raid', 'Meatside', 'RivalRun'):
            self.assertIsNone(YOUNG.search(json.dumps(crew[part])), part)


if __name__ == '__main__':
    unittest.main()
