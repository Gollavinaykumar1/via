from backend.core.model_router import select_model


def test_ceo_tasks_route_to_claude():
    route = select_model("Plan the application", task_type="ceo")
    assert route.provider == "anthropic"
    assert route.model == "claude-opus-5-5"


def test_frontend_generation_routes_to_nvidia():
    route = select_model("Build a React UI", task_type="frontend")
    assert route.provider == "nvidia"
    assert route.model == "nvidia/nemotron-3.5-lightning-30b-a3b"


def test_high_risk_general_task_routes_to_claude():
    route = select_model("Review tenant isolation and authorization risks")
    assert route.provider == "anthropic"


def test_normal_general_task_uses_nvidia_default():
    route = select_model("Summarize the project status")
    assert route.provider == "nvidia"


def test_routing_mode_can_force_a_provider(monkeypatch):
    from backend.core import model_router
    monkeypatch.setattr(model_router, "ROUTING_MODE", "nvidia")
    assert model_router.select_model("Security review", "security_review").provider == "nvidia"
