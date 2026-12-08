import unittest
from splithorizon import speech
SCENE = ["---- ACT 1 ----", "Port Meridian. 04:40. The tide is in and the capsule hotel smells of it.",
         "On the shelf by your head: a cyberdeck, second-hand. It is how a runner", "    gets into the Lattice, the city's net.",
         "SYSOP.EXE, pid 1, uptime 21,477 days.", "sYn3rgy> Oh good, a user. It has been a while.", "MARROW> Sit. Eat.",
         "------------------------", "", "  1. Ask sYn3rgy what it is.", "  2. Ignore the window. Check the board.", "Type the number of your choice."]
class Spoken(unittest.TestCase):
    def test_speaker_is_named_in_words(self):
        self.assertEqual(speech.spoken_line("MARROW> Sit. Eat."), "Marrow says: Sit. Eat.")
        self.assertEqual(speech.spoken_line("sYn3rgy> Filed."), "Synergy says: Filed.")
    def test_no_screen_furniture_is_spoken(self):
        said = speech.spoken(SCENE)
        for bad in (">", "----", "sYn3rgy", "Ask ", "Ignore the window", "Type the number"):
            self.assertNotIn(bad, said)
    def test_heading_is_a_plain_phrase(self):
        self.assertEqual(speech.spoken_line("---- ACT 1 ----"), "Act 1.")
    def test_wrapped_line_rejoins_its_sentence(self):
        self.assertIn("It is how a runner gets into the Lattice, the city's net.", speech.spoken(SCENE))
    def test_every_prose_line_survives(self):
        said = speech.spoken(SCENE).split("\n")
        self.assertEqual(len(said), 6)
        self.assertTrue(said[1].startswith("Port Meridian."))
    def test_choices_are_read_as_a_list(self):
        self.assertEqual(speech.spoken_choices(["1. Ask sYn3rgy what it is.", "2. Ignore the window. Check the board."]),
                         "You can: one, Ask Synergy what it is. Two, Ignore the window. Check the board.")
        self.assertEqual(speech.spoken_choices([]), "")
    def test_process_name_is_spelled_out(self):
        self.assertIn("Sis-op dot E X E, P I D 1, uptime 21477 days", speech.spoken(SCENE))
    def test_the_wait_is_always_said(self):
        self.assertEqual(speech.spoken_title('Pick one (1-2).'), 'Pick one, 1 to 2.')
        self.assertEqual(speech.spoken_title('Handshake on n2: 3 digits, each 1 to 6. 8 guesses left.'), 'Handshake on n2: 3 digits, each 1 to 6. 8 guesses left.')
    def test_shakespeares_group_a(self):
        self.assertEqual(speech.spoken_line("Port Meridian. 04:40. The tide is in."), "Port Meridian. Oh four forty. The tide is in.")
        self.assertEqual(speech.spoken_line("Clinic Row has a queue at 03:00."), "Clinic Row has a queue at oh three hundred.")
        self.assertEqual(speech.spoken_line("The deck was hers; 1,200 credits."), "The deck was hers; 1200 credits.")
        self.assertEqual(speech.spoken_line("---- ACT 2. WORKING RUNNER. ----"), "Act 2. Working runner.")
        self.assertEqual(speech.spoken_line("Someone is running YOUR routes."), "Someone is running your routes.")
        self.assertEqual(speech.spoken_line("Clay Tile is ICE on the SOC host."), "Clay Tile is ice on the sock host.")
        self.assertEqual(speech.spoken_line("RESTORE_POINT kept. AUR is up."), "Restore point kept. AUR is up.")
    def test_the_speaker_is_named_once_and_a_split_sentence_rejoins(self):
        said = speech.spoken(["sYn3rgy> Take what the job asks for,", "sYn3rgy> and jack out before the trace finds you.", "sYn3rgy> Filed.", "MARROW> Eat."])
        self.assertEqual(said, "Synergy says: Take what the job asks for, and jack out before the trace finds you.\nFiled.\nMarrow says: Eat.")
    def test_gauge_is_a_sentence(self):
        self.assertEqual(speech.spoken_gauge("memory", 3, 4), "Memory three of four.")
        self.assertEqual(speech.spoken_gauge("humanity", 100), "Humanity 100.")
    def test_arrow_and_dash_do_not_reach_the_voice(self):
        self.assertEqual(speech.spoken_line("Gate -> vault - two hops"), "Gate to vault, two hops.")
    def test_a_fraction_is_said_as_of(self):
        self.assertEqual(speech.spoken_line("Deck: memory 3/4, integrity 5."), "Deck: memory 3 of 4, integrity 5.")
    def test_silent_off_windows_and_stop_is_safe(self):
        import os
        if os.name != "nt": self.assertIsNone(speech.speak("hello"))
        speech.stop(None)
if __name__ == "__main__": unittest.main()
