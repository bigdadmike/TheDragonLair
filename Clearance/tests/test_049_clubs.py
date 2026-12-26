"""0.4.9: your Club does something once a mission, a second opinion tells the truth, and a spoiled form can be had fresh."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from clearance import rules, saves, sheet
from clearance.world import World, data
from test_048_a_smile_rolls_again import boot


def at(scene, club=None, quirk=None, **k):
    w = boot(**k) if k else boot()
    w.goto(scene)
    w.team[0]['club'], w.team[0]['quirk'] = club, quirk or 'Damp Lungs'
    for v in w.team[1:]:
        v['quirk'] = 'Damp Lungs'
    return w


def cmds(w):
    return [c for _, c in w.options()]


class Clubs(unittest.TestCase):
    def test_every_club_has_a_gift_and_words(self):
        G = data('clubs')
        for c in sheet.book()['Clubs']:
            g = G[c['Name']]
            self.assertIn(g['Kind'], ('two', 'again', 'plus'))
            for k in ('Gives', 'Card', 'Title', 'Do'):
                self.assertTrue(g[k])

    def test_the_kennel_is_two_dice_once(self):
        w = at('s2', 'the Kennel')
        self.assertIn('club', cmds(w))
        w.act('club')
        self.assertNotIn('club', cmds(w))
        w.act('pick stair')                                   # a check round: only your own die is two
        mine = [r for r in w.dice.log if r[0].startswith(w.team[0]['name']) and 'second die' in r[0]]
        self.assertTrue(mine or w._skill_adv(w.team[0], 'Athletics'))
        self.assertIsNone(w.favour)
        w.goto('s3')
        self.assertNotIn('club', cmds(w))
        self.assertEqual(w.act('club'), ['That card is not in your hand.'])

    def test_the_card_is_there_only_where_it_helps(self):
        w = at('s1', 'the Lending Shelf')
        self.assertEqual('club' in cmds(w), w._gift_helps('the Lending Shelf'))
        w = at('s2', 'the Tea Ring')                          # no Insight and no Investigation there
        self.assertNotIn('club', cmds(w))
        w = at('s3', 'the Tea Ring')
        self.assertIn('club', cmds(w))

    def test_the_long_game_waits_for_a_failure(self):
        w = at('s3', 'the Long Game')
        w.act('club')
        w.dice.forced = [1, 1, 20, 20]
        out = '\n'.join(w.act('pick swap'))
        self.assertIn('three moves ago', out)
        self.assertIsNone(w.favour)
        w = at('s3', 'the Long Game')
        w.act('club')
        w.dice.forced = [20, 20]
        w.act('pick swap')
        self.assertIsNotNone(w.favour)

    def test_the_choir_is_one_for_everyone(self):
        w = at('s2', 'the Choir Without a Song')
        plain = [w._bonus(v, 'Stealth', True) for v in w.up()]
        w.act('club')
        self.assertEqual([w._bonus(v, 'Stealth', True) for v in w.up()], [n + 1 for n in plain])
        w.act('pick stair')
        self.assertIsNone(w.favour)

    def test_the_mitten_lasts_the_scene(self):
        w = at('s2', 'the Purl Circle')
        w.act('club')
        w.dice.forced = [1] * 4
        w.act('pick thrupp')
        self.assertIsNotNone(w._gift_on(w.team[1], 'Persuasion'))
        w.goto('s3')
        self.assertIsNone(w._gift_on(w.team[1], 'Persuasion'))

    def test_a_gift_played_is_in_the_save(self):
        w = at('s2', 'the Kennel')
        w.act('club')
        v = saves._build(json.loads(json.dumps(w.to_json())))[0]
        self.assertEqual(v.favour, w.favour)
        self.assertEqual(v.card_options(), w.card_options())

    def test_a_new_mission_a_new_gift(self):
        w = at('s2', 'the Kennel')
        w.act('club')
        w.next_mission()
        self.assertIsNone(w.favour)
        self.assertTrue(w._feat_avail(w.team[0], 'club'))


    def test_in_a_fight_it_helps_the_one_who_talks(self):
        w = at('s4', 'the Allotment')
        w.fight['acted'] = {1, 2, 3}                          # 0.4.13: whoever has the best chance talks; here it is you
        self.assertIn('club', cmds(w))
        self.assertEqual(cmds(w), [c['cmd'] for c in w.card_options() if c['playable']])
        w.act('club')
        self.assertEqual(w._hero(), w.team[0])                # it took nobody's turn
        self.assertEqual(w._fight_adv(w.team[0], 'Persuasion'), 1)
        w.dice.forced = [1, 20]
        out = '\n'.join(w.act('fight talk'))
        self.assertIn('SUCCESS', out)
        self.assertIsNone(w.favour)


class Opinion(unittest.TestCase):
    def ask(self, seed):
        w = at('s2', 'the Tea Ring', 'Second Opinion')
        w.dice.r.seed(seed)
        w.act('opinion')
        out = w.act('pick thrupp')
        return w, out

    def test_the_answer_is_true(self):
        seen = set()
        for seed in range(24):
            w, out = self.ask(seed)
            ok = w.hold['what']['ok']
            seen.add(ok)
            self.assertIn('yes' if ok else 'no', out[0])
            self.assertEqual(saves._build(json.loads(json.dumps(w.to_json())))[0].hold, w.hold)
            out = '\n'.join(w.act('opinion go'))
            self.assertIn('SUCCESS' if ok else 'FAILED', out)
            self.assertIsNone(w.hold)
        self.assertEqual(seen, {True, False})

    def test_listening_costs_nothing(self):
        w, _ = self.ask(1)
        w.act('opinion stop')
        self.assertNotIn('pick thrupp', cmds(w))
        self.assertNotIn('opinion', cmds(w))
        self.assertTrue([c for c in cmds(w) if c.startswith('pick')])
        self.assertIn('Not now, says your second opinion', [c['reason'] for c in w.card_options()])
        w.act('pick stair' if 'pick stair' in cmds(w) else cmds(w)[0])
        self.assertFalse([d for d in w.done if 'told no' in str(d[1])])

    def test_your_own_die_is_thrown_for_the_answer(self):
        w = at('s2', 'the Tea Ring', 'Second Opinion')
        w.own_dice = True
        w.act('opinion')
        given = []
        while w.wants('pick thrupp', given):
            given.append(20)
        self.assertTrue(given)
        w.act_with('pick thrupp', given)
        self.assertTrue(w.hold['what']['ok'])
        self.assertEqual(w.wants('opinion go'), '')
        self.assertIn('SUCCESS', '\n'.join(w.act('opinion go')))

    def test_a_smile_can_still_be_asked_for(self):
        w = at('s2', 'the Tea Ring', 'Second Opinion')
        w.asks_smiles = True
        w.team[0]['smiles'] = 2
        w.act('opinion')
        w.dice.forced = [1] * 8
        w.act('pick star')
        self.assertFalse(w.hold['what']['ok'])
        w.dice.forced = [1] * 8
        w.act('opinion go')
        self.assertIsNotNone(w.hold)
        self.assertIn('need', w.hold['what'])
        w.dice.forced = [20] * 8
        w.act('smile yes')
        self.assertIsNone(w.hold)


class Fresh(unittest.TestCase):
    def test_a_fresh_form(self):
        w = World(4)
        for c in ('ring', 'style thick', 'dice sunny', 'name Bram', 'class Caterer', 'score auto'):
            w.act(c)
        w.act(cmds(w)[0])
        w.act(cmds(w)[0])
        self.assertEqual(w.screen, 'sign')
        w.act('fresh')
        self.assertEqual(w.screen, 'class')
        self.assertEqual((w.form['name'], w.form['placed'], w.form['skills']), ('Bram', {}, []))
        w.act('class Archivist')
        w.act('score auto')
        w.act(cmds(w)[0])
        w.act(cmds(w)[0])
        w.act('sign')
        self.assertEqual(w.team[0]['class'], 'Archivist')


if __name__ == '__main__':
    unittest.main()
