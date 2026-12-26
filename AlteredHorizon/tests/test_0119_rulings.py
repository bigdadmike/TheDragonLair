"""0.1.19 (P1_GEM-729 line 7; Gandor 2026-12-23 12:19 & 13:06):
- Field Medicine and Bargaining rank at 3 and 8 passes (start page says: "Comes up on fewer jobs, and is learned faster.")
- Clean Papers (feat #13): first crossing after each bill leaves no copy.
- Call In a Marker (feat #14): once a bill (or every second bill per count), turn a miss on a job into a pass that is LOUD.
- Old saves (0.1.17 and 0.1.18) open cleanly."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import bot  # noqa: E402
from altered import career, city as city_mod, echoes, game, rng, saves, skills  # noqa: E402

NOTE_TEXT = 'Comes up on fewer jobs, and is learned faster.'


def life(seed=11, style='thick', known=('doors', 'small-talk'), **kw):
    st = game.new(bot.person(seed, style, known=known))
    st.update(kw)
    return st


def take_first_job(st):
    st['Screen'] = 'board'
    cmd = next(c for _, c in game.options(st) if c.startswith('take:') and not c.startswith('take:run:'))
    game.command(st, cmd)
    return st['Job']


def pay_a_bill(st):
    st.update(Night=7 * (st['Paid'] + 1), Watch=2, Creds=max(st['Creds'], 2000))
    out = []
    game.new_night(st, out)
    return out


class RareSkills3And8(unittest.TestCase):
    def test_field_medicine_and_bargaining_rank_at_3_and_8(self):
        for way, name in (('mend', 'Field Medicine'), ('deal', 'Bargaining')):
            st = life()
            said = [skills.used(st, way) for _ in range(15)]
            self.assertEqual([i + 1 for i, ln in enumerate(said) if ln], [3, 8], name)
            self.assertIn('%s is now rank 1' % name, said[2])
            self.assertIn('%s is now rank 2' % name, said[7])
        st = life()
        said = [skills.used(st, 'slip') for _ in range(20)]
        self.assertEqual([i + 1 for i, ln in enumerate(said) if ln], [6, 16])

    def test_fast_learner_with_3_and_8(self):
        st = life(Feats=['fast-learner'], Skills={})
        said = [skills.used(st, 'mend') for _ in range(10)]
        self.assertEqual([i + 1 for i, ln in enumerate(said) if ln], [1, 6])
        self.assertEqual(skills.page(st), ['Skills: Field Medicine 2.', 'Feats: A Fast Learner.'])
        st['Skills'] = {'bargaining': 2}
        self.assertEqual(skills.page(st)[0], 'Skills: Bargaining 1 (2 of 6).')

    def test_start_page_says_note_plainly(self):
        c = career.new(7)
        for v in ('go', 'thick', 'game', 'Mara', 'clinic', 'keep', 'medic'):
            career.answer(c, v)
        _, opts = career.prompt(c)
        by_id = {v: t for t, v in opts}
        self.assertIn(NOTE_TEXT, by_id['field-medicine'])
        self.assertIn(NOTE_TEXT, by_id['bargaining'])
        self.assertNotIn(NOTE_TEXT, by_id['doors'])

    def test_draw_skills_shows_note_and_ranks(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'view'))
        import pygame
        import play
        pygame.init()
        v = play.View(pygame.Surface((play.W, play.H)))
        for val in ('go', 'thick', 'game', 'Mara', 'clinic', 'keep', 'medic'):
            career.answer(v.c, val)
        seen = []
        orig = v.text
        def spy(s, *a, **kw):
            seen.append(s)
            return orig(s, *a, **kw)
        v.text = spy
        v.draw_skills(120, [cmd for _, cmd in career.prompt(v.c)[1]])
        self.assertTrue(any(NOTE_TEXT in s for s in seen), seen)
        self.assertTrue(any('3 and 8' in s for s in seen), seen)


class CleanPapers(unittest.TestCase):
    def _at_gate(self, **kw):
        st = life(Paid=1, Creds=1000, **kw)
        st['At'] = city_mod.gate_id(st['City'])
        st['Screen'] = 'district'
        return st

    def test_first_crossing_after_each_bill_leaves_no_copy(self):
        st = self._at_gate(Feats=['clean-papers'])
        opts = game.options(st)
        gate_label = next(t for t, c in opts if c == 'gate')
        self.assertIn('Clean Papers: this crossing leaves no copy', gate_label)
        self.assertNotIn('keeps a copy', gate_label)
        out = game.command(st, 'gate')
        self.assertEqual(st['Copies'], 0)
        self.assertEqual(st['Crossings'], 1)
        self.assertTrue(any('no copy is kept' in ln for ln in out))
        self.assertIn('Clean Papers (used)', skills.page(st)[-1])
        # Second crossing in the same bill DOES leave a copy
        st['Creds'] = 1000
        gate_label2 = next(t for t, c in game.options(st) if c == 'gate')
        self.assertIn('The Gate keeps a copy of you', gate_label2)
        game.command(st, 'gate')
        self.assertEqual(st['Copies'], 1)
        self.assertEqual(st['Crossings'], 2)
        # Paying the next bill refreshes Clean Papers
        pay_a_bill(st)
        self.assertIn('Clean Papers (ready)', skills.page(st)[-1])
        st['At'] = city_mod.gate_id(st['City'])
        st['Creds'] = 1000
        game.command(st, 'gate')
        self.assertEqual(st['Copies'], 1)
        self.assertEqual(st['Crossings'], 3)


class CallInAMarker(unittest.TestCase):
    def test_turns_miss_into_loud_pass_and_blocks_clean_bonuses(self):
        st = life(Paid=1, Feats=['call-marker', 'clean-work'])
        j = take_first_job(st)
        power = j['Power']
        st['Heat'][power] = 0
        st['Own'] = [1]  # guaranteed miss on beat 0
        way = game.ways(j, 0)[0][0]
        sk_id = skills.of(way)['Id']
        before_passes = st['Skills'].get(sk_id, 0)
        out = game.command(st, 'beat:%s:hurt' % way)
        self.assertIn('PendingMiss', j)
        self.assertEqual(j['Beat'], 0)
        self.assertEqual(j['Misses'], 0)
        self.assertEqual(st['Hurt'], 0)
        # Only marker:use and marker:no are allowed, and board is ignored
        self.assertEqual([c for _, c in game.options(st)], ['marker:use', 'marker:no'])
        game.command(st, 'board')
        self.assertIn('PendingMiss', st['Job'])
        # Save and reload preserves PendingMiss identically
        saved = saves.state_of(st, out)
        st2, _, _ = saves.life_from(saved)
        self.assertEqual([c for _, c in game.options(st2)], ['marker:use', 'marker:no'])
        # Use the marker
        out2 = game.command(st2, 'marker:use')
        self.assertTrue(any('passes, LOUD' in ln for ln in out2))
        self.assertEqual(st2['Job']['Misses'], 0)
        self.assertEqual(st2['Job']['Beat'], 1)
        self.assertEqual(st2['Job']['Marks'], ['loud'])
        self.assertTrue(st2['Job']['NotClean'])
        self.assertEqual(st2['Hurt'], 0)
        self.assertEqual(st2['Heat'][power], game.loud(j))
        self.assertEqual(st2['Skills'].get(sk_id, 0), before_passes)
        self.assertIn('Call In a Marker (used)', skills.page(st2)[-1])
        # Finish beats 1 and 2 cleanly: NOT a clean job (no +40 clean-work, no -1 heat cool)
        base_pay = st2['Job']['Pay']
        creds_before = st2['Creds']
        heat_before = st2['Heat'][power]
        for b in (1, 2):
            st2['Own'] = [20]
            w = game.ways(st2['Job'], b)[0][0]
            game.command(st2, 'beat:%s:loud' % w)
        self.assertEqual(st2['Creds'], creds_before + base_pay)
        self.assertEqual(st2['Heat'][power], heat_before)

    def test_decline_marker_applies_miss_and_keeps_charge(self):
        st = life(Paid=1, Feats=['call-marker'])
        j = take_first_job(st)
        st['Own'] = [1]
        way = game.ways(j, 0)[0][0]
        game.command(st, 'beat:%s:hurt' % way)
        st['Hurt'] = 2  # taking this hurt should hit HURT_MAX=3 and send to clinic
        out = game.command(st, 'marker:no')
        self.assertTrue(any('free clinic' in ln for ln in out), out)
        self.assertTrue(skills.marker_ready(st))

    def test_story_mercy_fires_before_marker(self):
        st = life(style='story', Paid=1, Feats=['call-marker'])
        j = take_first_job(st)
        st['Own'] = [1]
        way = game.ways(j, 0)[0][0]
        out = game.command(st, 'beat:%s:hurt' % way)
        self.assertNotIn('PendingMiss', j)
        self.assertTrue(any('looks the other way' in ln for ln in out))
        self.assertTrue(skills.marker_ready(st))

    def test_marker_cooldown_respects_marker_every(self):
        st = life(Paid=1, Feats=['call-marker'])
        st['MarkerBill'] = 1
        self.assertFalse(skills.marker_ready(st))
        every = skills.marker_every()
        pay_a_bill(st)  # Paid = 2
        self.assertEqual(skills.marker_ready(st), every == 1)
        if every == 2:
            pay_a_bill(st)  # Paid = 3
            self.assertTrue(skills.marker_ready(st))


class FeatsDataAndOldSaves(unittest.TestCase):
    def test_fourteen_feats_clean_ascii_no_bangs(self):
        feats = skills.data()['Feats']
        self.assertEqual(len(feats), 14)
        self.assertEqual(len({f['Id'] for f in feats}), 14)
        for f in feats:
            for k in ('Name', 'Does', 'Said'):
                s = f[k]
                self.assertNotIn('!', s)
                self.assertTrue(all(ord(ch) < 128 for ch in s), s)

    def test_018_save_opens_cleanly(self):
        old = life(Paid=2, Skills={'field-medicine': 6, 'doors': 6}, Feats=['landlord'])
        rng.init(11, 5)
        st, _ = saves.life_from(saves.state_of(old, ['old words']))[:2]
        self.assertEqual(skills.page(st)[0], 'Skills: Doors 1 (6 of 16), Field Medicine 1 (6 of 8).')
        self.assertEqual(st['Feats'], ['landlord'])
        self.assertFalse(skills.marker_ready(st))
        self.assertFalse(skills.clean_papers_ready(st))


if __name__ == '__main__':
    unittest.main()
