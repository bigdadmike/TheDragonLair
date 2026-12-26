"""sound.py - Starfall's sounds (from Ashfall 1.9.26) (Doc 1.9.12, ported from Split Horizon 2's player, owner 2026-12-01: "sound that does a job"). Effects go through winsound (standard
library, Windows), one at a time and never waiting. The ambience (wind on the road, rain, the drone in a Deep Place) loops in
a hidden PowerShell SoundPlayer, so an effect does not cut it off. Anywhere but Windows nothing plays, and every
call is still recorded in EVENTS, which is what the tests read.

The WAVs are made by tools/make_sound.py (our own synthesis, standard library) and live in data/sound/.
"""
import os
import re
import subprocess
import sys

import threading

EVENTS = []                  # ('effect', name) and ('loop', name) and ('stop', ''), newest last
_LOOP = {'Name': '', 'Job': None, 'Volume': 100}
_LOCK = threading.Lock()     # NetRunner 12-02 09:54: stop() and "check the generation, keep the job" never interleave


def _write_wav(target, params, frames):
    """Write to a temp name, then put it in place: two threads making the same mix never leave a half-written file."""
    import wave
    tmp = '%s.%d.%d.tmp' % (target, os.getpid(), threading.get_ident())
    with wave.open(tmp, 'wb') as out:
        out.setparams(params)
        out.writeframes(frames)
    os.replace(tmp, target)


STYLE = 'soft'        # 1.9.48 (owner 12-02 09:04): 'soft' (the default) or 'chip' (the first set, kept in sound\chip)


