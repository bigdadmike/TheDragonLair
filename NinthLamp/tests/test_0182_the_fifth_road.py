"""0.18.2: what the fifth road by hand found: who paid, the count of lamps, one sentence offered twice, kept companies, borrowed paintings."""
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path[:0] = [HERE, os.path.join(HERE, 'view')]
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame  # noqa: E402
import play  # noqa: E402
import stand  # noqa: E402
from ninthlamp import fight, journal, looks, party, rules, saves, world  # noqa: E402


def at_the_price(chapter, lighter, level=1):
    """A lamp's price to choose, with the words said by `lighter`."""
    w = world.World(chapter=chapter, seed=5, heroes=party.ready_party(level))
    w.flags.append('lighter=' + w.party[lighter]['Name'])
    w.scene = {'Id': next(iter(w.scenes)), 'Stage': 'choose', 'Said': []}
    return w


def pay(w, who):
    i = next(i for i, l in enumerate(w.price_choices()) if l['Who'] == w.party[who]['Name'])
    line = w.price_choices()[i]['Id']
    return line, w.choose_price(i)


class WhoPaid(unittest.TestCase):
    def test_one_speaks_another_pays(self):
        w = at_the_price('ch01', 3)
        speaks, pays = w.party[3], w.party[1]
        pay(w, 1)
        self.assertIn('Lit the Ninth Lamp.', speaks['Life'])
        self.assertFalse([t for t in speaks['Life'] if 'Paid' in t])
        self.assertIn('Paid for the Ninth Lamp with a memory, freely, and has not asked for it back.', pays['Life'])
        self.assertEqual(w.flags_value('ninth-paid'), pays['Name'])
        for ch, who in (('ch03', pays), ('ch07', pays), ('ch04', speaks)):
            w.chapter = ch
            self.assertEqual(w.lit_name(), who['Name'], ch)

    def test_one_who_does_both_has_one_line(self):
        w = at_the_price('ch01', 2)
        pay(w, 2)
        self.assertEqual(len([t for t in w.party[2]['Life'] if 'Ninth Lamp' in t]), 1)

    def test_an_old_game_without_the_flag_still_finds_them(self):
        w = at_the_price('ch01', 3)
        pay(w, 1)
        w.flags = [f for f in w.flags if not f.startswith('ninth-paid')]
        w.chapter = 'ch03'
        self.assertEqual(w.lit_name(), w.party[1]['Name'])

    def test_what_is_carried_home_is_said_so(self):
        w = at_the_price('ch01', 3)
        line, _ = pay(w, 1)
        w.brought_home(w.party[1]['Name'], line)
        t = ' '.join(w.party[1]['Life'])
        self.assertIn('carried it home again', t)
        self.assertNotIn('has not asked for it back', t)
        w.brought_home(w.party[1]['Name'], 999)                   # another line taken down changes nothing


