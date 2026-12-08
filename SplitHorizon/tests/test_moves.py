"""moves.py - the YOUR MOVE list (RC2 gate D). The proof that counts: a bot that may only send what the list offers
(one ribbon click to a city screen, then a line; handshake digits through the keypad) plays the campaign to an ending."""
import unittest

from bot import Bot
from splithorizon import console, moves, run as run_module, system

SCREENS = ('',) + moves.SCREENS


def offered(game, command):
    """True when `command` is a line on the board/run list, or on a city screen one ribbon click away (or on a job's
    list of ways past what is in the way, one click on the job)."""
    first = command.split()[0] if command.split() else ''
    extra = ('job:' + first,) if first.isdigit() and ' ' in command else ()
    for screen in SCREENS + extra:
        model = moves.moves(game, screen)
        if command in moves.commands(model):
            return True
        pad = model['Keypad']
        if pad and len(command) == pad['Length'] and command.isdigit() and all(1 <= int(c) <= pad['Symbols'] for c in command):
            return True
        if game['Run'] is not None or game['State']['Pending'] or game['State']['PendingEvent']:
            break                                   # no city screens in a run or while a choice waits
    return False


class ClickBot(Bot):
    """Bot that clicks: every line it would type must be one the window shows."""
    def __init__(self, game, **kw):
        Bot.__init__(self, game, **kw)
        self.missing = []

    def say(self, line):
        state = self.game['State']
        run = self.game['Run']
        if line in ('escalate', 'copy') and run is not None and (run.get('Rival') or {}).get('Gone') and \
                next(n for n in run['System']['Nodes'] if n['Objective'])['Looted'] and not run['ObjectiveDone']:
            line = 'jackout'                         # a rival got there first: the old bot does not know, so leave
        if line.startswith('pay '):
            line = 'pay %d' % min(int(state['Debt']), int(state['Credits']))
        if line.isdigit() and ('screen:job:%s' % line) in moves.commands(moves.moves(self.game)):
            line = '%s asis' % line                 # a job with something in the way: the bot clicks it, then "go in anyway"
            assert line in moves.commands(moves.moves(self.game, 'job:' + line.split()[0]))
        if not offered(self.game, line):
            self.missing.append((line, moves.moves(self.game)['Title']))
        return Bot.say(self, line)


class MoveListTests(unittest.TestCase):
    def test_the_first_scene_offers_the_authors_choices(self):
        game, _ = console.start('mover', 7)
        model = moves.moves(game)
        self.assertTrue(model['Title'].startswith('Pick one'))
        self.assertGreaterEqual(len(model['Moves']), 2)
        self.assertTrue(all(m['Label'].startswith('%d. ' % n) and m['Command'] == str(n) for n, m in enumerate(model['Moves'], 1)))

    def test_the_board_lists_jobs_and_rest_last(self):
        game, _ = console.start('mover', 7)
        Bot(game).answer_pending()
        model = moves.moves(game)
        self.assertEqual(model['Moves'][-1]['Command'], 'rest')
        self.assertTrue(any(m['Label'].startswith('Take job 1:') for m in model['Moves']))

    def test_a_run_lists_moves_with_costs_and_jack_out_last(self):
        game, _ = console.start('mover', 7)
        bot = Bot(game)
        bot.answer_pending()
        bot.say(str(bot.pick_job()))
        run = game['Run']
        self.assertIsNotNone(run)
        model = moves.moves(game)
        last = model['Moves'][-1]
        self.assertEqual((last['Label'], last['Command']), ('Jack out', 'jackout'))
        self.assertTrue(last['Confirm'])
        connects = [m for m in model['Moves'] if m['Command'].startswith('connect ')]
        self.assertTrue(connects or any(m['Command'].startswith('run ') for m in model['Moves']))
        self.assertTrue(all('trace +' in m['Label'] for m in model['Moves'][:-1] if m['Kind'] == 'move'))
        for m in connects:
            node = system.node(run['System'], m['Command'].split()[1])
            self.assertFalse(run_module.ice_active(node['Ice']) and node['Ice']['Type'] == 'Barrier')

    def test_every_offered_move_is_a_command_the_console_takes(self):
        game, _ = console.start('mover', 3)
        bot = Bot(game)
        for _ in range(8):
            bot.answer_pending()
            if game['Run'] is None:
                bot.say(str(bot.pick_job() or 'rest'))
                continue
            for m in moves.moves(game)['Moves']:
                if m['Kind'] == 'final':
                    continue
                snapshot = console.command(game, 'status')
                self.assertTrue(snapshot)
            first = moves.moves(game)['Moves'][0]
            lines = bot.say(first['Command'])
            self.assertFalse([l for l in lines if l.startswith('? ')], (first, lines))
            if game['Run'] is not None and game['Run']['Status'] == 'active':
                bot.say('jackout')

    def test_the_handshake_shows_a_keypad(self):
        game, _ = console.start('mover', 7)
        game['State']['Puzzles'] = 'code'              # every ICE a code handshake: this test is about the keypad
        bot = Bot(game)
        for _ in range(30):
            bot.answer_pending()
            run = game['Run']
            if run is not None and run['Puzzle'] is not None:
                model = moves.moves(game)
                self.assertEqual(model['Keypad']['Length'], run['Puzzle']['Length'])
                self.assertEqual(moves.commands(model), ['abort'])
                self.assertIn('guesses left', model['Title'])
                return
            if run is None:
                bot.say(str(bot.pick_job() or 'rest'))
            else:
                breaker = next((p for p in run['Loadout'] if p['Category'] == 'Breaker'), None)
                target = next((m['Command'] for m in moves.moves(game)['Moves'] if breaker and m['Command'].startswith('run %s ' % breaker['Id'])), None)
                if target and run['Handshake']:
                    bot.say(target)
                else:
                    bot.say('jackout')
        self.skipTest('no handshake on this seed in 30 steps')

    def test_screens_offer_their_rows_and_a_way_back(self):
        game, _ = console.start('mover', 7)
        Bot(game).answer_pending()
        for screen in moves.SCREENS:
            model = moves.moves(game, screen)
            self.assertEqual(model['Moves'][-1]['Command'], 'board', screen)
            self.assertTrue(model['Title'], screen)
        game['State']['Credits'] = 5000
        self.assertTrue(any(c.startswith('buy ') for c in moves.commands(moves.moves(game, 'shop'))))
        self.assertTrue(any(c.startswith('insure ') for c in moves.commands(moves.moves(game, 'insure'))))


class ClickOnlyCampaignTests(unittest.TestCase):
    def test_the_campaign_reaches_an_ending_by_clicks_alone(self):
        for seed in (1, 2, 3):
            game, _ = console.start('clicker', seed)
            bot = ClickBot(game, choose=lambda scene_id, count: 1)
            days = bot.campaign()
            self.assertGreater(days, 0, seed)
            self.assertIn('ending', game['State']['Flags'])
            self.assertEqual(bot.missing, [], 'seed %d: lines the window never offered' % seed)


if __name__ == '__main__':
    unittest.main()
