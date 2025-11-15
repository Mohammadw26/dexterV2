# Kubeconfig Path Detection

## Overview

The system automatically detects the Kubernetes configuration file (kubeconfig) using a priority-based approach. You don't need to manually set `KUBECONFIG_PATH` in most cases.

## Detection Priority

The system checks for kubeconfig in the following order:

1. **KUBECONFIG_PATH in .env file** (highest priority)
   - If explicitly set in `.env`, this takes precedence
   - Example: `KUBECONFIG_PATH=/path/to/my/kubeconfig`

2. **KUBECONFIG environment variable**
   - Standard Kubernetes environment variable
   - Can contain multiple paths separated by `:` (colon)
   - Example: `export KUBECONFIG=/path/to/config`

3. **Default location: ~/.kube/config**
   - Standard default location for kubeconfig
   - Automatically checked if no explicit path is set

4. **In-cluster configuration**
   - Used when running inside a Kubernetes pod
   - Detected by presence of `/var/run/secrets/kubernetes.io/serviceaccount/token`

## How It Works

### Automatic Detection

When `KUBECONFIG_PATH` is not set (or empty) in `.env`:

```bash
# .env file
KUBECONFIG_PATH=  # Empty or not set
```

The system will:
1. Check `KUBECONFIG` environment variable
2. Check `~/.kube/config` 
3. Fall back to in-cluster config if running in Kubernetes

### Manual Configuration

To explicitly set a kubeconfig path:

```bash
# .env file
KUBECONFIG_PATH=/path/to/your/kubeconfig
```

Or use environment variable:
```bash
export KUBECONFIG=/path/to/your/kubeconfig
```

## Detection Utility

The system includes a utility module (`src/utils/kubeconfig_detector.py`) that provides:

### `detect_kubeconfig_path()`
Returns the detected kubeconfig path following the priority order.

### `validate_kubeconfig_path(path)`
Validates that a kubeconfig file exists and is readable.

### `get_kubeconfig_info()`
Returns detailed information about kubeconfig detection:
- KUBECONFIG environment variable value
- Detected path
- Default path existence
- In-cluster config detection
- Which config will be used

## Usage Examples

### Check Current Kubeconfig

The system automatically displays kubeconfig information on startup:

```
============================================================
DexterV2 Environment Configuration
============================================================
...
Kubeconfig Path: Auto-detected
  - KUBECONFIG env var: Not set
  - Detected path: /Users/username/.kube/config
  - Default path exists: True
  - In-cluster config: False
  - Will use: Default location: /Users/username/.kube/config
...
```

### Using Multiple Kubeconfig Files

The `KUBECONFIG` environment variable supports multiple paths:

```bash
export KUBECONFIG=/path/to/config1:/path/to/config2
```

The system will use the first valid path found.

### Minikube

For minikube, the kubeconfig is typically at:
```bash
~/.kube/config  # or
~/.minikube/profiles/<profile-name>/config
```

You can set it explicitly:
```bash
# .env
KUBECONFIG_PATH=~/.minikube/profiles/minikube/config
```

Or use minikube's kubectl context:
```bash
minikube kubectl -- get pods
# This automatically uses minikube's kubeconfig
```

## Troubleshooting

### Kubeconfig Not Found

If no kubeconfig is detected, you'll see:
```
Warning: No kubeconfig file found in standard locations
```

**Solutions:**
1. Set `KUBECONFIG_PATH` in `.env` file
2. Set `KUBECONFIG` environment variable
3. Copy your kubeconfig to `~/.kube/config`
4. Ensure you're running `kubectl` commands successfully first

### Validation Errors

If the specified kubeconfig path is invalid:
```
⚠️  KUBECONFIG_PATH validation failed: Kubeconfig file not found: /path/to/config
```

**Check:**
- File exists: `ls -la /path/to/config`
- File is readable: `cat /path/to/config`
- Path is correct (use absolute path)

### Testing Kubeconfig

Test your kubeconfig manually:
```bash
# Test kubectl access
kubectl get pods

# Check current context
kubectl config current-context

# View kubeconfig location
kubectl config view --raw
```

## Best Practices

1. **For Development**: Leave `KUBECONFIG_PATH` empty to use auto-detection
2. **For Production**: Explicitly set `KUBECONFIG_PATH` in `.env` for reliability
3. **For CI/CD**: Use `KUBECONFIG` environment variable
4. **For Multiple Clusters**: Use `KUBECONFIG` env var with multiple paths or switch contexts

## Implementation Details

The detection logic is implemented in:
- `src/utils/kubeconfig_detector.py` - Detection utilities
- `src/config.py` - Auto-detection on settings initialization
- `src/kubernetes/client.py` - Kubernetes client initialization
- `src/utils/env_validator.py` - Validation and info display

