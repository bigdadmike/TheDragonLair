"""NL-71 (NetRunner desk 12-09): interlude 3 (Viggo's company) and chapter 5 "The Census" (Shakespeare's scribe files, Gandor K15).
This first part: interlude 3, the lean counter (K15 s1)."""
import itertools
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tests'))
from ninthlamp import world  # noqa: E402
from test_ch04 import play  # noqa: E402


def viggo(picks):
    w = world.World(chapter='in03', seed=5)
    out, seen = play(w, picks)
    return w, out, seen


class InterludeThree(unittest.TestCase):
    def test_four_hands_on_to_the_interlude(self):
        self.assertEqual(world.World(chapter='ch04', seed=3).next_chapter_id(), 'in03')

    def test_every_path_ends_with_one_company_fact_and_the_unwritten_line(self):
        for a, b, c, d in itertools.product(range(3), range(3), range(2), range(3)):
            w, out, seen = viggo({'in03:s01': a, 'in03:s02': b, 'in03:s03': c, 'in03:s04': d})
            self.assertTrue(w.over, (a, b, c, d))
            facts = [f for f in ('company-loyal', 'company-doubting', 'company-split') if f in w.flags]
            self.assertEqual(len(facts), 1, (a, b, c, d, w.flags))
            self.assertTrue(any('empty chair' in l for l in out))

    def test_talk_to_my_company_follows_the_lean(self):
        doubting = viggo({'in03:s01': 0, 'in03:s02': 0, 'in03:s03': 1, 'in03:s04': 2})[0]
        self.assertIn('company-doubting', doubting.flags)
        self.assertEqual(doubting.lean(), 3)
        loyal = viggo({'in03:s01': 1, 'in03:s02': 1, 'in03:s03': 0, 'in03:s04': 2})[0]
        self.assertIn('company-loyal', loyal.flags)
        even = viggo({'in03:s01': 0, 'in03:s02': 1, 'in03:s03': 0, 'in03:s04': 2})[0]
        self.assertEqual(even.lean(), 0)
        self.assertIn('company-split', even.flags)

    def test_the_offer_taken_or_refused_sets_its_fact_outright(self):
        self.assertIn('company-loyal', viggo({'in03:s01': 0, 'in03:s04': 0})[0].flags)
        self.assertIn('company-doubting', viggo({'in03:s01': 1, 'in03:s04': 1})[0].flags)


if __name__ == '__main__':
    unittest.main()


# ---------------------------------------------------------------------- NL-71 part two (Shakespeare desk 12-09): chapter 5 itself
from ninthlamp import fight as fight_mod, party  # noqa: E402


def census(flags=(), items=(), seed=5):
    w = world.World(chapter='ch05', seed=seed, heroes=party.ready_party(4))
    w.flags += list(flags)
    w.items += list(items)
    return w


def walk(w, picks, plan='lamp'):
    """Pick each reply whose words contain the given text; fights played by the bot; prices paid with the first line."""
    out = []
    for p in picks:
        rs = w.replies()
        i = next(k for k, t in enumerate(rs) if p.lower() in t.lower())
        out += w.pick(i)
        while w.fight:
            out += w.auto(plan) if w.fight.hero_turn() else w.fight_do('end')
        while w.scene and w.scene['Stage'] == 'choose':
            out += w.choose_price(0)
        if w.scene and w.scene['Stage'] == 'after':
            out += w.go_on()
    return out


