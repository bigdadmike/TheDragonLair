"""botjournal.py - each bot keeps a runner's journal of its game (Doc, SH2-21; owner 2026-12-02 00:51: "your bots need
their journals also"). The test bots (tests/bot.py: the story campaign; tests/lifebot.py: a runner with a life) play
and write down, day by day, what they typed and what mattered in what came back: jobs taken and how they ended, every
roll, money in and out, levels, achievements, the scenes' choices. Plain text, one file a game.

    python tools/botjournal.py OUT_DIR [days]          (from the game folder; defaults: journals, 60 days)
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'tests')]

from bot import Bot                      # noqa: E402
from lifebot import LifeBot              # noqa: E402
from splithorizon import console         # noqa: E402

KEEP = re.compile(r'^(\[ROLL\]|JOB DONE|DONE: |TRACED|FLATLINED|LEVEL \d|ACHIEVEMENT|Paid|You pay|You buy|Bought|Sold|You sell|Fenced|Hired|You hire|'
                  r'---- |\*\* |Billing|Rent|.*cr\b.*(?:paid|owed|earned)|You (?:take|took|jack|are)|Jacked|The run|Alarm|ICE |.*breaks|.*broken)', re.I)


def journal_bot(base):
    class Journal(base):
        def __init__(self, game, choose=None):
            base.__init__(self, game, choose)
            self.page, self.day, self.seen = [], None, set()

        def say(self, line):
            state = self.game['State']
            if state['Day'] != self.day:
                self.day, self.seen = state['Day'], set()
                self.page += ['', 'Day %d.  %s cr, heat %s, humanity %s, level %s.' % (state['Day'], format(int(state['Credits']), ','), state.get('Heat', 0),
                                                                                 state.get('Humanity', 100), state.get('Level', 1))]
            out = base.say(self, line)
            if line not in ('wait',) and not re.match(r'^\d+$', line) or len(self.page) < 4:
                self.page.append('  > ' + line)
            for l in out:
                s = str(l).strip()
                if s and s not in self.seen and (KEEP.match(s) or re.match(r'^[A-Z][A-Za-z0-9 .\'-]{1,24}> ', s)):
                    self.seen.add(s)
                    self.page.append('    ' + s[:300])
            return out
    return Journal


def play(kind, seed, days):
    from splithorizon import life
    game, _ = console.start('%s%d' % (kind, seed), seed)
    bot = journal_bot(LifeBot if kind == 'life' else Bot)(game, choose=lambda scene_id, count: 1 + (seed % max(1, count)))
    each = None
    if kind == 'life':
        def each(b):
            b.answer_pending()
            b.live()
    try:
        bot.campaign(days=days, each_day=each)
    except Exception as err:                                  # a journal says how it stopped, even badly
        bot.page.append('  (the bot stopped: %s)' % err)
    s = game['State']
    head = ['SPLIT HORIZON 2 - the %s bot\'s journal, game %d (seed %d)' % (kind, seed, seed),
            {'story': 'How the bot plays: the story first, the first job it may take each day, pays its debt, rests when there is nothing.',
             'life': 'How the bot plays: the story bot, plus a life: it banks, buys for its place, moves up, hires crew, has a small flutter.'}[kind],
            'Runner %s, %s.' % (s.get('Handle', ''), s.get('Background', '') or 'no background')]
    end = ['', 'At the end: day %d, level %d, %s cr, debt %s, %s.' % (s['Day'], s['Level'], format(int(s['Credits']), ','), s['Debt'],
                                                                     'the story ended' if 'ending' in s['Flags'] else 'the story still going')]
    return head + bot.page + end


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'journals'
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    os.makedirs(out, exist_ok=True)
    for kind in ('story', 'life'):
        for seed in (1, 2):
            page = play(kind, seed, days)
            path = os.path.join(out, '%s-game%d.txt' % (kind, seed))
            with open(path, 'w', encoding='utf-8') as h:
                h.write('\n'.join(page) + '\n')
            print(path, len(page), 'lines')


if __name__ == '__main__':
    main()
