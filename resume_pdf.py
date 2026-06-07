#!/usr/bin/env python3
"""One-page two-column resume. Tight layout, all on letter."""

import os, re
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable

DARK = HexColor("#2D2D2D")
MED = HexColor("#555555")
DIV = HexColor("#CCCCCC")
M = 0.45 * inch  # margins
USABLE = letter[0] - 2 * M
LW = USABLE * 0.38
RW = USABLE * 0.59


def build_styles():
    return {
        "name": ParagraphStyle("N", fontName="Helvetica-Bold", fontSize=16, leading=19, textColor=DARK),
        "sub": ParagraphStyle("Sub", fontName="Helvetica", fontSize=8, leading=10, textColor=MED),
        "contact": ParagraphStyle("C", fontName="Helvetica", fontSize=7, leading=9, textColor=DARK),
        "sect": ParagraphStyle("SH", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=DARK),
        "body": ParagraphStyle("B", fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=DARK),
        "body_sm": ParagraphStyle("BS", fontName="Helvetica", fontSize=7, leading=9, textColor=DARK),
        "bullet": ParagraphStyle("BL", fontName="Helvetica", fontSize=7, leading=9, textColor=DARK, leftIndent=5, spaceAfter=0.5),
        "bullet_sm": ParagraphStyle("BLS", fontName="Helvetica", fontSize=7, leading=8.5, textColor=DARK, leftIndent=5, spaceAfter=0.5),
        "date": ParagraphStyle("D", fontName="Helvetica-Oblique", fontSize=7, leading=9, textColor=MED),
    }


def parse_resume(text):
    r = {"name": "", "subtitle": "", "contact": [], "summary": "", "skills": [],
         "languages": [], "certs": [], "exp": [], "edu": []}
    company = ""; job = None; section = None; collecting = False

    for line in text.strip().split("\n"):
        s = line.strip()
        if not s: collecting = False; continue
        if s.startswith("# ") and not s.startswith("## "):
            r["name"] = s.replace("# ", "").strip(); continue
        if s.startswith("**") and "@" in s:
            r["subtitle"] = s.replace("**", "").strip(); continue
        if s == "## Contact": section = "contact"; continue
        if s == "## Top Skills": section = "skills"; continue
        if s == "## Summary": section = "summary"; collecting = True; continue
        if s == "## Certifications": section = "certs"; continue
        if s == "## Experience": section = "exp"; continue
        if s == "## Education": section = "edu"; continue
        if s.startswith("## AI &") or s.startswith("## AI and"): section = None; continue
        if section == "contact" and s.startswith("- "):
            parts = s[2:].split(":", 1); val = (parts[1] if len(parts) > 1 else parts[0]).strip("*").strip()
            if val: r["contact"].append(val)
        elif section == "summary" and collecting:
            if s.startswith("- "): collecting = False
            else: r["summary"] += " " + s
        elif section == "skills" and s.startswith("- "):
            t = s[2:].strip()
            if t.startswith("**"):
                lt = t.replace("**Languages:**", "").replace("**", "").strip()
                if lt: r["languages"] = [x.strip() for x in lt.split(",")]
            else:
                sep = "|" if "|" in t else ","
                for p in t.split(sep):
                    p = p.strip()
                    if p: r["skills"].append(p)
        elif section == "certs" and s.startswith("- "):
            r["certs"].append(s[2:].strip())
        elif section == "exp":
            if s.startswith("### "): company = s[4:].strip(); continue
            if s.startswith("**") and s.endswith("**"):
                if job: r["exp"].append(job)
                job = {"title": s.strip("*"), "company": company or "", "dates": "", "loc": "", "bullets": []}
            elif job:
                if s.startswith("*"):
                    m = re.match(r'\*(.*?)\*(.*)', s)
                    if m:
                        job["dates"] = m.group(1).strip()
                        rest = m.group(2).strip()
                        if "|" in rest: job["loc"] = rest.split("|", 1)[1].strip()
                        elif rest: job["loc"] = rest.strip("|").strip()
                elif s.startswith("- "):
                    job["bullets"].append(s[2:].strip())
        elif section == "edu" and s.startswith("- "):
            t = s[2:].strip(); school = t; degree = ""; years = ""
            for sep in [" \u2014 ", " - ", " -- "]:
                if sep in t:
                    parts = t.split(sep, 1)
                    school = parts[0].strip("*").strip()
                    degree = parts[1].strip("*").strip()
                    break
            m = re.search(r'\((\d{4}.*?\d{4})\)', t)
            if m: years = m.group(1)
            r["edu"].append({"school": school, "degree": degree, "years": years})
    if job: r["exp"].append(job)
    r["summary"] = r["summary"].strip()
    return r


