"""0.4.13 (Gandor 12-23 08:31): one try at talking a round, for all of you, by whoever has the best chance; each No makes the next one harder."""
import json, os, sys, unittest
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path[:0] = [HERE, os.path.join(HERE, 'tests')]
from clearance import saves, world as W  # noqa: E402
from test_0412_in_a_fight_too import fight  # noqa: E402


def cmds(w):
    return [c for _, c in w.options()]


class OneTryARound(unittest.TestCase):
    def test_the_best_of_them_talks_and_it_is_their_turn(self):
        for mi in (0, 1, 3, 4, 5):
            w = fight(mi=mi)
            v, sk, dc, adv, worth = w._talker()
            self.assertEqual(dc, w.fight['F']['Talk']['dc'] + w.TALK_FIRST)
            for x in w.team:
                s = W.sheet.best_skill(x, w.fight['F']['Talk']['skills'])
                self.assertGreaterEqual(worth, W._odds(dc - w._bonus(x, s), w._fight_adv(x, s)))
            first, i = w._hero(), w.team.index(v)
            card = next(c for c in w.card_options() if c['cmd'] == 'fight talk')
            self.assertIn(v['name'], card['label'] if 'label' in card else str(card))
            w.dice.forced = [1, 1]
            out = ' '.join(w.act('fight talk'))
            self.assertIn('In the next round it is DC %d.' % (dc + 2), out)
            self.assertEqual(w.fight['acted'], {i})
            if v is not first:
                self.assertIs(w._hero(), first)
            self.assertNotIn('fight talk', cmds(w))
            self.assertFalse(any(c['cmd'] == 'fight talk' and c['playable'] for c in w.card_options()))
            self.assertTrue(any(c['cmd'] == 'fight talk' and 'next round DC %d' % (dc + 2) in c['reason'] for c in w.card_options()))
            hp = [x['hp'] for x in w.fight['foes']]
            self.assertIn('once in this round', ' '.join(w.act('fight talk')))       # and typed all the same, it costs nobody a turn
            self.assertEqual((w.fight['acted'], [x['hp'] for x in w.fight['foes']]), ({i}, hp))

    def test_the_next_round_it_is_offered_again_and_harder(self):
        w = fight()
        dc = w._talker()[2]
        for n in range(1, 4):
            w.dice.forced = [1, 1]
            w.act('fight talk')
            w.fight.update(round=w.fight['round'] + 1, acted=set())
            self.assertEqual(w._talker()[2], dc + 2 * n)

    def test_a_kept_fight_remembers_and_an_old_one_opens(self):
        w = fight()
        w.dice.forced = [1, 1]
        w.act('fight talk')
        v = saves._build(json.loads(json.dumps(w.to_json())))[0]
        self.assertEqual(v.options(), w.options())
        d = json.loads(json.dumps(w.to_json()))
        d['fight'].pop('talked')
        v = saves._build(d)[0]
        self.assertIn('fight talk', cmds(v))

    def test_a_switch_is_not_talk(self):
        w = fight(mi=2)
        self.assertIsNone(w._talker())
        self.assertTrue([c for c in cmds(w) if c.startswith('fight act')])



class ByHand(unittest.TestCase):
    def test_what_the_witness_saw_is_what_you_report(self):
        w = fight()
        w.fight, w.screen = None, 'debrief'
        w.team[0]['order'] = 'Report one teammate for a Frown-worthy act, with a witness.'
        self.assertNotIn('wall', w._said_of(w.team[1], 'bad')[0])
        w.flags |= {'witness', 'order-did'}
        self.assertIn('PLEASE DO NOT LEAN', w._said_of(w.team[1], 'bad')[0])
        self.assertNotIn('wall', w._said_of(w.team[1], 'good')[0])
        self.assertEqual(w.order_says(), 'You found one. Say so at the debrief.')


if __name__ == '__main__':
    unittest.main()
