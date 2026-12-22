from datetime import timedelta
from types import SimpleNamespace

import jwt
import pytest

from app.core.config import Settings
from app.core.rate_limit import (
    RateLimitExceededError,
    RedisSlidingWindowRateLimiter,
    get_rate_limiter,
    resolve_client_ip,
)
from app.core.security import (
    TokenError,
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)


class _FakeRedisClient:
    """Minimal shared Redis double supporting sliding-window sorted-set eval."""

    def __init__(self) -> None:
        self._zsets: dict[str, list[tuple[float, str]]] = {}

    def eval(self, _script: str, _numkeys: int, *args: object) -> list[int]:
        key = str(args[0])
        now_ms = int(args[1])  # type: ignore[arg-type]
        window_ms = int(args[2])  # type: ignore[arg-type]
        limit = int(args[3])  # type: ignore[arg-type]
        member = str(args[4])

        cutoff = now_ms - window_ms
        entries = [
            (score, val) for score, val in self._zsets.get(key, []) if score > cutoff
        ]
        if len(entries) >= limit:
            oldest_ms = int(entries[0][0])
            retry_ms = max(1, window_ms - (now_ms - oldest_ms))
            self._zsets[key] = entries
            return [0, (retry_ms + 999) // 1000]

        entries.append((float(now_ms), member))
        self._zsets[key] = entries
        return [1, 0]


def test_password_hash_and_verify():
    hashed = hash_password("StrongPassword123!")

    assert hashed != "StrongPassword123!"
    assert hashed.startswith("$argon2")
    assert verify_password("StrongPassword123!", hashed) is True
    assert verify_password("WrongPassword123!", hashed) is False
    assert verify_password("StrongPassword123!", "not-a-valid-hash") is False


def test_password_hashing_rejects_short_password():
    with pytest.raises(ValueError, match="at least 12 characters"):
        hash_password("a" * 11)


def test_opaque_token_generation_and_hashing():
    raw_a = generate_opaque_token()
    raw_b = generate_opaque_token()

    assert raw_a != raw_b
    assert len(raw_a) >= 48
    assert hash_opaque_token(raw_a) == hash_opaque_token(raw_a)
    assert hash_opaque_token(raw_a) != raw_a
    assert len(hash_opaque_token(raw_a)) == 64


def test_jwt_create_and_strict_decode():
    settings = Settings(
        app_env="test",
        jwt_secret_key="test-secret-key-with-sufficient-length-32chars",
    )
    token = create_access_token(
        subject="user-123",
        is_platform_owner=False,
        settings=settings,
    )

    payload = decode_access_token(token, settings)
    assert payload.sub == "user-123"
    assert payload.is_platform_owner is False
    assert payload.typ == "access"
    assert payload.jti
    assert payload.exp - payload.iat == 600
    assert payload.iss == settings.jwt_issuer
    assert payload.aud == settings.jwt_audience


def test_jwt_rejects_expired_tampered_and_wrong_claims():
    settings = Settings(
        app_env="test",
        jwt_secret_key="test-secret-key-with-sufficient-length-32chars",
    )
    expired = create_access_token(
        subject="user-123",
        is_platform_owner=False,
        settings=settings,
        expires_delta=timedelta(minutes=-5),
    )
    with pytest.raises(TokenError):
        decode_access_token(expired, settings)

    wrong_audience = Settings(
        app_env="test",
        jwt_secret_key=settings.jwt_secret_key,
        jwt_audience="other-audience",
    )
    token_other_aud = create_access_token(
        subject="user-123",
        is_platform_owner=False,
        settings=wrong_audience,
    )
    with pytest.raises(TokenError):
        decode_access_token(token_other_aud, settings)

    wrong_typ = jwt.encode(
        {
            "sub": "user-123",
            "is_platform_owner": False,
            "typ": "refresh",
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "iat": 1700000000,
            "exp": 9999999999,
            "jti": "abc",
        },
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(TokenError, match="Invalid token type"):
        decode_access_token(wrong_typ, settings)


def test_production_settings_enforce_secret_and_redis_backend():
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(app_env="production", rate_limit_backend="redis")

    with pytest.raises(ValueError, match="RATE_LIMIT_BACKEND"):
        Settings(
            app_env="production",
            jwt_secret_key="a-very-strong-production-secret-key-over-32-chars",
            rate_limit_backend="memory",
        )

    with pytest.raises(ValueError, match="RATE_LIMIT_BACKEND"):
        Settings(
            app_env="staging",
            jwt_secret_key="a-very-strong-staging-secret-key-over-32-chars",
            rate_limit_backend="memory",
        )

    prod_settings = Settings(
        app_env="production",
        database_url="postgresql+psycopg://localhost/db",
        jwt_secret_key="a-very-strong-production-secret-key-over-32-chars",
        rate_limit_backend="redis",
    )
    assert prod_settings.app_env == "production"
    limiter = get_rate_limiter(prod_settings)
    assert isinstance(limiter, RedisSlidingWindowRateLimiter)


def test_redis_rate_limiter_shares_state_across_workers():
    shared_redis = _FakeRedisClient()
    worker_a = RedisSlidingWindowRateLimiter(shared_redis)
    worker_b = RedisSlidingWindowRateLimiter(shared_redis)

    worker_a.check("login:ip:198.51.100.10", limit=2, window_seconds=60)
    worker_b.check("login:ip:198.51.100.10", limit=2, window_seconds=60)

    with pytest.raises(RateLimitExceededError) as exc_info:
        worker_a.check("login:ip:198.51.100.10", limit=2, window_seconds=60)
    assert exc_info.value.retry_after >= 1


def test_redis_rate_limiter_raises_backend_error_on_connection_failure():
    from app.core.rate_limit import RateLimiterBackendError

    class _DownRedisClient:
        def eval(self, *_args: object) -> object:
            raise ConnectionError("redis unreachable")

    limiter = RedisSlidingWindowRateLimiter(_DownRedisClient())
    with pytest.raises(RateLimiterBackendError):
        limiter.check("login:ip:127.0.0.1", limit=5, window_seconds=60)


def test_trusted_proxy_ip_resolution_prevents_xff_spoofing():
    no_proxy_settings = Settings(app_env="test", trusted_proxy_cidrs=[])
    direct_req = SimpleNamespace(
        client=SimpleNamespace(host="198.51.100.20"),
        headers={"x-forwarded-for": "1.2.3.4"},
    )
    assert resolve_client_ip(direct_req, no_proxy_settings) == "198.51.100.20"

    trusted_settings = Settings(
        app_env="test",
        trusted_proxy_cidrs="10.0.0.0/8,172.16.0.0/12",
    )
    proxied_req = SimpleNamespace(
        client=SimpleNamespace(host="10.1.2.3"),
        headers={"x-forwarded-for": "9.9.9.9, 203.0.113.50, 172.16.0.5"},
    )
    assert resolve_client_ip(proxied_req, trusted_settings) == "203.0.113.50"

    untrusted_peer_req = SimpleNamespace(
        client=SimpleNamespace(host="198.51.100.99"),
        headers={"x-forwarded-for": "203.0.113.50"},
    )
    assert resolve_client_ip(untrusted_peer_req, trusted_settings) == "198.51.100.99"
