"""AF-60 (Shakespeare, AF-52's sweep): a talk check that passes into another scene with no PassText says that the talk worked."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, game, rng, rules


def state():
    c = rules.content()
    rng.init(5)
    ch = chargen.quick(c['Origins'][0]['Id'], c['Roles'][0]['Id'], c['Backgrounds'][0]['Id'], 'Talk')
    st, _ = game.new_game(ch, 'normal', seed=5, tutor=False, start='hollow:square')
    return st


def find_talk():
    """A real talk check whose pass and fail differ and with no PassText (AF-52's list: cross-main-square)."""
    for mid, m in sorted(game.modules().items()):
        for sid, sc in sorted(m.get('Scenes', {}).items()):
            for n, c in enumerate(sc.get('Choices', [])):
                ck = c.get('Check') or {}
                if ck.get('Skill') == 'Persuade' and ck.get('Pass') != ck.get('Fail') and not ck.get('PassText') and not c.get('If'):
                    return mid, sid, n
    return None


class TalkPassTests(unittest.TestCase):
    def play(self, ok):
        mid, sid, n = find_talk()
        st = state()
        st['Module'], st['Scene'] = mid, sid
        was = rules.check
        rules.check = lambda *a, **k: (ok, ['[roll]'])
        try:
            return game._choose(st, n)
        finally:
            rules.check = was

    def test_a_passed_talk_says_it_worked(self):
        self.assertIsNotNone(find_talk())
        self.assertIn(game.SAID['Persuade'][0], self.play(True))

    def test_a_failed_talk_does_not(self):
        out = self.play(False)
        self.assertNotIn(game.SAID['Persuade'][0], out)

    def test_only_talk_skills(self):
        self.assertEqual(game.TALK_SAID, ('Persuade', 'Intimidate'))


if __name__ == '__main__':
    unittest.main()
