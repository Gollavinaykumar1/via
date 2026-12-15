"""Task-aware model selection for VIA.

Routing is deterministic and configurable: critical reasoning tasks prefer Claude;
routine implementation tasks prefer NVIDIA NIM. Provider availability and fallback
are handled by LLMProvider, not by this policy module.
"""
import os
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelRoute:
    provider: str
    model: str
    reason: str


CLAUDE_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5").strip()
NIM_MODEL = os.getenv(
    "NVIDIA_NIM_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"
).strip()
DEFAULT_PROVIDER = os.getenv("VIA_DEFAULT_PROVIDER", "nvidia").strip().lower()
ROUTING_MODE = os.getenv("VIA_MODEL_ROUTING_MODE", "auto").strip().lower()

CLAUDE_TASK_TYPES = {
    "ceo", "reasoning", "architecture", "security_review", "complex_debug",
    "code_review", "final_review",
}
NIM_TASK_TYPES = {
    "frontend", "backend", "database", "implementation", "code_generation",
    "routine_debug", "documentation", "classification",
}
HIGH_RISK_TERMS = re.compile(
    r"\\b(security|threat model|architecture|root cause|race condition|"
    r"data loss|tenant isolation|authentication|authorization|critical review)\\b",
    re.IGNORECASE,
)
COMPLEX_TERMS = re.compile(
    r"\\b(multi[- ]agent|distributed|concurrency|migration|production incident|"
    r"system design|refactor|performance bottleneck)\\b",
    re.IGNORECASE,
)


def select_model(task: str, task_type: str = "general") -> ModelRoute:
    """Select preferred provider; this does not imply credentials are configured."""
    kind = (task_type or "general").strip().lower()
    if ROUTING_MODE == "nvidia":
        return ModelRoute("nvidia", NIM_MODEL, "routing mode forces NVIDIA NIM")
    if ROUTING_MODE == "claude":
        return ModelRoute("anthropic", CLAUDE_MODEL, "routing mode forces Claude")
    if kind in CLAUDE_TASK_TYPES:
        return ModelRoute("anthropic", CLAUDE_MODEL, f"{kind} requires deeper review")
    if kind in NIM_TASK_TYPES:
        return ModelRoute("nvidia", NIM_MODEL, f"{kind} is a routine execution task")
    text = task or ""
    if HIGH_RISK_TERMS.search(text) or COMPLEX_TERMS.search(text) or len(text) > 12000:
        return ModelRoute("anthropic", CLAUDE_MODEL, "high-risk or complex task")
    if DEFAULT_PROVIDER == "anthropic":
        return ModelRoute("anthropic", CLAUDE_MODEL, "configured default provider")
    return ModelRoute("nvidia", NIM_MODEL, "default execution route")
