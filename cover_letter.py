#!/usr/bin/env python3
"""
cover_letter.py — Generate a professional cover letter PDF alongside tailored resumes.
=====================================================================================
Output: output/cover_<timestamp>_<job_id>.pdf (formatted one-page letter)
"""

import json, os, re, sys, urllib.request
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.enums import TA_LEFT, TA_JUSTIFY

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"
RESUME_PATH = BASE_DIR / "resume.md"

DARK = HexColor("#2D2D2D")
MED = HexColor("#666666")
ACCENT = HexColor("#1A5C8A")
DIV = HexColor("#CCCCCC")
M = 0.75 * inch
USABLE = letter[0] - 2 * M

auth_paths = [
    Path.home() / ".config/resume-tailor/auth.json",
    Path.home() / ".local/share/opencode/auth.json",
]
def _load_api_key():
    for p in auth_paths:
        if p.exists():
            try:
                return json.loads(p.read_text())["openrouter"]["key"]
            except (KeyError, json.JSONDecodeError):
                continue
    env_key = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if env_key:
        return env_key
    raise RuntimeError("No API key found")

API_KEY = _load_api_key()
MODEL = "deepseek/deepseek-v4-flash"
RESUME_TEXT = open(RESUME_PATH).read()
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    with open(LOGS_DIR / "cover_letter.log", "a") as f:
        f.write(f"[{ts}] {msg}\n")
    print(f"[{ts}] {msg}", file=sys.stderr)


def call_llm(messages, system=""):
    payload = {
        "model": MODEL,
        "messages": ([{"role": "system", "content": system}] if system else []) + messages,
        "max_tokens": 2048,
        "temperature": 0.4,
    }
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=data,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"]


def parse_resume_contact(text):
    """Extract name, contact info, subtitle from resume markdown."""
    name = ""
    subtitle = ""
    contact = []
    for line in text.strip().split("\n"):
        s = line.strip()
        if s.startswith("# ") and not s.startswith("## "):
            name = s.replace("# ", "").strip()
        if s.startswith("**") and "@" in s:
            subtitle = s.replace("**", "").strip()
        if s == "## Contact":
            continue
        if s.startswith("- ") and any(x in s.lower() for x in ["email:", "linkedin:", "portfolio:", "calendly"]):
            contact.append(s[2:].strip())
    return name, subtitle, contact


def build_cover_letter_text(job_title, company, job_url, job_desc, output_prefix):
    """Generate cover letter text via LLM. Returns (text, safe_prefix)."""
    safe_prefix = output_prefix or re.sub(r"[^a-zA-Z0-9]", "_", (job_url.split("/")[-1] or job_url)[:30])[:50]

    system = """You are an expert cover letter writer. Write concise, confident cover letters.

RULES:
- NEVER fabricate experience. Reference real resume achievements only.
- 3-4 paragraphs max (250-350 words). Professional but human.
- Address generically ("Dear Hiring Manager").
- Include specific real achievements that match the job requirements.
- End with a call to action.
- Output ONLY the letter body text — no salutation, no signature, no subject."""

    user = f"""## TARGET
Title: {job_title or "Position"}
Company: {company or "Company"}
URL: {job_url}

## JOB DESCRIPTION
{job_desc[:4000]}

## RESUME
{RESUME_TEXT}

Write a concise cover letter. Reference specific resume achievements."""

    body = call_llm([{"role": "user", "content": user}], system).strip()
    return body, safe_prefix


