"""The weather: seasons turn, climates hold, systems last a few days, a forecast comes true, and the road feels it."""
import unittest

from ashfall import chargen, game, rng, sky


def fresh(seed):
    rng.init(seed)
    ch = chargen.quick('changed', 'rover', 'pit', 'Ash', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start='hollow:square')
    chargen.add_item(ch, 'Water', 200)
    return st, ch


class TestSky(unittest.TestCase):
    def test_seasons_turn(self):
        names = [sky.season(d)[1] for d in (1, 31, 61, 91, 121)]
        self.assertEqual(names, ['the Thaw', 'High Sun', 'the Ashfall', 'the Long Dark', 'the Thaw'])

    def test_climates_hold(self):
        st, _ = fresh(3)
        seen = {'hot': set(), 'cold': set()}
        for day in range(1, 240):
            st['Day'] = day
            seen['hot'].add(sky.today(st, 'salt flats')[0])
            seen['cold'].add(sky.today(st, 'snowfields')[0])
        self.assertFalse(seen['hot'] & {'snow', 'blizzard', 'cold'})
        self.assertFalse(seen['cold'] & {'heat', 'scorch', 'rain'})
        self.assertTrue(seen['cold'] & {'snow', 'blizzard'})

    def test_ashfall_season_brings_ash(self):
        st, _ = fresh(4)
        kinds = []
        for day in range(61, 91):
            st['Day'] = day
            kinds.append(sky.today(st, 'ruins')[0])
        self.assertTrue({'ash', 'hotash'} & set(kinds))

    def test_weather_persists(self):
        st, _ = fresh(5)
        runs, last, n = [], None, 0
        for day in range(1, 120):
            st['Day'] = day
            k = sky.today(st, 'ruins')[0]
            n = n + 1 if k == last else 1
            last = k
            runs.append(n)
        self.assertGreater(max(runs), 1)

    def test_forecast_comes_true(self):
        hits = 0
        for seed in range(20):
            st, _ = fresh(100 + seed)
            st['Travel'] = {'To': 'hollow:square', 'Left': 5, 'Terrain': 'ruins', 'Seen': []}
            sky.today(st, 'ruins')
            st['Sky']['Left'] = 1
            lines = sky.forecast(st, 'ruins')
            if any('Tomorrow will bring' in l for l in lines):
                want = st['Sky'].get('Next')
                st['Day'] += 1
                sky.apply_next(st)
                self.assertEqual(st['Sky']['Kind'], want)
                hits += 1
        self.assertGreater(hits, 3)

    def test_road_days_are_never_fatal(self):
        st, ch = fresh(6)
        st['Travel'] = {'To': 'hollow:square', 'Left': 200, 'Terrain': 'snowfields', 'Seen': []}
        for _ in range(60):
            game.travel_day(st)
            self.assertGreaterEqual(ch['Hp']['cur'], 1)
            ch['Hp']['cur'] = ch['Hp']['max']
            st['Module'], st['Scene'] = 'road', 'day'


if __name__ == '__main__':
    unittest.main()


class TestStrangeLand(unittest.TestCase):
    def test_phenomena_never_fatal(self):
        st, ch = fresh(12)
        seen = 0
        for _ in range(300):
            lines = sky.phenomenon(st, 'glass hills')
            seen += bool(lines)
            self.assertGreaterEqual(ch['Hp']['cur'], 1)
            ch['Hp']['cur'] = ch['Hp']['max']
        self.assertGreater(seen, 30)

    def test_weather_station_and_calling(self):
        from ashfall import gm
        from tests.test_gm import whole
        st, ch = fresh(13)
        gm.site(st, 'x-', 'hollow:square', None, 'ruins', kind='weather station')
        whole(self, st)
        st['Flags'].append('weather-key')
        st['Module'], st['Scene'] = 'road', 'day'
        st['Travel'] = {'To': 'hollow:square', 'Left': 3, 'Terrain': 'ruins', 'Seen': []}
        cmds = [c for l, c in game.options(st)]
        self.assertIn('gm call rain', cmds)
        game.command(st, 'gm call rain')
        game.travel_day(st)
        self.assertEqual(st['Sky']['Kind'], 'rain')
