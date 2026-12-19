# Foundation setup: what has been built so far

**Status:** foundation complete, no business features yet · **Date:** 2026-12-19

This document records what exists in the repository today, why it is shaped this
way, and how to extend it. The rules it follows are in [CLAUDE.md](../CLAUDE.md);
day-to-day commands are in the [README](../README.md).

---

## 1. Summary

The project is a FastAPI backend template built on Clean Architecture. The work so far
covers the foundation only:

| Area | State |
|---|---|
| Project tooling (uv, ruff, mypy, pytest, import-linter) | Done |
| Core: settings, logging, error handling | Done |
| Infrastructure: async engine, Unit of Work, Alembic | Done |
| Presentation: app factory, `/api/v1/health/*`, DI wiring | Done |
| Test harness: unit, integration and e2e suites | Done |
| Docker, Docker Compose, GitHub Actions CI | Done |
| Business features (entities, use cases, repositories) | **Not started** |

Verified locally: 52 tests pass with 100% coverage. Ruff, mypy (strict) and all four
import-linter contracts pass. The Docker image builds, and the compose stack starts
healthy. The GitHub Actions workflow has not yet run on GitHub.

---

## 2. Architecture

### Layers and dependency direction

```
                 ┌──────────────┐
                 │   main.py    │  creates the app, wires everything
                 └──────┬───────┘
          ┌─────────────┼──────────────┐
          ▼             ▼              ▼
   presentation ──► application ──► domain
        │                ▲            ▲
        │ (dependencies.py only)      │
        └──────► infrastructure ──────┘

   core: imported by main, presentation; never by domain or application
```

Dependencies point inward. **Domain** imports only the standard library.
**Application** imports only domain. Outer layers may import inner ones, never the
reverse.

### Folder structure

```
src/app/
├── main.py                          create_app() factory + lifespan
├── core/
│   ├── config.py                    Settings (pydantic-settings), get_settings()
│   ├── logging.py                   configure_logging()
│   └── errors.py                    error envelope + exception handlers
├── domain/
│   └── exceptions.py                DomainError
├── application/
│   ├── exceptions.py                ApplicationError, NotFoundError, ConflictError
│   └── unit_of_work.py              UnitOfWork protocol (transaction boundary)
├── infrastructure/
│   └── database/
│       ├── base.py                  DeclarativeBase + constraint naming convention
│       ├── engine.py                Database: engine, session factory, ping, dispose
│       ├── unit_of_work.py          SqlAlchemyUnitOfWork
│       └── models/__init__.py       imports every ORM model for Alembic
└── presentation/
    └── api/
        ├── dependencies.py          composition root (DI providers)
        └── v1/
            ├── router.py            /api/v1 prefix, includes sub-routers
            └── health.py            liveness and readiness endpoints

migrations/                          Alembic (async env, no revisions yet)
tests/
├── conftest.py                      test DB settings, safety guard, migrations
├── unit/{core,domain,application}/
├── integration/{api,database,repositories}/
└── e2e/
```

### Responsibility of each layer

| Layer | Owns | Must not import |
|---|---|---|
| Domain | Entities (dataclasses), business rules, repository interfaces, domain errors | Any framework or other layer |
| Application | Use cases, the `UnitOfWork` interface, application errors | FastAPI, SQLAlchemy, Pydantic, infrastructure, core |
| Infrastructure | Engine/sessions, ORM models, mappers, repository and Unit of Work implementations | Presentation, core |
| Presentation | Routers, Pydantic request/response schemas, HTTP status codes | Infrastructure (except `dependencies.py`) |
| Core | Settings, logging, error envelope and handlers | Infrastructure, presentation |

---

## 3. Key decisions

| # | Decision | Reason |
|---|---|---|
| D1 | `src/` layout, package `app` | Tests run against the installed package, not the working directory |
| D2 | Grouped by layer, then by feature | Matches CLAUDE.md layers and keeps each feature together within a layer |
| D3 | Interfaces are `typing.Protocol` | No inheritance needed; mypy checks conformance where implementations are wired |
| D4 | Explicit **Unit of Work** | Use cases decide when to commit; leaving the block without `commit()` rolls back |
| D5 | FastAPI `Depends` + one composition root, no DI container | Fewer abstractions; every provider is overridable in tests |
| D6 | Core is an outer ring | Domain and application stay pure; configuration is passed in as values |
| D7 | `import-linter` enforces layer rules in CI | Architecture violations fail the build instead of relying on review |
| D8 | Explicit mapper functions between ORM models and entities | Keeps domain dataclasses free of SQLAlchemy instrumentation |

