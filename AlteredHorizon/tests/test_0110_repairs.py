"""0.1.10 (GEM-540, as GEM-617 rules it, and GEM-541). All of them fail on 0.1.9."""
import json
import os
import random
import re
import shutil
import sys
import tempfile
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, 'view'), os.path.join(ROOT, 'tests')):
    sys.path.insert(0, p)
import altered  # noqa: E402
from altered import career, fight, game, netrun, rng, trouble  # noqa: E402
import test_netrun as N  # noqa: E402

import pygame  # noqa: E402
import play  # noqa: E402

K = pygame


def person(seed=7, dice='game', style='thick', name='Vex', edge='splicer'):
    c = career.new(seed)
    for v in ['go', style, dice, name, 'street', 'keep', edge, 'doors', 'small-talk']:
        assert career.answer(c, v), v
    return c


class Window(unittest.TestCase):
    """The real window's View over a saves folder of its own."""
    def setUp(self):
        from altered import saves
        self.saves = saves
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        pygame.init()
        self.screen = pygame.display.set_mode((play.W, play.H))

    def opened(self):
        """The game started again: a new window, and the first screen."""
        v = play.View(self.screen, 7)
        v.shelf = self.saves.Shelf(self.dir)
        v.look_for_lives()
        v.draw()
        return v

    def key(self, v, k, u=''):
        v.key(pygame.event.Event(K.KEYDOWN, key=k, unicode=u))
        v.draw()

    def living(self, v=None, **kw):
        v = v or self.opened()
        v.c = person(**kw)
        v.c['Look'] = play.looks.default_look(v.c)
        v.begin()
        v.draw()
        return v

    def do(self, v, cmd, die=12):
        v.do(cmd)
        if v.ask:
            v.answer_die(die)
        v.draw()

    def same_after_closing(self, v):
        """Close by the X, open again, take the first line of the first screen: the same place."""
        st, opts, dice = json.dumps(v.st, sort_keys=True), game.options(v.st), rng.state()
        v.leave()
        self.assertFalse(v.running)
        rng.init(1)
        w = self.opened()
        self.assertTrue(w.setup_prompt()[1][0][0].startswith('Go on: Vex, night %d' % v.st['Night']), w.setup_prompt()[1])
        self.key(w, K.K_RETURN)
        self.assertEqual(json.dumps(w.st, sort_keys=True), st)
        self.assertEqual(json.dumps(game.options(w.st)), json.dumps(opts))
        self.assertEqual(rng.state(), dice)
        self.assertIs(w.c, w.st['C'])
        self.assertEqual(w.msgs[-1], self.saves.WELCOME_BACK)
        return w


