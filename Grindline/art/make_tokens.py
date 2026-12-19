"""GRINDLINE status badges and manga reaction tokens v0.1 (Dexter 12-16). Flat round tokens, 256px each, plus a sheet.
Badges: Burnout (steam cloud), Hangry (fork), Audit (padlock). Reactions: sweat-drop, shock-lines, starry eyes, noodle bowl."""
import cairocffi as cairo, math
INK=(0.1,0.1,0.14)
def rgb(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def ink(c,w=6): c.set_source_rgb(*INK); c.set_line_width(w); c.stroke_preserve()
def fl(c,col,w=6): c.set_source_rgb(*col); c.fill_preserve(); ink(c,w); c.new_path()
def disc(c,col,ring):
    c.arc(128,128,118,0,2*math.pi); fl(c,ring,8); c.arc(128,128,100,0,2*math.pi); fl(c,col,4)
def label(c,t):
    c.new_path(); c.select_font_face('Anton'); c.set_font_size(30); te=c.text_extents(t); c.move_to(128-te[4]/2,214); c.set_source_rgb(1,1,1); c.show_text(t)
def burnout(c):
    disc(c,rgb('#c2552a'),rgb('#7a2f14'))
    for x,y,r in ((92,118,30),(128,96,38),(166,118,30),(128,132,34)): c.arc(x,y,r,0,2*math.pi); fl(c,(0.95,0.95,0.97),5)
    for x in (100,128,156): c.move_to(x,150); c.curve_to(x-10,160,x+10,170,x,182); c.set_line_width(6); c.set_source_rgb(0.95,0.95,0.97); c.stroke()
    label(c,'BURNOUT')
def hangry(c):
    disc(c,rgb('#d0293c'),rgb('#7a1420'))
    c.rectangle(120,104,16,90); fl(c,(0.85,0.86,0.9),5)
    c.move_to(100,50); c.line_to(100,96); c.curve_to(100,112,156,112,156,96); c.line_to(156,50); c.line_to(146,50); c.line_to(146,92); c.line_to(138,92); c.line_to(138,50); c.line_to(128+4,50); c.line_to(132,92); c.line_to(124,92); c.line_to(124,50); c.line_to(118,50); c.line_to(118,92); c.line_to(110,92); c.line_to(110,50); c.close_path(); fl(c,(0.85,0.86,0.9),5)
    for x,y in ((70,80),(186,80)): c.move_to(x-12,y-12); c.line_to(x+12,y+12); c.move_to(x+12,y-12); c.line_to(x-12,y+12); c.set_line_width(7); c.set_source_rgb(1,0.85,0.3); c.stroke()
    label(c,'HANGRY')
def audit(c):
    disc(c,rgb('#55637f'),rgb('#2a3346'))
    c.new_path(); c.arc(128,96,30,math.pi,2*math.pi); c.set_line_width(14); c.set_source_rgb(*INK); c.stroke(); c.arc(128,96,30,math.pi,2*math.pi); c.set_line_width(8); c.set_source_rgb(0.8,0.82,0.86); c.stroke()
    c.rectangle(86,96,84,74); fl(c,rgb('#e8c050'),6)
    c.arc(128,124,10,0,2*math.pi); c.set_source_rgb(*INK); c.fill(); c.rectangle(124,126,8,24); c.fill()
    label(c,'AUDIT')
def sweat(c):
    disc(c,rgb('#8fd0ee'),rgb('#2f7fa8'))
    c.move_to(128,52); c.curve_to(176,118,176,170,128,170); c.curve_to(80,170,80,118,128,52); c.close_path(); fl(c,(0.9,0.97,1),6)
    c.arc(110,140,8,0,2*math.pi); c.set_source_rgb(1,1,1); c.fill(); label(c,'SWEAT')
def shock(c):
    disc(c,(1,1,1),rgb('#d0293c'))
    for i in range(24):
        a=2*math.pi*i/24; r0=40 if i%2 else 56; c.move_to(128+r0*math.cos(a),118+r0*math.sin(a)); c.line_to(128+92*math.cos(a),118+92*math.sin(a))
    c.set_line_width(5); c.set_source_rgb(*INK); c.stroke()
    c.new_path(); c.select_font_face('Anton'); c.set_font_size(64); te=c.text_extents('!?'); c.move_to(128-te[4]/2,142); c.set_source_rgb(*rgb('#d0293c')); c.show_text('!?')
    c.new_path(); c.select_font_face('Anton'); c.set_font_size(30); te=c.text_extents('SHOCK'); c.move_to(128-te[4]/2,214); c.set_source_rgb(*INK); c.show_text('SHOCK')
def star(c,x,y,r,col):
    c.new_path()
    for i in range(10):
        a=-math.pi/2+i*math.pi/5; rr=r if i%2==0 else r*0.45; (c.move_to if i==0 else c.line_to)(x+rr*math.cos(a),y+rr*math.sin(a))
    c.close_path(); fl(c,col,4)
def starry(c):
    disc(c,rgb('#c49a2e'),rgb('#7a5c14'))
    for x in (92,164): c.arc(x,112,30,0,2*math.pi); fl(c,(1,1,1),5); star(c,x,112,22,rgb('#e8c050'))
    star(c,128,64,12,(1,1,1)); star(c,190,70,9,(1,1,1)); star(c,62,74,9,(1,1,1))
    c.move_to(104,160); c.curve_to(118,176,138,176,152,160); c.set_line_width(6); c.set_source_rgb(*INK); c.stroke(); label(c,'STARRY')
def noodles(c):
    disc(c,rgb('#2fae6a'),rgb('#17663a'))
    for x in (100,112,124,136,148,160): c.move_to(x,120); c.curve_to(x-8,100,x+8,90,x,70); c.set_line_width(5); c.set_source_rgb(1,0.92,0.6); c.stroke()
    c.move_to(150,60); c.line_to(196,124); c.move_to(164,56); c.line_to(204,120); c.set_line_width(7); c.set_source_rgb(*rgb('#8a5a2e')); c.stroke()
    c.move_to(62,120); c.line_to(194,120); c.curve_to(190,180,66,180,62,120); c.close_path(); fl(c,(0.97,0.95,0.9),6)
    c.rectangle(80,132,96,10); c.set_source_rgb(*rgb('#d0293c')); c.fill(); label(c,'NOODLES')
ALL=[('badge_burnout',burnout),('badge_hangry',hangry),('badge_audit',audit),('react_sweat',sweat),('react_shock',shock),('react_starry',starry),('react_noodles',noodles)]
sheet=cairo.ImageSurface(cairo.FORMAT_ARGB32,7*276+20,320); sc=cairo.Context(sheet); sc.set_source_rgb(*rgb('#f6f1e6')); sc.paint()
for i,(n,fn) in enumerate(ALL):
    sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,256,256); c=cairo.Context(sf); fn(c); sf.write_to_png(f'token_{n}.png')
    sc.set_source_surface(sf,20+i*276,20); sc.paint()
sc.select_font_face('DejaVu Sans'); sc.set_font_size(14); sc.set_source_rgb(*INK); sc.move_to(20,305); sc.show_text('GRINDLINE tokens v0.1 · © 2026 Simulacrum Studios. All rights reserved. See Legal. AI-assisted art, Dexter (Claude) for Simulacrum Studios.')
sheet.write_to_png('tokens_sheet_v01.png')