def generate_cover_letter_pdf(path, name, subtitle, contact, company, job_title, body_text):
    """Generate a professional one-page cover letter PDF."""
    st_name = ParagraphStyle("N", fontName="Helvetica-Bold", fontSize=16, leading=19, textColor=DARK)
    st_subtitle = ParagraphStyle("Sub", fontName="Helvetica", fontSize=8.5, leading=11, textColor=MED)
    st_contact = ParagraphStyle("C", fontName="Helvetica", fontSize=7.5, leading=10, textColor=DARK)
    st_date = ParagraphStyle("D", fontName="Helvetica", fontSize=8.5, leading=11, textColor=MED)
    st_addr = ParagraphStyle("A", fontName="Helvetica", fontSize=8.5, leading=11, textColor=DARK)
    st_greeting = ParagraphStyle("G", fontName="Helvetica", fontSize=9, leading=13, textColor=DARK, spaceBefore=8, spaceAfter=4)
    st_body = ParagraphStyle("B", fontName="Helvetica", fontSize=9, leading=13.5, textColor=DARK, alignment=TA_JUSTIFY, spaceAfter=6)
    st_closing = ParagraphStyle("CL", fontName="Helvetica", fontSize=9, leading=13, textColor=DARK, spaceBefore=8)
    st_sig = ParagraphStyle("SG", fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=DARK, spaceBefore=16)

    doc = SimpleDocTemplate(path, pagesize=letter,
                            leftMargin=M, rightMargin=M,
                            topMargin=0.6*inch, bottomMargin=0.6*inch)

    story = []
    # Header
    story.append(Paragraph(name, st_name))
    if subtitle:
        story.append(Paragraph(subtitle, st_subtitle))
    story.append(Spacer(1, 2))
    story.append(HRFlowable(width="100%", thickness=0.5, color=DIV, spaceAfter=4, spaceBefore=1))
    contact_line = " | ".join(contact[:4])
    if contact_line:
        story.append(Paragraph(contact_line, st_contact))
    story.append(Spacer(1, 18))

    # Date + Address block
    today = datetime.now().strftime("%B %d, %Y")
    story.append(Paragraph(today, st_date))
    story.append(Spacer(1, 10))
    if company:
        story.append(Paragraph("Hiring Manager", st_addr))
        story.append(Paragraph(company, st_addr))
        story.append(Spacer(1, 14))

    # Salutation
    story.append(Paragraph("Dear Hiring Manager,", st_greeting))
    story.append(Spacer(1, 4))

    # Body paragraphs
    paragraphs = [p.strip() for p in body_text.split("\n\n") if p.strip()]
    for p in paragraphs:
        story.append(Paragraph(p, st_body))

    # Closing
    story.append(Spacer(1, 8))
    story.append(Paragraph("Sincerely,", st_closing))
    story.append(Spacer(1, 4))
    story.append(Paragraph(name, st_sig))

    doc.build(story)
    return path


def generate_cover_letter(job_title: str, company: str, job_url: str, job_desc: str, output_prefix: str = "") -> str:
    """Generate a cover letter PDF. Returns path to the PDF."""
    name, subtitle, contact = parse_resume_contact(RESUME_TEXT)

    body, safe_prefix = build_cover_letter_text(job_title, company, job_url, job_desc, output_prefix)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_name = f"cover_{ts}_{safe_prefix}.pdf"
    pdf_path = str(OUTPUT_DIR / pdf_name)

    generate_cover_letter_pdf(
        pdf_path,
        name=name,
        subtitle=subtitle,
        contact=contact,
        company=company,
        job_title=job_title,
        body_text=body,
    )

    # Also save the raw text alongside
    txt_path = pdf_path.replace(".pdf", ".txt")
    with open(txt_path, "w") as f:
        f.write(f"Cover Letter: {job_title} @ {company}\n")
        f.write(f"URL: {job_url}\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Dear Hiring Manager,\n\n{body}\n\nSincerely,\n{name}\n")

    return pdf_path


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate cover letter PDF")
    parser.add_argument("--url", required=True, help="Job URL")
    parser.add_argument("--company", required=True, help="Company name")
    parser.add_argument("--title", required=True, help="Job title")
    parser.add_argument("--desc", required=True, help="Job description")
    parser.add_argument("--prefix", default="", help="Output filename prefix")
    parser.add_argument("--json", action="store_true", help="JSON output")

    args = parser.parse_args()
    path = generate_cover_letter(args.title, args.company, args.url, args.desc, args.prefix)

    if args.json:
        print(json.dumps({"status": "ok", "path": path}))
    else:
        print(path)