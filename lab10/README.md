# Sport Results Management System (`sport-results`)

Production-ready Python application and asynchronous REST API for managing athletic disciplines, athletes, competition results, leaderboards, and cached NumPy analytics (**Variant 9: «Облік спортивних результатів»**).

## Features

- **Domain CRUD & Business Logic:** Registration and management of sports (`Sport`), athletes (`Athlete`), and competition results (`Result`) with validation and domain exception handling.
- **Sports Analytics & Leaderboards:** Best result lookup, ranking calculation honoring `is_lower_better` (e.g., running/swimming vs jumps/throws), and vectorized NumPy summary statistics (`min`, `max`, `avg`, `std`).
- **LRU Cache Optimization (Lab 09):** Thread-safe versioned LRU caching for sport rankings and statistics with automatic invalidation upon data mutation.
- **Persistence Layer (Lab 07):** SQLAlchemy 2.0 ORM with Repository Pattern, SQLite foreign keys enforcement, and Alembic migrations.
- **Asynchronous REST API (Lab 08):** FastAPI application with OpenAPI/Swagger (`/docs`), ReDoc (`/redoc`), schema (`/openapi.json`), batch ranking aggregation via `asyncio`, and production `GET /health`.
- **12-Factor Configuration & Security:** Typed `pydantic-settings` driven by environment variables (`DATABASE_URL`, `ENVIRONMENT`/`APP_ENV`, `LOG_LEVEL`), zero hardcoded secrets, `.env.example` template.
- **Production Packaging & Containerization:** PEP 517/518 `pyproject.toml` producing `.whl` and `.tar.gz`, multi-stage non-root `Dockerfile` with `HEALTHCHECK`, `docker-compose.yml` with persistent SQLite volume, and GitHub Actions CI/CD.

## Requirements

- Python 3.11+ (tested on 3.11 and 3.12)
- `pip` and `venv`
- Docker & Docker Compose (optional, for containerized deployment)

## Installation

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
.venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -e ".[dev]"
```

### Build & Install Wheel Package

```bash
python -m pip install build
python -m build
# Artifacts created in dist/: sport_results-1.0.0-py3-none-any.whl & sport_results-1.0.0.tar.gz

python -m venv test_env
# Activate test_env, then:
pip install dist/sport_results-1.0.0-py3-none-any.whl
sport-results
```

## Configuration

Copy the template and adjust variables locally (never commit `.env` or real secrets):

```bash
cp .env.example .env
```

Supported environment variables:

| Variable | Description | Default |
|---|---|---|
| `APP_NAME` | Service display title | `Sports Results Management API` |
| `ENVIRONMENT` / `APP_ENV` | Runtime mode (`development`, `test`, `production`) | `development` |
| `DATABASE_URL` | SQLAlchemy database connection string | `sqlite:///data/sports.db` |
| `LOG_LEVEL` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) | `INFO` |
| `API_KEY` | Optional external integration key (never hardcoded) | `None` |
| `HOST` | ASGI server bind address | `0.0.0.0` |
| `PORT` | ASGI server port | `8000` |

Switching log level dynamically without modifying source code:

```powershell
# PowerShell
$env:LOG_LEVEL="DEBUG"
sport-results
```

## Running Locally

```bash
# Development mode (auto-reload):
uvicorn sport_results.api:app --reload

# Production CLI entrypoint (seeds initial sample data & runs ASGI server):
sport-results --serve
```

## Running with Docker

### Build Docker Image

```bash
docker build -t sport-results:1.0.0 .
docker images
```

### Run Container with Persistent SQLite Volume & Environment Variables

```bash
docker run --rm -p 8000:8000 \
  -v sports_data:/app/data \
  -e ENVIRONMENT=production \
  -e LOG_LEVEL=INFO \
  -e DATABASE_URL=sqlite:////app/data/sports.db \
  sport-results:1.0.0
```

Or with Docker Compose:

```bash
docker compose up --build -d
```

## API Endpoints

Interactive documentation is available automatically at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI Schema: `http://localhost:8000/openapi.json`

Core endpoints:
- `GET /health` — Service and database health probe (`{"status": "ok", ...}`)
- `GET /`, `GET /athletes`, `POST /athletes`, `GET /athletes/{id}`, `PATCH /athletes/{id}`, `DELETE /athletes/{id}`
- `GET /sports`, `POST /sports`, `GET /sports/{id}`, `GET /sports/{id}/results`, `GET /sports/{id}/ranking`, `GET /sports/{id}/statistics`
- `GET /results`, `POST /results`, `GET /results/{id}`, `PATCH /results/{id}`, `DELETE /results/{id}`
- `POST /sports/rankings/batch` — Multi-sport ranking aggregation

## Testing & Code Quality

```bash
ruff check .
ruff format --check .
mypy src
pytest -v
```

## Project Structure

```text
lab/
├── .github/workflows/ci.yml
├── benchmarks/benchmark.py
├── migrations/
├── src/sport_results/
│   ├── __init__.py
│   ├── analytics.py
│   ├── api.py
│   ├── config.py
│   ├── database.py
│   ├── external_api.py
│   ├── logging_config.py
│   ├── main.py
│   ├── models.py
│   ├── py.typed
│   ├── repositories.py
│   ├── schemas.py
│   └── services.py
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_config.py
│   ├── test_repositories.py
│   └── test_services.py
├── .dockerignore
├── .env.example
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── LICENSE
├── pyproject.toml
└── README.md
```

## CI/CD

GitHub Actions (`.github/workflows/ci.yml`) runs on every `push` (`main`, `develop`) and `pull_request`:
1. Matrix tests across Python `3.11` and `3.12`
2. `ruff check .` & `ruff format --check .`
3. `mypy src` (strict static typing)
4. `pytest -v --cov=sport_results --cov-fail-under=80`
5. `python -m build` (verifying `.whl` and `.tar.gz` creation + artifact upload)
6. `docker build -t sport-results:ci .`

## Defense Scenario (Сценарій демонстрації)

1. Show project `src`-layout (`src/`, `tests/`, `migrations/`, `benchmarks/`, `.github/`).
2. Inspect `pyproject.toml`, `.env.example`, `.gitignore`, `.dockerignore` (verify zero secrets in source).
3. Run quality suite: `ruff check .`, `ruff format --check .`, `mypy src`, `pytest -v`.
4. Build distribution archives: `python -m build` -> show `.whl` and `.tar.gz` in `dist/`, verify wheel install in clean `test_env` and `sport-results` CLI.
5. Demonstrate environment configuration switching (`$env:LOG_LEVEL="DEBUG"` / `$env:ENVIRONMENT="production"`).
6. Build & start containerized API (`Dockerfile` / `docker-compose.yml`) and query `GET /health`, `/docs`, `/athletes`, `/sports/{id}/ranking`.

## Author

- **Гарбіч Данило** (Danylo Harbich), студент 3 курсу, групи ФЕП-31с, ЛНУ імені Івана Франка
