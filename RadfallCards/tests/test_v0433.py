"""0.4.33: one of the Chiefs who came along takes the chair beside you in the last game."""
import json, os, random, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from radfall import bots as B, cards as C, engine as E, saves as S, story as T, wall as L
from test_v0417 import Table

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
DECKS = C.load_decks(CARDS, FAC, [])


def at_the_last(key="road", came=None, dice="game", diff="thick"):
    """A story that stands before the last Chief, with these peoples' Chiefs beside the fire."""
    st = T.Story(CARDS, FAC, DECKS).begin(key, diff, dice, 77)
    s = st.s
    s["at"], s["page"] = len(s["order"]) - 1, "scene"
    for f in s["order"][:-1]:
        s["met"][f] = {"how": "share" if came is None or f in came else "toll", "turns": 8}
    return st


class TheChair(unittest.TestCase):
    def test_everybody_who_came_may_sit_and_nobody_else(self):
        st = at_the_last()
        came = st.friends()
        self.assertEqual(len(came), 6)
        st.choose(0)
        self.assertEqual(st.s["page"], "beside")
        p = st.page()
        self.assertEqual([o["label"] for o in p["opts"]], [st.chief(f)["name"] for f in came] + ["Leave the chair empty"])
        st = at_the_last(came=came[:2])
        st.choose(0)
        self.assertEqual(len(st.page()["opts"]), 3)

    def test_with_nobody_to_ask_the_page_never_comes(self):
        st = at_the_last(came=[])
        st.choose(0)
        self.assertEqual(st.s["page"], "ready")
        self.assertNotIn("once", st.terms()[0])

    def test_only_before_the_last_game(self):
        st = at_the_last()
        st.s["at"] = 3
        st.choose(0)
        self.assertEqual(st.s["page"], "ready")

    def test_each_of_the_eight_works_once_in_that_game(self):
        for f in FAC_KEYS():
            w = T.load()["beside"]["who"][f]
            key = "road" if f != "road" else "ring"
            st = at_the_last(key)
            if f not in st.s["order"]:
                st.s["order"][0] = f
            st.s["met"] = {k: {"how": "share" if k == f else "toll", "turns": 8} for k in st.s["order"][:-1]}
            if f not in st.friends():                        # it waits at the end of this road: ask it on another
                st.s["order"] = [f] + [k for k in st.s["order"] if k != f]
                st.s["met"] = {f: {"how": "share", "turns": 8}}
            st.choose(0)
            st.choose(0)
            text = " ".join(st.page()["paras"])
            self.assertIn(w["say"], text)
            self.assertIn(w["does"], text)
            self.assertIn("button in your Main step, from round three on", text)
            once = st.terms()[0]["once"]
            self.assertEqual([o["name"] for o in once], [w["name"]])
            d = st.deal()
            g = E.Game(d["you"], d["rival"], names=("You", "Them"), humans=(False, False), seed=5, cards=CARDS, factions=FAC, terms=d["terms"])
            pressed = 0
            while g.pending is not None:
                q = g.pending
                mine = [i for i, o in enumerate(q["options"]) if o.get("tag") == "own" and q["pid"] == 0]
                self.assertFalse(mine and pressed, f)
                if mine:
                    self.assertGreaterEqual(g.round_no(), E.OWN_FROM)
                    self.assertEqual(q["options"][mine[0]]["label"], "%s: %s (once a game)" % (w["name"], w["word"]))
                    pressed += 1
                    g.answer(mine[0])
                    continue
                g.answer(B.choose(g))
            self.assertEqual(pressed, 1, f)

    def test_the_empty_chair_does_nothing(self):
        st = at_the_last()
        st.choose(0)
        st.choose(len(st.friends()))
        self.assertEqual(st.s["page"], "ready")
        self.assertNotIn("once", st.terms()[0])
        self.assertIn("You put your coat on the chair.", " ".join(st.page()["paras"]))

    def test_what_you_learned_yourself_is_still_there(self):
        st = at_the_last("road")
        st.s["skills"] = ["own", "own"]
        st.choose(0)
        st.choose(1)
        names = [o["name"] for o in st.terms()[0]["once"]]
        self.assertEqual(names, ["Rake the roof", T.load()["beside"]["who"][st.friends()[1]]["name"]])

    def test_after_a_loss_you_choose_again(self):
        st = at_the_last()
        st.choose(0), st.choose(0)
        first = st.s["beside"]
        st.finished(False, 9)
        st.choose(0)                                         # try again
        st.choose(0)
        self.assertEqual(st.s["page"], "beside")
        st.choose(1)
        self.assertNotEqual(st.s["beside"], first)

    def test_the_last_page_remembers_it_when_the_table_was_won(self):
        for won in (True, False):
            st = at_the_last()
            st.choose(0), st.choose(2)
            who = T.load()["beside"]["who"][st.s["beside"]]
            st.finished(won, 9)
            st.choose(0 if won else 1)
            n = 0
            while st.s["page"] != "end" and n < 20:
                st.choose(0)
                n += 1
            self.assertEqual(st.s["page"], "end")
            self.assertEqual(who["end"] in st.page()["paras"], won)

    def test_a_story_kept_before_there_was_a_chair_goes_on(self):
        st = at_the_last()
        st.s["way"], st.s["page"] = 0, "ready"
        back = T.Story(CARDS, FAC, DECKS, state=json.loads(json.dumps(st.s)))
        self.assertNotIn("once", back.terms()[0])
        self.assertTrue(back.page()["paras"])


