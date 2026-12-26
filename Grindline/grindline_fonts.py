"""GRINDLINE 0.7.16 r2: one typeface for the whole game (Michael, 12-21: "the text is not a good size, and font").

Until now window text was Ursina's thin Open Sans Regular and painted text (card faces, square tiles) was whatever
bold face the PC had: DejaVu on Linux, Arial on Windows. So the game looked different on each machine and nobody
could check the PC's text from a Linux box. The game now carries its own type in fonts/ (Nunito, SIL Open Font
License): round, sturdy letters that stay readable when small. If the folder is missing every caller falls back
to what it used before.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")
TEXT_GROW = 1.10
FILES = {
    "text": "Nunito-SemiBold.ttf",        # window text
    "rules": "Nunito-Bold.ttf",           # painted body text (card rules)
    "bold": "Nunito-ExtraBold.ttf",       # titles, labels, numbers
    "italic": "Nunito-SemiBoldItalic.ttf",
    "symbols": "DejaVuSans-Bold.ttf",     # the little pictures drawn as letters (star, heart, diamond, clock, cup)
}


def path(kind="text"):
    """Full path of the bundled font for this use, or None when it is not there."""
    fp = os.path.join(FONT_DIR, FILES.get(kind, FILES["text"]))
    return fp if os.path.isfile(fp) else None


def first(kind, *fallbacks):
    """The bundled font first, then the old candidates: a tuple of paths to try in order."""
    p = path(kind)
    return ((p,) if p else ()) + tuple(fallbacks)


def pil(size, kind="bold"):
    """A PIL font of this size from the bundled type, or None."""
    p = path(kind)
    if not p:
        return None
    try:
        from PIL import ImageFont
        return ImageFont.truetype(p, int(size))
    except Exception:
        return None


def panda_name(kind="text"):
    """The font as a name Panda3D's loader takes (forward slashes, /c/ drive form on Windows), or None."""
    p = path(kind)
    if not p:
        return None
    try:
        from panda3d.core import Filename
        return Filename.fromOsSpecific(p).getFullpath()
    except Exception:
        return p.replace(os.sep, "/")


def install_default():
    """Make the bundled text face the default for every ursina Text made after this call. True when done.
    Ursina finds a font by file name in its fonts folder, so that folder is pointed at ours."""
    if not path("text"):
        return False
    try:
        from pathlib import Path
        from ursina import Text, application
        application.fonts_folder = Path(FONT_DIR)
        Text.default_font = FILES["text"]
        # The new face is about 9% narrower than the old one at the same size, so every line of window text is set
        # 10% larger: the same width as before, taller and heavier letters. (14 px labels become 15.4 px.)
        Text.size = 0.025 * TEXT_GROW
        return True
    except Exception:
        return False
