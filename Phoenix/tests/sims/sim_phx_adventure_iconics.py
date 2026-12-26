"""Chapter 15 again, with the iconic sheets of Appendix A rolled attack by attack (not the Class table's averages).
Same foes (BOOK2 in sim_phx_adventure.py), same rests. Gandor 2026-12-08."""
import random
R=random.Random(2125)
def d(n,s): return sum(R.randint(1,s) for _ in range(n))
def foe(r,n): return dict(n=n,hp=5 if r==0 else 6+11*r,ac=12+r//3,atk=3+r//2+(1 if r>=4 else 0),dmg=3 if r==0 else round(3+2.5*r),sv=r//2+1,construct=n in('Riftveil construct','Breach guardian','Construct','Echo'))
def pcs():
    return [dict(n='Marcus',mx=24,ac=14,dex=5,hdie=7,hd=3),dict(n='Flavia',mx=28,ac=14,dex=4,hdie=8,hd=3,bp=3),
            dict(n='Jonah',mx=28,ac=16,dex=2,hdie=8,hd=3,ch=3),dict(n='Nyx',mx=21,ac=13,dex=4,hdie=6,hd=3,fix=1)]
def atk(b,ac,adv=False):
    r=R.randint(1,20)
    if adv: r=max(r,R.randint(1,20))
    return r==20 or (r!=1 and r+b>=ac), r==20
def turn(p,foes,rnd):
    live=[f for f in foes if f['hp']>0]
    if not live: return
    t=min(live,key=lambda f:f['hp'])
    if p['n']=='Marcus':
        h,c=atk(5,t['ac'])
        if h: t['hp']-=d(2 if c else 1,8)+3+(d(4 if c else 2,6) if R.random()<.7 else 0)
    elif p['n']=='Flavia':
        h,c=atk(5,t['ac'])
        if h:
            dm=d(2 if c else 1,10)+3
            if p['bp']>0 and (t['hp']>dm): p['bp']-=1; dm+=d(2 if c else 1,8)
            t['hp']-=dm
    elif p['n']=='Jonah':
        if p['ch']>0 and len(live)>=2 and R.random()<.4:
            p['ch']-=1
            for f in sorted(live,key=lambda f:f['hp'])[:2]:
                dm=d(2,6); f['hp']-= dm if R.randint(1,20)+f['sv']<13 else dm//2
        else:
            h,c=atk(4,t['ac'])
            if h: t['hp']-=d(4 if c else 2,4)+2
    else:
        h,c=atk(5,t['ac'],adv=t['construct'])
        if h: t['hp']-=d(2 if c else 1,8)
        live=[f for f in foes if f['hp']>0]
        if live:
            t=min(live,key=lambda f:f['hp']); h,c=atk(5,t['ac'])
            if h: t['hp']-=d(2 if c else 1,6)+2
def fight(P,foes,haz):
    foes=[dict(f) for f in foes]; downs=0; rnd=0
    while rnd<30:
        rnd+=1
        for p in P:
            if p['hp']>0: turn(p,foes,rnd)
        if all(f['hp']<=0 for f in foes): return rnd,downs,False
        for f in foes:
            if f['hp']<=0: continue
            up=[p for p in P if p['hp']>0]
            if not up: return rnd,downs,True
            p=R.choice(up); h,c=atk(f['atk'],p['ac'])
            if h:
                p['hp']-=round(R.uniform(.5,1.5)*f['dmg'])*(2 if c else 1)
                if p['hp']<=0: p['hp']=0; downs+=1
        if haz and rnd%haz[0]==0:
            for p in P:
                if p['hp']<=0: continue
                dm=d(haz[2],haz[3]); dm= dm//2 if R.randint(1,20)+p['dex']>=haz[1] else dm
                p['hp']-=dm
                if p['hp']<=0: p['hp']=0; downs+=1
        if not any(p['hp']>0 for p in P): return rnd,downs,True
    return rnd,downs,False
def short(P):
    for p in P:
        n=min(2,p['hd']); p['hd']-=n; p['hp']=min(p['mx'],max(p['hp'],0)+n*p['hdie'])
        if p.get('fix'): p['hp']=min(p['mx'],p['hp']+d(1,8)+3)
def long(P):
    for p in P:
        p['hp']=p['mx']; p['hd']=3
        if 'bp' in p: p['bp']=3
        if 'ch' in p: p['ch']=3
PLAN=[('P3 Riftnet Echoes',[foe(2,'Echo')]*3,(3,13,2,6),None),
      ('P5 Breach-locked container',[foe(4,'Warped operative')]+[foe(0,'Enforcer')]*2,(2,13,2,6),'short'),
      ('P6 Riftstalker ambush',[foe(2,'Riftstalker')]*2+[foe(1,'Enforcer')],None,None),
      ('P7 Vault 42 gate',[foe(3,'Riftveil construct')]*2+[foe(1,'Guard')]*2,None,'long'),
      ('P8a Relic guardians',[foe(3,'Breach guardian')]*2+[foe(2,'Breach guardian')],None,'short'),
      ('P8b Defense constructs',[foe(0,'Construct')]*4,None,None)]
def run(label,plan,N=20000):
    st={};tpk=0
    for _ in range(N):
        P=pcs()
        for p in P: p['hp']=p['mx']
        for name,foes,haz,b in plan:
            if b=='short': short(P)
            if b=='long': long(P)
            r,dn,t=fight(P,foes,haz)
            s=st.setdefault(name,[0,0,0,0,0]); s[0]+=1;s[1]+=r;s[2]+=dn;s[3]+=(dn>0);s[4]+=sum(p['hp'] for p in P)/sum(p['mx'] for p in P)
            if t: tpk+=1; break
            if not name.startswith('P8a'):
                for p in P:
                    if p['hp']<=0: p['hp']=1
    print(f'\n== {label} (N={N}) == all four down somewhere: {100*tpk/N:.2f}%')
    for n,s in st.items(): print(f"{n:30s} rounds {s[1]/s[0]:4.1f}  someone down {100*s[3]/s[0]:5.1f}%  crew hp after {100*s[4]/s[0]:3.0f}%")
run('Iconic sheets, the printed adventure',PLAN)
run('Iconic sheets, Part 6 escape failed (+1 enforcer)',[p if not p[0].startswith('P6') else (p[0],p[1]+[foe(1,'Enforcer')],p[2],p[3]) for p in PLAN])
run('Iconic sheets, no rest on the spiral',[p if not p[0].startswith('P8a') else (p[0],p[1],p[2],None) for p in PLAN])

# ---- The sheets roll crits both ways and Nyx has 21 hp, not 24: 6.2% all-down is too many for "in the thick of it".
# Third build: Part 6 is the two Riftstalkers alone (the enforcer arrives only if the escape fails); Part 7 has one guard;
# Part 8 wave 1 is two rank 3 guardians and one rank 1.
PLAN3=[('P3 Riftnet Echoes',[foe(2,'Echo')]*3,(3,13,2,6),None),
      ('P5 Breach-locked container',[foe(4,'Warped operative')]+[foe(0,'Enforcer')]*2,(2,13,2,6),'short'),
      ('P6 Riftstalker ambush',[foe(2,'Riftstalker')]*2,None,None),
      ('P7 Vault 42 gate',[foe(3,'Riftveil construct')]*2+[foe(1,'Guard')],None,'long'),
      ('P8a Relic guardians',[foe(3,'Breach guardian')]*2+[foe(1,'Breach guardian')],None,'short'),
      ('P8b Defense constructs',[foe(0,'Construct')]*4,None,None)]
run('Third build (printed)',PLAN3)
run('Third build, Part 6 escape failed (+1 enforcer rank 1)',[p if not p[0].startswith('P6') else (p[0],p[1]+[foe(1,'Enforcer')],p[2],p[3]) for p in PLAN3])
run('Third build, no rest on the spiral',[p if not p[0].startswith('P8a') else (p[0],p[1],p[2],None) for p in PLAN3])
run('Third build, one sitting, no long rest',[p if not p[0].startswith('P7') else (p[0],p[1],p[2],'short') for p in PLAN3])

# ---- Chapter 10's difficulty table on the third build, with the sheets.
def rank_of(f): return 0 if f['hp']==5 else (f['hp']-6)//11
def story(plan): return [(n,[foe(max(0,rank_of(f)-1),f['n']) for f in fs],(h[0],h[1],max(1,h[2]//2),h[3]) if h else None,b) for n,fs,h,b in plan]
def master(plan):
    out=[]
    for n,fs,h,b in plan:
        nf=[]
        for f in fs: g=dict(f); g['atk']+=1; g['hp']=round(g['hp']*1.1); nf.append(g)
        out.append((n,nf,(h[0],h[1],3,h[3]) if h else None,b))
    return out
run('Story-heavy on the third build',story(PLAN3))
run('Master on the third build (+1 to hit, +10% hp, hazards 3d6)',master(PLAN3))

# ---- Hand-play found it: Part 7's turrets stay up on a bad check round (half: one turret, fewer: two), and that was
# never measured. Turret = a rank 1 foe (it cannot move; the model never moves anyone, so the same).
run('Third build, Part 7 with one turret up',[p if not p[0].startswith('P7') else (p[0],p[1]+[foe(1,'Turret')],p[2],p[3]) for p in PLAN3])
run('Third build, Part 7 with both turrets up',[p if not p[0].startswith('P7') else (p[0],p[1]+[foe(1,'Turret')]*2,p[2],p[3]) for p in PLAN3])
run('Third build, Part 7 with both turrets up, turrets rank 0',[p if not p[0].startswith('P7') else (p[0],p[1]+[foe(0,'Turret')]*2,p[2],p[3]) for p in PLAN3])
