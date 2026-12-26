"""0.4.10 (Gandor 12-23 01:36): a failed Review counts towards the next; what a Club asks, and being found out, as cards."""
import unittest

from clearance import rules, sheet, world
from test_048_the_forms_on_the_desk import debrief


class Dice(rules.Dice):
    """A d20 that shows what it is told, and then what it is told next."""
    def __init__(self, *faces):
        rules.Dice.__init__(self, 1)
        self.faces = list(faces)

    def d(self, n, *a, **k):
        return min(n, self.faces.pop(0) if len(self.faces) > 1 else self.faces[0])


def at(club, mi=0, style='thick'):
    w = debrief()
    w.style, w.mi = style, mi
    w.mission = world.data(w.missions[mi])
    me = w.team[0]
    for v in w.team:
        v['class'] = 'Courier'                                 # nobody adds a die afterwards
    me.update(club=club, smiles=0, frowns=0, feat_used=[], quirk='Lucky', quirk_uses=1)
    w.flags, w.done, w.favour = set(), set(), None
    w.screen, w.scene = 'scene', w._asks()['Scenes']['M%d' % (mi + 1)]
    return w, me


class Reviews(unittest.TestCase):
    def test_a_failed_one_counts_towards_the_next(self):
        v = {'name': 'Una', 'smiles': 15, 'stars': 1}
        for face, stars, kept in ((9, 1, 1), (8, 1, 2), (8, 2, 0)):
            out = rules.review(v, Dice(face))
            self.assertEqual((v['stars'], v['reviews']), (stars, kept), out)
        self.assertIn('+ 2 for the last 2 times', out[0])

    def test_the_card_says_so(self):
        w = debrief()
        w.flags.add('order-said')
        w.report = None
        me = w.team[0]
        me.update(smiles=6, stars=1, reviews=1)
        cards = [c for c in w.card_options() if c['cmd'].startswith('review')]
        self.assertIn('5 Smiles · 60%', [c['badge'] for c in cards])
        self.assertIn('6 Smiles · 65%', [c['badge'] for c in cards])
        self.assertEqual([c['label'] for c in cards], [t for t, c in w.options() if c.startswith('review')])


class Clubs(unittest.TestCase):
    def test_every_club_asks_in_every_mission(self):
        for c in sheet.book()['Clubs']:
            for mi in range(6):
                w, me = at(c['Name'], mi)
                ch = w._club_asks()
                self.assertTrue(ch and ch['Text'] and ch['Pass'], (c['Name'], mi))
                self.assertIn('pick asks', [x for _, x in w.options()])
                card = next(x for x in w.card_options() if x['cmd'] == 'pick asks')
                self.assertEqual(card['kind'], 'Club')
                self.assertEqual('no gift in the next mission' in card['detail'], mi < 5)
                self.assertEqual(w.asks_says(), 'There is a card for it here.')
                self.assertFalse(set(ch['Do']['check']['skills']) - set(sheet.book()['Skills']) - set(sheet.ALIAS), c)

    def test_no_second_opinion_on_what_a_club_asks(self):
        w, me = at('the Kennel')                                   # Gandor 12-23 04:05
        me['quirk'], me['quirk_uses'] = 'Second Opinion', 0
        if 'opinion' in [x for _, x in w.options()]:
            w.act('opinion')
        self.assertFalse(w._can_ask('pick asks'))
        w.dice = Dice(20)
        self.assertIn(w._asks()['Done'], w.act('pick asks'))
        self.assertIsNone(w.hold)

    def test_done_and_the_gift_works_twice(self):
        w, me = at('the Kennel')
        w.dice = Dice(20)
        out = w.act('pick asks')
        self.assertIn(w._asks()['Done'], out)
        self.assertEqual((w._gifts_left(me), w.gift_says(), w.asks_says(), me['club_did'], me['smiles']), (2, 'Ready, twice this mission.', 'Done this mission.', 1, 1))
        self.assertNotIn('pick asks', [x for _, x in w.options()])
        for left in (1, 0):
            self.assertIn('club', [x for _, x in w.options()])
            w.act('club')
            w.favour = None
            self.assertEqual(w._gifts_left(me), left)
        self.assertNotIn('club', [x for _, x in w.options()])

    def test_missed_by_a_little_and_nothing_is_lost(self):
        w, me = at('the Kennel')
        dc, b = w._club_asks()['Do']['check']['dc'], w._bonus(me, sheet.best_skill(me, w._club_asks()['Do']['check']['skills']))
        w.dice = Dice(dc - b - 4)
        out = w.act('pick asks')
        self.assertIn(w._asks()['Clubs']['the Kennel']['Fail'], out)
        self.assertEqual((me['frowns'], me.get('club_hush'), w._gifts_left(me), w.asks_says()), (0, None, 1, 'Not this mission.'))

    def test_found_out(self):
        for style, n in (('thick', 1), ('master', 2)):
            w, me = at('the Kennel', 1, style)
            dc, b = w._club_asks()['Do']['check']['dc'], w._bonus(me, sheet.best_skill(me, w._club_asks()['Do']['check']['skills']))
            w.dice = Dice(max(1, dc - b - 5))
            out = w.act('pick asks')
            self.assertIn(w._by_mission(w._asks()['Clubs']['the Kennel'], 'Found'), out)              # 0.4.16: another line in each mission
            self.assertNotIn(w._asks()['Clubs']['the Kennel']['Fail'], out)
            self.assertEqual((me['frowns'], me['club_hush'], w._gifts_left(me)), (n, 2, 1))
            w.mi = 2
            self.assertEqual((w._gifts_left(me), w.gift_says()), (0, 'Lying low. No gift this mission.'))
            self.assertNotIn('club', [x for _, x in w.options()])
            w.mi = 3
            self.assertEqual(w._gifts_left(me), 1)

    def test_done_while_the_club_lies_low(self):
        w, me = at('the Kennel')
        me['club_hush'] = w.mi
        w.dice = Dice(20)
        out = w.act('pick asks')
        self.assertIn(w._asks()['DoneLow'], out)
        self.assertNotIn(w._asks()['Done'], out)
        self.assertEqual((me['smiles'], w._gifts_left(me)), (1, 0))

    def test_found_out_again_while_it_lies_low(self):
        w, me = at('the Kennel')
        me['club_hush'] = w.mi
        w.dice = Dice(1)
        w.act('pick asks')
        self.assertEqual((me['club_hush'], w._gifts_left(me), w.gift_says()), (w.mi + 1, 0, 'Lying low. No gift this mission.'))      # 0.4.11
        self.assertIn('club-low', w.to_json()['flags'] if hasattr(w, 'to_json') else w.flags)

    def test_failed_reviews_add_up_to_five_and_no_further(self):
        me = {'name': 'Pim', 'smiles': 99, 'stars': 1}
        for n in (1, 2, 3, 4, 5, 5):
            rules.review(me, Dice(1))
            self.assertEqual(me['reviews'], min(n, 5) if n < 5 else 5)

    def test_a_face_nobody_remembers(self):
        w, me = at('the Kennel')
        me.update(quirk='Forgettable Face', quirk_uses=0)
        w.dice = Dice(1)
        out = w.act('pick asks')
        self.assertIn(w._asks()['Forgot'], out)
        self.assertEqual((me['frowns'], me.get('club_hush')), (0, None))
