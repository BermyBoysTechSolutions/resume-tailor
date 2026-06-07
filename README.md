# JobWeaver 🕸️

**Scout jobs. Weave resumes. Ship PDFs.**

JobWeaver is an autonomous AI-powered system that scouts job boards for roles matching your resume, tailors your resume for each specific job, and generates recruiter-ready PDFs — all without you manually searching or pasting links.

## How It Works

```
Resume → Scout jobs → Fetch descriptions → Tailor → PDF
```

Two modes:

**🕵️ Scout Mode** — "Find me jobs"
- Analyzes your resume to extract search terms
- Searches job boards for matching roles
- Fetches descriptions for each
- Tailors your resume to each specific job
- Sends you recruiter-ready PDFs

**🎯 Manual Mode** — "Here's a specific job"
- Drop a LinkedIn/Indeed URL
- Fetches the description (even through blocks)
- Tailors your resume
- Generates PDF

## Features

- **Autonomous scouting**: No links needed — it finds jobs for you
- **Anti-hallucination guardrails**: Never invents experience you don't have
- **Professional PDFs**: Two-column layout, clean typography, recruiter-ready
- **Batch processing**: Handle 10+ jobs at once
- **No duplicates**: Tracks already-processed jobs
- **Zero configuration needed**: Drop your resume, run it

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/BermyBoysTechSolutions/JobWeaver.git
cd JobWeaver
pip install reportlab

# 2. Add your resume
# Copy RESUME_TEMPLATE.md to resume.md and fill in your experience

# 3. Set up API key
cp auth.example.json ~/.config/resume-tailor/auth.json
# Edit the key file with your OpenRouter API key
# Or set: export OPENROUTER_API_KEY=sk-or-...

# 4. Scout for matching jobs
python scout.py

# 5. Or process a specific job
python tailor.py https://linkedin.com/jobs/view/123
```

## File Structure

```
JobWeaver/
├── scout.py          # 🕵️ Autonomous job scout
├── tailor.py         # 🎯 Manual job → resume pipeline
├── resume_pdf.py     # PDF generator (two-column layout)
├── resume.md         # Your source-of-truth resume
├── RESUME_TEMPLATE.md# Format guide
├── auth.example.json # API key template
├── inbox/            # Drop job URLs here for batch
├── output/           # Tailored PDFs land here
└── _applied.json     # Tracks processed jobs
```

## Examples

**Scout mode** — runs 8 different searches based on your resume, processes the best matches:
```
$ python scout.py
🔍 Extracting search terms from resume...
🔍 Searching with 10 queries
  Searching: systems administrator → Found 3 results
  Searching: M365 administrator → Found 3 results
  ✅ PDF: scouted_20260607_saic-m365-admin.pdf
🎯 Scout complete: 1 new tailored resume
```

**Manual mode** — one specific job:
```
$ python tailor.py https://linkedin.com/jobs/view/123
📥 Processing...
  Fetched job description (6,200 chars)
  Generating tailored resume...
✅ PDF: tailored_20260607_123.pdf
```

## Requirements

- Python 3.10+
- `reportlab` (PDF generation)
- OpenRouter API key (~$0.001 per run with DeepSeek V4 Flash)

## The Weave Philosophy

Most resume tools just match keywords. JobWeaver actually understands your experience:

- **Re-frames, not fabricates**: Your achievements get rewritten to emphasize relevance, never invented
- **Honest mismatch detection**: If a job doesn't fit, it tells you instead of lying
- **Progressive optimization**: Each iteration teaches the model to better match your style

## License

MIT

---

*Built by Sultan Command — because you shouldn't have to apply to jobs one at a time.*