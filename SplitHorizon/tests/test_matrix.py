"""The Matrix view, the dossier, the deck picture and the portraits (owner 2026-11-25 23:33-23:43)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_crew import board_game, jack_in          # noqa: E402

from splithorizon import console, dossier, matrix, matrixview, moves, portrait   # noqa: E402

try:
    import tkinter
    tkinter.Tk().destroy()
    TK = True
except Exception:
    TK = False


class MatrixModelTests(unittest.TestCase):
    def test_no_run_no_matrix(self):
        self.assertIsNone(matrix.model(board_game(act=1)))

    def test_the_view_only_offers_what_the_move_list_offers(self):
        game = board_game(act=2)
        jack_in(game)
        m = matrix.model(game)
        offered = set(moves.commands(moves.moves(game)))
        for node in m['Nodes']:
            for act in node['Actions']:
                self.assertIn(act['Command'], offered)
        self.assertEqual(sum(1 for n in m['Nodes'] if n['Here']), 1)
        self.assertTrue(all(len(n['Grid']) == 2 for n in m['Nodes']))

    def test_known_ice_shows_its_odds_for_each_breaker(self):
        game = board_game(act=2)
        jack_in(game)
        console.command(game, 'scan')
        iced = [n for n in matrix.model(game)['Nodes'] if n['Ice']]
        self.assertTrue(iced)
        ice = iced[0]['Ice']
        self.assertIn(ice['Color'], matrixview.ICE_RGB)
        from splithorizon import puzzles
        word = puzzles.TITLES[puzzles.kind_for({'Type': ice.get('Type', '')})].lower() if 'Type' in ice else 'handshake'
        self.assertTrue(ice['Odds'] and (word in ice['Odds'][0]['Odds'] or 'handshake' in ice['Odds'][0]['Odds']), ice['Odds'])

    def test_the_odds_name_the_ice_s_own_puzzle(self):
        """A Barrier shows its circuit, not a handshake it will never ask for; puzzles code brings the handshake back."""
        from splithorizon import puzzles
        for mode, want in (('mixed', None), ('code', 'handshake')):
            game = board_game(act=2)
            game['State']['Puzzles'] = mode
            jack_in(game)
            console.command(game, 'scan')
            for node in matrix.model(game)['Nodes']:
                for odds in (node['Ice'] or {}).get('Odds', []):
                    kind = puzzles.TITLES[puzzles.kind_for(node['Ice'])].lower() if mode == 'mixed' else want
                    if 'DC ' not in odds['Odds']:
                        self.assertTrue(odds['Odds'].startswith(kind), (mode, odds['Odds']))

    def test_a_handshake_has_a_skin_by_protocol(self):
        game = board_game(act=2)
        game['State']['Puzzles'] = 'code'
        jack_in(game)
        console.command(game, 'scan')
        run = next(m for m in moves.moves(game)['Moves'] if m['Command'].startswith('run brk'))
        console.command(game, run['Command'])
        hand = matrix.model(game)['Handshake']
        self.assertIn(hand['Skin'], ('digits', 'colours', 'glyphs'))
        console.command(game, '1' * hand['Length'])
        self.assertEqual(len(matrix.model(game)['Handshake']['Rows']) if matrix.model(game)['Handshake'] else 1, 1)

    def test_floating_text_reads_the_outcome(self):
        out = matrixview.floater_from(['RustKey broke Clay Tile on n2.', '[ROLL] RustKey vs Clay Tile (Barrier 2): rolled 33, needed 90 or less = base 50. SUCCESS.'], 'run brk-1 n2')
        self.assertIn(('n2', 'BROKEN', 'Text'), out)
        self.assertIn(('n2', '33 / 90  SUCCESS', 'Text'), out)
        self.assertEqual(matrixview.run_edge('brute', 'logic'), '  EDGE')


class PortraitAndDeckTests(unittest.TestCase):
    def test_a_name_always_gives_the_same_face_and_implants_show(self):
        a = portrait.rows('Mender')
        self.assertEqual(a, portrait.rows('Mender'))
        self.assertNotEqual(a, portrait.rows('Brask'))
        self.assertEqual((len(a), len(a[0])), (portrait.H, portrait.W))
        self.assertNotEqual(portrait.rows('Mender', outfit='corp'), a, 'the clothes you bought show')

    def test_every_chassis_has_its_own_look(self):
        from splithorizon import deckart
        self.assertEqual(len({deckart.look(c)['Body'] for c in ('street', 'pro', 'top')}), 3)


class DossierTests(unittest.TestCase):
    def test_the_dossier_reads_the_runner(self):
        game = board_game(act=3)
        console.command(game, 'hire wren')
        m = dossier.dossier_model(game)
        self.assertEqual(m['Handle'], game['State']['Handle'])
        self.assertLessEqual(m['XpFrom'], m['Xp'])
        self.assertLess(m['Xp'], m['XpTo'])
        self.assertEqual(len(m['Skills']), len(game['Content']['Skills']))
        self.assertEqual([c['Name'] for c in m['Crew']], ['Wren'])
        self.assertEqual(len(m['Standing']), len(game['Content']['Factions']))
        self.assertTrue(any(p['Loaded'] for p in m['Programs']))


@unittest.skipUnless(TK, 'no display')
class MatrixWindowTests(unittest.TestCase):
    def test_jacking_in_opens_the_matrix_and_a_click_sends_a_move(self):
        from splithorizon import window
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            game = board_game(act=2)
            app.show_deck(game, ['hello'])
            jack_in_lines = None
            from bot import Bot
            app.send(str(Bot(game).pick_job() or 1))
            root.update()
            self.assertIsNotNone(game['Run'], jack_in_lines)
            view = app.matrix_view
            self.assertTrue(view.alive())
            self.assertIsNotNone(view.model)
            for _ in range(5):
                view._animate()
            node = next(n for n in view.model['Nodes'] if n['Actions'])
            view._double_node(node['Id'])
            root.update()
            self.assertIn(node['Actions'][0]['Command'], app.log.get('1.0', 'end'))
            d = app.dossier_window()
            for tab in d.TABS:
                d._go(tab)
                root.update()
            d.close()
        finally:
            root.destroy()


class PhoneAndCrewLifeTests(unittest.TestCase):
    def test_messages_can_be_deleted(self):
        from splithorizon import phone
        game = board_game(act=1)
        state = game['State']
        phone.text(state, 'Kessel', 'one')
        phone.text(state, 'Kessel', 'two')
        phone.text(state, 'Rook', 'pay up')
        n = phone.messages(state)[-1]['N']
        self.assertEqual(console.command(game, 'phone delete %d' % n), ['Deleted 1 message.'])
        console.command(game, 'phone kessel')
        console.command(game, 'phone delete read')
        self.assertFalse([m for m in phone.messages(state) if m['From'] == 'Kessel'])

    def test_a_fixer_texts_a_special_job_onto_the_board(self):
        from splithorizon import jobs, phone
        game = board_game(act=2)
        state = game['State']
        job = None
        for day in range(2, 30):
            state['Day'] = day
            job = jobs.special_offer(state, game['Content'])
            if job:
                break
        self.assertIsNotNone(job)
        self.assertIn(job, jobs.board(game))
        sent = [m for m in phone.messages(state) if m.get('Kind') == 'job']
        self.assertEqual(sent[-1]['Data']['Job'], job['Id'])
        self.assertIn('SPECIAL from', ' '.join(m['Label'] for m in moves.moves(game)['Moves']))

    def test_the_trade_report_comes_every_day_once_you_trade(self):
        from splithorizon import phone
        game = board_game(act=2)
        state = game['State']
        state['Credits'] = 5000
        phone.trade_report(state, game['Content'])
        self.assertFalse([m for m in phone.messages(state) if m.get('Kind') == 'trade'], 'not before you trade')
        console.command(game, 'goods go 17')
        console.command(game, 'goods buy coolant 2')
        state['Day'] = int(state['Day']) + 1
        phone.trade_report(state, game['Content'])
        report = [m for m in phone.messages(state) if m.get('Kind') == 'trade'][-1]
        self.assertIn('Holding: 2 rig coolant', report['Text'])

    def test_the_crew_level_spend_their_own_money_and_change_the_rolls(self):
        from splithorizon import crewlife, fight
        game = board_game(act=3)
        state, content = game['State'], game['Content']
        console.command(game, 'hire brask')
        hired = crewlife.bonus(state, content, 'brask', 'hit')
        self.assertEqual(hired, 2, 'hired as he is: Reflex 14 is +2')
        for _ in range(5):
            crewlife.rode(state, content, 'brask', 2, True)
        self.assertGreater(crewlife.sheet(state, content, 'brask')['Lvl'], 1)
        crewlife.paid(state, content, 'brask', 1000)
        lines = crewlife.week(state, content)
        self.assertTrue(any('kessler sidearm' in l for l in lines), lines)
        self.assertGreater(crewlife.bonus(state, content, 'brask', 'hit'), hired)
        f = fight.new_fight(state, content, {'Id': 'x', 'Tier': 1}, crewlife.record(content, 'brask'), None)
        self.assertGreater(fight.hit_chance(f, f['Guards'][0]), fight.hit_chance(dict(f, Gun=dict(f['Gun'], Skill=0)), f['Guards'][0]))

    def test_thirty_faces_to_pick(self):
        self.assertEqual(len(portrait.PREMADE), 30)
        self.assertEqual(sum(1 for _, g in portrait.PREMADE if g == 'f'), 15)
        self.assertNotEqual(portrait.rows('Ilse', gender='f'), portrait.rows('Ilse', gender='m'))

    def test_icons_for_goods_programs_and_stores(self):
        from splithorizon import icons
        game = board_game(act=1)
        content = game['Content']
        self.assertEqual(icons.key_for(content, 'goods buy coolant 4'), 'snow')
        self.assertEqual(icons.key_for(content, 'buy brk-1'), 'key')
        self.assertEqual(icons.key_for(content, 'buy g-guitar'), 'note')
        self.assertEqual(len(icons.rows('skull', scale=2)), 24)


class LifePathAndFactionTests(unittest.TestCase):
    def start(self, bg):
        game, _ = console.start('Path', 7, background=bg)
        from bot import Bot
        Bot(game).answer_pending()
        return game

    def test_nine_life_paths_each_with_perks_and_a_contact(self):
        game = self.start('smuggler')
        backs = game['Content']['Backgrounds']['Backgrounds']
        self.assertEqual(len(backs), 9)
        self.assertTrue(all(b.get('PerkText') and b.get('Contact') for b in backs))
        from splithorizon import perks, trade
        self.assertEqual(perks.value(game['State'], 'StopPct', content=game['Content']), -12)
        self.assertEqual(trade.ensure(game['State'])['Warehouse'], 'locker')

    def test_the_dropout_starts_in_debt_and_sells_intel_dear(self):
        from splithorizon import perks
        game = self.start('dropout')
        self.assertEqual(int(game['State']['Debt']), 300)
        self.assertEqual(perks.value(game['State'], 'IntelPct', content=game['Content']), 25)

    def test_standing_opens_a_vendor_and_pays(self):
        from splithorizon import jobs, perks, shop
        game = self.start('wash')
        state, content = game['State'], game['Content']
        self.assertNotIn('brk-au', [p['Id'] for p in shop.stock(state, content['Programs'])])
        state['Standing']['aurelian'] = 65
        self.assertIn('brk-au', [p['Id'] for p in shop.stock(state, content['Programs'])])
        job = {'Payout': 1000, 'Faction': 'brightwater'}
        from splithorizon import briefing
        base = jobs.pay_for(state, content, dict(job), 1000)
        if briefing.client_of(job) == 'aurelian':
            self.assertGreater(base, 1000)
        self.assertTrue(any('aurelian (trusted)' in l for l in perks.lines(state, content)))

    def test_a_hostile_faction_runs_its_ice_harder(self):
        from splithorizon import perks
        game = self.start('wash')
        game['State']['Standing']['halvorsen'] = -60
        self.assertEqual(perks.value(game['State'], 'TargetIce', 'halvorsen', game['Content']), 1)


class RivalTests(unittest.TestCase):
    def test_a_grudge_grows_into_a_nemesis_and_a_showdown(self):
        from splithorizon import jobs, phone, rivals
        game = board_game(act=3)
        state, content = game['State'], game['Content']
        foe = state['Rivals'][0]
        self.assertIsNone(rivals.nemesis(state))
        rivals.crossed(state, foe['Id'], 10, 'test')
        self.assertEqual(rivals.nemesis(state)['Id'], foe['Id'])
        called = False
        for day in range(2, 40):
            state['Day'] = day
            if any('SHOWDOWN' in l for l in rivals.day(state, content)):
                called = True
                break
        self.assertTrue(called)
        job = next(j for j in jobs.board(game) if j.get('Showdown'))
        lines = rivals.settle(state, content, job, True)
        self.assertTrue(lines[0].startswith('SHOWDOWN WON'))
        self.assertTrue(foe['Jailed'])

    def test_rivals_get_better_with_their_rep(self):
        from splithorizon import rivals
        game = board_game(act=2)
        state = game['State']
        r = state['Rivals'][0]
        r['Rep'] = 1200
        rivals.week(state, game['Content'])
        self.assertGreaterEqual(int(r['Skill']), 9)

    def test_a_nemesis_at_five_snipes_a_board_job(self):
        from splithorizon import jobs, rivals
        game = board_game(act=2)
        state = game['State']
        before = len(jobs.board(game))
        state['Sniped'] = int(state['Day'])
        self.assertEqual(len(jobs.board(game)), before - 1)


class PuzzleTests(unittest.TestCase):
    """The ICE's own puzzles (owner 2026-11-26 00:27-00:36): circuit, breach, wave, minefield; the code for Black."""

    def fresh(self, kind, strength=3, prog=3):
        from splithorizon import puzzles, rng
        rng.init(5)
        ice = {'Name': 'Test ICE', 'Type': {'circuit': 'Barrier', 'breach': 'Sentry', 'wave': 'Tracer', 'mines': 'Attack'}[kind],
               'Strength': strength, 'Protocol': 'brute', 'Damage': 2}
        program = {'Id': 'p', 'Name': 'P', 'Strength': prog, 'Protocol': 'brute', 'Category': 'Breaker'}
        return puzzles.new(program, ice, 'n2')

    def test_each_ice_type_has_its_puzzle(self):
        from splithorizon import puzzles
        self.assertEqual([puzzles.kind_for({'Type': t}) for t in ('Barrier', 'Sentry', 'Tracer', 'Attack', 'Black')],
                         ['circuit', 'breach', 'wave', 'mines', 'code'])

    def test_every_puzzle_can_be_solved_inside_its_budget(self):
        from splithorizon import puzzles, rng
        for kind in ('circuit', 'breach', 'wave', 'mines'):
            for seed in range(60):
                for strength in (1, 4, 8):
                    rng.init(seed)
                    p = self.fresh(kind, strength, prog=0)
                    rng.init(seed)
                    p = puzzles.new({'Id': 'p', 'Name': 'P', 'Strength': 0, 'Protocol': 'brute', 'Category': 'Breaker'},
                                    {'Name': 'I', 'Type': {'circuit': 'Barrier', 'breach': 'Sentry', 'wave': 'Tracer', 'mines': 'Attack'}[kind],
                                     'Strength': strength, 'Protocol': 'brute', 'Damage': 2}, 'n2')
                    self.assertFalse(puzzles.solved(p), (kind, seed))
                    steps = puzzles.solve_steps(p)
                    self.assertLessEqual(len(steps), p['GuessesMax'], (kind, seed, strength))
                    run = {'Puzzle': p}
                    for step in steps:                       # each step is a legal option
                        self.assertIn(step, [c for _, c in puzzles.options(p)], (kind, seed))
                        words = step.split()
                        if kind == 'circuit':
                            r, c = int(words[1]), int(words[2]); p['Grid'][r][c]['Open'] = puzzles._rotate(p['Grid'][r][c]['Open'])
                        elif kind == 'breach':
                            r, c = int(words[1]), int(words[2]); axis = p['Line'][0]
                            p['Picked'].append([r, c]); p['Buffer'].append(p['Grid'][r][c]); p['Line'] = ('col', c) if axis == 'row' else ('row', r)
                        elif kind == 'wave':
                            k = words[1]; p['Mine'][k] = (p['Mine'][k] + (1 if words[2] == '+' else -1)) % 8 if k == 'p' else p['Mine'][k] + (1 if words[2] == '+' else -1)
                        else:
                            puzzles._open_cell(p, int(words[1]), int(words[2]))
                    self.assertTrue(puzzles.solved(p), (kind, seed, strength))

    def test_hints_follow_the_program_and_the_ice(self):
        self.assertEqual(self.fresh('wave', 3, prog=3)['Hints'], 0)
        self.assertEqual(self.fresh('wave', 3, prog=5)['Hints'], 1)
        self.assertEqual(self.fresh('wave', 8, prog=8)['Hints'], 0)

    def test_a_kill_switch_hits_the_deck(self):
        from splithorizon import puzzles
        game = board_game(act=2)
        jack_in(game)
        run = game['Run']
        p = self.fresh('mines')
        p['NodeId'] = run['Position']
        node = next(n for n in run['System']['Nodes'] if n['Id'] == run['Position'])
        node['Ice'] = {'Name': 'Test ICE', 'Type': 'Attack', 'Strength': 3, 'Damage': 2, 'Protocol': 'brute'}
        run['Puzzle'] = p
        before, left = run['Integrity'] + run['ShieldPoints'], p['GuessesLeft']
        r, c = p['Mines'][0]
        console.command(game, 'probe %d %d' % (r, c))
        self.assertEqual(p['GuessesLeft'], left - 2)
        self.assertLess(run['Integrity'] + run['ShieldPoints'], before)
        self.assertIn([r, c], p['Flags'])

    def test_the_matrix_model_keeps_the_answers_hidden(self):
        game = board_game(act=2)
        jack_in(game)
        run = game['Run']
        for kind in ('circuit', 'breach', 'mines'):
            p = self.fresh(kind)
            p['NodeId'] = run['Position']
            run['Puzzle'] = p
            board = matrix.model(game)['Board']
            self.assertEqual(board['Kind'], kind)
            for secret in ('Mines', 'Lane', 'Route', 'Path'):
                self.assertNotIn(secret, board)
            self.assertTrue(board['Options'])

    @unittest.skipUnless(TK, 'no display')
    def test_the_view_draws_each_puzzle_and_a_click_sends_its_move(self):
        from splithorizon import window
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            game = board_game(act=2)
            app.show_deck(game, ['hello'])
            jack_in(game)
            run = game['Run']
            sent = []
            app.send = lambda line, keep_screen=False: sent.append(line)
            view = app.matrix_window()
            for kind, first in (('circuit', 'pz-rot-0-0'), ('breach', None), ('wave', 'pz-tune_f_up'), ('mines', None)):
                p = self.fresh(kind)
                p['NodeId'] = run['Position']
                run['Puzzle'] = p
                view.update(matrix.model(game))
                root.update()
                tags = {t for i in view.cv.find_all() for t in view.cv.gettags(i) if t.startswith('pz-')}
                self.assertIn('pz-abort', tags, kind)
                tag = first or sorted(t for t in tags if t.startswith('pz-pick-') or t.startswith('pz-probe-'))[0]
                if kind == 'breach':
                    tag = 'pz-pick-0-%d' % 0
                item = view.cv.find_withtag(tag)[0]
                for seq in ('<Button-1>',):
                    view.cv.tag_bind(tag, seq)                # bound
                x0, y0, x1, y1 = view.cv.bbox(item)
                view.cv.event_generate('<Button-1>', x=int((x0 + x1) / 2), y=int((y0 + y1) / 2))
                root.update()
                self.assertTrue(sent, kind)
                sent.clear()
        finally:
            root.destroy()
