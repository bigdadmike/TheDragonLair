"""0.1.11 (GEM-695): a reason to leave home. Gandor's pay, moods, seller and the board's line; Shakespeare's ending. They fail on 0.1.10."""
import copy
import json
import os
import random
import shutil
import sys
import tempfile
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, 'view'), os.path.join(ROOT, 'tests'), os.path.join(ROOT, 'tools')):
    sys.path.insert(0, p)
from altered import city, ending, game, netrun, rng, saves, shop, skills, system  # noqa: E402
import bot  # noqa: E402
import test_netrun as N  # noqa: E402

import pygame  # noqa: E402
import play  # noqa: E402

pygame.init()                                            # so that this file runs by itself too

PASSING = ('booming', 'quiet - too quiet')


def at(danger=2, creds=5000 - 1, seed=7, mood='festive', **kw):
    st = N.city(seed, danger=danger, mood=mood, **kw)
    st['Creds'] = creds
    game.command(st, 'board')
    return st


def cmds(st):
    return [c for _, c in game.options(st)]


class ThePay(unittest.TestCase):
    def test_danger_pays_what_gandor_ruled(self):
        d = {'Mood': 'festive'}
        self.assertEqual([game.pay_for(d, t) for t in range(1, 6)], [100, 150, 250, 380, 540])
        self.assertEqual([game.pay_for({'Mood': 'booming'}, t) for t in range(1, 6)], [125, 187, 312, 475, 675])
        self.assertEqual([game.pay_for({'Mood': 'starving'}, t) for t in range(1, 6)], [75, 112, 187, 285, 405])
        self.assertEqual([game.pay_for({'Mood': 'quiet - too quiet'}, t) for t in range(1, 6)], [200, 300, 500, 760, 1080])

    def test_a_run_is_three_times_the_job(self):
        for danger, pay in ((2, 450), (3, 750), (4, 1140), (5, 1620)):
            self.assertEqual(N.run_job(at(danger))['Pay'], pay)


class TheCityChangesItsMind(unittest.TestCase):
    def moods(self, st):
        return [d['Mood'] for d in st['City']['Districts']]

    def test_three_move_every_one_that_pays_most_among_them_and_never_to_what_it_was(self):
        r = random.Random(1)
        for i in range(400):
            st = game.new(N.person(i))
            for d in st['City']['Districts']:
                d['Mood'] = r.choice(city.MOODS)
            st['Night'], was = 8 + 7 * r.randrange(5), self.moods(st)
            game.change_moods(st, [])
            now = self.moods(st)
            moved = [k for k in range(len(was)) if was[k] != now[k]]
            must = [k for k in range(len(was)) if was[k] in PASSING]
            self.assertEqual(len(moved), max(3, len(must)))
            self.assertTrue(set(must) <= set(moved))

    def test_only_on_the_morning_of_a_bill_and_no_other_dice_move(self):
        st = game.new(N.person(3))
        for night in range(2, 23):
            st['Creds'], was, dice = 900, self.moods(st), rng.state()
            out = []
            game.new_night(st, out)
            self.assertEqual(self.moods(st) != was, (night - 1) % 7 == 0, night)
            self.assertEqual(sum(any(m in l for m in shop.words('bill_morning', 'mood').values()) for l in out), int((night - 1) % 7 == 0))
            self.assertEqual(rng.state(), dice)

    def test_the_same_life_gets_the_same_change(self):
        a, b = game.new(N.person(9)), game.new(N.person(9))
        a['Night'] = b['Night'] = 15
        game.change_moods(a, []), game.change_moods(b, [])
        self.assertEqual(self.moods(a), self.moods(b))

    def test_one_line_names_every_place_that_changed_and_how(self):
        lines, four = set(), 0
        for seed in range(160):
            st = game.new(N.person(seed))
            if seed % 5 == 0:
                for d in st['City']['Districts'][:5]:
                    d['Mood'] = 'booming'                                      # more than three have to go
            st['Night'], was, out = 8, self.moods(st), []
            game.change_moods(st, out)
            self.assertEqual(len(out), 1)
            out = [out[0].replace('has gone too quiet', 'has gone quiet, and nobody likes it')]      # 0.1.18: said shorter in a list with commas
            for d, m in zip(st['City']['Districts'], was):
                named = any('%s %s' % (d['Name'], shop.words('bill_morning', w)[d['Mood']]) in out[0] for w in ('mood', 'mood_again'))
                self.assertEqual(named, d['Mood'] != m)
            four += out[0].count(' And ') > 0
            self.assertNotRegex(out[0], r'[{}!]')
            lines.add(out[0][:14])
        self.assertEqual((len(lines) >= 4, four >= 32), (True, True))
        st, said = game.new(N.person(3)), []
        for night in (8, 15, 22, 29):
            st['Night'] = night
            game.change_moods(st, said)
        self.assertEqual(len({l[:14] for l in said}), 4)                          # four weeks, four ways of saying it

    def test_the_map_repaints_when_a_mood_changes(self):
        import tiles
        v = play.View(pygame.display.set_mode((1040, 760)), seed=7)
        v.st = game.new(N.person(7))
        v.paint()
        key = tiles._GROUND['key']
        game.here(v.st)['Mood'] = 'flooded' if game.here(v.st)['Mood'] != 'flooded' else 'festive'
        v.paint()
        self.assertNotEqual(tiles._GROUND['key'], key)


