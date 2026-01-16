# Yahoo Finance Crawler Dockerfile
# Multi-stage build for optimized image size

# =============================================================================
# Stage 1: Builder
# =============================================================================
FROM python:3.12-slim as builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency management
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# Set working directory
WORKDIR /app

# Copy project files
COPY pyproject.toml README.md ./
COPY src/ ./src/

# Create virtual environment and install dependencies
RUN /root/.local/bin/uv venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN /root/.local/bin/uv pip install --no-cache .

# =============================================================================
# Stage 2: Runtime
# =============================================================================
FROM python:3.12-slim as runtime

# Install Chromium and dependencies for Selenium (works on both amd64 and arm64)
RUN apt-get update && apt-get install -y --no-install-recommends \
    chromium \
    chromium-driver \
    fonts-liberation \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set Chromium as the browser for Selenium
ENV CHROME_BIN=/usr/bin/chromium
ENV CHROMEDRIVER_PATH=/usr/bin/chromedriver

# Create non-root user for security
RUN groupadd --gid 1000 crawler \
    && useradd --uid 1000 --gid 1000 --shell /bin/bash --create-home crawler

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Set working directory
WORKDIR /app

# Create output directory with proper permissions
RUN mkdir -p /app/output && chown -R crawler:crawler /app

# Copy application code
COPY --chown=crawler:crawler src/ ./src/

# Switch to non-root user
USER crawler

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    CRAWLER_HEADLESS=true \
    CRAWLER_OUTPUT_DIR=/app/output

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import yahoo_crawler; print('OK')" || exit 1

# Default command
ENTRYPOINT ["python", "-m", "yahoo_crawler.cli"]
CMD ["--help"]
