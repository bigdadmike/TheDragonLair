"""NetRunner N24 (2026-12-02), changed by N27 (Gandor 12-02 09:54): the HumanityWeekly hook. The Old Shelf marrow (wet-10):
"+1 humanity EACH DAY YOU RUN while it is installed, never above 100. Rest heals the days off; the marrow heals the
working days." Once a day, however many jobs that day."""
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import console, gear, jobs, world


def start(marrow=True, humanity=70):
    game, _ = console.start('michael', 7, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    state = game['State']
    state['Humanity'] = humanity
    state['Credits'] = 5000
    if marrow:
        gear.have(state)['wet-10'] = 1
    return game


def run_a_job(game):
    """Takes the first plain job and jacks straight out. Returns what was said."""
    n = next(i for i, j in enumerate(jobs.board(game), 1) if not j.get('Parts'))
    out = [str(l) for l in console.command(game, 'take %d' % n)]
    out += [str(l) for l in console.command(game, 'jackout')]
    while console.prompt(game) == 'choice':
        out += [str(l) for l in console.command(game, '1')]
    return out


class Marrow(unittest.TestCase):
    def test_a_day_you_run_gives_one_back(self):
        game = start()
        state = game['State']
        out = run_a_job(game)
        self.assertIn('The marrow takes the edge off the work. Humanity +1: 71 of 100.', out)
        self.assertIn('GearMarrowDay', state)

    def test_once_a_day_however_many_jobs(self):
        game = start()
        state = game['State']
        gear.run_day(state, game['Content'])
        self.assertEqual(int(state['Humanity']), 71)
        self.assertEqual(gear.run_day(state, game['Content']), [])
        self.assertEqual(int(state['Humanity']), 71, 'the same day: nothing more')
        state['Day'] = int(state['Day']) + 1
        gear.run_day(state, game['Content'])
        self.assertEqual(int(state['Humanity']), 72)

    def test_days_off_and_billing_days_give_nothing(self):
        game = start()
        state = game['State']
        for _ in range(8):
            world.new_day(state, game['Content'])
        self.assertEqual(int(state['Humanity']), 70, 'rest heals the days off, not the marrow')

    def test_never_above_one_hundred_and_quiet_there(self):
        game = start(humanity=100)
        self.assertEqual(gear.run_day(game['State'], game['Content']), [])
        game = start(humanity=99)
        gear.run_day(game['State'], game['Content'])
        self.assertEqual(int(game['State']['Humanity']), 100)

    def test_without_it_or_without_the_hook_nothing(self):
        game = start(marrow=False)
        self.assertEqual(gear.run_day(game['State'], game['Content']), [])
        game = start()
        gear.book(game['Content'])['HooksBuilt'].remove('HumanityWeekly')
        self.assertEqual(gear.run_day(game['State'], game['Content']), [])
        self.assertEqual(int(game['State']['Humanity']), 70)

    def test_its_words(self):
        game = start(marrow=False)
        c = game['Content']
        it = gear.item(c, 'wet-10')
        self.assertEqual(it['Reads'], 'integrity +2: always; humanity +1: every day you run, while it is in')
        self.assertNotIn('K6', it['Reads'])
        self.assertEqual([(r['Kind'], r['Key']) for r in gear.live_rows(c, it)], [('R', 'Integrity'), ('H', 'HumanityWeekly')])


if __name__ == '__main__':
    unittest.main()
