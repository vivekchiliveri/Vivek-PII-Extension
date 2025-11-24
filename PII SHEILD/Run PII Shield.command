#!/bin/bash

# Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "============================================"
echo "🛡️  Starting PII Shield..."
echo "============================================"

# Check if venv is valid (must have bin/activate on Mac)
if [ -d "venv" ] && [ ! -f "venv/bin/activate" ]; then
    echo "⚠️  Detected invalid virtual environment (possible Windows sync)."
    echo "♻️  Recreating virtual environment for Mac..."
    rm -rf venv
fi

# Check if venv exists, if not run setup
if [ ! -d "venv" ]; then
    echo "⚙️  First time setup (or repair)..."
    chmod +x setup_mac.sh
    ./setup_mac.sh
fi

# Double check
if [ ! -f "venv/bin/activate" ]; then
    echo "❌ Setup failed. Could not create virtual environment."
    read -p "Press Enter to exit..."
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Run the application
echo "🚀 Launching Python Application..."
python main.py

# If it crashed, check if it was due to missing modules
EXIT_CODE=$?
if [ $EXIT_CODE -ne 0 ]; then
    echo ""
    echo "⚠️  Application crashed. Checking for missing dependencies..."
    echo "📦 Installing/Updating requirements..."
    pip install -r requirements.txt
    
    echo ""
    echo "🚀 Relaunching..."
    python main.py
fi

# Keep window open if it crashes again
echo ""
echo "Application closed."
read -p "Press Enter to exit..."
