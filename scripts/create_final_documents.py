# ruff: noqa: E501
"""Create synchronized final DOCX and PDF handover documents from Markdown sources."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT_DOCX = ROOT / "output" / "documents"
OUT_PDF = ROOT / "output" / "pdf"
DATE = "2026-10-21"
NAVY = "102C44"
TEAL = "00A7A0"
PURPLE = "6A5ACD"

SPECS = {
    f"INT-AI-01_Final_Technical_Report_{DATE}": ["technical-report.md"],
    f"INT-AI-01_Evaluation_Report_{DATE}": ["evaluation-report.md", "evaluation-explanation.md"],
    f"INT-AI-01_Security_Test_Report_{DATE}": ["security-test-report.md", "security-considerations.md"],
    f"INT-AI-01_Automated_Test_Report_{DATE}": ["test-report.md", "requirements-traceability-matrix.md"],
    f"INT-AI-01_Installation_and_Developer_Guide_{DATE}": ["installation-guide.md", "developer-guide.md", "docker-delivery.md"],
    f"INT-AI-01_User_and_Administrator_Guide_{DATE}": ["user-guide.md", "administrator-guide.md", "api-guide.md"],
    f"INT-AI-01_START-HERE_{DATE}": ["final-completion-report.md", "final-demonstration-guide.md", "final-acceptance-checklist.md"],
}


def read_sources(names: list[str]) -> str:
    return "\n\n".join((DOCS / name).read_text(encoding="utf-8") for name in names)


def clean_inline(text: str) -> str:
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    return text.strip()


def shade(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def add_docx(name: str, markdown: str) -> Path:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.top_margin = sec.bottom_margin = Inches(0.75)
    sec.left_margin = sec.right_margin = Inches(0.8)
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Aptos", Pt(10.5)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    for style_name, size in (("Title", 28), ("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 11)):
        style = doc.styles[style_name]
        style.font.name, style.font.size = "Aptos Display", Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)

    title = clean_inline(markdown.splitlines()[0].lstrip("# "))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.space_before = Pt(100)
    r = p.add_run("APTWatch\n")
    r.bold, r.font.size, r.font.color.rgb = True, Pt(14), RGBColor.from_string(TEAL)
    r = p.add_run(title)
    r.bold, r.font.size, r.font.color.rgb = True, Pt(27), RGBColor.from_string(NAVY)
    p = doc.add_paragraph("INT-AI-01 | Prepared by Lana Saad\nSupervisor: Dr. Almuthanna Alageel\nOctober 21, 2026\nConfidential - Internal Use")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()

    lines = markdown.splitlines()[1:]
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("| ---"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[\s:|-]+\|$", lines[i]):
                    rows.append([clean_inline(x) for x in lines[i].strip("|").split("|")])
                i += 1
            if rows:
                table = doc.add_table(rows=len(rows), cols=max(len(x) for x in rows))
                table.style = "Table Grid"
                for ri, row in enumerate(rows):
                    for ci, value in enumerate(row):
                        cell = table.cell(ri, ci)
                        cell.text = value
                        if ri == 0:
                            shade(cell, NAVY)
                            for run in cell.paragraphs[0].runs:
                                run.font.color.rgb = RGBColor(255, 255, 255)
                                run.bold = True
                        elif ri % 2 == 0:
                            shade(cell, "EEF4F7")
            continue
        if line.startswith("### "):
            doc.add_heading(clean_inline(line[4:]), level=3)
        elif line.startswith("## "):
            doc.add_heading(clean_inline(line[3:]), level=1)
        elif line.startswith("# "):
            doc.add_page_break()
            doc.add_heading(clean_inline(line[2:]), level=1)
        elif line.startswith("- "):
            doc.add_paragraph(clean_inline(line[2:]), style="List Bullet")
        elif re.match(r"^\d+\. ", line):
            doc.add_paragraph(clean_inline(re.sub(r"^\d+\. ", "", line)), style="List Number")
        elif line.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            p = doc.add_paragraph("\n".join(code))
            p.style = doc.styles["Normal"]
            for run in p.runs:
                run.font.name, run.font.size = "Consolas", Pt(8.5)
        else:
            doc.add_paragraph(clean_inline(line))
        i += 1

    footer = doc.sections[0].footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("INT-AI-01 | Confidential - Internal Use")
    path = OUT_DOCX / f"{name}.docx"
    doc.save(path)
    return path


def add_pdf(name: str, markdown: str) -> Path:
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Cover", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=25, leading=31, textColor=colors.HexColor(f"#{NAVY}"), alignment=TA_CENTER, spaceAfter=24))
    styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=colors.HexColor(f"#{NAVY}"), spaceBefore=12, spaceAfter=8))
    styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=colors.black, spaceBefore=10, spaceAfter=6))
    styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=colors.black, spaceAfter=7))
    path = OUT_PDF / f"{name}.pdf"
    story = [Spacer(1, 1.4 * inch), Paragraph("APTWatch", styles["H1x"]), Paragraph(clean_inline(markdown.splitlines()[0].lstrip("# ")), styles["Cover"]), Paragraph("INT-AI-01 | Prepared by Lana Saad<br/>Supervisor: Dr. Almuthanna Alageel<br/>October 21, 2026<br/>Confidential - Internal Use", ParagraphStyle(name="Meta", parent=styles["Bodyx"], alignment=TA_CENTER)), PageBreak()]
    lines = markdown.splitlines()[1:]
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("| ---"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[\s:|-]+\|$", lines[i]):
                    rows.append([Paragraph(clean_inline(x), styles["Bodyx"]) for x in lines[i].strip("|").split("|")])
                i += 1
            if rows:
                width = 7.0 * inch / max(len(x) for x in rows)
                table = Table(rows, colWidths=[width] * max(len(x) for x in rows), repeatRows=1)
                table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{NAVY}")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D9D9D9")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
                story += [table, Spacer(1, 8)]
            continue
        if line.startswith("# "):
            story += [PageBreak(), Paragraph(clean_inline(line[2:]), styles["H1x"])]
        elif line.startswith("## "):
            story.append(Paragraph(clean_inline(line[3:]), styles["H1x"]))
        elif line.startswith("### "):
            story.append(Paragraph(clean_inline(line[4:]), styles["H2x"]))
        elif line.startswith("- "):
            story.append(Paragraph("- " + clean_inline(line[2:]), styles["Bodyx"]))
        elif line.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            story.append(Paragraph("<br/>".join(clean_inline(x) for x in code), ParagraphStyle(name=f"Code{i}", parent=styles["Bodyx"], fontName="Courier", fontSize=7.5, leading=10, backColor=colors.HexColor("#F2F5F7"), leftIndent=6, rightIndent=6)))
        else:
            story.append(Paragraph(clean_inline(line), styles["Bodyx"]))
        i += 1

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#5B6570"))
        canvas.drawString(0.75 * inch, 0.45 * inch, "INT-AI-01 | Confidential - Internal Use")
        canvas.drawRightString(7.75 * inch, 0.45 * inch, f"Page {doc.page}")
        canvas.restoreState()

    SimpleDocTemplate(str(path), pagesize=letter, rightMargin=0.7 * inch, leftMargin=0.7 * inch, topMargin=0.65 * inch, bottomMargin=0.65 * inch, title=name, author="Lana Saad").build(story, onFirstPage=footer, onLaterPages=footer)
    return path


def main() -> None:
    OUT_DOCX.mkdir(parents=True, exist_ok=True)
    OUT_PDF.mkdir(parents=True, exist_ok=True)
    for name, sources in SPECS.items():
        markdown = read_sources(sources)
        print(add_docx(name, markdown))
        print(add_pdf(name, markdown))


if __name__ == "__main__":
    main()
