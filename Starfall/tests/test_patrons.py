"""SF-14 (Gandor 2026-12-08): Act II's four patrons and their chains (data/modules/patrons.json; Shakespeare's scribe files;
G8 s3 and story/RULINGS-SF13: who offers first)."""
import unittest

from starfall import game

BOAT = ['boat-found']


def at(name, flags, day=120):
    st = game.new_game(5)
    game.launch(st, 'Marigold')
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    st['Day'] = day
    st['Flags'] += flags
    return st


def move(st, name, day=None):
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    if day is not None:
        st['Day'] = day


def play(st, target, *picks):
    """Start a scene and pick by the reply's opening words, in order."""
    game.scene_start(st, target)
    for words in picks:
        live = [c for c in game.scene(st)['Choices'] if game.shows(st, c)]
        i = next(n for n, c in enumerate(live) if c['Text'].startswith(words))
        game._scene_act(st, 'pick:%d' % i)
    return st


class Openers(unittest.TestCase):
    def test_the_varn_open_at_a_varn_port_after_the_lifeboat(self):
        self.assertEqual(game._story_port(at('Ironholt', BOAT)), 'patrons:v1')
        self.assertIsNone(game._story_port(at('Ironholt', [])))

    def test_the_directorate_opens_at_vellum(self):
        self.assertEqual(game._story_port(at('Vellum', BOAT)), 'patrons:s1')

    def test_the_trust_waits_for_secret_out_even_when_told(self):
        st = at('Anchorhold', BOAT + ['told-trust'])
        self.assertNotEqual(game._story_port(st), 'patrons:t1')
        st['Flags'].append('secret-out')
        self.assertEqual(game._story_port(st), 'patrons:t1')

    def test_the_told_patron_offers_first(self):
        st = at('Ironholt', BOAT + ['told-sarai'])
        self.assertIsNone(game._story_port(st), 'the Varn wait while the Directorate has not offered')
        move(st, 'Vellum')
        self.assertEqual(game._story_port(st), 'patrons:s1')
        move(st, 'Ironholt')
        self.assertEqual(game._story_port(st), 'patrons:v1')

    def test_told_nobody_the_wake_is_sure_by_day_250(self):
        st = at('Kettle', BOAT + ['told-nobody'], day=250)
        self.assertEqual(game._story_port(st), 'patrons:w1')

    def test_each_opener_once(self):
        st = at('Vellum', BOAT)
        self.assertEqual(game._story_port(st), 'patrons:s1')
        self.assertNotEqual(game._story_port(st), 'patrons:s1')


class Chains(unittest.TestCase):
    def test_varn_to_the_end_take_the_half(self):
        st = at('Ironholt', BOAT)
        play(st, 'patrons:v1', '"What will you do', 'Sign')
        self.assertIn('chain-varn', st['Flags'])
        dest = next(s for s in st['Sector']['Systems'] if s['Name'] == 'Redoubt')
        self.assertEqual(game._patron_arrive(st, dest), 'patrons:v2')
        marks = st['Marks']
        play(st, 'patrons:v2', 'Report it', '"Then they are still', 'Take the half')
        self.assertTrue({'reported-to-varn', 'varn-have-the-cruiser'} <= set(st['Flags']))
        self.assertEqual(st['Marks'], marks + 400000)
        self.assertEqual(st['Rep'].get('VA'), 3)
        self.assertIsNone(game._patron_arrive(st, dest))

    def test_directorate_to_the_end_letters_delivered(self):
        st = at('Vellum', BOAT)
        play(st, 'patrons:s1', '"Why us?"')
        dest = next(s for s in st['Sector']['Systems'] if s['Name'] == 'Sorrow')
        self.assertEqual(game._patron_arrive(st, dest), 'patrons:s2')
        play(st, 'patrons:s2', 'Read the last line')
        self.assertEqual(game._story_port(st), 'patrons:s3')
        play(st, 'patrons:s3', '"Then we deliver')
        move(st, 'Kettle')
        self.assertEqual(game._story_port(st), 'patrons:s4-first')
        play(st, 'patrons:s4-first', 'On to the next')
        move(st, 'Tidewater')
        self.assertEqual(game._story_port(st), 'patrons:s4-last')
        play(st, 'patrons:s4-last', 'Sign the last')
        self.assertTrue({'letters-delivered', 'the-answers'} <= set(st['Flags']))
        self.assertEqual((st['Rep'].get('SA'), st['Rep'].get('CH')), (3, 2))

    def test_trust_to_the_end_two_served_and_signed(self):
        st = at('Anchorhold', BOAT + ['secret-out'], day=160)
        self.assertEqual(game._story_port(st), 'patrons:t1')
        play(st, 'patrons:t1', '"How do you')
        lowlane = next(s for s in st['Sector']['Systems'] if s.get('Faction') in ('LL', 'FH') and s.get('Pattern'))
        st['At'] = lowlane['Id']
        self.assertEqual(game._story_port(st), 'patrons:t2')
        play(st, 'patrons:t2', 'Serve it')
        self.assertNotEqual(game._story_port(st), 'patrons:t3', 'not the same day')
        st['Day'] += 7
        self.assertEqual(game._story_port(st), 'patrons:t3')
        play(st, 'patrons:t3', 'Leave, notice served')
        st['Day'] += 1
        move(st, 'Anchorhold')
        self.assertEqual(game._story_port(st), 'patrons:t4')
        game.scene_start(st, 'patrons:t4')
        self.assertTrue(any('"Two served,"' in l for l in game._lines(st, game.scene(st)['Text'])))
        play(st, 'patrons:t4', 'Sign')
        self.assertTrue({'served-1', 'served-2', 'trust-signed'} <= set(st['Flags']))

    def test_trust_talk_then_tear_goes_to_the_clerk_early(self):
        st = at('Anchorhold', BOAT + ['secret-out', 'chain-trust', 'pat-t1'], day=160)
        play(st, 'patrons:t2', 'Talk to them', 'Tear up')
        self.assertIn('trust-notice-torn', st['Flags'])
        st['Day'] += 1
        self.assertEqual(game._story_port(st), 'patrons:t4')
        game.scene_start(st, 'patrons:t4')
        self.assertTrue(any('"Not all served,"' in l for l in game._lines(st, game.scene(st)['Text'])))

    def test_wake_to_the_end_over_two_berths(self):
        st = at('Blacktide', BOAT + ['secret-out'], day=200)
        self.assertEqual(game._story_port(st), 'patrons:w1')
        play(st, 'patrons:w1', '"Why would', '"What is the price')
        self.assertEqual(game._story_port(st), 'patrons:w2')
        play(st, 'patrons:w2', 'Walk with him', '"What is coming')
        self.assertNotEqual(game._story_port(st), 'patrons:w4', 'the next berth, not this one')
        move(st, 'Scuttle', day=210)
        self.assertEqual(game._story_port(st), 'patrons:w4')
        play(st, 'patrons:w4', 'Give him the sacks', 'Tie the ribbon')
        self.assertTrue({'letters-to-wake', 'knows-the-date', 'wake-ribbon'} <= set(st['Flags']))
        self.assertEqual(st['Rep'].get('RW'), 3)

    def test_every_scene_reads_clean(self):
        for sid, sc in game.modules()['patrons']['Scenes'].items():
            for t in sc['Text']:
                t = t['Text'] if isinstance(t, dict) else t
                for bad in ('[CHECK', 'Leads to', 'Do:', 'FIRES', 'Scene V', 'Scene S', 'Scene T', 'Scene W'):
                    self.assertNotIn(bad, t, sid)
            for c in sc['Choices']:
                if 'Goto' in c and c['Goto'] != 'end':
                    self.assertIn(c['Goto'], game.modules()['patrons']['Scenes'], sid)
                for k in ('Pass', 'Fail'):
                    if 'Check' in c:
                        self.assertIn(c['Check'][k], game.modules()['patrons']['Scenes'], sid)


