# Usage Guide

## Quick Start

### 1. Prerequisites Setup

```bash
# Install Ollama (if not already installed)
# macOS: brew install ollama
# Linux: curl -fsSL https://ollama.com/install.sh | sh

# Start Ollama service
ollama serve

# Pull the model (in another terminal)
ollama pull gemma2:2b
# OR if you have gemma3:270m available:
# ollama pull gemma3:270m
```

### 2. Project Setup

```bash
# Run setup script
./setup.sh

# Or manually:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configuration

Edit `.env` file:
- Set `OLLAMA_MODEL` to your preferred model (e.g., `gemma3:270m`)
- Add `LANGCHAIN_API_KEY` if you want LangSmith monitoring
- Configure `KUBECONFIG_PATH` if using custom kubeconfig

### 4. Start Services

**Terminal 1 - FastAPI Backend:**
```bash
./run_api.sh
# Or: python -m src.api.main
```

**Terminal 2 - Streamlit Frontend:**
```bash
./run_streamlit.sh
# Or: streamlit run src/streamlit_app.py
```

### 5. Access the Application

- Streamlit UI: http://localhost:8501
- FastAPI Docs: http://localhost:8000/docs
- FastAPI Health: http://localhost:8000/health

## Example Queries

### Version Comparison
```
"Which microservices in QAT have mismatched versions compared to PROD?"
```

### ConfigMap Analysis
```
"Show me all configmaps missing telemetry flags."
```

### Environment Summary
```
"Summarize the PROD environment"
"Get all pods in QAT environment"
```

### Version Comparison
```
"Compare versions between QAT and PROD"
```

## API Usage

### Using curl

```bash
# Query the agent
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Which microservices in QAT have mismatched versions compared to PROD?",
    "environment": "qat"
  }'
```

### Using Python

```python
import httpx

response = httpx.post(
    "http://localhost:8000/query",
    json={
        "query": "Show me all configmaps missing telemetry flags",
        "environment": "prod"
    }
)
print(response.json())
```

## Troubleshooting

### Ollama Connection Issues
- Ensure Ollama is running: `ollama serve`
- Check model availability: `ollama list`
- Test model: `ollama run gemma2:2b`

### Kubernetes Connection Issues
- Verify kubectl access: `kubectl get pods`
- Check kubeconfig: `kubectl config view`
- For minikube: `minikube status`

### ChromaDB Issues
- Check directory permissions: `ls -la chroma_db/`
- Clear and rebuild: `rm -rf chroma_db/`

## MCP (Model Context Protocol) Integration

The project is designed to support MCP integration. Currently, the agent uses direct function calling through LangChain tools. For full MCP support, you may need to:

1. Install MCP SDK if available
2. Configure MCP server endpoints
3. Update agent configuration to use MCP protocol

Note: MCP integration can be added as an enhancement to the current architecture.

