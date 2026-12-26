"""0.15.7 (GEM-373): one test for each "Done when" on the cards GEM-500 to GEM-505, and for the quick wins that went with them."""
import copy
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from starfall import captlog, commissions, core, game, rng, sector, ship as shipmod, shipfight, shocks, specialty, systems, tech, trade  # noqa: E402
from tools import oddscheck  # noqa: E402

FIX = os.path.join(ROOT, 'tests', 'fixtures', 'sf_saltmere_day16.json')
try:
    import tkinter as tk
    _root = tk._default_root or tk.Tk()
    _root.withdraw()
except Exception:
    _root = None


def load():
    s = game.load(FIX)
    s['Difficulty'] = 'thick'
    return s


def cmds(s):
    return [o['Cmd'] for o in game.view(s)['Options']]


def label(s, c):
    return next((o['Text'] for o in game.view(s)['Options'] if o['Cmd'] == c), None)


def put(s, sid):
    """Down at this world, nothing waiting."""
    s['At'], s['Screen'], s['Sub'], s['Job'] = sid, 'port', '', None
    for k in ('Scene', 'Fight', 'Boarding', 'Wreck'):
        s.pop(k, None)
    return sector.here(s)


class GEM501_NoDeadEnds(unittest.TestCase):
    def test_every_world_with_no_port_has_a_way_on(self):
        base = load()
        bare = [x for x in base['Sector']['Systems'] if not x.get('Pattern')]
        self.assertGreater(len(bare), 2)
        for x in bare:
            for hurt in ('drive', 'dry', 'both'):
                s = copy.deepcopy(base)
                put(s, x['Id'])
                if hurt != 'dry':
                    s['Ship'].setdefault('Systems', {})['drive'] = systems.DOWN
                if hurt != 'drive':
                    s['Ship']['Fuel'] = 0
                can = cmds(s)
                if hurt == 'dry' and x.get('Gas'):
                    self.assertTrue(any(c.startswith('skim') for c in can), (x['Name'], can))
                    continue
                self.assertIn('tow', can, (x['Name'], hurt))
                game.command(s, 'tow')
                here = sector.here(s)
                self.assertTrue(here.get('Pattern'), 'the tug leaves you at a port')
                self.assertFalse(systems.drive_down(s['Ship']) and s['Ship']['Fuel'] < 1 and not cmds(s))
                self.assertTrue(cmds(s))

    def test_a_hurt_drive_says_what_the_next_hit_does(self):
        s = load()
        s['Ship'].setdefault('Systems', {})['drive'] = systems.DAMAGED
        self.assertTrue('One more hit to the drive' in systems.lines(s['Ship']))


