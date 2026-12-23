"""party.py - four heroes the player builds, each with a person, a place and a promise (Doc, frame 0.0.1).

Owner decisions (11-30): four heroes built by the player; a ready party offered; written companions for extra seats.
The READY party's names are SAMPLES for the mockup and the tests only (Galen, Elspet, Celyn, Idwal; Brannoc renamed Idwal by Shakespeare 12-02, names pass by Gandor 09:54). They passed
Gandor's names check on 12-02 09:54 (K9 9).
"""
from . import growth, rules

READY = [
    {'Name': 'Galen', 'Species': 'Human', 'Class': 'Fighter', 'Order': ('STR', 'CON', 'DEX', 'WIS', 'CHA', 'INT'),
     'Skills': ('Athletics', 'Perception'), 'Stance': 'hold the line',
     'Threads': {'person': 'Morwen, his sister, who keeps the ferry at home and has never once let him pay the fare.', 'place': 'the mill pond at home, where he learned to swim, and later taught Morwen.', 'promise': 'to bring the ferry rope back. He took it when he left, to tie his pack, and she has been using a worse one since.'},
     'First': 'I am not clever. I am in the way. That is usually enough.',
     'Memory': 'Breakfast at the ferry house: porridge, and Morwen stealing the honey.'},
    {'Name': 'Elspet', 'Species': 'Dwarf', 'Class': 'Cleric', 'Order': ('WIS', 'CON', 'STR', 'CHA', 'INT', 'DEX'),
     'Skills': ('Medicine', 'Religion'), 'Stance': 'mend',
     'Threads': {'person': 'Father Hywel, the old priest who taught her letters and prayers, both badly, and both with great patience.', 'place': 'the chapel under the hill, where the candles were never allowed to go out.', 'promise': "to say Father Hywel's name every dusk, so that someone does."},
     'First': 'Hold still. It will hurt more if you are brave about it.',
     'Memory': 'The smell of the chapel candles on a cold morning.'},
    {'Name': 'Celyn', 'Species': 'Halfling', 'Class': 'Rogue', 'Order': ('DEX', 'CON', 'WIS', 'INT', 'CHA', 'STR'),
     'Skills': ('Stealth', 'Sleight of Hand', 'Perception', 'Investigation'), 'Stance': 'skirmish',
     'Threads': {'person': 'Nesta, her oldest friend, who lent her a silver coin when they were nine and has never once asked for it back.', 'place': 'the roof of the tannery, where you can see the whole town and nobody thinks to look up.', 'promise': 'to give Nesta back her coin, which Celyn has carried, unspent, for twenty years.'},
     'First': 'Nobody saw me. That is the whole trick. Nobody ever looks up.',
     'Memory': 'Sitting on the tannery roof at sunset, eating a pear that was not hers.'},
    {'Name': 'Idwal', 'Species': 'Elf', 'Class': 'Wizard', 'Order': ('INT', 'DEX', 'CON', 'WIS', 'CHA', 'STR'),
     'Skills': ('Arcana', 'History'), 'Stance': 'bear the light',
     'Threads': {'person': 'Mistress Gwenllian, the teacher who sent him away from her school, for his own good she said, and was right.', 'place': 'her library, which has one window, and one chair by it that was his.', 'promise': "to finish her book. She wrote eleven chapters on the lamps of the King's Road, and died before the twelfth."},
     'First': 'I have read about this. Not enough. Nobody has read enough about this.',
     'Memory': "The sound of rain on the library's one window."},
]


# Threads and First lines: Shakespeare, scribe\ready-party-threads.md (12-02). Memory: each hero's one small starting
# memory (Gandor 12-02 10:37: every hero starts with one, so the first lamp always takes something small and real).
# The four Memory lines are DOC-DRAFT words until Shakespeare writes his.


def build(spec, level=1):
    """A hero from a spec: the standard array in the spec's order, hit points the 5.2 way."""
    scores = dict(zip(spec['Order'], rules.STANDARD_ARRAY))
    hero = {'Name': spec['Name'], 'Species': spec['Species'], 'Class': spec['Class'], 'Level': level,
            'Abilities': scores, 'Skills': tuple(spec['Skills']), 'Stance': spec.get('Stance', 'hold the line'),
            'Threads': dict(spec['Threads']), 'First': spec.get('First', ''), 'Memory': spec.get('Memory', '')}
    hero['MaxHp'] = hero['Hp'] = growth.max_hp(hero)
    for key, got in (spec.get('Made') or {}).items():               # 0.18.0: what the player answered on the first pages
        if key in growth.due(hero) and not (key == 'people' and got['Skills'][0] in hero['Skills']):       # it came another way meanwhile
            growth.put(hero, key, got)
    return hero


def make(specs, level=1, leave=None):
    """0.18.0: the four from their specs, every question answered: by the player where they did ('Made'), as it is lit where they did not.
    A class's skill that the background gives already makes room for another of the class's. leave: (which of them, a question not to answer), for its page."""
    from . import skills
    out = []
    for i, s in enumerate(specs):
        got = s.get('Made') or {}
        bare = build(dict(s, Made=None), level)
        back = got.get('back') or growth.Page(bare, 'back').got()
        s = dict(s, Made=dict(got, back=back), Skills=skills.theirs(s, s.get('Suggested') or s['Skills'], growth.BACKGROUNDS[back['Name']][0]))
        if leave and leave[0] == i:
            s['Made'].pop(leave[1], None)
        out.append(build(s, level))
    for i, h in enumerate(out):
        growth.as_lit(h, keys=[k for k in growth.due(h) if k != leave[1]] if leave and leave[0] == i else None, others=[k for o in out if o is not h for k in o['Skills']])
        h['Hp'] = h['MaxHp']
    return out


def ready_party(level=1):
    """The four as they come."""
    return make(READY, level)


def write_threads(journal, hero):
    """Each hero's three threads go into the journal at the start."""
    for part in ('person', 'place', 'promise'):
        journal.thread(hero['Name'], part, hero['Threads'][part])
