"""Export the submission to a print-ready HTML and an editable Word document.

The markdown in `outputs/FINAL_SUBMISSION.md` is the source of truth. This script renders it;
it does not edit it, and it re-reads the file on every run so the exports cannot drift.

    python src/16_export_submission.py

Writes:
    outputs/FINAL_SUBMISSION.html   self-contained, print CSS (open -> Ctrl+P -> Save as PDF)
    outputs/FINAL_SUBMISSION.docx   editable Word, for a cover sheet or supervisor comments
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import markdown
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
OUT = RESEARCH / "outputs"
SRC = OUT / "FINAL_SUBMISSION.md"

CSS = """
@page { size: A4; margin: 20mm 18mm; }
body { font-family: Georgia, "Times New Roman", serif; font-size: 10.8pt; line-height: 1.55;
       color: #16181d; max-width: 190mm; margin: 0 auto; padding: 0 6mm; }
h1 { font-size: 20pt; line-height: 1.25; margin: 0 0 6pt; border-bottom: 2.5pt solid #16181d;
     padding-bottom: 8pt; }
h2 { font-size: 13.5pt; margin: 22pt 0 7pt; page-break-after: avoid; border-bottom: 0.5pt solid #c9ccd3;
     padding-bottom: 3pt; }
h3 { font-size: 11.4pt; margin: 15pt 0 5pt; page-break-after: avoid; }
p { margin: 0 0 7.5pt; text-align: justify; }
table { border-collapse: collapse; width: 100%; margin: 9pt 0 11pt; font-size: 9.3pt;
        page-break-inside: avoid; font-family: "Segoe UI", Arial, sans-serif; }
th { background: #eef0f4; font-weight: 600; text-align: left; }
th, td { border: 0.5pt solid #b9bdc6; padding: 4pt 6pt; vertical-align: top; }
hr { border: none; border-top: 0.5pt solid #d5d8de; margin: 16pt 0; }
blockquote { margin: 9pt 0; padding: 6pt 12pt; border-left: 3pt solid #8a909c; background: #f6f7f9;
             font-size: 10pt; }
code { font-family: Consolas, "Courier New", monospace; font-size: 0.92em; background: #f2f3f5;
       padding: 0.5pt 2.5pt; border-radius: 2pt; }
pre { background: #f6f7f9; border: 0.5pt solid #d5d8de; padding: 8pt; font-size: 9pt;
      overflow-x: auto; }
ul, ol { margin: 0 0 8pt 0; padding-left: 18pt; }
li { margin-bottom: 3pt; }
strong { font-weight: 700; }
@media print { h2 { page-break-before: auto; } }
"""

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{title}</title>
<style>{css}</style></head>
<body>
{body}
</body></html>
"""


def build_html(md: str, out: Path) -> None:
    title = md.lstrip().splitlines()[0].lstrip("# ").strip()
    body = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists"])
    out.write_text(HTML_TEMPLATE.format(title=html.escape(title), css=CSS, body=body),
                   encoding="utf-8")


# ------------------------------------------------------------------ docx
INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+?`|\*[^*\n]+?\*)")


def add_runs(par, text: str) -> None:
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            r = par.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
            r = par.add_run(tok[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9.5)
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            r = par.add_run(tok[1:-1]); r.italic = True
        else:
            par.add_run(tok)


def hrule(doc: Document) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    pPr = p._p.get_or_add_pPr()
    b = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:color"), "C9CCD3")
    b.append(bottom)
    pPr.append(b)


def split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_sep(line: str) -> bool:
    return bool(re.fullmatch(r"\|[\s:\-\|]+\|", line.strip())) and "-" in line


def build_docx(md: str, out: Path) -> None:
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.9); sec.bottom_margin = Inches(0.9)
    sec.left_margin = Inches(0.95); sec.right_margin = Inches(0.95)

    st = doc.styles["Normal"]
    st.font.name = "Georgia"
    st.font.size = Pt(10.5)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.25

    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()

        if not s:
            i += 1
            continue

        if s.startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i]); i += 1
            i += 1
            p = doc.add_paragraph()
            r = p.add_run("\n".join(buf))
            r.font.name = "Consolas"; r.font.size = Pt(9)
            p.paragraph_format.left_indent = Inches(0.2)
            p.paragraph_format.space_after = Pt(8)
            continue

        if s.startswith("|") and i + 1 < len(lines) and is_sep(lines[i + 1]):
            header = split_row(s)
            aligns = ["right" if c.endswith(":") and not c.startswith(":")
                      else "left" for c in split_row(lines[i + 1])]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i])); i += 1
            t = doc.add_table(rows=1, cols=len(header))
            t.style = "Table Grid"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            for k, h in enumerate(header):
                cell = t.rows[0].cells[k]
                cell.text = ""
                add_runs(cell.paragraphs[0], h)
                for run in cell.paragraphs[0].runs:
                    run.bold = True
                    run.font.size = Pt(8.8)
                cell.paragraphs[0].paragraph_format.space_after = Pt(1)
            for row in rows:
                cells = t.add_row().cells
                for k, val in enumerate(row[:len(header)]):
                    cells[k].text = ""
                    add_runs(cells[k].paragraphs[0], val)
                    for run in cells[k].paragraphs[0].runs:
                        run.font.size = Pt(8.8)
                    cells[k].paragraphs[0].paragraph_format.space_after = Pt(1)
                    if aligns[k] == "right" and cells[k].paragraphs[0].runs:
                        cells[k].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            level, text = len(m.group(1)), m.group(2)
            if level == 1:
                p = doc.add_paragraph()
                add_runs(p, text)
                for r in p.runs:
                    r.bold = True; r.font.size = Pt(19)
                p.paragraph_format.space_after = Pt(10)
            else:
                h = doc.add_heading(level=0 if level == 2 else 1)
                add_runs(h, text)
                for r in h.runs:
                    r.font.color.rgb = RGBColor(0x16, 0x18, 0x1D)
                    r.font.size = Pt(13.5 if level == 2 else 11.5)
                    r.bold = True
                h.paragraph_format.space_before = Pt(16 if level == 2 else 11)
                h.paragraph_format.space_after = Pt(5)
            i += 1
            continue

        if s == "---":
            hrule(doc); i += 1; continue

        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip()); i += 1
            p = doc.add_paragraph()
            add_runs(p, " ".join(x for x in buf if x))
            p.paragraph_format.left_indent = Inches(0.3)
            p.paragraph_format.space_before = Pt(4)
            for r in p.runs:
                r.italic = True
            continue

        if re.match(r"^[-*]\s+", s):
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                txt = re.sub(r"^[-*]\s+", "", lines[i].strip())
                p = doc.add_paragraph(style="List Bullet")
                add_runs(p, txt)
                p.paragraph_format.space_after = Pt(2)
                i += 1
            continue

        if re.match(r"^\d+\.\s+", s):
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                txt = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                p = doc.add_paragraph(style="List Number")
                add_runs(p, txt)
                p.paragraph_format.space_after = Pt(2)
                i += 1
            continue

        buf = [s]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("#", "|", ">", "```", "---"))
                    or re.match(r"^[-*]\s+", nxt) or re.match(r"^\d+\.\s+", nxt)):
                break
            buf.append(nxt); i += 1
        p = doc.add_paragraph()
        add_runs(p, " ".join(buf))

    doc.save(out)


def main() -> int:
    md = SRC.read_text(encoding="utf-8")
    build_html(md, OUT / "FINAL_SUBMISSION.html")
    build_docx(md, OUT / "FINAL_SUBMISSION.docx")
    for f in ("FINAL_SUBMISSION.html", "FINAL_SUBMISSION.docx"):
        print(f"[written] outputs/{f}  {round((OUT / f).stat().st_size / 1024, 1)} KB")
    print("HTML: open in a browser, then Ctrl+P -> Save as PDF.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
