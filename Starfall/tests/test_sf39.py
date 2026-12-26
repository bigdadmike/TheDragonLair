"""SF-39 (Doc; owner 15:20-15:22): the captain's log, the autopilot, booked passengers who say where they are going."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import captlog, game, rng, sector, tech  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at(name):
    st = game.load(FIX)
    st['Out'], st['Marks'], st['Sub'], st['Screen'] = [], 100000, '', 'port'
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    st['Ship']['Cargo'] = {}
    st['Ship']['Fuel'] = st['Ship']['MaxFuel'] = 6
    return st


def far(st, n):
    """A system n spans away with a port."""
    for s in st['Sector']['Systems']:
        r = captlog.route(st, s['Id'])
        if s['Pattern'] and r and len(r) == n:
            return s['Id']


class TheLog(unittest.TestCase):
    def test_the_log_is_on_the_port_menu_and_opens(self):
        st = at('Anchorhold')
        self.assertIn('sub:log', [c for _, c in game.options(st)])
        v = game.command(st, 'sub:log')
        self.assertTrue(any("CAPTAIN'S LOG" in t for t in v['Text']))

    def test_booked_passengers_say_where(self):
        st = at('Anchorhold')
        st['Booked'], st['BookedFor'] = 1, far(st, 1)
        e = captlog.entries(st)
        self.assertTrue(any('Passengers booked' in t and sector.get(st, st['BookedFor'])['Name'] in t for _, t, _, _ in e))
        self.assertTrue(any('board when you lift' in t for t in game.view(st)['Text']))   # booked here, still on the dock
        st['BookedAboard'] = True                                                        # carried from another port
        self.assertTrue(any('booked for' in t and 'No fare here' in t for t in game.view(st)['Text']))   # Gandor G11 s13 2

    def test_the_tutorials_two_leads_are_in_the_log(self):
        # Shakespeare 12-07 18:10: after Brandis, and after the ship speaks of the old claim. Only what a scene said.
        st = at('Saltmere')
        st['Flags'] = [x for x in st['Flags'] if x not in ('orrery-seen', 'lien-seen', 'lien-to-charter', 'brandis-copied', 'brandis-waiting', 'heard-shoal', 'old-lien-known')]
        lead = lambda: [(t, w, d) for kind, t, w, d in captlog.entries(st) if kind == 'LEADS']
        before = len(lead())
        st['Flags'].append('brandis-waiting')
        got = [x for x in lead() if 'charts by hand' in x[0]]
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0][1], 'S37')
        self.assertNotIn('Shoal', got[0][2])                       # she did not ask which corner
        st['Flags'].append('heard-shoal')
        self.assertIn('One corner of the Tail: the Shoal.', [x for x in lead() if 'charts by hand' in x[0]][0][2])
        st['Flags'].append('old-lien-known')
        claim = [x for x in lead() if 'old claim' in x[0]]
        self.assertEqual(sector.get(st, claim[0][1])['Name'], 'Anchorhold')
        self.assertEqual(len(lead()), before + 2)
        game.command(st, 'sub:log')
        self.assertTrue(any('old claim' in t for t in game.view(st)['Text']))
        st['Flags'] += ['orrery-seen', 'lien-seen']                # she has been: both close
        self.assertEqual([x for x in lead() if 'charts by hand' in x[0] or 'old claim' in x[0]], [])

    def test_every_page_opens_and_offers_a_course(self):
        st = at('Anchorhold')
        st['Mail'] = {'To': far(st, 2), 'Pay': 2000}
        e = captlog.entries(st)
        i = next(i for i, x in enumerate(e) if x[1].startswith('Charter mail'))
        game.command(st, 'sub:log')
        v = game.command(st, 'logsee:%d' % i)
        self.assertTrue(any('Charter mail' in t for t in v['Text']))
        self.assertTrue(any(o['Cmd'].startswith('auto:') for o in v['Options']))     # SF-43: every ship flies two spans

    def test_the_journal_keeps_the_voyage(self):
        st = at('Anchorhold')
        game.command(st, 'sub:chart')
        game.command(st, 'go:' + far(st, 1))
        self.assertTrue(st.get('Journal'))


class TheAutopilot(unittest.TestCase):
    def test_it_is_a_tier_one_ship_tech_and_the_long_one_needs_it(self):
        n = tech.node('autopilot')
        self.assertEqual((n['Branch'], n['Tier']), ('ship', 1))
        st = at('Anchorhold')
        st['Tech'] = {'Done': ['racks'], 'Fit': [], 'Project': None}
        self.assertFalse(tech.can_start(st, tech.node('autopilot2')))
        st['Tech']['Done'].append('autopilot')
        self.assertTrue(tech.can_start(st, tech.node('autopilot2')))

    def test_two_spans_by_herself(self):
        rng.init(7, 0)
        st = at('Anchorhold')
        st['Ship']['Balance'] = 0
        st['Flags'] += ['first-payment']
        goal = far(st, 2)
        self.assertEqual(captlog.reach_spans(st), 2)
        st['Mail'] = {'To': goal, 'Pay': 1}
        opts = captlog.course_options(st, goal)
        self.assertTrue(opts[0][1] == 'auto:' + goal)
        game.command(st, 'auto:' + goal)
        for _ in range(40):                           # whatever happens on the way, the captain answers it
            if not st.get('Auto') or st['Screen'] == 'over':
                break
            o = game.options(st)
            cmd = next((c for _, c in o if c == 'auto:resume'), o[0][1])
            game.command(st, cmd)
        self.assertTrue(st['At'] == goal or st['Screen'] == 'over' or st.get('Auto') is None)

    def test_never_more_than_its_spans(self):
        st = at('Anchorhold')
        g = far(st, 3)
        if g:
            o = captlog.course_options(st, g)
            self.assertIn('toward', o[0][0])


if __name__ == '__main__':
    unittest.main()


class WhyNot(unittest.TestCase):
    """SF-40 (owner 15:46): a full hold at the port that grows what you carry says why there is nothing to press."""
    def test_full_hold_of_the_local_good_says_why_and_where(self):
        st = at('Kettle')
        st['Flags'] += ['t7', 't11', 't13']
        st['Ship']['Cargo'] = {'provisions': st['Ship']['Holds']}
        v = game.command(st, 'sub:trade')
        txt = '\n'.join(v['Text'])
        self.assertIn('WHY NOT', txt)
        self.assertIn('does not buy provisions', txt)
        self.assertIn('hold is full', txt)
        self.assertIn('sub:chart', [o['Cmd'] for o in v['Options']])


class Manifest(unittest.TestCase):
    """SF-41 (owner 16:05): the hold in words."""
    def test_manifest_names_the_goods_the_price_paid_and_who_wants_them(self):
        st = at('Kettle')
        st['Ship']['Cargo'] = {'provisions': 8}
        st['Paid'] = {'provisions': 1797}
        from starfall import trade
        txt = '\n'.join(trade.manifest(st))
        self.assertIn('8 LOTS OF PROVISIONS', txt)
        self.assertIn('1,797', txt)
        self.assertIn('does not buy it', txt)
        self.assertIn('Wanted at:', txt)


class EveryDoorSaysWhy(unittest.TestCase):
    """SF-42 (owner 16:14, the shipper's board with a full hold): a screen with nothing but Back says why."""
    def test_full_hold_at_the_shipper(self):
        st = at('Saltmere')
        st['Flags'] += ['t7', 't11', 't13', 'first-payment']
        st['Ship']['Cargo'] = {'ore': st['Ship']['Holds']}
        st['Sub'] = 'freight'
        self.assertTrue(any('WHY NOT' in t and 'free lot' in t for t in game.view(st)['Text']))

    def test_research_away_from_a_research_world(self):
        st = at('Saltmere')
        st['Sub'] = 'tech'
        self.assertTrue(any('research world' in t for t in game.view(st)['Text']))


class WhereToGo(unittest.TestCase):
    """SF-43 (owner 16:20 at Kettle: dry tanks, a hold of ore, five Go Long buttons, no autopilot, no advice)."""
    def test_dry_tanks_offer_fuel_not_go_long(self):
        st = at('Kettle')
        st['Flags'] += ['t7', 't11', 't13']
        st['Ship']['Fuel'] = 0
        st['Ship']['Cargo'] = {'ore': 8}
        v = game.command(st, 'sub:chart')
        cmds = [o['Cmd'] for o in v['Options']]
        self.assertFalse([c for c in cmds if c.startswith('go:')])
        self.assertIn('sub:yard', cmds)
        self.assertTrue(any('Sell your ore HERE' in t for t in v['Text']))

    def test_every_ship_has_a_two_span_autopilot(self):
        st = at('Anchorhold')
        self.assertEqual(captlog.reach_spans(st), 2)
        v = game.command(st, 'sub:chart')
        self.assertIn('sub:autopick', [o['Cmd'] for o in v['Options']])
        v = game.command(st, 'sub:autopick')
        self.assertTrue(any(o['Cmd'].startswith('auto:') for o in v['Options']))


class Welcome(unittest.TestCase):
    """SF-45 (owner 17:02): a friendly first question, how you like to play; it shows on every check."""
    def test_three_styles_first_and_the_roll_says_so(self):
        st = game.new_game(5)
        v = game.view(st)
        self.assertEqual([o['Cmd'] for o in v['Options']], ['style:story', 'style:thick', 'style:master'])
        game.command(st, 'style:story')
        self.assertEqual(st['Difficulty'], 'story')
        self.assertEqual(st['Create']['Step'], 'dice', 'then the second question (NetRunner: roll your own dice)')
        game.command(st, 'dice:game')
        self.assertEqual(st['Create']['Step'], 'name')
        from starfall import core
        st['Out'] = []
        core.check(st, 'Pilot', 10, 'a test')
        self.assertTrue(any('story setting' in t for t in st['Out']))

    def test_old_paths_still_work(self):
        st = game.new_game(5)
        game.command(st, 'ready:0')
        self.assertEqual(st['Difficulty'], 'thick')


class BetterCrew(unittest.TestCase):
    """SF-46 (owner 17:44): with every cabin full, a better hand can take a berth in the same role."""
    def test_swap_when_full(self):
        st = at('Saltmere')
        st['Flags'] += ['t7', 't11', 't13', 'first-payment']
        game.command(st, 'sub:crew')
        while len(st['Ship']['Crew']) < st['Ship']['Cabins'] - 1:
            hires = [o['Cmd'] for o in game.view(st)['Options'] if o['Cmd'].startswith('hire:')]
            if not hires:
                break
            game.command(st, hires[-1])
        v = game.command(st, 'sub:crew')
        swaps = [o['Cmd'] for o in v['Options'] if o['Cmd'].startswith('swap:')]
        if swaps:
            n = len(st['Ship']['Crew'])
            game.command(st, swaps[0])
            self.assertEqual(len(st['Ship']['Crew']), n)
