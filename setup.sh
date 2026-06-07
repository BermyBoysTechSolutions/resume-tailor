#!/bin/bash
# JobWeaver — Setup

echo "🔧 Installing dependencies..."
pip3 install --break-system-packages --quiet reportlab 2>/dev/null || true

echo "📄 Checking resume.md..."
if [ ! -f "resume.md" ]; then
    echo "⚠️  No resume.md found. Copy RESUME_TEMPLATE.md to resume.md and fill it in."
    echo "   cp RESUME_TEMPLATE.md resume.md"
fi

echo "✅ JobWeaver ready."
echo ""
echo "─── USAGE ───"
echo ""
echo "Autonomous scout (finds jobs for you):"
echo "  python3 scout.py"
echo ""
echo "Single job URL:"
echo "  python3 tailor.py https://linkedin.com/jobs/view/123"
echo ""
echo "Batch mode (drop URLs into inbox/):"
echo "  echo 'https://linkedin.com/jobs/view/123' > inbox/job1.txt"
echo "  python3 tailor.py --batch"