class SmallThings(unittest.TestCase):
    def test_coldbrook_adds_one_lamp_to_the_count(self):
        w = at_the_price('ch08', 0, 7)
        before = w.count()
        pay(w, 0)
        if before:
            self.assertEqual(w.count()[2], min(before[3], before[2] + 1))

    def test_no_choice_is_offered_twice(self):
        for ch in sorted(f[:4] for f in os.listdir(world.STORY) if re.match(r'(ch|in)\d\d-map\.json$', f)):
            for flags in ([], None):
                w = world.World(chapter=ch, seed=2)
                if flags is None:                                # every flag that a choice of this chapter asks for
                    w.flags += sorted({x for s in w.scenes.values() for r in s['Replies'] for x in re.findall(r'\(With FLAG ([a-z0-9-]+)', r['Text'])})
                for sid in w.scenes:
                    w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                    got = w.replies()
                    self.assertEqual(len(got), len(set(got)), (ch, sid, got))

    def test_the_camp_says_it_another_way_each_time(self):
        j = world.World(seed=1).journal
        said = []
        for n in range(1, 5):
            for l in j.lines[:n]:
                l['Lost'] = True
            j.unnoticed = [1]
            said += j.notice_at_camp()
        self.assertEqual(len(set(said)), 4)
        self.assertEqual(j.notice_at_camp(), [])

    def test_kept_companies_can_be_told_apart(self):
        with tempfile.TemporaryDirectory() as d:
            shelf = saves.Shelf(d)
            w = world.World(chapter='ch06', seed=4, heroes=party.ready_party(5), style='master')
            shelf.new_company(w)
            shelf.keep(w)
            said = ' '.join(str(c) for c in shelf.companies())
            self.assertIn('Level 5, Master, with', said)

    def test_the_cards_say_what_a_lost_fight_costs(self):
        said = {s[0]: s[2] for s in looks.STYLES}
        self.assertIn('nobody a memory', said['story'])
        self.assertIn('one of you forgets', said['thick'])
        self.assertIn('each', said['master'].lower())

    def test_a_wrapped_lamp_is_no_light(self):
        w = world.World(chapter='ch05', seed=3, heroes=party.ready_party(4))
        w.scene = {'Id': next(iter(w.scenes)), 'Stage': 'pick', 'Said': []}
        w.lamp_light = lambda x, y: True
        w._start_fight({'Fight': 'third-gate'}, False, [], pour=False)
        self.assertIn('in the light', w.where())
        w.fight.wrapped = True
        self.assertNotIn('in the light', w.where())

    def test_the_sixth_door(self):
        """Gandor 12-23 08:31: three times the hit points, one damage more, a push of three squares; and L says when it goes out of the door."""
        self.assertEqual((fight.DOOR, fight.DoorFight.SHOVE_SQUARES), ((3.0, 2, 3), 3))
        w = world.World(chapter='ch10', seed=2, heroes=party.ready_party(9))
        w.scene = {'Id': next(iter(w.scenes)), 'Stage': 'pick', 'Said': []}
        w._start_fight({'Fight': 'sixth-door'}, False, [], pour=False)
        f = w.fight
        while not f.hero_turn():
            w.fight_do('end')
        first = f.standing('foe')[0]
        for k in f.standing('foe')[1:]:
            f.order.remove(k)
            del f.b.tokens[k]
        me = f.current()
        f.turn = f.order.index(me)
        for y, out in ((1, True), (3, True), (4, False)):
            f.tok(first).update(X=f.door[0], Y=y)
            f.tok(me).update(X=f.door[0], Y=y + 1)
            self.assertEqual(f.out_with(), out, y)


class BorrowedPaintings(unittest.TestCase):
    NAMELESS = ['the first dun', 'the second dun', 'clerk 1', 'clerk 2', 'clerk 3', 'owed dead 1', 'owed dead 7', 'ring dead 4', 'a livery dead 2', 'a door guard 3',
                "the king's servant", 'the undercroft guardian', 'the one out of the dark',
                'a walker with a jar', 'a walker with a bundle', 'a walker with letters', "a walker with a child's shoe"]

    def test_they_all_have_one_and_the_file_is_there(self):
        for k in self.NAMELESS:
            path, tint = stand.loan(k)
            self.assertTrue(path and os.path.exists(path.rstrip('~')), k)
            self.assertTrue(tint)

    def test_nobody_with_a_name_borrows(self):
        for k in ('gwilym', 'Viggo', 'Oswin', 'judith', 'the giant rat', 'Bellamy', 'the second rat'):
            self.assertEqual(stand.loan(k), (None, None), k)

    def test_two_side_by_side_are_not_the_same_picture(self):
        for name in ('owed dead %d', 'ring dead %d', 'clerk %d', 'a livery dead %d'):
            self.assertNotEqual(stand.loan(name % 1)[0], stand.loan(name % 2)[0])

    def test_a_painting_of_their_own_comes_first(self):
        src = open(os.path.join(HERE, 'view', 'play.py'), encoding='utf-8').read()
        self.assertIn("if not path and t['Side'] != 'ally':\n            path, tint = stand.loan(k)", src)

    def test_they_can_be_drawn(self):
        pygame.init()
        pygame.display.set_mode((64, 64))
        for k in self.NAMELESS:
            path, tint = stand.loan(k)
            img = stand.piece(path, play.figure(play.PLAIN), 120, None, 1.0, tint)[0]
            self.assertGreater(img.get_width(), 20)


if __name__ == '__main__':
    unittest.main()
