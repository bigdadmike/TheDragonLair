"""Dexter, for 0.4.16: a card that would be spent for nothing asks first, and a click on a card with nothing to do says why."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import window

HEAD = '''
app.pick={"diff":"thick","dice":"system","you":ks[0],"rival":ks[1]}
app.start(); n=0
while not (app.g.pending and app.curtain is None and not app.acting and app.g.pending["kind"]=="main" and app.g.pending["pid"]==0) and n<4000: go(1); n+=1
g=app.g; me=g.p[0]
def put(name, **kw):
    x=E.Perm(next(c for c in app.cards.values() if name in c["name"]),0,uid=90000+len(g.board)); x.sick=False
    for k,v in kw.items(): setattr(x,k,v)
    g.board.append(x); return x
def show(options): g.pending["options"]=options+[{"label":"End the turn","value":("end",),"tag":"end"}]; app.zones=[]; app.draw()
def press(pm): app.press(next(r.center for r,a in reversed(app.zones) if a[0]=="hover" and len(a)>2 and a[2] is pm)); app.draw()
'''


class TwoClicks(unittest.TestCase):
    def test_a_use_for_nothing_asks_first(self):
        out = window(HEAD + '''
x=put("Ilse"); me.hand[:]=[]
for k in list(me.cit):
    if isinstance(me.cit[k],dict) and me.cit[k].get("state")=="zone": me.cit[k]["state"]="gone"
use=[o for o in g.abilities(0,"main") if o["uid"]==x.uid]
assert use and "you hold nothing" in use[0]["label"], use
show(use); app.click(("opt",0)); app.draw()
assert not x.tapped and app.sub==("sure",0), app.sub
if os.environ.get("SHOT"): V.pygame.image.save(app.screen.surf, os.environ["SHOT"]+"1.png")
app.click(("sub",None)); app.draw(); assert not x.tapped and app.sub is None
app.click(("opt",0)); app.draw(); app.click(("sure",0)); assert x.tapped
print("fine")
''')
        self.assertIn("fine", out)

    def test_a_gear_says_why(self):
        out = window(HEAD + '''
for q in list(g.board):
    if q.ctrl==0 and q.kind!="Site": g.board.remove(q)
gear=next(c for c in app.cards.values() if c["type"]=="Gear"); surv=next(c for c in app.cards.values() if c["kind"]=="Survivor")
a=put(gear["name"]); show([]); press(a)
assert "you have none" in app.tip[2], app.tip
s=put(surv["name"]); a.att=s.uid; show([]); press(s)
if app.tip is None or app.tip[2].split()[0] not in s.name: raise SystemExit("survivor: %r"%(app.tip,))
w=V.X.why_still(g,0,a); assert "nobody else to carry it" in w, w
t=put(surv["name"]); w=V.X.why_still(g,0,a); assert "Moving it costs" in w, w
a.att=None; show([]); press(a); assert "Giving" in app.tip[2], app.tip
if os.environ.get("SHOT"): V.pygame.image.save(app.screen.surf, os.environ["SHOT"]+"2.png")
before=app.tip; go(1); app.draw(); assert g.pending is not before[1] or len(g.log)!=before[0]
print("fine")
''')
        self.assertIn("fine", out)


if __name__ == "__main__":
    unittest.main()
