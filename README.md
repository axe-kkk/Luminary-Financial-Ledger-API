# Luminary – Financial Ledger API

## What is implemented

- **Accounts**
  - Create account with type: `ASSET`, `LIABILITY`, `REVENUE`, `EXPENSE`.
  - List all accounts with their current balance.
  - Get a single account with its balance.
  - List all transactions that affect a given account.

- **Transactions**
  - Create transactions with multiple entries (debits and credits).
  - Validate that:
    - there are at least 2 entries;
    - there is at least one DEBIT and one CREDIT;
    - all amounts are positive decimals;
    - all accounts exist;
    - total debits == total credits (double-entry rule).
  - Get transaction details by id.

- **Balance calculation**
  - Balance is always computed from entries using account type rules:
    - ASSET, EXPENSE: `debits - credits`
    - LIABILITY, REVENUE: `credits - debits`

- **Tech stack**
  - FastAPI, PostgreSQL, SQLAlchemy, Alembic, Pydantic, Poetry, Pytest.

---

## How to run with Docker (recommended)

Prerequisites: Docker and Docker Compose installed.

```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`.  
Interactive docs (Swagger UI): `http://localhost:8000/docs`

---

## How to run locally (without Docker)

Prerequisites: Python 3.11+ and Poetry.  
You also need a running PostgreSQL instance.

1. **Install dependencies**

   ```bash
   poetry install
   ```

2. **Configure environment**

   ```bash
   cp .env.example .env   # or create .env manually
   # Set DATABASE_URL to your PostgreSQL URL, for example:
   # DATABASE_URL=postgresql://postgres:postgres@localhost:5432/luminary
   ```

3. **Run database migrations**

   ```bash
   poetry run alembic upgrade head
   ```

4. **Start the API server**

   ```bash
   poetry run uvicorn ledger.main:app --reload
   ```

The API will be available at `http://localhost:8000`.

---

## How to run tests

Tests are written with **pytest** and are split into:
- **Unit tests** – test domain and service logic without a real database.
- **Integration tests** – use FastAPI `TestClient` and a real PostgreSQL in Docker
  (via `testcontainers`).

> For integration tests you need Docker running, because they start a PostgreSQL container.

### All tests

```bash
poetry run pytest
```

### Only unit tests (no Docker required)

```bash
poetry run pytest tests/unit/
```

### Only integration tests (Docker required)

```bash
poetry run pytest tests/integration/
```

### Coverage report (optional)

```bash
poetry run pytest --cov=src --cov-report=html
```

