"""Unit tests for view/table2_fx.py (P1_GEM-736 Step 4)."""
import os
import sys
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pygame
from view import table2_fx as FX


class TestSoundAssetsAndBank(unittest.TestCase):
    def test_required_radfall3d_sounds_present(self):
        required = [
            "card.ogg",
            "hit.ogg",
            "shot.ogg",
            "bell.ogg",
            "win.ogg",
            "lose.ogg",
            "click.ogg",
            "page.ogg",
            "mus_title.ogg",
            "mus_fight.ogg",
            "mus_camp.ogg",
        ]
        for fname in required:
            path = os.path.join(FX.DEFAULT_SOUND_DIR, fname)
            self.assertTrue(os.path.isfile(path), f"Missing sound asset: {path}")
            self.assertGreater(os.path.getsize(path), 1024, f"Sound asset too small: {path}")

    def test_soundbank_preload_and_aliases(self):
        bank = FX.SoundBank(init_mixer=True)
        status = bank.preload(["card", "hit", "shot", "bell", "win", "lose", "click", "page"])
        for key, ok in status.items():
            self.assertTrue(ok, f"Failed to locate or load sound: {key}")
        self.assertEqual(bank.resolve_sfx("card_play"), "card")
        self.assertEqual(bank.resolve_sfx("attack"), "shot")
        self.assertEqual(bank.resolve_sfx("victory"), "win")
        self.assertEqual(bank.resolve_sfx("defeat"), "lose")

    def test_headless_no_audio_fallback_does_not_crash(self):
        bank = FX.SoundBank(init_mixer=False)
        self.assertFalse(bank.available)
        self.assertFalse(bank.play("card"))
        self.assertFalse(bank.play_music("fight"))
        bank.stop_music()
        self.assertEqual(bank.played_log[-1][0], "card")

    def test_procedural_wav_fallback_when_file_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bank = FX.SoundBank(sound_dir=tmpdir, init_mixer=True, allow_synth_fallback=True)
            wav_bytes = FX.synthesize_fallback_wav("bell")
            self.assertTrue(wav_bytes.startswith(b"RIFF"))
            self.assertIn(b"WAVE", wav_bytes[:16])
            # Even with empty directory, calling play never crashes.
            bank.play("bell")
            if bank.available:
                self.assertTrue(bank._synth_used.get("bell", False))

    def test_mute_and_pause_keys(self):
        fx = FX.TableFX(init_mixer=False)
        self.assertFalse(fx.muted)
        self.assertFalse(fx.paused)

        self.assertEqual(fx.handle_key(pygame.K_m), "mute")
        self.assertTrue(fx.muted)
        self.assertFalse(fx.play("hit"))
        self.assertEqual(len(fx.sound.played_log), 0)

        self.assertEqual(fx.handle_key(pygame.K_m), "mute")
        self.assertFalse(fx.muted)

        self.assertEqual(fx.handle_key(pygame.K_p), "pause")
        self.assertTrue(fx.paused)
        self.assertTrue(fx.motion.paused)

        self.assertEqual(fx.handle_key(pygame.K_p), "pause")
        self.assertFalse(fx.paused)
        self.assertFalse(fx.motion.paused)

        self.assertIsNone(fx.handle_key(pygame.K_x))


class TestMotionTweens(unittest.TestCase):
    def test_card_slide_interpolation_and_callback(self):
        fx = FX.TableFX(init_mixer=False)
        done_flag = []
        fx.slide_card(
            "c_001",
            (100.0, 900.0),
            (500.0, 500.0),
            duration=0.4,
            on_done=lambda: done_flag.append(True),
        )
        self.assertTrue(fx.is_busy())
        p0 = fx.get_card_pos("c_001", (0.0, 0.0))
        self.assertAlmostEqual(p0[0], 100.0, places=2)

        fx.update(0.2)
        p_mid = fx.get_card_pos("c_001", (0.0, 0.0))
        self.assertGreater(p_mid[0], 300.0)  # ease_out_cubic is past midpoint at t=0.5
        self.assertLess(p_mid[0], 500.0)
        self.assertEqual(done_flag, [])

        fx.update(0.25)
        self.assertEqual(done_flag, [True])
        self.assertEqual(fx.get_card_pos("c_001", (500.0, 500.0)), (500.0, 500.0))
        self.assertFalse(fx.is_busy())

    def test_reduced_motion_snaps_immediately(self):
        fx = FX.TableFX(init_mixer=False, reduced_motion=True)
        called = []
        fx.slide_card("c_002", (0.0, 0.0), (200.0, 300.0), duration=0.5, on_done=lambda: called.append(1))
        self.assertEqual(called, [1])
        self.assertFalse(fx.is_busy())

    def test_hit_shake_damps_to_zero(self):
        fx = FX.TableFX(init_mixer=False)
        fx.trigger_hit("chief_rival", intensity=16.0, duration=0.25, damage=4, pos=(960.0, 120.0))
        fx.update(0.03)
        ox, oy = fx.get_shake_offset("chief_rival")
        self.assertGreater(abs(ox) + abs(oy), 0.1)

        fx.update(0.30)
        self.assertEqual(fx.get_shake_offset("chief_rival"), (0.0, 0.0))

    def test_life_countdown_and_countup(self):
        fx = FX.TableFX(init_mixer=False)
        fx.set_life("you", 30, animate=False, play_sound=False)
        self.assertEqual(fx.get_display_life("you")[0], 30)

        delta = fx.set_life("you", 22, animate=True, play_sound=True)
        self.assertEqual(delta, -8)
        fx.update(0.10)
        val, flash, last_d = fx.get_display_life("you")
        self.assertLess(val, 30)
        self.assertGreater(val, 22)
        self.assertGreater(flash, 0.0)
        self.assertEqual(last_d, -8)

        # Pause freezes life animation
        fx.toggle_pause()
        frozen_val = fx.get_display_life("you")[0]
        fx.update(0.50)
        self.assertEqual(fx.get_display_life("you")[0], frozen_val)

        # Unpause completes countdown
        fx.toggle_pause()
        fx.update(1.0)
        self.assertEqual(fx.get_display_life("you")[0], 22)

        # Healing counts up
        delta_up = fx.set_life("you", 26, animate=True, play_sound=True)
        self.assertEqual(delta_up, 4)
        fx.update(1.0)
        self.assertEqual(fx.get_display_life("you")[0], 26)


if __name__ == "__main__":
    unittest.main()
