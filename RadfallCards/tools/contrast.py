"""Every word the window draws, measured against what is behind it (GEM-583, Duet). Small text wants 4.5 to 1.
    python tools/contrast.py [games]        needs pygame. Draws the builder, the welcome and whole bot games for all eight factions.
Ends with an error if any word is under the line."""
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
GAMES = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8
sys.argv = [sys.argv[0], "--shots", "-"]
sys.path.insert(0, os.path.join(ROOT, "view"))
import play as V
from radfall import engine as E, bots as B

LINE = 4.5


def watch(app, worst):
    """Wrap App.text: read the colour behind each word before it is drawn."""
    draw = app.text

    def text(s, pos, font="s", col=V.INK, maxw=None):
        if s.strip():
            wide, high = app.f[font].size(s)
            wide = min(wide, maxw or wide)
            for i in range(8):                               # all along the word, at three heights: what lies behind it is painted now (0.4.27)
                for j in (0.2, 0.5, 0.8):
                    x, y = int(pos[0] + wide * i / 7.5), int(pos[1] + high * j)
                    if 0 <= x < V.W and 0 <= y < V.H and app.screen.get_clip().collidepoint(x, y):
                        behind = tuple(app.screen.get_at((x, y)))[:3]
                        key = (app.stage if app.g is None else "table", tuple(col), tuple(v // 6 for v in behind))
                        c = V.contrast(col, behind)
                        if key not in worst or c < worst[key][0]:
                            worst[key] = (c, "%s  on %s" % (s[:40], behind))
        draw(s, pos, font, col, maxw)
    app.text = text


def main():
    app = V.App()
    worst = {}
    watch(app, worst)
    app.trouble = ["A saved deck that would not load."]
    app.waiting = {"names": ["a", "b"], "round": 1, "life": [1, 1], "humans": [True, False]}
    for f in sorted(app.fac):
        app.open_builder(f)
        app.b["note"] = "Not saved: x"
        app.hover = app.cards[app.b["deck"]["citadel"]["chief"]]
        app.draw()
        app.builder_click(("b_out", app.b["deck"]["main"][0]))
        app.hover = app.cards[app.b["deck"]["main"][0]]
        app.draw()
    app.hover, app.stage = None, "welcome"
    keys = sorted(k for k in app.decks if not k.startswith("my-"))
    app.pick.update(diff="thick", dice="game", you=keys[0], rival=keys[1])
    app.draw()
    V.story_shots(app, lambda name: app.draw())               # every kind of page in the story
    app.pick.update(you=keys[0], rival=keys[1])
    for s in range(GAMES):
        a, b = keys[s % len(keys)], keys[(s + 1 + s // len(keys)) % len(keys)]
        app.g = E.Game(app.decks[a], app.decks[b], names=V.seat_names(app.decks[a]["faction"], app.decks[b]["faction"]), humans=(True, False), seed=500 + s, cards=app.cards, factions=app.fac)
        app.sit_down()
        n = 0
        while app.g.pending is not None:
            d = app.g.pending
            if app.g.p[d["pid"]].human:
                if n % 3 == 0 or d["kind"] in ("attackers", "block"):
                    spots = [z for z in app.zones if z[1][0] == "hover"]
                    if spots:
                        z = spots[n * 7 % len(spots)][1]
                        app.hover, app.hover_perm, app.hover_spot = z[1], (z[2] if len(z) > 2 else None), (z[3] if len(z) > 3 else None)
                    if d["multi"]:
                        app.multi = set(B.choose(app.g))
                    app.draw()
                    app.hover = app.hover_perm = app.hover_spot = None
                    app.multi = set()
                n += 1
            app.g.answer(B.choose(app.g))
        app.draw()
        app.look = True
        app.draw()
    app.look, app.recap = False, True
    app.draw()
    app.recap, app.help = False, True
    app.draw()
    low = sorted((c, w, k) for k, (c, w) in worst.items())
    print("contrast: %d pairs of colours looked at; the lowest is %.1f to 1" % (len(low), low[0][0]))
    bad = [x for x in low if x[0] < LINE]
    for c, w, k in bad[:20]:
        print("  %.1f to 1  %s  words %s on %s: %r" % (c, k[0], k[1], k[2], w))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
