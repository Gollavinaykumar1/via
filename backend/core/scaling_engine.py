# backend/core/scaling_engine.py
from .config import VALID_DEPARTMENTS, COMPLEX_TASK_THRESHOLD
from .logger import logger

# Retained as a compatibility constant for callers that need a basic build team.
CORE_BUILD_DEPARTMENTS = ["backend", "frontend"]


def analyze_complexity(task):
    wc = len(task.split())
    hits = sum(
        1 for s in [
            "enterprise", "large scale", "distributed", "microservices",
            "high availability", "real-time", "millions", "global",
            "compliance", "regulated", "mission critical", "fault tolerant",
            "zero downtime", "multi-region",
        ]
        if s in task.lower()
    )
    return (
        "complex" if wc > COMPLEX_TASK_THRESHOLD or hits >= 3
        else "moderate" if wc > 30 or hits >= 1
        else "simple"
    )


def autonomous_scale(task, ceo_departments):
    """
    Validate the CEO's department selection without silently replacing it.

    Unknown department names are discarded, duplicates are removed, and a
    backend fallback is used only when no valid department remains. This
    preserves the CEO's task-specific delegation for build and analysis flows.
    """
    selected = []
    seen = set()

    if isinstance(ceo_departments, (list, tuple, set)):
        for department in ceo_departments:
            if not isinstance(department, str):
                continue
            normalized = department.strip().lower()
            if normalized in VALID_DEPARTMENTS and normalized not in seen:
                selected.append(normalized)
                seen.add(normalized)

    if not selected:
        selected = ["backend"]
        reason = "No valid CEO departments were supplied; using backend as the safe fallback."
    else:
        reason = f"Using CEO-selected departments after validation: {', '.join(selected)}."

    logger.info(f"Scaling: {reason}")
    return selected, False, reason
