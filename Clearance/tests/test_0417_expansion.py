"""v0.4.17 (P1_GEM-132): +96 Base Card Expansion (+80 Class + 16 Shared Commendation Deck) & Paper Sight prose."""
import collections
import json
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
for p in (ROOT, os.path.join(ROOT, 'view'), os.path.join(ROOT, 'tests')):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    import pygame
    from view import play
except ImportError:
    pygame = None

from clearance import VERSION, saves, sheet, world
from clearance.world import World


def _to_debrief(seed=11, cls='Safety Steward', mi=0, stars=1):
    w = World(seed)
    sks = sheet.klass(cls)['Skills'][:2]
    for cmd in ('ring', 'style thick', 'dice sunny', 'name Ada Crisp', 'class ' + cls, 'score auto',
                'skill ' + sks[0], 'skill ' + sks[1], 'sign', 'envelope', 'begin'):
        w.act(cmd)
    while w.mi < mi:
        w.goto('end')
        w.act('order not')
        w.act('next')
    if w.screen != 'debrief':
        w.goto('end')
    w.act('order not')
    if w.report:
        w.act('answer nothing')
    if stars > w.team[0]['stars']:
        w.team[0]['stars'] = stars
        w._sync_unlocked_cards(w.team[0])
    return w


class TestExpansionData(unittest.TestCase):
    def test_version_bumped(self):
        self.assertGreaterEqual(tuple(map(int, VERSION.split('.'))), (0, 4, 17))

    def test_schema_ascii_counts(self):
        with open(os.path.join(ROOT, 'clearance', 'data', 'ability_cards_v2.json'), encoding='utf-8') as f:
            raw = f.read()
        self.assertTrue(all(ord(ch) < 128 for ch in raw), 'ability_cards_v2.json must be pure ASCII')
        d = json.loads(raw)
        cc, cm = d['class_cards'], d['commendation_cards']
        self.assertEqual(len(cc), 80)
        self.assertEqual(len(cm), 16)
        ids = [c['id'] for c in cc + cm]
        self.assertEqual(len(ids), len(set(ids)))
        by_cls = collections.Counter(c['class'] for c in cc)
        self.assertEqual(set(by_cls), {c['Name'] for c in sheet.book()['Classes']})
        self.assertTrue(all(n == 10 for n in by_cls.values()))
        for cls in by_cls:
            lvs = collections.Counter(c['level'] for c in cc if c['class'] == cls)
            self.assertEqual(dict(lvs), {1: 4, 2: 2, 3: 2, 4: 1, 5: 1})
        self.assertEqual(set(c['star'] for c in cm), set(range(2, 10)))
        for c in cc + cm:
            for k in ('name', 'top_text', 'bottom_text', 'sunny_note'):
                self.assertTrue(c[k])
                self.assertNotIn('!', c[k])


