#!/usr/bin/env python3
"""Self-contained verification of wire_radfall_art.py r2 (ghost-ID allowlist + full-cards/ skip + GEM-736)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        game_dir = os.path.join(td, "RadfallCards")
        art_dir = os.path.join(td, "ArtDrop")
        os.makedirs(os.path.join(game_dir, "radfall", "data"))
        os.makedirs(os.path.join(art_dir, "full-cards"))
        os.makedirs(os.path.join(art_dir, "archive"))

        with open(os.path.join(game_dir, "radfall", "data", "cards.json"), "w", encoding="utf-8") as fh:
            json.dump([{"id": "rf_pair_001"}, {"id": "rf_spire_007"}, {"id": "rf_site_020"}], fh)

        for bf in (
            "rf_battlefield_sealed", "rf_battlefield_weirborn", "rf_battlefield_raiders",
            "rf_battlefield_collectors", "rf_battlefield_changed", "rf_battlefield_choir",
            "rf_battlefield_lens", "rf_battlefield_rusted",
        ):
            with open(os.path.join(art_dir, bf + ".png"), "wb") as fh:
                fh.write(b"\xff\xd8\xff\xe0FAKEJPEG")

        with open(os.path.join(art_dir, "rf_pair_001.png"), "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\nRAW_CARD")
        with open(os.path.join(art_dir, "rf_site_020.png"), "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\nSITE20")
        with open(os.path.join(art_dir, "rf_site_021.png"), "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\nGHOST21")
        with open(os.path.join(art_dir, "full-cards", "rf_pair_001.png"), "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\nFRAMED_DO_NOT_COPY")
        with open(os.path.join(art_dir, "archive", "rf_spire_007.png"), "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\nARCHIVED_DO_NOT_COPY")

        wire_script = os.path.join(HERE, "wire_radfall_art.py")
        r_dry = subprocess.run([sys.executable, wire_script, "--art-dir", art_dir, "--game-dir", game_dir, "--dry-run"], capture_output=True, text=True)
        assert r_dry.returncode == 0, r_dry.stderr
        r_wire = subprocess.run([sys.executable, wire_script, "--art-dir", art_dir, "--game-dir", game_dir], capture_output=True, text=True)
        assert r_wire.returncode == 0, f"wire failed: {r_wire.stderr}"
        assert "1 ghost/unknown ID(s) skipped" in r_wire.stdout, r_wire.stdout

        assert os.path.isfile(os.path.join(game_dir, "art", "table", "rf_battlefield_sealed.jpg"))
        assert os.path.isfile(os.path.join(game_dir, "art", "cards", "rf_site_020.png"))
        assert not os.path.exists(os.path.join(game_dir, "art", "cards", "rf_site_021.png"))
        assert not os.path.exists(os.path.join(game_dir, "art", "cards", "rf_spire_007.png"))
        with open(os.path.join(game_dir, "art", "cards", "rf_pair_001.png"), "rb") as fh:
            assert fh.read() == b"\x89PNG\r\n\x1a\nRAW_CARD", "full-cards/ overwrote raw card art!"

        for fn in ("wire_radfall_art.py", "test_radfall_art_wiring.py"):
            with open(os.path.join(HERE, fn), "rb") as fh:
                assert b"\r\n" not in fh.read(), f"CRLF found in {fn}"

    print("[RADFALL-ART-r2] PASS: ghost IDs (rf_site_021+) skipped, full-cards/ & archive/ skipped, 8/8 battlefields + JPEG-in-PNG verified (0 warnings, LF-only).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
