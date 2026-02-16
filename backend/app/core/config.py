"""
Core configuration module for AMKIP
Handles all environment variables and application settings
"""
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from current or parent directories
load_dotenv()

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application
    APP_NAME: str = "AMKIP"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    
    # FastAPI
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    
    # Security
    SECRET_KEY: str = Field("default-secret-key-change-in-production", env="SECRET_KEY")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # PostgreSQL
    POSTGRES_USER: str = "amkip_user"
    POSTGRES_PASSWORD: str = "amkip_password"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "amkip_db"
    DATABASE_URL: Optional[str] = None
    
    # Vector Settings (Qdrant Cloud)
    QDRANT_URL: Optional[str] = None
    QDRANT_HOST: Optional[str] = None # Keeping for backward compatibility if needed, but URL is preferred
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION_NAME: str = "amkip_knowledge"
    QDRANT_API_KEY: Optional[str] = None
    
    # Gemini API
    GEMINI_API_KEY: Optional[str] = None
    
    POSTGRES_VECTOR_DIMENSION: int = 384
    
    @validator("DATABASE_URL", pre=True)
    def assemble_db_connection(cls, v: Optional[str], values: dict) -> str:
        """Construct database URL if not provided"""
        if isinstance(v, str):
            return v
        return (
            f"postgresql+asyncpg://{values.get('POSTGRES_USER')}:"
            f"{values.get('POSTGRES_PASSWORD')}@{values.get('POSTGRES_HOST')}:"
            f"{values.get('POSTGRES_PORT')}/{values.get('POSTGRES_DB')}"
        )
    
    
    # LLM Settings (Free/Open-source)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "mistral"
    HUGGINGFACE_API_TOKEN: Optional[str] = None
    HUGGINGFACE_MODEL: str = "mistralai/Mistral-7B-Instruct-v0.2"
    
    # Embeddings (Free local models)
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    
    # GitHub
    GITHUB_TOKEN: Optional[str] = None
    
    # n8n
    N8N_HOST: str = "localhost"
    N8N_PORT: int = 5678
    N8N_WEBHOOK_URL: str = "http://localhost:5678/webhook"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # File Upload
    MAX_UPLOAD_SIZE: int = 100_000_000  # 100MB
    ALLOWED_EXTENSIONS: List[str] = [
        ".txt", ".pdf", ".docx", ".py", ".js", ".ts", 
        ".java", ".cpp", ".md", ".json", ".yaml", ".yml"
    ]
    UPLOAD_DIR: Path = Path("uploads")
    
    # Scraping
    PLAYWRIGHT_HEADLESS: bool = True
    SCRAPING_TIMEOUT: int = 30000
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Monitoring
    ENABLE_METRICS: bool = True
    PROMETHEUS_PORT: int = 9090
    
    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'
        case_sensitive = True
        extra = "ignore"


# Global settings instance
settings = Settings()


# Ensure upload directory exists
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
