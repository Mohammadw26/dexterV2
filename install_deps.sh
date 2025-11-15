#!/bin/bash
# Dependency installation script with conflict resolution

set -e

echo "Installing DexterV2 dependencies..."
echo "===================================="

# Activate venv if it exists
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

# Upgrade pip and build tools
echo "Upgrading pip, setuptools, and wheel..."
pip install --upgrade pip setuptools wheel

# Install in stages to avoid conflicts
echo ""
echo "Stage 1: Core dependencies..."
pip install python-dotenv pydantic pydantic-settings

echo ""
echo "Stage 2: LangChain ecosystem..."
pip install langchain langchain-community langchain-core langchain-ollama langgraph langsmith

echo ""
echo "Stage 3: LLM and embeddings..."
pip install ollama sentence-transformers

echo ""
echo "Stage 3b: ChromaDB (optional, may require system dependencies)..."
echo "  If this fails, see CHROMADB_FIX.md for solutions"
# Try to install pyarrow with pre-built wheels first
pip install pyarrow --only-binary :all: 2>/dev/null || {
    echo "  Pre-built pyarrow wheel not available, trying from source..."
    pip install pyarrow || echo "  Warning: pyarrow installation failed"
}
# Install chromadb (may take time to build or fail on some systems)
pip install chromadb || {
    echo "  Warning: chromadb installation failed"
    echo "  The app will work without RAG features"
    echo "  See CHROMADB_FIX.md for installation help"
}

echo ""
echo "Stage 4: Kubernetes..."
pip install kubernetes

echo ""
echo "Stage 5: API and web (critical)..."
pip install fastapi "uvicorn[standard]" streamlit httpx

# Verify critical packages
echo "Verifying critical packages..."
python -c "import fastapi" || { echo "ERROR: FastAPI installation failed"; exit 1; }
python -c "import streamlit" || { echo "ERROR: Streamlit installation failed"; exit 1; }
echo "✓ Critical packages verified"

echo ""
echo "Stage 6: Utilities..."
pip install python-dateutil pyyaml tenacity

echo ""
echo "Stage 7: Testing..."
pip install pytest pytest-asyncio pytest-cov pytest-mock

echo ""
echo "===================================="
echo "✓ Dependencies installed successfully!"
echo "===================================="

