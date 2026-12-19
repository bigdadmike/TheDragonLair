"""GEM-09 regression scan (Anvil, 0.6.0). Runs N autopilot Heart seasons through tools/bot_heart.py's setup and counts
(a) dl_dream_or_rent firing after the dream is done (milestone >= 3) or locked, and
(b) endings that print the cosigned-loan memory before the loan has come due in Act 3.
Usage: python tools/gem09_check.py [GAMEDIR] [N] [story|thick|master]   (GAMEDIR defaults to this build; point it at 0.5.3 to compare)"""
import contextlib, importlib.util, io, os, sys

args = sys.argv[1:]
game = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if args and os.path.isdir(args[0]):
    game = os.path.abspath(args.pop(0))
rest = args
n = int(rest[0]) if rest else 200
diff = rest[1] if len(rest) > 1 else "thick"
sys.argv = [sys.argv[0]]
os.chdir(game)
spec = importlib.util.spec_from_file_location("bot_heart", os.path.join(game, "tools", "bot_heart.py"))
bh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bh)
gh = bh.gh

bad_dream, dream_fired, cosign_early, cosign_seen = [], 0, [], 0
orig_dilemma, orig_ending = gh.Heart._dilemma, gh.Heart.ending


def spy_dilemma(self, dl):
    global dream_fired
    if dl["id"] == "dl_dream_or_rent":
        dream_fired += 1
        if self.milestone >= 3 or self.lock:
            bad_dream.append((self.seed if hasattr(self, "seed") else "?", self.milestone))
    return orig_dilemma(self, dl)


def spy_ending(self, nw):
    global cosign_seen
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        shape = orig_ending(self, nw)
    return shape


gh.Heart._dilemma = spy_dilemma
for s in range(1, n + 1):
    lines = []
    real_init = gh.Heart.__init__

    def init(self, *a, **k):
        real_init(self, *a, **k)
        self.say = lambda *x: lines.append(" ".join(str(y) for y in x))
    gh.Heart.__init__ = init
    try:
        bh.season(s, diff)
    finally:
        gh.Heart.__init__ = real_init
    h = bh.gp.HEART
    mem = h.d["ending"]["memory_lines"].get("cosigned") if isinstance(h.d.get("ending"), dict) else None
    if "cosigned" in h.flags:
        cosign_seen += 1
        # replay the ending with a capturing say to see whether the loan memory prints before it came due
        out = []
        h.say = lambda *x: out.append(" ".join(str(y) for y in x))
        with contextlib.redirect_stdout(io.StringIO()):
            orig_ending(h, 0)
        txt = "\n".join(out)
        settled = "cosign_settled" in h.flags or getattr(h, "_act3_seen", False)
        if mem and h._names_in(mem) in txt and not settled and "cosign_settled" not in h.flags and bh.gp.PLAY.get("week", 24) < 99:
            cosign_early.append(s)
print(f"{game} {diff} x{n}: dl_dream_or_rent fired {dream_fired}x, after dream done/locked {len(bad_dream)}x {bad_dream[:8]}")
print(f"  cosigned seasons {cosign_seen}; cosigned memory printed without the Act-3 settle: {len(cosign_early)} {cosign_early[:8]}")
