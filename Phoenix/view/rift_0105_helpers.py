#!/usr/bin/env python3
"""Children of the Rift 0.10.5 Helpers (Codez — P0 #2 Re-Wire for Anvil, Tally & Bosun).

1. Windows 150% DPI scaling + SCALED | RESIZABLE + F11 Fullscreen (wired into view/door.py):
   - enable_windows_dpi_awareness() before pygame.init()
   - open_scaled_window(pygame, (W, H), caption) at door.py run()
   - handle_fullscreen_key(ev, pygame) in door.event() and door.show()
2. Breach-hazard mercy below Master (Gandor 2026-12-23 13:06 PT):
   - apply_breach_hazard_mercy(hp, max_hp, raw_damage, style="thick", temp_hp=0)
"""
from __future__ import annotations

import os


def apply_breach_hazard_mercy(hp: int, max_hp: int, raw_damage: int, style: str = "thick", temp_hp: int = 0):
    """Below Master, a single breach hazard cannot drop a full-HP hero straight to 0 (leaves 1 HP).
    Returns (new_hp, actual_damage, mercy_triggered)."""
    cur = int(hp)
    cap = max(1, int(max_hp))
    tmp = max(0, int(temp_hp))
    dmg = max(0, int(raw_damage))
    if dmg <= 0:
        return cur, 0, False

    is_master = str(style or "thick").strip().lower() == "master"
    total_pool = cur + tmp
    if not is_master and cur >= cap and cur > 1 and dmg >= total_pool:
        actual = total_pool - 1
        return 1, actual, True

    after_tmp = max(0, dmg - tmp)
    nxt = max(0, cur - after_tmp)
    return nxt, dmg, False


def enable_windows_dpi_awareness() -> bool:
    """Prevent Windows 150% scaling from inflating the 1024x720 window off-screen."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
            return True
        except Exception:
            pass
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
            return True
        except Exception:
            pass
        ctypes.windll.user32.SetProcessDPIAware()
        return True
    except Exception:
        return False


def open_scaled_window(pygame_mod, size=(1024, 720), caption="Children of the Rift"):
    """Open a SCALED | RESIZABLE pygame window with safe fallback."""
    enable_windows_dpi_awareness()
    if caption:
        pygame_mod.display.set_caption(caption)
    flags = getattr(pygame_mod, "SCALED", 0) | getattr(pygame_mod, "RESIZABLE", 0)
    try:
        return pygame_mod.display.set_mode(size, flags)
    except Exception:
        return pygame_mod.display.set_mode(size)


def handle_fullscreen_key(ev, pygame_mod) -> bool:
    """Toggle fullscreen on F11. Returns True if handled."""
    if getattr(ev, "type", None) == getattr(pygame_mod, "KEYDOWN", 2) and getattr(ev, "key", None) == getattr(pygame_mod, "K_F11", 292):
        try:
            pygame_mod.display.toggle_fullscreen()
        except Exception:
            pass
        return True
    return False
