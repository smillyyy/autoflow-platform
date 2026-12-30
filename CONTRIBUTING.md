# Contributing to Autoflow Platform

Thank you for your interest in contributing to Autoflow! This repository is in early development, combining a FastAPI backend foundation with architecture and product planning documentation.

## Before You Start

1. Read the [README](README.md) and [Development Roadmap](docs/project/ROADMAP.md) to see what is implemented versus planned.
2. Check the [Architecture Decision Register](docs/decisions/ARCHITECTURE_DECISIONS.md) and relevant ADRs in `docs/decisions/` before proposing structural changes.
3. Review the [Team Collaboration Log](docs/collaboration/TEAM_LOG.md) for review criteria and project governance.

> Only mark features as implemented after code and automated tests verify them.

## Repository Layout

- `backend/` â€” FastAPI application, SQLAlchemy 2 models, Alembic migrations, and pytest suite
- `docs/` â€” Product requirements, system architecture, integration catalog, ADRs, and roadmap
- `.github/workflows/` â€” CI workflows (`Backend CI`)
- `.env.example` â€” Placeholder environment configuration
- `LICENSE` â€” MIT License

## Local Backend Setup

The backend targets **Python 3.12** (see `.github/workflows/backend-ci.yml`).

```bash
cd backend
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt
pip install "pytest>=8.3,<10" "httpx>=0.27,<1.0"
```

If you need custom environment variables, copy `.env.example` to `.env` (never commit `.env`):

- Local development and tests default to SQLite when `DATABASE_URL` is omitted.
- For clean PostgreSQL migration verification (`alembic upgrade head` / `downgrade base`), see the instructions in [backend/README.md](backend/README.md).

## Running Lint, Formatting, and Tests

Run all checks from the `backend/` directory before opening a pull request:

```bash
cd backend
python -m ruff check .
python -m ruff format --check .
python -m pytest -v
```

Ruff is configured in `backend/pyproject.toml` (line length `88`, Python `3.12` target, lint rules `E`, `F`, `I`, `B`, `UP`).

## Pull Request Guidelines

1. Branch from `main` using a descriptive branch name (for example, `feat/...` or `fix/...`).
2. Keep changes focused and include tests for new behavior or bug fixes.
3. Ensure `ruff check`, `ruff format --check`, and `pytest` pass locally and in CI.
4. Enforce authorization checks in backend services, not only in client code.
5. Never commit real `.env` files, API keys, OAuth tokens, or private credentials.
6. For significant architectural changes, add or update an ADR in `docs/decisions/` and update `docs/project/ROADMAP.md` or `docs/collaboration/TEAM_LOG.md` where appropriate.

## Security

Do not expose secrets in issues, pull requests, or commit history. If you discover a security issue, avoid posting exploit details or credentials publicly and contact the repository maintainer directly.

## License

By contributing to this repository, you agree that your contributions will be licensed under the [MIT License](LICENSE).
