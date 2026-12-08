"""audio.py - sound and the reading voice in their own process (the optimization pass, owner 2026-11-25 16:12: "we
should be able to use multiprocess, not singular").

The window never waits on a speaker. Every effect, ambience loop, volume change and voice line is a message on a
queue; a separate Python process (serve) plays it: it makes the quieter ambience WAVs, starts PowerShell's
SoundPlayer and System.Speech, and runs Piper. A burst of messages (dragging the volume slider, clicking fast) is
folded so only the last loop and the last voice line are played.

Audio(process=False) does the same work in this process, which is what the tests use (sound.EVENTS still records
every cue). If a process cannot be started, the window falls back to that quietly."""
import os

from . import sound, speech


def _fold(messages):
    """Of a burst, keep each effect, only the last loop/stop, and only the last voice/quiet (a newer line wins)."""
    out, ambience, voice = [], None, None
    for message in messages:
        kind = message[0]
        if kind in ('loop', 'stop'):
            ambience = message
        elif kind in ('speak', 'quiet'):
            voice = message
        else:
            out.append(message)
    if voice is not None and voice[0] == 'speak':
        out.insert(0, ('quiet',))                 # one voice at a time: what was reading stops first
    return out + [m for m in (ambience, voice) if m is not None]


class _Player:
    """The part that makes noise. Lives in the audio process (or inline)."""

    def __init__(self):
        self.voice = None

    def handle(self, message):
        kind = message[0]
        if kind == 'effect':
            sound.effect(message[1], message[2], message[3])
        elif kind == 'loop':
            sound.loop(message[1], message[2], message[3], message[4])
        elif kind == 'stop':
            sound.stop()
        elif kind == 'quiet':
            speech.stop(self.voice)
            self.voice = None
        elif kind == 'speak':
            speech.stop(self.voice)
            self.voice = speech.speak(message[1], message[2], message[3])

    def close(self):
        speech.stop(self.voice)
        self.voice = None
        sound.stop()


def serve(inbox):
    """The audio process: read messages until told to stop, or until the game's process is gone."""
    import multiprocessing
    import queue
    player = _Player()
    parent = multiprocessing.parent_process() if hasattr(multiprocessing, 'parent_process') else None
    try:
        while True:
            try:
                batch = [inbox.get(timeout=1.0)]
            except queue.Empty:
                if parent is not None and not parent.is_alive():
                    break                         # the game closed without saying goodbye: stop the loops it started
                continue
            while True:
                try:
                    batch.append(inbox.get_nowait())
                except queue.Empty:
                    break
            if any(m[0] == 'close' for m in batch):
                break
            for message in _fold(batch):
                try:
                    player.handle(message)
                except Exception:
                    pass
    finally:
        player.close()


class Audio:
    """What the window calls. Never blocks: in a process it only puts a message on the queue."""

    def __init__(self, process=False):
        self.player, self.proc, self.inbox, self.voice_token = None, None, None, 0
        if process and os.name == 'nt':
            try:
                import multiprocessing
                context = multiprocessing.get_context('spawn')
                self.inbox = context.Queue()
                self.proc = context.Process(target=serve, args=(self.inbox,), name='SplitHorizonAudio', daemon=True)
                self.proc.start()
            except Exception:
                self.proc, self.inbox = None, None
        if self.proc is None:
            self.player = _Player()

    @property
    def in_process(self):
        return self.proc is not None

    def _put(self, message):
        if self.proc is not None:
            try:
                if self.proc.is_alive():
                    self.inbox.put(message)
                    return
            except Exception:
                pass
            self.proc, self.inbox, self.player = None, None, _Player()      # the audio process died: carry on inline
        try:
            self.player.handle(message)
        except Exception:
            pass

    def effect(self, folder, name, enabled=True):
        if self.proc is not None:
            sound.EVENTS.append(('effect', name))
        self._put(('effect', folder, name, bool(enabled)))

    def loop(self, folder, name, enabled=True, volume=100):
        self._put(('loop', folder, name, bool(enabled), int(volume)))

    def stop(self):
        self._put(('stop',))

    def speak(self, text, voice='', rate=0):
        """Returns a token for quiet(); None when there is nothing to say."""
        if not text:
            return None
        self.voice_token += 1
        self._put(('speak', text, voice, int(rate)))
        return self.voice_token

    def quiet(self, token=None):
        self._put(('quiet',))

    def close(self):
        if self.proc is not None:
            try:
                self.inbox.put(('close',))
                self.proc.join(1.5)
                if self.proc.is_alive():
                    self.proc.terminate()
            except Exception:
                pass
            self.proc = None
        elif self.player is not None:
            self.player.close()
