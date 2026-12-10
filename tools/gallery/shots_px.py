import sys, os, random
game_dir, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
os.chdir('/home/claude/thedragonlair/'+game_dir); sys.path.insert(0,'.'); sys.path.insert(0,'view'); sys.path.insert(0,'web')
class LS(dict):
    def setItem(s,k,v): s[k]=v
    def getItem(s,k): return s.get(k)
    def removeItem(s,k): s.pop(k,None)
class Win: pass
W=Win(); W.localStorage=LS(); W.eval=lambda s: None
import websave; websave.WIN=W
import pygame
n=[0]
def shot(v, scr):
    v.draw(); n[0]+=1; pygame.image.save(scr, os.path.join(out,'%d.png'%n[0]))
if game_dir=='Phoenix':
    import webwrap
    cap={}
    webwrap.run=lambda *a, **k: cap.update(dict(zip(['title','key','filename','size','make','handle','snapshot','restore'],a), **k))
    exec(compile(open('web/main.py').read(),'main','exec'),{'__file__':os.path.abspath('web/main.py'),'__name__':'x'})
    scr,v,k=webwrap.setup(cap['title'],cap['key'],cap['filename'],cap['size'],cap['make'],cap['snapshot'],cap['restore'],cap.get('keys',()),cap.get('bar_y',6))
    rnd=random.Random(3)
    for i in range(400):
        if i in (1,40,140,330): shot(v,scr)
        v.draw()
        if not v.buttons: v.do('cut:next'); continue
        r,c=rnd.choice(v.buttons); v.click(r.center)
else:
    src=open('web/main.py').read().replace('import platform','import platform_NOPE')
    i=src.index('    clock = pygame.time.Clock()\n    run = True')
    src=src[:i]+'    return v, keeper, screen\n\n'
    src=src.replace('async def main():','def setup():')
    g={'__file__':os.path.abspath('main.py'),'__name__':'x'}
    exec(compile(src,'main','exec'),g)
    v,k,scr=g['setup']()
    if game_dir=='NinthLamp':
        v.setup=None; shot(v,scr)
        for j,d in enumerate('EEEENNNNEEEESSSWWW'):
            v.say(v.w.step(d)) if not v.w.scene else v.say(v.w.go_on())
            if j in (3,11): shot(v,scr)
    else:
        from altered import career
        shot(v,scr)
        for x in ['go','thick','game','Vex','street','keep','runner']: career.answer(v.c,x)
        v.begin(); shot(v,scr)
print(game_dir, sorted(os.listdir(out)))
