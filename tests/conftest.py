"""
Pytest configuration and shared fixtures for Yahoo Finance Crawler tests.
"""

from __future__ import annotations

from typing import Generator
from unittest.mock import MagicMock, patch

import pytest

from yahoo_crawler.models import CrawlerConfig, CrawlerResult, StockData


@pytest.fixture
def sample_stock_data() -> StockData:
    """Create a sample StockData instance."""
    return StockData(
        symbol="AAPL",
        name="Apple Inc.",
        price="150.25",
    )


@pytest.fixture
def sample_stocks() -> list[StockData]:
    """Create a list of sample stocks."""
    return [
        StockData(symbol="AAPL", name="Apple Inc.", price="150.25"),
        StockData(symbol="GOOGL", name="Alphabet Inc.", price="2800.50"),
        StockData(symbol="MSFT", name="Microsoft Corporation", price="300.00"),
        StockData(symbol="AMX.BA", name="América Móvil, S.A.B. de C.V.", price="2089.00"),
        StockData(symbol="NOKA.BA", name="Nokia Corporation", price="557.50"),
    ]


@pytest.fixture
def sample_crawler_config() -> CrawlerConfig:
    """Create a sample crawler configuration."""
    return CrawlerConfig(
        region="Argentina",
        headless=True,
        timeout=30,
        max_retries=3,
        scroll_pause=1.0,
    )


@pytest.fixture
def successful_crawler_result(sample_stocks: list[StockData]) -> CrawlerResult:
    """Create a successful crawler result."""
    return CrawlerResult(
        success=True,
        stocks=sample_stocks,
        region="Argentina",
        total_count=len(sample_stocks),
    )


@pytest.fixture
def failed_crawler_result() -> CrawlerResult:
    """Create a failed crawler result."""
    return CrawlerResult(
        success=False,
        stocks=[],
        region="InvalidRegion",
        total_count=0,
        error_message="Timeout after 3 attempts",
    )


@pytest.fixture
def empty_crawler_result() -> CrawlerResult:
    """Create an empty but successful crawler result."""
    return CrawlerResult(
        success=True,
        stocks=[],
        region="Antarctica",
        total_count=0,
    )


@pytest.fixture
def mock_webdriver() -> Generator[MagicMock, None, None]:
    """Mock the Selenium WebDriver."""
    with patch("yahoo_crawler.crawler.webdriver.Chrome") as mock_driver:
        driver_instance = MagicMock()
        mock_driver.return_value = driver_instance
        
        # Setup common mocked behaviors
        driver_instance.page_source = "<html><body></body></html>"
        driver_instance.execute_script.return_value = 1000
        
        yield driver_instance


@pytest.fixture
def mock_chrome_driver_manager() -> Generator[MagicMock, None, None]:
    """Mock the ChromeDriverManager."""
    with patch("yahoo_crawler.crawler.ChromeDriverManager") as mock_manager:
        mock_manager.return_value.install.return_value = "/usr/bin/chromedriver"
        yield mock_manager


@pytest.fixture
def sample_html_table() -> str:
    """Create sample HTML with stock table."""
    return """
    <html>
    <body>
        <table>
            <thead>
                <tr>
                    <th>Symbol</th>
                    <th>Name</th>
                    <th>Price (Intraday)</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><a href="/quote/AMX.BA">AMX.BA</a></td>
                    <td>América Móvil, S.A.B. de C.V.</td>
                    <td><fin-streamer>2089.00</fin-streamer></td>
                </tr>
                <tr>
                    <td><a href="/quote/NOKA.BA">NOKA.BA</a></td>
                    <td>Nokia Corporation</td>
                    <td><fin-streamer>557.50</fin-streamer></td>
                </tr>
                <tr>
                    <td><a href="/quote/YPF">YPF</a></td>
                    <td>YPF S.A.</td>
                    <td><span>1234.56</span></td>
                </tr>
            </tbody>
        </table>
    </body>
    </html>
    """


@pytest.fixture
def tmp_output_dir(tmp_path):
    """Create a temporary output directory."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return output_dir


@pytest.fixture
def sample_html_table_new_format() -> str:
    """Create sample HTML with new Yahoo Finance table format (with row numbers and chart link)."""
    return """
    <html>
    <body>
        <table class="yf-1uayyp1 bd">
            <thead>
                <tr>
                    <th>#</th>
                    <th>Symbol</th>
                    <th>Name</th>
                    <th>Chart</th>
                    <th>Price (Intraday)</th>
                    <th>Change</th>
                    <th>% Change</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>1</td>
                    <td><a href="/quote/NVDA/">NVDA</a></td>
                    <td>NVIDIA Corporation</td>
                    <td><a href="/chart/NVDA"></a></td>
                    <td><fin-streamer value="187.60">187.60</fin-streamer></td>
                    <td>+0.61</td>
                    <td>+0.33%</td>
                </tr>
                <tr>
                    <td>2</td>
                    <td><a href="/quote/GOOGL/">GOOGL</a></td>
                    <td>Alphabet Inc.</td>
                    <td><a href="/chart/GOOGL"></a></td>
                    <td><fin-streamer value="329.60">329.60</fin-streamer></td>
                    <td>-1.25</td>
                    <td>-0.38%</td>
                </tr>
                <tr>
                    <td>3</td>
                    <td><a href="/quote/AAPL/">AAPL</a></td>
                    <td>Apple Inc.</td>
                    <td><a href="/chart/AAPL"></a></td>
                    <td><span>255.29</span></td>
                    <td>+2.50</td>
                    <td>+0.99%</td>
                </tr>
            </tbody>
        </table>
    </body>
    </html>
    """
