import re


def detect_external_actions(message: str) -> dict:
    """
    Detect explicit external publishing/deployment instructions.

    A generic build request is not permission to create a remote repository or
    deploy infrastructure. Render deployment is only selected when Render is
    named explicitly; other providers must not be silently mapped to Render.
    """
    text = (message or "").strip().lower()

    push_to_github = bool(
        re.search(
            r"\b(?:push|publish)\b.{0,50}\bgithub\b|"
            r"\bcreate\b.{0,30}\bgithub\s+repo(?:sitory)?\b",
            text,
        )
    )
    deploy_requested = bool(
        re.search(r"\bdeploy\b|\bgo\s+live\b|\bput\s+(?:it|this)\s+live\b|"
                  r"\bmake\s+(?:it|this)\s+live\b|\bpublish\b.{0,30}\b(?:online|live)\b|"
                  r"\blaunch\s+(?:(?:my|our|the|a)\s+)?(?:app|website|site|application)\b",
                  text)
    )
    deploy_to_render = bool(
        re.search(r"\bdeploy\b.{0,40}\b(?:to|on)\s+render\b", text)
        or re.search(r"\brender\b.{0,30}\bdeploy\b", text)
    )

    return {
        "push_to_github": push_to_github or deploy_to_render,
        "deploy_to_render": deploy_to_render,
        "deployment_requested": deploy_requested,
    }
