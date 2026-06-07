#!/usr/bin/env python3
"""Generate a clean two-column resume PDF using fpdf2."""

import os, re
from fpdf import FPDF


def clean_text(s):
    """Strip non-latin-1 chars for fpdf2 core fonts."""
    result = []
    for ch in s:
        try:
            ch.encode('latin-1')
            result.append(ch)
        except UnicodeEncodeError:
            if ch == '\u2013': result.append('-')
            elif ch == '\u2014': result.append('--')
            elif ch == '\u2019': result.append("'")
            elif ch == '\u201c' or ch == '\u201d': result.append('"')
            elif ch == '\u2022': result.append('-')
            else: result.append(' ')
    return ''.join(result)


def parse_resume(text):
    r = {"name": "", "subtitle": "", "contact": [], "summary": "", "skills": [],
         "languages": [], "certs": [], "exp": [], "edu": []}
    lines = text.strip().split("\n")
    section = job = collecting = None
    company = ""

    for line in lines:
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
        if s.startswith("## AI &") or s.startswith("## AI and "): section = None; continue

        if section == "contact" and s.startswith("- "):
            parts = s[2:].split(":", 1)
            val = parts[1].strip() if len(parts) > 1 else parts[0].strip()
            if val: r["contact"].append(val.strip("*"))
        elif section == "summary" and collecting:
            if s.startswith("- "): collecting = False
            else: r["summary"] += " " + s
        elif section == "skills":
            if s.startswith("- "):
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
            if s.startswith("### "):
                company = s.replace("### ", "").strip(); continue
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
            t = s[2:].strip()
            school, degree = t, ""
            sep = '\u2014' if '\u2014' in t else ('\u2013' if '\u2013' in t else ('--' if '--' in t else None))
            if sep:
                parts = t.split(sep, 1)
                school = parts[0].strip().strip('*').strip()
                degree = parts[1].strip().strip('*').strip()
            m = re.search(r'\((\d{4}.*?\d{4})\)', t)
            years = m.group(1) if m else ""
            r["edu"].append({"school": school, "degree": degree, "years": years})

    if job: r["exp"].append(job)
    r["summary"] = r["summary"].strip()
    return r


def generate_pdf(output_path, text):
    r = parse_resume(text)

    pdf = FPDF("P", "mm", "Letter")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()

    ml = 12
    usable = 210 - 2 * ml
    gap = 2
    lw = usable * 0.38
    rw = usable * 0.59
    x_left = ml
    x_right = ml + lw + gap
    div_x = x_right - gap / 2

    y = 30
    y_r = 30

    def do_sect(x, w, txt):
        nonlocal y, y_r
        yy = y if x == x_left else y_r
        pdf.set_xy(x, yy); pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(w, 5, txt.upper(), new_x="RIGHT", new_y="TOP")
        ny = pdf.get_y() + 1
        if x == x_left: y = ny
        else: y_r = ny

    def do_body(x, w, txt, sz=8, b=False, i=False):
        nonlocal y, y_r
        yy = y if x == x_left else y_r
        st = ("B" if b else "") + ("I" if i else "")
        pdf.set_xy(x, yy); pdf.set_font("Helvetica", st, sz)
        pdf.set_text_color(40, 40, 40)
        pdf.multi_cell(w, 4, clean_text(txt), new_x="RIGHT", new_y="TOP")
        ny = pdf.get_y()
        if x == x_left: y = ny
        else: y_r = ny

    def do_italic(x, w, txt, sz=7):
        nonlocal y, y_r
        yy = y if x == x_left else y_r
        pdf.set_xy(x, yy); pdf.set_font("Helvetica", "I", sz)
        pdf.set_text_color(100, 100, 100)
        pdf.multi_cell(w, 4, clean_text(txt), new_x="RIGHT", new_y="TOP")
        ny = pdf.get_y()
        if x == x_left: y = ny
        else: y_r = ny
        pdf.set_text_color(40, 40, 40)

    def do_bullet(x, w, txt, sz=8):
        nonlocal y, y_r
        yy = y if x == x_left else y_r
        pdf.set_xy(x, yy); pdf.set_font("Helvetica", "", sz)
        pdf.set_text_color(40, 40, 40)
        pdf.cell(3, 4, "-")
        pdf.multi_cell(w - 3, 4, clean_text(txt), new_x="RIGHT", new_y="TOP")
        ny = pdf.get_y()
        if x == x_left: y = ny
        else: y_r = ny

    # HEADER
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(0, 0, 0)
    pdf.set_xy(ml, 10)
    pdf.cell(usable, 7, clean_text(r["name"]), new_x="LMARGIN", new_y="NEXT")

    if r.get("subtitle"):
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(usable, 5, clean_text(r["subtitle"]), new_x="LMARGIN", new_y="NEXT")

    pdf.set_draw_color(200, 200, 200)
    pdf.line(ml, pdf.get_y(), ml + usable, pdf.get_y())

    if r.get("contact"):
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(usable, 5, clean_text("  |  ".join(r["contact"][:5])), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)
    pdf.set_draw_color(200, 200, 200)
    pdf.line(div_x, 30, div_x, 270)
    pdf.set_text_color(40, 40, 40)

    # ─── LEFT ───
    if r.get("summary"):
        do_sect(x_left, lw, "Summary")
        do_body(x_left, lw, r["summary"])
        y += 3

    if r.get("skills"):
        do_sect(x_left, lw, "Skills")
        do_body(x_left, lw, ", ".join(r["skills"]) + ".")
        y += 3

    if r.get("languages"):
        do_sect(x_left, lw, "Languages")
        for lang in r["languages"]:
            do_bullet(x_left, lw, lang)
        y += 2

    if r.get("edu"):
        do_sect(x_left, lw, "Education")
        for edu in r["edu"]:
            if edu.get("school"): do_body(x_left, lw, edu["school"], b=True)
            if edu.get("degree"): do_body(x_left, lw, edu["degree"])
            if edu.get("years"): do_italic(x_left, lw, edu["years"])
            y += 2

    if r.get("certs"):
        do_sect(x_left, lw, "Certifications")
        for c in r["certs"]:
            do_bullet(x_left, lw, c)

    # ─── RIGHT ───
    do_sect(x_right, rw, "Experience")

    for job in r.get("exp", []):
        parts = []
        if job.get("title"): parts.append(job["title"])
        if job.get("company"): parts.append(job["company"])
        if parts:
            do_body(x_right, rw, " -- ".join(parts), b=True)
        dl = []
        if job.get("dates"): dl.append(job["dates"])
        if job.get("loc"): dl.append(job["loc"])
        if dl:
            do_italic(x_right, rw, " -- ".join(dl))
        for b in job.get("bullets", []):
            do_bullet(x_right, rw, b)
        y_r += 2

    pdf.output(output_path)
    return output_path


if __name__ == "__main__":
    import sys
    text = open(sys.argv[1]).read()
    out = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1].replace(".md", ".pdf")
    generate_pdf(out, text)
    print(f"✅ PDF: {out}")