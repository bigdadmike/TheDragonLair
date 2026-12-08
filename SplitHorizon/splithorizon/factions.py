"""Ranks on standing, and rivals (F1, F2; K4 as ruled by Gandor 2026-11-23).

Eight ranks sit on the standing the game keeps (-100..100), data/ranks.json. data/factions.json names each
faction's Rival. The rule itself (a gain costs half with the rival) lives in journal.add_standing, the one
place standing changes.
"""
_ranks = []
_rival = {}


def set_rules(factions, ranks):
    global _ranks, _rival
    _ranks = list(ranks or [])
    _rival = {f['Id']: f['Rival'] for f in (factions or []) if f.get('Rival')}


def ranks():
    return list(_ranks)


def rival_of(faction_id):
    """The rival's id, or '' when the faction has none (or the rules are not loaded)."""
    return _rival.get(faction_id, '')


def rank_index(standing=None, name=None):
    """0 (Burned) to 7 (Made): by name when a name is given, else by standing. -1 when there is no such rank."""
    for index, rank in enumerate(_ranks):
        if name is not None:
            if rank['Name'] == name:
                return index
        elif rank['From'] <= standing <= rank['To']:
            return index
    return -1


def rank_name(standing):
    """The rank word for a standing ('' when the ranks are not loaded)."""
    index = rank_index(standing=standing)
    return _ranks[index]['Name'] if index >= 0 else ''
