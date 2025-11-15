# DexterV2 Project Summary

## Overview

DexterV2 is a complete Agentic AI assistant for analyzing and validating Kubernetes/OCP environments. It uses a LangGraph ReAct agent with function calling to answer natural language queries about Kubernetes clusters.

## Architecture

### Components

1. **LangGraph ReAct Agent** (`src/agent/agent.py`)
   - Implements ReAct pattern with function calling
   - Uses Ollama LLM (gemma2:2b or gemma3:270m)
   - LangSmith integration for tracing

2. **Kubernetes Client** (`src/kubernetes/client.py`)
   - Wraps Kubernetes Python client
   - Provides methods for pods, configmaps, version comparison
   - Environment-aware filtering

3. **RAG System** (`src/rag/vector_store.py`)
   - ChromaDB for vector storage
   - Sentence transformers for embeddings
   - Knowledge base updates from K8s data

4. **FastAPI Backend** (`src/api/main.py`)
   - REST API endpoints
   - Query processing
   - Health checks

5. **Streamlit Frontend** (`src/streamlit_app.py`)
   - Interactive web UI
   - Query interface
   - Response visualization

### Data Flow

```
User Query → Streamlit/FastAPI → LangGraph Agent → Tool Selection → 
K8s API → Data Retrieval → RAG Enhancement → LLM Response → User
```

## Key Features

✅ **ReAct Agent with Function Calling**
- LangGraph-based agent orchestration
- Dynamic tool selection
- Multi-step reasoning

✅ **Kubernetes Integration**
- Pod state queries
- ConfigMap analysis
- Version comparison across environments
- Environment filtering (QAT, PROD, PET, DEV)

✅ **RAG System**
- ChromaDB vector store
- Semantic search
- Knowledge base updates

✅ **Local LLM**
- Ollama integration
- Privacy-preserving
- Configurable models

✅ **Monitoring**
- LangSmith tracing
- Structured logging
- Performance metrics

✅ **Best Practices**
- OOP design patterns
- Pydantic validation
- Type hints
- Error handling
- Configuration management

## Tools Available to Agent

1. `get_pods` - Fetch pod information
2. `get_configmaps` - Fetch ConfigMap data
3. `compare_versions` - Compare service versions
4. `get_configmaps_missing_telemetry` - Find ConfigMaps without telemetry
5. `get_environment_summary` - Get environment overview

## Out-of-Context Handling

The agent is configured to redirect users who ask questions unrelated to Kubernetes environments. The system prompt explicitly instructs the agent to:
- Focus on Kubernetes/OCP environment queries
- Gently redirect off-topic questions
- Provide helpful guidance on appropriate query types

## Tech Stack Summary

- **Python 3.9+**
- **LangChain & LangGraph** - Agent framework
- **ChromaDB** - Vector database
- **Ollama** - Local LLM
- **FastAPI** - REST API
- **Streamlit** - Web UI
- **LangSmith** - Monitoring
- **Pydantic** - Validation
- **Kubernetes Python Client** - K8s API

## Project Structure

```
DexterV2/
├── src/
│   ├── agent/          # LangGraph ReAct agent
│   ├── api/            # FastAPI backend
│   ├── kubernetes/     # K8s client wrapper
│   ├── models/         # Pydantic schemas
│   ├── rag/            # ChromaDB RAG system
│   ├── utils/          # Utilities (logging)
│   └── streamlit_app.py
├── requirements.txt
├── setup.sh
├── run_api.sh
├── run_streamlit.sh
├── README.md
└── USAGE.md
```

## Next Steps

1. Run `./setup.sh` to install dependencies
2. Configure `.env` file
3. Start Ollama: `ollama serve`
4. Pull model: `ollama pull gemma2:2b`
5. Start API: `./run_api.sh`
6. Start Streamlit: `./run_streamlit.sh`

## MCP Integration Note

The project architecture supports MCP (Model Context Protocol) integration. Currently uses direct LangChain tool calling. MCP can be added as an enhancement layer for standardized model context communication.

