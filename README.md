# Yahoo Finance Crawler

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

Um crawler Python para extrair dados de ações (symbol, name, price) do Yahoo Finance Equity Screener, com filtro por região.

## 📋 Sumário

- [Características](#-características)
- [Requisitos](#-requisitos)
- [Instalação](#-instalação)
- [Uso](#-uso)
- [Configuração](#-configuração)
- [Docker](#-docker)
- [Testes](#-testes)
- [Arquitetura](#-arquitetura)
- [Estrutura do Projeto](#-estrutura-do-projeto)
- [Contribuição](#-contribuição)

## ✨ Características

- 🔍 Extração de dados de ações por região (nome, símbolo, preço)
- 🌐 Suporte a 50+ regiões mundiais
- 📄 Exportação em formato CSV e Parquet
- 🐳 Containerização com Docker
- 🧪 Testes unitários com pytest
- 📊 Logging estruturado
- ⚙️ Configuração via variáveis de ambiente
- 🔄 Retry automático com backoff exponencial
- 🛠️ Makefile para automação de tarefas
- 🔒 Pre-commit hooks (ruff, mypy, conventional commits)

## 📦 Requisitos

- Python >= 3.10
- Google Chrome (instalado automaticamente no Docker)
- [uv](https://github.com/astral-sh/uv) (gerenciador de pacotes recomendado)

## 🚀 Instalação

### Usando uv (Recomendado)

```bash
# Clonar o repositório
git clone https://github.com/seu-usuario/yahoo-finance-crawler.git
cd yahoo-finance-crawler

# Instalar uv (se ainda não tiver)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Sincronizar dependências (cria .venv automaticamente)
uv sync --dev

# Ativar ambiente virtual
source .venv/bin/activate  # Linux/macOS
# ou: .venv\Scripts\activate  # Windows

# Instalar pre-commit hooks
uv run pre-commit install
```

### Usando pip

```bash
# Criar ambiente virtual
python -m venv .venv
source .venv/bin/activate

# Instalar dependências
pip install -e ".[dev]"

# Instalar pre-commit hooks
pre-commit install
```

### Usando Make

```bash
# Sincronizar dependências
make sync

# Ver todos os comandos disponíveis
make help
```

## 📖 Uso

### Rodar com docker

```bash
# Build
docker compose build crawler
```

```bash
# Buscar ações do Brasil (CSV)
docker compose run --rm crawler --region Brazil
```

```bash
# Buscar ações do Brasil (PARQUET)
docker compose run --rm crawler --format parquet --region Brazil
```

### Linha de Comando

```bash
# Buscar ações da Argentina (CSV)
yahoo-crawler --region Argentina

# Buscar ações do Brasil com arquivo de saída específico
yahoo-crawler --region Brazil --output brazil_stocks.csv

# Exportar para Parquet
yahoo-crawler --region Brazil --format parquet

# Buscar ações de TODAS as regiões
yahoo-crawler --all-regions

# Buscar todas as regiões e exportar para Parquet
yahoo-crawler --all-regions --format parquet

# Buscar todas as regiões com arquivo de saída específico
yahoo-crawler --all-regions --output all_stocks.parquet --format parquet

# Modo visual (não headless) para debug
yahoo-crawler --region "United States" --no-headless

# Listar todas as regiões disponíveis
yahoo-crawler --list-regions

# Modo verbose
yahoo-crawler --region Argentina -v
```

### Opções da CLI

| Opção | Descrição |
|-------|-----------|
| `-r, --region` | Região para filtrar ações (ex: Argentina, Brazil) |
| `--all-regions` | Buscar ações de todas as regiões disponíveis |
| `-o, --output` | Caminho do arquivo de saída |
| `-f, --format` | Formato de saída: `csv` ou `parquet` (padrão: csv) |
| `--no-headless` | Executar browser em modo visível |
| `--timeout` | Timeout de carregamento em segundos (padrão: 30) |
| `--scroll-pause` | Pausa entre scrolls em segundos (padrão: 1.0) |
| `--max-scroll` | Máximo de tentativas de scroll (padrão: 50) |
| `--output-dir` | Diretório de saída (padrão: output) |
| `-v, --verbose` | Modo verbose/debug |
| `--json-logs` | Logs em formato JSON |
| `--list-regions` | Listar regiões disponíveis e sair |

### Como Módulo Python

```python
from yahoo_crawler import YahooFinanceCrawler, CSVExporter, ParquetExporter

# Criar instância do crawler
crawler = YahooFinanceCrawler(
    headless=True,
    timeout=30,
    scroll_pause=1.0
)

# Executar crawling para uma região
result = crawler.crawl(region="Argentina")

if result.success:
    print(f"Encontradas {result.total_count} ações")

    # Exportar para CSV
    csv_exporter = CSVExporter(output_dir="output")
    csv_path = csv_exporter.export_result(result)
    print(f"CSV salvo em: {csv_path}")

    # Exportar para Parquet
    parquet_exporter = ParquetExporter(output_dir="output", compression="snappy")
    parquet_path = parquet_exporter.export_result(result)
    print(f"Parquet salvo em: {parquet_path}")
else:
    print(f"Erro: {result.error_message}")
```

### Buscar Todas as Regiões (Python)

```python
from yahoo_crawler import YahooFinanceCrawler, ParquetExporter

crawler = YahooFinanceCrawler(headless=True)

# Obter lista de todas as regiões disponíveis
all_regions = list(YahooFinanceCrawler.REGION_CODES.keys())
print(f"Total de regiões: {len(all_regions)}")

# Coletar ações de todas as regiões
all_stocks = []
for region in all_regions:
    result = crawler.crawl(region=region)
    if result.success:
        all_stocks.extend(result.stocks)
        print(f"{region}: {result.total_count} ações")

# Exportar tudo para Parquet
exporter = ParquetExporter(output_dir="output", compression="snappy")
output_path = exporter.export_to_file(stocks=all_stocks, region="all_regions")
print(f"Total: {len(all_stocks)} ações salvas em {output_path}")
```

### Exemplo de Saída CSV

```csv
"symbol","name","price"
"AMX.BA","América Móvil, S.A.B. de C.V.","2089.00"
"NOKA.BA","Nokia Corporation","557.50"
"YPF","YPF S.A.","1234.56"
```

### Exportação Parquet

O formato Parquet oferece:
- Compressão eficiente (snappy, gzip, brotli, zstd)
- Leitura rápida com pandas/pyarrow
- Ideal para data lakes e pipelines de dados

```python
from yahoo_crawler import ParquetExporter

exporter = ParquetExporter(compression="snappy")  # ou gzip, brotli, zstd
parquet_bytes = exporter.export_to_bytes(stocks)  # Para APIs/streaming
```

## ⚙️ Configuração

### Variáveis de Ambiente

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `CRAWLER_HEADLESS` | Executar browser em modo headless | `true` |
| `CRAWLER_BROWSER_TIMEOUT` | Timeout de carregamento (segundos) | `30` |
| `CRAWLER_MAX_RETRIES` | Tentativas máximas em caso de erro | `3` |
| `CRAWLER_SCROLL_PAUSE` | Pausa entre scrolls (segundos) | `1.0` |
| `CRAWLER_MAX_SCROLL_ATTEMPTS` | Máximo de scrolls para carregar dados | `50` |
| `CRAWLER_OUTPUT_DIR` | Diretório de saída | `output` |
| `CRAWLER_LOG_LEVEL` | Nível de log (DEBUG, INFO, WARNING, ERROR) | `INFO` |
| `CRAWLER_LOG_JSON` | Logs em formato JSON | `false` |

### Arquivo .env

```env
CRAWLER_HEADLESS=true
CRAWLER_BROWSER_TIMEOUT=30
CRAWLER_MAX_RETRIES=3
CRAWLER_LOG_LEVEL=INFO
```

## 🐳 Docker

### Build da Imagem

```bash
docker build -t yahoo-finance-crawler:latest .
```

### Executar com Docker

```bash
# Buscar ações da Argentina
docker run --rm -v $(pwd)/output:/app/output yahoo-finance-crawler:latest --region Argentina

# Buscar ações do Brasil
docker run --rm -v $(pwd)/output:/app/output yahoo-finance-crawler:latest --region Brazil --output brazil.csv
```

### Docker Compose

```bash
# Executar crawler
docker compose run --rm crawler --region Argentina

# Executar testes
docker compose run --rm test

# Ambiente de desenvolvimento
docker compose up crawler-dev

# Selenium Grid para escala (opcional)
docker compose --profile grid up -d
```

## 🧪 Testes

### Executar Todos os Testes

```bash
# Com Make (recomendado)
make test

# Com uv
uv run pytest

# Com pytest diretamente
pytest tests/ -v

# Com cobertura de código
pytest tests/ -v --cov=src/yahoo_crawler --cov-report=html
```

### Executar Testes Específicos

```bash
# Testes de modelos
pytest tests/test_models.py -v

# Testes do crawler
pytest tests/test_crawler.py -v

# Testes do exporter (CSV e Parquet)
pytest tests/test_exporter.py -v

# Testes da CLI
pytest tests/test_cli.py -v
```

### Cobertura de Código

```bash
# Gerar relatório HTML
pytest --cov=src/yahoo_crawler --cov-report=html

# Abrir relatório (Linux)
xdg-open htmlcov/index.html
```

## 🏗️ Arquitetura

### Arquitetura de Produção Sugerida

Para ambientes de produção, recomendamos a seguinte arquitetura serverless:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ARQUITETURA SERVERLESS (AWS)                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│    ┌──────────────────┐                                                     │
│    │   EventBridge    │  ← Agendamento (cron)                               │
│    │  "0 8 * * *"     │     Diariamente às 8h                               │
│    └────────┬─────────┘                                                     │
│             │                                                               │
│             ▼                                                               │
│    ┌──────────────────┐         ┌──────────────────┐                       │
│    │  Lambda (Orches) │────────▶│       SQS        │                       │
│    │  Enfileira jobs  │         │   (Job Queue)    │                       │
│    └──────────────────┘         └────────┬─────────┘                       │
│                                          │                                  │
│                                          ▼                                  │
│    ┌──────────────────────────────────────────────────────────────────┐    │
│    │                    Lambda Crawler (com Chrome Layer)              │    │
│    │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐             │    │
│    │  │ Job 1   │  │ Job 2   │  │ Job 3   │  │ Job N   │             │    │
│    │  │Argentina│  │ Brazil  │  │  Chile  │  │  ...    │             │    │
│    │  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘             │    │
│    │       │            │            │            │                   │    │
│    └───────┴────────────┴────────────┴────────────┴───────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│    ┌──────────────────────────────────────────────────────────────────┐    │
│    │                         S3 Data Lake                              │    │
│    │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐      │    │
│    │  │   S3 Raw    │  │  S3 Proc.   │  │      Athena         │      │    │
│    │  │   (CSV)     │  │  (Parquet)  │  │   (Consultas SQL)   │      │    │
│    │  └─────────────┘  └─────────────┘  └─────────────────────┘      │    │
│    └──────────────────────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Componentes da Arquitetura

| Componente | Tecnologia Sugerida | Responsabilidade |
|------------|---------------------|------------------|
| **Scheduler** | AWS EventBridge | Disparar jobs em horários programados |
| **Orchestrator** | AWS Lambda | Enfileirar regiões para processamento |
| **Job Queue** | AWS SQS | Fila de trabalhos para processamento paralelo |
| **Crawler** | AWS Lambda + Chrome Layer | Executar o crawler (usando `chrome-aws-lambda`) |
| **Storage** | S3 | Armazenamento de dados (CSV/Parquet) |
| **Analytics** | Athena | Consultas SQL sobre dados no S3 |

> **Nota**: Para crawlers com Selenium, use [chrome-aws-lambda](https://github.com/alixaxel/chrome-aws-lambda) ou considere AWS Fargate para execuções mais longas (>15 min).
| **Monitoring** | CloudWatch / Prometheus / Grafana | Métricas e alertas |

### Fluxo de Dados

1. **EventBridge** dispara evento em horário programado (ex: diariamente às 8h)
2. **Lambda Orchestrator** enfileira as regiões no SQS
3. **SQS** armazena mensagens com as regiões a processar
4. **Lambda Crawler** consome mensagens e executa o crawler
5. **Resultados** são salvos em S3 (CSV/Parquet)
6. **Athena** disponibiliza dados para consultas SQL

## 📁 Estrutura do Projeto

```
yahoo-finance-crawler/
├── src/
│   └── yahoo_crawler/
│       ├── __init__.py      # Exports públicos
│       ├── cli.py           # Interface de linha de comando
│       ├── config.py        # Configurações e settings
│       ├── crawler.py       # Lógica principal do crawler
│       ├── exporter.py      # Exportação CSV e Parquet
│       ├── logger.py        # Logging estruturado
│       └── models.py        # Modelos Pydantic
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Fixtures pytest
│   ├── test_cli.py          # Testes da CLI
│   ├── test_crawler.py      # Testes do crawler
│   ├── test_exporter.py     # Testes do exporter (CSV e Parquet)
│   └── test_models.py       # Testes dos modelos
├── output/                   # Diretório de saída (gitignored)
├── .env.example             # Exemplo de variáveis de ambiente
├── .gitignore
├── .pre-commit-config.yaml  # Configuração do pre-commit
├── Dockerfile               # Containerização
├── docker-compose.yaml      # Orquestração local
├── Makefile                 # Automação de tarefas
├── pyproject.toml           # Configuração do projeto (uv/pip)
└── README.md                # Esta documentação
```

## 🔧 Desenvolvimento

### Makefile

O projeto inclui um Makefile para automação de tarefas comuns:

```bash
make help        # Ver todos os comandos disponíveis
make sync        # Sincronizar dependências
make lint        # Verificar linting com ruff
make lint-fix    # Corrigir imports (ruff I)
make format      # Formatar código com ruff
make type        # Type checking com mypy
make test        # Executar testes
make pre-commit  # Executar pre-commit em todos os arquivos
make full        # Pipeline completo (sync, lint, format, type, test)
make clean       # Limpar arquivos temporários
```

### Pre-commit Hooks

O projeto usa pre-commit para garantir qualidade do código:

```bash
# Instalar hooks
uv run pre-commit install

# Executar manualmente em todos os arquivos
uv run pre-commit run --all-files
```

**Hooks configurados:**
- **conventional-pre-commit**: Valida mensagens de commit (Conventional Commits)
- **ruff**: Linting e auto-fix
- **ruff-format**: Formatação de código
- **mypy**: Type checking

### Formatação e Linting

```bash
# Com Make (recomendado)
make format      # Formatar código
make lint        # Verificar linting
make lint-fix    # Corrigir imports

# Com uv diretamente
uv run ruff format src/
uv run ruff check src/
uv run ruff check --fix src/
```

### Type Checking

```bash
# Com Make
make type

# Com uv
uv run mypy src/
```

## 🌍 Regiões Suportadas

O crawler suporta mais de 50 regiões. Use `--list-regions` para ver a lista completa:

```bash
yahoo-crawler --list-regions
```

**Principais regiões:**
- Argentina, Australia, Austria, Belgium, Brazil
- Canada, Chile, China, Czech Republic, Denmark
- France, Germany, Hong Kong, India, Indonesia
- Italy, Japan, Korea, Mexico, Netherlands
- Norway, Poland, Portugal, Russia, Singapore
- Spain, Sweden, Switzerland, Taiwan, Thailand
- Turkey, United Arab Emirates, United Kingdom, United States

## 📄 Licença

Este projeto está licenciado sob a licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 🙏 Agradecimentos

- [Selenium](https://selenium.dev/) - Automação de navegador
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) - Parsing HTML
- [Pydantic](https://pydantic-docs.helpmanual.io/) - Validação de dados
- [structlog](https://www.structlog.org/) - Logging estruturado
- [pandas](https://pandas.pydata.org/) - Manipulação de dados
- [pyarrow](https://arrow.apache.org/docs/python/) - Exportação Parquet
- [uv](https://github.com/astral-sh/uv) - Gerenciador de pacotes rápido
- [ruff](https://github.com/astral-sh/ruff) - Linter e formatter
- [pre-commit](https://pre-commit.com/) - Git hooks

---

**Nota**: Este projeto é para fins educacionais. Respeite os Termos de Serviço do Yahoo Finance ao usar este crawler.
