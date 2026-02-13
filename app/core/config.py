from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """
    Application configuration management using Pydantic BaseSettings.
    
    Environment variables can override these defaults.
    Example: export REDIS_HOST="production-redis.example.com"
    """
    
    # Application settings
    app_name: str = "Chronos-Feature-Mesh"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Redis configuration
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    use_fake_redis: bool = True  # Use fakeredis for standalone mode
    
    # Cache settings
    cache_ttl: int = 3600  # Time-to-live in seconds (1 hour default)
    cache_prefix: str = "chronos:feature:"
    
    # Feature computation settings
    max_dependency_depth: int = 10  # Prevent infinite recursion
    computation_timeout: int = 30  # Timeout in seconds
    
    # Database settings (for metadata)
    database_url: str = "sqlite:///./chronos_metadata.db"
    
    # API settings
    api_prefix: str = "/api/v1"
    cors_origins: list = ["*"]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
