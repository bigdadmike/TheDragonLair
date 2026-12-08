"""The Game Master in the box: generated encounters, sites and jobs are whole (every link goes somewhere) and playable."""
import unittest

from ashfall import chargen, fight, game, gm, rng


def targets(c):
    t = [c.get('Goto')]
    if c.get('Check'):
        t += [c['Check']['Pass'], c['Check']['Fail']]
    if c.get('Fight'):
        t += [c['Fight'].get(k) for k in ('Win', 'Lose', 'Flee')]
    if c.get('Travel'):
        t.append(c['Travel']['To'])
    return [x for x in t if x]


def whole(tc, st):
    sc = gm.scenes(st)
    for sid, s in sc.items():
        tc.assertTrue(s['Choices'], sid)
        for c in s['Choices']:
            for t in targets(c):
                if t in ('road', 'back'):
                    continue
                if ':' in t:
                    mod, x = t.split(':', 1)
                    if mod == 'gm':
                        tc.assertIn(x, sc, (sid, t))
                    else:
                        tc.assertIn(x, game.modules()[mod]['Scenes'], (sid, t))
                else:
                    tc.assertIn(t, sc, (sid, t))


class TestGM(unittest.TestCase):
    def setUp(self):
        rng.init(77)
        self.ch = chargen.quick('changed', 'warden', 'pit', 'Ash', 'p1')
        self.st, _ = game.new_game(self.ch, seed=77, tutor=False, start='hollow:square')
        chargen.add_item(self.ch, 'Water', 30)

    def test_every_kind_is_whole(self):
        for lv in (1, 5, 10):
            self.ch['Level'] = lv
            for t in (0, 3, 5):
                gm.set_tier(self.st, t)
                for kind in ('creature', 'travellers', 'hazard', 'site', 'find', 'strange', 'settlement'):
                    for night in (False, True):
                        e = gm.encounter(self.st, 'ruins', 'cross', 'road:day', night=night, kind=kind)
                        self.assertIn(e, gm.scenes(self.st))
                        whole(self, self.st)
                gm.site(self.st, 'x-', 'hollow:square', 'mall', 'ruins', kind='bunker')
                gm.board(self.st, 'hollow', None, 'hollow:square')
                for _ in range(12):
                    self.st['Day'] += 1
                    gm.town_event(self.st, 'hollow', None, 'hollow:square')
                    whole(self, self.st)
                self.st['Day'] += 1
                whole(self, self.st)

    def test_board_and_explore_play(self):
        opts = dict((c, l) for l, c in game.options(self.st))
        self.assertIn('gm around', opts)
        game.command(self.st, 'gm around')
        labels = [l for l, c in game.options(self.st)]
        self.assertTrue(any('odd-jobs board' in l for l in labels))
        self.assertTrue(any('ruined building' in l for l in labels))
        game.command(self.st, next(c for l, c in game.options(self.st) if 'odd-jobs board' in l))
        self.assertTrue(gm.store(self.st)['Jobs'])
        game.goto(self.st, 'hollow:square')
        for k in range(400):
            m = game.mode(self.st)
            if m == 'fight':
                game.command(self.st, fight.bot_command(self.st))
                continue
            if m == 'puzzle':
                game.command(self.st, 'giveup')
                continue
            if m == 'shop':
                game.command(self.st, 'leave')
                continue
            if m in ('asi', 'mutate'):
                game.command(self.st, game.options(self.st)[0][1])
                continue
            opts = game.options(self.st)
            cmds = [c for l, c in opts]
            pick = ['gm explore', 'gm board', 'gm talk'][(k // 30) % 3] if k % 30 == 0 and 'gm around' in cmds else cmds[rng.randint(0, len(cmds) - 1)]
            game.command(self.st, pick)

    def test_travel_meets_things(self):
        self.st['Travel'] = {'To': 'cross:cross-hub', 'Left': 30, 'Terrain': 'ruins', 'Seen': []}
        met = 0
        for _ in range(30):
            lines = game.travel_day(self.st)
            if self.st['Module'] == 'gm':
                met += 1
            self.st['Module'], self.st['Scene'] = 'road', 'day'
            if not self.st.get('Travel'):
                break
        self.assertGreater(met, 2)


if __name__ == '__main__':
    unittest.main()


class TestSiteFresh(unittest.TestCase):
    def test_new_site_starts_unsearched(self):
        rng.init(5)
        ch = chargen.quick('changed', 'rover', 'pit', 'Ash', 'p1')
        st, _ = game.new_game(ch, seed=5, tutor=False, start='hollow:square')
        gm.site(st, 'x-', 'hollow:square', None, 'ruins', kind='grocery')
        st['Flags'] += ['gm-x--r1', 'seen:gm:x-r1']
        gm.site(st, 'x-', 'hollow:square', None, 'ruins', kind='grocery')
        self.assertNotIn('gm-x--r1', st['Flags'])
        self.assertNotIn('seen:gm:x-r1', st['Flags'])

    def test_tiered_search_pays_by_roll(self):
        rng.init(6)
        ch = chargen.quick('changed', 'rover', 'pit', 'Ash', 'p1')
        st, _ = game.new_game(ch, seed=6, tutor=False, start='hollow:square')
        before = sum(ch['Inventory'].values())
        got = 0
        for _ in range(20):
            lines = gm.search(st, {'Skill': 'Scavenge', 'Mod': 5, 'Tiers': gm.SEARCH['bunker'], 'Room': 'store'})
            self.assertTrue(any('Search result' in l for l in lines))
        self.assertGreater(sum(ch['Inventory'].values()), before)


class TestForage(unittest.TestCase):
    def test_forage_never_kills_and_sometimes_feeds(self):
        rng.init(8)
        ch = chargen.quick('beast', 'rover', 'pit', 'Ash', 'p1')
        st, _ = game.new_game(ch, seed=8, tutor=False, start='hollow:square')
        fed = 0
        for t in gm.FORAGE:
            for how in ('hunt', 'gather'):
                for _ in range(6):
                    j = ch['Inventory'].get('Jerky', 0)
                    lines = gm.forage(st, t, how)
                    self.assertGreaterEqual(ch['Hp']['cur'], 1)
                    fed += ch['Inventory'].get('Jerky', 0) > j
                    ch['Hp']['cur'] = ch['Hp']['max']
        self.assertGreater(fed, 10)

    def test_camp_offers_forage_once_a_day(self):
        rng.init(9)
        ch = chargen.quick('beast', 'rover', 'pit', 'Ash', 'p1')
        st, _ = game.new_game(ch, seed=9, tutor=False, start='road:day')
        st['Travel'] = {'To': 'hollow:square', 'Left': 2, 'Terrain': 'river', 'Seen': []}
        cmds = [c for l, c in game.options(st)]
        self.assertIn('gm forage hunt', cmds)
        game.command(st, 'gm forage hunt')
        self.assertNotIn('gm forage gather', [c for l, c in game.options(st)])


class TestNoTrapLoops(unittest.TestCase):
    def test_detector_finds_a_trap(self):
        from tools import traps
        mods = {'t': {'Scenes': {'a': {'Choices': [{'Goto': 'b'}]}, 'b': {'Choices': [{'Goto': 'c'}, {'Goto': 'b'}]}, 'c': {'Choices': [{'Goto': 'b'}]}}}}
        self.assertEqual(traps.traps(mods), [['t:b', 't:c']])

    def test_no_trap_loops_in_the_game(self):
        from tools import traps
        self.assertEqual(traps.traps(game.modules()), [])
