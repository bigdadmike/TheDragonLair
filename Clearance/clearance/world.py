"""CLEARANCE v0.4.1 World engine (CLR-03 + CLR-15 full fixes).
Fixes:
1. Dynamic foe move label (never hardcodes 'The Hygiene Units move.' on non-Hygiene fights).
2. Level 1-3 class features across all 8 classes (Courier, Technician, Morale Officer, Hygienist,
   Archivist, Caterer, Lift Attendant, Safety Steward) + Clock GEM-28 guardrails (Pep Talk action/cap, Stand Clear Lv2+).
3. Teammate Star Reviews at debrief + 5-Smile + optional-extra Review spend choices for player.
4. Mission 4 Act Commendation & Mission 6 double-Gap Free Spare.
5. Expanded Quirk hooks, Mission 5 `_pick` retry flag fix, M4 s2 Express Lift dedup, Mop Up `is_const`/BodyStops, and deep-copy JSON saves.
"""
import copy, json, os, re, zlib
from . import rules, sheet
from .hand import Hand, says

HERE = os.path.dirname(os.path.abspath(__file__))
TEAM = None


def team_words():
    global TEAM
    if TEAM is None:
        TEAM = data('team')
    return TEAM


def mates(cls=None):
    """The three who are issued with you. 0.4.15 (by hand): the one who has your own class is somebody else, so that a team has four classes in it."""
    T = team_words()
    return [T['Instead'][t['Class']] if t['Class'] == cls else t for t in T['Teammates']]


ORDER = ('Str', 'Dex', 'Con', 'Int', 'Wis', 'Cha')
# 0.4.20 (Gandor 12-28 14:13: 15 in 100 at most): with cards in hand mission 4 left you with a good deal more breath than before (counted), so its people stand a little longer.
# Mission 6 too, but there even 5 in 100 cost whoever plays any card at once on Master more than Gandor's 2 fights in 100
TOUGHER = {3: 1.1}
LEVEL_AT = {3: 2, 5: 3}
MISSIONS = ('mission01', 'mission02', 'mission03', 'mission04', 'mission05', 'mission06')


def data(name):
    with open(os.path.join(HERE, 'data', name + '.json'), encoding='utf-8') as f:
        return json.load(f)


# ---- side stories and odd jobs, between two missions (Quill's six files, data/side; three more jobs, and the second halves, are Duet's stand-ins)
ASIDE = None
ASIDE_FILES = ('side01', 'side02', 'side03', 'job01', 'job02', 'job03', 'job04', 'job05', 'job06')
ASIDE_PLATES = {'Damp': 's2', 'Ring': 's3', 'Promenade': 's4'}           # pictures the missions have already; none are painted for these yet
_WRITERS_MARKS = re.compile(r'^Ending [A-Z]: | \((?:Start|Turn)\)$')      # for the one who writes, not for the one who plays


FOUND_BY = 5                      # 0.4.10, first setting: a Club's errand missed by this much is seen
_ORDERS = {}
_GIFTS = {}
_ASKS = {}
_VISITS = {}
_SHORT = {}
_AGAIN = {}
_ABILITY_CARDS = {}


def ability_cards():
    """v0.4.17 (P1_GEM-132): +96 base card expansion (+80 class cards, +16 Shared Commendation Deck cards)."""
    if not _ABILITY_CARDS:
        _ABILITY_CARDS.update(data('ability_cards_v2'))
    return _ABILITY_CARDS


# 0.4.20 (Gandor 12-28 14:13): a fight deals them now, two to a hand (hand.py)
DEALT = '(In a fight each of you holds two of these, and may play one in place of a blow. The newest come first.)'


def ability_card_by_id(cid):
    A = ability_cards()
    return next((c for c in A['class_cards'] + A['commendation_cards'] if c['id'] == cid), None)


def _card_unlocked(card, level, stars):
    """True if a class or commendation expansion card is unlocked at (level, stars)."""
    if card.get('class') == 'Shared Commendation':
        return card.get('star') is not None and stars >= card['star']
    if card.get('level') is not None and level >= card['level']:
        return True
    if card.get('star') is not None and stars >= card['star']:
        return True
    return False


def _card_unlock_reason(card, level, stars):
    """Human-readable dimmed reason when an expansion card is still locked."""
    if card.get('class') == 'Shared Commendation':
        st = card.get('star', 2)
        return 'Unlocks at %d Stars (have %d)' % (st, stars)
    lv, st = card.get('level'), card.get('star')
    if lv is not None and st is not None:
        return 'Unlocks at Lv %d or %d Stars (Lv %d, %d*)' % (lv, st, level, stars)
    return 'Unlocks at Lv %d (have Lv %d)' % (lv or 1, level)



def orders_book():
    """0.4.7: what can be done about each secret order, and the words of the reports (data/orders.json)."""
    if not _ORDERS:
        _ORDERS.update(data('orders'))
    return _ORDERS


def short_titles():
    """0.4.14: {a choice's full words: its name on a small card} (data/short.json)."""
    if not _SHORT:
        _SHORT.update(data('short')['Titles'])
    return _SHORT


def again():
    """0.4.14: {a line a campaign says more than once: other words for it, in order}."""
    if not _AGAIN:
        _AGAIN.update(data('again')['Lines'])
    return _AGAIN


def asides():
    """{'S1': the story, ... 'J1': the job, ...}. Their scenes are called 'S1.s1' and so on, so that no mission has one of the same name."""
    global ASIDE
    if ASIDE is None:
        got = {}
        for f in ASIDE_FILES:
            a = data('side/' + f)
            k = a['Id'] + '.'
            for sc in a['Scenes'].values():
                sc['Title'] = _WRITERS_MARKS.sub('', sc['Title'])
                for ch in sc['Choices']:
                    if ch['Do'].get('go'):
                        ch['Do']['go'] = k + ch['Do']['go']
            a['Scenes'] = {k + s: sc for s, sc in a['Scenes'].items()}
            got[a['Id']] = a
        ASIDE = got
    return ASIDE


def visits():
    """0.4.21: {'V1': ...}: the Wellness visits, built like a side story with one scene. Apart from asides(), because nobody can choose them from the door."""
    if not _VISITS:
        for a in data('visits')['Visits']:
            _VISITS[a['Id']] = dict(a, Scenes={'%s.%s' % (a['Id'], s): sc for s, sc in a['Scenes'].items()})
    return _VISITS


_STILL_NO = ('The answer has not changed.', 'You are heard, and thanked, and not agreed with.', 'It is a good point. It is not the point.')    # Duet's stand-ins
_WEAK = ('a', 'an', 'and', 'as', 'at', 'before', 'by', 'for', 'from', 'in', 'into', 'its', 'of', 'on', 'or', 'over', 'the', 'their', 'to', 'up', 'with', 'your')


def _odds(need, adv=0):
    """How likely a d20 is to show need or more, in percent; with two dice, the better one."""
    p = max(1, min(19, 21 - need)) / 20.0
    return int(round(100 * (1 - (1 - p) ** 2))) if adv > 0 else int(round(100 * p))


_FEATS, _ASKED = {}, {}
ALWAYS_ON = ('Lift Sense', 'Too Calm', 'Echo')                       # Quirks that need no card


def does(cls_name, lv):
    """0.4.11: what a class can do in this game at a level, or ''. The book's own words also speak to a GM, and promised things that no card here does."""
    if not _FEATS:
        _FEATS.update(data('features'))
    return _FEATS['Classes'][cls_name].get(str(lv), '')


def _asked_for(skill):
    """How many cards of the missions, the stories and the jobs take this skill."""
    if not _ASKED:
        def walk(o):
            for v in o.values() if isinstance(o, dict) else o:
                if isinstance(v, (dict, list)):
                    walk(v)
            if isinstance(o, dict) and isinstance(o.get('skills'), list):
                for s in {sheet.ALIAS.get(s, s) for s in o['skills']}:
                    _ASKED[s] = _ASKED.get(s, 0) + 1
        for m in MISSIONS:
            walk(data(m)['Scenes'])
        for a in asides().values():
            walk(a['Scenes'])
    return _ASKED.get(sheet.ALIAS.get(skill, skill), 0)


def quirk_rule(name):
    if not _FEATS:
        _FEATS.update(data('features'))
    return _FEATS['Quirks'].get(name, 'an unregistered talent.')


def _a(s):
    return ('an ' if s[:1].lower() in 'aeiou' else 'a ') + s


def _smiles(n):
    return 'a Smile' if n == 1 else '%d Smiles' % n


def _cap(s):
    return (s[0].upper() + s[1:]) if s else s


def _fmt_down(tmpl, foe_name):
    who = _cap(foe_name) if tmpl.lstrip().startswith('{foe}') else foe_name
    return tmpl.format(foe=who)


_FLAG_REASON = {
    'stamped': 'Stamp Form 1-A In Transit first',
    'note': 'Requires the lost-property note',
    'invited': 'Requires Promenade lift invitation',
    'rook': 'Speak with Ms Rook first',
    'told': 'Hear the rule first',
    'moved': 'Move the motion first',
    'seconded': 'Needs a seconder first',
}
REPORT_ON = 10                           # 0.4.7, stand-in numbers until Gandor has ruled: a hand goes up on this or more,
REPORT_CAUSE = 3                         # that much sooner when there was something to see,
REPORT_ANSWER = 6                        # and that much later after a good answer
REPORTED_ON, REPORTED_CAUSE, GRUDGE = 15, 6, 4      # a teammate reports you on this or more; with a cause; for each time you reported them

_SHORT_SKILL = {
    'Investigation': 'Investigate',
    'Sleight of Hand': 'Sleight',
    'Intimidation': 'Intimidate',
    'Animal Handling': 'Animals',
    'Performance': 'Perform',
}

_NOTES, _EYES = {}, {}
_ON_CHECK = re.compile(r"\(([A-Z][A-Za-z ]+)[,)]|^([A-Z][A-Za-z ]+), d20|without a roll: [^,]+, ([A-Z][A-Za-z ]+)\.|rolls d20 [+-]\d+ vs DC \d+ \(([A-Z][A-Za-z ]+)")


def sunny_notes():
    """0.4.16: the small line at the foot of a card (data/notes.json). There was one for each kind of card, so every check of the campaign had the same."""
    if not _NOTES:
        _NOTES.update(data('notes'))
    return _NOTES


def note_for(kind, cmd, title, detail, mission=0):
    """SUNNY's line for this card: always the same one for the same card in the same mission, and never by a die."""
    N, (what, _, rest) = sunny_notes(), str(cmd).partition(' ')
    L = N['Kinds'].get(kind) or N['Kinds']['Choice']
    if kind == 'Intake' and what == 'class':
        L = [N['Classes'].get(rest, L[0])]
    elif kind == 'Intake' and what == 'score' and rest[:3] in N['Abilities']:
        L = [N['Abilities'][rest[:3]]]
    elif kind == 'Intake' and what == 'skill':
        L = N['Skills'].get(sheet.shown(rest), L)
    elif kind == 'Check':
        m = _ON_CHECK.search(detail or '')
        L = N['Skills'].get(next((g for g in m.groups() if g), ''), L) if m else L
    return 'SUNNY notes: ' + L[zlib.crc32(('%s %s' % (title, mission)).encode('utf-8')) % len(L)]


def _foes_move_label(foes):
    up = [x['name'] for x in foes if not x['down']]
    if not up:
        return 'The foes move.'
    if len(up) == 1:
        return '%s moves.' % _cap(up[0])
    low = ' '.join(up).lower()
    if all('hygiene unit' in x.lower() for x in up):
        return 'The Hygiene Units move.'
    if all(any(k in x.lower() for k in ('wellness', 'coyle', 'pim', 'daventry', 'wilf')) for x in up):
        return 'Wellness moves.'
    if all('steward' in x.lower() for x in up):
        return 'The stewards move.'
    if 'press' in low:
        return 'The laundry press moves.'
    if 'hobb' in low or 'nolan' in low:
        return 'Usher Nolan and the Mr Hobbs move.'
    return '%s and the others move.' % _cap(up[0])


# 0.4.15 (by hand): somebody held a camera up to the lamp, and read it
_ON_PAPER = re.compile(r'\b(read|file|form|line|orders|log|desk|signs|note|help her look)\b', re.I)


def many(name, n):
    """'a steward of the Sub-Committee', three of them: 'three stewards of the Sub-Committee'."""
    if n < 2:
        return name
    a, _, rest = name.partition(' ')
    if a.lower() not in ('a', 'an', 'the'):                           # Mr Hobb and Mr Hobb, who are not related
        return ' and '.join([name] * n)
    head, of, tail = rest.partition(' of ')
    return '%s %ss%s%s' % ({2: 'two', 3: 'three', 4: 'four'}.get(n, n), head, of, tail)


