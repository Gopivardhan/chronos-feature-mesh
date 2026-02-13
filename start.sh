#!/bin/bash

# Chronos-Feature-Mesh Quick Start Script
# This script sets up the environment and starts the application

set -e

echo "========================================"
echo "Chronos-Feature-Mesh Quick Start"
echo "========================================"
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python $python_version"

# Check if Python 3.11+ is available
if ! python3 -c 'import sys; exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
    echo "⚠️  WARNING: Python 3.11+ is recommended"
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo ""
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "✓ Virtual environment created"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✓ Dependencies installed"

# Run tests
echo ""
echo "Running quick validation..."
python -m pytest tests/ -v --tb=short -x

if [ $? -eq 0 ]; then
    echo ""
    echo "✓ All tests passed!"
    echo ""
    echo "========================================"
    echo "Starting Chronos-Feature-Mesh Server"
    echo "========================================"
    echo ""
    echo "Server will be available at:"
    echo "  - API: http://localhost:8000"
    echo "  - Docs: http://localhost:8000/docs"
    echo ""
    echo "Press Ctrl+C to stop the server"
    echo ""
    
    # Start the server
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
else
    echo ""
    echo "✗ Tests failed. Please check the errors above."
    exit 1
fi
