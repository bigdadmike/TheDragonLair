"""SH2-29/30 (Doc acting for NetRunner, 12-02): HotScan, HotHide, FirstNoise, Guesses, AutoJackOut, StopPass."""
import unittest

from splithorizon import console, dice, gear, run as run_module, trade


def game():
    g, _ = console.start('Wren', 31, background='tinker', role='decker')
    for _ in range(30):
        o = console.command(g, 'look') or []
        if o and 'Answer' in o[0]:
            console.command(g, '1')
            continue
        break
    return g


class Hooks(unittest.TestCase):
    def test_quiet_hands_and_the_relay_ride_into_the_run(self):
        g = game()
        gear.have(g['State']).update({'cyb-09': 1, 'cyb-07': 1})
        out = '\n'.join(console.command(g, 'take 1'))
        self.assertIn('first program in here makes 1 less alarm', out)
        run = g['Run']
        self.assertEqual(run_module._program_noise(run, {'Noise': 3}), 2)
        self.assertEqual(run_module._program_noise(run, {'Noise': 3}), 3, 'only the first program')
        run['Integrity'] = 3
        run_module._damage(run, 5)
        self.assertEqual((run['Status'], run['Integrity']), ('jackedout', 1))

    def test_the_blank_id_card_passes_one_stop_and_is_spent(self):
        g = game()
        st, c = g['State'], g['Content']
        gear.have(st)['con-08'] = 1
        good = next(x for x in trade.rules(c)['Commodities'] if x.get('Illegal'))
        old = dice.passed
        dice.passed = lambda *a, **k: True
        try:
            out = '\n'.join(str(x) for x in trade._maybe_stop(st, c, trade.site(c, 1), good, 1, 100))
        finally:
            dice.passed = old
        self.assertIn('The officer waves you on', out)
        self.assertNotIn('con-08', gear.have(st))

    def test_the_primer_adds_a_guess(self):
        base = run_module.new_puzzle({'Id': 'x', 'Name': 'x', 'Strength': 3}, {'Name': 'i', 'Strength': 3}, 'n2', 0)
        more = run_module.new_puzzle({'Id': 'x', 'Name': 'x', 'Strength': 3}, {'Name': 'i', 'Strength': 3}, 'n2', 1)
        self.assertEqual(more['GuessesMax'], base['GuessesMax'] + 1)


if __name__ == '__main__':
    unittest.main()
