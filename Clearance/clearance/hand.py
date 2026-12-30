"""0.4.20 (Gandor, 12-28 14:13): the 96 deck cards in this game's own fights, which have no squares.

Each Volunteer holds two cards of what they have unlocked, dealt in order and not by dice, and may play one of them a fight, in place of
the plain blow. A card played is down for the mission. What a card does here stands in data/hand.json, and says() reads it out, so that
what a card says and what it does cannot part.  World is made of this and of world.py."""
import json
import os

from . import rules, sheet

_HAND = {}
OWN = {'Courier': 'Dex', 'Technician': 'Int', 'Morale Officer': 'Cha', 'Hygienist': 'Str', 'Archivist': 'Int', 'Caterer': 'Con', 'Lift Attendant': 'Cha', 'Safety Steward': 'Con'}
SAVE = {'Str': ('Strength', 1), 'Dex': ('Dexterity', 1), 'Con': ('Constitution', 1), 'Int': ('Intelligence', 0), 'Wis': ('Wisdom', 0), 'Cha': ('Charisma', 0)}
RIDER = {
    'worse': 'their next blow takes the worse of two dice', 'off': 'their next blow is 2 worse', 'ac': 'they are 1 easier to hit for the rest of the round',
    'open': 'the next blow at them takes the better of two dice', 'mine': 'their next blow is at {me}', 'clip': 'their next blow takes the worse of two dice, unless it is at {me}',
    'skip': 'they lose their next turn', 'spark': 'somebody beside them takes 2', 'off for good': 'it is off, for the rest of the fight',
}
NOW = {
    'worse': '{Foe} is off balance: the worse of two dice, next time.', 'off': '{Foe} is a step out of place: 2 worse, next time.', 'ac': '{Foe} is 1 easier to hit for the rest of the round.',
    'open': 'There is an opening: the next blow at {foe} takes the better of two dice.', 'mine': '{Foe} has eyes for {me} only.', 'clip': '{Foe} is on a short strap, and {me} holds the other end.',
    'skip': '{Foe} will not be doing anything about it for a moment.',
}


def cards():
    if not _HAND:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'hand.json'), encoding='utf-8') as f:
            _HAND.update(json.load(f)['Cards'])
    return _HAND


def machine(foe):
    return any(k in foe['name'].lower() for k in ('unit', 'press', 'arm'))


def _cap(s):
    return s[:1].upper() + s[1:]


def _of(d, v):
    """[1, 8, 'Dex'] of somebody: (1, 8, 3)."""
    p = d[2] if len(d) > 2 else 0
    return d[0], d[1], v['level'] if p == 'level' else p if isinstance(p, int) else rules.mod(v['scores'][p])


def _dice(d, v):
    n, s, p = _of(d, v)
    return '%dd%d%s' % (n, s, '%+d' % p if p else '') if n else '%d' % p


def _list(L):
    return L[0] if len(L) == 1 else ', '.join(L[:-1]) + ' and ' + L[-1]


def _whom(n, me):
    return {'all': 'All of you', 'self': _cap(me), 'both': '%s and whoever has the fewest hit points' % _cap(me), 1: 'Whoever has the fewest hit points', 2: 'The two of you with the fewest hit points'}[n]


