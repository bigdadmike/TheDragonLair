"""Dexter, 0.7.18: Enter never makes a choice that can't be taken back. python test_0718_enter_asks.py (needs only grindline3d.py beside it)."""
import ast, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "grindline3d.py"), encoding="utf-8").read()
keep = [n for n in ast.parse(src).body if (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ENTER_FORCED_CHOICE") or (isinstance(n, ast.FunctionDef) and n.name == "enter_must_ask")]
g = {}; exec(compile(ast.Module(keep, []), "grindline3d.py", "exec"), g); ask = g["enter_must_ask"]
two = {"1": "1", "2": "2"}
for i in g["ENTER_FORCED_CHOICE"]:
    assert ask({"id": i, "tok_map": two, "enter_val": ""}), i
assert ask({"id": "traveller_meet", "tok_map": two, "enter_val": "1"})                      # the Clown: "Swap with Tanner" was one Enter away
assert not ask({"id": "traveller_meet", "tok_map": {"": ""}, "enter_val": ""})             # "Carry on"
assert ask({"id": "shop_haggle_pick", "tok_map": {"1": "1"}, "enter_val": ""})             # one item left to take 25% off: still ask
assert not ask({"id": "notice_r2", "tok_map": {}, "enter_val": ""})
assert not ask({"id": "commute_roll", "tok_map": two, "enter_val": ""})
assert src.count("enter_must_ask(meta)") >= 2                                                # Enter, and Esc
print("enter asks: ok")