class GEM502_Money(unittest.TestCase):
    def test_selling_first_on_a_haggle_makes_nothing(self):
        for x in load()['Sector']['Systems']:
            if x.get('Pattern') not in ('hub', 'market', 'depot'):
                continue
            s = load()
            here = put(s, x['Id'])
            g = next((g for g in trade.GOODS if trade.sells(here, g) and trade.buys(here, g)), None)
            if g is None or shocks.shut(here):
                continue
            s['Marks'], s['Ship']['Cargo'] = 500000, {g: 4}
            s['Haggle'], s['HaggleWay'] = {g: 15}, {}
            before = None
            for _ in range(10):
                n = min(4, trade.can_sell(s, here, g))
                if n <= 0:
                    break
                trade.sell(s, here, g, n)
                k = min(n, trade.can_buy(s, here, g))
                trade.buy(s, here, g, k)
                if before is None:
                    before = s['Marks'] + 0
                self.assertLessEqual(s['Marks'], before, (x['Name'], g))
                if k < n:
                    break

    def yard(self):
        s = load()
        s['Marks'] = 30000000
        for x in s['Sector']['Systems']:
            if x.get('Pattern') == 'yard':
                put(s, x['Id'])
                s['Sub'] = 'hulls'
                if any(c.startswith('hull:') for c in cmds(s)):
                    return s
        self.skipTest('no yard sells hulls in this sector')

    def test_a_ship_trade_carries_everything_or_changes_nothing(self):
        s = self.yard()
        ship = s['Ship']
        ship['Cargo'], ship['Spares'], ship['Settlers'], ship['Bench'] = {'ore': 2}, 3, 10, True
        ship['Holds'] -= 1
        ship['Spec'] = [{'Id': 'raremetals', 'Paid': 20000}]
        s['Tech'] = dict(s.get('Tech') or {}, Done=['racks'], Fit=[], Project=None)
        did = refused = 0
        for h in core.by_file('ships.json')['Hulls']:
            t = copy.deepcopy(s)
            before = copy.deepcopy(t['Ship'])
            hid = 'hull:' + h['Id']
            if game.hull_wont_fit(t, h):
                refused += 1
                self.assertNotIn(hid, cmds(t))
                self.assertFalse(game._trade_hull(t, h['Id']))
                self.assertEqual(t['Ship'], before, 'a refused trade changes nothing')
                continue
            if hid not in cmds(t):
                continue
            game.command(t, hid)
            did += 1
            new = t['Ship']
            for k in ('Cargo', 'Spares', 'Settlers', 'Spec', 'Bench', 'Sealed'):
                self.assertEqual(new.get(k), before.get(k), (h['Id'], k))
            self.assertLessEqual(trade.used_holds(t), new['Holds'])
        self.assertGreater(did, 0)

    def test_new_paper_on_a_paid_off_ship_is_billed_once(self):
        s = load()
        s['Ship']['Balance'], s['Marks'], s['Day'] = 0, 200000, 600
        shipmod.idle_paper(s)
        self.assertGreaterEqual(s['Due'], 600)
        s['Ship']['Balance'], s['Ship']['Payment'] = 40000, 800
        s['Day'] = s['Due']
        self.assertGreaterEqual(s['Due'], 628, 'a full cycle out')
        s['Day'], s['PaperFalls'] = s['Due'] + 1, 9            # past the grace
        self.assertEqual(shipmod.owed(s)[1], 800)

    def test_a_robbed_courier_loses_the_cargo_whole_bonus(self):
        s = load()
        s['Job'] = {'Kind': 'courier', 'Hard': ['cargo']}
        shipmod.cargo_touched(s)
        self.assertTrue(s['Job']['CargoLost'])

    def test_a_fever_port_buys_medicine(self):
        s = load()
        n = 0
        for x in s['Sector']['Systems']:
            if x.get('Pattern') and not specialty.at_source(x, 'medicine') and not specialty.never_here(x, 'medicine'):
                x['Shock'] = {'Kind': 'plague', 'Good': 'medicine', 'From': 1, 'Until': 99}
                self.assertIsNotNone(specialty.sell_pct(x, 'medicine'), x['Name'])
                n += 1
        self.assertGreater(n, 10)


class GEM505_StoryAndOdds(unittest.TestCase):
    def test_no_story_starts_again_after_any_ending(self):
        for end in ('ending-paid-off', 'ending-signed-on', 'ending-paper-called', 'ending-sent-long'):
            s = load()
            s['Flags'] += ['ending', end]
            for day in range(300, 361):
                s['Day'] = day
                for x in s['Sector']['Systems'][::5]:
                    s['At'] = x['Id']
                    for f in (game._patron_port, game._story_port, game._lien_fire):
                        self.assertFalse(f(s), (end, f.__name__, x['Name'], day))
                    for f in (game._patron_arrive, game._turn_fire, game._boat_fire):
                        self.assertFalse(f(s, x), (end, f.__name__, x['Name'], day))
                    self.assertFalse(game.letters(s))

    def test_the_patrons_next_step_is_always_in_the_log(self):
        for have in (['counted-sorrow'], ['letters-list'], ['letters-list', 'letters-first'], ['chain-trust'], ['chain-trust', 'pat-t2'],
                     ['chain-trust', 'pat-t2', 'pat-t3'], ['chain-wake'], ['wake-3']):
            s = load()
            s['Flags'] += have
            self.assertTrue(captlog._patron_steps(s), have)

    def test_the_odds_on_the_button_are_the_odds_of_the_roll(self):
        for style in ('story', 'thick', 'master'):
            seen, bad = oddscheck.sweep(style, 4, each=3)
            self.assertGreater(sum(seen.values()), 5)
            self.assertEqual(bad, [], style)

    def test_breaking_off_all_four_hundred_pairs(self):
        s = load()
        shipfight.start(s, [shipfight.make_foe('raider', 'LL', 'X')], band='long')
        shown = int(label(s, 'run').split('%')[0].split()[-1])
        keep, won = rng.randint, 0
        try:
            for a in range(1, 21):
                for b in range(1, 21):
                    t, q = copy.deepcopy(s), [a, b]
                    rng.init(1)
                    rng.randint = lambda x, y: q.pop(0) if q and (x, y) == (1, 20) else keep(x, y)
                    game.command(t, 'run')
                    rng.randint = keep
                    won += (t.get('Fight') or {}).get('Run', 0) > 0
        finally:
            rng.randint = keep
        self.assertAlmostEqual(won / 4.0, shown, delta=1)


