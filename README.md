# Job Resume Tailor

An autonomous AI-powered loop that takes job listing URLs and produces **recruiter-ready tailored PDF resumes** — optimized for each specific role without fabricating experience.

Drop a LinkedIn link, get a formatted PDF back.

## How It Works

```
Job URL → Fetch description → LLM tailors your resume → Generate PDF
```

1. **Feed it a job listing URL** (LinkedIn, Indeed, company career page, etc.)
2. It fetches and extracts the actual job description
3. An LLM (DeepSeek V4 Flash) tailors your resume using strict anti-fabrication rules
4. A professional **two-column PDF resume** is generated — ready to send to recruiters

## Features

- **Single URL mode**: Process one job at a time
- **Batch mode**: Drop 10+ links into `inbox/` and process them all
- **No hallucination**: Strict guardrails prevent the LLM from inventing experience
- **Professional output**: Clean two-column PDF with proper typography, matching recruiter expectations
- **Respects your original resume**: Re-frames existing experience, never fabricates

## Quick Start

```bash
# 1. Clone and install
git clone <repo-url>
cd job-resume-tailor
pip install reportlab

# 2. Add your resume
# Edit resume.md with your actual experience

# 3. Set up API key
cp auth.example.json ~/.config/resume-tailor/auth.json
# Edit the key file with your OpenRouter API key
# Or set: export OPENROUTER_API_KEY=sk-or-...

# 4. Run it
python tailor.py https://linkedin.com/jobs/view/123
```

**Output**: `output/tailored_YYYYMMDD_HHMMSS_jobid.pdf`

### Batch Mode

```bash
# Drop links into inbox/
echo "https://linkedin.com/jobs/view/123" > inbox/job1.txt
echo "https://linkedin.com/jobs/view/456" > inbox/job2.txt

# Process all
python tailor.py --batch
```

## File Structure

```
.
├── tailor.py          # Main loop: fetch → tailor → PDF
├── resume_pdf.py      # PDF generator (two-column layout)
├── resume.md          # Your source-of-truth resume
├── auth.example.json  # API key template
├── inbox/             # Drop job URLs here for batch
├── output/            # Tailored PDFs land here
└── logs/              # Processing history
```

## How the Tailoring Works

The system uses a strict system prompt that enforces:

- **No fabricated experience**: If your resume doesn't match the job, it says so
- **Re-framing only**: Existing accomplishments are rewritten to emphasize relevance
- **Key Achievements section**: 3 existing wins highlighted for each role
- **Summary customization**: Rewritten to target the specific role + company
- **Bullet optimization**: Irrelevant bullets dropped, relevant ones promoted

## Requirements

- Python 3.10+
- `reportlab` (for PDF generation)
- OpenRouter API key (or any OpenAI-compatible endpoint)

Cost per run: ~$0.001 (DeepSeek V4 Flash + Kokoro TTS not needed for this)

## License

MIT