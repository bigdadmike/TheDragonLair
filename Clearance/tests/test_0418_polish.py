"""v0.4.18 (P1_GEM-767): pure UI, copy, and test polish over v0.4.17."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'view'), os.path.join(ROOT, 'tests')]

import pygame                                               # noqa: E402
from clearance import VERSION, world                        # noqa: E402
from clearance.world import World                           # noqa: E402
import play                                                 # noqa: E402
from test_0417_expansion import _to_debrief                 # noqa: E402


class Test0418Polish(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.s = pygame.display.set_mode((play.W, play.H))

    def test_version_is_0418(self):
        self.assertGreaterEqual(tuple(int(x) for x in VERSION.split('.')), (0, 4, 18))

    def test_debrief_start_words_match_level_38(self):
        w_new = World(1)
        v_new = play.View(self.s, w_new)
        self.assertIn('LEVEL 39 DESK', v_new.said[0])

        w_deb = _to_debrief(seed=3, cls='Safety Steward', mi=3, stars=2)
        v_deb = play.View(self.s, w_deb)
        self.assertIn('MISSION 4 DEBRIEF', v_deb.said[0])
        self.assertIn('LEVEL 38', v_deb.said[0])
        self.assertNotIn('LEVEL 39', '\n'.join(v_deb.said))
        self.assertIn('LEVEL 38', v_deb._zone_badge_text())

    def test_unlocked_pool_label_and_swap_parity(self):
        w = _to_debrief(seed=3, cls='Safety Steward', mi=3, stars=2)
        opts = w.options()
        cards = w.card_options()
        self.assertEqual([(c['label'], c['cmd']) for c in cards if c['playable']], opts)
        dk = next(c for c in cards if c['cmd'] == 'cards')
        self.assertEqual(dk['title'], 'Your Card Folder (6/10)')
        self.assertIn('6/10 class cards unlocked, 0 Commendations', dk['label'])

        w.act('commend')
        w.act('commend pick clr_com_04')
        w.act(w.options()[0][1])
        opts2 = w.options()
        cards2 = w.card_options()
        self.assertEqual([(c['label'], c['cmd']) for c in cards2 if c['playable']], opts2)
        dk2 = next(c for c in cards2 if c['cmd'] == 'cards')
        self.assertEqual(dk2['title'], 'Your Card Folder (6/10)')
        self.assertIn('6/10 class cards unlocked, 1 Commendation', dk2['label'])
        self.assertIn('6 unlocked, 1 swapped out for 1 Commendation', dk2['detail'])
        self.assertEqual(len(w.unlocked_deck()), 6)
        self.assertEqual(len(w.team[0]['swapped_cards']), 1)
        out = w.act('cards')
        self.assertIn('6/10 expansion class cards unlocked, 1 Commendation swapped in).', out[0])

        # Verify card reader renders updated Your Card Folder detail cleanly at all sizes
        w.act('cards close')
        v = play.View(self.s, w)
        for sz in (0, 1, 2):
            v.size = sz
            idx = next(i for i, c in enumerate(cards2) if c['cmd'] == 'cards')
            v.select_card(idx, cards2)
            v._draw_full_card_reader(cards2)
            self.assertGreaterEqual(v._last_card_gap, 8)

    def test_dimmed_commendation_pill_fits_without_truncation(self):
        w = _to_debrief(seed=3, cls='Safety Steward', mi=3, stars=2)
        v = play.View(self.s, w)
        c_rect_w = play.READER_RECT.w - 32
        band_w = c_rect_w - 8
        lost_w = v.font_xs_b.size('(L) LOST')[0] + 16
        for key_ch, kind_txt, code in (
            ('D', 'LOCKED - COMM.', '6-STAR'),
            ('W', 'LOCKED - COMM.', '9-STAR'),
            ('D', 'OWNED', '2-STAR'),
        ):
            kp_w = v.font_sm_b.size('[%s]' % key_ch)[0] + 20
            kw = v.font_xs_b.size(kind_txt)[0] + 20
            avail = band_w - 10 - kw - (lost_w + 6) - 10 - kp_w - 18
            code_w = v.font_sm_b.size(code)[0]
            self.assertLessEqual(code_w, avail, f'{code} truncated with {kind_txt}')
            self.assertEqual(v.ellipsize(code, v.font_sm_b, avail), code)

        # Render actual clr_com_12 dimmed and clr_com_04 owned cards cleanly
        w.act('commend')
        w.act('commend pick clr_com_04')
        w.act(w.options()[0][1])
        w.team[0]['stars'] = 3
        w.act('commend')
        cards = w.card_options()
        com12 = next(i for i, c in enumerate(cards) if c.get('id') == 'clr_com_12')
        com04 = next(i for i, c in enumerate(cards) if c.get('id') == 'clr_com_04')
        self.assertFalse(cards[com12]['playable'])
        self.assertFalse(cards[com04]['playable'])
        self.assertTrue(cards[com04]['reason'].startswith('Already swapped'))
        v.select_card(com12, cards)
        v.draw()
        v.select_card(com04, cards)
        v.draw()

    def test_folder_browser_enter_labels_and_behavior(self):
        w = _to_debrief(seed=12, cls='Safety Steward', mi=3, stars=2)
        w.act('cards')
        v = play.View(self.s, w)
        cards = v.cards()
        close_idx = next(i for i, c in enumerate(cards) if c['cmd'] == 'cards close')
        saf12_idx = next(i for i, c in enumerate(cards) if c.get('id') == 'clr_saf_12')

        # Render both cards and check labels fit cleanly
        for sz in (0, 1, 2):
            v.size = sz
            for idx in (close_idx, saf12_idx):
                v.select_card(idx, cards)
                v.draw()
        for lbl in ('LOG CARD & CLOSE  [Enter]', 'CLOSE FOLDER  [Enter]', 'SWAP IN CARD  [Enter]'):
            self.assertLessEqual(v.font_hdr.size(lbl)[0], play.READER_RECT.w - 60 - 20)

        # Pressing Enter on clr_saf_12 logs its text and closes the folder (does NOT play it as combat action)
        v.select_card(saf12_idx, cards)
        v.activate_selected()
        self.assertIsNone(w.deck_view)
        self.assertTrue(any('Yellow Cone' in ln for ln in v.said))
        self.assertTrue(any('Place a hazard cone' in ln for ln in v.said))


if __name__ == '__main__':
    unittest.main()