class Store(object):
    """A pretend localStorage."""
    def __init__(self):
        self.d = {}

    def ok(self):
        return True

    def get(self, k):
        return json.loads(self.d[k]) if k in self.d else None

    def put(self, k, v):
        self.d[k] = json.dumps(v)


class GEM500_Saves(unittest.TestCase):
    def test_the_browser_keeps_each_files_own_time(self):
        sys.path.insert(0, os.path.join(ROOT, 'web'))
        import webfiles
        store, a, b = Store(), tempfile.mkdtemp(), tempfile.mkdtemp()
        keep, webfiles.websave = webfiles.websave, store
        try:
            now = time.time()
            for n, age in (('captain.json', 10), ('prefs.json', 5), ('slot-1.json', 9000), ('slot-9.json', 90000)):
                p = os.path.join(a, n)
                with open(p, 'w') as h:
                    h.write('{}')
                os.utime(p, (now - age, now - age))
            webfiles.keep('t', a, every=0)
            webfiles.restore('t', b)
            for n in os.listdir(a):
                self.assertAlmostEqual(os.path.getmtime(os.path.join(a, n)), os.path.getmtime(os.path.join(b, n)), delta=0.01)
            store.put('files:t', {'captain.json': '{"old": 1}'})             # a page from before 0.15.7 kept the text alone
            self.assertEqual(webfiles.restore('t', b), 1)
            with open(os.path.join(b, 'captain.json')) as h:
                self.assertEqual(json.load(h), {'old': 1})
        finally:
            webfiles.websave = keep
            shutil.rmtree(a)
            shutil.rmtree(b)


