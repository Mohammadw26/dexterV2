"""FastAPI application"""
import sys
import os

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import time
from datetime import datetime
from src.models.schemas import QueryRequest, QueryResponse
from src.agent.agent import KubernetesAgent
from src.kubernetes.client import initialize_k8s_client
from src.config import settings
from src.utils.logger import setup_logger
from src.utils.env_validator import validate_environment, print_environment_info

logger = setup_logger(__name__)

# Global agent instance
agent: KubernetesAgent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown"""
    global agent
    
    # Startup
    logger.info("Starting FastAPI application...")
    try:
        # Validate environment configuration
        is_valid, warnings = validate_environment()
        if warnings:
            for warning in warnings:
                logger.warning(warning)
        if not is_valid:
            logger.error("Environment validation failed. Please check your .env file.")
        
        # Print environment info
        print_environment_info()
        
        # Initialize Kubernetes client
        initialize_k8s_client(kubeconfig_path=settings.kubeconfig_path)
        logger.info("Kubernetes client initialized")
        
        # Initialize agent
        agent = KubernetesAgent()
        logger.info("Kubernetes agent initialized")
    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down FastAPI application...")


# Create FastAPI app
app = FastAPI(
    title="DexterV2 - Kubernetes Environment Analysis API",
    description="Agentic AI assistant for Kubernetes/OCP environment analysis",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "DexterV2 Kubernetes Environment Analysis API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """Query the Kubernetes agent"""
    global agent
    
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    start_time = time.time()
    
    try:
        # Build query with environment context if provided
        query_text = request.query
        if request.environment:
            query_text = f"{query_text} (Environment: {request.environment})"
        
        # Extract conversation history from context if provided
        conversation_history = None
        if request.context and "conversation_history" in request.context:
            conversation_history = request.context["conversation_history"]
        
        # Process query with conversation history
        answer = agent.query(query_text, context=request.context, conversation_history=conversation_history)
        
        execution_time = time.time() - start_time
        
        return QueryResponse(
            answer=answer,
            sources=[],
            confidence=0.9,
            execution_time=execution_time
        )
    
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@app.post("/agent/query")
async def agent_query(request: QueryRequest):
    """Agent query endpoint (alternative endpoint for compatibility)"""
    # Extract conversation history from context if provided
    conversation_history = None
    if request.context and "conversation_history" in request.context:
        conversation_history = request.context["conversation_history"]
    
    # Process query with conversation history
    global agent
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    start_time = time.time()
    
    try:
        query_text = request.query
        if request.environment:
            query_text = f"{query_text} (Environment: {request.environment})"
        
        answer = agent.query(query_text, context=request.context, conversation_history=conversation_history)
        execution_time = time.time() - start_time
        
        # Return in the format expected by the reference UI
        return {
            "summary": answer,
            "sections": {},  # Can be extended to include structured sections
            "raw": {
                "answer": answer,
                "sources": [],
                "confidence": 0.9,
                "execution_time": execution_time,
                "timestamp": datetime.now().isoformat()
            }
        }
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    import os
    # Allow port override via environment variable
    port = int(os.environ.get("API_PORT", settings.api_port))
    uvicorn.run(
        "src.api.main:app",
        host=settings.api_host,
        port=port,
        reload=True
    )

