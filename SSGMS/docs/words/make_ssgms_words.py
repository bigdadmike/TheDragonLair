"""Builds ssgms-words_v1.json and ssgms-words_v1.js from Shakespeare's two 12-08 word files (SS-09).
Sources: C:\\Scripts\\Claude\\Messages\\ScreenPlay\\WIP\\SSGMS\\ssgms-the-masters-four-lines_v1.md and
ssgms-names-in-parts-and-tracker-news_v1.md. Run: python make_ssgms_words.py (from anywhere)."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
WIP = os.path.join(HERE, '..', '..', '..', 'Claude', 'Messages', 'ScreenPlay', 'WIP', 'SSGMS')
def rd(n): return open(os.path.join(WIP, n), encoding='utf-8').read()
Q = r"'((?:[^'\\]|\\')*)'"
def unq(s): return s.replace("\\'", "'")

# ---- the masters: MASTER_SAYS[boss] = [IN, TERMS, HALF, LAST]
says, cur, kind = {}, None, {}
section = None
for line in rd('ssgms-the-masters-four-lines_v1.md').splitlines():
    if line.startswith('## ') and 'CHECKED' not in line: section = line[3:].strip()
    m = re.match(r"^" + Q + r":\s*$", line)
    if m: cur = unq(m.group(1)); says[cur] = []; kind[cur] = section; continue
    m = re.match(r"^ " + Q + r"\s*$", line)
    if m and cur: says[cur].append(unq(m.group(1)))

# ---- names in parts
nm = rd('ssgms-names-in-parts-and-tracker-news_v1.md')
def qlist(s): return [unq(x) for x in re.findall(Q, s)]
LANDS = ['river', 'moor', 'coast', 'hill', 'wood', 'north']
place, byname = {}, {}
part1b = nm[nm.index('### 1b'):nm.index('### 1c')]
for land in LANDS:
    m = re.search(r"^%s: FRONT (.*?) \| BACK (.*)$" % land, nm, re.M)
    place[land] = {'Front': qlist(m.group(1)), 'Back': qlist(m.group(2))}
    m = re.search(r"^%s: (.*)$" % land, part1b, re.M)
    byname[land] = qlist(m.group(1))
first = qlist(re.search(r"^FIRST, any land \(60\): (.*)$", nm, re.M).group(1))
innA = qlist(re.search(r'^Shape A, .*?: (.*)$', nm, re.M).group(1))
mB = re.search(r'^Shape B, .*?: ADJ (.*?) \| BEAST (.*)$', nm, re.M)
say = dict((unq(a), unq(b)) for a, b in re.findall(Q + r" -> " + Q, nm))

TRACKER = {
 '_about': ('Campaign Tracker news in three registers (the DM picks Plain, Crier or Tavern). Tokens: %T town, %F power, '
            '%G the power it was taken from, %S the street SAY of %F, %P person, %R role, %O town left, %N town bound for, '
            '%H shop, %W why, %X the trouble place, %FROM the town the word comes from, %UPDOWN rise or fall. '
            'The place is the subject ("Toraewick falls to the Old Wardens") so it reads for singular and plural powers.'),
 'Take': {'Plain': ['%T falls to %F, taken from %G. Prices there %UPDOWN a quarter for a fortnight.'],
          'Crier': ['Hear this. %T is under %F as of this morning. %G is gone from the walls. Mind your purses, prices will %UPDOWN.',
                    'News from %T. New flags on the gate, %F flags. Bring your coin, the market will be strange for a fortnight.'],
          'Tavern': ['Did you hear. %S have %T now. %G sold it to them, you mark my words.',
                     '%T, gone to %S. Never had a chance. Prices up, if you want to know who pays for it.'],
          'TavernPricesDown': '%T, gone to %S. Never had a chance. Prices down, for once. Somebody wants friends.'},
 'ThrownBack': {'Plain': ['%F reaches for %T and is thrown back by %G.'],
                'Crier': ['Hear this. %F marched on %T and marched home again. %G hold the gate.'],
                'Tavern': ['%S tried for %T. Came back lighter. Drink to %G, it is their round.']},
 'PersonMoves': {'Plain': ['%P, %R, leaves %O for %N.'],
                 'Crier': ['Seen on the road: %P, the %R from %O, bound for %N with a full pack.'],
                 'Tavern': ['%P has left %O. Everyone knows why. Nobody will say it before the %R is out of earshot.'],
                 'InTownTonight': ' %P is in %N tonight, at the inn.'},
 'ShopPrices': {'Up': '%H in %T: prices up a quarter this week. %W.', 'Down': '%H in %T: selling cheap this week. %W.',
                'WhyUp': ['The carts from the coast are three days late', '%S are buying everything with a handle',
                          'The bridge toll doubled and the bridge-keeper will not say who told him to'],
                'WhyDown': ['The cellar is full and the owner is not', 'A debt falls due on the quarter day',
                            'A rival opened across the street and the owner has something to prove']},
 'Trouble': {'2': 'Word from %FROM: the trouble at %X is getting worse. Nobody will take the short road now.',
             '3': 'They talk about %X openly in %T now. Doors are barred at dusk.',
             '3Rumour': 'Everyone in %T is talking about %X now. Nobody goes out that way after dark.',
             '4': 'Word from %FROM: %X is a week from breaking. The reeve has sent to the next town for help, and nobody from the next town has come.',
             '5': 'What was in %X has come out. %FROM pays for it. This cannot be undone.',
             '5Crier': 'Hear this. %X is open and what was in it is out. Shut your doors. Shut them now.'},
}
OUT = {
 '_about': ('SSGMS words as data (Shakespeare, SS-09, 2026-12-08). MasterSays[boss] = [IN, TERMS, HALF, LAST], keyed by the '
            'Map Forge BOSS string exactly; a line in [square brackets] is what a beast DOES. Names: places FRONT+BACK by land, '
            'people FIRST + a byname by land, inns in two shapes, the street SAY for each FACT_B. Tracker: news lines in three '
            'registers. The Forge and Tracker read none of this yet: Doc or NetRunner wires it. check_ssgms_words.py checks it.'),
 'MasterSays': says, 'MasterKind': kind,
 'Names': {'PlaceByLand': place, 'First': first, 'BynameByLand': byname,
           'InnA': innA, 'InnB': {'Adj': qlist(mB.group(1)), 'Beast': qlist(mB.group(2))}, 'Say': say,
           'Rules': ['Never the same BACK twice in one map.', 'One name in three takes "of <a place on this map>" instead of a byname.',
                     'Leaders of powers: FIRST + "the" + a word from the power (Gisla the Lantern).',
                     'Inns: shape A ("The X and Y") or B ("The ADJ BEAST"), fifty-fifty, no word twice in a town.',
                     'Kettle (a Starfall port) only inside an inn name, never alone.',
                     'Say: once in three, colour it with the FACT_A word (the Grey brothers).']},
 'Tracker': TRACKER,
}
with open(os.path.join(HERE, 'ssgms-words_v1.json'), 'w', encoding='ascii', newline='\n') as f:
    json.dump(OUT, f, indent=1, ensure_ascii=True)
with open(os.path.join(HERE, 'ssgms-words_v1.js'), 'w', encoding='ascii', newline='\n') as f:
    f.write('// SSGMS words as data (Shakespeare, SS-09, 2026-12-08). Built by make_ssgms_words.py: do not edit by hand.\n')
    f.write('const SSGMS_WORDS=' + json.dumps(OUT, ensure_ascii=True, separators=(',', ':')) + ';\n')
print('masters %d, places %d lands, first %d, bynames %d, innA %d, says %d' % (len(says), len(place), len(first), sum(map(len, byname.values())), len(innA), len(say)))
