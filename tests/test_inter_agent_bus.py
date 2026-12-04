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


def test_frontend_receives_architecture_and_backend_contracts():
    bus = InterAgentBus()
    bus.deposit("architecture", "Use a modular layered architecture")
    bus.deposit("backend", "Expose GET /api/v1/products")

    context = bus.get_context_for("frontend")

    assert "ARCHITECTURE context" in context
    assert "BACKEND context" in context
    assert "GET /api/v1/products" in context


def test_presentation_agent_receives_selected_department_summaries():
    bus = InterAgentBus()
    bus.deposit("backend", "Backend API contract")
    bus.deposit("frontend", "Frontend component summary")

    context = bus.get_context_for("presentation")

    assert "BACKEND context" in context
    assert "FRONTEND context" in context
