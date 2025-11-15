#!/bin/bash
# Comprehensive startup script for DexterV2

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}DexterV2 Startup Script${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Virtual environment not found. Running setup...${NC}"
    ./setup.sh
fi

# Activate virtual environment
echo -e "${GREEN}Activating virtual environment...${NC}"
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
else
    echo -e "${RED}✗${NC} Virtual environment not found. Please run ./setup.sh first"
    exit 1
fi

# Verify Python and dependencies
echo -e "${GREEN}Verifying dependencies...${NC}"

# Check for critical dependencies
MISSING_DEPS=()
if ! python -c "import fastapi" 2>/dev/null; then
    MISSING_DEPS+=("fastapi")
fi
if ! python -c "import streamlit" 2>/dev/null; then
    MISSING_DEPS+=("streamlit")
fi
if ! python -c "import langchain" 2>/dev/null; then
    MISSING_DEPS+=("langchain")
fi

if [ ${#MISSING_DEPS[@]} -gt 0 ]; then
    echo -e "${YELLOW}⚠${NC} Missing dependencies: ${MISSING_DEPS[*]}"
    echo -e "${BLUE}Installing dependencies (this may take a few minutes)...${NC}"
    
    # Upgrade pip first
    pip install --upgrade pip setuptools wheel
    
    # Install core packages first
    pip install python-dotenv pydantic pydantic-settings
    
    # Install LangChain packages (let pip resolve dependencies)
    pip install langchain langchain-community langchain-core langchain-ollama langgraph langsmith
    
    # Install API and web packages (critical)
    pip install fastapi "uvicorn[standard]" streamlit httpx
    
    # Install other packages
    pip install ollama sentence-transformers kubernetes
    
    # Try pyarrow/chromadb (optional)
    pip install pyarrow --only-binary :all: 2>/dev/null || pip install pyarrow 2>/dev/null || true
    pip install chromadb 2>/dev/null || echo "  Note: chromadb optional, continuing..."
    
    # Install utilities and testing
    pip install python-dateutil pyyaml tenacity pytest pytest-asyncio pytest-cov pytest-mock
    
    # Verify critical dependencies are now installed
    if ! python -c "import fastapi" 2>/dev/null; then
        echo -e "${RED}✗${NC} FastAPI installation failed"
        exit 1
    fi
    if ! python -c "import streamlit" 2>/dev/null; then
        echo -e "${RED}✗${NC} Streamlit installation failed"
        exit 1
    fi
    echo -e "${GREEN}✓${NC} Critical dependencies installed"
fi

# Check prerequisites
echo ""
echo -e "${BLUE}Checking prerequisites...${NC}"
echo "----------------------------"

# Check Ollama
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Ollama is running"
else
    echo -e "${RED}✗${NC} Ollama is not running"
    echo -e "${YELLOW}  Please start Ollama in another terminal:${NC}"
    echo -e "${YELLOW}  ollama serve${NC}"
    echo ""
    read -p "Press Enter to continue anyway, or Ctrl+C to exit..."
fi

# Check Kubernetes (optional)
if command -v kubectl &> /dev/null; then
    if kubectl get pods > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} Kubernetes accessible"
    else
        echo -e "${YELLOW}⚠${NC} Kubernetes not accessible (optional)"
    fi
else
    echo -e "${YELLOW}⚠${NC} kubectl not found (optional)"
fi

# Check .env file
if [ ! -f ".env" ]; then
    echo -e "${RED}✗${NC} .env file not found"
    echo -e "${YELLOW}  Creating .env from template...${NC}"
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo -e "${GREEN}✓${NC} .env file created. Please update it with your settings."
    else
        echo -e "${RED}✗${NC} .env.example not found"
        exit 1
    fi
else
    echo -e "${GREEN}✓${NC} .env file exists"
fi

echo ""
echo -e "${BLUE}Starting services...${NC}"
echo "----------------------------"

# Function to check if port is in use
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null 2>&1 ; then
        return 0
    else
        return 1
    fi
}

# Load API port from .env or use default
if [ -f ".env" ]; then
    API_PORT=$(grep "^API_PORT=" .env | cut -d '=' -f2 | tr -d '"' | tr -d "'" || echo "8000")
else
    API_PORT=8000
fi

# If port 8000 is in use, try alternative ports
if check_port $API_PORT; then
    echo -e "${YELLOW}⚠${NC} Port $API_PORT is already in use"
    echo -e "${YELLOW}  Trying alternative ports...${NC}"
    
    # Try ports 8001-8010
    for port in 8001 8002 8003 8004 8005 8006 8007 8008 8009 8010; do
        if ! check_port $port; then
            echo -e "${GREEN}✓${NC} Found available port: $port"
            API_PORT=$port
            # Update .env with new port
            if [ -f ".env" ]; then
                if grep -q "^API_PORT=" .env; then
                    sed -i.bak "s/^API_PORT=.*/API_PORT=$port/" .env
                else
                    echo "API_PORT=$port" >> .env
                fi
            fi
            break
        fi
    done
    
    if check_port $API_PORT; then
        echo -e "${RED}✗${NC} Could not find available port (tried 8000-8010)"
        echo -e "${YELLOW}  Please manually set API_PORT in .env to an available port${NC}"
        exit 1
    fi
fi

# Check Streamlit port
if check_port 8501; then
    echo -e "${RED}✗${NC} Port 8501 is already in use"
    echo -e "${YELLOW}  Please stop the service using port 8501${NC}"
    exit 1
fi

echo ""
echo -e "${GREEN}Starting FastAPI backend on port $API_PORT...${NC}"
echo "API will be available at: http://localhost:$API_PORT"
echo "API docs: http://localhost:$API_PORT/docs"
echo ""

# Export port for the API to use
export API_PORT=$API_PORT

# Ensure we're using the venv Python
PYTHON_CMD=$(which python)
if [[ "$PYTHON_CMD" != *"venv"* ]]; then
    PYTHON_CMD="venv/bin/python"
fi

# Set PYTHONPATH to include project root
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Start API in background
echo -e "${BLUE}Using Python: $PYTHON_CMD${NC}"
cd "$(pwd)" && $PYTHON_CMD -m src.api.main &
API_PID=$!

# Wait a bit for API to start
sleep 3

# Check if API started successfully
if ps -p $API_PID > /dev/null; then
    echo -e "${GREEN}✓${NC} FastAPI started (PID: $API_PID)"
else
    echo -e "${RED}✗${NC} FastAPI failed to start"
    exit 1
fi

echo ""
echo -e "${GREEN}Starting Streamlit frontend...${NC}"
echo "UI will be available at: http://localhost:8501"
echo ""

# Verify Streamlit is available
if ! python -c "import streamlit" 2>/dev/null; then
    echo -e "${RED}✗${NC} Streamlit is not installed"
    echo -e "${YELLOW}  Installing Streamlit...${NC}"
    pip install streamlit
    if ! python -c "import streamlit" 2>/dev/null; then
        echo -e "${RED}✗${NC} Failed to install Streamlit"
        exit 1
    fi
fi

# Start Streamlit (ensure it uses venv)
if [ -f "venv/bin/streamlit" ]; then
    STREAMLIT_CMD="venv/bin/streamlit"
elif command -v streamlit &> /dev/null && [[ "$(which streamlit)" == *"venv"* ]]; then
    STREAMLIT_CMD="streamlit"
else
    STREAMLIT_CMD="$PYTHON_CMD -m streamlit"
fi

echo -e "${BLUE}Using Streamlit: $STREAMLIT_CMD${NC}"

# Set PYTHONPATH to include project root
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Start Streamlit with proper Python path
cd "$(pwd)" && $STREAMLIT_CMD run src/streamlit_app.py &
STREAMLIT_PID=$!

# Wait a bit for Streamlit to start
sleep 3

# Check if Streamlit started successfully
if ps -p $STREAMLIT_PID > /dev/null; then
    echo -e "${GREEN}✓${NC} Streamlit started (PID: $STREAMLIT_PID)"
else
    echo -e "${RED}✗${NC} Streamlit failed to start"
    kill $API_PID 2>/dev/null || true
    exit 1
fi

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}✓${NC} DexterV2 is running!"
echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "${GREEN}Services:${NC}"
echo "  - FastAPI:  http://localhost:$API_PORT"
echo "  - API Docs: http://localhost:$API_PORT/docs"
echo "  - Streamlit: http://localhost:8501"
echo ""
echo -e "${YELLOW}Process IDs:${NC}"
echo "  - API: $API_PID"
echo "  - Streamlit: $STREAMLIT_PID"
echo ""
echo -e "${YELLOW}To stop services:${NC}"
echo "  kill $API_PID $STREAMLIT_PID"
echo ""
echo -e "${BLUE}Press Ctrl+C to stop all services${NC}"

# Wait for Ctrl+C
trap "echo ''; echo 'Stopping services...'; kill $API_PID $STREAMLIT_PID 2>/dev/null; exit" INT

# Keep script running
wait

