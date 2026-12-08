"""art.py - pictures for the game, where there are any (Doc 1.9.19, owner 2026-12-01 12:32: "a picture is a thousand words ...
character portraits, monster portraits ... an extensible method, not live action, just static pictures for things").

Pictures live in data/art/<kind>/<key>.png (or .gif). The game asks for the most specific picture first and falls back step
by step; when nothing is there it simply shows no picture, so art can be added a few files at a time and nothing breaks.

  portrait   companion id or character name, then origin-stock-role, origin-stock, origin-role, origin
  creature   the creature's id (core.json Creatures), e.g. rust-hound-whelp
  scene      module-scene, then the module id, e.g. hollow-square, hollow
  device     the item id, lower case with dashes, e.g. cold-rod-with-a-trigger

Sizes: portraits 256x256, creatures 256x256, scenes 1024x256, devices 256x256. Bigger pictures are shrunk by a whole
number (Tk's own PNG reader, no extra installs). data/art/PROMPTS.md lists every picture the game can use, with a prompt.
"""
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'art')
KINDS = ('portrait', 'creature', 'scene', 'device')
_CACHE = {}


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', str(text).lower()).strip('-')


def find(kind, *keys):
    """The first picture that exists for these keys, most specific first; None if there is none."""
    for key in keys:
        if not key:
            continue
        for ext in ('.png', '.gif'):
            path = os.path.join(ROOT, kind, slug(key) + ext)
            if os.path.isfile(path):
                return path
    return None


def portrait_keys(c):
    o, s, r = c.get('Origin', ''), c.get('Stock', ''), c.get('Role', '')
    keys = [c.get('Id', '') if c.get('Id') not in (None, 'you') else '', c.get('Name', '')]
    if s:
        keys += ['%s-%s-%s' % (o, s, r), '%s-%s' % (o, s)]
    keys += ['%s-%s' % (o, r), o]
    return keys


def portrait(c):
    return find('portrait', *portrait_keys(c))


def creature(cid):
    return find('creature', cid)


SCENE_ALIAS = {'life': 'hollow', 'faction': 'hollow', 'bounty': 'hollow', 'season': 'hollow', 'post': 'hollow',
               'inter1': 'hollow', 'inter2': 'hollow'}     # 1.9.24: modules played in the Hollow show the Hollow


def scene(module, scene_id):
    """A place's picture: this scene's own, else a Deep Place's dark (1.9.24), else the module's, else its alias."""
    sid = str(scene_id or '')
    keys = ['%s-%s' % (module, sid), sid]
    if 'deep' in sid or str(module).endswith('-deep'):
        keys.append('deep')
    keys += [module, SCENE_ALIAS.get(module, '')]
    return find('scene', *[k for k in keys if k])


def device(item_id):
    return find('device', item_id)


def image(path, max_w, max_h):
    """A Tk image of the picture, shrunk by a whole number to fit max_w x max_h. Cached. None when it can't be read."""
    if not path:
        return None
    key = (path, max_w, max_h, os.path.getmtime(path))
    if key in _CACHE:
        return _CACHE[key]
    try:
        import tkinter as tk
        img = tk.PhotoImage(file=path)
        w, h = img.width(), img.height()
        f = max(1, -(-w // max_w), -(-h // max_h))
        if f > 1:
            img = img.subsample(f, f)
    except Exception:
        img = None
    _CACHE[key] = img
    return img