class TheSeller(unittest.TestCase):
    def table(self, st):
        return {p['Name'] for p in shop.stock(st, game.here(st))}

    def test_what_is_on_the_table_goes_by_danger(self):
        one = {'ChainSnapper', 'NightRow', 'LighthouseBeam', 'DummyCrew', 'MudDrag', 'TarWrap', 'DockMule', 'SiltSlide'}
        two = one | {'Bollard', 'FogBank', 'Theodolite', 'GhostShift', 'Backwash', 'HullPlate'}
        want = {1: set(), 2: one, 3: two, 4: two | {'QuietCrowbar', 'Stormwall'}, 5: two | {'QuietCrowbar', 'Stormwall'}}
        for danger in range(1, 6):
            st = at(danger)
            self.assertEqual(self.table(st), want[danger])
            self.assertEqual('shop' in cmds(st), danger > 1)

    def test_a_safe_street_says_why_nobody_sells_there(self):
        o = [x for x in game.options(at(1)) if 'sells programs' in x[0]]
        self.assertEqual([c for _, c in o], ['no'])

    def test_she_takes_it_up_reads_the_price_and_may_put_it_down(self):
        st = at(4)
        out = game.command(st, 'shop')
        self.assertIn('three trays', out[0])
        game.command(st, 'look:brk-2')
        self.assertEqual(game.options(st), [('Buy ChainSnapper, 200 creds. You will have 4799.', 'buy:brk-2'), ('Leave it for tonight.', 'back')])
        game.command(st, 'back')
        self.assertEqual((st['Screen'], st['Creds']), ('shop', 4999))
        st['Creds'] = 150
        game.command(st, 'look:brk-2')
        self.assertEqual(cmds(st), ['no', 'back'])
        self.assertIn('you have 150. WHY NOT', game.options(st)[0][0])

    def test_when_all_is_hers_she_says_so(self):
        st = at(4)
        st['Programs'] = list(netrun.STARTER) + list(shop.PRICES)
        self.assertIn("That's the lot", game.command(st, 'shop')[0])
        self.assertEqual(cmds(st), ['deck', 'back'])

    def test_the_prices(self):
        want = {'ChainSnapper': 200, 'Bollard': 600, 'QuietCrowbar': 600, 'Stormwall': 1600, 'NightRow': 250, 'FogBank': 700, 'LighthouseBeam': 150,
                'Theodolite': 450, 'DummyCrew': 150, 'GhostShift': 500, 'MudDrag': 150, 'Backwash': 400, 'TarWrap': 150, 'HullPlate': 400, 'DockMule': 100, 'SiltSlide': 50}
        self.assertEqual({shop.by_id(p)['Name']: n for p, n in shop.PRICES.items()}, want)          # no LogRake, no Pager

    def test_buying_costs_creds_and_no_time_and_it_is_not_sold_twice(self):
        st = at(3)
        game.command(st, 'shop')
        night, watch, dice = st['Night'], st['Watch'], rng.state()
        game.command(st, 'buy:brk-2')
        self.assertEqual((st['Creds'], st['Night'], st['Watch'], rng.state()), (4799, night, watch, dice))
        self.assertIn('brk-2', st['Programs'])
        self.assertNotIn('look:brk-2', cmds(st))
        game.command(st, 'buy:brk-2')
        self.assertEqual((st['Creds'], st['Programs'].count('brk-2')), (4799, 1))

    def test_nothing_is_sold_to_empty_pockets_or_from_the_wrong_street(self):
        st = at(3, creds=199)
        game.command(st, 'shop')
        game.command(st, 'look:brk-2')
        self.assertNotIn('buy:brk-2', cmds(st))
        for pid in ('brk-2', 'brk-5', 'utl-2', 'utl-3', 'brk-1', 'nonsense'):
            game.command(st, 'buy:' + pid)
        self.assertEqual((st['Creds'], len(netrun.owned(st))), (199, 2))
        st = at(2)
        game.command(st, 'buy:brk-2')                                        # not at the table
        self.assertEqual(st['Creds'], 4999)

    def test_the_back_ways(self):
        st = at(3)
        game.command(st, 'shop'), game.command(st, 'buy:utl-1'), game.command(st, 'deck')
        self.assertEqual(st['Screen'], 'deck')
        for want in ('shop', 'board', 'district'):
            game.command(st, 'back')
            self.assertEqual(st['Screen'], want)

    def test_never_more_than_nine_lines_and_every_program_can_be_reached(self):
        st = at(5)
        game.command(st, 'shop')
        game.command(st, 'buy:utl-1')
        seen = set()
        for _ in range(5):
            self.assertLessEqual(len(game.options(st)), 9)
            seen |= {c for c in cmds(st) if c.startswith('look:')}
            if 'page:more' in cmds(st):
                game.command(st, 'page:more')
        self.assertEqual(len(seen), 15)


