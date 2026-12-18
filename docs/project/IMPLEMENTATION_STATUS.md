# Implementation Status

**Last reviewed:** 2026-12-18  
**Source of truth:** GitHub repository tree and CI evidence  
**Current implementation branch:** `feat/phase-1-backend-foundation`

This document distinguishes code present in the repository from planned capabilities and test evidence. A design document or a previous local test report does not establish that a feature is implemented on GitHub.

## Current verified repository baseline

The default branch contains a minimal FastAPI application, a basic health endpoint, a small test suite, dependency declarations and CI workflow. The product and architecture documentation describes a much broader target platform; most of that platform remains unimplemented.

## Phase 1 foundation work on the current feature branch

| Capability | Repository evidence | Status |
|---|---|---|
| FastAPI application | `backend/app/main.py` | Implemented |
| Environment-backed settings | `backend/app/core/config.py` | Implemented; production guards included |
| SQLAlchemy engine/session | `backend/app/core/database.py` | Implemented; no Alembic migration environment yet |
| Password hashing | `backend/app/core/security.py` | Primitive implemented; no identity endpoints |
| Opaque token generation/hash | `backend/app/core/security.py` | Primitive implemented; no refresh-session persistence |
| JWT access-token encode/decode | `backend/app/core/security.py` | Primitive implemented; no login/refresh endpoints |
| Liveness probe | `GET /healthz` | Implemented |
| Database readiness probe | `GET /readyz` | Implemented; requires a reachable configured database |
| Automated tests | `backend/tests/` | 13 passed in GitHub Actions; 5 dependency/runtime warnings reported |
| PostgreSQL migration | No Alembic environment or live migration evidence | Pending |
| Redis/RQ integration | No worker/queue implementation | Pending |
| User and refresh-session models | Not present | Pending |
| Registration/login/logout/refresh | Not present | Pending |
| Email verification/password reset delivery | Not present | Pending |
| Workspace and tenant isolation | Not present | Pending |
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
2. Complete the identity model and authentication service/router.
3. Add Alembic configuration and reproducible migrations.
4. Add auth lifecycle and authorization tests.
5. Verify SQLite test behavior, then verify PostgreSQL with a real local service.
6. Verify real Redis/RQ only when queue implementation is introduced.
7. Keep Phase 1 In Progress until its acceptance criteria in the roadmap are met.
