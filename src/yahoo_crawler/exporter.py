"""
Export functionality for Yahoo Finance Crawler.

This module handles exporting scraped stock data to CSV and Parquet formats
with proper encoding and formatting.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal, TextIO

import pandas as pd

if TYPE_CHECKING:
    CompressionType = Literal["snappy", "gzip", "brotli", "lz4", "zstd"] | None

from .config import get_settings
from .logger import get_logger
from .models import CrawlerResult, StockData


class CSVExporter:
    """
    Handles exporting stock data to CSV files.

    Supports both file-based and stream-based export with
    configurable formatting options.
    """

    FIELDNAMES = ["symbol", "name", "price"]

    def __init__(
        self,
        output_dir: str | Path | None = None,
        encoding: str | None = None,
    ) -> None:
        """
        Initialize the CSV exporter.

        Args:
            output_dir: Directory for output files (default from settings)
            encoding: CSV file encoding (default from settings)
        """
        settings = get_settings()
        self.output_dir = Path(output_dir or settings.output_dir)
        self.encoding = encoding or settings.csv_encoding
        self.logger = get_logger(self.__class__.__name__)

    def _ensure_output_dir(self) -> None:
        """Create output directory if it doesn't exist."""
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _generate_filename(self, region: str) -> str:
        """
        Generate a timestamped filename for the export.

        Args:
            region: Region name for the filename

        Returns:
            Generated filename
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_region = region.lower().replace(" ", "_")
        return f"stocks_{safe_region}_{timestamp}.csv"

    def export_to_file(
        self,
        stocks: list[StockData],
        filepath: str | Path | None = None,
        region: str = "unknown",
    ) -> Path:
        """
        Export stock data to a CSV file.

        Args:
            stocks: List of StockData to export
            filepath: Optional specific file path
            region: Region name for auto-generated filename

        Returns:
            Path to the created CSV file
        """
        self._ensure_output_dir()

        if filepath:
            output_path = Path(filepath)
        else:
            filename = self._generate_filename(region)
            output_path = self.output_dir / filename

        self.logger.info("Exporting stocks to CSV", filepath=str(output_path), count=len(stocks))

        with open(output_path, "w", newline="", encoding=self.encoding) as f:
            self._write_csv(f, stocks)

        self.logger.info("CSV export completed", filepath=str(output_path))
        return output_path

    def export_result(
        self,
        result: CrawlerResult,
        filepath: str | Path | None = None,
    ) -> Path | None:
        """
        Export a CrawlerResult to CSV.

        Args:
            result: CrawlerResult containing stocks to export
            filepath: Optional specific file path

        Returns:
            Path to created file, or None if export failed
        """
        if not result.success:
            self.logger.warning("Cannot export failed crawl result", error=result.error_message)
            return None

        if result.is_empty:
            self.logger.warning("No stocks to export")
            return None

        return self.export_to_file(
            stocks=result.stocks,
            filepath=filepath,
            region=result.region,
        )

    def _write_csv(self, file: TextIO, stocks: list[StockData]) -> None:
        """
        Write stock data to a CSV file object.

        Args:
            file: File object to write to
            stocks: List of StockData to write
        """
        writer = csv.DictWriter(
            file,
            fieldnames=self.FIELDNAMES,
            quoting=csv.QUOTE_ALL,
        )
        writer.writeheader()

        for stock in stocks:
            writer.writerow(stock.to_csv_dict())

    def export_to_string(self, stocks: list[StockData]) -> str:
        """
        Export stock data to a CSV string.

        Useful for streaming or API responses.

        Args:
            stocks: List of StockData to export

        Returns:
            CSV content as string
        """
        import io

        output = io.StringIO()
        self._write_csv(output, stocks)
        return output.getvalue()


class ParquetExporter:
    """
    Handles exporting stock data to Parquet files.

    Uses pandas and pyarrow for efficient columnar storage
    with compression support.
    """

    def __init__(
        self,
        output_dir: str | Path | None = None,
        compression: Literal["snappy", "gzip", "brotli", "lz4", "zstd"] | None = "snappy",
    ) -> None:
        """
        Initialize the Parquet exporter.

        Args:
            output_dir: Directory for output files (default from settings)
            compression: Compression codec (snappy, gzip, brotli, lz4, zstd, None)
        """
        settings = get_settings()
        self.output_dir = Path(output_dir or settings.output_dir)
        self.compression: Literal["snappy", "gzip", "brotli", "lz4", "zstd"] | None = compression
        self.logger = get_logger(self.__class__.__name__)

    def _ensure_output_dir(self) -> None:
        """Create output directory if it doesn't exist."""
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _generate_filename(self, region: str) -> str:
        """
        Generate a timestamped filename for the export.

        Args:
            region: Region name for the filename

        Returns:
            Generated filename
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_region = region.lower().replace(" ", "_")
        return f"stocks_{safe_region}_{timestamp}.parquet"

    def _stocks_to_dataframe(self, stocks: list[StockData]) -> pd.DataFrame:
        """
        Convert list of StockData to pandas DataFrame.

        Args:
            stocks: List of StockData to convert

        Returns:
            DataFrame with stock data
        """
        if not stocks:
            return pd.DataFrame(columns=["symbol", "name", "price"])
        return pd.DataFrame([stock.to_csv_dict() for stock in stocks])

    def export_to_file(
        self,
        stocks: list[StockData],
        filepath: str | Path | None = None,
        region: str = "unknown",
    ) -> Path:
        """
        Export stock data to a Parquet file.

        Args:
            stocks: List of StockData to export
            filepath: Optional specific file path
            region: Region name for auto-generated filename

        Returns:
            Path to the created Parquet file
        """
        self._ensure_output_dir()

        if filepath:
            output_path = Path(filepath)
        else:
            filename = self._generate_filename(region)
            output_path = self.output_dir / filename

        self.logger.info(
            "Exporting stocks to Parquet",
            filepath=str(output_path),
            count=len(stocks),
            compression=self.compression,
        )

        df = self._stocks_to_dataframe(stocks)
        df.to_parquet(
            output_path,
            engine="pyarrow",
            compression=self.compression,
            index=False,
        )

        self.logger.info("Parquet export completed", filepath=str(output_path))
        return output_path

    def export_result(
        self,
        result: CrawlerResult,
        filepath: str | Path | None = None,
    ) -> Path | None:
        """
        Export a CrawlerResult to Parquet.

        Args:
            result: CrawlerResult containing stocks to export
            filepath: Optional specific file path

        Returns:
            Path to created file, or None if export failed
        """
        if not result.success:
            self.logger.warning(
                "Cannot export failed crawl result",
                error=result.error_message,
            )
            return None

        if result.is_empty:
            self.logger.warning("No stocks to export")
            return None

        return self.export_to_file(
            stocks=result.stocks,
            filepath=filepath,
            region=result.region,
        )

    def export_to_bytes(self, stocks: list[StockData]) -> bytes:
        """
        Export stock data to Parquet bytes.

        Useful for streaming or API responses.

        Args:
            stocks: List of StockData to export

        Returns:
            Parquet content as bytes
        """
        import io

        buffer = io.BytesIO()
        df = self._stocks_to_dataframe(stocks)
        df.to_parquet(
            buffer,
            engine="pyarrow",
            compression=self.compression,
            index=False,
        )
        return buffer.getvalue()
