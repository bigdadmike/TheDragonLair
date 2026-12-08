"""journal.py - the party's journal: memories you can pay, threads you keep, and the gaps (Doc, frame 0.0.1).

The one idea (bible 1): in the light you pay, by your own choice, a memory at a time. In the dark you are robbed.
  - A memory paid by choice is shown before it is paid (bible 4.3), then it is gone.
  - What the dark takes is never chosen and never shown first (4.4). It is noticed afterwards, at camp.
  - A burned memory is gone from the journal and from the recap. The game never prints it again, not even to say what
    it was. It prints the gap (4.5).
  - Each hero has three threads: a person, a place and a promise. Threads are NEVER spent in a fight; they are the price
    of relics and great lamps only (K5 ruling 3).
"""
from . import rng

GAP = '. . .'


class Journal(object):
    def __init__(self):
        self.lines = []            # [{'Id', 'Who', 'Kind': 'memory'|'thread', 'Text', 'Gone': False, 'NoticedYet'}]
        self.unnoticed = []        # ids the dark took, waiting to be noticed at camp
        self._next = 1

    def add(self, who, text, kind='memory'):
        line = {'Id': self._next, 'Who': who, 'Kind': kind, 'Text': text, 'Gone': False}
        self._next += 1
        self.lines.append(line)
        return line['Id']

    def thread(self, who, part, text):
        assert part in ('person', 'place', 'promise')
        return self.add(who, '%s: %s' % (part, text), kind='thread')

    def payable(self, who=None, in_fight=False):
        """What can be paid by choice: memories, and threads too unless we are in a fight."""
        return [l for l in self.lines if not l['Gone'] and (who is None or l['Who'] == who)
                and (l['Kind'] == 'memory' or (l['Kind'] == 'thread' and not in_fight))]

    def offer(self, line_id):
        """The price shown before it is paid (4.3): the line's own words, this once."""
        line = self._get(line_id)
        return None if line['Gone'] else line['Text']

    def pay(self, line_id, in_fight=False):
        """Pay a memory by choice. Returns True if paid."""
        line = self._get(line_id)
        if line['Gone'] or (in_fight and line['Kind'] == 'thread'):
            return False
        line['Gone'] = True
        line['Text'] = None        # gone from the game, not hidden: nothing can print it again
        return True

    def strike(self, who):
        """K9 4: a lost fight strikes ONE of this hero's memories (never a thread). Shown as a gap. Returns True if one went."""
        pool = [l for l in self.lines if not l['Gone'] and l['Kind'] == 'memory' and l['Who'] == who]
        if not pool:
            return False
        l = pool[-1]
        l['Gone'] = True
        l['Text'] = None
        return True

    def memories(self, who):
        return sum(1 for l in self.lines if not l['Gone'] and l['Kind'] == 'memory' and l['Who'] == who)

    def dark_takes(self, n):
        """The dark takes n memory lines, unchosen and unshown (4.4). Threads are taken only by a relic's price, never
        by the dark. Returns how many were taken."""
        pool = [l for l in self.lines if not l['Gone'] and l['Kind'] == 'memory']
        taken = 0
        for _ in range(min(n, len(pool))):
            l = rng.choice(pool)
            pool.remove(l)
            l['Gone'] = True
            l['Text'] = None
            self.unnoticed.append(l['Id'])
            taken += 1
        return taken

    def notice_at_camp(self):
        """At camp somebody notices what is missing; the game says only that something is (4.4, 4.5)."""
        n, self.unnoticed = len(self.unnoticed), []
        if not n:
            return []
        return ['Somebody stops in the middle of a story. There was something here, and it is gone.'] if n == 1 else \
               ['Over the fire you try to remember together, and there are %d places where nobody can.' % n]

    def recap(self, who=None):
        return [(GAP if l['Gone'] else l['Text']) for l in self.lines if who is None or l['Who'] == who]

    def _get(self, line_id):
        return next(l for l in self.lines if l['Id'] == line_id)
