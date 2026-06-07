#!/usr/bin/env python3
"""
Generate a well-formatted resume PDF matching the original LinkedIn-style template.
Two-column layout with vertical divider, clean professional typography.
"""

import os, re, traceback
from pathlib import Path
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable

# Colors
DARK = HexColor("#2D2D2D")
MED = HexColor("#555555")
LIGHT = HexColor("#999999")
DIV = HexColor("#CCCCCC")

MARGIN_LR = 0.6 * inch
MARGIN_TB = 0.45 * inch
USABLE_W = letter[0] - 2 * MARGIN_LR
LEFT_W = USABLE_W * 0.38
RIGHT_W = USABLE_W * 0.59
GAP = USABLE_W * 0.03


def build_styles():
    return {
        "name": ParagraphStyle("N", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=DARK, alignment=TA_LEFT),
        "subtitle": ParagraphStyle("Sub", fontName="Helvetica", fontSize=10.5, leading=13.5, textColor=MED),
        "contact": ParagraphStyle("C", fontName="Helvetica", fontSize=8.5, leading=11, textColor=DARK),
        "section_header": ParagraphStyle("SH", fontName="Helvetica-Bold", fontSize=9.5, leading=12, textColor=DARK),
        "body": ParagraphStyle("B", fontName="Helvetica", fontSize=9, leading=12, textColor=DARK),
        "body_bold": ParagraphStyle("BB", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=DARK),
        "bullet": ParagraphStyle("BL", fontName="Helvetica", fontSize=8.5, leading=11.5, textColor=DARK, leftIndent=6, spaceAfter=1.5),
        "date": ParagraphStyle("D", fontName="Helvetica-Oblique", fontSize=8.5, leading=11, textColor=MED),
        "body_small": ParagraphStyle("BS", fontName="Helvetica", fontSize=8.5, leading=11, textColor=DARK),
        "bullet_small": ParagraphStyle("BLS", fontName="Helvetica", fontSize=8.5, leading=10.5, textColor=DARK, leftIndent=6, spaceAfter=1),
    }