def says(cid, v, me='you'):
    """What the card does in a fight here, in whole sentences. me: 'you', or the name of whoever holds it."""
    C, out, own = cards()[cid], [], OWN[v['class']]
    dc = 8 + rules.prof(v['level']) + rules.mod(v['scores'][own])

    def rider(L):
        return ', and '.join(RIDER[r] for r in L if isinstance(r, str)).format(me=me)

    def team(D):
        s = []
        A, G, N = D.get('ally'), D.get('guard'), D.get('next')
        if A:
            one = A['n'] in (1, 'self') and not (A['n'] == 'self' and me == 'you')
            get = 'gets' if one else 'get'
            if 'heal' in A:
                s.append('%s %s %s hit points back%s.' % (_whom(A['n'], me), get, _dice(A['heal'], v), ', and stands up if they are down' if A.get('up') else ''))
            else:
                s.append('%s %s %s hit points on top, for this fight.' % (_whom(A['n'], me), get, _dice(A['temp'], v)))
        if G:
            one = G['n'] == 1 or G['n'] == 'self' and me != 'you'
            s.append('%s %s %d harder to hit, until %s.' % (_whom(G['n'], me), 'is' if one else 'are', G['ac'], 'the fight ends' if G.get('all') else 'the other side has moved'))
        if N:
            what = _list(['takes the better of two dice'] * bool(N.get('adv')) + ['has +%d to hit' % N.get('plus', 0)] * bool(N.get('plus')) + ['has 1d%d on top of the die' % N.get('die', 0)] * bool(N.get('die')))
            s.append('The next blow by any of you %s.' % what)
        return s

    B = C.get('hit')
    if B is not None:
        t = 'Two blows' if B.get('twice') else 'A blow'
        t += {None: '', 1: ', with the better of two dice', 'first': ', with the better of two dice if nobody has moved before %s this round' % me, 'later': ', with the better of two dice from round 2 on',
              'low': ', with the better of two dice against rank 2 or less', 'off': ', with the better of two dice if they are off balance'}[B.get('adv')]
        if B.get('plus'):
            t += ', with +%d to hit' % B['plus']
        if B.get('ab'):
            t += ', by %s' % SAVE[B['ab']][0]
        if B.get('die'):
            t += ', for %s' % _dice(B['die'] + [B.get('ab', 0)], v)
        if B.get('more'):
            t += ', and %dd%d more if it lands' % tuple(B['more'])
        if B.get('crowd'):
            t += ', and %dd%d more if there is somebody behind them' % tuple(B['crowd'])
        m = (['+%d to hit' % B['mplus']] if B.get('mplus') else []) + (['%d more' % B['mdmg']] if B.get('mdmg') else []) + (['%dd%d more' % tuple(B['mmore'])] if B.get('mmore') else [])
        if m:
            t += '; against a machine, %s' % _list(m)
        out.append(t + '.')
        if B.get('again'):
            out.append('If somebody goes down, another blow at the next.')
        for r in C.get('on', []):
            if isinstance(r, str):
                out.append('If it lands, %s.' % rider([r]))
            elif 'machine' in r:
                out.append('If it lands on a machine, %s.' % rider(r['machine']))
            elif 'save' in r:
                out.append('If it lands, they make a %s save against DC %d, or %s.' % (SAVE[r['save']][0], dc, rider(r['fail'])))
            else:
                out += ['If it lands: ' + s[:1].lower() + s[1:] for s in team(r)]
        if C.get('drop'):
            out += ['If somebody goes down: ' + s[:1].lower() + s[1:] for s in team({'ally': C['drop']})]
    F = C.get('foe')
    if F:
        who = {1: 'One of them', 2: 'Two of them', 'all': 'Each of them'}[F['n']] if not F.get('only') else 'A machine%s' % (' of rank %d or less' % F['rank'] if F.get('rank') else '')
        fail = rider(F.get('fail', []))
        dmg = 'they take %s' % _dice(F['dmg'], v) if F.get('dmg') else ''
        if F.get('save'):
            what = (dmg + (', and ' + fail if fail else '')) if dmg else fail
            save = '%s %s save' % ('an' if F['save'] == 'Int' else 'a', SAVE[F['save']][0])
            out.append('%s %s against DC %d, or %s%s.' % (who, ('makes ' if F['n'] == 1 else 'each make ' if F['n'] == 2 else 'makes ') + save, dc, what, ' (half, if they save)' if F.get('half') else ''))
        else:
            out.append('%s, with no roll: %s.' % (who, fail))
    out += team(C)
    if C.get('every'):
        out.append('Every blow by any of you has +%d to hit for the rest of the round.' % C['every'])
    if C.get('free'):
        X = C['free']
        out.append('%s strikes at once, with the better of two dice%s, and still has a turn.' % ('Whoever hits hardest' if X['n'] == 1 else 'Everybody else', ' and %dd%d more' % tuple(X['more']) if X.get('more') else ''))
    if C.get('shield'):
        out.append('The first of their blows that lands does nothing, and whoever it was meant for has %s hit points on top, for this fight.' % _dice(C['shield'], v))
    if C.get('stamp'):
        out.append('The next miss by any of you %s.' % ('is a hit' if C['stamp'] == 'hits' else 'is rolled again'))
    if C.get('again'):
        out.append({'self': '%s may play one more card in this fight.' % _cap(me), 'ally': 'Somebody who has played a card in this fight may play one more.', 'all': 'All of you may play one more card in this fight.'}[C['again']])
    return ' '.join(out)