### Changes made during implementation

- **No `DEBUG` setting.** FastAPI's debug mode returns tracebacks to clients, which
  CLAUDE.md forbids. Use `LOG_LEVEL=DEBUG` and `DB_ECHO=true` for debugging.
- **Infrastructure does not read settings.** `main.py` reads `Settings` and passes plain
  values to `Database(...)`. Infrastructure therefore has no dependency on core.
- **Two extra test folders:** `tests/unit/core` and `tests/integration/database`.
  They hold tests for code that belongs to no feature.
- **Not created until the first feature needs them:** `mappers/`, `repositories/`,
  `tests/fakes/`, and the first Alembic revision.

---

## 4. How it works

### Request flow (for future features)

```
HTTP JSON
  → router validates body into a Pydantic request schema
  → router converts it into a command dataclass and calls the use case (injected)
  → use case:  async with uow:  ...repository calls...;  await uow.commit()
  → repository maps entity ↔ ORM model and uses the AsyncSession
  → use case returns a domain entity
  → router builds the Pydantic response schema from it → JSON
```

ORM models never leave infrastructure, and use cases never see FastAPI or SQLAlchemy.

### Transactions: the Unit of Work

`SqlAlchemyUnitOfWork` opens one `AsyncSession` per `async with` block:

- `commit()` persists the work.
- Leaving the block without committing, or raising inside it, rolls back.
- Using `uow.session` outside the block, or nesting the same instance, raises
  `RuntimeError`.
- Feature repositories will be created in `__aenter__` on the same session, so every
  repository in one block shares one transaction.

Repositories never call `commit()`.

### Dependency injection

All wiring is in [`presentation/api/dependencies.py`](../src/app/presentation/api/dependencies.py):

| Provider | Returns |
|---|---|
| `get_database(request)` | The `Database` created in the app lifespan (`app.state.db`) |
| `get_unit_of_work(database)` | A new `SqlAlchemyUnitOfWork` typed as `UnitOfWork` |
| `get_readiness_probe(database)` | `database.ping`, used by `/health/ready` |

Use-case providers will be added here, built from `get_unit_of_work`. Tests swap any
provider with `app.dependency_overrides`.

### Application lifecycle

- `create_app(settings=None)` builds the app and does no I/O. Run it with
  `uvicorn app.main:create_app --factory`.
- The lifespan configures logging, creates one `Database` per process, and disposes
  of it on shutdown.
- Tables are never created at startup. Alembic is the only path, run by the
  `migrate` compose service or `alembic upgrade head`.

### Error handling

Every error response has the same shape:

```json
{"error": {"code": "not_found", "message": "Order 7 not found", "details": null}}
```

| Exception | Status | Code |
|---|---|---|
| `NotFoundError` | 404 | `not_found` |
| `ConflictError` | 409 | `conflict` |
| `DomainError` | 422 | `domain_error` |
| Other `ApplicationError` | 400 | `application_error` |
| Request validation failure | 422 | `validation_error` (field list in `details`, client input not echoed) |
| Unknown route / wrong method | 404 / 405 | `not_found` / `method_not_allowed` |
| Anything else | 500 | `internal_error` (message is generic; the details are only logged) |

Messages of `DomainError` and `ApplicationError` are shown to clients, so they must be
written to be safe.

### Configuration

Values come from environment variables, or from `.env` locally (git ignores `.env`).
`.env.example` lists every variable.

| Variable | Notes |
|---|---|
| `DATABASE_URL` | Required. Must start with `postgresql+asyncpg://`. Stored as a secret, hidden from `repr` |
| `ENVIRONMENT` | `development`, `test` or `production` |
| `LOG_LEVEL` | `DEBUG` … `CRITICAL` |
| `DB_ECHO`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | Engine tuning; pool sizes must be ≥ 0 |
| `TEST_DATABASE_URL` | Tests only; database name must end in `_test` |

### Health endpoints

