# The browser copy's paintings, made light: a picture without see-through parts is written again as a JPEG, under the name it has.
# The game asks for "look_x.png" and gets it; pygame looks at what is in a file, not at its name. Run on the build's own copy
# (.github/workflows/web-builds.yml), never on the game's art folder.
import io
import os
import sys

from PIL import Image


def light(folder, quality=90):
    before = after = n = 0
    for where, _, files in os.walk(folder):
        for f in sorted(files):
            path = os.path.join(where, f)
            size = os.path.getsize(path)
            before += size
            if f.endswith('.png'):
                with Image.open(path) as i:
                    plain = i.format == 'PNG' and i.mode == 'RGB' and 'transparency' not in i.info
                    out = io.BytesIO()
                    if plain:
                        i.save(out, 'JPEG', quality=quality, subsampling=0, optimize=True)
                if plain and out.tell() < size:
                    with open(path, 'wb') as h:
                        h.write(out.getvalue())
                    size, n = out.tell(), n + 1
            after += size
    print('%s: %d pictures lighter, %.1f MB is now %.1f MB' % (folder, n, before / 1e6, after / 1e6))


if __name__ == '__main__':
    if '/tmp/' not in os.path.abspath(sys.argv[1]) + '/':
        sys.exit('This writes over the pictures: give it a copy under /tmp, not the game.')
    light(sys.argv[1])
