"""
Application Settings
Centralized configuration using Pydantic Settings.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""
    
    # ========================================================================
    # API Configuration
    # ========================================================================
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # ========================================================================
    # GitLab Configuration
    # ========================================================================
    gitlab_url: str = "https://gitlab.com"
    gitlab_token: str
    gitlab_webhook_secret: Optional[str] = None
    
    # ========================================================================
    # AWS Configuration (for Bedrock)
    # ========================================================================
    aws_region: str = "us-east-1"
    aws_profile: Optional[str] = None
    
    # ========================================================================
    # Bedrock Model Configuration
    # ========================================================================
    bedrock_region: str = "us-east-1"
    
    # Supervisor Agent - Claude 3.5 Sonnet (smart orchestrator)
    supervisor_model_id: str = "anthropic.claude-3-5-sonnet-20240307-v1:0"
    supervisor_temperature: float = 0.7
    supervisor_max_tokens: int = 4096
    
    # Worker Agents - Claude 3 Haiku (fast, cost-effective)
    worker_model_id: str = "anthropic.claude-3-haiku-20240307-v1:0"
    worker_temperature: float = 0.3
    worker_max_tokens: int = 4096
    
    # ========================================================================
    # Config Data Storage
    # ========================================================================
    config_data_path: str = "config_data"
    
    # ========================================================================
    # Validation Configuration
    # ========================================================================
    # Default branch to fetch golden configs from
    golden_config_branch: str = "main"
    
    # Timeout for entire validation run (seconds)
    validation_timeout: float = 600.0  # 10 minutes
    
    # Timeout for individual agent execution (seconds)
    agent_timeout: float = 120.0  # 2 minutes
    
    # ========================================================================
    # Logging
    # ========================================================================
    log_level: str = "INFO"
    
    # ========================================================================
    # Pydantic Configuration
    # ========================================================================
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """
    Get application settings.
    
    Returns:
        Settings instance
    """
    return settings

