from backend.core.inter_agent_bus import InterAgentBus


def test_architecture_is_an_upstream_producer():
    bus = InterAgentBus()

    assert bus.get_context_for("architecture") == ""


def test_backend_receives_architecture_design_context():
    bus = InterAgentBus()
    bus.deposit("architecture", "Use modular services with clear boundaries")

    context = bus.get_context_for("backend")

    assert "ARCHITECTURE context" in context
    assert "modular services" in context


def test_security_receives_backend_context():
    bus = InterAgentBus()
    bus.deposit("backend", "JWT authentication and versioned API")

    context = bus.get_context_for("security")

    assert "BACKEND context" in context
    assert "JWT authentication" in context
