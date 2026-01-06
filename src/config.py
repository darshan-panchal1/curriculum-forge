import os
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """Application configuration using Pydantic Settings."""
    
    # API Keys
    groq_api_key: str
    
    # Model Configuration
    groq_model: str = "llama-3.3-70b-versatile"
    groq_temperature: float = 0.7
    groq_max_tokens: int = 4096
    
    # Qdrant Configuration
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_collection_name: str = "educational_standards"
    
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True
    
    # Agent Configuration
    max_iterations: int = 5
    enable_accessibility_audit: bool = True
    
    # MCP Server Configuration
    mcp_host: str = "localhost"
    mcp_port: int = 8001
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()