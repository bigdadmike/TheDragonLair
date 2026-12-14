"""bot_p1.py: a bot plays P-1 (Parts 1-3) through the game's own seam, options(st) / act(st, cmd), and journals in shorthand.
NetRunner, 2026-12-08 (Doc's lane b for Gandor's gate). Reads nothing but the game; writes the journal and a stats table.

  python tools/bot_p1.py [seeds=30] [out folder=review]

Policies (each seed plays every one):
  smart  each hero takes their best-odds check; in the dive the weakest roller Helps the best; in a fight Flavia edges
         while she has BP, Jonah throws charges at two or more, the two best at Tech/Metasphere go to the node, the rest
         hit the weakest foe.
  naive  each hero takes the first check offered; fights: attack the first foe listed; nobody goes to the node.
Approaches rotate by seed, so every approach of every Part is played.
SHORTHAND, one line a seed:  s07 smart thick | P1 both 3/4 abo | P2 quiet 2/4 half | P3 dive H 1/4 few I-7 | F echoes W r5 dn2 pl3 dmp1 | ST N1 M0 | fl:...
"""
import os, sys, random, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from phoenix import game  # noqa: E402

ABBR = {"all": "all", "allbutone": "abo", "half": "half", "fewer": "few", None: "loud"}

def play(seed, policy, style="thick"):
    st = game.new_game(seed)
    rnd = random.Random(seed * 7 + (1 if policy == "naive" else 0))
    parts = game.data("parts")["Parts"]
    app_pick = {p["Id"]: p["Approaches"][(seed // (1 + i)) % len(p["Approaches"])]["Key"] for i, p in enumerate(parts) if p.get("Approaches")}   # PX-43: the Intermission has none
    J = {"seed": seed, "policy": policy, "style": style, "parts": [], "fights": [], "dead": [], "steps": 0}
    cur = None
    for step in range(2000):
        s = st["Screen"]
        if s == "end": break
        o = game.options(st)
        if not o: J["dead"].append(s); break
        cmd = None
        if s == "cut": cmd = "cut:skip"
        elif s == "welcome": cmd = "go:style"
        elif s == "style": cmd = "style:" + style
        elif s == "dice": cmd = "dice:game"
        elif s == "crew": cmd = "crew:iconic"
        elif s == "part" and game.part(st).get("Downtime"):        # PX-43 (Dexter): the Intermission: rest, then one check each
            p = game.part(st)
            if cur is None or cur["id"] != p["Id"]:
                cur = {"id": p["Id"], "app": "rest", "picks": [], "help": None, "tier": "-"}; J["parts"].append(cur)
            cmd = rnd.choice([x[1] for x in o]) if policy == "naive" else o[0][1]
            if cmd.startswith("down:"): cur["picks"].append(cmd.split(":")[1])
        elif s == "part" and game.part(st).get("NoRoll"):           # PX-52: Part 9, the camp
            cmd = o[0][1]
        elif s == "part":
            p = game.part(st); cur = {"id": p["Id"], "app": app_pick[p["Id"]], "picks": [], "help": None}
            J["parts"].append(cur); cmd = "app:" + cur["app"]
        elif s == "assign":
            picks = [x for x in o if x[1].startswith("pick:")]
            helps = [x for x in o if x[1].startswith("help:")]
            name = picks[0][1].split(":")[1].split("|")[0]
            if policy == "smart":
                p = game.part(st)
                if p.get("Dive") and helps and not st.get("Help"):
                    # the weakest roller helps the best (Gandor's table: Jonah helping Nyx)
                    best = {h["Name"]: max(game.skill_bonus(h, sk)[0] for sk in p["Checks"]) for h in st["Crew"]}
                    lo = min(best, key=best.get); hi = max(best, key=best.get)
                    if name == lo and hi not in st["Assign"]:
                        cmd = "help:%s|%s" % (lo, hi); cur["help"] = "%s>%s" % (lo[:1], hi[:1])
                if not cmd:
                    h = game.hero(st, name); dc = game.dc_of(st, p)
                    sk = max(p["Checks"], key=lambda k: game.odds(st, h, k, dc, game.helped(st, name)))
                    cmd = "pick:%s|%s" % (name, sk)
            else:
                cmd = picks[0][1]
            if cmd.startswith("pick:"): cur["picks"].append(cmd.split(":")[1])
        elif s == "outcome":
            if st.get("Pending") in ("sidequest", "clockpick"): cmd = rnd.choice([x[1] for x in o])   # PX-43: Part 4 HALF picks a clock
            elif any(x[1].startswith("keys:") for x in o): cmd = "keys:open" if policy == "smart" else rnd.choice([x[1] for x in o])   # PX-51: the keys are the rest
            elif any(x[1] == "seal:early" for x in o): cmd = "seal:early" if policy == "smart" else rnd.choice([x[1] for x in o])   # PX-53
            elif st.get("Alcove"): cmd = "alcove:rest" if policy == "smart" else rnd.choice([x[1] for x in o])   # PX-52: Part 8's alcove
            elif st.get("FightNext"): cmd = "fight:start"
            else:
                if cur is not None and "tier" not in cur:
                    cur["tier"] = st.get("Tier"); cur["ok"] = sum((st.get("Rolls") or {}).values())
                cmd = "go:after"
        elif s == "fight":
            f = st["Fight"]
            if f["Over"]:
                won = f.get("Won")
                J["fights"].append({"id": f["Id"], "won": won, "rounds": f["Round"], "downs": fstate["downs"], "pulls": f["Pulls"], "dumped": fstate["dumped"]})
                cmd = "fend"
            else:
                if f["Round"] == 1 and f["Turn"] == 0 and not fstate_open(f):
                    pass
                cmd = fight_pick(st, o, policy)
        else:
            cmd = o[0][1]
        before_down = sum(1 for h in st["Crew"] if h.get("Down")) if s == "fight" else 0
        if s == "fight" and not st["Fight"]["Over"]:
            fstate.setdefault("id", st["Fight"]["Id"])
        if s == "outcome" and cmd == "fight:start": fstate.clear(); fstate.update(downs=0, dumped=0)
        game.act(st, cmd)
        if s in ("fight", "outcome") and st.get("Fight"):
            for line in st["Out"]:
                if line.endswith("goes down."): fstate["downs"] += 1
                if "is dumped out of the dive" in line: fstate["downs"] += 1; fstate["dumped"] += 1
        J["steps"] = step + 1
        if cur is not None and "tier" not in cur and st["Screen"] == "outcome" and st.get("Tier") is not None and cur["id"] == game.part(st)["Id"]:
            cur["tier"] = st.get("Tier"); cur["ok"] = sum((st.get("Rolls") or {}).values())
    J["end"] = st["Screen"]; J["flags"] = list(st["Flags"]); J["clocks"] = dict(st["Clocks"])
    J["strain"] = {h["Name"]: h["Strain"] for h in st["Crew"]}; J["mut"] = sum(len(h.get("Mutations", [])) for h in st["Crew"])
    J["hp"] = sum(h["Hp"] for h in st["Crew"]) / max(1, sum(h["MaxHp"] for h in st["Crew"]))
    return J

fstate = {"downs": 0, "dumped": 0}
def fstate_open(f): return False

def fight_pick(st, o, policy):
    f = st["Fight"]; h = game.current(st); cmds = [c for _, c in o]
    foes = sorted(game.standing_foes(st), key=lambda x: x["Hp"])
    if policy == "naive":
        return next((c for c in cmds if c.startswith("atk:")), cmds[0])
    fd = game.data("parts")["Fights"][f["Id"]]
    if fd.get("Node"):
        ranked = sorted(st["Crew"], key=lambda x: -game.skill_bonus(x, game.best_skill(x, fd["Node"]["Skills"]))[0])
        runners = [x["Name"] for x in ranked[:2]]
        if h["Name"] in runners:
            if "node" in cmds: return "node"
            if "tonode" in cmds: return "tonode"
    if fd.get("Objective"):                                   # PX-43 (Dexter): the best at Tech works Part 6's stabilizer
        best = max(st["Crew"], key=lambda x: game.skill_bonus(x, fd["Objective"]["Skill"])[0])["Name"]
        if h["Name"] == best:
            if "obj" in cmds and f.get("SteadyUntil", 0) < f["Round"]: return "obj"
            if "toobj" in cmds: return "toobj"
    if fd.get("Integrity") and "hold" in cmds and f.get("Integrity", 100) <= 55:   # PX-61: the best at Tech holds the stabilizer when it runs low
        best = max(st["Crew"], key=lambda x: game.skill_bonus(x, "Tech")[0])["Name"]
        if h["Name"] == best: return "hold"
    if fd.get("Seal") and "seal" in cmds:                      # PX-52 (Gandor): the best at the seal's skills works Part 7's gate
        best = max(st["Crew"], key=lambda x: game.skill_bonus(x, game.best_skill(x, fd["Seal"]["Skills"]))[0])["Name"]
        if h["Name"] == best: return "seal"
    if "charge" in cmds and len(foes) >= 2: return "charge"
    if foes:
        e = "edge:%d" % foes[0]["Id"]
        if e in cmds: return e
        a = "atk:%d" % foes[0]["Id"]
        if a in cmds: return a
    return cmds[0]

def line(J):
    bits = ["s%02d %s %s" % (J["seed"], J["policy"], J["style"])]
    for p in J["parts"]:
        bits.append("%s %s%s %s/4 %s" % (p["id"].upper(), p["app"], " H" + p["help"] if p.get("help") else "", p.get("ok", "-"), ABBR.get(p.get("tier"), "?")))
    for f in J["fights"]:
        bits.append("F %s %s r%d dn%d pl%d dmp%d" % (f["id"], "W" if f["won"] else "L", f["rounds"], f["downs"], f["pulls"], f["dumped"]))
    bits.append("ST " + " ".join("%s%d" % (k[:1], v) for k, v in J["strain"].items()) + " mut%d hp%d%%" % (J["mut"], round(100 * J["hp"])))
    bits.append("fl:" + ",".join(J["flags"]))
    if J["dead"] or J["end"] != "end": bits.append("BAD: stuck at %s" % (J["dead"] or J["end"]))
    return " | ".join(bits)

def stats(Js):
    out = []
    by = collections.defaultdict(collections.Counter)
    for J in Js:
        for p in J["parts"]: by[(J["policy"], p["id"], p["app"] + ("+help" if p.get("help") else ""))][ABBR.get(p.get("tier"), "?")] += 1
    out.append("CHECK ROUNDS (share of results)")
    for k in sorted(by):
        c = by[k]; n = sum(c.values())
        out.append("  %-6s %s %-12s n=%4d  " % (k[0], k[1].upper(), k[2], n) + "  ".join("%s %3d%%" % (t, round(100 * c[t] / n)) for t in ("all", "abo", "half", "few", "loud") if c[t]))
    fx = collections.defaultdict(list)
    for J in Js:
        for f in J["fights"]: fx[(J["policy"], f["id"])].append(f)
    out.append("FIGHTS")
    for k in sorted(fx):
        L = fx[k]; n = len(L)
        out.append("  %-6s %-9s n=%4d won %3d%%  rounds %.1f  someone down %3d%%  dumped from the dive %3d%%  by the node %3d%%" % (
            k[0], k[1], n, round(100 * sum(f["won"] for f in L) / n), sum(f["rounds"] for f in L) / n,
            round(100 * sum(f["downs"] > 0 for f in L) / n), round(100 * sum(f["dumped"] > 0 for f in L) / n),
            round(100 * sum(f["pulls"] >= game.data("parts")["Fights"]["echoes"]["Node"]["Need"] for f in L) / n)))
    for pol in ("smart", "naive"):
        P = [J for J in Js if J["policy"] == pol]
        if not P: continue
        out.append("ENDS %s: finished %d of %d; mutations %d; Strain>0 at the end in %d%% of games; crew hp at the end %d%%" % (
            pol, sum(J["end"] == "end" for J in P), len(P), sum(J["mut"] for J in P), round(100 * sum(any(J["strain"].values()) for J in P) / len(P)),
            round(100 * sum(J["hp"] for J in P) / len(P))))
    return "\n".join(out)

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "review")
    os.makedirs(outdir, exist_ok=True)
    journal = []
    for seed in range(n):
        for pol in ("smart", "naive"):
            journal.append(play(seed, pol))
    big = [play(s, pol) for s in range(1000, 1000 + 1000) for pol in ("smart", "naive")]
    with open(os.path.join(outdir, "bot_p1_journal.txt"), "w", encoding="utf-8") as h:
        h.write("# P-1 bot journal (shorthand), %d seeds x smart/naive, game %s\n" % (n, game.VERSION if hasattr(game, "VERSION") else "?"))
        h.write("# s=seed | P<part> <approach> [H helper>helped] <successes>/4 <all|abo|half|few|loud> | F <fight> W/L r<rounds> dn<downs> pl<node pulls> dmp<dumped> | ST strain by initial, mutations, crew hp | fl: flags\n")
        h.write("\n".join(line(J) for J in journal) + "\n\n")
        h.write("# STATS over 1,000 more seeds a policy (seeds 1000-1999)\n" + stats(big) + "\n")
    print(stats(big))
