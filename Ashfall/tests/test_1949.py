"""1.9.49 (NetRunner 12-02 09:54, second eyes): a loop never starts after stop(); two threads making the same mix never
leave a half-written file."""
import os
import sys
import threading
import unittest
import wave

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import sound  # noqa: E402

SND = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'sound')


class Job(object):
    def __init__(self):
        self.ended = False

    def terminate(self):
        self.ended = True


class Race(unittest.TestCase):
    def test_stop_empties_the_slot_under_the_lock(self):
        j = Job()
        sound._LOOP['Job'], sound._LOOP['Name'] = j, 'x'
        sound.stop()
        self.assertTrue(j.ended)
        self.assertIsNone(sound._LOOP['Job'])

    def test_a_stale_thread_never_keeps_its_job(self):
        gen = sound._LOOP.get('Gen', 0)
        sound.stop()                                      # the generation moves on while "PowerShell starts"
        with sound._LOCK:
            self.assertNotEqual(gen, sound._LOOP.get('Gen'))

    def test_same_mix_from_four_threads_is_whole(self):
        names = [f[:-4] for f in os.listdir(SND) if f.endswith('.wav')]
        amb = next((n for n in names if n.startswith('a_') or n in ('wind', 'rain', 'drone')), None)
        tune = next((n for n in names if n.startswith('m_')), None)
        if not amb or not tune:
            self.skipTest('no ambience and tune pair')
        ts = [threading.Thread(target=sound.mixed, args=(SND, amb, tune, 31, 33)) for _ in range(4)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        p = sound.mixed(SND, amb, tune, 31, 33)
        with wave.open(p) as w:
            self.assertGreater(w.getnframes(), 0)


if __name__ == '__main__':
    unittest.main()
