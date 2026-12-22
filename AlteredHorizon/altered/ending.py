"""ending.py - the ending as a page (GEM-695, 0.1.11). By Shakespeare (ending_page.py, d8d75fe5); the words are data/ending.json.

page(st) -> [paragraph]. Reads the state only: no roll, nothing changed, no new key. The same life always gives the same page.
Taken as it came; only the two places it reads from are the game's (Duet). title() and buttons() are new."""
import json
import os
import random

_WORDS = {}


def _words():
    if not _WORDS:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'ending.json'), encoding='utf-8') as h:
            _WORDS.update(json.load(h))
    return _WORDS


NUM = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve']


def word(n):
    return NUM[n] if 0 <= n < len(NUM) else str(n)


def cap(s):
    return s[:1].upper() + s[1:]


GRADE = {'WI': 0, 'RE': 1, 'RU': 2}


def echo_words(eid):
    from . import echoes
    x = echoes.by_id(eid)
    return x['Grade'], x['Text']


def facts(st):
    ec = st.get('Echoes') or {}
    you = [e for e in ec if not e.startswith(('S', 'Y'))]
    kept, blown = st.get('Kept', 0), st.get('Blown', 0)
    home = st.get('FirstCity') or st['City']['Name']
    heat = sorted(((v, k) for k, v in (st.get('Heat') or {}).items() if v >= 8), reverse=True)
    aired = sorted((st.get('Broadcast') or {}).items(), key=lambda kv: (-kv[1], kv[0]))
    on_air, sold = len(aired), len(st.get('Sold') or [])
    known = sorted((GRADE.get(echo_words(e)[0], 9), e) for e in you if ec[e] != 'broken' and '{' not in echo_words(e)[1])   # witness, record, rumour
    best = [e for g, e in known if g == known[0][0]] if known else []                              # one of the best grade she holds, by the city's seed
    restores, copies = st.get('Restores', 0), st.get('Copies', 0)
    t = {'away': st['City']['Name'] != home, 'crossed': bool(st.get('Elsewhere')), 'soon': st['Night'] <= 21,
         'never_blown': kept >= 5 and blown == 0, 'mostly_blown': blown > kept > 1, 'some_blown': blown > 1 and kept > 1, 'one_blown': blown == 1 and kept > 1,
         'many_echoes': bool(known) and len(you) >= 5, 'some_echoes': bool(known),
         'aired_and_sold_more': on_air > 0 and sold > 0 and on_air + sold > 2, 'aired_more': on_air > 1 and not sold, 'sold_more': sold > 1 and not on_air,      # 0.1.12: counted
         'aired_and_sold': bool(aired and st.get('Sold')), 'aired': bool(aired), 'sold': bool(st.get('Sold')), 'kept_them': len(you) >= 3,
         'altered': bool(st.get('Altered')), 'near_horizon': 'Horizon' in st and restores > 0 and restores >= st['Horizon'] - 2,
         'restored_once': restores == 1, 'restored': restores > 1, 'copies': copies > 0,
         'hunted': bool(heat), 'let_go_of_home': st.get('MissedRun', 0) >= 3}
    f = {'name': st['C']['Name'], 'city': st['City']['Name'], 'home': home, 'night': st['Night'], 'creds': st['Creds'], 'kept': word(kept), 'Kept': cap(word(kept)),
         'blown': word(blown), 'bills': word(st.get('Paid', 0)), 'copies': word(copies), 'copies_are': 'is one' if copies == 1 else 'are ' + word(copies),
         'restores': word(restores), 'echoes': word(len(you)), 'aired': word(on_air), 'sold': word(sold), 'quote': echo_words(random.Random('ending|%s' % st['City']['Seed']).choice(best))[1] if known else ''}
    return t, f, (aired[0][0] if aired else ''), (heat[0][1] if heat else ''), ec


def page(st, words=None):
    words = words or _words()
    p = words['parts']
    t, f, aired, hunts, ec = facts(st)

    def first(part, **more):
        for x in p[part]:
            if 'has' in x:
                ok = all(e in ec for e in x['has']) and (not x.get('any') or any(e in ec for e in x['any']))
            else:
                ok = 'if' not in x or t[x['if']]
            if ok:
                return x['text'].format(**dict(f, **more))
        return ''
    out = [first('opening'), first('work'), first('echo_pair'), first('what_you_did_with_it', Power=cap(aired))]
    tr = st.get('TellerTrust') or {}
    yes = [x['text'] for x in p['trust_yes'] if tr.get(x['teller'], 0) >= 1]
    no = [x['text'] for x in p['trust_no'] if tr.get(x['teller'], 0) <= -1]
    out.append(' '.join(yes[:2] + no[:1]) or p['trust_open' if st.get('EchoTeller') else 'trust_nobody'])
    out += [first('body'), first('closing', Power=cap(hunts)), p['last_line']]
    return [x for x in out if x]


def title():
    return _words()['title']


def buttons():
    """(start again, read your life), as Shakespeare worded them."""
    w = _words()
    return w['button_new'], w['button_life']
