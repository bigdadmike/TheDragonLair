"""GEM-32 + GEM-50 regression suite:
- Shared World.card_options() 1-for-1 playable parity with World.options() and 0-RNG invariance
- Dimmed unplayable cards + human-readable reasons across intake, scenes, combat, and debrief
- Tally GEM-50 v0.4.2 fixes (M5 s2 failed check SayIf gate, M5 s3 mid-sentence {foe} case, self-targeted Pep Talk / Spare Parts)
- Headless 1920x1080 pygame View >=18px typography floor, non-overlapping framed panels, click-to-select vs Play Card [Enter]"""
import os, random, subprocess, sys, tempfile, unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pygame
from clearance import rules, sheet, VERSION
from clearance.world import World, data as load_mission
from view import play as view_play


def _boot(seed=11, name='Dora Quill', cls='Hygienist'):
    w = World(seed)
    sks = sheet.klass(cls)['Skills'][:2]
    for cmd in ('ring', 'style thick', 'dice sunny', 'name ' + name, 'class ' + cls, 'score auto',
                'skill ' + sks[0], 'skill ' + sks[1], 'sign', 'envelope', 'begin'):
        w.act(cmd)
    return w


class TestGEM32SharedCards(unittest.TestCase):
    def test_playable_card_options_match_options_across_full_campaign_with_zero_rng(self):
        for seed in (1, 7, 11):
            w = World(seed)
            r = random.Random(seed * 17 + 3)
            steps = 0
            while w.screen != 'over' and steps < 700:
                st_before = w.dice.state()
                log_len = len(w.dice.log)
                opts = w.options()
                cards = w.card_options()
                self.assertEqual(w.dice.state(), st_before)
                self.assertEqual(len(w.dice.log), log_len)

                playable = [(c['label'], c['cmd']) for c in cards if c['playable']]
                self.assertEqual(playable, opts)
                for c in cards:
                    self.assertTrue(c['form_code'])
                    self.assertTrue(c['title'])
                    self.assertTrue(c['badge'])
                    self.assertTrue(c['detail'])
                    if not c['playable']:
                        self.assertTrue(c['reason'], f"Missing reason on dimmed card: {c}")

                if not opts:
                    break
                if w.screen == 'name':
                    cmd = 'name Test Volunteer'
                else:
                    cmd = next((c for _, c in opts if c in ('next', 'order done') or c.startswith('fight hit')), r.choice(opts)[1])
                w.act(cmd)
                steps += 1
            self.assertEqual(w.screen, 'over')

    def test_dimmed_reasons_across_intake_scene_fight_and_debrief(self):
        # 1. Intake Box 4 skills: first picked skill shows dimmed with reason
        w = World(11)
        for cmd in ('ring', 'style thick', 'dice sunny', 'name Dora', 'class Hygienist', 'score auto', 'skill Athletics'):
            w.act(cmd)
        dim_sk = [c for c in w.card_options() if not c['playable']]
        self.assertEqual(len(dim_sk), 1)
        self.assertIn('Box 4', dim_sk[0]['reason'])

        # 2. Scene Once completed & gated If choice
        for cmd in ('skill Perception', 'sign', 'envelope', 'begin'):
            w.act(cmd)
        w.act('pick read')
        dim_s1 = [c for c in w.card_options() if not c['playable']]
        self.assertTrue(any('Already done' in c['reason'] for c in dim_s1))

        w.act('pick go')
        w.act('pick stair')  # M1 s3 queue/hatch
        dim_s3 = [c for c in w.card_options() if not c['playable']]
        self.assertTrue(any(c['cmd'] == 'pick gentle' and 'Stamp Form 1-A' in c['reason'] for c in dim_s3))

        # 3. Combat: downed foe + spent Pep Talk + spent Quirk
        wf = _boot(5, 'Clem', 'Morale Officer')
        wf.team[0]['scores']['Cha'] = 12  # 1 Pep Talk cap
        wf.team[0]['quirk'] = 'Soothing Voice'
        wf.team[0]['quirk_uses'] = 1
        wf.goto('s4')
        wf.fight['foes'][0]['hp'] = 0
        wf.fight['foes'][0]['down'] = True
        wf.act('fight peptalk')
        wf.fight['acted'].clear()
        dim_f = [c for c in wf.card_options() if not c['playable']]
        reasons = ' | '.join(c['reason'] for c in dim_f)
        self.assertIn('Target already down', reasons)
        self.assertIn('Pep Talks spent', reasons)
        self.assertIn('Quirk already spent', reasons)

        # 4. Debrief: < 5 Smiles review reason
        wd = _boot(4, 'Ada', 'Courier')
        wd.goto('end')
        wd.team[0]['smiles'] = 2
        wd.act('order not')
        if wd.report:
            wd.act('answer nothing')
        dim_d = [c for c in wd.card_options() if not c['playable']]
        self.assertTrue(any(c['cmd'] == 'review 5' and 'Needs 5 Smiles (you have 2)' in c['reason'] for c in dim_d))

    def test_tally_gem50_v042_fixes(self):
        # 1. M5 s2 failed 'pick move' must NOT emit SayIf ('needs a seconder now')
        w = _boot(5041, 'Edwina Pottle', 'Lift Attendant')
        w.mi = 4
        w.mission = load_mission('mission05')
        w.goto('s2')
        w.flags.add('orders')
        w.dice.forced = [1, 1]
        out_fail = '\n'.join(w.act('pick move'))
        self.assertNotIn('needs a seconder now', out_fail)
        w.dice.forced = [20]
        out_pass = '\n'.join(w.act('pick move'))
        self.assertIn('needs a seconder now', out_pass)

        # 2. M5 s3 mid-sentence {foe} keeps lowercase 'the first steward...'
        w2 = _boot(11, 'Dora', 'Hygienist')
        w2.mi = 4
        w2.mission = load_mission('mission05')
        w2.goto('s3')
        w2.fight['foes'][0]['hp'] = 1
        w2.fight['foes'][0]['ac'] = 5
        w2.dice.forced = [19]
        out_down = '\n'.join(w2.act('fight hit 0'))
        self.assertIn('says the first steward from the floor', out_down)
        self.assertNotIn('says The first steward', out_down)

        # 3. Self-targeted Pep Talk & Spare Parts say 'themselves'
        w3 = _boot(8, 'Clem', 'Morale Officer')
        w3.goto('s4')
        w3.team[0]['hp'] = 1
        out_pep = '\n'.join(w3.act('fight peptalk'))
        self.assertIn('Clem gives themselves a Pep Talk', out_pep)

    def test_play_text_cards_flag_runs_cleanly(self):
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as tf:
            tf.write('\n'.join(['1', '2', '2', 'Dora', '4', '1', '1', '1', '1', '1', '1', '1', '4']))
            p_path = tf.name
        try:
            proc = subprocess.run(
                [sys.executable, os.path.join(ROOT, 'play_text.py'), '11', '--cards', '--picks', p_path],
                capture_output=True, text=True, timeout=15, check=True
            )
            self.assertIn('[DIMMED', proc.stdout)
            self.assertIn('Already done here', proc.stdout)
        finally:
            if os.path.exists(p_path):
                os.remove(p_path)


