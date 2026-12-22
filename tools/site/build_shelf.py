#!/usr/bin/env python3
"""Build the Read-shelf reader pages for The Dragon Lair from the studio's story drops.

Usage:  python tools/site/build_shelf.py <path to the Drops folder>

Reads the manuscripts (never *_ARCHIVED*), writes
  stories/<slug>.html      short stories and collections
  adventures/<slug>.html   tabletop adventures
  covers/<slug>.jpg        a titled stand-in cover, only if no cover exists yet
and prints the shelf HTML for index.html to tools/site/_shelf_snippet.html.

House rules applied here: no bold inside story prose; the (c) line stays; no internal
paths, card numbers or check notes on a public page. Needs: pip install markdown pillow
"""
import html
import os
import re
import sys

import markdown
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SITE = "https://bigdadmike.github.io/TheDragonLair/"

GAMES = {
    "AlteredHorizon": dict(name="Altered Horizon", color="#b98cff", play="AlteredHorizon/play/", dir="AlteredHorizon", prefix="AH"),
    "Rift": dict(name="Children of the Rift", color="#5fd49a", play="Phoenix/play/", dir="ChildrenOfTheRift", prefix="RIFT"),
    "Clearance": dict(name="CLEARANCE", color="#e0b15a", play="Clearance/play/", dir="CLEARANCE", prefix="CLEARANCE"),
    "Grindline": dict(name="GRINDLINE", color="#e8834a", play="Grindline/play/", dir="GRINDLINE", prefix="GRINDLINE"),
    "NinthLamp": dict(name="The Ninth Lamp", color="#e3b341", play="NinthLamp/play/", dir="NinthLamp", prefix="NINTH-LAMP"),
    "Radfall": dict(name="Radfall", color="#ff9a46", play="Ashfall/play/", playname="Ashfall", dir="RADFALL", prefix="RADFALL"),
    "SplitHorizon": dict(name="Split Horizon 2", color="#ff6ab5", play="SplitHorizon/play/", dir="SplitHorizon2", prefix="SH2"),
    "Starfall": dict(name="Starfall", color="#46c2ef", play="Starfall/play/", dir="STARFALL", prefix="STARFALL"),
}
ORDER = ["Starfall", "Radfall", "SplitHorizon", "NinthLamp", "AlteredHorizon", "Rift", "Clearance", "Grindline"]
COLLECTIONS = {"Clearance": "Five-from-the-Building.md", "Grindline": "Five-from-Crosstown.md", "Starfall": "Five-from-the-Tail.md"}
EXTRA_STORIES = [("Clearance", "CLR_story_the-umbrella-cupboard_SHK_v0.1.md", "A story of Gladhaven", "Written by Shakespeare, the studio's writer &middot; December 2026")]
ADVENTURES = [
    ("Rift", "ADVENTURE_static-on-the-lower-stair_v1.md", "level 3"),
    ("NinthLamp", "ADVENTURE_the-watered-oil-at-brindlemere_v1.md", "level 3"),
]
ADV_CREDIT = "Written by Gandor, the studio's game master, with a words pass by Shakespeare &middot; December 2026"
SRD = ('This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, '
       'available at <a href="https://www.dndbeyond.com/srd">dndbeyond.com/srd</a>. The SRD 5.2.1 is licensed under the '
       '<a href="https://creativecommons.org/licenses/by/4.0/legalcode">Creative Commons Attribution 4.0 International License</a>.')

FOOT = ('<footer class="banner-foot">\n  <div class="bf-links"><a href="{up}index.html#legal">Legal and privacy</a> &middot; '
        '<a href="mailto:mtkinsac@gmail.com?subject=Dragon%20Lair%20feedback">Feedback: mtkinsac@gmail.com</a> &middot; '
        '<a href="https://www.youtube.com/@SimulacrumStudios-MTK" target="_blank" rel="noopener">YouTube</a> &middot; '
        '<a href="https://github.com/bigdadmike/TheDragonLair">GitHub</a></div>\n'
        '  <div class="bf-copy">&copy; 2026 Michael Knight / Simulacrum Studios &middot; Free for personal, non-commercial use &middot; '
        'Made by a person with a team of AIs (Claude, Gemini, NotebookLM)</div>\n</footer>')
