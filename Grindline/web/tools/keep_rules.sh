#!/usr/bin/env bash
# A season saved in the browser is a list of answers, played again from the start. New rules would play them differently, so the page
# carries the rules each season began with.   Run this BEFORE a new version goes into the repo or onto the site:
#   Grindline/web/tools/keep_rules.sh <folder with the rules> <bridge.py of that version>        e.g.  keep_rules.sh Grindline Grindline/web/bridge.py
# It writes Grindline/web/rules/<version>.zip. Keep every version that has been live.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"; src="$1"; bridge="$2"; v="$(tr -d '[:space:]' < "$src/VERSION.txt")"
tmp="$(mktemp -d)"; mkdir -p "$tmp/game" "$here/rules"
for f in "$src"/*.py; do grep -qE "^\s*(from|import) (ursina|PIL|tkinter|pygame)" "$f" || cp "$f" "$tmp/game/"; done
cp "$src"/*.json "$tmp/game/"; cp "$bridge" "$tmp/bridge.py"
(cd "$tmp" && python3 -c "
import os, sys, zipfile
z = zipfile.ZipFile(sys.argv[1], 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
for d, _, fs in sorted(os.walk('.')):
    for f in sorted(fs):
        p = os.path.join(d, f); i = zipfile.ZipInfo(os.path.relpath(p, '.'), (2026, 1, 1, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(i, open(p, 'rb').read())
z.close()" "$here/rules/$v.zip")
rm -r "$tmp"; ls -la "$here/rules/$v.zip"
