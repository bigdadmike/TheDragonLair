"""webmain.py - starts Radfall 3D's own view on the stand-in, and gives the page three calls: step, key, and what to draw.

The PC game's radfall3d.py opens a window and lets Ursina run; here the page owns the clock."""
import json
import os
import sys

import websg

V = [None]


def start(game, seed=None, slot=None, aspect=16 / 9):
    websg.GAME[0] = game
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art.json'), encoding='utf-8') as h:
        websg.ART.update({k: tuple(v) for k, v in json.load(h).items()})
    if game not in sys.path:
        sys.path.insert(0, game)
    import ursina
    ursina.window.aspect_ratio = aspect
    ursina.camera.lens.aspect = aspect
    from table import view
    app = ursina.Ursina()
    view.calm(ursina.scene)
    ursina.window.color = (.13, .10, .09, 1)
    V[0] = view.View(app, seed, slot)
    return V[0]


def step(dt, mx, my, aspect):
    """One picture: the pointer, the time since the last one, and the shape of the window."""
    import ursina
    ursina.time.dt = ursina.time.dt_unscaled = dt
    ursina.mouse.x, ursina.mouse.y = mx, my
    ursina.window.aspect_ratio = aspect
    ursina.camera.lens.aspect = aspect
    V[0].update()
    cam = ursina.camera
    out = websg.flush()
    out.ops.append(['cam', websg.invert(websg.compose(cam.node._pos, cam.node._hpr, (1.0, 1.0, 1.0))), cam.lens.mat(), aspect])
    return out.take()


def key(k):
    """A key or a click, by Ursina's name for it. Says back 1 or 0 when the game asked for full screen or to leave it, else None."""
    import ursina
    # As Ursina does: the key is marked held before the game hears of it, and let go before it hears of the release.
    if k.endswith(' up'):
        ursina.held_keys[k[:-3]] = 0
    elif not k.endswith(' hold') and 'mouse' not in k and not k.startswith('scroll'):
        ursina.held_keys[k] = 1
    V[0].input(k)
    w, ursina.window.want_full = ursina.window.want_full, None
    return w


def typed(ch):
    """A letter as typed, for the one place the game takes a name."""
    V[0].text_input(ch)


# ---------------------------------------------------------------- a save out to a file, and one back in
# A browser keeps saves in its own store, on one machine. These two hand the player the game's own save file, the same one the
# PC game writes in its saves folder, so a game can go from the PC to the browser and back. The game's save.py reads and checks it.
def menu_open():
    v = V[0]
    return bool(v and v.ready and v.modal == 'menu')


def save_out():
    """(file name, text) of the game as it stands now, written first through the game's own quick save."""
    from table import save
    v = V[0]
    if not v.g.state.get('Party'):
        return None
    save.write(v.g.state, 'quick')
    with open(save.path('quick'), encoding='utf-8') as h:
        return ['radfall3d_quick.json', h.read()]


def save_in(text):
    """Take a save file from the PC game or from another browser. The game's own check decides; then the game's own load opens it."""
    import json
    from table import save
    v = V[0]
    try:
        st = json.loads(text)
    except ValueError:
        st = None
    if not isinstance(st, dict) or st.get('Version') not in save.VERSIONS or 'Mode' not in st:
        v.say('That file is not a Radfall 3D save. Nothing was changed.')
        return False
    save.write(st, '3')
    v.load('3')
    v.say('Loaded from your file, and kept in slot 3. ' + save.line(v.g.state) + '.')
    return True


def missing():
    """What the PC view called that this stand-in does not know, as JSON: {} when all is well.
    The page writes it to the console as it grows and shows it when the table is left (Oracle, 12-22)."""
    import json
    return json.dumps(websg.OUT.missing, sort_keys=True)
