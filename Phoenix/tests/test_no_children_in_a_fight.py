"""Studio rule (Oracle, 2026-12-22 09:15): no children in a fight, in any game."""
import json
import os
import re
import unittest

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
YOUNG = re.compile(r"\b(child|children|kid|kids|boy|boys|girl|girls|teen\w*|toddler|baby|babies|schoolboy|schoolgirl|infant)\b", re.I)


def fighters(o):
    """Everything in the data with hit points and a name."""
    if isinstance(o, dict):
        if 'Hp' in o and 'Name' in o:
            yield o
        for x in o.values():
            yield from fighters(x)
    elif isinstance(o, list):
        for x in o:
            yield from fighters(x)


class NoChildrenInAFight(unittest.TestCase):
    def test_nobody_with_hit_points_is_a_child(self):
        seen = 0
        for f in sorted(os.listdir(DATA)):
            if not f.endswith('.json'):
                continue
            with open(os.path.join(DATA, f), encoding='utf-8') as fh:
                for who in fighters(json.load(fh)):
                    seen += 1
                    words = ' '.join(str(who.get(k, '')) for k in ('Name', 'Kind', 'Look', 'Text', 'Note'))
                    self.assertIsNone(YOUNG.search(words), '%s: %s' % (f, words))
                    self.assertFalse(isinstance(who.get('Age'), int) and who['Age'] < 18, '%s: %s' % (f, who['Name']))
        self.assertGreater(seen, 15)


if __name__ == '__main__':
    unittest.main()
