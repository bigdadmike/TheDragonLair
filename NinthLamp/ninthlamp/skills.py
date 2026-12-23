"""skills.py - what each hero is good at, picked by the player (Duet, 0.17.0).
By hand, making a third company: the first pages asked for a name, a people, a class and a colour, and never for what anybody was good at.
The lists and the numbers are the SRD 5.2.1's: each class takes so many of its own. What a class had until now stays the suggestion.
How often the road asks for a skill is counted from the chapters themselves. Words: stand-ins for Shakespeare."""
import glob
import os
import re

from . import rules

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANY = tuple(sorted(rules.SKILLS))
OF = {                                                      # how many, out of which
    'Barbarian': (2, ('Animal Handling', 'Athletics', 'Intimidation', 'Nature', 'Perception', 'Survival')),
    'Bard': (3, ANY),
    'Cleric': (2, ('History', 'Insight', 'Medicine', 'Persuasion', 'Religion')),
    'Druid': (2, ('Animal Handling', 'Arcana', 'Insight', 'Medicine', 'Nature', 'Perception', 'Religion', 'Survival')),
    'Fighter': (2, ('Acrobatics', 'Animal Handling', 'Athletics', 'History', 'Insight', 'Intimidation', 'Perception', 'Persuasion', 'Survival')),
    'Monk': (2, ('Acrobatics', 'Athletics', 'History', 'Insight', 'Religion', 'Stealth')),
    'Paladin': (2, ('Athletics', 'Insight', 'Intimidation', 'Medicine', 'Persuasion', 'Religion')),
    'Ranger': (3, ('Animal Handling', 'Athletics', 'Insight', 'Investigation', 'Nature', 'Perception', 'Stealth', 'Survival')),
    'Rogue': (4, ('Acrobatics', 'Athletics', 'Deception', 'Insight', 'Intimidation', 'Investigation', 'Perception', 'Persuasion', 'Sleight of Hand', 'Stealth')),
    'Sorcerer': (2, ('Arcana', 'Deception', 'Insight', 'Intimidation', 'Persuasion', 'Religion')),
    'Warlock': (2, ('Arcana', 'Deception', 'History', 'Intimidation', 'Investigation', 'Nature', 'Religion')),
    'Wizard': (2, ('Arcana', 'History', 'Insight', 'Investigation', 'Medicine', 'Nature', 'Religion')),
}
SAYS = {
    'Acrobatics': 'Keep your feet where nobody was meant to have any.', 'Animal Handling': 'Horses, dogs, and what they know before you do.',
    'Arcana': 'Say what a rune is for, and what it wants back.', 'Athletics': 'Doors, ladders, ropes, and people who will not move.',
    'Deception': 'Be believed when you should not be.', 'History': 'Know whose flag that was, and what became of them.',
    'Insight': 'Hear what somebody is leaving out.', 'Intimidation': 'Let them work out for themselves what happens next.',
    'Investigation': 'Look at a knot, and tell who tied it.', 'Medicine': 'Bind it, name it, and say how long.',
    'Nature': 'Know what grows there, and what should.', 'Perception': 'See it first.',
    'Performance': 'Hold a room for as long as it takes.', 'Persuasion': 'Get a yes from somebody who had a no ready.',
    'Religion': 'Know what is owed to the dead, and in which words.', 'Sleight of Hand': 'Locks, pockets, and the thing up your sleeve.',
    'Stealth': 'Be somewhere, and have nobody say so.', 'Survival': 'Find the way, the water and the weather.'}
_ASKED = {}


def asked():
    """{skill: how many times the road asks for it}, from every chapter's checks."""
    if not _ASKED:
        for s in rules.SKILLS:
            _ASKED[s] = 0
        for p in glob.glob(os.path.join(HERE, 'data', 'story', '*-the-*.md')):
            with open(p, encoding='utf-8') as h:
                for m in re.finditer(r'Check: ([A-Za-z ]+), DC \d+', h.read()):
                    for s in m.group(1).split(' or '):
                        if s.strip() in _ASKED:
                            _ASKED[s.strip()] += 1
    return _ASKED


def often(skill):
    n = asked()[skill]
    return 'The road asks for it once.' if n == 1 else 'The road asks for it twice.' if n == 2 else 'The road asks for it %s times.' % {3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}.get(n, n)


def of(cls):
    """(how many, the list) of a class."""
    return OF.get(cls, OF['Fighter'])


def theirs(seat, suggested, but=()):
    """The skills of a seat: what the player picked, if it still fits the class, and what is missing from what the class came with; then what the road
    asks for most. but: what they have from before the road, and need not learn twice."""
    n, L = of(seat['Class'])
    L = [s for s in L if s not in but]
    got = [s for s in seat.get('Skills') or () if s in L][:n]
    for s in list(suggested) + sorted(L, key=lambda s: -asked()[s]):
        if len(got) >= n:
            break
        if s not in got and s in L:
            got.append(s)
    return tuple(got)


def press(seat, skill, suggested, but=()):
    """One press on a skill: put it down, or take it up. With all of them taken, the one taken first makes room. Returns what to say."""
    n, L = of(seat['Class'])
    if skill in but:
        return '%s is theirs already, from before the road.' % skill
    L = [s for s in L if s not in but]
    got = [s for s in seat['Skills'] if s in L] if seat.get('Skills') is not None else list(theirs(seat, suggested, but))
    if skill not in L:
        return ''
    out = ''
    if skill in got:
        got.remove(skill)
        out = 'One is free. Pick another, or it is %s again when you go on.' % next((s for s in list(suggested) + sorted(L, key=lambda s: -asked()[s]) if s not in got and s in L), skill)
    else:
        if len(got) >= n:
            out = '%s made room for it.' % got.pop(0)
        got.append(skill)
    seat['Skills'] = got
    return out
