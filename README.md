# Autoflow Platform

A modular, multi-tenant automation SaaS platform.

## Technology Stack

- Backend: Python 3.12, FastAPI
- ORM: SQLAlchemy 2
- Migrations: Alembic
- Frontend: React, TypeScript, Vite, Tailwind CSS
- Database: PostgreSQL
- Background Jobs: Redis and RQ
- Testing: Pytest, Vitest

## Architecture

The platform starts as a modular monolith.
Background processing is separated from API request handling.

## Development

See the documentation in `docs/`.

## Security

- Never commit secrets or real environment files.
- Use `.env.example` as a configuration template.
- Enforce workspace-level authorization.
