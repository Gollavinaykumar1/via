"""Docker-backed execution boundary for generated-project checks.

The runner fails closed when Docker is unavailable. Generated source is mounted
read-only, networking is disabled, and the container receives strict resource
and privilege limits. The image must already exist locally (no implicit pull).
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Sequence

DEFAULT_IMAGE = os.getenv("VIA_SANDBOX_IMAGE", "python:3.11-slim")
ALLOWED_COMMANDS = {
    ("python", "-m", "compileall", "-q", "/workspace"),
    ("python", "-m", "pytest", "-q", "/workspace/tests"),
}


def run_project_check(
    project_path: str | Path,
    command: Sequence[str] = ("python", "-m", "compileall", "-q", "/workspace"),
    timeout_seconds: int = 60,
    image: str = DEFAULT_IMAGE,
) -> dict:
    """Run an allowlisted validation command in a constrained Docker container."""
    root = Path(project_path).resolve()
    if not root.is_dir():
        return {"passed": False, "status": "invalid_project_path", "error": "Project directory not found."}
    normalized = tuple(command)
    if normalized not in ALLOWED_COMMANDS:
        return {"passed": False, "status": "command_not_allowed", "error": "Sandbox command is not allowlisted."}
    if not image or any(ch.isspace() for ch in image):
        return {"passed": False, "status": "invalid_image", "error": "Invalid sandbox image reference."}

    docker_command = [
        "docker", "run", "--rm", "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges:true",
        "--pids-limit=128",
        "--memory=512m",
        "--memory-swap=512m",
        "--cpus=1.0",
        "--user=65534:65534",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--mount", f"type=bind,src={root},dst=/workspace,readonly",
        "--workdir", "/workspace",
        image,
        *normalized,
    ]
    try:
        result = subprocess.run(
            docker_command,
            capture_output=True,
            text=True,
            timeout=max(1, min(int(timeout_seconds), 300)),
            check=False,
        )
        return {
            "passed": result.returncode == 0,
            "status": "passed" if result.returncode == 0 else "failed",
            "exit_code": result.returncode,
            "stdout": result.stdout[-4000:],
            "stderr": result.stderr[-4000:],
            "sandbox": {
                "network": "none",
                "read_only_project": True,
                "non_root_uid": 65534,
                "memory_limit": "512m",
                "cpu_limit": 1.0,
                "pids_limit": 128,
                "image": image,
            },
        }
    except subprocess.TimeoutExpired:
        return {"passed": False, "status": "timeout", "error": "Sandbox execution timed out."}
    except FileNotFoundError:
        return {"passed": False, "status": "sandbox_unavailable", "error": "Docker CLI is not installed; refusing to execute generated code on the API host."}
    except Exception as exc:
        return {"passed": False, "status": "sandbox_error", "error": str(exc)[:500]}
