"""NetRunner N7 (2026-11-30, Doc's 19:02 offer): the act finales (Shakespeare, SH2 voice batch 3). crewjobs.offer picks
the finale whose Act is the current act, on the once-an-act flag the heist always used; the finale lends an existing
crew-job record its From and its Line; its Brief opens the job and its Won or Blown lines close it. With no
data/finales.json nothing changes. The fixture is Shakespeare's file as he delivered it at 19:32 (be5825cc)."""
import json
import os
import unittest

from helpers import ROOT
from splithorizon import console, crew, crewjobs, jobs, party, phone

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, 'fixtures', 'sh2_finales_batch3.json'), encoding='utf-8') as _handle:
    BATCH3 = json.load(_handle)
ROLES = ('decker', 'gun', 'face', 'rigger', 'mage')


def start(role='gun', seed=7, finales=True):
    game, _ = console.start('michael', seed, role=role)
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['Content']['Finales'] = {int(f['Act']): dict(f) for f in BATCH3['Finales']} if finales else {}
    return game


def is_finale(job):
    return bool(job) and 'Finale' in job


class TheFile(unittest.TestCase):
    def test_every_finale_uses_a_record_that_exists_and_a_line_that_fills(self):
        game = start()
        records = {j['Id']: j for j in crewjobs.rules(game['Content'])['Jobs']}
        self.assertEqual(sorted(game['Content']['Finales']), [1, 2, 3, 4, 5])
        for act, f in game['Content']['Finales'].items():
            self.assertIn(f['UsesJob'], records, act)
            self.assertEqual(f['Parts'], records[f['UsesJob']]['Parts'], 'the parts he copied are the record\'s')
            self.assertTrue((f['Line'] % {'name': 'N', 'tier': 1, 'pay': 2, 'due': 3}).startswith('Finale: N, tier 1, 2 cr, open to day 3.'))
            for role in ROLES:
                self.assertEqual(len([l for l in f['Brief'] if l.startswith('[if role:%s]' % role)]), 1, (act, role))
            self.assertTrue(f['Won'] and f['Blown'])

    def test_the_real_file_is_read_from_data_when_it_is_there(self):
        content = {}
        got = crewjobs.finales(content)
        there = os.path.isfile(os.path.join(ROOT, 'data', 'finales.json'))
        self.assertEqual(bool(got), there, 'no file, no finales')
        self.assertIs(crewjobs.finales(content), got, 'read once')

    def test_a_broken_file_is_no_finales(self):
        import tempfile
        real = crewjobs.os.path.join
        with tempfile.TemporaryDirectory() as folder:
            for text in ('{broken', '[1, 2]', '{"Finales": 5}', '{"Finales": [3, {"NoAct": 1}, {"Act": "x"}]}'):
                path = os.path.join(folder, 'finales.json')
                with open(path, 'w', encoding='utf-8') as handle:
                    handle.write(text)
                crewjobs.os.path.join = lambda *parts: path if parts[-1] == 'finales.json' else real(*parts)
                try:
                    self.assertEqual(crewjobs.finales({}), {}, text)
                finally:
                    crewjobs.os.path.join = real
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('{"Finales": [3, {"NoAct": 1}, {"Act": 2, "UsesJob": "frontdoor"}]}')
            crewjobs.os.path.join = lambda *parts: path if parts[-1] == 'finales.json' else real(*parts)
            try:
                self.assertEqual(crewjobs.finales({}), {2: {'Act': 2, 'UsesJob': 'frontdoor'}}, 'a bad row is passed over; the good one stays')
            finally:
                crewjobs.os.path.join = real
            with open(path, 'w', encoding='utf-8') as handle:
                json.dump(BATCH3, handle)
            crewjobs.os.path.join = lambda *parts: path if parts[-1] == 'finales.json' else real(*parts)
            try:
                self.assertEqual(sorted(crewjobs.finales({})), [1, 2, 3, 4, 5])
            finally:
                crewjobs.os.path.join = real


