#!/bin/bash
# Script to run the Streamlit frontend

# Activate virtual environment if it exists
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

# Set PYTHONPATH to include project root
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Check if streamlit is installed
if ! python -c "import streamlit" 2>/dev/null; then
    echo "Streamlit not found. Installing..."
    pip install streamlit
fi

echo "Starting DexterV2 Streamlit frontend..."

# Use venv Python/streamlit if available
if [ -f "venv/bin/streamlit" ]; then
    venv/bin/streamlit run src/streamlit_app.py
elif [ -f "venv/bin/python" ]; then
    venv/bin/python -m streamlit run src/streamlit_app.py
else
    streamlit run src/streamlit_app.py
fi

