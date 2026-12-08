"""Split Horizon - what the reader says, and saying it. Drop-in for RC2 step 2 (Doc, 2026-11-23, for Netrunner).

Two halves, kept apart on purpose:
  spoken(lines), spoken_choices(choices), spoken_gauge(...)  - pure text, tested everywhere, no Windows needed
  speak(text), stop(job)                                      - Windows' own voice through a hidden PowerShell (no installs);
                                                                returns None off Windows, and the game plays silent.
Owner, 19:57: "read aloud will be important". 20:48: "the reader for campaign and dialogue".
The rule: the reader speaks sentences, never screen furniture.
"""
import os, re, subprocess, tempfile

NUMBER_WORDS = ('zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine')
# how a name on the screen is said. Data, so a module's speaker can be added without touching code.
# Shakespeare's speaks-badly list, group A (SPEAKS-BADLY_main-story.md 11743c61, 2026-11-23 20:51)
SAY_AS = {'sYn3rgy': 'Synergy', 'SYSOP': 'Synergy', 'SYSOP.EXE': 'sis-op dot E X E', 'ICE': 'ice', 'pid': 'P I D', 'SOC': 'sock',
          'RESTORE_POINT': 'restore point'}
# capitals that stay capitals (spelled or said as a word by any voice); every other word in capitals is said level
ACRONYMS = {'AUR', 'BWA', 'HKF', 'CRV', 'TSL', 'AI', 'ID', 'OK', 'TV', 'PM', 'AM', 'E', 'X', 'D', 'P', 'I', 'A'}
TENS = ('', '', 'twenty', 'thirty', 'forty', 'fifty')
TEENS = ('ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen')
_SPEAKER = re.compile(r"^([A-Za-z][A-Za-z0-9 .'-]{0,24})(?<![ -])> (.*)$")
_FURNITURE = re.compile(r'^[\s\-=_*#|+.~]*$')            # rules, blank lines, box edges


def say_name(name):
    """A speaker's name as a voice should say it: MARROW -> Marrow, sYn3rgy -> Synergy."""
    name = name.strip()
    if name in SAY_AS:
        return SAY_AS[name]
    return name.title() if name.isupper() else name


def _two_digits(n):
    if n < 10:
        return NUMBER_WORDS[n]
    if n < 20:
        return TEENS[n - 10]
    return TENS[n // 10] + ('' if n % 10 == 0 else '-' + NUMBER_WORDS[n % 10])


def clock(match):
    """04:40 -> 'oh four forty', 23:05 -> 'twenty-three oh five', 09:00 -> 'oh nine hundred'."""
    hours, minutes = int(match.group(1)), int(match.group(2))
    if hours > 23 or minutes > 59:
        return match.group(0)
    said = ('oh ' + NUMBER_WORDS[hours]) if match.group(1).startswith('0') else _two_digits(hours)
    if minutes == 0:
        return said + ' hundred'
    return said + ' ' + (('oh ' + NUMBER_WORDS[minutes]) if minutes < 10 else _two_digits(minutes))


def _level(word):
    """A word in capitals said level: headings and stress (a voice cannot hear capitals)."""
    w = word.group(0)
    return w if w in ACRONYMS else w.lower()


def _clean(text):
    """One line of prose with the things a voice trips on taken out."""
    text = re.sub(r'\s{2,}', ' ', text.strip())
    started_upper = text[:1].isupper()
    text = re.sub(r'(?<![\d:])(\d{1,2}):(\d{2})(?![\d:])', clock, text)          # clock times
    text = re.sub(r'(?<=\d),(?=\d{3}\b)', '', text)                               # 21,477 -> 21477, never a pause
    text = re.sub(r'^[-*>]+\s+', '', text)                 # list dashes and prompt arrows at the start
    text = re.sub(r'\s+->\s+', ' to ', text)               # arrows inside a sentence
    text = text.replace(' - ', ', ').replace('--', ', ')
    text = re.sub(r'\b(\d+)/(\d+)\b', r'\1 of \2', text)                # 3/4 -> 3 of 4
    for shown, said in sorted(SAY_AS.items(), key=lambda kv: -len(kv[0])):
        text = re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % re.escape(shown), said, text)
    text = re.sub(r'\b[A-Z][A-Z\']+\b', _level, text)
    text = re.sub(r'([.!?]\s+)([a-z])', lambda m: m.group(1) + m.group(2).upper(), text)   # a sentence starts with a capital
    if started_upper:
        text = text[:1].upper() + text[1:]
    if text and text[-1] not in '.!?:':
        text += '.'
    return text


