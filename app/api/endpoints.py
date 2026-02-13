"""
FastAPI endpoint handlers for the Chronos-Feature-Mesh API.
"""

import time
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, status
from app.schemas.feature import (
    BatchFeatureRequest,
    FeatureResponse,
    FeatureLineage,
    HealthResponse,
    ErrorResponse
)
from app.core.engine import feature_engine, feature_registry
from app.core.config import settings

# Track service start time for uptime calculation
SERVICE_START_TIME = time.time()

# Create API router
router = APIRouter()


@router.post(
    "/features/compute",
    response_model=FeatureResponse,
    status_code=status.HTTP_200_OK,
    summary="Compute features for entities",
    description="""
    Compute one or more features for one or more entities using the graph-based lazy evaluation engine.
    
    The engine will:
    1. Analyze feature dependencies
    2. Resolve the dependency graph
    3. Check cache for each feature
    4. Compute missing features recursively
    5. Return results with performance metadata
    
    **Example Use Case**: Compute credit score and risk category for multiple users in real-time.
    """,
    responses={
        200: {"description": "Features computed successfully"},
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Computation error"}
    }
)
async def compute_features(request: BatchFeatureRequest) -> FeatureResponse:
    """
    Compute features using the lazy evaluation engine.
    """
    # Validate that requested features exist
    for feature_name in request.feature_names:
        if feature_name not in feature_registry.graph:
            available_features = list(feature_registry.graph.nodes())
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "FeatureNotFound",
                    "message": f"Feature '{feature_name}' is not registered",
                    "details": {
                        "available_features": available_features
                    }
                }
            )
    
    try:
        
        # Compute features
        result = feature_engine.compute_features_batch(
            feature_names=request.feature_names,
            entity_ids=request.entity_ids,
            context=request.context
        )
        
        return FeatureResponse(**result)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "ValidationError",
                "message": str(e)
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "ComputationError",
                "message": f"Error computing features: {str(e)}"
            }
        )


@router.get(
    "/lineage/{feature_name}",
    response_model=FeatureLineage,
    status_code=status.HTTP_200_OK,
    summary="Get feature lineage",
    description="""
    Retrieve the complete dependency lineage for a feature.
    
    Returns:
    - Direct dependencies (immediate parents)
    - Transitive dependencies (all ancestors)
    - Dependents (features that use this feature)
    - Visual graph representation
    
    **Use Case**: Debug feature pipelines, understand data flow, document feature relationships.
    """,
    responses={
        200: {"description": "Lineage retrieved successfully"},
        404: {"model": ErrorResponse, "description": "Feature not found"}
    }
)
async def get_feature_lineage(feature_name: str) -> FeatureLineage:
    """
    Get complete lineage information for a feature.
    """
    try:
        lineage_data = feature_registry.get_lineage(feature_name)
        return FeatureLineage(**lineage_data)
        
    except ValueError as e:
        available_features = list(feature_registry.graph.nodes())
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "FeatureNotFound",
                "message": str(e),
                "details": {
                    "available_features": available_features
                }
            }
        )


@router.get(
    "/features/list",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="List all registered features",
    description="Get a list of all features registered in the system with their metadata."
)
async def list_features() -> Dict[str, Any]:
    """
    List all registered features with metadata.
    """
    features = []
    
    for feature_name in feature_registry.graph.nodes():
        metadata = feature_registry.feature_metadata.get(feature_name, {})
        features.append({
            "name": feature_name,
            "version": metadata.get("version", "unknown"),
            "description": metadata.get("description", ""),
            "dependencies": metadata.get("dependencies", []),
            "dependents": feature_registry.get_dependents(feature_name)
        })
    
    return {
        "total_features": len(features),
        "features": features
    }


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Check the health status of the Chronos-Feature-Mesh service.",
    responses={
        200: {"description": "Service is healthy"}
    }
)
async def health_check() -> HealthResponse:
    """
    Perform health check and return system status.
    """
    uptime = time.time() - SERVICE_START_TIME
    
    # Determine cache backend
    cache_backend = "fakeredis" if settings.use_fake_redis else "redis"
    
    # Count registered features
    num_features = len(feature_registry.graph.nodes())
    
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        features_registered=num_features,
        cache_backend=cache_backend,
        uptime_seconds=round(uptime, 2)
    )


@router.delete(
    "/cache/clear",
    status_code=status.HTTP_200_OK,
    summary="Clear feature cache",
    description="Clear all cached feature values. Useful for debugging or forcing recomputation."
)
async def clear_cache() -> Dict[str, str]:
    """
    Clear all cached feature values.
    """
    try:
        from app.core.engine import redis_client
        
        # Get all keys with our prefix
        pattern = f"{settings.cache_prefix}*"
        keys = redis_client.keys(pattern)
        
        if keys:
            redis_client.delete(*keys)
            cleared_count = len(keys)
        else:
            cleared_count = 0
        
        return {
            "status": "success",
            "message": f"Cleared {cleared_count} cache entries"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "CacheClearError",
                "message": f"Error clearing cache: {str(e)}"
            }
        )


@router.get(
    "/graph/export",
    status_code=status.HTTP_200_OK,
    summary="Export dependency graph",
    description="Export the complete feature dependency graph in various formats."
)
async def export_graph(format: str = "json") -> Dict[str, Any]:
    """
    Export the feature dependency graph.
    
    Args:
        format: Export format (json, dot, adjacency)
    """
    import networkx as nx
    
    if format == "json":
        # Export as node-link format
        graph_data = nx.node_link_data(feature_registry.graph)
        return {
            "format": "json",
            "graph": graph_data
        }
    
    elif format == "dot":
        # Export as DOT format for Graphviz
        from networkx.drawing.nx_pydot import to_pydot
        try:
            dot_graph = to_pydot(feature_registry.graph)
            return {
                "format": "dot",
                "graph": dot_graph.to_string()
            }
        except ImportError:
            # Fallback if pydot not installed
            lines = ["digraph FeatureGraph {"]
            for edge in feature_registry.graph.edges():
                lines.append(f'  "{edge[0]}" -> "{edge[1]}";')
            lines.append("}")
            return {
                "format": "dot",
                "graph": "\n".join(lines)
            }
    
    elif format == "adjacency":
        # Export as adjacency list
        adjacency = {}
        for node in feature_registry.graph.nodes():
            adjacency[node] = {
                "dependencies": feature_registry.get_dependencies(node, transitive=False),
                "dependents": feature_registry.get_dependents(node)
            }
        return {
            "format": "adjacency",
            "graph": adjacency
        }
    
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "InvalidFormat",
                "message": f"Unsupported format: {format}",
                "details": {
                    "supported_formats": ["json", "dot", "adjacency"]
                }
            }
        )
