"""Utility to detect and validate Kubernetes config file path"""
import os
from pathlib import Path
from typing import Optional
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def detect_kubeconfig_path() -> Optional[str]:
    """
    Detect Kubernetes config file path using standard methods.
    
    Priority order:
    1. KUBECONFIG environment variable
    2. ~/.kube/config (default location)
    3. In-cluster config (if running in Kubernetes)
    
    Returns:
        Path to kubeconfig file, or None if not found
    """
    # 1. Check KUBECONFIG environment variable
    kubeconfig_env = os.environ.get('KUBECONFIG')
    if kubeconfig_env:
        # KUBECONFIG can contain multiple paths separated by :
        paths = kubeconfig_env.split(os.pathsep)
        for path in paths:
            if os.path.exists(path):
                logger.info(f"Found kubeconfig from KUBECONFIG env: {path}")
                return path
        logger.warning(f"KUBECONFIG env var set to '{kubeconfig_env}' but file(s) not found")
    
    # 2. Check default location
    default_path = os.path.expanduser("~/.kube/config")
    if os.path.exists(default_path):
        logger.info(f"Found kubeconfig at default location: {default_path}")
        return default_path
    
    # 3. Check if running in-cluster (service account token exists)
    in_cluster_token = "/var/run/secrets/kubernetes.io/serviceaccount/token"
    if os.path.exists(in_cluster_token):
        logger.info("Detected in-cluster configuration (running inside Kubernetes)")
        return None  # None indicates in-cluster config
    
    logger.warning("No kubeconfig file found in standard locations")
    return None


def validate_kubeconfig_path(path: Optional[str]) -> tuple[bool, Optional[str]]:
    """
    Validate that a kubeconfig path exists and is readable.
    
    Args:
        path: Path to kubeconfig file (None for in-cluster config)
    
    Returns:
        Tuple of (is_valid: bool, error_message: Optional[str])
    """
    if path is None:
        # None means use default or in-cluster config
        return True, None
    
    if not path:
        return True, None  # Empty string means use default
    
    # Expand user home directory
    expanded_path = os.path.expanduser(path)
    
    if not os.path.exists(expanded_path):
        return False, f"Kubeconfig file not found: {expanded_path}"
    
    if not os.path.isfile(expanded_path):
        return False, f"Kubeconfig path is not a file: {expanded_path}"
    
    if not os.access(expanded_path, os.R_OK):
        return False, f"Kubeconfig file is not readable: {expanded_path}"
    
    return True, None


def get_kubeconfig_info() -> dict:
    """
    Get information about the kubeconfig being used.
    
    Returns:
        Dictionary with kubeconfig information
    """
    info = {
        'kubeconfig_env_var': os.environ.get('KUBECONFIG'),
        'detected_path': detect_kubeconfig_path(),
        'default_path': os.path.expanduser("~/.kube/config"),
        'default_exists': os.path.exists(os.path.expanduser("~/.kube/config")),
        'in_cluster': os.path.exists("/var/run/secrets/kubernetes.io/serviceaccount/token")
    }
    
    # Determine which config will be used
    if info['kubeconfig_env_var']:
        info['will_use'] = f"KUBECONFIG env var: {info['kubeconfig_env_var']}"
    elif info['default_exists']:
        info['will_use'] = f"Default location: {info['default_path']}"
    elif info['in_cluster']:
        info['will_use'] = "In-cluster configuration"
    else:
        info['will_use'] = "No configuration found"
    
    return info

