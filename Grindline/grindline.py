"""GRINDLINE studio front (NetRunner, GRL-01, 2026-12-16).

Runs Doc's play edition (grindline_play.py: Coro's v3 engine + one human seat) unchanged, and adds
SAVE and LOAD. The season is fully decided by its seed and your answers, so a save is just those:
type  save  at any prompt to save and quit; start again and choose Continue to pick up where you left.
Saves live in the saves folder next to this file (saves/season.json).
"""
import builtins, io, json, os, random, sys, contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = os.path.join(HERE, "saves", "season.json")
sys.path.insert(0, HERE)


class SaveAndQuit(Exception):
    pass


def main():
    import grindline_play as gp
    real_input = builtins.input
    state = {"argv": [], "answers": []}
    replay = []
    if os.path.exists(SAVE) and "--auto" not in sys.argv:
        try:
            old = json.load(open(SAVE, encoding="utf-8"))
        except Exception:
            old = None
        if old:
            c = real_input("A saved season is waiting (week %s). Continue it (c) or start new (n)? " % old.get("week", "?")).strip().lower()
            if not c.startswith("n"):
                state["argv"], replay = old["argv"], list(old["answers"])
    if not state["argv"]:
        seed = random.randrange(1, 10**6)
        args = sys.argv[1:]
        if "--seed" not in args:
            args = ["--seed", str(seed)] + args
        state["argv"] = args
    week = {"n": 1}
    sink = io.StringIO()
    quiet = contextlib.redirect_stdout(sink) if replay else contextlib.nullcontext()

    def recorded_input(prompt=""):
        if replay:
            a = replay.pop(0)
            state["answers"].append(a)
            if not replay:                                   # caught up: show where we are, then go live
                quiet.__exit__(None, None, None)
                tail = sink.getvalue().splitlines()[-14:]
                print("\n".join(tail))
                print("(Season restored.)")
            return a
        a = real_input(prompt)
        if a.strip().lower() == "save":
            os.makedirs(os.path.dirname(SAVE), exist_ok=True)
            json.dump({"argv": state["argv"], "answers": state["answers"], "week": week["n"]},
                      open(SAVE, "w", encoding="utf-8"), indent=1)
            raise SaveAndQuit()
        state["answers"].append(a)
        return a

    real_open = gp.ticker_open

    def ticker_open(w, data):                               # track the week for the save label
        week["n"] = w
        return real_open(w, data)

    gp.ticker_open = ticker_open
    builtins.input = recorded_input
    sys.argv = [sys.argv[0]] + state["argv"]
    if replay:
        quiet.__enter__()
    try:
        gp.main()
        if os.path.exists(SAVE):
            os.replace(SAVE, SAVE + ".finished")             # the season is over; keep it, out of the way
    except SaveAndQuit:
        print("\nSaved (week %d). Start GRINDLINE again and choose Continue." % week["n"])
    finally:
        builtins.input = real_input


if __name__ == "__main__":
    main()