| Endpoint | Meaning | Used by |
|---|---|---|
| `GET /api/v1/health/live` | The process is serving requests (no DB call) | Docker `HEALTHCHECK` |
| `GET /api/v1/health/ready` | `SELECT 1` succeeds; returns 503 when it does not | Load balancers / orchestrators |

---

## 5. Testing

The suites mark themselves by folder, so you can run them with `-m unit`,
`-m integration` or `-m e2e`.

| Suite | What it tests | Database |
|---|---|---|
| `unit/core` | Settings validation, logging setup | None |
| `unit/domain`, `unit/application` | Error types (entities and use cases go here later) | None |
| `integration/database` | `Database.ping`, Unit of Work commit/rollback, model/migration drift | Test PostgreSQL |
| `integration/api` | Error envelope, health endpoints, OpenAPI, DI providers | None (dependencies overridden) |
| `e2e` | Full app with real lifespan against PostgreSQL | Test PostgreSQL |

Safety and isolation:

- Tests read only `TEST_DATABASE_URL`. The run stops if that database name does not end
  in `_test`, or if it equals `DATABASE_URL`.
- Before the database tests run, migrations are applied with upgrade → downgrade → upgrade,
  which proves each migration reverses cleanly.
- Integration tests run inside an outer transaction with SAVEPOINT-joined sessions. Code
  under test may commit, and everything is still rolled back afterwards.
- E2E tests commit for real; every application table is truncated after each test.
- `test_migrations_match_the_orm_models` fails when a model changes without a migration.

---

## 6. Tooling, Docker and CI

| Tool | Configuration |
|---|---|
| uv | `pyproject.toml` + `uv.lock`; Python pinned by `.python-version` (3.12) |
| Ruff | Lint and format, line length 100, includes security (`S`) and async (`ASYNC`) rules |
| MyPy | `strict`, with the Pydantic plugin, over `src/app` and `tests` |
| Coverage | Branch coverage, build fails under 90% |
| import-linter | 4 contracts: layer order, framework-free inner layers, routers don't import infrastructure, core stays outer |
| Alembic | Async `env.py`, URL from settings, dated file names, ruff runs on generated files |

**Docker**

- **Dockerfile:** two stages. The builder installs the locked dependencies with uv. The
  runtime stage has no build tools and no source tree, and runs as the non-root user
  `app`.
- **`docker-compose.yml` services:**

| Service | Purpose | Host port |
|---|---|---|
| `db` | Development PostgreSQL 17, persistent volume | 127.0.0.1:5433 |
| `db-test` | Throwaway test PostgreSQL (tmpfs), `test` profile | 127.0.0.1:5434 |
| `migrate` | Runs `alembic upgrade head` once | — |
| `api` | Starts after `migrate` succeeds | 127.0.0.1:8000 |

**CI (`.github/workflows/ci.yml`)** runs on pushes to `main` and on pull requests:

1. **quality:** `ruff check`, `ruff format --check`, `mypy`, `lint-imports`
2. **test:** full test suite with coverage against a PostgreSQL service container
3. **docker:** builds the image (not pushed)

The CI database credentials are throwaway values for an ephemeral container, not secrets.

---

## 7. Adding the first feature

Follow TDD: write each test before the code it covers.

1. **Domain:** `domain/<feature>/entities.py` (dataclasses with a `create()` factory
   that generates the UUID), `repositories.py` (Protocol), `exceptions.py`.
   Unit-test it in `tests/unit/domain/`.
2. **Application:** `application/<feature>/commands.py` and one module per use case in
   `use_cases/`. Add the repository attribute to the `UnitOfWork` protocol. Unit-test
   with in-memory fakes in `tests/fakes/`.
3. **Infrastructure:** create the ORM model in `models/<feature>.py` and import it in
   `models/__init__.py`. Add `mappers/<feature>.py` and `repositories/<feature>.py`
   (catch `IntegrityError` → `ConflictError`). Create the repository in
   `SqlAlchemyUnitOfWork.__aenter__`. Generate a migration with
   `alembic revision --autogenerate`. Test it in `tests/integration/repositories/`.
4. **Presentation:** `presentation/api/v1/<feature>/schemas.py` and `router.py`. Add a
   use-case provider in `dependencies.py` and include the router in `v1/router.py`.
   Test the HTTP contract in `tests/integration/api/` and the full flow in `tests/e2e/`.
