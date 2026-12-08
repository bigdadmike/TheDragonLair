"""sim_ssgms_world.py (Gandor, 2026-12-07): SSGMS Campaign Tracker, the World table: how four powers move over 14 towns.
Doc measured the rule as first written (every power acts every week; an unheld town defends at 10; +1 power on any win):
5.8 lines a week and powers at 9, 9, 5, 1 by day 119. Variants below. 2,000 lands each; powers start 2..5 at random,
each holding its seat. python3 sim_ssgms_world.py"""
import random, statistics
def run(r, weeks, all_act, unheld, plus_only_from_power, brake, loser_drops, fair=False, rout=True):
    P = [r.randint(2, 5) for _ in range(4)]; hold = [None] * 14
    for i in range(4): hold[i] = i                       # towns 0..3 are the seats
    lines = 0
    for w in range(weeks):
        actors = range(4) if all_act else [w % 4]
        for a in actors:
            cands = [t for t in range(4, 14) if hold[t] != a]
            if not cands: continue
            t = r.choice(cands); h = hold[t]; mine = sum(1 for x in hold if x == a)
            atk = r.randint(1, 20) + P[a] - (2 * max(0, mine - 4) if brake else 0)
            dc = (unheld if h is None else 10 + P[h])
            lines += 1
            if atk >= dc:
                hold[t] = a
                if fair:
                    if h is not None and P[h] >= P[a]: P[a] = min(10, P[a] + 1); P[h] = max(1, P[h] - 1)   # only a win over an equal or a greater changes the scale
                    elif P[a] <= 2: P[a] += 1                                                           # the small recover on any win
                else:
                    if h is not None or not plus_only_from_power: P[a] = min(10, P[a] + 1)
                    if h is not None and loser_drops: P[h] = max(1, P[h] - 1)
            elif atk <= dc - 5 and (rout or (h is not None and P[a] > 2)): P[a] = max(1, P[a] - 1)
    towns = [sum(1 for x in hold if x == a) for a in range(4)]
    return max(P), min(P), max(towns), lines / weeks, sum(1 for x in hold if x is None)
def row(label, **kw):
    r = random.Random(3); out = {}
    for weeks in (17, 52):
        rs = [run(r, weeks, **kw) for _ in range(2000)]
        out[weeks] = (statistics.mean(x[0] for x in rs), sum(x[0] >= 8 for x in rs) / 20.0, statistics.mean(x[2] for x in rs), statistics.mean(x[3] for x in rs), statistics.mean(x[4] for x in rs), statistics.mean(x[1] for x in rs))
    a, b = out[17], out[52]
    print('%-58s day 119: top power %.1f (8+ in %2.0f%%), most towns %.1f | a year: top %.1f (8+ in %2.0f%%), most towns %.1f, weakest %.1f, free towns %.1f | power lines a week %.1f' % (label, a[0], a[1], a[2], b[0], b[1], b[2], b[5], b[4], a[3]))
if __name__ == '__main__':
    row('as first written (all act, unheld 10, +1 on any win)', all_act=True, unheld=10, plus_only_from_power=False, brake=False, loser_drops=False)
    row('one power a week in turn', all_act=False, unheld=10, plus_only_from_power=False, brake=False, loser_drops=False)
    row('one a week, unheld town defends at 13', all_act=False, unheld=13, plus_only_from_power=False, brake=False, loser_drops=False)
    row('one a week, unheld 13, +1 only from another power', all_act=False, unheld=13, plus_only_from_power=True, brake=False, loser_drops=False)
    row('one a week, unheld 13, +1 only from a power, loser -1', all_act=False, unheld=13, plus_only_from_power=True, brake=False, loser_drops=True)
    row('the same, and -2 a town past four (overreach)', all_act=False, unheld=13, plus_only_from_power=True, brake=True, loser_drops=True)
    row('RULED: one a week, unheld 13, overreach, power moves only on a win over an equal or greater; the small recover', all_act=False, unheld=13, plus_only_from_power=True, brake=True, loser_drops=True, fair=True)
    row('RULED v2: the same, but a bad loss costs power only against a held town, and never below 2', all_act=False, unheld=13, plus_only_from_power=True, brake=True, loser_drops=True, fair=True, rout=False)
