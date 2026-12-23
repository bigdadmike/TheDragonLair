"""Put the older reader pages (diaries, histories, guides, adventures, issue-1 comics) in the storefront theme (Webz, 2026-12-22).

    python3 tools/site/dress_readers.py            run from the repo root; a page already in the theme is left alone

Only the frame changes: head, sign bar, vellum page, footer. The words between are the page's own, moved as they stand.
"""
import glob
import html
import re

BASE = "https://bigdadmike.github.io/TheDragonLair/"
COL = {"Starfall": "#46c2ef", "Ashfall": "#ffaa46", "RADFALL": "#ffaa46", "Radfall": "#ffaa46", "Split Horizon": "#ff3ea5", "The Ninth Lamp": "#e0b04a",
       "Altered Horizon": "#ff6ad5", "Children of the Rift": "#5fd49a", "CLEARANCE": "#e8573f"}
FOOT = open("stories/the-assay-at-the-pits.html", encoding="utf-8").read()
FOOT = FOOT[FOOT.index('<footer class="banner-foot">'):]
NAV = ('<nav class="lair-bar" aria-label="The Dragon Lair"><a class="home" href="../index.html"><img src="../art/storefront/lair_crest.png" width="44" height="44" alt="">'
       'THE DRAGON LAIR</a><a href="../index.html#read">&larr; Back to the bookshelf</a></nav>')
INDEX = open("index.html", encoding="utf-8").read()


def one(pat, s, d=""):
    m = re.search(pat, s, re.S)
    return m.group(1).strip() if m else d


def mend_book(b):
    """What the book's maker left behind: notes to the studio's own work list, and tables that came out as one line of bars."""
    b = re.sub(r"\s*\((?:card\s+)?(?:AF|SF)-\d+\)", "", b)
    b = re.sub(r";\s+a\s+map\s+is\s+card\s+AF-\d+", "", b)

    def table(m):
        t = re.sub(r"\s+", " ", m.group(1)).strip()
        k = re.search(r"\|(?:—+\|)+", t)
        if not k:
            return m.group(0)
        lead, head = t[:k.start()].split("|", 1)
        cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
        head, rows = cells(head), [cells(r) for r in re.split(r"\|\s\|", t[k.end():].strip())]
        assert all(len(r) == len(head) for r in rows), rows
        return (f"<p>{lead.strip()}</p>\n<table>\n<thead><tr>" + "".join(f"<th>{c}</th>" for c in head) + "</tr></thead>\n<tbody>\n"
                + "\n".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "\n</tbody>\n</table>")
    return re.sub(r"<p>((?:(?!</p>).)*?\|—+\|(?:(?!</p>).)*)</p>", table, b, flags=re.S)


