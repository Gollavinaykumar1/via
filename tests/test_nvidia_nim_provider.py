import pytest

from backend.core import llm_provider


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._payload


def test_nvidia_nim_request_uses_openai_compatible_chat_payload(monkeypatch):
    captured = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse({
            "choices": [{"message": {"content": "NIM response"}}]
        })

    monkeypatch.setattr(llm_provider.requests, "post", fake_post)
    monkeypatch.setattr(llm_provider, "USE_NVIDIA_NIM", True)
    monkeypatch.setattr(llm_provider, "NVIDIA_NIM_API_KEY", "test-key")
    monkeypatch.setattr(llm_provider, "NVIDIA_NIM_MODEL", "test/model")
    provider = llm_provider.LLMProvider()

    result = provider._request_nvidia_nim([
        {"role": "system", "content": "Be precise"},
        {"role": "user", "content": "Hello"},
    ])

    assert result == "NIM response"
    assert captured["url"] == llm_provider.NVIDIA_NIM_URL
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["json"]["model"] == "test/model"
    assert captured["json"]["messages"][0]["role"] == "system"


def test_nvidia_nim_is_attempted_before_claude_gemini_and_groq(monkeypatch):
    calls = []
    provider = llm_provider.LLMProvider()
    monkeypatch.setattr(llm_provider, "USE_NVIDIA_NIM", True)
    monkeypatch.setattr(llm_provider, "NVIDIA_NIM_API_KEY", "test-key")
    monkeypatch.setattr(provider, "_request_nvidia_nim", lambda messages: calls.append("nim") or "primary")
    monkeypatch.setattr(provider, "_generate_anthropic", lambda prompt: calls.append("claude") or "claude")
    monkeypatch.setattr(provider, "_generate_gemini", lambda prompt: calls.append("gemini") or "gemini")
    monkeypatch.setattr(provider, "_generate_groq", lambda prompt: calls.append("groq") or "groq")

    assert provider._generate_sync("test") == "primary"
    assert calls == ["nim"]


def test_failed_nvidia_nim_falls_back_to_configured_provider(monkeypatch):
    calls = []
    provider = llm_provider.LLMProvider()
    provider.use_anthropic = True
    monkeypatch.setattr(llm_provider, "USE_NVIDIA_NIM", True)
    monkeypatch.setattr(llm_provider, "NVIDIA_NIM_API_KEY", "test-key")
    monkeypatch.setattr(provider, "_request_nvidia_nim", lambda messages: calls.append("nim") or "")
    monkeypatch.setattr(provider, "_generate_anthropic", lambda prompt: calls.append("claude") or "fallback")

    assert provider._generate_sync("test") == "fallback"
    assert calls == ["nim", "claude"]


def test_nvidia_nim_is_skipped_without_api_key(monkeypatch):
    provider = llm_provider.LLMProvider()
    monkeypatch.setattr(llm_provider, "USE_NVIDIA_NIM", True)
    monkeypatch.setattr(llm_provider, "NVIDIA_NIM_API_KEY", "")
    monkeypatch.setattr(provider, "_request_nvidia_nim", lambda messages: pytest.fail("NIM should be skipped"))
    monkeypatch.setattr(provider, "_generate_ollama", lambda prompt: "local fallback")

    assert provider._generate_sync("test") == "local fallback"
