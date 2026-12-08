"""Shared by the tests: where the package and the data are."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
DATA = os.path.join(ROOT, 'data')
PACKAGE = os.path.join(ROOT, 'splithorizon')