def page(path):
    s = open(path, encoding="utf-8").read()
    if "lair-pages.css" in s:
        return False
    up = "../" * path.count("/")
    book = "/book/" in path
    if book:                                                # a tabletop book, as pandoc made it: its body goes on the vellum, its contents fold up
        b = one(r"<body>(.*)</body>", s)
        b = re.sub(r'<header id="title-block-header">\s*(.*?)\s*</header>', r"\1", b, count=1, flags=re.S)
        b = re.sub(r'<nav id="TOC" role="doc-toc">(.*?)</nav>', r'<details class="book-toc"><summary>Contents</summary><nav id="TOC" role="doc-toc" aria-label="Contents">\1</nav></details>', b, count=1, flags=re.S)
        s = s[:s.index("<body>")] + "<main>" + mend_book(b) + "</main>"
    title, desc = one(r"<title>(.*?)</title>", s), one(r'<meta name="description" content="(.*?)"', s)
    comic, guide, adv = path.startswith("comics/"), path.startswith("guides/"), path.startswith("adventures/")
    h1 = one(r"<h1[^>]*>(.*?)</h1>", s, title)
    game = next((g for g in COL if g.lower() in (path.replace("-", " ").replace("Ninth Lamp", "The Ninth Lamp") + title + desc + one(r'<p class="(?:meta|sub)">(.*?)</p>', s) + one(r'<div class="g">(.*?)</div>', s) + h1).lower()), "")
    cover = one(r'<a[^>]*href="' + re.escape(path) + r'"[^>]*>\s*<img[^>]*?src="([^"]+)"', INDEX) or one(r'<img[^>]*?src="([^"]+)"(?:(?!<img).)*?href="' + re.escape(path) + '"', INDEX) or "art/storefront/lair_crest.png"
    if not desc:
        desc = f"{html.unescape(title)}: free to read at The Dragon Lair."
    links = []
    if comic:
        g = one(r'<div class="g">(.*?)</div>', s)
        body = re.sub(r"<nav>.*?</nav>", "", one(r"<main>(.*?)</main>", s), flags=re.S).replace("<img ", '<img class="pg" ')
        after = "".join(re.findall(r"<nav>(.*?)</nav>", s, re.S)[-1:])
        links = [a for a in re.findall(r"<a .*?</a>", after, re.S) if "index.html" not in a]
        end = one(r"<footer>(.*?)</footer>", s)
        inner = f'<h1>{h1}</h1>\n<div class="g">{g}</div>\n{body}\n<p>{end}</p>'
        cls = "page comic"
    else:
        m = one(r"<main>(.*)</main>", s)
        back = one(r'<p class="back">(.*?)</p>', m)
        m = re.sub(r'<p class="back">.*?</p>\s*', "", m, count=1, flags=re.S)
        links = [a for a in re.findall(r"<a .*?</a>", back, re.S) if not re.search(r'href="(?:\.\./)+(?:index\.html[^"]*)?"', a)]
        m = m.replace('<nav class="toc">', '<nav class="toc" aria-label="On this page">')
        t = re.search(r'<nav class="toc".*?</nav>', m, re.S)
        if t:
            m = m.replace(t.group(0), re.sub(r"<br\s*/?>", "", t.group(0)))
        m = m.replace('<p class="sub">', '<p class="by dsub">').replace('<p class="meta">', '<p class="by meta">')
        m = m.replace('<p class="back">', '<p class="end-links">').replace("&#9654; <a ", "<a ")
        m = re.sub(r'(</h1>\s*)<h2 id="stories-of-the-world-of-the-phoenix">(.*?)</h2>', r'\1<p class="by dsub" id="stories-of-the-world-of-the-phoenix">\2</p>', m, count=1, flags=re.S)
        inner, cls = m, "page reader " + ("book" if book else "guide" if guide else "adventure" if adv else "story")
    if links:
        row = '<p class="end-links">' + "".join(re.sub(r"<a ", '<a class="btn-lair btn-secondary" ', a, count=1) for a in links) + "</p>\n"
        inner = inner.replace('<p class="notice">', row + '<p class="notice">', 1) if '<p class="notice">' in inner else inner + "\n" + row
    url = BASE + path
    nav, foot = (x.replace('="../', '="' + up) for x in (NAV, FOOT))
    out = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | The Dragon Lair</title>
<meta name="description" content="{desc}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="The Dragon Lair">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}{cover}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="{up}art/storefront/lair_crest.png">
<link rel="stylesheet" href="{up}lair-theme.css">
<link rel="stylesheet" href="{up}lair-pages.css">
</head><body class="has-lair-bg lair-sub">
{nav}
<article class="{cls}" style="--c:{COL.get(game, "#8c2f1b")}">
{inner}
</article>
{foot}'''
    open(path, "w", encoding="utf-8").write(out)
    print(path, "|", game or "-", "|", cover, "|", len(links), "links")
    return True


if __name__ == "__main__":
    files = sorted(glob.glob("stories/Diary-*.html") + ["stories/How-the-World-Got-Here.html"] + glob.glob("guides/*.html") + glob.glob("adventures/*.html") + glob.glob("comics/*-1.html")
                   + glob.glob("*/stories/Five-*.html") + glob.glob("*/stories/Fifteen-*.html") + glob.glob("*/book/*.html"))
    print(sum(page(f) for f in files), "pages dressed")
