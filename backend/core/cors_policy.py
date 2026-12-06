from urllib.parse import urlparse


def resolve_cors_origins(configured_origins: str, app_env: str) -> list[str]:
    """Resolve explicit CORS origins; never use a wildcard with credentials."""
    origins = []
    for value in (configured_origins or "").split(","):
        origin = value.strip().rstrip("/")
        if not origin:
            continue
        if origin == "*":
            raise ValueError("Wildcard CORS origins are not allowed when credentials are enabled.")
        parsed = urlparse(origin)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError(f"Invalid CORS origin: {origin}")
        if origin not in origins:
            origins.append(origin)

    if origins:
        return origins

    if (app_env or "").strip().lower() in {"development", "dev", "test"}:
        return [
            "http://localhost:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:5174",
        ]

    # Same-origin requests do not require CORS. Production cross-origin
    # clients must be explicitly listed in CORS_ALLOWED_ORIGINS.
    return []
