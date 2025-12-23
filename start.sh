#!/bin/bash
# RFP Responder - Startup Script

cd "$(dirname "$0")"

# Activate virtual environment
source venv/bin/activate

# Check for API key
if [ -z "$ANTHROPIC_API_KEY" ]; then
    # Try to load from .env
    if [ -f .env ]; then
        export $(grep -v '^#' .env | xargs)
    fi
fi

if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "ERROR: ANTHROPIC_API_KEY not set!"
    echo ""
    echo "Please add your API key to .env file:"
    echo "  ANTHROPIC_API_KEY=sk-ant-your-key-here"
    echo ""
    echo "Get a key at: https://console.anthropic.com/"
    exit 1
fi

echo "Starting RFP Responder..."
echo "Server will be available at: http://0.0.0.0:8000"
echo ""

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
