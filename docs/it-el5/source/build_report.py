"""Build the IT EL5 technical report from the course template.

Outputs (in docs/it-el5/):
  IT-EL5-Technical-Report.md
  OJT-DTR - IT EL5 Technical Report - Rev 1.docx   (built from the template with python-docx)
  OJT-DTR - IT EL5 Technical Report - Rev 1.pdf    (LibreOffice headless)

Run: python docs/it-el5/source/build_report.py [--no-pdf]
"""
import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
TEMPLATE = HERE / "IT_EL5_FinalRequirement_Template.docx"
NAME = "OJT-DTR - IT EL5 Technical Report - Rev 1"
SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"
PAGES_JSON = HERE / "_toc_pages.json"
sys.path.insert(0, str(HERE))

from content import BLOCKS, COVER  # noqa: E402
from dsl import FIG  # noqa: E402

TEXT_W = 9360  # twips, 6.5 in


# ----------------------------------------------------------------- numbering and references
def number_blocks(blocks):
    tnum = {}
    n = 0
    for b in blocks:
        if b[0] == "t":
            n += 1
            tnum[b[1]] = n
    return tnum


def resolve(text, tnum):
    def rep(m):
        kind, key = m.group(1), m.group(2)
        if kind == "T":
            return "Table %d" % tnum[key]
        return "Figure %d" % FIG[key]
    return re.sub(r"\{([TF]):(\w+)\}", rep, text)


# ----------------------------------------------------------------- Markdown
def md_inline(t):
    return t


def md_cell(t):
    return str(t).replace("|", "\\|").replace("\n", "<br>")


def write_md(blocks, tnum, path):
    L = []
    c = COVER
    L.append("# " + c["title"] + "\n")
    L.append("Final Project Technical Report. IM103 / IM103L Advanced Information Management. "
             "Pamantasan ng Lungsod ng Valenzuela, College of Engineering and Information Technology, "
             "Department of Information Technology. 1st Semester S.Y. 2026-2027.\n")
    L.append("Submitted to Dr. Alexis John M. Rubio. Version 1.0 (Rev 1). Submission date: [Submission Date].\n")
    L.append("Submitted by [Group Number and Section]:\n")
    for name, role in c["members"]:
        L.append("- %s - [Student Number]" % name)
    L.append("")
    L.append("## Document Control\n")
    L.append("| Field | Final Entry |\n|---|---|")
    for k, v in c["control"]:
        L.append("| %s | %s |" % (k, md_cell(v)))
    L.append("\n## Revision History\n")
    L.append("| Version | Date | Change | Author |\n|---|---|---|---|")
    for r in c["revisions"]:
        L.append("| " + " | ".join(md_cell(x) for x in r) + " |")
    L.append("\n## Academic Integrity and Data Protection Statement\n")
    L.append(c["integrity"] + "\n")
    L.append("| Team member | Assigned role | Signature and confirmation date |\n|---|---|---|")
    for name, role in c["members"]:
        L.append("| %s | %s | [ ] |" % (name, md_cell(role)))
    L.append("")
    tn = 0
    for b in blocks:
        k = b[0]
        if k == "h1":
            L.append("\n# " + resolve(b[1], tnum) + "\n")
        elif k == "h2":
            L.append("\n## " + resolve(b[1], tnum) + "\n")
        elif k == "p":
            L.append(resolve(b[1], tnum) + "\n")
        elif k == "sh":
            L.append("*" + resolve(b[1], tnum) + "*\n")
        elif k == "ph":
            L.append("`" + resolve(b[1], tnum) + "`\n")
        elif k == "b":
            for it in b[1]:
                L.append("- " + resolve(it, tnum))
            L.append("")
        elif k == "code":
            L.append("```sql\n" + b[1].strip("\n") + "\n```\n")
        elif k == "daij":
            for lab, tx in zip(("Describe.", "Analyze.", "Interpret.", "Judge."), b[1:]):
                L.append("**%s** %s" % (lab, resolve(tx, tnum)))
            L.append("")
        elif k == "t":
            tn += 1
            _, key, cap, hdr, rows, w, fs = b
            L.append("**Table %d.** *%s*\n" % (tn, resolve(cap, tnum)))
            L.append("| " + " | ".join(hdr) + " |")
            L.append("|" + "---|" * len(hdr))
            for r in rows:
                L.append("| " + " | ".join(md_cell(resolve(x, tnum)) for x in r) + " |")
            L.append("")
        elif k == "f":
            _, key, cap, imgs, w, mh = b
            L.append("**Figure %d.** *%s*\n" % (FIG[key], resolve(cap, tnum)))
            for f, sub in imgs:
                L.append("![%s](figures/%s)\n" % (sub or cap, f))
        elif k == "fph":
            _, key, cap, text = b
            L.append("**Figure %d.** *%s*\n" % (FIG[key], resolve(cap, tnum)))
            L.append("`%s`\n" % text)
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ----------------------------------------------------------------- DOCX helpers
def set_cell_shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def add_runs(p, text, size=None, color=None, font=None, bold=None, italic=None):
    """Add runs with **bold** and `code` inline markup."""
    parts = re.split(r"(\*\*.+?\*\*|`[^`]+`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r._r.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Consolas")
            r.font.size = Pt((size or 9) - 0.5)
        else:
            r = p.add_run(part)
            if bold:
                r.bold = True
        if italic:
            r.italic = True
        if size and not (part.startswith("`")):
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
        if font and not part.startswith("`"):
            r.font.name = font
    return p


