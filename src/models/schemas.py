"""Pydantic schemas for request/response validation"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class QueryRequest(BaseModel):
    """Request model for agent queries"""
    query: str = Field(..., description="Natural language query about Kubernetes environment")
    environment: Optional[str] = Field(None, description="Target environment name (any environment name)")
    context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional context")


class QueryResponse(BaseModel):
    """Response model for agent queries"""
    answer: str = Field(..., description="Agent's response to the query")
    sources: Optional[List[str]] = Field(default_factory=list, description="Sources used for the answer")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score")
    execution_time: Optional[float] = Field(None, description="Query execution time in seconds")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")


class PodInfo(BaseModel):
    """Pod information model"""
    name: str
    namespace: str
    status: str
    version: Optional[str] = None
    image: Optional[str] = None
    environment: Optional[str] = None
    labels: Dict[str, str] = Field(default_factory=dict)


class ConfigMapInfo(BaseModel):
    """ConfigMap information model"""
    name: str
    namespace: str
    environment: Optional[str] = None
    data: Dict[str, str] = Field(default_factory=dict)
    has_telemetry: bool = False


class VersionComparison(BaseModel):
    """Version comparison result"""
    service_name: str
    versions: Dict[str, Optional[str]] = Field(default_factory=dict, description="Version per environment")
    is_mismatched: bool = False
    mismatched_environments: List[str] = Field(default_factory=list, description="Environments with mismatched versions")


class EnvironmentSummary(BaseModel):
    """Environment summary model"""
    environment: str
    total_pods: int
    running_pods: int
    failed_pods: int
    configmaps_count: int
    services: List[str] = Field(default_factory=list)
    last_updated: Optional[datetime] = None

