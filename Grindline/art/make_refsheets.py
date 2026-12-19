"""GRINDLINE character reference sheets (Dexter, 12-16 v0.1). One locked head per character, drawn by one function,
so the face and silhouette stay the same across the four outfit stages (hoodie, business casual, blazer, executive coat).
Flat cel-shaded standee style on a coloured base ring. Writes ref_<slug>.png and ref_sheet_all.png."""
import cairocffi as cairo, math, sys
OUT=sys.argv[1] if len(sys.argv)>1 else '.'
INK=(0.1,0.1,0.14)
def rgb(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def shade(c,k): return tuple(max(0,min(1,v*k)) for v in c)
CHARS=[
 dict(slug='tanner_vance',name='TANNER VANCE',tag='The Grinder · trades',skin='#d9a37a',hair='#b5562a',hairstyle='buzz',accent='#f08a1c',build=1.18,height=1.0,mark='stubble',ring='#c2552a'),
 dict(slug='sloane_mercer',name='SLOANE MERCER',tag='The Shark · corporate',skin='#f0c8a8',hair='#1c1a22',hairstyle='bob',accent='#d0293c',build=0.92,height=1.08,mark='earring',ring='#55637f'),
 dict(slug='devon_cho',name='DEVON CHO',tag='The Speculator · finance',skin='#e6b98e',hair='#2a2420',hairstyle='swept',accent='#2fae6a',build=0.9,height=1.0,mark='glasses',ring='#c49a2e'),
 dict(slug='player',name='YOU (player stand-in)',tag='The Volunteer of your own life',skin='#a8714d',hair='#3a2a1e',hairstyle='pony',accent='#1fa6a0',build=1.0,height=0.97,mark='none',ring='#8c95a4'),
]
STAGES=[('T1-2','Hoodie'),('T3','Business casual'),('T4-5','Blazer'),('T6','Executive coat')]
def outline(c,w=3): c.set_source_rgb(*INK); c.set_line_width(w); c.stroke_preserve()
def fillc(c,col): c.set_source_rgb(*col); c.fill_preserve(); outline(c); c.new_path()
def head(c,ch,cx,cy,s):
    skin=rgb(ch['skin']); hair=rgb(ch['hair'])
    # hair back
    if ch['hairstyle'] in('bob','pony'):
        c.arc(cx,cy-2*s,30*s,math.pi,2*math.pi); c.line_to(cx+30*s,cy+22*s); c.line_to(cx-30*s,cy+22*s); c.close_path(); fillc(c,hair)
    if ch['hairstyle']=='pony':
        c.move_to(cx+24*s,cy-14*s); c.curve_to(cx+52*s,cy-10*s,cx+46*s,cy+30*s,cx+34*s,cy+40*s); c.curve_to(cx+36*s,cy+16*s,cx+30*s,cy,cx+20*s,cy-6*s); c.close_path(); fillc(c,hair)
    # neck + face
    c.rectangle(cx-9*s,cy+18*s,18*s,16*s); fillc(c,shade(skin,0.85))
    c.save(); c.translate(cx,cy); c.scale(1,1.12); c.arc(0,0,26*s,0,2*math.pi); c.restore(); fillc(c,skin)
    # ears
    for sx in(-1,1): c.arc(cx+sx*26*s,cy+2*s,6*s,0,2*math.pi); fillc(c,skin)
    # hair front
    hs=ch['hairstyle']
    if hs=='buzz': c.arc(cx,cy-4*s,27*s,math.pi*1.05,math.pi*1.95); c.close_path(); fillc(c,hair)
    elif hs=='bob': c.move_to(cx-28*s,cy+6*s); c.curve_to(cx-30*s,cy-34*s,cx+30*s,cy-38*s,cx+28*s,cy+6*s); c.line_to(cx+20*s,cy-12*s); c.line_to(cx-6*s,cy-16*s); c.line_to(cx-22*s,cy-6*s); c.close_path(); fillc(c,hair)
    elif hs=='swept': c.move_to(cx-27*s,cy-4*s); c.curve_to(cx-28*s,cy-40*s,cx+34*s,cy-40*s,cx+28*s,cy-2*s); c.curve_to(cx+20*s,cy-22*s,cx-4*s,cy-26*s,cx-27*s,cy-4*s); c.close_path(); fillc(c,hair)
    else: c.move_to(cx-27*s,cy-2*s); c.curve_to(cx-28*s,cy-36*s,cx+28*s,cy-36*s,cx+27*s,cy-2*s); c.curve_to(cx+12*s,cy-16*s,cx-12*s,cy-18*s,cx-27*s,cy-2*s); c.close_path(); fillc(c,hair)
    # eyes (big anime, same every stage)
    for sx in(-1,1):
        ex=cx+sx*10*s; ey=cy+2*s
        c.save(); c.translate(ex,ey); c.scale(1,1.35); c.arc(0,0,5.2*s,0,2*math.pi); c.restore(); c.set_source_rgb(*INK); c.fill()
        c.arc(ex+1.6*s,ey-2.6*s,1.8*s,0,2*math.pi); c.set_source_rgb(1,1,1); c.fill()
        c.move_to(ex-7*s,ey-10*s+(sx*1.5*s if ch['slug']=='sloane_mercer' else 0)); c.line_to(ex+7*s,ey-10*s-(sx*1.5*s if ch['slug']=='sloane_mercer' else 0)); c.set_line_width(2.4*s); c.set_source_rgb(*shade(hair,0.9)); c.stroke()
    # mouth
    c.move_to(cx-6*s,cy+15*s); c.curve_to(cx-2*s,cy+18*s,cx+2*s,cy+18*s,cx+6*s,cy+15*s); c.set_line_width(2*s); c.set_source_rgb(*INK); c.stroke()
    m=ch['mark']
    if m=='glasses':
        for sx in(-1,1): c.rectangle(cx+sx*10*s-8*s,cy-4*s,16*s,12*s); c.set_line_width(2.2*s); c.set_source_rgb(*INK); c.stroke()
        c.move_to(cx-2*s,cy); c.line_to(cx+2*s,cy); c.stroke()
    elif m=='stubble':
        for i in range(14): a=math.pi*(0.18+0.64*i/13); c.arc(cx+20*s*math.cos(a),cy+4*s+18*s*math.sin(a),1*s,0,2*math.pi); c.set_source_rgb(*shade(hair,0.8)); c.fill()
    elif m=='earring': c.arc(cx-27*s,cy+11*s,3*s,0,2*math.pi); c.set_source_rgb(*rgb('#e8c050')); c.fill_preserve(); outline(c,1.5); c.new_path()
def body(c,ch,cx,top,s,stage):
    b=ch['build']; acc=rgb(ch['accent']); W=44*s*b; H=96*s*ch['height']
    pants={0:'#46506a',1:'#6b5a46',2:'#2f3444',3:'#22242c'}[stage]
    shoes={0:'#f2f2f2',1:'#5a3a22',2:'#2a1c14',3:'#141414'}[stage]
    # legs
    for sx in(-1,1):
        c.rectangle(cx+sx*W*0.28-W*0.2,top+H*0.55,W*0.4,H*0.45); fillc(c,rgb(pants))
        c.rectangle(cx+sx*W*0.28-W*0.24,top+H-2*s,W*0.48,10*s); fillc(c,rgb(shoes))
    # torso by stage
    def torso(col,longer=0):
        c.move_to(cx-W*0.55,top+6*s); c.line_to(cx+W*0.55,top+6*s); c.line_to(cx+W*0.62,top+H*(0.6+longer)); c.line_to(cx-W*0.62,top+H*(0.6+longer)); c.close_path(); fillc(c,col)
    def arms(col):
        for sx in(-1,1):
            c.move_to(cx+sx*W*0.55,top+8*s); c.line_to(cx+sx*W*0.85,top+H*0.5); c.line_to(cx+sx*W*0.62,top+H*0.52); c.line_to(cx+sx*W*0.45,top+18*s); c.close_path(); fillc(c,col)
            c.arc(cx+sx*W*0.74,top+H*0.54,6*s,0,2*math.pi); fillc(c,rgb(ch['skin']))
    if stage==0:
        hood=shade(acc,0.85); torso(hood,0.02); arms(hood)
        c.move_to(cx-W*0.3,top+6*s); c.curve_to(cx-W*0.2,top+26*s,cx+W*0.2,top+26*s,cx+W*0.3,top+6*s); c.set_line_width(3*s); c.set_source_rgb(*shade(hood,0.7)); c.stroke()
        c.rectangle(cx-W*0.28,top+H*0.38,W*0.56,H*0.14); fillc(c,shade(hood,0.75))
        for sx in(-1,1): c.move_to(cx+sx*6*s,top+10*s); c.line_to(cx+sx*6*s,top+30*s); c.set_source_rgb(1,1,1); c.set_line_width(2*s); c.stroke()
    elif stage==1:
        shirt=rgb('#e8eef6'); torso(shirt); arms(shirt)
        c.move_to(cx-10*s,top+6*s); c.line_to(cx,top+18*s); c.line_to(cx+10*s,top+6*s); fillc(c,shade(shirt,0.85))
        c.rectangle(cx-W*0.62,top+H*0.5,W*1.24,6*s); fillc(c,rgb('#3a2a1e'))
        c.rectangle(cx-W*0.35,top+22*s,W*0.7,H*0.22); c.set_source_rgba(*acc,0.85); c.fill()  # sweater vest in accent
    elif stage==2:
        jk=rgb('#2e3a56'); torso(rgb('#f4f4f4')); arms(jk); torso(jk)
        c.move_to(cx-12*s,top+6*s); c.line_to(cx,top+H*0.4); c.line_to(cx+12*s,top+6*s); c.close_path(); fillc(c,rgb('#f4f4f4'))
        c.move_to(cx-3*s,top+14*s); c.line_to(cx+3*s,top+14*s); c.line_to(cx+4*s,top+H*0.36); c.line_to(cx,top+H*0.4); c.line_to(cx-4*s,top+H*0.36); c.close_path(); fillc(c,acc)
    else:
        coat=rgb('#1a1c24'); torso(coat,0.22); arms(coat)
        c.move_to(cx-14*s,top+6*s); c.line_to(cx,top+H*0.42); c.line_to(cx+14*s,top+6*s); c.close_path(); fillc(c,rgb('#f4f4f4'))
        c.move_to(cx-3*s,top+14*s); c.line_to(cx+3*s,top+14*s); c.line_to(cx+4*s,top+H*0.38); c.line_to(cx,top+H*0.42); c.line_to(cx-4*s,top+H*0.38); c.close_path(); fillc(c,acc)
        for sx in(-1,1): c.move_to(cx+sx*14*s,top+6*s); c.line_to(cx+sx*W*0.4,top+H*0.3); c.line_to(cx+sx*6*s,top+H*0.45); c.set_line_width(3*s); c.set_source_rgb(*rgb('#c49a2e')); c.stroke()
        c.arc(cx+W*0.3,top+H*0.2,4*s,0,2*math.pi); fillc(c,rgb('#e8c050'))  # lapel pin
def standee(c,ch,cx,base,s,stage,ring):
    c.new_path()  # base ring with tier pips
    c.save(); c.translate(cx,base); c.scale(1,0.32); c.arc(0,0,62*s,0,2*math.pi); c.restore(); fillc(c,shade(rgb(ring),0.75))
    c.save(); c.translate(cx,base-6*s); c.scale(1,0.32); c.arc(0,0,62*s,0,2*math.pi); c.restore(); fillc(c,rgb(ring))
    tiers={0:2,1:3,2:5,3:6}[stage]
    for i in range(6):
        a=math.pi*(0.15+0.7*i/5); px=cx+48*s*math.cos(a); py=base-6*s+15*s*math.sin(a)
        c.new_path(); c.arc(px,py,4*s,0,2*math.pi); c.set_source_rgb(*((1,0.85,0.3) if i<tiers else shade(rgb(ring),0.5))); c.fill()
    H=96*s*ch['height']; top=base-12*s-H-8*s
    body(c,ch,cx,top,s,stage); head(c,ch,cx,top-24*s,s)
def sheet(ch):
    Wd,Ht=1600,900; sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,Wd,Ht); c=cairo.Context(sf)
    c.set_source_rgb(*rgb('#f6f1e6')); c.paint()
    c.set_source_rgb(*rgb(ch['ring'])); c.rectangle(0,0,Wd,110); c.fill()
    c.select_font_face('Anton'); c.set_font_size(64); c.set_source_rgb(1,1,1); c.move_to(40,82); c.show_text(ch['name'])
    c.select_font_face('DejaVu Sans',0,1); c.set_font_size(26); c.move_to(Wd-560,70); c.show_text('GRINDLINE · REFERENCE SHEET v0.1')
    c.select_font_face('DejaVu Sans'); c.set_font_size(24); c.set_source_rgb(*INK); c.move_to(40,150); c.show_text(ch['tag']+'  ·  LOCKED: face, hair, eye line, build and height ratio. Only the outfit changes.')
    for i,(t,lab) in enumerate(STAGES):
        cx=230+i*380; standee(c,ch,cx,745,2.5,i,ch['ring'])
        c.new_path(); c.select_font_face('DejaVu Sans',0,1); c.set_font_size(26); c.set_source_rgb(*INK); te=c.text_extents(lab); c.move_to(cx-te[4]/2,842); c.show_text(lab)
        c.new_path(); c.select_font_face('DejaVu Sans'); c.set_font_size(20); te=c.text_extents(t); c.move_to(cx-te[4]/2,868); c.show_text('Tier '+t)
    # height guide lines
    c.set_source_rgba(*INK,0.25); c.set_line_width(1); c.set_dash([6,6])
    for y in (745-6*2.5,745-20*2.5-96*2.5*ch['height']-24*2.5-30*2.5): c.move_to(40,y); c.line_to(Wd-40,y); c.stroke()
    c.set_dash([]); c.new_path(); c.set_font_size(15); c.set_source_rgb(*shade(INK,3)); c.move_to(40,Ht-14); c.show_text('© 2026 Simulacrum Studios. All rights reserved. See Legal.   AI-assisted art, Dexter (Claude) for Simulacrum Studios.')
    sf.write_to_png(f"{OUT}/ref_{ch['slug']}.png"); return f"{OUT}/ref_{ch['slug']}.png"
from PIL import Image
paths=[sheet(ch) for ch in CHARS]
ims=[Image.open(p).resize((800,450)) for p in paths]; all_=Image.new('RGB',(1600,900))
for i,im in enumerate(ims): all_.paste(im,((i%2)*800,(i//2)*450))
all_.save(f'{OUT}/ref_sheet_all.png')