if __name__ == '__main__':
    unittest.main()


class PatronLetters(unittest.TestCase):
    """SF-21: the patrons find the captain (GM-E6 LETTERS), who offers first still holds."""
    def _letters(self, st):
        return [game.LETTERS[i][0] for i, wid, pay, line in game.letters(st)]

    def test_a_trader_far_away_is_written_to(self):
        st = at('Kettle', BOAT + ['first-payment', 'orrery-seen', 'lastlight-seen', 'lien-seen'], day=130)
        self.assertEqual(self._letters(st), ['pat-s1'])
        st['Flags'].append('pat-s1')
        self.assertEqual(self._letters(st), ['pat-v1'])

    def test_the_told_patron_writes_first(self):
        st = at('Kettle', BOAT + ['first-payment', 'orrery-seen', 'lastlight-seen', 'lien-seen', 'told-trust'], day=130)
        self.assertEqual(self._letters(st), [], 'the Trust has not offered and waits for secret-out; the others wait for it')
        st['Flags'].append('secret-out')
        self.assertEqual(self._letters(st), ['pat-t1'])

    def test_the_letter_leads_to_the_opener(self):
        st = at('Kettle', BOAT + ['first-payment', 'orrery-seen', 'lastlight-seen', 'lien-seen'], day=130)
        i, wid, pay, line = game.letters(st)[0]
        st['At'] = wid
        self.assertEqual(game._story_port(st), 'patrons:s1')


class EndingsPay(unittest.TestCase):
    """SF-43 (Gandor, RULINGS-SF40 s2): PAID OFF and THE PAPER CALLED clear the paper, as their last lines say."""
    def test_the_paper_is_cleared(self):
        for sid in ('sf3-8a', 'sf3-8c'):
            st = at('Anchorhold', BOAT)
            st['Ship']['Balance'] = 290000
            game.effects(st, game.modules()['starfall3']['Scenes'][sid]['Choices'][0]['Do'])
            self.assertEqual(st['Ship']['Balance'], 0, sid)

    def test_the_paper_called_turns_the_tail_against_you(self):
        st = at('Anchorhold', BOAT)
        game.effects(st, game.modules()['starfall3']['Scenes']['sf3-8c']['Choices'][0]['Do'])
        self.assertEqual((st['Rep']['TR'], st['Rep']['VA']), (5, -5))


class SignedOn(unittest.TestCase):
    """SF-44: SIGNED ON pays half the paper; the power that takes the fleets +5, the other states -2."""
    def test_half_and_the_power(self):
        st = at('Anchorhold', BOAT + ['told-sarai'])
        st['Ship']['Balance'] = 290000
        game.effects(st, game.modules()['starfall3']['Scenes']['sf3-8b']['Choices'][0]['Do'])
        self.assertEqual(st['Ship']['Balance'], 145000)
        self.assertEqual((st['Rep']['SA'], st['Rep']['CH']), (5, -2))

    def test_the_remnant_by_default(self):
        st = at('Anchorhold', BOAT)
        game.effects(st, {'signedon': True})
        self.assertEqual(st['Rep']['CH'], 5)
