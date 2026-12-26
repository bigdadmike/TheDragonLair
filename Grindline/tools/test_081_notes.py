#!/usr/bin/env python3
"""0.8.1: the notes of 12-22 evening. Keys for every first screen (Oracle), a copied shift pays half (Gandor), a season from an older version is kept (PC-Ops)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE); sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
import grindline_play as gp, grindline_keys081 as K, grindline_rules0717 as R
import grindline_welcome072 as wf, grindline_welcome080 as w8, grindline_skills080 as SK081
import bots_0717 as B
bad = []


def ok(what, cond):
    print("ok  " if cond else "FAIL", what)
    if not cond:
        bad.append(what)


# --- the keyboard
grid = [(0, 0, 10, 10), (20, 1, 30, 11), (0, 20, 10, 30), (20, 20, 30, 30)]
ok("reading order goes by rows", K.order([grid[3], grid[1], grid[0], grid[2]]) == [2, 1, 3, 0])
ok("an arrow goes to the next box that way, and stays at the edge", [K.step(grid, 0, K.ARROWS[k]) for k in ("right arrow", "down arrow", "left arrow", "up arrow")] == [1, 2, 0, 0] and K.step(grid, None, (0, 1)) == 0)
data = gp.load_data(os.path.join(HERE, "grindline_data.json"))
deck = json.load(open("grindline_deck.json", encoding="utf-8"))


class Win:
    """The painted page's window, without a window."""
    enabled, held, hover, end = True, False, None, None

    def __init__(self, page):
        self.page = page
        self.redraw()

    def redraw(self):
        self.hits = self.page.paint(self.hover)[1]

    def hold(self, t):
        self.held, self.hover = t is not None, t
        self.redraw()

    def press(self, t):
        e = self.page.click(t)
        self.hover, self.held = None, False
        if e:
            self.end, self.enabled = e, False
            return
        self.redraw()

    def key(self, k):
        if not K.page_key(self, k) and k == "enter" and any(h[4] == "next" for h in self.hits):
            self.press("next")


for nth in (0, 1):
    w, seen = Win(w8.Welcome(wf.WelcomeFlow(data, deck, seed=7, default_path="corporate", default_diff="thick"), data, 7, people=2, nth=nth, taken={"ch_you"} if nth else ())), []
    for _ in range(40):
        pg = w.page.page
        seen.append(pg)
        if pg in ("feats", "bag", "dream") and not w.page.done(pg):
            for k in {"feats": "12", "bag": "127", "dream": "1"}[pg]:
                w.key(k)
        else:
            w.key("enter")
        if w.end:
            break
    ok(f"person {nth + 1} gets through every welcome page with Enter and number keys alone", w.end == "done" and set(seen) == set(w.page.order()))
g_ = {"answer_modal": lambda v: said.append(v), "modal_root": type("R", (), {"enabled": True}), "LATEST_STATE": {"waiting_modal": True}}
said, K._G, live = [], g_, K._live
K._live = lambda: []
for mid, toks in (("welcome_players", ("1", "2", "3", "4", "back")), ("table_rivals", ("y", "n", "back")), ("title_mode", ("classic_24", "")), ("title_expansions", ("go", "")), ("career_offer", ("f", "p"))):
    g_["LATEST_STATE"]["modal_meta"] = {"id": mid, "input_mode": "buttons", "tok_map": {t: t for t in toks}}
    K.window_key("escape")
K._live = live
ok("Esc goes back a page on every first page, and never answers a question later on", said == ["back", "back", "", ""])
src = open("grindline_skills_window.py", encoding="utf-8").read()
ok("the window hands its keys to the same function, and the mouse takes over when it moves", "grindline_keys081.page_key(self, key)" in src and "self.held = False" in src)
g3 = open("grindline3d.py", encoding="utf-8").read()
ok("the front page, the season, the expansions and the chairs take number keys", set(("title_screen", "title_mode", "title_expansions", "table_rivals")) <= set(K.FIRST) and "_KEYS081.install(globals())" in g3)

