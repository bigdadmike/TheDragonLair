"""AF-61 (Gandor 11:14, Shakespeare 11:11): the two half-hubs. The spoke comes back once (If noflag seen:<module>:<spoke>),
the hub reads its Done line, a plain go-on reaches the old next scene, and the gated commit reply stays as written.
The go-on and Done lines are Dexter's stand-ins for Shakespeare."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, game, rng

HALF = [('rain', 'woken-1', 'I ask Doc', 'woken-4', ('machine', 'warden'), 'old signal'),
        ('cross', 'cross-mid-room', 'Pru to play', 'cross-mid-ambush', ('pure', 'psion'), 'hum into my head')]


def start(origin, role, where):
    rng.init(7)
    st, _ = game.new_game(chargen.quick(origin, role, 'pit', 'Pat'), seed=7, tutor=False)
    game.goto(st, where)
    return st


def labels(st):
    return [l for l, _ in game.options(st)]


def pick(st, part):
    for l, c in game.options(st):
        if part in l:
            return game.command(st, c)
    raise AssertionError('no reply with %r in %r' % (part, labels(st)))


class HalfHubs(unittest.TestCase):
    def test_spoke_returns_then_go_on(self):
        for mod, hub, spoke, nxt, _, commit in HALF:
            st = start('pure', 'warden', '%s:%s' % (mod, hub))
            self.assertFalse(any(commit in l for l in labels(st)), hub)      # not this party's reply
            pick(st, spoke)
            for _ in range(4):
                if st['Scene'] == hub:
                    break
                game.command(st, game.options(st)[0][1])
            self.assertEqual(st['Scene'], hub)
            self.assertIn('seen:%s:%s' % (mod, hub), st['Flags'])
            left = labels(st)
            self.assertEqual(len(left), 1, (hub, left))                      # no dead end: the go-on is left
            game.command(st, game.options(st)[0][1])
            self.assertEqual(st['Scene'], nxt, hub)

    def test_done_line_on_return(self):
        for mod, hub, spoke, *_ in HALF:
            st = start('pure', 'warden', '%s:%s' % (mod, hub))
            done = game.scene(st)['Done']['Text'][0]
            pick(st, spoke)
            out = []
            for _ in range(4):
                if st['Scene'] == hub:
                    break
                out += game.command(st, game.options(st)[0][1]) or []
            self.assertIn(done, '\n'.join(str(x) for x in out), hub)

    def test_go_on_without_the_spoke(self):
        for mod, hub, spoke, nxt, *_ in HALF:
            st = start('pure', 'warden', '%s:%s' % (mod, hub))
            pick(st, 'heard enough')
            self.assertEqual(st['Scene'], nxt, hub)

    def test_commit_reply_stays(self):
        for mod, hub, spoke, nxt, (origin, role), commit in HALF:
            st = start(origin, role, '%s:%s' % (mod, hub))
            self.assertTrue(any(commit in l for l in labels(st)), (hub, labels(st)))


if __name__ == '__main__':
    unittest.main()
