"""P1 GEM-83 (Anvil 12-18): Clock's locked GM_Ruling_GEM-41_NinthLamp_CLOCK.md fixes in The Ninth Lamp v0.15.2.

Verifies:
1. VERSION is 0.15.2 or later (the rulings stay in).
2. ch02:s05 Reply 2 ("Keep the hand-lamp lit all night and sit close.") rolls Check: Luck, DC 11:
   - thick & master: exact 50/50 parity (d20 1..10 fails -> DARK-TAKE 1 + CAMP; d20 11..20 succeeds -> 0 dark take + CAMP).
   - story: +2 story bonus (d20 + 2 >= 11 -> d20 1..8 fails, 9..20 succeeds, 60% safe).
   - No untracked per-night oil item/flag is added or removed, and Reply 1 remains guaranteed DARK-TAKE 1 + CAMP.
3. ch02:s09 FIGHT drowned-weir uses dedicated WeirFight:
   - Decoupled from Chapter 1 Lamp House flags (fourth_waiting is False even without watch-kept / watch-relieved / cellar-fought;
     round 3+ never spawns a 4th foe).
   - Bank-escape primary win condition: when every standing hero reaches the bank end (on or beside P) at end of round,
     fight ends with over == 'fled', prints 'THE BANK.', and advances cleanly to ch02:s10.
   - Secondary stand-and-fight win condition: defeating all 3 drowned dead ends the fight with over == 'won', prints 'THE BANK.',
     and advances cleanly to ch02:s10 without soft-locking.
4. data/story/path.json Chapter 13 ("ch13") Level label is 12, matching engine progression.
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import VERSION, fight as fight_mod, rules, world  # noqa: E402


class TestGem83Rulings(unittest.TestCase):
    def tearDown(self):
        rules.OWN_D20 = []
        rules.STYLE = 'thick'

    def test_version_bumped_to_0152(self):
        self.assertGreaterEqual(tuple(int(n) for n in VERSION.split('.')), (0, 15, 2))

    def test_path_json_chapter_13_level_is_12(self):
        p = os.path.join(HERE, 'data', 'story', 'path.json')
        with open(p, 'r', encoding='utf-8') as f:
            d = json.load(f)
        ch13 = next(c for c in d['Chapters'] if c['Id'] == 'ch13')
        self.assertEqual(ch13['Number'], 13)
        self.assertEqual(ch13['Level'], 12)

    def test_ch02_s05_reply2_luck_dc11_and_no_untracked_oil(self):
        # Verify exact 20-face analytical roll behavior across thick (50%), master (50%), and story (60%)
        for style, want_passes in (('thick', 10), ('master', 10), ('story', 12)):
            passes = 0
            fails = 0
            for face in range(1, 21):
                w = world.World(chapter='ch02', seed=4, style=style)
                w.items.append('hand-lamp')
                for h in w.party:
                    h['Hp'] = 1
                before_memories = sum(1 for l in w.journal.lines if not l['Gone'] and l['Kind'] == 'memory')
                before_items = list(w.items)
                w.scene_start('ch02:s05')
                # Reply 1 (index 1) is "Keep the hand-lamp lit all night and sit close."
                reps = w.replies()
                self.assertEqual(len(reps), 2)
                self.assertIn('Luck DC 11', reps[1])

                rules.OWN_D20 = [face]
                out = w.pick(1)
                after_memories = sum(1 for l in w.journal.lines if not l['Gone'] and l['Kind'] == 'memory')

                # CAMP always restores full HP; items stay untouched (no untracked oil inventory mutation)
                self.assertTrue(all(h['Hp'] == h['MaxHp'] for h in w.party))
                self.assertEqual(w.items, before_items)
                self.assertTrue(any(ln.startswith(n) for ln in out for n in world.World.NIGHTS), out)
                self.assertEqual(w.scene['Next'], 'ch02:s06')

                min_pass_face = 9 if style == 'story' else 11
                if face >= min_pass_face:
                    passes += 1
                    self.assertEqual(after_memories, before_memories, (style, face, out))
                    self.assertTrue(any('SUCCESS' in ln for ln in out), out)
                else:
                    fails += 1
                    self.assertEqual(after_memories, before_memories - 1, (style, face, out))
                    self.assertTrue(any('FAILED' in ln for ln in out), out)
            self.assertEqual(passes, want_passes, style)
            self.assertEqual(fails, 20 - want_passes, style)

        # Also confirm Reply 0 ("Sleep, and keep a watch.") still guarantees DARK-TAKE 1 + CAMP
        w0 = world.World(chapter='ch02', seed=4, style='thick')
        before0 = sum(1 for l in w0.journal.lines if not l['Gone'] and l['Kind'] == 'memory')
        w0.scene_start('ch02:s05')
        w0.pick(0)
        after0 = sum(1 for l in w0.journal.lines if not l['Gone'] and l['Kind'] == 'memory')
        self.assertEqual(after0, before0 - 1)

        # Interludes keep teller's plain +0 Luck roll even on story setting
        wi = world.World(chapter='in01', seed=3, style='story')
        who, parts = wi.best('Luck')
        self.assertEqual(who['Name'], 'Gwilym')
        self.assertEqual(parts, [(0, 'Luck')])

    def test_drowned_weir_fourth_false_and_no_ch1_flag_leak(self):
        # Even with zero Chapter 1 Lamp House flags set, drowned-weir must never arm or spawn a 4th foe on round 3+
        w = world.World(chapter='ch02', seed=5)
        w.items.append('hand-lamp')
        self.assertFalse(any(fl in w.flags for fl in ('watch-kept', 'watch-relieved', 'cellar-fought')))
        w.scene_start('ch02:s09')
        w.pick(1)  # "Keep the light, and fight your way to the bank."
        f = w.fight
        self.assertIsInstance(f, fight_mod.WeirFight)
        self.assertFalse(f.fourth_waiting)
        self.assertEqual(len(f.standing('foe')), 3)

        # Advance through round 3 without attacking; confirm still exactly 3 foes (zero 4th spawn)
        for _ in range(40):
            if f.over or f.round > 3:
                break
            if f.hero_turn():
                w.fight_do('end')
        self.assertGreaterEqual(f.round, 3)
        foe_tokens = [k for k, t in f.b.tokens.items() if t['Side'] == 'foe']
        self.assertEqual(len(foe_tokens), 3)

    def test_drowned_weir_bank_escape_fled_and_kill_all_won(self):
        # 1. Bank-escape route: w.auto('bank') walks all standing heroes to the P-end bank squares -> over == 'fled'
        for seed in (3, 5, 9):
            w = world.World(chapter='ch02', seed=seed)
            w.items.append('hand-lamp')
            w.scene_start('ch02:s09')
            w.pick(1)
            f = w.fight
            self.assertIsInstance(f, fight_mod.WeirFight)
            # Heroes start out on the stilt-house weir walk, NOT already on the bank
            self.assertFalse(all(f.at_bank(k) for k in f.standing('party')))

            out = []
            for _ in range(80):
                if not w.fight:
                    break
                last_over = w.fight.over
                out += w.auto('bank')
            self.assertIsNone(w.fight)
            self.assertEqual(f.over, 'fled', (seed, out))
            self.assertTrue(any('THE BANK.' in ln for ln in out), out)
            self.assertEqual(w.scene['Stage'], 'after')
            self.assertEqual(w.scene['Next'], 'ch02:s10')
            w.go_on()
            self.assertEqual(w.scene['Id'], 'ch02:s10')

        # 2. Secondary stand-and-fight route: w.auto('fight') defeats all 3 drowned dead -> over == 'won'
        w2 = world.World(chapter='ch02', seed=5)
        w2.items.append('hand-lamp')
        w2.scene_start('ch02:s09')
        w2.pick(2)  # '"Constance, call them off."' -> also triggers drowned-weir
        f2 = w2.fight
        self.assertIsInstance(f2, fight_mod.WeirFight)
        out2 = []
        for _ in range(120):
            if not w2.fight:
                break
            out2 += w2.auto('fight')
        self.assertIsNone(w2.fight)
        self.assertEqual(f2.over, 'won', out2)
        self.assertTrue(any('THE BANK.' in ln for ln in out2), out2)
        w2.go_on()
        self.assertEqual(w2.scene['Id'], 'ch02:s10')


if __name__ == '__main__':
    unittest.main()
