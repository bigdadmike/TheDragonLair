"""pages.py: a long text cut into pages that fit their box (GEM-523). Rows in, lists of rows out; no drawing here."""


class On(str):
    """A row that goes on from the one before it: a page does not begin with one if it can help it."""


def lines(rows):
    """One line's rows as it was wrapped: the first, and the ones that go on."""
    return [r if not i else On(r) for i, r in enumerate(rows)]


def cut(rows, full, last=None):
    """rows in pages of at most `full`, the last one of at most `last` (it shares its page with the replies). A page likes to end at an
    empty row, and never starts or ends with one."""
    last = full if last is None else max(1, last)
    rest, out = trim(rows), []
    while len(rest) > last:
        n = full if len(rest) > full else max(1, len(rest) - min(last, 6))
        n = min(n, len(rest) - 1)
        near = range(n, max(0, n - 7), -1)                        # an empty row near the end is where a reader breathes, or else a new line
        n = next((i for i in near if not is_row(rest[i])), next((i for i in near if not goes_on(rest[i])), n))
        out.append(trim(rest[:n]))
        rest = trim(rest[n:])
    out.append(rest)
    return [p for p in out if p] or [[]]


def goes_on(r):
    return isinstance(r[0] if isinstance(r, tuple) else r, On)


def is_row(r):
    return bool(r[0] if isinstance(r, tuple) else r)


def trim(rows):
    rows = list(rows)
    while rows and not is_row(rows[0]):
        rows.pop(0)
    while rows and not is_row(rows[-1]):
        rows.pop()
    return rows
