"""0.4.13 (Gandor 12-23 09:22): once a scene you may roll a card that somebody else would roll, and a Smile if it works. And a switch keeps the rule of talk."""
import json, os, sys, unittest
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path[:0] = [HERE, os.path.join(HERE, 'tests'), os.path.join(HERE, 'view')]
from clearance import saves, world as W  # noqa: E402
from test_0412_in_a_fight_too import fight  # noqa: E402


def cmds(w):
    return [c for _, c in w.options()]


def start(cls='Hygienist', seed=5):
    w = W.World(seed)
    for c in ('ring', 'style thick', 'dice sunny', 'name Bo', 'class ' + cls, 'score auto'):
        w.act(c)
    while w.screen == 'skills':
        w.act(cmds(w)[0])
    for c in ('sign', 'envelope', 'begin'):
        w.act(c)
    for v in w.team:
        v['quirk'] = 'Damp Lungs'                                   # no Quirk that touches a die
    return w


class IllGo(unittest.TestCase):
    def test_your_hand_up_makes_it_your_roll_and_a_smile_if_it_works(self):
        for die, up in ((20, 1), (1, 0)):
            w = start()
            me = w.team[0]
            ch = next(c for c in w._open() if w._others(c))
            card = next(c for c in w.card_options() if c['cmd'] == 'pick ' + ch['Id'])
            self.assertNotEqual(card['who'], me['name'])
            self.assertIn('%', card['go'])
            brave = w._go_odds(ch) <= 50
            self.assertEqual(card['go_smile'], brave)
            w.act('hand up')
            card = next(c for c in w.card_options() if c['cmd'] == 'pick ' + ch['Id'])
            self.assertEqual('+1 Smile if it works' in card['detail'], brave)
            self.assertEqual(card['who'], me['name'])
            self.assertNotIn('go', card)
            self.assertIn('hand down', cmds(w))
            was = me['smiles']
            w.dice.forced = [die] * 3
            out = ' '.join(w.act('pick ' + ch['Id']))
            self.assertIn('[ROLL] %s, ' % me['name'], out)
            pays = brave and up                                     # 0.4.14: only when your chance is no better than even
            self.assertEqual((me['smiles'] - was, 'putting a hand up' in out, w.mine), (int(pays), bool(pays), False))
            self.assertFalse([c for c in cmds(w) if c.startswith('hand')])       # once a scene
            self.assertFalse([c for c in w.card_options() if c.get('go')])
            w.goto('s2')
            self.assertIn('hand up', cmds(w))                       # and in the next one again

    def test_down_again_costs_nothing(self):
        w = start()
        was = [c for c in cmds(w)]
        w.act('hand up')
        w.act('hand down')
        self.assertEqual(cmds(w), was)
        self.assertEqual(w.act('hand down'), ['That card is not in your hand.'])

    def test_a_card_that_is_yours_already_does_not_spend_it(self):
        seen = 0
        for cls in ('Morale Officer', 'Courier', 'Technician', 'Archivist'):
            w = start(cls)
            for sid in ('s1', 's2', 's3'):
                w.goto(sid)
                mine = [c for c in w._open() if c['Do'].get('check') and not w._others(c) and not c.get('Secret')]
                if not mine or 'hand up' not in cmds(w):
                    continue
                w.act('hand up')
                w.dice.forced = [1] * 3
                w.act('pick ' + mine[0]['Id'])
                self.assertTrue(w.mine or w.scene != sid)
                seen += 1
        self.assertTrue(seen)

    def test_it_is_kept_and_an_old_file_opens(self):
        w = start()
        w.act('hand up')
        d = json.loads(json.dumps(w.to_json()))
        self.assertEqual(saves._build(d)[0].options(), w.options())
        d.pop('mine')
        self.assertIn('hand up', cmds(saves._build(d)[0]))

    def test_the_button_on_the_card(self):
        import pygame, play
        pygame.init()
        w = start()
        v = play.View(pygame.display.set_mode((play.W, play.H)), w)
        v.w = w
        cards = v.cards()
        v.sel_idx = next(i for i, c in enumerate(cards) if c.get('go'))
        v.draw()
        self.assertTrue(v.go_rect)
        self.assertFalse(v.go_rect.colliderect(v.play_btn_rect))
        name = cards[v.sel_idx]['cmd']
        w.dice.forced = [20] * 3
        v.go_myself()
        self.assertIn((w.scene, name[5:]), w.done)
        self.assertIn((w.scene, 'hand'), w.done)
        v.draw()


class ASwitchToo(unittest.TestCase):
    def test_one_try_a_round_for_the_team_and_each_no_is_two_harder(self):
        w = fight(mi=2)
        for v in w.team:
            v['quirk'] = 'Damp Lungs'
        A = w.fight['F']['Actions'][0]
        for n in range(3):
            v, sk, dc, adv, _ = w._doer(A)
            self.assertEqual(dc, A['dc'] + 4 + 2 * n)
            w.dice.forced = [1] * 4
            out = ' '.join(w.act('fight act 0'))
            self.assertIn('In the next round it is DC %d.' % (dc + 2), out)
            self.assertIn(w.team.index(v), w.fight['acted'])
            self.assertFalse([c for c in cmds(w) if c.startswith('fight act')])      # neither of the two ways
            self.assertTrue(any('next round DC %d' % (dc + 2) in c['reason'] for c in w.card_options()))
            self.assertIn('once in this round', ' '.join(w.act('fight act 1')))
            w.fight.update(round=w.fight['round'] + 1, acted=set())


if __name__ == '__main__':
    unittest.main()
