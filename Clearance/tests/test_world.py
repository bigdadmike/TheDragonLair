"""CLR-03: the frame plays from the bell to the debrief on every path; saves come back the same; the numbers are Gandor's."""
import os, random, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from clearance import rules, sheet
from clearance.world import World


def play(seed, style='thick', pick=None, max_steps=400):
    w = World(seed)
    r = random.Random(seed * 31 + 7)
    out = []
    for _ in range(max_steps):
        if w.screen in ('over',):
            break
        o = w.options()
        if not o:
            break
        if w.screen == 'name':
            cmd = 'name Test Volunteer'
        elif w.screen == 'style':
            cmd = 'style %s' % style
        else:
            cmd = (pick or (lambda w, o, r: r.choice(o)[1]))(w, o, r)
        out += w.act(cmd)
        if w.screen == 'over':
            break
    return w, out


class Numbers(unittest.TestCase):
    def test_foe_formula(self):                                       # Gandor s8 table
        for rk, hp, ac, hit in ((0, 4, 11, 3), (1, 11, 11, 3), (2, 18, 12, 4), (3, 25, 12, 4), (4, 32, 13, 5)):
            f = rules.foe(rk)
            self.assertEqual((f['hp'], f['ac'], f['hit']), (hp, ac, hit))
        self.assertEqual(rules.foe(2, 'story')['rank'], 1)
        self.assertEqual(rules.foe(2, 'master')['hit'], 5)
        self.assertEqual(rules.foe(2, 'master')['hp'], 20)

    def test_band(self):
        self.assertEqual([rules.band(n, 4) for n in (4, 3, 2, 1, 0)], ['Full', 'Half', 'Half', 'Fewer', 'Fewer'])

    def test_frowns_cost_a_star_at_ten(self):
        v = {'name': 'x', 'stars': 2, 'frowns': 9}
        rules.frown(v, 1)
        self.assertEqual((v['stars'], v['frowns']), (1, 3))

    def test_spare(self):
        d = rules.Dice(1)
        v = sheet.make('x', 'Courier'); v['hp'] = 0
        rules.spare(v, d)
        self.assertEqual((v['spares'], v['hp'], v['frowns'] >= 1, sheet.make('z', 'Courier')['smiles']), (4, v['max_hp'], True, 1))
        v2 = sheet.make('y', 'Courier'); v2['hp'] = 0
        rules.spare(v2, d, 'story')
        self.assertEqual((v2['spares'], v2['hp']), (5, 1))

    def test_book_has_the_lists(self):
        B = sheet.book()
        self.assertEqual(len(B['Classes']), 8)
        self.assertEqual(len(B['Quirks']), 12)
        self.assertEqual(len(B['Clubs']), 8)
        self.assertIn('Queueing', B['Skills'])


class Plays(unittest.TestCase):
    def test_every_seed_reaches_the_debrief(self):
        for style in rules.STYLES:
            for seed in range(1, 40):
                w, out = play(seed, style)
                self.assertEqual(w.screen, 'over', (style, seed, out[-5:]))
                self.assertGreaterEqual(w.mi, 0)
                self.assertTrue(any('THE DEBRIEF' in l for l in out))

    def test_all_three_missions_play_and_carry(self):              # CLR-04
        def pick(w, o, r):
            c = [c for _, c in o]
            for want in ('next', 'fight hit', 'pick truth', 'pick go', 'pick granny', 'pick door', 'pick close', 'pick gentle', 'pick give', 'pick stair', 'pick join', 'pick card', 'pick form', 'pick help', 'pick rule', 'pick ask', 'pick home', 'pick move', 'pick penny', 'pick crane', 'pick chair', 'pick vote', 'pick spare', 'pick hold', 'pick leg', 'pick read', 'pick leave'):
                m = [x for x in c if x.startswith(want)]
                if m:
                    return m[0]
            return r.choice([x for x in o if not x[1].startswith('review')] or o)[1]
        for style in rules.STYLES:
            for seed in range(1, 30):
                w, out = play(seed, style, pick=pick, max_steps=900)
                self.assertEqual((w.screen, w.mi), ('over', 5), (style, seed, out[-6:]))
                txt = '\n'.join(out)
                for t in ('MISSION 2: A CENSUS OF HAPPINESS', 'MISSION 3: THE LOST PROPERTY OFFICE', 'MISSION 4: THE SECOND SIGNATURE', 'MISSION 5: THE COMMITTEE FOR COMMITTEES', 'MISSION 6: WELLNESS WOULD LIKE A WORD', 'The Vats send a card', 'green book', 'Wellness officer', 'the press', 'ten stars'):
                    self.assertIn(t, txt)
                me = w.team[0]
                self.assertGreaterEqual(me['smiles'], 1)

    def test_a_review_at_the_debrief(self):                        # CLR-04 stretch + CLR-15 v0.4.1
        w = World(4)
        for c in ('ring', 'style thick', 'dice sunny', 'name Ada', 'class Courier', 'score auto', 'skill Athletics', 'skill Stealth', 'sign', 'envelope', 'begin'):
            w.act(c)
        w.team[0]['smiles'] = 6
        w.goto('end')
        w.act('order done')
        if w.report:
            w.act('answer nothing')
        opts = [c for _, c in w.options()]
        self.assertIn('review 5', opts)
        self.assertIn('review 7', opts)
        out = w.act('review 5')
        self.assertTrue(any('The Review (' in l for l in out))
        self.assertEqual(w.team[0]['smiles'], 2)
        self.assertFalse(any(c.startswith('review') for _, c in w.options()))

    def test_a_fight_can_cost_a_spare(self):
        used = 0
        for seed in range(1, 120):
            w, out = play(seed, 'master', pick=lambda w, o, r: next((c for _, c in o if c.startswith('fight hit')), r.choice(o)[1]))
            used += sum(5 - v['spares'] for v in w.team)
        self.assertGreater(used, 0)

    def test_save_and_load_play_on_the_same(self):
        w = World(5)
        for cmd in ('ring', 'style thick', 'dice sunny', 'name Ada', 'class Courier', 'score auto', 'skill Athletics', 'skill Stealth', 'sign', 'envelope', 'begin'):
            w.act(cmd)
        p = os.path.join(tempfile.mkdtemp(), 's.json')
        w.save(p)
        a, b = w, World.load(p)
        for _ in range(30):
            if a.screen == 'over' or not a.options():
                break
            c = a.options()[0][1]
            self.assertEqual(c, b.options()[0][1])
            self.assertEqual(a.act(c), b.act(c))


