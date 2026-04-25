"""
MemoryTwin Configuration Settings

This module defines application settings using Pydantic for validation
and loading from environment variables and .env file.
"""

import os
from typing import List

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
except ImportError:
    from pydantic import BaseSettings
    SettingsConfigDict = dict  # Fallback for older versions

from pydantic import Field, computed_field, field_validator


class Settings(BaseSettings):
    """Application settings with validation and defaults."""

    # App Configuration
    APP_NAME: str = Field(default="MemoryTwin API", description="Name of the application")
    APP_VERSION: str = Field(default="1.0.0", description="Version of the application")
    ENVIRONMENT: str = Field(default="development", description="Environment (development/production)")
    DEBUG: bool = Field(default=True, description="Enable debug mode")

    # Server Configuration
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8000, description="Server port", ge=1, le=65535)

    # Security Configuration
    SECRET_KEY: str = Field(..., description="Secret key for JWT tokens", repr=False)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=1440, description="JWT token expiration in minutes")

    # CORS Configuration
    ALLOWED_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000"],
        description="Allowed CORS origins"
    )

    # Database Configuration
    DATABASE_URL: str = Field(
        default="postgresql://user:password@localhost/memorytwin",
        description="Database connection URL"
    )

    # AI Configuration
    OPENAI_API_KEY: str = Field(..., description="OpenAI API key", repr=False)
    OPENAI_MODEL: str = Field(default="gpt-4.1-mini", description="OpenAI model for chat")
    EMBEDDING_MODEL: str = Field(default="text-embedding-3-large", description="Model for embeddings")

    # Vector Database Configuration
    VECTOR_DB_PROVIDER: str = Field(default="chromadb", description="Vector database provider")
    CHROMA_PATH: str = Field(default="./data/chroma", description="Path to ChromaDB storage")

    # Storage Configuration
    STORAGE_PROVIDER: str = Field(default="local", description="Storage provider")
    UPLOAD_DIR: str = Field(default="./data/uploads", description="Directory for uploads")

    # Logging Configuration
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_allowed_origins(cls, v):
        """Parse comma-separated origins string into list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("PORT")
    @classmethod
    def validate_port(cls, v):
        """Ensure port is within valid range."""
        if not (1 <= v <= 65535):
            raise ValueError("Port must be between 1 and 65535")
        return v

    @computed_field
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT.lower() == "production"

    @computed_field
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.ENVIRONMENT.lower() == "development"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",
    )


# Create singleton settings instance
settings = Settings()</content>
<parameter name="filePath">c:\Users\moses\memorytwin\memorytwin-backend\app\core\config.py