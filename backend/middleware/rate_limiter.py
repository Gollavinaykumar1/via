# Distributed sliding-window request limiter backed by Redis.
import asyncio
import time
from collections import defaultdict
from fastapi import Request, status
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from redis.exceptions import RedisError

from backend.core.config import APP_ENV, RATE_LIMIT_PER_MINUTE, REDIS_URL
from backend.core.logger import logger

_SKIP_PATHS = {
    "/", "/docs", "/openapi.json", "/redoc", "/health",
    "/via-chat.css", "/api/info", "/login_bg.png", "/login_bg.jpg",
    "/company_logo.png", "/company_logo.jpg", "/favicon.ico",
}
_local_windows = defaultdict(list)
_redis: Redis | None = None
_redis_lock = asyncio.Lock()

# Atomic sliding-window operation: prune, count, add, and set expiry.
_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
redis.call('ZREMRANGEBYSCORE', key, 0, now - window_ms)
local count = redis.call('ZCARD', key)
if count >= limit then
  return {0, count}
end
redis.call('ZADD', key, now, ARGV[4])
redis.call('PEXPIRE', key, window_ms)
return {1, count + 1}
"""


async def _get_redis() -> Redis:
    global _redis
    if _redis is None:
        async with _redis_lock:
            if _redis is None:
                _redis = Redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=2, socket_timeout=2)
    return _redis


async def _allow_request(identity: str) -> bool:
    now_ms = int(time.time() * 1000)
    key = f"via:rate-limit:{identity}"
    try:
        client = await _get_redis()
        result = await client.eval(
            _SLIDING_WINDOW_LUA, 1, key, now_ms, 60_000,
            RATE_LIMIT_PER_MINUTE, f"{now_ms}:{time.time_ns()}",
        )
        return bool(int(result[0]))
    except (RedisError, OSError, TimeoutError) as exc:
        if APP_ENV.lower() == "production":
            logger.error("Distributed rate limiter unavailable; rejecting request.")
            raise
        # Development-only fallback; never claim this is distributed.
        logger.warning("Redis rate limiter unavailable in development; using process-local fallback.")
        now = time.time()
        window = [stamp for stamp in _local_windows[identity] if now - stamp < 60]
        if len(window) >= RATE_LIMIT_PER_MINUTE:
            _local_windows[identity] = window
            return False
        window.append(now)
        _local_windows[identity] = window
        return True


async def rate_limit_middleware(request: Request, call_next):
    if request.url.path in _SKIP_PATHS or request.url.path.startswith("/ws"):
        return await call_next(request)

    # Use the transport peer address. Do not trust arbitrary X-Forwarded-For
    # unless a trusted-proxy middleware has validated it.
    identity = request.client.host if request.client else "unknown"
    try:
        allowed = await _allow_request(identity)
    except (RedisError, OSError, TimeoutError):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Rate limiting service temporarily unavailable."},
            headers={"Retry-After": "5"},
        )

    if not allowed:
        logger.warning("Rate limit exceeded.")
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": f"Rate limit exceeded. Max {RATE_LIMIT_PER_MINUTE} req/min."},
            headers={"Retry-After": "60"},
        )
    return await call_next(request)
