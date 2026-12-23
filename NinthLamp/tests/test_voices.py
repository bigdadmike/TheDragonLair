"""A voice each (owner 12-07 15:29 "the different voices"; Doc 15:37: "which Piper voices we can bundle, and whether
speech.py can switch voice per line"; NetRunner). speak(text, voice=label) already picks the voice on every call.
New: one Piper file that holds many people lists each of them as a voice."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from ninthlamp import speech  # noqa: E402


def piper_folder(root, models):
    """A pretend Piper: the engine's file and voices/<name>.onnx + .onnx.json. models: {name: config dict}."""
    os.makedirs(os.path.join(root, 'voices'))
    open(os.path.join(root, 'piper.exe' if os.name == 'nt' else 'piper'), 'w').close()
    for name, cfg in models.items():
        open(os.path.join(root, 'voices', name + '.onnx'), 'w').close()
        with open(os.path.join(root, 'voices', name + '.onnx.json'), 'w') as h:
            json.dump(cfg, h)


class Voices(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.own = speech.own_voices_dir
        speech.own_voices_dir = lambda folder=None: os.path.join(self.tmp, 'none')

    def tearDown(self):
        speech.own_voices_dir = self.own

    def list(self):
        return speech.piper_voices(self.tmp, extra=[])

    def test_one_person_one_voice(self):
        piper_folder(self.tmp, {'en-gb-southern_english_female-low': {'num_speakers': 1, 'speaker_id_map': {}}})
        v = self.list()
        self.assertEqual([l for l, _ in v], ['Piper: Southern English Female (en-GB, woman)'])
        self.assertEqual(speech.split_model(v[0][1]), (v[0][1], None))

    def test_a_many_voiced_file_lists_its_people(self):
        ids = {'p%d' % (225 + i): i for i in range(30)}
        piper_folder(self.tmp, {'en_GB-vctk-medium': {'num_speakers': 30, 'speaker_id_map': ids}})
        v = self.list()
        self.assertEqual(len(v), speech.SPEAKERS_SHOWN)
        self.assertEqual(v[0][0], 'Piper: Vctk p225 (en-GB)')
        path, who = speech.split_model(v[3][1])
        self.assertTrue(path.endswith('en_GB-vctk-medium.onnx'))
        self.assertEqual(who, 3)

    def test_a_pick_list_chooses_who_is_offered(self):
        ids = {'p%d' % (225 + i): i for i in range(30)}
        piper_folder(self.tmp, {'en_GB-vctk-medium': {'num_speakers': 30, 'speaker_id_map': ids}})
        with open(os.path.join(self.tmp, 'voices', 'en_GB-vctk-medium.onnx.pick.json'), 'w') as h:
            json.dump({'p231': 'woman', 'p240': 'man', 'p999': 'nobody'}, h)
        v = self.list()
        self.assertEqual([l for l, _ in v], ['Piper: Vctk p231 (en-GB, woman)', 'Piper: Vctk p240 (en-GB, man)'])
        self.assertEqual(speech.split_model(v[1][1])[1], 15)
        self.assertEqual(speech.piper_model('Piper: Vctk p240 (en-GB, man)', self.tmp), v[1][1])

    def test_the_job_asks_piper_for_that_person(self):
        calls = []
        real = speech.subprocess.run
        speech.subprocess.run = lambda cmd, **k: calls.append(cmd)
        try:
            job = speech.PiperJob.__new__(speech.PiperJob)
            job.folder, job.scale, job.volume = self.tmp, 1.0, 100
            job.model, job.speaker = speech.split_model('C:\\x\\v.onnx' + speech.SPEAKER_MARK + '7')
            job._synth(0, 'Hello.')
            job.model, job.speaker = speech.split_model('C:\\x\\one.onnx')
            job._synth(1, 'Hello.')
        finally:
            speech.subprocess.run = real
        self.assertEqual(calls[0][calls[0].index('--speaker') + 1], '7')
        self.assertEqual(calls[0][calls[0].index('--model') + 1], 'C:\\x\\v.onnx')
        self.assertNotIn('--speaker', calls[1])


if __name__ == '__main__':
    unittest.main()