class TestGEM32PygameView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((view_play.W, view_play.H))

    def test_1080p_geometry_and_18px_typography_floor(self):
        self.assertEqual((view_play.W, view_play.H), (1920, 1080))
        v = view_play.View(self.screen, _boot(11))
        for f in v.fonts_all():
            self.assertGreaterEqual(f.get_height(), 18, f"Font height below 18px: {f.get_height()}")

        panels = [view_play.HEADER_RECT, view_play.LOG_RECT, view_play.READER_RECT, view_play.TRAY_RECT, view_play.SIDE_RECT]
        bounds = pygame.Rect(0, 0, 1920, 1080)
        for i, r1 in enumerate(panels):
            self.assertTrue(bounds.contains(r1), f"Panel outside 1080p bounds: {r1}")
            for r2 in panels[i + 1:]:
                self.assertFalse(r1.colliderect(r2), f"Panels overlap: {r1} vs {r2}")

    def test_click_mini_card_selects_and_play_button_executes(self):
        w = _boot(11)
        v = view_play.View(self.screen, w)
        v.draw()
        self.assertEqual(v.sel_idx, 0)
        self.assertGreaterEqual(len(v.mini_rects), 4)

        # Clicking mini card #2 only highlights/selects it; does NOT fire act()
        done_before = set(w.done)
        r2, idx2 = v.mini_rects[1]
        v.click(r2.center)
        self.assertEqual(v.sel_idx, idx2)
        self.assertEqual(w.done, done_before)

        # Clicking PLAY CARD [Enter] executes selected card #2 ('pick supplement')
        v.draw()
        v.click(v.play_btn_rect.center)
        self.assertIn(('s1', 'supplement'), w.done)

        # Selecting the now-dimmed completed card and clicking PLAY CARD does NOT re-fire it
        v.draw()
        cards = w.card_options()
        dim_idx = next(i for i, c in enumerate(cards) if not c['playable'])
        while not any(idx == dim_idx for _, idx in v.mini_rects):    # 0.4.13: one card more in the tray ("I'll Go"), so it may lie on the next page
            v.tray_page += 1
            v.draw()
        dim_rect = next(r for r, idx in v.mini_rects if idx == dim_idx)
        v.click(dim_rect.center)
        self.assertEqual(v.sel_idx, dim_idx)
        v.draw()
        log_before = len(w.log)
        v.click(v.play_btn_rect.center)
        self.assertEqual(len(w.log), log_before)
        self.assertIn('Cannot play:', v.note)


if __name__ == '__main__':
    unittest.main()
