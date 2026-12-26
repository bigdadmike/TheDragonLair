"""Shows a painted page from grindline_skills_screens in the game window and turns clicks into tokens (Dexter, 12-22, draft for Duet).
One quad on camera.ui, in front of everything, with a dark scrim that stops clicks. Page is anything with paint(hover) and click(token)."""
from ursina import Entity, Texture, camera, color, mouse
SW, SH = 1.28 * 1.24, 0.74 * 1.24                       # 1920 x 1110 shown at 1714 x 991 on a 1080 screen
import grindline_keys081


class PageWindow(Entity):
    def __init__(self, page, on_end, z=-3.0, sound=None):
        super().__init__(parent=camera.ui, z=z)
        self.sound = sound
        self.page, self.on_end, self.hover, self.hits, self._t = page, on_end, None, [], 0.0
        self.scrim = Entity(parent=self, model="quad", scale=(4, 3), z=0.02, color=color.rgba32(20, 16, 24, 190), collider="box")
        self.sheet = Entity(parent=self, model="quad", scale=(SW, SH), collider="box", unlit=True)
        self.redraw()

    def redraw(self):
        im, self.hits = self.page.paint(self.hover)
        self.sheet.texture = Texture(im); self.sheet.color = color.white

    def _tok(self):
        if mouse.hovered_entity is not self.sheet or mouse.point is None:
            return None
        x, y = (mouse.point[0] + 0.5) * 1920, (0.5 - mouse.point[1]) * 1110
        for x0, y0, x1, y1, t in reversed(self.hits):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return t
        return None

    held, _at = False, None                    # held: the arrow keys lit a choice; it stays lit until the mouse moves

    def hold(self, t):
        self.held, self.hover, self._at = t is not None, t, tuple(mouse.position)[:2]
        self.redraw()

    def update(self):
        if self.held and self._at is not None and max(abs(a - b) for a, b in zip(self._at, tuple(mouse.position)[:2])) < 0.004:
            return
        self.held = False
        t = self._tok()
        if t != self.hover:
            self.hover = t; self.redraw()

    def press(self, t):
        if t is None:
            return
        if self.sound:
            self.sound()
        end = self.page.click(t); self.hover = None
        if end:
            fn = self.on_end; self.shut(); fn(end, self.page); return
        self.redraw()

    @staticmethod
    def _letter(key):
        """Shift makes a capital, and 'backspace hold' is a backspace."""
        from ursina import held_keys
        k = key[:-5] if key.endswith(" hold") else key
        k = {"apostrophe": "'", "minus": "-"}.get(k, k)
        return k.upper() if len(k) == 1 and (held_keys["shift"] or held_keys["left shift"] or held_keys["right shift"]) else k

    def shut(self):
        for e in (self.sheet, self.scrim, self):
            e.enabled = False
        from ursina import destroy
        destroy(self, delay=0.05)

    def input(self, key):
        if not self.enabled or ((grindline_keys081._G or {}).get("LIBHELP") or {}).get("open"):        # the Card Library lies on top: its keys are its own
            return
        if key == "left mouse down":
            self.press(self._tok())
        elif hasattr(self.page, "type") and key not in ("escape", "enter") and self.page.type(self._letter(key)):
            self.redraw()
        elif grindline_keys081.page_key(self, key):
            pass
        elif key == "escape" and any(h[4] == "" for h in self.hits):
            self.press("")
        elif key == "escape" and getattr(self.page, "esc", None):
            self.press(self.page.esc)
        elif key == "enter" and any(h[4] == "next" for h in self.hits):
            self.press("next")
