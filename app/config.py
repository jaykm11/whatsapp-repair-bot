"""
Configuration management using Pydantic Settings
Loads environment variables from .env file
"""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # WhatsApp Cloud API credentials
    whatsapp_token: str = Field(..., description="Meta WhatsApp Cloud API access token")
    phone_number_id: str = Field(..., description="WhatsApp phone number ID")
    verify_token: str = Field(..., description="Webhook verification token")

    # Gemini AI credentials
    gemini_api_key: str = Field(..., description="Google Gemini API key")

    # Server configuration — Cloud Run injects PORT=8080
    port: int = Field(default=8080, description="Server port")
    log_level: str = Field(default="INFO", description="Logging level")

    # WhatsApp API version
    whatsapp_api_version: str = Field(default="v21.0", description="WhatsApp API version")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
