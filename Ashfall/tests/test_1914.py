"""1.9.14: every setting in one place; the read-along off by default and offered at a new character."""
import json, os, tempfile, unittest
from ashfall import settings, speech


class Settings1914(unittest.TestCase):
    def test_defaults(self):
        st = settings.migrate({})
        self.assertFalse(st['Reader'])
        self.assertTrue(st['AskReader'])
        self.assertEqual(st['Ambience'], 70)   # 1.9.48: the softer loops start higher
        self.assertTrue(st['Sound'] and st['Effects'])
        self.assertEqual(st['Voice'], '')               # '' = the Piper female voice when Piper is there
        for k in settings.DEFAULTS:
            self.assertIn(k, settings.LABELS, k)

    def test_old_file_gets_reader_off_once(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, 'settings.json')
        json.dump({'Reader': True, 'Speed': 2}, open(p, 'w'))
        st = settings.load(p)
        self.assertFalse(st['Reader'])
        self.assertEqual(st['Speed'], 2)                # the player's own choices stay
        st['Reader'] = True                             # the player turns it back on
        settings.save(p, st)
        self.assertTrue(settings.load(p)['Reader'])     # and it stays on

    def test_reset(self):
        st = settings.migrate({'Ambience': 0, 'Reader': True})
        settings.reset(st)
        self.assertEqual(st['Ambience'], 70)   # 1.9.48: the softer loops start higher
        self.assertFalse(st['Reader'])

    def test_voice_volume_scales(self):
        import array, wave
        p = os.path.join(tempfile.mkdtemp(), 'v.wav')
        with wave.open(p, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
            w.writeframes(array.array('h', [10000, -10000] * 100).tobytes())
        speech.quieter(p, 60)
        with wave.open(p) as w:
            a = array.array('h', w.readframes(w.getnframes()))
        self.assertEqual(max(a), 6000)


class Voices1914(unittest.TestCase):
    def test_voices_from_other_games_women_first_default(self):
        d, o = tempfile.mkdtemp(), tempfile.mkdtemp()
        os.makedirs(os.path.join(d, 'voices'))
        open(os.path.join(d, 'piper'), 'w').close()
        open(os.path.join(d, 'piper.exe'), 'w').close()
        for folder, names in ((os.path.join(d, 'voices'), ['en-gb-southern_english_female-low']), (o, ['en-gb-alan-low', 'en_US-amy-medium'])):
            for n in names:
                for ext in ('.onnx', '.onnx.json'):
                    open(os.path.join(folder, n + ext), 'w').close()
        open(os.path.join(o, 'half.onnx'), 'w').close()          # no .json: not a voice yet
        found = speech.piper_voices(d, extra=[o])
        labels = [l for l, _ in found]
        self.assertEqual(len(found), 3)
        self.assertIn('Piper: Alan (en-GB, man)', labels)
        self.assertTrue(labels[0].endswith('woman)'))
        keep = speech.VOICE_DIRS[:]
        speech.VOICE_DIRS[:] = [o]
        try:
            self.assertTrue(speech.piper_model('', d).endswith('southern_english_female-low.onnx'))
            self.assertTrue(speech.piper_model('Piper: Alan (en-GB)', d).endswith('alan-low.onnx'))    # a label saved by 1.9.13
        finally:
            speech.VOICE_DIRS[:] = keep

    def test_links(self):
        self.assertTrue(speech.MORE_PIPER.startswith('https://huggingface.co/rhasspy/piper-voices'))
        self.assertEqual(speech.MORE_WINDOWS, 'ms-settings:speech')


if __name__ == '__main__':
    unittest.main()
