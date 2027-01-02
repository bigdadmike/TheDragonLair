"""Copy only what a visitor uses into a folder, for GitHub Pages.

  python tools/site/publish_site.py _site

The PC games' own source, art, sound and tests stay in the repository and in its
download. They are not published, because no page of the site loads them.
Stops with an error if a page points at a file that is here but was left out,
or if the result is near GitHub's limit for a published site."""
import os, posixpath, re, shutil, subprocess, sys
from urllib.parse import unquote

GAMES = set('AlteredHorizon Ashfall Clearance Grindline KingsOfElsewhere MarigoldCompact3D NightShift NinthLamp '
            'Phoenix Radfall3D RadfallCards SplitHorizon Starfall TwelveBells'.split())
KEEP = re.compile(r'^[^/]+/(play[^/]*|stories|books?|docs|guides?)/|^RadfallCards/art/')
LIMIT = 1_050_000_000          # GitHub: 1,073,741,824 for the packed site


def files():
    out = subprocess.run(['git', 'ls-files', '-z'], capture_output=True, check=True).stdout.decode()
    return [p for p in out.split('\0') if p]


def public(p):
    top = p.split('/')[0]
    if top == '.github' or p == '.gitignore':
        return False
    return top not in GAMES or bool(KEEP.match(p))


def links(f):
    text = open(f, encoding='utf-8', errors='ignore').read()
    for u in set(re.findall(r'''["'(=]([^"'()\s<>`]{3,200})''', text)):
        u = unquote(u.replace('&amp;', '&').split('#')[0].split('?')[0])
        u = re.sub(r'^https://bigdadmike\.github\.io/TheDragonLair/', '/', u)
        if u and '://' not in u:
            q = u[1:] if u.startswith('/') else posixpath.join(posixpath.dirname(f), u)
            q = posixpath.normpath(q)
            yield q
            yield q + '/index.html'


def main(out):
    every = files()
    keep = {p for p in every if public(p)}
    left = set(every) - keep
    broken = sorted({(q, f) for f in keep if f.endswith(('.html', '.css', '.js', '.json'))
                     and os.path.getsize(f) < 6_000_000 for q in links(f) if q in left})
    if broken:
        for q, f in broken[:40]:
            print(f'LEFT OUT BUT USED: {q}  by {f}')
        sys.exit(1)
    size = sum(512 + -(-os.path.getsize(p) // 512) * 512 for p in keep)
    print(f'publishing {len(keep)} files, {size / 1e6:.0f} MB packed; {len(left)} source files stay in the repository')
    if size > LIMIT:
        sys.exit('TOO BIG: over 1,050 MB packed')
    for p in keep:
        d = os.path.join(out, p)
        os.makedirs(os.path.dirname(d) or '.', exist_ok=True)
        shutil.copyfile(p, d)


if __name__ == '__main__':
    main(sys.argv[1])
