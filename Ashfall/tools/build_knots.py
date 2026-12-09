"""AF-40: build data\\knots.json from the map by Gandor's rule (story RULINGS-S17, ADDENDUM AF-40, 2026-12-08 19:24).
    python tools/build_knots.py            (from the game folder; writes data\\knots.json; the same output every time)
1. One Knot per late region: a region module whose "Levels" starts at 6 or more (Gandor 10:51). Id "knot-<region>".
   The Seams (Hinge) is first: "First": true.
2. Town: the town the region's road leaves from. Every late road leaves from Cinder Hollow and has no next town, so Town is
   "" and "BillDirect": true: the +20% falls on the party's bill (the Hollow's market is spared).
3. Line: "the <region title> line"; settlements on it: the region's own town (its gate town is the Hollow, never on a line).
4. Place: map towns (Town: true) by distance from the region on the map, not Cinder Hollow; "Places" keeps the order so the
   game can skip the party's own settlement; "Place" is the first. Ties: the smaller (fewer map links) first, then the id."""
import json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
LATE = 6                     # Gandor 12-09 10:51: "level 7 or more" = regions whose levels START at 6 or more (adds Salt)



LINE_NAME = {'seams': 'the Long Burn', 'salt': 'the Salt line'}     # Shakespeare's names, Gandor 12-09 11:03 yes; Northlight keeps its region name

def load(*p):
    with open(os.path.join(DATA, *p), encoding='utf-8') as f:
        return json.load(f)


def build():
    mp = load('map.json')
    at = {p['Id']: p for p in mp['Places']}
    links = {}
    for a, b in mp['Roads']:
        links[a] = links.get(a, 0) + 1
        links[b] = links.get(b, 0) + 1
    towns = [p for p in mp['Places'] if p.get('Town') and p['Id'] != 'hollow']
    out = []
    for f in sorted(os.listdir(os.path.join(DATA, 'modules'))):
        rid = f[:-5]
        mod = load('modules', f)
        lv = str(mod.get('Levels', ''))
        if not lv or int(lv.split('-')[0]) < LATE or rid not in at:
            continue
        x, y = at[rid]['X'], at[rid]['Y']
        near = sorted(towns, key=lambda p: (round(math.hypot(p['X'] - x, p['Y'] - y), 1), links.get(p['Id'], 0), p['Id']))
        title = mod.get('Title') or at[rid]['Name']
        out.append({'Id': 'knot-' + rid, 'Name': 'the Knot at %s' % at[rid]['Name'], 'Region': rid, 'Levels': lv,
                    'Town': '', 'BillDirect': True, 'Line': LINE_NAME.get(rid) or 'the %s line' % (title[4:] if title.startswith('The ') else title), 'OnLine': [rid],
                    'Place': near[0]['Name'], 'Places': [p['Name'] for p in near], 'First': rid == 'seams'})
    out.sort(key=lambda k: (not k['First'], k['Id']))
    return {'_about': 'AF-40: built by tools\\build_knots.py from the map by Gandor\'s rule (RULINGS-S17, addendum AF-40). Do not edit by hand: rebuild.',
            'Knots': out}


if __name__ == '__main__':
    k = build()
    with open(os.path.join(DATA, 'knots.json'), 'w', encoding='utf-8') as f:
        json.dump(k, f, indent=1, ensure_ascii=False)
        f.write('\n')
    for x in k['Knots']:
        print(x['Id'], '|', x['Name'], '| levels', x['Levels'], '| Town', x['Town'] or '(the bill)', '|', x['Line'], '| Place', x['Place'], '| first' if x['First'] else '')
