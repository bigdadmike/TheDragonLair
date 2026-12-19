"""GRINDLINE board mock v0.1 (Dexter 12-16): the 28-space ring at the tabletop camera angle, four districts, Crosstown Station hub,
two standees on base rings, a glow ring under the active one. Same table-view idea as The Ninth Lamp 3D. Writes board_mock_v01.png."""
import cairocffi as cairo, numpy as np, json, math, sys
sys.argv=[sys.argv[0],'.']
import make_refsheets as R
W,H=1920,1080
DATA=json.load(open('grindline_data.json'))
DCOL={'Southside':'#c2552a','Northgate':'#55637f','Midtown':'#9aa2ae','Harborline':'#c49a2e'}
KIND={'crossroads':'?','sticky_trap':'!','payday':'$','family':'♥','market_pulse':'%','audit':'§','wildcard':'★'}
C=np.array([0.0,-9.2,8.6]); T=np.array([0.0,-0.6,0.0]); F=1380
fw=(T-C)/np.linalg.norm(T-C); rt=np.cross(fw,[0,0,1]); rt/=np.linalg.norm(rt); up=np.cross(rt,fw)
def P(x,y,z=0.0):
    v=np.array([x,y,z])-C; d=v@fw; return (W/2+F*(v@rt)/d, H/2-F*(v@up)/d, d)
# perimeter cells of an 8x8 board, idx 0 at bottom-left going right (Southside along the near edge)
cells=[]
for i in range(7): cells.append((i,0))
for i in range(7): cells.append((7,i))
for i in range(7): cells.append((7-i,7))
for i in range(7): cells.append((0,7-i))
S=1.0; O=-4.0
sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); c=cairo.Context(sf)
g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,0.16,0.12,0.10); g.add_color_stop_rgb(1,0.32,0.22,0.15); c.set_source(g); c.paint()  # the table
def quad(pts,col,ink=True,lw=2):
    c.new_path(); c.move_to(*pts[0][:2]); [c.line_to(*p[:2]) for p in pts[1:]]; c.close_path()
    c.set_source_rgb(*col); c.fill_preserve()
    if ink: c.set_source_rgb(*R.INK); c.set_line_width(lw); c.stroke()
    c.new_path()
# board slab edge + top
quad([P(O-0.3,O-0.3,-0.25),P(O+8.3,O-0.3,-0.25),P(O+8.3,O-0.3,0),P(O-0.3,O-0.3,0)],(0.12,0.13,0.18))
quad([P(O-0.3,O-0.3),P(O+8.3,O-0.3),P(O+8.3,O+8.3),P(O-0.3,O+8.3)],R.rgb('#ece6d6'))
# centre: Crosstown Station
quad([P(O+1.4,O+1.4),P(O+6.6,O+1.4),P(O+6.6,O+6.6),P(O+1.4,O+6.6)],R.rgb('#26303f'))
for k,(a,b) in enumerate(((O+2,O+5.9),(O+2.2,O+2),(O+5.9,O+2),(O+5.9,O+5.9))):  # transit lines to the corners
    pass
cx_,cy_,_=P(O+4,O+4); 
for r,col in ((0.75,'#f2f2f2'),(0.62,'#d9342b')):
    pts=[P(O+4+r*math.cos(t),O+4+r*math.sin(t)) for t in np.linspace(0,2*math.pi,48)]; quad(pts,R.rgb(col))
quad([P(O+3.45,O+3.88),P(O+4.55,O+3.88),P(O+4.55,O+4.12),P(O+3.45,O+4.12)],R.rgb('#26303f'),False)
def text_on(x,y,s,size,col=(1,1,1),bold=True):
    px,py,d=P(x,y); c.new_path(); c.select_font_face('DejaVu Sans',0,1 if bold else 0); c.set_font_size(size*14/d*10/1.0)
    te=c.text_extents(s); c.move_to(px-te[4]/2,py+te[3]/3); c.set_source_rgb(*col); c.show_text(s)
