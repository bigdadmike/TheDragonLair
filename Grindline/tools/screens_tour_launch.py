import sys, os, runpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
game = os.path.abspath(sys.argv[1]); os.chdir(os.path.dirname(game)); sys.path.insert(0, os.path.dirname(game))
sys.argv = [game, "--window"] + sys.argv[2:]
from direct.showbase.ShowBase import ShowBase
_real_run = ShowBase.run
def _run(self, *a, **k):
    import screens_tour, __main__
    screens_tour.install(__main__.__dict__)
    try:
        return _real_run(self, *a, **k)
    except TypeError:
        from ursina import mouse
        e = mouse.hovered_entity
        print("[rr] HOVER CRASH on", type(e).__name__, repr(getattr(e, "name", "")), "text=", repr(getattr(e, "text", ""))[:80],
              "world_pos=", getattr(e, "world_position", None), "scale=", getattr(e, "scale", None),
              "on_mouse_enter=", getattr(e, "on_mouse_enter", "missing"), "mouse=", mouse.position, flush=True)
        raise
ShowBase.run = _run
runpy.run_path(game, run_name="__main__")
