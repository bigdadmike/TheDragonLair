"""NL-92 (Shakespeare desk 12-09): interlude 5 and chapter 7 "The House of Arrears" (Gandor K17)."""
import itertools
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import fight as fight_mod, party, script, world  # noqa: E402


def house(flags=(), seed=5):
    w = world.World(chapter='ch07', seed=seed, heroes=party.ready_party(6))
    w.flags += list(flags)
    return w


def walk(w, picks, plan='fight'):
    out = []
    for p in picks:
        rs = w.replies()
        i = next(k for k, t in enumerate(rs) if p.lower() in t.lower())
        out += w.pick(i)
        while w.fight:
            out += w.auto(plan) if w.fight.hero_turn() else w.fight_do('end')
        while w.scene and w.scene['Stage'] == 'choose':         # 0.16.0: who takes a relic in hand, and then what it takes
            out += w.choose_price(0)
        if w.scene and w.scene['Stage'] == 'after':
            out += w.go_on()
    return out


class InterludeFive(unittest.TestCase):
    def test_six_hands_on_to_the_interlude_and_it_to_seven(self):
        self.assertEqual(world.World(chapter='ch06', seed=3).next_chapter_id(), 'in05')
        self.assertEqual(world.World(chapter='in05', seed=3).next_chapter_id(), 'ch07')

    def test_every_path_ends_with_one_chandler3_fact(self):
        for a, b in itertools.product(range(3), range(3)):
            w = world.World(chapter='in05', seed=5)
            out = []
            for sid, i in (('in05:s01', a), ('in05:s02', 0), ('in05:s03', 0), ('in05:s04', b), ('in05:s05', 0)):
                self.assertEqual(w.scene['Id'], sid)
                out += w.pick(min(i, len(w.replies()) - 1))
                out += w.go_on()
            self.assertTrue(w.over)
            self.assertEqual(len([f for f in ('chandler3-went', 'chandler3-forgot', 'chandler3-kept-the-cup') if f in w.flags]), 1)


class ChapterSeven(unittest.TestCase):
    def test_twelve_scenes_every_reply_leads_on(self):
        w = house()
        self.assertEqual(len(w.scenes), 12)
        for sid, sc in w.scenes.items():
            for r in sc['Replies']:
                o = script.outcome(r['Leads'])
                self.assertTrue(o['Goto'] or o['End'] or o['Fight'], (sid, r['Text']))

    def test_s06_shows_only_the_interlude_s_reply(self):
        w = house(['chandler3-forgot'])
        w.scene = {'Id': 'ch07:s06', 'Stage': 'pick', 'Said': []}
        self.assertEqual(w.replies(), ['Ask the old man his name.'])

    def test_the_bell_marks_a_thread_and_strikes_nothing(self):
        w = house(['chandler3-went'])
        w.scene = {'Id': 'ch07:s08', 'Stage': 'pick', 'Said': []}
        before = len([l for l in w.journal.lines if not l['Gone']])
        w.pick(0)
        self.assertEqual(w.scene['Stage'], 'choose')
        out = w.choose_price(0)
        self.assertTrue(any('Nothing is struck' in l for l in out))
        self.assertEqual(len([l for l in w.journal.lines if not l['Gone']]), before)
        self.assertIn('the-bell-without-a-tongue', w.items)
        marked = [l for l in w.journal.lines if l.get('Marked')]
        self.assertEqual(len(marked), 1)
        self.assertNotIn(marked[0], w.thread_choices(w.party[0]))

    def test_hang_it_back_still_camps_and_levels(self):
        w = house(['chandler3-went'])
        w.scene = {'Id': 'ch07:s08', 'Stage': 'pick', 'Said': []}
        walk(w, ['hang it back'])
        self.assertIn('bell-left', w.flags)
        self.assertEqual(w.scene['Id'], 'ch07:s11')

    def test_one_hero_looks_through_with_a_wisdom_save(self):
        w = house()
        h, parts = w.best('Wisdom save')
        self.assertTrue(any(p[1] == 'WIS' for p in parts))

    def test_the_house_fight(self):
        w = house()
        w.scene = {'Id': 'ch07:s09', 'Stage': 'pick', 'Said': []}
        w.pick(0)
        f = w.fight
        self.assertIsInstance(f, fight_mod.HouseFight)
        n = 0
        while w.fight and n < 3000:
            n += 1
            w.auto('fight') if f.hero_turn() else w.fight_do('end')
        self.assertIn(f.over, ('won', 'lost'))
        self.assertTrue(f.guard_in)
        self.assertEqual(w.scene['Next'], 'ch07:s10')

    def test_the_bell_holds_the_door(self):
        w = house(['rang-the-bell'])
        w.scene = {'Id': 'ch07:s09', 'Stage': 'pick', 'Said': []}
        w.pick(1)
        f = w.fight
        self.assertFalse([k for k, t in f.b.tokens.items() if t.get('Kind') == 'walker'])
        while w.fight:
            w.auto('fight') if f.hero_turn() else w.fight_do('end')
        self.assertFalse(f.minute_lost)

    def test_minute_lost_leaves_only_the_walk(self):
        w = house(['minute-lost'])
        w.scene = {'Id': 'ch07:s11', 'Stage': 'pick', 'Said': []}
        self.assertEqual(w.replies(), ['Walk her to the first shrine.'])

    def test_whole_chapter_ends_at_level_7(self):
        w = house(['chandler3-kept-the-cup'])
        out = walk(w, ['keep walking', 'join the queue', 'same as you', 'come for the bell', 'do not touch', 'leave the cup', 'need it more',
                       'pay the price', 'ring the bell', 'shut the door', 'walk her', 'coldbrook'])
        self.assertTrue(w.over)
        self.assertEqual(w.party[0]['Level'], 7)
        self.assertTrue(any(l.startswith('END OF CHAPTER 7') for l in out))

    def test_the_board_measure_inside_k17_s_lines(self):
        """K17 s5 + Gandor 12:19: ONE attack +5, walkers 2 + 1; on the board bot someone down <= 35 %, the minute lost <= 30 %."""
        down = lost = 0
        for s in range(100):
            w = house(seed=2000 + s)
            w.scene = {'Id': 'ch07:s09', 'Stage': 'pick', 'Said': []}
            w.pick(0)
            f = w.fight
            while w.fight:
                w.auto('fight') if f.hero_turn() else w.fight_do('end')
            down += bool(f.went_down())
            lost += f.minute_lost
        self.assertLessEqual(down, 35, down)
        self.assertLessEqual(lost, 30, lost)


if __name__ == '__main__':
    unittest.main()
