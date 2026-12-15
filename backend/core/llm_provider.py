# backend/core/llm_provider.py — Groq + Gemini + Ollama support
# Strategy: Groq for all planning/logic agents (fast, 30 RPM free)
#           Gemini for frontend agent only (quality UI code)
import asyncio, requests, time, os
from .config import MODEL_NAME, OLLAMA_URL, REQUEST_TIMEOUT, LLM_MAX_RETRIES, LLM_RETRY_DELAY
from .logger import logger
from .model_router import select_model
# NVIDIA NIM is the preferred primary provider. Existing providers remain fallbacks.
USE_NVIDIA_NIM = os.getenv("USE_NVIDIA_NIM", "true").strip().lower() == "true"
NVIDIA_NIM_API_KEY = os.getenv("NVIDIA_NIM_API_KEY", "").strip()
NVIDIA_NIM_MODEL = os.getenv("NVIDIA_NIM_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b").strip()
NVIDIA_NIM_URL = os.getenv("NVIDIA_NIM_URL", "https://integrate.api.nvidia.com/v1/chat/completions").strip()
NVIDIA_NIM_TIMEOUT = int(os.getenv("NVIDIA_NIM_TIMEOUT", "120"))
NVIDIA_NIM_TEMPERATURE = float(os.getenv("NVIDIA_NIM_TEMPERATURE", "1.0"))
NVIDIA_NIM_MAX_TOKENS = int(os.getenv("NVIDIA_NIM_MAX_TOKENS", "4096"))

USE_GROQ      = os.getenv("USE_GROQ", "false").lower() == "true"
GROQ_API_KEY  = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL    = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
GROQ_MAX_TOK  = int(os.getenv("GROQ_MAX_TOKENS", "4000"))
GROQ_TEMP     = float(os.getenv("GROQ_TEMPERATURE", "0.7"))
GROQ_URL      = "https://api.groq.com/openai/v1/chat/completions"

USE_ANTHROPIC     = os.getenv("USE_ANTHROPIC", "false").strip().lower() == "true"
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
ANTHROPIC_MODEL   = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5").strip()
ANTHROPIC_URL     = "https://api.anthropic.com/v1/messages"

USE_GEMINI        = os.getenv("USE_GEMINI", "false").strip().lower() == "true"
GEMINI_API_KEY    = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL      = os.getenv("GEMINI_MODEL", "gemini-1.5-flash").strip()
GEMINI_URL        = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"

import itertools
_groq_keys = [v for k, v in os.environ.items() if k.startswith("GROQ_API_KEY") and v.strip()]
if not _groq_keys and GROQ_API_KEY:
    _groq_keys = [GROQ_API_KEY]
if not _groq_keys:
    _groq_keys = [""]
key_iterator = itertools.cycle(_groq_keys)

_gemini_keys = [v for k, v in os.environ.items() if k.startswith("GEMINI_API_KEY") and v.strip()]
if not _gemini_keys and GEMINI_API_KEY:
    _gemini_keys = [GEMINI_API_KEY]
if not _gemini_keys:
    _gemini_keys = [""]
gemini_key_iterator = itertools.cycle(_gemini_keys)


