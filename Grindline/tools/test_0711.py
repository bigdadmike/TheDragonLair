#!/usr/bin/env python3
"""0.7.11 tests: property improvements (add-ons, the signature build, stop-in visits, the Corner Shop coupon),
the Weekly Draw lottery, On the Brink in bot seasons, and the 3D windows' plain number keys."""
import json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)
import grindline_play as gp
import grindline_property as gpr
import grindline_improve as gim
import grindline_lottery as glt
import grindline_board as gb

quiet = lambda *a, **k: None
FAILS = []


def check(name, ok, info=""):
    print(("PASS: " if ok else "FAIL: ") + name + (f"  ({info})" if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def seats(n=4):
    data = gp.load_data()
    rv = data["rivals"]
    ps = [gp.RivalState(rv[k % len(rv)], data) for k in range(n)]
    for k, p in enumerate(ps):
        p.name = f"{p.name} {k}"
        p.cash = 6000.0
        p.tier = 3
        p.credentials = 60
    return data, ps


def prop(seed=3, ask=quiet, auto=True):
    pr = gpr.Property(gpr.load(HERE), board=gb.Board(), seed=seed, say=quiet, ask=ask, auto=auto)
    return pr


def own(pr, p, lot, lv=1):
    pr.unlock(p)
    pr.owner[lot["id"]] = p
    pr.level[lot["id"]] = lv


def test_files():
    d = json.load(open(os.path.join(HERE, "grindline_property_improvements.json"), encoding="utf-8"))
    t = json.load(open(os.path.join(HERE, "grindline_property_improvements_text.json"), encoding="utf-8"))
    check("7 add-ons and 3 signature builds in Clock's file",
          len(d.get("improvements") or []) == 7 and len(d.get("signature_builds") or []) == 3)
    check("every add-on has Quill's name and pitch",
          all((t.get("improvements") or {}).get(a["id"], {}).get("name") for a in d["improvements"]))
    check("the lottery block is there", isinstance(d.get("lottery"), dict))


def test_addons():
    data, ps = seats()
    pr = prop()
    check("improvements load with the property engine", pr.ext is not None)
    pr.week_open(5, ps)
    lot = pr.lots[0]
    p = ps[0]
    own(pr, p, lot, 1)
    rent0 = pr.rent_for(lot, ps[1])
    ok = pr.ext.build_addon(p, lot, "cafe") or pr.ext.build_addon(p, lot, "community_garden")
    check("an owner can build an add-on", ok and len(pr.ext.lot_addons(lot)) == 1)
    check("one add-on a week", pr.ext.addon_block(p, lot, "solar_roof") in ("One add-on a week", "No free slot"))
    if rent0 is not None:
        check("an add-on raises the rent", pr.rent_for(lot, ps[1]) > rent0, f"{rent0} -> {pr.rent_for(lot, ps[1])}")
    check("someone else can't build on your lot", pr.ext.addon_block(ps[1], lot, "mural") == "Not yours")
    aid = pr.ext.lot_addons(lot)[0]
    c0 = p.cash
    v = pr.ext.sell_addon(p, lot, aid)
    check("selling an add-on gives half back", v > 0 and p.cash == c0 + v and not pr.ext.lot_addons(lot))
    st = pr.ext.to_state()
    pr.ext.addons[lot["id"]] = ["mural"]
    st = pr.ext.to_state()
    pr2 = prop()
    pr2.ext.from_state(json.loads(json.dumps(st)))
    check("add-ons survive a save", pr2.ext.addons.get(lot["id"]) == ["mural"])


def test_window_keys():
    data, ps = seats()
    pr = prop(auto=False)
    pr.week_open(6, ps)
    lot = pr.lots[1]
    p = ps[0]
    own(pr, p, lot, 1)
    seen = {}
    pr._live = lambda s: s is p
    pr._ask = lambda m, prompt: (seen.setdefault("m", m), "1")[1]
    res = pr.ext.addon_window(p, lot)
    keys = [o["key"] for o in seen["m"]["options"] if o["key"]]
    check("add-on window keys are plain numbers", keys and all(k.isdigit() for k in keys), str(keys))
    check("key 1 builds the first add-on", res == "built" and len(pr.ext.lot_addons(lot)) == 1, res)
    check("every add-on card says what it does",
          all("Rent +" in (o.get("effect") or "") for o in seen["m"]["options"] if o["key"]))


def test_signature():
    data, ps = seats()
    pr = prop()
    pr.week_open(9, ps)
    lot = pr.lots[2]
    p = ps[0]
    own(pr, p, lot, 1)
    m = pr.ext.signature_menu(p, lot, 400)
    check("signature window offers Nice Place, Villa and B&B", len(m["options"]) == 3)
    check("signature window has no raw {lot}", "{lot}" not in m["subtitle"])
    check("each signature card shows its cost", all(o.get("cost") for o in m["options"]))


def test_visit_and_coupon():
    data, ps = seats()
    pr = prop()
    pr.week_open(7, ps)
    lot = pr.lots[3]
    owner, me = ps[0], ps[1]
    own(pr, owner, lot, 1)
    pr.ext.addons[lot["id"]] = ["corner_shop"] if pr.ext.addon_block(owner, lot, "corner_shop") != "Needs a building first" else ["cafe"]
    pr.ext._shop_discount(me, owner, {"buy_one_item_discount_pct": 0.2, "owner_cut_pct": 0.25}, False)
    c0 = owner.cash
    cost, line = pr.ext.take_shop_discount(me, 100, 1)
    check("Corner Shop coupon takes 20% off a Tier 1 item", cost == 80 and line, f"{cost} {line}")
    check("the Corner Shop owner gets a cut", owner.cash == c0 + 20, f"{owner.cash - c0}")
    cost2, line2 = pr.ext.take_shop_discount(me, 100, 1)
    check("the coupon is used once", cost2 == 100 and not line2)


def test_lottery():
    lt = glt.Lottery(glt.load(HERE), 5, say=quiet, ask=quiet, auto=True)
    data, ps = seats()
    for q in ps:
        lt.names[id(q)] = q.name
    check("a ticket costs money and has a weekly cap", lt.price() > 0 and lt.max_per_week() >= 1)
    lt.buy(ps[0], lt.max_per_week())
    check("no more than the weekly cap", not lt.can_buy(ps[0]))
    pot0 = lt.pot_now()
    r = lt.monday(2, ps, forced_special=True)
    check("a forced Special Draw is marked special", r["special"] is True)
    specials = 0
    for w in range(3, 603):
        specials += lt.monday(w, ps)["special"]
    check("Special Draw comes about 1 week in 6", 70 <= specials <= 130, str(specials))
    check("the headline names the draw", "Draw" in lt.headline(r))
    st = lt.to_state()
    lt2 = glt.Lottery(glt.load(HERE), 5, say=quiet, ask=quiet, auto=True).from_state(json.loads(json.dumps(st)), ps)
    check("the pot survives a save", lt2.pot == lt.pot)


def test_brink_seasons():
    import balance_0711 as b11
    rows = b11.run(6, True)
    wk = [r["win_week"] for r in rows if r.get("win_week")]
    spec = b11.b77.load_modes()[0].get("standard_36") or {}
    check("bot seasons finish with On the Brink on", len(rows) == 6)
    check("no early win before the last act", all(w >= 19 for w in wk), str(wk))


if __name__ == "__main__":
    test_files()
    test_addons()
    test_window_keys()
    test_signature()
    test_visit_and_coupon()
    test_lottery()
    test_brink_seasons()
    print("ALL 0.7.11 CHECKS PASSED!" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
    sys.exit(1 if FAILS else 0)
