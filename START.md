# How to Start DexterV2 Application

## Quick Start (TL;DR)

```bash
# 1. Setup (first time only)
./setup.sh

# 2. Start Ollama (if not running)
ollama serve

# 3. Pull model (first time only)
ollama pull gemma2:2b

# 4. Start API (Terminal 1)
./run_api.sh

# 5. Start Streamlit (Terminal 2)
./run_streamlit.sh
```

## Detailed Startup Guide

### Step 1: Initial Setup (First Time Only)

```bash
# Run the setup script
./setup.sh
```

This will:
- Create virtual environment
- Install all dependencies
- Create `.env` file from template
- Set up necessary directories

**Or manually:**
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env with your settings
```

### Step 2: Configure Environment

Edit `.env` file:
```bash
nano .env  # or use your preferred editor
```

**Minimum required:**
- `OLLAMA_MODEL=gemma2:2b` (or your preferred model)
- `OLLAMA_BASE_URL=http://localhost:11434`

**Optional:**
- `LANGCHAIN_API_KEY` - For LangSmith monitoring
- `KUBECONFIG_PATH` - If using custom kubeconfig

### Step 3: Start Ollama

Ollama must be running before starting the application.

**Check if Ollama is running:**
```bash
curl http://localhost:11434/api/tags
```

**Start Ollama:**
```bash
# In a separate terminal
ollama serve
```

**Pull the model (first time only):**
```bash
ollama pull gemma2:2b
# OR
ollama pull gemma3:270m  # if you prefer this model
```

**Verify model is available:**
```bash
ollama list
```

### Step 4: Verify Kubernetes Access (Optional)

If you plan to query Kubernetes clusters:

```bash
# Check kubectl access
kubectl get pods

# Verify kubeconfig
kubectl config current-context
```

The application will auto-detect your kubeconfig if not specified.

### Step 5: Start FastAPI Backend

**Terminal 1:**
```bash
# Activate virtual environment (if not already active)
source venv/bin/activate

# Start API using script
./run_api.sh

# OR manually
python -m src.api.main

# OR using uvicorn directly
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Expected output:**
```
Starting FastAPI application...
Kubernetes client initialized
Kubernetes agent initialized
INFO:     Uvicorn running on http://0.0.0.0:8000
```

**Verify API is running:**
```bash
curl http://localhost:8000/health
# Should return: {"status":"healthy"}
```

**Access API documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Step 6: Start Streamlit Frontend

**Terminal 2 (new terminal):**
```bash
# Activate virtual environment
source venv/bin/activate

# Start Streamlit using script
./run_streamlit.sh

# OR manually
streamlit run src/streamlit_app.py
```

**Expected output:**
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

**Access the UI:**
- Open browser: http://localhost:8501

## Verification Checklist

After starting both services, verify:

- [ ] Ollama is running: `curl http://localhost:11434/api/tags`
- [ ] API health check: `curl http://localhost:8000/health`
- [ ] API docs accessible: http://localhost:8000/docs
- [ ] Streamlit UI loads: http://localhost:8501
- [ ] Can submit a query in Streamlit UI

## Test Queries

Once everything is running, try these queries:

1. **List environments:**
   ```
   "List all available environments"
   ```

2. **Get pods:**
   ```
   "Get all pods in qat environment"
   ```

3. **Compare versions:**
   ```
   "Compare versions between qat and prod"
   ```

4. **ConfigMap analysis:**
   ```
   "Show configmaps missing telemetry flags"
   ```

## Troubleshooting

### Ollama Connection Issues

**Problem:** `Connection refused` or `Failed to connect to Ollama`

**Solutions:**
```bash
# Check if Ollama is running
ps aux | grep ollama

# Start Ollama
ollama serve

# Verify Ollama is accessible
curl http://localhost:11434/api/tags

# Check OLLAMA_BASE_URL in .env matches your Ollama URL
```

### Kubernetes Connection Issues

**Problem:** `Failed to initialize Kubernetes client`

**Solutions:**
```bash
# Verify kubectl works
kubectl get pods

# Check kubeconfig
kubectl config view

# For minikube
minikube status
minikube kubectl -- get pods
```

### Port Already in Use

**Problem:** `Address already in use`

**Solutions:**
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill -9 <PID>

# OR change port in .env
API_PORT=8001
```

### Module Not Found Errors

**Problem:** `ModuleNotFoundError`

**Solutions:**
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt

# Check Python path
python --version
which python
```

### Environment Variables Not Loading

**Problem:** Configuration not being read

**Solutions:**
```bash
# Verify .env file exists
ls -la .env

# Check .env file location (should be in project root)
pwd

# Test config loading
python -c "from src.config import settings; print(settings.ollama_model)"
```

## Running in Background

### Using screen

```bash
# Start API in screen
screen -S dexter-api
./run_api.sh
# Press Ctrl+A then D to detach

# Start Streamlit in screen
screen -S dexter-streamlit
./run_streamlit.sh
# Press Ctrl+A then D to detach

# Reattach later
screen -r dexter-api
screen -r dexter-streamlit
```

### Using tmux

```bash
# Start API in tmux
tmux new-session -d -s dexter-api './run_api.sh'

# Start Streamlit in tmux
tmux new-session -d -s dexter-streamlit './run_streamlit.sh'

# Attach later
tmux attach -t dexter-api
tmux attach -t dexter-streamlit
```

## Production Deployment

For production, use a process manager:

**Using systemd:**
```ini
[Unit]
Description=DexterV2 API
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/DexterV2
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/python -m src.api.main
Restart=always

[Install]
WantedBy=multi-user.target
```

**Using Docker:**
```dockerfile
# See Dockerfile.example for full setup
docker-compose up -d
```

## Quick Reference

| Service | Command | URL |
|---------|---------|-----|
| Ollama | `ollama serve` | http://localhost:11434 |
| FastAPI | `./run_api.sh` | http://localhost:8000 |
| Streamlit | `./run_streamlit.sh` | http://localhost:8501 |
| API Docs | - | http://localhost:8000/docs |
| Health | `curl http://localhost:8000/health` | - |

## Next Steps

After starting the application:

1. ✅ Test with a simple query
2. ✅ Explore API documentation at `/docs`
3. ✅ Try different query types
4. ✅ Check LangSmith traces (if configured)
5. ✅ Review logs for any issues

For more information, see:
- `USAGE.md` - Usage examples
- `TESTING.md` - Testing guide
- `README.md` - Full documentation

