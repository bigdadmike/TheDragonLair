"""NL 0.4.0: Aldersford's lamp house (Gandor K10; Dexter's four rooms with walk masks; Shakespeare's scenes 9a-9d)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ninthlamp import rules, script, world  # noqa: E402


def to_scene9(w):
    for _ in range(900):
        if 'ch01:s09' in w.played and not w.scene:
            return
        if w.talking:
            w.ask('BYE')
        elif w.scene:
            st = w.scene['Stage']
            if st == 'fight':
                w.auto('lamp')
            elif st == 'choose':
                w.choose_price(0)
            elif st == 'pick':
                w.pick(0)
            else:
                w.go_on()
        elif w.map_id == 'wickmere':
            w.step('E' if w.y == 8 else ('S' if w.y < 8 else 'N'))
        elif w.map_id == 'overworld':
            w.step('E')
        else:
            w.step('E' if w.x < 10 else ('N' if w.y > 6 else 'E'))


def walk(w, tx, ty):
    for _ in range(90):
        if (w.x, w.y) == (tx, ty) or w.scene:
            return
        p = w.path_to(tx, ty)
        if not p:
            return
        w.step(p[0])


def answer(w, start):
    i = next(j for j, t in enumerate(w.replies()) if t.startswith(start))
    out = w.pick(i)
    while w.scene and w.scene['Stage'] == 'fight':
        w.auto('fight')
    if w.scene and w.scene['Stage'] == 'after':
        out += w.go_on()
    return out


def close(w):
    while w.scene:
        answer(w, 'Go back' if any(t.startswith('Go back') for t in w.replies()) else 'Climb back')


class House(unittest.TestCase):
    def tearDown(self):
        rules.STYLE = 'thick'

    def into_the_cellar(self, seed=3):
        w = world.World(seed=seed)
        to_scene9(w)
        self.assertTrue(w.house)
        walk(w, 14, 3)
        w.step('S')
        self.assertEqual(w.map_id, 'lamphouse-watch')
        walk(w, 9, 1)
        w.step('N')
        self.assertEqual(w.map_id, 'lamphouse-wick')
        sp = w.m()['Spots']
        walk(w, sp['trapdoor'][0] - 2, sp['trapdoor'][1])
        walk(w, sp['trapdoor'][0] - 1, sp['trapdoor'][1])
        self.assertTrue(w.scene and w.scene['Id'].endswith('s09b'))
        answer(w, 'Cut the cord')
        close(w)
        self.assertIn('trapdoor-open', w.flags)
        w.step('E')
        self.assertEqual(w.map_id, 'lamphouse-cellar')
        sp = w.m()['Spots']['the man in the cellar']
        walk(w, sp[0] - 1, sp[1] - 1)
        self.assertTrue(w.scene and w.scene['Id'].endswith('s09d'))
        return w

    def test_the_door_waits_for_scene_nine_and_the_ladder_for_the_trapdoor(self):
        w = world.World(seed=3)
        w.map_id, w.x, w.y, w.scene = 'aldersford', 14, 3, None
        self.assertIn('great lamp first', ' '.join(w.step('S')))
        w.played.append('ch01:s09')
        w.step('S')
        self.assertEqual(w.map_id, 'lamphouse-watch')
        w.map_id, w.x, w.y = 'lamphouse-wick', 12, 7
        w.scene = None
        self.assertEqual(w.map_id, 'lamphouse-wick')
        self.assertIn('bolted', ' '.join(w.step('E')))

    def test_every_room_is_a_picture_and_every_door_leads_somewhere(self):
        w = world.World(seed=3)
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'story')
        for mid in ('lamphouse-watch', 'lamphouse-wick', 'lamphouse-loft', 'lamphouse-cellar'):
            m = w.data['Maps'][mid]
            self.assertTrue(os.path.exists(os.path.join(here, m['Picture'])))
            for d in m['Doors']:
                self.assertIn(d['To'], w.data['Maps'])

    def test_sit_the_watch_costs_a_line_and_the_green_has_no_fourth(self):
        w = self.into_the_cellar()
        before = sum(1 for l in w.journal.lines if not l['Gone'])
        answer(w, 'Sit the watch')
        self.assertIn('watch-kept', w.flags)
        self.assertEqual(sum(1 for l in w.journal.lines if not l['Gone']), before)        # one written, one taken by the dark

    def test_one_try_a_check_in_a_place_scene(self):
        """K10 section 6 (Gandor's play of 0.4.0): the day-book's check is not offered again; the line says who tried."""
        w = world.World(seed=3)
        to_scene9(w)
        walk(w, 14, 3)
        w.step('S')
        sp = w.m()['Spots']['day-book']
        for dx, dy in ((-1, 0), (1, 0), (0, 1), (0, -1)):
            if not w.scene:
                walk(w, sp[0] + dx, sp[1] + dy)
        self.assertTrue(w.scene and w.scene['Id'].endswith('s09a'), w.scene)
        i = next(j for j, t in enumerate(w.replies()) if 'DC' in t)
        first = w.pick(i)
        self.assertTrue(first[0].startswith('[ROLL]'))
        while w.scene and w.scene['Stage'] != 'pick':
            w.go_on()
        if not w.scene:                                   # the scene closed: she walks up to the book again
            w.scene_start('ch01:s09a')
        self.assertTrue(w.scene, 'the day-book opens again')
        self.assertIn('has tried', w.replies()[i])
        self.assertIsNone(w.reply_check(i))
        again = w.pick(i)
        self.assertIn('has already looked', again[0])
        self.assertFalse(any(l.startswith('[ROLL]') for l in again))

    def test_fight_him_in_the_cellar(self):
        w = self.into_the_cellar()
        answer(w, 'Fight him')
        self.assertIn('cellar-fought', w.flags)
        self.assertIsNone(w.fight)

    def test_the_oil_lights_two_squares_once(self):
        from ninthlamp import fight
        w = world.World(seed=3)
        f = fight.Fight(w.party, ['PP...', 'PP...', '.....', '.....', '...E.'], bearer=w.party[0]['Name'], foes=['the man in the cellar'], oil=True)
        t = f.tok(w.party[0]['Name'])
        self.assertTrue(f.lit(t['X'] + 2, t['Y']))
        f2 = fight.Fight(world.World(seed=3).party, ['PP...', 'PP...', '.....', '.....', '...E.'], bearer=w.party[0]['Name'], foes=['x'])
        self.assertFalse(f2.lit(t['X'] + 2, t['Y']))

    def test_skipping_the_house_plays_the_chapter_as_written(self):
        w = world.World(seed=5)
        to_scene9(w)
        for _ in range(900):
            if w.over:
                break
            if w.scene:
                st = w.scene['Stage']
                w.auto('lamp') if st == 'fight' else (w.choose_price(0) if st == 'choose' else (w.pick(0) if st == 'pick' else w.go_on()))
            else:
                p = w.path_to(12, 6)
                w.step(p[0] if p else 'S')
        self.assertTrue(w.over)

    def test_the_insert_parses(self):
        sc = world.World(seed=1).scenes
        self.assertEqual([len(sc['ch01:s09%s' % c]['Replies']) for c in 'abcd'], [4, 5, 4, 4])
        o = script.outcome(sc['ch01:s09d']['Replies'][1]['Leads'])
        self.assertEqual((o['Check']['Skill'], o['Check']['Dc'], o['Fight'], o.get('FightOn')), ('Persuasion or Religion', 13, 'lamp-house-cellar', 'fail'))


if __name__ == '__main__':
    unittest.main()
