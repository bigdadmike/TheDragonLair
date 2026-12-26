#!/usr/bin/env python3
"""0.8.3: the README promises Python 3.10 or later. Python 3.12 let an f-string use its own quotes, or a backslash, inside its braces; older ones refuse the
whole file. This finds such a line with any Python: with the grammar where it is older, by its tokens from 3.12 on."""
import glob
import os
import sys
import tokenize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = []
for f in sorted(glob.glob(os.path.join(ROOT, "*.py")) + glob.glob(os.path.join(ROOT, "tools", "*.py"))):
    try:
        if sys.version_info < (3, 12):
            with open(f, encoding="utf-8") as fh:
                compile(fh.read(), f, "exec")
            continue
        stack = []
        with open(f, "rb") as fh:
            for t in tokenize.tokenize(fh.readline):
                if t.type == tokenize.FSTRING_START:
                    q = t.string.lstrip("rRfFbBuU")
                    if any(q[0] == s[0] and (len(s) == 1 or len(q) == 3) for s in stack):
                        bad.append(f"{os.path.basename(f)}:{t.start[0]}")
                    stack.append(q)
                elif t.type == tokenize.FSTRING_END:
                    stack.pop()
                elif stack and t.type == tokenize.STRING:
                    q = t.string.lstrip("rRfFbBuU")
                    q = q[:3] if q[:3] in ('"""', "'''") else q[:1]
                    if any((q[0] == s[0] and (len(s) == 1 or len(q) == 3)) for s in stack) or "\\" in t.string:
                        bad.append(f"{os.path.basename(f)}:{t.start[0]}")
    except SyntaxError as exc:
        bad.append(f"{os.path.basename(f)}:{exc.lineno} {exc.msg}")
print("PASS every file reads on Python 3.10" if not bad else "FAIL " + ", ".join(bad[:20]))
sys.exit(1 if bad else 0)
