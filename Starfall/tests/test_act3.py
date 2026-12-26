"""SF-15 (Shakespeare, 2026-12-08): act III, Starfall, as a module (scribe\\act3-starfall.md, act3-epilogue-cards.md): it fires
at a port from day 290, 'Not yet' asks again at the next port, every way leads to one of four endings, each ending's
epilogue shows only the people the captain met, and the game goes on after."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, sector  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh(day=295):
    st = game.load(FIX)
    st['Out'], st['Day'] = [], day
    for f in ('boat-found', 'orrery-seen', 'lastlight-seen', 'turn-seen', 'lorne-seen', 'won-seen', 'lien-seen'):
        st['Flags'].append(f)                       # the act II beats are behind her: only act III is left to fire
    return st


def pick(st, words):
    """Choose the live reply that starts with these words."""
    sc = game.scene(st)
    live = [c for c in sc.get('Choices', []) if game.shows(st, c)]
    i = next(k for k, c in enumerate(live) if c['Text'].startswith(words))
    game._scene_act(st, 'pick:%d' % i)


class ActThree(unittest.TestCase):
    def test_every_goto_lands(self):
        sc = game.modules()['starfall3']['Scenes']
        for sid, s in sc.items():
            for c in s['Choices']:
                self.assertTrue(c.get('Goto', 'end') == 'end' or c['Goto'] in sc, (sid, c.get('Goto')))
        self.assertNotIn('[CHECK', str(sc))

    def test_fires_from_day_290_and_asks_again_after_not_yet(self):
        st = fresh(280)
        self.assertNotEqual(game._story_port(st), 'starfall3:sf3-1')
        st['Day'] = 291
        self.assertEqual(game._story_port(st), 'starfall3:sf3-1')
        self.assertIsNone(game._story_port(st))                       # not twice at the same port
        st['ShoalAsk'] = 'elsewhere'
        self.assertEqual(game._story_port(st), 'starfall3:sf3-1')     # the next port asks again

    def run_to(self, ending, words):
        st = fresh()
        game.scene_start(st, 'starfall3:sf3-1')
        pick(st, '"Fuel up.')
        self.assertIn('sf3-going', st['Flags'])
        pick(st, 'Let her keep')
        pick(st, 'Hold station')
        pick(st, 'Watch.')
        pick(st, '"Then talk')
        pick(st, '"They are here.')                     # no SF-14 flags: the letters are aboard
        pick(st, words)
        pick(st, 'THE END.')
        self.assertIn('ending-' + ending, st['Flags'])
        self.assertEqual(st['Scene']['Id'], 'sf3-e-' + ending)
        lines = game._lines(st, game.scene(st)['Text'])
        pick(st, 'Turn the page.')
        self.assertEqual(st['Scene']['Id'], 'sf3-after')              # SF-42 slice 4: the ledger and life, then the choice
        pick(st, 'Keep flying.')
        self.assertIn('kept-flying', st['Flags'])
        self.assertIsNone(st['Scene'])                                # the game goes on, because she said so
        self.assertIsNone(game._story_port(st))                       # and act III does not come back
        return st, lines

    def test_four_endings(self):
        for ending, words in (('paid-off', 'PAY THEM'), ('signed-on', 'SIGN THEM'), ('paper-called', 'CALL THE'), ('sent-long', 'SEND THEM')):
            st, lines = self.run_to(ending, words)
            self.assertGreaterEqual(st['Day'], 301, ending)
            self.assertEqual(lines[0], 'AFTERWARDS.')
            self.assertTrue(any(l.startswith('Warrant Officer Edmund Pryce.') for l in lines))      # lastlight-seen
            self.assertFalse(any(l.startswith('Lieutenant Ada Corwen.') for l in lines))            # never met her
            self.assertFalse(any(l.startswith('Commander Edwin Tresham.') for l in lines))

    def test_the_letters_by_flag(self):
        st = fresh()
        st['Flags'] += ['letters-to-wake']
        game.scene_start(st, 'starfall3:sf3-6')
        texts = [c['Text'] for c in game.scene(st)['Choices'] if game.shows(st, c)]
        self.assertEqual(texts, ['"I traded them for the truth. I am sorry."'])


    def test_sf42_the_open_leads_at_the_shoal_and_whose_flag(self):
        st = fresh()
        st['Flags'] += ['wake-ribbon', 'cruiser-awaits', 'chain-varn', 'told-sarai']
        game.scene_start(st, 'starfall3:sf3-3')
        lines = game._lines(st, game.scene(st)['Text'])
        self.assertTrue(any('ribbon on her mast' in l for l in lines))
        self.assertTrue(any('still awaiting orders' in l for l in lines))
        self.assertFalse(any('Home Fleet grey' in l for l in lines))
        game.scene_start(st, 'starfall3:sf3-8b')
        flags = [l for l in game._lines(st, game.scene(st)['Text']) if l.startswith('The flag is')]
        self.assertEqual(len(flags), 1)
        self.assertIn('Varn', flags[0])


    def test_sf42_a_captain_who_never_answered_hears_it_in_a_bar(self):
        st = fresh(331)
        self.assertEqual(game._story_port(st), 'starfall3:sf3-missed')
        game.scene_start(st, 'starfall3:sf3-missed')
        pick(st, '"So would I."')
        self.assertIn('ending-sent-long', st['Flags'])
        self.assertEqual(st['Scene']['Id'], 'sf3-e-sent-long')
        pick(st, 'Turn the page.')
        pick(st, 'Keep flying.')
        self.assertIsNone(game._story_port(st))


    def test_sf42_tresham_keeps_his_letter(self):
        st = fresh()
        st['Flags'] += ['tresham-read-his-letter', 'chain-wake']
        game.scene_start(st, 'starfall3:sf3-e-paid-off')
        lines = game._lines(st, game.scene(st)['Text'])
        i = next(k for k, l in enumerate(lines) if l.startswith('Commander Edwin Tresham.'))
        self.assertTrue(lines[i + 1].startswith('He keeps the letter.'))

    def test_sf42_after_the_end_the_ledger_page_and_end_the_voyage(self):
        st = fresh(301)
        st['Flags'] += ['ending', 'ending-sent-long']
        game.scene_start(st, 'starfall3:sf3-after')
        st['Screen'] = 'scene'
        page = game.body(st) if hasattr(game, 'body') else game.voyage_page(st)
        self.assertTrue(any("THE CAPTAIN'S LEDGER AND LIFE" in l for l in page))
        self.assertTrue(any('The ending: SENT LONG.' in l for l in page))
        self.assertTrue(any('The log is open, Captain.' in l for l in page))
        pick(st, 'End the voyage here.')
        self.assertEqual(st['Screen'], 'over')
        self.assertIn('Log closed, day 301', st['Over'])
        self.assertEqual([c for _, c in game.options(st)], ['restart'])


if __name__ == '__main__':
    unittest.main()