class TheOffer(unittest.TestCase):
    def test_with_no_finales_it_is_as_it_was(self):
        game = start(finales=False)
        state = game['State']
        self.assertFalse('heist-offered-1' in state['Flags'])
        for _ in range(3):
            job = crewjobs.offer(state, game['Content'])
            self.assertFalse(is_finale(job))
            self.assertTrue(job is None or job['CrewJob'] != 'heist', 'no heist before act 3')
        self.assertNotIn('heist-offered-1', state['Flags'])
        state['Act'] = 3
        job = crewjobs.offer(state, game['Content'])
        self.assertEqual((job['CrewJob'], is_finale(job), job['Special']['From']), ('heist', False, 'Odile'))

    def test_each_act_gets_its_own_once(self):
        want = {1: ('convoy', 'Mirelle', 'The Pawn Shop\'s Other Book', 0), 2: ('frontdoor', 'Ozzie', 'Brightwater Fourteen, By The Front', 0),
                3: ('heist', 'Odile', 'The Copy\'s Paymaster', 4), 4: ('heist', 'Sallow Jack', 'The Hunter List', 4), 5: ('heist', 'Mother Nine', 'The Key To The Floor', 4)}
        game = start()
        state, content = game['State'], game['Content']
        records = {j['Id']: j for j in crewjobs.rules(content)['Jobs']}
        days = int(crewjobs.rules(content).get('Days', 3))
        for act in (1, 2, 3, 4, 5):
            state['Act'] = act
            job = crewjobs.offer(state, content)
            uses, sender, title, more = want[act]
            self.assertEqual((job['CrewJob'], job['Special']['From'], job['Finale']), (uses, sender, {'Act': act, 'Title': title}))
            self.assertEqual(job['Parts'], records[uses]['Parts'], 'the record\'s parts')
            self.assertEqual(job['Special']['Due'], int(state['Day']) + days + more, 'the record\'s days')
            self.assertEqual(job.get('Spotlight'), records[uses].get('Spotlight'))
            self.assertEqual(int(job['Tier']), min(3, act))
            self.assertIn('crew job from %s' % sender, job['Brief'])
            self.assertIn('heist-offered-%d' % act, state['Flags'])
            self.assertIn(job['Id'], [j['Id'] for j in jobs.board(game)], 'on the board')
            for _ in range(4):
                self.assertFalse(is_finale(crewjobs.offer(state, content)), 'once an act')
        state['Act'] = 6
        job = crewjobs.offer(state, content)
        self.assertEqual((job['CrewJob'], is_finale(job)), ('heist', False), 'an act with no finale: the heist, as before')

    def test_the_text_is_the_finales_own_line(self):
        game = start()
        state = game['State']
        texts = []
        real = phone.text
        phone.text = lambda st, sender, words, *more: texts.append((sender, words))
        try:
            job = crewjobs.offer(state, game['Content'])
        finally:
            phone.text = real
        self.assertEqual(len(texts), 1)
        sender, words = texts[0]
        self.assertEqual(sender, 'Mirelle')
        self.assertEqual(words, 'Finale: %s, tier 1, %d cr, open to day %d. The pawn shop you robbed keeps a second book, and it moves by van tonight. Drone, deck, drive. It is on your board now.'
                         % (job['Name'], int(job['Payout']), job['Special']['Due']))

    def test_the_pay_is_the_records_bonus(self):
        a, b = start(), start(finales=False)
        fin = crewjobs.offer(a['State'], a['Content'])
        r = crewjobs.rules(b['Content'])
        convoy = next(j for j in r['Jobs'] if j['Id'] == 'convoy')
        plain = crewjobs._make(b['State'], b['Content'], r, convoy, 1)
        self.assertEqual((fin['Payout'], fin['Name']), (plain['Payout'], plain['Name']), 'same day, same seed, same record: the same job under other words')

    def test_a_finale_can_wait_for_its_moment(self):
        game = start()
        state, content = game['State'], game['Content']
        content['Finales'][1]['When'] = 'flag:a1-first-win-seen'
        state['Scenes'] = [s for s in state['Scenes'] if s != 'a1-first-win']
        for _ in range(3):
            self.assertFalse(is_finale(crewjobs.offer(state, content)))
        self.assertNotIn('heist-offered-1', state['Flags'], 'the once-an-act flag is not spent while it waits')
        state['Scenes'] = list(state['Scenes']) + ['a1-first-win']
        self.assertEqual(crewjobs.offer(state, content)['Finale']['Act'], 1)

    def test_while_a_finale_waits_the_plain_heist_does_not_take_its_place(self):
        game = start()
        state, content = game['State'], game['Content']
        state['Act'] = 3
        content['Finales'][3]['When'] = 'wins:99'
        for _ in range(5):
            job = crewjobs.offer(state, content)
            self.assertFalse(is_finale(job))
        self.assertNotIn('heist-offered-3', state['Flags'])

    def test_a_finale_that_names_no_real_record_is_passed_over(self):
        game = start()
        state, content = game['State'], game['Content']
        content['Finales'][1]['UsesJob'] = 'no-such-job'
        self.assertEqual(crewjobs.finale_for(state, content), (None, None))
        self.assertFalse(is_finale(crewjobs.offer(state, content)))
        self.assertNotIn('heist-offered-1', state['Flags'])


