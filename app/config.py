"""
Configuration management using Pydantic Settings
Loads environment variables from .env file
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # WhatsApp Cloud API credentials — injected via Secret Manager on Cloud Run
    whatsapp_token: str = Field(default="", description="Meta WhatsApp Cloud API access token")
    phone_number_id: str = Field(default="", description="WhatsApp phone number ID")
    verify_token: str = Field(default="", description="Webhook verification token")

    # Gemini AI credentials
    gemini_api_key: str = Field(default="", description="Google Gemini API key")

    # Server configuration — Cloud Run injects PORT=8080
    port: int = Field(default=8080, description="Server port")
    log_level: str = Field(default="INFO", description="Logging level")

    # WhatsApp API version
    whatsapp_api_version: str = Field(default="v21.0", description="WhatsApp API version")


settings = Settings()