class Mission4(unittest.TestCase):                                  # CLR-04 more stretch
    def test_going_round_the_rope_is_a_fight_and_a_frown(self):
        for seed in range(1, 25):
            def pick(w, o, r):
                c = [c for _, c in o]
                for want in ('next', 'fight hit', 'pick round', 'pick truth', 'pick go', 'pick granny', 'pick door', 'pick close', 'pick gentle', 'pick give', 'pick stair', 'pick join', 'pick trade', 'pick help', 'pick rule', 'pick home', 'pick move', 'pick penny', 'pick crane', 'pick chair', 'pick vote', 'pick spare', 'pick hold', 'pick leg', 'pick read', 'pick leave'):
                    m = [x for x in c if x.startswith(want)]
                    if m:
                        return m[0]
                return r.choice([x for x in o if not x[1].startswith('review')] or o)[1]
            w, out = play(seed, 'thick', pick=pick, max_steps=1200)
            txt = '\n'.join(out)
            self.assertEqual((w.screen, w.mi), ('over', 5), (seed, out[-6:]))
            self.assertIn('Usher Perpetua Nolan', txt)
            self.assertIn('the first Mr Hobb', txt)
            self.assertIn('going round the rope', txt)

    def test_the_vote_can_refer_or_bring_the_stewards(self):
        seen = set()
        for seed in range(1, 120):
            def pick(w, o, r):
                c = [c for _, c in o]
                for want in ('next', 'fight hit', 'pick go', 'pick granny', 'pick door', 'pick close', 'pick gentle', 'pick give', 'pick stair', 'pick join', 'pick form', 'pick help', 'pick home', 'pick move', 'pick penny', 'pick crane', 'pick chair', 'pick vote', 'pick spare', 'pick hold', 'pick leg', 'pick read', 'pick leave'):
                    m = [x for x in c if x.startswith(want)]
                    if m:
                        return m[0]
                return r.choice([x for x in o if not x[1].startswith('review')] or o)[1]
            w, out = play(seed, 'thick', pick=pick, max_steps=1500)
            txt = '\n'.join(out)
            self.assertEqual((w.screen, w.mi), ('over', 5), (seed, out[-6:]))
            self.assertIn('That the Doors be opened', txt)
            seen.add('stewards' if 'the remainder of my time' in txt or 'referred to a sub-committee' in txt else 'referred')
        self.assertEqual(seen, {'stewards', 'referred'})

    def test_wellness_chase_reaches_the_file_room_or_the_word(self):
        seen = set()
        for seed in range(1, 120):
            def pick(w, o, r):
                c = [c for _, c in o]
                for want in ('next', 'fight hit', 'fight talk', 'pick go', 'pick granny', 'pick door', 'pick close', 'pick gentle', 'pick give', 'pick stair', 'pick join', 'pick form', 'pick help', 'pick home', 'pick move', 'pick penny', 'pick crane', 'pick chair', 'pick vote', 'pick spare', 'pick hold', 'pick leg', 'pick read', 'pick leave'):
                    m = [x for x in c if x.startswith(want)]
                    if m:
                        return m[0]
                return r.choice([x for x in o if not x[1].startswith('review')] or o)[1]
            w, out = play(seed, 'thick', pick=pick, max_steps=2000)
            txt = '\n'.join(out)
            self.assertEqual((w.screen, w.mi), ('over', 5), (seed, out[-6:]))
            seen.add('word' if 'Sergeant Agnes Coyle (rank 3' in txt else 'file')
            if 'leaving with nothing bad on file' in txt:
                self.assertNotIn('Wellness catches up', txt.split('MISSION 6')[1].split('SUNNY: "Wellness tells me')[0].replace('Wellness catches up again', '') if 'no further concerns. It will not' not in txt else '')
        self.assertEqual(seen, {'word', 'file'})


if __name__ == '__main__':
    unittest.main()
