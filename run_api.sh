#!/bin/bash
# Script to run the FastAPI backend

# Activate virtual environment if it exists
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

# Set PYTHONPATH to include project root
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

echo "Starting DexterV2 FastAPI backend..."

# Use venv Python if available
if [ -f "venv/bin/python" ]; then
    venv/bin/python -m src.api.main
else
    python -m src.api.main
fi

