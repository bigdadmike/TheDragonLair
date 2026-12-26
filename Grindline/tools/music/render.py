"""Render GRINDLINE's music to .ogg (GEM-235/236).

    py -3 tools/music/render.py [out_dir] [--only id1,id2] [--wav]

Writes one .ogg per song plus music_manifest.json (titles, roles, lengths, and the rights note) into
out_dir (default: audio/music next to the game). Needs numpy and ffmpeg (for Vorbis); with --wav it
writes .wav files instead and needs no ffmpeg.
"""
import json
import os
import subprocess
import sys
import wave
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import arrange  # noqa: E402
import synth  # noqa: E402
from songs import SONGS  # noqa: E402

RIGHTS = ("Composed, arranged and rendered in code by Duet (Simulacrum Studios' Claude seat) for GRINDLINE, "
          "December 2026, with tools/music (numpy + ffmpeg's Vorbis encoder). No samples, recordings or "
          "third-party arrangements. Ours to use.")
CAROL_NOTE = {
    "holiday_jingle_bells": "Melody: Jingle Bells by James Lord Pierpont (1857), public domain.",
    "holiday_deck_the_halls": "Melody: Deck the Halls, traditional Welsh (Nos Galan, 1700s), public domain.",
    "holiday_we_wish_you": "Melody: We Wish You a Merry Christmas, traditional English, public domain.",
}


def _write_wav(path, st):
    pcm = (np.clip(st, -1.0, 1.0) * 32000.0).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(synth.SR)
        wf.writeframes(pcm.tobytes())


def _one(args):
    song, out_dir, as_wav = args
    st, meta = arrange.render(song, seed=sum(ord(c) for c in song["id"]))
    wav_p = os.path.join(out_dir, song["id"] + ".wav")
    _write_wav(wav_p, st)
    fname = song["id"] + (".wav" if as_wav else ".ogg")
    if not as_wav:
        ogg_p = os.path.join(out_dir, fname)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav_p, "-c:a", "libvorbis", "-q:a", "3",
                        "-metadata", f"title={song['title']}", "-metadata", "artist=Duet / Simulacrum Studios",
                        "-metadata", "album=GRINDLINE", ogg_p], check=True)
        os.remove(wav_p)
    rms = float(np.sqrt(np.mean(st ** 2)))
    return {"id": song["id"], "file": fname, "title": song["title"], "role": song["role"],
            "tags": song.get("tags", []), "seconds": meta["seconds"], "bpm": meta["bpm"], "bars": meta["bars"],
            "rms_dbfs": round(20 * np.log10(rms + 1e-9), 1), "peak": round(float(np.max(np.abs(st))), 3),
            "loops": True, "made_with": "tools/music (synth.py, arrange.py, songs.py)",
            "rights": RIGHTS + ((" " + CAROL_NOTE[song["id"]]) if song["id"] in CAROL_NOTE else "")}


def main():
    argv = sys.argv[1:]
    as_wav = "--wav" in argv
    only = None
    if "--only" in argv:
        only = set(argv[argv.index("--only") + 1].split(","))
    pos = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--only")]
    out_dir = os.path.abspath(pos[0]) if pos else os.path.join(os.path.dirname(os.path.dirname(HERE)), "audio", "music")
    os.makedirs(out_dir, exist_ok=True)
    todo = [s for s in SONGS if only is None or s["id"] in only]
    with Pool(min(4, len(todo))) as pool:
        rows = pool.map(_one, [(s, out_dir, as_wav) for s in todo])
    man_p = os.path.join(out_dir, "music_manifest.json")
    old = {}
    if only and os.path.isfile(man_p):
        old = {r["id"]: r for r in json.load(open(man_p, encoding="utf-8")).get("tracks", [])}
    for r in rows:
        old[r["id"]] = r
    order = [s["id"] for s in SONGS]
    tracks = [old[i] for i in order if i in old]
    json.dump({"version": 1, "note": "GRINDLINE music (GEM-235) and holiday carols (GEM-236). " + RIGHTS,
               "tracks": tracks}, open(man_p, "w", encoding="utf-8"), indent=2)
    for r in rows:
        print(f"{r['id']:34s} {r['seconds']:6.1f}s  rms {r['rms_dbfs']} dBFS  peak {r['peak']}")


if __name__ == "__main__":
    main()
