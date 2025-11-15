#!/bin/bash
# Fix for chromadb/pyarrow installation issues on macOS

set -e

echo "Installing system dependencies for chromadb..."
echo "=============================================="

# Check OS
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "Detected macOS"
    
    # Check if Homebrew is installed
    if command -v brew &> /dev/null; then
        echo "Installing Arrow via Homebrew..."
        brew install apache-arrow
        
        # Set environment variables for building
        export ARROW_HOME=$(brew --prefix apache-arrow)
        export CMAKE_PREFIX_PATH=$ARROW_HOME:$CMAKE_PREFIX_PATH
        
        echo "Arrow installed at: $ARROW_HOME"
    else
        echo "Homebrew not found. Installing via pip with pre-built wheels..."
    fi
fi

# Activate venv if it exists
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

echo ""
echo "Installing pyarrow..."
# Try to install pre-built wheel first
pip install --upgrade pip
pip install pyarrow --only-binary :all: || {
    echo "Pre-built wheel not available, trying to build from source..."
    # Install build dependencies
    pip install cmake numpy
    pip install pyarrow
}

echo ""
echo "Installing chromadb..."
pip install chromadb

echo ""
echo "=============================================="
echo "✓ chromadb installation complete!"
echo "=============================================="