class ChapterFive(unittest.TestCase):
    def test_the_interlude_hands_on_to_the_census(self):
        self.assertEqual(world.World(chapter='in03', seed=3).next_chapter_id(), 'ch05')

    def test_twelve_scenes_and_every_reply_leads_on(self):
        w = census()
        self.assertEqual(len(w.scenes), 12)
        for sid, sc in w.scenes.items():
            for r in sc['Replies']:
                o = world.script.outcome(r['Leads'])
                self.assertTrue(o['Goto'] or o['End'] or o['Fight'], (sid, r['Text']))

    def test_the_count_comes_on_and_moves(self):
        w = census(['company-doubting'])
        out = walk(w, ['board'])
        self.assertIn('THE COUNT: LIVING 12,404. OWED DEAD 9,731. LAMPS STILL LIT 47 of 62.', out)
        out = walk(w, ['who pays', 'go to ferrand', 'patron', 'together', 'watch from outside', 'copy'])
        self.assertEqual(w.count()[1], 11520)
        out = walk(w, ['put it out', 'viggo', 'hold'])
        self.assertIn('third-gate-lit', w.flags)                     # with the company it is safe (K15 s4: 100 %)
        self.assertLess(w.count()[1], 11520)                          # the dead who left took 100 each
        out = walk(w, ['sleep', 'coast'])
        self.assertTrue(w.over)
        self.assertEqual(w.party[0]['Level'], 5)
        self.assertTrue(any(l.startswith('END OF CHAPTER 5') for l in out))

    def test_lamp_out_at_dawn_costs_a_lamp_and_a_thousand(self):
        w = census()
        w.count_set(12404, 11000, 47, 62)
        w.scene = {'Id': 'ch05:s11', 'Stage': 'pick', 'Said': []}
        w.pick(0)
        self.assertEqual(w.count(), (12404, 12000, 46, 62))

    def test_the_scale_is_free_if_weighed_at_the_bridge(self):
        w = census(['company-split', 'has-the-scale', 'weighed-the-patron'], ['the-scale'])
        out = walk(w, ['fifth mark', 'we will', 'go to ferrand', 'use the scale'])
        self.assertTrue(any('answered this before' in l for l in out))
        self.assertFalse(any('price, shown once' in l for l in out))

    def test_the_scale_takes_a_thread_and_writes_the_holder_s_line(self):
        w = census(['company-split', 'has-the-scale'], ['the-scale'])
        out = walk(w, ['fifth mark', 'we will', 'go to ferrand', 'use the scale'])
        self.assertTrue(any('price, shown once' in l for l in out))
        lines = [h['Name'] for h in w.party if 'Weighed an alderman on the Scale, and paid with the memory of a kindness.' in h['Life']]
        self.assertEqual(len(lines), 1)

    def test_bertil_gives_advantage_and_the_button_says_so(self):
        w = census(['company-doubting'])
        walk(w, ['board', 'we will', 'go to ferrand', 'patron', 'together'])
        self.assertTrue(any('with advantage' in t for t in w.replies()))
        out = walk(w, ['quietly'])
        self.assertTrue(any('With advantage' in l for l in out))

    def test_ch04_scale_carries_as_the_flag(self):
        w = world.World(chapter='ch04', seed=3)
        w._effects(['GIVE the-scale'])
        self.assertIn('has-the-scale', w.flags)

    def test_the_defend_fight_lasts_eight_rounds_and_nobody_need_be_beaten(self):
        w = census()
        w.scene = {'Id': 'ch05:s10', 'Stage': 'pick', 'Said': []}
        w.pick(0)
        f = w.fight
        self.assertIsInstance(f, fight_mod.DefendFight)
        n = 0
        while w.fight and n < 3000:
            n += 1
            w.auto('lamp') if f.hero_turn() else w.fight_do('end')
        self.assertIn(f.over, ('dawn-lit', 'dawn-out', 'lost'))
        if f.over != 'lost':
            self.assertEqual(f.round, 8)
        self.assertEqual(w.scene['Next'], 'ch05:s11')

    def test_the_board_measure_as_ruled(self):
        """0.18.1 (Gandor 12-23 06:21): 65 to 75 in 100 is where the Third Gate should be. It was: K15 s4: 200 seeds on the board; under 75 % lit at dawn, the third clerk of round 2 is dropped."""
        lit = 0
        for s in range(200):
            w = census(seed=1000 + s)
            w.scene = {'Id': 'ch05:s10', 'Stage': 'pick', 'Said': []}
            w.pick(0)
            f = w.fight
            while w.fight:
                w.auto('lamp') if f.hero_turn() else w.fight_do('end')
            lit += f.over == 'dawn-lit'
        self.assertTrue(124 <= lit <= 160, lit)
