"""content.py - ported by meaning from the reference's Test-SH.Content.ps1 (16 checks), plus the game's own data."""
import os
import tempfile
import unittest

from helpers import DATA
from splithorizon import content, factions, journal


class FileTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.folder.cleanup()

    def write(self, name, text):
        path = os.path.join(self.folder.name, name)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        return path

    def test_records_load_with_their_fields(self):
        records = content.load_records(self.write('four.json', '[{"Id":"a","N":1},{"Id":"b","N":2},null,{"Id":"c","N":3},{"Id":"d","N":4}]'))
        self.assertEqual(len(records), 4)
        self.assertEqual((records[0]['Id'], records[3]['N']), ('a', 4))
        self.assertEqual(len(content.load_records(self.write('one.json', '[{"Id":"a"}]'))), 1)
        self.assertEqual(len(content.load_records(self.write('obj.json', '{"Id":"a"}'))), 1)

    def test_a_file_saved_by_windows_with_a_mark_at_the_front_loads(self):
        self.assertEqual(len(content.load_records(self.write('bom.json', '﻿[{"Id":"a"}]'))), 1)

    def test_file_errors(self):
        with self.assertRaisesRegex(content.ContentError, 'not found'):
            content.load_records(os.path.join(self.folder.name, 'none.json'))
        with self.assertRaisesRegex(content.ContentError, 'not valid JSON'):
            content.load_records(self.write('bad.json', '[{"Id": '))
        with self.assertRaisesRegex(content.ContentError, 'not valid JSON'):
            content.load_records(self.write('empty.json', '  \n'))


class CheckTests(unittest.TestCase):
    def test_missing_fields(self):
        record = {'Id': 'a', 'Zero': 0, 'No': False, 'Blank': '', 'Nothing': None}
        self.assertEqual(content.missing_fields(record, ['Id', 'Zero', 'No']), [])
        self.assertEqual(content.missing_fields(record, ['Blank', 'Nothing', 'Absent']), ['Blank', 'Nothing', 'Absent'])
        self.assertEqual(content.missing_fields(None, ['Id']), ['Id'])

    def test_a_bad_set(self):
        records = [{'Id': 'p1', 'Name': '', 'Price': 5}, {'Id': 'p2', 'Name': 'Two'}, {'Name': 'NoId', 'Price': 1}, {'Id': 'P1', 'Name': 'Again', 'Price': 2}]
        problems = content.check_set(records, ['Name', 'Price'], 'things')
        self.assertEqual(len(problems), 4, problems)
        self.assertIn('things[0] p1: missing Name', problems)
        self.assertIn('things[1] p2: missing Price', problems)
        self.assertIn('things[2] ?: missing Id', problems)
        self.assertEqual([p for p in problems if 'duplicate' in p], ['things: duplicate Id p1'])

    def test_clean_and_empty_sets(self):
        self.assertEqual(content.check_set([{'Id': 'a', 'Name': 'A'}, {'Id': 'b', 'Name': 'B'}], ['Name'], 'x'), [])
        self.assertEqual(content.check_set([], ['Name'], 'x'), [])
        self.assertEqual(content.check_set(None, ['Name'], 'x'), [])
        self.assertEqual(len(content.check_set([None, 'text'], ['Name'], 'x')), 4)


class PackageTests(unittest.TestCase):
    def test_the_package_says_its_version(self):
        import splithorizon
        self.assertRegex(splithorizon.VERSION, r'^[34]\.\d+\.\d+')


class GameDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = content.load_content(DATA)

    def test_the_game_data_loads_and_is_clean(self):
        c = self.content
        self.assertEqual(content.check_content(c), [])
        self.assertEqual((len(c['Programs']), len(c['Ice']), len(c['Factions']), len(c['Ranks']), len(c['Skills'])), (23, 19, 8, 8, 14))
        self.assertGreaterEqual(len(c['Story']), 15)
        self.assertGreaterEqual(len(c['Events']), 12)
        self.assertGreaterEqual(len(c['Synergy']['Moments']), 23)

    def test_loading_hands_the_rules_to_their_owners(self):
        self.assertEqual(factions.rival_of('commons'), 'corvid')
        self.assertEqual(factions.rank_name(10), 'Known')
        self.assertEqual(len(journal.skill_catalog()), 14)

    def test_gandors_skill_rulings_are_data(self):
        self.assertEqual(self.content['SkillUse'], {'BelowRank5': 34, 'Rank5To8': 12, 'AboveRank8': 4})
        self.assertEqual(self.content['SkillStart'], {'intrusion': 1, 'streetwise': 1, 'endurance': 1})

    def test_the_content_check_finds_a_broken_rival_and_a_hole_in_the_ranks(self):
        broken = dict(self.content)
        broken['Factions'] = [dict(f) for f in self.content['Factions']]
        broken['Factions'][0]['Rival'] = 'nobody'
        broken['Ranks'] = [dict(r) for r in self.content['Ranks']]
        broken['Ranks'][3]['To'] = 8
        problems = content.check_content(broken)
        self.assertTrue(any('rival that is not a faction: nobody' in p for p in problems))
        self.assertTrue(any('standing 9 does not have exactly one rank' in p for p in problems))


if __name__ == '__main__':
    unittest.main()
