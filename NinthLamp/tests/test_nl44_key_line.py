"""NL-44 (NetRunner 12-08): the PC's key line stays; the browser copy's names no key a browser does not have (Esc quit, F5, F9).
Read from view/play.py's own source (no pygame needed), and the line the map draws is KEYS_LINE."""
import ast
import os
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'view', 'play.py')


def constants():
    with open(SRC, encoding='utf-8') as h:
        tree = ast.parse(h.read())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Constant):
            out[node.targets[0].id] = node.value.value
    return out


class KeyLine(unittest.TestCase):
    def test_the_pc_line_stays(self):
        self.assertEqual(constants()['KEYS_LINE'], 'Click or arrows walk   T talk   J journal   L lives   P pack   F5 save   F9 load   F11 full screen   Esc quit')

    def test_the_browser_line_names_no_key_it_lacks(self):
        web = constants()['WEB_KEYS_LINE']
        for word in ('Esc', 'F5', 'F9', 'F11', 'quit'):
            self.assertNotIn(word, web)
        self.assertIn('saves itself', web)

    def test_the_map_draws_the_module_line(self):
        with open(SRC, encoding='utf-8') as h:
            text = h.read()
        self.assertIn('keys = KEYS_LINE if not fz', text)
        self.assertNotIn("keys = 'Click or arrows walk", text)


if __name__ == '__main__':
    unittest.main()
