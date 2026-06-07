#!/usr/bin/env python3
"""
tailor.py — Agent-Accessible Job Resume Tailor
===============================================
Designed for any AI agent to call autonomously.

Agent protocol:
  1. Agent reads resume.md
  2. Agent fetches job description (via web tools or search)
  3. Agent calls: python3 tailor.py --url <job_url> --desc "description" [--json]
  4. Agent reads output/ for the generated PDF

Standalone CLI:
    python3 tailor.py https://linkedin.com/jobs/view/123
    python3 tailor.py --batch

Agent flags:
    --url <url>       Job listing URL
    --desc <text>     Job description text (agent provides this)
    --json / -j       JSON output for easy agent parsing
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


def tailor_resume(job_url, job_text):
    """Tailor resume for one job. Returns (success_bool, output_text)."""
    from resume_pdf import generate_pdf
    system = """You are an expert resume tailor. You take a candidate's resume and a job description and produce a version optimized for that role.

CRITICAL — DO NOT FABRICATE:
- If the candidate's experience doesn't match the job, say exactly: "❌ No match — this resume is not a good fit for this role."
- NEVER invent new roles, employers, degrees, certifications, or skills.
- NEVER add tools, technologies, or domains the candidate hasn't worked with.
- "Key Achievements" must use EXISTING accomplishments rewritten, not invented.
- Summary must be a reframe of existing experience, not fiction.

RULES:
1. Keep same structure and experience — RE-FRAME, don't fabricate
2. Rewrite summary to target the specific role + company
3. Emphasize relevant bullets, remove irrelevant ones
4. Add "Key Achievements" section with 3 rewritten existing accomplishments
5. Keep contact info identical
6. Output ONLY the resume — no commentary
7. If weak match, keep changes minimal"""

    user = f"""## JOB DESCRIPTION
URL: {job_url}

{job_text[:6000]}

## CURRENT RESUME

{RESUME_TEXT}

## INSTRUCTIONS
Produce a version of my resume tailored for THIS job. Everything factual — re-frame, re-order, emphasize what matters. Rewrite the Summary to speak to this specific role."""

    log("  Generating...")
    result = call_llm([{"role": "user", "content": user}], system)

    if result.startswith("❌"):
        return False, result, ""

    safe = re.sub(r"[^a-zA-Z0-9]", "_", (job_url.split("/")[-1] or job_url)[:30])[:50]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = f"tailored_{ts}_{safe}"

    with open(OUTPUT_DIR / f"{fname}.md", "w") as f:
        f.write(result)

    pdf_path = str(OUTPUT_DIR / f"{fname}.pdf")
    try:
        generate_pdf(pdf_path, result)
        return True, f"✅ PDF: {fname}.pdf", f"{fname}.pdf"
    except Exception as e:
        log(f"  PDF generation failed: {e}")
        return True, f"✅ Markdown: {fname}.md", f"{fname}.md"


def process_job(url):
    log(f"📥 {url}")
    text = fetch_job_description(url)
    if not text or len(text) < 200:
        return {"url": url, "status": "error", "error": "Could not fetch job description (got <200 chars)"}
    log(f"  Fetched {len(text)} chars")
    ok, msg, pdf_file = tailor_resume(url, text)
    return {"url": url, "status": "done" if ok else "no_match", "message": msg, "pdf": pdf_file, "content": msg if ok else ""}


if __name__ == "__main__":
    use_json = "--json" in sys.argv or "-j" in sys.argv

    # Agent protocol: --url + --desc (agent provides description directly)
    if "--url" in sys.argv and "--desc" in sys.argv:
        url_idx = sys.argv.index("--url") + 1
        desc_idx = sys.argv.index("--desc") + 1
        if url_idx < len(sys.argv) and desc_idx < len(sys.argv):
            url = sys.argv[url_idx]
            desc = sys.argv[desc_idx]
            log(f"📥 Agent-called: {url}")
            ok, msg, pdf_file = tailor_resume(url, desc)
            if use_json:
                print(json.dumps({"status": "done" if ok else "no_match", "message": msg, "pdf": pdf_file}))
            else:
                print(msg)
            sys.exit(0)

    # Batch mode
    if len(sys.argv) > 1 and sys.argv[1] in ("--batch", "-b"):
        urls = []
        for f in sorted(INBOX_DIR.glob("*.txt")):
            found = re.findall(r"https?://[^\s]+", f.read_text())
            urls.extend(found)
            f.rename(INBOX_DIR / f"{f.stem}.done{f.suffix}")
        log(f"📚 Found {len(urls)} URLs in inbox")
        results = []
        for u in urls:
            r = process_job(u)
            log(f"  {r['status']}: {r.get('message', '')}")
            results.append(r)
            time.sleep(1)
        if use_json:
            print(json.dumps(results))

    # Single URL from CLI
    elif len(sys.argv) > 1 and sys.argv[1].startswith("http"):
        r = process_job(sys.argv[1])
        if use_json:
            print(json.dumps(r))
        else:
            print(r.get("message", "❌ Failed"))
            if r["status"] == "done":
                print("\n─── Preview ───")
                md_file = r.get("pdf", "").replace(".pdf", ".md")
                md_path = OUTPUT_DIR / md_file
                if md_path.exists():
                    print(md_path.read_text()[:1200])

    else:
        print(__doc__.strip())