from backend.core.scaling_engine import autonomous_scale


def test_autonomous_scale_preserves_valid_ceo_department_selection():
    departments, scaled, reason = autonomous_scale(
        "Review authentication and deployment risks",
        ["security", "devops"],
    )

    assert departments == ["security", "devops"]
    assert scaled is False
    assert "security, devops" in reason


def test_autonomous_scale_removes_invalid_and_duplicate_departments():
    departments, _, _ = autonomous_scale(
        "Build a web application",
        ["backend", "UNKNOWN", "backend", "frontend"],
    )

    assert departments == ["backend", "frontend"]


def test_autonomous_scale_uses_backend_fallback_when_selection_is_invalid():
    departments, _, reason = autonomous_scale(
        "Analyze this task",
        ["not-a-department", None],
    )

    assert departments == ["backend"]
    assert "fallback" in reason


def test_autonomous_scale_handles_missing_selection():
    departments, _, _ = autonomous_scale("Analyze this task", None)

    assert departments == ["backend"]
