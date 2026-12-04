import pytest

from backend.agents import agent_executor


@pytest.mark.asyncio
async def test_execute_agents_injects_agent_specific_memory(monkeypatch):
    captured = {}

    async def fake_agent(**kwargs):
        captured.update(kwargs)
        return {"summary": "Completed backend design"}

    async def fake_get_agent_memory(agent, limit):
        assert agent == "backend"
        assert limit >= 1
        return [{
            "task": "Earlier API design",
            "output_summary": "Used versioned REST endpoints",
            "confidence": 0.8,
        }]

    async def no_sleep(_seconds):
        return None

    monkeypatch.setitem(agent_executor.AGENT_REGISTRY, "backend", fake_agent)
    monkeypatch.setattr(agent_executor, "get_agent_memory", fake_get_agent_memory)
    monkeypatch.setattr(agent_executor.asyncio, "sleep", no_sleep)

    results = await agent_executor.execute_agents(
        ["backend"],
        "Design a backend API",
        ceo_strategy="Prefer maintainable interfaces",
    )

    assert results["backend"]["status"] == "success"
    assert results["backend"]["memory_records_injected"] == 1
    assert "Earlier API design" in captured["inter_context"]
    assert "versioned REST endpoints" in captured["inter_context"]
    assert "UNTRUSTED REFERENCE DATA" in captured["inter_context"]


@pytest.mark.asyncio
async def test_execute_agents_reports_zero_when_no_memory_exists(monkeypatch):
    async def fake_agent(**kwargs):
        return {"summary": "Fresh work"}

    async def fake_get_agent_memory(_agent, _limit):
        return []

    async def no_sleep(_seconds):
        return None

    monkeypatch.setitem(agent_executor.AGENT_REGISTRY, "backend", fake_agent)
    monkeypatch.setattr(agent_executor, "get_agent_memory", fake_get_agent_memory)
    monkeypatch.setattr(agent_executor.asyncio, "sleep", no_sleep)

    results = await agent_executor.execute_agents(
        ["backend"],
        "Design a new backend API",
    )

    assert results["backend"]["status"] == "success"
    assert results["backend"]["memory_records_injected"] == 0
