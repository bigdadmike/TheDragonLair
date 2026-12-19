"""GRINDLINE desktop icon, 32x32 pixel art in the studio icon family (Dexter, 12-16).
A night skyline in the four district colours, a gold line grinding upward, a small clock. Writes grindline.ico (16-256) and a preview."""
import sys
from PIL import Image, ImageDraw
N=32; OUT=sys.argv[1] if len(sys.argv)>1 else '.'
im=Image.new('RGBA',(N,N),(0,0,0,0)); d=ImageDraw.Draw(im)
bg=(18,20,34); d.rectangle([1,0,N-2,N-1],fill=bg); d.rectangle([0,1,N-1,N-2],fill=bg)
# sky glow band
for y in range(14,24): d.line([1,y,N-2,y],fill=(26+ (y-14)*2,24+(y-14),44))
# skyline: Southside rust, Northgate slate, Midtown steel, Harborline gold
blds=[(1,5,8,(170,78,40)),(6,10,13,(170,78,40)),(11,13,10,(72,92,130)),(14,17,16,(150,156,168)),(18,21,12,(72,92,130)),(22,25,18,(150,156,168)),(26,30,11,(196,152,52))]
for x0,x1,h,c in blds:
    top=29-h; d.rectangle([x0,top,x1,29],fill=c)
    dk=tuple(int(v*0.62) for v in c); d.line([x1,top,x1,29],fill=dk)
    for wy in range(top+2,28,3):
        for wx in range(x0+1,x1,2): d.point((wx,wy),fill=(255,226,140) if (wx+wy)%3 else dk)
d.rectangle([1,29,N-2,30],fill=(30,30,40))
# the grind line: gold, stepping up, with an arrow head
pts=[(2,26),(7,22),(10,24),(15,17),(18,19),(23,11),(26,13),(29,6)]
d.line(pts,fill=(60,40,10),width=3); d.line(pts,fill=(255,200,60),width=1)
for x,y in pts[1:-1]: d.point((x,y),fill=(255,244,200))
d.polygon([(29,4),(30,9),(25,6)],fill=(255,200,60))
# the clock: top left
cx,cy=7,7; d.ellipse([cx-5,cy-5,cx+5,cy+5],fill=(240,236,224),outline=(232,170,40))
d.line([cx,cy,cx,cy-3],fill=(30,30,40)); d.line([cx,cy,cx+3,cy],fill=(190,40,40)); d.point((cx,cy),fill=(30,30,40))
for x,y in ((cx,cy-4),(cx+4,cy),(cx,cy+4),(cx-4,cy)): d.point((x,y),fill=(120,110,100))
im.save(f'{OUT}/grindline_32.png')
big=im.resize((256,256),Image.NEAREST)
big.save(f'{OUT}/grindline.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
big.save(f'{OUT}/grindline_icon_256.png')

