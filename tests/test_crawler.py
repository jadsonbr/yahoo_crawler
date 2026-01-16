"""
Unit tests for Yahoo Finance Crawler.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from yahoo_crawler.crawler import YahooFinanceCrawler
from yahoo_crawler.models import CrawlerConfig


class TestYahooFinanceCrawler:
    """Tests for YahooFinanceCrawler class."""
    
    def test_init_default_values(self):
        """Test crawler initialization with default values."""
        crawler = YahooFinanceCrawler()
        
        assert crawler.headless is True
        assert crawler.timeout == 30
        assert crawler.scroll_pause == 1.0
        assert crawler.max_scroll_attempts == 50
    
    def test_init_custom_values(self):
        """Test crawler initialization with custom values."""
        crawler = YahooFinanceCrawler(
            headless=False,
            timeout=60,
            scroll_pause=2.0,
            max_scroll_attempts=100,
        )
        
        assert crawler.headless is False
        assert crawler.timeout == 60
        assert crawler.scroll_pause == 2.0
        assert crawler.max_scroll_attempts == 100
    
    def test_from_config(self, sample_crawler_config: CrawlerConfig):
        """Test creating crawler from config."""
        crawler = YahooFinanceCrawler.from_config(sample_crawler_config)
        
        assert crawler.headless == sample_crawler_config.headless
        assert crawler.timeout == sample_crawler_config.timeout
        assert crawler.scroll_pause == sample_crawler_config.scroll_pause
    
    def test_get_region_code_valid(self):
        """Test getting region code for valid regions."""
        crawler = YahooFinanceCrawler()
        
        assert crawler._get_region_code("Argentina") == "ar"
        assert crawler._get_region_code("Brazil") == "br"
        assert crawler._get_region_code("United States") == "us"
        assert crawler._get_region_code("United Kingdom") == "gb"
    
    def test_get_region_code_case_insensitive(self):
        """Test that region code lookup is case insensitive."""
        crawler = YahooFinanceCrawler()
        
        assert crawler._get_region_code("argentina") == "ar"
        assert crawler._get_region_code("BRAZIL") == "br"
        assert crawler._get_region_code("uNiTeD sTaTeS") == "us"
    
    def test_get_region_code_invalid(self):
        """Test getting region code for invalid region."""
        crawler = YahooFinanceCrawler()
        
        assert crawler._get_region_code("InvalidRegion") is None
        assert crawler._get_region_code("") is None
    
    def test_build_url_with_valid_region(self):
        """Test URL building with valid region."""
        crawler = YahooFinanceCrawler()
        
        url = crawler._build_url("Argentina")
        assert url == "https://finance.yahoo.com/research-hub/screener/equity/?region=ar"
        
        url2 = crawler._build_url("Brazil")
        assert url2 == "https://finance.yahoo.com/research-hub/screener/equity/?region=br"
    
    def test_build_url_with_invalid_region(self):
        """Test URL building with invalid region falls back to name."""
        crawler = YahooFinanceCrawler()
        
        url = crawler._build_url("InvalidRegion")
        assert "invalidregion" in url.lower()
    
    def test_parse_stocks_from_html(self, sample_html_table: str):
        """Test parsing stocks from HTML content."""
        crawler = YahooFinanceCrawler()
        stocks = crawler._parse_stocks(sample_html_table)
        
        assert len(stocks) == 3
        
        # Check first stock
        assert stocks[0].symbol == "AMX.BA"
        assert stocks[0].name == "América Móvil, S.A.B. de C.V."
        assert stocks[0].price == "2089.00"
        
        # Check second stock
        assert stocks[1].symbol == "NOKA.BA"
        assert stocks[1].name == "Nokia Corporation"
        assert stocks[1].price == "557.50"
        
        # Check third stock (uses span instead of fin-streamer)
        assert stocks[2].symbol == "YPF"
        assert stocks[2].name == "YPF S.A."
        assert stocks[2].price == "1234.56"
    
    def test_parse_stocks_empty_table(self):
        """Test parsing stocks from empty table."""
        crawler = YahooFinanceCrawler()
        
        html = """
        <html>
        <body>
            <table>
                <thead><tr><th>Symbol</th></tr></thead>
                <tbody></tbody>
            </table>
        </body>
        </html>
        """
        
        stocks = crawler._parse_stocks(html)
        assert len(stocks) == 0
    
    def test_parse_stocks_no_table(self):
        """Test parsing stocks when no table exists."""
        crawler = YahooFinanceCrawler()
        
        html = "<html><body><div>No table here</div></body></html>"
        
        stocks = crawler._parse_stocks(html)
        assert len(stocks) == 0
    
    def test_parse_stocks_no_tbody(self):
        """Test parsing stocks when table has no tbody."""
        crawler = YahooFinanceCrawler()
        
        html = """
        <html>
        <body>
            <table>
                <thead><tr><th>Symbol</th></tr></thead>
            </table>
        </body>
        </html>
        """
        
        stocks = crawler._parse_stocks(html)
        assert len(stocks) == 0
    
    def test_parse_stocks_incomplete_rows(self):
        """Test parsing stocks skips incomplete rows."""
        crawler = YahooFinanceCrawler()

        html = """
        <html>
        <body>
            <table>
                <tbody>
                    <tr><td>INCOMPLETE</td></tr>
                    <tr><td>ALSO</td><td>INCOMPLETE</td></tr>
                    <tr>
                        <td><a>VALID</a></td>
                        <td>Valid Company</td>
                        <td><span>100.00</span></td>
                    </tr>
                </tbody>
            </table>
        </body>
        </html>
        """

        stocks = crawler._parse_stocks(html)
        assert len(stocks) == 1
        assert stocks[0].symbol == "VALID"

    def test_parse_stocks_new_format_with_row_numbers(
        self, sample_html_table_new_format: str
    ):
        """Test parsing stocks from new Yahoo Finance format with row numbers."""
        crawler = YahooFinanceCrawler()
        stocks = crawler._parse_stocks(sample_html_table_new_format)

        assert len(stocks) == 3

        # Check first stock
        assert stocks[0].symbol == "NVDA"
        assert stocks[0].name == "NVIDIA Corporation"
        assert stocks[0].price == "187.60"

        # Check second stock
        assert stocks[1].symbol == "GOOGL"
        assert stocks[1].name == "Alphabet Inc."
        assert stocks[1].price == "329.60"

        # Check third stock (uses span instead of fin-streamer)
        assert stocks[2].symbol == "AAPL"
        assert stocks[2].name == "Apple Inc."
        assert stocks[2].price == "255.29"
    
    def test_region_codes_coverage(self):
        """Test that common regions have codes defined."""
        crawler = YahooFinanceCrawler()
        
        expected_regions = [
            "Argentina", "Australia", "Brazil", "Canada", "China",
            "France", "Germany", "India", "Italy", "Japan",
            "Mexico", "Spain", "United Kingdom", "United States",
        ]
        
        for region in expected_regions:
            code = crawler._get_region_code(region)
            assert code is not None, f"Missing code for {region}"
            assert len(code) == 2, f"Invalid code length for {region}: {code}"


class TestYahooFinanceCrawlerIntegration:
    """Integration tests for YahooFinanceCrawler (mocked)."""
    
    @patch("yahoo_crawler.crawler.ChromeDriverManager")
    @patch("yahoo_crawler.crawler.webdriver.Chrome")
    def test_crawl_success(
        self,
        mock_chrome: MagicMock,
        mock_manager: MagicMock,
        sample_html_table: str,
    ):
        """Test successful crawl with mocked browser."""
        # Setup mocks
        mock_manager.return_value.install.return_value = "/usr/bin/chromedriver"
        
        driver_instance = MagicMock()
        mock_chrome.return_value = driver_instance
        driver_instance.page_source = sample_html_table
        driver_instance.execute_script.return_value = 1000
        
        # Execute crawl
        crawler = YahooFinanceCrawler(headless=True, timeout=10)
        result = crawler.crawl(region="Argentina")
        
        # Verify result
        assert result.success is True
        assert result.region == "Argentina"
        assert len(result.stocks) == 3
        
        # Verify browser was used correctly
        driver_instance.get.assert_called_once()
        driver_instance.quit.assert_called_once()
    
    @patch("yahoo_crawler.crawler.ChromeDriverManager")
    @patch("yahoo_crawler.crawler.webdriver.Chrome")
    def test_crawl_handles_timeout(
        self,
        mock_chrome: MagicMock,
        mock_manager: MagicMock,
    ):
        """Test crawl handles timeout gracefully."""
        from selenium.common.exceptions import TimeoutException
        
        mock_manager.return_value.install.return_value = "/usr/bin/chromedriver"
        
        driver_instance = MagicMock()
        mock_chrome.return_value = driver_instance
        driver_instance.get.side_effect = TimeoutException("Page load timeout")
        
        crawler = YahooFinanceCrawler(headless=True, timeout=5)
        
        # Patch max_retries to speed up test
        crawler.max_retries = 1
        
        result = crawler.crawl(region="Argentina")
        
        assert result.success is False
        assert "timeout" in result.error_message.lower()
    
    @patch("yahoo_crawler.crawler.ChromeDriverManager")
    @patch("yahoo_crawler.crawler.webdriver.Chrome")
    def test_crawl_handles_webdriver_error(
        self,
        mock_chrome: MagicMock,
        mock_manager: MagicMock,
    ):
        """Test crawl handles WebDriver errors."""
        from selenium.common.exceptions import WebDriverException
        
        mock_manager.return_value.install.return_value = "/usr/bin/chromedriver"
        mock_chrome.side_effect = WebDriverException("Browser crashed")
        
        crawler = YahooFinanceCrawler(headless=True)
        crawler.max_retries = 1
        
        result = crawler.crawl(region="Argentina")
        
        assert result.success is False
        assert result.error_message is not None


class TestBaseCrawler:
    """Tests for BaseCrawler abstract class."""
    
    def test_cannot_instantiate_abstract_class(self):
        """Test that BaseCrawler cannot be instantiated directly."""
        from yahoo_crawler.crawler import BaseCrawler
        
        with pytest.raises(TypeError) as exc_info:
            BaseCrawler()
        
        assert "abstract" in str(exc_info.value).lower()
