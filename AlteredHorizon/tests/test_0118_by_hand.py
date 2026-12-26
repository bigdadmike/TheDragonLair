"""test_0118_by_hand.py - what a street medic's first weeks turned up (Duet, 2026-12-22, for 0.1.18). Nothing here moves a die."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import career, city, echoes, fight, game, trouble  # noqa: E402


def life(seed=901):
    c = career.new(seed)
    for v in ['go', 'thick', 'game', 'Mara', 'clinic', 'keep', 'medic']:
        assert career.answer(c, v)
    return game.new(c)


class TheStreetAgain(unittest.TestCase):
    def test_in_full_once_a_mood_and_then_a_line(self):
        st = life()
        full = city.ARRIVE[st['City']['Districts'][3]['Mood']].split('{district}')[1][:30]
        game.command(st, 'go:3')
        self.assertIn(full, ' '.join(st['Out']))
        st['Watch'] = 0
        game.command(st, 'go:0')
        self.assertIn('still', ' '.join(st['Out']))                  # home was told in full on the first night
        st['Watch'] = 0
        game.command(st, 'go:3')
        self.assertNotIn(full, ' '.join(st['Out']))
        st['City']['Districts'][0]['Mood'] = 'flooded'               # a new mood is news
        st['Watch'] = 0
        game.command(st, 'go:0')
        self.assertIn('hand of water', ' '.join(st['Out']))

    def test_every_mood_has_a_short_line_and_the_gate_still_says_so(self):
        self.assertEqual(set(city.AGAIN), set(city.ARRIVE))
        d = {'Name': 'Ash', 'Mood': 'booming', 'Power': city.GATE_HOLDER}
        self.assertIn(city.GATE_LINE, city.arrive(d, True))
        for v in city.AGAIN.values():
            self.assertNotIn('!', v)

    def test_a_life_saved_before_this_opens(self):
        st = life()
        st.pop('Told')
        game.command(st, 'go:3')
        self.assertTrue(st['Out'])


class TheNightTurnsFirst(unittest.TestCase):
    def test_the_bill_is_said_before_the_fight(self):
        st = life()
        st.update(Night=7, Watch=2, Creds=900, Hurt=1, Screen='room')
        was = trouble.random.Random
        try:
            class Sure(was):
                def random(self):
                    return 0.0
            trouble.random.Random = Sure
            game.command(st, 'mend')
        finally:
            trouble.random.Random = was
        self.assertTrue(fight.on(st))
        say = '\n'.join(st['Out'])
        self.assertLess(say.index('Night 8, dusk'), say.index('A FIGHT'))
        self.assertLess(say.index('The bill:'), say.index('A FIGHT'))
        self.assertEqual((st['Night'], st['Watch'], st['Fight']['Back']), (8, 0, 'district'))


class NobodyTwice(unittest.TestCase):
    def test_three_openers_before_one_comes_round(self):
        st, d = life(), {'Name': 'Ash Reach', 'Mood': 'quiet', 'Power': 'the Night Markets', 'Danger': 1, 'Id': 6}
        p, trouble.P = trouble.P, 9
        try:
            seen = []
            for n in range(60):
                st['Night'] = n
                trouble.check(st, d, 1, [])
                seen.append(st.pop('Fight')['Trouble']['Open'])
        finally:
            trouble.P = p
        self.assertTrue(all(a != b for a, b in zip(seen, seen[1:])))
        self.assertEqual(set(seen), {0, 1, 2})


class WhatItIsWorth(unittest.TestCase):
    def test_the_cache_says_who_would_pay(self):
        st = life()
        eid = next(e['Id'] for e in echoes.all_data() if e['Power'] == 'the Night Markets') if isinstance(echoes.all_data(), list) else None
        eid = eid or next(e['Id'] for e in echoes.all_data()['Echoes'] if e['Power'] == 'the Night Markets')
        st['Echoes'] = {eid: 'held'}
        say = '\n'.join(echoes.lines(st))
        self.assertIn('ABOUT THE NIGHT MARKETS, spent once: the Free Clinics will pay for it (Static Harbor).', say)
        st['Echoes'] = {eid: 'spent'}
        self.assertNotIn('spent once', '\n'.join(echoes.lines(st)))

    def test_a_restore_does_not_say_bill(self):
        st, out = life(), []
        game.restore(st, 40, out, 'Went down.')
        self.assertIn('40 creds for the bed', out[0])
        self.assertNotIn('bill', out[0])


class SaidOutLoud(unittest.TestCase):
    def test_a_job_inside_a_sentence(self):
        self.assertEqual(game.job_name({'Text': 'A run on X. Copy the maintenance log. Yes, really.'}), 'A run on X. Copy the maintenance log')
        self.assertEqual(game.job_name({'Text': 'Open a vending wall'}), 'Open a vending wall')

    def test_the_street_says_a_number_as_a_word(self):
        for line in game.STREET:
            for n in range(1, 6):
                say = line.format(d='Ash', mood='quiet, too quiet', Mood='Quiet, too quiet', p='the Old Families', P='The Old Families',
                                  n=game.NUMBER[n], N=game.cap(game.NUMBER[n]), s='' if n == 1 else 's')
                self.assertFalse(any(ch.isdigit() for ch in say), say)
        self.assertIn('holds up {n} finger{s}.', ' '.join(game.STREET))

    def test_the_morning_of_the_bill_in_one_breath(self):
        for seed in range(40):
            st, out = life(seed), []
            for d in st['City']['Districts']:
                d['Mood'] = 'booming'
            game.change_moods(st, out)
            say = ' '.join(out)
            if 'too quiet' in say:
                self.assertNotIn('nobody likes it,', say)


class NoStreetTwice(unittest.TestCase):
    def test_a_new_city_has_no_street_she_knows(self):
        clashed = 0
        for seed in range(60):
            st = life(seed)
            mine = {d['Name'] for d in st['City']['Districts']}
            plain = city.other_city(st['City'], avoid={st['City']['Name']})
            new = game.new_city(st)
            clashed += bool(mine & {d['Name'] for d in plain['Districts']})
            names = [d['Name'] for d in new['Districts']]
            self.assertFalse(mine & set(names))
            self.assertEqual(len(set(names)), 8)
            self.assertEqual([(d['Power'], d['Danger'], d['Links'], d['Name'].split()[-1]) for d in new['Districts']],
                             [(d['Power'], d['Danger'], d['Links'], d['Name'].split()[-1]) for d in plain['Districts']])
        self.assertGreater(clashed, 5)


class PagesThatHoldALongLife(unittest.TestCase):
    def setUp(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'view'))
        import pygame
        import play
        pygame.init()
        self.pg = pygame
        self.v = play.View(pygame.Surface((play.W, play.H)))
        self.v.st = life()
        self.v.c = self.v.st['C']

    def press(self, k):
        self.v.key(self.pg.event.Event(self.pg.KEYDOWN, key=k, unicode=''))
        self.v.draw() if self.pg.display.get_surface() else self.v.paint()

    def test_the_cache_opens_as_a_page_at_its_first_line_and_goes_down(self):
        ids = [e['Id'] for e in (echoes.all_data() if isinstance(echoes.all_data(), list) else echoes.all_data()['Echoes'])][:40]
        self.v.st['Echoes'] = {i: 'held' for i in ids}
        self.v.st['Screen'] = 'room'
        self.v.do('cache')
        self.assertTrue(self.v.said_open)
        top = self.v.said_page()[2][0][0]
        self.assertTrue(top.startswith('THE CACHE: 40 held'))
        self.assertTrue(self.v.said_more)
        self.press(self.pg.K_DOWN)
        self.assertNotEqual(self.v.said_page()[2][0][0], top)
        self.press(self.pg.K_END)
        last = self.v.said_lines(__import__('play').W - 210)[-1][0]
        self.assertEqual(self.v.said_page()[2][-1][0], last)
        self.press(self.pg.K_SPACE)
        self.assertFalse(self.v.said_open)

    def test_a_long_life_can_be_read_from_its_first_night(self):
        self.v.st['Life'] = ['Night %d. Something happened.' % n for n in range(1, 90)]
        self.press(self.pg.K_l)
        self.assertEqual(self.v.back_by, 0)
        self.press(self.pg.K_HOME)
        far = self.v.back_by
        self.assertGreater(far, 60)
        self.press(self.pg.K_DOWN)
        self.assertEqual(self.v.back_by, far - 1)


class HerOwnHands(unittest.TestCase):
    """Gandor, 2026-12-23 00:54: a street medic mends herself for half. The work is hers, the supplies are not free."""
    def test_twenty_for_her_and_forty_for_everybody_else(self):
        for edge, cost, says in (('medic', 20, 'Mend yourself. (20 creds'), ('runner', 40, 'See the street medic. (40 creds')):
            st = life()
            st['C']['Edge'] = edge
            st.update(Hurt=2, Creds=100, Watch=0, Screen='room')
            self.assertTrue([t for t, c in game.options(st) if c == 'mend' and t.startswith(says)], game.options(st))
            game.command(st, 'mend')
            self.assertEqual((st['Hurt'], st['Creds']), (0, 100 - cost))

    def test_with_too_little_she_is_told(self):
        st = life()
        st.update(Hurt=1, Creds=19, Watch=0, Screen='room')
        self.assertIn(('Mending yourself takes 20 creds of supplies and you have 19.', 'no'), game.options(st))
        game.command(st, 'mend')
        self.assertEqual((st['Hurt'], st['Creds']), (1, 19))


if __name__ == '__main__':
    unittest.main()
