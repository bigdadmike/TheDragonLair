"""Find trap loops: groups of scenes you can enter but never leave (no reply leads outside the group, and none of them
travels, opens a shop, rests or ends). A real soft-lock for a player. Run: python -m tools.traps"""
import glob, json, os, sys
sys.setrecursionlimit(100000)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def targets(mid, c):
    t = [c.get('Goto')]
    if c.get('Check'):
        t += [c['Check'].get('Pass'), c['Check'].get('Fail')]
    if c.get('Fight'):
        t += [c['Fight'].get(k) for k in ('Win', 'Lose', 'Flee')]
    out = []
    for x in t:
        if not x:
            continue
        out.append(x if ':' in x else '%s:%s' % (mid, x))
    return out


def traps(mods):
    graph, escape = {}, set()
    for mid, m in mods.items():
        for sid, s in m['Scenes'].items():
            k = '%s:%s' % (mid, sid)
            graph[k] = set()
            for c in s.get('Choices', []):
                if c.get('Travel') or c.get('Bounty') or c.get('Random') or c.get('Cmd') or c.get('Job'):
                    escape.add(k)
                for t in targets(mid, c):
                    if t.split(':')[1] in ('road', 'back') or t.startswith(('road:', 'gm:')):
                        escape.add(k)
                    graph[k].add(t)
    # Tarjan's strongly connected components
    index, low, onstack, stack, comps, n = {}, {}, set(), [], [], [0]

    def strong(v):
        index[v] = low[v] = n[0]; n[0] += 1
        stack.append(v); onstack.add(v)
        for w in graph.get(v, ()):
            if w not in graph:
                continue
            if w not in index:
                strong(w); low[v] = min(low[v], low[w])
            elif w in onstack:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop(); onstack.discard(w); comp.append(w)
                if w == v:
                    break
            comps.append(comp)
    for v in graph:
        if v not in index:
            strong(v)
    bad = []
    for comp in comps:
        cs = set(comp)
        if len(cs) == 1 and next(iter(cs)) not in graph.get(next(iter(cs)), ()):
            continue
        leaves = any(t not in cs for v in cs for t in graph[v])
        if not leaves and not (cs & escape):
            bad.append(sorted(cs))
    return bad


if __name__ == '__main__':
    mods = {}
    for p in glob.glob(os.path.join(ROOT, 'data', 'modules', '*.json')):
        m = json.load(open(p, encoding='utf-8'))
        mods[m.get('Id') or os.path.basename(p)[:-5]] = m
    found = traps(mods)
    for t in found:
        print('TRAP', len(t), t[:6])
    print('trap loops: %d' % len(found))