class TestUnlocksAndCommendationSwaps(unittest.TestCase):
    def test_sign_and_level_up_auto_unlocks_and_star_unlocks(self):
        w = _to_debrief(seed=5, cls='Courier', mi=0)
        me = w.team[0]
        self.assertEqual(len(me['unlocked_cards']), 4)
        self.assertEqual(me['commendations'], [])
        # Advance to mission 4 (index 3) -> LEVEL_AT[3] = 2 -> unlocks 2 Lv2 cards
        out_m4 = []
        while w.mi < 3:
            out_m4 = w.act('next')
            if w.mi < 3:
                w.goto('end')
                w.act('order not')
        self.assertEqual(me['level'], 2)
        self.assertEqual(len(me['unlocked_cards']), 6)
        self.assertTrue(any('New Courier cards unlocked:' in ln for ln in out_m4))
        # Advance to mission 6 (index 5) -> LEVEL_AT[5] = 3 -> unlocks 2 Lv3 cards
        w.goto('end')
        w.act('order not')
        w.act('next')
        w.goto('end')
        w.act('order not')
        out_m6 = w.act('next')
        self.assertEqual(me['level'], 3)
        self.assertEqual(len(me['unlocked_cards']), 8)
        self.assertTrue(any('New Courier cards unlocked:' in ln for ln in out_m6))
        # Star 3 and Star 4 unlock Lv4/3* and Lv5/4*
        me['stars'] = 3
        new3 = w._sync_unlocked_cards(me)
        self.assertEqual([c['id'] for c in new3], ['clr_cou_19'])
        me['stars'] = 4
        new4 = w._sync_unlocked_cards(me)
        self.assertEqual([c['id'] for c in new4], ['clr_cou_20'])
        self.assertEqual(len(me['unlocked_cards']), 10)

    def test_m4_act_commendation_triggers_swap_card_and_parity(self):
        w = _to_debrief(seed=3, cls='Technician', mi=3, stars=1)
        # Mission 4 (mi=3) Act Commendation automatically raises 1->2 stars
        self.assertGreaterEqual(w.team[0]['stars'], 2)
        self.assertIn(2, w.pending_commendation_stars())
        st_before, log_len = w.dice.state(), len(w.dice.log)
        opts = w.options()
        cards = w.card_options()
        self.assertEqual(w.dice.state(), st_before)
        self.assertEqual(len(w.dice.log), log_len)
        self.assertEqual([(c['label'], c['cmd']) for c in cards if c['playable']], opts)
        self.assertTrue(any(c['cmd'] == 'commend' for c in cards if c['playable']))
        self.assertTrue(any(c['cmd'] == 'cards' for c in cards if c['playable']))

        # Open Commendation Deck folder
        w.act('commend')
        self.assertEqual(w.deck_view, 'commend')
        st_before, log_len = w.dice.state(), len(w.dice.log)
        c_opts = w.options()
        c_cards = w.card_options()
        self.assertEqual(w.dice.state(), st_before)
        self.assertEqual(len(w.dice.log), log_len)
        self.assertEqual([(c['label'], c['cmd']) for c in c_cards if c['playable']], c_opts)
        # At 2 Stars: 4 2-Star cards + 'commend skip' = 5 playable; 12 dimmed (3-9 Stars)
        self.assertEqual(len(c_opts), 5)
        self.assertEqual(sum(1 for c in c_cards if not c['playable']), 12)
        # Swap in clr_com_04 (Vats Loyalty Punch, LOST)
        w.act('commend pick clr_com_04')                                  # 0.4.20: it asks which of yours goes
        self.assertEqual(w.deck_view, 'give:clr_com_04')
        out = w.act(w.options()[0][1])
        self.assertIsNone(w.deck_view)
        self.assertEqual(w.team[0]['commendations'], ['clr_com_04'])
        self.assertEqual(w.team[0]['comm_swapped_stars'], [2])
        self.assertEqual(len(w.team[0]['swapped_cards']), 1)
        self.assertTrue(any('Vats Loyalty Punch' in ln for ln in out))
        self.assertEqual(w.pending_commendation_stars(), [])
        # Guard prevents replaying commend pick after slot spent
        self.assertEqual(w.act('commend pick clr_com_01'), ['That form is not on the desk.'])

        # Gain 3rd star -> new swap slot opens, 2-Star already owned is dimmed
        w.team[0]['stars'] = 3
        self.assertEqual(w.pending_commendation_stars(), [3])
        w.act('commend')
        c_cards3 = w.card_options()
        owned_dim = next(c for c in c_cards3 if c.get('id') == 'clr_com_04')
        self.assertFalse(owned_dim['playable'])
        self.assertIn('Already swapped', owned_dim['reason'])
        # Close cleanly
        w.act('commend skip')
        self.assertIsNone(w.deck_view)

    def test_cards_browser_and_save_roundtrip_plus_legacy_save(self):
        w = _to_debrief(seed=9, cls='Archivist', mi=0, stars=2)
        w.act('cards')
        self.assertEqual(w.deck_view, 'cards')
        opts = w.options()
        cards = w.card_options()
        self.assertEqual([(c['label'], c['cmd']) for c in cards if c['playable']], opts)
        # 1 close + 4 Lv1 unlocked = 5 playable; 6 locked class + 16 commend = 22 dimmed
        self.assertEqual(len(opts), 5)
        self.assertEqual(sum(1 for c in cards if not c['playable']), 22)
        # Save & reload while deck_view='cards'
        w2, _ = saves.world_from(saves.state_of(w))
        self.assertEqual(w2.deck_view, 'cards')
        self.assertEqual(w2.options(), opts)
        out = w2.act('cards show clr_arc_11')
        self.assertIsNone(w2.deck_view)
        self.assertTrue(any('Stamp: Pending' in ln for ln in out))

        # Legacy save without deck_view / unlocked_cards / commendations
        j = w.to_json()
        j.pop('deck_view', None)
        for v in j['team']:
            for k in ('unlocked_cards', 'commendations', 'swapped_cards', 'comm_swapped_stars'):
                v.pop(k, None)
        w_old = World.from_json(j)
        self.assertIsNone(w_old.deck_view)
        self.assertEqual(len(w_old.unlocked_deck()), 4)
        self.assertEqual(w_old.pending_commendation_stars(), [2])

    def test_paper_sight_off_paper_and_prose(self):
        feat = world.data('features')['Quirks']['Paper Sight']
        self.assertIn('label, mark or slip', feat)
        w = _to_debrief(seed=4, cls='Archivist', mi=1)
        w.team[0]['quirk'] = 'Paper Sight'
        w.team[0]['quirk_uses'] = 0
        w.goto('s2')
        out = w.act('pick camera')  # non-document Investigation check in M2
        joined = ' '.join(out)
        self.assertNotIn('layer of ink', joined)
        self.assertIn('Paper Sight:', joined)


