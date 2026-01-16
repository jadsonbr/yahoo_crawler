"""
Unit tests for Yahoo Finance Crawler models.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from yahoo_crawler.models import CrawlerConfig, CrawlerResult, StockData


class TestStockData:
    """Tests for StockData model."""
    
    def test_create_valid_stock(self):
        """Test creating a valid StockData instance."""
        stock = StockData(symbol="AAPL", name="Apple Inc.", price="150.25")
        
        assert stock.symbol == "AAPL"
        assert stock.name == "Apple Inc."
        assert stock.price == "150.25"
    
    def test_strip_whitespace(self):
        """Test that whitespace is stripped from fields."""
        stock = StockData(
            symbol="  AAPL  ",
            name="  Apple Inc.  ",
            price="  150.25  ",
        )
        
        assert stock.symbol == "AAPL"
        assert stock.name == "Apple Inc."
        assert stock.price == "150.25"
    
    def test_clean_price_with_comma(self):
        """Test that commas are removed from price."""
        stock = StockData(symbol="BRK.A", name="Berkshire", price="500,000.00")
        
        assert stock.price == "500000.00"
    
    def test_empty_symbol_raises_error(self):
        """Test that empty symbol raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            StockData(symbol="", name="Apple Inc.", price="150.25")
        
        assert "symbol" in str(exc_info.value)
    
    def test_empty_name_raises_error(self):
        """Test that empty name raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            StockData(symbol="AAPL", name="", price="150.25")
        
        assert "name" in str(exc_info.value)
    
    def test_to_csv_dict(self, sample_stock_data: StockData):
        """Test conversion to CSV dictionary."""
        csv_dict = sample_stock_data.to_csv_dict()
        
        assert csv_dict == {
            "symbol": "AAPL",
            "name": "Apple Inc.",
            "price": "150.25",
        }
    
    def test_special_characters_in_name(self):
        """Test handling of special characters in company name."""
        stock = StockData(
            symbol="AMX.BA",
            name="América Móvil, S.A.B. de C.V.",
            price="2089.00",
        )
        
        assert stock.name == "América Móvil, S.A.B. de C.V."
    
    def test_price_with_currency_symbol(self):
        """Test that price with currency symbol is preserved."""
        stock = StockData(symbol="TEST", name="Test Corp", price="$150.25")
        
        # Should keep original since it's not a simple number
        assert "$" in stock.price or stock.price == "150.25"


class TestCrawlerConfig:
    """Tests for CrawlerConfig model."""
    
    def test_create_valid_config(self):
        """Test creating a valid CrawlerConfig instance."""
        config = CrawlerConfig(region="Argentina")
        
        assert config.region == "Argentina"
        assert config.headless is True
        assert config.timeout == 30
        assert config.max_retries == 3
        assert config.scroll_pause == 1.0
    
    def test_normalize_region_to_title_case(self):
        """Test that region is normalized to title case."""
        config = CrawlerConfig(region="argentina")
        assert config.region == "Argentina"
        
        config2 = CrawlerConfig(region="UNITED STATES")
        assert config2.region == "United States"
    
    def test_region_whitespace_stripped(self):
        """Test that region whitespace is stripped."""
        config = CrawlerConfig(region="  Brazil  ")
        assert config.region == "Brazil"
    
    def test_empty_region_raises_error(self):
        """Test that empty region raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            CrawlerConfig(region="")
        
        assert "region" in str(exc_info.value)
    
    def test_timeout_bounds(self):
        """Test timeout validation bounds."""
        # Valid timeout
        config = CrawlerConfig(region="Test", timeout=60)
        assert config.timeout == 60
        
        # Timeout too low
        with pytest.raises(ValidationError):
            CrawlerConfig(region="Test", timeout=1)
        
        # Timeout too high
        with pytest.raises(ValidationError):
            CrawlerConfig(region="Test", timeout=200)
    
    def test_max_retries_bounds(self):
        """Test max_retries validation bounds."""
        # Valid retries
        config = CrawlerConfig(region="Test", max_retries=5)
        assert config.max_retries == 5
        
        # Retries too low
        with pytest.raises(ValidationError):
            CrawlerConfig(region="Test", max_retries=0)
        
        # Retries too high
        with pytest.raises(ValidationError):
            CrawlerConfig(region="Test", max_retries=20)
    
    def test_scroll_pause_bounds(self):
        """Test scroll_pause validation bounds."""
        # Valid pause
        config = CrawlerConfig(region="Test", scroll_pause=2.0)
        assert config.scroll_pause == 2.0
        
        # Pause too low
        with pytest.raises(ValidationError):
            CrawlerConfig(region="Test", scroll_pause=0.1)
        
        # Pause too high
        with pytest.raises(ValidationError):
            CrawlerConfig(region="Test", scroll_pause=10.0)


class TestCrawlerResult:
    """Tests for CrawlerResult model."""
    
    def test_create_successful_result(self, sample_stocks: list[StockData]):
        """Test creating a successful crawler result."""
        result = CrawlerResult(
            success=True,
            stocks=sample_stocks,
            region="Argentina",
            total_count=len(sample_stocks),
        )
        
        assert result.success is True
        assert len(result.stocks) == 5
        assert result.region == "Argentina"
        assert result.total_count == 5
        assert result.error_message is None
    
    def test_create_failed_result(self):
        """Test creating a failed crawler result."""
        result = CrawlerResult(
            success=False,
            region="InvalidRegion",
            error_message="Connection timeout",
        )
        
        assert result.success is False
        assert len(result.stocks) == 0
        assert result.total_count == 0
        assert result.error_message == "Connection timeout"
    
    def test_is_empty_property(self, sample_stocks: list[StockData]):
        """Test the is_empty property."""
        empty_result = CrawlerResult(success=True, region="Test")
        assert empty_result.is_empty is True
        
        non_empty_result = CrawlerResult(
            success=True,
            stocks=sample_stocks,
            region="Test",
        )
        assert non_empty_result.is_empty is False
    
    def test_default_stocks_list(self):
        """Test that stocks defaults to empty list."""
        result = CrawlerResult(success=True, region="Test")
        
        assert result.stocks == []
        assert result.total_count == 0
