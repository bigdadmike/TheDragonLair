"""CLEARANCE rules v0.4.1 (CLR-03 + CLR-15 fixes). Gandor's core rules v0.1/v0.2 + M6 double-Gap Free Spare."""
import random

ABILITIES = ('Str', 'Dex', 'Con', 'Int', 'Wis', 'Cha')
STANDARD_ARRAY = (15, 14, 13, 12, 10, 8)
STYLES = ('story', 'thick', 'master')
STYLE_NAME = {'story': 'Story-heavy', 'thick': 'In the Thick of It', 'master': 'Master'}
DC_BY_ZONE = {'Damp': 12, 'Ring': 13, 'Promenade': 14, 'Sunroof': 15, 'Basement': 16}
SPARES = 5
FROWN_MAX = 10
FROWN_WELLNESS = 5
FROWN_AFTER_LOSS = 3
STAR_MAX = 9
REVIEW_SMILES = 5
QUIRK_SEEN_ON = 10
GAP = {1: 'the last ten minutes before it died', 2: "one teammate's name", 3: 'which side of the bed it sleeps on',
       4: 'its secret order', 5: 'that it was dead', 6: 'nothing at all'}
GAP_TABLE = {1: 'The GM tells the player nothing about how they died.', 2: 'Calls them by a wrong one, with confidence, until the next debrief.',
             3: 'Nothing. Mention it often.', 4: 'The player reads it again at the debrief and must decide if they still agree with it.',
             5: 'Disadvantage on the first Insight check about its own death; advantage on everything else that scene (it is very cheerful).',
             6: 'The Vats are delighted. One Smile.'}
GAP_SAY = {
    1: '{name} does not remember the last ten minutes. Nobody tells them how it happened. Nobody has a form for that.',
    2: "{name} does not remember one teammate's name, and calls them something else, with confidence, until the next debrief.",
    3: '{name} does not remember which side of the bed they sleep on. It comes up more often than you would think.',
    4: '{name} does not remember their secret order. At the debrief they will read it again and decide whether they still agree with it.',
    5: '{name} does not remember that they were dead, and is very cheerful about everything this scene. (Disadvantage on the first Insight check about their own death; advantage on the rest.)',
    6: '{name} remembers everything. The Vats are delighted. One Smile.',
}


class Dice(object):
    def __init__(self, seed=None):
        self.r = random.Random(seed)
        self.log = []
        self.forced = []

    def d(self, sides, what=''):
        v = self.forced.pop(0) if (self.forced and sides == 20) else self.r.randint(1, sides)
        self.log.append((what, sides, v))
        return v

    def state(self):
        return self.r.getstate()

    def set_state(self, s):
        self.r.setstate(s if not isinstance(s, list) else (s[0], tuple(s[1]), s[2]))


def mod(score):
    return (score - 10) // 2


def prof(level):
    return 2 + (max(1, level) - 1) // 4


def check(dice, bonus, dc, adv=0, what=''):
    a = dice.d(20, what)
    if adv:
        b = dice.d(20, what + ' (second die)')
        a = max(a, b) if adv > 0 else min(a, b)
    return {'d20': a, 'total': a + bonus, 'ok': a + bonus >= dc, 'dc': dc, 'bonus': bonus}


def band(n_ok, n):
    if n_ok >= n:
        return 'Full'
    if n_ok * 2 >= n:
        return 'Half'
    return 'Fewer'


