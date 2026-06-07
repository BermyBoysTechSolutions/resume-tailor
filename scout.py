#!/usr/bin/env python3
"""
Job Scout — Proactive Job Finder
=================================
Searches for relevant job listings matching your resume, fetches descriptions,
tailors your resume, and generates PDFs — all autonomously.

Run on a cron or trigger manually to get a batch of tailored applications.
"""

import json, os, re, sys, time, urllib.request, urllib.parse, urllib.error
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
    print(f"[{ts}] {msg}")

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
    """Ask LLM to extract relevant search terms from the resume."""
    system = "You are a job search strategist. Analyze this resume and return a JSON array of 8-12 search queries that would find the best matching jobs. Focus on: job titles, skill combinations, industries. Return ONLY a JSON array of strings, no other text."
    user = f"""Analyze this resume and give me search queries to find matching jobs:

{RESUME_TEXT[:2000]}"""
    result = call_llm([{"role": "user", "content": user}], system)
    # Extract JSON array from response
    try:
        return json.loads(re.search(r'\[.*?\]', result, re.DOTALL).group())
    except:
        return [
            "systems administrator",
            "telecommunications engineer",
            "IT systems administrator",
            "intune administrator",
            "M365 administrator",
            "VoIP engineer",
            "cloud administrator",
            "IT operations manager",
            "endpoint management",
            "AI automation engineer"
        ]

def search_jobs(query, max_results=5):
    """Search for jobs using a public job board API or web search."""
    results = []
    try:
        # Use Indeed RSS feed search as a lightweight option
        params = urllib.parse.urlencode({
            "q": query,
            "l": "remote",
            "sort": "date",
            "limit": max_results,
        })
        # Try Google search for job listings
        req = urllib.request.Request(
            f"https://www.google.com/search?q={'+'.join(query.split())}+job+remote+2026&num={max_results}",
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            }
        )
        # Actually, let's use a simpler approach - search various job boards
        return search_linkedin_fallback(query, max_results)
    except Exception as e:
        log(f"  Search error: {e}")
        return []

def search_linkedin_fallback(query, max_results):
    """Search LinkedIn via Google with site:linkedin.com/jobs."""
    results = []
    search_urls = [
        f"https://www.google.com/search?q=site:linkedin.com/jobs+{'%20'.join(query.split())}+remote&num={max_results}",
        f"https://www.google.com/search?q=site:indeed.com+{'%20'.join(query.split())}+remote&num={max_results}",
    ]
    for url in search_urls:
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                    "Accept": "text/html",
                }
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                html = resp.read().decode("utf-8", errors="replace")
                # Extract URLs from Google search results
                urls_found = re.findall(r'https?://(?:www\.)?linkedin\.com/jobs/view/\d+', html)
                urls_found += re.findall(r'https?://(?:www\.)?indeed\.com/viewjob\?[^"\']+', html)
                urls_found += re.findall(r'https?://(?:www\.)?linkedin\.com/jobs/view/\d+[^"\']*', html)
                for u in urls_found:
                    clean_url = u.split('&')[0].split('?')[0]
                    if clean_url not in results:
                        results.append(clean_url)
        except:
            pass
    return list(set(results))[:max_results]

def load_applied():
    if applied_log.exists():
        return json.loads(applied_log.read_text())
    return []

def save_applied(applied):
    applied_log.write_text(json.dumps(applied, indent=2))

def process_job(url, skip_check=False):
    """Process a single job URL using the tailor logic."""
    from resume_pdf import generate_pdf
    
    log(f"📥 {url}")
    
    # Fetch job description
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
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
                   "what you'll do", "responsibilities", "requirements", "qualifications"]
        best = len(text)
        for m in markers:
            idx = lc.find(m)
            if idx >= 0 and idx < best:
                best = idx
        if best < len(text):
            text = text[best:]
        job_text = text[:8000]
    except Exception as e:
        log(f"  Fetch failed: {e}")
        return None
    
    if not job_text or len(job_text) < 200:
        return None
    
    # Tailor resume
    system = """You are an expert resume tailor. You take a candidate's resume and a job description and produce a version optimized for that role.

CRITICAL — DO NOT FABRICATE:
- NEVER invent new roles, employers, degrees, certifications, or skills.
- If the match is very weak, say "❌ No match" and explain why.

RULES:
1. Keep same structure — RE-FRAME existing experience
2. Rewrite summary for the specific role + company
3. Emphasize relevant bullets, de-emphasize irrelevant ones
4. Add "Key Achievements" section with 3 rewritten existing accomplishments
5. Output ONLY the resume — no commentary"""

    user = f"""## JOB DESCRIPTION
URL: {url}
{job_text[:5000]}

## CURRENT RESUME
{RESUME_TEXT}

## INSTRUCTIONS
Produce a tailored resume for this job. Factual only."""
    
    log(f"  Generating tailored resume...")
    try:
        result = call_llm([{"role": "user", "content": user}], system)
    except Exception as e:
        log(f"  LLM error: {e}")
        return None
    
    if result.startswith("❌"):
        log(f"  No match: {result}")
        return None
    
    # Save and generate PDF
    safe = re.sub(r"[^a-zA-Z0-9]", "_", (url.split("/")[-1] or url)[:30])[:50]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = f"scouted_{ts}_{safe}"
    
    with open(OUTPUT_DIR / f"{fname}.md", "w") as f:
        f.write(result)
    
    pdf_path = str(OUTPUT_DIR / f"{fname}.pdf")
    try:
        generate_pdf(pdf_path, result)
        log(f"  ✅ PDF: {fname}.pdf")
        return {
            "url": url,
            "pdf": f"{fname}.pdf",
            "md": f"{fname}.md",
            "time": datetime.now().isoformat(),
        }
    except Exception as e:
        log(f"  PDF failed: {e}")
        return None


def scout(queries=None, max_per_query=3):
    """Main scout loop — search, filter, process."""
    if not queries:
        log("🔍 Extracting search terms from resume...")
        queries = extract_search_terms()
    
    log(f"🔍 Searching with {len(queries)} queries")
    applied = load_applied()
    applied_urls = {a["url"] for a in applied}
    processed = []
    
    for query in queries[:8]:  # Limit to 8 queries
        log(f"  Searching: {query}")
        urls = search_jobs(query, max_per_query)
        log(f"    Found {len(urls)} results")
        
        for url in urls:
            if url in applied_urls:
                log(f"    Skipping (already applied): {url[:60]}")
                continue
            
            result = process_job(url)
            if result:
                applied.append(result)
                processed.append(result)
                save_applied(applied)
            
            time.sleep(1)  # Rate limit
    
    log(f"🎯 Scout complete: {len(processed)} new tailored resumes")
    return processed


if __name__ == "__main__":
    if len(sys.argv) > 1:
        queries = sys.argv[1:]
        scout(queries)
    else:
        scout()