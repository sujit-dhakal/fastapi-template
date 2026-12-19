# fastapi-template

Production-ready FastAPI backend template: Clean Architecture, async SQLAlchemy 2.0 on
PostgreSQL (asyncpg), Alembic, Pydantic v2, uv, Docker and GitHub Actions.

## Layout

```
src/app/
├── domain/          entities, business rules, repository interfaces (stdlib only)
├── application/     use cases, UnitOfWork interface, application errors
├── infrastructure/  SQLAlchemy engine, ORM models, mappers, repositories, UnitOfWork
├── presentation/    FastAPI routers and Pydantic schemas under /api/v1
│   └── api/dependencies.py   composition root (the only place infrastructure is wired)
├── core/            settings, logging, error envelope and exception handlers
└── main.py          create_app() factory and lifespan
migrations/          Alembic (the only way tables are created)
tests/               unit/ · integration/ · e2e/
```

Dependencies point inward. `lint-imports` enforces this in CI.

## Getting started

```bash
cp .env.example .env            # then change the passwords
uv sync                         # install runtime + dev dependencies
docker compose up -d --build    # postgres, migrations, API on http://localhost:8000
```

API docs: http://localhost:8000/docs · Health: `/api/v1/health/live`, `/api/v1/health/ready`

Run the API on the host instead (the compose `db` service listens on port 5433):

```bash
docker compose up -d db
uv run alembic upgrade head
uv run uvicorn app.main:create_app --factory --reload
```

## Tests

Integration and e2e tests use a separate database from `TEST_DATABASE_URL`. Its name must
end in `_test`; the suite refuses to run otherwise.

```bash
docker compose --profile test up -d db-test   # throwaway database on port 5434
uv run pytest                                 # everything, with -m unit|integration|e2e to filter
uv run pytest --cov                           # with coverage (fails under 90%)
```

## Quality checks (same as CI)

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run lint-imports
```

## Migrations

```bash
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
```

A test fails if the ORM models and the migrations drift apart.
