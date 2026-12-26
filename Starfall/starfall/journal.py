"""journal.py - GB1, THE ADVENTURE JOURNAL (owner 17:10-17:12 "what made the SSI games great ... we felt at the table";
Gandor GM-GOLDBOX GB1, 17:13: "numbered entries, read aloud and printed: the game and the book as one thing"; Shakespeare's
journal-entries-place-scenes.md; NetRunner 2026-12-02). GB1 STARTED, as Gandor's pick for this push.

The first time she comes down at one of the ten places, the journal gets its numbered entry in the captain's hand, and
the screen says so: "JOURNAL 4 is in your log." She can read any entry she has again: in port, "Read the journal"; from
anywhere, CAPTAIN > Journal. The entries are numbered as in the book, so the game and the book can say "read JOURNAL 4".
NOT YET: the place scenes themselves (story-places-and-true-histories.md) are not in the game; when they are, the entry
is written as the scene fires instead of on landing."""
from . import core, sector


def data():
    try:
        return core.by_file('journal.json').get('Entries', [])
    except (OSError, ValueError):
        return []


def _key(name):
    n = str(name).strip().lower()
    return n[4:] if n.startswith('the ') else n


def entry_for(system):
    k = _key(system.get('Name', ''))
    return next((e for e in data() if _key(e['Place']) == k), None)


def written(state):
    return state.setdefault('JournalN', [])      # the numbers written (state['Journal'] is the captain's dated log)


def on_land(state, system):
    """Down at a place: its entry, once. Returns the line for the screen, or ''."""
    e = entry_for(system)
    if not e or e['N'] in written(state):
        return ''
    written(state).append(e['N'])
    written(state).sort()
    from . import captlog
    captlog.note(state, 'JOURNAL %d written: %s.' % (e['N'], e['Place']))
    return 'JOURNAL %d is in your log, in your own hand. (CAPTAIN > Journal, or "Read the journal" in port)' % e['N']


def lines(state):
    """Every entry she has, in order, and how many are still to find."""
    have = set(written(state))
    out = ['THE ADVENTURE JOURNAL. %d of %d written.' % (len(have), len(data())), '']
    for e in data():
        if e['N'] in have:
            out += ['JOURNAL %d, %s.' % (e['N'], e['Place'].upper()), '  ' + e['Text'], '']
    if len(have) < len(data()):
        out.append('The rest are still out there, at places you have not been.')
    return out
