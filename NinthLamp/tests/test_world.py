"""NL 0.1 (Doc, owner 12-02 09:24): walking chapter 1 - Dexter's map, Shakespeare's scenes and talk, Gandor's K6 light."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ninthlamp import script, world  # noqa: E402


def through(w, picks=0, limit=800, plan='lamp'):
    """Plays on: the first reply each time, walking toward Aldersford's lamp. Returns every line shown."""
    lines = []
    for _ in range(limit):
        if w.over:
            break
        if w.scene:
            stage = w.scene['Stage']
            if stage == 'fight':
                lines += w.auto(plan)
            elif stage == 'choose':
                lines += w.choose_price(0)
            else:
                lines += w.pick(picks) if stage == 'pick' else w.go_on()
            continue
        if w.map_id == 'wickmere':
            d = 'E' if w.y == 8 else ('S' if w.y < 8 else 'N')
        elif w.map_id == 'overworld':
            d = 'E'
        else:
            d = 'E' if w.x < 10 else ('N' if w.y > 6 else 'E')
        lines += w.step(d)
    return lines


class GridFight(unittest.TestCase):
    def test_the_lamp_wins_it_driven_off_and_the_price_is_chosen(self):
        for seed in range(6):
            w = world.World(seed=seed)
            lines = through(w)
            self.assertTrue(w.over, seed)
            self.assertIn('lit-in-the-fight', w.flags, seed)
            self.assertTrue(any(l.startswith('The price, shown once') for l in lines))

    def test_by_swords_too_and_never_dead(self):
        ends = set()
        for seed in range(8):
            w = world.World(seed=seed)
            lines = through(w, plan='fight')
            self.assertTrue(w.over, seed)
            ends.add('won' if any('GREEN IS YOURS' in l for l in lines) else 'lost' if any('Everyone is down' in l for l in lines) else '?')
            self.assertTrue(all(h['Hp'] >= 1 for h in w.party))
        self.assertIn('won', ends)

    def test_the_board_is_the_chapters(self):
        from ninthlamp import fight
        rows = fight.parse_rows(world._load('ch01-the-ninth-lamp.md'), 'aldersford-green')
        self.assertEqual(rows[3], 'P..L~~.')
        self.assertEqual(len(rows), 7)


class Gandor1037(unittest.TestCase):
    def test_every_hero_starts_with_a_memory_so_the_lamp_is_never_free(self):
        w = world.World(seed=1)
        mem = [l for l in w.journal.lines if l['Kind'] == 'memory']
        self.assertEqual(sorted(l['Who'] for l in mem), sorted(h['Name'] for h in w.party))
        self.assertEqual(len(w.price_choices()), 4)

    def test_replies_with_a_roll_show_the_odds(self):
        w = world.World(seed=1)
        w.scene = {'Id': 'ch01:s10', 'Stage': 'pick', 'Said': []}
        r = w.replies()[1]
        self.assertRegex(r, r'\[\w+, Persuasion DC 15, \d+%\]$')
        self.assertNotIn('[', w.replies()[0])

    def test_no_makers_notes_on_screen(self):
        w = world.World(seed=2)
        lines = through(w)
        for l in lines:
            self.assertNotRegex(l, r'build|\[CHECK|Gandor|Doc\b')


class Script(unittest.TestCase):
    def test_fourteen_scenes_each_with_words_and_replies(self):
        w = world.World(seed=1)
        self.assertEqual(len(w.scenes), 18)                       # 14 and the lamp house's four (NL 0.4.0)
        for s in w.scenes.values():
            self.assertTrue(s['Text'] and s['Replies'], s['Id'])

    def test_a_check_has_both_branches(self):
        o = script.outcome('Check: Survival, DC 13. Success: the dog is a sheepdog. Do: GIVE dog (a companion). Failure: you find a lead. Then Scene 7.')
        self.assertEqual((o['Check']['Skill'], o['Check']['Dc'], o['Goto']), ('Survival', 13, 7))
        self.assertEqual(o['Check']['SuccessDo'], ['GIVE dog (a companion)'])
        self.assertEqual(script.effect(o['Check']['SuccessDo'][0]), ('GIVE', 'dog'))


class Walking(unittest.TestCase):
    def test_the_chapter_plays_from_the_step_to_the_end(self):
        w = world.World(seed=2)
        through(w)
        self.assertTrue(w.over)
        for sid in ('ch01:s01', 'ch01:s04', 'ch01:s05', 'ch01:s06', 'ch01:s07', 'ch01:s10', 'ch01:s11', 'ch01:s14'):
            self.assertIn(sid, w.played)
        self.assertIn('ninth-lit', w.flags)
        self.assertEqual(w.party[0]['Level'], 2)
        self.assertIn('hand-lamp', w.items)

    def test_the_light_stops_at_mile_eight(self):
        w = world.World(seed=1)
        self.assertTrue(w.lamp_light(38, 16) if w.map_id == 'overworld' else True)
        w.map_id = 'overworld'
        self.assertTrue(w.lamp_light(38, 16))
        self.assertFalse(w.lamp_light(39, 16))

    def test_the_ford_is_shut_until_the_ninth_is_lit(self):
        w = world.World(seed=1)
        w.scene, w.map_id, w.x, w.y = None, 'overworld', 74, 16
        self.assertIn('black water', ' '.join(w.step('E')))
        self.assertEqual(w.x, 74)
        w.flags.append('ninth-lit')
        w.step('E')
        self.assertEqual(w.x, 75)

    def test_the_dark_sends_no_more_than_one_a_mile(self):
        w = world.World(seed=5)
        w.scene, w.map_id, w.dark_on = None, 'overworld', True
        sends = []
        for i in range(200):
            w.x, w.y = 45, 16
            if w._dark_step():
                sends.append(i)
        self.assertTrue(sends)
        self.assertTrue(all(b - a >= world.DARK_GAP for a, b in zip(sends, sends[1:])))

    def test_walls_block_and_people_talk(self):
        w = world.World(seed=1)
        w.scene = None
        w.x, w.y = 9, 9                                   # below Oswin (9, 8)
        out = w.step('N')
        self.assertTrue(w.talking)
        self.assertIn('NAME', ' '.join(out))
        self.assertIn('Oswin', ' '.join(w.ask('name')))
        self.assertIn('LAMP', w.known_words())
        w.ask('bye')
        self.assertIsNone(w.talking)


if __name__ == '__main__':
    unittest.main()
