"""bot.py - a careful player for Altered Horizon (H1's "careful": best odds each beat, LOUD while cold, HURT while hot,
the clinic when hurt, lie low when WATCHED, work at home). Journals in shorthand. Run: python tools/bot.py [seeds] [nights]"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import career, game  # noqa: E402


def person(seed, style='thick', edge='runner', root='street'):
    c = career.new(seed)
    for v in ['go', style, 'game', 'Bot', root, 'keep', edge]:
        assert career.answer(c, v), v
    return c


def room_options(st):
    """What the room would offer here, without going in (AH-05)."""
    was = st['Screen']
    st['Screen'] = 'room'
    try:
        return game.options(st)
    finally:
        st['Screen'] = was


def pick(st):
    o = game.options(st)
    cmds = [c for _, c in o]
    scr = st['Screen']
    if st.get('Fight'):                                   # H3 3 (NetRunner): the careful fighter takes the best odds dealt
        ways = [tc for tc in o if not tc[1].startswith('fight:off')]
        return max(ways, key=lambda tc: int(re.search(r'(\d+)%', tc[0]).group(1)))[1]
    if scr == 'job':
        best = max([tc for tc in o if re.search(r'(\d+)%', tc[0])], key=lambda tc: int(re.search(r'(\d+)%', tc[0]).group(1)))   # AH-07: a lever (no roll) is not a way
        way = best[1].split(':')[1]
        j = st['Job']
        price = 'short' if j['Beat'] == 1 and st['Creds'] > 400 else ('loud' if st['Heat'].get(j['Power'], 0) < 3 else 'hurt')
        if price == 'hurt' and st['Hurt'] >= 2:
            price = 'loud'
        return 'beat:%s:%s' % (way, price)
    if scr == 'board':
        take = [c for c in cmds if c.startswith('take:') and not c.startswith('take:run:')]      # the careful bot leaves the fixer's run (NetRunner)
        return take[0] if take else 'back'
    if scr == 'room':
        if st['Hurt'] and 'mend' in cmds:
            return 'mend'
        if game.heat(st) >= 5 and 'low' in cmds:
            return 'low'
        if game.left(st) >= 2:                                 # Gandor H1 16 2a: mended with the night still young: back to work, not to bed
            return 'back'
        return 'sleep' if 'sleep' in cmds else 'back'
    if scr == 'move':
        return 'go:%d' % st['Home'] if 'go:%d' % st['Home'] in cmds else 'back'
    if (st['Hurt'] and st['Creds'] >= game.CLINIC) or game.heat(st) >= 5 or game.left(st) < 2:
        if not any(c in ('sleep', 'low', 'mend') for _, c in room_options(st)) and 'street' in cmds:
            return 'street'                                   # AH-05: nothing in the room it can pay for: spend a watch, the night turns
        return 'room'
    return 'board'


def play(seed, nights=28, style='thick'):
    st = game.new(person(seed, style))
    n = 0
    while not st['Over'] and st['Night'] <= nights + 1 and n < 4000:        # to the dusk after the last billing night
        game.command(st, pick(st))
        n += 1
    return st


if __name__ == '__main__':
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    nights = int(sys.argv[2]) if len(sys.argv) > 2 else 28
    for style in ('story', 'thick', 'master'):
        rs = [play(s, nights, style) for s in range(seeds)]
        print('%-6s %d people x %d nights: avg creds %d; bills met %.1f of %d; blown %.1f; all bills met %d%%; journal %d lines' % (
            style, seeds, nights, sum(r['Creds'] for r in rs) / seeds, sum(r['Paid'] for r in rs) / seeds, nights // 7,
            sum(r['Blown'] for r in rs) / seeds, 100 * sum(1 for r in rs if r['Over'] or r['Paid'] >= nights // 7) // seeds, sum(len(r['Journal']) for r in rs) // seeds))