class FromTheTable(unittest.TestCase):
    """What two games by hand showed."""
    def test_with_no_next_turn_nobody_goes_for_an_icon(self):
        """At 1 Life, with The Clear-Eyed about to finish them, Collectors sent all twelve at my Icon and not one at me."""
        d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "collectors_at_one_life_0433.json"), encoding="utf-8"))
        g = E.Game(d["decks"][0], d["decks"][1], names=tuple(d["names"]), humans=tuple(d["humans"]), seed=d["seed"], difficulty=d["difficulty"], dice=d["dice"], cards=CARDS, factions=FAC, ways=d["ways"])
        for a in d["answers"]:
            g.answer(a)
        self.assertEqual((g.pending["kind"], g.pending["pid"], g.p[1].life), ("attackers", 1, 1))
        g.answer(B.choose(g))
        if g.pending["kind"] == "at_icon":
            self.assertEqual(B.choose(g), [])

    def test_the_copier_says_why_a_legend_is_not_on_its_list(self):
        t = Table()
        t.me.vault, t.me.keys = [{"id": next(i for i, c in CARDS.items() if c["name"] == "Cloning Vat"), "used": False}], 5
        t.put("Counterfeit Tinker")
        t.put("Warden Brigg, Gate Sergeant").slot, t.g.turn_no = "chief", 9
        t.do("Cloning Vat")
        self.assertIn("only ever one of a Legend", t.g.pending["prompt"])
        self.assertFalse(any("Brigg" in l for l in t.labels()))

    def test_a_gear_that_costs_more_than_three_stays_where_it_is(self):
        """Gandor, 12-23 11:34: It fell off a cart, and Hobday in the chair."""
        for once in ([w for r in T.load()["learn"]["own"]["ring"]["ranks"] for w in r["give"].get("once") or [] if w["do"][0]["do"] == "steal"][0],
                     dict(T.load()["beside"]["who"]["ring"], say=T.load()["beside"]["who"]["ring"]["word"])):
            t = Table()
            t.g.terms = [{"once": [once]}, {}]
            t.g.turn_no += 2 * E.OWN_FROM
            dear = next(c["name"] for c in CARDS.values() if c["kind"] == "Gear" and c["cost"]["generic"] + sum(c["cost"]["pips"].values()) == 4)
            t.put(dear, 1)
            self.assertFalse(any("costs 3 or less" in l for l in t.labels()))
            cheap = t.put("Lead Apron", 1)
            t.do(next(l for l in t.labels() if "costs 3 or less" in l))
            self.assertFalse(any(dear in l for l in t.labels()))
            t.rest()
            self.assertEqual(cheap.ctrl, 0)

    def pays(self, ways):
        t = Table(["Glass-Grinder"], sites=0)
        t.g.ways = ways
        lock = t.put("The Mirror Lock")
        plain = [t.put("Glassworks") for _ in range(4)]
        plan = t.g.plan_payment(0, {"generic": 2, "pips": {"The Lens": 1}})
        self.assertEqual(len(plan), 3)
        return lock, plain, {x.uid for x, _ in plan}

    def test_a_site_with_a_second_use_pays_last(self):
        lock, plain, used = self.pays(E.WAYS)
        self.assertNotIn(lock.uid, used)
        lock, plain, used = self.pays(30)                    # a game from before pays as it did
        self.assertIn(lock.uid, used)

    def test_it_still_pays_when_it_has_to(self):
        t = Table(["Glass-Grinder"], sites=0)
        lock = t.put("The Mirror Lock")
        t.put("Glassworks"), t.put("Terrace")
        plan = t.g.plan_payment(0, {"generic": 2, "pips": {"The Lens": 1}})
        self.assertIn(lock.uid, {x.uid for x, _ in plan})


