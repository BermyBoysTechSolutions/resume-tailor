#!/usr/bin/env python3
"""
tailor.py — Agent-Accessible Job Resume Tailor + Cover Letter Support
======================================================================
Agent protocol:
    python3 tailor.py --url <job_url> --desc "description" [--cover] [--company "X"] [--title "Y"] [--json]

Batch:
    python3 tailor.py --batch    (auto-cover for first 25%)

Standalone:
    python3 tailor.py https://linkedin.com/jobs/view/123
"""

import json, os, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
INBOX_DIR = BASE_DIR / "inbox"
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

os.makedirs(INBOX_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

RESUME_TEXT = open(RESUME_PATH).read()


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    with open(LOGS_DIR / "tailor.log", "a") as f:
        f.write(f"[{ts}] {msg}\n")
    print(f"[{ts}] {msg}", file=sys.stderr)


def fetch_job_description(url: str) -> str:
    """Fetch and extract job description from URL."""
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/120.0.0.0 Safari/537.36",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="replace")

        import html as html_mod
        text = html_mod.unescape(html)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL)
        text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        lc = text.lower()
        markers = ["job description", "about the job", "role overview",
                   "what you'll do", "responsibilities", "requirements",
                   "qualifications", "about you"]
        best = len(text)
        for m in markers:
            idx = lc.find(m)
            if idx >= 0 and idx < best:
                best = idx
        if best < len(text):
            text = text[best:]

        return text[:8000]
    except Exception as e:
        log(f"  Fetch failed: {e}")
        return ""


def call_llm(messages, system=""):
    payload = {
        "model": MODEL,
        "messages": ([{"role": "system", "content": system}] if system else []) + messages,
        "max_tokens": 4096,
        "temperature": 0.3,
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


def tailor_resume(job_url, job_text, cover=False, company="", job_title=""):
    """Tailor resume for one job. Returns (success, msg, pdf_filename, cover_path)."""
    from resume_pdf import generate_pdf
    system = """You are an expert resume tailor. You take a candidate's resume and a job description and produce a version optimized for that role.

CRITICAL — DO NOT FABRICATE:
- If the candidate's experience doesn't match, say exactly: "(no match) this resume is not a good fit for this role."
- NEVER invent new roles, employers, degrees, certifications, or skills.
- Summary must be a reframe of existing experience, not fiction.
RULES:
1. Keep same structure — RE-FRAME, don't fabricate
2. Rewrite summary to target the specific role + company
3. Emphasize relevant bullets, remove irrelevant ones
4. Keep contact info identical
5. Output ONLY the resume — no commentary"""

    user = "## JOB DESCRIPTION\nURL: %s\n%s\n\n## CURRENT RESUME\n%s\n\nProduce a version of my resume tailored for THIS job." % (job_url, job_text[:6000], RESUME_TEXT)

    log("  Generating...")
    result = call_llm([{"role": "user", "content": user}], system)

    if result.startswith("(no match)"):
        return False, result, "", ""

    safe = re.sub(r"[^a-zA-Z0-9]", "_", (job_url.split("/")[-1] or job_url)[:30])[:50]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = "tailored_%s_%s" % (ts, safe)

    with open(OUTPUT_DIR / ("%s.md" % fname), "w") as f:
        f.write(result)

    pdf_path = str(OUTPUT_DIR / ("%s.pdf" % fname))
    cover_path = None
    try:
        generate_pdf(pdf_path, result)
        out_msg = "(done) PDF: %s.pdf" % fname
    except Exception as e:
        log("  PDF generation failed: %s" % e)
        pdf_path = ""
        out_msg = "(done) MD: %s.md" % fname

    # Generate cover letter if requested
    if cover and company and job_title:
        try:
            from cover_letter import generate_cover_letter
            cover_path = generate_cover_letter(job_title, company, job_url, job_text, output_prefix=fname)
            out_msg += " + (cover letter)"
            log("  Cover letter: %s" % cover_path)
        except Exception as e:
            log("  Cover letter failed: %s" % e)

    return True, out_msg, ("%s.pdf" % fname) if pdf_path else ("%s.md" % fname), cover_path


def process_job(url, cover=False, company="", job_title=""):
    log("(in) %s" % url)
    text = fetch_job_description(url)
    if not text or len(text) < 200:
        return {"url": url, "status": "error", "error": "Could not fetch job description"}
    log("  Fetched %d chars" % len(text))
    ok, msg, pdf_file, cover_file = tailor_resume(url, text, cover=cover, company=company, job_title=job_title)
    out = {"url": url, "status": "done" if ok else "no_match", "message": msg, "pdf": pdf_file}
    if cover_file:
        out["cover"] = cover_file
    return out


if __name__ == "__main__":
    use_json = "--json" in sys.argv or "-j" in sys.argv

    # Agent protocol: --url + --desc + optional --cover, --company, --title
    if "--url" in sys.argv and "--desc" in sys.argv:
        url_idx = sys.argv.index("--url") + 1
        desc_idx = sys.argv.index("--desc") + 1
        company = ""
        job_title = ""
        gen_cover = "--cover" in sys.argv
        if "--company" in sys.argv: company = sys.argv[sys.argv.index("--company") + 1]
        if "--title" in sys.argv: job_title = sys.argv[sys.argv.index("--title") + 1]
        if url_idx < len(sys.argv) and desc_idx < len(sys.argv):
            url = sys.argv[url_idx]
            desc = sys.argv[desc_idx]
            ok, msg, pdf_file, cover_file = tailor_resume(url, desc, cover=gen_cover, company=company, job_title=job_title)
            if use_json:
                out = {"status": "done" if ok else "no_match", "message": msg, "pdf": pdf_file}
                if cover_file: out["cover"] = cover_file
                print(json.dumps(out))
            else:
                print(msg)
            sys.exit(0)

    # Batch mode
    if len(sys.argv) > 1 and sys.argv[1] in ("--batch", "-b"):
        urls = []
        for f in sorted(INBOX_DIR.glob("*.txt")):
            found = re.findall(r"https?://[^\s]+", f.read_text())
            urls.extend(found)
            f.rename(INBOX_DIR / ("%s.done%s" % (f.stem, f.suffix)))
        log("(batch) Found %d URLs" % len(urls))
        results = []
        for i, u in enumerate(urls):
            gen_cover = i < max(1, len(urls) // 4)
            r = process_job(u, cover=gen_cover)
            log("  %s: %s" % (r['status'], r.get('message', '')))
            results.append(r)
            time.sleep(1)
        if use_json:
            print(json.dumps(results))
        sys.exit(0)

    # Single URL from CLI
    elif len(sys.argv) > 1 and sys.argv[1].startswith("http"):
        gen_cover = "--cover" in sys.argv
        company = ""
        job_title = ""
        if "--company" in sys.argv: company = sys.argv[sys.argv.index("--company") + 1]
        if "--title" in sys.argv: job_title = sys.argv[sys.argv.index("--title") + 1]
        r = process_job(sys.argv[1], cover=gen_cover, company=company, job_title=job_title)
        if use_json:
            print(json.dumps(r))
        else:
            print(r.get("message", "(fail)"))
            if r["status"] == "done":
                print("\n--- Preview ---")
                md_file = (r.get("pdf", "") or "").replace(".pdf", ".md")
                md_path = OUTPUT_DIR / md_file
                if md_path.exists():
                    print(md_path.read_text()[:1200])

    else:
        # Also source __doc__ isn't stripped so print it directly
        print(__doc__.strip())