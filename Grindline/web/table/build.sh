#!/usr/bin/env bash
# GRINDLINE in the browser, the full table:  web/table/build.sh <game folder with its art> <out folder>
# Libraries come from npm at the versions pinned in ../build.sh. ART=0 keeps the pictures already in <out>/art.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; game="$(cd "$1" && pwd)"; mkdir -p "$2"; out="$(cd "$2" && pwd)"
PYODIDE="$(sed -n 's/^PYODIDE=//p' "$here/../build.sh")"; THREE="$(sed -n 's/^THREE=//p' "$here/../build.sh")"
rm -rf "$out/game"; mkdir -p "$out/game" "$out/fonts" "$out/vendor/pyodide"
cp "$here"/{index.html,style.css,table.js,board.js,bridge.py,engine-worker.js} "$out/"
for f in "$game"/*.py; do grep -qE "^\s*(from|import) (ursina|PIL|tkinter|pygame)" "$f" || cp "$f" "$out/game/"; done
cp "$game"/*.json "$out/game/"; rm -f "$out"/game/exp_*text_QUILL_v1.json.bak
if [ -d "$game/data" ]; then mkdir -p "$out/game/data"; cp "$game"/data/*.json "$out/game/data/"; fi      # 0.9.4 keeps its keepsakes there
python3 "$here/pick_words.py" "$game" "$out/game"
(cd "$out/game" && python3 -c "import json,os; print(json.dumps(sorted(os.path.relpath(os.path.join(d,f),'.').replace(os.sep,'/') for d,_,fs in os.walk('.') for f in fs if f!='files.json')))" > "$out/files.json" && mv "$out/files.json" .)
cp "$game"/fonts/Nunito-{SemiBold,Bold,ExtraBold}.ttf "$game/fonts/OFL.txt" "$out/fonts/"
[ "${ART:-1}" = 0 ] || python3 "$here/table_art.py" "$game/art" "$out/art"
if [ ! -f "$out/vendor/three.module.js" ]; then
  tmp="$(mktemp -d)"; (cd "$tmp" && npm pack --silent "pyodide@$PYODIDE" "three@$THREE" >/dev/null; mkdir py th; tar -xzf pyodide-*.tgz -C py; tar -xzf three-*.tgz -C th)
  cp "$tmp"/py/package/{pyodide.mjs,pyodide.asm.mjs,pyodide.asm.wasm,python_stdlib.zip,pyodide-lock.json} "$out/vendor/pyodide/"
  cp "$tmp"/th/package/build/{three.module.js,three.core.js} "$out/vendor/"; cp "$tmp/th/package/LICENSE" "$out/vendor/LICENSE-three.txt"; cp "$here"/../licences/*.txt "$out/vendor/"
fi
cat > "$out/vendor/NOTICE.txt" <<NOTE
Other people's work in this game, copied unchanged:
- three.js $THREE: MIT. The text is in LICENSE-three.txt. https://threejs.org
- Pyodide $PYODIDE: Mozilla Public License 2.0. The text is in LICENSE-MPL-2.0.txt. The source: https://github.com/pyodide/pyodide
- Python, which Pyodide carries: PSF License. The text is in LICENSE-Python.txt. https://www.python.org
- Nunito, the letters: SIL Open Font License. The text is in ../fonts/OFL.txt.
NOTE
cp "$game/VERSION.txt" "$out/"; v="$(tr -d '[:space:]' < "$game/VERSION.txt")-$(date +%s)"
sed -i "s/__BUILD__/$v/g" "$out"/{index.html,table.js,engine-worker.js}
PYTHONDONTWRITEBYTECODE=1 python3 "$here/check_rules.py" "$game" "$out"
echo "GRINDLINE table: $(du -sh "$out" | cut -f1) in $out"