class TheWindow(unittest.TestCase):
    def test_nobody_attacks_can_be_taken_back(self):
        """I pressed it with nobody picked, and a fight I'd have won was over."""
        from test_v0431 import window
        out = window("""
app.click(('first',))
back=0
for _ in range(1500):
    d=app.g.pending
    if d is None or app.g.over or back>2: break
    if d['kind']!='attackers' or d['pid']!=0:
        app.g.answer(B.choose(app.g)); continue
    n=len(app.g.answers); names=[o['label'] for o in d['options']]; life=[p.life for p in app.g.p]
    app.multi=set(); app._answered_at=-10**9; app.click(('confirm',))
    assert app.g.pending['kind']=='main' and app.can_go_back()=='Back to who attacks', (app.g.pending['kind'],app.can_go_back())
    app.draw(); assert ('back',) in [z[1] for z in app.zones], 'no button'
    app.click(('back',))
    assert app.g.pending['kind']=='attackers' and len(app.g.answers)==n and [o['label'] for o in app.g.pending['options']]==names and [p.life for p in app.g.p]==life
    back+=1
    app.multi=set(range(len(names))); app._answered_at=-10**9; app.click(('confirm',))
    assert app.can_go_back()!='Back to who attacks'
print('back',back)
""")
        self.assertIn("back 3", out)

    def test_a_chapter_game_that_cant_be_picked_up_says_so(self):
        """It was dealt again from the start without a word."""
        from test_v0431 import window
        out = window("""
import json
app.pick.update(you='road',diff='thick',dice='game')
app.begin_story()
for _ in range(60):
    if app.in_story: break
    app.page_at=-10**9; app.turn_page(0)
assert app.in_story
for _ in range(30): app.g.answer(B.choose(app.g))
app.keep()
app.go_on_with_story()
assert app.g is not None and app.lost=='', 'a good one goes on'
d=S.peek('story_table'); d['stands']='somewhere else'
for p in (S.path('story_table'),S.path('story_table')+'.bak'): json.dump(d,open(p,'w'))
app.g=None; app.go_on_with_story()
assert app.g is None and app.lost and app.stage=='story'
app.draw()
said=app.lost
app.page_at=-10**9; app.turn_page(0)
assert app.in_story and app.g is not None
print('said:',said)
""")
        self.assertIn("said: The cards or the rules have changed", out)


