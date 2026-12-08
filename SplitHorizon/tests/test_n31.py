"""NetRunner N31 (2026-12-02): the Wash is the place; the Washline are the people (Gandor 12-02 10:32, on N29's list).
Lines that put you somewhere "on the Washline" now say the Wash; lines about the gang (its repair counter, its stacks,
its co-op, its circuit, a decker out of the Washline, its collector) keep the faction's name."""
import os
import unittest

from helpers import ROOT

DATA = os.path.join(ROOT, 'data')
PLACE = ('on the Washline', 'to the Washline', 'in the Washline', 'Word on the Washline')


def every_text_file():
    for folder, _dirs, files in os.walk(DATA):
        for name in files:
            if name.endswith(('.json', '.md')):
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    yield os.path.relpath(os.path.join(folder, name), DATA), handle.read()


class TheWash(unittest.TestCase):
    def test_nobody_is_on_the_washline_any_more(self):
        for name, text in every_text_file():
            text = text.replace('the Washline co-op', 'the co-op')          # the people's co-op: it stays
            for words in PLACE:
                self.assertFalse(words in text, '%s still says %r' % (name, words))

    def test_the_lines_gandor_named_read_as_he_wrote_them(self):
        found = '\n'.join(text for _name, text in every_text_file())
        for line in ('Two rooms over a laundromat in the Wash.', 'Go down to the Wash.', 'You went down to the Wash.',
                     'Rents in the Wash rise again.', 'Passed hand to hand in the Wash.', 'an address in the Wash',
                     'You grew up in the Wash. Nothing extra'):
            self.assertIn(line, found)

    def test_the_people_keep_their_name(self):
        found = '\n'.join(text for _name, text in every_text_file())
        for line in ('the Washline repair counter', 'the Washline stacks', 'the Washline co-op', 'a decker out of the Washline',
                     'Bands from the Washline circuit', 'The Washline thinks a little better of you'):
            self.assertIn(line, found)

    def test_the_net_is_the_lattice_in_the_help(self):
        for name in ('27_netrunning.md', '30_every-role.md'):
            with open(os.path.join(DATA, 'help', name), encoding='utf-8') as handle:
                self.assertNotIn('Matrix', handle.read(), name)


if __name__ == '__main__':
    unittest.main()
