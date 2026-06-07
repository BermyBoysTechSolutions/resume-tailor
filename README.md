# JobWeaver 🕸️

**An AI-agent-native job scout and resume tailor.**

Designed to be called by any AI agent (OpenClaw, Claude Code, Codex, OpenCode, etc.) to autonomously scout job listings, tailor resumes, and generate recruiter-ready PDFs.

## Agent Protocol

All tools are CLI-callable with zero interactive input. Every output lands in `output/` as clean files.

```
# Agent: find matching jobs and generate tailored PDFs
python3 scout.py

# Agent: tailor resume for a specific job the agent already found
python3 tailor.py --url https://linkedin.com/jobs/view/123 --desc "job description text here"

# Agent: batch process multiple jobs
python3 tailor.py --batch
```

No prompts. No config files to edit mid-run. Just `resume.md` and an API key.

## How Humans Use It

**🕸️ Scout Mode** — "Find me jobs I'd be good for"
- Analyzes your resume, searches job boards, tailors everything, delivers PDFs

**🎯 Manual Mode** — "Tailor this specific job"
- Drop a link, get a PDF back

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

# Manual mode — specific job
python3 tailor.py https://linkedin.com/jobs/view/123
```

## File Structure

```
JobWeaver/
├── scout.py          # Auto scout — resume → search → tailor → PDF
├── tailor.py         # Single job — URL/desc → tailor → PDF
├── resume_pdf.py     # PDF generator (two-column layout)
├── resume.md         # Your source-of-truth resume ← AGENT READS THIS
├── output/           # All generated PDFs ← AGENT READS THIS
└── _applied.json     # Duplicate tracking
```

## Agent Integration Example

This is designed to slot into any multi-agent system. Here's how an orchestrator agent (like OpenClaw's "Ibrahim") would use it:

```
Agent receives: "Find me jobs and tailor my resume"
Agent calls:    python3 scout.py
Agent reads:    output/ for generated PDFs
Agent delivers: PDFs to human via Telegram/Discord/Slack
```

## Design Principles

- **Agent-first**: Every script is CLI-callable, non-interactive, output predictable
- **Zero hallucination**: Strict guardrails prevent inventing experience
- **Professional output**: Two-column PDFs, not markdown files
- **Duplicate-proof**: `_applied.json` means you never re-process the same job

## Requirements

- Python 3.10+
- `reportlab` (PDF generation)
- OpenRouter API key (~$0.001 per run)

## License

MIT

---

*Built by Sultan Command — AI agents doing the work so you don't have to.*