BAR = ('<nav class="lair-bar" aria-label="The Dragon Lair"><a class="home" href="{up}index.html">'
       '<img src="{up}art/storefront/lair_crest.png" width="44" height="44" alt="">THE DRAGON LAIR</a>'
       '<a href="{up}index.html#read">&larr; Back to the bookshelf</a></nav>')

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | The Dragon Lair</title>
<meta name="description" content="{desc}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="The Dragon Lair">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{ogimg}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="../art/storefront/lair_crest.png">
<link rel="stylesheet" href="../lair-theme.css">
<link rel="stylesheet" href="../lair-pages.css">
</head><body class="has-lair-bg lair-sub">
{bar}
<article class="page reader {kind}" style="--c:{color}">
<p class="kicker">{kicker}</p>
<h1>{title}</h1>
<p class="by">{by}</p>
{toc}{body}
<p class="end-links"><a class="btn-lair" href="../{play}">&#9654; Play {playname}</a> <a class="btn-lair btn-secondary" href="../index.html#read">Back to the bookshelf</a></p>
<p class="notice">{notice}</p>
</article>
{foot}
<script src="../lair-theme.js"></script>
</body></html>
"""


def slugify(t):
    t = t.lower().replace("'", "").replace("\u2019", "")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def esc(t):
    return html.escape(t, quote=True)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def split_front(md):
    """Title (first # line), the italic/credit lines under it, and the rest."""
    lines = md.split("\n")
    assert lines[0].startswith("# "), lines[0][:40]
    title = lines[0][2:].strip()
    i, meta = 1, []
    while i < len(lines) and not lines[i].startswith("## ") and lines[i].strip() != "---":
        if lines[i].strip():
            meta.append(lines[i].strip())
        i += 1
        if len(meta) >= 3:
            break
    while i < len(lines) and lines[i].strip() in ("", "---"):
        i += 1
    return title, meta, "\n".join(lines[i:])


def strip_tail(body):
    """Drop the manuscript's own (c) line and trailing rules; the page prints the site's notice instead."""
    lines = body.rstrip().split("\n")
    while lines and (lines[-1].strip() in ("", "---") or lines[-1].lstrip("*").startswith("\u00a9")):
        lines.pop()
    return "\n".join(lines)


def prose_html(body, keep_bold=False):
    if not keep_bold:
        body = re.sub(r"\*\*(.+?)\*\*", r"\1", body, flags=re.S)  # house rule: no bold in story prose
    out = markdown.markdown(body, extensions=["tables"])
    out = out.replace("<hr />", '<p class="brk" aria-hidden="true">&#10022; &#10022; &#10022;</p>')
    assert "<strong>" not in out or keep_bold
    return out


def add_ids(out):
    toc = []

    def rep(m):
        text = re.sub(r"<[^>]+>", "", m.group(1))
        sid = slugify(text)
        toc.append((sid, text))
        return '<h2 id="%s">%s</h2>' % (sid, m.group(1))
    return re.sub(r"<h2>(.*?)</h2>", rep, out), toc


def font(size, bold=True):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
              "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgia.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def wrap(draw, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def cover(path, title, game, label):
    """A titled stand-in cover (600x800) on the lair's vellum, until the painted cover lands."""
    if os.path.exists(path):
        return False
    W, H = 600, 800
    tile = Image.open(os.path.join(ROOT, "art/storefront/vellum_tile.jpg")).convert("RGB")
    im = Image.new("RGB", (W, H))
    for y in range(0, H, tile.height):
        for x in range(0, W, tile.width):
            im.paste(tile, (x, y))
    d = ImageDraw.Draw(im, "RGBA")
    c = tuple(int(game["color"][i:i + 2], 16) for i in (1, 3, 5))
    d.rectangle([0, 0, W, 118], fill=(34, 24, 16, 255))
    d.rectangle([0, 118, W, 128], fill=c + (255,))
    d.rectangle([0, H - 86, W, H], fill=(34, 24, 16, 255))
    d.rectangle([0, H - 96, W, H - 86], fill=c + (255,))
    d.rectangle([14, 14, W - 15, H - 15], outline=(138, 106, 47, 255), width=3)
    f = font(34)
    name = game["name"].upper()
    d.text(((W - d.textlength(name, font=f)) / 2, 44), name, font=f, fill=(246, 220, 154, 255))
    crest = Image.open(os.path.join(ROOT, "art/storefront/lair_crest.png")).convert("RGBA").resize((170, 170), Image.LANCZOS)
    im.paste(crest, ((W - 170) // 2, 170), crest)
    d = ImageDraw.Draw(im, "RGBA")
    size = 54
    while True:
        f = font(size)
        lines = wrap(d, title, f, W - 90)
        if len(lines) * size * 1.2 <= 250 or size <= 30:
            break
        size -= 4
    y = 380 + (250 - len(lines) * size * 1.2) / 2
    for ln in lines:
        d.text(((W - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=(58, 42, 23, 255))
        y += size * 1.2
    f = font(26, bold=False)
    d.text(((W - d.textlength(label, font=f)) / 2, H - 58), label, font=f, fill=(246, 220, 154, 255))
    im.save(path, quality=86)
    return True


def book(href, cov, title, sub):
    return ('    <a class="frame-book" href="%s"><img loading="lazy" width="152" height="214" src="%s" alt="Cover: %s"><b>%s</b><span>%s</span></a>'
            % (href, cov, esc(title), esc(title), sub))


def main(drops):
    made, need_art, shelves, adv_books = [], [], [], []
    for key in ORDER:
        g = GAMES[key]
        books = []
        sdir = os.path.join(drops, "Stories", g["dir"])
        files = sorted(f for f in os.listdir(sdir) if "NewStory" in f and "ARCHIVED" not in f and f.endswith(".md"))
        assert len(files) == 3, (key, files)
        entries = [(f, "story", None, None) for f in files]
        if key in COLLECTIONS:
            entries.append((COLLECTIONS[key], "collection", None, None))
        for gk, fn, sub, by in EXTRA_STORIES:
            if gk == key:
                entries.append((os.path.join("..", "..", fn), "story", sub, by))
        for n, (fn, kind, sub, by) in enumerate(entries, 1):
            title, meta, body = split_front(read(os.path.join(sdir, fn)))
            body = strip_tail(body)
            out = prose_html(body)
            toc_html = ""
            if kind == "collection":
                out, toc = add_ids(out)
                toc_html = '<nav class="toc" aria-label="In this collection">' + "".join('<a href="#%s">%s</a>' % t for t in toc) + "</nav>\n"
                kicker = "%s &middot; %d short stories" % (g["name"], len(toc))
                desc = re.sub(r"[*_]", "", meta[0]).strip()
                label, shelf_sub = "%d stories" % len(toc), "%s &middot; %d stories" % (g["name"], len(toc))
            elif sub:
                kicker, desc, label, shelf_sub = "%s &middot; %s" % (g["name"], sub.lower()), "%s. A short story from %s." % (sub, g["name"]), "A short story", "%s &middot; short story" % g["name"]
            else:
                kicker = "%s &middot; short story %d of 3" % (g["name"], n)
                desc = "A short story from the world of %s. Free to read at The Dragon Lair." % g["name"]
                label, shelf_sub = "A short story", "%s &middot; short story" % g["name"]
            if not by:
                by = esc(re.sub(r"^\*|\*$", "", meta[-1]).strip()).replace(" \u00b7 ", " &middot; ")
            slug = slugify(title)
            cov = "covers/story-%s.jpg" % slug if kind == "story" else "covers/%s.jpg" % slug
            if cover(os.path.join(ROOT, cov), title, g, label):
                need_art.append((cov, title, g["name"]))
            page = PAGE.format(title=esc(title), desc=esc(desc), url=SITE + "stories/%s.html" % slug, ogimg=SITE + cov,
                               bar=BAR.format(up="../"), kind=kind, color=g["color"], kicker=kicker, by=by, toc=toc_html, body=out,
                               play=g["play"], playname=g.get("playname", g["name"]), foot=FOOT.format(up="../"),
                               notice="Original fiction set in the world of %s &copy; 2026 Michael Knight / Simulacrum Studios. All rights reserved. Free to read; see <a href=\"../index.html#legal\">Legal</a>. Tell us what you think: <a href=\"mailto:mtkinsac@gmail.com?subject=%s\">mtkinsac@gmail.com</a>" % (g["name"], esc(title).replace(" ", "%20")))
            with open(os.path.join(ROOT, "stories", slug + ".html"), "w", encoding="utf-8", newline="\n") as f:
                f.write(page)
            made.append("stories/%s.html" % slug)
            books.append(book("stories/%s.html" % slug, cov, title, shelf_sub))
        shelves.append('  <h4 class="shelf-world" style="--c:%s">%s</h4>\n  <div class="shelf">\n%s\n  </div>' % (g["color"], g["name"], "\n".join(books)))

    for key, fn, level in ADVENTURES:
        g = GAMES[key]
        md = read(os.path.join(drops, fn))
        title, meta, body = split_front(md)
        lede = re.sub(r"^\*|\*$", "", meta[0]).strip()
        body = "\n".join(l for l in strip_tail(body).split("\n") if not l.startswith("NOT checked:") and not l.startswith("Checked:"))
        body = re.sub(r"\n---\n\s*This work includes material from the System Reference Document.*", "", body, flags=re.S)
        assert "Fun\\" not in body and ".py" not in body, fn
        out = '<p><em>%s</em></p>\n' % esc(lede) + prose_html(strip_tail(body), keep_bold=True)
        slug = slugify(title)
        cov = "covers/adv-%s.jpg" % slug
        if cover(os.path.join(ROOT, cov), title, g, "A tabletop adventure"):
            need_art.append((cov, title, g["name"]))
        page = PAGE.format(title=esc(title), desc=esc(lede), url=SITE + "adventures/%s.html" % slug, ogimg=SITE + cov, bar=BAR.format(up="../"),
                           kind="adventure", color=g["color"], kicker="%s &middot; a tabletop adventure &middot; %s" % (g["name"], level),
                           by=ADV_CREDIT, toc="", body=out, play=g["play"], playname=g["name"], foot=FOOT.format(up="../"),
                           notice="Our worlds, our words. &copy; 2026 Michael Knight / Simulacrum Studios. " + SRD + " Played it at your table? Tell us how it went: <a href=\"mailto:mtkinsac@gmail.com?subject=Dragon%20Lair%20adventure\">mtkinsac@gmail.com</a>")
        with open(os.path.join(ROOT, "adventures", slug + ".html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(page)
        made.append("adventures/%s.html" % slug)
        adv_books.append(book("adventures/%s.html" % slug, cov, title, "%s &middot; %s" % (g["name"], level)))

    with open(os.path.join(ROOT, "tools/site/_shelf_snippet.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write("<!-- STORIES -->\n" + "\n".join(shelves) + "\n<!-- ADVENTURES -->\n" + "\n".join(adv_books) + "\n")
    print(len(made), "pages")
    print("ART-NEEDED:")
    for cov, title, game in need_art:
        print("  %s | %s | %s" % (cov, title, game))


if __name__ == "__main__":
    main(sys.argv[1])
