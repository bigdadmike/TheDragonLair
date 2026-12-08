"""python -m splithorizon [handle] [--seed N] [--save FILE]   or   python -m splithorizon --window"""
import sys

from .console import main

if __name__ == '__main__':            # the audio process imports this module too (multiprocessing spawn): it must not start a game
    sys.exit(main())