class TheWords(unittest.TestCase):
    def test_the_brief_is_told_to_whoever_the_runner_is(self):
        for role in ROLES:
            game = start(role)
            state, content = game['State'], game['Content']
            job = crewjobs.offer(state, content)
            lines = crewjobs.brief_lines(state, content, job)
            f = content['Finales'][1]
            self.assertEqual(lines[:3], ['', '---- FINALE: The Pawn Shop\'s Other Book ----', f['Brief'][0]])
            mine = next(l for l in f['Brief'] if l.startswith('[if role:%s]' % role))[len('[if role:%s] ' % role):]
            self.assertIn(mine, lines, role)
            self.assertFalse([l for l in lines if l.startswith('[if')], 'no marker is printed')
            others = [l.split('] ', 1)[1] for l in f['Brief'] if l.startswith('[if role:') and not l.startswith('[if role:%s]' % role)]
            self.assertFalse([l for l in others if l in lines], 'and nobody else\'s line')
            state['Companion'] = True
            with_it = crewjobs.brief_lines(state, content, job)
            state['Companion'] = False
            without = crewjobs.brief_lines(state, content, job)
            self.assertEqual([l for l in with_it if l not in without], [f['Brief'][-1]], 'the companion speaks only when it can')

    def test_won_and_blown(self):
        game = start()
        state, content = game['State'], game['Content']
        state['Companion'] = True
        job = crewjobs.offer(state, content)
        f = content['Finales'][1]
        self.assertEqual(crewjobs.after_lines(state, content, job, True), f['Won'])
        self.assertEqual(crewjobs.after_lines(state, content, job, False), f['Blown'])
        state['Companion'] = False
        self.assertEqual(crewjobs.after_lines(state, content, job, True), f['Won'][:1])
        plain = dict(job)
        plain.pop('Finale')
        self.assertEqual((crewjobs.brief_lines(state, content, plain), crewjobs.after_lines(state, content, plain, True)), ([], []))
        content['Finales'] = {}
        self.assertEqual((crewjobs.brief_lines(state, content, job), crewjobs.after_lines(state, content, job, True)), ([], []), 'a save with a finale job and no file')


class Played(unittest.TestCase):
    def play(self, seed):
        game = start('gun', seed)
        state = game['State']
        state['Credits'], state['Act'] = 20000, 3
        state['Flags'].append('met-wren')
        for who in ('odile', 'wren', 'dutch'):
            k = 0
            while console.prompt(game) == 'choice' and k < 30:
                console.command(game, '1')
                k += 1
            console.command(game, 'hire %s' % who)
        job = crewjobs.offer(state, game['Content'])
        self.assertEqual((job['CrewJob'], job['Finale']['Act']), ('heist', 3))
        self.assertEqual(jobs.special_needs(state, game['Content'], job), '')
        console.command(game, 'party watch on')
        number = next(n for n, j in enumerate(jobs.board(game), 1) if j['Id'] == job['Id'])
        wins = int(state['Wins'])
        out = [str(l) for l in console.command(game, 'take %d' % number)]
        for _ in range(900):
            if not (game['Run'] is not None or game.get('Fight') or game.get('Desk') or game.get('Getaway') or game.get('Ritual')):
                break
            who, line = party.bot_line(game)
            out += [str(l) for l in console.command(game, line)]
        return game, out, int(state['Wins']) > wins

    def test_a_finale_played_through_opens_with_its_brief_and_closes_with_what_it_came_to(self):
        seen = set()
        for seed in (7, 8, 11, 12):
            game, out, won = self.play(seed)
            f = game['Content']['Finales'][3]
            self.assertEqual(out.count('---- FINALE: The Copy\'s Paymaster ----'), 1)
            at = out.index('---- FINALE: The Copy\'s Paymaster ----')
            self.assertEqual(out[at + 1], f['Brief'][0])
            self.assertIn(next(l for l in f['Brief'] if l.startswith('[if role:gun]'))[len('[if role:gun] '):], out)
            good, bad = f['Won'][0], f['Blown'][0]
            self.assertEqual((out.count(good), out.count(bad)), (1, 0) if won else (0, 1), 'seed %d: one ending, the right one' % seed)
            end = out.index(good if won else bad)
            credits = max(i for i, l in enumerate(out) if l.startswith('Credits: '))
            self.assertLess(at, end)
            self.assertLess(end, credits, 'with the debrief, before the Credits line')
            self.assertIsNone(game['Job'])
            seen.add(won)
        self.assertTrue(seen, 'played')


if __name__ == '__main__':
    unittest.main()
