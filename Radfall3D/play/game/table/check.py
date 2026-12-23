"""check.py - does this PC draw the table? Opens the game's own window, looks at four places, measures how light the picture is, and writes
window-check/window-check.txt with a picture of each. It plays nothing, sends nothing, and never touches your saves.

Why it is here: on the first Windows run (PC-Ops, 2026-12-22) the table came out black. Ursina hangs a fog on the 3D scene that begins and ends at the
same distance. What a graphics driver makes of that is its own business: Mesa on Linux draws no fog, that PC drew nothing but fog. The game takes the
fog off now (view.calm). This looks whether that was all of it, and tries the other switches one at a time when it was not."""
import json
import os
import platform
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DARK = 12.0                                                  # of 255: a black table measures 0 to 1, the darkest real one over 40
BLACK = 60.0                                                 # percent of the table that may be black; a good one has none, the bad one 70 to 100
LOOKS = (('welcome', None), ('town', 'hub'), ('road', 'travel'), ('fight', 'fight'))


def _states():
    """Four places to stand, from the saves the tests use."""
    out = {}
    for f, k in (('check_hub.json', 'hub'), ('check_road.json', 'travel'), ('save_0.3.0_pit.json', 'fight')):
        with open(os.path.join(HERE, 'tests', 'saves', f), encoding='utf-8') as h:
            out[k] = json.load(h)
    return out


def light(img):
    """(mean, share of pixels that are nearly black) for the part of the picture where only the table is: the middle, left of the panel."""
    w, h = img.getXSize(), img.getYSize()
    n = s = dark = 0
    for x in range(int(w * .20), int(w * .58), 7):
        for y in range(int(h * .40), int(h * .95), 7):
            v = (img.getRed(x, y) + img.getGreen(x, y) + img.getBlue(x, y)) * 85.0
            s, n, dark = s + v, n + 1, dark + (v < 6)
    return s / n, 100.0 * dark / n


def run():
    out = os.path.join(HERE, 'window-check')
    os.makedirs(out, exist_ok=True)
    own = tempfile.mkdtemp(prefix='radfall3d-check-')          # its own saves folder, thrown away at the end
    os.environ['RADFALL3D_SAVES'] = own
    with open(os.path.join(own, 'settings.json'), 'w', encoding='utf-8') as h:
        json.dump({'seen': True, 'anim': 'off', 'noise': 0, 'music': 0}, h)
    from panda3d.core import Filename, LVector3, MultiplexStream, Notify, PandaSystem, PNMImage, loadPrcFileData
    for k in ('display', 'glgsg', 'wgldisplay', 'windisplay', 'gobj'):
        loadPrcFileData('', 'notify-level-%s %s' % (k, 'debug' if k == 'glgsg' else 'info'))
    log = MultiplexStream()
    log.addFile(Filename.fromOsSpecific(os.path.join(out, 'panda-log.txt')))
    Notify.ptr().setOstreamPtr(log, False)
    lines = []

    def say(s=''):
        print(s)
        lines.append(s)
    try:
        from importlib.metadata import version as ver
        from . import TITLE, VERSION, save
        from .view import calm, run as open_window
        from ursina import application, camera, scene
        app, v = open_window(seed=7, drive=True)
        say('%s %s, window check, %s' % (TITLE, VERSION, time.strftime('%Y-%m-%d %H:%M')))
        say('Python %s, %s %s' % (platform.python_version(), platform.system(), platform.version()))
        say('Panda3D %s, Ursina %s, Pillow %s' % (PandaSystem.getVersionString(), ver('ursina'), ver('pillow')))
        while not v.ready:
            app.step()
        win = app.win
        g = win.getGsg()
        say('Graphics card: %s | %s' % (g.driver_vendor, g.driver_renderer))
        say('Driver: %s | GLSL %d.%d | pipe %s' % (g.driver_version, g.driver_shader_version_major, g.driver_shader_version_minor, win.getPipe().getInterfaceName()))
        say('Picture: %d x %d, %s' % (win.getXSize(), win.getYSize(), str(win.getFbProperties()).strip()))
        f, fwd = scene.fog, LVector3.forward()
        say("Ursina's fog: mode %s, begins at %.3f, ends at %.3f, colour %s. On the scene now: %s" % (
            f.getMode(), f.getLinearOnsetPoint().dot(fwd), f.getLinearOpaquePoint().dot(fwd), tuple(f.getColor()), 'yes' if scene.hasFog() else 'no'))
        say('Lens: near %.3f, far %.1f' % (camera.perspective_lens.getNear(), camera.perspective_lens.getFar()))

        def look(name=None):
            for _ in range(8):
                app.step()
            img = PNMImage()
            win.getScreenshot(img)
            if name:
                img.write(Filename.fromOsSpecific(os.path.join(out, name + '.png')))
            return light(img)
        say('')
        say('How light the table is (0 is black, under %d is a fault), and how much of it is black (over %d%% is a fault):' % (DARK, BLACK))
        got, st = {}, _states()
        for name, key in LOOKS:
            if key:
                save.write(st[key], '3')
                v.load('3')
            for _ in range(400):
                app.step()
                if v.film or v.cover:
                    v.input('space')
                elif not v.busy():
                    break
            got[name] = look(name)
            say('  %-8s %5.1f   %3.0f%% black' % ((name,) + got[name]))
        bad = [k for k, x in got.items() if x[0] < DARK or x[1] > BLACK]
        say('')
        say('One switch at a time, on the last picture:')
        fog = [('fog as Ursina leaves it', lambda: scene.setFog(f), lambda: calm(scene))]
        more = [('no textures', lambda: scene.setTextureOff(100), scene.clearTexture), ('no colours', lambda: scene.setColorOff(100), scene.clearColor),
                ('no see-through', lambda: scene.setTransparency(0, 100), scene.clearTransparency), ("Panda's own shader", lambda: scene.setShaderAuto(100), scene.clearShader),
                ('no depth test', lambda: scene.setDepthTest(False, 100), scene.clearDepthTest)]
        for name, on, off in fog + (more if bad else []):
            on()
            x = look('switch_' + ''.join(c if c.isalnum() else '-' for c in name))
            say('  %-24s %5.1f   %3.0f%% black' % ((name,) + x))
            off()
        look()
        say('')
        say('RESULT: ' + ('FAIL. Still black at: %s.' % ', '.join(bad) if bad else 'PASS. The table is lit in all four places.'))
        return 1 if bad else 0
    except Exception:
        import traceback
        say(traceback.format_exc())
        say('RESULT: FAIL. The check itself stopped, see above.')
        return 1
    finally:
        with open(os.path.join(out, 'window-check.txt'), 'w', encoding='utf-8') as h:
            h.write('\n'.join(lines) + '\n')
        shutil.rmtree(own, ignore_errors=True)
        print('\nWritten to the window-check folder beside the game.')
        sys.stdout.flush()
