class Draw:
    def __init__(self, im):
        self.im = im

    def ellipse(self, box, fill=None, **k):
        self.im.ops.append(['ellipse', [float(v) for v in box], list(fill)])

    def polygon(self, pts, fill=None, **k):
        self.im.ops.append(['polygon', [[float(a), float(b)] for a, b in pts], list(fill)])

    def rectangle(self, box, fill=None, **k):
        self.im.ops.append(['rect', [float(v) for v in box], list(fill)])
