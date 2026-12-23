"""PIL.ImageChops, for the browser: see Image.py. The mixing was done at build time."""


def add(a, b, *k):
    return a


multiply = subtract = lighter = darker = screen = add


def invert(a):
    return a
