"""
Configuration management for Yahoo Finance Crawler.

This module handles environment variables and application settings
using pydantic-settings for validation and type safety.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Environment variables are prefixed with CRAWLER_ by default.
    Example: CRAWLER_HEADLESS=true
    """

    model_config = SettingsConfigDict(
        env_prefix="CRAWLER_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Browser settings
    headless: bool = Field(default=True, description="Run browser in headless mode")
    browser_timeout: int = Field(default=30, ge=5, le=120, description="Browser timeout in seconds")

    # Crawler settings
    max_retries: int = Field(
        default=3, ge=1, le=10, description="Maximum retry attempts for failed operations"
    )
    scroll_pause: float = Field(
        default=1.0, ge=0.5, le=5.0, description="Pause duration between scroll operations"
    )
    max_scroll_attempts: int = Field(
        default=50, ge=10, le=200, description="Maximum scroll attempts to load all data"
    )

    # Output settings
    output_dir: str = Field(default="output", description="Directory for output files")
    csv_encoding: str = Field(default="utf-8", description="Encoding for CSV output files")

    # Logging settings
    log_level: str = Field(
        default="INFO", description="Logging level (DEBUG, INFO, WARNING, ERROR)"
    )
    log_json: bool = Field(default=False, description="Output logs in JSON format")

    # Optional: AWS/Cloud settings for production deployment
    aws_region: str | None = Field(default=None, description="AWS region for S3/SQS integration")
    s3_bucket: str | None = Field(default=None, description="S3 bucket for output storage")
    sqs_queue_url: str | None = Field(default=None, description="SQS queue URL for job processing")


@lru_cache
def get_settings() -> Settings:
    """
    Get cached application settings.

    Settings are loaded once and cached for subsequent calls.

    Returns:
        Settings instance with loaded configuration
    """
    return Settings()
