"""Pytest configuration and shared fixtures"""
import pytest
import os
from unittest.mock import Mock, patch
from typing import Generator


@pytest.fixture
def mock_settings():
    """Mock settings for testing"""
    with patch('src.config.settings') as mock:
        mock.ollama_base_url = "http://localhost:11434"
        mock.ollama_model = "gemma2:2b"
        mock.chroma_persist_directory = "./test_chroma_db"
        mock.kubeconfig_path = None
        mock.log_level = "INFO"
        mock.api_host = "0.0.0.0"
        mock.api_port = 8000
        mock.langchain_api_key = None
        mock.langchain_tracing_v2 = False
        mock.langchain_project = "dexter-v2-test"
        yield mock


@pytest.fixture
def test_env_file(tmp_path):
    """Create a temporary .env file for testing"""
    env_file = tmp_path / ".env"
    env_file.write_text("""OLLAMA_MODEL=gemma2:2b
OLLAMA_BASE_URL=http://localhost:11434
LOG_LEVEL=DEBUG
""")
    return str(env_file)


@pytest.fixture
def mock_k8s_client():
    """Mock Kubernetes client"""
    with patch('src.kubernetes.client.KubernetesClient') as mock:
        client_instance = Mock()
        mock.return_value = client_instance
        
        # Mock methods
        client_instance.get_pods.return_value = []
        client_instance.get_configmaps.return_value = []
        client_instance.get_available_environments.return_value = ['qat', 'prod', 'dev']
        client_instance.validate_environment.return_value = (True, ['qat', 'prod', 'dev'])
        client_instance.compare_versions.return_value = []
        
        yield client_instance


@pytest.fixture
def mock_ollama():
    """Mock Ollama LLM"""
    with patch('langchain_community.llms.Ollama') as mock:
        llm_instance = Mock()
        mock.return_value = llm_instance
        llm_instance.bind_tools.return_value = llm_instance
        llm_instance.invoke.return_value = Mock(content="Test response")
        yield llm_instance


@pytest.fixture
def api_client():
    """FastAPI test client"""
    from fastapi.testclient import TestClient
    from src.api.main import app
    
    # Mock the agent initialization
    with patch('src.api.main.agent'):
        with patch('src.api.main.initialize_k8s_client'):
            client = TestClient(app)
            yield client


@pytest.fixture(autouse=True)
def cleanup_test_dirs():
    """Cleanup test directories after tests"""
    yield
    import shutil
    test_dirs = ['./test_chroma_db']
    for dir_path in test_dirs:
        if os.path.exists(dir_path):
            shutil.rmtree(dir_path, ignore_errors=True)

