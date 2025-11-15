# Environment Configuration Setup

## Overview

The project uses `.env` files for configuration management. The configuration is automatically loaded using Pydantic Settings, which reads from:
1. Environment variables (highest priority)
2. `.env` file in the project root
3. Default values defined in `src/config.py`

## Files

### `.env.example` (Template)
- Template file with all available configuration options
- **MUST be committed to version control** (NOT in `.gitignore`)
- Contains placeholder values (e.g., `your_langsmith_api_key_here`)
- Shows developers what keys and values are needed
- Safe to share publicly (no real secrets)

### `.env` (Actual Configuration)
- Your local configuration file with actual values
- **MUST NOT be committed** (listed in `.gitignore`)
- Contains your real API keys, secrets, and configuration
- Created automatically by `setup.sh` or manually: `cp .env.example .env`
- Fill in actual values after copying from `.env.example`

## Configuration Options

### LangSmith Configuration
```bash
LANGCHAIN_API_KEY=your_api_key_here          # Optional: For monitoring
LANGCHAIN_TRACING_V2=true                     # Enable/disable tracing
LANGCHAIN_PROJECT=dexter-v2                   # Project name in LangSmith
```

### Ollama Configuration
```bash
OLLAMA_BASE_URL=http://localhost:11434       # Ollama server URL
OLLAMA_MODEL=gemma2:2b                        # Model name (required)
```

### ChromaDB Configuration
```bash
CHROMA_PERSIST_DIRECTORY=./chroma_db         # Vector store directory
```

### Kubernetes Configuration
```bash
KUBECONFIG_PATH=                              # Optional: Custom kubeconfig path
```

### Application Configuration
```bash
LOG_LEVEL=INFO                                # DEBUG, INFO, WARNING, ERROR, CRITICAL
API_HOST=0.0.0.0                              # FastAPI host
API_PORT=8000                                 # FastAPI port
```

## How It Works

### 1. Configuration Loading (`src/config.py`)
- Uses `pydantic_settings.BaseSettings` to load configuration
- Automatically reads from `.env` file
- Supports environment variable overrides
- Validates empty strings and converts them to `None` for optional fields

### 2. Environment Validation (`src/utils/env_validator.py`)
- Validates configuration on startup
- Checks for required settings
- Warns about missing optional settings
- Prints configuration summary (without sensitive data)

### 3. Usage in Application
All modules import the global `settings` object:
```python
from src.config import settings

# Use settings
model = settings.ollama_model
api_port = settings.api_port
```

## Setup Process

### Automatic Setup
```bash
./setup.sh
```
This script:
1. Creates virtual environment
2. Installs dependencies
3. Copies `.env.example` to `.env` if it doesn't exist
4. Creates necessary directories

### Manual Setup
```bash
# Copy template
cp .env.example .env

# Edit with your values
nano .env  # or use your preferred editor
```

## Best Practices

1. **Never commit `.env`** - It contains sensitive information
2. **Always commit `.env.example`** - It's the template for others
3. **Use environment variables for CI/CD** - Override `.env` values
4. **Validate on startup** - The application validates configuration automatically
5. **Document new settings** - Update both `.env.example` and `src/config.py`

## Troubleshooting

### Configuration not loading?
- Check that `.env` file exists in project root
- Verify file permissions: `ls -la .env`
- Check for syntax errors (no spaces around `=`)

### Empty strings not working?
- The validator automatically converts empty strings to `None`
- For optional fields, leave them empty or set to empty string

### Environment variables not overriding?
- Environment variables have highest priority
- Check: `echo $LANGCHAIN_API_KEY`
- Restart the application after setting env vars

## Example .env File

```bash
# Minimal configuration
OLLAMA_MODEL=gemma2:2b
LANGCHAIN_API_KEY=ls_abc123...
LOG_LEVEL=INFO

# All other settings use defaults
```

## Integration Points

The configuration is used in:
- `src/api/main.py` - FastAPI server settings
- `src/agent/agent.py` - Ollama LLM configuration
- `src/rag/vector_store.py` - ChromaDB settings
- `src/kubernetes/client.py` - Kubeconfig path
- `src/utils/logger.py` - Logging level