class TheDeck(unittest.TestCase):
    def test_it_holds_four_whatever_is_pressed(self):
        r = random.Random(4)
        for seed in range(30):
            st = at(5)
            st['Programs'] = [p['Id'] for p in netrun.programs() if p['Id'] in shop.PRICES or p['Id'] in netrun.STARTER]
            game.command(st, 'deck')
            for _ in range(60):
                game.command(st, r.choice([c for c in cmds(st) if c not in ('no', 'back')] + ['load:brk-5', 'load:brk-3', 'load:utl-2']))
                self.assertLessEqual(shop.used(st), 4)
                self.assertNotIn('utl-2', st['Loaded'])

    def test_what_fits_goes_on_and_what_does_not_says_so(self):
        st = at(3)
        game.command(st, 'shop')
        game.command(st, 'buy:utl-1')
        self.assertEqual((sorted(st['Loaded']), shop.used(st)), (['brk-1', 'scn-1', 'utl-1'], 4))
        out = game.command(st, 'buy:brk-3')
        self.assertNotIn('brk-3', st['Loaded'])
        self.assertTrue(any('no room' in l for l in out))

    def test_the_run_takes_what_is_loaded_and_the_choice_is_kept(self):
        st = at(3)
        st['Programs'], st['Loaded'] = ['brk-1', 'scn-1', 'brk-3'], ['brk-3']
        N.take(st, own=20)
        o = cmds(st)
        self.assertEqual(o, ['run:start', 'deck'])
        game.command(st, 'deck')
        self.assertTrue(game.on_a_job(st))
        at_ = st['At']
        game.command(st, 'go:%d' % game.here(st)['Links'][0]), game.command(st, 'board')          # nobody walks off a job from its deck page
        self.assertEqual((st['At'], st['Screen']), (at_, 'deck'))
        game.command(st, 'back')
        self.assertEqual(st['Screen'], 'job')
        game.command(st, 'deck')
        self.assertIn('run:start', cmds(st))
        game.command(st, 'run:start')                                         # straight from the deck's page
        self.assertEqual(st['Screen'], 'job')
        self.assertEqual([p['Name'] for p in st['Run']['Loadout']], ['Bollard'])
        self.assertEqual(st['Loaded'], ['brk-3'])

    def test_a_program_that_is_cooling_down_says_so(self):
        st = next(s for s in (at(3, seed=k) for k in range(40)) if netrun.has_to_break(N.run_job(s)['Run']))
        st['Programs'], st['Loaded'] = ['brk-1', 'scn-1', 'brk-3'], ['brk-3']
        netrun.start(st, N.run_job(st)['Run'])
        nid = system.neighbors(st['Run']['System'], st['Run']['Position'])[0]
        if not system.node(st['Run']['System'], nid)['Ice']:
            nid = st['Run']['Position']
        netrun.command(st, 'run:read')                                        # GEM-707: no room for a scanner beside Bollard, so by hand
        netrun.command(st, 'run:use:brk-3:' + nid)
        self.assertIn('run:prog', [c for _, c in netrun.options(st)])
        netrun.command(st, 'run:prog')
        self.assertIn(('Wait. Bollard cools down in 1. (1 tick)', 'run:wait'), netrun.options(st))
        self.assertEqual(netrun.options(st)[0], ('Bollard. WHY NOT: it cools down in 1.', 'no'))
        t = st['Run']['Ticks']
        netrun.command(st, 'run:wait')
        self.assertEqual(st['Run']['Ticks'], t + 1)
        self.assertNotIn('run:wait', [c for _, c in netrun.options(st)])
        self.assertIn('run:use:brk-3:' + nid, [c for _, c in netrun.options(st)] + ['run:use:brk-3:' + nid] * bool(system.node(st['Run']['System'], nid)['Ice']['Broken']))
        netrun.command(st, 'run:wait')                                        # nothing to wait for: nothing happens
        self.assertEqual(st['Run']['Ticks'], t + 1)

    def test_the_button_says_what_a_miss_costs_and_it_is_what_happens(self):
        told = {'you': 0, 'FLATLINE': 0, 'deck': 0}
        for danger in (2, 3, 4, 5):
            for seed in range(40):
                st = at(danger, seed=seed)
                st['Programs'], st['Loaded'] = ['brk-1', 'scn-1', 'brk-3'], ['brk-3']
                netrun.start(st, N.run_job(st)['Run'])
                run = st['Run']
                hit = next((n for n in run['System']['Nodes'] if n['Ice'] and n['Ice']['Type'] in ('Attack', 'Black')), None)
                if not hit:
                    continue
                run['Position'], hit['Revealed'] = system.neighbors(run['System'], hit['Id'])[0], True
                run['Health'] = 3 if seed % 2 else 1                        # Gandor 10:09: from full health the first hit leaves her at 1
                price = netrun.run_mod.black_hit(run, hit['Ice']['Damage']) if hit['Ice']['Type'] == 'Black' else hit['Ice']['Damage']
                run['Scanned'].append(hit['Id'])                            # GEM-707: she has read it
                netrun.command(st, 'run:prog')
                if 'run:aim:brk-3' in [c for _, c in netrun.options(st)]:
                    netrun.command(st, 'run:aim:brk-3')
                text = next(t for t, c in netrun.options(st) if c.endswith(':' + hit['Id']))
                you, deck, st['Own'] = run['Health'], run['Integrity'], [1]
                netrun.command(st, 'run:use:brk-3:' + hit['Id'])
                lost = you - run['Health'] if hit['Ice']['Type'] == 'Black' else deck - run['Integrity']
                self.assertIn('a miss hits %s for %d' % ('you' if hit['Ice']['Type'] == 'Black' else 'the deck', max(lost, price)), text)
                self.assertEqual('FLATLINE' in text, bool(run['Flatline']))
                for k in told:
                    told[k] += k in text
        self.assertGreater(min(told.values()), 5, told)

    def test_a_miss_at_the_front_door_does_not_end_a_run(self):
        """One door, one breaker that cools: the only ways on are to wait or to give up."""
        stuck = 0
        for seed in range(80):
            st = at(4, seed=seed)
            st['Programs'], st['Loaded'] = ['brk-1', 'scn-1', 'brk-3'], ['brk-3']
            netrun.start(st, N.run_job(st)['Run'])
            if any(c.startswith('run:move') for _, c in netrun.options(st)):
                continue
            wall = system.neighbors(st['Run']['System'], st['Run']['Position'])[0]
            netrun.command(st, 'run:read')
            st['Own'] = [1]
            netrun.command(st, 'run:use:brk-3:' + wall)
            netrun.command(st, 'run:prog'), netrun.command(st, 'run:wait')
            self.assertIn(wall, [n for p, n, _ in netrun.uses(st)])
            stuck += 1
        self.assertGreater(stuck, 3)
    def test_a_beginner_is_not_asked(self):
        st = at(3)
        self.assertNotIn('deck', cmds(st))
        N.take(st, own=20)
        self.assertEqual(cmds(st), ['run:start'])


