"""sim_ssgms_encounters.py (Gandor, 2026-12-07): SSGMS, an encounter table of our own for d20 fantasy at the table.
Monsters by RANK 0..12 on our own curve (not any book's stat blocks): HP 6 + 11 x rank (rank 0: 5), AC 12 + rank // 3,
attack +3 + rank // 2 + (rank >= 4), damage a hit 3 + 2.5 x rank (rank 0: 3), attacks 1 (2 from rank 5, 3 from rank 10).
A party member of level L (an average of the four classic roles): HP 8 + 6.5 x (L - 1), AC 15 + L // 5,
attack +5 + (L - 1) // 2, damage a round 7 + 2.6 x (L - 1) (spread over her attacks; one target), and the party can
bring one member back up once a fight from level 1, twice from level 5 (a healer's word).
Fight: initiative by side at random; each side focuses the weakest standing foe; 12 rounds at most.
WORDS: EASY = won 99 %+, under 0.15 down. FAIR = won 97 %+, 0.15 to 0.7 down. HARD = won 85 %+, or 0.7 to 1.6 down.
DEADLY = won under 85 % or more than 1.6 down. python3 sim_ssgms_encounters.py"""
import random, statistics
def mon(rank):
    return {'Hp': 5 if rank == 0 else 6 + 11 * rank, 'Ac': 12 + rank // 3, 'Atk': 3 + rank // 2 + (rank >= 4), 'Dmg': 3 if rank == 0 else 3 + 2.5 * rank, 'N': 1 + (rank >= 5) + (rank >= 10)}
def pc(L): return {'Hp': 8 + 6.5 * (L - 1), 'Ac': 15 + L // 5, 'Atk': 5 + (L - 1) // 2, 'Dmg': 7 + 2.6 * (L - 1)}
def hit(r, atk, ac):
    d = r.randint(1, 20); return 2 if d == 20 else (1 if d != 1 and d + atk >= ac else 0)
def fight(r, L, size, rank, count):
    P = [dict(pc(L)) for _ in range(size)]; M = [dict(mon(rank)) for _ in range(count)]; heals = 1 + (L >= 5); downs = 0
    order = r.random() < 0.5
    for _ in range(12):
        for side in ((0, 1) if order else (1, 0)):
            if side == 0:
                for p in P:
                    if p['Hp'] <= 0 or not M: continue
                    t = min(M, key=lambda m: m['Hp']); h = hit(r, p['Atk'], t['Ac'])
                    if h: t['Hp'] -= p['Dmg'] * r.uniform(0.6, 1.4) * h
                    if t['Hp'] <= 0: M.remove(t)
            else:
                for m in M:
                    for _a in range(m['N']):
                        up = [p for p in P if p['Hp'] > 0]
                        if not up: break
                        t = r.choice(up); h = hit(r, m['Atk'], t['Ac'])
                        if h:
                            t['Hp'] -= m['Dmg'] * r.uniform(0.6, 1.4) * h
                            if t['Hp'] <= 0:
                                downs += 1
                                if heals: heals -= 1; t['Hp'] = pc(L)['Hp'] * 0.3
        if not M: return True, downs
        if not any(p['Hp'] > 0 for p in P): return False, downs
    return False, downs
def word(win, down):
    if win < 0.85 or down > 1.6: return 'DEADLY'
    if win < 0.97 or down > 0.7: return 'HARD'
    if down >= 0.15: return 'FAIR'
    return 'EASY'
def rate(L, size, rank, count, n=400, seed=1):
    r = random.Random(seed * 1000 + L * 97 + rank * 13 + count); res = [fight(r, L, size, rank, count) for _ in range(n)]
    return statistics.mean(x[0] for x in res), statistics.mean(x[1] for x in res)
if __name__ == '__main__':
    print('PARTY OF 4. For each party level: the most monsters of each rank that is still FAIR / still HARD (0 = even one is past it).')
    print('level | ' + ' | '.join('rank %2d' % k for k in range(0, 11)))
    budget = {}
    for L in range(1, 11):
        cells = []
        for rank in range(0, 11):
            fair = hard = 0
            for c in range(1, 13):
                w = word(*rate(L, 4, rank, c))
                if w in ('EASY', 'FAIR'): fair = c
                if w in ('EASY', 'FAIR', 'HARD'): hard = c
                else: break
            cells.append('%2d /%2d' % (fair, hard)); budget[(L, rank)] = (fair, hard)
        print('%5d | ' % L + ' | '.join(cells))
    # a points rule: cost of a rank-r monster = 2 ** (r / 2) rounded; budget a member by level
    print('\nPOINTS RULE check. Cost of one monster: rank 0 = 1, then 2, 3, 4, 6, 8, 11, 16, 23, 32, 45 for ranks 1 to 10 (x1.41 a rank).')
    cost = [1, 2, 3, 4, 6, 8, 11, 16, 23, 32, 45]
    for L in range(1, 11):
        fb = [budget[(L, k)][0] * cost[k] for k in range(11) if budget[(L, k)][0] and budget[(L, k)][0] < 12]
        hb = [budget[(L, k)][1] * cost[k] for k in range(11) if budget[(L, k)][1] and budget[(L, k)][1] < 12]
        if fb and hb: print('level %2d: FAIR up to about %3.0f points a party of four (%4.1f a head); HARD up to about %3.0f (%4.1f a head)' % (L, statistics.median(fb), statistics.median(fb) / 4, statistics.median(hb), statistics.median(hb) / 4))
    print('\nPARTY SIZE. Level 3, rank 2: still FAIR / still HARD for 3, 4, 5, 6 members:', [budget_ for budget_ in [tuple(max([c for c in range(1, 13) if word(*rate(3, s, 2, c)) in ok] or [0]) for ok in (('EASY', 'FAIR'), ('EASY', 'FAIR', 'HARD'))) for s in (3, 4, 5, 6)]])
