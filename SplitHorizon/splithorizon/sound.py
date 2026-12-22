"""sound.py - plays Split Horizon's sounds (the diehard pass, 2026-11-25). Effects go through winsound (standard
library, Windows), one at a time and never waiting. The ambience (rain on the board, the drone in the net) loops in
a hidden PowerShell SoundPlayer, so an effect does not cut it off. Anywhere but Windows nothing plays, and every
call is still recorded in EVENTS, which is what the tests read.

The WAVs are made by tools/make_sound.py and live in data/sound/.
"""
import os
import subprocess
import sys

EVENTS = []                  # ('effect', name) and ('loop', name) and ('stop', ''), newest last
_LOOP = {'Name': '', 'Job': None, 'Volume': 100}


def _path(folder, name):
    return os.path.join(folder, name + '.wav')


def effect(folder, name, enabled=True):
    """Plays one short sound without waiting. Returns True when Windows was asked to play it."""
    EVENTS.append(('effect', name))
    if not enabled or not sys.platform.startswith('win') or not os.path.isfile(_path(folder, name)):
        return False
    try:
        import winsound
        winsound.PlaySound(_path(folder, name), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        return True
    except Exception:
        return False


def scaled(folder, name, volume):
    """The ambience at a volume (0-100): a quieter copy of the WAV in the temp folder, made once per volume. SoundPlayer
    has no volume of its own (owner 2026-11-25 14:00: an ambient volume control)."""
    source = _path(folder, name)
    volume = max(0, min(100, int(volume)))
    if volume >= 100:
        return source
    import array
    import tempfile
    import wave
    target = os.path.join(tempfile.gettempdir(), 'splithorizon_%s_%d.wav' % (name, volume))
    if os.path.isfile(target) and os.path.getmtime(target) >= os.path.getmtime(source):
        return target
    with wave.open(source, 'rb') as inp:
        params, frames = inp.getparams(), inp.readframes(inp.getnframes())
    source_samples = array.array('h', frames)
    samples = array.array('h', [value * volume // 100 for value in source_samples])     # one pass, no per-index stores
    with wave.open(target, 'wb') as out:
        out.setparams(params)
        out.writeframes(samples.tobytes())
    return target


def loop(folder, name, enabled=True, volume=100):
    """Starts a looping ambience at a volume (the one already playing stops). The same name and volume again does
    nothing; volume 0 is silence."""
    if name == _LOOP['Name'] and _LOOP['Job'] is not None and int(volume) == _LOOP['Volume']:
        return
    stop()
    EVENTS.append(('loop', name))
    _LOOP['Name'], _LOOP['Volume'] = name, int(volume)
    if not enabled or int(volume) <= 0 or not sys.platform.startswith('win') or not os.path.isfile(_path(folder, name)):
        return
    try:
        path = scaled(folder, name, volume)
    except Exception:
        path = _path(folder, name)
    script = "$p = New-Object System.Media.SoundPlayer '%s'; $p.PlayLooping(); Start-Sleep -Seconds 86400" % path.replace("'", "''")
    try:
        _LOOP['Job'] = subprocess.Popen(['powershell', '-NoProfile', '-WindowStyle', 'Hidden', '-Command', script],
                                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except OSError:
        _LOOP['Job'] = None


def stop():
    """Stops the ambience."""
    job = _LOOP['Job']
    if job is not None:
        try:
            job.terminate()
        except OSError:
            pass
    if _LOOP['Name']:
        EVENTS.append(('stop', ''))
    _LOOP['Job'], _LOOP['Name'] = None, ''


def cues(before, after, lines):
    """What a move sounds like: compare the game before and after it, and the lines it printed. Returns effect
    names in order, and the ambience that should be playing ('drone' in the net, 'rain' on the board)."""
    out = []
    text = '\n'.join(str(l) for l in lines)
    if after['Jacked'] and not before['Jacked']:
        out.append('jackin')
    if before['Jacked'] and not after['Jacked']:
        out.append('jackout')
    if 'HANDSHAKE ACCEPTED' in text or ' broke ' in text or 'goes dark' in text:
        out.append('hit')
    elif 'HANDSHAKE REFUSED' in text or 'Handshake dropped' in text:
        out.append('fail')
    if ' fires at ' in text:
        out.append('shot')
    if 'hunter' in text.lower() and ('come in' in text or 'finds you' in text):
        out.append('hunter')
    if after['Jacked'] and after['Alarm'] > before['Alarm'] and after['Alarm'] >= 3 and before['Jacked']:
        out.append('alarm')
    if after['Jacked'] and before['Jacked'] and after['TraceShare'] >= 0.75 > before['TraceShare']:
        out.append('warn')
    for word in ('closes her eyes', 'closes both eyes', 'lays a ward', 'calls something', 'puts a hand on your deck', 'burns the crossing', 'You ask it for everything', 'draws on the cut stone'):
        if word in text:
            out.append('spell')
            break
    if after.get('Floor'):                     # SH2-24: a fight on the floor, the stairs or the way out has its own loop
        return out[:2], 'floor'
    return out[:2], ('drone' if after['Jacked'] else 'rain')


def snapshot(game):
    run = game['Run']
    return {'Jacked': run is not None, 'Alarm': int(run['Alarm']) if run else 0,
            'TraceShare': (float(run['Ticks']) / max(1, int(run['TraceMax']))) if run else 0.0,
            'Floor': bool(game.get('Fight'))}
