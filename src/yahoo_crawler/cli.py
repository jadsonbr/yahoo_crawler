"""
Command Line Interface for Yahoo Finance Crawler.

This module provides the CLI entry point for running the crawler
with various configuration options.
"""

from __future__ import annotations

import argparse
import sys
from typing import Literal

from .crawler import YahooFinanceCrawler
from .exporter import CSVExporter, ParquetExporter
from .logger import get_logger, setup_logging
from .models import StockData


def parse_args(args: list[str] | None = None) -> argparse.Namespace:
    """
    Parse command line arguments.

    Args:
        args: Optional list of arguments (for testing)

    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        prog="yahoo-crawler",
        description="Crawl Yahoo Finance stock screener for equity data by region",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --region Argentina
  %(prog)s --region Brazil --output brazil_stocks.csv
  %(prog)s --region Brazil --format parquet
  %(prog)s --all-regions --format parquet
  %(prog)s --region "United States" --no-headless

Available regions include: Argentina, Australia, Brazil, Canada, China,
France, Germany, India, Italy, Japan, Mexico, Spain, United Kingdom,
United States, and many more. Use --list-regions to see all.
        """,
    )

    region_group = parser.add_mutually_exclusive_group(required=True)
    region_group.add_argument(
        "-r",
        "--region",
        help="Region filter for stock screening (e.g., Argentina, Brazil, United States)",
    )
    region_group.add_argument(
        "--all-regions",
        action="store_true",
        help="Crawl all available regions",
    )

    parser.add_argument(
        "-o",
        "--output",
        help="Output file path (default: auto-generated with timestamp)",
    )

    parser.add_argument(
        "-f",
        "--format",
        choices=["csv", "parquet"],
        default="csv",
        help="Output format: csv or parquet (default: csv)",
    )

    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Run browser in visible mode (default: headless)",
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Page load timeout in seconds (default: 30)",
    )

    parser.add_argument(
        "--scroll-pause",
        type=float,
        default=1.0,
        help="Pause duration between scrolls in seconds (default: 1.0)",
    )

    parser.add_argument(
        "--max-scroll",
        type=int,
        default=50,
        help="Maximum scroll attempts (default: 50)",
    )

    parser.add_argument(
        "--output-dir",
        default="output",
        help="Directory for output files (default: output)",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose/debug logging",
    )

    parser.add_argument(
        "--json-logs",
        action="store_true",
        help="Output logs in JSON format",
    )

    parser.add_argument(
        "--list-regions",
        action="store_true",
        help="List all available regions and exit",
    )

    return parser.parse_args(args)


def list_regions() -> None:
    """Print all available regions."""
    regions = sorted(YahooFinanceCrawler.REGION_CODES.keys())
    print("Available regions:")
    print("-" * 40)
    for i, region in enumerate(regions, 1):
        code = YahooFinanceCrawler.REGION_CODES[region]
        print(f"{i:3}. {region:<25} ({code})")


def main(args: list[str] | None = None) -> int:
    """
    Main entry point for the CLI.

    Args:
        args: Optional list of arguments (for testing)

    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    parsed_args = parse_args(args)

    # Handle --list-regions flag
    if parsed_args.list_regions:
        list_regions()
        return 0

    # Configure logging based on arguments
    import os

    if parsed_args.verbose:
        os.environ["CRAWLER_LOG_LEVEL"] = "DEBUG"
    if parsed_args.json_logs:
        os.environ["CRAWLER_LOG_JSON"] = "true"

    setup_logging()
    logger = get_logger("cli")

    try:
        # Determine regions to crawl
        if parsed_args.all_regions:
            regions = list(YahooFinanceCrawler.REGION_CODES.keys())
            logger.info("Crawling all regions", count=len(regions))
        else:
            regions = [parsed_args.region]

        # Initialize crawler
        crawler = YahooFinanceCrawler(
            headless=not parsed_args.no_headless,
            timeout=parsed_args.timeout,
            scroll_pause=parsed_args.scroll_pause,
            max_scroll_attempts=parsed_args.max_scroll,
        )

        all_stocks: list[StockData] = []
        failed_regions: list[str] = []
        successful_regions: list[str] = []

        for region in regions:
            logger.info(
                "Starting crawl",
                region=region,
                headless=not parsed_args.no_headless,
            )

            result = crawler.crawl(region=region)

            if not result.success:
                logger.error(
                    "Crawl failed",
                    region=region,
                    error=result.error_message,
                )
                failed_regions.append(region)
                continue

            if result.is_empty:
                logger.warning("No stocks found for region", region=region)
                continue

            all_stocks.extend(result.stocks)
            successful_regions.append(region)
            logger.info(
                "Region crawl completed",
                region=region,
                stocks_found=result.total_count,
            )

        if not all_stocks:
            if failed_regions:
                logger.error("All regions failed", failed=failed_regions)
                return 1
            logger.warning("No stocks found in any region")
            return 0

        # Determine output region name
        output_region = "all_regions" if parsed_args.all_regions else regions[0]

        # Export based on format
        output_format: Literal["csv", "parquet"] = parsed_args.format
        if output_format == "parquet":
            exporter_parquet = ParquetExporter(output_dir=parsed_args.output_dir)
            output_path = exporter_parquet.export_to_file(
                stocks=all_stocks,
                filepath=parsed_args.output,
                region=output_region,
            )
        else:
            exporter_csv = CSVExporter(output_dir=parsed_args.output_dir)
            output_path = exporter_csv.export_to_file(
                stocks=all_stocks,
                filepath=parsed_args.output,
                region=output_region,
            )

        logger.info(
            "Crawl completed successfully",
            regions_crawled=len(successful_regions),
            stocks_found=len(all_stocks),
            output_file=str(output_path),
            format=output_format,
        )

        # Print summary to stdout
        print(f"\n{'=' * 50}")
        print("Crawl Summary")
        print(f"{'=' * 50}")
        if parsed_args.all_regions:
            print(f"Regions:      {len(successful_regions)}/{len(regions)} successful")
            if failed_regions:
                print(f"Failed:       {', '.join(failed_regions[:5])}")
                if len(failed_regions) > 5:
                    print(f"              ... and {len(failed_regions) - 5} more")
        else:
            print(f"Region:       {regions[0]}")
        print(f"Stocks Found: {len(all_stocks)}")
        print(f"Format:       {output_format.upper()}")
        print(f"Output File:  {output_path}")
        print(f"{'=' * 50}\n")

        return 0

    except KeyboardInterrupt:
        logger.info("Crawl interrupted by user")
        return 130

    except Exception as e:
        logger.exception("Unexpected error", error=str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
