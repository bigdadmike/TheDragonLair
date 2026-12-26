"""The Career desk's chance equals the roll's own result, for every face, in thousands of made-up seats."""
import sys, random, types, os, contextlib, io
sys.path.insert(0, os.getcwd())
import grindline_play as gp, grindline_deck as gd, grindline_welcome072 as wf
data = gp.load_data("grindline_data.json")
OLD = "--old" in sys.argv
import grindline_overhaul0713 as ov
class Heart:
    interview = 0
    def interview_bonus(s): b, s.interview = s.interview, 0; return b
class Shop:
    interview = 0
    outfit = 0
    def interview_bonus(s, p): b, s.interview = s.interview, 0; return b + s.outfit
class Deck:
    def __init__(s): s.st = dict(interview=0, interview_auto=False)
    def S(s, p): return s.st
    def show(s, p): return False
    def say(s, *a): pass
    def promo(s, p): pass
    interview_mod = gd.DeckSystem.interview_mod if hasattr(gd, "DeckSystem") else next(c for c in vars(gd).values() if isinstance(c, type) and hasattr(c, "interview_mod")).interview_mod
R = random.Random(7); wrong = 0; worst = 0; n = 0; shown = []
gp.say = lambda *a, **k: None
for case in range(3000):
    tier = R.randint(1, 5); nt = data["tiers"][tier]
    def seat():
        p = gp.RivalState(data["rivals"][0], data); p.human = True; p.tier = tier; p.path_id = pid; p.path = data["paths"][pid]
        p.credentials = cred; p.promo_pity_bonus = pity; p.next_interview_bonus = fav; p.gear = {"suit": dict(data["gear"][[i for i,g in enumerate(data["gear"]) if g["id"]=="suit"][0]], mortgaged=False)} if suit else {}
        gp.HEART = Heart(); gp.HEART.interview = he; gp.SHOP = Shop(); gp.SHOP.interview = sh; gp.SHOP.outfit = ou
        gp.DECK = Deck(); gp.DECK.st.update(interview=ca, interview_auto=au); return p
    pid = R.choice(list(data["paths"])); cred = R.randint(nt["cred_floor"], 100); pity = R.choice([0, 0, 1, 2]); fav = 0 if OLD else R.choice([0, 0, 0, 2]); suit = R.random() < .3
    he, sh, ou, ca, au = R.choice([0, 0, 3]), R.choice([0, 0, 2]), R.choice([0, 1, 2, 3]), R.choice([0, 0, 0, 1, 3, -2]), R.random() < .04
    nx = {"interview": R.choice([0, 0, 0, 1, -2])}
    p = seat()
    if OLD:
        b = gp.promotion_bonus(p, nx) + he + sh; pct = ov.promotion_pass_chance_pct(nt["interview_dc"], b); wins = None
    else:
        h = gp.interview_helps(p, nx, nt); wins = h["wins"]; pct = h["passes"] * 5
        assert (gp.HEART.interview, gp.SHOP.interview, gp.DECK.st["interview"], gp.DECK.st["interview_auto"], p.next_interview_bonus) == (he, sh, ca, au, fav), "looking used something up"
        assert wins == list(range(21 - len(wins), 21)), "gaps"
    real = []; texts = []
    for k in range(1, 21):
        q = seat(); gp.PLAY.update(on=True, auto=False, dice="own", data=data)
        gp.ask = lambda *a, k=k, **kw: str(k)
        gp.tell = lambda p_, t, ls, **kw: texts.append((k, ls[0]))
        gp.set_menu = lambda m: None
        if gp.promotion_interview(q, R, data, nx): real.append(k)
    n += 1
    if len(real) * 5 != pct:
        wrong += 1; worst = max(worst, abs(len(real) * 5 - pct))
    if not OLD:
        assert real == wins, (real, wins, cred, tier, he, sh, ou, ca, au)
        for k, t in texts: assert au or f"You rolled {k}" in t, t
    if case < 3: shown.append(texts[4])
print(("OLD" if OLD else "NEW"), n, "seats, chance on the button wrong in", wrong, "worst by", worst, "points"); print(shown)
