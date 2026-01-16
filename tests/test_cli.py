"""
Unit tests for Yahoo Finance Crawler CLI.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from yahoo_crawler.cli import list_regions, main, parse_args


class TestParseArgs:
    """Tests for argument parsing."""
    
    def test_parse_region_required(self):
        """Test that region argument is required."""
        with pytest.raises(SystemExit):
            parse_args([])
    
    def test_parse_region_short_flag(self):
        """Test parsing region with short flag."""
        args = parse_args(["-r", "Argentina"])
        assert args.region == "Argentina"
    
    def test_parse_region_long_flag(self):
        """Test parsing region with long flag."""
        args = parse_args(["--region", "Brazil"])
        assert args.region == "Brazil"
    
    def test_parse_output_file(self):
        """Test parsing output file argument."""
        args = parse_args(["-r", "Test", "-o", "output.csv"])
        assert args.output == "output.csv"
        
        args2 = parse_args(["-r", "Test", "--output", "custom.csv"])
        assert args2.output == "custom.csv"
    
    def test_parse_no_headless(self):
        """Test parsing no-headless flag."""
        args = parse_args(["-r", "Test"])
        assert args.no_headless is False
        
        args2 = parse_args(["-r", "Test", "--no-headless"])
        assert args2.no_headless is True
    
    def test_parse_timeout(self):
        """Test parsing timeout argument."""
        args = parse_args(["-r", "Test"])
        assert args.timeout == 30  # default
        
        args2 = parse_args(["-r", "Test", "--timeout", "60"])
        assert args2.timeout == 60
    
    def test_parse_scroll_pause(self):
        """Test parsing scroll-pause argument."""
        args = parse_args(["-r", "Test"])
        assert args.scroll_pause == 1.0  # default
        
        args2 = parse_args(["-r", "Test", "--scroll-pause", "2.5"])
        assert args2.scroll_pause == 2.5
    
    def test_parse_max_scroll(self):
        """Test parsing max-scroll argument."""
        args = parse_args(["-r", "Test"])
        assert args.max_scroll == 50  # default
        
        args2 = parse_args(["-r", "Test", "--max-scroll", "100"])
        assert args2.max_scroll == 100
    
    def test_parse_output_dir(self):
        """Test parsing output-dir argument."""
        args = parse_args(["-r", "Test"])
        assert args.output_dir == "output"  # default
        
        args2 = parse_args(["-r", "Test", "--output-dir", "/tmp/data"])
        assert args2.output_dir == "/tmp/data"
    
    def test_parse_verbose(self):
        """Test parsing verbose flag."""
        args = parse_args(["-r", "Test"])
        assert args.verbose is False
        
        args2 = parse_args(["-r", "Test", "-v"])
        assert args2.verbose is True
        
        args3 = parse_args(["-r", "Test", "--verbose"])
        assert args3.verbose is True
    
    def test_parse_json_logs(self):
        """Test parsing json-logs flag."""
        args = parse_args(["-r", "Test"])
        assert args.json_logs is False
        
        args2 = parse_args(["-r", "Test", "--json-logs"])
        assert args2.json_logs is True
    
    def test_parse_list_regions(self):
        """Test parsing list-regions flag."""
        args = parse_args(["-r", "Test", "--list-regions"])
        assert args.list_regions is True
    
    def test_parse_region_with_spaces(self):
        """Test parsing region with spaces."""
        args = parse_args(["-r", "United States"])
        assert args.region == "United States"


class TestListRegions:
    """Tests for list_regions function."""
    
    def test_list_regions_output(self, capsys):
        """Test that list_regions prints regions."""
        list_regions()
        
        captured = capsys.readouterr()
        
        assert "Argentina" in captured.out
        assert "Brazil" in captured.out
        assert "United States" in captured.out
        assert "(ar)" in captured.out  # region code


class TestMain:
    """Tests for main CLI function."""
    
    def test_main_list_regions_flag(self, capsys):
        """Test main with --list-regions flag."""
        # Note: parse_args requires -r even with --list-regions due to argparse
        # So we test list_regions separately
        exit_code = main(["--region", "dummy", "--list-regions"])
        
        assert exit_code == 0
        captured = capsys.readouterr()
        assert "Argentina" in captured.out
    
    @patch("yahoo_crawler.cli.YahooFinanceCrawler")
    @patch("yahoo_crawler.cli.CSVExporter")
    @patch("yahoo_crawler.cli.setup_logging")
    def test_main_successful_crawl(
        self,
        mock_setup_logging: MagicMock,
        mock_exporter_class: MagicMock,
        mock_crawler_class: MagicMock,
        tmp_path,
        sample_stocks,
    ):
        """Test main with successful crawl."""
        from yahoo_crawler.models import CrawlerResult
        
        # Setup mocks
        mock_crawler = MagicMock()
        mock_crawler_class.return_value = mock_crawler
        mock_crawler.crawl.return_value = CrawlerResult(
            success=True,
            stocks=sample_stocks,
            region="Argentina",
            total_count=len(sample_stocks),
        )
        
        mock_exporter = MagicMock()
        mock_exporter_class.return_value = mock_exporter
        mock_exporter.export_to_file.return_value = tmp_path / "output.csv"
        
        # Execute
        exit_code = main(["-r", "Argentina", "--output-dir", str(tmp_path)])
        
        # Verify
        assert exit_code == 0
        mock_crawler.crawl.assert_called_once_with(region="Argentina")
        mock_exporter.export_to_file.assert_called_once()
    
    @patch("yahoo_crawler.cli.YahooFinanceCrawler")
    @patch("yahoo_crawler.cli.setup_logging")
    def test_main_failed_crawl(
        self,
        mock_setup_logging: MagicMock,
        mock_crawler_class: MagicMock,
    ):
        """Test main with failed crawl."""
        from yahoo_crawler.models import CrawlerResult
        
        mock_crawler = MagicMock()
        mock_crawler_class.return_value = mock_crawler
        mock_crawler.crawl.return_value = CrawlerResult(
            success=False,
            region="Invalid",
            error_message="Connection failed",
        )
        
        exit_code = main(["-r", "Invalid"])
        
        assert exit_code == 1
    
    @patch("yahoo_crawler.cli.YahooFinanceCrawler")
    @patch("yahoo_crawler.cli.setup_logging")
    def test_main_empty_result(
        self,
        mock_setup_logging: MagicMock,
        mock_crawler_class: MagicMock,
    ):
        """Test main with empty but successful result."""
        from yahoo_crawler.models import CrawlerResult
        
        mock_crawler = MagicMock()
        mock_crawler_class.return_value = mock_crawler
        mock_crawler.crawl.return_value = CrawlerResult(
            success=True,
            stocks=[],
            region="Antarctica",
            total_count=0,
        )
        
        exit_code = main(["-r", "Antarctica"])
        
        # Should succeed but with warning
        assert exit_code == 0
    
    @patch("yahoo_crawler.cli.YahooFinanceCrawler")
    @patch("yahoo_crawler.cli.setup_logging")
    def test_main_handles_exception(
        self,
        mock_setup_logging: MagicMock,
        mock_crawler_class: MagicMock,
    ):
        """Test main handles unexpected exceptions."""
        mock_crawler_class.side_effect = RuntimeError("Unexpected error")
        
        exit_code = main(["-r", "Test"])
        
        assert exit_code == 1
    
    @patch("yahoo_crawler.cli.YahooFinanceCrawler")
    @patch("yahoo_crawler.cli.setup_logging")
    def test_main_keyboard_interrupt(
        self,
        mock_setup_logging: MagicMock,
        mock_crawler_class: MagicMock,
    ):
        """Test main handles keyboard interrupt."""
        mock_crawler = MagicMock()
        mock_crawler_class.return_value = mock_crawler
        mock_crawler.crawl.side_effect = KeyboardInterrupt()
        
        exit_code = main(["-r", "Test"])
        
        assert exit_code == 130  # Standard SIGINT exit code
