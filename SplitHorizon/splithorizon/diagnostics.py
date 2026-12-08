"""diagnostics.py - when the window freezes or something breaks, leave a note that says where (owner 2026-11-25
16:12: "Not Responding" on day 1).

- crash logs: an error inside a click or a key (Tk's report_callback_exception), in the game's worker, or one that
  reaches the top writes saves/logs/crash_<time>.log with the traceback, the version and the last commands typed.
- the watchdog: the window beats every half second. A thread watches the beat; if it stops for HANG_SECONDS, the stack
  of every thread goes into saves/logs/hang_<time>.log (once per freeze), so the next freeze names its line.
Nothing here changes the game; it only writes text files."""
import os
import sys
import threading
import time
import traceback

HANG_SECONDS = 4.0
BEAT_MS = 500
KEEP_LOGS = 20


class Diagnostics:
    def __init__(self, folder, version='', history=None):
        self.folder = os.path.join(folder, 'logs')
        self.version = version
        self.history = history if history is not None else []
        self.beat = time.monotonic()
        self.where = ''                 # what the window is doing right now (set around commands)
        self.frozen = False
        self.stopped = False
        self.thread = None
        self.written = []

    # ---- files

    def _write(self, kind, text):
        try:
            os.makedirs(self.folder, exist_ok=True)
            path = os.path.join(self.folder, '%s_%s.log' % (kind, time.strftime('%Y%m%d-%H%M%S')))
            with open(path, 'a', encoding='utf-8') as handle:
                handle.write('Split Horizon %s  %s  %s\n' % (self.version, kind, time.strftime('%Y-%m-%d %H:%M:%S')))
                handle.write('Python %s on %s\n' % (sys.version.split()[0], sys.platform))
                if self.where:
                    handle.write('Doing: %s\n' % self.where)
                if self.history:
                    handle.write('Last commands: %s\n' % ' | '.join(str(h) for h in list(self.history)[-15:]))
                handle.write('\n' + text + '\n')
            self.written.append(path)
            self._trim()
            return path
        except Exception:
            return ''

    def _trim(self):
        try:
            logs = sorted(os.path.join(self.folder, n) for n in os.listdir(self.folder) if n.endswith('.log'))
            for old in logs[:-KEEP_LOGS]:
                os.remove(old)
        except Exception:
            pass

    def crash(self, kind, value, tb, label='crash'):
        return self._write(label, ''.join(traceback.format_exception(kind, value, tb)))

    def stacks(self):
        names = {t.ident: t.name for t in threading.enumerate()}
        out = []
        for ident, frame in sys._current_frames().items():
            out.append('--- thread %s (%s)' % (names.get(ident, '?'), ident))
            out.append(''.join(traceback.format_stack(frame)))
        return '\n'.join(out)

    # ---- hooks

    def install(self, root):
        """Tk's callback errors and uncaught errors write a crash log (and still print, as before)."""
        def tk_error(kind, value, tb):
            self.crash(kind, value, tb)
            traceback.print_exception(kind, value, tb)
        root.report_callback_exception = tk_error
        old = sys.excepthook

        def hook(kind, value, tb):
            self.crash(kind, value, tb)
            old(kind, value, tb)
        sys.excepthook = hook
        if hasattr(threading, 'excepthook'):
            def thread_hook(args):
                self.crash(args.exc_type, args.exc_value, args.exc_traceback, 'crash-thread')
            threading.excepthook = thread_hook

    def start(self, root):
        """The heartbeat (on the Tk loop) and the watchdog thread."""
        def pulse():
            now = time.monotonic()
            if self.frozen:
                self._write('hang', 'The window came back after %.1f seconds.' % (now - self.beat))
                self.frozen = False
            self.beat = now
            if not self.stopped:
                try:
                    root.after(BEAT_MS, pulse)
                except Exception:
                    pass
        root.after(BEAT_MS, pulse)
        self.thread = threading.Thread(target=self._watch, name='SplitHorizonWatchdog', daemon=True)
        self.thread.start()

    def _watch(self):
        while not self.stopped:
            time.sleep(0.5)
            late = time.monotonic() - self.beat
            if late >= HANG_SECONDS and not self.frozen:
                self.frozen = True
                self._write('hang', 'The window has not answered for %.1f seconds. Every thread, where it was:\n\n%s' % (late, self.stacks()))

    def stop(self):
        self.stopped = True