class TheWall(unittest.TestCase):
    """What you've won, kept in saves/wall.json."""
    def setUp(self):
        self.dir, self.was = tempfile.TemporaryDirectory(), os.environ.get("RADFALL_SAVES")
        os.environ["RADFALL_SAVES"] = self.dir.name

    def tearDown(self):
        os.environ.pop("RADFALL_SAVES", None)
        if self.was is not None:
            os.environ["RADFALL_SAVES"] = self.was
        self.dir.cleanup()

    @staticmethod
    def line(i, **k):
        return dict({"id": str(i), "me": ["Raiders"], "won": True, "way": "Last One Standing", "life": 12, "round": 9, "set": "thick", "own": False}, **k)

    @staticmethod
    def got():
        return {m["key"] for m in L.marks(L.load()) if m["got"]}

    def test_every_mark_has_a_rule_and_can_be_earned(self):
        self.assertEqual(self.got(), set())
        many = [self.line("a", life=2, round=5), self.line("b", round=15, way="The Citadel Stands"), self.line("c", way="Glow Out"), self.line("d", way="The Reckoning"),
                self.line("e", way="Starved"), self.line("f", way="The Ledger Closes"), self.line("g", me=["Raiders", "Weirborn"]), self.line("h", own=True)]
        many += [self.line("m" + f, me=[f], set="master") for f in FAC if f != "Neutral"]
        for x in many:
            L.put("games", x)
        for i, e in enumerate(("open", "council", "keep")):
            L.put("stories", {"id": str(i), "me": "road", "end": e, "friends": 6, "chair": True})
        self.assertEqual(self.got(), {m["key"] for m in L.book()["marks"]})

    def test_a_lost_game_earns_nothing_and_a_game_counts_once(self):
        self.assertEqual(L.put("games", self.line(1, won=False, life=0)), [])
        self.assertEqual(L.put("games", self.line(2)), ["The first one"])
        self.assertEqual(L.put("games", self.line(2)), [])
        self.assertEqual(L.tally(L.load()), {"Raiders": {"thick": 1}})

    def test_a_deck_of_two_is_no_ones_chalk(self):
        L.put("games", self.line(1, me=["Raiders", "Weirborn"]))
        self.assertEqual(L.tally(L.load()), {})
        self.assertIn("two", self.got())

    def test_only_one_person_against_the_rival_counts(self):
        ks = sorted(DECKS)
        for humans, n in (((True, False), 1), ((False, True), 2), ((True, True), 2), ((False, False), 2)):
            g = E.Game(DECKS[ks[0]], DECKS[ks[1]], names=("A", "B"), humans=humans, seed=n * 10 + humans[1], cards=CARDS, factions=FAC)
            self.assertEqual(L.note_game(g), [])                 # not over yet
            while g.pending is not None:
                g.answer(B.choose(g))
            L.note_game(g)
            self.assertEqual(len(L.load()["games"]), n)

    def test_a_torn_file_falls_back_to_the_one_before(self):
        L.put("games", self.line(1)), L.put("games", self.line(2))
        with open(S.path("wall"), "w") as f:
            f.write('{"games": [')
        self.assertEqual(len(L.load()["games"]), 1)

    def test_a_folder_that_cant_be_written_stops_nothing(self):
        os.environ["RADFALL_SAVES"] = os.path.join(os.path.abspath(__file__), "nowhere")
        self.assertEqual(L.put("games", self.line(1)), [])

    def test_a_finished_story_is_on_it_once(self):
        st = at_the_last()
        st.choose(0), st.choose(0)
        st.finished(True, 9)
        while st.s["page"] != "end":
            st.choose(0)
        self.assertEqual(set(L.note_story(st)), {"The end of the count", "A full fire", "Somebody in the chair"})
        self.assertEqual(L.note_story(st), [])
        self.assertEqual(len(L.load()["stories"]), 1)

    def test_the_words_fit_their_places(self):
        from test_v0415 import window
        out = window("""
from radfall import wall as W
b=W.book(); long=0
for m in b['marks']:
    for k in ('how','done'):
        assert len(app.wrap(m[k],'s',278))<=2,(m['name'],k)
    room=284-(60 if m.get('of',1)>1 else 0)
    f='m' if app.f['m'].size(m['name'])[0]<230 else 's'
    assert app.f[f].size(m['name'])[0]<=room,m['name']
app.click(('wall',)); app.draw(); assert app.stage=='wall'
app.click(('again',)); assert app.stage=='welcome'
print('fits')
""")
        self.assertIn("fits", out)

    def test_the_window_writes_it_and_says_so_on_the_last_page(self):
        from test_v0415 import window
        out = window("""
from radfall import wall as W
import os,tempfile
os.environ['RADFALL_SAVES']=tempfile.mkdtemp(); V.SHOTS=None
for go in range(12):
    app.click(('first',))
    while not app.g.over:
        if app.acting: app.skip(); continue
        app.g.answer(B.choose(app.g)); app.run_bots()
        if app.acting: app.skip()
    said=[]; real=app.text
    app.text=lambda t,*a,**k: (said.append(t),real(t,*a,**k))[1]
    app.draw_end(); app.text=real
    if app.g.over['winner']==0: break
d=W.load(); assert len(d['games'])==go+1,(len(d['games']),go)
assert any(t.startswith('New on the wall: The first one') for t in said), said[:6]
print('told')
""")
        self.assertIn("told", out)


def FAC_KEYS():
    return list(T.load()["beside"]["who"])


if __name__ == "__main__":
    unittest.main()
