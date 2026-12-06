"""Content DSL for the IT EL5 report. The same blocks make the Markdown and the DOCX."""

FIG = {  # fixed figure numbers (the template uses these numbers)
    "arch": 1, "erd": 2, "wf": 3, "scrA": 4, "scrB": 5, "dr": 6, "net": 7, "star": 8, "dash": 9,
}


def H1(text, pb=True):
    return ("h1", text, pb)


def H2(text):
    return ("h2", text)


def P(text):
    return ("p", text)


def B(*items):
    return ("b", list(items))


def T(key, caption, headers, rows, w=None, fs=None):
    """Table. w = column weights. fs = font size in points (default by column count)."""
    return ("t", key, caption, headers, rows, w, fs)


def F(key, caption, images, width=6.3, maxh=7.4):
    """Figure. images = list of (file name in figures/, sub caption or None)."""
    return ("f", key, caption, images, width, maxh)


def FPH(key, caption, text):
    """Figure placeholder (no image exists)."""
    return ("fph", key, caption, text)


def DAIJ(d, a, i, j):
    return ("daij", d, a, i, j)


def CODE(text):
    return ("code", text)


def SH(text):
    return ("sh", text)


def PH(text):
    return ("ph", text)


def PB():
    return ("pb",)
