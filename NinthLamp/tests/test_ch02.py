"""NL-43 (Doc 12-08): chapter 2 "What the River Owes" plays from chapter 1's end to its own (Shakespeare's scribe ch02, Gandor K12)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import world  # noqa: E402


def play(w, pick_at=None, steps=600):
    """Pick reply 0 everywhere (or pick_at[scene id]), fight by the frame's own bot, go on, until the chapter ends."""
    out, seen = [], []
    for _ in range(steps):
        if w.over:
            break
        if w.scene and w.scene['Stage'] == 'fight':
            out += w.auto('lamp')
            continue
        if w.scene and w.scene['Stage'] == 'choose':
            out += w.choose_price(0)
            continue
        if w.scene and w.scene['Stage'] == 'pick':
            seen.append(w.scene['Id'])
            out += w.pick((pick_at or {}).get(w.scene['Id'], 0))
            continue
        if w.scene and w.scene['Stage'] == 'after':
            out += w.go_on()
            continue
        if walk_on(w, out):                                       # NL-62: the river road is walked between its scenes
            continue
        break
    return out, seen


def walk_on(w, out):
    """NL-62/NL-66 (Dexter): walk to the next scene on the ground the way a player clicks it (path_to, then the steps): the next
    unplayed trigger on the walking map whose If holds, in scene order (an Area, or a Place to walk into); from a town, out by the
    exit that is open. False if there is nowhere left to walk."""
    ow = w.data['Maps'].get('overworld')
    if not ow:
        return False
    todo = sorted([t for t in ow.get('Triggers', []) if (t.get('Area') or t.get('Place')) and t['Scene'] not in w.played and w.cond(t.get('If'))],
                  key=lambda t: int(t['Scene'].split(':s')[1]))
    if not todo:
        return False
    before = (w.map_id, w.x, w.y)
    if w.map_id != 'overworld':
        m = w.m()
        e = next((e for e in m.get('ExitsBy', []) if w.cond(e.get('If'))), None)
        if not e:
            return False
        rows = m['Rows']
        tx = e['Col'] if e.get('Col') is not None else (len(rows[0]) - 1 if e['Edge'] == 'E' else 0 if e['Edge'] == 'W' else w.x)
        ty = e['Row'] if e.get('Row') is not None else (len(rows) - 1 if e['Edge'] == 'S' else 0 if e['Edge'] == 'N' else w.y)
        for d in w.path_to(tx, ty):
            out += w.step(d)
        out += w.step(e['Edge'])
    else:
        t = todo[0]
        if t.get('Area'):                                         # the road's square in the trigger, if it crosses the road
            (x0, y0), (x1, y1) = t['Area']
            cells = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
            goal = next((c for c in cells if w.ch(*c) in '=-'), cells[0])
        else:
            goal = tuple(next(p for p in ow['Places'] if p['Id'] == t['Place'])['Area'][0])
        for d in w.path_to(*goal):
            out += w.step(d)
            if w.scene or w.over:
                break
    return (w.map_id, w.x, w.y) != before


class ChapterTwo(unittest.TestCase):
    def test_chapter_one_hands_on_to_two(self):
        self.assertEqual(world.World(seed=3).next_chapter_id(), 'in01')            # NL-123: the miller's night comes between
        self.assertEqual(world.World(chapter='in01', seed=3).next_chapter_id(), 'ch02')

    def test_two_plays_to_its_end_waiting_out_the_weir(self):
        w = world.World(chapter='ch02', seed=4)
        out, seen = play(w)
        self.assertTrue(w.over, seen[-3:])
        self.assertIn('END OF CHAPTER 2.', out)
        self.assertEqual(seen[0], 'ch02:s01')
        self.assertIn('ch02:s12', seen)
        self.assertEqual(w.next_chapter_id(), 'ch03', 'NL-61: chapter 3 follows (Gandor 12-09)')
        self.assertTrue(all(h['Level'] <= 2 for h in w.party), 'K12 s4: no LEVEL-UP in chapter 2')

    def test_the_weir_fight(self):
        w = world.World(chapter='ch02', seed=5)
        out, seen = play(w, pick_at={'ch02:s09': 1})
        self.assertTrue(w.over)
        self.assertIn('ch02:s10', seen)

    def test_the_company_carries_over(self):
        w1 = world.World(seed=3)
        w1.flags += ['river-road-lead', 'ninth-lit']
        w1.items.append('hand-lamp')
        w1.over = True
        wi = w1.next_chapter()
        self.assertEqual(wi.chapter, 'in01')                                     # NL-123: interlude 1 first
        wi.over = True
        w2 = wi.next_chapter()
        self.assertEqual(w2.chapter, 'ch02')
        self.assertIs(w2.party, w1.party)
        self.assertIs(w2.journal, w1.journal)
        self.assertIn('river-road-lead', w2.flags)
        self.assertIn('hand-lamp', w2.items)

    def test_a_chapter_two_save_loads_into_chapter_two(self):
        import tempfile
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        sys.path.insert(0, os.path.join(HERE, 'view'))
        import play
        play.SAVE = os.path.join(tempfile.mkdtemp(), 'quick.json')
        w = world.World(chapter='ch02', seed=6)
        play_out = play.save(w)
        back = world.World(seed=7)
        self.assertTrue(play.load(back))
        self.assertEqual(back.chapter, 'ch02')
        self.assertIn('ch02:s01', back.scenes)


if __name__ == '__main__':
    unittest.main()
