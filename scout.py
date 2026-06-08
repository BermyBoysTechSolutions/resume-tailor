#!/usr/bin/env python3
"""
scout.py v3 — Autonomous Job Scout + Ranking + Cover Letters
============================================================
Flow:
  1. Search for jobs across multiple queries
  2. Fetch & tailor resumes for all (no covers yet)
  3. Rank all results by fit
  4. Generate cover letters for top ~25%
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
        return ["systems administrator", "M365 administrator", "telecommunications engineer",
                "intune administrator", "endpoint management", "VoIP engineer",
                "IT systems administrator", "cloud administrator"]

def load_applied():
    if applied_log.exists():
        return json.loads(applied_log.read_text())
    return []

def save_applied(applied):
    applied_log.write_text(json.dumps(applied, indent=2))


import urllib.request
from html import unescape

async def fetch_with_scrapling(url: str) -> str:
    try:
        from scrapling import AsyncFetcher
        f = AsyncFetcher()
        r = await f.get(url)
        if r.status != 200:
            return ""
        html = r.html_content or ""
        text = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL)
        text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = unescape(re.sub(r"\s+", " ", text).strip())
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
        return text[:6000]
    except:
        return ""

def fetch_job_description(url: str) -> str:
    try:
        return asyncio.run(fetch_with_scrapling(url))
    except:
        pass
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"})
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
        return text[:6000]
    except:
        return ""

def search_jobs(query: str, max_results: int = 3) -> list:
    results = []
    try:
        search_url = f"https://www.google.com/search?q={'%20'.join(query.split())}+remote+job&num={max_results*3}"
        r = asyncio.run(fetch_with_scrapling(search_url))
        if r:
            for domain in ["linkedin.com/jobs/view", "indeed.com/viewjob", "boards.greenhouse.io",
                          "glassdoor.com/job", "ziprecruiter.com", "simplyhired.com"]:
                pattern = re.escape(domain) + r'[^"\'<>\s]+'
                found = re.findall(r'https?://(?:www\.)?' + pattern, r)
                for u in found:
                    clean = u.split('&')[0].split('?')[0]
                    if clean not in results:
                        results.append(clean)
    except Exception as e:
        log("    Search error: %s" % e)
    return results[:max_results]


def tailor_one(job_url, job_text):
    """Generate tailored resume. Returns (ok, msg, fname)."""
    from resume_pdf import generate_pdf
    system = "You are an expert resume tailor. Re-frame existing experience to match the job. Never invent experience. Output ONLY the resume."
    user = "## JOB DESCRIPTION\nURL: %s\n%s\n\n## CURRENT RESUME\n%s\n\nProduce a tailored resume for this job. Factual only." % (job_url, job_text[:5000], RESUME_TEXT)

    result = call_llm([{"role": "user", "content": user}], system)
    if result.startswith("(no match)") or result.startswith("(no match"):
        return False, result, ""

    safe = re.sub(r"[^a-zA-Z0-9]", "_", (job_url.split("/")[-1] or job_url)[:30])[:50]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = "scouted_%s_%s" % (ts, safe)

    with open(OUTPUT_DIR / ("%s.md" % fname), "w") as f:
        f.write(result)
    try:
        generate_pdf(str(OUTPUT_DIR / ("%s.pdf" % fname)), result)
        return True, "(done) PDF: %s.pdf" % fname, fname
    except Exception as e:
        return True, "(done) MD: %s.md (PDF: %s)" % (fname, e), fname


def rank_jobs(jobs_with_resumes):
    """LLM ranks jobs by fit. Returns top 25% for cover letters."""
    if not jobs_with_resumes:
        return []

    system = "You are a job ranking AI. Return a JSON array of objects each with 'url', 'score' (1-10), and 'reason' (one sentence). Sort by score descending. Output ONLY valid JSON."
    items = []
    for j in jobs_with_resumes:
        resume_snip = (j.get("resume_text", "") or "")[:200].replace("\"", "'").replace("\n", " ")
        items.append({"url": j["url"], "resume_snip": resume_snip})

    user = "The candidate is a Senior Telecommunications Engineer with Public Trust clearance and 6+ years of M365/Intune/VoIP enterprise IT.\n\nRank these jobs:\n%s" % json.dumps(items, indent=2)

    result = call_llm([{"role": "user", "content": user}], system)
    try:
        rankings = json.loads(re.search(r'\[.*\]', result, re.DOTALL).group())
    except:
        rankings = [{"url": j["url"], "score": 5, "reason": "Fallback rank"} for j in jobs_with_resumes]
    return rankings


def generate_cover_letter(job_url, job_title, company, job_desc, prefix):
    """Generate one cover letter."""
    from cover_letter import generate_cover_letter as gen_cl
    try:
        path = gen_cl(job_title or "Position", company or "Company", job_url, job_desc, output_prefix=prefix)
        log("    (cover letter): %s" % path)
        return path
    except Exception as e:
        log("    Cover letter fail: %s" % e)
        return None


def scout(queries=None, max_per_query=3, count=None):
    """Full pipeline: search → tailor all → rank → cover for top 25%."""
    if not queries:
        log("Extracting search terms from resume...")
        queries = extract_search_terms()

    log("Searching with %d queries" % len(queries))
    applied = load_applied()
    applied_urls = {a["url"] for a in applied}
    raw_jobs = []  # list of dicts with url, job_text
    processed = []

    # STEP 1: Find jobs, fetch descriptions
    for query in queries[:8]:
        log("  Searching: %s" % query)
        urls = search_jobs(query, max_per_query)
        log("    Found %d results" % len(urls))
        for url in urls:
            if url in applied_urls:
                log("    Already applied: %s" % url[:60])
                continue
            if count and len(raw_jobs) >= count:
                break
            log("(fetching) %s" % url)
            job_text = fetch_job_description(url)
            if job_text and len(job_text) >= 100:
                raw_jobs.append({"url": url, "job_text": job_text})
            else:
                log("    Could not fetch description")
            time.sleep(1)
        if count and len(raw_jobs) >= count:
            break

    log("Fetched %d job descriptions" % len(raw_jobs))

    # STEP 2: Tailor all resumes
    for j in raw_jobs:
        ok, msg, fname = tailor_one(j["url"], j["job_text"])
        log("    %s" % msg)
        j["fname"] = fname
        j["ok"] = ok
        if ok:
            result = {"url": j["url"], "pdf": "%s.pdf" % fname, "time": datetime.now().isoformat()}
            applied.append(result)
            processed.append(result)
            save_applied(applied)
        time.sleep(1)

    done = [j for j in raw_jobs if j.get("ok")]
    log("Tailored %d resumes" % len(done))

    # STEP 3: Rank and pick top ~25% for cover letters
    if done:
        log("Ranking %d jobs..." % len(done))
        rankings = rank_jobs(done)
        # Attach scores to jobs
        score_map = {r["url"]: r for r in rankings}
        for j in done:
            j["score"] = score_map.get(j["url"], {}).get("score", 5)

        done.sort(key=lambda x: x["score"], reverse=True)
        cover_count = max(1, len(done) // 4)
        top = done[:cover_count]

        log("Top %d jobs selected for cover letters:" % cover_count)
        for j in top:
            log("  Score %d: %s" % (j["score"], j["url"][:70]))
            generate_cover_letter(j["url"], "", "", j["job_text"], j["fname"])
            time.sleep(2)

    log("Scout complete: %d new resumes, %d cover letters" % (len(processed), min(len(done), max(1, len(done)//4))))
    return processed


if __name__ == "__main__":
    use_json = "--json" in sys.argv or "-j" in sys.argv
    count = None
    for i, a in enumerate(sys.argv):
        if a == "--count" and i + 1 < len(sys.argv):
            count = int(sys.argv[i + 1])
    queries = [a for a in sys.argv[1:] if not a.startswith("--")]
    results = scout(queries if queries else None, count=count)
    if use_json:
        print(json.dumps({"count": len(results), "results": results}))
    else:
        print("\n%d new tailored resumes in output/" % len(results))
        for r in results:
            print("  - %s -- %s" % (r['pdf'], r['url']))