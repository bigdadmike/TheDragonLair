"""pgsound.py - sound and the reader's voice for the tkinter games when they run on pgtk (web-common, 2026-12-20).

The PC games play their WAVs through Windows (winsound and a hidden PowerShell) and read aloud with Windows' voice. A
browser has neither, so on pgtk:
  - effects and the looping ambience and music play through pygame.mixer, from the .ogg beside each .wav;
  - the reader speaks with the browser's own voice (speechSynthesis).
A browser lets sound start only after the player's first click or key, so the mixer starts then (pgtk's first_input).
The game's own sound.py still decides WHAT plays (cues, bed, tune); this only replaces HOW.

    pgsound.install(sound_module, speech_module)   # after pgtk.install(), before the window opens
"""
import os
import sys

import pygame

WEB = sys.platform == 'emscripten'
_S = {'ready': False, 'failed': False, 'want': None, 'cache': {}, 'mod': None}


def _file(mod, folder, name):
    """The .ogg for a sound (the chip set when that style is on), else the .wav where the mixer can read it."""
    style = getattr(mod, 'STYLE', 'soft')
    bases = ([os.path.join(folder, 'chip', name)] if style == 'chip' else []) + [os.path.join(folder, name)]
    for b in bases:
        for ext in ('.ogg',) if WEB else ('.ogg', '.wav'):
            if os.path.isfile(b + ext):
                return b + ext
    return None


def _sound(path):
    s = _S['cache'].get(path)
    if s is None:
        s = pygame.mixer.Sound(path)
        _S['cache'][path] = s
    return s


def wake():
    """The first click or key: start the mixer, and the loop that was asked for before it."""
    if _S['ready'] or _S['failed']:
        return
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(22050, -16, 2, 1024)
        pygame.mixer.set_num_channels(12)
        pygame.mixer.set_reserved(2)
        _S['ready'] = True
        if _S['want']:
            _play_loop(*_S['want'])
    except Exception as e:
        _S['failed'] = True
        print('sound: off (%s)' % e)


def _play_loop(folder, name, volume, music, music_volume):
    mod = _S['mod']
    try:
        a, b = pygame.mixer.Channel(0), pygame.mixer.Channel(1)
        a.stop()
        b.stop()
        if name and volume > 0:
            p = _file(mod, folder, name)
            if p:
                a.play(_sound(p), loops=-1)
                a.set_volume(volume / 100.0)
        if music and music_volume > 0:
            p = _file(mod, folder, music)
            if p:
                b.play(_sound(p), loops=-1)
                b.set_volume(music_volume / 100.0)
    except Exception as e:
        print('sound loop:', e)


def install(mod, speech=None):
    """Replace mod.effect / mod.loop / mod.stop (and speech.speak / speech.stop) with pygame and browser versions."""
    import pgtk
    _S['mod'] = mod
    pgtk._APP.first_input.append(wake)
    events = getattr(mod, 'EVENTS', [])
    state = getattr(mod, '_LOOP', {'Name': ''})

    def effect(folder, name, enabled=True):
        events.append(('effect', name))
        if not enabled or not _S['ready']:
            return False
        p = _file(mod, folder, name)
        if not p:
            return False
        try:
            _sound(p).play()
            return True
        except Exception:
            return False

    def loop(folder, name, enabled=True, volume=100, music=None, music_volume=0):
        key = '%s+%s' % (name, music or '')
        if key == state.get('Name') and (int(volume), int(music_volume)) == state.get('Volume') and _S['want'] is not None:
            return
        stop()
        events.append(('loop', name))
        if music and music_volume > 0:
            events.append(('music', music))
        state['Name'], state['Volume'] = key, (int(volume), int(music_volume))
        if not enabled or (int(volume) <= 0 and int(music_volume) <= 0):
            return
        _S['want'] = (folder, name, int(volume), music, int(music_volume))
        if _S['ready']:
            _play_loop(*_S['want'])

    def stop():
        _S['want'] = None
        if _S['ready']:
            try:
                pygame.mixer.Channel(0).stop()
                pygame.mixer.Channel(1).stop()
            except Exception:
                pass
        if state.get('Name'):
            events.append(('stop', ''))
        state['Name'] = ''

    mod.effect, mod.loop, mod.stop = effect, loop, stop
    if speech is not None and WEB:
        speech.speak = speak
        speech.stop = hush
        if hasattr(speech, 'windows_voices'):
            speech.windows_voices = lambda *a, **kw: []
        if hasattr(speech, 'piper_voices'):
            speech.piper_voices = lambda *a, **kw: []


class _BrowserVoice(object):
    def poll(self):
        try:
            import platform
            return None if bool(platform.window.speechSynthesis.speaking) else 0
        except Exception:
            return 0

    def terminate(self):
        hush(self)

    kill = terminate

    def wait(self, timeout=None):
        return 0


def speak(text, voice='', rate=0, volume=100):
    """The reader in a browser: the page's own voice. rate is Windows' -10..10, turned into the browser's 0.5..2."""
    if not text:
        return None
    try:
        import json
        import platform
        r = max(0.5, min(2.0, 1.0 + int(rate) / 10.0))
        platform.window.eval('(function(){var s=window.speechSynthesis;if(!s)return;s.cancel();var u=new SpeechSynthesisUtterance(%s);'
                             'u.rate=%s;u.volume=%s;s.speak(u);})()' % (json.dumps(str(text)), r, max(0.0, min(1.0, int(volume) / 100.0))))
        return _BrowserVoice()
    except Exception:
        return None


def hush(job=None):
    try:
        import platform
        platform.window.eval('(function(){if(window.speechSynthesis)window.speechSynthesis.cancel();})()')
    except Exception:
        pass
