class _Any:
    def __init__(self, *a, **k): pass
    def __call__(self, *a, **k): return _Any()
    def __getattr__(self, n):
        if n.startswith('__'): raise AttributeError(n)
        return _Any()
class SamplerState(_Any):
    WM_repeat = WM_clamp = 0


def __getattr__(name):
    return _Any
