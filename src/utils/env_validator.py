"""Environment variable validation utility"""
import os
from typing import List, Tuple
from src.config import settings
from src.utils.logger import setup_logger
from src.utils.kubeconfig_detector import validate_kubeconfig_path, get_kubeconfig_info

logger = setup_logger(__name__)


def validate_environment() -> Tuple[bool, List[str]]:
    """
    Validate that required environment variables are set correctly.
    
    Returns:
        Tuple of (is_valid, list_of_warnings)
    """
    warnings = []
    is_valid = True
    
    # Check if .env file exists
    if not os.path.exists(".env"):
        warnings.append("⚠️  .env file not found. Using defaults or environment variables.")
        logger.warning(".env file not found")
    
    # Validate Ollama configuration
    if not settings.ollama_base_url:
        warnings.append("⚠️  OLLAMA_BASE_URL not set. Using default: http://localhost:11434")
    
    if not settings.ollama_model:
        warnings.append("⚠️  OLLAMA_MODEL not set. Please set it in .env file")
        is_valid = False
    
    # Validate ChromaDB configuration
    if not settings.chroma_persist_directory:
        warnings.append("⚠️  CHROMA_PERSIST_DIRECTORY not set. Using default: ./chroma_db")
    
    # Check LangSmith (optional but warn if tracing is enabled without key)
    if settings.langchain_tracing_v2 and not settings.langchain_api_key:
        warnings.append("⚠️  LANGCHAIN_TRACING_V2 is true but LANGCHAIN_API_KEY is not set. Tracing will be disabled.")
    
    # Validate API configuration
    if not settings.api_host:
        warnings.append("⚠️  API_HOST not set. Using default: 0.0.0.0")
    
    if not settings.api_port or settings.api_port <= 0:
        warnings.append("⚠️  API_PORT is invalid. Using default: 8000")
        is_valid = False
    
    # Validate Kubernetes configuration
    if settings.kubeconfig_path:
        is_kubeconfig_valid, error_msg = validate_kubeconfig_path(settings.kubeconfig_path)
        if not is_kubeconfig_valid:
            warnings.append(f"⚠️  KUBECONFIG_PATH validation failed: {error_msg}")
            is_valid = False
    
    return is_valid, warnings


def print_environment_info():
    """Print current environment configuration (without sensitive data)"""
    # Get kubeconfig information
    kubeconfig_info = get_kubeconfig_info()
    
    print("\n" + "="*60)
    print("DexterV2 Environment Configuration")
    print("="*60)
    print(f"Ollama Base URL: {settings.ollama_base_url}")
    print(f"Ollama Model: {settings.ollama_model}")
    print(f"ChromaDB Directory: {settings.chroma_persist_directory}")
    
    # Kubeconfig information
    if settings.kubeconfig_path:
        print(f"Kubeconfig Path (from config): {settings.kubeconfig_path}")
    else:
        print(f"Kubeconfig Path: Auto-detected")
    print(f"  - KUBECONFIG env var: {kubeconfig_info['kubeconfig_env_var'] or 'Not set'}")
    print(f"  - Detected path: {kubeconfig_info['detected_path'] or 'None'}")
    print(f"  - Default path exists: {kubeconfig_info['default_exists']}")
    print(f"  - In-cluster config: {kubeconfig_info['in_cluster']}")
    print(f"  - Will use: {kubeconfig_info['will_use']}")
    
    print(f"Log Level: {settings.log_level}")
    print(f"API Host: {settings.api_host}")
    print(f"API Port: {settings.api_port}")
    print(f"LangSmith Tracing: {settings.langchain_tracing_v2}")
    print(f"LangSmith Project: {settings.langchain_project}")
    print(f"LangSmith API Key: {'Set' if settings.langchain_api_key else 'Not set (optional)'}")
    print("="*60 + "\n")

