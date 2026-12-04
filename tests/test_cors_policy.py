from backend.core.cors_policy import resolve_cors_origins


def test_explicit_origins_are_trimmed_deduplicated_and_normalized():
    origins = resolve_cors_origins(
        " https://app.example.com/ ,https://admin.example.com,https://app.example.com ",
        "production",
    )

    assert origins == [
        "https://app.example.com",
        "https://admin.example.com",
    ]


def test_development_uses_local_frontend_origins_when_unconfigured():
    origins = resolve_cors_origins("", "development")

    assert "http://localhost:5173" in origins
    assert "http://localhost:5174" in origins


def test_production_defaults_to_same_origin_only():
    assert resolve_cors_origins("", "production") == []


def test_unknown_environment_does_not_enable_localhost_origins():
    assert resolve_cors_origins("", "staging") == []


def test_wildcard_origin_is_rejected_when_credentials_are_enabled():
    import pytest

    with pytest.raises(ValueError, match="Wildcard CORS origins"):
        resolve_cors_origins("*", "production")


def test_malformed_origin_is_rejected():
    import pytest

    with pytest.raises(ValueError, match="Invalid CORS origin"):
        resolve_cors_origins("https://example.com/path", "production")
