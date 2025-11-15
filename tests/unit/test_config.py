"""Unit tests for configuration management"""
import pytest
import os
from unittest.mock import patch, mock_open
from src.config import Settings


def test_settings_defaults():
    """Test that settings have default values"""
    with patch.dict(os.environ, {}, clear=True):
        settings = Settings()
        assert settings.ollama_model == "gemma2:2b"
        assert settings.ollama_base_url == "http://localhost:11434"
        assert settings.api_port == 8000


def test_settings_from_env():
    """Test settings loaded from environment variables"""
    env_vars = {
        'OLLAMA_MODEL': 'test-model',
        'OLLAMA_BASE_URL': 'http://test:11434',
        'API_PORT': '9000'
    }
    
    with patch.dict(os.environ, env_vars, clear=True):
        settings = Settings()
        assert settings.ollama_model == 'test-model'
        assert settings.ollama_base_url == 'http://test:11434'
        assert settings.api_port == 9000


def test_empty_string_to_none():
    """Test that empty strings are converted to None"""
    env_vars = {
        'LANGCHAIN_API_KEY': '',
        'KUBECONFIG_PATH': ''
    }
    
    with patch.dict(os.environ, env_vars, clear=True):
        settings = Settings()
        assert settings.langchain_api_key is None
        assert settings.kubeconfig_path is None


def test_settings_validation():
    """Test settings validation"""
    settings = Settings()
    assert settings.ollama_model is not None
    assert settings.api_port > 0
    assert settings.log_level in ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']

