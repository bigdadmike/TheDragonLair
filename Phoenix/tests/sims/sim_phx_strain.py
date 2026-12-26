"""Children of the Rift, the Breach table: Breach Points, Strain and mutation. Gandor 2026-12-08.
Rule under test: BP pool = proficiency + affinity (Low 0, Moderate 1, High 2); all back on a long rest, half (up) on a short.
Spending past the pool (overdraw) adds 1 Strain a point. A failed save against breachfire or an anomaly adds 1 Strain.
Each time Strain rises, a d20 is rolled in sight: on Strain or less, a MUTATION, and Strain goes back to 0.
A long rest takes 1 Strain off (a Breach Medic's Purge takes 1 more). 100,000 careers a row; an adventure is 3 days of
2 fights and 1 anomaly each, a short rest between fights, a long rest each night."""
import random
def career(seed,lvl_pb,aff,style,medic,adventures=10,rest=2,cap=True):
    r=random.Random(seed);strain=0;muts=0;first=None
    for adv in range(adventures):
        for day in range(3):
            pool=lvl_pb+aff;bp=pool;over=0
            for scene in range(3):
                want={'careful':1,'normal':2,'heavy':4}[style] if scene<2 else 0
                for _ in range(want):
                    if bp>0: bp-=1
                    elif (style=='heavy' or (style=='normal' and r.random()<0.3)) and (not cap or over<lvl_pb):
                        strain+=1;over+=1
                        if r.randint(1,20)<=strain: muts+=1;strain=0;first=first if first is not None else adv
                # anomaly / breachfire: a CON save DC 13 vs +2..+5
                if scene==2 or r.random()<0.25:
                    if r.randint(1,20)+2+aff < 13:
                        strain+=1
                        if r.randint(1,20)<=strain: muts+=1;strain=0;first=first if first is not None else adv
                if scene<2: bp=min(pool,bp+(pool+1)//2)
            strain=max(0,strain-rest-(1 if medic else 0))
    return muts,first
def row(label,**k):
    N=40000;R=[career(s,**k) for s in range(N)]
    m=sum(x[0] for x in R)/N;none=sum(1 for x in R if x[0]==0)/N
    f=sorted(x[1] for x in R if x[1] is not None)
    print(f"{label:52s} mutations in 10 adventures {m:4.2f} | none {100*none:3.0f}% | first in adventure {f[len(f)//2]+1 if f else '-'} (median)")
print("RULED: long rest -2 Strain, overdraw at most your proficiency bonus between long rests. TEN ADVENTURES (30 game days)")
for aff,an in ((0,'Low'),(1,'Moderate'),(2,'High')):
    for st in ('careful','normal','heavy'):
        row(f"PB+2 affinity {an:8s} plays {st:7s}",lvl_pb=2,aff=aff,style=st,medic=False)
print("\nwith a Breach Medic in the crew")
for st in ('normal','heavy'):row(f"affinity High plays {st:7s}, medic",lvl_pb=2,aff=2,style=st,medic=True)

print("\nPB +4 (levels 9-10)")
for st in ('careful','normal','heavy'):row(f"PB+4 affinity High plays {st:7s}",lvl_pb=4,aff=2,style=st,medic=False)
print("\nAS FIRST TRIED (long rest -1, no cap), for the record")
for st in ('careful','heavy'):row(f"first try, affinity High plays {st}",lvl_pb=2,aff=2,style=st,medic=False,rest=1,cap=False)
