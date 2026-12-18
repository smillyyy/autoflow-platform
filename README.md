# Autoflow Platform

A modular, multi-tenant automation SaaS platform for AI-powered
content production and workflow automation.

## Product Documentation

| Document | Description |
|---|---|
| [Project Overview](docs/project/PROJECT_OVERVIEW.md) | Product vision, scope and principles |
| [Product Requirements](docs/project/PRODUCT_REQUIREMENTS.md) | Functional and non-functional requirements |
| [Development Roadmap](docs/project/ROADMAP.md) | Development phases and milestones |
| [System Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md) | Proposed system architecture |
| [Architecture Overview](docs/architecture/overview.md) | Initial architecture overview |
| [Architecture Decision Register](docs/decisions/ARCHITECTURE_DECISIONS.md) | Decision status and open topics |
| [ADR-0001: Modular Monolith](docs/decisions/ADR-0001-modular-monolith.md) | Initial architecture decision proposal |
| [Team Collaboration Log](docs/collaboration/TEAM_LOG.md) | Responsibilities and collaboration workflow |

## Technology Stack

- Backend: Python 3.12, FastAPI
- ORM: SQLAlchemy 2
- Migrations: Alembic
- Frontend: React, TypeScript, Vite, Tailwind CSS
- Database: PostgreSQL
- Background Jobs: Redis and RQ
- Testing: Pytest, Vitest

## Architecture

The initial architecture proposes a modular monolith.
Background processing is designed to be separated from API request handling.

Architecture documents distinguish the existing implementation
from proposed and planned capabilities.

## Development

Consult the product requirements and roadmap before implementing
new platform capabilities.

Run the backend tests from the backend project directory.

## Security

- Never commit secrets or real environment files.
- Use `.env.example` as a configuration template.
- Enforce workspace-level authorization.
- Protect customer data and credentials.
- Review security-sensitive changes before merging.

## Project Status

The repository currently contains the initial backend foundation
and project documentation.

Planned capabilities must not be treated as implemented features.


## Additional Architecture Reference

- [ADR-0002: Channel Production Profiles](docs/decisions/ADR-0002-channel-production-profiles.md)
- [Autonomous Multi-Channel Content Factory Roadmap](docs/project/ROADMAP.md#9-product-specific-delivery-track--autonomous-multi-channel-content-factory)