def parse_resume(text: str) -> dict:
    """Parse the tailored markdown resume into a clean dict."""
    r = {
        "name": "",
        "subtitle": "",
        "contact": [],
        "summary": "",
        "skills": [],
        "languages": [],
        "certifications": [],
        "achievements": [],
        "experience": [],
        "education": [],
    }
    current_company = ""

    lines = text.strip().split("\n")
    current_company = ""
    section = None
    job = None
    collecting_summary = False

    for line in lines:
        s = line.strip()
        if not s:
            collecting_summary = False
            continue

        # Name
        if s.startswith("# ") and not s.startswith("## "):
            r["name"] = s.replace("# ", "").strip()
            continue

        # Subtitle: bold text with @
        if s.startswith("**") and "@" in s:
            r["subtitle"] = s.replace("**", "").strip()
            continue

        # Sections
        if s == "## Contact":
            section = "contact"; continue
        if s == "## Top Skills":
            section = "skills"; continue
        if s == "## Summary":
            section = "summary"; collecting_summary = True; continue
        if s == "## Key Achievements":
            section = "achievements"; continue
        if s == "## Certifications":
            section = "certifications"; continue
        if s == "## Experience":
            section = "experience"; continue
        if s == "## Education":
            section = "education"; continue
        if s.startswith("## AI &") or s.startswith("## AI and "):
            section = None; continue

        if section == "contact" and s.startswith("- "):
            parts = s[2:].split(":", 1)
            val = parts[1].strip() if len(parts) > 1 else parts[0].strip()
            val = val.strip("*")
            if val:
                r["contact"].append(val)

        elif section == "summary" and collecting_summary:
            if s.startswith("- "):
                collecting_summary = False
            else:
                r["summary"] += " " + s

        elif section == "skills":
            if s.startswith("- "):
                t = s[2:].strip()
                if t.startswith("**"):
                    # Language line
                    lang_text = t.replace("**Languages:**", "").replace("**", "").strip()
                    if lang_text:
                        r["languages"] = [x.strip() for x in lang_text.split(",")]
                else:
                    # Split pipe-separated OR comma-separated skills
                    if "|" in t:
                        for part in t.split("|"):
                            p = part.strip()
                            if p:
                                r["skills"].append(p)
                    else:
                        # Comma-separated
                        for part in t.split(","):
                            p = part.strip()
                            if p:
                                r["skills"].append(p)

        elif section == "certifications" and s.startswith("- "):
            r["certifications"].append(s[2:].strip())

        elif section == "achievements" and s.startswith("- "):
            r["achievements"].append(s[2:].strip())

        elif section == "experience":
            # Company name (### line)
            if s.startswith("### "):
                if job:
                    # If we have a pending job without a company, set it
                    # but this usually means we finished a group
                    pass
                current_company = s.replace("### ", "").strip()
                continue
            # Bold job title
            if s.startswith("**") and s.endswith("**"):
                if job:
                    r["experience"].append(job)
                job = {"title": s.strip("*"), "company": current_company or "", "dates": "", "location": "", "bullets": []}
            elif job:
                # Italic date line (may have trailing content after closing *)
                if s.startswith("*"):
                    # Extract italic part (between * and *)
                    m = re.match(r'\*(.*?)\*(.*)', s)
                    if m:
                        date_text = m.group(1).strip()
                        rest = m.group(2).strip()
                        if "|" in rest:
                            loc = rest.split("|", 1)[1].strip()
                            job["location"] = loc
                        elif rest:
                            job["location"] = rest.strip("|").strip()
                        job["dates"] = date_text
                    else:
                        date_text = s.strip("*").strip()
                        if "|" in date_text:
                            parts = date_text.split("|", 1)
                            job["dates"] = parts[0].strip()
                            job["location"] = parts[1].strip()
                        else:
                            job["dates"] = date_text
                elif s.startswith("- "):
                    job["bullets"].append(s[2:].strip())
                elif job and not job["company"] and s and not s.startswith("*") and not s.startswith("-"):
                    job["company"] = s

        elif section == "education" and s.startswith("- "):
            t = s[2:].strip()
            school = t
            degree = ""
            years = ""
            if " — " in t:
                parts = t.split(" — ", 1)
                school = parts[0].strip().strip("*").strip()
                degree = parts[1].strip().strip("*").strip()
            m = re.search(r'\*?\((\d{4}.*?\d{4})\)\*?', t)
            if m:
                years = m.group(1)
            if not degree and " — " not in t:
                pass
            r["education"].append({"school": school, "degree": degree, "years": years})

    if job:
        r["experience"].append(job)

    r["summary"] = r["summary"].strip()
    return r


