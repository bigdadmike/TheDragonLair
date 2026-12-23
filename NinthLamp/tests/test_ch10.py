"""NL-106 (NetRunner 12-14): chapter 10 "The Sixth Door" (Gandor K20: RULINGS-K20_chapter-10_table_v1)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import fight as fight_mod, party, script, world  # noqa: E402


class Before(object):
    def __init__(self, journal, flags, items):
        self.journal, self.flags, self.items = journal, list(flags), list(items)


def door(flags=('chandler3-forgot', 'struck-oswin'), items=('hand-lamp',), seed=5, count=True):
    """Chapter 10 at level 9, opened as the game opens it."""
    hs = party.ready_party(9)
    old = world.World(chapter='ch08', seed=seed, heroes=hs)
    fl = list(flags) + (['count=12404,10731,40,62'] if count else [])
    return world.World(chapter='ch10', seed=seed, heroes=hs, carry=Before(old.journal, fl, items))


def walk(w, picks, plan='fight'):
    out = []
    for p in picks:
        rs = w.replies()
        i = next(k for k, t in enumerate(rs) if p.lower() in t.lower())
        out += w.pick(i)
        while w.fight:
            out += w.auto(plan) if w.fight.hero_turn() else w.fight_do('end')
        if w.scene and w.scene['Stage'] == 'choose':
            out += w.choose_price(0)
        if w.scene and w.scene['Stage'] == 'after':
            out += w.go_on()
    return out


def stair(w, **kw):
    w.scene = {'Id': 'ch10:s08', 'Stage': 'pick', 'Said': []}
    w._start_fight({'Fight': 'sixth-door'}, False, [], pour=False)
    if kw:
        w.fight = fight_mod.DoorFight(w.party, w.fight.rows, bearer=w.fight.bearer, **kw)
    return w.fight


class Order(unittest.TestCase):
    def test_ten_follows_nine_at_once(self):
        self.assertEqual(world.World(chapter='ch09', seed=3).next_chapter_id(), 'ch10')

    def test_every_reply_leads_on_and_no_check_is_left(self):
        w = world.World(chapter='ch10', seed=3)
        self.assertEqual(len(w.scenes), 12)
        for sid, sc in w.scenes.items():
            for r in sc['Replies']:
                o = script.outcome(r['Leads'])
                self.assertTrue(o['Goto'] or o['End'] or o['Fight'], (sid, r['Text']))
        with open(os.path.join(world.STORY, 'ch10-the-ninth-lamp.md'), encoding='utf-8') as h:
            self.assertNotIn('[CHECK', h.read())

    def test_no_level_up_in_chapter_ten(self):
        w = door()
        walk(w, ['look for Aldwin', 'Chandlers', 'Aldwin', 'takes the Key', 'Open it', 'To the fight', 'Step through', '', 'Run for', 'This way'])
        self.assertTrue(w.over)
        self.assertTrue(all(h['Level'] == 9 for h in w.party))


class Aldwin(unittest.TestCase):
    def test_each_interlude_five_ending_has_its_own_way_to_the_key(self):
        for flag, reply, scene in (('chandler3-went', 'quays', 'ch10:s03'), ('chandler3-forgot', 'stair', 'ch10:s04'), ('chandler3-kept-the-cup', 'coat', 'ch10:s05')):
            w = door(flags=[flag, 'struck-oswin'])
            walk(w, ['look for Aldwin'])
            self.assertEqual(len(w.replies()), 1)
            walk(w, [reply])
            self.assertEqual(w.scene['Id'], scene)

    def test_a_save_without_interlude_five_is_not_stuck(self):
        w = door(flags=['struck-oswin'])
        walk(w, ['look for Aldwin'])
        self.assertEqual(w.scene['Id'], 'ch10:s02')
        self.assertEqual(len(w.replies()), 3)
        self.assertFalse(any('With FLAG' in r for r in w.replies()))

    def test_the_first_scene_reads_by_who_was_struck(self):
        w = door(flags=['chandler3-forgot', 'struck-oswin'])
        text = ' '.join(w.scene_text())
        self.assertIn("You have read the old lamplighter's letter until the paper is soft.", text)
        self.assertNotIn('OSWIN branch', text)
        self.assertNotIn('has not slept', text)
        w = door(flags=['chandler3-forgot', 'struck-years', 'struck-hero=Elspet'])
        self.assertIn('Elspet has not slept.', ' '.join(w.scene_text()))


class TollKey(unittest.TestCase):
    def test_the_key_burns_the_place_shown_first_no_choice(self):
        w = door()
        w.scene_start('ch10:s06')
        h = w.lighter()
        place = next(l['Text'] for l in w.journal.lines if l['Who'] == h['Name'] and (l['Text'] or '').startswith('place:'))
        out = w.pick(0)
        self.assertEqual(w.scene['Stage'], 'after')                          # no window: there is no choice
        self.assertIn('The price, shown once: "%s"' % w.whose(h['Name'], place.split(': ', 1)[1]), out)      # 0.15.4: without its label
        self.assertTrue(any('place: ----' in l for l in out))
        self.assertFalse(any((l['Text'] or '').startswith('place:') and l['Who'] == h['Name'] and not l['Gone'] for l in w.journal.lines))
        self.assertIn('the-toll-key', w.items)
        self.assertEqual(w.flags_value('key-holder'), h['Name'])
        self.assertLess(out.index('The price, shown once: "%s"' % w.whose(h['Name'], place.split(': ', 1)[1])), next(i for i, l in enumerate(out) if 'You have the Toll Key.' in l))

    def test_a_hero_with_no_place_cannot_hold_it_another_takes_it(self):
        w = door()
        first = w.lighter()
        for l in w.journal.lines:
            if l['Who'] == first['Name'] and (l['Text'] or '').startswith('place:'):
                w.journal.pay(l['Id'])
        w.scene_start('ch10:s06')
        out = w.pick(0)
        other = w.flags_value('key-holder')
        self.assertNotEqual(other, first['Name'])
        self.assertTrue(any('has no place left to give' in l for l in out))
        w.go_on()
        w.scene_start('ch10:s12')
        self.assertIn('%s stops at the first crossroads' % other, ' '.join(w.scene_text()))

    def test_nobody_has_a_place_the_key_is_not_taken(self):
        w = door()
        for l in w.journal.lines:
            if (l['Text'] or '').startswith('place:'):
                w.journal.pay(l['Id'])
        w.scene_start('ch10:s06')
        w.pick(0)
        self.assertNotIn('the-toll-key', w.items)
        self.assertIn('key-not-taken', w.flags)
        w.go_on()
        self.assertEqual(w.scene['Id'], 'ch10:s12')                          # no Key, no door

    def test_do_not_take_it_yet_skips_the_door_and_the_reckoning_waits(self):
        w = door()
        out = walk(w, ['look for Aldwin', 'Chandlers', 'Ask for the key', 'Do not take it yet'])
        self.assertEqual(w.scene['Id'], 'ch10:s12')
        self.assertIn('key-not-taken', w.flags)
        text = ' '.join(w.scene_text())
        self.assertIn('The sixth door stays shut, and the Key stays with an old man', text)
        self.assertNotIn('which way home is', text)
        self.assertEqual(w.replies(), ['"Not yet. West."'])
        walk(w, ['Not yet. West'])
        self.assertTrue(w.over)
        self.assertIsNone(w.reckoning())
        self.assertNotIn('reckoning-begun', w.flags)
        self.assertNotIn('THE RECKONING', w.count_line())


class Door(unittest.TestCase):
    def test_investigation_fourteen(self):
        w = door()
        w.scene_start('ch10:s07')
        ck = w.reply_check(1)
        self.assertEqual((ck['Skill'], ck['Dc']), ('Investigation', 14))

    def test_the_seal_reply_needs_the_seal_and_the_flag(self):
        for flags, items, want in ((['chandler4-cut-the-back'], ['hand-lamp'], 1), ([], ['hand-lamp', 'the-seal'], 1),
                                   (['chandler4-cut-the-back'], ['hand-lamp', 'the-seal'], 2)):
            w = door(flags=['chandler3-forgot', 'struck-oswin'] + flags, items=items)
            w.scene_start('ch10:s08')
            self.assertEqual(len(w.replies()), want, (flags, items))
        out = w.pick(1)
        self.assertIsNone(w.fight)
        self.assertIn('door-guards-stood-down', w.flags)

    def test_six_guards_as_ruled(self):
        f = stair(door())
        self.assertIsInstance(f, fight_mod.DoorFight)
        foes = [t for t in f.b.tokens.values() if t['Side'] == 'foe']
        self.assertEqual(len(foes), 6)
        self.assertTrue(all(t['Hp'] == 93 and t['Ac'] == 13 for t in foes))
        self.assertEqual((fight_mod.DOOR_GUARD['Atk'], fight_mod.DOOR_GUARD['Dmg']), (5, (1, 8, 2)))
        self.assertEqual(len(f.order), 10)

    def test_the_lamp_cannot_be_lit_and_l_is_shove(self):
        w = door()
        f = stair(w)
        self.assertFalse(f.can_light())                                      # nobody is next to a guard yet
        self.assertEqual(w.fight_do('light'), [])
        self.assertFalse(f.lamp_lit)

    def _next_to(self, f, guard_at):
        """Put the hero whose turn it is under a lone guard at guard_at; every other guard is taken off the stair."""
        k = f.current()
        gs = [g for g in list(f.b.tokens) if f.tok(g)['Side'] == 'foe']
        for g in gs[1:]:
            f.order.remove(g)
            del f.b.tokens[g]
        f.turn = f.order.index(k)
        f.tok(gs[0]).update(X=guard_at[0], Y=guard_at[1])
        f.tok(k).update(X=guard_at[0], Y=guard_at[1] + 1)
        return k, gs[0]

    def test_a_shove_is_athletics_thirteen_and_pushes_one_square_toward_the_door(self):
        seen = set()
        for s in range(60):
            w = door(seed=s)
            f = stair(w)
            while not f.hero_turn():
                w.fight_do('end')
            k, g = self._next_to(f, (3, 4))
            self.assertTrue(f.can_light())
            out = f.light()
            roll = next(l for l in out if 'Athletics' in l)
            self.assertIn('DC 13', roll)
            text = ' '.join(out)
            ok = 'goes back three squares' in text                            # 0.18.2 (Gandor 08:31): up to three
            self.assertNotEqual(ok, 'does not move' in text)
            seen.add(ok)
            self.assertEqual(f.current() == k, k == 'Celyn')                 # 0.18.0: a thief's hands are quick; for the others a shove is the hero's action: the turn passes
        self.assertEqual(seen, {True, False})

    def test_where_a_shove_sends_a_guard(self):
        f = stair(door())
        self.assertEqual(f.door, (3, 0))
        self.assertEqual(f._back({'X': 3, 'Y': 1}), 'gone')
        self.assertEqual(f._back({'X': 2, 'Y': 1}), 'gone')
        for g in [k for k in list(f.b.tokens) if f.tok(k)['Side'] == 'foe']:
            del f.b.tokens[g]
        self.assertEqual(f._back({'X': 3, 'Y': 3}), (3, 2))
        self.assertEqual(f._back({'X': 1, 'Y': 3}), (2, 2))                  # one square back, and toward the door
        self.assertEqual(f._back({'X': 5, 'Y': 4}), (4, 3))
        self.assertEqual(f._back({'X': 1, 'Y': 2}), (2, 1))                  # the wall is behind it: it gives toward the gap

    def test_pushed_from_the_row_under_the_door_it_is_gone_for_good(self):
        for s in range(80):
            w = door(seed=s)
            f = stair(w)
            while not f.hero_turn():
                w.fight_do('end')
            k, g = self._next_to(f, (3, 1))
            out = w.fight_do('light')
            if g not in (f.b.tokens if w.fight else {}) and 'goes back through the door' in ' '.join(out):
                self.assertEqual(f.pushed, 1)
                self.assertEqual(f.over, 'won')                              # the last guard: every guard beaten or pushed
                self.assertIn('guards-pushed', w.flags)
                self.assertEqual(w.flags_value('guards-pushed'), '1')
                self.assertNotIn(g, f.order)
                return
        self.fail('no shove passed in 80 seeds')

    def test_the_board_bot_plays_it_to_an_end(self):
        w = door(seed=12)
        f = stair(w)
        n = 0
        while w.fight and n < 3000:
            w.auto('fight') if f.hero_turn() else w.fight_do('end')
            n += 1
        self.assertIn(f.over, ('won', 'lost'))
        self.assertGreater(f.tally.points, 0)                                # the hand-lamp only: the dark counts

    def test_everyone_down_the_door_stands_open_and_the_story_goes_on(self):
        w = door(seed=4)
        w.scene_start('ch10:s08')
        w.pick(0)
        f = w.fight
        for h in w.party:
            f.tok(h['Name'])['Hp'] = 1
        out, n = [], 0
        while w.fight and n < 600:
            out += w.fight_do('end')
            n += 1
        self.assertEqual(f.over, 'lost')
        self.assertIn('door-lost', w.flags)
        self.assertTrue(all(h['Hp'] >= 1 for h in w.party))
        w.go_on()
        self.assertEqual(w.scene['Id'], 'ch10:s09')

    def test_the_view_names_the_door_and_the_shove(self):
        with open(os.path.join(HERE, 'view', 'play.py'), encoding='utf-8') as h:
            src = h.read()
        self.assertIn('THE SIXTH DOOR   round %d   pushed back %d', src)
        self.assertIn("'L push a guard %s: Athletics DC %d' % ('out of the door' if f.out_with() else 'three squares back', f.SHOVE_DC)", src)


class Reckoning(unittest.TestCase):
    def test_the_count_gains_its_line_when_the_door_has_been_opened(self):
        w = door()
        self.assertIsNone(w.reckoning())
        walk(w, ['look for Aldwin', 'Chandlers', 'Aldwin', 'takes the Key', 'Open it', 'To the fight', 'Call down', ''])
        self.assertIn('reckoning-begun', w.flags)
        self.assertEqual(w.reckoning(), 62)                                  # the lamps are numbered from the sea
        self.assertTrue(w.count_line().endswith('THE RECKONING. The dead walk west: 62 great lamps from the sea.'))
        self.assertEqual(w.count()[1], 10731)                                # the owed dead's number does not change

    def test_it_falls_one_a_night(self):
        w = door()
        w._effects(['COUNT-SET reckoning'])
        self.assertEqual(w.reckoning_night(), 61)
        self.assertEqual(w.reckoning_night(), 60)
        self.assertIn('60 great lamps from the sea', w.count_line())
        w.flags = [f for f in w.flags if not f.startswith('reckoning=')] + ['reckoning=1']
        self.assertIn('1 great lamp from the sea', w.count_line())
        self.assertEqual(w.reckoning_night(), 0)
        self.assertEqual(w.reckoning_night(), 0)

    def test_a_game_with_no_count_on_screen_still_starts_it(self):
        w = door(count=False)
        w._effects(['COUNT-SET reckoning'])
        self.assertEqual(w.reckoning(), 62)


class Whole(unittest.TestCase):
    def test_the_chapter_plays_to_its_end_and_carries(self):
        w = door(flags=['chandler3-went', 'struck-years', 'struck-hero=Elspet', 'ysmay-with-us'], seed=21)
        out = walk(w, ['Where is the key', 'quays', 'Take the key', 'takes the Key', 'who wrote', 'To the fight', 'Step through', '', 'Run for', 'This way'])
        self.assertTrue(w.over)
        self.assertIn('END OF CHAPTER 10', ' '.join(out))
        for fl in ('found-aldwin-chest', 'reckoning-begun'):
            self.assertIn(fl, w.flags)
        self.assertIn('the-toll-key', w.items)
        self.assertIsNotNone(w.flags_value('key-holder'))
        self.assertNotIn('With FLAG', ' '.join(out))
        self.assertNotIn('Without FLAG', ' '.join(out))


if __name__ == '__main__':
    unittest.main()
