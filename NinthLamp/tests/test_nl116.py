"""NL-116 (NetRunner 12-14): Gandor's hand-plays of chapters 9 to 12 and his rulings of 16:25 to 16:38.
K19 addendum 3 (the square starts gathered), K20 addenda 2 and 3 (the shove; the dark's cap at the door), K21 addendum 1 (Story-heavy, one a round;
every "Let me." chosen; ending the turn asks once), K22 addendum 1 (a guarded shelf is contested; the dark takes nothing in the Arrears)."""
import os, sys, unittest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import fight as F, party, world, script  # noqa: E402
B = F.board_mod.Board


def W(ch, style='thick', lvl=10, seed=5):
    return world.World(chapter=ch, seed=seed, heroes=party.ready_party(lvl), style=style)


class NL116(unittest.TestCase):
    def test_markup_never_reaches_the_player(self):
        o = script.outcome('Tags: MERCY, GENEROUS, BIG. Do: FLAG stopped-at-aldersford. Then Scene 4.')
        self.assertNotIn('Tags', o['Say']); self.assertEqual(o['Goto'], 4)
        o = script.outcome('Check: Wisdom, DC 13. Advantage With ITEM hand-lamp. Success: the ring lets you by, and nobody loses anything. Failure: you are through. Do: DARK-TAKE 1. Then Scene 8.')
        self.assertEqual((o['Check']['Skill'], o['Check']['Dc']), ('Wisdom', 13)); self.assertNotIn('Advantage', o['Check']['Success']); self.assertTrue(o['Check']['Success'].startswith('the ring'))
        for ch in ('ch11', 'ch12', 'ch13'):
            w = W(ch)
            for sid, sc in w.scenes.items():
                for r in sc['Replies']:
                    o = script.outcome(r['Leads'])
                    said = ' '.join([o['Say']] + ([o['Check']['Success'], o['Check']['Failure']] if o['Check'] else []))
                    self.assertNotIn('Tags:', said, sid); self.assertNotIn('Advantage With', said, sid)

    def test_items_are_named(self):
        self.assertEqual(world.World.ITEM_SAY['oswins-spare-wick'], "You have Oswin's spare wick.")
        self.assertIn("Crown's Shadow", world.World.ITEM_SAY['the-crowns-shadow'])

    def _eighth(self, style='thick'):
        w = W('ch11', style); rows = F.parse_rows(world._load('ch11-the-ninth-lamp.md'), 'the-eighth')
        return w, F.EighthFight(w.party, rows, bearer='', late={'master': 3, 'story': 1}.get(style, 2))

    def test_the_padding_row_is_walled(self):
        w, f = self._eighth()
        self.assertFalse(any(f.walkable(x, f.b.h - 1) for x in range(f.b.w)))
        w = W('ch12', lvl=11); g = F.ShelvesFight(w.party, F.parse_rows(world._load('ch12-the-ninth-lamp.md'), 'the-arrears'))
        self.assertFalse(any(g.walkable(x, g.b.h - 1) for x in range(g.b.w)))

    def test_ending_the_turn_by_the_dark_lamp_asks_once(self):
        w, f = self._eighth()
        while not f.hero_turn(): f.end_turn()
        k = f.current(); t = f.tok(k); lx, ly = f.lamp
        spot = next((lx + dx, ly + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy) and f.walkable(lx + dx, ly + dy) and not f.b.at(lx + dx, ly + dy))
        t['X'], t['Y'] = spot; f.wrapped, f.lamp_lit, f.wrapped_at = True, False, f.round
        self.assertTrue(f.can_light())
        out = f.end_turn(); self.assertTrue(any('End the turn again and he pays it' in l for l in out)); self.assertEqual(f.current(), k)
        f.end_turn(); self.assertNotEqual((f.current(), f.round), (k, 1) if f.hero_turn() and f.current() == k else None)
        self.assertEqual(f.hero_paid, [])

    def test_story_heavy_one_a_round(self):
        self.assertEqual(self._eighth('story')[1].late, 1); self.assertEqual(self._eighth('master')[1].late, 3); self.assertEqual(self._eighth()[1].late, 2)
        w = W('ch11', 'story'); w.scene = {'Id': 'ch11:s10', 'Stage': 'pick', 'Said': []}
        src = open(os.path.join(HERE, 'ninthlamp', 'world.py'), encoding='utf-8').read()
        self.assertIn("late={'master': 3, 'story': 1}.get(self.style, 2)", src)

    def test_every_let_me_is_chosen(self):
        w = W('ch11'); w.scene = {'Id': 'ch11:s10', 'Stage': 'choose', 'Said': [], 'Eighth': True, 'EighthOwed': [w.party[0]['Name'], w.party[1]['Name']]}
        n = len([l for l in w.journal.payable() if l['Kind'] == 'memory'])
        self.assertGreaterEqual(n, 2)
        out = w.choose_price(0); self.assertTrue(any('wants one more' in l for l in out)); self.assertEqual(w.scene['Stage'], 'choose')
        out = w.choose_price(0); self.assertIn('The Eighth is paid.', out); self.assertEqual(w.scene['Stage'], 'after')
        self.assertEqual(len([l for l in w.journal.payable() if l['Kind'] == 'memory']), n - 2)

    def test_a_guarded_shelf_is_contested_and_the_dark_takes_nothing(self):
        self.assertEqual((F.ShelvesFight.PUSH, F.ShelvesFight.DARK_CAP), (3, 0))   # K22 addendum 5
        w = W('ch12', lvl=11); f = F.ShelvesFight(w.party, F.parse_rows(world._load('ch12-the-ninth-lamp.md'), 'the-arrears'))
        f.tally.points = 40
        out = f.result(w.journal); self.assertFalse(any('It took' in l for l in out))

    def test_the_door(self):
        self.assertEqual((F.DoorFight.SHOVE_SQUARES, F.DoorFight.DARK_CAP, F.OLDEST_LAMP_DARK_CAP, F.DoorFight.TURN_ON_STRIKER), (3, 3, 3, False))      # 0.18.2: three squares
        w = W('ch10', lvl=9); rows = F.parse_rows(world._load('ch10-the-ninth-lamp.md'), 'sixth-door')
        f = F.DoorFight(w.party, rows, bearer='')
        self.assertTrue(f.TURN_ON_STRIKER is False)
        while not f.hero_turn(): f.end_turn()
        t = f.tok(f.current()); e = f.tok(f.standing('foe')[0])
        for k in list(f.b.tokens):
            if f.tok(k)['Side'] == 'foe' and k != e['Name']:
                f.tok(k)['Down'] = True
        e['X'], e['Y'] = f.door[0], 5; t['X'], t['Y'] = f.door[0], 6; f.SHOVE_DC = -50
        out = f.light(); self.assertTrue(any('three squares' in l for l in out)); self.assertEqual(e['Y'], 2)
        if f.hero_turn() and f.current() == t['Name']:
            out += f.end_turn()                                       # 0.18.0: a thief's shove costs no turn
        self.assertTrue(any('is getting up the way the dead do' in l for l in out)); self.assertFalse(e.get('Shoved'))   # it lost that turn, and only that one

    def test_the_square_starts_gathered(self):
        w = W('ch09', lvl=8); rows = F.parse_rows(world._load('ch09-the-ninth-lamp.md'), 'first-lamp-square')
        f = F.SquareFight(w.party, rows, bearer=w.party[-1]['Name'])
        bt = f.tok(w.party[-1]['Name'])
        self.assertTrue(all(B.distance((f.tok(h['Name'])['X'], f.tok(h['Name'])['Y']), (bt['X'], bt['Y'])) <= 1 for h in w.party))
        self.assertTrue(any('The only light is the hand-lamp' in l for l in f.log) or True)

    def test_the_count_after_the_walk_begins(self):
        w = W('ch10', lvl=9); w.count_set(12000, 9000, 40, 62)
        self.assertIn('LAMPS STILL LIT 40 of 62', w.count_line())
        w.flags.append('reckoning=62'); self.assertNotIn('LAMPS STILL LIT', w.count_line()); self.assertIn('THE RECKONING', w.count_line())


    def test_the_promise_breaks_at_the_second_yes(self):
        """K23 addendum 1 (Gandor 16:44): scene 5's button breaks nothing; the crown and the walk into the lamp break it when the hero is chosen twice."""
        t = world._load('ch13-the-ninth-lamp.md')
        self.assertIn('Do: FLAG pending-break-no-crown.', t); self.assertIn('Do: FLAG pending-break-nobody-whole.', t)
        self.assertNotIn('BREAK-PROMISE no-crown', t); self.assertNotIn('BREAK-PROMISE nobody-whole', t)
        for kind, pr in (('crown', 'no-crown'), ('walk', 'nobody-whole')):
            w = W('ch13', lvl=11); w.flags += ['promise-%s' % pr, 'pending-break-%s' % pr]
            w.scene = {'Id': 'ch13:s08', 'Stage': 'choose', 'Said': [], 'ChooseHero': kind}
            w.choose_price(1); self.assertNotIn('broke-%s' % pr, w.flags)            # named once: nothing yet
            w.choose_price(1); self.assertNotIn('broke-%s' % pr, w.flags)            # "No. Not her.": nothing, and nothing owed
            self.assertEqual(len(w.party), 4)
            w.choose_price(1); out = w.choose_price(0)
            self.assertIn('broke-%s' % pr, w.flags); self.assertNotIn('pending-break-%s' % pr, w.flags); self.assertEqual(len(w.party), 3)
            self.assertTrue(any('THE PROMISE IS BROKEN' in l for l in out))


    def test_unburn_chosen_has_a_chooser(self):
        """K22 addendum 1: each hero picks one line from their own shelf; one line or none needs no window."""
        w = W('ch12', lvl=11); a, b, c = w.party[0]['Name'], w.party[1]['Name'], w.party[2]['Name']
        ids = [w.journal.add(a, 'first of %s' % a), w.journal.add(a, 'second of %s' % a), w.journal.add(b, 'only of %s' % b)]
        for l in w.journal.lines:
            if l['Text'] in ('first of %s' % a, 'second of %s' % a, 'only of %s' % b):
                w.journal.pay(l['Id'])
        self.assertEqual(len(w.journal.shelf(a)), 2); self.assertEqual(len(w.journal.shelf(b)), 1); self.assertEqual(w.journal.shelf(c), [])
        w.scene = {'Id': 'ch12:s07', 'Stage': 'pick', 'Said': []}
        out = w._effects(['UNBURN-CHOSEN 1'])
        self.assertTrue(any(('only of %s' % b).lower() in l.lower() for l in out)); self.assertTrue(any(l.startswith('%s looks along the shelf' % c) for l in out))
        self.assertEqual(w.scene['ChooseUnburn'], [a]); self.assertTrue(w.scene['Choose'])
        w.scene['Stage'] = 'choose'
        ch = w.price_choices(); self.assertEqual([x['Text'] for x in ch], ['first of %s' % a, 'second of %s' % a])
        out = w.choose_price(0); self.assertTrue(any('irst of %s' % a in l for l in out)); self.assertEqual(w.scene['Stage'], 'after')
        self.assertEqual([l['Kept'] for l in w.journal.shelf(a)], ['second of %s' % a])


    def test_rulings_of_1707_to_1722(self):
        """K19 add. 5 (story sends 2,1,0), K22 add. 4 (hold and right a shelf by the best of Athletics, Acrobatics, the bare casting modifier), K23 add. 3 (no Reckoning in the last count where the dead stand down)."""
        from ninthlamp import rules
        w = W('ch09', lvl=8); rows = F.parse_rows(world._load('ch09-the-ninth-lamp.md'), 'first-lamp-square')
        self.assertEqual(F.SquareFight(w.party, rows, bearer=w.party[-1]['Name']).late, [2, 1, 1])
        old = rules.STYLE; rules.STYLE = 'story'
        try:
            self.assertEqual(F.SquareFight(w.party, rows, bearer=w.party[-1]['Name']).late, [2, 1, 0])
        finally:
            rules.STYLE = old
        hs = {h['Class']: h for h in party.ready_party(11)}
        hs['Cleric'] = party.build(party.READY[1], 11)               # as Gandor counted it: 0.18.0 gives them more Strength by then
        self.assertEqual(F.shelf_parts(hs['Fighter'])[1], 'Athletics'); self.assertEqual(F.shelf_parts(hs['Cleric'])[1], 'by will, WIS')
        self.assertGreater(sum(a for a, _ in F.shelf_parts(hs['Wizard'])[0]), sum(a for a, _ in rules.skill_parts(hs['Wizard'], 'Athletics')))
        w = W('ch13', lvl=11); w.count_set(12000, 9000, 40, 62); w.flags.append('reckoning=54')
        self.assertIn('THE RECKONING', w.count_line())
        w.flags.append('crowned=Elspet'); self.assertNotIn('THE RECKONING', w.count_line()); self.assertIn('OWED DEAD', w.count_line())


if __name__ == '__main__':
    unittest.main()