class Hand(object):
    """The part of World that deals the deck cards and plays them."""

    # ---- dealing
    def deck_of(self, v):
        """The ids of what somebody could be dealt: their class cards, without the ones they gave for a Commendation, and the Commendations."""
        gone = v.get('swapped_cards') or []
        return [c['id'] for c in self.unlocked_deck(v) if c['id'] not in gone] + list(v.get('commendations') or [])

    def _fits(self, cid, foes):
        C = cards()[cid]
        F, B = C.get('foe') or {}, C.get('hit') or {}
        if B.get('mplus') or any(isinstance(r, dict) and 'machine' in r for r in C.get('on', [])):      # against anybody else it is a plain blow, or less
            return any(machine(x) for x in foes)
        return F.get('only') != 'machine' or any(machine(x) and x['rank'] <= F.get('rank', 99) for x in foes)

    def _deal_hands(self):
        """Two cards each: what is new first, and then what has waited longest. A card for machines waits for a machine."""
        f = self.fight
        f['hands'], f['played'], f['guard'] = {}, {}, {}
        for v in self.team:
            if v.get('retired'):
                continue
            deck, q = self.deck_of(v), [c for c in v.get('deal') or []]
            q = [c for c in q if c in deck]
            q = [c for c in deck if c not in q] + q if v.get('deal') else list(deck)
            hand = [c for c in q if c not in (v.get('cards_down') or []) and self._fits(c, f['foes'])][:2]
            v['deal'] = [c for c in q if c not in hand] + hand
            f['hands'][v['name']] = hand

    def hand_of(self, v):
        """What somebody may still play in this fight."""
        f = self.fight
        if not f or f.get('played', {}).get(v['name'], 0) >= 1:
            return []
        return [c for c in f.get('hands', {}).get(v['name'], []) if c not in (v.get('cards_down') or [])]

    # ---- who it is for
    def _aims(self, cid):
        """Which foes a card could go at, where there is a choice to make; [] where there is none to make."""
        C, foes = cards()[cid], self.fight['foes']
        F = C.get('foe') or {}
        if C.get('hit') is None and F.get('n') != 1:
            return []
        return [i for i, x in enumerate(foes) if not x['down'] and (F.get('only') != 'machine' or machine(x) and x['rank'] <= F.get('rank', 99))]

    def _needy(self, n, me, up=False, temp=False):
        """All of you, you, or whoever has the fewest hit points; somebody who is down only for a card that stands them up."""
        if n == 'all':
            return self.up()
        if n == 'self':
            return [me]
        L = [v for v in self.team if not v['retired'] and (up or not v['down'])]
        L = sorted(L, key=lambda v: (not v['down'], v['hp'] + (v.get('temp_hp', 0) if temp else 0)))
        if n == 'both':
            return [me] + [v for v in L if v is not me and not v['down']][:1]
        if up or temp or n == 1 and len(L) < 2:
            return L[:n]
        hurt = [v for v in L if v['hp'] < v['max_hp']]
        return (hurt or L)[:n]

    def _no_use(self, cid, h):
        """Why a card would do nothing just now, or ''."""
        C = cards()[cid]
        A = C.get('ally') or {}
        if 'heal' in A and not C.get('hit') and not C.get('stamp') and all(v['hp'] >= v['max_hp'] for v in self._needy(A['n'], h, A.get('up'))):
            return 'Nobody is hurt yet' if A['n'] != 'self' else 'No need yet: every hit point is there'
        if C.get('again') == 'ally' and not self._again_for(h):
            return 'Nobody else has played a card in this fight yet'
        if C.get('again') == 'self' and not [c for c in self.hand_of(h) if c != cid]:
            return 'There is no other card in that hand'
        if C.get('free') and not [v for v in self.up() if v is not h]:
            return 'There is nobody else standing'
        if (C.get('foe') or {}).get('only') == 'machine' and not self._aims(cid):
            return 'There is no such machine left'
        return ''

    def _again_for(self, h):
        """Backup Battery: who gets another card, the one of them who will have a turn soonest."""
        f = self.fight
        L = [v for v in self.up() if v is not h and f['played'].get(v['name'], 0) >= 1 and [c for c in f['hands'].get(v['name'], []) if c not in (v.get('cards_down') or [])]]
        return L[0] if L else None

    # ---- a blow, plain or from a card
    def _to_hit(self, h, foe, C=None, mine=True):
        """(bonus, the dice's plus on damage, AC, two dice or not) for a blow by h at foe."""
        f, C = self.fight, C or {}
        ab, dm = sheet.attack_bonus(h)
        if C.get('ab'):
            dm = rules.mod(h['scores'][C['ab']])
            ab = rules.prof(h['level']) + dm
        N = f.get('next') or {}
        ab += C.get('plus', 0) + (C.get('mplus', 0) if machine(foe) else 0) + N.get('plus', 0) + f.get('every', 0)
        i = f['foes'].index(foe)
        a = C.get('adv')
        adv = bool(f.get('hazard') == i or N.get('adv') or foe.get('open') or a == 1 or a == 'first' and not f['acted'] or a == 'later' and f['round'] > 1
                   or a == 'low' and foe['rank'] <= 2 or a == 'off' and (foe.get('worse') or foe.get('off') or foe.get('skip')))
        return ab, dm, foe['ac'] - foe.get('easy', 0), int(adv)

    def _hit_why(self, foe):
        """What makes the next blow at this foe a better one, for the strike card."""
        f = self.fight
        N, w = f.get('next') or {}, []
        if f.get('hazard') is not None and f['foes'][f['hazard']] is foe:
            w.append('the yellow cone')
        if N.get('adv') or N.get('plus') or N.get('die'):
            w.append(N.get('by', 'a card'))
        if foe.get('open'):
            w.append(foe['open'])
        return _list(w) if w else ''

    def _goes_down(self, h, foe, out):
        f = self.fight
        foe['down'] = True
        h['sat'] = h.get('sat', 0) + 1
        if f['F'].get('BodyStops') and foe.get('body'):
            for x in f['foes']:
                if not x['down']:
                    x['down'] = True
                    out.append(' %s goes still.' % _cap(x['name']))

    def _strike(self, h, foe, out, C=None, what='attacks'):
        """One blow. C: what a card adds to it. True if it landed. The dice fall in the order that they always did."""
        f, F, C = self.fight, self.fight['F'], C or {}
        ab, dm, ac, adv = self._to_hit(h, foe, C)
        if F.get('Wool') and not f.get('wool'):
            f['wool'] = True
            adv = 1
            out.append('Granny Pruitt throws a ball of wool, for luck. (Advantage.)')
        N = f.pop('next', None) or {}
        two = foe.pop('open', None)
        if N.get('plus') or N.get('adv'):                           # by hand: a +5 came out of a +3, and nobody said why
            out.append('From %s: %s.' % (N.get('by', 'a card'), _list(['the better of two dice'] * bool(N.get('adv')) + ['+%d to hit' % N.get('plus', 0)] * bool(N.get('plus')))))
        elif two:
            out.append('From %s: the better of two dice.' % two)
        if N.get('die'):
            x = self.dice.d(N['die'], N.get('by', 'a card'))
            ab += x
            out.append('[ROLL] %s, d%d: +%d to hit.' % (N.get('by', 'A card'), N['die'], x))
        r = rules.check(self.dice, ab, ac, adv=adv, what='%s %s' % (h['name'], what), yours=True)
        if not r['ok'] and h.get('quirk') == 'Lucky' and h.get('quirk_uses', 0) == 0:
            _, ql = rules.quirk_use(h, self.dice)
            out += ['[ROLL] %s at %s: d20 %s %+d = %d vs AC %d. MISS.' % (h['name'], foe['name'], rules.said(r), ab, r['total'], ac)] + ql
            r = rules.check(self.dice, ab, ac, adv=adv, what='%s %s, the Lucky roll' % (h['name'], what), yours=True)
        out.append('[ROLL] %s at %s: d20 %s %+d = %d vs AC %d. %s.' % (h['name'], foe['name'], rules.said(r), ab, r['total'], ac, 'HIT' if r['ok'] else 'MISS'))
        S = f.get('stamp')
        if not r['ok'] and S:
            f.pop('stamp')
            if S['how'] == 'hits':
                r['ok'] = True
                out.append('%s: it had been approved in advance. It is a hit.' % S['by'])
            else:
                out.append('%s: once more, then.' % S['by'])
                r = rules.check(self.dice, ab, ac, adv=adv, what='%s %s, once more' % (h['name'], what), yours=True)
                out.append('[ROLL] %s at %s: d20 %s %+d = %d vs AC %d. %s.' % (h['name'], foe['name'], rules.said(r), ab, r['total'], ac, 'HIT' if r['ok'] else 'MISS'))
        if not r['ok']:
            out.append(self._blow('CardMiss' if C.get('card') else 'Miss', h['name'], foe['name'], h['weapon']['name']))
            return False
        n, s = C.get('die') or h['weapon']['dmg']
        m = machine(foe)
        dmg = rules.roll_dmg(self.dice, (n, s, dm), 'damage') + (2 if h['class'] == 'Hygienist' and m else 0)
        if r['d20'] == 20:
            dmg += rules.roll_dmg(self.dice, (n, s, 0), 'critical')
        if C.get('more'):
            dmg += rules.roll_dmg(self.dice, tuple(C['more']) + (0,), 'the card')
        if C.get('crowd') and sum(not x['down'] for x in f['foes']) > 1:
            dmg += rules.roll_dmg(self.dice, tuple(C['crowd']) + (0,), 'the card')
        if m:
            dmg += C.get('mdmg', 0) + (rules.roll_dmg(self.dice, tuple(C['mmore']) + (0,), 'the card') if C.get('mmore') else 0)
        foe['hp'] = max(0, foe['hp'] - max(1, dmg))
        out.append('%s %d damage. %s' % (
            self._blow('CardHit' if C.get('card') else 'Best' if r['d20'] == 20 else 'Machine' if h['class'] == 'Hygienist' and m else 'Hit', h['name'], foe['name'], h['weapon']['name']), max(1, dmg),
            self._falls(F, foe['name']) if foe['hp'] == 0 else '%s has %d left.' % (_cap(foe['name']), foe['hp'])))
        if foe['hp'] == 0:
            self._goes_down(h, foe, out)
            if h['class'] == 'Hygienist' and h['level'] >= 2:              # Mop Up: one more, once a turn
                self._mop_up(h, out)
        return True

    def _mop_up(self, h, out):
        f, F = self.fight, self.fight['F']
        nxt = next((x for x in f['foes'] if not x['down']), None)
        if not nxt:
            return
        ab, dm = sheet.attack_bonus(h)
        n, s = h['weapon']['dmg']
        r2 = rules.check(self.dice, ab, nxt['ac'], what='%s, Mop Up' % h['name'], yours=True)
        out.append('[ROLL] %s Mop Up at %s: d20 %d %+d = %d vs AC %d. %s.' % (h['name'], nxt['name'], r2['d20'], ab, r2['total'], nxt['ac'], 'HIT' if r2['ok'] else 'MISS'))
        if not r2['ok']:
            out.append(self._blow('MopUpNot', h['name'], nxt['name'], h['weapon']['name']))
            return
        d2 = max(1, rules.roll_dmg(self.dice, (n, s, dm), 'Mop Up') + (2 if machine(nxt) else 0) + (rules.roll_dmg(self.dice, (n, s, 0), 'critical') if r2['d20'] == 20 else 0))      # 0.4.9 (by hand): a 20 is a 20 here too
        nxt['hp'] = max(0, nxt['hp'] - d2)
        out.append('%s %d Mop Up damage. %s' % (                               # 0.4.16 (by hand): it was a number
            self._blow('MopUp', h['name'], nxt['name'], h['weapon']['name']), d2, self._falls(F, nxt['name']) if nxt['hp'] == 0 else '%s has %d left.' % (_cap(nxt['name']), nxt['hp'])))
        if nxt['hp'] == 0:
            self._goes_down(h, nxt, out)

    # ---- playing one
    def _name_of(self, cid):
        return self._card_of(cid)['name']

    def _mark(self, foe, h, L, out):
        """What a card leaves on a foe."""
        for r in L:
            if foe['down']:
                return
            if r == 'spark':
                x = next((x for x in self.fight['foes'] if not x['down'] and x is not foe), None)
                if x:
                    x['hp'] = max(0, x['hp'] - 2)
                    out.append('It sparks: %s takes 2. %s' % (x['name'], self._falls(self.fight['F'], x['name']) if x['hp'] == 0 else '%s has %d left.' % (_cap(x['name']), x['hp'])))
                    if x['hp'] == 0:
                        self._goes_down(h, x, out)
                continue
            if r == 'off for good':
                foe['hp'] = 0
                out.append('%s goes dark, one light at a time, and is off.' % _cap(foe['name']))
                self._goes_down(h, foe, out)
                continue
            if r == 'skip':
                foe['skip'], foe['lost'] = True, 'card'
            elif r == 'off':
                foe['off'] = 2
            elif r == 'ac':
                foe['easy'] = 1
            elif r == 'open':
                foe['open'] = self._name_of(self.fight['now'])
            elif r in ('mine', 'clip'):
                foe[r] = h['name']
            else:
                foe[r] = True
            out.append(NOW[r].format(foe=foe['name'], Foe=_cap(foe['name']), me=h['name']))

    def _save(self, foe, h, ab, name, out):
        dc = 8 + rules.prof(h['level']) + rules.mod(h['scores'][OWN[h['class']]])
        word, b = SAVE[ab]
        r = rules.check(self.dice, b, dc, what='%s, the %s save' % (foe['name'], word))
        out.append('[ROLL] The card %s, at %s: %s %s save, d20 %d%s vs DC %d: %s.' % (name, foe['name'], 'an' if ab == 'Int' else 'a', word, r['d20'], ' %+d = %d' % (b, r['total']) if b else '', dc, 'SAVED' if r['ok'] else 'NOT SAVED'))
        return r['ok']

    def _team_gets(self, h, C, name, out):
        """Hit points, a harder target, a better next blow."""
        f, A, G, N = self.fight, C.get('ally'), C.get('guard'), C.get('next')
        if A:
            L = self._needy(A['n'], h, A.get('up'), 'temp' in A)
            for v in L:
                n = max(1, rules.roll_dmg(self.dice, _of(A.get('heal') or A['temp'], h), name))
                if 'temp' in A:
                    if n > v.get('temp_hp', 0):
                        v['temp_hp'], v['temp_from'] = n, name
                    out.append('%s: %d hit point%s on top.' % (v['name'], n, '' if n == 1 else 's'))
                    continue
                was_down, was = v['down'], v['hp']
                v['hp'] = min(v['max_hp'], v['hp'] + n)
                if was_down:
                    v['down'] = False
                    v.pop('held', None)
                if v['hp'] > was:
                    out.append('%s%s: %d hit point%s back, %d of %d.' % (v['name'], ' stands up' if was_down else '', v['hp'] - was, '' if v['hp'] - was == 1 else 's', v['hp'], v['max_hp']))
        if G:
            L = self._needy(G['n'], h, temp=True)
            for v in L:
                g = f['guard'].setdefault(v['name'], [0, 0])
                g[1 if G.get('all') else 0] = max(g[1 if G.get('all') else 0], G['ac'])
            out.append('%s %s %d harder to hit, until %s.' % ('All of you' if G['n'] == 'all' else _list([v['name'] for v in L]), 'is' if len(L) == 1 and G['n'] != 'all' else 'are', G['ac'],
                                                               'the fight ends' if G.get('all') else 'the other side has moved'))
        if N:
            f['next'] = dict(N, by=name)

    def _play_card(self, h, arg):
        """'<id>' or '<id> <which foe>', or 'back'. A card that could go at more than one of them asks which."""
        f, out = self.fight, []
        cid, _, at = arg.partition(' ')
        if cid == 'back':
            f.pop('ask', None)
            return ['The card goes back into the hand.'], False
        if cid not in self.hand_of(h) or self._no_use(cid, h):
            return ['That card is not in the hand just now.'], False
        aims, C, name = self._aims(cid), cards()[cid], self._name_of(cid)
        if at == '' and len(aims) > 1:
            f['ask'] = cid
            return ['%s: at whom?' % name], False
        if aims and at != '' and int(at) not in aims:
            return ['They are down already.'], False
        i = int(at) if at != '' else aims[0] if aims else None
        foe = f['foes'][i] if i is not None else None
        f.pop('ask', None)
        f['now'] = cid
        f['played'][h['name']] = f['played'].get(h['name'], 0) + 1
        v_down = h.setdefault('cards_down', [])
        v_down.append(cid)
        out.append('The card %s. %s' % (name, _cap(C['Do'].format(who=h['name'], foe=foe['name'] if foe else 'them', Foe=_cap(foe['name']) if foe else 'They'))))
        B, landed = C.get('hit'), False
        if B is not None:
            n, k = (2 if B.get('twice') else 1), sum(x['down'] for x in f['foes'])
            for j in range(n):
                t = foe if not foe['down'] else next((x for x in f['foes'] if not x['down']), None)
                if t is None:
                    break
                landed = self._strike(h, t, out, dict(B, card=True)) or landed      # by hand: a fuse was flicked, and a spanner came down
            if B.get('again') and foe['down']:
                t = next((x for x in f['foes'] if not x['down']), None)
                if t:
                    self._strike(h, t, out, {})
            if landed:
                for r in C.get('on', []):
                    if isinstance(r, str):
                        self._mark(foe, h, [r], out)
                    elif 'machine' in r:
                        if machine(foe):
                            self._mark(foe, h, r['machine'], out)
                    elif 'save' in r:
                        if not foe['down'] and not self._save(foe, h, r['save'], name, out):
                            self._mark(foe, h, r['fail'], out)
                    else:
                        self._team_gets(h, r, name, out)
            if C.get('drop') and sum(x['down'] for x in f['foes']) > k:
                self._team_gets(h, {'ally': C['drop']}, name, out)
        F = C.get('foe')
        if F:
            took = False
            L = [foe] if F['n'] == 1 else [x for x in f['foes'] if not x['down']]
            for x in L if F['n'] != 2 else sorted(L, key=lambda x: (bool(x.get('skip')), -x['max'], -x['hp']))[:2]:
                if x['down']:
                    continue
                ok = self._save(x, h, F['save'], name, out) if F.get('save') else False
                took = took or not ok or bool(F.get('half'))
                if F.get('dmg') and (not ok or F.get('half')):
                    d = max(1, rules.roll_dmg(self.dice, _of(F['dmg'], h), name) // (2 if ok else 1))
                    x['hp'] = max(0, x['hp'] - d)
                    out.append('%s takes %d. %s' % (_cap(x['name']), d, self._falls(f['F'], x['name']) if x['hp'] == 0 else '%s has %d left.' % (_cap(x['name']), x['hp'])))
                    if x['hp'] == 0:
                        self._goes_down(h, x, out)
                if not ok:
                    self._mark(x, h, F.get('fail', []), out)
            if not took and not C.get('next') and not C.get('guard'):      # by hand: three saves in a row, and the story just stopped
                out.append(self._blow('CardNothing', h['name'], '').strip())
        if C.get('every'):
            f['every'] = C['every']
        self._team_gets(h, C, name, out)
        if C.get('shield'):
            f['shield'] = {'temp': list(_of(C['shield'], h)), 'by': name}
        if C.get('stamp'):
            f['stamp'] = {'how': C['stamp'], 'by': name}
        L = {'self': [h], 'ally': [x for x in [self._again_for(h)] if x], 'all': self.up()}.get(C.get('again'), [])
        for v in L:
            f['played'][v['name']] = f['played'].get(v['name'], 0) - 1
        if L:
            out.append('%s may play one more card in this fight.' % ('All of you' if C['again'] == 'all' else L[0]['name']))
        X = C.get('free')
        if X:
            L = [v for v in self.up() if v is not h]
            hard = lambda v: v['weapon']['dmg'][1] / 2.0 + sheet.attack_bonus(v)[1] + sheet.attack_bonus(v)[0]
            for v in sorted(L, key=hard, reverse=True)[:1] if X['n'] == 1 else L:
                t = next((x for x in sorted(f['foes'], key=lambda x: x['hp']) if not x['down']), None)
                if t:
                    self._strike(v, t, out, X)
        f.pop('now', None)
        return out, True

    # ---- the cards on the desk
    def _hand_cards(self):
        """The two cards of whoever's turn it is, or, once one is chosen, whom it could go at."""
        f, h = self.fight, self._hero()
        if h is None or not f.get('hands'):
            return []
        me = 'you' if self._is_you(h) else h['name']
        ask, o = f.get('ask'), []
        if ask:
            B = cards()[ask].get('hit')
            for i in self._aims(ask):
                foe = f['foes'][i]
                pct = ''
                if B is not None:
                    ab, _, ac, adv = self._to_hit(h, foe, B)
                    pct = '%d%%' % rules_odds(ac - ab, adv)
                o.append(self._make_card(
                    'fight deck %s %d' % (ask, i), '%s: the card %s, at %s (%s%d of %d left)' % (h['name'], self._name_of(ask), foe['name'], pct + '; ' if pct else '', foe['hp'], foe['max']),
                    'AT WHOM', 'Deck', _cap(foe['name'].split(' of the ')[0]), h['name'], ('%s · %d of %d left' % (pct, foe['hp'], foe['max'])) if pct else '%d of %d left' % (foe['hp'], foe['max']),
                    'The card %s, at %s. In place of a blow.' % (self._name_of(ask), foe['name']), says(ask, h, me), sunny_note=self._card_note(ask)))
            o.append(self._make_card('fight deck back', '%s: put the card back' % h['name'], 'CARD-BACK', 'Deck', 'Put the Card Back', h['name'], 'No Turn Spent', 'The card goes back into the hand. It costs nothing.', 'Think again.'))
            return o
        left = self.hand_of(h)
        for cid in left:
            c, why = self._card_of(cid), self._no_use(cid, h)
            o.append(self._make_card(
                'fight deck %s' % cid, '%s: %s (a card; one a fight)' % (h['name'], c['name']), 'CARD %d OF %d' % (left.index(cid) + 1, len(left)), 'Commendation' if c['class'] == 'Shared Commendation' else 'Deck',
                c['name'], h['name'], 'Card · One a Fight', 'In place of a blow. Once played, it is shredded. There is a new copy after the tea break, before the next mission.', says(cid, h, me), playable=not why, reason=why, sunny_note=self._card_note(cid)))
        return o

    def _card_note(self, cid):
        return 'SUNNY notes: ' + self._card_of(cid)['sunny_note']


def rules_odds(need, adv=0):
    from .world import _odds
    return _odds(need, adv)
