"""common.py - Clock's GEM-87 numbers that are not geometry, the game's words, and small helpers."""
import json
import os
from contextlib import contextmanager

from ashfall import rng

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(HERE, 'data', 'm2.json'), encoding='utf-8') as _h:
    M = json.load(_h)

GRIT_START = {'story': 3, 'thick': 2, 'master': 2}
GRIT_MAX = {'story': 3, 'thick': 3, 'master': 2}
BED_GRIT = 2                                               # Gandor, make every night count: a bed is two each, a camp one, a day you pushed none
BOTTLES = 6                                                # water by the armful in the salt towns, 1 bv each
STEADY = 5
FOE_HIT = {'story': -1, 'thick': 0, 'master': 1}
FOE_HP = {'story': 0.8, 'thick': 1.0, 'master': 1.15}
MASTER_DC, DC_CAP = 1, 22                       # story's -2 is Ashfall's own 'easy'; master's +1 is ours (Ashfall's 'master' is +4)
TALK_DC = 10                                    # fight.py's Talk: 10 + the leader's WIS + 2 for each foe standing
PARTY_MAX = 5
GROWS = (5, 9)                                  # Gandor, 2026-12-22 15:18: +1 damage on every attack from level 5, and +1 more from level 9. Powers too
ASH_COUGH = 1                                   # Clock's "-1 AP" in Ash-Fall without a filter: Ashfall has no AP, so one square


def grown(c):
    """What a hero's level adds to the damage of everything they hit with."""
    return sum(int(c.get('Level', 1)) >= n for n in GROWS)


@contextmanager
def loaded(*faces):
    """Ashfall's rules roll their own d20 inside a call. For a die the player has already thrown, hand those faces to the
    next d20s asked for, then give the stream back. Nothing in ashfall/ changes."""
    left, real = list(faces), rng.randint

    def fake(lo, hi):
        if left and lo == 1 and hi == 20:
            return left.pop(0)
        return real(lo, hi)
    rng.randint = fake
    try:
        yield
    finally:
        rng.randint = real


def plus(parts):
    return sum(int(a) for a, _ in parts)


def cap(s):
    return s[:1].upper() + s[1:]


PAYS = (' You would hand over ', ' Nobody gives change: ')         # what engine.hand_over says


def opt(ident, label, tip='', why='', pct=None, group=''):
    o = {'id': ident, 'label': label, 'tip': tip, 'why': why, 'pct': pct, 'group': group}
    for say in PAYS:                                            # paid in rounds, cells or water: printed on the button, not only under the pointer (hand play, 0.4.7)
        if say in tip and not why and not str(ident).startswith('buy:'):
            o['note'] = tip[tip.index(say) + 1:]
    return o


# what plain goods are for: a price alone tells a new player nothing (hand play, 0.4.3)
USE = {'Water': 'Everybody who drinks needs one a night.', 'Ammo': 'One a shot.', 'Power cell': 'Runs a machine for three nights.',
       'Rope': 'Trade goods, worth 2 bv.'}
# what a skill is for: Ashfall's own words (its glossary), and how often this road asks for it (hand play, 0.4.4)
SKILLS = {'Athletics': 'Climb, swim, force a door, hold on.', 'Stealth': 'Move unseen and unheard.', 'Driving': 'Handle a cart, a rig or anything with wheels.',
          'Survival': 'Find water, read tracks, read the sky, keep a camp safe.', 'Perception': 'Notice what is there: an ambush, a trap, a lie in a face.',
          'Beastcraft': 'Calm, read and handle animals and beast-things.', 'Medicine': 'Treat wounds, sickness and rads; keep the dying alive.',
          'Scavenge': 'Find what is worth taking in a ruin.', 'Tech': 'Work Old World machines, locks and devices.',
          'Lore': 'Know the old world and the new: history, places, factions.', 'Persuade': 'Win people over with words, fairly.', 'Intimidate': 'Get your way with a threat.'}
ABILS = {'STR': 'Hitting hard with a blade or a bat, and Athletics.', 'DEX': 'Shooting, quick blades, not being hit, going first, Stealth and Driving.', 'CON': 'Hit points, every level, and shrugging off poison and rads.',
         'INT': 'Tech, Lore and Scavenge.', 'WIS': 'Perception, Survival, Medicine and Beastcraft.', 'CHA': 'Persuade and Intimidate.'}
REPAIR = '2d4+2'                        # two scrap and Tech DC 12 put this many HP back on a machine (Ashfall 1.9.68; for Clock to rule on)


def worn_line(name, k, step):
    """'Teasel's Leather scraps are broken now.' Scraps are, a pistol is; and 'your coat is worn now' read as if you had put it on."""
    many = k.endswith('s') and not k.endswith('ss')
    it, is_ = ('They', 'are') if many else ('It', 'is')
    if step == 'BROKEN':
        return "%s's %s %s broken now. %s will do nothing until %s %s mended." % (name, k, is_, it, it.lower(), is_)
    return "%s's %s %s the worse for wear: -1 until %s %s mended." % (name, k, is_, it.lower(), is_)


TENS = ('Water', 'Ammo')                                        # what a crew buys by the armful


def asks(m):
    """{skill: how many checks in the story ask for it}, counted from the words themselves, so it stays true when they change."""
    n = dict.fromkeys(SKILLS, 0)
    def walk(x):
        if isinstance(x, dict):
            c = x.get('Check')
            if isinstance(c, list) and c and c[0] in n:
                n[c[0]] += 1
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(m)
    return n


def item_line(x):
    k = x['Kind']
    if k == 'weapon':
        return '%s %s%s.' % (x['Dice'], x['Abil'], ', range %d ft' % x['Range'] if x.get('Range') else ', arm\'s length')
    if k == 'armor':
        return 'AC %d%s.' % (x['Ac'], ' + DEX' if x.get('DexCap', 99) >= 99 else (' + DEX, up to %d' % x['DexCap'] if x['DexCap'] else ''))
    if k == 'heal':
        return 'Heals %s.' % x['Heal']
    if k == 'rad':
        return 'Takes %d Glow off you. Use it on the road.' % -x['Rads']
    return USE.get(x['Id']) or x.get('Text', 'Worth %s bv.' % x['Bv'])
