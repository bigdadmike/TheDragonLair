"""0.8.3: Vault 42, 43 and 52 are Deep 42, 43 and 52 wherever a player can read them. Inside keys and picture names stay."""
import glob
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path[:0] = [ROOT]
from phoenix import city, game, saves  # noqa: E402

OLD = re.compile(r'\b(Vault|VAULT)(?: |&nbsp;)?\d')


class DeepNames(unittest.TestCase):
    def test_no_numbered_vault_is_left_to_read(self):
        fs = [f for d in ('data/*.json', 'phoenix/*.py', 'view/*.py', 'book/*.html', 'stories/*.html') for f in glob.glob(os.path.join(ROOT, d)) if not f.endswith('saves.py')]
        self.assertGreater(len(fs), 30)
        for f in fs:
            with open(f, encoding='utf-8') as fh:
                self.assertEqual(OLD.findall(fh.read()), [], f)

    def test_an_old_journal_says_the_new_name(self):
        st = game.new_game(4)
        while st['Screen'] != 'part':
            game.act(st, {'dice': 'dice:game', 'crew': 'crew:iconic'}.get(st['Screen']) or game.options(st)[0][1])
        st['Journal'] = ['Somebody is selling Vault 43.', 'VAULT 42 HUMS.', 'A Vaultborn came up.']
        st['Flags'] = dict.fromkeys(['knows-vault42'], True) if isinstance(st['Flags'], dict) else ['knows-vault42']
        kept = {'Kind': 'prelude', 'St': json.loads(json.dumps(st)), 'Dice': None, 'Rolled': []}
        new = saves.built('prelude', kept)
        self.assertEqual(new['Journal'], ['Somebody is selling Deep 43.', 'DEEP 42 HUMS.', 'A Deepborn came up.'])
        self.assertIn('knows-vault42', new['Flags'])
        self.assertIn('Vault 43', kept['St']['Journal'][0])          # the file itself is not touched

    def test_what_a_player_typed_is_theirs(self):
        self.assertEqual(saves.renamed({'Own': {'Saw': 'Vault 43, open.'}, 'Log': ['Vault 52']}), {'Own': {'Saw': 'Vault 43, open.'}, 'Log': ['Deep 52']})

    def test_a_city_from_before(self):
        c = city.new_city(seed=3)
        raw = city.to_plain(c)
        raw['log'] = ['Vault 43 is still shut.']
        new = saves.built('city', {'Kind': 'city', 'Game': json.dumps(raw)})
        self.assertEqual(new['log'][0], 'Deep 43 is still shut.')


if __name__ == '__main__':
    unittest.main()
