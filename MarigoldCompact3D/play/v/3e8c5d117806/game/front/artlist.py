"""artlist.py: which picture file is live for each name (Board/ART-CONTRACT.md, v0.2).

A painted final in page/art/<folder>/ wins; the stand-in under the same name in page/art/<folder>/_standin/ is used until it comes.
Nothing else has to change: drop standee_crew-prew.png into page/art/standees/ and the game shows it. page/art/ART-LIST.json is the
list of what the game asks for; tests/test_art.py holds the folder to it."""
import json
import os

FOLDERS = {'standee': 'standees', 'scene': 'scenes'}
KINDS = ('.png', '.webp', '.jpg')


def live(page):
    """{'standee_crew-prew': 'art/standees/standee_crew-prew.png', ...} for every picture that is there."""
    out = {}
    for kind, folder in FOLDERS.items():
        for sub in ('_standin', ''):                       # the painted one is read second, so it wins
            d = os.path.join(page, 'art', folder, sub) if sub else os.path.join(page, 'art', folder)
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
                name, ext = os.path.splitext(f)
                if ext.lower() in KINDS and name.startswith(kind + '_'):
                    out[name] = '/'.join(x for x in ('art', folder, sub, f) if x)
    return out


def films(page):
    """{'film_opening_the-paper-and-the-long': 'film/....mp4'} for every film that is there, so the page never asks for one that is not."""
    d = os.path.join(page, 'film')
    return {'film_' + os.path.splitext(f)[0]: 'film/' + f for f in (sorted(os.listdir(d), reverse=True) if os.path.isdir(d) else []) if f.endswith(('.mp4', '.webm'))}


def listed(page):
    with open(os.path.join(page, 'art', 'ART-LIST.json'), encoding='utf-8') as f:
        return json.load(f)['pictures']
