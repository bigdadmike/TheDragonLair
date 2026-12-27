"""0.4.22: every card has a picture, painted or a stand-in, and the words over it can still be read."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "view"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
if "--shots" not in sys.argv:
    sys.argv += ["--shots", "-"]
import play as V
import pictures as P
from radfall import cards as C, engine as E, bots as B


class Pictures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = V.App()

    def ids(self, c):
        fs = c.get("factions", [])[:2]
        return [V.faction_colour(f, self.app.table) for f in fs] or [self.app.colour_of(c)], [self.app.fac.get(f, {}).get("group") for f in fs]

    def test_every_painted_picture_belongs_to_a_card_and_opens(self):
        names = [f[:-4] for f in os.listdir(P.ART) if f.endswith(".jpg")]
        self.assertGreaterEqual(len(names), 520)
        for n in names:
            self.assertIn(n, self.app.cards)
            w, h = V.pygame.image.load(P.painted(self.app.cards[n])).get_size()
            self.assertGreaterEqual(w, 64)
            self.assertGreaterEqual(h, 64)

    def test_every_kind_of_card_has_a_shape_and_every_faction_a_sign(self):
        for c in self.app.cards.values():
            self.assertIn(c["kind"], P.KIND, c["name"])
        self.assertEqual({v["group"] for v in self.app.fac.values()}, {"hollow", "road", "spire", "ring", "glow", "glass", "rust", "choir"})

    def test_a_card_with_no_painting_gets_the_same_stand_in_every_time(self):
        unpainted = [c for c in self.app.cards.values() if not P.painted(c)]
        self.assertEqual(len(unpainted), 0)
        seen = {}
        for c in list(self.app.cards.values())[::11]:          # 0.4.42: all 520 of 520 are painted; keep checking stand_in() determinism
            a, b = (V.pygame.image.tobytes(P.stand_in(c, *self.ids(c)), "RGB") for _ in range(2))
            self.assertEqual(a, b)
            self.assertNotIn(a, seen)
            seen[a] = c["name"]
        self.assertGreaterEqual(len(seen), 10)

    def test_a_broken_picture_file_falls_back(self):
        c = dict(self.app.cards["rf_road_001"], id="rf_broken")
        p = os.path.join(P.ART, "rf_broken.jpg")
        with open(p, "wb") as f:
            f.write(b"not a picture")
        try:
            self.assertEqual(P.whole(c, *self.ids(c)).get_size(), (P.W, P.H))
        finally:
            os.remove(p)

    def test_a_token_can_be_drawn(self):
        t = {"id": "token", "name": "Scrap", "kind": "Token", "type": "Token", "factions": [], "cost": {}}
        self.assertEqual(P.whole(t, *self.ids(t)).get_size(), (P.W, P.H))

    def test_tokens_of_two_names_do_not_share_a_picture(self):
        a, b = ({"id": "token", "name": n, "kind": k, "factions": []} for n, k in (("Goat", "Survivor"), ("Cart", "Rig")))
        self.assertIsNot(P.whole(a, *self.ids(a)), P.whole(b, *self.ids(b)))


class TheLogKeepsItsNewestLines(unittest.TestCase):
    """By hand: the picture lay over the newest lines, and the pointer often rests on a card while the rival plays."""
    def drawn(self, acting):
        app = V.App()
        ks = sorted(k for k in app.decks if not k.startswith("my-"))
        app.g = E.Game(app.decks[ks[0]], app.decks[ks[1]], humans=(True, False), seed=3, cards=app.cards, factions=app.fac)
        while app.g.pending["kind"] != "main":
            app.g.answer(B.choose(app.g))
        app.g.log += ["line %d" % i for i in range(60)]
        app.stage, app.acting, app.hover = "table", acting, app.cards["rf_glass_001"]
        said, pics, draw = [], [], app.text
        app.text = lambda t, pos, *a, **k: (said.append((t, pos[1])), draw(t, pos, *a, **k))[1]
        cut = app.picture
        app.picture = lambda c, r, *a: (pics.append(tuple(r)), cut(c, r, *a))[1]
        app.draw_table()
        return dict(said), (965, 484, 304, 228) in pics

    def test_above_the_picture_on_your_turn(self):
        said, pic = self.drawn(False)
        self.assertTrue(pic)
        self.assertLess(said["line 59"], 475)

    def test_the_whole_log_while_the_rival_plays(self):
        said, pic = self.drawn(True)
        self.assertFalse(pic)
        self.assertIn("line 45", said)


class SmallThings(unittest.TestCase):
    def test_the_snare_says_what_spending_an_attacker_does(self):
        cards = C.load_cards()
        for n in ("Refraction Snare", "Stun Baton"):
            c = next(c for c in cards.values() if c["name"] == n)
            self.assertIn("Spending an attacker takes it out of the fight.", V.X.keyword_notes(c))

    def test_the_second_line_of_every_choice_on_the_welcome_fits_whole(self):
        app = V.App()
        app.waiting = {"names": ["The Changed", "The Sealed"], "round": 12, "life": [30, 30], "humans": [True, True]}
        app.pick.update(diff="thick", dice="game", you="glass", rival="rust")
        cut = []
        def text(t, pos, font="s", col=V.INK, maxw=None):
            if maxw and app.f[font].size(t)[0] > maxw:
                cut.append(t)
        app.text = text
        app.draw_welcome()
        self.assertEqual(cut, [])
        room = min(r.w for r, a in app.zones if a[0] == "pick" and a[1] == "you") - 8 - 60      # the Chief's name stops before the picture
        for d in app.decks.values():
            self.assertLessEqual(app.f["s"].size("Chief: " + V.short_name(app.cards[d["citadel"]["chief"]]))[0], room)

    def test_the_winners_chief_is_on_the_end_page_and_every_chief_on_the_welcome(self):
        app = V.App()
        shown, cut = [], app.picture
        app.picture = lambda c, r, *a: (shown.append(c["name"]), cut(c, r, *a))[1]
        app.pick.update(diff="thick", dice="game")
        app.draw()
        self.assertEqual(sorted(shown), sorted(app.cards[d["citadel"]["chief"]]["name"] for k, d in app.decks.items()))
        self.assertEqual(len(set(shown)), 8)
        app.g = E.Game(app.decks["glass"], app.decks["rust"], names=("The Lens", "The Rusted"), humans=(True, False), seed=3, cards=app.cards, factions=app.fac)
        app.g.over = {"winner": 1, "why": "Last One Standing: x"}
        app.stage = "table"
        del shown[:]
        app.draw()
        self.assertIn("Bramwel, Red-Ox Foreman", shown)


class CardFile(unittest.TestCase):
    def test_the_eight_no_spell_texts_are_in_the_file_itself(self):
        self.assertEqual([f for f in os.listdir(os.path.join(C.DATA, "overlays")) if f.endswith(".json") and "spell" in f], [])
        for c in C.load_cards().values():
            self.assertNotIn("spell", c.get("show", "").lower(), c["name"])


if __name__ == "__main__":
    unittest.main()
