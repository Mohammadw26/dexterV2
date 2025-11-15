#!/bin/bash
# Setup script for DexterV2

echo "Setting up DexterV2..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create .env file from .env.example if it doesn't exist
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        echo "Creating .env file from .env.example template..."
        cp .env.example .env
        echo ".env file created from .env.example. Please update it with your configuration."
    else
        echo "Warning: .env.example not found. Creating basic .env file..."
        cat > .env << EOF
# LangSmith Configuration
LANGCHAIN_API_KEY=
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=dexter-v2

# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=gemma2:2b

# ChromaDB Configuration
CHROMA_PERSIST_DIRECTORY=./chroma_db

# Kubernetes Configuration
KUBECONFIG_PATH=

# Application Configuration
LOG_LEVEL=INFO
API_HOST=0.0.0.0
API_PORT=8000
EOF
        echo ".env file created. Please update it with your configuration."
    fi
else
    echo ".env file already exists. Skipping creation."
fi

# Create chroma_db directory
mkdir -p chroma_db

# Make scripts executable
chmod +x run_api.sh
chmod +x run_streamlit.sh

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Make sure Ollama is running: ollama serve"
echo "2. Pull the model: ollama pull gemma2:2b"
echo "3. Update .env with your LangSmith API key (optional)"
echo "4. Start the API: ./run_api.sh"
echo "5. Start Streamlit (in another terminal): ./run_streamlit.sh"