class TheBoardsLine(unittest.TestCase):
    def test_it_says_break_only_when_there_is_no_way_round(self):
        both = set()
        for danger in (2, 3, 4, 5):
            for seed in range(60):
                st = at(danger, seed=seed)
                j = N.run_job(st)
                live = netrun.as_run(j['Run'])
                goal = next(n['Id'] for n in live['Nodes'] if n['Objective'])
                seen, todo = {live['Entry']}, [live['Entry']]
                while todo:
                    for n in system.neighbors(live, todo.pop()):
                        i = system.node(live, n)['Ice']
                        if n not in seen and not (i and i['Type'] == 'Barrier'):
                            seen.add(n), todo.append(n)
                text = netrun.long_odds(st, j['Run'])
                free = goal in seen and bool(netrun.paid_way_out(live, netrun.loadout(st)))     # 0.1.12 r2: and she gets out with it (test_0112 plays it)
                self.assertEqual('Nothing in there has to be broken.' in text, free)
                self.assertEqual('has to be broken: about' in text, not free)
                self.assertEqual('There is Black ICE.' in text, any(n['Ice'] and n['Ice']['Type'] == 'Black' for n in live['Nodes']))
                both.add(goal in seen)
        self.assertEqual(both, {True, False})

    def test_the_number_is_the_one_on_the_runs_own_button(self):
        checked = 0
        for seed in range(40):
            st = at(3, seed=seed)
            j = N.run_job(st)
            breaker, n = netrun.board_odds(st, j['Run'])
            if not n:
                continue
            netrun.start(st, j['Run'])
            for node in st['Run']['System']['Nodes']:                      # stand her beside it
                if node['Ice'] and node['Ice']['Type'] == 'Barrier':
                    node['Revealed'] = True
                    st['Run']['Position'] = system.neighbors(st['Run']['System'], node['Id'])[0]
                    break
            st['Run']['Scanned'] += [n['Id'] for n in st['Run']['System']['Nodes']]
            netrun.command(st, 'run:prog')
            if 'run:aim:' + breaker['Id'] in [c for _, c in netrun.options(st)]:
                netrun.command(st, 'run:aim:' + breaker['Id'])
            game_text = [t for t, _ in netrun.options(st) if node['Ice']['Name'] in t and t.startswith(breaker['Name'])]
            self.assertIn('Tech %d%%' % n, ' '.join(game_text))
            checked += 1
        self.assertGreater(checked, 10)

    def test_a_better_breaker_changes_it_and_no_breaker_is_said(self):
        st = next(s for s in (at(3, seed=k) for k in range(40)) if netrun.has_to_break(N.run_job(s)['Run']))
        o = N.run_job(st)['Run']
        rust = netrun.board_odds(st, o)[1]
        st['Programs'], st['Loaded'] = ['brk-1', 'scn-1', 'brk-3'], ['brk-3']
        self.assertGreater(netrun.board_odds(st, o)[1], rust)
        self.assertIn('with Bollard.', netrun.long_odds(st, o))
        self.assertNotIn('long odds', netrun.long_odds(st, o))
        st['Loaded'] = ['scn-1']
        self.assertIn('nothing to break it with', netrun.long_odds(st, o))
        game.command(st, 'deck')
        self.assertTrue(any('Nothing in there will break a Barrier' in t for t, _ in game.options(st)))


