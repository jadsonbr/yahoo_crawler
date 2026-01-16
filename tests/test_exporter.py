"""
Unit tests for Yahoo Finance Crawler exporters (CSV and Parquet).
"""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd
import pytest

from yahoo_crawler.exporter import CSVExporter, ParquetExporter
from yahoo_crawler.models import CrawlerResult, StockData


class TestCSVExporter:
    """Tests for CSVExporter class."""
    
    def test_export_to_file(
        self,
        sample_stocks: list[StockData],
        tmp_output_dir: Path,
    ):
        """Test exporting stocks to a CSV file."""
        exporter = CSVExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_to_file(
            stocks=sample_stocks,
            region="Argentina",
        )
        
        assert output_path.exists()
        assert output_path.suffix == ".csv"
        assert "argentina" in output_path.name.lower()
        
        # Verify content
        with open(output_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        assert len(rows) == 5
        assert rows[0]["symbol"] == "AAPL"
        assert rows[0]["name"] == "Apple Inc."
        assert rows[0]["price"] == "150.25"
    
    def test_export_to_specific_filepath(
        self,
        sample_stocks: list[StockData],
        tmp_output_dir: Path,
    ):
        """Test exporting to a specific file path."""
        exporter = CSVExporter(output_dir=tmp_output_dir)
        specific_path = tmp_output_dir / "custom_output.csv"
        
        output_path = exporter.export_to_file(
            stocks=sample_stocks,
            filepath=specific_path,
        )
        
        assert output_path == specific_path
        assert output_path.exists()
    
    def test_export_creates_output_dir(
        self,
        sample_stocks: list[StockData],
        tmp_path: Path,
    ):
        """Test that export creates output directory if it doesn't exist."""
        new_output_dir = tmp_path / "new_dir" / "nested"
        exporter = CSVExporter(output_dir=new_output_dir)
        
        output_path = exporter.export_to_file(
            stocks=sample_stocks,
            region="Test",
        )
        
        assert new_output_dir.exists()
        assert output_path.exists()
    
    def test_export_result_success(
        self,
        successful_crawler_result: CrawlerResult,
        tmp_output_dir: Path,
    ):
        """Test exporting a successful crawler result."""
        exporter = CSVExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_result(successful_crawler_result)
        
        assert output_path is not None
        assert output_path.exists()
    
    def test_export_result_failure(
        self,
        failed_crawler_result: CrawlerResult,
        tmp_output_dir: Path,
    ):
        """Test that exporting a failed result returns None."""
        exporter = CSVExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_result(failed_crawler_result)
        
        assert output_path is None
    
    def test_export_result_empty(
        self,
        empty_crawler_result: CrawlerResult,
        tmp_output_dir: Path,
    ):
        """Test that exporting an empty result returns None."""
        exporter = CSVExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_result(empty_crawler_result)
        
        assert output_path is None
    
    def test_export_to_string(self, sample_stocks: list[StockData]):
        """Test exporting stocks to a CSV string."""
        exporter = CSVExporter()
        csv_string = exporter.export_to_string(sample_stocks)
        
        assert '"symbol","name","price"' in csv_string
        assert '"AAPL","Apple Inc.","150.25"' in csv_string
        assert '"GOOGL","Alphabet Inc.","2800.50"' in csv_string
    
    def test_csv_quoting(
        self,
        tmp_output_dir: Path,
    ):
        """Test that CSV values are properly quoted."""
        stocks = [
            StockData(
                symbol="TEST",
                name='Company with "quotes"',
                price="100.00",
            ),
            StockData(
                symbol="COMMA",
                name="Company, with, commas",
                price="200.00",
            ),
        ]
        
        exporter = CSVExporter(output_dir=tmp_output_dir)
        csv_string = exporter.export_to_string(stocks)
        
        # All values should be quoted
        lines = csv_string.strip().split("\n")
        for line in lines:
            # Each field should be enclosed in quotes
            assert line.count('"') >= 6  # At least 3 fields * 2 quotes each
    
    def test_unicode_handling(
        self,
        tmp_output_dir: Path,
    ):
        """Test handling of unicode characters in stock data."""
        stocks = [
            StockData(
                symbol="AMX.BA",
                name="América Móvil, S.A.B. de C.V.",
                price="2089.00",
            ),
            StockData(
                symbol="日本",
                name="日本企業株式会社",
                price="1000.00",
            ),
        ]
        
        exporter = CSVExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_to_file(stocks, region="International")
        
        # Read back and verify
        with open(output_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        assert "América Móvil" in content
        assert "日本企業株式会社" in content
    
    def test_fieldnames_order(self, sample_stocks: list[StockData]):
        """Test that CSV fieldnames are in correct order."""
        exporter = CSVExporter()
        csv_string = exporter.export_to_string(sample_stocks)

        # First line should be header in correct order
        header_line = csv_string.split("\n")[0].strip()
        assert header_line == '"symbol","name","price"'
    
    def test_generate_filename(self):
        """Test filename generation."""
        exporter = CSVExporter()
        
        # Access private method for testing
        filename = exporter._generate_filename("Argentina")
        
        assert filename.startswith("stocks_argentina_")
        assert filename.endswith(".csv")
        
        # Test with multi-word region
        filename2 = exporter._generate_filename("United States")
        assert "united_states" in filename2.lower()
    
    def test_empty_stocks_list(self, tmp_output_dir: Path):
        """Test exporting an empty stocks list."""
        exporter = CSVExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_to_file(stocks=[], region="Empty")

        assert output_path.exists()

        # File should only contain header
        with open(output_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        assert len(lines) == 1  # Only header
        assert "symbol" in lines[0]


class TestParquetExporter:
    """Tests for ParquetExporter class."""

    def test_export_to_file(
        self,
        sample_stocks: list[StockData],
        tmp_output_dir: Path,
    ):
        """Test exporting stocks to a Parquet file."""
        exporter = ParquetExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_to_file(
            stocks=sample_stocks,
            region="Argentina",
        )

        assert output_path.exists()
        assert output_path.suffix == ".parquet"
        assert "argentina" in output_path.name.lower()

        # Verify content
        df = pd.read_parquet(output_path)

        assert len(df) == 5
        assert df.iloc[0]["symbol"] == "AAPL"
        assert df.iloc[0]["name"] == "Apple Inc."
        assert df.iloc[0]["price"] == "150.25"

    def test_export_to_specific_filepath(
        self,
        sample_stocks: list[StockData],
        tmp_output_dir: Path,
    ):
        """Test exporting to a specific file path."""
        exporter = ParquetExporter(output_dir=tmp_output_dir)
        specific_path = tmp_output_dir / "custom_output.parquet"

        output_path = exporter.export_to_file(
            stocks=sample_stocks,
            filepath=specific_path,
        )

        assert output_path == specific_path
        assert output_path.exists()

    def test_export_creates_output_dir(
        self,
        sample_stocks: list[StockData],
        tmp_path: Path,
    ):
        """Test that export creates output directory if it doesn't exist."""
        new_output_dir = tmp_path / "new_dir" / "nested"
        exporter = ParquetExporter(output_dir=new_output_dir)

        output_path = exporter.export_to_file(
            stocks=sample_stocks,
            region="Test",
        )

        assert new_output_dir.exists()
        assert output_path.exists()

    def test_export_result_success(
        self,
        successful_crawler_result: CrawlerResult,
        tmp_output_dir: Path,
    ):
        """Test exporting a successful crawler result."""
        exporter = ParquetExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_result(successful_crawler_result)

        assert output_path is not None
        assert output_path.exists()

    def test_export_result_failure(
        self,
        failed_crawler_result: CrawlerResult,
        tmp_output_dir: Path,
    ):
        """Test that exporting a failed result returns None."""
        exporter = ParquetExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_result(failed_crawler_result)

        assert output_path is None

    def test_export_result_empty(
        self,
        empty_crawler_result: CrawlerResult,
        tmp_output_dir: Path,
    ):
        """Test that exporting an empty result returns None."""
        exporter = ParquetExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_result(empty_crawler_result)

        assert output_path is None

    def test_export_to_bytes(self, sample_stocks: list[StockData]):
        """Test exporting stocks to Parquet bytes."""
        exporter = ParquetExporter()
        parquet_bytes = exporter.export_to_bytes(sample_stocks)

        assert isinstance(parquet_bytes, bytes)
        assert len(parquet_bytes) > 0

        # Verify bytes can be read back
        import io

        df = pd.read_parquet(io.BytesIO(parquet_bytes))
        assert len(df) == 5
        assert "symbol" in df.columns

    def test_compression_options(
        self,
        sample_stocks: list[StockData],
        tmp_output_dir: Path,
    ):
        """Test different compression options."""
        compressions = ["snappy", "gzip", "brotli", None]

        for compression in compressions:
            exporter = ParquetExporter(
                output_dir=tmp_output_dir,
                compression=compression,
            )
            output_path = exporter.export_to_file(
                stocks=sample_stocks,
                filepath=tmp_output_dir / f"test_{compression}.parquet",
            )

            assert output_path.exists()
            df = pd.read_parquet(output_path)
            assert len(df) == 5

    def test_unicode_handling(
        self,
        tmp_output_dir: Path,
    ):
        """Test handling of unicode characters in stock data."""
        stocks = [
            StockData(
                symbol="AMX.BA",
                name="América Móvil, S.A.B. de C.V.",
                price="2089.00",
            ),
            StockData(
                symbol="日本",
                name="日本企業株式会社",
                price="1000.00",
            ),
        ]

        exporter = ParquetExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_to_file(stocks, region="International")

        # Read back and verify
        df = pd.read_parquet(output_path)

        assert "América Móvil" in df["name"].values[0]
        assert "日本企業株式会社" in df["name"].values[1]

    def test_generate_filename(self):
        """Test filename generation."""
        exporter = ParquetExporter()

        filename = exporter._generate_filename("Argentina")

        assert filename.startswith("stocks_argentina_")
        assert filename.endswith(".parquet")

        # Test with multi-word region
        filename2 = exporter._generate_filename("United States")
        assert "united_states" in filename2.lower()

    def test_empty_stocks_list(self, tmp_output_dir: Path):
        """Test exporting an empty stocks list."""
        exporter = ParquetExporter(output_dir=tmp_output_dir)
        output_path = exporter.export_to_file(stocks=[], region="Empty")

        assert output_path.exists()

        df = pd.read_parquet(output_path)
        assert len(df) == 0
        assert list(df.columns) == ["symbol", "name", "price"]

    def test_dataframe_columns(self, sample_stocks: list[StockData]):
        """Test that DataFrame has correct columns."""
        exporter = ParquetExporter()
        df = exporter._stocks_to_dataframe(sample_stocks)

        assert list(df.columns) == ["symbol", "name", "price"]
        assert len(df) == 5
