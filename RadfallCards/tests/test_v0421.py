"""0.4.21: a card taken back in a fight stays in the fight, sharper and larger words, and what the first Windows run read wrong."""
import glob
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_take_it_back import HEAD
from test_v0415 import window
from radfall import cards as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class BackIntoTheFight(unittest.TestCase):
    """NetRunner, 0.4.20: a Tactic taken back at "Anything before damage?" went back to the Main step, with every block seen."""

    def test_the_blocks_stay_set(self):
        out = window(HEAD + '''
seen=0
for deal in range(14):
    app.pick={"diff":"thick","dice":"system","you":ks[deal%len(ks)],"rival":ks[(deal+3)%len(ks)]}
    app.start(); n=0
    while n<1500 and seen<3 and app.g and app.g.pending and not app.g.over:
        n+=1
        if mine("respond"):
            g=app.g; was=S.where_it_stands(g); k=len(g.answers); q=g.pending["prompt"]
            fight=[(x.uid,x.attacking,x.blocking) for x in g.board]
            for i,o in enumerate(g.pending["options"]):
                c=o.get("card")
                if c and c["kind"]=="Tactic" and o.get("tag")!="pass":
                    app.click(("opt",i))
                    if isinstance(app.sub,tuple): app.click(("sub",None)); continue
                    if app.g.pending and app.g.naming and app.g.pending["pid"]==0:
                        assert rows(), (c["name"],k,len(app.g.answers),q,app.g.pending["prompt"],app.mark[1:],app.unseen(app.g,0),app.g.log[-4:])
                        app.click(("back",)); seen+=1
                        g=app.g
                        assert g.pending["kind"]=="respond" and g.pending["prompt"]==q and len(g.answers)==k, (c["name"], g.pending["prompt"])
                        assert S.where_it_stands(g)==was and [(x.uid,x.attacking,x.blocking) for x in g.board]==fight, c["name"]
                    break
        go(1)
    if seen>=3: break
assert seen, "no Tactic with a target was cast in a fight"
print("fine", seen)
''')
        self.assertIn("fine", out)


class ManyPeople(unittest.TestCase):
    def test_the_plain_verb(self):
        for said, right in (
                ("Raiders rolled 20, The Choir rolled 3. Raiders goes first and skips the first draw.", "Raiders rolled 20, The Choir rolled 3. Raiders go first and skip the first draw."),
                ("The Sealed is attacking. Anything first?", "The Sealed are attacking. Anything first?"),
                ("Weirborn would get 2 Rads from Sister Kel, and gets 1 less: Filter Mask.", "Weirborn would get 2 Rads from Sister Kel, and get 1 less: Filter Mask."),
                ("The Rusted wins", "The Rusted win"),
                ("Collectors draws 1 and takes a Debt counter (now 1).", "Collectors draw 1 and take a Debt counter (now 1).")):
            self.assertEqual(C.shown(said), right)

    def test_one_body_and_one_seat_keep_theirs(self):
        for said in ("The Choir goes first and skips the first draw.", "The Lens casts Glass Diver.", "Raiders One takes 3 (Life 9).",
                     "The Reckoning against The Changed stands at 10 of 15.", "The Changed's Citadel is Standing."):
            self.assertEqual(C.shown(said), said)


class LargerAndSharper(unittest.TestCase):
    def test_drawn_at_the_windows_own_size(self):
        """The same table at 1280 and at 1.35 and 2 times that: every zone where it was, no word wider than its room, and nothing left blank."""
        out = window('''
app.pick={"diff":"thick","dice":"system","you":ks[0],"rival":ks[1]}; app.start(); go(60)
pg=V.pygame; shots=[]
for k in (1.0,1.35,2.0):
    app.win=pg.display.set_mode((int(1280*k),int(720*k)))
    app.hover=None; app.zones=[]; app.draw()
    assert app.screen.surf.get_size()==(round(1280*app.screen.k),round(720*app.screen.k)) and abs(app.screen.k-k)<.01, app.screen.k
    for (s,f,c),im in app.ink.items(): assert im.get_width()<=app.f[f].size(s)[0]*app.screen.k+2, s
    shots.append((pg.transform.smoothscale(app.screen.surf,(160,90)),[tuple(r) for r,a in app.zones if a[0]!="hover"]))
a=shots[0]
for b in shots[1:]:
    assert a[1]==b[1]
    far=max(max(abs(p-q) for p,q in zip(a[0].get_at((x,y))[:3],b[0].get_at((x,y))[:3])) for x in range(160) for y in range(90))
    print("furthest", far); assert far<110, far
x,y=app.to_table((1000,500)); assert (x,y)==(500,250)
print("fine")
''')
        self.assertIn("fine", out)

    def test_the_first_window_fits_the_screen(self):
        out = window('''
for desk in ((1920,1080),(1366,768),(2560,1440),(3840,2160),(1280,720)):
    V.pygame.display.get_desktop_sizes=lambda: [desk]
    w,h=V.first_size(); print(desk,(w,h)); assert w<=desk[0]-39 and h<=desk[1]-109 and abs(w/h-16/9)<.01
''')
        self.assertIn("1724, 970", out)


class Launchers(unittest.TestCase):
    def test_the_newest_python_is_not_the_first_one_tried(self):
        """GEM-717: "py -3" is Python 3.15 on Michael's PC, and pygame has nothing ready for it."""
        for f in glob.glob(os.path.join(ROOT, "*.cmd")):
            text = open(f, encoding="utf-8").read()
            lists = re.findall(r"for %%V in \((.*?)\) do", text)
            self.assertTrue(lists, f)
            for l in lists:
                self.assertTrue(l.startswith('"py -3.13"') and l.index('"py -3.12"') < l.index('"py -3"'), (f, l))
            self.assertNotRegex(re.sub(r"for %%V in \(.*?\) do", "", text), r"(?m)^\s*(set .*=)?py -3\s")


if __name__ == "__main__":
    unittest.main()