def generate_pdf(path, text):
    r = parse_resume(text)
    st = build_styles()

    doc = SimpleDocTemplate(path, pagesize=letter, leftMargin=M, rightMargin=M,
                            topMargin=0.3*inch, bottomMargin=0.3*inch)
    story = []

    # Header — tight
    story.append(Paragraph(r["name"], st["name"]))
    if r.get("subtitle"): story.append(Paragraph(r["subtitle"], st["sub"]))
    story += [Spacer(1, 2), HRFlowable(width="100%", thickness=0.5, color=DIV, spaceAfter=3, spaceBefore=1)]
    if r.get("contact"): story.append(Paragraph(" | ".join(r["contact"][:5]), st["contact"]))
    story.append(Spacer(1, 5))

    # Left column
    left = []
    if r.get("summary"):
        left += [Paragraph("SUMMARY", st["sect"]), Spacer(1, 2),
                 Paragraph(r["summary"], st["body_sm"]), Spacer(1, 6)]
    if r.get("skills"):
        left += [Paragraph("SKILLS", st["sect"]), Spacer(1, 2),
                 Paragraph(", ".join(r["skills"]) + ".", st["body_sm"]), Spacer(1, 5)]
    if r.get("languages"):
        left += [Paragraph("LANGUAGES", st["sect"]), Spacer(1, 2)]
        for lang in r["languages"]: left += [Paragraph(f"\u2022 {lang}", st["bullet_sm"])]
        left += [Spacer(1, 5)]
    if r.get("edu"):
        left += [Paragraph("EDUCATION", st["sect"]), Spacer(1, 2)]
        for e in r["edu"]:
            if e.get("school"): left += [Paragraph(f"<b>{e['school']}</b>", st["body_sm"])]
            if e.get("degree"): left += [Paragraph(e["degree"], st["body_sm"])]
            if e.get("years"): left += [Paragraph(e["years"], st["date"])]
            left += [Spacer(1, 3)]
    if r.get("certs"):
        left += [Paragraph("CERTIFICATIONS", st["sect"]), Spacer(1, 2)]
        for c in r["certs"]: left += [Paragraph(f"\u2022 {c}", st["bullet_sm"])]

    # Right column
    right = [Paragraph("EXPERIENCE", st["sect"]), Spacer(1, 2)]
    for job in r.get("exp", []):
        parts = []
        if job.get("title"): parts.append(f"<b>{job['title']}</b>")
        if job.get("company"): parts.append(f"<i>{job['company']}</i>")
        if parts: right += [Paragraph(" \u2014 ".join(parts), st["body"])]
        dl = []
        if job.get("dates"): dl.append(f"<i>{job['dates']}</i>")
        if job.get("loc"): dl.append(f"<i>{job['loc']}</i>")
        if dl: right += [Paragraph(" \u2014 ".join(dl), st["date"])]
        right += [Spacer(1, 1)]
        for b in job.get("bullets", []): right += [Paragraph(f"\u2022 {b}", st["bullet"])]
        right += [Spacer(1, 5)]

    tbl = Table([[left, right]], colWidths=[LW, RW])
    tbl.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (0, -1), 0),
        ('RIGHTPADDING', (1, 0), (1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('LINEBEFORE', (1, 0), (1, -1), 1, DIV),
        ('LEFTPADDING', (1, 0), (1, -1), 8),
    ]))
    story.append(tbl)
    doc.build(story)
    return path


if __name__ == "__main__":
    import sys
    text = open(sys.argv[1]).read()
    out = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1].replace(".md", ".pdf")
    generate_pdf(out, text)
    print(f"✅ PDF: {out}")