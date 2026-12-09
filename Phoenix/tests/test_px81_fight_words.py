"""PX-81 (Dexter 12-09, Shakespeare's PX-80 run): every fight whose Part has FightWords with an Intro says that Intro once when it
starts, and its Objective where it has one (Part 6's Riftstalkers used to go straight to initiative). Fights without an Intro say
nothing new."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402


def start(pid, fid):
    st = game.new_game(seed=7)
    st = st[0] if isinstance(st, tuple) else st
    for c in ('cut:skip', 'go:style', 'style:thick', 'dice:game', 'crew:iconic', 'cut:skip'):   # as test_flow: a real crew
        game.act(st, c)
    st['Cut'], st['Screen'] = None, 'part'
    st['Part'] = [p.get('Id') for p in game.data('parts')['Parts']].index(pid)
    st['FightNext'] = {'Id': fid}
    st['Out'] = []
    game.fight_start(st)
    return st


class FightWords(unittest.TestCase):
    def test_every_intro_once(self):
        seen = 0
        for p in game.data('parts')['Parts']:
            fw = p.get('FightWords') or {}
            if not isinstance(p, dict) or not fw.get('Intro'):
                continue
            fid = fw.get('Id')
            if not fid or fid not in game.data('parts')['Fights']:
                continue
            st = start(p['Id'], fid)
            text = '\n'.join(st['Out'])
            self.assertEqual(text.count(fw['Intro'][:40]), 1, (p['Id'], st['Out'][:3]))
            seen += 1
        self.assertGreaterEqual(seen, 5)

    def test_part_six_says_its_intro_and_the_stabilizer(self):
        st = start('p6', 'p6-stalkers')
        text = '\n'.join(st['Out'])
        self.assertIn('Deep in the tunnels', text)
        self.assertIn('glitching stabilizer', text)


if __name__ == '__main__':
    unittest.main()
