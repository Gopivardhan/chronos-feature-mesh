"""
Pydantic schemas for API request/response models.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FeatureRequest(BaseModel):
    """
    Request model for single feature computation.
    """
    entity_id: str = Field(..., description="Unique identifier for the entity")
    feature_name: str = Field(..., description="Name of the feature to compute")
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Context data (raw inputs) for feature computation"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "entity_id": "user_12345",
                "feature_name": "user_credit_score",
                "context": {
                    "date_of_birth": "1990-05-15",
                    "payment_history": [95, 98, 92, 100]
                }
            }
        }


class BatchFeatureRequest(BaseModel):
    """
    Request model for batch feature computation.
    """
    entity_ids: List[str] = Field(..., description="List of entity identifiers")
    feature_names: List[str] = Field(..., description="List of features to compute")
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Shared context data for all entities"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "entity_ids": ["user_001", "user_002"],
                "feature_names": ["user_age", "user_credit_score", "risk_category"],
                "context": {
                    "date_of_birth": "1990-05-15",
                    "payment_history": [95, 98, 92, 100]
                }
            }
        }


class FeatureResponse(BaseModel):
    """
    Response model for feature computation.
    """
    features: Dict[str, Dict[str, Any]] = Field(
        ...,
        description="Computed features organized by entity_id"
    )
    metadata: Dict[str, Any] = Field(
        ...,
        description="Computation metadata (cache stats, timing, etc.)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "features": {
                    "user_001": {
                        "user_age": 35,
                        "user_credit_score": 725.5,
                        "risk_category": "low"
                    }
                },
                "metadata": {
                    "cache_hits": 2,
                    "cache_misses": 1,
                    "computation_time_ms": 12.34,
                    "total_features_computed": 3
                }
            }
        }


class FeatureLineage(BaseModel):
    """
    Response model for feature lineage information.
    """
    feature_name: str = Field(..., description="Name of the feature")
    version: str = Field(..., description="Feature version")
    description: str = Field(..., description="Feature description")
    dependencies: Dict[str, List[str]] = Field(
        ...,
        description="Direct and transitive dependencies"
    )
    dependents: List[str] = Field(
        ...,
        description="Features that depend on this feature"
    )
    graph_visualization: str = Field(
        ...,
        description="Text-based visualization of dependency tree"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "feature_name": "user_credit_score",
                "version": "1.0.0",
                "description": "Computed credit score",
                "dependencies": {
                    "direct": ["user_age", "payment_score"],
                    "transitive": ["date_of_birth", "current_timestamp", "payment_history"]
                },
                "dependents": ["risk_category"],
                "graph_visualization": "user_credit_score\n  user_age\n    date_of_birth\n    current_timestamp\n  payment_score\n    payment_history"
            }
        }


class HealthResponse(BaseModel):
    """
    Health check response.
    """
    status: str = Field(..., description="Service health status")
    version: str = Field(..., description="Application version")
    features_registered: int = Field(..., description="Number of registered features")
    cache_backend: str = Field(..., description="Cache backend type (redis/fakeredis)")
    uptime_seconds: float = Field(..., description="Service uptime in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "features_registered": 6,
                "cache_backend": "fakeredis",
                "uptime_seconds": 3600.5
            }
        }


class ErrorResponse(BaseModel):
    """
    Standard error response.
    """
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Detailed error message")
    details: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional error context"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "FeatureNotFound",
                "message": "Feature 'unknown_feature' is not registered",
                "details": {
                    "available_features": ["user_age", "user_credit_score"]
                }
            }
        }