@unittest.skipIf(pygame is None, 'no pygame')
class TestExpansionCardReader(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.s = pygame.display.set_mode((1920, 1080))

    def test_all_96_cards_fit_without_clipping_all_sizes(self):
        w = _to_debrief(seed=17, cls='Safety Steward', mi=0, stars=9)
        v = play.View(self.s, w)
        A = world.ability_cards()
        all_cards = [w._expansion_card_entry(c, 'cards show ' + c['id'], playable=True)
                     for c in A['class_cards'] + A['commendation_cards']]
        self.assertEqual(len(all_cards), 96)
        for sz in (0, 1, 2):
            v.size = sz
            cut = []
            orig = play.View.best_fit

            def fit(text, fonts, width, height, most, _cut=cut):
                f, rows = orig(v, text, fonts, width, height, most)
                if len(rows) < len(v.wrap(text, f, width)):
                    _cut.append((sz, text))
                return f, rows

            v.best_fit = fit
            v.cards = lambda _c=all_cards: _c
            for i in range(len(all_cards)):
                v.sel_idx = i
                v._draw_full_card_reader(all_cards)
                self.assertGreaterEqual(v._last_card_gap, 8, f'Tight gap {v._last_card_gap}px on {all_cards[i]["id"]} size={sz}')
            # Also check dimmed cards against the Why dimmed box border
            dim_cards = [dict(c, playable=False, reason='Unlocks at 6 Stars (have 2)') for c in all_cards]
            v.cards = lambda _c=dim_cards: _c
            for i in range(len(dim_cards)):
                v.sel_idx = i
                v._draw_full_card_reader(dim_cards)
                self.assertGreaterEqual(v._last_card_gap, 8, f'Tight dimmed gap {v._last_card_gap}px on {dim_cards[i]["id"]} size={sz}')
            del v.best_fit
            del v.cards
            self.assertEqual(cut, [], f'Clipped text at size={sz}: {cut[:5]}')

    def test_saf12_and_tec11_render_cleanly_at_1280x720(self):
        out_s = pygame.Surface((1280, 720))
        for cls, cid in (('Safety Steward', 'clr_saf_12'), ('Technician', 'clr_tec_11')):
            w = _to_debrief(seed=12, cls=cls, mi=0, stars=2)
            w.act('cards')
            v = play.View(self.s, w)
            cards = v.cards()
            idx = next(i for i, c in enumerate(cards) if c.get('id') == cid)
            v.select_card(idx, cards)
            v.draw()
            pygame.transform.smoothscale(self.s, (1280, 720), out_s)
            self.assertTrue(cards[idx]['top_text'])
            self.assertTrue(cards[idx]['bottom_text'])


if __name__ == '__main__':
    unittest.main()
