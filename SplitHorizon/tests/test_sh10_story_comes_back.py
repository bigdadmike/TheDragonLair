"""SH-10 (board, 12-08; found by Shakespeare on SH-07): two Act 2 replies ended the story for good ('Not my problem. Work.'
and 'Sell the roster to Saltwire and stop reading.': knows-clause19 could never be set, so no Act 3). They keep their
meaning, and the story comes back to them three days later. Gandor to rule the shape; the words are stand-ins."""
import unittest

from splithorizon import content as content_module, jobs, story


def scenes():
    import json, os
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'story.json'), encoding='utf-8') as h:
        return json.load(h)


def state(**kw):
    st = {'Flags': [], 'Scenes': ['a1-wake', 'a1-sable', 'a1-sysop', 'a1-first-win', 'a1-first-flatline', 'a2-open', 'a2-hum'],
          'Act': 2, 'Wins': 2, 'Day': 10, 'Clocks': {}, 'Counters': {}, 'Module': '', 'ModulesDone': [], 'ModuleWins': 0,
          'Flatlines': 1, 'Standing': {}, 'Rivals': [], 'Crew': {}, 'Did': [], 'ModuleDay': 0}
    st.update(kw)
    return st


def choose(st, scene_id, text):
    sc = next(s for s in scenes() if s['Id'] == scene_id)
    ch = next(c for c in sc['Choices'] if c['Text'].startswith(text))
    eff = ch['Effects']
    for f in eff.get('flags', []):
        st['Flags'].append(f)
    for k, d in (eff.get('clocks') or {}).items():
        st['Clocks'][k] = st['Day'] + d
    st['Scenes'].append(scene_id)
    return ch


class NotMyProblemComesBack(unittest.TestCase):
    def test_saltwire_asks_again_and_both_answers_open_the_clinic(self):
        st = state()
        ch = choose(st, 'a2-open', 'Not my problem')
        self.assertEqual(ch['Next'], '', 'the reply still means what it says: no scene follows')
        self.assertNotIn('a2-saltwire-again', [s['Id'] for s in [story.due_scene(st, scenes())] if s])
        st['Day'] += 3
        due = story.due_scene(st, scenes())
        self.assertEqual(due['Id'], 'a2-saltwire-again')
        self.assertTrue(all(c['Effects'].get('unlock') == 'sys-clinic' for c in due['Choices']))

    def test_an_old_save_with_no_clock_still_comes_back(self):
        st = state(Flags=['ignored-mako'], Wins=4)
        self.assertIsNone(story.due_scene(st, scenes()))
        st['Wins'] = 5
        self.assertEqual(story.due_scene(st, scenes())['Id'], 'a2-saltwire-again')


class SoldTheRosterComesBack(unittest.TestCase):
    def test_mako_makes_you_read_clause_19_and_act_3_opens(self):
        st = state(Scenes=state()['Scenes'] + ['a2-saltwire'], Flags=['done:sys-clinic'], Wins=4)
        ch = choose(st, 'a2-roster', 'Sell the roster')
        self.assertEqual(ch['Next'], '')
        self.assertEqual(jobs.act_for(st), 2)
        st['Day'] += 3
        due = story.due_scene(st, scenes())
        self.assertEqual(due['Id'], 'a2-mako-reads')
        self.assertEqual([c['Next'] for c in due['Choices']], ['a2-clause'], 'one way on: it leads to the clause')
        st['Scenes'].append('a2-mako-reads')
        choose(st, 'a2-clause', 'Keep going')
        self.assertIn('knows-clause19', st['Flags'])
        self.assertEqual(jobs.act_for(st), 3)

    def test_reading_on_the_first_time_never_sees_mako(self):
        st = state(Scenes=state()['Scenes'] + ['a2-saltwire'], Flags=['done:sys-clinic'], Wins=9)
        choose(st, 'a2-roster', 'Read clause 19')
        choose(st, 'a2-clause', 'Keep going')
        st['Day'] += 30
        due = story.due_scene(st, scenes())
        self.assertNotIn(due and due['Id'], ('a2-mako-reads', 'a2-saltwire-again'))


class EveryAct2PathReachesAct3(unittest.TestCase):
    def test_all_four_paths(self):
        for first in ('Message Saltwire', 'Not my problem'):
            for roster in ('Read clause 19', 'Sell the roster'):
                st = state()
                st['Scenes'].remove('a2-open')
                for _ in range(12):                       # take whatever is due, first choice matching the path, then a day
                    due = story.due_scene(st, scenes())
                    if due is None:
                        st['Day'] += 1
                        st['Wins'] += 1
                        if 'sys-clinic' in st.get('Unlocked', []) and 'done:sys-clinic' not in st['Flags']:
                            st['Flags'].append('done:sys-clinic')
                        continue
                    want = {'a2-open': first, 'a2-roster': roster}.get(due['Id'])
                    ch = next((c for c in due['Choices'] if want and c['Text'].startswith(want)), due['Choices'][0])
                    choose(st, due['Id'], ch['Text'])
                    if ch['Effects'].get('unlock'):
                        st.setdefault('Unlocked', []).append(ch['Effects']['unlock'])
                    while ch['Next']:
                        nxt = next(s for s in scenes() if s['Id'] == ch['Next'])
                        ch = nxt['Choices'][0]
                        choose(st, nxt['Id'], ch['Text'])
                        if ch['Effects'].get('unlock'):
                            st.setdefault('Unlocked', []).append(ch['Effects']['unlock'])
                    if 'knows-clause19' in st['Flags']:
                        break
                self.assertIn('knows-clause19', st['Flags'], (first, roster, st['Scenes']))
                self.assertEqual(jobs.act_for(st), 3)


if __name__ == '__main__':
    unittest.main()
