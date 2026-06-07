#!/usr/bin/env python3
"""
scout.py v2 — Agent-Accessible Autonomous Job Scout with Scrapling
==================================================================
Uses Scrapling for Cloudflare-bypass + JS rendering via Playwright.
"""

import json, os, re, sys, time, asyncio
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"
RESUME_PATH = BASE_DIR / "resume.md"
applied_log = OUTPUT_DIR / "_applied.json"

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
    with open(LOGS_DIR / "scout.log", "a") as f:
        f.write(f"[{ts}] {msg}\n")
    print(f"[{ts}] {msg}", file=sys.stderr)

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

def extract_search_terms():
    system = "You are a job search strategist. Analyze this resume and return a JSON array of 8-12 search queries. Return ONLY a JSON array of strings."
    user = f"Analyze this resume and give me search queries to find matching jobs:\n\n{RESUME_TEXT[:2000]}"
    result = call_llm([{"role": "user", "content": user}], system)
    try:
        return json.loads(re.search(r'\[.*?\]', result, re.DOTALL).group())
    except:
        return [
            "systems administrator", "M365 administrator", "telecommunications engineer",
            "intune administrator", "endpoint management", "VoIP engineer",
            "IT systems administrator", "cloud administrator"
        ]

def load_applied():
    if applied_log.exists():
        return json.loads(applied_log.read_text())
    return []

def save_applied(applied):
    applied_log.write_text(json.dumps(applied, indent=2))


import urllib.request, urllib.parse
from html import unescape

async def fetch_with_scrapling(url: str) -> str:
    """Fetch job description using Scrapling (Cloudflare bypass + JS rendering)."""
    try:
        from scrapling import AsyncFetcher
        f = AsyncFetcher()
        r = await f.get(url)
        if r.status != 200:
            log(f"    Scrapling status {r.status}")
            return ""
        html = r.html_content or ""
        # Strip tags and extract clean text
        text = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL)
        text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = unescape(re.sub(r"\s+", " ", text).strip())
        # Find job description section
        lc = text.lower()
        markers = ["job description", "about the job", "role overview",
                   "what you will do", "responsibilities", "requirements", "qualifications",
                   "about you", "the role", "what we are looking for"]
        best = len(text)
        for m in markers:
            idx = lc.find(m)
            if idx >= 0 and idx < best:
                best = idx
        if best < len(text):
            text = text[best:]
        return text[:8000]
    except Exception as e:
        log(f"    Scrapling error: {e}")
        return ""


def fetch_job_description(url: str) -> str:
    """Fetch job description — tries Scrapling first, falls back to urllib."""
    try:
        return asyncio.run(fetch_with_scrapling(url))
    except Exception as e:
        log(f"    Async fetch failed: {e}")

    # Fallback: simple HTML fetch
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="replace")
        text = unescape(html)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL)
        text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        lc = text.lower()
        markers = ["job description", "about the job", "responsibilities", "requirements"]
        best = len(text)
        for m in markers:
            idx = lc.find(m)
            if idx >= 0 and idx < best:
                best = idx
        if best < len(text): text = text[best:]
        return text[:8000]
    except:
        return ""


def search_jobs(query: str, max_results: int = 3) -> list:
    """Search for jobs using Scrapling-based Google search."""
    results = []
    try:
        search_url = f"https://www.google.com/search?q={'%20'.join(query.split())}+remote+job&num={max_results*3}"
        # Use Scrapling for search too — bypasses any blocks
        r = asyncio.run(fetch_with_scrapling(search_url))
        if r:
            # Find job URLs from LinkedIn, Indeed, Greenhouse, etc.
            for domain in ["linkedin.com/jobs/view", "indeed.com/viewjob", "boards.greenhouse.io",
                          "glassdoor.com/job", "ziprecruiter.com", "simplyhired.com"]:
                pattern = re.escape(domain) + r'[^"\'<>\s]+'
                found = re.findall(r'https?://(?:www\.)?' + pattern, r)
                for u in found:
                    clean = u.split('&')[0].split('?')[0]
                    if clean not in results:
                        results.append(clean)
    except Exception as e:
        log(f"    Search error: {e}")

    return results[:max_results]


def tailor_resume(job_url, job_text):
    from resume_pdf import generate_pdf

    system = "You are an expert resume tailor. Re-frame existing experience to match the job. Never invent experience. Output ONLY the resume."
    user = f"""## JOB DESCRIPTION\nURL: {job_url}\n{job_text[:5000]}\n\n## CURRENT RESUME\n{RESUME_TEXT}\n\nProduce a tailored resume for this job. Factual only."""

    result = call_llm([{"role": "user", "content": user}], system)
    if result.startswith("❌"):
        return False, result, ""

    safe = re.sub(r"[^a-zA-Z0-9]", "_", (job_url.split("/")[-1] or job_url)[:30])[:50]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = f"scouted_{ts}_{safe}"

    with open(OUTPUT_DIR / f"{fname}.md", "w") as f:
        f.write(result)
    try:
        generate_pdf(str(OUTPUT_DIR / f"{fname}.pdf"), result)
        return True, f"✅ PDF: {fname}.pdf", fname
    except Exception as e:
        return True, f"✅ MD: {fname}.md (PDF failed: {e})", fname


def scout(queries=None, max_per_query=3):
    if not queries:
        log("🔍 Extracting search terms from resume...")
        queries = extract_search_terms()

    log(f"🔍 Searching with {len(queries)} queries")
    applied = load_applied()
    applied_urls = {a["url"] for a in applied}
    processed = []

    for query in queries[:8]:
        log(f"  Searching: {query}")
        urls = search_jobs(query, max_per_query)
        log(f"    Found {len(urls)} results")

        for url in urls:
            if url in applied_urls:
                log(f"    Already applied: {url[:60]}")
                continue
            log(f"📥 {url}")
            job_text = fetch_job_description(url)
            if not job_text or len(job_text) < 100:
                log(f"    Could not fetch description")
                continue
            ok, msg, fname = tailor_resume(url, job_text)
            log(f"    {msg}")
            if ok:
                result = {"url": url, "pdf": f"{fname}.pdf", "time": datetime.now().isoformat()}
                applied.append(result)
                processed.append(result)
                save_applied(applied)
            time.sleep(2)

    log(f"🎯 Scout complete: {len(processed)} new tailored resumes")
    return processed


if __name__ == "__main__":
    use_json = "--json" in sys.argv or "-j" in sys.argv
    queries = [a for a in sys.argv[1:] if not a.startswith("--")]
    results = scout(queries if queries else None)
    if use_json:
        print(json.dumps({"count": len(results), "results": results}))
    else:
        print(f"\n🎯 {len(results)} new tailored resumes in output/")
        for r in results:
            print(f"  • {r['pdf']} — {r['url']}")