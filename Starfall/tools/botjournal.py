"""botjournal.py - each bot keeps a captain's log of its game (Doc SF-5; owner 2026-12-02 00:51: "your bots need their
journals also"). The same bots as tools/soak.py play whole games and write down, day by day, what a captain would:
where they put in, what they bought and sold, every fight round by round with the dice, commissions, the paper, levels,
and how it ended. Plain text, one file a game.

    python -m tools.botjournal OUT_DIR [games] [turns]      (defaults: 2 games a bot, 600 turns)
"""
import os
import re
import sys

from starfall import game
from tools.soak import pick

import random

KEEP = re.compile(r'^(\[ROLL\]|Long Shot lifts|Hired|You hire|.*(?:commission|COMMISSION)|\*\*\*|Sold|Bought|You buy|You sell|COMMISSION|Salvage|You take|.* goes dark|.* go dark|.* strikes her colours|ROUND \d|'
                  r'The paper|PAID|Paid|.*payment|Bay doors|.*boards|You are towed|Towed|LEVEL|.* lifts from|Drive is hot|THE END|.* takes the ship)', re.I)


def headline(line):
    s = line.strip()
    return s.isupper() is False and bool(re.match(r'^[A-Z][A-Z\' -]{2,}\. ', s))


def play(seed, turns, bot):
    R = random.Random(seed)
    state = game.new_game(seed)
    log, day, seen = [], None, set()
    for _ in range(turns):
        view = game.view(state)
        cmd = pick(state, view, bot, R)
        if cmd is None:
            break
        out = game.command(state, cmd)['Text']
        if state['Screen'] == 'create':
            continue
        if state['Day'] != day:
            day, seen = state['Day'], set()
            log.append('')
            log.append('Day %d - %s.  %s mk, hull %d/%d, fuel %d.' % (day, state.get('At') and game.sector.here(state)['Name'] or 'in the dark', '{:,}'.format(state['Marks']),
                                                                    state['Ship']['Hp'], state['Ship']['MaxHp'], state['Ship']['Fuel']) if state.get('Ship') else 'Day %d.' % day)
        for line in out:
            s = line.strip()
            if not s or s in seen or s.startswith(('The paper', 'The Service Dock', 'The Chart')) or headline(line):
                continue
            if KEEP.match(s) or s.startswith(state['Ship']['Name'] + '>') if state.get('Ship') else KEEP.match(s):
                seen.add(s)
                log.append('  ' + s)
        if state['Screen'] == 'over':
            log.append('')
            log.append('THE END. ' + ' '.join(l for l in out if l.strip())[:400])
            break
    return state, log


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else 'journals'
    games = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    turns = int(sys.argv[3]) if len(sys.argv) > 3 else 600
    os.makedirs(out_dir, exist_ok=True)
    for bot in ('trader', 'merc', 'random'):
        for seed in range(1, games + 1):
            state, log = play(seed, turns, bot)
            pc = state['Pc']
            head = ['THE MARIGOLD COMPACT - the %s bot\'s log, game %d (seed %d)' % (bot, seed, seed),
                    'Captain %s, %s, %d terms; the %s.' % (pc['Name'], pc.get('Career', ''), len(pc.get('Terms', [])), state['Ship']['Name'] if state.get('Ship') else '?'),
                    'How the bot plays: %s' % {'trader': 'buys cheap, flies to where it sells, pays the bank, runs from fights.',
                                               'merc': 'takes commissions and fights them; closes to short range and fires.',
                                               'random': 'any legal choice at random (it is here to find what breaks).'}[bot]]
            end = ['', 'At the end: day %d, %s mk, %s owing on the paper, level %d, %d fights won.' % (
                state['Day'], '{:,}'.format(state['Marks']), '{:,}'.format(state['Ship']['Balance']) if state.get('Ship') else '?', pc.get('Level', 1),
                state['Stats'].get('Wins', 0))]
            path = os.path.join(out_dir, '%s-game%d.txt' % (bot, seed))
            with open(path, 'w', encoding='utf-8') as h:
                h.write('\n'.join(head + log + end) + '\n')
            print(path, len(log), 'lines')


if __name__ == '__main__':
    main()
