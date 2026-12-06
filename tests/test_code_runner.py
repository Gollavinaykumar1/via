from backend.core.code_runner import (
    install_requirements,
    run_phase4_checks,
    test_imports as run_import_check,
)


def test_import_check_never_executes_generated_module(tmp_path):
    marker = tmp_path / "executed.txt"
    generated = tmp_path / "main.py"
    generated.write_text(
        "from pathlib import Path\n"
        + "Path(" + repr(str(marker)) + ").write_text('executed')\n",
        encoding="utf-8",
    )

    report = run_import_check(str(tmp_path))

    assert report["execution_performed"] is False
    assert report["verification"] == "not_run_requires_sandbox"
    assert report["all_passed"] is False
    assert report["results"][0]["status"] == "not_executed"
    assert not marker.exists()


def test_requirements_are_reported_as_deferred_not_installed(tmp_path):
    (tmp_path / "requirements.txt").write_text("fastapi\n", encoding="utf-8")

    report = install_requirements(str(tmp_path))

    assert report["found"] is True
    assert report["installed"] is False
    assert report["deferred"] is True


def test_phase4_does_not_report_full_success_when_imports_were_skipped(tmp_path):
    (tmp_path / "main.py").write_text("app = object()\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("fastapi\n", encoding="utf-8")

    report = run_phase4_checks("test task", "backend", str(tmp_path))

    assert report["syntax_check"]["all_passed"] is True
    assert report["import_test"]["execution_performed"] is False
    assert report["overall_passed"] is False
    assert "NOT RUN" in report["summary"]

def test_phase4_marks_deferred_dependencies_as_partial(tmp_path):
    (tmp_path / "main.py").write_text("app = object()\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("fastapi\n", encoding="utf-8")

    report = run_phase4_checks("test task", "backend", str(tmp_path))

    assert report["requirements_install"]["deferred"] is True
    assert report["verification_status"] == "partial"
    assert report["overall_passed"] is False


def test_live_url_check_rejects_not_found_responses(monkeypatch):
    import requests
    from backend.core.code_runner import check_live_url

    class Response:
        status_code = 404

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: Response())
    report = check_live_url("https://example.invalid/missing", retries=1, wait=0)

    assert report["reachable"] is False
    assert "404" in report["error"]


def test_live_url_check_accepts_successful_2xx_responses(monkeypatch):
    import requests
    from backend.core.code_runner import check_live_url

    class Response:
        status_code = 200

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: Response())
    report = check_live_url("https://example.invalid/health", retries=1, wait=0)

    assert report["reachable"] is True
    assert report["status_code"] == 200
