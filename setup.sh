#!/bin/bash
# Job Resume Tailor — Setup

echo "🔧 Installing dependencies..."
pip3 install --break-system-packages --quiet beautifulsoup4 lxml 2>/dev/null || true

echo "📄 Copying resume..."
cp ~/.openclaw/workspace/resumes/resume-tailored.md ~/projects/job-resume-tailor/resume.md

echo "✅ Ready."
echo ""
echo "─── USAGE ───"
echo ""
echo "Single URL:"
echo "  python3 ~/projects/job-resume-tailor/tailor.py https://linkedin.com/jobs/view/123"
echo ""
echo "Batch (drop URLs into inbox/):"
echo "  echo 'https://linkedin.com/jobs/view/123' > ~/projects/job-resume-tailor/inbox/job1.txt"
echo "  python3 ~/projects/job-resume-tailor/tailor.py --batch"
echo ""
echo "Watch mode (auto-poll every 30s):"
echo "  python3 ~/projects/job-resume-tailor/tailor.py --watch"
echo ""
echo "Telegram:"
echo "  Just send me job links in this chat and I'll process them."