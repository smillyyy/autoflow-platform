# Autoflow Backend

Backend API service for the Autoflow platform.

## Local Checks

```bash
cd backend
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m pytest -v
```

## Rate Limiting & Trusted Proxy Configuration

- `RATE_LIMIT_BACKEND=memory` (default): single-process sliding-window limiter for local development and unit tests.
- `RATE_LIMIT_BACKEND=redis` (**required** in `staging` and `production`): distributed atomic Lua sliding-window limiter backed by `REDIS_URL` (`redis` package is declared in `requirements.txt`).
- Set `TRUSTED_PROXY_CIDRS` to a JSON array in the environment, for example `["10.0.0.0/8","172.16.0.0/12"]`. Only trusted proxies can supply `X-Forwarded-For`, which is evaluated right-to-left.

## Email Dispatch Status (Pending)

- `POST /api/v1/auth/register`, `POST /api/v1/auth/verify-email/request`, and `POST /api/v1/auth/password-reset/request` create hashed single-use tokens in `account_tokens`.
- **Automated email sending is pending** (not implemented in Phase 1). No SMTP or email provider calls are executed yet, and `/api/v1/system/capabilities` reports `"auth_email_dispatch": "pending"`.

## Safe Procedure: Clean PostgreSQL Migration Verification

Run this only against a disposable, empty PostgreSQL database (never against a production database or shared data):

1. Start an isolated local PostgreSQL instance (zero-cost local Docker or local PostgreSQL service) and create a fresh empty database, e.g. `autoflow_mig_test`.
2. Export `DATABASE_URL` pointing **only** to that disposable database:
   ```bash
   export DATABASE_URL="postgresql+psycopg://<user>:<password>@localhost:5432/autoflow_mig_test"
   ```
3. Run the migration round-trip from `backend/`:
   ```bash
   .venv/bin/python -m alembic upgrade head
   .venv/bin/python -m alembic current
   .venv/bin/python -m alembic downgrade base
   .venv/bin/python -m alembic upgrade head
   ```
4. Verify the created tables (`users`, `refresh_sessions`, `account_tokens`, `alembic_version`), foreign keys (`ON DELETE CASCADE`), and unique indexes (`ix_users_email`, `ix_refresh_sessions_token_hash`, `ix_account_tokens_token_hash`), then run `.venv/bin/python -m pytest -v` against an isolated PostgreSQL test database.
5. Drop the disposable `autoflow_mig_test` database when done.
