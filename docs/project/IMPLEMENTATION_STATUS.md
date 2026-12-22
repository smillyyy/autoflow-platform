# Implementation Status

**Last reviewed:** 2026-12-22

**Source of truth:** GitHub repository tree and CI evidence

**Current implementation branch:** `feat/phase-1-backend-foundation`

This document distinguishes code present in the repository from planned capabilities and test evidence. A design document or a previous local test report does not establish that a feature is implemented on GitHub.

## Current verified repository baseline

The default branch includes authentication, Alembic migrations, workspaces, brands, channels and versioned profiles. The feature branch adds a database readiness probe and further production settings checks.

## Phase 1 foundation work on the current feature branch

| Capability | Repository evidence | Status |
|---|---|---|
| FastAPI application | `backend/app/main.py` | Implemented |
| Environment-backed settings | `backend/app/core/config.py` | Implemented; production guards included |
| SQLAlchemy engine/session | `backend/app/core/database.py` | Implemented |
| Password hashing | `backend/app/core/security.py` | Implemented |
| Opaque token generation/hash | `backend/app/core/security.py` | Implemented |
| JWT access-token encode/decode | `backend/app/core/security.py` | Implemented |
| Liveness probe | `GET /healthz` | Implemented |
| Database readiness probe | `GET /readyz` | Implemented; requires a reachable configured database |
| Automated tests | `backend/tests/` | Check GitHub Actions for the latest commit |
| Database migrations | `backend/alembic/versions/` | Live PostgreSQL verification pending |
| Redis rate limiting | `backend/app/core/rate_limit.py` | Live Redis verification pending |
| Redis/RQ jobs | No worker/queue implementation | Pending |
| User and refresh-session models | `backend/app/modules/identity/models.py` | Implemented |
| Registration/login/logout/refresh | `backend/app/modules/identity/router.py` | Implemented |
| Email verification/password reset delivery | Not present | Pending |
| Workspace and tenant isolation | `backend/tests/test_workspaces_and_channels.py` | Implemented |
| Frontend/dashboard | No frontend application in the current tree | Pending |

## Verification rules

- “Implemented” means code exists in the referenced branch.
- “Tested” means the relevant automated test has actually run and passed.
- “Integration-tested” means the real dependency/service was exercised, not only mocked.
- CI status must be checked on the latest PR head before merging. The initial foundation checks passed on commit `7bb6d7f3a47951af08bc0a609e955cb931204db1`: Ruff passed, 9 files were already formatted, and pytest reported 13 passed with 5 warnings.
- Never copy secrets into repository files or logs.
- Local-only files and test reports must not be represented as shared GitHub implementation.

## Next work

1. Run CI on this feature branch and fix failures.
2. Verify migrations against PostgreSQL and rate limiting against Redis.
3. Verify Redis/RQ jobs once the queue is implemented.
4. Keep Phase 1 In Progress until its acceptance criteria in the roadmap are met.