class World(Hand):
    def __init__(self, seed=1):
        self.seed = seed
        self.dice = rules.Dice(seed)
        self.screen = 'welcome'
        self.style = 'thick'
        self.own_dice = False
        self.team = []
        self.form = {}
        self.missions = MISSIONS
        self.mi = 0
        self.mission = data(self.missions[0])
        self.scene = None
        self.done = set()
        self.flags = set()
        self.fight = None
        self.day = 1
        self.log = []
        self.heard = {}                   # 0.4.14: how often this campaign has said a line that has other words (data/again.json)
        self.ever = set()                # what the team did in the missions before this one, as 'm1:thrupp'
        self.gone = False                # the last of the team has retired
        self.asks_smiles = False         # 0.4.8: somebody is there to be asked. The window and the console say so; a bot is not asked unless it wants to be
        self.smiles = None               # inside one card: what you said about the Smile, [] is not asked yet, None is nobody asks
        self.hold = None                 # a card that waits for your word on a Smile: {'cmd', 'given', 'lines', 'what'}
        self.favour = None               # 0.4.9: your Club's gift, played and not used yet: {'club', 'scene'}
        self.mine = False                # 0.4.13: your hand is up: the next card somebody else would roll is yours
        self.opinion = False             # 0.4.9: Second Opinion has been asked for, and waits for a check
        self.short = 0                   # by how much the last check was missed
        self.went = None                 # did the last check of this card go well
        self.report = None               # 0.4.7: a report at the debrief that waits for an answer, or for you to choose who
        self.deck_view = None            # 0.4.17 (P1_GEM-132): None, 'cards' (deck browser), or 'commend' (star-swap picker)

    # ---- v0.4.17 (P1_GEM-132): +96 base card expansion (+80 class, +16 Shared Commendation Deck)
    def unlocked_deck(self, v=None):
        """All unlocked expansion class cards for Volunteer v (0 RNG, never mutates; includes cards swapped for Commendations)."""
        v = v or (self.team[0] if self.team else None)
        if not v:
            return []
        lv, st = v.get('level', 1), v.get('stars', 1)
        A = ability_cards()
        have = set(v.get('unlocked_cards') or [])
        return [c for c in A['class_cards'] if c['class'] == v['class'] and (c['id'] in have or _card_unlocked(c, lv, st))]

    def _sync_unlocked_cards(self, v, out=None):
        """Ensure v tracks unlocked Lv 1-5/Star class expansion cards; optionally announce newly unlocked ones."""
        lv, st = v.get('level', 1), v.get('stars', 1)
        A = ability_cards()
        cur = list(v.setdefault('unlocked_cards', []))
        v.setdefault('commendations', [])
        v.setdefault('swapped_cards', [])
        v.setdefault('comm_swapped_stars', [])
        new_cards = []
        for c in A['class_cards']:
            if c['class'] == v['class'] and _card_unlocked(c, lv, st) and c['id'] not in cur:
                cur.append(c['id'])
                new_cards.append(c)
        v['unlocked_cards'] = cur
        if out is not None and new_cards and self._is_you(v):            # 0.4.19 (by hand): only your own have a folder to be read in; it was four lines of other people's cards on the way to a mission
            out.append('New %s cards unlocked: %s. They are in your card folder, at the debrief.' % (v['class'], ', '.join(c['name'] for c in new_cards)))
        return new_cards

    def pending_commendation_stars(self, v=None):
        """Unused Star-tier swap slots (2..stars) when unowned eligible Commendation cards remain."""
        v = v or (self.team[0] if self.team else None)
        if not v or v.get('retired'):
            return []
        st = v.get('stars', 1)
        if st < 2:
            return []
        used = set(v.get('comm_swapped_stars') or [])
        owned = set(v.get('commendations') or [])
        elig = [c for c in ability_cards()['commendation_cards'] if _card_unlocked(c, v.get('level', 1), st) and c['id'] not in owned]
        if not elig:
            return []
        return [s for s in range(2, st + 1) if s not in used]

    @staticmethod
    def _card_of(cid):
        return ability_card_by_id(cid)

    def _expansion_card_entry(self, c, cmd, playable=True, reason='', who_name='', kind=None):
        """Build a World.card_options() entry for a v0.4.17 expansion card (0 RNG)."""
        is_comm = c.get('class') == 'Shared Commendation'
        tag = ' (L)' if c.get('lost') else ''
        code = ('%d-STAR' % c['star']) if is_comm else ('INIT %02d' % c['init'])
        badge = 'Init %02d%s' % (c['init'], ' · LOST' if c.get('lost') else '')
        det = '%s · %s · %s' % (
            c['class'], c['unlock'],
            'LOST (single use)' if c.get('lost') else 'Repeatable')
        body = 'Top: %s Bottom: %s' % (c['top_text'], c['bottom_text'])
        note = 'SUNNY notes: ' + c['sunny_note']
        card = self._make_card(
            cmd,
            '%s (Init %02d%s) - %s' % (c['name'], c['init'], ', LOST' if c.get('lost') else '', c['unlock']),
            code,
            kind or ('Commendation' if is_comm else 'Deck'),
            c['name'],
            who_name or (self.team[0]['name'] if self.team else c['class']),
            badge,
            det,
            body,
            playable=playable,
            reason=reason,
            sunny_note=note,
            init=c['init'],
            lost=bool(c.get('lost')),
            top_text=c['top_text'],
            bottom_text=c['bottom_text'],
            card_id=c['id'])
        if self.team:
            card['here'] = says(c['id'], self.team[0])               # 0.4.20: what it does in a fight of this game, above what it does at the table
        return card

    def deck_cards(self, who=None, include_locked=True):
        """Programmatic access to all expansion class & Shared Commendation cards for who (0 RNG)."""
        v = who or (self.team[0] if self.team else None)
        if not v:
            return []
        lv, st = v.get('level', 1), v.get('stars', 1)
        owned_comm = set(v.get('commendations') or [])
        unlocked_cls = {c['id'] for c in self.unlocked_deck(v)}
        A = ability_cards()
        out = []
        for c in A['class_cards']:
            if c['class'] != v['class']:
                continue
            given = c['id'] in (v.get('swapped_cards') or [])
            ok = c['id'] in unlocked_cls and not given
            if ok or include_locked:
                out.append(self._expansion_card_entry(
                    c, 'cards show %s' % c['id'], playable=ok,
                    reason='' if ok else 'Given for a Commendation' if given else _card_unlock_reason(c, lv, st), who_name=v['name'], kind='Deck'))
        for c in A['commendation_cards']:
            ok = c['id'] in owned_comm
            if ok or include_locked:
                if ok:
                    rsn = ''
                elif _card_unlocked(c, lv, st):
                    rsn = 'Eligible via Commendation Deck Swap' if self.pending_commendation_stars(v) else 'Unlocked at %s (no swap slot open)' % c['unlock']
                else:
                    rsn = _card_unlock_reason(c, lv, st)
                out.append(self._expansion_card_entry(
                    c, 'cards show %s' % c['id'], playable=ok, reason=rsn, who_name=v['name'], kind='Commendation'))
        return out

    def _to_give(self, v):
        """The class cards that could be given for a Commendation."""
        return [x for x in v.get('unlocked_cards') or [] if x not in (v.get('swapped_cards') or [])]

    def _deck_cards_options(self):
        """Debrief sub-view cards when self.deck_view is 'cards' or 'commend'."""
        me = self.team[0]
        lv, st = me.get('level', 1), me.get('stars', 1)
        owned_comm = set(me.get('commendations') or [])
        if self.deck_view.startswith('give:'):
            want = ability_card_by_id(self.deck_view[5:])
            return [self._expansion_card_entry(ability_card_by_id(x), 'commend give %s' % x, who_name=me['name'], kind='Deck') for x in self._to_give(me)] + [self._make_card(
                'commend keep', 'Keep all of yours, and look again.', 'COMM-BACK', 'Commendation', 'Keep All of Yours', me['name'], 'Return',
                '%s stays where it was. Nothing is spent.' % want['name'], 'Keep all of yours, and look at the Commendations again.')]
        if self.deck_view == 'commend':
            pending = self.pending_commendation_stars(me)
            skip_c = self._make_card(
                'commend skip', 'Close the Commendation Deck folder.', 'COMM-BACK', 'Commendation',
                'Close Commendation Folder', me['name'], 'Return',
                'Returns to the debrief without spending a Commendation swap slot yet.',
                'Put the Commendation Deck folder back on the table.')
            playable, dimmed = [], []
            for c in ability_cards()['commendation_cards']:
                if c['id'] in owned_comm:
                    dimmed.append(self._expansion_card_entry(
                        c, 'commend pick %s' % c['id'], playable=False,
                        reason='Already swapped into your deck', who_name=me['name'], kind='Commendation'))
                elif _card_unlocked(c, lv, st) and pending:
                    playable.append(self._expansion_card_entry(
                        c, 'commend pick %s' % c['id'], playable=True,
                        who_name=me['name'], kind='Commendation'))
                elif _card_unlocked(c, lv, st):
                    dimmed.append(self._expansion_card_entry(
                        c, 'commend pick %s' % c['id'], playable=False,
                        reason='No open Star swap slot remaining', who_name=me['name'], kind='Commendation'))
                else:
                    dimmed.append(self._expansion_card_entry(
                        c, 'commend pick %s' % c['id'], playable=False,
                        reason=_card_unlock_reason(c, lv, st), who_name=me['name'], kind='Commendation'))
            return playable + [skip_c] + dimmed
        if self.deck_view == 'cards':
            all_c = self.deck_cards(me, include_locked=True)
            close_c = self._make_card(
                'cards close', 'Put the card folder back.', 'DECK-BACK', 'Deck',
                'Close Card Folder', me['name'], 'Return',
                'Returns to the debrief. (%d/10 class cards unlocked, %d Commendation%s swapped in.)' % (
                    len(self.unlocked_deck(me)), len(owned_comm), '' if len(owned_comm) == 1 else 's'),
                'Set your Volunteer card folder aside and return to the debrief.')
            return [close_c] + [c for c in all_c if c['playable']] + [c for c in all_c if not c['playable']]
        return []


    def _feat_avail(self, v, key):
        return key not in v.setdefault('feat_used', [])

    def _use_feat(self, v, key):
        fu = v.setdefault('feat_used', [])
        if key not in fu:
            fu.append(key)

    def _award_smile(self, target_v, n, why=''):
        out = rules.smile(target_v, n, why)
        # Morale Officer L3 Smile Quota: witness an ally earning a Smile -> gain +1 Smile (once/mission)
        for mo in self.team:
            if mo is not target_v and not mo.get('retired') and mo['class'] == 'Morale Officer' and mo['level'] >= 3:
                if self._feat_avail(mo, 'smile_quota'):
                    self._use_feat(mo, 'smile_quota')
                    out += rules.smile(mo, 1, 'Smile Quota: witnessed a teammate earn a Smile')
        return out

    def _smile_all(self, n, why=''):
        """A Smile for everybody still here, told in one line instead of four (0.4.7)."""
        got, rest = [], []
        for v in [x for x in self.team if not x.get('retired')]:
            lines = self._award_smile(v, n, why)
            got.append((v, lines[0]))
            rest += lines[1:]
        if len(got) < 2:
            return [ln for _, ln in got] + rest
        more = {v['name']: sum(v['name'] in ln for ln in rest) for v, _ in got}      # 0.4.8 (by hand): "Clement 6", and in the next line "Smiles: 5"
        rest = [re.sub(r'Smiles: \d+', 'Smiles: %d' % next((v['smiles'] for v, _ in got if v['name'] in ln), 0), ln) if any(v['name'] in ln for v, _ in got) else ln for ln in rest]
        return ['SUNNY smiles at everybody (%s). Smiles: %s.' % (why, ', '.join('%s %d' % (v['name'].split(' ')[0], v['smiles'] - more[v['name']]) for v, _ in got))] + rest

    def _fr(self, n=1, a=False):
        """'+1 Frown', as many as it will be: on Master each one brings another, and the cards said one (0.4.11, by hand)."""
        n += self.style == 'master'
        return ('a Frown' if n == 1 else '%d Frowns' % n) if a else '+%d Frown%s' % (n, '' if n == 1 else 's')

    def _frown_all(self, n, why=''):
        """A Frown for everybody still here, told in one line as well (0.4.9). The retired have earned their rest."""
        here, got, rest = [v for v in self.team if not v.get('retired')], [], []
        for v in here:
            lines = rules.frown(v, n, self.style, why)
            got.append((v, lines[0], re.search(r'Frowns (\d+) of', lines[0]).group(1)))
            rest += lines[1:]
        if len(got) < 2:
            return [ln for _, ln, _ in got] + rest
        return ['SUNNY frowns at everybody (%s). Frowns: %s.' % (why, ', '.join('%s %s' % (v['name'].split(' ')[0], f) for v, _, f in got))] + rest

    def did(self):
        """What a report could name, from every mission so far, in order: the last page reads it out."""
        D, o = orders_book()['Debrief']['Did'], []
        for n in range(len(self.missions)):
            fl = self.flags if n == self.mi else {x.split(':', 1)[1] for x in self.ever if x.startswith('m%d:' % (n + 1))}
            o += [D[f] for f in D if f in fl and D[f] not in o]
        return o

    # ---- your own dice (GEM-563)
    def wants(self, cmd, given=()):
        """Own dice: the next d20 of yours that this card needs after the ones in given, in words, or ''. Nothing is played: it is tried on a copy."""
        if not self.own_dice:
            return ''
        t = copy.deepcopy(self)
        t.dice.asking, t.dice.given = True, list(given)
        try:
            t.act(cmd)
        except rules.RollWanted as r:
            return r.what
        return ''

    def act_with(self, cmd, given=()):
        """Play a card with the dice you rolled for it. None among them means SUNNY rolls that one. No number is ever left over."""
        self.dice.asking, self.dice.given = True, list(given)
        try:
            return self.act(cmd)
        finally:
            self.dice.asking, self.dice.given = False, []

    # ---- a side story or an odd job
    def aside(self):
        """The side story or odd job you are in, or None."""
        k = self.scene.split('.')[0] if self.scene and '.' in self.scene else None
        return None if k is None else visits()[k] if k in visits() else asides()[k]

    def here(self, sid=None):
        """The scene, of the mission or of a side story; {} when there is none of that name."""
        sid = sid or self.scene or ''
        if '.' in sid:
            s = (visits() if sid[:1] == 'V' else asides()).get(sid.split('.')[0], {'Scenes': {}})['Scenes'].get(sid, {})
            if s.get('Again') and 'again-' + sid.split('.')[0] in self.flags:        # 0.4.8: an odd job comes round once more, and has not forgotten you
                s = dict(s, Choices=[dict(c, **c.get('Again', {})) for c in s['Choices']], **s['Again'])
            return s
        return self.mission['Scenes'].get(sid, {})

    def desk_note(self, cmd):
        """0.4.11: more about the card you are reading at the desk: [heading, line, ...], or []. What a class grows into; how much use a skill is, and to whom."""
        what, _, name = cmd.partition(' ')
        if self.screen == 'class' and what == 'class':
            return ['%s, later on' % name] + ['Level %d, from Mission %d. %s' % (lv, mi + 1, does(name, lv)) for mi, lv in sorted(LEVEL_AT.items())] + [
                'The three who go with you: %s.' % ', '.join('%s (%s)' % (t['Name'], t['Class']) for t in mates(name))]
        if self.screen == 'skills' and what == 'skill':
            n = _asked_for(name)
            mine = rules.mod(self.form['placed'].get(sheet.book()['Skills'].get(name, 'Int'), 10)) + rules.prof(1)
            best = max((sheet.make(t['Name'], t['Class']) for t in mates(self.form.get('class'))), key=lambda v: sheet.skill_bonus(v, name))
            b = sheet.skill_bonus(best, name)
            return ['%s, on the job' % sheet.shown(name), '%d cards ask for it, in six missions and what lies between them.' % n if n > 1 else 'One card asks for it.' if n else 'Nobody has asked for it yet.',
                    'You would have %+d. Of the three who go with you, %s is the best at it, with %+d. Whoever is best on your team does it.' % (mine, best['name'].split(' ')[0], b)]
        return []

    def offers(self):
        """At the debrief, once your order is told: one side story you have not been in, and the day's odd job, or an old one. One of each to a debrief."""
        if 'order-said' not in self.flags or not self.up():
            return []
        A, out = asides(), []
        for i in range(3):
            n = (self.mi + i) % 3 + 1
            if n <= self.mi + 1 and 'S%d' % n not in self.ever:
                out += [] if 'off-side' in self.flags else [A['S%d' % n]]
                break
        return out + ([] if 'off-job' in self.flags else [A['J%d' % n] for n in (self.mi + 1, self.mi - 2) if n > 0])      # 0.4.11: a job for each day; from the fourth on, an old one as well

    def _aside_begin(self, aid):
        A, story = asides()[aid], aid[0] == 'S'
        self.flags.add('off-side' if story else 'off-job')
        if aid in self.ever:
            self.flags.add('again-' + aid)
        self.ever.add(aid)
        out = ['> %s.' % A['Title'], '', '%s: %s' % ('A SIDE STORY' if story else 'AN ODD JOB', A['Title'].upper())]
        return out + self.goto(aid + '.s1')

    def _aside_end(self):
        self.scene, self.screen = None, 'debrief'
        return ['', 'You go back down to level 38. The lamp in the debriefing room is still on.']

    def _reward(self, sc, seen):
        """What an ending of a side story gives. seen: the Volunteer whose check failed on the way in, or None."""
        R, A, out = sc['Reward'], self.aside(), []
        if R.get('flag'):
            self.ever.add('%s:%s' % (A['Id'], R['flag']))
        if R.get('smile'):
            out += self._smile_all(R['smile'], A['Title'])
        if seen and R.get('frown_if_unstealthed'):
            out += rules.frown(seen, R['frown_if_unstealthed'], self.style, 'somebody saw')
        return out

    def lead(self):
        """You; or, once you have retired, the first Volunteer who has not."""
        return next((v for v in self.team if not v.get('retired')), self.team[0])

    def _missed(self, ch, key):
        """What a miss says; the next miss of the same card says something else (0.4.11, by hand: "I think we should", word for word, three times running)."""
        L = [ch['Fail']] + ch.get('Fails', [])
        n = sum(x[0] == self.scene and str(x[1]).startswith('missed %s ' % key) for x in self.done)
        self.done.add((self.scene, 'missed %s %d' % (key, n)))
        return L[n % len(L)]

    def _bark(self, who):
        """0.4.8: a teammate's word when a thing goes well: another one in each mission. By the third time the first had stopped being Fennimore."""
        more = next((t.get('Barks') for t in team_words()['Teammates'] + list(team_words()['Instead'].values()) if t['Name'] == who['name']), None) or []
        return ([who['bark']] + more)[self.mi % (len(more) + 1)]

    def _is_you(self, v):
        return bool(self.team) and v is self.team[0]

    def _settle(self):
        """Choices that remember an earlier mission: with Met, the first words are for players who did it, and Else for everybody else."""
        for sc in self.mission['Scenes'].values():
            for ch in sc.get('Choices', []):
                if ch.get('Met') and ch['Met'] not in self.ever:
                    ch.update(ch['Else'])

    # ---- a Smile rolls one d20 again, once a scene (Gandor's core rules, 5)
    def _offer_smile(self, r, b, dc, adv, what, out):
        """A d20 has failed. True: the Smile is spent and it goes again. Nobody is asked where it could change nothing."""
        me = self.team[0] if self.team else None
        if self.smiles is None or not me or me['smiles'] < 1 or me.get('retired') or self.screen not in ('scene', 'fight') or (self.scene, 'smile') in self.done:
            return False
        need = max(1, dc - b)
        if need > 20:
            return False
        if not self.smiles:
            p = (21 - need) / 20.0
            p = 1 - (1 - p) ** 2 if adv > 0 else p * p if adv < 0 else p
            raise rules.SmileWanted(list(out), {'who': what, 'need': need, 'pct': int(round(100 * p)), 'dice': 2 if adv else 1})
        yes, self.smiles = self.smiles[0], None                          # one word to a card
        if yes:
            me['smiles'] -= 1
            self.done.add((self.scene, 'smile'))
            out.append(orders_book()['Smile']['Spent'].format(n=me['smiles']))
        return yes

    # ---- 0.4.9: your Club's gift, and the Quirk that is a question
    @staticmethod
    def _gift(name):
        if not _GIFTS:
            _GIFTS.update(data('clubs'))
        return _GIFTS.get(name) or {}

    def _gift_on(self, v, sk, in_round=False):
        """The gift you have played, if it helps this die, or None."""
        G = self._gift(self.favour['club']) if self.favour else {}
        if not G or G.get('Scene') and self.favour['scene'] != self.scene:
            return None
        if G['Skills'] and sk not in G['Skills'] or in_round and not G.get('All') and not self._is_you(v):
            return None
        return G

    def _bonus(self, v, sk, in_round=False):
        G = self._gift_on(v, sk, in_round)
        return sheet.skill_bonus(v, sk) + (G['N'] if G and G['Kind'] == 'plus' else 0)

    def _gift_spent(self, G):
        if G and not G.get('Scene'):
            self.favour = None

    def _gift_helps(self, name):
        """Is there a check on the table that this gift would do something for?"""
        if self.favour or not self._gift(name):
            return False
        if self.fight:
            h, G, F, talk = self._hero(), self._gift(name), self.fight['F'], self._talker()
            if talk:                                                # 0.4.13: with it, is whoever would talk then more likely to be heard?
                if G['Kind'] == 'again':
                    return not G['Skills'] or talk[1] in G['Skills']
                self.favour = {'club': name, 'scene': self.scene}
                then, self.favour = self._talker(), None
                if then[4] > talk[4]:
                    return True
            for v, sk in [(h, sheet.best_skill(h, k['skills'])) for k in F.get('Actions', [])] if h else []:
                if (not G['Skills'] or sk in G['Skills']) and not (G['Kind'] == 'two' and self._fight_adv(v, sk) > 0):
                    return True
            return False
        for ch in self._open():
            k = ch['Do'].get('check') or ch['Do'].get('round')
            if not k:
                continue
            all_in, G = bool(ch['Do'].get('round')), self._gift(name)
            who = [v for v in self.up() if G.get('All') or self._is_you(v)] if all_in else [self._actor(k)]
            for v in who:
                sk = sheet.best_skill(v, k['skills'])
                if (not G['Skills'] or sk in G['Skills']) and not (G['Kind'] == 'two' and self._skill_adv(v, sk, all_in) > 0):
                    return True
        return False

    def _gift_said(self, who, in_round=False):
        """The end of a check card's small print, when the gift you have played helps it."""
        G = next((g for g in (self._gift_on(v, sk, in_round) for v, sk in who) if g), None)
        if not G:
            return ''
        if G['Kind'] == 'plus':
            return ' Your Club: %+d%s.' % (G['N'], ' for everyone' if in_round else ', counted in')
        return ' Your Club: %s.' % ('if it fails, it rolls again' if G['Kind'] == 'again' else 'two dice for you') if G['Kind'] == 'again' or in_round else ' Thanks to your Club.'

    def gift_says(self):
        """One short line for the dossier: how your Club's gift stands."""
        me = self.team[0] if self.team else {}
        G = self._gift(me.get('club'))
        if not G or self.screen not in ('orders', 'scene', 'fight'):
            return ''
        if self.favour and (not G.get('Scene') or self.favour['scene'] == self.scene):
            return 'Played: it helps the next check it fits.' if not G.get('Scene') else 'Played: it helps in this scene.'
        n = self._gifts_left(me)
        if self._lying_low(me):
            return 'Lying low. No gift this mission.'
        return 'Ready, twice this mission.' if n == 2 else 'Ready, once this mission.' if n else 'Used this mission.'

    @staticmethod
    def _review_label(me, extra):
        more = me.get('reviews', 0)
        if extra:
            return 'Ask SUNNY for a bolstered Review (spend %d Smiles; d20 + %d vs 10: up a star).' % (rules.REVIEW_SMILES + extra, extra + more)
        return 'Ask SUNNY for a standard Review (spend 5 Smiles; %s: up a star; keep %d).' % (
            'd20 + %d vs 10' % more if more else 'd20 of 10 or more', me['smiles'] - rules.REVIEW_SMILES)

    # ---- 0.4.10: what your Club asks of you, and being found out (Gandor 12-23 01:36)
    @staticmethod
    def _asks():
        if not _ASKS:
            _ASKS.update(data('asks'))
        return _ASKS

    def _lying_low(self, me):
        """Your Club lies low in this mission. 0.4.11 (NetRunner 12-23 03:08): found out again while it did, the number moved on to the next mission,
        and the gift came back in this one."""
        return me.get('club_hush') == self.mi or 'club-low' in self.flags

    def _gifts_left(self, me):
        """How often your Club's gift can still be played in this mission: once, twice when you have done what it asks, never when it lies low."""
        if self._lying_low(me):
            return 0
        return 1 + ('club-asked' in self.flags) - (not self._feat_avail(me, 'club')) - (not self._feat_avail(me, 'club2'))

    def _by_mission(self, of, k):
        """0.4.16 (by hand): \"holding out lunch to a wall\", word for word, two missions running. Another line in each mission, and no die."""
        L = [of[k]] + of.get(k + 's', [])
        return L[self.mi % len(L)]

    def _club_asks(self):
        """The card of what your Club asks, as one of the choices of the scene it can be done in, or None."""
        A, me = self._asks(), self.team[0] if self.team else {}
        C, m = A['Clubs'].get(me.get('club')), 'M%d' % (self.mi + 1)
        if not C or m not in C or self.aside() or self.scene != A['Scenes'][m] or me not in self.up():
            return None
        return {'Id': 'asks', 'Text': C[m]['Text'], 'Once': True, 'Secret': True, 'Club': True,
                'Do': {'check': {'skills': C[m].get('Skills') or C['Skills'], 'dc': A['DC'][self.here()['Zone']], 'me': True}, 'club': True, 'flag': 'club-tried', 'flag_pass': 'club-asked'},
                'Pass': C[m]['Pass'], 'Fail': self._by_mission(C, 'Fail')}

    def asks_says(self):
        """One short line for the file: how what your Club asks stands in this mission."""
        A, me, m = self._asks(), self.team[0] if self.team else {}, 'M%d' % (self.mi + 1)
        if me.get('club') not in A['Clubs'] or m not in A['Scenes'] or self.aside() or self.screen not in ('scene', 'fight', 'debrief'):
            return ''
        if 'club-asked' in self.flags:
            return 'Done this mission.'
        if 'club-tried' in self.flags:
            return 'Not this mission.'
        if self.screen == 'debrief':                             # 0.4.12 (by hand): it said "It did not come off" of a thing I never did
            return 'The chance has gone by.'
        if self.screen == 'scene' and self.scene == A['Scenes'][m]:
            return 'There is a card for it here.'
        return 'Not yet. Keep an eye open.' if 'been-' + A['Scenes'][m] not in self.flags else 'The chance has gone by.'

    def _club_heard(self, ok, out):
        """After the card: the Club is pleased, or somebody has seen what you are."""
        A, me = self._asks(), self.team[0]
        if ok:
            me['club_did'] = me.get('club_did', 0) + 1
            out.append(A['DoneLow'] if self._lying_low(me) else self._by_mission(A, 'Done'))
            out += self._award_smile(me, 1, A['Smile'])
        elif self.short >= FOUND_BY:
            out[-1] = self._by_mission(A['Clubs'][me['club']], 'Found')                    # in place of "not today"
            if me.get('quirk') == 'Forgettable Face' and me.get('quirk_uses', 0) == 0:
                _, ql = rules.quirk_use(me, self.dice)
                out += ql + [A['Forgot']]
                return
            out += rules.frown(me, 1, self.style, 'a Club, of which there are none')
            if self._lying_low(me):
                self.flags.add('club-low')                           # 0.4.11: and this mission stays as it was
            if self.mi + 1 < len(self.missions):
                me['club_hush'] = self.mi + 1
                out.append(A['Hush'])
                if not me.get('wellness'):                           # 0.4.21, Gandor 12-28 15:46: under five Frowns too, and one visit a mission at most
                    me['wellness'] = True
                    out.append(data('visits')['Heard'].format(name=me['name']))

    def _open(self):
        """The scene's choices that can be played now."""
        return [ch for ch in self.choices() if not (ch.get('Once') and (self.scene, ch['Id']) in self.done or self._tried_out(ch) or self._told_no(ch)) and self._ok_if(ch)]

    def _told_no(self, ch):
        """Your second opinion said no, and you listened: the card waits until something else has been done here, and never for the way out."""
        def no(c):
            return (self.scene, 'told no ' + c['Id']) in self.done
        return no(ch) and any(not no(c) and not (c['Do'].get('go') and not c['Do'].get('check')) and self._ok_if(c) and not self._tried_out(c) and not (c.get('Once') and (self.scene, c['Id']) in self.done) for c in self.choices())

    def _can_ask(self, cmd):
        return self.screen == 'scene' and cmd.startswith('pick ') and any(
            cmd == 'pick ' + ch['Id'] and not ch.get('Club') and (ch['Do'].get('check') or ch['Do'].get('round')) for ch in self._open())      # 0.4.11, Gandor: nobody is asked for an opinion on what a Club wants

    def _yours(self):
        """The cards that are yours and nobody else's: your Club's gift, and a second opinion."""
        me, o = self.team[0], self._class_cards() if self.screen == 'scene' else []      # in a fight they stand with the other things a class can do
        if me not in self.up() or self.screen not in ('scene', 'fight'):
            return o
        if me.get('club') and self._gifts_left(me) > 0 and self._gift_helps(me['club']):
            G = self._gift(me['club'])
            o.append(self._make_card('club', G['Card'], 'CLUB-1', 'Club', G['Title'], me['name'], 'Once More' if not self._feat_avail(me, 'club') else 'Once a Mission' if self._gifts_left(me) == 1 else 'Twice This Mission', _cap(G['Gives']) + '.', G['Card']))
        if self.screen == 'scene' and me.get('quirk') == 'Second Opinion' and not me.get('quirk_uses') and not self.opinion:
            opn = [c for c in self._open() if not c.get('Club')]
            if len(opn) > 1 and any(c['Do'].get('check') or c['Do'].get('round') for c in opn):
                G = self._gift('Opinion')
                o.append(self._make_card('opinion', G['Card'], 'QUIRK-4', 'Quirk', G['Title'], me['name'], 'Free Once', G['Detail'], G['Card']))
        # last of all (NetRunner, 0.4.13)
        if self.screen == 'scene' and (self.mine or (self.scene, 'hand') not in self.done and any(self._others(c) for c in self._open())):
            S, n = orders_book()['Hand'], 'Down' if self.mine else 'Up'
            o.append(self._make_card('hand ' + n.lower(), S[n], 'HAND-0%d' % (1 + self.mine), 'Choice', S[n + 'Title'], me['name'], 'Free' if self.mine else 'Once a Scene', S[n + 'Detail'], S[n + 'Body']))
        return o

    def _others(self, ch):
        """One of the four rolls this card, and it would not be you."""
        k = ch['Do'].get('check')
        return bool(k) and not k.get('me') and not ch.get('Secret') and self._best(k) is not self.team[0]

    def _go_odds(self, ch):
        """How likely the card is, in percent, when you roll it: both its checks, if it has two (the best of you still rolls the second)."""
        d, me, p = ch['Do'], self.team[0], 1.0
        for k, v in ((d['check'], me), (d.get('then'), None)):
            if k:
                v = v or self._best(k)
                sk = sheet.best_skill(v, k['skills'])
                p *= 1.0 if self._sure(v, sk) else _odds(k['dc'] - self._bonus(v, sk), self._skill_adv(v, sk)) / 100.0
        return int(round(100 * p))

    def _brave(self, ch):
        """0.4.14 (Gandor 12-23 10:02): going yourself is worth a Smile only when your chance is no better than even. (Under even, as ruled, gave whoever
        always goes 3.50 stars; this gives 3.79, and Gandor asked for 3.6 to 3.8.)"""
        return self._go_odds(ch) <= 50

    def _hold_cards(self):
        if not self.hold['what'].get('opinion'):
            return self._smile_cards()
        G, me, ok = self._gift('Opinion'), self.team[0], self.hold['what']['ok']
        o = [self._make_card('opinion go', G['Go'], 'QUIRK-4A', 'Quirk', G['GoTitle'], me['name'], 'Yes' if ok else 'No', G['GoYes' if ok else 'GoNo'], '%s: %s.' % (G['Go'].rstrip('.'), self.hold['what']['about'][:1].lower() + self.hold['what']['about'][1:])),
             self._make_card('opinion stop', G['Stop'], 'QUIRK-4B', 'Quirk', G['StopTitle'], me['name'], 'Free', G['StopDetail'], G['Stop'])]
        return o if ok else o[::-1]                                      # the wiser one first

    def _smile_cards(self):
        S, h, me = orders_book()['Smile'], self.hold['what'], self.team[0]
        need = 'You need a 20.' if h['need'] == 20 else 'Any number will do.' if h['need'] == 1 else 'You need %d or more.' % h['need']
        return [self._make_card('smile no', S['No'], 'SMILE-00', 'Choice', S['NoTitle'], me['name'], 'Free', S['NoDetail'], S['NoBody']),      # first, so that a quick Enter costs nothing
                self._make_card('smile yes', S['Yes'], 'SMILE-01', 'Choice', S['YesTitle'], me['name'], '1 Smile',
                                '%s%s That is %d%%. You keep %d Smile%s.' % ('Two dice again. ' if h['dice'] == 2 else '', need, h['pct'], me['smiles'] - 1, '' if me['smiles'] == 2 else 's'),
                                S['YesBody'])]

    def options(self):
        W = data('welcome')
        if self.hold:
            return [(c['label'], c['cmd']) for c in self._hold_cards()]
        s = self.screen
        if s == 'welcome':
            return [('Ring the bell.', 'ring')]
        if s == 'style':
            return [(W['Styles'][k], 'style %s' % k) for k in rules.STYLES]
        if s == 'dice':
            return [(W['DiceOwn'], 'dice own'), (W['DiceSunny'], 'dice sunny')]
        if s == 'name':
            return [('(type your name)', 'name ?')]
        if s == 'class':
            return [('%s (hit die d%d; saves %s). %s' % (c['Name'], c['HitDie'], ', '.join(c['Saves']), does(c['Name'], 1)), 'class %s' % c['Name'])
                    for c in sheet.book()['Classes']]
        if s == 'scores':
            left = [v for v in rules.STANDARD_ARRAY if v not in self.form['placed'].values()]
            nxt = left[0]
            return [('Lay them out the usual way for %s' % _a(self.form['class']), 'score auto')] + \
                   [('Put %d in %s' % (nxt, a), 'score %s %d' % (a, nxt)) for a in ORDER if a not in self.form['placed']]
        if s == 'skills':
            cls = sheet.klass(self.form['class'])
            return [('%s (%s)' % (sheet.shown(k), sheet.book()['Skills'].get(k, '?')), 'skill %s' % k) for k in cls['Skills'] if k not in self.form['skills']]
        if s == 'sign':
            return [('Sign the form.', 'sign'), ('Ask for a fresh form.', 'fresh')]
        if s == 'envelope':
            return [('Open the plain envelope.', 'envelope')]
        if s == 'orders':
            return [('Go down to the briefing room on level 38.', 'begin')]
        if s == 'scene':
            return self._scene_options()
        if s == 'fight':
            return self._fight_options()
        if s == 'debrief':
            if 'order-said' not in self.flags:
                return [('Say you did it.', 'order done'), ('Say you did not.', 'order not')]
            if self.report:
                return [(c['label'], c['cmd']) for c in self._report_cards()]
            if self.deck_view:
                return [(c['label'], c['cmd']) for c in self._deck_cards_options() if c['playable']]
            me = self.team[0]
            rv = []
            if me['smiles'] >= rules.REVIEW_SMILES and 'reviewed' not in self.flags and me['stars'] < rules.STAR_MAX:
                rv.append((self._review_label(me, 0), 'review 5'))
                for extra in range(1, me['smiles'] - rules.REVIEW_SMILES + 1):
                    sp = rules.REVIEW_SMILES + extra
                    rv.append((self._review_label(me, extra), 'review %d' % sp))
            rv += [(c['label'], c['cmd']) for c in self._file_cards()]
            pend = self.pending_commendation_stars(me)
            if pend:
                rv.append(('Commendation Deck: swap in a card (%d-Star tier ready).' % pend[0], 'commend'))
            for A in self.offers():
                rv.append(('%s: %s. %s' % ('Side story' if A['Id'][0] == 'S' else 'Odd job', A['Title'], A['Summary']), 'aside %s' % A['Id']))
            com_u = len(me.get('commendations') or [])
            cards_opt = ('Open your Volunteer card pool (%d/10 class cards unlocked, %d %s).' % (
                len(self.unlocked_deck(me)), com_u, 'Commendation' if com_u == 1 else 'Commendations'), 'cards')
            if self.mi + 1 < len(self.missions):
                nxt = data(self.missions[self.mi + 1])
                return rv + [('Next: Mission %d, %s.' % (self.mi + 2, nxt['Title']), 'next'), ('Go home. (Stop here for today.)', 'end'), cards_opt]
            return rv + [('Go home. (The end of the missions so far.)', 'end'), cards_opt]
        if s == 'over' and self.gone:
            return [('Go back to the desk on level 39.', 'end')]
        return []

    def act(self, cmd):
        """Play a card. Where a roll of it failed and a Smile could roll it again, the card waits (hold) and the next two cards ask."""
        if self.hold and self.hold['what'].get('opinion'):
            if cmd not in ('opinion go', 'opinion stop'):
                return ['Somebody is still waiting to hear whether you will do it.']
            h, self.hold, self.opinion, asked = self.hold, None, False, self.dice.asking
            if cmd == 'opinion stop':
                self.done.add((self.scene, 'told no ' + h['cmd'][5:]))
                self.dice.r.random()                                     # the die that was thrown for the answer is spent
                self.log.append('> ' + self._gift('Opinion')['Stop'])
                return ['> ' + self._gift('Opinion')['Stop']]
            self.dice.given, self.dice.asking = list(h['given']) + list(self.dice.given), asked or bool(h['given'])
            try:
                return self.act(h['cmd'])
            finally:
                if not asked:
                    self.dice.asking, self.dice.given = False, []
        if self.opinion and self._can_ask(cmd):
            t = copy.deepcopy(self)
            t.smiles, t.asks_smiles, t.opinion, t.went = None, False, False, None
            t._act(cmd)
            G, ok = self._gift('Opinion'), t.went is not False
            about = next(ch['Text'] for ch in self.choices() if cmd == 'pick ' + ch['Id']).strip().rstrip('.')
            lines = [G['Yes' if ok else 'No'].format(what=about)]
            self.hold = {'cmd': cmd, 'given': list(self.dice.given), 'lines': lines, 'what': {'opinion': True, 'ok': ok, 'about': about}}
            self.log += lines
            return lines
        if self.hold:
            if cmd not in ('smile yes', 'smile no'):
                return ['SUNNY is still waiting to hear about the Smile.']
            h, self.hold, asked = self.hold, None, self.dice.asking
            self.dice.given = list(h['given']) + (list(self.dice.given) if asked else [None] * 8)
            self.dice.asking = asked or bool(h['given'])
            self.smiles = [cmd == 'smile yes']
            try:
                out = self._act(h['cmd'])
            except rules.RollWanted:
                self.hold = h                                            # (only ever on a copy: wants() asks for the die by name)
                raise
            finally:
                self.smiles = None
                if not asked:
                    self.dice.asking, self.dice.given = False, []
            n = len(h['lines'])
            return out[n:] if out[:n] == h['lines'] else out             # what was read before the question is not read twice
        if self.asks_smiles and cmd.startswith(('pick ', 'fight ')):
            t = copy.deepcopy(self)
            t.smiles, t.asks_smiles = [], False
            try:
                t._act(cmd)
            except rules.SmileWanted as s:
                lines = self._vary(s.lines, keep=False)                  # the same words as when the card is played out, below
                self.hold = {'cmd': cmd, 'given': list(self.dice.given), 'lines': lines, 'what': s.what}
                return list(lines)
        return self._act(cmd)

    def _act(self, cmd):
        out, was_at = [], self.scene
        verb, _, rest = cmd.partition(' ')
        if verb in ('accuse', 'mend', 'answer', 'commend', 'cards') and cmd not in [c for _, c in self.options()]:      # 0.4.8 (NetRunner): the cards kept these to once a debrief, and the rules did not
            return ['That form is not on the desk.']
        W = data('welcome')
        if verb == 'ring':
            out += W['Open'] + [W['Style']]
            self.screen = 'style'
        elif verb == 'style':
            self.style = rest
            out += ['You choose %s.' % rules.STYLE_NAME[rest], W['Dice']]
            self.screen = 'dice'
        elif verb == 'dice':
            self.own_dice = rest == 'own'
            out += [W['Form'], 'Box 1: your name.']
            self.screen = 'name'
        elif verb == 'name':
            nm = rest.strip() or 'Volunteer'
            self.form = {'name': nm, 'placed': {}, 'skills': []}
            out += ['%s.' % nm, W['Name'], 'Box 2: your public class.']
            self.screen = 'class'
        elif verb == 'class':
            self.form['class'] = rest
            out += ['%s.' % rest, W['Class'], 'Box 3: your six abilities. The standard array: %s.' % ', '.join(map(str, rules.STANDARD_ARRAY))]
            self.screen = 'scores'
        elif verb == 'score':
            if rest == 'auto':
                self.form['placed'] = dict(zip(sheet.best_order(sheet.klass(self.form['class'])), rules.STANDARD_ARRAY))
            else:
                a, v = rest.split()
                self.form['placed'][a] = int(v)
            if len(self.form['placed']) == 6:
                p = self.form['placed']
                hi, lo = max(p, key=p.get), min(p, key=p.get)
                out.append('SUNNY admires your %s (%d), warmly, and your %s (%d), more warmly.' % (hi, p[hi], lo, p[lo]))
                out.append('Box 4: two skills your class knows.')
                self.screen = 'skills'
        elif verb == 'skill':
            self.form['skills'].append(rest)
            if len(self.form['skills']) == 2:
                out += ['Box 5: your stars. ' + W['Stars'], 'Box 6: your Spares. ' + W['Spares'], 'Box 7: ' + W['Sign']]
                self.screen = 'sign'
        elif verb == 'fresh':                                      # 0.4.9 (by hand): a slip of the pen in Box 4 could not be put right
            self.form.update(placed={}, skills=[])
            self.form.pop('class', None)
            out += [W['Fresh'], 'Box 2: your public class.']
            self.screen = 'class'
        elif verb == 'sign':
            me = sheet.make(self.form['name'], self.form['class'], self.form['placed'], self.form['skills'])
            me['player'] = True
            self.team = [me]
            T = team_words()
            for t in mates(me['class']):
                v = sheet.make(t['Name'], t['Class'])
                v['bark'] = t.get('Bark')
                self.team.append(v)
            for v in self.team:
                self._sync_unlocked_cards(v)
            out += [W['Close'], T['IssuedLead']] + [t['Issued'] for t in mates(me['class'])] + [W['Envelope']]
            self.screen = 'envelope'
        elif verb == 'envelope':
            B = sheet.book()
            qs, cs = list(B['Quirks']), list(B['Clubs'])
            for v in self.team:
                v['quirk'] = qs.pop(self.dice.d(len(qs), 'deal a Quirk') - 1)['Name']
                v['club'] = cs.pop(self.dice.d(len(cs), 'deal a Club') - 1)['Name']
            me = self.team[0]
            q = next(x for x in B['Quirks'] if x['Name'] == me['quirk'])
            c = next(x for x in B['Clubs'] if x['Name'] == me['club'])
            out += ['Your Quirk: %s: %s (%s)' % (q['Name'], quirk_rule(q['Name']), 'Always on. To show it openly is free once a mission, and after that anyone who could see it may report it.' if q['Name'] in ALWAYS_ON else 'Free once a mission. After that, anyone who could see it may report it.'),
                    'Your Club: %s (%s). It gives: %s. It will ask you to %s. You are found out by %s.' % (c['Name'], c['Hobby'], self._gift(c['Name'])['Gives'], c['Asks'], c['FoundBy'])]
            out += self.deal_order()
            self.screen = 'orders'
        elif verb == 'begin':
            out += self.goto('s1')
        elif verb == 'club':
            me = self.team[0]
            if cmd not in [c['cmd'] for c in self._yours()]:
                return ['That card is not in your hand.']
            self._use_feat(me, 'club' if self._feat_avail(me, 'club') else 'club2')
            self.favour = {'club': me['club'], 'scene': self.scene}
            out += ['> ' + self._gift(me['club'])['Card'], self._gift(me['club'])['Do']]
        elif verb == 'precedent':
            if cmd not in [c['cmd'] for c in self._yours()]:
                return ['That card is not in your hand.']
            C, v = data('class_cards')['Precedent'], next(x for x in self.up() if x['class'] == 'Archivist' and self._feat_avail(x, 'precedent'))
            self._use_feat(v, 'precedent')
            self.done.add((self.scene, 'cited'))
            said = self._precedent()
            out += ['> ' + C['Card'], C['Do'].format(who=v['name'])]
            by = {}                                                  # one line for all that come to the same
            for ch in self._open():
                if ch['Id'] in said:
                    by.setdefault(' '.join(_cap(x) if i else x for i, x in enumerate(said[ch['Id']])), []).append('"%s"' % re.sub(r' \([^)]*\)$', '', ch['Text'].strip().rstrip('.')))
            out += ['%s: %s' % (' and '.join([', '.join(L[:-1]), L[-1]] if len(L) > 1 else L), what) for what, L in by.items()]
        elif verb == 'opinion':
            if cmd not in [c['cmd'] for c in self._yours()]:
                return ['That card is not in your hand.']
            _, ql = rules.quirk_use(self.team[0], self.dice)
            self.opinion = True
            out += ['> ' + self._gift('Opinion')['Card'], self._gift('Opinion')['Do']] + ql
        elif verb == 'hand':                                        # 0.4.13, Gandor 12-23 09:22
            if cmd not in [c['cmd'] for c in self._yours()]:
                return ['That card is not in your hand.']
            S, self.mine = orders_book()['Hand'], rest == 'up'
            n = self.heard.get('hand up', 0)                            # 0.4.14: it went by the mission and the scene, and said one line twice running
            self.heard['hand up'] = n + self.mine
            out += ['> ' + S['Up' if self.mine else 'Down'], S['UpDo'][n % len(S['UpDo'])] if self.mine else S['DownDo']]
        elif verb == 'pick':
            out += self._pick(rest)
        elif verb == 'fight':
            out += self._fight_act(rest)
        elif verb == 'order':
            self.flags.add('order-said')
            me = self.team[0]
            D = team_words()['Debrief']
            if rest == 'done':
                out += self._award_smile(me, 1, 'a secret order done')
                out.append(self._not_again('SayDone', D['SayDone']))
                if not self.order_done():
                    me['lied'] = True                           # Gandor's core rules, 7.3
            else:
                out.append(self._not_again('SayNotDone', D['SayNotDone']))
            self._somebody_reports(out)
            if not self.report:
                self._after_the_order(out)
        elif verb == 'answer':
            self._answered(rest, out)
            self._after_the_order(out)
        elif verb == 'accuse':
            self._you_report(rest, out)
        elif verb == 'mend':
            me = self.team[0]
            me['smiles'], me['frowns'] = me['smiles'] - 2, me['frowns'] - 1
            out += [orders_book()['Debrief']['Mend'], '%s: Smiles %d, Frowns %d.' % (me['name'], me['smiles'], me['frowns'])]
        elif verb == 'review':
            self.flags.add('reviewed')
            me = self.team[0]
            spend = int(rest) if rest.strip().isdigit() else rules.REVIEW_SMILES
            spend = max(rules.REVIEW_SMILES, min(me['smiles'], spend))
            out.append('SUNNY opens a file with your name on it. It is thicker than you expected.')
            out += rules.review(me, self.dice, spend, yours=True)
            self._sync_unlocked_cards(me, out)
        elif verb == 'commend':
            me = self.team[0]
            if not rest:
                self.deck_view = 'commend'
                pend = self.pending_commendation_stars(me)
                out.append('SUNNY opens the Shared Commendation Deck folder (%d-Star swap ready).' % pend[0])
                out.append(DEALT)
            elif rest == 'skip':
                self.deck_view = None
                out.append('You close the Commendation Deck folder for now.')
            elif rest == 'keep':
                self.deck_view = 'commend'
                out.append('You keep all of yours, for now.')
            elif rest.startswith('pick ') and len(self._to_give(me)) > 1:      # 0.4.20 (by hand): it took the newest and best card out of my folder, and never asked
                self.deck_view = 'give:' + rest[5:].strip()
                out.append('%s goes into your folder. One of yours comes out of it. Which one?' % ability_card_by_id(rest[5:].strip())['name'])
            elif rest.startswith(('pick ', 'give ')):
                cid = self.deck_view[5:] if rest.startswith('give ') else rest[5:].strip()
                card = ability_card_by_id(cid)
                pend = self.pending_commendation_stars(me)
                st_slot = pend[0]
                self._sync_unlocked_cards(me)
                me['comm_swapped_stars'].append(st_slot)
                me['commendations'].append(cid)
                avail_swap = self._to_give(me)
                if avail_swap:
                    out_id = rest[5:].strip() if rest.startswith('give ') else avail_swap[-1]
                    me['swapped_cards'].append(out_id)
                    out_card = ability_card_by_id(out_id)
                    replaced = out_card['name'] if out_card else out_id
                else:
                    replaced = 'a base deck slot'
                self.deck_view = None
                out += [
                    '%s swaps the card %s for the Commendation card %s (%d Stars, Init %02d%s).' % (
                        me['name'], replaced, card['name'], card['star'], card['init'], ', LOST' if card['lost'] else ''),
                    'In a fight here: %s' % says(cid, me),
                    'Top: %s' % card['top_text'],
                    'Bottom: %s' % card['bottom_text'],
                    'SUNNY notes: %s' % card['sunny_note'],
                ]
        elif verb == 'cards':
            me = self.team[0]
            if not rest:
                self.deck_view = 'cards'
                com_u = len(me.get('commendations') or [])
                out.append('You open your %s card folder (%d/10 expansion class cards unlocked, %d %s swapped in).' % (
                    me['class'], len(self.unlocked_deck(me)), com_u, 'Commendation' if com_u == 1 else 'Commendations'))
                out.append(DEALT)
            elif rest == 'close':
                self.deck_view = None
                out.append('You put the card folder back on the table.')
            elif rest.startswith('show '):
                cid = rest[5:].strip()
                card = ability_card_by_id(cid)
                self.deck_view = None
                if card:
                    out += [
                        '%s (%s, Init %02d%s):' % (
                            card['name'], card['unlock'], card['init'], ', LOST' if card['lost'] else ''),
                        'In a fight here: %s' % says(cid, me),
                        'Top: %s' % card['top_text'],
                        'Bottom: %s' % card['bottom_text'],
                        'SUNNY notes: %s' % card['sunny_note'],
                    ]
        elif verb == 'aside':
            out += self._aside_begin(rest)
        elif verb == 'next':
            self.deck_view = None
            out += self.next_mission()
        elif verb == 'end':
            self.deck_view = None
            self.screen = 'over'
        out = self._vary(self._sunny_rolled_too(out, was_at))
        self.log += out
        return out

    def _next_try(self, dc):
        """The rule in full, twice a campaign; after that the number."""
        n = self.heard['one try'] = self.heard.get('one try', 0) + 1
        return '(One try a round, for all of you. In the next round it is DC %d.)' % dc if n < 3 else '(In the next round it is DC %d.)' % dc

    def _it_went(self, ch, b):
        """What a check that everybody rolls comes to. 0.4.15 (by hand): the chairman had his biscuit, and reached for it all the same."""
        mine = self.team[0].get('order') or '' if 'order-did' in self.flags else ''
        return next((x[b] for w, x in ch.get('IfOrder', {}).items() if w in mine and b in x), ch[b])

    def _vary(self, out, keep=True):
        """0.4.14 (by hand): a line that a campaign says again is said in other words (data/again.json). A line of the book is never lost: the first time it is itself."""
        L, heard, new = again(), dict(self.heard), []
        for x in out:
            who = next((v for v in self.team if v['name'] in x), None)
            quirk = who and who.get('quirk') or ''
            k = x.replace(who['name'], '{who}') if who else x           # a line with somebody's name in it, and perhaps their Quirk
            k = k.replace(' uses %s.' % quirk, ' uses {quirk}.') if quirk else k
            if k in L:
                n = heard.get(k, 0)
                heard[k] = n + 1
                x = ([k] + L[k])[n % (len(L[k]) + 1)].replace('{who}', who['name'] if who else '').replace('{quirk}', quirk)
            new.append(x)
        if keep:
            self.heard = heard
        return new

    def _sunny_rolled_too(self, out, scene):
        """Own dice, two dice, one of them yours and one SUNNY's: SUNNY says whose was better (Shakespeare, 2026-12-22)."""
        shared, self.dice.shared = self.dice.shared, []
        for said, won in shared[:1]:
            if ('sunny too', scene) in self.done:         # once to a scene: she is proud, not a parrot
                break
            at = next((n for n, m in enumerate(out) if m.startswith('[ROLL]') and ' d20 %s ' % said in m), None)
            if at is not None:
                self.done.add(('sunny too', scene))
                out.insert(at + 1, "SUNNY rolled one too, and SUNNY's was better. You're welcome." if won == 'SUNNY'
                           else 'SUNNY rolled one too. Yours was better. SUNNY is so proud.')
        return out

    def _not_again(self, key, L):
        """One of these lines, by the dice, and none of them twice before all of them have been said (0.4.9, by hand: "I will not ask how" two debriefs running)."""
        n = self.dice.d(len(L), 'SUNNY') - 1
        used = {x for x in self.ever if x.startswith('said:%s:' % key)}
        if len(used) >= len(L):
            self.ever -= used
            used = set()
        while 'said:%s:%d' % (key, n) in used:
            n = (n + 1) % len(L)
        self.ever.add('said:%s:%d' % (key, n))
        return L[n]

    # ---- your secret order, and the debrief's reports (0.4.7: Gandor's core rules, section 7)
    def _order_words(self):
        return orders_book()['M%d' % (self.mi + 1)].get(self.team[0].get('order') or '', {}) if self.team else {}

    def order_done(self):
        return 'order-did' in self.flags or self._order_words().get('Have') in self.flags

    def order_says(self):
        """One short line for the dossier: how your secret order stands."""
        O = self._order_words()
        if self.screen not in ('scene', 'fight', 'debrief') or not O or self.aside() or 'order-said' in self.flags:
            return ''
        if self.order_done():
            return ('You found one.' if O.get('Flag') == 'witness' or 'witness' in self.flags and O.get('Have') == 'witness' else 'Done.') + ' Say so at the debrief.'     # 0.4.13 (by hand): "Report one teammate", and it was Done before anybody had been reported
        if (O['Scene'], 'secret') in self.done:
            return 'Tried, and not done.'
        if self.screen == 'debrief':
            return 'Not done.'
        if O['Scene'] == self.scene and not self._ok_if(O):
            return O['Wait'] + '.'
        if O['Scene'] == self.scene:
            return O.get('Hint') or 'There is a card for it here.'
        return 'Not yet. Keep an eye open.' if 'been-' + O['Scene'] not in self.flags else 'The chance has gone by.'

    def _secret(self):
        """The card of your secret order, as one of the choices of the scene you are in, or None."""
        O = self._order_words()
        if not O.get('Text') or O['Scene'] != self.scene or self.team[0] not in self.up() or O.get('Have') in self.flags:
            return None
        do = {'check': {'skills': O['Skills'], 'dc': O['DC'], 'me': True}, 'flag_pass': 'order-did'}
        for k, f in (('Flag', 'flag_pass2'), ('Frown', 'fail_frown')):
            if O.get(k):
                do[f] = O[k]
        return {'Id': 'secret', 'Text': O['Text'], 'Once': True, 'If': O.get('If'), 'Wait': O.get('Wait'), 'Do': do,
                'Pass': O['Pass'], 'Fail': O['Fail'], 'Secret': True}

    def choices(self):
        """The scene's choices, with your secret order's card before the last of them."""
        o, mine = list(self.here()['Choices']), [x for x in (self._secret(), self._club_asks()) if x]
        return o[:-1] + mine + o[-1:]

    def _actor(self, k):
        """Who rolls: you, for your secret order or with your hand up; otherwise the best of those standing."""
        return self.team[0] if k.get('me') or self.mine and self.team[0] in self.up() else self._best(k)

    def _best(self, k):
        def chance(v):                                          # 0.4.11: two dice count too. "The best" was only the highest bonus, and a Quirk that is always on never got its turn
            sk = sheet.best_skill(v, k['skills'])
            if self._sure(v, sk):
                return 1
            miss = min(19, max(0, k.get('dc', 13) - self._bonus(v, sk) - 1)) / 20.0
            return 1 - miss ** (2 if self._skill_adv(v, sk) else 1)
        return max(self.up(), key=chance)

    def _cause(self, v, why):
        """Something a teammate may have seen, though SUNNY did not."""
        v.setdefault('causes', []).append(why)

    def _vote(self, reporter, reported, need, out):
        """The others vote. 'sticks', 'tie' or 'not': most must agree, and a tie does not stick."""
        D, yes, n = orders_book()['Debrief'], 0, 0
        for v in self.team:
            if v in (reporter, reported) or v.get('retired'):
                continue
            r = self.dice.d(20, '%s votes' % v['name'])
            n, up = n + 1, r >= need
            yes += up
            out.append('[ROLL] %s votes: d20 %d (a hand goes up on %d or more): %s.' % (v['name'], r, need, 'YES' if up else 'NO'))
        return 'sticks' if yes * 2 > n else 'tie' if yes and yes * 2 == n else 'not'

    def _somebody_reports(self, out):
        """One teammate may report you. They are likelier to when you gave them something to see, or reported them before."""
        me, mates = self.team[0], [v for v in self.team[1:] if not v.get('retired')]
        if me.get('retired') or not mates:
            return
        by = mates[self.dice.d(len(mates), 'who puts a hand up') - 1]
        causes = me.get('causes') or []
        need = REPORTED_ON - (REPORTED_CAUSE if causes else 0) - GRUDGE * by.get('grudge', 0)
        last = me.get('lied') and self.mi + 1 >= len(self.missions)      # no lie outlives the last debrief
        if self.dice.d(20, 'a report') < max(2, need) and not last:
            return
        D = orders_book()['Debrief']
        did = [D['Did'][f] for f in sorted(self.flags) if f in D['Did']]                # something you were in this mission, or nothing much at all
        pool = did or D['Silly']
        why = causes[-1] if causes else pool[self.dice.d(len(pool), 'for what') - 1]
        by['grudge'] = 0
        self.report = {'by': self.team.index(by), 'why': why, 'cause': bool(causes)}
        out += ['', D['TheyReport'].format(who=by['name'], me=me['name'], why=why.replace('"', "'")), D['Answer']]

    def _answered(self, how, out):
        D, me, R = orders_book()['Debrief'], self.team[0], self.report
        by, A = self.team[R['by']], D['Answers'][how]
        self.report = None
        out.append('> %s' % A['Text'])
        if how == 'told':
            out.append(D['Told'])
            return
        need = REPORT_ON - (REPORT_CAUSE if R['cause'] else 0)
        if A.get('Skills') and self._check(A['Skills'], rules.DC_BY_ZONE['Damp'], out, me)[0]:
            need += REPORT_ANSWER
            out.append('It helps. A hand goes up on %d or more now, and not on %d.' % (need, need - REPORT_ANSWER))      # 0.4.21 (played): SUCCESS, and then two hands, and nothing said what the answer had been good for
        end = self._vote(by, me, need, out)
        out.append(D[{'sticks': 'Sticks', 'tie': 'Tie', 'not': 'Not'}[end]])
        if end == 'sticks':
            out += rules.frown(me, 1, self.style, R['why']) + self._award_smile(by, 1, 'a report that stuck')
        if me.get('lied'):                                     # 7.3: a Frown the next time anyone reports the liar, for anything
            me['lied'] = False
            out.append(team_words()['Debrief']['LieNoted'])
            out += rules.frown(me, 1, self.style, 'an order that was not quite done')

    def _after_the_order(self, out):
        D, me = team_words()['Debrief'], self.team[0]
        # CLR-15 #2: Issued teammates automatically file a 5-Smile Review (+1 bonus Smile if >=6) when eligible!
        for mate in self.team[1:]:
            if not mate.get('retired') and mate['smiles'] >= rules.REVIEW_SMILES and mate['stars'] < rules.STAR_MAX:
                sp = min(mate['smiles'], rules.REVIEW_SMILES + (1 if mate['smiles'] >= 6 else 0))
                out.append('SUNNY reviews %s\'s file (%d Smiles).' % (mate['name'], sp))
                out += rules.review(mate, self.dice, sp)
                self._sync_unlocked_cards(mate, out)
        out.append('%s %s, %s, %d star%s, Spares %d, Frowns %d, Smiles %d.' % (
            D['Sheet'], me['name'], me['class'], me['stars'], '' if me['stars'] == 1 else 's', me['spares'], me['frowns'], me['smiles']))
        jobs = ['"%s"' % A['Title'] for A in self.offers() if A['Id'][0] == 'J']
        pins = ['a favour somebody needs, "%s"' % A['Title'] for A in self.offers() if A['Id'][0] == 'S'] + (
            ['an odd job, %s' % (' or '.join(jobs) if len(jobs) == 1 else 'either %s' % ' or '.join(jobs))] if jobs else [])
        if pins:
            out.append('Pinned by the door: %s. %s an order.' % (', and '.join(pins), 'Neither is' if pins[1:] else 'It is not'))

    def _said_of(self, v, kind):
        """(what you would report this teammate for, whether it is something real)."""
        D = orders_book()['Debrief']
        if kind == 'bad' and 'witness' in self.flags:               # 0.4.13 (by hand): somebody saw one of them lean on a wall, and I reported a lift button
            return D['Leaned'], True
        if kind == 'bad' and v.get('causes'):
            return v['causes'][-1], True
        if kind == 'bad' and v.get('spares_used'):
            return D['SpareUsed'], True
        if kind == 'bad' and v.get('quirk_uses'):
            return D['QuirkUsed'], True
        B = D['Good' if kind == 'good' else 'Bad']
        L = B.get(v['class'], B['*'])
        return L[self.mi % len(L)], False

    def _you_report(self, rest, out):
        if not rest:
            self.report = {'mine': True}
            out.append('You put a hand up. Everybody looks at you, and then at each other.')
            return
        self.report = None
        if rest == 'none':
            out.append('You take the hand down again. SUNNY writes down that it was up.')
            return
        D, me = orders_book()['Debrief'], self.team[0]
        kind, n = rest.split()
        v = self.team[int(n)]
        why, real = self._said_of(v, kind)
        self.flags.add('reported')
        out.append(D['YouKind' if kind == 'good' else 'YouReport'].format(who=v['name'], why=why.replace('"', "'")))
        need = 2 if kind == 'bad' and 'witness' in self.flags else REPORT_ON - (REPORT_CAUSE if real else 0)
        end = self._vote(me, v, need, out)
        out.append(D[{'sticks': 'Sticks', 'tie': 'Tie', 'not': 'Not'}[end]])
        v['grudge'] = max(-1, min(2, v.get('grudge', 0) + (1 if kind == 'bad' else -1)))
        if end == 'sticks':
            out += self._award_smile(v, 1, 'something good, reported') if kind == 'good' else rules.frown(v, 1, self.style, why)
            out += self._award_smile(me, 1, 'a report that stuck')

    def _report_cards(self):
        """The answers when you are reported, or whom you may report."""
        D, me, R = orders_book()['Debrief'], self.team[0], self.report
        if R.get('mine'):
            o = []
            for kind in ('bad', 'good'):
                for i, v in enumerate(self.team):
                    if i and not v.get('retired'):
                        why, real = self._said_of(v, kind)
                        need = 2 if kind == 'bad' and 'witness' in self.flags else REPORT_ON - (REPORT_CAUSE if real else 0)
                        first = v['name'].split(' ')[0]
                        o.append(self._make_card(
                            'accuse %s %d' % (kind, i), 'Report %s for %s.' % (v['name'], why), 'REPORT-%d%s' % (i, kind[0].upper()), 'Debrief',
                            ('Report %s' if kind == 'bad' else 'Report Something Good About %s') % first, me['name'],
                            _cap(self._fr(1, True)) + ' for %s' % first if kind == 'bad' else 'A Smile each',
                            'The others vote; a hand goes up on %d or more, and most must agree. %s remembers it.' % (need, first),
                            '"%s."' % _cap(why)))
            return o + [self._make_card('accuse none', 'Never mind.', 'REPORT-0', 'Debrief', 'Take the Hand Down', me['name'], 'No Report',
                                        'Nobody is reported. You may still change your mind at this debrief.', 'Put the hand down again.')]
        o = []
        for how in ('deny', 'explain', 'told', 'nothing'):
            A = D['Answers'][how]
            if how == 'told' and me['stars'] < 3:
                continue
            need = REPORT_ON - (REPORT_CAUSE if R['cause'] else 0)
            badge, det = 'No Roll', 'Then the others vote; a hand goes up on %d or more, and most must agree.' % need
            if A.get('Skills'):
                sk = sheet.best_skill(me, A['Skills'])
                badge = '%s DC %d' % (_SHORT_SKILL.get(sk, sk), rules.DC_BY_ZONE['Damp'])
                det = 'You roll d20 %+d (%s). If it goes well, a hand goes up on %d or more, not %d.' % (sheet.skill_bonus(me, sk), sk, need + REPORT_ANSWER, need)
            elif how == 'told':
                badge, det = '3 Stars', 'The three-star rule: one Frown a mission may be declined with these words.'
            o.append(self._make_card('answer %s' % how, A['Text'], 'ANSWER-%s' % how[:4].upper(), 'Debrief', A['Title'], me['name'], badge, det, A['Text']))
        return o

    def _file_cards(self):
        """What else a debrief is for: two Smiles take a Frown away, and you may report a teammate once."""
        me, o = self.team[0], []
        if me.get('retired'):
            return o
        if me['smiles'] >= 2 and me['frowns'] >= 1:
            o.append(self._make_card('mend', 'Have a Frown taken off your file (2 Smiles).', 'MEND-01', 'Debrief', 'Have a Frown Taken Off', me['name'], '2 Smiles',
                                     'Spends 2 Smiles (keeps %d): Frowns %d to %d.' % (me['smiles'] - 2, me['frowns'], me['frowns'] - 1),
                                     'Ask SUNNY to take one Frown off your file. It costs two Smiles.'))
        if 'reported' not in self.flags and sum(not v.get('retired') for v in self.team) > 2:
            o.append(self._make_card('accuse', 'Report a teammate, for something bad or something good.', 'REPORT-01', 'Debrief', 'Report a Teammate', me['name'], 'Once a Debrief',
                                     'Choose who and what for. The others vote: if it sticks, a Smile for you, and %s (or a Smile) for them.' % self._fr(1, True),
                                     'Put a hand up, and report one teammate. It may be for something good.'))
        return o

    def deal_order(self):
        me = self.team[0]
        orders = self.mission['Orders']
        me['order'] = orders[self.dice.d(len(orders), 'your secret order') - 1]
        return ['A folded slip, face down: your secret order. "%s"' % me['order']]

    def next_mission(self):
        self.ever |= set('m%d:%s' % (self.mi + 1, f) for f in self.flags)
        self.mi += 1
        self.mission = data(self.missions[self.mi])
        self._settle()
        self.done, self.flags, self.scene = set(), set(), None
        self.favour, self.opinion, self.mine, self.deck_view = None, False, False, None
        ups, shredded = [], 0
        called = [v['name'] for v in self.team if v.get('wellness')]
        new_lv = LEVEL_AT.get(self.mi)
        for v in self.team:
            if new_lv and v['level'] < new_lv:
                k = sheet.klass(v['class'])
                gain = max(1, k['HitDie'] // 2 + 1 + rules.mod(v['scores']['Con']))
                v['level'], v['max_hp'] = new_lv, v['max_hp'] + gain
                feat = does(v['class'], new_lv)
                ups.append('%s reaches level %d: +%d hit points (%d). %s' % (
                    v['name'], new_lv, gain, v['max_hp'], feat))
                self._sync_unlocked_cards(v, ups)
            v['hp'], v['down'], v['quirk_uses'], v['spares_used'] = v['max_hp'], False, 0, 0
            v['temp_hp'] = 0
            v['feat_used'] = []
            shredded += len(v.get('cards_down') or [])
            v['cards_down'] = []
            v['wellness'] = False
            v['causes'] = []
        out = ['', 'MISSION %d: %s' % (self.mi + 1, self.mission['Title'].upper()),
               'A night in the bunks. Everyone is mended, as far as mending goes.' + (
                   ' Then a tea break, and a new copy of %s.' % ('the card that was shredded' if shredded == 1 else 'every card that was shredded') if shredded else '')] + ups       # 0.4.21, in Shakespeare's words of 12-28
        out[2:3] = out[2:3] + self._echoes()
        out += self.deal_order()
        return out + (self._visit(called) or self.goto('s1'))

    # ---- 0.4.21: the Wellness visit that was scheduled (Gandor's core rules, 5: "brought into the next mission")
    def _visit(self, called):
        """called: whoever was told that a visit is scheduled. Yours is a page of its own; a teammate's is a line. [] when the mission just begins."""
        X, me = data('visits'), self.team[0]
        if me['name'] in called and not me.get('retired'):
            nxt = next((k for k in visits() if k not in self.ever), None)
            if nxt:
                self.ever.add(nxt)
                return ['', visits()[nxt]['Title'].upper()] + self.goto(nxt + '.s1')
            return [X['LooksIn'][self.mi % len(X['LooksIn'])]] + self.goto('s1')
        mates = [v['name'] for v in self.team[1:] if v['name'] in called and not v.get('retired')]
        return [X['Mates'][self.mi % len(X['Mates'])].format(name=mates[0])] + self.goto('s1') if mates else []

    def _visit_end(self, cid, ok, who, d):
        """What a visit leaves behind, and then the mission."""
        X, out = data('visits'), []
        self.ever.add('%s:%s' % (self.aside()['Id'], cid if ok else 'missed'))
        if ok and d.get('frown_less') and who['frowns']:
            who['frowns'] -= 1
            out.append(X['Less'].format(name=who['name'], n=who['frowns']))
        if ok and d.get('smile_me'):
            out += self._award_smile(who, d['smile_me'], X['Why'])
        if not ok and d.get('book_again') and self.mi + 1 < len(self.missions):      # Gandor 12-28 15:46: whatever your Frowns are then
            who['wellness'] = True
            out.append(X['Again'])
        return out + self.goto('s1')

    def _echoes(self):
        """0.4.11: what you hear in the bunks of your own doings: a line about the mission just done, and one about a story or an odd job. Each is told once."""
        out = []
        for kind, L in data('echoes').items():
            for e in L if kind in ('Mission', 'Between') else []:
                key = 'echo:' + '+'.join(e['If'])
                if key in self.ever or (kind == 'Mission' and not e['If'][0].startswith('m%d:' % self.mi)):
                    continue
                if all((c[4:] not in self.ever) if c.startswith('not ') else (c in self.ever) for c in e['If']):
                    self.ever.add(key)
                    out.append(e['Text'])
                    break
        return out

    def plate_key(self):
        if self.aside():
            return ASIDE_PLATES.get(self.here().get('Zone'), 's1')
        if self.screen in ('scene', 'fight') and self.scene:
            sc = self.mission.get('Plates', {}).get(self.scene, self.scene)
            return self.mission.get('Plate', 's').replace('s', '') + sc if self.mi else sc
        return {'envelope': 'envelope', 'orders': 'envelope', 'debrief': 'debrief', 'over': None}.get(self.screen, 'desk')

    def _eyes(self, sid):
        """0.4.16: what your own class sees in this place, and nobody else does (data/eyes.json). Words only."""
        if self.aside():
            return []
        if not _EYES:
            _EYES.update(data('eyes')['Scenes'])
        c = self.team[0]['class']
        x = _EYES.get('%d %s' % (self.mi + 1, sid), {}).get(c)
        return ['What %s %s sees: %s' % ('an' if c[0] in 'AEIOU' else 'a', c, x)] if x else []

    def goto(self, sid, seen=None):
        if sid == 'end':
            return self._end()
        sc = self.here(sid)
        self.scene, self.mine = sid, False
        self.flags.add('been-' + sid)
        out = ['', sc['Title'].upper()] + sc['Text'] + [t for f, t in sc.get('TextIf', {}).items() if f in self.flags or f in self.ever]      # TextIf: a line for whoever did a thing earlier this mission
        out += self._eyes(sid)
        # Caterer L1 Second Helpings / Tea Ring between scenes
        for cat in self.up():
            if cat['class'] == 'Caterer' and self._feat_avail(cat, 'second_helpings'):
                injured = [x for x in self.up() if x['hp'] < x['max_hp']]
                if injured:
                    self._use_feat(cat, 'second_helpings')
                    got = []
                    for al in injured:
                        hd = sheet.klass(al['class'])['HitDie']
                        heal, was = max(1, self.dice.d(hd, 'Second Helpings')), al['hp']
                        al['hp'] = min(al['max_hp'], al['hp'] + heal)
                        got.append('%s +%d' % (al['name'].split()[0], al['hp'] - was))
                    out.append('Second Helpings: %s sends a warm tin round. Hit points back: %s.' % (cat['name'], ', '.join(got)))      # 0.4.15 (by hand): it said "+HP to injured teammates"
        if sc.get('Reward'):
            out += self._reward(sc, seen)
        if sc.get('Fight'):
            out += self._fight_start(sc['Fight'])
        else:
            self.screen = 'scene'
        return out

    def _ok_if(self, ch):
        cond = ch.get('If')
        if not cond:
            return True
        for c in cond.split(' and '):
            neg = c.startswith('not ')
            f = c[4:] if neg else c
            if ((f in self.flags) if neg else (f not in self.flags)):
                return False
        return True

    def _tried_out(self, ch):
        """0.4.9 (Gandor 12-23 00:19): a free card may be tried once more, and then it is gone for that scene."""
        return bool(ch.get('Tries')) and (self.scene, 'try %d %s' % (ch['Tries'], ch['Id'])) in self.done

    def _tries(self, ch):
        """How often this card has failed here."""
        return sum((self.scene, 'try %d %s' % (i + 1, ch['Id'])) in self.done for i in range(ch.get('Tries') or 0))

    def _scene_options(self):
        sc = self.here()
        o = []
        express_added = False
        for ch in self.choices():
            if ch.get('Once') and (self.scene, ch['Id']) in self.done or self._tried_out(ch) or self._told_no(ch):
                continue
            if not self._ok_if(ch):
                continue
            label = ch['Text']
            d = ch['Do']
            if d.get('check'):
                k = d['check']
                who = self._actor(k)
                sk = sheet.best_skill(who, k['skills'])
                label += ' [%s, %s DC %d]' % (who['name'], sk, k['dc'])
            if d.get('round'):
                k = d['round']
                label += ' [check round, %s, DC %d]' % (' or '.join(k['skills']), k['dc'])
            o.append((label, 'pick %s' % ch['Id']))
            if ch.get('Secret'):                               # yours alone: no feature does it for you
                continue
            # Courier L2 Short Cut: skip one travel check round
            if d.get('round') and any(s in ('Athletics', 'Stealth', 'Survival', 'Queueing') for s in d['round']['skills']):
                for cr in self.up():
                    if cr['class'] == 'Courier' and cr['level'] >= 2 and self._feat_avail(cr, 'short_cut'):
                        o.append(('%s: Short Cut (skip travel check round -> Full success, once a mission)' % cr['name'], 'pick %s__shortcut' % ch['Id']))
                        break
            # Archivist L2 Lost in the Files: auto-pass one Forms/Etiquette check
            if d.get('check') and any(s in ('Forms', 'Etiquette', 'History') for s in d['check']['skills']):
                for ar in self.up():
                    if ar['class'] == 'Archivist' and ar['level'] >= 2 and self._feat_avail(ar, 'lost_in_files'):
                        o.append(('%s: Lost in the Files (produce the right form, one revision out of date, once a mission)' % ar['name'], 'pick %s__files' % ch['Id']))
                        break
            # Lift Attendant L2 Express: auto-pass one lift trip choice (never non-lift options like Ms Thrupp)
            if not express_added and not self.aside() and 'lift' in ch['Text'].lower() and (d.get('check') or d.get('round')):
                for la in self.up():
                    if la['class'] == 'Lift Attendant' and la['level'] >= 2 and self._feat_avail(la, 'express'):
                        o.append(('%s: Express Lift (take a lift one star above grade, once a mission)' % la['name'], 'pick %s__express' % ch['Id']))
                        express_added = True
                        break
        return o + [(c['label'], c['cmd']) for c in self._yours()]

    def up(self):
        return [v for v in self.team if not v['down'] and not v['retired']]

    def _two_why(self, v, sk, in_round=False):
        """What gives them two dice for this skill, here, or ''. 0.4.19 (by hand): the card said "the better of two dice" and never whose doing it was."""
        G = self._gift_on(v, sk, in_round)
        sc_txt = (self.here().get('Title', '') + ' ' + ' '.join(self.here().get('Text', []))).lower()
        if v['class'] == 'Lift Attendant' and re.search(r'\b(lifts?|stair\w*|doors?)\b', sc_txt):
            return 'a Lift Attendant, near a lift, a stair or a door'
        if v['class'] == 'Courier' and re.search(r'\bforms?\b', sc_txt) and sk in ('Etiquette', 'Athletics', 'Stealth'):
            return 'a Courier, with a form about'
        if v['class'] == 'Morale Officer' and sk in ('Persuasion', 'Etiquette', 'Performance'):
            return 'a Morale Officer'
        q = v.get('quirk')
        if (q == 'Lift Sense' and re.search(r'\b(lifts?|stair\w*|chutes?)\b', sc_txt) or q == 'Echo' and sk in ('Deception', 'Performance', 'Persuasion')
                or q == 'Too Calm' and sk in ('Etiquette', 'Queueing', 'Stealth')):
            return q
        return "your Club's gift" if G and G['Kind'] == 'two' else ''

    def _skill_adv(self, v, sk, in_round=False):
        return 1 if self._two_why(v, sk, in_round) else 0

    @staticmethod
    def _sure(v, sk):
        """The Quirk that does this without a roll, the first time in a mission, or ''."""
        q = v.get('quirk')
        return q if not v.get('quirk_uses') and (q == 'Quick Hands' and sk == 'Sleight of Hand' or q == 'Paper Sight' and sk in ('Forms', 'Investigation', 'History')) else ''

    def _check(self, skills, dc, out, who=None):
        who = who or self._actor({'skills': skills, 'dc': dc})
        sk = sheet.best_skill(who, skills)
        r = self._roll_for(who, sk, dc, self._skill_adv(who, sk), out)
        self.went = r['ok']
        self.short = 0 if r['ok'] else dc - r['total']                     # by how much it was missed
        return r['ok'], who

    def _roll_for(self, who, sk, dc, adv, out):
        """One check by one of you, in a scene and (0.4.12, Gandor 12-23 06:21) in a fight alike, with all that a class and a Quirk do for it."""
        q = self._sure(who, sk)
        if q:
            _, ql = rules.quirk_use(who, self.dice)
            out += ql + [('Quick Hands: %s succeeds without a roll.' if q == 'Quick Hands' else 'Paper Sight: %s reads every layer of ink on the page.' if _ON_PAPER.search((out or [''])[0]) else
                          'Paper Sight: %s finds that there is something written on it.') % who['name']]
            who['well'] = who.get('well', 0) + 1
            return {'ok': True, 'total': dc}
        b, G = self._bonus(who, sk), self._gift_on(who, sk)
        r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s' % (who['name'], sk), yours=True)
        # Lucky Quirk reroll on failure
        if not r['ok'] and who.get('quirk') == 'Lucky' and who.get('quirk_uses', 0) == 0:
            _, ql = rules.quirk_use(who, self.dice)
            out += ['[ROLL] %s, %s: d20 %s %+d = %d vs DC %d. FAILED.' % (who['name'], sk, rules.said(r), b, r['total'], dc)] + ql
            r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s, the Lucky roll' % (who['name'], sk), yours=True)
        # Archivist L1 Cross-Reference: up to 3x/mission add 1d6 to Int/Wis check after seeing roll
        ab = sheet.book()['Skills'].get(sheet.ALIAS.get(sk, sk), 'Int')
        out.append('[ROLL] %s, %s: d20 %s %+d = %d vs DC %d. %s.' % (
            who['name'], sk, rules.said(r), b, r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
        if G and G['Kind'] == 'again':
            if not r['ok']:
                r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s, again' % (who['name'], sk), yours=True)
                out += [G['Used'], '[ROLL] %s, %s, again: d20 %s %+d = %d vs DC %d. %s.' % (
                    who['name'], sk, rules.said(r), b, r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED')]
                self._gift_spent(G)
        else:
            self._gift_spent(G)
        if not r['ok'] and ab in ('Int', 'Wis'):
            for ar in self.up():
                used_n = sum(1 for k in ar.get('feat_used', []) if k.startswith('xref_'))
                if ar['class'] == 'Archivist' and used_n < 3 and (dc - r['total']) <= 6:
                    self._use_feat(ar, 'xref_%d' % (used_n + 1))
                    d6 = self.dice.d(6, 'Cross-Reference')
                    r['total'] += d6
                    r['ok'] = r['total'] >= dc
                    out.append('[ROLL] %s cites Cross-Reference, and adds a d6: +%d = %d vs DC %d. %s.' % (
                        ar['name'], d6, r['total'], dc, 'SUCCESS after all' if r['ok'] else 'Still short'))
                    break
        if not r['ok'] and self._offer_smile(r, b, dc, adv, '%s, %s' % (who['name'], sk), out):
            r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s, again for a Smile' % (who['name'], sk), yours=True)
            out.append('[ROLL] %s, %s, again: d20 %s %+d = %d vs DC %d. %s.' % (
                who['name'], sk, rules.said(r), b, r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
        who['well'] = who.get('well', 0) + bool(r['ok'])
        return r

    def _round(self, skills, dc, out):
        mine, gave, won = {}, [], []
        def _roll_once(tag=''):
            n_ok, lines = 0, []
            mine.clear()
            won.clear()
            for v in self.up():
                sk = sheet.best_skill(v, skills)
                b, G = self._bonus(v, sk, True), self._gift_on(v, sk, True)
                adv = self._skill_adv(v, sk, True)
                r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s%s' % (v['name'], sk, tag), yours=self._is_you(v))
                if G and (G['Kind'] != 'again' or not r['ok']):
                    gave.append(G)
                if G and G['Kind'] == 'again' and not r['ok'] and len(gave) == 1:
                    lines += ['[ROLL] %s, %s: d20 %s %+d = %d vs DC %d. FAILED.' % (v['name'], sk, rules.said(r), b, r['total'], dc), G['Used']]
                    r = rules.check(self.dice, b, dc, adv=adv, what='%s, %s, again%s' % (v['name'], sk, tag), yours=self._is_you(v))
                n_ok += r['ok']
                won.extend([v] if r['ok'] else [])
                if self._is_you(v):
                    mine.update(ok=r['ok'], b=b, adv=adv, sk=sk)
                lines.append('[ROLL] %s, %s: d20 %s %+d = %d vs DC %d. %s.' % (
                    v['name'], sk, rules.said(r), b, r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
            return n_ok, lines

        n_ok, lines = _roll_once()
        out += lines
        b_res = rules.band(n_ok, len(self.up()))
        # Morale Officer L2 Team Spirit: once a mission reroll a 'Fewer' check round and keep better!
        if b_res == 'Fewer':
            for mo in self.up():
                if mo['class'] == 'Morale Officer' and mo['level'] >= 2 and self._feat_avail(mo, 'team_spirit'):
                    self._use_feat(mo, 'team_spirit')
                    out.append('%s rallies Team Spirit! Rerolling the check round:' % mo['name'])
                    first, was = dict(mine), list(won)
                    n_ok2, lines2 = _roll_once(' (Team Spirit)')
                    out += lines2
                    if n_ok2 <= n_ok:                                   # the first round is the one that is kept
                        mine.clear()
                        mine.update(first)
                        won[:] = was
                    n_ok = max(n_ok, n_ok2)
                    b_res = rules.band(n_ok, len(self.up()))
                    break
        if gave:                                                # after a Team Spirit too: it is still the same check
            self._gift_spent(gave[0])
        # 0.4.8: your own die, where one more success would make it better
        if mine and not mine['ok'] and rules.band(n_ok + 1, len(self.up())) != b_res:
            me = self.team[0]
            if self._offer_smile(None, mine['b'], dc, mine['adv'], '%s, %s' % (me['name'], mine['sk']), out):
                r = rules.check(self.dice, mine['b'], dc, adv=mine['adv'], what='%s, %s, again for a Smile' % (me['name'], mine['sk']), yours=True)
                out.append('[ROLL] %s, %s, again: d20 %s %+d = %d vs DC %d. %s.' % (
                    me['name'], mine['sk'], rules.said(r), mine['b'], r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
                b_res = rules.band(n_ok + r['ok'], len(self.up()))
                won += [me] if r['ok'] else []
        for v in won:
            v['well'] = v.get('well', 0) + 1
        self.went = b_res != 'Fewer'
        return b_res

    def _pick(self, cid):
        feat_mode = None
        if '__' in cid:
            cid, feat_mode = cid.split('__', 1)
        sc = self.here()
        ch = next(c for c in self.choices() if c['Id'] == cid)
        d = ch['Do']
        out = ['> ' + ch['Text']]
        self.done = {x for x in self.done if not (x[0] == self.scene and str(x[1]).startswith('told no '))}      # a moment has passed
        self.done.add((self.scene, cid))
        me = self.lead()
        if d.get('end_side'):
            return out + self._aside_end()

        if feat_mode == 'shortcut':
            cr = next(v for v in self.up() if v['class'] == 'Courier' and v['level'] >= 2 and self._feat_avail(v, 'short_cut'))
            self._use_feat(cr, 'short_cut')
            out.append('Short Cut: %s opens a door with no number on it, and everybody goes through it sideways.' % cr['name'])
            b = 'Full'
            out.append(self._it_went(ch, b))
            if ch.get('Flag', {}).get(b):
                self.flags.add(ch['Flag'][b])
            for k in ('flag', 'flag2'):
                if d.get(k):
                    self.flags.add(d[k])
            if ch.get('Go', {}).get(b):
                out += self.goto(ch['Go'][b])
            elif d.get('go'):
                out += self.goto(d['go'])
            return out

        if feat_mode in ('files', 'express'):
            cls_want = 'Archivist' if feat_mode == 'files' else 'Lift Attendant'
            fkey = 'lost_in_files' if feat_mode == 'files' else 'express'
            who = next(v for v in self.up() if v['class'] == cls_want and v['level'] >= 2 and self._feat_avail(v, fkey))
            self._use_feat(who, fkey)
            out.append(('Lost in the Files: %s has the right form, one revision out of date. It is looked at with great respect.' if feat_mode == 'files' else
                        'Express: %s has a quiet word with the lift. It does not stop once, and it apologises the whole way.') % who['name'])
            if d.get('round'):
                out.append(ch['Full'])
                if ch.get('Flag', {}).get('Full'):
                    self.flags.add(ch['Flag']['Full'])
                if d.get('go'):
                    out += self.goto(d['go'])
                return out
            out.append(ch.get('Pass', ch.get('Say', 'It works.')))
            for k in ('flag_pass', 'flag_pass2', 'flag', 'flag2'):
                if d.get(k):
                    self.flags.add(d[k])
            if d.get('smile_pass'):                             # 0.4.11: the right form settles an odd job too
                out += self._smile_all(d['smile_pass'], self.aside()['Title'])
            if d.get('end_visit'):
                return out + self._visit_end(cid, True, self.team[0], d)
            if d.get('end_job'):
                self.ever -= {x for x in self.ever if x.startswith(self.aside()['Id'] + ':')}
                self.ever.add('%s:%s' % (self.aside()['Id'], cid))
                out += self._aside_end()
            elif d.get('pass_go'):
                out += self.goto(d['pass_go'])
            elif d.get('go'):
                out += self.goto(d['go'])
            return out

        if d.get('check'):
            tries = self._tries(ch)
            if not ch.get('Once') and tries + 1 != ch.get('Tries') and not any(d.get(k) for k in ('go', 'end_job', 'end_visit', 'fail_frown', 'frown_fail')):
                self.smiles = None                              # this card may simply be tried again, so nobody sells you a second try for a Smile
            hand = self.mine and self._others(ch)
            brave = hand and self._brave(ch)
            ok, who = self._check(d['check']['skills'], d['check']['dc'], out, self._actor(d['check']))
            if ok and d.get('then'):
                ok, who = self._check(d['then']['skills'], d['then']['dc'], out)
            out.append(ch['Pass'] if ok else self._missed(ch, cid))
            if hand:                                                # it was yours to try: that is this scene's, however it went
                self.mine = False
                self.done.add((self.scene, 'hand'))
                if ok and brave:
                    out += self._award_smile(self.team[0], 1, orders_book()['Hand']['Why'])
            if d.get('club'):
                self._club_heard(ok, out)
            if not ok and ch.get('Tries'):
                self.done.add((self.scene, 'try %d %s' % (tries + 1, cid)))
                out.append('(You can try that once more.)' if tries + 2 == ch['Tries'] else '(That was your last try here.)')
            if ok and who.get('bark') and ('bark', who['name']) not in self.done:      # 0.4.7: once a mission each; by the third time it was a tic
                self.done.add(('bark', who['name']))
                out.append(self._bark(who))
            # Always apply unconditional attempt flags (fixes Mission 5 tried-penny / tried-crane / tried-chair!)
            for k in ('flag', 'flag2'):
                if d.get(k):
                    self.flags.add(d[k])
            if ok:
                for k in ('flag_pass', 'flag_pass2'):
                    if d.get(k):
                        self.flags.add(d[k])
                if d.get('unflag_pass'):
                    self.flags.discard(d['unflag_pass'])
                for f, line in (ch.get('SayIf') or {}).items():
                    if f in self.flags:
                        out.append(line)
                if d.get('fail_frown'):                         # it went well, and a teammate was standing next to you
                    self._cause(who, d['fail_frown'].replace(', seen', ''))
            elif d.get('fail_frown'):
                if who.get('quirk') == 'Forgettable Face' and who.get('quirk_uses', 0) == 0:
                    _, ql = rules.quirk_use(who, self.dice)
                    out += ql + ['Forgettable Face: whoever saw %s forgets they were there.' % who['name']]
                else:
                    out += rules.frown(who, 1, self.style, d['fail_frown'])
            if ok and d.get('smile_pass'):                      # an odd job: a Smile for everybody, a Frown for the one who did it
                out += self._smile_all(d['smile_pass'], self.aside()['Title'])
            if not ok and d.get('frown_fail'):
                out += rules.frown(who, d['frown_fail'], self.style, self.aside()['Title'])
            if d.get('end_visit'):
                return out + self._visit_end(cid, ok, who, d)
            if d.get('end_job'):
                self.ever -= {x for x in self.ever if x.startswith(self.aside()['Id'] + ':')}      # an old job done again: the last time is the one that is told
                self.ever.add('%s:%s' % (self.aside()['Id'], cid if ok else 'missed'))
                out += self._aside_end()
            elif ok and d.get('pass_go'):
                out += self.goto(d['pass_go'])
            elif d.get('go'):
                out += self.goto(d['go'], None if ok else who)
            return out

        if d.get('round'):
            b = self._round(d['round']['skills'], d['round']['dc'], out)
            out.append(self._it_went(ch, b))
            if ch.get('Flag', {}).get(b):
                self.flags.add(ch['Flag'][b])
            for k in ('flag', 'flag2'):
                if d.get(k):
                    self.flags.add(d[k])
            if ch.get('Go', {}).get(b):
                out += self.goto(ch['Go'][b])
                return out
            if d.get('go'):
                out += self.goto(d['go'])
                return out

        if d.get('quirk'):
            seen, lines = rules.quirk_use(me, self.dice, yours=True)
            out += lines
            if seen:
                out += rules.frown(me, 1, self.style, 'a Quirk, seen')
        if d.get('seen_frown'):
            if me.get('quirk') == 'Forgettable Face' and me.get('quirk_uses', 0) == 0:
                _, ql = rules.quirk_use(me, self.dice)
                out += ql + ['Forgettable Face: nobody remembers seeing you do it.']
            else:
                r = self.dice.d(20, '%s, was anyone looking' % me['name'], True)
                seen = r <= 10
                out.append('[ROLL] Was anyone looking? d20 %d (seen on 10 or less): %s.' % (r, 'SEEN' if seen else 'not seen'))
                if seen and self._offer_smile(None, 0, 11, 0, '%s, was anyone looking' % me['name'], out):
                    r = self.dice.d(20, '%s, was anyone looking, again for a Smile' % me['name'], True)
                    seen = r <= 10
                    out.append('[ROLL] Was anyone looking, again? d20 %d (seen on 10 or less): %s.' % (r, 'SEEN' if seen else 'not seen'))
                if seen:
                    out += rules.frown(me, 1, self.style, d['seen_frown'])
                else:
                    self._cause(me, d['seen_frown'])
        for k in ('flag', 'flag2'):
            if d.get(k):
                self.flags.add(d[k])
        if d.get('day'):
            self.day += d['day']
        if d.get('spare'):
            for v in self.team:
                v['spares'] += d['spare']
                v['free_spare'] = v.get('free_spare', 0) + d['spare']
        if ch.get('Say'):
            out.append((ch.get('SayQuirk') or {}).get(me.get('quirk'), ch['Say']))      # 0.4.9 (by hand): "Somehow", whatever the Quirk was
        for f, line in (ch.get('SayIf') or {}).items():
            if f in self.flags:
                out.append(line)
        if d.get('end_visit'):
            return out + self._visit_end(ch['Id'], True, me, d)
        if d.get('go'):
            out += self.goto(d['go'])
        return out

    def _fight_start(self, F):
        self.screen = 'fight'
        names = [x['name'] for x in F['Foes']]
        nth = ('first', 'second', 'third', 'fourth')

        def tell(i, nm):
            if names.count(nm) < 2:
                return nm
            k = [j for j, x in enumerate(names) if x == nm].index(i)
            nm = nm.split(' of ')[0]                                 # 0.4.15 (by hand): they are of the Sub-Committee once, when they stand up
            return 'the %s %s' % (nth[k], nm.split(' ', 1)[1] if nm.split(' ', 1)[0].lower() in ('a', 'an', 'the') else nm)

        self.fight = {
            'foes': [dict(rules.foe(x['rank'], self.style, tell(i, x['name'])), body=x.get('body', False)) for i, x in enumerate(F['Foes'])],
            'round': 1, 'turn': 0, 'F': F, 'acted': set(),
            'spares_before': sum(v.get('spares_used', 0) for v in self.team),
        }
        for f in self.fight['foes']:                                 # 0.4.20
            f['hp'] = f['max'] = int(round(f['max'] * TOUGHER.get(self.mi, 1)))
        said = []
        for x in F['Foes']:                                          # 0.4.15 (by hand): three stewards were three times the same nine words
            these = [f for f, y in zip(self.fight['foes'], F['Foes']) if y['name'] == x['name']]
            if x['name'] not in [n for n, _ in said]:
                f = these[0]
                same = len(these) > 1 and len({(g['rank'], g['hp']) for g in these}) == 1
                said.append((x['name'], '%s (rank %d, %d hit points%s)' % (many(x['name'], len(these)), f['rank'], f['hp'], ' each' if same else '')) if same or len(these) == 1 else
                            (x['name'], ', '.join('%s (rank %d, %d hit points)' % (g['name'], g['rank'], g['hp']) for g in these)))
        out = ['A FIGHT: %s. Each of you acts in turn; then they do.' % ', '.join(t for _, t in said)]
        for v in self.team:
            v['down'] = False
        self._deal_hands()
        if 'dealt' not in self.ever and any(self.fight['hands'].values()):
            self.ever.add('dealt')
            out.append('Each of you has two cards in hand. In a fight you may each play one of them, in place of a blow, and then it is shredded. There is a new copy after the tea break, before the next mission.')
        if F.get('WetFloor'):
            out.append(data('class_cards')['Wet']['Start'])
        return out

    def _hero(self):
        up = self.up()
        acted = self.fight['acted']
        left = [v for i, v in enumerate(self.team) if v in up and i not in acted and v['name'] not in acted]
        return left[0] if left else None

    TALK_NO, TALK_FIRST = 2, 4                                      # each No, and every try: counted (0.4.13), over in round one 55 to 65 times in 100, by talking at all 77 to 91

    def _talker(self):
        """Gandor 12-23 08:31: one try at talking a round, for the whole team, by whoever has the best chance and has not had their turn; each No makes the next round's try
        harder by 2. (who, their skill, the DC, two dice, how likely), or None: there is nobody to talk to, or it has been tried in this round."""
        f, h = self.fight, self._hero()
        T = f['F'].get('Talk')
        if not T or h is None or f.get('talked') == f['round']:
            return None
        dc = T['dc'] + self.TALK_FIRST + self.TALK_NO * f.get('no', 0)
        return self._likeliest(T['skills'], dc)

    def _likeliest(self, skills, dc):
        """Of those who have not had their turn, whoever has the best chance: (who, their skill, the DC, two dice, how likely)."""
        f, h, best = self.fight, self._hero(), None
        for v in [h] + [v for i, v in enumerate(self.team) if v is not h and v in self.up() and i not in f['acted'] and v['name'] not in f['acted']]:
            sk = sheet.best_skill(v, skills)
            adv = self._fight_adv(v, sk)
            worth = 101 if self._sure(v, sk) else _odds(dc - self._bonus(v, sk), adv)
            if best is None or worth > best[0]:
                best = (worth, v, sk, dc, adv)
        return best[1:] + best[:1]

    def _act_dc(self, A):
        return A['dc'] + self.TALK_FIRST + self.TALK_NO * self.fight.get('no_act', 0)      # 0.4.14 (Gandor 12-23 10:02): the 4 too, so that it is one rule everywhere

    def _doer(self, A):
        """The same rule for a switch, or whatever else ends a fight without a blow (Gandor 12-23 09:22): one try a round for the whole team, whichever it is, and each No +2."""
        f = self.fight
        return None if self._hero() is None or f.get('tried') == f['round'] else self._likeliest(A['skills'], self._act_dc(A))

    def _fight_options(self):
        f = self.fight
        h = self._hero()
        if h is None:
            return [(_foes_move_label(f['foes']), 'fight foes')]
        if f.get('ask'):                                            # 0.4.20: a card has been chosen, and asks at whom
            return [(c['label'], c['cmd']) for c in self._hand_cards()]
        o = []
        for i, foe in enumerate(f['foes']):
            if not foe['down']:
                ab, _, ac, adv = self._to_hit(h, foe)
                pct = _odds(ac - ab, adv)
                o.append(('%s: hit %s with %s (%d%%; %d of %d left)' % (h['name'], foe['name'], h['weapon']['name'], pct, foe['hp'], foe['max']), 'fight hit %d' % i))
        talk = self._talker()
        if talk:
            o.append(('%s: talk them down (%s DC %d, one try a round)' % (talk[0]['name'], talk[1], talk[2]), 'fight talk'))
        for i, A in enumerate(f['F'].get('Actions', [])):
            by = self._doer(A)
            if by:
                o.append(('%s: %s (%s DC %d, one try a round)' % (by[0]['name'], A['Text'], by[1], by[2]), 'fight act %d' % i))
            # Technician L2 Off Switch: once a mission auto-turn off a machine
            if h['class'] == 'Technician' and h['level'] >= 2 and self._feat_avail(h, 'off_switch') and 'off' in A['Text'].lower():
                o.append(('%s: Off Switch (simply turn it off, once a mission)' % h['name'], 'fight offswitch %d' % i))
        # Class active fight features:
        if h['class'] == 'Morale Officer':
            cha_m = max(1, rules.mod(h['scores']['Cha']))
            used_p = sum(1 for k in h.get('feat_used', []) if k.startswith('pep_'))
            if used_p < cha_m:
                o.append(('%s: Pep Talk (lowest-HP ally gains 1d6%+d temp HP, %d/%d left)' % (
                    h['name'], rules.mod(h['scores']['Cha']), cha_m - used_p, cha_m), 'fight peptalk'))
        if h['class'] == 'Technician' and self._feat_avail(h, 'have_you_tried_%d' % f['round']):
            if any(any(k in x['name'].lower() for k in ('unit', 'press', 'arm')) and not x['down'] for x in f['foes']):
                dc_t = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Int'])
                o.append(('%s: Have You Tried (machine Wis save DC %d or loses next turn)' % (h['name'], dc_t), 'fight haveyoutried'))
        if h['class'] == 'Caterer' and h['level'] >= 2 and self._feat_avail(h, 'hot_plate'):
            o.append(('%s: Hot Plate (throw something hot: 1d6%+d fire)' % (h['name'], rules.mod(h['scores']['Con'])), 'fight hotplate'))
        if h['class'] == 'Lift Attendant' and h['level'] >= 3 and self._feat_avail(h, 'doors_closing'):
            dc_d = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Cha'])
            o.append(('%s: Doors Closing (shut door on a foe, Dex save DC %d or held 1 round)' % (h['name'], dc_d), 'fight doors'))
        # Expanded Quirk fight actions (free first use per mission!):
        q = h.get('quirk')
        if h.get('quirk_uses', 0) == 0:
            if q == 'Machine Whisperer' and any(any(k in x['name'].lower() for k in ('unit', 'press', 'arm')) and not x['down'] for x in f['foes']):
                o.append(('%s: Machine Whisperer (a construct does nothing next turn)' % h['name'], 'fight quirk'))
            elif q == 'Soothing Voice':
                o.append(('%s: Soothing Voice (one officer, clerk or unit stops for one round to listen)' % h['name'], 'fight quirk'))
            elif q == 'Small Fire':
                o.append(('%s: Small Fire (startle a foe with a candle-flame distraction)' % h['name'], 'fight quirk'))
        o += [(c['label'], c['cmd']) for c in self._class_cards()]
        own = ('offswitch', 'peptalk', 'haveyoutried', 'hotplate', 'doors', 'quirk', 'clipboard', 'sealed')
        at = next((k for k, x in enumerate(o) if x[1].split()[1] in own), len(o))      # as on the desk: _fight_card_options
        o[at:at] = [(c['label'], c['cmd']) for c in self._hand_cards() if c['playable']]
        if f['F'].get('Run'):
            o.append(('Everyone: run for the stairs', 'fight run'))
        return o + [(c['label'], c['cmd']) for c in self._yours()]

    def _aim(self, machine=False):
        """Who is stopped for a round: the strongest foe who would still act (0.4.11, by hand: a unit that had already stopped was turned off and on again)."""
        up = [x for x in self.fight['foes'] if not x['down']]
        up = [x for x in up if any(k in x['name'].lower() for k in ('unit', 'press', 'arm'))] or up if machine else up
        return max(up, key=lambda x: (not x.get('skip'), x['max'], x['hp']))      # 0.4.12 (by hand): of two alike, not the one that is nearly down

    def _fight_act(self, rest):
        f = self.fight
        F = f['F']
        out = []
        verb, _, arg = rest.partition(' ')
        if verb == 'run':
            out.append(F['Run'])
            return out + self._fight_end(ran=True)
        if verb == 'foes':
            return out + self._foes_turn()
        h = self._hero()
        if verb == 'deck':                                          # 0.4.20: one of the two in hand. Asking at whom takes no turn
            if h is None:
                return ['That card is not in the hand just now.']
            said, played = self._play_card(h, arg)
            if not played:
                return said
            f['acted'].add(next(i for i, v in enumerate(self.team) if v is h))
            out += said
            if all(x['down'] for x in f['foes']):
                return out + self._fight_end()
            if self._hero() is None:
                out += self._foes_turn()
            return out
        f.pop('ask', None)
        if verb in ('clipboard', 'sealed') and 'fight ' + verb not in [c['cmd'] for c in self._class_cards()]:
            return ['That card is not in your hand.']
        if verb == 'sealed':                                        # it takes no turn
            C, (to, _) = data('class_cards')['Sealed'], self._sealed_for()
            self._use_feat(h, 'sealed')
            f['signed'] = self.team.index(to)
            return [C['DoSelf' if to is h else 'Do'].format(who=h['name'], whom=to['name'])]
        if verb == 'talk':                                          # 0.4.13: whoever has the best chance takes their turn for it
            talk = self._talker()
            if not talk:
                return ['It has been said once in this round. Say it again in the next.']
            h = talk[0]
        if verb == 'act':
            by = self._doer(F['Actions'][int(arg)])
            if not by:
                return ['It has been tried once in this round. Try it again in the next.']
            h = by[0]
        f['acted'].add(next(i for i, v in enumerate(self.team) if v is h))

        if verb == 'hit':
            self._strike(h, f['foes'][int(arg)], out)
        elif verb == 'peptalk':
            cha_m = max(1, rules.mod(h['scores']['Cha']))
            used_p = sum(1 for k in h.get('feat_used', []) if k.startswith('pep_'))
            if used_p < cha_m:
                self._use_feat(h, 'pep_%d' % (used_p + 1))
                tgt = min(self.up(), key=lambda x: x['hp'])
                thp = max(1, self.dice.d(6, 'Pep Talk') + rules.mod(h['scores']['Cha']))
                if thp > tgt.get('temp_hp', 0):
                    tgt['temp_hp'], tgt['temp_from'] = thp, 'the Pep Talk'
                who_tgt = 'themselves' if tgt is h else tgt['name']
                out.append('%s gives %s a Pep Talk (+%d temp HP). %s' % (h['name'], who_tgt, thp, self._blow('PepTalk', h['name'], '').strip()))
        elif verb == 'talk':
            T = F['Talk']
            f['talked'] = f['round']
            ok = self._roll_for(h, talk[1], talk[2], talk[3], out)['ok']
            few = any(x['down'] for x in f['foes'])                 # 0.4.12 (by hand): "seconded by all three stewards", and one of them was on the floor
            if ok:
                out.append(T.get('PassFew') if few and T.get('PassFew') else T['Pass'])
                for fl, line in (T.get('PassIf') or {}).items():
                    if fl in self.flags:
                        out.append(line)
                return out + self._fight_end()
            n = f['no'] = f.get('no', 0) + 1
            out.append((T.get('FailFew') if few and T.get('FailFew') else T['Fail']) if n == 1 else _STILL_NO[n % len(_STILL_NO)])
            out.append(self._next_try(T['dc'] + self.TALK_FIRST + self.TALK_NO * n))
        elif verb == 'act':
            A = F['Actions'][int(arg)]
            ok, _ = self._check_one(h, A['skills'], by[2], out)
            f['tried'] = f['round']
            out.append(A['Pass'] if ok else self._missed(A, 'act %s' % arg))
            if ok:
                return out + self._fight_end()
            f['no_act'] = f.get('no_act', 0) + 1
            out.append(self._next_try(self._act_dc(A)))
        elif verb == 'offswitch':
            self._use_feat(h, 'off_switch')
            A = F['Actions'][int(arg)]
            out.append('%s flips the Off Switch without hesitation.' % h['name'])
            out.append(A['Pass'])
            return out + self._fight_end()
        elif verb == 'clipboard':
            self._use_feat(h, 'clipboard')
            f['hazard'] = self._worst_foe()
            out.append(data('class_cards')['Clipboard']['Do'].format(who=h['name'], foe=f['foes'][f['hazard']]['name']))
        elif verb == 'haveyoutried':
            self._use_feat(h, 'have_you_tried_%d' % f['round'])
            tgt = self._aim(True)
            dc_t = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Int'])
            sv = rules.check(self.dice, 0, dc_t, what='%s Wis save' % tgt['name'])
            out.append('[ROLL] %s, Have You Tried, at %s: a Wisdom save, d20 %d vs DC %d: %s.' % (
                h['name'], tgt['name'], sv['d20'], dc_t, 'resisted' if sv['ok'] else 'STALLED'))
            out.append(self._blow('TriedNot' if sv['ok'] else 'Tried', h['name'], tgt['name']))
            if not sv['ok']:
                tgt['skip'], tgt['lost'] = True, 'tried'
        elif verb == 'hotplate':
            self._use_feat(h, 'hot_plate')
            tgt = next(x for x in f['foes'] if not x['down'])
            dmg = max(1, self.dice.d(6, 'Hot Plate') + rules.mod(h['scores']['Con']))
            tgt['hp'] = max(0, tgt['hp'] - dmg)
            out.append('%s hurls a Hot Plate at %s. %s %d fire damage. %s' % (h['name'], tgt['name'], self._blow('HotPlate', h['name'], tgt['name']).strip(), dmg,
                       self._falls(F, tgt['name']) if tgt['hp'] == 0 else '%s has %d left.' % (_cap(tgt['name']), tgt['hp'])))      # 0.4.15 (by hand): one went down with "(0 left)"
            if tgt['hp'] == 0:
                tgt['down'] = True
                h['sat'] = h.get('sat', 0) + 1
                if F.get('BodyStops') and tgt.get('body'):          # 0.4.15: a blow stopped the press, and a plate did not
                    for x in f['foes']:
                        if not x['down']:
                            x['down'] = True
                            out.append(' %s goes still.' % _cap(x['name']))
        elif verb == 'doors':
            self._use_feat(h, 'doors_closing')
            tgt = self._aim()
            dc_d = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Cha'])
            sv = rules.check(self.dice, 1, dc_d, what='%s Dex save' % tgt['name'])
            out.append('[ROLL] %s, Doors Closing, at %s: a Dexterity save, %d vs DC %d: %s.' % (
                h['name'], tgt['name'], sv['total'], dc_d, 'slips free' if sv['ok'] else 'HELD 1 round'))
            out.append(self._blow('DoorsNot' if sv['ok'] else 'Doors', h['name'], tgt['name']))
            if not sv['ok']:
                tgt['skip'], tgt['lost'] = True, 'doors'
        elif verb == 'quirk':
            seen, lines = rules.quirk_use(h, self.dice, yours=True)
            out += lines
            if seen:
                out += rules.frown(h, 1, self.style, 'a Quirk, seen')
            tgt = self._aim(h.get('quirk') == 'Machine Whisperer')
            tgt['skip'], tgt['lost'] = True, 'quirk'
            if h.get('quirk') == 'Small Fire':
                tgt['hp'] = max(1, tgt['hp'] - 2)
                out.append('A flame the size of a candle\'s startles %s: 2 hit points, and the next turn.' % tgt['name'])
            else:
                out.append('%s pauses politely, and does nothing next turn.' % _cap(tgt['name']))

        if all(x['down'] for x in f['foes']):
            return out + self._fight_end()
        if self._hero() is None:
            out += self._foes_turn()
        return out

    def _turn_of(self, F, kind):
        """0.4.12 (by hand): what a fight's own people say when they hit, and when they go down. It was one line each, eight times over."""
        L, said = [F[kind]] + list(F.get(kind + 's') or []), self.fight.setdefault('said', {})
        n = said.get('own ' + kind, 0)
        said['own ' + kind] = n + 1
        return L[n % len(L)]

    def _falls(self, F, name):
        return _fmt_down(self._turn_of(F, 'Down'), name)

    def _blow(self, kind, who, foe, weapon='', sub=''):
        """0.4.9 (by hand): what a hit or a miss looks like. In turn, not by the dice, so that no fight says one twice in a row."""
        L, said = data('fight')[kind], self.fight.setdefault('said', {})
        L, kind = L[sub] if sub else L, kind + sub
        n = said.get(kind, (3 if len(L) > 6 else 1) * self.mi)
        if 'the other one' in L[n % len(L)] and sum(not x['down'] for x in self.fight.get('foes') or [{'down': 0}] * 2) < 2:
            n += 1                                                      # 0.4.15 (by hand): the last steward was looking at the other one, and there was no other one
        said[kind] = n + 1
        weapon = re.sub('^an? ', 'the ', weapon)
        t = L[n % len(L)].format(who=who, foe=foe, Foe=_cap(foe), weapon=weapon, Weapon=_cap(weapon))
        return ' ' + _cap(t)

    def _fight_adv(self, v, sk):
        """Two dice in a fight's checks: all that gives them in a scene (Gandor 12-23 06:21), and the Technician's Systems."""
        return 1 if self._skill_adv(v, sk) or v['class'] == 'Technician' and sk == 'Systems' else 0

    def _check_one(self, v, skills, dc, out):
        sk = sheet.best_skill(v, skills)
        return self._roll_for(v, sk, dc, self._fight_adv(v, sk), out)['ok'], v

    # ---- 0.4.12: a wet floor
    def _wet_floor(self, wf, out):
        """One of you may slip. Who does is easier to hit until their next turn (Gandor 12-23 05:26): so the floor comes before the foes."""
        v = self.up()[self.dice.d(len(self.up()), 'who is on the wet floor') - 1]
        la = next((x for x in self.up() if x['class'] == 'Lift Attendant'), None)
        if la:
            out.append('%s calls "Mind the Gap!" and %s on the wet floor.' % (la['name'], 'stands firm' if la is v else 'steadies %s' % v['name']))
            return None
        if v.get('quirk') == 'Damp Lungs' and v.get('quirk_uses', 0) == 0:
            _, ql = rules.quirk_use(v, self.dice)
            out += ql + ['%s ignores the wet floor completely.' % v['name']]
            return None
        b = rules.mod(v['scores'][wf['save']]) + (rules.prof(v['level']) if wf['save'] in v['saves'] else 0)
        adv = 1 if ((v['class'] == 'Hygienist' and v['level'] >= 3) or v.get('quirk') == 'Too Calm') else 0
        r = rules.check(self.dice, b, wf['dc'], adv=adv, what='%s, the wet floor' % v['name'], yours=self._is_you(v))
        out.append('[ROLL] %s on the wet floor, Dexterity save: d20 %s %+d = %d vs DC %d. %s.' % (
            v['name'], rules.said(r), b, r['total'], wf['dc'], 'steady' if r['ok'] else 'SLIPS'))
        if r['ok']:
            return None
        L, f = data('class_cards')['Wet']['Slip'], self.fight
        f['slips'] = f.get('slips', -1) + 1
        out.append(L[f['slips'] % len(L)].format(who=v['name']))
        return v

    # ---- 0.4.12: three promises of the first level, once a mission each
    def _class_cards(self):
        """The Archivist's Precedent in a scene; the Steward's Clipboard and the Courier's sealed item in a fight."""
        o, C = [], data('class_cards')
        if self.screen == 'scene' and not self.aside():
            v = next((x for x in self.up() if x['class'] == 'Archivist' and self._feat_avail(x, 'precedent')), None)
            if v and self._precedent():
                o.append(self._class_card('precedent', C['Precedent'], 'FEAT AR-L1', v, 'Once a Mission', who=v['name']))
        h = self._hero() if self.screen == 'fight' and self.fight else None
        if h and h['class'] == 'Safety Steward' and self._feat_avail(h, 'clipboard') and self.fight.get('hazard') is None:
            foe = self.fight['foes'][self._worst_foe()]['name']
            o.append(self._class_card('fight clipboard', C['Clipboard'], 'FEAT SS-L1', h, 'Two Dice · 1/Msn', foe=foe))
        if h and h['class'] == 'Courier' and self._feat_avail(h, 'sealed'):
            to, why = self._sealed_for()
            o.append(self._class_card('fight sealed', C['Sealed'], 'FEAT CR-L1', h, 'Free · 1/Msn', whom='yourself' if to is h and self._is_you(h) else to['name'], why=C['Sealed'][why] if why else ''))
        return o

    def _class_card(self, cmd, C, code, v, badge, **k):
        label = '%s: %s' % (v['name'], C['Card'][:1].lower() + C['Card'][1:])
        return self._make_card(cmd, label, code, 'Feature', C['Title'], v['name'], badge, C['Detail'].format(**k), label)

    def _worst_foe(self):
        """What the Clipboard says: who hits hardest, and of those the one who will stand longest."""
        f = self.fight['foes']
        return max((i for i, x in enumerate(f) if not x['down']), key=lambda i: (f[i]['dmg'][0] * (f[i]['dmg'][1] + 1) / 2.0 + f[i]['dmg'][2] + f[i]['hit'], f[i]['hp']))

    def _sealed_for(self):
        """Who holds the sealed item: the fewest hit points, of those whom no vest stands in front of."""
        vest = [x for x in self.up() if x['class'] == 'Safety Steward']
        if vest and len(self.up()) > len(vest):
            return min(vest, key=lambda x: x['hp']), 'WhyVest'
        up = self.up()
        return min(up, key=lambda x: x['hp']), 'Why' if len(up) > 1 else ''

    def _precedent(self):
        """What SUNNY does at the debrief for each choice on the table, from the mission's own page: {choice: [words]}."""
        P, D, M = data('class_cards')['Precedent'], self.mission.get('Debrief', {}), {}

        def says(flags, gone=()):
            good, bad, lost, back = [], [], False, False
            for f, n in (D.get('SmileIf') or {}).items():
                if f.startswith('not '):
                    lost |= f[4:] in flags and f[4:] not in self.flags
                    back |= f[4:] in gone and f[4:] in self.flags
                elif f in flags and f not in self.flags:
                    good.append('everybody %s' % _smiles(n))
            for f, n in (D.get('SmileMe') or {}).items():
                if f in flags and f not in self.flags:
                    good.append('whoever was in charge %s' % _smiles(n))
            for f, n in (D.get('FrownIf') or {}).items():
                if f in flags and f not in self.flags:
                    bad.append('everybody %s' % self._fr(n, True))
            return good + bad, lost, back

        for ch in self._open():
            d, F, out = ch['Do'], ch.get('Flag') or {}, []
            always = [d[k] for k in ('flag', 'flag2') if d.get(k)]
            g, lost, back = says(always + [d[k] for k in ('flag_pass', 'flag_pass2') if d.get(k)] + ([F['Full']] if F.get('Full') else []), [d.get('unflag_pass')])
            out += [P['Good'].format(n=' and '.join(g))] if g else []
            out += [P['Lost']] * lost + [P['Back']] * back
            bad = [F[k] for k in ('Half', 'Fewer') if F.get(k)]
            if bad:
                g, lost, _ = says(bad)
                out += [P['Badly'].format(n=' and '.join(g))] if g else []
                out += [P['LostBadly']] * lost
            if out:
                M[ch['Id']] = out
        return M

    def _cited(self, ch):
        """The small print of a card, once the Archivist has cited the case."""
        if (self.scene, 'cited') not in self.done:
            return ''
        said = self._precedent().get(ch['Id'])
        return data('class_cards')['Precedent']['Print'].format(what=' '.join(said)) if said else ''

    def _foes_turn(self):
        f = self.fight
        F = f['F']
        out = []
        stewards = [x for x in self.up() if x['class'] == 'Safety Steward']
        stewards_l2 = [x for x in stewards if x['level'] >= 2]
        archivists_l3 = [x for x in self.up() if x['class'] == 'Archivist' and x['level'] >= 3]
        footnote_used = False
        stand_clear_used = False
        slipped = self._wet_floor(F['WetFloor'], out) if F.get('WetFloor') and f['round'] % 2 == 1 and self.up() else None

        for foe in f['foes']:
            if foe['down']:
                continue
            if foe.pop('skip', False):
                out.append(self._blow('Lost', '', foe['name'], sub=foe.pop('lost', 'quirk')))      # 0.4.15 (by hand): its turn went by, and nobody said so
                continue
            up = self.up()
            if not up:
                break
            v = up[self.dice.d(len(up), 'who it picks') - 1]
            v = next((x for x in up if x['name'] == foe.get('mine')), v)      # 0.4.20: a card has its eye
            # Safety Steward L2 Stand Clear: intercept hit aimed at low-HP ally once/round
            if stewards_l2 and not stand_clear_used and v['class'] != 'Safety Steward' and v['hp'] <= v['max_hp'] // 2:
                st = stewards_l2[0]
                if st['hp'] > st['max_hp'] // 2:
                    stand_clear_used = True
                    out.append('"Stand Clear!" says %s, and gets in front of %s.' % (st['name'], v['name']))
                    v = st
            # Safety Steward L1 Hi-Vis + Archivist L3 Footnote impose disadvantage on foe attack!
            adv_foe = 0
            if stewards and v['class'] != 'Safety Steward':
                adv_foe = -1
                if not f.get('vest'):                               # 0.4.21 (by hand): "d20 9 (of 16 and 9)", all fight long, and nothing said why
                    f['vest'] = True
                    out.append('%s is all vest and tape, and it is hard to look at anybody else. (Two dice for a blow at the others, and the worse one.)' % stewards[0]['name'])
            elif archivists_l3 and not footnote_used:
                footnote_used = True
                adv_foe = -1
                out.append('%s reminds %s of a footnote. (Two dice, and the worse one.)' % (archivists_l3[0]['name'], foe['name']))

            if f.get('signed') == self.team.index(v):               # 0.4.12: the Courier's sealed item, and it does not add to the vest
                adv_foe = -1
            if foe.get('worse') or foe.get('clip') and foe['clip'] != v['name']:      # 0.4.20: a card, and that does not add to it either
                adv_foe = -1
            if v is slipped:                                        # and one thing for and one against is one die
                adv_foe += 1
            ac_eff = v['ac'] + v.pop('dodge_ac', 0) + sum(f.get('guard', {}).get(v['name'], (0, 0)))
            hit = foe['hit'] - foe.get('off', 0)
            r = rules.check(self.dice, hit, ac_eff, adv=adv_foe, what='%s attacks' % foe['name'])
            out.append('[ROLL] %s at %s: d20 %s %+d = %d vs AC %d. %s.' % (
                foe['name'], v['name'], rules.said(r), hit, r['total'], ac_eff, 'HIT' if r['ok'] else 'MISS'))
            if r['ok'] and f.get('shield'):
                S = f.pop('shield')
                n = max(1, rules.roll_dmg(self.dice, tuple(S['temp']), S['by']))
                if n > v.get('temp_hp', 0):
                    v['temp_hp'], v['temp_from'] = n, S['by']
                out.append('%s: it does not count. %s takes nothing, and has %d hit points on top.' % (S['by'], v['name'], n))
                continue
            if not r['ok'] and v['class'] == 'Courier' and v['level'] >= 3:
                v['dodge_ac'] = 1
                out.append(' Return to Sender: %s is not at this address, and will be harder to find next time.' % v['name'])
            elif not r['ok']:
                out.append(self._blow('FoeMiss', v['name'], foe['name']))
            if r['ok']:
                dmg = rules.roll_dmg(self.dice, foe['dmg'], 'damage')
                full, thp = dmg, v.get('temp_hp', 0)
                if thp > 0:
                    absorb = min(thp, dmg)
                    v['temp_hp'] -= absorb
                    dmg -= absorb
                v['hp'] = max(0, v['hp'] - dmg)
                out.append(' ' + _cap(self._turn_of(F, 'Hit').format(foe=foe['name'], who=v['name'])) + ' %d damage%s; %s has %d.' % (
                    full, '' if full == dmg else ', and %s takes %s' % (v.get('temp_from') or 'the Pep Talk', 'it all' if not dmg else '%d of it' % (full - dmg)), v['name'], v['hp']))      # 0.4.12 (by hand): it said 0 damage
                if v['hp'] == 0:
                    if F.get('Hold'):
                        # Caterer L3 Comfort Food cancels one 'held' condition per mission!
                        cat3 = next((c for c in self.up() if c is not v and c['class'] == 'Caterer' and c['level'] >= 3 and self._feat_avail(c, 'comfort_food')), None)
                        if cat3:
                            self._use_feat(cat3, 'comfort_food')
                            v['hp'] = 2
                            out.append(' Comfort Food: %s holds out a biscuit. %s sits up for it, with 2 hit points, and is not led anywhere.' % (cat3['name'], v['name']))
                        else:
                            v['down'] = True
                            v['held'] = True
                            out.append(' %s is held, and walked politely to the lift.' % v['name'])
                    else:
                        v['down'] = True
                        out.append(' %s is out of the fight.' % v['name'])

        for foe in f['foes']:                                       # 0.4.20: what the cards left on them is over
            for k in ('worse', 'off', 'easy', 'mine', 'clip'):
                foe.pop(k, None)
        f['guard'] = {k: [0, g[1]] for k, g in f.get('guard', {}).items() if g[1]}
        f.pop('every', None)
        f.pop('shield', None)
        f['round'] += 1
        f['acted'] = set()
        if not self.up():
            out.append(F.get('Lost', 'Everyone is down. The corridor is very clean.'))
            return out + self._fight_end(lost=True)
        out.append('ROUND %d.' % f['round'])
        return out

    def _fight_end(self, ran=False, lost=False):
        F = self.fight['F']
        sp_before = self.fight.get('spares_before', 0)
        out = []
        was_you = not self.team[0].get('retired')
        for v in self.team:
            v['temp_hp'] = 0
            v.pop('temp_from', None)
            v.pop('dodge_ac', 0)
            if v['down'] and v.pop('held', False):
                v['hp'], v['down'] = max(1, v['hp']), False
                out.append('%s is let go at the lift, with an apology and a leaflet.' % v['name'])
                continue
            if v['down']:
                out += rules.spare(v, self.dice, self.style)
                if self.style != 'story' and not v['retired']:
                    if F.get('SpareSay'):
                        out.append(F['SpareSay'])
                    v['spares_used'] = v.get('spares_used', 0) + 1
                v['down'] = False
        if all(v.get('retired') for v in self.team):
            self.fight, self.scene, self.screen, self.gone = None, None, 'over', True
            return out + ['', 'That was the last of the team. The corridor is very quiet, and very clean.',
                          'SUNNY closes the file, warmly. Somebody new can always ring the bell on level 39.']
        if was_you and self.team[0].get('retired'):
            out.append('%s was your own Volunteer. The others carry on, and you still choose for them.' % self.team[0]['name'])
        # Technician L3 Spare Parts post-fight mend!
        for tc in self.up():
            if tc['class'] == 'Technician' and tc['level'] >= 3 and self._feat_avail(tc, 'spare_parts'):
                inj = [x for x in self.up() if x['hp'] < x['max_hp']]
                if inj:
                    self._use_feat(tc, 'spare_parts')
                    tgt = min(inj, key=lambda x: x['hp'])
                    heal = max(1, self.dice.d(8, 'Spare Parts') + rules.mod(tc['scores']['Int']))
                    tgt['hp'] = min(tgt['max_hp'], tgt['hp'] + heal)
                    who_tgt = 'themselves' if tgt is tc else tgt['name']
                    out.append('Spare Parts: %s goes through every pocket, and finds a piece that fits %s: %d hit points back, %d of %d now.' % (tc['name'], who_tgt, heal, tgt['hp'], tgt['max_hp']))
        # Safety Steward L3 Incident Report: if 0 Spares used in fight, team gains +1 Smile!
        sp_after = sum(v.get('spares_used', 0) for v in self.team)
        if not lost and not ran and sp_after == sp_before:
            for st in self.up():
                if st['class'] == 'Safety Steward' and st['level'] >= 3 and self._feat_avail(st, 'incident_report'):
                    self._use_feat(st, 'incident_report')
                    out.append('Incident Report: %s writes down everybody who was lost. The page is blank, and SUNNY would like to frame it.' % st['name'])
                    for al in self.team:
                        if not al.get('retired'):
                            out += rules.smile(al, 1, 'Incident Report')
                    break
        self.fight = None
        return out + self.goto(F['After'])

    def _end(self):
        M = self.mission
        out = ['']
        ends = M.get('EndIf')
        if ends:
            hit = next((k for k in ends if k != 'else' and k in self.flags), 'else')
            out += ends.get(hit, [])
        out += M.get('End', [])
        out += ['', 'THE DEBRIEF (level 38)']
        me = self.team[0]
        out.append('You read your secret order aloud: "%s"' % me.get('order', ''))
        used = sum(v.get('spares_used', 0) for v in self.team)
        TW = team_words()['Debrief']
        if used:
            out.append(TW['SpareUsed'] % used)
        D = M.get('Debrief', {})
        for f, n in (D.get('SmileIf') or {}).items():
            if (f[4:] not in self.flags) if f.startswith('not ') else (f in self.flags):
                out += self._smile_all(n, (D.get('SmileWhy') or {}).get(f, 'mission %d' % (self.mi + 1)))
        for f, n in (D.get('SmileMe') or {}).items():
            if f in self.flags:
                out += self._award_smile(me, n, (D.get('SmileWhy') or {}).get(f, 'mission %d' % (self.mi + 1)))
        for f, n in (D.get('FrownIf') or {}).items():
            if f in self.flags:
                out += self._frown_all(n, (D.get('FrownWhy') or {}).get(f, 'mission %d' % (self.mi + 1)))
        # CLR-15 #4 + Clock GEM-28 §1.1: M4 Act Commendation = +1 Smile & 2-Star floor; Acts 2-4 (M8/M12/M16) = +1 Smile & +1 Star
        if self.mi == 3:
            out.append('SUNNY issues an Act Commendation, for bringing Form 1-A before the Countersigning Office. It is on very good paper.')
            out += self._smile_all(1, 'Act Commendation')
            up = [v for v in self.team if not v.get('retired') and v['stars'] < 2]
            for v in up:
                v['stars'] = 2
            if up:
                L = [v['name'] for v in up]
                out.append('It comes with a second star, for %s.' % (' and '.join([', '.join(L[:-1]), L[-1]]) if len(L) > 1 else L[0]))
                for v in up:
                    self._sync_unlocked_cards(v, out)
        elif self.mi in (7, 11, 15):
            out.append('SUNNY issues an Act Commendation for completing Act %d!' % ((self.mi + 1) // 4))
            for v in self.team:
                if not v.get('retired'):
                    out += rules.smile(v, 1, 'Act Commendation')
                    if v['stars'] < rules.STAR_MAX:
                        v['stars'] += 1
                        out.append(' %s is promoted to %d stars by Act Commendation.' % (v['name'], v['stars']))
                        self._sync_unlocked_cards(v, out)
        out += [x if isinstance(x, str) else x['Text'] if any((c[4:] not in self.flags) if c.startswith('not ') else (c in self.flags) for c in x['If'])
                else x.get('Else', '') for x in D.get('Say', [])]
        if D.get('KeepTheForm'):
            out.append(TW['KeepTheForm'])
        out.append(TW['Ask'])
        self.screen = 'debrief'
        return out

    def _make_card(self, cmd, label, form_code, kind, title, who, badge, detail, body,
                   playable=True, reason='', sunny_note='', init=None, lost=False, top_text='', bottom_text='', card_id=''):
        card = {
            'cmd': cmd,
            'label': label,
            'playable': bool(playable),
            'reason': reason if not playable else '',
            'form_code': form_code,
            'kind': kind,
            'title': title,
            'who': who,
            'badge': badge,
            'detail': detail,
            'body': body,
            'sunny_note': sunny_note or note_for(kind, cmd, title, detail, self.mi),
        }
        if init is not None:
            card['init'] = int(init)
        if lost:
            card['lost'] = True
        if top_text:
            card['top_text'] = top_text
        if bottom_text:
            card['bottom_text'] = bottom_text
        if card_id:
            card['id'] = card_id
        return card

    def _missing_if_reason(self, ch):
        cid = ch.get('Id', '')
        if cid in ('penny2', 'crane2', 'chair2', 'lapse', 'vote2', 'leg2'):
            return None
        cond = ch.get('If', '')
        if not cond:
            return None
        if ch.get('Wait'):
            return ch['Wait']
        missing_pos = []
        failed_neg = []
        for c in cond.split(' and '):
            neg = c.startswith('not ')
            f = c[4:] if neg else c
            if neg and f in self.flags:
                failed_neg.append(f)
            elif not neg and f not in self.flags:
                missing_pos.append(f)
        if failed_neg and not missing_pos:
            return None
        if missing_pos:
            f0 = missing_pos[0]
            return _FLAG_REASON.get(f0, 'Requires prior step (%s)' % f0.replace('-', ' '))
        return None

    def _short(self, text, most=46):
        """A choice's words as a card's title."""
        t = text.strip().split(' (')[0].rstrip('.')
        if len(t) > most and short_titles().get(text.strip()):     # 0.4.14 (by hand): 76 cards in the tray ended in "..."
            t = short_titles()[text.strip()]
        if len(t) > most and 12 <= t.find(': ') <= most:
            t = t[:t.find(': ')]
        if len(t) > most:
            cut = t[:most - 3].rsplit(' ', 1)[0].split(' ')
            while len(cut) > 2 and cut[-1].lower().strip(',:;') in _WEAK:
                cut.pop()
            t = ' '.join(cut).rstrip(',:;') + '...'
        return t

    def _scene_card_entry(self, ch, idx, playable=True, reason=''):
        d = ch['Do']
        base_text = ch['Text'].strip()
        short_title = self._short(base_text)
        label = ch['Text']
        who = self.lead()['name'] if self.team and d.get('end_visit') else 'Team'
        kind = 'Choice'
        badge = 'Proceed'
        detail = 'No roll. You simply do it.'
        if d.get('check') and self.up():
            k = d['check']
            actor = self._actor(k)
            sk = sheet.best_skill(actor, k['skills'])
            bonus = self._bonus(actor, sk)
            adv = self._skill_adv(actor, sk)
            pct = _odds(k['dc'] - bonus, adv)
            label += ' [%s, %s DC %d]' % (actor['name'], sk, k['dc'])
            kind = 'Check'
            who = actor['name']
            badge = '%s DC %d' % (_SHORT_SKILL.get(sk, sk), k['dc'])
            adv_tag = ', the better of two dice: %s' % self._two_why(actor, sk) if adv > 0 else ''
            sure = self._sure(actor, sk) if not d.get('then') else ''
            detail = '%s succeeds without a roll: %s, %s.' % (actor['name'], sure, sk) if sure else '%s rolls d20 %+d vs DC %d (%s, ~%d%%%s).' % (actor['name'], bonus, k['dc'], sk, pct, adv_tag)
            detail += '' if sure else self._gift_said([(actor, sk)])
            badge = 'No Roll' if sure else badge
            if self.mine and self._others(ch):
                detail += ' Your hand is up: +1 Smile if it works.' if self._brave(ch) else ' Your hand is up.'
            if d.get('fail_frown') and not sure:
                detail += ' Failure risks %s.' % self._fr()
            if ch.get('Club'):
                kind = 'Club'
                detail += ' One try, and you alone. Done: +1 Smile, and your Club\'s gift works twice this mission. Missed by %d or more, you are found out: %s%s.' % (
                    FOUND_BY, self._fr(), ', and no gift in the next mission' if self.mi + 1 < len(self.missions) else '')
            elif ch.get('Secret'):
                kind = 'Secret Order'
                detail += ' One try, and you alone.'
        elif d.get('round'):
            k = d['round']
            sk_join = ' or '.join(k['skills'])
            label += ' [check round, %s, DC %d]' % (sk_join, k['dc'])
            kind = 'Check Round'
            who = 'All Volunteers'
            badge = 'Round DC %d' % k['dc']
            n = max(1, len(self.up()))                              # 0.4.9: it said 4 with three of you standing
            half = '%d or %d' % ((n + 1) // 2, n - 1) if (n + 1) // 2 < n - 1 else '%d' % (n - 1)
            detail = 'Everyone standing rolls %s vs DC %d. %s: Full.%s Anything less: Fewer.' % (
                sk_join, k['dc'], 'All %d of you' % n if n > 1 else 'You make it', ' %s: Half.' % half if n > 1 else '')
            detail += self._gift_said([(v, sheet.best_skill(v, k['skills'])) for v in self.up()], True)
        elif d.get('quirk'):
            kind = 'Quirk'
            me = self.lead() if self.team else {'name': 'You', 'quirk': 'Quirk', 'quirk_uses': 0}
            who = me['name']
            free = me.get('quirk_uses', 0) == 0
            badge = 'Free 1st Use' if free else 'Seen on 1-10'
            detail = ('It works without a roll, and it uses up this mission\'s free %s: %s' % (me.get('quirk') or 'Quirk', quirk_rule(me.get('quirk'))) if free else       # 0.4.13 (by hand): it did not say that Lucky would be gone
                      '%s uses %s again. It works, and on a d20 of 10 or less it is seen: %s' % (me['name'], me.get('quirk') or 'Quirk', self._fr()))
        elif d.get('day'):
            badge = '+%d Day' % d['day']
            detail = 'Advances mission clock by %d day; no d20 check.' % d['day']
        elif d.get('seen_frown'):
            badge = 'Seen on 1-10'
            who = self.lead()['name'] if self.team else who         # 0.4.9 (by hand): it said Team, and the Frown was yours
            detail = 'A d20 says whether anyone was looking. On 10 or less somebody was, and that is %s for %s.' % (self._fr(), who)
        detail += self._cited(ch)
        code = 'FORM %s-%02d' % (self.aside()['Id'] if self.aside() else 'M%d' % (self.mi + 1), idx)
        if ch.get('Secret'):
            code = ('CLUB M%d' if ch.get('Club') else 'SLIP M%d') % (self.mi + 1)
        if d.get('end_visit'):
            detail += ' One Frown less if it goes well, %s if not.' % self._fr(d['frown_fail']) if d.get('frown_less') else ' One Smile if it goes well.%s' % (' If not, there is a visit before the next mission too.' if self.mi + 1 < len(self.missions) else ' A miss costs nothing.') if d.get('smile_me') else ' It costs nothing, and it gives nothing.'
        elif d.get('smile_pass') or d.get('frown_fail'):
            detail += ' +%d Smile each if it goes well, %s for %s if not.' % (d.get('smile_pass', 0), self._fr(d.get('frown_fail', 0)), who)
        elif self.aside() and d.get('check'):                      # 0.4.11: the first roll of a story or a job changed nothing, and no card said what the second was for
            R = self.here(d.get('go')).get('Reward')
            if R:
                detail += ' +%d Smile%s each however it goes%s.' % (R['smile'], '' if R['smile'] == 1 else 's', ', and %s for %s if it is seen' % (self._fr(R['frown_if_unstealthed']), who) if R.get('frown_if_unstealthed') else '')
            else:
                detail += ' If it goes well, there is one more way on. A miss costs nothing.'
        card = self._make_card(
            'pick %s' % ch['Id'], label, code, kind, short_title, who, badge, detail, base_text,
            playable=playable, reason=reason)
        me = self.team[0]
        if playable and not self.mine and (self.scene, 'hand') not in self.done and me in self.up() and self._others(ch):      # 0.4.13: "I'll go", on the card itself
            k = d['check']
            sk = sheet.best_skill(me, k['skills'])
            sure = self._sure(me, sk) and not d.get('then')
            card['go'] = '%s %+d, %s' % (sk, self._bonus(me, sk), 'no roll' if sure else '~%d%%' % _odds(k['dc'] - self._bonus(me, sk), self._skill_adv(me, sk)))
            card['go_smile'] = self._brave(ch)
        return card

    def _scene_card_options(self):
        sc = self.here()
        playable_cards = []
        dimmed_cards = []
        express_added = False
        express_dim_added = False
        shortcut_dim_added = False
        files_dim_added = False

        for idx, ch in enumerate(self.choices(), 1):
            done_here = ch.get('Once') and (self.scene, ch['Id']) in self.done
            ok_cond = self._ok_if(ch)
            if self._tried_out(ch):
                dimmed_cards.append(self._scene_card_entry(ch, idx, playable=False, reason='Tried twice'))
                continue
            if self._told_no(ch) and ok_cond:
                dimmed_cards.append(self._scene_card_entry(ch, idx, playable=False, reason='Not now, says your second opinion'))
                continue
            if done_here:
                if ok_cond:
                    dimmed_cards.append(self._scene_card_entry(ch, idx, playable=False, reason='Already done here'))
                continue
            if not ok_cond:
                why = self._missing_if_reason(ch)
                if why:
                    dimmed_cards.append(self._scene_card_entry(ch, idx, playable=False, reason=why))
                continue

            playable_cards.append(self._scene_card_entry(ch, idx, playable=True))
            d = ch['Do']
            if ch.get('Secret'):
                continue

            if d.get('round') and any(s in ('Athletics', 'Stealth', 'Survival', 'Queueing') for s in d['round']['skills']):
                added_sc = False
                for cr in self.up():
                    if cr['class'] == 'Courier' and cr['level'] >= 2 and self._feat_avail(cr, 'short_cut'):
                        lbl = '%s: Short Cut (skip travel check round -> Full success, once a mission)' % cr['name']
                        playable_cards.append(self._make_card(
                            'pick %s__shortcut' % ch['Id'], lbl, 'FEAT CR-L2', 'Feature',
                            'Short Cut: %s' % ch['Text'].split(' (')[0].rstrip('.'), cr['name'], '1/Mission',
                            'Courier Lv 2 feature: bypasses the travel check round with automatic Full success.',
                            lbl, playable=True))
                        added_sc = True
                        break
                if not added_sc and not shortcut_dim_added:
                    for cr in self.up():
                        if cr['class'] == 'Courier':
                            why = 'Unlocks at Level 2 (currently Lv %d)' % cr['level'] if cr['level'] < 2 else 'Spent for this mission (1/mission)'
                            lbl = '%s: Short Cut (skip travel check round -> Full success, once a mission)' % cr['name']
                            dimmed_cards.append(self._make_card(
                                'pick %s__shortcut' % ch['Id'], lbl, 'FEAT CR-L2', 'Feature',
                                'Courier Short Cut', cr['name'], 'Lv 2 · 1/Msn',
                                'Courier Lv 2 feature: bypasses one travel check round per mission with Full success.',
                                lbl, playable=False, reason=why))
                            shortcut_dim_added = True
                            break

            if d.get('check') and any(s in ('Forms', 'Etiquette', 'History') for s in d['check']['skills']):
                added_ar = False
                for ar in self.up():
                    if ar['class'] == 'Archivist' and ar['level'] >= 2 and self._feat_avail(ar, 'lost_in_files'):
                        lbl = '%s: Lost in the Files (produce the right form, one revision out of date, once a mission)' % ar['name']
                        playable_cards.append(self._make_card(
                            'pick %s__files' % ch['Id'], lbl, 'FEAT AR-L2', 'Feature',
                            'Lost in the Files: %s' % self._short(ch['Text'], 30), ar['name'], 'Auto-Pass · 1/Msn',
                            'Archivist Lv 2 feature: produces the required form and passes automatically (once a mission).',
                            '%s, with the right form in your hand. It is one revision out of date.' % ch['Text'].split(' (')[0].rstrip('.'), playable=True))
                        added_ar = True
                        break
                if not added_ar and not files_dim_added:
                    for ar in self.up():
                        if ar['class'] == 'Archivist':
                            why = 'Unlocks at Level 2 (currently Lv %d)' % ar['level'] if ar['level'] < 2 else 'Spent for this mission (1/mission)'
                            lbl = '%s: Lost in the Files (produce the right form, one revision out of date, once a mission)' % ar['name']
                            dimmed_cards.append(self._make_card(
                                'pick %s__files' % ch['Id'], lbl, 'FEAT AR-L2', 'Feature',
                                'Lost in the Files', ar['name'], 'Lv 2 · 1/Msn',
                                'Archivist Lv 2 feature: auto-passes one Forms, Etiquette, or History check per mission.',
                                lbl, playable=False, reason=why))
                            files_dim_added = True
                            break

            if not express_added and not self.aside() and 'lift' in ch['Text'].lower() and (d.get('check') or d.get('round')):
                for la in self.up():
                    if la['class'] == 'Lift Attendant' and la['level'] >= 2 and self._feat_avail(la, 'express'):
                        lbl = '%s: Express Lift (take a lift one star above grade, once a mission)' % la['name']
                        playable_cards.append(self._make_card(
                            'pick %s__express' % ch['Id'], lbl, 'FEAT LA-L2', 'Feature',
                            'Express Lift Pass', la['name'], 'Auto-Pass · 1/Msn',
                            'Lift Attendant Lv 2 feature: commands the lift straight through without rolling (once a mission).',
                            lbl, playable=True))
                        express_added = True
                        break
                if not express_added and not express_dim_added:
                    for la in self.up():
                        if la['class'] == 'Lift Attendant':
                            why = 'Unlocks at Level 2 (currently Lv %d)' % la['level'] if la['level'] < 2 else 'Spent for this mission (1/mission)'
                            lbl = '%s: Express Lift (take a lift one star above grade, once a mission)' % la['name']
                            dimmed_cards.append(self._make_card(
                                'pick %s__express' % ch['Id'], lbl, 'FEAT LA-L2', 'Feature',
                                'Express Lift Pass', la['name'], 'Lv 2 · 1/Msn',
                                'Lift Attendant Lv 2 feature: commands a lift trip one star above grade once per mission.',
                                lbl, playable=False, reason=why))
                            express_dim_added = True
                            break

        return playable_cards + self._yours() + dimmed_cards

    def _fight_card_options(self):
        f = self.fight
        h = self._hero()
        if h is None:
            lbl = _foes_move_label(f['foes'])
            return [self._make_card(
                'fight foes', lbl, 'ROUND-%02d' % f['round'], 'Action',
                lbl.rstrip('.'), 'Opposing Side', 'Enemy Turn',
                'All standing Volunteers have acted this round; resolve enemy actions and hazards.',
                lbl, playable=True)]

        if f.get('ask'):
            return self._hand_cards()
        playable_cards = []
        dimmed_cards = []
        ab, dm = sheet.attack_bonus(h)
        wn, ws = h['weapon']['dmg']
        has_construct = any(any(k in x['name'].lower() for k in ('unit', 'press', 'arm')) and not x['down'] for x in f['foes'])

        for i, foe in enumerate(f['foes']):
            ab, _, ac, adv = self._to_hit(h, foe)
            pct, why = _odds(ac - ab, adv), self._hit_why(foe)
            is_const = any(k in foe['name'].lower() for k in ('unit', 'press', 'arm'))
            plus = dm + (2 if (h['class'] == 'Hygienist' and is_const) else 0)
            dmg_str = '%dd%d%s' % (wn, ws, ('%+d' % plus) if plus else '')
            lbl = '%s: hit %s with %s (%d%%; %d of %d left)' % (h['name'], foe['name'], h['weapon']['name'], pct, foe['hp'], foe['max'])
            title = 'Strike %s' % foe['name']
            if len(title) > 42 and ' of the ' in title and sum(x['name'].split(' of the ')[0] == foe['name'].split(' of the ')[0] for x in f['foes']) == 1:      # 0.4.14 (by hand): three cards said "Strike the first steward of the..."
                title = title.split(' of the ')[0]
            if len(title) > 42:
                title = title[:39].rsplit(' ', 1)[0] + '...'
            detail = '%s attacks %s (%s): d20 %+d vs AC %d (%d%%%s, %s dmg; HP %d/%d).' % (
                h['name'], foe['name'], h['weapon']['name'], ab, ac, pct, ', the better of two dice: %s' % why if adv and why else ', with %s' % why if why else '', dmg_str, foe['hp'], foe['max'])
            if not foe['down']:
                playable_cards.append(self._make_card(
                    'fight hit %d' % i, lbl, 'ACT-HIT-%d' % (i + 1), 'Attack',
                    title, h['name'], '%d%% · %s' % (pct, dmg_str), detail, lbl, playable=True))
            else:
                dimmed_cards.append(self._make_card(
                    'fight hit %d' % i, lbl, 'ACT-HIT-%d' % (i + 1), 'Attack',
                    title, h['name'], '0/%d HP' % foe['max'], detail, lbl,
                    playable=False, reason='Target already down (0/%d HP)' % foe['max']))

        T, talk = f['F'].get('Talk'), self._talker()
        if talk:
            v, sk, dc, adv, _ = talk
            bonus = self._bonus(v, sk)
            pct = '~%d%%%s' % (_odds(dc - bonus, adv), ', the better of two dice: %s' % (self._two_why(v, sk) or 'a Technician') if adv else '')
            lbl = '%s: talk them down (%s DC %d, one try a round)' % (v['name'], sk, dc)
            playable_cards.append(self._make_card(
                'fight talk', lbl, 'ACT-TALK', 'Talk',
                'Talk Them Down', v['name'], 'No Roll' if self._sure(v, sk) else '%s DC %d' % (_SHORT_SKILL.get(sk, sk), dc),
                ('%s ends the encounter peacefully, without a roll (%s).' % (v['name'], self._sure(v, sk)) if self._sure(v, sk) else
                 '%s, d20 %+d vs DC %d (%s). One try a round; a No makes the next one %d harder.' % (sk, bonus, dc, pct, self.TALK_NO)) +
                (" It takes %s's turn." % v['name'].split()[0] if v is not h else '') + self._gift_said([(v, sk)]),
                lbl, playable=True))
        elif T:
            dc = T['dc'] + self.TALK_FIRST + self.TALK_NO * f.get('no', 0)
            dimmed_cards.append(self._make_card(
                'fight talk', 'Talk them down', 'ACT-TALK', 'Talk', 'Talk Them Down', 'All of you', 'Next Round',
                'It has been said once in this round. In the next it is DC %d.' % dc, 'Talk them down', playable=False, reason='Tried in this round (next round DC %d)' % dc))

        for i, A in enumerate(f['F'].get('Actions', [])):
            by = self._doer(A)
            if by:
                v, sk, dc, adv, _ = by
                bonus = self._bonus(v, sk)
                pct = '~%d%%%s' % (_odds(dc - bonus, adv), ', the better of two dice: %s' % (self._two_why(v, sk) or 'a Technician') if adv else '')
                lbl = '%s: %s (%s DC %d, one try a round)' % (v['name'], A['Text'], sk, dc)
                playable_cards.append(self._make_card(
                    'fight act %d' % i, lbl, 'ACT-OBJ-%d' % (i + 1), 'Action',
                    _cap(A['Text'].rstrip('.')), v['name'], 'No Roll' if self._sure(v, sk) else '%s DC %d' % (_SHORT_SKILL.get(sk, sk), dc),
                    ('%s does it without a roll (%s).' % (v['name'], self._sure(v, sk)) if self._sure(v, sk) else
                     '%s, d20 %+d vs DC %d (%s). One try a round; a No makes the next one %d harder.' % (sk, bonus, dc, pct, self.TALK_NO)) +
                    (" It takes %s's turn." % v['name'].split()[0] if v is not h else '') + self._gift_said([(v, sk)]),
                    lbl, playable=True))
            else:
                dimmed_cards.append(self._make_card(
                    'fight act %d' % i, _cap(A['Text']), 'ACT-OBJ-%d' % (i + 1), 'Action', _cap(A['Text'].rstrip('.')), 'All of you', 'Next Round',
                    'Something of the kind has been tried in this round. In the next it is DC %d.' % self._act_dc(A), _cap(A['Text']), playable=False, reason='Tried in this round (next round DC %d)' % self._act_dc(A)))
            if h['class'] == 'Technician' and 'off' in A['Text'].lower():
                lbl_os = '%s: Off Switch (simply turn it off, once a mission)' % h['name']
                if h['level'] >= 2 and self._feat_avail(h, 'off_switch'):
                    playable_cards.append(self._make_card(
                        'fight offswitch %d' % i, lbl_os, 'FEAT TC-L2', 'Feature',
                        'Off Switch', h['name'], 'Auto · 1/Msn',
                        'Technician Lv 2 feature: powers down the machine immediately with no check required.',
                        lbl_os, playable=True))
                else:
                    why = 'Unlocks at Level 2 (currently Lv %d)' % h['level'] if h['level'] < 2 else 'Spent for this mission (1/mission)'
                    dimmed_cards.append(self._make_card(
                        'fight offswitch %d' % i, lbl_os, 'FEAT TC-L2', 'Feature',
                        'Off Switch', h['name'], 'Lv 2 · 1/Msn',
                        'Technician Lv 2 feature: turns off one machine automatically once per mission.',
                        lbl_os, playable=False, reason=why))

        if h['class'] == 'Morale Officer':
            cha_m = max(1, rules.mod(h['scores']['Cha']))
            used_p = sum(1 for k in h.get('feat_used', []) if k.startswith('pep_'))
            left_p = max(0, cha_m - used_p)
            lbl_p = '%s: Pep Talk (lowest-HP ally gains 1d6%+d temp HP, %d/%d left)' % (
                h['name'], rules.mod(h['scores']['Cha']), left_p, cha_m)
            det_p = 'Morale Officer Lv 1 action: grants 1d6%+d temporary HP to the most injured standing Volunteer (%d/%d remaining).' % (
                rules.mod(h['scores']['Cha']), left_p, cha_m)
            if used_p < cha_m:
                playable_cards.append(self._make_card(
                    'fight peptalk', lbl_p, 'FEAT MO-L1', 'Feature',
                    'Pep Talk', h['name'], '%d/%d Left' % (left_p, cha_m), det_p, lbl_p, playable=True))
            else:
                dimmed_cards.append(self._make_card(
                    'fight peptalk', lbl_p, 'FEAT MO-L1', 'Feature',
                    'Pep Talk', h['name'], '0/%d Left' % cha_m, det_p, lbl_p,
                    playable=False, reason='All Pep Talks spent (%d/%d this mission)' % (cha_m, cha_m)))

        if h['class'] == 'Technician':
            dc_t = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Int'])
            lbl_t = '%s: Have You Tried (machine Wis save DC %d or loses next turn)' % (h['name'], dc_t)
            det_t = 'Technician Lv 1 action: %s rolls a Wisdom save vs DC %d or stalls for 1 round.' % (self._aim(True)['name'] if has_construct else 'a machine', dc_t)
            avail_round = self._feat_avail(h, 'have_you_tried_%d' % f['round'])
            if avail_round and has_construct:
                playable_cards.append(self._make_card(
                    'fight haveyoutried', lbl_t, 'FEAT TC-L1', 'Feature',
                    'Have You Tried', h['name'], 'Wis DC %d' % dc_t, det_t, lbl_t, playable=True))
            else:
                why = 'Already used in Round %d' % f['round'] if not avail_round else 'Requires an active machine or unit'
                dimmed_cards.append(self._make_card(
                    'fight haveyoutried', lbl_t, 'FEAT TC-L1', 'Feature',
                    'Have You Tried', h['name'], 'Wis DC %d' % dc_t, det_t, lbl_t,
                    playable=False, reason=why))

        if h['class'] == 'Caterer':
            lbl_c = '%s: Hot Plate (throw something hot: 1d6%+d fire)' % (h['name'], rules.mod(h['scores']['Con']))
            det_c = 'Caterer Lv 2 feature: hurls a hot plate at the lead foe for 1d6%+d fire damage (once a mission).' % rules.mod(h['scores']['Con'])
            if h['level'] >= 2 and self._feat_avail(h, 'hot_plate'):
                playable_cards.append(self._make_card(
                    'fight hotplate', lbl_c, 'FEAT CT-L2', 'Feature',
                    'Hot Plate', h['name'], '1d6%+d Fire' % rules.mod(h['scores']['Con']), det_c, lbl_c, playable=True))
            else:
                why = 'Unlocks at Level 2 (currently Lv %d)' % h['level'] if h['level'] < 2 else 'Spent for this mission (1/mission)'
                dimmed_cards.append(self._make_card(
                    'fight hotplate', lbl_c, 'FEAT CT-L2', 'Feature',
                    'Hot Plate', h['name'], 'Lv 2 · 1/Msn', det_c, lbl_c, playable=False, reason=why))

        if h['class'] == 'Lift Attendant':
            dc_d = 8 + rules.prof(h['level']) + rules.mod(h['scores']['Cha'])
            lbl_d = '%s: Doors Closing (shut door on a foe, Dex save DC %d or held 1 round)' % (h['name'], dc_d)
            det_d = 'Lift Attendant Lv 3 feature: %s rolls a Dexterity save vs DC %d or is held 1 round (once a mission).' % (self._aim()['name'], dc_d)
            if h['level'] >= 3 and self._feat_avail(h, 'doors_closing'):
                playable_cards.append(self._make_card(
                    'fight doors', lbl_d, 'FEAT LA-L3', 'Feature',
                    'Doors Closing', h['name'], 'Dex DC %d' % dc_d, det_d, lbl_d, playable=True))
            else:
                why = 'Unlocks at Level 3 (currently Lv %d)' % h['level'] if h['level'] < 3 else 'Spent for this mission (1/mission)'
                dimmed_cards.append(self._make_card(
                    'fight doors', lbl_d, 'FEAT LA-L3', 'Feature',
                    'Doors Closing', h['name'], 'Lv 3 · 1/Msn', det_d, lbl_d, playable=False, reason=why))

        q = h.get('quirk')
        if q in ('Machine Whisperer', 'Soothing Voice', 'Small Fire'):
            q_desc = {
                'Machine Whisperer': 'a construct does nothing next turn',
                'Soothing Voice': 'one officer, clerk or unit stops for one round to listen',
                'Small Fire': 'startle a foe with a candle-flame distraction',
            }[q]
            lbl_q = '%s: %s (%s)' % (h['name'], q, q_desc)
            det_q = 'Quirk action (%s): %s. It will be %s. Free once per mission.' % (q, q_desc, self._aim(q == 'Machine Whisperer')['name'])
            if h.get('quirk_uses', 0) == 0 and (q != 'Machine Whisperer' or has_construct):
                playable_cards.append(self._make_card(
                    'fight quirk', lbl_q, 'QUIRK-ACT', 'Quirk',
                    q, h['name'], 'Free 1/Msn', det_q, lbl_q, playable=True))
            else:
                why = 'Free mission Quirk already spent' if h.get('quirk_uses', 0) > 0 else 'Requires an active construct target'
                dimmed_cards.append(self._make_card(
                    'fight quirk', lbl_q, 'QUIRK-ACT', 'Quirk',
                    q, h['name'], 'Quirk', det_q, lbl_q, playable=False, reason=why))

        playable_cards += self._class_cards()
        deck = self._hand_cards()                                  # the two in hand come right after the blows and the talking, so that they are on the first page of the tray
        at = next((k for k, c in enumerate(playable_cards) if c['form_code'].startswith(('FEAT', 'QUIRK'))), len(playable_cards))
        playable_cards[at:at] = [c for c in deck if c['playable']]
        dimmed_cards = [c for c in deck if not c['playable']] + dimmed_cards
        if f['F'].get('Run'):
            lbl_r = 'Everyone: run for the stairs'
            playable_cards.append(self._make_card(
                'fight run', lbl_r, 'ACT-EXIT', 'Action',
                'Run for the Stairs', 'All Volunteers', 'Retreat',
                'Withdraws the entire Volunteer team from the encounter immediately.',
                lbl_r, playable=True))

        return playable_cards + self._yours() + dimmed_cards

    def card_options(self):
        """GEM-32: Shared structured card model for both pygame view and text console.
        Playable entries always match self.options() 1-for-1 in order; consumes zero RNG."""
        if self.hold:
            return self._hold_cards()
        W = data('welcome')
        s = self.screen
        if s == 'welcome':
            return [self._make_card(
                'ring', 'Ring the bell.', 'INTAKE-00', 'Intake',
                'Ring the Desk Bell', 'Applicant', 'Begin Intake',
                'Wakes the speaker in the desk lamp on Level 39 to begin Volunteer intake.',
                'Ring the bell on SUNNY\'s intake desk (PLEASE RING ONCE).')]
        if s == 'style':
            notes = {
                'story': 'Foes step down 1 rank; downed Volunteers stand back up at 1 HP without burning a Spare.',
                'thick': 'Standard Cheerwell rules: 5 Spares, Gap rolls on reprint, and full enemy ranks.',
                'master': 'Foes hit harder (+1 hit, +10% HP) and every Frown incident adds +1 extra Frown.',
            }
            titles = {'story': 'Story-Heavy Pace', 'thick': 'In the Thick of It', 'master': 'Master Clearance'}
            return [self._make_card(
                'style %s' % k, W['Styles'][k], 'STYLE-%02d' % (i + 1), 'Intake',
                titles.get(k, k.title()), 'Campaign Rule', rules.STYLE_NAME[k],
                notes.get(k, W['Styles'][k]), W['Styles'][k]) for i, k in enumerate(rules.STYLES)]
        if s == 'dice':
            return [
                self._make_card(
                    'dice own', W['DiceOwn'], 'DICE-OWN', 'Intake',
                    'Roll My Own Physical d20', 'Tabletop Mode', 'Manual d20',
                    'You roll a real d20 for every card that needs one, and put the number in. SUNNY rolls for the rest of the team and for everybody else.',
                    W['DiceOwn']),
                self._make_card(
                    'dice sunny', W['DiceSunny'], 'DICE-SUN', 'Intake',
                    'Let SUNNY Roll Automatically', 'Standard Mode', 'Auto d20',
                    'SUNNY rolls every d20 deterministically from the campaign seed and logs the full math.',
                    W['DiceSunny']),
            ]
        if s == 'name':
            return [self._make_card(
                'name ?', '(type your name)', 'BOX-01', 'Intake',
                'Box 1: Volunteer Name', 'Regulation Pen', 'Type + Enter',
                'Type your Volunteer\'s name (up to 24 characters) and press Enter to file Box 1.',
                'Enter your public Volunteer name on Form 1-A, Box 1.')]
        if s == 'class':
            cards = []
            for i, c in enumerate(sheet.book()['Classes'], 1):
                lbl = '%s (hit die d%d; saves %s). %s' % (c['Name'], c['HitDie'], ', '.join(c['Saves']), does(c['Name'], 1))
                cards.append(self._make_card(
                    'class %s' % c['Name'], lbl, 'CLASS-%02d' % i, 'Intake',
                    c['Name'], 'Box 2 · Public Class', 'd%d · %s' % (c['HitDie'], '/'.join(c['Saves'])),
                    'Hit Die d%d · Saves: %s · Skills: %s.' % (c['HitDie'], ', '.join(c['Saves']), ', '.join(sheet.shown(k) for k in c['Skills'])),
                    does(c['Name'], 1)))
            return cards
        if s == 'scores':
            placed = self.form.get('placed', {})
            left = [v for v in rules.STANDARD_ARRAY if v not in placed.values()]
            nxt = left[0]
            mod_s = '%+d' % rules.mod(nxt)
            cls_nm = self.form.get('class', 'Volunteer')
            says = data('skills')['Abilities']
            saves = sheet.klass(cls_nm)['Saves'] if self.form.get('class') else []
            playable = [
                self._make_card(
                    'score %s %d' % (a, nxt), 'Put %d in %s' % (nxt, a), 'SCORE-%s' % a.upper(), 'Intake',
                    '%d in %s' % (nxt, says[a][0]), 'Box 3 · Standard Array', '%s (%s)' % (a, mod_s),
                    'Places %d (%s to its checks) into %s. Still to place: %s.%s' % (
                        nxt, mod_s, says[a][0], ', '.join(map(str, left)), ' %s leans on it.' % _cap(_a(cls_nm)) if a in saves else ''),
                    says[a][1])
                for a in ORDER if a not in placed
            ]
            auto_lbl = 'Lay them out the usual way for %s' % _a(cls_nm)
            order_preview = ', '.join('%s %d' % (a, v) for a, v in zip(sheet.best_order(sheet.klass(cls_nm)), rules.STANDARD_ARRAY))
            playable.insert(0, self._make_card(
                'score auto', auto_lbl, 'SCORE-AUTO', 'Intake',
                'The Usual Way for %s' % _a(cls_nm), 'Box 3 · All Six at Once', 'Quick',
                'Fills all six boxes: %s.' % order_preview, auto_lbl + '. You can also place them one at a time, with the other cards.'))
            dimmed = [
                self._make_card(
                    'score %s %d' % (a, placed[a]), 'Put %d in %s' % (placed[a], a), 'SCORE-%s' % a.upper(), 'Intake',
                    '%s: %d (%+d)' % (a, placed[a], rules.mod(placed[a])), 'Box 3 · Filed', 'Filed %d' % placed[a],
                    '%s is already recorded at %d (modifier %+d).' % (a, placed[a], rules.mod(placed[a])),
                    'Ability box %s has already been filled in.' % a,
                    playable=False, reason='Already assigned %d in Box 3' % placed[a])
                for a in ORDER if a in placed
            ]
            return playable + dimmed
        if s == 'skills':
            cls = sheet.klass(self.form['class'])
            picked = list(self.form.get('skills', []))
            scores = self.form.get('placed', {})
            playable = []
            dimmed = []
            for i, k in enumerate(cls['Skills'], 1):
                ab = sheet.book()['Skills'].get(k, '?')
                lbl, name = '%s (%s)' % (sheet.shown(k), ab), sheet.shown(k)
                sc_val = scores.get(ab, 10)
                tot_b = rules.mod(sc_val) + rules.prof(1)
                det = 'Proficiency (+2) + %s (%d, %+d) = %+d total check bonus (%d/2 skills chosen).' % (
                    ab, sc_val, rules.mod(sc_val), tot_b, len(picked))
                if k not in picked:
                    playable.append(self._make_card(
                        'skill %s' % k, lbl, 'SKILL-%02d' % i, 'Intake',
                        name, 'Box 4 · %s Skill' % self.form['class'], '%s %+d' % (ab, tot_b),
                        det, data('skills')['Skills'].get(k, 'Train %s (%s) as one of your two class proficiencies.' % (name, ab))))
                else:
                    dimmed.append(self._make_card(
                        'skill %s' % k, lbl, 'SKILL-%02d' % i, 'Intake',
                        name, 'Box 4 · Selected', 'Chosen (%s %+d)' % (ab, tot_b),
                        det, '%s (%s) is already checked on Box 4.' % (name, ab),
                        playable=False, reason='Already selected on Box 4'))
            return playable + dimmed
        if s == 'sign':
            return [self._make_card(
                'sign', 'Sign the form.', 'BOX-07', 'Intake',
                'Sign Form 1-A', self.form.get('name', 'Volunteer'), '5 Spares · 1 Star',
                'Finalizes your Volunteer file, issues your three Lv 1 teammates, and records 5 Vats Spares.',
                'Sign Box 7 to accept your Volunteer grade and meet your assigned team.'), self._make_card(
                'fresh', 'Ask for a fresh form.', 'BOX-00', 'Intake',
                'Ask for a Fresh Form', self.form.get('name', 'Volunteer'), 'Boxes 2 to 4',
                'Keeps your name. Your class, abilities and skills are filled in again.',
                'Nothing has been signed yet, so nothing has happened yet.')]
        if s == 'envelope':
            me_nm = self.team[0]['name'] if self.team else 'Volunteer'
            return [self._make_card(
                'envelope', 'Open the plain envelope.', 'ENV-01', 'Intake',
                'Open the Plain Envelope', me_nm, 'Quirk + Club',
                'Deals an unregistered Quirk, a secret Club affiliation, and your folded Mission 1 secret order.',
                'Open the unmarked envelope waiting beside SUNNY\'s desk.')]
        if s == 'orders':
            me_nm = self.team[0]['name'] if self.team else 'Volunteer'
            return [self._make_card(
                'begin', 'Go down to the briefing room on level 38.', 'BRIEF-38', 'Intake',
                'Report to Briefing Room', me_nm, 'Level 38 · M1',
                'Takes the team down to the former laundry on Level 38 to begin Mission 1.',
                'Pocket your secret order slip and descend to Level 38.')]
        if s == 'scene':
            return self._scene_card_options()
        if s == 'fight':
            return self._fight_card_options()
        if s == 'debrief':
            me = self.team[0]
            if 'order-said' not in self.flags:
                did, B = self.order_done(), orders_book()['Debrief']
                return [
                    self._make_card(
                        'order done', 'Say you did it.', 'ORDER-YES', 'Debrief',
                        'Say You Did It', me['name'], '+1 Smile' if did else '+1 Smile · a Lie',
                        B['Done'] if did else B['Lie'].replace('a Frown', self._fr(1, True)),
                        'Tell SUNNY that you did what your slip asked.'),
                    self._make_card(
                        'order not', 'Say you did not.', 'ORDER-NO', 'Debrief',
                        'Say You Did Not', me['name'], 'Too Modest' if did else 'The Truth',
                        B['Modest'] if did else 'No Smile, no Frown.',
                        'Tell SUNNY that you did not do what your slip asked.'),
                ]
            if self.report:
                return self._report_cards()
            if self.deck_view:
                return self._deck_cards_options()
            playable = []
            dimmed = []
            if me['smiles'] >= rules.REVIEW_SMILES and 'reviewed' not in self.flags and me['stars'] < rules.STAR_MAX:
                lbl5, more = self._review_label(me, 0), me.get('reviews', 0)
                playable.append(self._make_card(
                    'review 5', lbl5, 'REV-05', 'Debrief',
                    'Standard Star Review', me['name'], '5 Smiles · %d%%' % min(95, (11 + more) * 5),
                    'Spends 5 Smiles (keeps %d): d20%s >= 10 promotes %s from %d to %d Stars.%s' % (
                        me['smiles'] - rules.REVIEW_SMILES, ' + %d' % more if more else '', me['name'], me['stars'], me['stars'] + 1,
                        ' SUNNY has considered you before, and remembers: +%d.' % more if more else ' If it fails, the next one has +1.'),
                    lbl5))
                for extra in range(1, me['smiles'] - rules.REVIEW_SMILES + 1):
                    sp = rules.REVIEW_SMILES + extra
                    pct = min(95, (11 + extra + more) * 5)
                    lbl_b = self._review_label(me, extra)
                    playable.append(self._make_card(
                        'review %d' % sp, lbl_b, 'REV-%02d' % sp, 'Debrief',
                        'Bolstered Review (+%d)' % extra, me['name'], '%d Smiles · %d%%' % (sp, pct),
                        'Spends %d Smiles for +%d bonus (d20 + %d >= 10, %d%% chance) to reach %d Stars.' % (
                            sp, extra, extra + more, pct, me['stars'] + 1),
                        lbl_b))
            else:
                if 'reviewed' in self.flags:
                    why = 'Review already filed at this debrief'
                elif me['stars'] >= rules.STAR_MAX:
                    why = 'Already at maximum grade (%d Stars)' % rules.STAR_MAX
                else:
                    why = 'Needs %d Smiles (you have %d)' % (rules.REVIEW_SMILES, me['smiles'])
                lbl_dim = 'Ask SUNNY for a standard Review (spend 5 Smiles; d20 of 10 or more: up a star).'
                dimmed.append(self._make_card(
                    'review 5', lbl_dim, 'REV-05', 'Debrief',
                    'Standard Star Review', me['name'], '5 Smiles Needed',
                    'Requires 5 Smiles (currently %d Smiles, %d Stars). Rolls d20 >= 10 for +1 Star.' % (
                        me['smiles'], me['stars']),
                    lbl_dim, playable=False, reason=why))
            playable += self._file_cards()
            pend = self.pending_commendation_stars(me)
            if pend:
                st_p = pend[0]
                elig_n = sum(1 for c in ability_cards()['commendation_cards']
                             if _card_unlocked(c, me.get('level', 1), me.get('stars', 1)) and c['id'] not in (me.get('commendations') or []))
                lbl_cm = 'Commendation Deck: swap in a card (%d-Star tier ready).' % st_p
                playable.append(self._make_card(
                    'commend', lbl_cm, 'COMM-DECK', 'Commendation',
                    'Commendation Deck Swap', me['name'], '%d Eligible' % elig_n,
                    'Open the Shared Commendation Deck (%d-Star grade or lower). Swap 1 slot in your deck for a Commendation card.' % st_p,
                    'Your new Star grade lets you swap 1 card for a Commendation card. They are for the table game: no fight in here deals them yet.'))
            cls_u = len(self.unlocked_deck(me))
            com_u = len(me.get('commendations') or [])
            com_w = 'Commendation' if com_u == 1 else 'Commendations'
            sw_u = len(me.get('swapped_cards') or [])
            lbl_dk = 'Open your Volunteer card pool (%d/10 class cards unlocked, %d %s).' % (cls_u, com_u, com_w)
            det_dk = (
                'Browse all 10 %s expansion cards (%d unlocked, %d swapped out for %d %s) and 16 Shared Commendation cards.'
                % (me['class'], cls_u, sw_u, com_u, com_w)
                if com_u else
                'Browse all 10 %s expansion cards (Init, Top/Bottom, LOST) and 16 Shared Commendation cards.' % me['class'])
            cards_card = self._make_card(
                'cards', lbl_dk, 'DECK-V2', 'Deck',
                'Your Card Folder (%d/10)' % cls_u, me['name'], 'Lv %d · %d %s' % (me['level'], me['stars'], 'Star' if me['stars'] == 1 else 'Stars'),
                det_dk,
                'Read what you have and what comes next. These cards are for the table game: no fight in here deals them yet.')
            for A in self.offers():
                st = A['Id'][0] == 'S'
                zone = next(iter(A['Scenes'].values()))['Zone']
                playable.append(self._make_card(
                    'aside %s' % A['Id'], '%s: %s. %s' % ('Side story' if st else 'Odd job', A['Title'], A['Summary']),
                    'NOTICE %s' % A['Id'], 'Side Story' if st else 'Odd Job', A['Title'], 'All Volunteers',
                    'The %s' % zone if st else 'The %s DC %d' % (zone, rules.DC_BY_ZONE[zone]),
                    'A side story, before the next mission. You come back to this debrief.' if st
                    else 'Two short scenes, before the next mission. The last check: a Smile each, or %s for whoever did it.%s' % (self._fr(1, True), ' One odd job to a debrief.' if self.mi > 2 else ''),
                    A['Summary']))
            if self.mi + 1 < len(self.missions):
                nxt = data(self.missions[self.mi + 1])
                lbl_n = 'Next: Mission %d, %s.' % (self.mi + 2, nxt['Title'])
                playable.append(self._make_card(
                    'next', lbl_n, 'NEXT-M%d' % (self.mi + 2), 'Debrief',
                    'Mission %d: %s' % (self.mi + 2, nxt['Title']), 'All Volunteers', 'Tea Break + Deploy',
                    'A night in the bunks and a tea break: hit points, class gifts and shredded cards come back. Then Mission %d.' % (self.mi + 2),
                    lbl_n))
                lbl_e = 'Go home. (Stop here for today.)'
                playable.append(self._make_card(
                    'end', lbl_e, 'END-SAVE', 'Debrief',
                    'Stand Down for Today', 'Session Exit', 'End Session',
                    'Ends today\'s session. Your team is kept as it stands, and you can carry on from this same debrief.',
                    lbl_e))
            else:
                lbl_e = 'Go home. (The end of the missions so far.)'
                playable.append(self._make_card(
                    'end', lbl_e, 'END-ACT1', 'Debrief',
                    'Close the File', 'All Volunteers', 'Campaign Complete',
                    'Concludes Mission 6 and records your Volunteer team\'s final Stars, Smiles, Frowns, and Spares.',
                    lbl_e))
            playable.append(cards_card)
            return playable + dimmed
        if s == 'over' and self.gone:
            return [self._make_card(
                'end', 'Go back to the desk on level 39.', 'FILE-CLOSED', 'Debrief',
                'Back to the Desk', 'Level 39', 'File Closed',
                'The team is retired. The desk is open for a new Volunteer.',
                'Go back to the desk on level 39, where the bell is.')]
        return []

    def to_json(self):
        return {
            'seed': self.seed, 'dice': self.dice.state(), 'screen': self.screen, 'style': self.style,
            'own_dice': self.own_dice, 'team': copy.deepcopy(self.team), 'form': copy.deepcopy(self.form),
            'scene': self.scene, 'done': sorted((list(x) for x in self.done), key=str), 'flags': sorted(self.flags),
            'fight': None if not self.fight else copy.deepcopy(dict(self.fight, acted=sorted(self.fight['acted'], key=str))),
            'day': self.day, 'mi': self.mi, 'ever': sorted(self.ever), 'report': copy.deepcopy(self.report), 'hold': copy.deepcopy(self.hold), 'favour': copy.deepcopy(self.favour), 'opinion': self.opinion, 'mine': self.mine, 'heard': dict(self.heard),
            'deck_view': self.deck_view,
            'log': list(self.log[-200:]),                        # GEM-560: a loaded game shows its story
        }

    @classmethod
    def from_json(cls, j):
        w = cls(j['seed'])
        w.dice.set_state(j['dice'])
        for k in ('screen', 'style', 'own_dice', 'scene', 'day'):
            setattr(w, k, j[k])
        w.team = [sheet.in_hand(v) for v in copy.deepcopy(j['team'])]
        w.form = copy.deepcopy(j['form'])
        w.mi = j.get('mi', 0)
        w.mission = data(w.missions[w.mi])
        w.done = set(tuple(x) for x in j['done'])
        w.flags = set(j['flags'])
        w.ever = set(str(x) for x in j.get('ever') or [])       # before 0.4.4 nobody wrote it down
        w.report = copy.deepcopy(j.get('report'))               # before 0.4.7 nobody reported anybody
        w.hold = copy.deepcopy(j.get('hold'))                   # before 0.4.8 no card waited for a Smile
        w.favour = copy.deepcopy(j.get('favour'))               # before 0.4.9 a Club gave nothing
        w.opinion = bool(j.get('opinion'))
        w.heard = {str(k): int(v) for k, v in (j.get('heard') or {}).items()}       # before 0.4.14 nobody counted
        w.mine = bool(j.get('mine'))                            # before 0.4.13 nobody put a hand up
        dv = j.get('deck_view')
        w.deck_view = dv if (dv in ('cards', 'commend') or isinstance(dv, str) and ability_card_by_id(dv[5:]) and dv.startswith('give:')) and w.screen == 'debrief' else None
        w._settle()
        if w.scene:
            w.flags.add('been-' + w.scene)
        if w.mi == 5 and 'waited' in w.flags:                   # they waited in the file room
            w.flags.add('been-s3')
        w.log = [str(x) for x in j.get('log') or []]            # 0.4.2 kept none
        if j['fight']:
            f_copy = copy.deepcopy(j['fight'])
            f_copy['acted'] = set(f_copy['acted'])
            w.fight = f_copy
            if 'hands' not in f_copy:                           # before 0.4.20 nobody held a card
                w._deal_hands()
        return w

    def save(self, path):
        """One plain file. It is written beside the old one and swapped in, so a write cut short never costs the save before it.
        The PC window keeps its saves through saves.Shelf."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(self.to_json(), f)
        os.replace(path + '.tmp', path)

    @classmethod
    def load(cls, path):
        with open(path, encoding='utf-8') as f:
            return cls.from_json(json.load(f))

