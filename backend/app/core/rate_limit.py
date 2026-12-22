import math
import time
from collections import deque
from ipaddress import (
    IPv4Address,
    IPv4Network,
    IPv6Address,
    IPv6Network,
    ip_address,
    ip_network,
)
from threading import Lock
from typing import Protocol
from uuid import uuid4

from fastapi import Request

from app.core.config import Settings

IPAddress = IPv4Address | IPv6Address
IPNetwork = IPv4Network | IPv6Network

_REDIS_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]

local cutoff = now_ms - window_ms
redis.call('ZREMRANGEBYSCORE', key, '-inf', cutoff)
local count = redis.call('ZCARD', key)
if count >= limit then
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local oldest_ms = tonumber(oldest[2]) or now_ms
    local retry_ms = math.max(1, window_ms - (now_ms - oldest_ms))
    return {0, math.ceil(retry_ms / 1000)}
end

redis.call('ZADD', key, now_ms, member)
redis.call('PEXPIRE', key, window_ms)
return {1, 0}
"""


class RateLimiterBackendError(Exception):
    """Raised when the backing rate-limiter store is unavailable."""


class RateLimitExceededError(Exception):
    """Raised when a caller exceeds the configured request rate limit."""

    def __init__(self, retry_after: int) -> None:
        self.retry_after = max(1, retry_after)
        super().__init__(f"Too many requests. Try again in {self.retry_after} seconds.")


class RateLimiter(Protocol):
    """Abstract rate-limiter interface for local and distributed backends."""

    def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        """Record an attempt for `key` or raise RateLimitExceededError."""
        ...

    def reset(self) -> None:
        """Clear rate-limit state (primarily for tests)."""
        ...


class RedisClientProtocol(Protocol):
    """Minimal Redis command contract required by RedisSlidingWindowRateLimiter."""

    def eval(self, script: str, numkeys: int, *keys_and_args: object) -> object: ...


class InMemorySlidingWindowRateLimiter:
    """Thread-safe single-process sliding-window rate limiter for dev and tests."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = {}
        self._lock = Lock()

    def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        """Record an attempt for `key` or raise if `limit` is exceeded."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = math.ceil(window_seconds - (now - bucket[0]))
                raise RateLimitExceededError(retry_after=retry_after)
            bucket.append(now)

    def reset(self) -> None:
        """Clear all tracked rate-limit buckets."""
        with self._lock:
            self._buckets.clear()


class RedisSlidingWindowRateLimiter:
    """Distributed Redis-backed sliding-window rate limiter for multi-worker APIs."""

    def __init__(
        self,
        client: RedisClientProtocol,
        *,
        key_prefix: str = "autoflow:ratelimit:",
    ) -> None:
        self._client = client
        self._key_prefix = key_prefix

    def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        """Atomically evaluate and record an attempt in Redis."""
        now_ms = int(time.time() * 1000)
        window_ms = window_seconds * 1000
        member = f"{now_ms}:{uuid4().hex}"
        try:
            result = self._client.eval(
                _REDIS_SLIDING_WINDOW_LUA,
                1,
                f"{self._key_prefix}{key}",
                now_ms,
                window_ms,
                limit,
                member,
            )
        except Exception as exc:
            raise RateLimiterBackendError(
                "Rate limiter store is temporarily unavailable."
            ) from exc
        allowed, retry_after = int(result[0]), int(result[1])  # type: ignore[index]
        if allowed != 1:
            raise RateLimitExceededError(retry_after=retry_after)

    def reset(self) -> None:
        """No-op for shared Redis limiter to avoid flushing production keys."""


def _parse_ip(raw_value: str | None) -> IPAddress | None:
    if not raw_value:
        return None
    try:
        return ip_address(raw_value.strip())
    except ValueError:
        return None


def _is_trusted_proxy(addr: IPAddress, trusted_networks: list[IPNetwork]) -> bool:
    return any(addr in network for network in trusted_networks)


def resolve_client_ip(request: Request, settings: Settings) -> str:
    """Resolve client IP, trusting X-Forwarded-For only from configured proxies."""
    peer_raw = request.client.host if request.client else None
    peer_ip = _parse_ip(peer_raw)
    if peer_ip is None:
        return peer_raw or "unknown"

    trusted_networks = [
        ip_network(cidr, strict=False) for cidr in settings.trusted_proxy_cidrs
    ]
    if not trusted_networks or not _is_trusted_proxy(peer_ip, trusted_networks):
        return str(peer_ip)

    forwarded_for = request.headers.get("x-forwarded-for")
    if not forwarded_for:
        return str(peer_ip)

    hops = [part.strip() for part in forwarded_for.split(",") if part.strip()]
    # Walk right-to-left so spoofed leftmost entries cannot bypass trusted proxies.
    for hop in reversed(hops):
        hop_ip = _parse_ip(hop)
        if hop_ip is None:
            return str(peer_ip)
        if not _is_trusted_proxy(hop_ip, trusted_networks):
            return str(hop_ip)

    return str(peer_ip)


_default_memory_limiter = InMemorySlidingWindowRateLimiter()
_redis_limiters: dict[str, RedisSlidingWindowRateLimiter] = {}


def get_rate_limiter(settings: Settings) -> RateLimiter:
    """Return the configured rate limiter backend."""
    if settings.rate_limit_backend == "memory":
        return _default_memory_limiter

    cached = _redis_limiters.get(settings.redis_url)
    if cached is not None:
        return cached

    try:
        import redis  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "RATE_LIMIT_BACKEND='redis' requires the 'redis' package to be installed."
        ) from exc

    client = redis.Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=2.0,
        socket_timeout=2.0,
    )
    limiter = RedisSlidingWindowRateLimiter(client)
    _redis_limiters[settings.redis_url] = limiter
    return limiter


auth_rate_limiter = _default_memory_limiter
