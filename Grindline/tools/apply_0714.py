#!/usr/bin/env python3
"""Fold the 0.7.14 music + Holiday Event layer (GEM-235, GEM-236) into a GRINDLINE source tree.

    py -3 tools/apply_0714.py <layer_dir> <grindline_dir>

<layer_dir> is the unzipped GRINDLINE_0.7.14_music_holiday_layer.zip (v2 puts its files at the zip root, so the
zip can also be extracted straight into the game folder; <layer_dir> may then be the game folder itself).
New files are copied over, then one install block goes into grindline3d.py: after the 0.7.13.3 / 0.7.15 block
(Codez's) when that is there, otherwise after the 0.7.11 block. The settings merge in grindline_audio.py and the
music/holiday copy in tools/fetch_art.py are made only where that file lacks them (the 0.7.13.3 fetch_art already
copies both, and the layer also keeps the settings keys at runtime). Running it twice changes nothing.
"""
import os
import shutil
import sys

NEW_FILES = [
    "grindline_music0714.py", "grindline_ui0714.py", "grindline_holiday_art.py", "holiday_layout.json",
    "tools/test_0714.py", "tools/apply_0714.py", "tools/headless_ui/h_music.py",
    "tools/music/synth.py", "tools/music/arrange.py", "tools/music/songs.py", "tools/music/render.py",
]

HOOK_0713 = "except Exception as _e0713:\n    print(f'[grindline_ui0713] {_e0713}')\n"
INSTALL_BLOCK = ('try:\n    import grindline_ui0714 as _UI0714           # 0.7.14: music, Sound & Music panel, Holiday Event (GEM-235/236)\n'
                 '    _UI0714.install(globals())\nexcept Exception as _u14_exc:\n'
                 '    print(f"[grindline3d] 0.7.14 music and Holiday Event failed to load: {_u14_exc}")\n')

EDITS = [
    ("grindline3d.py", "import grindline_ui0714",
     'except Exception as _u11_exc:\n    print(f"[grindline3d] 0.7.11 lot standees failed to load: {_u11_exc}")\n',
     'try:\n    import grindline_ui0714 as _UI0714           # 0.7.14: music, Sound & Music panel, Holiday Event (GEM-235/236)\n'
     '    _UI0714.install(globals())\nexcept Exception as _u14_exc:\n'
     '    print(f"[grindline3d] 0.7.14 music and Holiday Event failed to load: {_u14_exc}")\n', "after"),
    ("grindline_audio.py", "0.7.14: keep the other keys",
     '            try:\n                tmp = f"{path}.{os.getpid()}.tmp"\n                with open(tmp, "w", encoding="utf-8") as f:\n'
     '                    json.dump(payload, f, indent=2, sort_keys=True)',
     '            try:\n                # 0.7.14: keep the other keys in the file (music volume, Holiday Event) instead of rewriting it\n'
     '                merged = {}\n                if os.path.isfile(path):\n                    try:\n'
     '                        with open(path, encoding="utf-8") as f:\n                            merged = json.load(f)\n'
     '                        if not isinstance(merged, dict):\n                            merged = {}\n'
     '                    except Exception:\n                        merged = {}\n                merged.update(payload)\n'
     '                payload_out = merged\n                tmp = f"{path}.{os.getpid()}.tmp"\n'
     '                with open(tmp, "w", encoding="utf-8") as f:\n                    json.dump(payload_out, f, indent=2, sort_keys=True)',
     "replace"),
]


def _edit(root, rel, marker, anchor, text, how):
    p = os.path.join(root, rel)
    s = open(p, encoding="utf-8").read()
    if marker in s:
        return f"{rel}: already has the 0.7.14 change"
    if rel == "grindline3d.py" and HOOK_0713 in s:          # 0.7.13.3 / 0.7.15: go after Codez's block
        s = s.replace(HOOK_0713, HOOK_0713 + INSTALL_BLOCK, 1)
        open(p, "w", encoding="utf-8").write(s)
        return f"{rel}: 0.7.14 install block added after the 0.7.13.3 block"
    if rel == "grindline_audio.py" and "merged.update(payload)" in s:
        return f"{rel}: already merges settings keys"
    if rel == "grindline_audio.py" and anchor not in s:
        return f"{rel}: left as is (the layer keeps the music keys at runtime)"
    if anchor not in s:
        raise SystemExit(f"STOP: {rel}: the anchor for the 0.7.14 change is not there. Merge it by hand (see CHANGES_0.7.14.md).")
    s = s.replace(anchor, anchor + text if how == "after" else text, 1)
    open(p, "w", encoding="utf-8").write(s)
    return f"{rel}: 0.7.14 change made"


