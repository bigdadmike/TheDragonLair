import sys, os, random
g, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
os.chdir('/home/claude/thedragonlair/' + g); sys.path.insert(0, 'web'); sys.path.insert(0, '.')
import pygame, textfront, websave
pygame.init(); scr = pygame.display.set_mode((textfront.W, textfront.H))
class K:
    bar = websave.Bar(pygame, textfront.W)
    def tick(s): pass
    def moved(s): pass
if g == 'Starfall':
    import chartview; from starfall import game
    st = game.new_game(7); view = lambda: game.view(st); cmd = lambda c: game.command(st, c); F = chartview.ChartFront
else:
    src = open('web/main.py').read(); src = src[:src.index("TMP = ")]
    ns = {'__name__': 'x', '__file__': os.path.abspath('web/main.py')}; exec(src, ns)
    w = ns['Web'](); view, cmd = w.view, w.command; F = textfront.TextFront
random.seed(11)
f = F(scr, view, cmd, g, keeper=K())
want = {2: 1, 25: 2, 90: 3, 200: 4}
for i in range(201):
    f.draw()
    if i in want: pygame.image.save(scr, os.path.join(out, '%d.png' % want[i]))
    v = view()
    if not v['Options']: break
    f.do(random.choice(v['Options'])['Cmd'])
print(g, sorted(os.listdir(out)))
