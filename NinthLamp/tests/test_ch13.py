"""NL-115 (NetRunner 12-14): chapter 13, The Reckoning (the last chapter), built to Gandor's K23."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from ninthlamp import party, world
from ninthlamp.world import GAP


def W(flags=(), seed=5, ch='ch13'):
    class B: pass
    b = B(); old = world.World(chapter='ch08', seed=seed, heroes=party.ready_party(12))
    b.journal, b.items, b.flags = old.journal, ['hand-lamp'], ['key-holder=%s' % old.party[0]['Name']] + list(flags)
    return world.World(chapter=ch, seed=seed, heroes=old.party, carry=b)


def at(w, sid):
    w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
    return w


def pick(w, text):
    return w.pick(next(i for i, r in enumerate(w.replies()) if text in r))


class Chapter13(unittest.TestCase):
    def test_it_opens_and_all_four_ways_are_always_offered(self):
        self.assertEqual(W().scene['Id'], 'ch13:s01')
        for flags in ((), ('promise-to-his-face', 'promise-no-crown', 'promise-nobody-whole')):
            rs = at(W(flags), 'ch13:s05').replies()
            self.assertEqual(len(rs), 4)
            self.assertEqual(sum('THIS BREAKS YOUR PROMISE' in r for r in rs), 3 if flags else 0)
            for way in ('Light the lamp with his name', 'Say his name to him', 'takes the crown', 'walks into the lamp'):
                self.assertTrue(any(way in r for r in rs), way)

    def test_the_kings_name_is_a_gap_until_it_is_said_to_him(self):
        w = W(); self.assertEqual(w.words('{king}'), GAP)
        out = w._effects(['KING-NAMED']); self.assertEqual(w.words('{king}'), w.KING_NAME); self.assertTrue(any(w.KING_NAME in l for l in out))

    def _bought(self):
        """A party that bought all three in chapter 12, each with a different promise."""
        w = W(ch='ch12'); hero = w.party[1]
        hero['YearsGiven'] = 1; w.flags.append('rod-last=%s' % hero['Name']); w.struck_name()
        for h in w.party[:2]:
            w.journal.pay(w.journal.payable(h['Name'])[-1]['Id'])
        at(w, 'ch12:s05'); pick(w, 'say it to you before any lamp')
        at(w, 'ch12:s06'); pick(w, 'nobody pays')
        at(w, 'ch12:s07'); pick(w, 'wear your crown')
        return w

    def test_what_each_promise_bought_is_remembered(self):
        w = self._bought()
        for b in ('bought=name-bought:promise-to-his-face', 'bought=wife-walks:promise-nobody-whole', 'bought=lines-bought:promise-no-crown'):
            self.assertIn(b, w.flags)

    def test_breaking_a_promise_takes_back_what_it_bought(self):
        w = self._bought(); hero = w.party[1]; nm = w.flags_value('name-unstruck')
        self.assertNotIn(GAP, hero['Threads']['person'])
        w._effects(['BREAK-PROMISE to-his-face'])
        self.assertIn(GAP, hero['Threads']['person']); self.assertEqual(w.flags_value('struck-name'), nm); self.assertIn('struck-years', w.flags)
        self.assertNotIn('promise-to-his-face', w.flags); self.assertNotIn('name-bought', w.flags)
        w._effects(['BREAK-PROMISE nobody-whole']); self.assertNotIn('wife-walks', w.flags); self.assertIn('wife-taken-back', w.flags)
        back = [l for l in w.journal.lines if l.get('Bought')]; self.assertEqual(len(back), 2)
        out = w._effects(['BREAK-PROMISE no-crown'])
        self.assertTrue(all(l['Gone'] and l['Text'] is None and l.get('Kept') for l in back)); self.assertTrue(any('Two lines go back' in l for l in out))
        self.assertFalse(any(f.startswith('bought=') for f in w.flags))
        self.assertEqual(w._effects(['BREAK-PROMISE no-crown'])[1:], [])               # nothing left to take

    def test_the_crown_is_asked_twice_and_one_of_you_stays(self):
        w = at(W(), 'ch13:s08'); w.pick(0)
        self.assertEqual(w.scene['Stage'], 'choose'); self.assertEqual(len(w.price_choices()), 5)     # 0.15.5: the four, and "None of us"
        name = w.party[2]['Name']; w.choose_price(2); self.assertEqual(len(w.price_choices()), 2); self.assertEqual(len(w.party), 4)
        w.choose_price(1); self.assertEqual(len(w.price_choices()), 5)                  # "No": choose again
        w.choose_price(2); w.choose_price(0)
        self.assertEqual([h['Name'] for h in w.party].count(name), 0); self.assertEqual(len(w.party), 3); self.assertIn('crowned=%s' % name, w.flags)
        self.assertEqual(w.scene['Stage'], 'after')

    def test_walking_in_is_asked_twice_once_for_the_shadows_bearer_and_leaves_a_gap(self):
        w = at(W(), 'ch13:s09'); name = w.party[3]['Name']
        w.journal.add(name, 'A small thing only %s would keep.' % name)
        pick(w, 'steps into the cupped place'); w.choose_price(3); self.assertEqual(len(w.party), 4); w.choose_price(0)
        self.assertEqual(len(w.party), 3); self.assertIn('walked-in=%s' % name, w.flags)
        self.assertFalse(any(name in (l.get('Text') or '') or l.get('Who') == name for l in w.journal.lines))
        self.assertTrue(any(l.get('Who') == GAP for l in w.journal.lines))
        w = W(); bearer = w.party[0]['Name']; w.flags.append('forgotten=%s' % bearer); at(w, 'ch13:s09')
        pick(w, 'steps into the cupped place'); w.choose_price(0)
        self.assertEqual(len(w.party), 3); self.assertIn('walked-in=%s' % bearer, w.flags)   # asked once

    def test_stepping_back_returns_to_the_choice(self):
        w = at(W(), 'ch13:s09'); pick(w, 'Step back'); w.go_on(); self.assertEqual(w.scene['Id'], 'ch13:s05')

    def test_the_end(self):
        w = at(W(), 'ch13:s10'); out = pick(w, 'We heard'); out += w.go_on()
        self.assertTrue(any('THE END OF THE NINTH LAMP' in l for l in out)); self.assertTrue(w.over); self.assertIsNone(w.next_chapter_id())


if __name__ == '__main__':
    unittest.main()
