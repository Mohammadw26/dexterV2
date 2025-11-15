#!/bin/bash
# Manual testing script for DexterV2

set -e

echo "=========================================="
echo "DexterV2 Manual Testing Script"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check prerequisites
echo "1. Checking prerequisites..."
echo "----------------------------"

# Check Python
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo -e "${GREEN}✓${NC} Python: $PYTHON_VERSION"
else
    echo -e "${RED}✗${NC} Python3 not found"
    exit 1
fi

# Check Ollama
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Ollama is running"
else
    echo -e "${YELLOW}⚠${NC} Ollama not running (start with: ollama serve)"
fi

# Check Kubernetes
if command -v kubectl &> /dev/null; then
    if kubectl get pods > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} Kubernetes accessible"
    else
        echo -e "${YELLOW}⚠${NC} Kubernetes not accessible"
    fi
else
    echo -e "${YELLOW}⚠${NC} kubectl not found"
fi

echo ""
echo "2. Testing configuration..."
echo "----------------------------"

# Test config loading
python3 -c "
from src.config import settings
print(f'  Model: {settings.ollama_model}')
print(f'  API Port: {settings.api_port}')
print(f'  Log Level: {settings.log_level}')
" || echo -e "${RED}✗${NC} Config loading failed"

echo ""
echo "3. Testing kubeconfig detection..."
echo "-----------------------------------"

python3 -c "
from src.utils.kubeconfig_detector import get_kubeconfig_info
import json
info = get_kubeconfig_info()
print(f'  Will use: {info[\"will_use\"]}')
" || echo -e "${RED}✗${NC} Kubeconfig detection failed"

echo ""
echo "4. Testing API endpoints..."
echo "---------------------------"

API_URL="http://localhost:8000"

# Check if API is running
if curl -s "${API_URL}/health" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} API is running"
    
    # Test health endpoint
    echo "  Testing /health..."
    curl -s "${API_URL}/health" | python3 -m json.tool || echo -e "${RED}✗${NC} Health check failed"
    
    # Test root endpoint
    echo "  Testing /..."
    curl -s "${API_URL}/" | python3 -m json.tool || echo -e "${RED}✗${NC} Root endpoint failed"
    
    # Test query endpoint
    echo "  Testing /query..."
    curl -s -X POST "${API_URL}/query" \
        -H "Content-Type: application/json" \
        -d '{"query": "List available environments"}' \
        | python3 -m json.tool || echo -e "${RED}✗${NC} Query endpoint failed"
else
    echo -e "${YELLOW}⚠${NC} API not running (start with: ./run_api.sh)"
fi

echo ""
echo "5. Testing agent tools..."
echo "--------------------------"

python3 << 'EOF'
try:
    from src.agent.tools import list_available_environments
    result = list_available_environments()
    print(f"  {result}")
except Exception as e:
    print(f"  Error: {e}")
EOF

echo ""
echo "=========================================="
echo "Manual testing complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Start API: ./run_api.sh"
echo "2. Start Streamlit: ./run_streamlit.sh"
echo "3. Run automated tests: pytest"
echo "4. Check coverage: pytest --cov=src --cov-report=html"

