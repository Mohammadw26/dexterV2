"""Integration tests for FastAPI endpoints"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock


@pytest.fixture
def client():
    """Create test client with mocked dependencies"""
    from src.api.main import app
    
    # Mock agent and k8s client initialization
    with patch('src.api.main.agent', Mock()):
        with patch('src.api.main.initialize_k8s_client'):
            with patch('src.api.main.validate_environment', return_value=(True, [])):
                yield TestClient(app)


def test_health_endpoint(client):
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root_endpoint(client):
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data
    assert "status" in data


def test_query_endpoint_missing_agent(client):
    """Test query endpoint when agent is not initialized"""
    from src.api.main import agent
    original_agent = agent
    try:
        from src.api.main import agent as agent_ref
        # Temporarily set agent to None
        import src.api.main as api_module
        api_module.agent = None
        
        response = client.post("/query", json={"query": "test"})
        assert response.status_code == 503
    finally:
        api_module.agent = original_agent


def test_query_endpoint_success(client):
    """Test successful query"""
    from src.api.main import agent
    mock_agent = Mock()
    mock_agent.query.return_value = "Test response"
    
    with patch('src.api.main.agent', mock_agent):
        response = client.post(
            "/query",
            json={"query": "test query", "environment": None}
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert data["answer"] == "Test response"
        assert "execution_time" in data


def test_query_endpoint_with_environment(client):
    """Test query with environment specified"""
    from src.api.main import agent
    mock_agent = Mock()
    mock_agent.query.return_value = "Environment response"
    
    with patch('src.api.main.agent', mock_agent):
        response = client.post(
            "/query",
            json={"query": "test", "environment": "qat"}
        )
        assert response.status_code == 200
        # Verify agent was called with environment context
        mock_agent.query.assert_called_once()

