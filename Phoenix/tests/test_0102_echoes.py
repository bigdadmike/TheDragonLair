"""0.10.2: what the crew did comes back once, and no line is spoken over what happened."""
import glob
import json
import os
import re
import unittest

from phoenix import act2, city, echoes, missions2, missions3

HERE = os.path.dirname(os.path.abspath(__file__))


def crew(*flags):
    c = city.new_city(seed=5)
    c['mission_flags'] = list(flags)
    return c


class Echoes(unittest.TestCase):
    def test_every_flag_it_waits_for_is_set_somewhere(self):
        code = ''.join(open(f, encoding='utf-8').read() for f in glob.glob(os.path.join(HERE, '..', 'phoenix', 'miss*.py')))
        code += open(os.path.join(HERE, '..', 'data', 'act1_missions2.json'), encoding='utf-8').read()
        W = echoes.W()
        for x in [y for z in W['At'].values() for y in z] + list(W['Instead'].values()):
            f = x['If']
            self.assertTrue(f in code or f.startswith('zion-1-said-') and f[12:] in ('nobody', 'you', 'not-say'), f)

    def test_the_old_words_are_still_there_to_be_changed(self):
        for key, x in echoes.W()['Instead'].items():
            if 'Old' in x:
                mid, part = key.split()
                self.assertIn(x['Old'], missions2.W(mid)[part], key)

    def test_a_torn_list_is_not_read_as_forty_lines(self):
        a = missions2.W('SYN-2')['After']
        self.assertIn('forty lines', echoes.instead(crew(), 'SYN-2 After', a))
        self.assertNotIn('forty lines', echoes.instead(crew('no-fortieth-name'), 'SYN-2 After', a))
        self.assertIn('torn line', missions2.offer(crew('no-fortieth-name'), 'SYN-3', missions2.W('SYN-3')))

    def test_the_finales_remember(self):
        c = crew('collected-kind')
        self.assertIn('the stall is open', ' '.join(missions3.scene(c, 'SYN-6')))
        self.assertNotIn('cups on the crate', ' '.join(missions3.scene(crew(), 'SYN-6')))

    def test_the_clerk_says_it_once(self):
        c = crew('hesham-remembers')
        self.assertEqual(len(echoes.once(c, 'hesham')), 1)
        self.assertEqual(echoes.once(c, 'hesham'), [])
        c2 = city.from_plain(json.loads(json.dumps(city.to_plain(c))))
        self.assertEqual(echoes.once(c2, 'hesham'), [])


if __name__ == '__main__':
    unittest.main()
