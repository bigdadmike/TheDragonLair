"""NL-112 (NetRunner 12-14): chapter 11, The Last Honest Debt, built to Gandor's K21."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from ninthlamp import fight as F, party, script, world

STORY = os.path.join(os.path.dirname(__file__), '..', 'data', 'story')


def W(flags=(), items=('hand-lamp',), style='thick', seed=5):
    class B: pass
    b = B(); old = world.World(chapter='ch08', seed=seed, heroes=party.ready_party(9))
    b.journal, b.items, b.flags = old.journal, list(items), ['reckoning=54', 'key-holder=%s' % old.party[0]['Name']] + list(flags)
    return world.World(chapter='ch11', seed=seed, heroes=old.party, style=style, carry=b)


def pick(w, text):
    i = next(i for i, r in enumerate(w.replies()) if text in r)
    out = w.pick(i)
    while w.scene and w.scene.get('Stage') == 'after':
        out += w.go_on()
        break
    return out


class Chapter11(unittest.TestCase):
    def test_files_parse_with_no_check_marks(self):
        t = open(os.path.join(STORY, 'ch11-the-ninth-lamp.md'), encoding='utf-8').read()
        self.assertNotIn('[CHECK', t); self.assertNotIn('COUNT-SET', t)
        self.assertEqual(F.parse_rows(t, 'the-eighth')[2], '..#L#..')

    def test_level_ten_at_the_passage(self):
        w = W(); self.assertEqual(w.scene['Id'], 'ch11:s01')
        out = pick(w, 'Eight days'); self.assertTrue(any('LEVEL 10' in l for l in out)); self.assertEqual({h['Level'] for h in w.party}, {10})

    def test_level_eleven_at_dawn_and_the_chapter_ends(self):
        w = W(); w.scene = {'Id': 'ch11:s11', 'Stage': 'pick', 'Said': []}
        out = w.pick(0); self.assertTrue(any('LEVEL 11' in l for l in out)); self.assertIn('paid-above', w.flags); self.assertEqual({h['Level'] for h in w.party}, {11})

    def test_nl110_the_square_takes_three_lines_at_most(self):
        self.assertEqual(F.SquareFight.DARK_CAP, 3); self.assertEqual(F.DoorFight.DARK_CAP, 3)   # K20 addendum 3 (NL-116): the door too, one constant
        class T:
            points = 30
            def lines_owed(self): return 10
        class J:
            n = None
            def dark_takes(self, k): J.n = k; return k
        f = F.SquareFight.__new__(F.SquareFight); f.lamp_lit, f.flicker, f.steady, f.tally = False, False, True, T()
        f.standing = lambda side: []; f.b = type('B', (), {'tokens': {}})()
        F.Fight.result(f, J()); self.assertEqual(J.n, 3)

    def test_the_walk_through_is_one_check_with_the_hand_lamp(self):
        for flags, dc in (((), 'DC 13'), (('stopped-at-aldersford',), 'DC 15')):
            w = W(flags); w.scene = {'Id': 'ch11:s07', 'Stage': 'pick', 'Said': []}
            rs = [r for r in w.replies() if 'Walk through' in r]
            self.assertEqual(len(rs), 1); self.assertIn(dc, rs[0]); self.assertIn('with advantage', rs[0])
            out = w.pick(w.replies().index(rs[0])); self.assertTrue(any('With advantage' in l for l in out))
        w = W(items=()); w.scene = {'Id': 'ch11:s07', 'Stage': 'pick', 'Said': []}
        self.assertNotIn('with advantage', next(r for r in w.replies() if 'Walk through' in r))
        out = w.pick(next(i for i, r in enumerate(w.replies()) if 'Walk through' in r)); self.assertFalse(any('With advantage' in l for l in out))

    def test_the_shadows_price(self):
        w = W(); w.scene = {'Id': 'ch11:s09', 'Stage': 'pick', 'Said': []}
        out = w.pick(next(i for i, r in enumerate(w.replies()) if 'takes the Shadow' in r))
        self.assertIn('shadow-taken', w.flags); self.assertTrue(any(f.startswith('forgotten=') for f in w.flags)); self.assertIn('the-crowns-shadow', w.items)
        self.assertTrue(any('will remember' in l for l in out))

    def _fight(self, flags=(), style='thick'):
        w = W(flags, style=style); w.scene = {'Id': 'ch11:s10', 'Stage': 'pick', 'Said': []}
        w.pick(0); return w

    def test_the_eighth_six_at_dusk_eight_after_aldersford_three_a_round_on_master(self):
        w = self._fight(); f = w.fight
        self.assertIsInstance(f, F.EighthFight); self.assertEqual(len(f.standing('foe')), 6); self.assertEqual(f.late, 2); self.assertTrue(f.lamp_lit)
        self.assertEqual(len(self._fight(('stopped-at-aldersford',)).fight.standing('foe')), 8)
        self.assertEqual(self._fight(style='master').fight.late, 3)
        self.assertEqual((F.RING_DEAD['Hp'], F.RING_DEAD['Ac'], F.RING_DEAD['Atk'], F.RING_DEAD['Dmg']), (20, 14, 7, (1, 10, 4)))

    def test_midnight_always_closes_and_it_cannot_be_torn(self):
        w = self._fight(); f = w.fight
        f.round = 4; f.wrapped = False; f._round_end()
        self.assertTrue(f.wrapped); self.assertFalse(f.lamp_lit); self.assertTrue(any('MIDNIGHT' in l for l in f.log))
        self.assertFalse(hasattr(f, 'TEAR_DC') and any('tearing' in l for l in f.log))

    def test_let_me_lights_at_once_and_the_hero_owes_a_memory(self):
        w = self._fight(); f = w.fight
        f.wrapped, f.lamp_lit, f.wrapped_at = True, False, f.round
        while not f.hero_turn(): f.end_turn()
        t = f.tok(f.current()); t['X'], t['Y'] = f.lamp[0], f.lamp[1] + 1
        self.assertTrue(f.can_light()); w.fight_do('light')
        self.assertTrue(f.lamp_lit); self.assertEqual(f.hero_paid, [t['Name']]); self.assertEqual(f.paid, 0)

    def test_oswin_pays_if_nobody_does(self):
        w = self._fight(); f = w.fight
        f.wrapped, f.lamp_lit, f.wrapped_at = True, False, 6
        f.round = 7; f._round_end()
        self.assertTrue(f.lamp_lit); self.assertEqual(f.paid, 1); self.assertTrue(any('OSWIN PAYS' in l for l in f.log))

    def test_dawn_and_the_bot_plays_it_to_the_end_of_the_chapter(self):
        w = self._fight(); f = w.fight; g = 0
        while w.fight and not f.over and g < 4000:
            g += 1
            (w.auto('lamp') if f.hero_turn() else w.fight_do('end') if False else f.end_turn())
            if f.over and w.fight: w._fight_over()
        self.assertEqual(f.over, 'dawn-lit'); self.assertIsNone(w.fight)
        self.assertEqual(len(f.hero_paid) + f.paid, f.wraps); self.assertGreaterEqual(f.wraps, 1)      # midnight, for certain
        if f.hero_paid: self.assertTrue(any(x.startswith('let-me=') for x in w.flags))


if __name__ == '__main__':
    unittest.main()