c.new_path(); c.select_font_face('Anton'); 
px,py,d=P(O+4,O+2.6); c.set_font_size(430/d); te=c.text_extents('CROSSTOWN STATION'); c.move_to(px-te[4]/2,py); c.set_source_rgb(1,1,1); c.show_text('CROSSTOWN STATION')
px,py,d=P(O+4,O+5.8); c.new_path(); c.set_font_size(820/d); te=c.text_extents('GRINDLINE'); c.move_to(px-te[4]/2,py); c.set_source_rgb(*R.rgb('#e8c050')); c.show_text('GRINDLINE')
# the 28 spaces
for sp,(gx,gy) in zip(DATA['board_spaces'],cells):
    x0,y0=O+gx*S,O+gy*S; col=R.rgb(DCOL[sp['district']])
    k=sp['kind']; face=col if k=='building' else R.shade(col,1.25)
    quad([P(x0+0.04,y0+0.04),P(x0+0.96,y0+0.04),P(x0+0.96,y0+0.96),P(x0+0.04,y0+0.96)],face)
    if k!='building':
        quad([P(x0+0.12,y0+0.12),P(x0+0.88,y0+0.12),P(x0+0.88,y0+0.88),P(x0+0.12,y0+0.88)],(0.97,0.95,0.9))
        px,py,d=P(x0+0.5,y0+0.5); c.new_path(); c.select_font_face('DejaVu Sans',0,1); c.set_font_size(300/d); te=c.text_extents(KIND[k]); c.move_to(px-te[4]/2-te[0],py-te[1]/2-te[3]/2); c.set_source_rgb(*R.shade(col,0.7)); c.show_text(KIND[k])
    else:
        quad([P(x0+0.04,y0+0.70),P(x0+0.96,y0+0.70),P(x0+0.96,y0+0.96),P(x0+0.04,y0+0.96)] if gy<=3 else [P(x0+0.04,y0+0.04),P(x0+0.96,y0+0.04),P(x0+0.96,y0+0.30),P(x0+0.04,y0+0.30)],R.shade(col,0.7),False)
        w=sp['name'].replace('/','').split(); nm=(w[1] if w[0] in ('The','Crosstown','Northgate','Midtown','Harborline','City') and len(w)>1 else w[0])[:10]; px,py,d=P(x0+0.5,y0+0.45); c.new_path(); c.select_font_face('DejaVu Sans',0,1); c.set_font_size(150/d); te=c.text_extents(nm); c.move_to(px-te[4]/2,py); c.set_source_rgb(1,1,1); c.show_text(nm)
# district labels outside the ring
for name,(x,y) in {'SOUTHSIDE':(O+4,O-0.75),'NORTHGATE':(O+9.6,O+3.3),'MIDTOWN':(O+4,O+8.8),'HARBORLINE':(O-1.6,O+3.3)}.items():
    px,py,d=P(x,y); c.new_path(); c.select_font_face('Anton'); c.set_font_size(520/d); te=c.text_extents(name); c.move_to(px-te[4]/2,py); c.set_source_rgb(*R.rgb(DCOL[name.title()])); c.show_text(name)
# two standees, sized by depth: Tanner on space 2 (active, glow ring), Sloane on space 12
def put(ch,idx,stage,active):
    gx,gy=cells[idx]; px,py,d=P(O+gx+0.5,O+gy+0.5); s=11.0/d
    if active:
        for rr,a in ((1.25,0.25),(1.0,0.45),(0.8,0.8)):
            pts=[P(O+gx+0.5+0.62*rr*math.cos(t),O+gy+0.5+0.62*rr*math.sin(t)) for t in np.linspace(0,2*math.pi,40)]
            c.new_path(); c.move_to(*pts[0][:2]); [c.line_to(*p[:2]) for p in pts[1:]]; c.close_path(); c.set_source_rgba(1,0.85,0.3,a*0.5); c.fill()
    R.standee(c,ch,px,py+4*s,s,stage,ch['ring'])
    c.new_path()
put(R.CHARS[1],12,2,False); put(R.CHARS[0],2,0,True)
# caption
c.new_path(); c.select_font_face('DejaVu Sans',0,1); c.set_font_size(24); c.set_source_rgb(1,1,1); c.move_to(40,50); c.show_text('GRINDLINE · board mock v0.1 · tabletop camera')
c.select_font_face('DejaVu Sans'); c.set_font_size(18); c.move_to(40,80); c.show_text('Active player stands on a glow ring. Tanner (T1, hoodie) on QuickCup Coffee; Sloane (T4, blazer) on Market Pulse.')
c.set_font_size(15); c.set_source_rgba(1,1,1,0.7); c.move_to(40,H-20); c.show_text('© 2026 Simulacrum Studios. All rights reserved. See Legal.   AI-assisted art, Dexter (Claude) for Simulacrum Studios.')
sf.write_to_png('board_mock_v01.png')

