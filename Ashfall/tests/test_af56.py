"""AF-56 (Gandor AF-54, 12-09): six more hubs by the tam-camp recipe. Every spoke can be done once and comes back to the hub;
the hub reads its Done line on the way back; the go-on reaches the old next scene. Words: scribe\\af54-hub-go-on-lines.md."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, game, rng

HUBS = [('post', 'post-crops-1', 'post-crops-4'), ('rain', 'seeds-1', 'seeds-4'), ('rain', 'vane-1', 'vane-4'),
        ('mall', 'mall-mid-regroup', 'mall-mid-plan'), ('north', 'north-mid-camp', 'north-mid-plan'),
        ('psalm', 'psalm-mid-regroup', 'psalm-mid-route')]


class Hubs(unittest.TestCase):
    def test_every_hub(self):
        for mod, hub, nxt in HUBS:
            rng.init(7)
            st, _ = game.new_game(chargen.quick('pure', 'warden', 'pit', 'Pat'), seed=7, tutor=False)
            st['Flags'] += ['psalm-ottoline-ally', 'psalm-crake-ally']
            game.goto(st, '%s:%s' % (mod, hub))
            done = set()
            for _ in range(12):
                opts = game.options(st)
                sp = [(l, c) for l, c in opts if not l.startswith('"') or True]
                spokes = [c for l, c in opts if c not in done and not any(w in l for w in ('Let us', 'We have talked', 'On your feet', 'Somebody has to', 'That is what', 'I have seen', 'I know what'))]
                if not spokes:
                    break
                c = spokes[0]; done.add(c)
                game.command(st, c)
                for _ in range(4):                        # through the spoke's own reply, back to the hub
                    if st['Scene'] == hub:
                        break
                    game.command(st, game.options(st)[0][1])
                self.assertEqual(st['Scene'], hub, (mod, hub, c))
            left = [l for l, _ in game.options(st)]
            self.assertEqual(len(left), 1, (hub, left))   # only the go-on
            game.command(st, game.options(st)[0][1])
            self.assertEqual(st['Scene'], nxt, hub)


if __name__ == '__main__':
    unittest.main()
