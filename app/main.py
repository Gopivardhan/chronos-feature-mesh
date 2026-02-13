"""
Chronos-Feature-Mesh Main Application

FastAPI application entry point for the graph-based lazy evaluation feature store.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.api import endpoints

# Create FastAPI application instance
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    **Chronos-Feature-Mesh** - A next-generation ML Feature Store with Graph-Based Lazy Evaluation.
    
    ## Key Features
    
    * 🔄 **Dynamic Dependency Resolution**: Automatically resolves feature dependencies using DAG
    * ⚡ **Lazy Evaluation**: Computes features only when needed
    * 💾 **Intelligent Caching**: Redis-backed caching with version hashing
    * 📊 **Visual Lineage**: Trace feature dependencies and data flow
    * 🔍 **Circular Dependency Detection**: Prevents infinite loops
    * 🚀 **High Performance**: Optimized for real-time ML inference
    
    ## Quick Start
    
    1. Use `/features/compute` to compute features for entities
    2. Use `/lineage/{feature_name}` to understand feature dependencies
    3. Use `/features/list` to see all available features
    4. Use `/health` to check system status
    
    ## Example Request
    
    ```json
    POST /features/compute
    {
      "entity_ids": ["user_123"],
      "feature_names": ["user_credit_score", "risk_category"],
      "context": {
        "date_of_birth": "1990-05-15",
        "payment_history": [95, 98, 92]
      }
    }
    ```
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    debug=settings.debug
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include API routes
app.include_router(
    endpoints.router,
    prefix=settings.api_prefix,
    tags=["features"]
)


# Root endpoint
@app.get(
    "/",
    summary="Root endpoint",
    description="Welcome message and API information"
)
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Welcome to Chronos-Feature-Mesh",
        "version": settings.app_version,
        "description": "Graph-Based Lazy Evaluation Feature Store",
        "documentation": "/docs",
        "health": f"{settings.api_prefix}/health",
        "features": f"{settings.api_prefix}/features/list"
    }


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """
    Global exception handler for unexpected errors.
    """
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred",
            "details": str(exc) if settings.debug else None
        }
    )


# Startup event
@app.on_event("startup")
async def startup_event():
    """
    Application startup tasks.
    """
    print(f"🚀 Starting {settings.app_name} v{settings.app_version}")
    print(f"📊 Features registered: {len(endpoints.feature_registry.graph.nodes())}")
    print(f"💾 Cache backend: {'fakeredis' if settings.use_fake_redis else 'redis'}")
    print(f"🔧 Debug mode: {settings.debug}")
    
    # Validate feature graph
    try:
        import networkx as nx
        if not nx.is_directed_acyclic_graph(endpoints.feature_registry.graph):
            print("⚠️  WARNING: Feature graph contains cycles!")
    except Exception as e:
        print(f"⚠️  WARNING: Could not validate graph: {e}")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """
    Application shutdown tasks.
    """
    print(f"🛑 Shutting down {settings.app_name}")
    
    # Close Redis connection if using real Redis
    if not settings.use_fake_redis:
        try:
            from app.core.engine import redis_client
            redis_client.close()
            print("💾 Redis connection closed")
        except Exception as e:
            print(f"⚠️  Error closing Redis connection: {e}")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="info"
    )
