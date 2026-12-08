"""make_art_prompts.py - the prompt pack (Doc 1.9.19): one line for every picture Ashfall can show, with its file name, size
and a ready-to-use prompt for an image generator. Writes data/art/PROMPTS.md (to read) and data/art/prompts.csv (for a
batch tool). Every prompt carries the same style line, so the pictures come out looking like one world.

    python tools/make_art_prompts.py
"""
import csv
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from ashfall import art, rules  # noqa: E402

OUT = art.ROOT
STYLE = ('edgy anime comic style, bold ink linework, cel shading, high-contrast shadows, dramatic angles, manga panel energy, '
         'post-apocalyptic science fantasy, a world of grey ash and rust with a sickly green radioactive glow, '
         'muted palette of ash grey, rust orange and amber with green accents, original character design')   # owner 12-01 22:58
NEGATIVE = 'text, letters, speech bubbles, logo, watermark, signature, frame, border, photograph, photorealistic, 3d render, modern clothing, existing franchise characters'
SIZES = {'portrait': '256x256', 'creature': '256x256', 'scene': '1024x256', 'device': '256x256'}
FRAMING = {'portrait': 'head-and-shoulders portrait, facing the viewer, plain dark background',
           'creature': 'full-body creature portrait, three-quarter view, plain dark background',
           'scene': 'wide panoramic establishing shot, cinematic landscape',
           'device': 'single object, centred, studio still life on dark cloth'}
ORIGIN_LOOK = {
    'pure': 'an unmutated human survivor in patched layered clothing, scarf and hood, weathered face',
    'changed': 'a mutated human survivor with visible strange mutations, uneven growths, one eye faintly glowing green',
    'beast': 'an uplifted intelligent animal person, standing upright, wearing scavenged gear',
    'root': 'a walking plant person with bark skin, leaves and small branches growing from the head',
    'machine': 'a woken robot person, boxy weathered metal body, a single round glowing optic, patched plating'}
ROLE_LOOK = {
    'warden': 'an armoured fighter with a heavy improvised weapon',
    'tinker': 'a tinkerer with tools, goggles and wires',
    'psion': 'a mystic with a faint glow around the temples, calm intense eyes',
    'speaker': 'a charismatic trader and talker with a confident smile, many trinkets',
    'rover': 'a scout and tracker with a long coat, rope and binoculars'}


def rows():
    c = rules.content()
    out = []

    def add(kind, key, subject):
        out.append({'kind': kind, 'key': art.slug(key), 'file': 'data/art/%s/%s.png' % (kind, art.slug(key)), 'size': SIZES[kind],
                    'prompt': '%s, %s, %s' % (subject, FRAMING[kind], STYLE), 'negative': NEGATIVE})
    for o in c['Origins']:                                            # portraits: by origin, by origin and role, beast stocks
        add('portrait', o['Id'], ORIGIN_LOOK.get(o['Id'], o['Name']))
        for r in c['Roles']:
            add('portrait', '%s-%s' % (o['Id'], r['Id']), '%s, %s' % (ORIGIN_LOOK.get(o['Id'], o['Name']), ROLE_LOOK.get(r['Id'], r['Name'])))
        for s in o.get('Stocks') or []:
            add('portrait', '%s-%s' % (o['Id'], s['Id']), 'an uplifted intelligent %s person, standing upright, wearing scavenged gear' % s['Name'].lower())
    add('portrait', 'tamsin', 'Tamsin, an uplifted hound woman, a scout with a crossbow, sharp eyes, scarred ear')
    add('portrait', 'cog', 'Cog, a tall gentle woken robot with one green optic, dented plating, a patient kind look')
    for m in json.load(open(os.path.join(HERE, '..', 'data', 'companions.json'))):
        add('portrait', m['Id'], '%s, %s, %s' % (m['Name'], ORIGIN_LOOK.get(m.get('Origin'), '') if m.get('Origin') != 'beast' else
                                                    'an uplifted intelligent %s person' % (m.get('Stock') or 'animal'), ROLE_LOOK.get(m.get('Role'), '')))
    for x in c['Creatures']:                                          # every creature
        add('creature', x['Id'], '%s: %s' % (x['Name'], x.get('Text', '')))
    for path in sorted(glob.glob(os.path.join(HERE, '..', 'data', 'modules', '*.json'))):   # a banner for every module
        d = json.load(open(path))
        sc = d.get('Scenes') or {}
        first = next(iter(sc.values()), {}) if isinstance(sc, dict) else (sc[0] if sc else {})
        words = ' '.join((first.get('Text') or [''])[:2])[:300]
        add('scene', d['Id'], '%s. %s' % (d['Title'], words))
    for i in c['Items']:                                              # Old World devices, as they look before you work them out
        if i.get('Kind') == 'unknown':
            add('device', i['Id'], 'a mysterious Old World device: %s' % i['Id'].lower())
    return out


def main():
    rs = rows()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'prompts.csv'), 'w', newline='', encoding='utf-8') as h:
        w = csv.DictWriter(h, fieldnames=['kind', 'key', 'file', 'size', 'prompt', 'negative'])
        w.writeheader()
        w.writerows(rs)
    have = sum(1 for r in rs if os.path.isfile(os.path.join(HERE, '..', r['file'])))
    lines = ['# Ashfall art prompt pack', '',
             'Every picture the game can show. Put a picture at its file path and the game uses it; anything missing simply '
             'shows no picture (or a drawn stand-in). %d pictures in all; %d exist now.' % (len(rs), have), '',
             '**Style line (on every prompt):** ' + STYLE, '', '**Negative prompt (things to avoid):** ' + NEGATIVE, '',
             '**Rules:** our own world and creatures only - no famous characters, logos or franchise looks. PNG, the size listed '
             '(bigger is fine: the game shrinks by whole numbers, so 512x512 or 2048x512 work too).', '']
    for kind in art.KINDS:
        part = [r for r in rs if r['kind'] == kind]
        lines += ['## %s (%d, %s)' % (kind.title() + 's', len(part), SIZES[kind]), '']
        for r in part:
            lines.append('- `%s`  %s' % (r['file'], r['prompt'].replace(', ' + STYLE, '')))
        lines.append('')
    with open(os.path.join(OUT, 'PROMPTS.md'), 'w', encoding='utf-8') as h:
        h.write('\n'.join(lines))
    print('%d prompts (%d pictures exist)' % (len(rs), have))


if __name__ == '__main__':
    main()