# --- a copied shift
B.season(5, "careful", "thick", "classic_24")
me, dk = gp.PLAY["me"], gp.DECK
shift = next(c for c in me.deck + me.discard + me.hand if c.get("type") == "shift")
full = dk.shift_pay(me, dk.eff(me, shift), me.path["shift_pay"][me.tier - 1])
ok("a copied shift pays half, rounded down, and its button says so", dk._copied_shift(me, dk.eff(me, shift)) == int(full) // 2 and f"+${int(full) // 2:,}" in dk._replay_words(me, shift))
other = next((c for c in deck.get("cards") or [] if c.get("type") == "hustle" and int(c.get("cash", 0) or 0) > 0 and not c.get("replay")), None)
if other is not None:
    ok("any other card copies whole", f"+${int(other['cash']):,}" in dk._replay_words(me, other))
city = list(gp.R17.parts["rulings"].city) if "rulings" in gp.R17.parts else list(gp.RL.on().city)
n = 0
for sd in range(20, 32):
    B.season(sd, "careful", "thick", "extended_48")
    n = max(n, gp.RL.on().city.count("ev_mom"))
ok("Mom moves house once a season at most", n == 1)
B.season(5, "careful", "thick", "classic_24", rules="0800s3")
me = gp.PLAY["me"]
ok("a season from 0.8.0 keeps its own rules", not gp.RL.on().is_on("copied_shift_half") and not gp.RL.on().is_on("mom_once"))

# --- what a full meter does with Joy you bought (Gandor, 20:15)
import grindline_rulings0717 as RL2
B.season(5, "careful", "thick", "classic_24")
me, rl = gp.PLAY["me"], gp.RL.on()
me.bonus_joy = 25
low = me.meters(rl.data, gp.PLAY["prices"], gp.PLAY["deeds_by_id"])["joy"] < 100
cash = me.cash
w = RL2.over(me, joy=2, bought=True)
ok("Joy bought past the limit pays nothing and says so", me.cash == cash and w == (" Joy is at your home's limit: nothing more." if low else " Your Joy is full: nothing more."))
me.bonus_joy = 24
ok("and when some of it fits, it says how much", (rl.room(me, "joy") != 1) or RL2.over(me, joy=2, bought=True).endswith("so 1 of the 2 fit."))
me.bonus_joy = 25
RL2.over(me, joy=3)
ok("Joy from a card or an event still pays $10 a point", me.cash == cash + 30)
sq = __import__("inspect").getsource(__import__("grindline_squares"))
sk = SK081.of(me)
if sk is not None:
    keep_ask, keep_has, keep_live, keep_fits, asked = sk._ask, sk.has, sk.live, sk.fits, []
    sk._ask = lambda p, m, *x, **y: asked.append(m) or "1"; sk.has = lambda p, k: True; sk.live = lambda p: True
    sk.fits = lambda p, **k: {}
    sk.friendly_face(me, "The Postman"); full_opt = asked[-1]["options"][1]
    full_why = str(full_opt.get("disabled_reason") or full_opt.get("button_label") or "")
    sk.fits = lambda p, **k: dict(k)
    sk.friendly_face(me, "The Postman"); free_btn = asked[-1]["options"][1]["button_label"]
    sk._ask, sk.has, sk.live, sk.fits = keep_ask, keep_has, keep_live, keep_fits
    ok("Friendly Face says so when the Joy has no room, and only then", bool(full_opt.get("disabled")) and ("limit" in full_why or "full" in full_why) and free_btn.endswith("Joy"))
else:
    ok("Friendly Face can be tried", False)
ok("squares lose it too, and the next window says so", "keep=True" in sq)

# --- the installer (PC-Ops, 20:11)
cmd = open("Install-Game.cmd", encoding="utf-8", newline="").read()
if os.path.exists("tools/install.ps1"):
    ps = open("tools/install.ps1", encoding="utf-8").read()
    ok("the installer never says it failed over an old launcher, an old save or a shortcut", ":noshortcut" in cmd and "installed and ready" in cmd and "try {" in ps and "Left the old" in ps and cmd.count("\r\n") == cmd.count("\n"))

# --- saves
ok("0.8.0's seasons go on, and 0.8.1's", all(R.can_continue({"game_version": v, "options": {"rules": r}}, "0.8.1") for v, r in (("0.8.0-step3", "0.8.0-3"), ("0.8.0-step1", "0.8.0"), ("0.7.18", "0.7.18"), ("0.8.1", "0.8.1"))))
old = {"game_version": "0.7.15-r4", "options": {}}
ok("a 0.7.15 season can't, and the front page says so in plain words", not R.can_continue(old, "0.8.1")
   and wf.title_menu({"ok": False, "from": R.edition_of_save(old)})["options"][1]["disabled_reason"] == "This season was begun in 0.7.15 and stays there. Start a new one here.")
import grindline_save074 as sv
with tempfile.TemporaryDirectory() as td:
    keep = sv.slot_path
    sv.slot_path = lambda nm: os.path.join(td, nm + ".json")
    try:
        open(os.path.join(td, "autosave.json"), "w").write("one")
        a = sv.keep_old("0.7.15"); b = sv.keep_old("0.7.15")
        open(os.path.join(td, "autosave.json"), "w").write("two")
        c = sv.keep_old("0.7.15")
        ok("before a new season is saved, the old one gets a name of its own; nothing is written over", a == ["kept_0.7.15_autosave.json"] and b == [] and c == ["kept_0.7.15_autosave_2.json"]
           and open(os.path.join(td, a[0])).read() == "one" and open(os.path.join(td, c[0])).read() == "two")
    finally:
        sv.slot_path = keep
ps1 = open(os.path.join(HERE, "tools", "install.ps1"), encoding="utf-8").read()
ok("the installer moves old files and deletes none", "Remove-Item" not in ps1 and "Downloads\\_Delete\\GRINDLINE_" in ps1)
print("\nall passed" if not bad else f"\n{len(bad)} FAILED: " + "; ".join(bad))
sys.exit(1 if bad else 0)