def foe(rank, style='thick', name='foe'):
    r = max(0, rank - 1) if style == 'story' else rank
    hp = 4 + 7 * r
    hit = 3 + r // 2
    if style == 'master':
        hit += 1
        hp = int(round(hp * 1.1))
    dmg = (1, 4, 1) if r == 0 else (1, 6, r)
    return {'name': name, 'rank': r, 'hp': hp, 'max': hp, 'ac': 11 + r // 2, 'hit': hit, 'dmg': dmg, 'down': False}


def roll_dmg(dice, spec, what=''):
    n, s, plus = spec
    return sum(dice.d(s, what) for _ in range(n)) + plus


def frown(v, n=1, style='thick', why=''):
    n = n + (1 if style == 'master' else 0)
    out = []
    v['frowns'] = v.get('frowns', 0) + n
    out.append('SUNNY frowns at %s (%s). Frowns %d of %d.' % (v['name'], why or 'noted', min(v['frowns'], FROWN_MAX), FROWN_MAX))
    if v['frowns'] >= FROWN_MAX:
        v['stars'] = max(1, v['stars'] - 1)
        v['frowns'] = FROWN_AFTER_LOSS
        out.append('%s loses a star (now %d). SUNNY schedules happiness.' % (v['name'], v['stars']))
    elif v['frowns'] >= FROWN_WELLNESS and not v.get('wellness'):
        v['wellness'] = True
        out.append('A Wellness visit is scheduled for %s.' % v['name'])
    return out


def smile(v, n=1, why=''):
    v['smiles'] = v.get('smiles', 0) + n
    return ['SUNNY smiles at %s (%s). Smiles: %d.' % (v['name'], why or 'well done', v['smiles'])]


def spare(v, dice, style='thick', double_gap=False):
    """s4 + CLR-15 #4: Mission 6 Vats promotional Free Spare rolls TWICE on the Gap table!"""
    out = []
    if style == 'story':
        v['hp'] = 1
        out.append('%s was only resting, and stands up at 1 hit point.' % v['name'])
        return out
    if v['spares'] <= 0:
        v['retired'] = True
        out.append('%s has no Spares left and is retired. SUNNY sends flowers.' % v['name'])
        return out
    used_free = False
    if v.get('free_spare', 0) > 0:
        v['free_spare'] -= 1
        used_free = True
    v['spares'] -= 1
    v['hp'] = v['max_hp']
    rolls_n = 2 if (double_gap or used_free) else 1
    out.append('A pneumatic tube sighs. %s, freshly printed, steps out (Spares left: %d)%s.' % (
        v['name'], v['spares'], ' [Vats Promotional Free Spare: roll Gap twice!]' if rolls_n == 2 else ''))
    gaps = []
    for ri in range(rolls_n):
        g = dice.d(6, 'the Gap table' + (' (Vats bonus roll)' if ri == 1 else ''))
        gaps.append(g)
        out.append('[ROLL] The Gap table%s, d6: %d.' % (' (second roll)' if ri == 1 else '', g))
        out.append(GAP_SAY[g].format(name=v['name']))
        if g == 6:
            out += smile(v, 1, 'the Vats are delighted')
    v['gap'] = gaps[-1]
    if rolls_n == 2:
        v['gaps'] = gaps
    out += frown(v, 1, style, 'reprints are expensive')
    return out


def quirk_use(v, dice):
    v['quirk_uses'] = v.get('quirk_uses', 0) + 1
    if v['quirk_uses'] == 1:
        return False, ['%s uses %s. Nobody seems to notice.' % (v['name'], v.get('quirk') or 'a Quirk')]
    r = dice.d(20, 'was the Quirk seen')
    seen = r <= QUIRK_SEEN_ON
    return seen, ['[ROLL] Was it seen? d20 %d (seen on %d or less): %s.' % (r, QUIRK_SEEN_ON, 'SEEN' if seen else 'not seen')]


def review(v, dice, smiles=REVIEW_SMILES):
    if v.get('smiles', 0) < REVIEW_SMILES or smiles < REVIEW_SMILES:
        return ['%s does not have the Smiles for a Review.' % v['name']]
    spend = min(v['smiles'], smiles)
    v['smiles'] -= spend
    r = dice.d(20, 'the Review (%s)' % v['name'])
    tot = r + (spend - REVIEW_SMILES)
    if tot >= 10 and v['stars'] < STAR_MAX:
        v['stars'] += 1
        return ['[ROLL] The Review (%s, %d Smiles): d20 %d + %d = %d. Granted: %s is now %d stars.' % (
            v['name'], spend, r, spend - REVIEW_SMILES, tot, v['name'], v['stars'])]
    return ['[ROLL] The Review (%s, %d Smiles): d20 %d + %d = %d. SUNNY will consider %s again another time.' % (
        v['name'], spend, r, spend - REVIEW_SMILES, tot, v['name'])]

