import unittest
from altered import echoes, game

class TestV0120CleanEchoes(unittest.TestCase):
    def _base_state(self, copies=0):
        return {
            "City": {"Name": "Valen", "Seed": "v1", "Districts": [{"Name": "Docks"}]},
            "At": 0,
            "C": {"Name": "Kess"},
            "Copies": copies,
            "Echoes": {},
        }

    def test_s1_clean_vs_normal(self):
        st1 = self._base_state(copies=0)
        out1 = []
        eid1 = echoes.on_arrival(st1, out1, clean_paper=True)
        self.assertEqual(eid1, "S1")
        self.assertIn("cleared Valen's scanner before the mirror could take a copy", out1[0])

        st2 = self._base_state(copies=1)
        out2 = []
        eid2 = echoes.on_arrival(st2, out2, clean_paper=False)
        self.assertEqual(eid2, "S1")
        self.assertIn("Your Gate checksum just posted to Valen's local mirror", out2[0])

    def test_s3_clean_and_s4_zero_copies(self):
        st = self._base_state(copies=0)
        st["Echoes"] = {"S1": "held", "S2": "held"}
        out = []
        eid3 = echoes.on_arrival(st, out, clean_paper=True)
        self.assertEqual(eid3, "S3")
        self.assertIn("left the slot blank", out[0])

        out4 = []
        eid4 = echoes.on_arrival(st, out4, clean_paper=False)
        self.assertEqual(eid4, "S4")
        self.assertIn("shows zero checksums under your name", out4[0])

    def test_hurt_price_deduped(self):
        st = self._base_state(copies=0)
        st["Hurt"] = 1
        src = (pathlib.Path(__file__).resolve().parent.parent / "altered/game.py").read_text(encoding="utf-8")
        self.assertIn("'HURT: -1 to every check'", src)
        self.assertNotIn("'HURT: a hurt, -1 to every check'", src)

import pathlib
if __name__ == "__main__":
    unittest.main()
