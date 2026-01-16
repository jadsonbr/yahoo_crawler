"""
Data models for Yahoo Finance Crawler.

This module defines Pydantic models for stock data validation and serialization.
"""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class StockData(BaseModel):
    """
    Represents stock data scraped from Yahoo Finance.

    Attributes:
        symbol: The stock ticker symbol (e.g., 'AAPL', 'GOOGL')
        name: The company name
        price: The intraday price as a string (preserves original formatting)
    """

    symbol: str = Field(..., min_length=1, description="Stock ticker symbol")
    name: str = Field(..., min_length=1, description="Company name")
    price: str = Field(..., description="Intraday price")

    @field_validator("symbol", "name")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        """Remove leading and trailing whitespace from string fields."""
        return v.strip()

    @field_validator("price")
    @classmethod
    def clean_price(cls, v: str) -> str:
        """Clean and validate price string."""
        cleaned = v.strip().replace(",", "")
        # Validate it's a valid number
        try:
            Decimal(cleaned)
        except Exception:
            # Keep original if not a simple number (might have currency symbols, etc.)
            return v.strip()
        return cleaned

    def to_csv_dict(self) -> dict[str, str]:
        """Convert to dictionary suitable for CSV export."""
        return {
            "symbol": self.symbol,
            "name": self.name,
            "price": self.price,
        }


class CrawlerConfig(BaseModel):
    """
    Configuration for the Yahoo Finance crawler.

    Attributes:
        region: The region filter for stock screening
        headless: Whether to run browser in headless mode
        timeout: Page load timeout in seconds
        max_retries: Maximum number of retry attempts
        scroll_pause: Pause duration between scrolls in seconds
    """

    region: str = Field(
        ..., min_length=1, description="Region filter (e.g., 'Argentina', 'Brazil')"
    )
    headless: bool = Field(default=True, description="Run browser in headless mode")
    timeout: int = Field(default=30, ge=5, le=120, description="Page load timeout in seconds")
    max_retries: int = Field(default=3, ge=1, le=10, description="Maximum retry attempts")
    scroll_pause: float = Field(default=1.0, ge=0.5, le=5.0, description="Pause between scrolls")
    output_file: str | None = Field(default=None, description="Output CSV file path")

    @field_validator("region")
    @classmethod
    def normalize_region(cls, v: str) -> str:
        """Normalize region name to title case."""
        return v.strip().title()


class CrawlerResult(BaseModel):
    """
    Result of a crawling operation.

    Attributes:
        success: Whether the operation was successful
        stocks: List of scraped stock data
        region: The region that was crawled
        total_count: Total number of stocks found
        error_message: Error message if operation failed
    """

    success: bool
    stocks: list[StockData] = Field(default_factory=list)
    region: str
    total_count: int = 0
    error_message: str | None = None

    @property
    def is_empty(self) -> bool:
        """Check if no stocks were found."""
        return len(self.stocks) == 0