class OneSaveALife(Window):
    def test_a_life_closed_in_the_city_a_job_a_fight_and_a_run_opens_there(self):
        v = self.living()
        self.do(v, 'street')
        v = self.same_after_closing(v)                                        # the city
        self.do(v, 'board')
        self.do(v, next(c for _, c in game.options(v.st) if c.startswith('take:') and not c.startswith('take:run')))
        self.assertIn('on a job', self.saves.name_of(v.st))
        v = self.same_after_closing(v)                                        # a job
        v = self.living()
        fight.start(v.st, 'the Dock Unions', 2, 'x')
        self.do(v, 'no')
        self.do(v, game.options(v.st)[0][1])
        self.assertIn('in a fight', self.saves.name_of(v.st))
        v = self.same_after_closing(v)                                        # a fight
        v = self.living()
        d = game.here(v.st)
        d['Danger'], d['Mood'] = 2, 'booming'
        N.take(v.st, own=20)
        self.do(v, 'run:start')
        self.assertIn('in a run', self.saves.name_of(v.st))
        v = self.same_after_closing(v)                                        # a run
        self.do(v, next(c for _, c in game.options(v.st) if c.startswith('run:')))

    def test_the_life_is_on_the_disk_after_every_move(self):
        v = self.living()
        for i in range(120):
            o = [c for _, c in game.options(v.st) if c != 'no']
            self.do(v, random.Random(i).choice(o))
            st, _, _, _ = v.shelf.go_on(v.slot)
            self.assertEqual(json.dumps(st, sort_keys=True), json.dumps(v.st, sort_keys=True))
        self.assertEqual(len(v.shelf.lives()), 1)                             # one save a life

    def test_a_damaged_save_falls_back_to_the_one_before(self):
        v = self.living()
        self.do(v, 'street')
        watch = v.st['Watch']
        self.do(v, 'street')
        v.leave()                                                             # closing files nothing new: .bak is still the move before
        p = v.shelf.kit.path(v.slot)
        with open(p, 'w', encoding='utf-8') as h:
            h.write('{"St": {')
        w = self.opened()
        self.assertEqual(len(w.lives), 1)
        self.key(w, K.K_RETURN)
        self.assertEqual(w.st['Watch'], watch)
        self.assertIn('the one before it', ' '.join(w.msgs))

    def test_a_wrong_or_newer_file_is_refused_and_the_first_screen_stays(self):
        v = self.living()
        good = json.dumps(self.saves.state_of(v.st, v.msgs))
        kit = v.shelf.kit
        for i, spoil in enumerate((lambda s: s.pop('St'), lambda s: s['St'].pop('City'), lambda s: s['St'].update(At=99), lambda s: s['St'].update(Night='x'),
                                   lambda s: s.pop('Rng'), lambda s: s['Rng'].update(Draws=10 ** 15), lambda s: s['St'].update(Screen='job', Job={'Beat': 1}),
                                   lambda s: s['St']['C'].pop('Scores'))):
            s = json.loads(good)
            spoil(s)
            kit.save('auto-bad-%d' % i, s, 'Bad')
            w = self.opened()
            w.go_on('auto-bad-%d' % i)
            self.assertIsNone(w.st, i)
            self.assertIn('could not be read', w.notice)
            w.draw()
        type(kit)(self.dir, 'altered-horizon', '9.0').save('auto-new', json.loads(good), 'Newer')
        w = self.opened()
        w.go_on('auto-new')
        self.assertIsNone(w.st)
        self.assertIn('newer version', w.notice)

    def test_a_file_that_opens_and_cannot_be_drawn_is_refused(self):
        v = self.living()
        s = json.loads(json.dumps(self.saves.state_of(v.st, v.msgs)))
        s['St']['City']['Districts'][0]['Mood'] = 'no such mood'
        v.shelf.kit.save('auto-odd', s, 'Odd')
        w = self.opened()
        w.go_on('auto-odd')
        self.assertIsNone(w.st)
        self.assertIn('could not be read', w.notice)
        self.assertIsNotNone(w.shelf)

    def test_two_people_never_share_a_file(self):
        self.living()
        self.living()
        self.assertEqual(len(self.opened().lives), 2)

    def test_the_kit_is_the_studios_own(self):
        import hashlib
        with open(os.path.join(ROOT, 'altered', 'savekit.py'), 'rb') as h:
            self.assertEqual(hashlib.sha256(h.read()).hexdigest(), 'ff31c4c72b28602a5cc477f124402e04fa85ee6b8ed642165e3836703ee9ffb7')

    def test_a_disk_that_says_no_is_told_once_and_the_x_asks(self):
        v = self.living()

        def full(*a, **k):
            raise self.saves.SaveRefused('The game could not be saved (disk full). Your last save is untouched.')
        v.shelf.keep = full
        for _ in range(3):
            self.do(v, 'street')
        self.assertEqual(sum('could not be saved' in m for m in v.msgs), 1)
        v.leave()
        self.assertTrue(v.running and v.leaving)
        v.draw()
        v.leave()
        self.assertFalse(v.running)


