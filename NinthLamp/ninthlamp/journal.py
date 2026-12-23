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
        line['Kept'] = line['Text']   # NL-114 (K22 s2): a line CHOSEN and paid goes to the king's shelf; UNBURN-CHOSEN can buy it back.
        line['Gone'] = True           # Nothing else may read 'Kept': the line is gone from the game until then.
        line['Text'] = None        # gone from the game, not hidden: nothing can print it again
        return True

    def shelf(self, who):
        """NL-116 (K22 addendum 1): the lines this hero CHOSE to burn, as they stand on the king's shelf (oldest first)."""
        return [l for l in self.lines if l['Gone'] and l.get('Kept') and l['Who'] == who]

    def unburn(self, who, line_id=None):
        """NL-114 (K22 s2): give back the line this hero most lately CHOSE to burn (never one the dark took or a fight struck).
        Returns its words, or None if the shelf holds nothing of theirs."""
        mine = self.shelf(who)
        if not mine:
            return None
        l = next((x for x in mine if x['Id'] == line_id), mine[-1])
        l['Text'], l['Gone'] = l.pop('Kept'), False
        l['Bought'] = True            # NL-115 (K23): a broken promise takes it back as it was
        return l['Text']

    def reshelve(self):
        """NL-115 (K22 s2.1, K23): the bought lines go back to the king's shelf. Returns how many."""
        n = 0
        for l in self.lines:
            if l.get('Bought') and not l['Gone']:
                l['Kept'], l['Text'], l['Gone'] = l['Text'], None, True
                l.pop('Bought')
                n += 1
        return n

    def strike(self, who):
        """K9 4: a lost fight strikes ONE of this hero's memories (never a thread). Shown as a gap. Returns True if one went."""
        pool = [l for l in self.lines if not l['Gone'] and l['Kind'] == 'memory' and l['Who'] == who]
        if not pool:
            return False
        l = pool[-1]
        l['Lost'] = l['Text']         # 0.15.5: for home(), and for nothing else
        l['Gone'] = True
        l['Text'] = None
        return True

    def home(self):
        """0.15.5: the ending where the king is named. Every line goes back to whoever held it, chosen, struck or taken. Returns how many.
        A line an older save lost has no words left to give back, and stays a gap."""
        n = 0
        for l in self.lines:
            words = l.get('Kept') or l.get('Lost')
            if l['Gone'] and words:
                l['Text'], l['Gone'] = words, False
                n += 1
            for k in ('Kept', 'Lost', 'Bought'):
                l.pop(k, None)
        return n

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
            l['Lost'] = l['Text']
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
        lost = sum(1 for l in self.lines if l.get('Lost'))         # 0.18.2: the same sentence came at every camp
        return [self.ONE_GONE[max(0, lost - 1) % len(self.ONE_GONE)]] if n == 1 else [self.MORE_GONE[lost % len(self.MORE_GONE)] % n]

    ONE_GONE = ('Somebody stops in the middle of a story. There was something here, and it is gone.',
                'Somebody hums the first half of a tune, and looks round for the rest of it, and nobody has it.',      # these and the next: Duet's stand-ins, Shakespeare's to change
                'Somebody laughs at one of your own old jokes, and asks who made it.',
                'Two of you tell the same evening two ways, and then one goes quiet, and lets the other have it.',
                'In the night somebody says, "What was I going to tell you?" and nobody can help.')
    MORE_GONE = ('Over the fire you try to remember together, and there are %d places where nobody can.',
                 'Somebody goes through all of it from the beginning, aloud, the way you count sheep. %d of them are not there.',
                 'You read the journal to each other by the fire, and %d times the reader turns the page and has nothing to say.')

    def recap(self, who=None):
        return [(GAP if l['Gone'] else l['Text']) for l in self.lines if who is None or l['Who'] == who]

    def _get(self, line_id):
        return next(l for l in self.lines if l['Id'] == line_id)
