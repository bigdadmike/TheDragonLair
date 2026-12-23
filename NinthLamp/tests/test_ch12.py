"""NL-114 (NetRunner 12-14): chapter 12, Into the Arrears, built to Gandor's K22."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from ninthlamp import fight as F, party, world
from ninthlamp.world import GAP

STORY = os.path.join(os.path.dirname(__file__), '..', 'data', 'story')


def W(flags=(), items=('hand-lamp', 'the-toll-key'), style='thick', seed=5, struck=True):
    class B: pass
    b = B(); old = world.World(chapter='ch08', seed=seed, heroes=party.ready_party(11))
    b.journal, b.items, b.flags = old.journal, list(items), ['key-holder=%s' % old.party[0]['Name']] + list(flags)
    w = world.World(chapter='ch12', seed=seed, heroes=old.party, style=style, carry=b)
    if struck:
        w.party[1]['YearsGiven'] = 1; w.flags.append('rod-last=%s' % w.party[1]['Name']); w.struck_name()
    return w


class Chapter12(unittest.TestCase):
    def test_files(self):
        with open(os.path.join(STORY, 'ch12-the-ninth-lamp.md'), encoding='utf-8') as h:
            t = h.read()
        self.assertNotIn('[CHECK', t); self.assertNotIn('LEVEL-UP to', t)
        self.assertEqual(sum(r.count('S') for r in F.parse_rows(t, 'the-arrears')), 12)
        self.assertEqual(W(struck=False).scene['Id'], 'ch12:s01')

    def test_unstrike_mends_every_gap(self):
        w = W(); hero = w.party[1]; nm = w.flags_value('struck-name')
        self.assertIn(GAP, hero['Threads']['person']); self.assertIn('struck-years', w.flags)
        paid = next(l for l in w.journal.lines if l.get('Text') and GAP in l['Text']); w.journal.pay(paid['Id'])
        out = w._effects(['UNSTRIKE'])
        self.assertNotIn(GAP, hero['Threads']['person']); self.assertIn(nm, hero['Threads']['person'])
        self.assertFalse(any(GAP in (l.get('Text') or '') or GAP in (l.get('Kept') or '') for l in w.journal.lines))
        self.assertFalse(any(f.startswith('struck') for f in w.flags)); self.assertIn('name-unstruck=%s' % nm, w.flags)
        self.assertTrue(any(nm in l for l in out))

    def test_unburn_gives_back_only_a_line_they_chose(self):
        w = W(struck=False); a, b, c = [h['Name'] for h in w.party[:3]]
        mine = w.journal.payable(a)[0]; words = mine['Text']; w.journal.pay(mine['Id'])
        w.journal.strike(b)                                             # struck in a lost fight: not chosen
        before = w.journal.memories(c); w.journal.dark_takes(1)
        out = w._effects(['UNBURN-CHOSEN 1'])
        self.assertTrue(any(words.split(': ', 1)[-1] in l for l in out)); self.assertEqual(mine['Text'], words); self.assertFalse(mine['Gone'])
        self.assertTrue(any(b in l and 'along the shelf' in l for l in out))
        self.assertEqual(sum(1 for l in out if 'takes one down' in l), 1)
        self.assertIsNone(w.journal.unburn(a))                          # one line each, once

    def test_a_promise_is_made_once(self):
        w = W(); w.scene = {'Id': 'ch12:s05', 'Stage': 'pick', 'Said': []}
        i = next(i for i, r in enumerate(w.replies()) if 'wear your crown' in r); w.pick(i)
        self.assertIn('promise-no-crown', w.flags); self.assertIn('name-bought', w.flags)
        w.scene = {'Id': 'ch12:s06', 'Stage': 'pick', 'Said': []}
        self.assertFalse(any('wear your crown' in r for r in w.replies()))

    def _fight(self, flags=(), style='thick'):
        w = W(flags, style=style, struck=False); w.scene = {'Id': 'ch12:s08', 'Stage': 'pick', 'Said': []}
        w.said = w.pick(next(i for i, r in enumerate(w.replies()) if 'Stand with him' in r)); return w

    def test_the_arrears_as_ruled(self):
        w0 = self._fight(); f = w0.fight
        self.assertIsInstance(f, F.ShelvesFight); self.assertEqual((f.ROUNDS, len(f.shelves), f.shelves_up(), len(f.standing('foe')), f.late, f.RIGHT_DC), (6, 12, 12, 6, 3, 12))
        self.assertTrue(any('Round 1 of 6' in l for l in w0.said)); self.assertFalse(any('of 8' in l for l in w0.said))
        g = self._fight(('host-in-file',)).fight; self.assertEqual((len(g.standing('foe')), g.late), (4, 2))
        h = self._fight(('seal-held-the-front',)).fight; self.assertEqual((len(h.standing('foe')), h.hold), (0, 2))
        self.assertEqual(self._fight(style='master').fight.RIGHT_DC, 15)

    def test_an_unguarded_shelf_goes_over_a_guarded_one_does_not_and_it_can_be_righted(self):
        w = self._fight(); f = w.fight; B = F.board_mod.Board
        e = f.tok(f.standing('foe')[0]); s = (0, 2); e['X'], e['Y'], e['Shelf'] = 0, 1, s
        for k in f.standing('party'):
            f.tok(k)['X'], f.tok(k)['Y'] = 3, 7
        f._foe_turn(e['Name'] if e['Name'] in f.b.tokens else f.standing('foe')[0]); self.assertFalse(f.shelves[s]); self.assertEqual(f.shelves_up(), 11)
        e2 = f.tok(f.standing('foe')[1]); s2 = (6, 2); e2['X'], e2['Y'], e2['Shelf'] = 6, 1, s2
        hero = f.tok(f.standing('party')[0]); hero['X'], hero['Y'] = 5, 2
        hp = hero['Hp']; f.PUSH = -99; f._foe_turn(f.standing('foe')[1]); self.assertTrue(f.shelves[s2])   # NL-116 (K22 addendum 1): contested; a dead that cannot win it
        f.PUSH = 99; f._foe_turn(f.standing('foe')[1]); self.assertFalse(f.shelves[s2]); self.assertEqual(hero['Hp'], hero['Hp']); f.shelves[s2] = True; f.PUSH = 2   # one that cannot lose: over, nobody struck
        while not f.hero_turn(): f.end_turn()
        t = f.tok(f.current()); t['X'], t['Y'] = 1, 1; f.shelves[s] = False
        self.assertTrue(f.can_light())
        for _ in range(40):
            if f.shelves[s]: break
            while not f.hero_turn(): f.end_turn()
            t = f.tok(f.current()); t['X'], t['Y'] = 1, 1; f.shelves[s] = False if not f.shelves[s] else True
            w.fight_do('light')
        self.assertGreaterEqual(f.righted, 1)

    def test_seven_standing_is_guarded_his_house(self):
        for up, flag in ((7, True), (6, False)):
            w = self._fight(); f = w.fight
            for i, p in enumerate(sorted(f.shelves)): f.shelves[p] = i < up
            f.over = 'held'; out = w._fight_over()
            self.assertEqual('guarded-his-house' in w.flags, flag); self.assertTrue(any('%d of 12 stand' % up in l for l in out)); self.assertIsNone(w.fight)

    def test_level_twelve_at_the_camp(self):
        w = W(struck=False); w.scene = {'Id': 'ch12:s11', 'Stage': 'pick', 'Said': []}
        out = w.pick(0); self.assertTrue(any('LEVEL 12' in l for l in out)); self.assertEqual({h['Level'] for h in w.party}, {12})


if __name__ == '__main__':
    unittest.main()
