"""repeat_rewards.py - does any story reward pay twice? (Duet, GEM-508, 1.9.66)   python -m tools.repeat_rewards [--list]

Every reply in data/modules that gives XP, goods, a device or standing is taken in the real engine, passed and failed, fought and
won; then taken again the same day, and again the next day. It prints how many pay again, and with --list, each one that does and why
it is allowed. The story writers can run it after adding scenes. tests/test_1966.py runs it too."""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, fight, game, rng, rules  # noqa: E402

WHY = {'ruins': 'a building searched: drawn at random, and it costs a day and a water', 'life': 'a day around the Hollow: drawn at random, and it costs a day and a water',
       'road': 'met on the road: drawn at random, a day of travel each', 'season': 'comes with the season, on its own days', 'bounty': 'a bounty hunt: a new one is drawn each time',
       '-ev-': 'a day about town: drawn at random, and it costs a day and a water'}
TOWN_TRADES = ['gm, a road settlement: 2 Scrap for Water, 4 Scrap for a charged Power cell. A standing trade at a fixed price, not a reward.']


def replies():
    """[(module, scene, index, part)] for every reply that gives something."""
    out = []
    for mid, m in game.modules().items():
        for sid, s in m['Scenes'].items():
            for i, c in enumerate(s.get('Choices', [])):
                ck, fg = c.get('Check') or {}, c.get('Fight') or {}
                for part, do in (('Do', c.get('Do')), ('PassDo', ck.get('PassDo')), ('FailDo', ck.get('FailDo')), ('WinDo', fg.get('WinDo'))):
                    if game.pays(do):
                        out.append((mid, sid, i, part))
    return out


def held(st):
    """What the party could come back for: XP, goods and standing."""
    c = collections.Counter()
    for m in st['Party']:
        c.update(m['Inventory'])
    return st['Party'][0].get('Xp', 0), c, dict(st.get('Rep', {}))


def gained(st, mid, sid, i, part):
    """Take the reply once. True if the party has more of anything than before."""
    st.update(Module=mid, Scene=sid, Fight=None, Pending=[], Puzzle=None, Shop=None, Scrap=None)
    xp, goods, rep = held(st)
    game._choose(st, i)
    if part == 'WinDo':
        for x in st['Fight']['Foes']:
            x['Hp'], x['Xp'] = 0, 0                             # the prize only: a fight's own XP is for the fighting
        game._fight_end(st)
    st['Party'], st['Pending'] = st['Party'][:1], []
    st['Party'][0]['Hp']['cur'] = st['Party'][0]['Hp']['max']
    xp2, goods2, rep2 = held(st)
    return xp2 > xp or bool(goods2 - goods) or any(n > rep.get(f, 0) for f, n in rep2.items())


def run():
    """(how many replies pay, [those that pay twice in a day], [those that pay again the next day], [those that never paid])"""
    real = game.shows, game.goto, rules.check, fight.start_turns
    same, later, never = [], [], []
    todo = replies()
    try:
        game.shows = lambda state, choice: True                 # the conditions are not what is asked here
        game.goto = lambda state, target: []
        fight.start_turns = lambda state: []
        for n, (mid, sid, i, part) in enumerate(todo):
            if n % 50 == 0:                                     # a fresh wanderer now and then keeps this quick
                rng.init(5)
                st, _ = game.new_game(chargen.quick('pure', 'warden', 'vault', 'Tess', 'p1'), seed=5, tutor=False)
                chargen.add_item(st['Party'][0], 'Water', 500)
            rules.check = lambda state, who, *a, _ok=part != 'FailDo', **k: (_ok, [])
            for item, q in ((game.modules()[mid]['Scenes'][sid]['Choices'][i].get('Do') or {}).get('take') or {}).items():
                chargen.add_item(st['Party'][0], item, 3 * q)
            where = (mid, sid, i, part)
            st.pop('Had', None)                                 # another reply of this scene may hold the same prize
            if not gained(st, *where):
                never.append(where)
            if gained(st, *where):
                same.append(where)
            st['Day'] += 1
            if gained(st, *where):
                later.append(where)
    finally:
        game.shows, game.goto, rules.check, fight.start_turns = real
    return len(todo), same, later, never


def why(where):
    mid, sid = where[:2]
    return WHY.get(mid) or (WHY['-ev-'] if game.by_chance(mid, sid) else '')


def main():
    n, same, later, never = run()
    print('Replies that pay: %d. Pay twice the same day: %d. Pay again on another day: %d, all of them scenes that come by chance: %s.' % (
        n, len(same), len(later), all(why(w) for w in later)))
    for reason, k in collections.Counter(why(w) for w in later).most_common():
        print('%5d  %s' % (k, reason or 'NO REASON'))
    print('Not counted, and left as they are: ' + ' '.join(TOWN_TRADES))
    for w in same:
        print('PAYS TWICE  %s:%s reply %d (%s)' % w)
    for w in never:
        print('NEVER PAID HERE  %s:%s reply %d (%s)' % w)
    if '--list' in sys.argv:
        for w in later:
            print('%s:%s reply %d (%s): %s' % (w + (why(w),)))
    return 1 if same or not all(why(w) for w in later) else 0


if __name__ == '__main__':
    sys.exit(main())
