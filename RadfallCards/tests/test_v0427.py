"""0.4.27: the painted table, the movement on it, All, why nobody could block, a rival that counts its own toll, and Gandor's card file v0.4.10."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import B, C, CARDS, DECKS, E, FAC, S, X, window
from test_v0417 import Table, named

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Cards(unittest.TestCase):
    def test_the_toll_is_on_the_card_itself(self):
        self.assertEqual([f for f in os.listdir(os.path.join(C.DATA, "overlays")) if f.endswith(".json")], [])
        c = CARDS["rf_pair_013"]
        self.assertIn("While this is ready, opponents' survivors attacking you cost 1 each.", c["show"])
        self.assertTrue(any(C.TEXT["gate_ready"].match(" ".join(e["args"])) for e in c["effects"] if e["do"] == "text"))

    def test_a_game_left_in_the_two_builds_before_opens(self):
        for old in ("a54f62da72dc", "bde19b4962e4"):
            self.assertEqual(S.SAME_CARDS[old], {})
        self.assertEqual(S.cards_stamp()["version"], "0.4.11")


class WhyNot(unittest.TestCase):
    def fight(self, words, mine):
        """The rival's attacker comes at whoever I have; what the list says."""
        t = Table()
        g = t.g
        a = t.guy("Kite", 3, 3, 0, *words)
        for i, w in enumerate(mine):
            t.guy("Home %d" % i, 2, 2, 1, *w)
        return g, a

    def test_aloft_and_no_spotter(self):
        g, a = self.fight(["Aloft"], [[], []])
        self.assertEqual(g.why_not(g.survivors(1), a), "it is Aloft, so only a Spotter or somebody Aloft can")

    def test_said_in_the_list_when_the_blow_lands(self):
        for words, home, want in ((["Aloft"], [[]], True), (["Aloft"], [["Spotter"]], False), ([], [[]], False), (["Aloft"], [], False)):
            g, a = self.fight(words, home)
            n = len(g.log)
            i = next(k for k, o in enumerate(g.pending["options"]) if o["tag"] == "fight") if any(o["tag"] == "fight" for o in g.pending["options"]) else None
            if i is None:
                g.pending["options"].append({"label": "Fight: choose attackers", "value": ("fight",), "tag": "fight"})
                i = len(g.pending["options"]) - 1
            g.answer(i)
            g.answer([k for k, o in enumerate(g.pending["options"]) if o.get("uid", o["value"]) == a.uid])
            for _ in range(8):
                if g.pending is None or g.pending["kind"] == "main":
                    break
                g.answer(next(k for k, o in enumerate(g.pending["options"]) if o["value"] is None))
            said = [l for l in g.log[n:] if "can't block" in l]
            self.assertEqual(bool(said), want, (words, home, g.log[n:]))
            if want:
                self.assertIn("it is Aloft", said[0])


class OwnToll(unittest.TestCase):
    def table(self, foes):
        t = Table(sites=0)
        t.me.life = 4
        keeper = t.put(CARDS["rf_pair_013"]["name"])
        other = t.guy("Rider", 5, 5)
        for i in range(foes):
            t.guy("Goat %d" % i, 1, 1, 1).tapped = True      # none of them can block, and all of them can come back
        return t, keeper, other

    def test_the_keeper_stays_and_somebody_else_goes(self):
        t, keeper, other = self.table(6)
        was = B.COUNT_OWN_TOLL
        try:
            B.COUNT_OWN_TOLL = True
            who = B._best_fight(t.g, 0, [keeper, other])[0]
            who = {getattr(x, "uid", x) for x in who}
            self.assertNotIn(keeper.uid, who)
            self.assertIn(other.uid, who)
        finally:
            B.COUNT_OWN_TOLL = was


