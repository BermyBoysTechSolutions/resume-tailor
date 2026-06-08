#!/usr/bin/env python3
"""
cover_letter.py — Generate a cover letter alongside tailored resumes.
======================================================================
Designed for agent-calling alongside tailor.py and scout.py.

Agent protocol:
    python3 cover_letter.py --url <job_url> --company "Acme" --title "Job Title" --desc "job description text"

Output: output/cover_letter_<safe_name>.txt + prints path to stdout.
"""

import json, os, re, sys, urllib.request
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"
RESUME_PATH = BASE_DIR / "resume.md"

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


def generate_cover_letter(job_title: str, company: str, job_url: str, job_desc: str, output_prefix: str = "") -> str:
    """Generate a cover letter. Returns path to saved .txt file."""

    system = """You are an expert cover letter writer. You write concise, confident cover letters that highlight how the candidate's specific experience maps to the job requirements.

RULES:
- NEVER fabricate experience, skills, or credentials
- Reference real experience from the candidate's resume only
- Keep it to 3-4 paragraphs max (250-350 words)
- Professional but not robotic — sound like a real person wrote it
- Include specific achievements or projects from the resume where relevant
- Address the hiring manager generically (no names unless known)
- End with a call to action (looking forward to discussing)
- No fluff, no clichés ("I am writing to apply for..."), no filler
- Output ONLY the letter text — no commentary, no subject line"""

    user = f"""## TARGET ROLE
Title: {job_title}
Company: {company}
URL: {job_url}

## JOB DESCRIPTION
{job_desc[:4000]}

## CANDIDATE RESUME
{RESUME_TEXT}

## INSTRUCTIONS
Write a concise, hard-hitting cover letter. Reference specific resume experience that proves fit for this role. Sound confident, not desperate. DO NOT fabricate anything."""

    result = call_llm([{"role": "user", "content": user}], system)

    # Save to file
    safe = output_prefix or re.sub(r"[^a-zA-Z0-9]", "_", (job_url.split("/")[-1] or job_url)[:30])[:50]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = f"cover_{ts}_{safe}.txt"
    path = str(OUTPUT_DIR / fname)

    with open(path, "w") as f:
        f.write(f"Cover Letter: {job_title} @ {company}\n")
        f.write(f"URL: {job_url}\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write("=" * 60 + "\n\n")
        f.write(result.strip() + "\n")

    return path


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate cover letter")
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