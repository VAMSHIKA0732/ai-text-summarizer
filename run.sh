#!/usr/bin/env bash
set -e

echo "============================================================"
echo "  AI Text Summarizer — Starting Application"
echo "============================================================"
echo

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: python3 not found. Install Python 3.10+ first."
    exit 1
fi

echo "Installing / verifying dependencies..."
pip install -r requirements.txt --quiet

echo
echo "Starting Flask server at http://127.0.0.1:5000"
echo "Press CTRL+C to stop."
echo

cd backend
python3 app.py