@unittest.skipIf(_root is None, 'no display')
class Window(unittest.TestCase):
    def setUp(self):
        from starfall import ui
        self.ui, self.dir = ui, tempfile.mkdtemp()
        self._save, ui.SAVE = ui.SAVE, os.path.join(self.dir, 'captain.json')
        self._prefs, ui.PREFS = ui.PREFS, os.path.join(self.dir, 'prefs.json')
        self._dog, ui.App._watchdog = ui.App._watchdog, lambda app, root: None
        self.top = tk.Toplevel(_root)
        self.app = ui.App(self.top)
        self.app.play_cut = lambda *a, **k: None
        self.app.prefs.update({'Sound': False, 'Reader': False, 'Cuts': False})

    def tearDown(self):
        self.ui.SAVE, self.ui.PREFS, self.ui.App._watchdog = self._save, self._prefs, self._dog
        self.top.destroy()
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_settings_are_not_a_captain(self):
        self.app._save_prefs()
        self.assertTrue(os.path.exists(self.ui.PREFS))
        self.assertEqual(self.ui.save_files(), [])

    def test_new_and_a_landing_keep_the_old_captain(self):
        old = load()
        self.app.state = old
        self.app.show(game.view(old))
        self.app.save(quiet=True)
        self.app.new()
        s = load()
        s['Seed'], s['Pc']['Name'] = 991, 'Somebody Else'
        self.app.state = s
        self.app.save(quiet=True)
        names = [game.peek(p)['Pc']['Name'] for p in self.ui.save_files()]
        self.assertIn(old['Pc']['Name'], names)
        self.assertIn('Somebody Else', names)

    def test_the_captain_before_can_be_opened_and_neither_is_lost(self):
        old = load()
        self.app.state = old
        self.app.new()
        s = load()
        s['Seed'], s['Pc']['Name'] = 991, 'Somebody Else'
        self.app.state = s
        self.app.save(quiet=True)
        self.app.load(self.ui.before_path())
        self.assertEqual(self.app.state['Pc']['Name'], old['Pc']['Name'])
        self.app.save(quiet=True)
        names = sorted(game.peek(p)['Pc']['Name'] for p in self.ui.save_files())
        self.assertEqual(names, sorted([old['Pc']['Name'], 'Somebody Else']))

    def test_every_landing_is_saved(self):
        s = load()
        self.app.state = s
        self.app.show(game.view(s))
        for n in range(1, 4):
            s['LandDay'] = 40 + n
            self.app.do('sub:trade')
            self.app.do('sub:')
            self.assertEqual(game.peek(self.ui.SAVE)['LandDay'], 40 + n)

    def test_the_story_fits_at_the_three_sizes(self):
        self.top.deiconify()
        for w, h in ((1280, 800), (1366, 768), (1920, 1080)):
            self.top.state('normal')
            self.top.geometry('%dx%d+0+0' % (w, h))
            self.top.update()
            s = load()
            self.app.state = s
            self.app.show(game.view(s), fresh=True)
            self.top.update()
            self.assertGreaterEqual(self.app.text.winfo_height(), 150, ('port', w, h))
            for sub in ('trade', 'yard', 'crew', 'hall', 'chart', 'sheet'):
                if 'sub:' + sub in cmds(s):
                    self.app.do('sub:' + sub)
                    self.top.update()
                    self.assertGreaterEqual(self.app.text.winfo_height(), 100, (sub, w, h))
                    self.app.do('sub:')
            shipfight.start(s, [shipfight.make_foe('raider', 'LL', 'X'), shipfight.make_foe('raider', 'LL', 'Y')], band='medium')
            self.app.show(game.view(s))
            self.app.do('fire')
            self.top.update()
            self.assertGreaterEqual(self.app.text.winfo_height(), 220, ('fight', w, h))
            self.assertGreaterEqual(self.app.battle.winfo_height(), 200, ('both ships', w, h))
            self.assertFalse(self.app.map.winfo_ismapped(), 'no star chart in a fight')

    def test_a_tab_keeps_the_story_on_screen(self):
        s = load()
        self.app.state = s
        self.app.show(game.view(s), fresh=True)
        was = self.app.text.get('1.0', 'end')
        self.app._pick_opt_tab('Travel')
        self.assertEqual(self.app.text.get('1.0', 'end'), was)


class Pgtk(unittest.TestCase):
    def test_five_hundred_clicks_leave_nothing_behind(self):
        try:
            importlib.import_module('pygame')
        except Exception:
            self.skipTest('no pygame here')
        code = ("import sys,time;sys.path[:0]=['web','.'];import pgtk;pgtk.install();import tkinter as tk\n"
                "r=tk.Tk();f=tk.Frame(r);f.pack()\n"
                "def go():\n for w in list(f.winfo_children()): w.destroy()\n [tk.Label(f,text=str(i)).pack(side='left') for i in range(20)]\n pgtk.step()\n"
                "t=time.time();[go() for _ in range(100)];a=time.time()-t\nfor _ in range(300): go()\n"
                "t=time.time();[go() for _ in range(100)];b=time.time()-t\nprint(len(f._packlist()),a,b)")
        out = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True,
                             env=dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')).stdout.split()
        self.assertEqual(int(out[-3]), 20)
        self.assertLess(float(out[-1]), float(out[-2]) * 2 + 0.2)


if __name__ == '__main__':
    unittest.main()
