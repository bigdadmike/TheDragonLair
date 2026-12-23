"""PIL.Image, for the browser. No picture is opened or changed here. build_web.py runs the game's own draw.tex() on every picture with the
real Pillow and puts the finished picture in the web copy; so here each picture is only its name and size, and whatever the game does to it
(crop, resize, fade its edges, lay it on ground) hands the same finished picture on. A picture the game paints itself (the plain pawn) is
sent to the page as the few shapes it is made of; anything else done to one of those is refused, loudly."""
import websg

LANCZOS = BOX = BILINEAR = BICUBIC = NEAREST = 1
_n = [0]


class Transpose:
    ROTATE_90 = ROTATE_180 = ROTATE_270 = FLIP_LEFT_RIGHT = FLIP_TOP_BOTTOM = 0


class Im:
    def __init__(self, key, size, ops=None):
        self.key, self.size, self.ops = key, tuple(size), ops

    width = property(lambda s: s.size[0])
    height = property(lambda s: s.size[1])

    def _same(self, *a, **k):
        if self.ops is not None:
            raise NotImplementedError('the stand-in cannot change a picture the game painted itself')
        return self

    convert = transpose = rotate = crop = point = getchannel = copy = _same

    def resize(self, size, *a, **k):
        self._same()
        return Im(self.key, size)

    def thumbnail(self, box, *a):
        w, h = self.size
        k = min(box[0] / w, box[1] / h, 1.0)
        self.size = (max(1, round(w * k)), max(1, round(h * k)))

    def split(self):
        self._same()
        return [self, self, self, self]

    def getbbox(self, *a, **k):
        self._same()
        return None                                          # "nothing to trim": the trimming was done at build time

    def tobytes(self, *a):
        self._same()
        return b''

    def paste(self, *a, **k):
        self._same()

    alpha_composite = paste


def open(path):                                              # noqa: A001
    key = websg.rel(path)
    if key not in websg.ART:
        raise OSError('no such picture: ' + key)
    return Im(key, websg.ART[key])


def new(mode, size, color=(0, 0, 0, 0)):
    _n[0] += 1
    return Im('@paint%d' % _n[0], size, [['fill', list(color) if not isinstance(color, int) else [color] * 3]])


def frombytes(mode, size, data, *a):
    """A picture the game made dot by dot (a built hero's own look): it goes to the page as it is."""
    if mode != 'RGBA' or len(data) != size[0] * size[1] * 4:
        raise ValueError('the stand-in takes RGBA dots only')
    _n[0] += 1
    return Im('@paint%d' % _n[0], size, [['raw', bytes(data)]])


def merge(mode, bands):
    return bands[0]


def linear_gradient(mode):
    return Im('@none', (256, 256))