def spoken_line(line):
    """One printed line as a sentence to speak; '' for a line that is only decoration."""
    text = str(line).rstrip()
    if text.lstrip().startswith('[ROLL]'):                 # a roll: who, the roll, the target and the result, not the sums
        roll = re.match(r'^\s*\[ROLL\]\s*(.*?): rolled (\d+), needed (\d+) or less.*\.\s*([^.]+)\.$', text)
        if roll:
            return '%s: rolled %s, needed %s. %s.' % (_clean(roll.group(1)).rstrip('.'), roll.group(2), roll.group(3), roll.group(4).capitalize())
        d20 = re.match(r'^\s*\[ROLL\]\s*(.*?): d20 (\d+).*?= (\d+) vs (DC|AC) (\d+).*\.\s*([^.]+)\.$', text)
        if d20:                                             # the d20: the die, the total, what it had to beat, the result
            return '%s: rolled %s, %s against %s %s. %s.' % (_clean(d20.group(1)).rstrip('.'), d20.group(2), d20.group(3), d20.group(4), d20.group(5),
                                                          d20.group(6).capitalize())
        return ''                                           # a how-it-was-made note: on the screen, not read
    if _FURNITURE.match(text):
        return ''
    head = re.match(r'^-{2,}\s*(.*?)\s*-{2,}$', text) or re.match(r'^\*\*\s*(.*?)\s*\**$', text)
    if head:
        return _clean(head.group(1))
    if re.match(r'^\s*\d+\.\s', text):                      # a choice line: the choices are read by spoken_choices
        return ''
    if re.match(r'^(Type|Press|Pick) ', text.strip()):      # "Type the number of your choice." - the list says it
        return ''
    said = _SPEAKER.match(text.strip())
    if said:
        return '%s says: %s' % (say_name(said.group(1)), _clean(said.group(2)))
    return _clean(text)


def spoken_title(title):
    """What the game waits for (the YOUR MOVE title), always said: "Pick one (1-2)." -> "Pick one, 1 to 2."."""
    text = re.sub(r'\((\d+)-(\d+)\)', r', \1 to \2', str(title))
    return _clean(text.replace(' ,', ',')) if text.strip() else ''


def spoken(lines):
    """The lines of a scene as one text to speak. Wrapped lines (indented continuations) rejoin their sentence, a line
    that ends in a comma or a colon runs on into the next, and a speaker is named once for a run of their lines."""
    out, speaker, open_end = [], None, False
    for raw in lines:
        raw = str(raw)
        if out and raw.startswith('    ') and raw.strip() and not re.match(r'^\s*\d+\.\s', raw):
            out[-1] = out[-1].rstrip('.') + ' ' + _clean(raw)   # a continuation of the line above
            continue
        one = spoken_line(raw)
        if not one:
            if raw.strip():
                speaker, open_end = None, False
            continue
        said = _SPEAKER.match(raw.strip())
        who = say_name(said.group(1)) if said else None
        if who is not None and who == speaker:
            one = one[len('%s says: ' % who):]
        if out and open_end and who in (None, speaker):
            out[-1] = out[-1].rstrip('.') + ' ' + one[0].lower() + one[1:] if one[:1].isupper() and not one.startswith(('I ', 'Synergy', 'Marrow')) else out[-1].rstrip('.') + ' ' + one
        else:
            out.append(one)
        speaker = who if who is not None else (speaker if open_end else None)
        open_end = raw.rstrip().endswith((',', ':'))
    return '\n'.join(out)


def spoken_choices(choices):
    """The reply list, read after the scene: 'You can: one, Ask Synergy what it is. Two, ...'"""
    choices = [str(c).strip() for c in choices if str(c).strip()]
    if not choices:
        return ''
    parts = []
    for i, text in enumerate(choices, 1):
        number = NUMBER_WORDS[i] if i < len(NUMBER_WORDS) else str(i)
        body = _clean(re.sub(r'^\d+\.\s*', '', text))
        parts.append('%s, %s' % (number.capitalize() if parts else number, body))
    return 'You can: ' + ' '.join(parts)


def spoken_gauge(name, value, top=None):
    """A panel gauge as a sentence: ('memory', 3, 4) -> 'Memory three of four.'"""
    word = lambda n: NUMBER_WORDS[n] if isinstance(n, int) and 0 <= n < len(NUMBER_WORDS) else str(n)
    return '%s %s%s.' % (str(name).capitalize(), word(value), (' of %s' % word(top)) if top is not None else '')


# ---- Piper (owner 2026-11-25 14:00 via Coro: "we want the piper female voice"). The same engine and voice the Card Shop
# ships (MagicSim tools/piper, "the Piper lady", owner Sat 11:50): en-GB Southern English Female. tools/piper/piper.exe and
# tools/piper/voices/*.onnx in the game folder. Each sentence is made into a WAV and played in its own hidden
# PowerShell SoundPlayer, so a sound effect (winsound) never cuts the voice off. Off Windows, or with no Piper, the
# Windows voice below is used.
PIPER_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools', 'piper')


SPEEDS = [('Slow', -3), ('Easy', -1), ('Normal', 0), ('Brisk', 2), ('Fast', 4)]     # MagicSim's reading speeds (owner 00:57)


def speed_name(rate):
    return min(SPEEDS, key=lambda nv: abs(nv[1] - int(rate or 0)))[0]


def windows_voices():
    """The Windows voices installed (System.Speech), by name: ['Microsoft Zira Desktop', ...]. Slow (a PowerShell call):
    the Settings window asks for them on a thread, the way MagicSim does. Empty off Windows."""
    if os.name != 'nt':
        return []
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command', 'Add-Type -AssemblyName System.Speech; '
                              '(New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }'],
                             capture_output=True, text=True, timeout=20, creationflags=0x08000000).stdout
        return [l.strip() for l in out.splitlines() if l.strip()]
    except Exception:
        return []