class Paint(unittest.TestCase):
    def test_every_painting_the_code_names_is_there_and_credited(self):
        have = set(os.listdir(os.path.join(ROOT, "art", "table")))
        want = {"frame_%s.jpg" % f for f in ("hollow", "road", "spire", "ring", "glow", "glass", "rust", "choir", "none", "vault")}
        want |= {"back_main.jpg", "back_vault.jpg", "glass.jpg", "steel.jpg", "logo.png", "vista_gate.jpg", "vista_spire.jpg"}
        self.assertEqual(want - have, set())
        self.assertLess(sum(os.path.getsize(os.path.join(ROOT, "art", "table", f)) for f in have), 1600000)
        with open(os.path.join(ROOT, "art", "PICTURES.md"), encoding="utf-8") as f:
            words = f.read()
        self.assertIn("art/table", words)

    def test_frames_backs_and_ground_come_in_any_size(self):
        window("import dress as D\n"
               "for w,h in ((40,30),(90,130),(130,180),(400,120),(18,27)):\n"
               "    for f in (['rust'],['hollow','spire'],[],['glass']):\n"
               "        im=D.frame(f,w,h,6)\n"
               "        assert im is not None and im.get_size()==(w,h),(w,h,f)\n"
               "    assert D.back('main',w,h).get_size()==(w,h)\n"
               "    assert D.back('vault',w,h).get_size()==(w,h)\n"
               "    assert D.bar(w,h).get_size()==(w,h)\n"
               "for act in (1,2,3):\n"
               "    assert D.ground(960,540,act,(1,2,3),(3,2,1)).get_size()==(960,540)\n")

    def test_the_game_plays_without_its_paint(self):
        window("import dress as D\nD.ART='/nowhere/at/all';D._file.clear();D._made.clear()\n"
               "app.pick.update(diff='thick',dice='game',you=ks[5],rival=ks[1]);app.click(('start',));app.draw()\n"
               "for _ in range(12): go(8);app.draw()\n"
               "assert app.g is not None and len(app.g.log)>10\n")

    def test_a_plain_site_wears_the_colour_it_makes(self):
        window("for c in app.cards.values():\n"
               "    if c.get('kind')=='Site' and not c.get('factions') and len(c.get('makes') or [])==1: assert app.gives(c)==c['makes']\n"
               "    elif c.get('kind')!='Site': assert app.gives(c)==[]\n")

    def test_the_rivals_hand_shows_only_how_many(self):
        """The same picture whatever they hold."""
        window("import pygame\napp.still=True\napp.pick.update(diff='thick',dice='game',you=ks[5],rival=ks[1]);app.click(('start',));go(30)\n"
               "while app.g.pending and app.g.pending['pid']!=0: go(1)\n"
               "app.curtain=None;p=app.g.p[1];p.hand=p.hand[:3] or list(app.cards)[:3]\n"
               "app.draw();a=pygame.image.tobytes(app.screen.surf,'RGB')\n"
               "p.hand=[c for c in list(app.cards)[200:200+len(p.hand)]]\n"
               "app.draw();b=pygame.image.tobytes(app.screen.surf,'RGB')\n"
               "assert a==b\n")


class Movement(unittest.TestCase):
    PLAY = ("import pygame\nclock=[1000]\npygame.time.get_ticks=lambda: clock[0]\n"
            "def run(still,seed=9):\n"
            "    g=app.g=E.Game(app.deck(ks[5]),app.deck(ks[7]),names=('A','B'),humans=(True,False),seed=seed,cards=app.cards,factions=app.fac)\n"
            "    app.stage='table';app.sit_down();app.still=still;seen=set()\n"
            "    while g.pending is not None and g.round_no()<9:\n"
            "        g.answer(B.choose(g))\n"
            "        for _ in range(2):\n"
            "            app.curtain=None;app.draw();clock[0]+=90\n"
            "            seen|={a[0] for a in app.arrive.values()}|({'ghost'} if app.ghosts else set())|({'float'} if app.floats else set())\n"
            "    return list(g.answers),list(g.log),seen\n")

    def test_it_shows_every_kind_and_changes_nothing(self):
        window(self.PLAY + "a=run(False);b=run(True)\nassert a[0]==b[0] and a[1]==b[1]\nassert b[2]==set(),b[2]\n"
               "assert {None,'ghost','float'}<=a[2],a[2]\nassert {'lunge','shake'}&a[2],a[2]\n")

    def test_it_comes_to_rest(self):
        window(self.PLAY + "run(False)\nclock[0]+=3000\napp.draw();app.draw()\nassert not app.arrive and not app.ghosts and not app.floats\n")

    def test_the_m_key_stops_it(self):
        with open(os.path.join(ROOT, "view", "play.py"), encoding="utf-8") as f:
            words = f.read()
        self.assertIn("M stops the movement", words)
        self.assertIn("ev.key == pygame.K_m", words)


class All(unittest.TestCase):
    def test_one_press_picks_everybody_and_the_next_nobody(self):
        window("app.pick.update(diff='thick',dice='game',you=ks[5],rival=ks[1]);app.click(('start',))\n"
               "for _ in range(900):\n"
               "    if app.g.pending is None: break\n"
               "    d=app.g.pending\n"
               "    if d['kind']=='attackers' and d['pid']==0 and len(d['options'])>2 and not app.acting and app.curtain is None: break\n"
               "    go(1)\n"
               "d=app.g.pending\nassert d and d['kind']=='attackers',d and d['kind']\n"
               "app.draw();assert ('every',) in [z[1] for z in app.zones]\n"
               "app.click(('every',));assert app.multi==set(range(len(d['options'])))\napp.draw()\n"
               "app.click(('every',));assert app.multi==set()\n"
               "app.click(('every',));n=len(app.g.log);app.click(('confirm',))\n"
               "assert any(' attack with ' in l or ' attacks with ' in l for l in app.g.log[n:]),app.g.log[n:]\n")


if __name__ == "__main__":
    unittest.main()