class TheEnding(unittest.TestCase):
    def ended(self, seed, **kw):
        st = bot.play(seed, 60, 'story', roam=5, **kw)
        self.assertTrue(st['Over'])
        return st

    def test_the_page_and_its_two_buttons(self):
        for seed in range(6):
            st = self.ended(seed)
            was = copy.deepcopy(st)
            words = ending.page(st)
            self.assertEqual(st, was)
            self.assertEqual(words, ending.page(st))
            text = ' '.join(words)
            self.assertGreaterEqual(len(words), 6)
            self.assertLess(len(text.split()), 300)
            self.assertNotRegex(text.lower(), r'[{}!]|\bframe\b')
            self.assertEqual(game.options(st), [('Start again with a new face.', 'new'), ('Read your life so far.', 'life')])
            self.assertFalse(any('end of this frame' in l for l in st['Out']))

    def test_the_window_shows_it_whole(self):
        v = play.View(pygame.display.set_mode((1040, 760)), seed=7)
        v.st, v.c = self.ended(2), None
        v.msgs = list(v.st['Out'])
        v.paint()
        self.assertEqual([w for _, w in v.hot], [('cmd', 'new'), ('cmd', 'life')])
        v.click(v.hot[1][0].center)
        self.assertTrue(v.life_open)
        v.paint()
        v.go_back()
        v.paint()
        self.assertEqual((v.life_open, len(v.hot)), (False, 2))


