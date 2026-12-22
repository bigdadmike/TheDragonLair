#!/usr/bin/env bash
# GRINDLINE browser copy (2026-12-20): assembles a static page from the game's own rules files.
#   Grindline/web/build.sh <out dir>        e.g.  Grindline/web/build.sh Grindline/play
# No pygbag: the page draws the board with three.js and runs grindline_play.py in Pyodide (Python in the browser).
# three.js and Pyodide come from npm at pinned versions, so the repo carries no 13 MB of binaries.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
game="$(cd "$here/.." && pwd)"
out="$1"
rules="${GAME:-$game}"        # GAME=<unzipped build folder> builds the page on a newer game than the one in the repo
PYODIDE=314.0.8
THREE=0.187.0
rm -rf "$out"
mkdir -p "$out/game" "$out/vendor/pyodide" "$out/art"
cp "$here/skin.css" "$here/create.js" "$here/phone.js" "$here/goals.js" "$out/"
cp "$here/index.html" "$here/game.js" "$here/engine-worker.js" "$here/bridge.py" "$out/"
# the rules: every .py that needs no desktop library (the 3D/Ursina window and its kits stay on the PC), every .json
for f in "$rules"/*.py; do
  if grep -qE "^\s*(from|import) (ursina|PIL|tkinter|pygame)" "$f"; then continue; fi
  cp "$f" "$out/game/"
done
cp "$rules"/*.json "$out/game/"
(cd "$out/game" && ls | python3 -c "import json,sys; print(json.dumps(sorted(l.strip() for l in sys.stdin if l.strip() and l.strip()!='files.json')))" > files.json)
cp "$game/art/board_kawaii/board_mat_v03.jpg" "$out/art/"      # a page still in a player's browser cache asks for this one
cp "$here/board/board_ground_v04.jpg" "$out/art/board_ground.jpg"      # the painted town; game.js draws the road on it
# GEM-372: the pictures, shrunk for the web. Standees and loading scenes are Prism's (Drops/Art/GRINDLINE/standees and
# .../loading); pass their folders as STANDEES= and LOADING= (they are not in the repo yet). Without them the page
# keeps pawns and a plain cover, and every card face still shows. CARDS_EXTRA= (starter faces) and STORES= (store fronts)
# are Prism's too, from Drops/Art/GRINDLINE/cards_base_v2 and its store_*.png.
if [ -f "$here/artpack/art-manifest.json" ]; then
  # GEM-378: the whole art pack is in the repo (Grindline/web/artpack, built by build_art.py on a PC with the game installed)
  python3 "$here/tools/pack_page_art.py" "$out/art/web"
else
  python3 "$here/tools/make_web_art.py" "${STANDEES:-$game/art/standees}" "${LOADING:-$game/art/loading}" "$out/art/web" "${CARDS_EXTRA:-$game/art/cards_extra}" "${STORES:-$game/art/stores}"
fi
cp "$rules/VERSION.txt" "$out/"
# the rules of every version that has been live, for the seasons that began on them (tools/keep_rules.sh)
mkdir -p "$out/rules"; now="$(tr -d '[:space:]' < "$rules/VERSION.txt")"
for z in "$here"/rules/*.zip; do [ -f "$z" ] && [ "$(basename "$z" .zip)" != "$now" ] && cp "$z" "$out/rules/"; done
(cd "$out/rules" && python3 -c "import glob,json; print(json.dumps(sorted(f[:-4] for f in glob.glob('*.zip'))))" > list.json)
# libraries, pinned
tmp="$(mktemp -d)"
(cd "$tmp" && npm pack --silent "pyodide@$PYODIDE" "three@$THREE" >/dev/null)
mkdir -p "$tmp/py" "$tmp/th"
tar -xzf "$tmp/pyodide-$PYODIDE.tgz" -C "$tmp/py"
tar -xzf "$tmp/three-$THREE.tgz" -C "$tmp/th"
for f in pyodide.mjs pyodide.asm.mjs pyodide.asm.wasm python_stdlib.zip pyodide-lock.json; do
  cp "$tmp/py/package/$f" "$out/vendor/pyodide/"
done
cp "$tmp/py/package/README.md" "$out/vendor/pyodide/README-pyodide.md" 2>/dev/null || true
cp "$tmp/th/package/build/three.module.js" "$tmp/th/package/build/three.core.js" "$out/vendor/"
cp "$tmp/th/package/examples/jsm/controls/OrbitControls.js" "$out/vendor/"
cp "$tmp/th/package/LICENSE" "$out/vendor/LICENSE-three.txt"
cat > "$out/vendor/NOTICE.txt" <<NOTE
three.js $THREE (MIT, see LICENSE-three.txt) and Pyodide $PYODIDE (MPL-2.0, https://github.com/pyodide/pyodide),
copied unchanged from npm by Grindline/web/build.sh.
NOTE
rm -rf "$tmp"
v="$(cat "$rules/VERSION.txt" | tr -d '[:space:]')-$(date +%s)"
sed -i "s/__BUILD__/$v/g" "$out/index.html" "$out/game.js" "$out/engine-worker.js"
echo "GRINDLINE browser copy: $(du -sh "$out" | cut -f1) in $out"
