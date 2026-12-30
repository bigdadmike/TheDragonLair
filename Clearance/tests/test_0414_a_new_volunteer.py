"""0.4.14 (by hand): after the last page of a campaign, "New game" put the new Volunteer under CHEERWELL CAMPAIGN COMPLETE, with a line about the last one's file."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_045_pages import Base, setUpModule  # noqa: F401,E402


class ANewVolunteer(Base):
    def test_the_desk_is_a_clean_desk(self):
        v = self.titled()
        for home in ('Cheerwell campaign complete', 'Home for today'):
            v.first_screen(home, ["Barnaby Loach's file is kept. Continue opens it at the same debrief."])
            self.assertIn('Barnaby', v.note)
            v.title_new()
            v.draw()
            self.assertNotEqual(v.title(), home)
            self.assertNotIn('Barnaby', v.note + ' '.join(v.said))


if __name__ == '__main__':
    unittest.main()
