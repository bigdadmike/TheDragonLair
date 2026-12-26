"""GEM-707 (0.1.13): in a run a key keeps its meaning, ICE is read before it is broken, every power has a sentence that fits it, and
something in the first city points to the Gate."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_0111_leave_home import N, at, cmds, game, netrun, system  # noqa: E402
import play  # noqa: E402
import pygame  # noqa: E402
from altered import city  # noqa: E402


def running(danger=3, seed=1, deck=('brk-1', 'scn-1')):
    st = at(danger, seed=seed)
    st['Programs'], st['Loaded'] = list(dict.fromkeys(('brk-1', 'scn-1') + tuple(deck))), list(deck)
    netrun.start(st, N.run_job(st)['Run'])
    return st


DECKS = (('brk-1', 'scn-1'), ('brk-3',), ('brk-1', 'dcy-1'), ('brk-2', 'scn-1'), ('stl-1', 'scn-1', 'utl-1'), ('brk-1', 'utl-1', 'scn-1'), ('scn-2', 'shd-1'))


class AKeyInARun(unittest.TestCase):
    def walk(self, st, r, look):
        for _ in range(60):
            if not netrun.running(st):
                return
            o = netrun.options(st)
            look(st, o)
            can = [c for _, c in o if c not in ('no', 'run:out')]
            netrun.command(st, r.choice(can))

    def test_one_is_a_program_two_the_data_three_the_way_out_and_then_the_doors(self):
        seen = set()

        def look(st, o):
            self.assertLessEqual(len(o), netrun.MAX_SHOWN)
            if st['RunSub']:
                return
            self.assertEqual(o[0], ('Run a program.', 'run:prog'))
            self.assertIn(o[1][1], ('run:esc', 'run:copy', 'no'))
            self.assertIn(o[2][1], ('run:leave', 'run:out'))
            for t, c in o[3:]:
                self.assertTrue(c.startswith('run:move:') or c == 'run:more' or 'is shut. WHY NOT:' in t, (t, c))
            seen.add(o[1][1])
        for seed in range(60):
            self.walk(running(2 + seed % 4, seed, DECKS[seed % len(DECKS)]), random.Random(seed), look)
        self.assertEqual(seen, {'run:esc', 'run:copy', 'no'})

    def test_each_program_keeps_its_row(self):
        for seed in range(70):
            deck, rows = DECKS[seed % len(DECKS)], {}

            def look(st, o):
                if st['RunSub'] != 'prog':
                    return
                names = [p['Name'] for p in st['Run']['Loadout'] if p['Category'] != 'Utility']
                for name, (t, _) in zip(names, o):
                    self.assertTrue(t.startswith(name), (name, t))
                self.assertEqual(o[-1], ('Back.', 'run:back'))
                rows.setdefault('n', len(o))
                self.assertEqual(rows['n'], len(o), o)
                for t, c in o:
                    self.assertTrue(c != 'no' or 'WHY NOT' in t, t)
            self.walk(running(2 + seed % 4, seed, deck), random.Random(seed), look)

    def test_a_door_you_break_keeps_its_key(self):
        n = 0
        for seed in range(40):
            st = running(3, seed)
            before = netrun.options(st)
            for i, (t, c) in enumerate(before):
                if 'is shut' in t:
                    nid = t.split(',')[0]
                    system.node(st['Run']['System'], nid)['Ice']['Broken'] = True
                    self.assertEqual(netrun.options(st)[i][1], 'run:move:' + nid)
                    n += 1
                    break
        self.assertGreater(n, 10)


class ReadItFirst(unittest.TestCase):
    def guarded(self, deck=('brk-1', 'scn-1'), kinds=('Barrier', 'Attack', 'Black', 'Sentry', 'Tracer')):
        for seed in range(80):
            st = running(2 + seed % 4, seed, deck)
            run = st['Run']
            for nid in system.neighbors(run['System'], run['Position']):
                ice = system.node(run['System'], nid)['Ice']
                if ice and ice['Type'] in kinds:
                    yield st, nid, ice
                    break

    def test_a_breaker_has_no_button_for_ice_she_has_not_read(self):
        n = 0
        for st, nid, ice in self.guarded(kinds=('Attack', 'Black', 'Sentry', 'Tracer')):
            if netrun.uses(st) != [u for u in netrun.uses(st) if u[1] == st['Run']['Position'] or u[2] is None or
                                      system.node(st['Run']['System'], u[1])['Ice']['Type'] == 'Barrier']:
                self.fail('aimed at something unread')
            netrun.command(st, 'run:prog')
            text = ' '.join(t for t, _ in netrun.options(st))
            self.assertNotIn(ice['Name'] + ' at ' + nid, text)
            ticks = st['Run']['Ticks']
            self.assertIn('reads it first', netrun.command(st, 'run:use:brk-1:' + nid)[0])      # nor by any other way in
            self.assertEqual(st['Run']['Ticks'], ticks)
            netrun.command(st, 'run:use:scn-1:')
            self.assertIn(nid, [u[1] for u in netrun.uses(st)])
            n += 1
        self.assertGreater(n, 30)

    def test_a_miss_and_a_step_both_read_it(self):
        for st, nid, ice in self.guarded():
            run = st['Run']
            netrun.run_mod._break_failure(run, run['Loadout'][0], system.node(run['System'], nid))
            self.assertTrue(netrun.is_read(run, system.node(run['System'], nid)))
        for st, nid, ice in self.guarded(kinds=('Sentry', 'Tracer')):
            run = st['Run']
            netrun.command(st, 'run:move:' + nid)
            self.assertIn(nid, [u[1] for u in netrun.uses(st)])

    def test_with_no_room_for_a_scanner_she_reads_by_hand_and_it_takes_twice_as_long(self):
        n = 0
        for st, nid, ice in self.guarded(('brk-3',), kinds=('Attack', 'Black', 'Sentry', 'Tracer')):
            netrun.command(st, 'run:prog')
            row = next(t for t, c in netrun.options(st) if c == 'run:read')
            self.assertIn('(4 ticks)', row)
            self.assertIn(nid, row)
            ticks = st['Run']['Ticks']
            netrun.command(st, 'run:read')
            self.assertEqual(st['Run']['Ticks'], ticks + netrun.BY_HAND)
            self.assertIn(nid, [u[1] for u in netrun.uses(st)])
            self.assertNotIn('run:read', [c for _, c in netrun.options(st)])
            n += 1
        self.assertGreater(n, 5)
        st = running()
        ticks = st['Run']['Ticks']
        netrun.command(st, 'run:read')                                      # with a scanner on the deck there is no such thing
        self.assertEqual(st['Run']['Ticks'], ticks)

    def test_the_decks_page_says_it(self):
        st = at(3)
        st['Programs'], st['Loaded'] = ['brk-1', 'scn-1', 'brk-3'], ['brk-3']
        game.command(st, 'deck')
        self.assertTrue(any('You can read it by hand' in t for t, _ in game.options(st)))

    def test_the_decoy_says_what_it_works_on(self):
        words = netrun.programs()[[p['Id'] for p in netrun.programs()].index('dcy-1')]['Description']
        for kind in ('Sentry', 'Tracer', 'Attack', 'Black'):
            self.assertIn(kind, words)
            st = next(s for s in (running(5, k) for k in range(200)) if any(n['Ice'] and n['Ice']['Type'] == kind for n in s['Run']['System']['Nodes']))
            run = st['Run']
            nid = next(n['Id'] for n in run['System']['Nodes'] if n['Ice'] and n['Ice']['Type'] == kind)
            run['Position'], system.node(run['System'], nid)['Revealed'] = system.neighbors(run['System'], nid)[0], True
            run['DecoyCharges'] = 1
            self.assertIn('chased the decoy', netrun.run_mod.move(run, nid)['Text'])


class ASentenceForEveryPower(unittest.TestCase):
    def test_no_power_ending_in_s_runs_or_is(self):
        for seed in range(30):
            st = N.city(seed, danger=3)
            st['Heat'] = {p: 9 for p in city.POWERS}
            said = [t for t, _ in game.options(st)] + game.near_lines(st) + st['Out'] + st['Journal'] + [str(x) for x in st['Life']]
            game.command(st, 'move')
            said += [t for t, _ in game.options(st)]
            game.command(st, next(c for c in cmds(st) if c.startswith('go:')))
            said += st['Out'] + st['Journal'] + [str(x) for x in st['Life']]
            for t in said:
                for p in city.POWERS:
                    for verb in (' runs ', ' is ', ' has it', ' sits ', ' picks '):
                        self.assertNotIn((p + verb).lower(), str(t).lower())


class ThePointerToTheGate(unittest.TestCase):
    def test_the_first_dusk_she_can_pay_after_a_bill_and_only_once(self):
        told = 0
        for seed in range(40):
            st = N.city(seed)
            gate = city.gate_id(st['City'])
            name = st['City']['Districts'][gate]['Name']
            line = 'The Gate is in %s, and a ticket on the Line is 150 creds.' % name
            st['Creds'] = 100
            game.command(st, 'room'), game.command(st, 'sleep')
            self.assertFalse(any(line in t for t in st['Out']))
            st['Creds'] = 400
            game.command(st, 'room'), game.command(st, 'sleep')
            self.assertFalse(any(line in t for t in st['Out']))                    # 0.1.13 r2: not before she has paid a bill
            st['Paid'] = 1
            game.command(st, 'room'), game.command(st, 'sleep')
            if st['At'] == gate:
                self.assertFalse(any(line in t for t in st['Out']))
                continue
            self.assertEqual(sum(line in t for t in st['Out']), 1, st['Out'])
            game.command(st, 'room'), game.command(st, 'sleep')
            self.assertFalse(any(line in t for t in st['Out']))
            told += 1
        self.assertGreater(told, 20)

    def test_the_way_there_says_so(self):
        for seed in range(20):
            st = N.city(seed)
            gate = city.gate_id(st['City'])
            st['At'] = st['City']['Districts'][gate]['Links'][0]
            game.command(st, 'move')
            for t, c in game.options(st):
                self.assertEqual('The Gate is there' in t, c == 'go:%d' % gate)

    def test_the_map_marks_it(self):
        v = play.View(pygame.display.set_mode((1040, 760)), seed=7)
        for seed in range(12):
            v.st = N.city(seed)
            v.c, v.msgs = v.st['C'], []
            x, y = v.pos(v.st['City']['Districts'][city.gate_id(v.st['City'])])
            v.t = 0
            v.draw()
            top = max(play.MAP.y + 3, y - (72 if v.st['At'] == city.gate_id(v.st['City']) else 56))      # over the district since 0.1.17
            box = pygame.Rect(x - 30, top, 60, 16).clip(v.screen.get_rect())
            gold = sum(v.screen.get_at((i, j))[:3] == play.GOLD[:3] for i in range(box.left, box.right) for j in range(box.top, box.bottom))
            self.assertGreater(gold, 20, seed)


class LeavingSaysWhatItCosts(unittest.TestCase):
    """0.1.13 r2, Shakespeare: 'no pay for it' was not true with side data copied. Each sentence against what the game then pays."""
    def test_what_it_says_is_what_happens(self):
        for loot, misses, words, how in ((0, 0, 'no pay for it', 'blown'), (90, 0, 'half the pay', 'short'), (90, 1, 'the second miss: no pay', 'short')):
            st = N.city(3, danger=3)
            job = dict(Text='A run', Power=game.here(st)['Power'], Tier=3, Pay=300, Beat=1, Misses=misses, Short=False, Shaken=False, Marks=['', '', ''], Run=True, Loot=0, Ab=['', '', ''])
            st['Job'] = job
            netrun.start(st, netrun.offer(st) or next(netrun.offer(dict(st, Night=k)) for k in range(1, 60) if netrun.offer(dict(st, Night=k))))
            st['Run']['Loot'] = loot
            netrun.command(st, 'run:leave')
            text = netrun.options(st)[1][0]
            self.assertIn(words, text)
            self.assertIn('o other run this week', text)
            netrun.command(st, 'run:out')
            self.assertEqual(st['RunResult'], how)


class TheThirdCity(unittest.TestCase):
    """What a life in three cities showed, played by hand."""
    def test_the_faces_are_new_only_where_she_has_never_been(self):
        st = N.city(3)
        st['Creds'], home, said = 5000, st['City']['Name'], []
        st['CarrierStanding'] = {c: -1 for c in city.CARRIERS}
        for _ in range(3):
            st['At'] = city.gate_id(st['City'])
            back = [c for t, c in game.options(st) if c.startswith('gate') and 'back: your face' in t]
            game.command(st, back[0] if back else 'gate')
            said.append((st['City']['Name'], next(x for x in st['Out'] if 'Carrier trunk' in x)))
        self.assertNotEqual(said[0][0], home)
        self.assertTrue(said[0][1].startswith('The street faces are new.'), said)
        self.assertEqual(said[1][0], home)
        self.assertTrue(said[1][1].startswith('The street faces are the ones you left.'), said)
        self.assertTrue(said[2][1].startswith('The street faces are the ones you left.'), said)

    def test_the_panel_says_the_bill_she_will_pay(self):
        v = play.View(pygame.display.set_mode((1040, 760)), seed=7)
        v.st = N.city(3)
        v.c, v.msgs, v.st['Copies'], drawn = v.st['C'], [], 4, []
        old = v.text
        v.text = lambda s, *a, **k: (drawn.append(s), old(s, *a, **k))[1]
        v.draw()
        self.assertTrue(any('The bill is %d every' % game.bill_now(v.st) in s for s in drawn), drawn)
        self.assertGreater(game.bill_now(v.st), game.BILL)


if __name__ == '__main__':
    unittest.main()
