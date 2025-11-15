"""Configuration management using Pydantic Settings"""
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from typing import Optional, Any
import os


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # LangSmith Configuration
    langchain_api_key: Optional[str] = Field(default=None, alias="LANGCHAIN_API_KEY")
    langchain_tracing_v2: bool = Field(default=True, alias="LANGCHAIN_TRACING_V2")
    langchain_project: str = Field(default="dexter-v2", alias="LANGCHAIN_PROJECT")
    
    # Ollama Configuration
    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama3.2:3b", alias="OLLAMA_MODEL")  # Supports tool calling
    
    # ChromaDB Configuration
    chroma_persist_directory: str = Field(default="./chroma_db", alias="CHROMA_PERSIST_DIRECTORY")
    
    # Kubernetes Configuration
    kubeconfig_path: Optional[str] = Field(
        default=None, 
        alias="KUBECONFIG_PATH",
        description="Path to kubeconfig file. If not set, will auto-detect from KUBECONFIG env var or ~/.kube/config"
    )
    allowed_clusters: list[str] = Field(
        default=["prod", "QAT"],
        alias="ALLOWED_CLUSTERS",
        description="Comma-separated list of cluster/context names to search. Only these clusters will be queried. Matching is case-insensitive."
    )
    
    # Application Configuration
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    
    @field_validator('langchain_api_key', 'kubeconfig_path', mode='before')
    @classmethod
    def empty_str_to_none(cls, v: Any) -> Optional[str]:
        """Convert empty strings to None for optional fields"""
        if v == "":
            return None
        return v
    
    @field_validator('allowed_clusters', mode='before')
    @classmethod
    def parse_allowed_clusters(cls, v: Any) -> list[str]:
        """Parse allowed_clusters from string (comma-separated) or list"""
        if isinstance(v, str):
            # Handle comma-separated string
            if v.strip() == "":
                return []
            return [cluster.strip().lower() for cluster in v.split(',') if cluster.strip()]
        elif isinstance(v, list):
            return [str(cluster).strip().lower() for cluster in v if str(cluster).strip()]
        return v
    
    def model_post_init(self, __context: Any) -> None:
        """Post-initialization: Auto-detect kubeconfig if not set"""
        # If kubeconfig_path is not set, try to auto-detect it
        # Import here to avoid circular imports
        if not self.kubeconfig_path:
            try:
                from src.utils.kubeconfig_detector import detect_kubeconfig_path
                detected = detect_kubeconfig_path()
                if detected:
                    # Store the detected path (but don't override if explicitly set to None)
                    object.__setattr__(self, 'kubeconfig_path', detected)
            except ImportError:
                # If detector not available, skip auto-detection
                pass
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        populate_by_name = True


# Global settings instance
settings = Settings()