def fix_widths(tbl, widths):
    grid = tbl._tbl.tblGrid
    for gc in list(grid):
        grid.remove(gc)
    for w in widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w))
        grid.append(gc)
    for row in tbl.rows:
        for i, cell in enumerate(row.cells):
            tcPr = cell._tc.get_or_add_tcPr()
            tcW = tcPr.find(qn("w:tcW"))
            if tcW is None:
                tcW = OxmlElement("w:tcW")
                tcPr.insert(0, tcW)
            tcW.set(qn("w:w"), str(widths[i]))
            tcW.set(qn("w:type"), "dxa")
    tblPr = tbl._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(sum(widths)))
    tblW.set(qn("w:type"), "dxa")
    lay = tblPr.find(qn("w:tblLayout"))
    if lay is None:
        lay = OxmlElement("w:tblLayout")
        tblPr.append(lay)
    lay.set(qn("w:type"), "fixed")


def weights_to_twips(w, n, total=TEXT_W):
    if not w:
        w = [1] * n
    s = float(sum(w))
    tw = [int(total * x / s) for x in w]
    tw[-1] += total - sum(tw)
    return tw


def set_cell(cell, text, size, bold=False, header=False):
    cell.text = ""
    paras = str(text).split("\n")
    for i, line in enumerate(paras):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(1)
        pf.space_after = Pt(1)
        add_runs(p, line, size=size, font="Arial", bold=bold or header)
        for r in p.runs:
            if header:
                r.bold = True


def make_table(doc, headers, rows, weights, fs, tnum):
    ncol = len(headers)
    if fs is None:
        fs = 9 if ncol <= 3 else (8.5 if ncol == 4 else (8 if ncol == 5 else 7.5))
    tbl = doc.add_table(rows=1 + len(rows), cols=ncol)
    tbl.style = doc.styles["APA7_Style"]
    tbl.autofit = False
    tw = weights_to_twips(weights, ncol)
    for i, h in enumerate(headers):
        set_cell(tbl.rows[0].cells[i], h, fs, header=True)
    for ri, r in enumerate(rows):
        assert len(r) == ncol, (r, headers)
        for ci, x in enumerate(r):
            set_cell(tbl.rows[ri + 1].cells[ci], resolve(str(x), tnum), fs)
    fix_widths(tbl, tw)
    # header row repeats; rows do not split
    for ri, row in enumerate(tbl.rows):
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        trPr.append(cs)
        if ri == 0:
            th = OxmlElement("w:tblHeader")
            trPr.append(th)
            cnf = OxmlElement("w:cnfStyle")
            cnf.set(qn("w:val"), "100000000000")
            trPr.insert(0, cnf)
    return tbl


