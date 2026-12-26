"""Plays whole games through the window's own click areas, with no window: every choice the bot wants for seat one must be
reachable by a click (after scrolling the list or opening an Equip group, as a player would), and the click must land on it.
    python tools/click_soak.py [games]        needs pygame
After Duet's GEM-349 finds: End the turn fell off the screen, and a Citadel card under the panel took its click."""
import itertools
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.argv = [sys.argv[0], "--shots", "-"] + sys.argv[1:]
sys.path.insert(0, os.path.join(ROOT, "view"))
import play as V
from radfall import engine as E, bots as B


def find(app, action):
    for r, a in app.zones:
        if a == action and r.w > 4 and r.h > 4:
            return r
    return None


def click(app, action):
    """Click the thing that does `action`. Scroll or open a group first if it is not on screen. Returns how many clicks it took."""
    n = 0
    for _ in range(400):
        app.draw()
        r = find(app, action)
        if r is not None:
            got = app.resolve(r.center)
            assert got == action, "a click on %r at %s does %r instead" % (action, r.center, got)
            assert 0 <= r.x and r.right <= V.W and 0 <= r.y and r.bottom <= V.H, "%r is off the screen at %s" % (action, r)
            app.click(got)
            return n + 1
        d = app.g.pending
        o = d["options"][action[1]] if action[0] == "opt" else {}
        if o.get("tag") == "equip" and app.sub != o["gear"]:
            n += click(app, ("sub", o["gear"]))
            continue
        before = app.oscroll
        app.oscroll += 60                                # one notch of the wheel
        app.draw()
        if app.oscroll == before:
            if before == 0:
                break
            app.oscroll = 0
            break
    raise AssertionError("no way to click %r: %s" % (action, app.g.pending["options"][action[1]]["label"] if action[0] == "opt" else ""))


def main():
    games = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    app = V.App()
    app.ASK_GUARD_MS = 0
    app.END_GUARD_MS = 0                                     # the soak clicks faster than a hand can
    keys = sorted(k for k in app.decks if not k.startswith("my-"))
    pairs = list(itertools.permutations(keys, 2))
    most_rows = clicks = choices = 0
    for s in range(games):
        a, b = pairs[(s * 7) % len(pairs)]
        app.g = E.Game(app.decks[a], app.decks[b], names=V.seat_names(app.decks[a]["faction"], app.decks[b]["faction"]), humans=(True, False), seed=3000 + s,
                       cards=app.cards, factions=app.fac)
        app.stage, app.viewer, app.sub, app.oscroll = "table", 0, None, 0
        app.run_bots()
        g = app.g
        while g.pending is not None:
            d = g.pending
            most_rows = max(most_rows, len(d["options"]))
            if d["kind"] == "main":
                app.draw()
                for tag in ("end", "fight"):
                    i = next((i for i, o in enumerate(d["options"]) if o["tag"] == tag), None)
                    if i is not None:
                        r = find(app, ("opt", i))
                        assert r is not None and app.resolve(r.center) == ("opt", i), "%s is not on screen in seed %d" % (tag, 3000 + s)
            want = B.choose(g)
            choices += 1
            if d["multi"]:
                for i in want:
                    clicks += click(app, ("opt", i))
                clicks += click(app, ("confirm",))
            else:
                clicks += click(app, ("opt", want))
        app.draw()
    print("click soak: %d games, %d choices made with %d clicks, longest list %d lines; Fight and End the turn were on screen at every Main step" % (games, choices, clicks, most_rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
