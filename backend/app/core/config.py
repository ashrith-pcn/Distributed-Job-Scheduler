from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    PROJECT_NAME: str = "Distributed Job Scheduler"
    API_V1_STR: str = "/api/v1"
    
    # Database
    # Default to postgresql (or sqlite for fallback local testing if POSTGRES_URL not provided)
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "postgresql://postgres:postgres@localhost:5432/job_scheduler"
    )
    
    # JWT Authentication
    JWT_SECRET: str = os.getenv("JWT_SECRET", "super-secret-jwt-key-for-dev-environment-1234567890")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 # 24 hours
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 100
    
    # AI Summary
    AI_API_KEY: Optional[str] = os.getenv("AI_API_KEY", None)
    
    # Worker Config
    HEARTBEAT_INTERVAL_SECONDS: int = 5
    STALE_WORKER_THRESHOLD_SECONDS: int = 30
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