def generate_pdf(output_path: str, text: str):
    """Generate a professional two-column resume PDF."""
    r = parse_resume(text)
    styles = build_styles()

    doc = SimpleDocTemplate(
        output_path, pagesize=letter,
        leftMargin=MARGIN_LR, rightMargin=MARGIN_LR,
        topMargin=MARGIN_TB, bottomMargin=MARGIN_TB,
    )

    story = []

    # ─── HEADER ───
    story.append(Paragraph(r["name"], styles["name"]))
    if r.get("subtitle"):
        story.append(Paragraph(r["subtitle"], styles["subtitle"]))
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=0.5, color=DIV, spaceAfter=6, spaceBefore=2))
    if r.get("contact"):
        ctext = "  |  ".join(r["contact"][:5])
        story.append(Paragraph(ctext, styles["contact"]))
    story.append(Spacer(1, 10))

    # ─── BUILD COLUMNS ───
    left = []
    right = []

    # LEFT: Summary, Skills, Languages, Education, Certifications
    if r.get("summary"):
        left.append(Paragraph("SUMMARY", styles["section_header"]))
        left.append(Spacer(1, 3))
        left.append(Paragraph(r["summary"], styles["body_small"]))
        left.append(Spacer(1, 12))

    if r.get("skills"):
        left.append(Paragraph("SKILLS", styles["section_header"]))
        left.append(Spacer(1, 3))
        # Comma-separated flowing text
        skills_text = ", ".join(r["skills"])
        left.append(Paragraph(skills_text + ".", styles["body_small"]))
        left.append(Spacer(1, 10))

    if r.get("languages"):
        left.append(Paragraph("LANGUAGES", styles["section_header"]))
        left.append(Spacer(1, 3))
        for lang in r["languages"]:
            left.append(Paragraph(f"• {lang}", styles["bullet_small"]))
        left.append(Spacer(1, 10))

    if r.get("education"):
        left.append(Paragraph("EDUCATION", styles["section_header"]))
        left.append(Spacer(1, 3))
        for edu in r["education"]:
            school = edu.get("school", "")
            degree = edu.get("degree", "")
            years = edu.get("years", "")
            if school:
                left.append(Paragraph(f"<b>{school}</b>", styles["body_small"]))
            if degree:
                left.append(Paragraph(degree, styles["body_small"]))
            if years:
                left.append(Paragraph(years, styles["date"]))
            left.append(Spacer(1, 5))

    if r.get("certifications"):
        left.append(Paragraph("CERTIFICATIONS", styles["section_header"]))
        left.append(Spacer(1, 3))
        for cert in r["certifications"]:
            left.append(Paragraph(f"• {cert}", styles["bullet_small"]))

    # RIGHT: Key Achievements, Experience
    if r.get("achievements"):
        right.append(Paragraph("KEY ACHIEVEMENTS", styles["section_header"]))
        right.append(Spacer(1, 3))
        for ach in r["achievements"]:
            right.append(Paragraph(f"• {ach}", styles["bullet"]))
        right.append(Spacer(1, 10))

    right.append(Paragraph("EXPERIENCE", styles["section_header"]))
    right.append(Spacer(1, 3))
    for job in r.get("experience", []):
        title = job.get("title", "")
        company = job.get("company", "")
        dates = job.get("dates", "")
        loc = job.get("location", "")

        title_parts = []
        if title:
            title_parts.append(f"<b>{title}</b>")
        if company:
            title_parts.append(f"<i>{company}</i>")
        title_html = " — ".join(title_parts) if title_parts else ""
        if title_html:
            right.append(Paragraph(title_html, styles["body"]))

        if dates or loc:
            meta = []
            if dates:
                meta.append(f"<i>{dates}</i>")
            if loc:
                meta.append(f"<i>{loc}</i>")
            right.append(Paragraph(" — ".join(meta), styles["date"]))

        right.append(Spacer(1, 2))
        for b in job.get("bullets", []):
            right.append(Paragraph(f"• {b}", styles["bullet"]))
        right.append(Spacer(1, 8))

    # ─── TWO-COLUMN TABLE ───
    max_items = max(len(left), len(right))
    while len(left) < max_items:
        left.append(Spacer(1, 4))
    while len(right) < max_items:
        right.append(Spacer(1, 4))

    rows = []
    for i in range(max_items):
        rows.append([left[i], right[i]])

    tbl = Table(rows, colWidths=[LEFT_W, RIGHT_W])
    tbl.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (0, -1), 0),
        ('RIGHTPADDING', (1, 0), (1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        # Vertical divider: line before right column
        ('LINEBEFORE', (1, 0), (1, -1), 1, DIV),
        ('LEFTPADDING', (1, 0), (1, -1), 10),
    ]))

    story.append(tbl)
    doc.build(story)
    return output_path


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        md_path = sys.argv[1]
        text = open(md_path).read()
        out = sys.argv[2] if len(sys.argv) > 2 else md_path.replace(".md", ".pdf")
        generate_pdf(out, text)
        print(f"✅ PDF: {out}")
    else:
        print("Usage: python resume_pdf.py <input.md> [output.pdf]")