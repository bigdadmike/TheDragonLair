"""Dexter, for 0.4.20: a slip can be taken back while nothing has happened yet, and three things the table didn't say."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import window

HEAD = '''
app.pick={"diff":"thick","dice":"system","you":ks[0],"rival":ks[1]}
app.start(); n=0
def mine(kind): return app.g.pending and app.curtain is None and not app.acting and app.g.pending["kind"]==kind and app.g.pending["pid"]==0
def rows(): app.zones=[]; app.draw(); return [a for r,a in app.zones if a[0]=="back"]
'''


class TakeItBack(unittest.TestCase):
    def test_fight_pressed_too_soon(self):
        out = window(HEAD + '''
while n<4000:
    n+=1
    if mine("main") and any(o.get("tag")=="fight" for o in app.g.pending["options"]): break
    go(1)
g=app.g; was=S.where_it_stands(g); k=len(g.answers)
app.click(("opt",next(i for i,o in enumerate(g.pending["options"]) if o.get("tag")=="fight")))
assert mine("attackers") and rows(), g.pending["kind"]
app.click(("back",))
assert mine("main") and len(app.g.answers)==k and S.where_it_stands(app.g)==was and not rows()
app.click(("opt",next(i for i,o in enumerate(app.g.pending["options"]) if o.get("tag")=="fight")))
app.click(("confirm",)); assert rows() and app.can_go_back()=="Back to who attacks"      # nobody sent: it used to stand; since 0.4.33 it can be taken back
app.click(("opt",next(i for i,o in enumerate(app.g.pending["options"]) if o.get("tag")=="end")))
if isinstance(app.sub,tuple): app.click(("sure",app.sub[1] if len(app.sub)>1 else 0))
if app.g.answers and app.g.pending and app.g.pending["kind"]!="main": assert not rows()      # until you do something else
print("fine")
''')
        self.assertIn("fine", out)

    def test_a_card_before_its_target_is_named(self):
        out = window(HEAD + '''
seen=0
while n<9000 and seen<3 and app.g and app.g.pending:
    n+=1
    if mine("main"):
        g=app.g; was=S.where_it_stands(g); hand=list(g.p[0].hand)
        for i,o in enumerate(g.pending["options"]):
            c=o.get("card")
            if o.get("tag")=="cast" and c and c["kind"] in ("Tactic","Plan"):
                app.click(("opt",i))
                if isinstance(app.sub,tuple): app.click(("sub",None)); continue
                if app.g.pending and app.g.naming and app.g.pending["pid"]==0:
                    assert rows(), c["name"]
                    app.click(("back",)); seen+=1
                    assert S.where_it_stands(app.g)==was and app.g.p[0].hand==hand, c["name"]
                else:
                    assert not rows(), c["name"]                # it worked at once, or they answered: no way back
                break
    go(1)
assert seen, n
print("fine", seen)
''')
        self.assertIn("fine", out)


if __name__ == "__main__":
    unittest.main()
