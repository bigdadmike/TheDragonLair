"""AH-23 (NetRunner 12-08, as NL-44): the PC's key line stays; the browser copy's names no Esc (it does not quit in a browser).
Read from view/play.py's own source (no pygame needed), and the line the screen draws is KEYS_LINE."""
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
        self.assertIn('Esc quit', constants()['KEYS_LINE'])

    def test_the_browser_line_names_no_esc(self):
        web = constants()['WEB_KEYS_LINE']
        for word in ('Esc', 'quit', 'F5', 'F9'):
            self.assertNotIn(word, web)

    def test_the_screen_draws_the_module_line(self):
        with open(SRC, encoding='utf-8') as h:
            text = h.read()
        self.assertIn('self.text(KEYS_LINE,', text)


if __name__ == '__main__':
    unittest.main()
