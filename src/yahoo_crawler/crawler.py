"""
Yahoo Finance Stock Crawler.

This module implements the main crawler functionality using Selenium
for browser automation and BeautifulSoup for HTML parsing.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

from bs4 import BeautifulSoup, Tag
from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from .config import get_settings
from .logger import get_logger
from .models import CrawlerConfig, CrawlerResult, StockData


class BaseCrawler(ABC):
    """
    Abstract base class for web crawlers.

    Provides common functionality for browser management and
    defines the interface for crawler implementations.
    """

    def __init__(self, headless: bool = True, timeout: int = 30) -> None:
        """
        Initialize the base crawler.

        Args:
            headless: Whether to run browser in headless mode
            timeout: Page load timeout in seconds
        """
        self.headless = headless
        self.timeout = timeout
        self.logger = get_logger(self.__class__.__name__)
        self._driver: webdriver.Chrome | None = None

    def _create_driver(self) -> webdriver.Chrome:
        """
        Create and configure a Chrome WebDriver instance.

        Returns:
            Configured Chrome WebDriver
        """
        import os

        options = Options()

        if self.headless:
            options.add_argument("--headless=new")

        # Essential options for stability
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")

        # Performance optimizations
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-notifications")
        options.add_argument("--blink-settings=imagesEnabled=false")

        # User agent to avoid bot detection
        options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        # Additional options for Docker/container environments
        options.add_argument("--disable-setuid-sandbox")
        options.add_argument("--remote-debugging-port=9222")

        # Use Chromium binary if specified (Docker environment)
        chrome_bin = os.environ.get("CHROME_BIN")
        if chrome_bin:
            options.binary_location = chrome_bin

        # Use system chromedriver if specified, otherwise use ChromeDriverManager
        chromedriver_path = os.environ.get("CHROMEDRIVER_PATH")
        if chromedriver_path:
            service = Service(chromedriver_path)
        else:
            service = Service(ChromeDriverManager().install())

        driver = webdriver.Chrome(service=service, options=options)
        driver.set_page_load_timeout(self.timeout)

        return driver

    @contextmanager
    def browser_session(self) -> Generator[webdriver.Chrome, None, None]:
        """
        Context manager for browser session lifecycle.

        Ensures proper cleanup of browser resources.

        Yields:
            WebDriver instance
        """
        driver = self._create_driver()
        self._driver = driver
        try:
            yield driver
        finally:
            self._driver = None
            try:
                driver.quit()
            except WebDriverException:
                self.logger.warning("Error closing browser session")

    @abstractmethod
    def crawl(self, **kwargs: Any) -> CrawlerResult:
        """
        Execute the crawling operation.

        Must be implemented by subclasses.

        Returns:
            CrawlerResult with scraped data
        """
        pass


class YahooFinanceCrawler(BaseCrawler):
    """
    Crawler for Yahoo Finance stock screener.

    Scrapes stock data (symbol, name, price) from the Yahoo Finance
    equity screener with region filtering support.
    """

    BASE_URL = "https://finance.yahoo.com/research-hub/screener/equity/"

    # Mapping of region names to Yahoo Finance region codes
    REGION_CODES: dict[str, str] = {
        "Argentina": "ar",
        "Australia": "au",
        "Austria": "at",
        "Belgium": "be",
        "Brazil": "br",
        "Canada": "ca",
        "Chile": "cl",
        "China": "cn",
        "Czech Republic": "cz",
        "Denmark": "dk",
        "Estonia": "ee",
        "Finland": "fi",
        "France": "fr",
        "Germany": "de",
        "Greece": "gr",
        "Hong Kong": "hk",
        "Hungary": "hu",
        "Iceland": "is",
        "India": "in",
        "Indonesia": "id",
        "Ireland": "ie",
        "Israel": "il",
        "Italy": "it",
        "Japan": "jp",
        "Korea": "kr",
        "Kuwait": "kw",
        "Latvia": "lv",
        "Lithuania": "lt",
        "Malaysia": "my",
        "Mexico": "mx",
        "Netherlands": "nl",
        "New Zealand": "nz",
        "Norway": "no",
        "Pakistan": "pk",
        "Peru": "pe",
        "Philippines": "ph",
        "Poland": "pl",
        "Portugal": "pt",
        "Qatar": "qa",
        "Romania": "ro",
        "Russia": "ru",
        "Saudi Arabia": "sa",
        "Singapore": "sg",
        "South Africa": "za",
        "Spain": "es",
        "Sri Lanka": "lk",
        "Sweden": "se",
        "Switzerland": "ch",
        "Taiwan": "tw",
        "Thailand": "th",
        "Turkey": "tr",
        "United Arab Emirates": "ae",
        "United Kingdom": "gb",
        "United States": "us",
        "Venezuela": "ve",
        "Vietnam": "vn",
    }

    def __init__(
        self,
        headless: bool = True,
        timeout: int = 30,
        scroll_pause: float = 1.0,
        max_scroll_attempts: int = 50,
    ) -> None:
        """
        Initialize the Yahoo Finance crawler.

        Args:
            headless: Whether to run browser in headless mode
            timeout: Page load timeout in seconds
            scroll_pause: Pause duration between scrolls
            max_scroll_attempts: Maximum scroll attempts to load all data
        """
        super().__init__(headless=headless, timeout=timeout)
        self.scroll_pause = scroll_pause
        self.max_scroll_attempts = max_scroll_attempts
        settings = get_settings()
        self.max_retries = settings.max_retries

    @classmethod
    def from_config(cls, config: CrawlerConfig) -> YahooFinanceCrawler:
        """
        Create a crawler instance from configuration.

        Args:
            config: CrawlerConfig instance

        Returns:
            Configured YahooFinanceCrawler instance
        """
        return cls(
            headless=config.headless,
            timeout=config.timeout,
            scroll_pause=config.scroll_pause,
        )

    def _get_region_code(self, region: str) -> str | None:
        """
        Get the Yahoo Finance region code for a region name.

        Args:
            region: Region name (e.g., 'Argentina', 'Brazil')

        Returns:
            Region code or None if not found
        """
        normalized = region.strip().title()
        return self.REGION_CODES.get(normalized)

    def _build_url(self, region: str) -> str:
        """
        Build the screener URL with region filter.

        Args:
            region: Region name

        Returns:
            Complete URL with region filter
        """
        region_code = self._get_region_code(region)
        if region_code:
            return f"{self.BASE_URL}?region={region_code}"
        # Fallback: use region name directly in URL
        return f"{self.BASE_URL}?region={region.lower()}"

    def _handle_consent_popup(self, driver: webdriver.Chrome) -> None:
        """
        Handle cookie consent popup if present.

        Args:
            driver: WebDriver instance
        """
        try:
            # Wait briefly for potential consent popup
            wait = WebDriverWait(driver, 5)

            # Try different consent button selectors
            consent_selectors = [
                "//button[contains(text(), 'Accept')]",
                "//button[contains(text(), 'Accept all')]",
                "//button[contains(text(), 'Agree')]",
                "//button[contains(@class, 'accept')]",
                "//button[@name='agree']",
            ]

            for selector in consent_selectors:
                try:
                    button = wait.until(EC.element_to_be_clickable((By.XPATH, selector)))
                    button.click()
                    self.logger.info("Accepted cookie consent")
                    time.sleep(1)
                    return
                except (TimeoutException, NoSuchElementException):
                    continue

        except Exception as e:
            self.logger.debug("No consent popup found or error handling it", error=str(e))

    def _scroll_to_load_all(self, driver: webdriver.Chrome) -> None:
        """
        Scroll the page to load all dynamic content.

        Yahoo Finance uses infinite scroll, so we need to scroll
        down until no new content loads.

        Args:
            driver: WebDriver instance
        """
        self.logger.info("Starting scroll to load all data")

        last_height = driver.execute_script("return document.body.scrollHeight")
        scroll_count = 0

        while scroll_count < self.max_scroll_attempts:
            # Scroll down
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(self.scroll_pause)

            # Calculate new scroll height
            new_height = driver.execute_script("return document.body.scrollHeight")

            if new_height == last_height:
                # Try scrolling a bit more to trigger loading
                driver.execute_script("window.scrollBy(0, 500);")
                time.sleep(self.scroll_pause)
                new_height = driver.execute_script("return document.body.scrollHeight")

                if new_height == last_height:
                    self.logger.info(
                        "Finished scrolling - no more content", scroll_count=scroll_count
                    )
                    break

            last_height = new_height
            scroll_count += 1

            if scroll_count % 10 == 0:
                self.logger.debug("Scroll progress", scroll_count=scroll_count)

        # Scroll back to top for consistent parsing
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.5)

    def _wait_for_table(self, driver: webdriver.Chrome) -> bool:
        """
        Wait for the stock table to load.

        Args:
            driver: WebDriver instance

        Returns:
            True if table found, False otherwise
        """
        try:
            wait = WebDriverWait(driver, self.timeout)

            # Wait for table rows to be present
            table_selectors = [
                (By.CSS_SELECTOR, "table tbody tr"),
                (By.CSS_SELECTOR, "[data-testid='table-container'] tr"),
                (By.XPATH, "//table//tbody//tr"),
            ]

            for selector_type, selector in table_selectors:
                try:
                    wait.until(EC.presence_of_all_elements_located((selector_type, selector)))
                    self.logger.info("Stock table loaded successfully")
                    return True
                except TimeoutException:
                    continue

            self.logger.warning("Could not find stock table with standard selectors")
            return False

        except Exception as e:
            self.logger.error("Error waiting for table", error=str(e))
            return False

    def _parse_stocks(self, html: str) -> list[StockData]:
        """
        Parse stock data from HTML using BeautifulSoup.

        Args:
            html: Page HTML content

        Returns:
            List of StockData objects
        """
        soup = BeautifulSoup(html, "lxml")
        stocks: list[StockData] = []

        # Find the main data table
        table = soup.find("table")
        if not table:
            self.logger.warning("No table found in HTML")
            return stocks

        # Find all rows in tbody
        tbody = table.find("tbody")
        if not tbody or not isinstance(tbody, Tag):
            self.logger.warning("No tbody found in table")
            return stocks

        rows = tbody.find_all("tr")
        self.logger.info("Found table rows", count=len(rows))

        for idx, row in enumerate(rows):
            try:
                cells = row.find_all("td")
                if len(cells) < 3:
                    self.logger.debug(
                        "Row has less than 3 cells", row_idx=idx, cell_count=len(cells)
                    )
                    continue

                # Yahoo Finance may have a row number as first column
                # Detect offset: if first cell looks like a row number, skip it
                offset = 0
                first_cell_text = cells[0].get_text(strip=True)
                # Check if first cell is numeric (row number)
                if first_cell_text.replace(",", "").replace(".", "").isdigit():
                    offset = 1
                    if len(cells) < 4:
                        self.logger.debug(
                            "Row has numeric first cell but less than 4 cells", row_idx=idx
                        )
                        continue

                # Debug: log first row structure
                if idx == 0:
                    cell_texts = [c.get_text(strip=True)[:30] for c in cells[:6]]
                    self.logger.debug("First row structure", cells=cell_texts, offset=offset)

                # Extract symbol (column after row number)
                symbol_cell = cells[offset]
                symbol_link = symbol_cell.find("a")
                symbol = (
                    symbol_link.get_text(strip=True)
                    if symbol_link
                    else symbol_cell.get_text(strip=True)
                )

                # Extract name (column after symbol)
                name_cell = cells[offset + 1]
                name = name_cell.get_text(strip=True)

                # Extract price
                # Yahoo Finance table structure depends on version:
                # - New format: [row#, symbol, name, chart_link, price, ...] -> price at offset + 3
                # - Old format: [symbol, name, price] -> price at offset + 2
                price_idx = offset + 3 if offset == 1 and len(cells) > offset + 3 else offset + 2

                if len(cells) <= price_idx:
                    self.logger.debug(
                        "Row has insufficient cells for price",
                        row_idx=idx,
                        cell_count=len(cells),
                        price_idx=price_idx,
                    )
                    continue

                price_cell = cells[price_idx]
                price_span = price_cell.find("fin-streamer") or price_cell.find("span")
                price = (
                    price_span.get_text(strip=True)
                    if price_span
                    else price_cell.get_text(strip=True)
                )

                # Validate and create stock data
                if symbol and name and price:
                    try:
                        stock = StockData(symbol=symbol, name=name, price=price)
                        stocks.append(stock)
                    except Exception as e:
                        self.logger.debug(
                            "Failed to create StockData",
                            symbol=symbol,
                            name=name,
                            price=price,
                            error=str(e),
                        )

            except Exception as e:
                self.logger.debug("Error parsing row", error=str(e))
                continue

        return stocks

    def crawl(self, region: str = "", **_kwargs: Any) -> CrawlerResult:
        """
        Crawl Yahoo Finance screener for stocks in the specified region.

        Args:
            region: Region name to filter stocks (e.g., 'Argentina', 'Brazil')
            **kwargs: Additional arguments (unused, for compatibility)

        Returns:
            CrawlerResult with scraped stock data
        """
        if not region:
            raise ValueError("region is required")
        self.logger.info("Starting crawl", region=region)

        url = self._build_url(region)
        self.logger.info("Built URL", url=url)

        for attempt in range(1, self.max_retries + 1):
            try:
                with self.browser_session() as driver:
                    # Navigate to the screener
                    self.logger.info("Navigating to Yahoo Finance", attempt=attempt)
                    driver.get(url)

                    # Handle consent popup
                    self._handle_consent_popup(driver)

                    # Wait for table to load
                    if not self._wait_for_table(driver):
                        raise TimeoutException("Stock table did not load")

                    # Scroll to load all data
                    self._scroll_to_load_all(driver)

                    # Get page HTML for parsing
                    html = driver.page_source

                    # Parse stocks using BeautifulSoup
                    stocks = self._parse_stocks(html)

                    if not stocks:
                        self.logger.warning("No stocks found for region", region=region)
                    else:
                        self.logger.info(
                            "Successfully scraped stocks", region=region, count=len(stocks)
                        )

                    return CrawlerResult(
                        success=True,
                        stocks=stocks,
                        region=region,
                        total_count=len(stocks),
                    )

            except TimeoutException as e:
                self.logger.warning(
                    "Timeout during crawl",
                    attempt=attempt,
                    max_retries=self.max_retries,
                    error=str(e),
                )
                if attempt == self.max_retries:
                    return CrawlerResult(
                        success=False,
                        region=region,
                        error_message=f"Timeout after {self.max_retries} attempts: {e}",
                    )
                time.sleep(2**attempt)  # Exponential backoff

            except WebDriverException as e:
                self.logger.error("WebDriver error during crawl", attempt=attempt, error=str(e))
                if attempt == self.max_retries:
                    return CrawlerResult(
                        success=False,
                        region=region,
                        error_message=f"WebDriver error: {e}",
                    )
                time.sleep(2**attempt)

            except Exception as e:
                self.logger.error(
                    "Unexpected error during crawl", error=str(e), error_type=type(e).__name__
                )
                return CrawlerResult(
                    success=False,
                    region=region,
                    error_message=f"Unexpected error: {e}",
                )

        return CrawlerResult(
            success=False,
            region=region,
            error_message="Max retries exceeded",
        )