def _path(folder, name):
    if STYLE == 'chip':
        old = os.path.join(folder, 'chip', name + '.wav')
        if os.path.isfile(old):
            return old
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
    target = os.path.join(tempfile.gettempdir(), 'starfall_%s_%s_%d.wav' % (STYLE, name, volume))
    if os.path.isfile(target) and os.path.getmtime(target) >= os.path.getmtime(source):
        return target
    with wave.open(source, 'rb') as inp:
        params, frames = inp.getparams(), inp.readframes(inp.getnframes())
    source_samples = array.array('h', frames)
    samples = array.array('h', [value * volume // 100 for value in source_samples])     # one pass, no per-index stores
    _write_wav(target, params, samples.tobytes())
    return target


MUSIC = {'town': 'm_town', 'wind': 'm_wind', 'rain': 'm_rain', 'drone': 'm_drone'}     # 1.9.26: each place's tune
BATTLE = 'm_battle'


def mixed(folder, amb, music, amb_vol, music_vol):
    """One loop of a place's ambience with its tune over it, each at its own share of the system volume (0-100). The
    tune is as long as the ambience (or a whole number of its turns, for the short drone), so the mix loops seamlessly.
    Made once per mix and volume pair, in the temp folder."""
    import array
    import tempfile
    import wave
    target = os.path.join(tempfile.gettempdir(), 'starfall_mix_%s_%s_%s_%d_%d.wav' % (STYLE, amb or 'none', music or 'none', amb_vol, music_vol))
    srcs = [p for p in (_path(folder, amb) if amb else None, _path(folder, music) if music else None) if p]
    if os.path.isfile(target) and all(os.path.getmtime(target) >= os.path.getmtime(p) for p in srcs):
        return target
    params, tracks = None, []
    for name, vol in ((amb, amb_vol), (music, music_vol)):
        if not name or vol <= 0 or not os.path.isfile(_path(folder, name)):
            continue
        with wave.open(_path(folder, name), 'rb') as inp:
            params = params or inp.getparams()
            tracks.append((array.array('h', inp.readframes(inp.getnframes())), vol))
    if not tracks:
        return None
    n = max(len(t) for t, _ in tracks)
    try:
        import audioop                                # 1.9.47: C speed where Python has it (to 3.12); the loop below otherwise
        mix = bytes(2 * n)
        for t, vol in tracks:
            k = len(t)
            reps = (t * (n // k + 1))[:n] if k < n else t
            mix = audioop.add(mix, audioop.mul(reps.tobytes(), 2, vol / 100.0), 2)
        out = array.array('h', mix)
    except ImportError:
        out = array.array('h', bytes(2 * n))
        for t, vol in tracks:
            k = len(t)
            reps = (t * (n // k + 1))[:n] if k < n else t
            for i, v in enumerate(reps):
                out[i] = max(-32767, min(32767, out[i] + v * vol // 100))
    _write_wav(target, params, out.tobytes())
    return target


def loop(folder, name, enabled=True, volume=100, music=None, music_volume=0):
    """Starts a looping ambience at a volume (the one already playing stops), with the place's tune mixed in at its own
    volume when music_volume > 0 (1.9.26). The same again does nothing; both volumes 0 is silence."""
    key = '%s+%s' % (name, music or '')
    if key == _LOOP['Name'] and _LOOP['Job'] is not None and (int(volume), int(music_volume)) == _LOOP['Volume']:
        return
    stop()
    EVENTS.append(('loop', name))
    if music and music_volume > 0:
        EVENTS.append(('music', music))
    _LOOP['Name'], _LOOP['Volume'] = key, (int(volume), int(music_volume))
    if not enabled or (int(volume) <= 0 and int(music_volume) <= 0) or not sys.platform.startswith('win'):
        return
    with _LOCK:
        _LOOP['Gen'] = _LOOP.get('Gen', 0) + 1
        _LOOP['Job'] = _PENDING                       # a loop is on its way: the same call again waits for it, not a second one
    gen = _LOOP['Gen']                                # 1.9.47 (Ashfall 1.9.47, owner 12-02 08:59): a new mix is made off the window's
    threading.Thread(target=_start_loop, args=(gen, folder, name, int(volume), music, int(music_volume)),   # thread,
                     daemon=True).start()            # so the window never stops answering while it is built


class _Pending(object):
    def terminate(self):
        pass


_PENDING = _Pending()


def _start_loop(gen, folder, name, volume, music, music_volume):
    try:
        if music and music_volume > 0:
            path = mixed(folder, name if volume > 0 else '', music, volume, music_volume)
        elif os.path.isfile(_path(folder, name)):
            path = scaled(folder, name, volume)
        else:
            path = None
    except Exception:
        path = _path(folder, name) if name else None
    if not path or gen != _LOOP.get('Gen'):           # nothing to play, or the place changed while the mix was made
        return
    script = "$p = New-Object System.Media.SoundPlayer '%s'; $p.PlayLooping(); Start-Sleep -Seconds 86400" % path.replace("'", "''")
    try:
        job = subprocess.Popen(['powershell', '-NoProfile', '-WindowStyle', 'Hidden', '-Command', script],
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except OSError:
        return
    with _LOCK:
        if gen == _LOOP.get('Gen'):
            _LOOP['Job'] = job
            return
    try:                                              # stopped or changed while PowerShell was starting
        job.terminate()
    except OSError:
        pass


def stop():
    """Stops the ambience (and any loop still being made: its thread sees the new generation and does not start)."""
    with _LOCK:
        _LOOP['Gen'] = _LOOP.get('Gen', 0) + 1
        job = _LOOP['Job']
        _LOOP['Job'] = None
    if job is not None:
        try:
            job.terminate()
        except OSError:
            pass
    if _LOOP['Name']:
        EVENTS.append(('stop', ''))
    _LOOP['Name'] = ''


def cues(before, after, lines):
    """What a move sounds like in Starfall (Doc SF-4, owner 2026-12-02 00:30: the Ashfall sound for Starfall too).
    before/after: the screen names around the move; lines: what it printed. Returns effects in order (at most two)."""
    out = []
    text = '\n'.join(str(l) for l in lines)
    if after == 'fight' and before != 'fight':
        out.append('alarm')
    if re.search(r'turret \d+[^\n]*\bHIT\b', text):
        out += ['laser', 'hit']
    elif re.search(r'turret \d+[^\n]*\bMISS\b', text):
        out += ['laser', 'miss']
    if re.search(r'(?:goes dark and starts|go dark and start) to tumble|strikes her colours and begs', text):
        out.insert(0, 'win')
    if re.search(r'\(natural 20\)', text):
        out.insert(0, 'crit')
    if re.search(r'lifts from|Drive is hot|The stars smear', text):
        out.insert(0, 'jump')
    if re.search(r'^(Sold|Bought|You buy|You sell)', text, re.M):
        out.insert(0, 'trade')
    if re.search(r'COMMISSION DONE|LEVEL|ACHIEVEMENT', text):
        out.insert(0, 'quest' if ('COMMISSION' in text or 'ACHIEVEMENT' in text) else 'level')
    if not out and re.search(r'\bSUCCESS\b', text):
        out.append('dice')
    elif not out and re.search(r'\bFAILED\b', text):
        out.append('fail')
    if 'alarm' in out:
        out.remove('alarm')
        out.insert(0, 'alarm')
    return out[:2]


BED_BY_SCREEN = {'arrive': 'a_long', 'port': 'a_port', 'scene': 'a_port'}     # SF-15: quiet beds under the music (no bed in a fight)


def bed(screen):
    return BED_BY_SCREEN.get(screen or 'title', '')


MUSIC_BY_SCREEN = {'fight': 'm_battle', 'arrive': 'm_long', 'port': 'm_port', 'scene': 'm_port', 'create': 'm_title', 'over': 'm_title', 'title': 'm_title'}


def tune(screen):
    return MUSIC_BY_SCREEN.get(screen or 'title', 'm_port')
