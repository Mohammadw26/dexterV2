# Quick Testing Guide

## Fast Testing Commands

### 1. Run All Tests
```bash
pytest
```

### 2. Run with Coverage
```bash
pytest --cov=src --cov-report=html
open htmlcov/index.html
```

### 3. Run Specific Test Category
```bash
# Unit tests only
pytest tests/unit/

# Integration tests only  
pytest tests/integration/
```

### 4. Run Single Test File
```bash
pytest tests/unit/test_config.py
```

### 5. Run Single Test
```bash
pytest tests/unit/test_config.py::test_settings_defaults
```

## Manual Testing

### Quick API Test
```bash
# Health check
curl http://localhost:8000/health

# Simple query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "List available environments"}'
```

### Quick Config Test
```bash
python3 -c "from src.config import settings; print(settings.ollama_model)"
```

### Quick Kubeconfig Test
```bash
python3 -c "from src.utils.kubeconfig_detector import get_kubeconfig_info; import json; print(json.dumps(get_kubeconfig_info(), indent=2))"
```

## Automated Test Script
```bash
./test_manual.sh
```

## Test Checklist

Before committing:
- [ ] `pytest` passes
- [ ] `./test_manual.sh` passes
- [ ] API health check works
- [ ] At least one query works
- [ ] No linting errors