class FirstScreen(Window):
    def test_no_save_no_line(self):
        self.assertEqual(self.opened().setup_prompt()[1], [('Begin', 'go')])

    def test_go_on_names_the_person_the_night_and_the_city(self):
        self.living()
        opts = self.opened().setup_prompt()[1]
        self.assertEqual(opts[0][0], 'Go on: Vex, night 1, dusk, Port Halloran')
        self.assertEqual(opts[-1][1], 'go')

    def test_a_click_goes_on(self):
        self.living()
        w = self.opened()
        r = next(r for r, what in w.hot if what == ('opt', 0))
        w.click(r.center)
        self.assertEqual(w.st['C']['Name'], 'Vex')

    def test_many_lives_turn_over(self):
        for i in range(7):
            self.living(name='Vex%d' % i)
        w = self.opened()
        seen = [t for t, c in w.setup_prompt()[1] if c.startswith('on:')]
        w.sel = play.LIVES
        w.setup_pick()
        w.draw()
        seen += [t for t, c in w.setup_prompt()[1] if c.startswith('on:')]
        self.assertEqual(len(set(seen)), 7)

    def test_a_finished_life_goes_once_a_new_person_is_made(self):
        v = self.living()
        other = v.slot
        v = self.living(name='Moth')
        v.st['Creds'] = 6000
        self.do(v, 'no')
        self.do(v, 'board')
        self.assertTrue(v.st['Over'])
        w = self.opened()
        self.assertIn('The city noticed', w.setup_prompt()[1][0][0])
        self.key(w, K.K_RETURN)
        self.assertTrue(w.st['Over'])
        self.do(w, 'new')                                                     # back to the first screen: still there until the train
        self.assertIsNone(w.st)
        self.assertEqual(len(w.lives), 2)
        self.assertEqual(w.setup_prompt()[1][w.sel][1], 'go')                 # a new face was asked for
        self.living(w, name='Kes')
        names = [n.split(',')[0] for _, n, _ in self.opened().lives]
        self.assertEqual(sorted(names), ['Kes', 'Vex'])
        self.assertIn(other, [s for s, _, _ in self.opened().lives])
        self.assertTrue(os.listdir(os.path.join(self.dir, '_Delete')))        # moved, not destroyed


class Esc(Window):
    def test_it_goes_back_where_there_is_a_back(self):
        v = self.living()
        for door in ('board', 'room', 'move'):
            self.do(v, door)
            self.key(v, K.K_ESCAPE)
            self.assertEqual((v.st['Screen'], v.leaving, v.running), ('district', False, True))

    def test_in_a_runs_program_list_too(self):
        v = self.living()
        d = game.here(v.st)
        d['Danger'], d['Mood'] = 2, 'booming'
        N.take(v.st, own=20)
        self.do(v, 'run:start')
        self.do(v, 'run:prog')
        self.key(v, K.K_ESCAPE)
        self.assertEqual((v.st['RunSub'], v.leaving), ('', False))

    def test_otherwise_it_asks_first(self):
        v = self.living()
        self.key(v, K.K_ESCAPE)
        self.assertTrue(v.leaving and v.running)
        self.key(v, K.K_1, '1')                                               # nothing behind the question moves
        self.assertEqual(v.st['Screen'], 'district')
        self.key(v, K.K_ESCAPE)
        self.assertTrue(v.running and not v.leaving)
        self.key(v, K.K_ESCAPE)
        self.key(v, K.K_RETURN)
        self.assertFalse(v.running)

    def test_the_two_buttons(self):
        v = self.living()
        self.key(v, K.K_ESCAPE)
        v.click(next(r for r, w in v.hot if w == ('leave', False)).center)
        self.assertTrue(v.running and not v.leaving)
        self.key(v, K.K_ESCAPE)
        v.click(next(r for r, w in v.hot if w == ('leave', True)).center)
        self.assertFalse(v.running)

    def test_while_a_person_is_being_made(self):
        v = self.opened()
        self.key(v, K.K_RETURN)
        self.key(v, K.K_ESCAPE)                                 # 0.1.17: one page back first
        self.assertTrue(not v.leaving and v.c['Step'] == 'welcome')
        self.key(v, K.K_ESCAPE)
        self.assertTrue(v.leaving and v.running)

    def test_on_a_page_it_closes_nothing(self):
        v = play.View(self.screen, 7)
        self.assertTrue(v.key(pygame.event.Event(K.KEYDOWN, key=K.K_ESCAPE, unicode='')))
        self.assertFalse(v.leaving)
        v.c = person()
        v.c['Look'] = play.looks.default_look(v.c)
        v.begin()
        v.do('street')
        self.assertTrue(v.key(pygame.event.Event(K.KEYDOWN, key=K.K_ESCAPE, unicode='')))
        self.assertEqual((v.leaving, v.running, v.slot), (False, True, ''))


