"""NL-96 (Shakespeare desk 12-09): interlude 6 (Ebba), chapter 8 "The Owed Host", interlude 7 (Cuthbert) (Gandor K18 + addendum 2)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import fight as fight_mod, party, script, world  # noqa: E402


def host(flags=(), seed=5):
    w = world.World(chapter='ch08', seed=seed, heroes=party.ready_party(7))
    w.flags += list(flags)
    w.items.append('hand-lamp')
    return w


def walk(w, picks, plan='fight'):
    out = []
    for p in picks:
        rs = w.replies()
        i = next(k for k, t in enumerate(rs) if p.lower() in t.lower())
        out += w.pick(i)
        while w.fight:
            out += w.auto(plan) if w.fight.hero_turn() else w.fight_do('end')
        if w.scene and w.scene['Stage'] == 'choose':
            out += w.choose_price(0)
        if w.scene and w.scene['Stage'] == 'after':
            out += w.go_on()
    return out


def measure(fid, n=100):
    down = won = 0
    for s in range(n):
        w = host(seed=4000 + s)
        w.scene = {'Id': 'ch08:s06' if fid == 'coldbrook-ford' else 'ch08:s08', 'Stage': 'pick', 'Said': []}
        w._start_fight({'Fight': fid}, False, [], pour=False)
        f = w.fight
        while w.fight:
            w.auto('fight') if f.hero_turn() else w.fight_do('end')
        down += bool(f.went_down())
        won += f.over in ('won', 'bank', 'enough', 'touched')
    return down, won


class Order(unittest.TestCase):
    def test_seven_then_ebba_then_eight_then_cuthbert(self):
        self.assertEqual(world.World(chapter='ch07', seed=3).next_chapter_id(), 'in06')
        self.assertEqual(world.World(chapter='in06', seed=3).next_chapter_id(), 'ch08')
        self.assertEqual(world.World(chapter='ch08', seed=3).next_chapter_id(), 'in07')

    def test_every_reply_leads_on(self):
        for ch in ('in06', 'ch08', 'in07'):
            w = world.World(chapter=ch, seed=3)
            for sid, sc in w.scenes.items():
                for r in sc['Replies']:
                    o = script.outcome(r['Leads'])
                    self.assertTrue(o['Goto'] or o['End'] or o['Fight'], (sid, r['Text']))


class ChapterEight(unittest.TestCase):
    def test_the_talk_path_to_level_8(self):
        w = host(['novice-went-down'])
        out = walk(w, ['unwrap', 'take the slate', 'read constance', 'house sent word', 'then we will go', 'light the lamp first',
                       'speak the lamp words', 'pay it', 'look for captain', 'camp', 'old capital'])
        self.assertTrue(w.over)
        self.assertEqual(w.party[0]['Level'], 8)
        self.assertIn('host-counted', w.flags)
        self.assertFalse(any('Wickmere' in l for l in out))           # only chapter 1's lamp is the Ninth
        self.assertTrue(any('promise: ----' in l for l in out))

    def test_the_host_counts_once(self):
        w = host()
        w._effects(['COUNT-SET host', 'COUNT-SET host'])
        self.assertEqual(w.count()[1], 9731 + 3000)

    def test_the_words_are_not_offered_after_steel(self):
        w = host(['fought-the-host'])
        w.scene = {'Id': 'ch08:s08', 'Stage': 'pick', 'Said': []}
        self.assertEqual(w.replies(), ['To the fight.'])

    def test_say_enough_ends_the_ford_and_plays_s05(self):
        w = host(['spoke-to-captain'])
        w.scene = {'Id': 'ch08:s06', 'Stage': 'pick', 'Said': []}
        w.pick(0)
        self.assertIsInstance(w.fight, fight_mod.FordFight)
        while w.fight and not w.fight.hero_turn():
            w.fight_do('end')
        w.fight_do('light')
        self.assertEqual(w.scene['Next'], 'ch08:s05')

    def test_the_board_measures_inside_k18_s_lines(self):
        for fid in ('coldbrook-ford', 'coldbrook-undercroft'):
            down, won = measure(fid, 60)
            self.assertLessEqual(down, 21, (fid, down))           # 35 % of 60
            self.assertGreaterEqual(won, 59, fid)                 # 0.16.0: 98 of 100 of a careless player's, as it was before (300 fights each)


if __name__ == '__main__':
    unittest.main()
