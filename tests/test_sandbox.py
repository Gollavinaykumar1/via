from pathlib import Path

from backend.core import sandbox


def test_sandbox_rejects_commands_outside_allowlist(tmp_path):
    result = sandbox.run_project_check(tmp_path, command=("sh", "-c", "id"))
    assert result["passed"] is False
    assert result["status"] == "command_not_allowed"


def test_sandbox_invokes_docker_with_isolation_flags(tmp_path, monkeypatch):
    captured = {}

    class Completed:
        returncode = 0
        stdout = "compiled"
        stderr = ""

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return Completed()

    monkeypatch.setattr(sandbox.subprocess, "run", fake_run)
    result = sandbox.run_project_check(tmp_path)

    assert result["passed"] is True
    command = captured["command"]
    assert "--network=none" in command
    assert "--read-only" in command
    assert "--cap-drop=ALL" in command
    assert "--security-opt=no-new-privileges:true" in command
    assert "--memory=512m" in command
    assert "--cpus=1.0" in command
    assert "--pids-limit=128" in command
    assert any(str(Path(tmp_path).resolve()) in item for item in command)


def test_sandbox_fails_closed_when_docker_is_missing(tmp_path, monkeypatch):
    def missing(*args, **kwargs):
        raise FileNotFoundError("docker not found")

    monkeypatch.setattr(sandbox.subprocess, "run", missing)
    result = sandbox.run_project_check(tmp_path)
    assert result["passed"] is False
    assert result["status"] == "sandbox_unavailable"