class OwnDice(Window):
    def setUp(self):                                    # no saves here, so that these two can be run on 0.1.9 as well
        pygame.init()
        self.screen = pygame.display.set_mode((play.W, play.H))

    def opened(self):
        return play.View(self.screen, 7)

    def trace_run(self, v):
        """A run with one tick left on the trace, and a program that rolls."""
        d = game.here(v.st)
        d['Danger'], d['Mood'] = 2, 'booming'
        N.take(v.st, own=20)
        game.command(v.st, 'run:start')
        for _ in range(60):
            hit = next((c for c in ['run:use:%s:%s' % (p['Id'], n) for p, n, ch in netrun.uses(v.st) if ch is not None]), None)
            if hit:
                v.st['Run']['Ticks'] = v.st['Run']['TraceMax'] - 1
                return hit
            game.command(v.st, 'run:use:scn-1:')                                 # GEM-707: a breaker needs ICE she has read
            if not any(ch is not None for _, _, ch in netrun.uses(v.st)):
                game.command(v.st, next(c for _, c in game.options(v.st) if c.startswith('run:move')))
        self.fail('no program that rolls')

    def test_a_die_the_trace_swallowed_is_put_away(self):
        v = self.living(dice='mine')
        cmd = self.trace_run(v)
        v.do(cmd)
        self.assertTrue(v.ask)
        v.answer_die(1)
        self.assertNotIn('Run', v.st)                                         # the trace ended first
        self.assertEqual(v.st['Own'], [])
        v.st['Job'] = None
        j = next(x for n in range(9) for x in game.board(dict(v.st, Night=v.st['Night'] + n)) if not x.get('Run'))
        v.st['Job'], v.st['Screen'], v.st['Watch'] = dict(j, Beat=0, Misses=0, Short=False, Shaken=False, Marks=[]), 'job', 0
        v.do('beat:%s:loud' % j['In'][0][0])
        v.answer_die(20)
        self.assertTrue(any('d20 20' in m for m in v.st['Out']), v.st['Out'])

    def test_sixty_lives_never_leave_a_die_waiting(self):
        moves = 0
        for seed in range(60):
            v = play.View(self.screen, seed)
            r = random.Random(seed)
            v.c = person(seed, dice='mine', style=r.choice(['story', 'thick', 'master']))
            v.c['Look'] = play.looks.default_look(v.c)
            v.begin()
            for _ in range(250):
                o = [c for _, c in game.options(v.st) if c not in ('no', 'new', 'life')]
                if not o:
                    break
                w = [c for c in o if c.startswith(('run:', 'take:run'))]
                v.do(r.choice(w if w and r.random() < .6 else o))
                if v.ask:
                    v.answer_die(r.randint(1, 20))
                moves += 1
                self.assertEqual(v.st['Own'], [], (seed, v.st['Out']))
        self.assertGreater(moves, 9000)


