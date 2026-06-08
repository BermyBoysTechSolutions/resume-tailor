# JobWeaver 🕸️

**An AI-agent-native job scout, resume tailor, and cover letter generator.**

Designed to be called by any AI agent (OpenClaw, Claude Code, Codex, OpenCode, etc.) to autonomously scout job listings, tailor resumes, generate cover letters for the best-fit matches, and produce recruiter-ready PDFs.

## Features

- **Scout** — Finds new job postings via web search with Scrapling (Cloudflare bypass)
- **Tailor** — Rewrites your resume to match each job description (anti-fabrication guardrails)
- **Cover Letters** — Auto-generates for top ~25% of matched jobs (ranked by LLM fit score)
- **Rank** — LLM evaluates and scores all jobs by fit before deciding who gets a cover letter
- **PDF** — Generates a tight one-page two-column recruiter-ready PDF
- **Track** — `_applied.json` prevents re-processing the same job

## Agent Protocol

All tools are CLI-callable with zero interactive input. Every output lands in `output/`.

```
# Full auto: search → tailor → rank → cover letters → PDFs
python3 scout.py
python3 scout.py --count 20    # find exactly N jobs

# Single job + optional cover letter
python3 tailor.py --url https://linkedin.com/jobs/view/123 --desc "job description" [--cover --company "Acme" --title "Role"]

# Batch inbox processing (auto-cover for ~25%)
python3 tailor.py --batch

# Standalone cover letter
python3 cover_letter.py --url <url> --company "Acme" --title "Role" --desc "job description"
```

## How Humans Use It

**🕸️ Scout Mode** — "Find me jobs I'd be good for"
- Analyzes your resume, searches job boards, tailors everything, ranks by fit, generates cover letters for top 25%, delivers PDFs

**🎯 Manual Mode** — "Tailor this specific job"
- Drop a link, get a PDF + optional cover letter back

## Quick Start

```bash
# Install
git clone https://github.com/BermyBoysTechSolutions/JobWeaver.git
cd JobWeaver
pip install reportlab

# Add your resume
cp RESUME_TEMPLATE.md resume.md
# ... fill in your experience ...

# Set API key
cp auth.example.json ~/.config/resume-tailor/auth.json
# edit with your OpenRouter key, or: export OPENROUTER_API_KEY=sk-...

# Scout mode — finds matching jobs
python3 scout.py

# Manual mode — specific job with cover letter
python3 tailor.py --url https://linkedin.com/jobs/view/123 --desc "desc here" --cover --company "Acme" --title "Role"
```

## Cover Letter Flow

1. Scout finds N jobs, fetches descriptions, tailors resumes
2. LLM ranks all N jobs by fit (1-10 scale)
3. Top ~25% (minimum 1) get a cover letter generated
4. Cover letters saved as `cover_<timestamp>_<job_id>.txt` in `output/`

## File Structure

```
JobWeaver/
├── scout.py          # Full pipeline — search → tailor → rank → cover letters → PDF
├── tailor.py         # Single/batch — URL/desc → tailor → cover (opt) → PDF
├── cover_letter.py   # Standalone cover letter generator
├── resume_pdf.py     # PDF generator (one-page two-column reportlab layout)
├── resume.md         # Your source-of-truth resume (lock this, agent reads it)
├── output/           # All generated PDFs, cover letters, rankings
│   ├── scouted_*.pdf
│   ├── cover_*.txt
│   ├── _applied.json # Duplicate tracking
│   └── batch_*.json  # Run manifests
├── logs/             # Scout and tailor logs
└── inbox/            # Drop URL files here for batch processing
```

## Agent Integration Example

Designed to slot into any multi-agent system:

```
Orchestrator agent receives: "Find me 10 jobs, pick the best fits, and generate cover letters"
Orchestrator calls:    python3 scout.py --count 10
Orchestrator reads:    output/ for * .pdf and cover_* .txt
Orchestrator delivers: Best-fit PDs + cover letters to human
```

## Design Principles

- **Agent-first**: Every script is CLI-callable, non-interactive, output predictable
- **Zero hallucination**: Strict guardrails + temperature 0.3 prevent inventing experience
- **Rank before cover**: Cover letters only for best-fit jobs, not wasted on weak matches
- **Professional output**: One-page two-column PDFs, not raw markdown
- **Duplicate-proof**: `_applied.json` means you never re-process the same job

## Requirements

- Python 3.10+
- `reportlab` (PDF generation)
- OpenRouter API key (~$0.001 per run)

## License

MIT

---

*Built by Sultan Command — AI agents doing the work so you don't have to.*