class OlderLives(unittest.TestCase):
    """A life from before 0.1.11 has no Loaded and may have no Programs. It goes on, and its next bill moves the city."""
    def old(self, seed=7, nights=9):
        st = game.new(N.person(seed))
        while st['Night'] < nights and not st['Over']:
            game.command(st, bot.pick(st))
        for k in ('Loaded', 'Programs', 'RunPage', 'DeckFrom'):
            st.pop(k, None)
        return st

    def test_it_goes_on_through_the_shelf(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        shelf = saves.Shelf(folder)
        st = self.old()
        slot = shelf.new_slot('Nix')
        shelf.keep(slot, st, ['a word'])
        back, _, (seed, draws), _ = shelf.go_on(slot)
        rng.init(seed, draws)
        self.assertEqual([p['Name'] for p in netrun.loadout(back)], ['RustKey', 'TideGauge'])
        was = [d['Mood'] for d in back['City']['Districts']]
        while back['Night'] < 15:
            game.command(back, bot.pick(back))
        self.assertNotEqual(was, [d['Mood'] for d in back['City']['Districts']])

    def test_a_deck_too_full_for_the_new_rule_is_cut_to_four(self):
        st = game.new(N.person(7))
        st['Programs'] = [p['Id'] for p in netrun.programs()]
        self.assertLessEqual(shop.used(st), 4)

    def test_every_new_screen_comes_back_as_it_was_left(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        shelf = saves.Shelf(folder)
        st = at(3)
        skills.begin(st, ['doors', 'small-talk'])            # a life of 0.1.18; an older one is given its two when it is opened
        for k, moves in enumerate((['shop'], ['look:brk-3'], ['buy:brk-3'], ['deck'], ['load:brk-1', 'load:scn-1', 'load:brk-3'])):
            for m in moves:
                game.command(st, m)
            slot = 'screen%d' % k
            shelf.keep(slot, st, [])
            back = shelf.go_on(slot)[0]
            self.assertEqual(game.options(back), game.options(st))
            self.assertEqual(json.loads(json.dumps(back)), json.loads(json.dumps(st)))


class Bots(unittest.TestCase):
    def test_bots_that_roam_buy_and_run_never_stick(self):
        for seed in range(12):
            for style in ('story', 'thick', 'master'):
                st = bot.play(seed, 28, style, edge=('runner', 'splicer', 'fixer')[seed % 3], roam=2 + seed % 4, runs=True, buy=True)
                self.assertTrue(st['Over'] or st['Night'] > 28, (seed, style, st['Night']))

    def test_random_presses_never_break_it(self):
        for seed in range(25):
            r, st = random.Random(seed), game.new(N.person(seed))
            for _ in range(400):
                o = [c for _, c in game.options(st) if c not in ('no', 'new', 'life')]
                if not o:
                    break
                near = [c for c in o if c in ('shop', 'deck', 'board') or c.startswith(('buy:', 'look:', 'load:', 'take:run', 'run:'))]
                st['Creds'] = max(st['Creds'], 700)
                game.command(st, r.choice(near if near and r.random() < .5 else o))
                self.assertLessEqual(shop.used(st), 4)
                self.assertTrue(game.options(st))


if __name__ == '__main__':
    unittest.main()