def piper_voices(folder=PIPER_DIR):
    """[(label, model path)] for every Piper voice installed: 'Piper: Southern English Female (en-GB)'."""
    import glob
    exe = os.path.join(folder, 'piper.exe' if os.name == 'nt' else 'piper')
    if not os.path.exists(exe):
        return []
    out = []
    for model in sorted(glob.glob(os.path.join(folder, 'voices', '*.onnx'))):
        parts = os.path.basename(model)[:-5].split('-')
        lang = '-'.join(parts[:2]).replace('en-gb', 'en-GB').replace('en-us', 'en-US') if len(parts) >= 3 else '?'
        who = ' '.join(parts[2:-1] if len(parts) > 3 else parts[2:3]).replace('_', ' ').title()
        out.append(('Piper: %s (%s)' % (who, lang), model))
    return out


def piper_model(voice='', folder=PIPER_DIR):
    """The Piper model to use: none when Windows' voice was picked on purpose; the female voice when nothing was picked."""
    if voice == 'windows' or (voice and not voice.startswith('Piper:')):
        return None
    found = piper_voices(folder)
    if voice:
        return next((m for label, m in found if label == voice), None)
    return next((m for label, m in found if 'Female' in label), found[0][1] if found else None)


class PiperJob(object):
    """Says text with Piper a sentence at a time (the next is made while this one plays). poll()/kill() like a process."""
    def __init__(self, text, model, rate=0, folder=PIPER_DIR):
        import threading
        self.text, self.model, self.folder = text, model, folder
        self.scale = max(0.5, min(1.8, 1.0 - 0.06 * int(rate)))
        self.stopped, self.done, self.player = False, False, None
        threading.Thread(target=self._run, daemon=True).start()

    def sentences(self):
        return [m.group(0).strip() for m in re.finditer(r'[^.!?\n]+[.!?]*', self.text) if re.search(r'[A-Za-z0-9]', m.group(0))]

    def _synth(self, index, sentence):
        wav = os.path.join(tempfile.gettempdir(), 'splithorizon_piper_%d_%d.wav' % (id(self) % 100000, index))
        exe = os.path.join(self.folder, 'piper.exe' if os.name == 'nt' else 'piper')
        try:
            subprocess.run([exe, '--model', self.model, '--output_file', wav, '--length_scale', '%.2f' % self.scale], input=sentence.encode('utf-8'),
                           capture_output=True, timeout=60, cwd=self.folder, creationflags=0x08000000 if os.name == 'nt' else 0)
            return wav if os.path.exists(wav) else None
        except Exception:
            return None

    def _run(self):
        import threading
        items, ready = self.sentences(), {}

        def make(i):
            if i < len(items):
                ready[i] = self._synth(i, items[i])
        make(0)
        for i in range(len(items)):
            if self.stopped:
                break
            ahead = threading.Thread(target=make, args=(i + 1,), daemon=True)
            ahead.start()
            wav = ready.pop(i, None)
            if wav and not self.stopped:
                try:
                    self.player = subprocess.Popen(['powershell', '-NoProfile', '-WindowStyle', 'Hidden', '-Command',
                                                    "(New-Object System.Media.SoundPlayer '%s').PlaySync()" % wav.replace("'", "''")],
                                                   creationflags=0x08000000 if os.name == 'nt' else 0)
                    self.player.wait()
                except Exception:
                    pass
            ahead.join()
            try:
                if wav:
                    os.remove(wav)
            except OSError:
                pass
        self.done = True

    def poll(self):
        return 0 if self.done else None

    def kill(self):
        self.stopped = True
        try:
            if self.player is not None and self.player.poll() is None:
                self.player.kill()
        except Exception:
            pass


def speak(text, voice='', rate=0):
    """Say text: Piper's female voice when it is installed (tools/piper), else Windows' own voice. Returns the process (stop(job) ends it), or None off Windows or on any failure.
    The same way the Card Shop's Storybook does it: System.Speech in a hidden PowerShell, the text passed by a temp file."""
    if os.name != 'nt' or not text:
        return None
    model = piper_model(voice)
    if model:
        return PiperJob(text, model, rate)
    if voice.startswith('Piper:'):
        voice = ''
    path = os.path.join(tempfile.gettempdir(), 'splithorizon_say.txt')
    try:
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        pick = ("$s.SelectVoice('%s'); " % voice.replace("'", "''")) if voice and voice != 'windows' else ''
        script = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                  "%s$s.Rate = %d; $s.Speak([IO.File]::ReadAllText('%s'))" % (pick, max(-10, min(10, int(rate))), path.replace("'", "''")))
        return subprocess.Popen(['powershell', '-NoProfile', '-WindowStyle', 'Hidden', '-Command', script], creationflags=0x08000000)
    except Exception:
        return None


def stop(job):
    """Stop a voice started by speak(). Safe on None and on a voice that has already finished."""
    try:
        if job is not None and job.poll() is None:
            job.kill()
    except Exception:
        pass