def caption(doc, label, title, keep=True):
    p1 = doc.add_paragraph(style="Small")
    r = p1.add_run(label)
    r.bold = True
    p1.paragraph_format.keep_with_next = True
    p1.paragraph_format.space_before = Pt(6)
    p1.paragraph_format.space_after = Pt(0)
    p2 = doc.add_paragraph(style="Small")
    r2 = p2.add_run(title)
    r2.italic = True
    p2.paragraph_format.keep_with_next = keep
    p2.paragraph_format.space_after = Pt(3)
    return p1, p2


def para_border(p):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr.append(shd)


def png_size(path):
    import struct
    with open(path, "rb") as f:
        f.read(16)
        w, h = struct.unpack(">II", f.read(8))
    return w, h


# ----------------------------------------------------------------- TOC
def add_toc(doc, entries, pages):
    """Static TOC inside a TOC field. Word can update it. Page numbers come from the PDF pass."""
    out = []
    n = len(entries)
    for i, (lvl, text) in enumerate(entries):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(0)
        pf.space_before = Pt(2 if lvl == 1 else 0)
        pf.left_indent = Inches(0 if lvl == 1 else 0.25)
        pPr = p._p.get_or_add_pPr()
        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "right")
        tab.set(qn("w:leader"), "dot")
        tab.set(qn("w:pos"), str(TEXT_W))
        tabs.append(tab)
        pPr.append(tabs)
        if i == 0:
            r = p.add_run()
            for t, extra in (("begin", None), ("instr", ' TOC \\o "1-2" \\h \\z \\u '), ("separate", None)):
                if t == "instr":
                    it = OxmlElement("w:instrText")
                    it.set(qn("xml:space"), "preserve")
                    it.text = extra
                    r._r.append(it)
                else:
                    fc = OxmlElement("w:fldChar")
                    fc.set(qn("w:fldCharType"), t)
                    r._r.append(fc)
        r = p.add_run(text + "\t" + str(pages.get(text, "")))
        r.font.size = Pt(9 if lvl == 1 else 8.5)
        r.bold = (lvl == 1)
        if i == n - 1:
            r2 = p.add_run()
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), "end")
            r2._r.append(fc)
        out.append(p)
    return out