class Rules(unittest.TestCase):
    def test_nothing_finds_someone_with_three_hurts(self):
        st, was = game.new(person()), trouble.P
        st['Hurt'] = game.HURT_MAX
        trouble.P = 1.0
        try:
            game.spend(st, 1, [])
            self.assertFalse(fight.on(st))
            st['Heat'][game.here(st)['Power']] = 9
            out = []
            game.spend(st, 1, out)
            self.assertEqual((fight.on(st), out), (False, []))
            self.assertEqual(st['Watch'], 2)                                  # the watches still pass
        finally:
            trouble.P = was

    def test_a_third_hurt_on_the_last_beat_wakes_in_the_clinic_and_not_in_a_fight(self):
        was, trouble.P = trouble.P, 1.0
        try:
            for seed in range(12):
                st = game.new(person(seed))
                j = next((x for x in game.board(st) if not x.get('Run')), None)
                if not j or not int(game.here(st)['Danger']):
                    continue
                st['Hurt'], st['Screen'] = 2, 'job'
                st['Job'] = dict(j, Beat=2, Misses=0, Short=False, Shaken=False, Marks=['clean', 'clean'])
                st['Own'].append(1)
                out = game.command(st, 'beat:%s:hurt' % j['Out'][0][0])
                self.assertTrue(any('You wake in a free clinic' in l for l in out), out)
                self.assertFalse(fight.on(st), out)
                self.assertFalse(any('A FIGHT.' in l for l in out), out)
        finally:
            trouble.P = was

    def lost_run(self, tier, how, way_in='clean'):
        st = N.city(danger=tier)
        st['Creds'] = 500
        N.take(st, own=20)
        game.command(st, 'run:start')
        st['Job']['Tier'], st['Hurt'] = tier, 1
        how(st['Run'])
        keep = netrun.run_mod.jack_out
        netrun.run_mod.jack_out = lambda run: {'Ok': True, 'Text': '', 'Reason': '', 'Ticks': 0}
        try:
            out = game.command(st, 'run:out')
        finally:
            netrun.run_mod.jack_out = keep
        return st, out

    def test_a_flatline_clears_the_hurts_and_adds_none(self):
        def flat(run):
            run['Status'], run['Health'], run['Flatline'] = 'deckfail', 0, True
        st, out = self.lost_run(3, flat)
        text = ' '.join(out)
        self.assertIn('They restore you', text)
        self.assertEqual(st['Hurt'], 0)
        self.assertNotIn('Two misses', text)
        self.assertNotIn('on the way out', text)
        self.assertIn('The run is lost: the job is BLOWN', text)

    def test_a_traced_run_still_costs_its_hurt_at_tier_three(self):
        def traced(run):
            run['Status'] = 'traced'
        st, out = self.lost_run(3, traced)
        self.assertEqual(st['Hurt'], 2)
        self.assertNotIn('Two misses', ' '.join(out))

    def test_the_next_beat_is_only_named_while_there_is_one(self):
        for beat, misses, want in ((0, 0, True), (1, 0, True), (2, 0, False), (1, 1, False)):
            st = game.new(person())
            j = next(x for n in range(9) for x in game.board(dict(st, Night=1 + n)) if not x.get('Run'))
            st['Hurt'], st['Screen'], st['Job'] = 1, 'job', dict(j, Beat=beat, Misses=misses, Short=False, Shaken=False, Marks=['clean'] * beat)
            st['Own'].append(1)
            out = game.command(st, 'beat:%s:loud' % game.ways(st['Job'], beat)[0][0])
            self.assertTrue(any('MISS' in l.upper() or 'FAILED' in l for l in out), out)
            self.assertEqual(any('the next beat is at -2' in l for l in out), want, (beat, misses, out))

    def test_the_penalty_is_one_roll_in_a_run(self):
        st = N.city()
        N.take(st, own=1)
        self.assertTrue(st['Job'] and st['Job']['Shaken'])
        game.command(st, 'run:start')
        for _ in range(60):
            game.command(st, 'run:use:scn-1:')
            if any(c is not None for _, _, c in netrun.uses(st)):
                break
            game.command(st, next(c for _, c in game.options(st) if c.startswith('run:move')))
        bad = (-2, 'the last beat went badly')
        self.assertIn(bad, netrun._parts(st))
        p, n, _ = next(u for u in netrun.uses(st) if u[2] is not None)
        st['Own'].append(20)
        game.command(st, 'run:use:%s:%s' % (p['Id'], n))
        self.assertIn('Run', st)
        self.assertNotIn(bad, netrun._parts(st))


class Launcher(unittest.TestCase):
    def text(self, name):
        with open(os.path.join(ROOT, name), 'rb') as h:
            raw = h.read()
        self.assertEqual(raw.count(b'\n'), raw.count(b'\r\n'))
        return raw.decode('ascii')

    def test_play_looks_for_py_first(self):                 # GEM-717: the pick is a file of its own; tests/test_717_launchers.py walks it
        t = self.text(os.path.join('tools', 'pick-python.cmd'))
        self.assertLess(t.index('"py -3"'), t.index('"python"'))
        t = self.text('Play-AlteredHorizon.cmd')
        self.assertIn('%PY% view\\play.py', t)

    def test_the_installer_checks_what_it_says(self):
        t = self.text('Install-Game.cmd')
        self.assertIn('sys.version_info >= (3, 10)', self.text(os.path.join('tools', 'pick-python.cmd')))
        self.assertIn('if defined FAILED goto nopkg', t)
        self.assertIn('set "PLAY=Play-AlteredHorizon.cmd"', t)
        self.assertTrue(os.path.exists(os.path.join(ROOT, re.search('set "ICON=([^"]+)"', t).group(1))))

    def test_one_version(self):
        self.assertGreaterEqual([int(n) for n in altered.VERSION.split('.')], [0, 1, 15])
        with open(os.path.join(ROOT, 'CHANGES.md'), encoding='utf-8') as h:
            self.assertIn('v' + altered.VERSION, h.readline())


if __name__ == '__main__':
    unittest.main()
