"""Unit tests for kubeconfig detection"""
import pytest
import os
from unittest.mock import patch, MagicMock
from src.utils.kubeconfig_detector import (
    detect_kubeconfig_path,
    validate_kubeconfig_path,
    get_kubeconfig_info
)


def test_detect_kubeconfig_from_env(tmp_path):
    """Test detection from KUBECONFIG environment variable"""
    test_config = tmp_path / "test_config"
    test_config.write_text("test")
    
    with patch.dict(os.environ, {'KUBECONFIG': str(test_config)}):
        result = detect_kubeconfig_path()
        assert result == str(test_config)


def test_detect_kubeconfig_default(tmp_path):
    """Test detection from default location"""
    default_path = tmp_path / ".kube" / "config"
    default_path.parent.mkdir(parents=True)
    default_path.write_text("test")
    
    with patch('os.path.expanduser', return_value=str(default_path)):
        with patch.dict(os.environ, {}, clear=True):
            result = detect_kubeconfig_path()
            assert result == str(default_path)


def test_validate_kubeconfig_path_valid(tmp_path):
    """Test validation of valid kubeconfig path"""
    test_file = tmp_path / "valid_config"
    test_file.write_text("valid")
    
    is_valid, error = validate_kubeconfig_path(str(test_file))
    assert is_valid is True
    assert error is None


def test_validate_kubeconfig_path_invalid():
    """Test validation of invalid kubeconfig path"""
    is_valid, error = validate_kubeconfig_path("/nonexistent/path")
    assert is_valid is False
    assert "not found" in error.lower()


def test_validate_kubeconfig_path_none():
    """Test validation with None (default/in-cluster)"""
    is_valid, error = validate_kubeconfig_path(None)
    assert is_valid is True
    assert error is None


def test_get_kubeconfig_info():
    """Test getting kubeconfig information"""
    with patch.dict(os.environ, {}, clear=True):
        info = get_kubeconfig_info()
        assert 'kubeconfig_env_var' in info
        assert 'detected_path' in info
        assert 'default_path' in info
        assert 'will_use' in info

