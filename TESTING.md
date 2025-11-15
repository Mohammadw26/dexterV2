# Testing Guide for DexterV2

## Overview

This guide covers all aspects of testing the DexterV2 application, including unit tests, integration tests, manual testing, and end-to-end testing.

## Test Structure

```
tests/
├── __init__.py
├── conftest.py              # Pytest configuration and fixtures
├── unit/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_models.py
│   ├── test_kubeconfig_detector.py
│   └── test_env_validator.py
├── integration/
│   ├── __init__.py
│   ├── test_api.py
│   ├── test_agent.py
│   └── test_kubernetes_client.py
└── e2e/
    ├── __init__.py
    └── test_workflow.py
```

## Running Tests

### Install Test Dependencies

```bash
pip install -r requirements.txt
```

### Run All Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/unit/test_config.py

# Run specific test
pytest tests/unit/test_config.py::test_settings_load
```

### Run Tests by Category

```bash
# Unit tests only
pytest tests/unit/

# Integration tests only
pytest tests/integration/

# End-to-end tests
pytest tests/e2e/
```

## Test Types

### 1. Unit Tests

Test individual components in isolation.

**Example:**
```python
def test_config_loading():
    from src.config import settings
    assert settings.ollama_model is not None
```

### 2. Integration Tests

Test component interactions.

**Example:**
```python
def test_api_query_endpoint():
    response = client.post("/query", json={"query": "test"})
    assert response.status_code == 200
```

### 3. End-to-End Tests

Test complete workflows.

**Example:**
```python
def test_complete_query_workflow():
    # Test full flow from API to agent to response
    pass
```

## Manual Testing

### 1. Prerequisites Check

```bash
# Check Python version
python --version  # Should be 3.9+

# Check Ollama is running
curl http://localhost:11434/api/tags

# Check Kubernetes access
kubectl get pods

# Check environment variables
python -c "from src.config import settings; print(settings.ollama_model)"
```

### 2. Test Configuration

```bash
# Test config loading
python -c "from src.config import settings; from src.utils.env_validator import print_environment_info; print_environment_info()"

# Test kubeconfig detection
python -c "from src.utils.kubeconfig_detector import get_kubeconfig_info; import json; print(json.dumps(get_kubeconfig_info(), indent=2))"
```

### 3. Test API Endpoints

#### Health Check
```bash
curl http://localhost:8000/health
```

#### Root Endpoint
```bash
curl http://localhost:8000/
```

#### Query Endpoint
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "List all available environments",
    "environment": null
  }'
```

#### Test with Different Queries
```bash
# Simple query
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What environments are available?"}'

# Environment-specific query
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "Get pods in qat environment", "environment": "qat"}'

# Version comparison
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "Compare versions between qat and prod"}'
```

### 4. Test Streamlit Frontend

1. Start Streamlit: `streamlit run src/streamlit_app.py`
2. Open browser: http://localhost:8501
3. Test queries:
   - "List available environments"
   - "Get pods in qat"
   - "Compare versions between qat and prod"
   - "Show configmaps missing telemetry"

### 5. Test Agent Tools

```python
# Test individual tools
from src.agent.tools import list_available_environments, get_pods

# List environments
result = list_available_environments()
print(result)

# Get pods
result = get_pods(environment="qat")
print(result)
```

### 6. Test Kubernetes Client

```python
from src.kubernetes.client import KubernetesClient

# Initialize client
client = KubernetesClient()

# Test methods
pods = client.get_pods()
print(f"Found {len(pods)} pods")

environments = client.get_available_environments()
print(f"Available environments: {environments}")
```

## Test Scenarios

### Scenario 1: Basic Query

**Test:** Simple query about environments
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What environments are available?"}'
```

**Expected:** List of available environments

### Scenario 2: Environment Validation

**Test:** Query non-existent environment
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "Get pods in nonexistent environment", "environment": "nonexistent"}'
```

**Expected:** Warning message with available environments

### Scenario 3: Version Comparison

**Test:** Compare multiple environments
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "Compare versions across qat, staging, and prod"}'
```

**Expected:** Version comparison results

### Scenario 4: ConfigMap Analysis

**Test:** Find configmaps missing telemetry
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "Show configmaps missing telemetry flags"}'
```

**Expected:** List of configmaps without telemetry

### Scenario 5: Out-of-Context Query

**Test:** Query unrelated topic
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the weather today?"}'
```

**Expected:** Polite redirection to Kubernetes-related queries

## Performance Testing

### Load Testing

```bash
# Install Apache Bench (ab)
# macOS: brew install httpd
# Linux: apt-get install apache2-utils

# Test API with 100 requests, 10 concurrent
ab -n 100 -c 10 -p query.json -T application/json http://localhost:8000/query
```

### Response Time Testing

```python
import time
import httpx

start = time.time()
response = httpx.post("http://localhost:8000/query", json={"query": "test"})
elapsed = time.time() - start
print(f"Response time: {elapsed:.2f}s")
```

## Mock Testing

For testing without actual Kubernetes cluster:

```python
from unittest.mock import Mock, patch

@patch('src.kubernetes.client.KubernetesClient')
def test_with_mock_k8s(mock_client):
    # Mock Kubernetes responses
    mock_client.get_pods.return_value = []
    # Test your code
```

## Continuous Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Run tests
        run: pytest
```

## Troubleshooting Tests

### Common Issues

1. **Ollama not running**
   ```bash
   # Start Ollama
   ollama serve
   ```

2. **Kubernetes not accessible**
   ```bash
   # Check kubectl
   kubectl get pods
   ```

3. **Environment variables not set**
   ```bash
   # Check .env file
   cat .env
   ```

4. **Import errors**
   ```bash
   # Ensure you're in the project root
   export PYTHONPATH="${PYTHONPATH}:$(pwd)"
   ```

## Test Coverage

Generate coverage report:

```bash
pytest --cov=src --cov-report=html
open htmlcov/index.html  # macOS
```

Target: >80% code coverage

## Best Practices

1. **Write tests before fixing bugs** - TDD approach
2. **Test edge cases** - Empty results, invalid inputs, etc.
3. **Mock external dependencies** - Kubernetes, Ollama, etc.
4. **Keep tests fast** - Unit tests should be <1s
5. **Test error handling** - Ensure graceful failures
6. **Document test scenarios** - Clear test descriptions

## Quick Test Checklist

- [ ] Configuration loads correctly
- [ ] Kubeconfig detection works
- [ ] API health endpoint responds
- [ ] Query endpoint processes requests
- [ ] Agent responds to queries
- [ ] Tools execute correctly
- [ ] Environment validation works
- [ ] Error handling is graceful
- [ ] Streamlit UI loads
- [ ] Out-of-context queries are handled

