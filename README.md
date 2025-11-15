# DexterV2 - Kubernetes Environment Analysis Agent

An Agentic AI assistant that can analyze and validate live Kubernetes/OCP environments, fetch configmaps, pod states, and version info, and answer natural-language queries.

## Features

- 🔍 **Natural Language Queries**: Ask questions about Kubernetes environments in plain English
- 🤖 **ReAct Agent**: Powered by LangGraph with function calling capabilities
- 📊 **Environment Analysis**: Compare versions, check pod states, analyze ConfigMaps
- 🔄 **RAG System**: ChromaDB-based retrieval augmented generation
- 🚀 **Local LLM**: Uses Ollama with Gemma2 model for privacy and speed
- 📈 **LangSmith Integration**: Monitoring and tracing for agent operations
- 🌐 **Dual Interface**: FastAPI backend + Streamlit frontend

## Tech Stack

- **Python 3.9+**
- **LangChain & LangGraph**: Agent orchestration
- **ChromaDB**: Vector database for RAG
- **Ollama**: Local LLM inference (Gemma2:2b)
- **FastAPI**: REST API backend
- **Streamlit**: Web UI frontend
- **LangSmith**: Monitoring and observability
- **Pydantic**: Data validation
- **Kubernetes Python Client**: K8s API interactions

## Installation

### Prerequisites

1. **Python 3.9+**
2. **Ollama** installed and running with Gemma2 model:
   ```bash
   ollama pull gemma2:2b
   ```
3. **Kubernetes cluster** (minikube or other) with kubectl configured
4. **LangSmith API key** (optional, for monitoring)

### Setup

1. Clone the repository:
   ```bash
   cd /Users/wattadm/pythonTutorials/DexterV2
   ```

2. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment:
   ```bash
   # .env file will be created automatically from .env.example during setup
   # Or manually: cp .env.example .env
   # Edit .env with your configuration (especially OLLAMA_MODEL and LANGCHAIN_API_KEY)
   ```

5. Ensure Ollama is running:
   ```bash
   ollama serve
   ```

## Usage

### Quick Start

**Option 1: Automated startup (recommended)**
```bash
./start.sh
```
This will start both API and Streamlit automatically.

**Option 2: Manual startup**

**Terminal 1 - Start FastAPI Backend:**
```bash
./run_api.sh
# OR
python -m src.api.main
# OR
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Start Streamlit Frontend:**
```bash
./run_streamlit.sh
# OR
streamlit run src/streamlit_app.py
```

### Access Points

- **Streamlit UI**: http://localhost:8501
- **FastAPI API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

> **Note:** See `START.md` for detailed startup instructions and troubleshooting.

### Example Queries

- "Which microservices in QAT have mismatched versions compared to PROD?"
- "Compare versions across QAT, staging, and PROD environments"
- "Show me all configmaps missing telemetry flags in staging"
- "Compare service versions between dev, test, and prod"
- "Which services have different versions in qat, staging, and production?"
- "Get all pods in QAT environment"
- "Compare versions between QAT and PROD"

## Project Structure

```
DexterV2/
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration management
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py         # Pydantic models
│   ├── kubernetes/
│   │   ├── __init__.py
│   │   └── client.py          # K8s client wrapper
│   ├── rag/
│   │   ├── __init__.py
│   │   └── vector_store.py    # ChromaDB RAG system
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── agent.py           # LangGraph ReAct agent
│   │   └── tools.py           # Agent tools/functions
│   ├── api/
│   │   ├── __init__.py
│   │   └── main.py            # FastAPI application
│   ├── utils/
│   │   ├── __init__.py
│   │   └── logger.py          # Logging configuration
│   └── streamlit_app.py       # Streamlit frontend
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Configuration

The project uses `.env` file for configuration. A template `.env.example` is provided with all available options.

### Key Environment Variables

**Required:**
- `OLLAMA_MODEL`: Model name (e.g., gemma2:2b, gemma3:270m)

**Optional but Recommended:**
- `LANGCHAIN_API_KEY`: LangSmith API key for monitoring (get from https://smith.langchain.com/)
- `LANGCHAIN_TRACING_V2`: Enable/disable LangSmith tracing (default: true)
- `LANGCHAIN_PROJECT`: Project name in LangSmith (default: dexter-v2)

**Ollama Configuration:**
- `OLLAMA_BASE_URL`: Ollama server URL (default: http://localhost:11434)

**ChromaDB Configuration:**
- `CHROMA_PERSIST_DIRECTORY`: ChromaDB storage path (default: ./chroma_db)

**Kubernetes Configuration:**
- `KUBECONFIG_PATH`: Path to kubeconfig file (optional, uses default if empty)

**Application Configuration:**
- `LOG_LEVEL`: Logging level - DEBUG, INFO, WARNING, ERROR, CRITICAL (default: INFO)
- `API_HOST`: FastAPI server host (default: 0.0.0.0)
- `API_PORT`: FastAPI server port (default: 8000)

### Setting Up .env File

**Important:**
- `.env.example` is a **template** with placeholder values (e.g., `your_langsmith_api_key_here`)
  - This file is **committed to version control** to show developers what keys are needed
- `.env` contains your **actual configuration values** (including secrets)
  - This file is **NOT committed** (listed in `.gitignore`)
  - You must create this file locally

**Setup Steps:**
1. Copy the template: `cp .env.example .env`
2. Edit `.env` with your actual values (API keys, paths, etc.)
3. The application automatically loads configuration from `.env` on startup
4. Environment validation runs on startup and will warn about missing or invalid settings

## Architecture

### Agent Flow

1. **User Query** → Streamlit/FastAPI
2. **Agent Processing** → LangGraph ReAct agent
3. **Tool Selection** → Agent decides which K8s tools to use
4. **K8s API Calls** → Fetch real cluster data
5. **RAG Enhancement** → Retrieve relevant context from ChromaDB
6. **LLM Response** → Ollama generates answer
7. **Response** → Return to user

### Tools Available

- `get_pods`: Fetch pod information
- `get_configmaps`: Fetch ConfigMap data
- `compare_versions`: Compare service versions between environments
- `get_configmaps_missing_telemetry`: Find ConfigMaps without telemetry
- `get_environment_summary`: Get environment overview

## Best Practices

- **OOP Design**: Classes for K8s client, agent, vector store
- **Type Safety**: Pydantic models for validation
- **Error Handling**: Comprehensive exception handling
- **Logging**: Structured logging throughout
- **Separation of Concerns**: Modular architecture
- **Configuration Management**: Environment-based config

## Troubleshooting

### Ollama Connection Issues
- Ensure Ollama is running: `ollama serve`
- Check model is available: `ollama list`
- Verify OLLAMA_BASE_URL in .env

### Kubernetes Connection Issues
- Verify kubectl is configured: `kubectl get pods`
- Check KUBECONFIG_PATH if using custom config
- Ensure cluster is accessible

### ChromaDB Issues
- Check CHROMA_PERSIST_DIRECTORY permissions
- Ensure directory exists and is writable

## License

MIT License

## Contributing

Contributions welcome! Please follow best practices and OOP principles.

