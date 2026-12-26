"""RIFT-07 (NetRunner 12-14): from level 6 the fight reads the sheet row; levels 3 to 5 play exactly as shipped (Gandor 15:34, Doc 15:36)."""
import hashlib, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from phoenix import rules as R

SHIPPED = '52ff2ea8e2099f80c1034a0801f6a1d8'      # 60 fights on rules.py as shipped 12-06 (md5 32b9a2fc), log and hit points


def digest(lvl):
    h = hashlib.md5()
    for seed in range(60):
        crew = R.new_crew()
        for c in crew: c['level'] = lvl                      # the prelude's level_up: the level moves, the sheet's numbers do not
        f = R.Fight(crew, [R.foe(1 + seed % 3, 'Echo') for _ in range(2 + seed % 3)], hazard=(3, 13, 2, 6) if seed % 2 else None, dice=R.Dice(seed))
        f.run(); h.update(('|'.join(f.log) + str([c['hp'] for c in crew])).encode())
    return h.hexdigest()


class Level6(unittest.TestCase):
    def test_the_prelude_is_draw_for_draw_as_shipped(self):
        whole = R.Fight._whole
        try:
            R.Fight._whole = lambda self, p, dm: False                                     # 0.10.4: but for Gandor's rule of 12-23 12:10, nothing moved
            for lvl in (3, 4, 5): self.assertEqual(digest(lvl), SHIPPED, lvl)
        finally:
            R.Fight._whole = whole
        self.assertNotEqual(digest(3), SHIPPED)

    def test_level_six_is_a_different_fight(self):
        crew = R.new_crew(level=6); f = R.Fight(crew, [R.foe(3, 'Echo') for _ in range(4)], dice=R.Dice(4)); f.round()
        log = ' | '.join(f.log)
        self.assertGreaterEqual(log.count('Flavia Orsini hits') + log.count('Jonah Cross hits') + log.count("charge"), 1)

    def test_two_attacks_where_the_sheet_says_so(self):
        n = {'flavia': 0, 'marcus': 0}
        for seed in range(200):
            for key in n:
                c = R.new_character(key, 6); foe = R.foe(3, 'Echo'); foe['ac'] = 1; foe['hp'] = 10 ** 6
                f = R.Fight([c], [foe], dice=R.Dice(seed)); f._crew_turn(c); n[key] += sum(' hits ' in l for l in f.log)
        self.assertGreater(n['flavia'], 380); self.assertLess(n['marcus'], 201)      # Extra Attack at 5: Flavia yes, Marcus no

    def test_the_sheets_dice(self):
        c = R.new_character('nyx', 6); top = 0
        for seed in range(300):
            foe = R.foe(3, 'x'); foe['ac'] = 1; foe['hp'] = 10 ** 6
            f = R.Fight([c], [foe], dice=R.Dice(seed)); f._crew_turn(c)
            top = max([top] + [int(l.rsplit(' ', 1)[1]) for l in f.log if "code hits" in l])
        self.assertGreater(top, 8); self.assertLessEqual(top, 32)                    # Shock Code is 2d8 at 6 (4d8 on a natural 20)

    def test_resheet_keeps_what_was_lived(self):
        crew = R.new_crew(); crew[3]['strain'] = 4; crew[3]['mutations'] = 1; crew[3]['hp'] = 2
        six = R.resheet(crew, 6)
        self.assertEqual([c['level'] for c in six], [6] * 4); self.assertEqual((six[3]['strain'], six[3]['mutations']), (4, 1))
        self.assertEqual(six[3]['hp'], six[3]['hp_max']); self.assertEqual(six[0]['hp_max'], 45)


if __name__ == '__main__':
    unittest.main()