# ----------------------------------------------------------------- DOCX build
def build_docx(blocks, tnum, pages, path):
    doc = docx.Document(str(TEMPLATE))
    body = doc.element.body
    els = list(body)
    anchor = els[373]
    assert "[SECT]" in "".join(t.text or "" for t in anchor.iter(qn("w:t"))) or True
    # delete template guidance (45..372) and the red instruction of Document Control (35)
    for i in range(45, 373):
        body.remove(els[i])
    body.remove(els[35])
    for i in (12, 13, 14, 15, 20, 21, 22, 27, 28, 29, 30):
        body.remove(els[i])
    docx.text.paragraph.Paragraph(els[34], doc).paragraph_format.page_break_before = True
    # ---------------- cover
    P_ = lambda i: docx.text.paragraph.Paragraph(els[i], doc)
    c = COVER
    P_(11).runs[0].text = c["title"]
    p19 = P_(19)
    runs = p19.runs
    runs[0].text = "Submitted by"
    runs[1].text = "\n[Group Number and Section]"
    members = c["members"]
    # runs 2..4 are member lines, run 5 is the "add or remove" line
    base = runs[2]
    for r in runs[2:]:
        r._r.getparent().remove(r._r)
    for name, role in members:
        nr = copy.deepcopy(base._r)
        p19._p.append(nr)
        docx.text.run.Run(nr, p19).text = "\n%s \u2014 [Student Number]" % name
    p33 = P_(33)
    r33 = p33.runs
    r33[3].text = "  |  [Submission Date]  |  Version 1.0"
    for r in r33[4:]:
        r.text = ""
    # ---------------- document control tables
    t_ctrl, t_rev, t_int = doc.tables[0], doc.tables[1], doc.tables[2]
    for row in t_ctrl.rows[1:]:
        key = row.cells[0].text.strip()
        for k, v in c["control"]:
            if k == key:
                set_cell_keep(row.cells[1], v)
    # revision history
    for ri, r in enumerate(c["revisions"]):
        if ri + 1 >= len(t_rev.rows):
            t_rev._tbl.append(copy.deepcopy(t_rev.rows[-1]._tr))
        for ci, x in enumerate(r):
            set_cell_keep(t_rev.rows[ri + 1].cells[ci], x)
    # integrity statement text and table (one row for each member)
    ip = P_(42)
    ip.runs[0].text = c["integrity"]
    ip.runs[0].font.color.rgb = RGBColor(0, 0, 0)
    for r in ip.runs[1:]:
        r.text = ""
    while len(t_int.rows) - 1 < len(members):
        t_int._tbl.append(copy.deepcopy(t_int.rows[-1]._tr))
    for ri, (name, role) in enumerate(members):
        set_cell_keep(t_int.rows[ri + 1].cells[0], name)
        set_cell_keep(t_int.rows[ri + 1].cells[1], role)
        set_cell_keep(t_int.rows[ri + 1].cells[2], "[ ]")
    # ---------------- body
    orig = set(body)
    toc_entries = []
    for b in blocks:
        if b[0] == "h1" and not b[1].startswith("Contents"):
            toc_entries.append((1, resolve(b[1], tnum)))
        elif b[0] == "h2":
            toc_entries.append((2, resolve(b[1], tnum)))
    tn = 0
    # Contents heading
    h = doc.add_paragraph(style="Heading 1")
    h.add_run("Contents")
    h.paragraph_format.page_break_before = True
    add_toc(doc, toc_entries, pages)
    for b in blocks:
        k = b[0]
        if k == "h1":
            p = doc.add_paragraph(style="Heading 1")
            p.add_run(resolve(b[1], tnum))
            p.paragraph_format.page_break_before = bool(b[2])
        elif k == "h2":
            p = doc.add_paragraph(style="Heading 2")
            p.add_run(resolve(b[1], tnum))
        elif k == "p":
            p = doc.add_paragraph(style="Normal")
            add_runs(p, resolve(b[1], tnum))
            p.paragraph_format.space_after = Pt(5)
        elif k == "sh":
            p = doc.add_paragraph(style="Small")
            add_runs(p, resolve(b[1], tnum), italic=True)
        elif k == "ph":
            p = doc.add_paragraph(style="Placeholder")
            add_runs(p, resolve(b[1], tnum))
        elif k == "pb":
            p = doc.add_paragraph()
            p.add_run().add_break(WD_BREAK.PAGE)
        elif k == "b":
            for it in b[1]:
                p = doc.add_paragraph(style="List Bullet")
                add_runs(p, resolve(it, tnum))
        elif k == "code":
            for line in b[1].strip("\n").split("\n"):
                p = doc.add_paragraph(style="Normal")
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.left_indent = Inches(0.1)
                r = p.add_run(line if line else " ")
                r.font.name = "Consolas"
                r._r.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Consolas")
                r.font.size = Pt(7)
                para_border(p)
            doc.add_paragraph(style="Small")
        elif k == "daij":
            p = doc.add_paragraph(style="Normal")
            p.paragraph_format.space_after = Pt(6)
            for lab, tx in zip(("Describe. ", "Analyze. ", "Interpret. ", "Judge. "), b[1:]):
                r = p.add_run(lab)
                r.bold = True
                add_runs(p, resolve(tx, tnum) + " ")
        elif k == "t":
            tn += 1
            _, key, cap, hdr, rows, w, fs = b
            caption(doc, "Table %d." % tn, resolve(cap, tnum))
            make_table(doc, hdr, rows, w, fs, tnum)
            sp = doc.add_paragraph(style="Small")
            sp.paragraph_format.space_after = Pt(2)
        elif k == "f":
            _, key, cap, imgs, w, mh = b
            caption(doc, "Figure %d." % FIG[key], resolve(cap, tnum))
            for f, sub in imgs:
                path_img = OUT / "figures" / f
                pw, ph_ = png_size(path_img)
                width = w
                if width * ph_ / pw > mh:
                    width = mh * pw / ph_
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.keep_with_next = bool(sub) or True
                p.add_run().add_picture(str(path_img), width=Inches(width))
                if sub:
                    sp = doc.add_paragraph(style="Small")
                    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    sp.add_run(sub)
        elif k == "fph":
            _, key, cap, text = b
            caption(doc, "Figure %d." % FIG[key], resolve(cap, tnum))
            tbl = doc.add_table(rows=1, cols=1)
            tbl.style = doc.styles["Table Grid"]
            fix_widths(tbl, [TEXT_W])
            cell = tbl.rows[0].cells[0]
            cell.text = ""
            cp = cell.paragraphs[0]
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_before = Pt(60)
            cp.paragraph_format.space_after = Pt(60)
            r = cp.add_run(text)
            r.font.color.rgb = RGBColor.from_string("007782")
            r.font.size = Pt(9)
            doc.add_paragraph(style="Small")
        else:
            raise ValueError(k)
    # move the new elements before the Appendix G section anchor
    new = [e for e in list(body) if e not in orig]
    for e in new:
        body.remove(e)
        anchor.addprevious(e)
    # the empty paragraph that held the old section break stays, so Appendix G begins a new page
    doc.core_properties.title = c["title"]
    doc.core_properties.subject = "IM103 Final Project Technical Report"
    doc.save(str(path))
    return toc_entries


