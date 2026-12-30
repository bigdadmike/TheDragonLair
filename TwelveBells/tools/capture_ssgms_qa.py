#!/usr/bin/env python3
"""Headless 1920x1080 and 1280x720 screenshot tool for Twelve Bells."""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(HERE)
sys.path.insert(0, BASE_DIR)

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def main() -> int:
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE_DIR, "_qa_shots")
    os.makedirs(out_dir, exist_ok=True)
    import pygame
    from view.table_rings import SsgmsBoardView

    pygame.init()
    screen = pygame.display.set_mode((1920, 1080))
    v = SsgmsBoardView(screen, pygame, base_dir=BASE_DIR, show_boot_splash=True)

    def _save_canvas(slug: str):
        pygame.image.save(v.canvas, os.path.join(out_dir, f"{slug}_1920x1080.png"))
        s720 = pygame.transform.smoothscale(v.canvas, (1280, 720))
        pygame.image.save(s720, os.path.join(out_dir, f"{slug}_1280x720.png"))

    v.draw_loading_splash(0.65, "Laying out the Road, the Undercroft and the Heart...")
    _save_canvas("00_loading_splash")

    def _snap(slug: str):
        v.draw()
        _save_canvas(slug)

    _snap("01_welcome_gate")
    v.screen_name = "chargen"
    _snap("02_character_generation")
    v.launch_expedition()
    v._click_spin()
    _snap("03_board")
    mv = v.game.legal_moves[0]
    v._click_destination(mv["ring"], mv["space"])
    v._click_roll_d20()
    if v.d20_tumble:
        v.d20_tumble["t"] = 1.0
    _snap("04_standee_fight_and_3d_d20")
    v.folio_seat = 0
    _snap("05_character_folio")
    pygame.quit()
    print(f"[capture_ssgms_qa] Captured 6 x (1920x1080 + 1280x720) screenshots in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