def _fetch_art(root):
    rel = os.path.join("tools", "fetch_art.py")
    p = os.path.join(root, rel)
    s = open(p, encoding="utf-8").read()
    if "fetch_audio" in s:
        return f"{rel}: already has the 0.7.14 change"
    if '"holiday_v1"' in s and "music_v1" in s:
        return f"{rel}: already copies the music and holiday art (0.7.13.3)"
    a1 = 'MAX_SIDE_BY_PATH = '
    a2 = '        print(f"  {c} copied, {s} already present, {len(f)} unreadable, {n} found")\n        for line in f[:10]:\n            print("  could not read:", line)\n'
    a3 = 'def main(argv):'
    if a1 not in s or a2 not in s or a3 not in s or "ART_MAP = {" not in s:
        raise SystemExit(f"STOP: {rel}: anchors missing. Merge it by hand (see CHANGES_0.7.14.md).")
    s = s.replace("ART_MAP = {", 'ART_MAP = {\n    "holiday_v1": "holiday",                            # 0.7.14: Prism\'s Holiday Event standees (GEM-236)', 1)
    s = s.replace(a1, '# 0.7.14: music (GEM-235/236). Drops/Audio/GRINDLINE/music_v1 -> Grindline/audio/music, copied as is\n'
                      'AUDIO_SUBS = ("music_v1",)\n' + a1, 1)
    s = s.replace(a2, a2 + '        fetch_audio(art_root, os.path.join(os.path.dirname(dest), "audio", "music"), force=force)\n', 1)
    fn = '''def fetch_audio(art_root, dest_music, force=False):
    """0.7.14: copy the music (.ogg + music_manifest.json) from Drops/Audio/GRINDLINE/music_v1."""
    import shutil
    if not art_root:
        return 0
    drops = os.path.dirname(os.path.dirname(os.path.abspath(art_root)))     # .../Drops
    n = 0
    for sub in AUDIO_SUBS:
        sdir = os.path.join(drops, "Audio", "GRINDLINE", sub)
        if not os.path.isdir(sdir):
            continue
        os.makedirs(dest_music, exist_ok=True)
        for fn in sorted(os.listdir(sdir)):
            if not (fn.lower().endswith(".ogg") or fn == "music_manifest.json") or " (" in fn:
                continue
            src, dst = os.path.join(sdir, fn), os.path.join(dest_music, fn)
            if os.path.isfile(dst) and not force and os.path.getsize(dst) == os.path.getsize(src) and fn.endswith(".ogg"):
                continue
            try:
                shutil.copyfile(src, dst)
                n += 1
            except OSError as exc:
                print("  could not copy music:", fn, exc)
        print(f"Music source: {sdir}  ({n} copied)")
    return n


'''
    s = s.replace(a3, fn + a3, 1)
    open(p, "w", encoding="utf-8").write(s)
    return f"{rel}: 0.7.14 change made"


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    layer, root = (os.path.abspath(a) for a in argv)
    src = os.path.join(layer, "Grindline") if os.path.isdir(os.path.join(layer, "Grindline")) else layer
    for rel in NEW_FILES:
        a, b = os.path.join(src, rel), os.path.join(root, rel)
        if os.path.abspath(a) == os.path.abspath(b):
            continue                                           # zip already extracted into the game folder
        os.makedirs(os.path.dirname(b), exist_ok=True)
        shutil.copyfile(a, b)
    stale = os.path.join(root, "grindline_music.py")
    if os.path.isfile(stale) and "class MusicPlayer" in open(stale, encoding="utf-8").read() and "MusicController" not in open(stale, encoding="utf-8").read():
        print("note: grindline_music.py here is the 0.7.14 v1 player; v2 uses grindline_music0714.py")
    md = os.path.join(src, "audio", "music")
    if os.path.isdir(md) and os.path.abspath(md) != os.path.abspath(os.path.join(root, "audio", "music")):
        os.makedirs(os.path.join(root, "audio", "music"), exist_ok=True)
        for fn in os.listdir(md):
            shutil.copyfile(os.path.join(md, fn), os.path.join(root, "audio", "music", fn))
    print(f"layer files in place ({len(NEW_FILES)})")
    for e in EDITS:
        print(_edit(root, *e))
    print(_fetch_art(root))
    hp = os.path.join(root, "tools", "headless_ui", "h_play.py")
    s = open(hp, encoding="utf-8").read()
    if "UI0714_CHECKS" not in s and '    checks["week"] = LS.get("week"); checks["error"] = error' in s:
        s = s.replace('    checks["week"] = LS.get("week"); checks["error"] = error',
                      '    if callable(g.get("UI0714_CHECKS")):    # 0.7.14 music and Holiday Event\n'
                      '        checks["u0714"] = g["UI0714_CHECKS"]()\n    checks["week"] = LS.get("week"); checks["error"] = error', 1)
        open(hp, "w", encoding="utf-8").write(s)
        print("tools/headless_ui/h_play.py: 0.7.14 checks added")
    print("done: run py -3 tools/test_0714.py")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