class LLMProvider:
    def __init__(self):
        self.model       = MODEL_NAME
        self.url         = OLLAMA_URL
        self.timeout     = REQUEST_TIMEOUT
        self.max_retries = LLM_MAX_RETRIES
        self.retry_delay = LLM_RETRY_DELAY
        self.use_groq    = USE_GROQ
        self.use_anthropic = USE_ANTHROPIC
        self.use_gemini  = USE_GEMINI

        if USE_NVIDIA_NIM and NVIDIA_NIM_API_KEY:
            logger.info(f"LLM Provider | NVIDIA NIM primary | model={NVIDIA_NIM_MODEL}")
        elif USE_NVIDIA_NIM:
            logger.info("LLM Provider | NVIDIA NIM enabled but API key missing; configured fallback chain active")
        if self.use_anthropic:
            logger.info(f"LLM fallback | Anthropic | model={ANTHROPIC_MODEL}")
        if self.use_gemini:
            logger.info(f"LLM fallback | Gemini | model={GEMINI_MODEL}")
        if self.use_groq:
            logger.info(f"LLM fallback | Groq | model={GROQ_MODEL}")
        logger.info(f"LLM final fallback | Ollama | model={self.model}")

    def _generate_groq(self, prompt: str) -> str:
        attempt = 0
        while attempt <= self.max_retries:
            try:
                start = time.time()
                current_key = next(key_iterator)
                r = requests.post(
                    GROQ_URL,
                    headers={
                        "Authorization": f"Bearer {current_key}",
                        "Content-Type":  "application/json",
                    },
                    json={
                        "model":       GROQ_MODEL,
                        "messages":    [{"role": "user", "content": prompt}],
                        "max_tokens":  GROQ_MAX_TOK,
                        "temperature": GROQ_TEMP,
                    },
                    timeout=60,
                )
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"]
                logger.info(f"LLM ok | Groq | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return content
            except Exception as e:
                attempt += 1
                logger.warning(f"Groq error attempt {attempt}: {e}")
                if attempt <= self.max_retries:
                    delay = min(self.retry_delay * (2 ** (attempt - 1)), 10)
                    if hasattr(e, "response") and e.response is not None and e.response.status_code == 429:
                        delay = 10 # Cap backoff for 429 to 10s
                    time.sleep(delay)
        return ""

    def _generate_ollama(self, prompt: str) -> str:
        attempt = 0
        while attempt <= self.max_retries:
            try:
                start = time.time()
                r = requests.post(
                    self.url,
                    json={"model": self.model, "prompt": prompt, "stream": False},
                    timeout=self.timeout,
                )
                r.raise_for_status()
                logger.info(f"LLM ok | Ollama | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return r.json().get("response", "")
            except Exception as e:
                attempt += 1
                logger.warning(f"LLM error attempt {attempt}: {e}")
                if attempt <= self.max_retries:
                    time.sleep(self.retry_delay)
        return ""

    def _generate_anthropic(self, prompt: str) -> str:
        attempt = 0
        while attempt <= self.max_retries:
            try:
                start = time.time()
                r = requests.post(
                    ANTHROPIC_URL,
                    headers={
                        "x-api-key": ANTHROPIC_API_KEY,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": ANTHROPIC_MODEL,
                        "max_tokens": 8192,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                    timeout=120,
                )
                r.raise_for_status()
                content = r.json()["content"][0]["text"]
                logger.info(f"LLM ok | Anthropic | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return content
            except Exception as e:
                attempt += 1
                logger.warning(f"Anthropic error attempt {attempt}: {e}")
                if attempt <= self.max_retries:
                    delay = self.retry_delay * (2 ** (attempt - 1))
                    if hasattr(e, "response") and e.response is not None and e.response.status_code == 429:
                        delay = max(delay, 5)
                    time.sleep(delay)
        return ""

    def _generate_gemini(self, prompt: str) -> str:
        attempt = 0
        max_attempts = 2  # Reduced to prevent frontend timeouts
        while attempt <= max_attempts:
            current_gemini_key = next(gemini_key_iterator)
            try:
                start = time.time()
                r = requests.post(
                    GEMINI_URL,
                    headers={
                        "Authorization": f"Bearer {GEMINI_API_KEY}",
                        "Content-Type":  "application/json",
                    },
                    json={
                        "model":       GEMINI_MODEL,
                        "messages":    [{"role": "user", "content": prompt}],
                    },
                    timeout=120,
                )
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"]
                logger.info(f"LLM ok | Gemini | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return content
            except Exception as e:
                attempt += 1
                logger.warning(f"Gemini error attempt {attempt}: {e}")
                if attempt <= max_attempts:
                    if "429" in str(e):
                        logger.warning("Gemini Rate Limit (429) hit. Waiting 10 seconds...")
                        time.sleep(10)
                    else:
                        time.sleep(5)
        return ""

    def _request_nvidia_nim(self, messages: list) -> str:
        if not (USE_NVIDIA_NIM and NVIDIA_NIM_API_KEY):
            return ""
        for attempt in range(self.max_retries + 1):
            try:
                started = time.time()
                response = requests.post(
                    NVIDIA_NIM_URL,
                    headers={
                        "Authorization": f"Bearer {NVIDIA_NIM_API_KEY}",
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    json={
                        "model": NVIDIA_NIM_MODEL,
                        "messages": messages,
                        "temperature": GROQ_TEMP,
                        "max_tokens": GROQ_MAX_TOK,
                        "stream": False,
                    },
                    timeout=NVIDIA_NIM_TIMEOUT,
                )
                response.raise_for_status()
                result = response.json()["choices"][0]["message"]["content"]
                if not isinstance(result, str) or not result.strip():
                    raise ValueError("NVIDIA NIM returned an empty completion")
                logger.info(
                    f"LLM ok | NVIDIA NIM | model={NVIDIA_NIM_MODEL} | "
                    f"attempt={attempt + 1} | {round(time.time() - started, 2)}s"
                )
                return result
            except Exception as exc:
                logger.warning("NVIDIA NIM error attempt %s: %s", attempt + 1, exc)
                if attempt < self.max_retries:
                    time.sleep(min(self.retry_delay * (2 ** attempt), 10))
        return ""

    def _generate_sync(self, prompt: str, task_type: str = "general") -> str:
        route = select_model(prompt, task_type)
        logger.info("Model route | task_type=%s | preferred=%s | model=%s | reason=%s", task_type, route.provider, route.model, route.reason)
        providers = [route.provider] + [p for p in ("nvidia", "anthropic", "gemini", "groq", "ollama") if p != route.provider]
        for provider in providers:
            if provider == "nvidia" and USE_NVIDIA_NIM and NVIDIA_NIM_API_KEY:
                result = self._request_nvidia_nim([{"role": "user", "content": prompt}])
            elif provider == "anthropic" and self.use_anthropic and ANTHROPIC_API_KEY:
                result = self._generate_anthropic(prompt)
            elif provider == "gemini" and self.use_gemini and GEMINI_API_KEY:
                result = self._generate_gemini(prompt)
            elif provider == "groq" and self.use_groq and GROQ_API_KEY:
                result = self._generate_groq(prompt)
            elif provider == "ollama":
                result = self._generate_ollama(prompt)
            else:
                continue
            if result:
                logger.info("Model provider selected | provider=%s", provider)
                return result
            logger.warning("Model provider failed | provider=%s | trying next configured provider", provider)
        return ""

    def generate(self, prompt: str) -> str:
        return self._generate_sync(prompt)

    async def agenerate(self, prompt: str) -> str:
        return await asyncio.to_thread(self._generate_sync, prompt)

    def _chat_groq(self, messages: list) -> str:
        attempt = 0
        while attempt <= self.max_retries:
            try:
                start = time.time()
                current_key = next(key_iterator)
                r = requests.post(
                    GROQ_URL,
                    headers={
                        "Authorization": f"Bearer {current_key}",
                        "Content-Type":  "application/json",
                    },
                    json={
                        "model":       GROQ_MODEL,
                        "messages":    messages,
                        "max_tokens":  GROQ_MAX_TOK,
                        "temperature": GROQ_TEMP,
                    },
                    timeout=60,
                )
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"]
                logger.info(f"LLM ok | Groq Chat | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return content
            except Exception as e:
                attempt += 1
                logger.warning(f"Groq Chat error attempt {attempt}: {e}")
                if attempt <= self.max_retries:
                    delay = min(self.retry_delay * (2 ** (attempt - 1)), 10)
                    if hasattr(e, "response") and e.response is not None and e.response.status_code == 429:
                        delay = 10 # Cap backoff for 429 to 10s
                    time.sleep(delay)
        return ""

    def _chat_ollama(self, messages: list) -> str:
        chat_url = self.url.replace("/api/generate", "/api/chat")
        attempt = 0
        while attempt <= self.max_retries:
            try:
                start = time.time()
                r = requests.post(
                    chat_url,
                    json={"model": self.model, "messages": messages, "stream": False},
                    timeout=self.timeout,
                )
                r.raise_for_status()
                logger.info(f"LLM ok | Ollama Chat | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return r.json().get("message", {}).get("content", "")
            except Exception as e:
                attempt += 1
                logger.warning(f"Ollama Chat error attempt {attempt}: {e}")
                if attempt <= self.max_retries:
                    time.sleep(self.retry_delay)
        return ""

    def _chat_anthropic(self, messages: list) -> str:
        # Anthropic doesn't support 'system' messages in the messages array the same way,
        # it requires a separate 'system' parameter. We must extract it.
        system_text = ""
        anthropic_msgs = []
        for m in messages:
            if m["role"] == "system":
                system_text += m["content"] + "\n"
            else:
                anthropic_msgs.append({"role": m["role"], "content": m["content"]})
                
        attempt = 0
        while attempt <= self.max_retries:
            try:
                start = time.time()
                payload = {
                    "model": ANTHROPIC_MODEL,
                    "max_tokens": 8192,
                    "messages": anthropic_msgs,
                }
                if system_text:
                    payload["system"] = system_text.strip()
                    
                r = requests.post(
                    ANTHROPIC_URL,
                    headers={
                        "x-api-key": ANTHROPIC_API_KEY,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json=payload,
                    timeout=120,
                )
                r.raise_for_status()
                content = r.json()["content"][0]["text"]
                logger.info(f"LLM ok | Anthropic Chat | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return content
            except Exception as e:
                attempt += 1
                logger.warning(f"Anthropic Chat error attempt {attempt}: {e}")
                if attempt <= self.max_retries:
                    delay = self.retry_delay * (2 ** (attempt - 1))
                    if hasattr(e, "response") and e.response is not None and e.response.status_code == 429:
                        delay = max(delay, 5)
                    time.sleep(delay)
        return ""

    def _chat_gemini(self, messages: list) -> str:
        attempt = 0
        max_attempts = 2
        while attempt <= max_attempts:
            try:
                start = time.time()
                r = requests.post(
                    GEMINI_URL,
                    headers={
                        "Authorization": f"Bearer {GEMINI_API_KEY}",
                        "Content-Type":  "application/json",
                    },
                    json={
                        "model":       GEMINI_MODEL,
                        "messages":    messages,
                    },
                    timeout=120,
                )
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"]
                logger.info(f"LLM chat ok | Gemini | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return content
            except Exception as e:
                attempt += 1
                logger.warning(f"Gemini chat error attempt {attempt}: {e}")
                if attempt <= max_attempts:
                    if "429" in str(e):
                        logger.warning("Gemini Rate Limit (429) hit. Waiting 10 seconds...")
                        time.sleep(10)
                    else:
                        time.sleep(5)
        return ""

    def _chat_sync(self, messages: list, task_type: str = "general") -> str:
        task_text = "\\n".join(str(m.get("content", "")) for m in messages if isinstance(m, dict))
        route = select_model(task_text, task_type)
        logger.info("Model route | task_type=%s | preferred=%s | model=%s | reason=%s", task_type, route.provider, route.model, route.reason)
        providers = [route.provider] + [p for p in ("nvidia", "anthropic", "gemini", "groq", "ollama") if p != route.provider]
        for provider in providers:
            if provider == "nvidia" and USE_NVIDIA_NIM and NVIDIA_NIM_API_KEY:
                result = self._request_nvidia_nim(messages)
            elif provider == "anthropic" and self.use_anthropic and ANTHROPIC_API_KEY:
                result = self._chat_anthropic(messages)
            elif provider == "gemini" and self.use_gemini and GEMINI_API_KEY:
                result = self._chat_gemini(messages)
            elif provider == "groq" and self.use_groq and GROQ_API_KEY:
                result = self._chat_groq(messages)
            elif provider == "ollama":
                result = self._chat_ollama(messages)
            else:
                continue
            if result:
                logger.info("Model provider selected | provider=%s", provider)
                return result
            logger.warning("Model provider failed | provider=%s | trying next configured provider", provider)
        return ""

    async def achat(self, messages: list) -> str:
        return await asyncio.to_thread(self._chat_sync, messages)


# ─────────────────────────────────────────────────────────────────────────────
# Dedicated Gemini provider — ALWAYS uses Gemini regardless of env flags.
# Used by frontend_agent.py only (for quality React/UI code generation).
# All other agents use the main `llm` instance (Groq — fast, 30 RPM free tier).
# ─────────────────────────────────────────────────────────────────────────────
class GeminiLLMProvider:
    """Always uses Gemini API. Used exclusively by the frontend agent."""

    def _generate(self, prompt: str) -> str:
        attempt = 0
        max_attempts = 2
        while attempt <= max_attempts:
            current_gemini_key = next(gemini_key_iterator)
            try:
                start = time.time()
                r = requests.post(
                    GEMINI_URL,
                    headers={
                        "Authorization": f"Bearer {current_gemini_key}",
                        "Content-Type":  "application/json",
                    },
                    json={
                        "model":    GEMINI_MODEL,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                    timeout=120,
                )
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"]
                logger.info(f"LLM ok | Gemini-Frontend | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return content
            except Exception as e:
                attempt += 1
                logger.warning(f"Gemini-Frontend error attempt {attempt}: {e}")
                if attempt <= max_attempts:
                    if "429" in str(e):
                        logger.warning("Gemini rate limit hit — waiting 10s before retry...")
                        time.sleep(10)
                    else:
                        time.sleep(5)
        return ""

    def _chat(self, messages: list) -> str:
        attempt = 0
        max_attempts = 2
        while attempt <= max_attempts:
            current_gemini_key = next(gemini_key_iterator)
            try:
                start = time.time()
                r = requests.post(
                    GEMINI_URL,
                    headers={
                        "Authorization": f"Bearer {current_gemini_key}",
                        "Content-Type":  "application/json",
                    },
                    json={
                        "model":    GEMINI_MODEL,
                        "messages": messages,
                    },
                    timeout=120,
                )
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"]
                logger.info(f"LLM chat ok | Gemini-Frontend | attempt={attempt+1} | {round(time.time()-start,2)}s")
                return content
            except Exception as e:
                attempt += 1
                logger.warning(f"Gemini-Frontend chat error attempt {attempt}: {e}")
                if attempt <= max_attempts:
                    if "429" in str(e):
                        logger.warning("Gemini rate limit hit — waiting 10s before retry...")
                        time.sleep(10)
                    else:
                        time.sleep(5)
        return ""

    def generate(self, prompt: str) -> str:
        return self._generate(prompt)

    async def agenerate(self, prompt: str) -> str:
        return await asyncio.to_thread(self._generate, prompt)

    async def achat(self, messages: list) -> str:
        return await asyncio.to_thread(self._chat, messages)


# ─── Singletons ───────────────────────────────────────────────────────────────
# llm        → used by all agents (Gemini — high limits)
# llm_gemini → used by frontend agent only (Gemini — quality UI)
# ──────────────────────────────────────────────────────────────────────────────

llm        = LLMProvider()
llm_gemini = GeminiLLMProvider() if (USE_GEMINI and GEMINI_API_KEY) else llm