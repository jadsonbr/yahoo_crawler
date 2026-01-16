"""
Yahoo Finance Crawler - A Python package for scraping stock data.

This package provides tools for crawling Yahoo Finance's equity screener
to extract stock symbols, names, and prices filtered by region.

Example usage:
    from yahoo_crawler import YahooFinanceCrawler, CSVExporter, ParquetExporter

    crawler = YahooFinanceCrawler(headless=True)
    result = crawler.crawl(region="Argentina")

    if result.success:
        # Export to CSV
        csv_exporter = CSVExporter()
        csv_exporter.export_result(result)

        # Export to Parquet
        parquet_exporter = ParquetExporter()
        parquet_exporter.export_result(result)
"""

from .config import Settings, get_settings
from .crawler import BaseCrawler, YahooFinanceCrawler
from .exporter import CSVExporter, ParquetExporter
from .logger import get_logger, setup_logging
from .models import CrawlerConfig, CrawlerResult, StockData

__version__ = "1.0.0"

__all__ = [
    # Core classes
    "YahooFinanceCrawler",
    "BaseCrawler",
    "CSVExporter",
    "ParquetExporter",
    # Models
    "StockData",
    "CrawlerConfig",
    "CrawlerResult",
    # Configuration
    "Settings",
    "get_settings",
    # Logging
    "setup_logging",
    "get_logger",
    # Version
    "__version__",
]
