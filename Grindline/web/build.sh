#!/usr/bin/env bash
# GRINDLINE browser copy (2026-12-20): assembles a static page from the game's own rules files.
#   Grindline/web/build.sh <out dir>        e.g.  Grindline/web/build.sh Grindline/play
# No pygbag: the page draws the board with three.js and runs grindline_play.py in Pyodide (Python in the browser).
# three.js and Pyodide come from npm at pinned versions, so the repo carries no 13 MB of binaries.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
game="$(cd "$here/.." && pwd)"
out="$1"
PYODIDE=314.0.8
THREE=0.187.0
rm -rf "$out"
mkdir -p "$out/game" "$out/vendor/pyodide" "$out/art"
cp "$here/index.html" "$here/game.js" "$here/engine-worker.js" "$here/bridge.py" "$out/"
# the rules: every .py that needs no desktop library (the 3D/Ursina window and its kits stay on the PC), every .json
for f in "$game"/*.py; do
  if grep -qE "^\s*(from|import) (ursina|PIL|tkinter|pygame)" "$f"; then continue; fi
  cp "$f" "$out/game/"
done
cp "$game"/*.json "$out/game/"
(cd "$out/game" && ls | python3 -c "import json,sys; print(json.dumps(sorted(l.strip() for l in sys.stdin if l.strip() and l.strip()!='files.json')))" > files.json)
cp "$game/art/board_kawaii/board_mat_v03.jpg" "$out/art/"
cp "$game/VERSION.txt" "$out/"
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
# the licence texts of Pyodide and of the Python inside it travel with the page
cp "$here/licences/LICENSE-MPL-2.0.txt" "$here/licences/LICENSE-Python.txt" "$out/vendor/"
cat > "$out/vendor/NOTICE.txt" <<NOTE
Other people's work in this folder, copied unchanged from npm by Grindline/web/build.sh:
- three.js $THREE: MIT. The text is in LICENSE-three.txt. https://threejs.org
- Pyodide $PYODIDE: Mozilla Public License 2.0. The text is in LICENSE-MPL-2.0.txt.
  The source: https://github.com/pyodide/pyodide
- Python, which Pyodide carries: PSF License. The text is in LICENSE-Python.txt. https://www.python.org
NOTE
rm -rf "$tmp"
v="$(cat "$game/VERSION.txt" | tr -d '[:space:]')-$(date +%s)"
sed -i "s/__BUILD__/$v/g" "$out/index.html" "$out/game.js" "$out/engine-worker.js"
echo "GRINDLINE browser copy: $(du -sh "$out" | cut -f1) in $out"
