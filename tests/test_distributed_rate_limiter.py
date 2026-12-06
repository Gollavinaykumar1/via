import pytest
from redis.exceptions import RedisError
from backend.middleware import rate_limiter

class FakeRedis:
    def __init__(self, result): self.result, self.calls = result, []
    async def eval(self, *args):
        self.calls.append(args)
        return self.result

@pytest.mark.asyncio
async def test_rate_limit_uses_atomic_redis_script(monkeypatch):
    fake = FakeRedis([1, 4])
    async def get_redis(): return fake
    monkeypatch.setattr(rate_limiter, "_get_redis", get_redis)
    assert await rate_limiter._allow_request("203.0.113.10") is True
    assert fake.calls[0][0] == rate_limiter._SLIDING_WINDOW_LUA

@pytest.mark.asyncio
async def test_rate_limit_rejects_when_redis_reports_limit_reached(monkeypatch):
    fake = FakeRedis([0, 20])
    async def get_redis(): return fake
    monkeypatch.setattr(rate_limiter, "_get_redis", get_redis)
    assert await rate_limiter._allow_request("203.0.113.11") is False

@pytest.mark.asyncio
async def test_production_does_not_fall_back_to_process_local_limiter(monkeypatch):
    class BrokenRedis:
        async def eval(self, *args): raise RedisError("redis unavailable")
    async def get_redis(): return BrokenRedis()
    monkeypatch.setattr(rate_limiter, "_get_redis", get_redis)
    monkeypatch.setattr(rate_limiter, "APP_ENV", "production")
    with pytest.raises(RedisError):
        await rate_limiter._allow_request("203.0.113.12")