def set_cell_keep(cell, text):
    """Replace the text of a template cell and keep its first-run format."""
    p = cell.paragraphs[0]
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ""
    else:
        p.add_run(text)


# ----------------------------------------------------------------- PDF
def to_pdf(docx_path):
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", str(OUT), str(docx_path)],
                   check=True, capture_output=True, timeout=300)
    return OUT / (docx_path.stem + ".pdf")


def find_pages(pdf, entries):
    import pymupdf
    d = pymupdf.open(str(pdf))
    texts = [pg.get_text() for pg in d]
    # skip pages of the contents: first page that has the 'Executive Summary' heading as a line start after TOC
    pages = {}
    start = 0
    for idx, t in enumerate(texts):
        if re.search(r"^Contents\s*$", t, re.M):
            start = idx
    # find the last page that holds TOC dot leaders
    last_toc = start
    for idx in range(start, len(texts)):
        if "....." in texts[idx] or texts[idx].count("\t") > 5:
            last_toc = idx
    for lvl, text in entries:
        key = re.sub(r"\s+", " ", text).strip()
        for idx in range(last_toc + 1, len(texts)):
            lines = [re.sub(r"\s+", " ", ln).strip() for ln in texts[idx].split("\n")]
            if key in lines:
                pages[text] = idx + 1
                break
    return pages, len(d)


def main():
    no_pdf = "--no-pdf" in sys.argv
    tnum = number_blocks(BLOCKS)
    pages = json.loads(PAGES_JSON.read_text()) if PAGES_JSON.exists() else {}
    write_md(BLOCKS, tnum, OUT / "IT-EL5-Technical-Report.md")
    docx_path = OUT / (NAME + ".docx")
    entries = build_docx(BLOCKS, tnum, pages, docx_path)
    if no_pdf:
        return
    for it in range(3):
        pdf = to_pdf(docx_path)
        new_pages, n = find_pages(pdf, entries)
        print("pass", it, "pages", n, "headings found", len(new_pages), "of", len(entries))
        if new_pages == pages:
            break
        pages = new_pages
        PAGES_JSON.write_text(json.dumps(pages, indent=0))
        build_docx(BLOCKS, tnum, pages, docx_path)
    pdf = to_pdf(docx_path)
    missing = [t for _, t in entries if t not in pages]
    print("final pages:", n, "missing headings:", missing)


if __name__ == "__main__":
    main()
