"""test_0118_beats.py - a line of story for each beat of a job. It rolls nothing and changes nothing but whose turn it is."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import beats, career, fight, game, rng  # noqa: E402


def life(seed=901, edge='runner'):
    c = career.new(seed)
    for v in ['go', 'thick', 'game', 'Mara', 'clinic', 'keep', edge]:
        assert career.answer(c, v)
    return game.new(c)


def every(w=None):
    w = beats.words() if w is None else w
    for k, v in w.items():
        if k == '_about':
            continue
        for x in (every(v) if isinstance(v, dict) else v):
            yield x


class EveryBeat(unittest.TestCase):
    def test_every_way_thing_and_price_has_its_line(self):
        for side, ways in (('in', game.WAYS_IN), ('out', game.WAYS_OUT)):
            for way, _ in ways:
                self.assertEqual({k: len(v) for k, v in beats.words()[side][way].items()}, {'clean': 6, 'loud': 4, 'hurt': 4}, way)
        for kind, (_, verbs, things) in game.KINDS.items():
            self.assertEqual({k: len(v) for k, v in beats.words()['missed'][kind].items()}, {'short': 4, 'loud': 4, 'hurt': 4})      # by hand: 'You are kicked, hard' five times in one life
            for thing in things:
                for verb in verbs:
                    self.assertEqual(beats.lines({'Text': game.job_words(verbs, verb, thing), 'Kind': kind}, 1, kind, 'clean')[0], thing)

    def test_every_round_of_a_fight_has_its_line(self):
        for way, _ in fight.WAYS:
            self.assertEqual({k: len(v) for k, v in beats.words()['fight'][way].items()}, {'crew': 5, 'alone': 4, 'miss': 4}, way)
        for way, _ in fight.OFF:
            self.assertEqual(len(beats.words()['fight'][way]['miss']), 4)
        st = life()
        said = set(every())
        fight.start(st, 'Free Clinics', 1, 'A sweep.')
        for _ in range(12):
            if not fight.on(st):
                break
            out, _r = fight.command(st, fight.options(st)[0][1])
            self.assertEqual(len([l for l in out if l in said]), 1, out)

    def test_how_they_are_written(self):
        said = list(every())
        self.assertEqual(len(said), len(set(said)))
        for l in said:
            self.assertNotIn('!', l)
            self.assertNotIn('\u2014', l)
            self.assertLessEqual(len(l), 100, l)
            self.assertTrue(l.endswith('.'), l)

    def test_not_the_same_line_twice_running_and_no_die_moves(self):
        st = life()
        job = {'Text': 'Open a vending wall', 'Kind': 'break in'}
        before = rng.state()
        got = [beats.line(st, job, 0, 'slip', 'clean') for _ in range(9)]
        self.assertTrue(all(a != b for a, b in zip(got, got[1:])))
        self.assertEqual(len(set(got)), 6)
        self.assertEqual(rng.state(), before)

    def test_a_job_tells_it_and_the_marks_are_as_they_were(self):
        st = life()
        st['Watch'] = 0
        take = next(c for _, c in game.board_options(st) if c.startswith('take:')) if hasattr(game, 'board_options') else None
        if take is None:
            game.command(st, 'board')
            take = next(c for _, c in game.options(st) if c.startswith('take:'))
        game.command(st, take)
        said = set(every())
        for _ in range(3):
            if st['Screen'] != 'job':
                break
            game.command(st, next(c for _, c in game.options(st) if c.startswith('beat:')))
            told = [l for l in st['Out'] if l in said]
            self.assertEqual(len(told), 1, st['Out'])

    def test_a_life_from_before_plays_on(self):
        st = copy.deepcopy(life())
        st.pop('BeatLines', None)
        self.assertTrue(beats.line(st, {'Text': 'Carry a hot drive', 'Kind': 'get away'}, 1, 'get away', 'clean'))


if __name__ == '__main__':
    unittest.main()
