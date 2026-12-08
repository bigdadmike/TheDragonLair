"""SSGMS, the Market table and the Spell shop table: sim behind the ruling.
Gandor, 2026-12-07.  Run: python3 sim_ssgms_market.py > sim_ssgms_market_out.txt
ASSUMED book: 60 spells of levels 1-5 split 20/14/12/8/6 (not counted from the Card Forge)."""
import random
BOOK={1:20,2:14,3:12,4:8,5:6}
def lvl(r):
    d=r.randint(1,20)
    return 1 if d<=8 else 2 if d<=13 else 3 if d<=17 else 4 if d<=19 else 5
def scroll(r,shelf):
    for _ in range(50):
        L=lvl(r); s=(L,r.randrange(BOOK[L]))
        if s not in [x[0] for x in shelf]: return s
    return s
def spellshop(seed,weeks=52,sell=6,arr=(0,1,2),want=(1,0),cap=8):
    r=random.Random(seed); shelf=[]
    for _ in range(4+r.randint(1,4)): shelf.append([scroll(r,shelf),0])
    stays=[];seen=0;first=None;auction=0;sizes=[];turn4=[]
    snap=None
    for w in range(1,weeks+1):
        if w%4==1: snap=set(x[0] for x in shelf)
        keep=[]
        for s in shelf:
            if r.randint(1,sell)==1: stays.append(w-s[1])
            else: keep.append(s)
        shelf=keep
        for _ in range(r.choice(arr)):
            if len(shelf)>=cap:
                o=min(shelf,key=lambda x:x[1]); shelf.remove(o); auction+=1; stays.append(w-o[1])
            shelf.append([scroll(r,shelf),w])
        while len(shelf)<3: shelf.append([scroll(r,shelf),w])
        sizes.append(len(shelf))
        if w%4==0: turn4.append(1-len(snap&set(x[0] for x in shelf))/max(1,len(snap)))
        if want in [x[0] for x in shelf]:
            seen+=1
            if first is None: first=w
    return dict(stay=sum(stays)/max(1,len(stays)),seen=seen/weeks,first=first,auction=auction,size=sum(sizes)/len(sizes),turn=sum(turn4)/len(turn4))
def run(label,N=4000,**k):
    R=[spellshop(s,**k) for s in range(N)]
    m=lambda f:sum(r[f] for r in R)/N
    fs=[r['first'] for r in R if r['first']]
    print(f"{label}: shelf {m('size'):.1f} | a scroll stays {m('stay'):.1f} wk | shelf changed in 4 wk {100*m('turn'):.0f}% | auctions a year {m('auction'):.1f} | a wanted spell on the shelf {100*m('seen'):.0f}% of weeks, turns up within the year in {100*len(fs)/N:.0f}% of shops (median week {sorted(fs)[len(fs)//2] if fs else '-'})")
print("SPELL SHOP, a year, 4,000 shops each row")
for L in (1,3,5):
    run(f"RULED (sells 1 in 6 a week, 0-2 arrive), wanted = one level {L} spell",want=(L,0))
run("slow (sells 1 in 10, 0-1 arrive), level 1",sell=10,arr=(0,0,1),want=(1,0))
run("fast (sells 1 in 3, 1-3 arrive), level 1",sell=3,arr=(1,2,3),want=(1,0))
# MARKET: goods and caravans
SIZE={'hamlet':(2,6,1),'village':(4,3,1),'town':(6,2,2),'city':(10,1,3)}  # notable stock, caravan 1 in N a week... see below
def market(seed,size,weeks=52):
    r=random.Random(seed); n,car,lots=SIZE[size]
    stock=[0]*n  # week arrived
    GOODS=8; last=[0]*GOODS; scarce=0;glut=0;car_n=0;sold=0;empty=0
    for w in range(1,weeks+1):
        stock=[s for s in stock if r.randint(1,6)!=1] ; sold+=n-len(stock) if False else 0
        if r.randint(1,6)<= {6:1,3:2,2:3,1:5}[car]:
            car_n+=1
            for _ in range(lots):
                g=r.randrange(GOODS); last[g]=w
            while len(stock)<n: stock.append(w)
        empty+=n-len(stock)
        scarce+=sum(1 for g in range(GOODS) if w-last[g]>=4)
        glut+=sum(1 for g in range(GOODS) if last[g]==w)
    return car_n,empty/weeks/n,scarce/weeks,glut/weeks
print("\nMARKET, a year, 4,000 of each: caravan chance a week hamlet 1 in 6, village 2, town 3, city 5; a caravan brings 1/1/2/3 goods of 8 and refills the notable shelf")
for sz in SIZE:
    R=[market(s,sz) for s in range(4000)]
    a=lambda i:sum(x[i] for x in R)/len(R)
    print(f"{sz:8s}: caravans a year {a(0):.0f} | notable shelf empty {100*a(1):.0f}% | goods SCARCE (+25%) at a time {a(2):.1f} of 8 | goods CHEAP (-10%) this week {a(3):.1f}")
# MILANGE
def milange(seed,meet=12):
    r=random.Random(seed); wares=set(r.sample(range(12),6)); seen=set(wares)
    for _ in range(meet-1):
        out=set(r.sample(sorted(wares),3)); new=set(r.sample(sorted(set(range(12))-wares),3)); wares=(wares-out)|new; seen|=wares
    return len(seen)
for m in (1,2,3,4,6):
    print(f"MILANGE met {m} time(s): of his 12 wares the party has been offered {sum(milange(s,m) for s in range(4000))/4000:.1f}")
# RULED market: LEAN, not good-by-good scarcity (the rows above show good-by-good fails: a hamlet had 6.9 of 8 goods scarce)
print("\nMARKET AS RULED: LEAN = no caravan for 8 / 6 / 4 / 2 weeks (hamlet/village/town/city): everything brought in is +25% until one comes")
for sz,(ch,lean) in {'hamlet':(1,8),'village':(2,6),'town':(3,4),'city':(5,2)}.items():
    lw=0;spells=0;N=4000
    for s in range(N):
        r=random.Random(s);gap=0;was=False
        for w in range(52):
            if r.randint(1,6)<=ch: gap=0
            else: gap+=1
            L=gap>=lean; lw+=L
            if L and not was: spells+=1
            was=L
    print(f"{sz:8s}: lean {100*lw/N/52:.0f}% of weeks, {spells/N:.1f} lean spells a year")
