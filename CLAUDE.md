# Backend Project - Claude Instructions

## 1. Project Overview

Build a production-ready backend using:

- Python 3.12+
- FastAPI
- PostgreSQL
- SQLAlchemy 2.0 (async)
- asyncpg
- Alembic
- Pydantic v2
- Pydantic Settings
- uv
- Docker and Docker Compose
- Pytest
- HTTPX
- pytest-asyncio
- pytest-cov
- Ruff
- MyPy
- GitHub Actions

## 2. Architecture

Follow Clean Architecture and SOLID principles.

Use these layers:

### Domain

- Contains business entities and rules.
- Use Python dataclasses for domain entities where appropriate.
- Contains repository interfaces.
- Must not depend on FastAPI, SQLAlchemy, Pydantic or infrastructure.

### Application

- Contains use cases and application services.
- Orchestrates business workflows.
- Depends on domain abstractions.
- Must not depend on FastAPI or SQLAlchemy.

### Infrastructure

- Contains SQLAlchemy ORM models.
- Contains database configuration and sessions.
- Implements repository interfaces.
- Contains external integrations.

### Presentation

- Contains FastAPI routers and endpoints.
- Contains Pydantic request and response schemas.
- Handles HTTP concerns.
- Calls application use cases through dependency injection.

### Core

- Contains application-wide configuration.
- Contains security utilities.
- Contains shared exception handling and logging configuration.

## 3. Dependency Rules

Dependencies must point inward.

- Domain must not import other application layers.
- Application can import Domain.
- Infrastructure implements Application and Domain interfaces.
- Presentation calls Application use cases.
- Application must not import SQLAlchemy models.
- Domain must not import Pydantic models.
- Do not create circular dependencies.

## 4. Database Rules

- Use SQLAlchemy 2.0 async APIs.
- Use asyncpg for PostgreSQL.
- Use Alembic for all database migrations.
- Use explicit transaction boundaries.
- Do not create database tables automatically at application startup.
- Use separate ORM models and domain entities.
- Implement repository interfaces in Infrastructure.
- Never expose ORM models directly through API responses.

## 5. API Rules

- Use FastAPI.
- Version endpoints under /api/v1.
- Use Pydantic v2 for request and response validation.
- Use proper HTTP status codes.
- Implement consistent error handling.
- Use dependency injection.
- Keep route handlers thin.
- Include OpenAPI documentation.

## 6. Testing Rules

Use TDD.

- Write tests before implementation.
- Use pytest for all tests.
- Use HTTPX for API integration tests.
- Use pytest-asyncio for asynchronous tests.
- Use pytest-cov for coverage.
- Use mocks for external dependencies.
- Use a separate PostgreSQL test database.
- Never connect tests to production databases.
- Test success cases, failure cases and edge cases.
- Never claim tests passed unless they were executed.

Test organization:

- tests/unit/domain
- tests/unit/application
- tests/integration/repositories
- tests/integration/api
- tests/e2e

## 7. Code Quality

- Use Python type hints.
- Follow PEP 8.
- Use Ruff for linting and formatting.
- Use MyPy for static type checking.
- Prefer explicit code over clever abstractions.
- Avoid unnecessary inheritance.
- Avoid unnecessary abstractions.
- Keep functions focused.
- Use meaningful naming conventions.

## 8. Configuration and Security

- Use Pydantic Settings.
- Store configuration in environment variables.
- Never hardcode credentials.
- Never commit .env files.
- Provide .env.example.
- Use secure password hashing when authentication is introduced.
- Validate all external input.
- Never expose internal exceptions or sensitive information to API clients.

## 9. Docker and CI/CD

- Provide a production-oriented Dockerfile.
- Use Docker Compose for local development.
- Include PostgreSQL in local development.
- Use health checks.
- Use GitHub Actions for CI.
- CI must run linting, formatting checks, type checking and tests.
- CI must verify Docker image builds.
- Never expose secrets in workflow logs.

## 10. File Organization Rules

- Follow the approved folder structure.
- Do not mix architectural layers.
- Do not create unnecessary files.
- Inspect existing files before creating new ones.
- Do not modify unrelated files.
- Keep modules focused and maintainable.

## 11. Claude Code Working Rules

Before implementing any feature:

1. Read these instructions.
2. Inspect the existing code.
3. Understand the requirement.
4. Explain the implementation approach.
5. List files to create or modify.
6. Identify dependencies and architectural implications.

For significant architectural changes, wait for approval.

During implementation:

- Follow TDD.
- Work incrementally.
- Run relevant tests.
- Fix failures before proceeding.
- Explain important decisions.

After implementation, report:

- Files created.
- Files modified.
- Architectural decisions.
- Dependencies added.
- Tests executed and results.
- Remaining issues.

Do not implement features that were not requested.
