"""A scanner without a readable result must fail its gate, not pass it with 0."""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path

import pytest

from pyqual.config import GateConfig, PyqualConfig
from pyqual.gates import GateSet
from pyqual.pipeline import Pipeline
from pyqual.plugins.lint.main import lint_summary
from pyqual.plugins.security.main import security_summary
from pyqual.tools import get_preset

# metric -> (result file, a result without findings)
SCANNERS = {
    "ruff_errors": ("ruff.json", "[]"),
    "mypy_errors": ("mypy.json", "[]"),
    "pylint_errors": ("pylint.json", "[]"),
    "flake8_violations": ("flake8.json", '{"a.py": []}'),
    "bandit_high": ("bandit.json", '{"results": []}'),
    "vuln_count": ("vulns.json", '{"dependencies": [{"name": "a", "vulns": []}]}'),
    "vuln_critical": ("vulns.json", '{"dependencies": []}'),
    "secrets_found": ("secrets.json", '{"results": {}}'),
    "security_safety_issues": ("safety.json", '{"vulnerabilities": []}'),
    "unused_count": ("vulture.json", "[]"),
    "deps_outdated_count": ("outdated.json", "[]"),
    "deps_licenses_unknown": ("licenses.json", "[]"),
    "docker_vuln_critical": ("trivy.json", '{"Results": []}'),
    "docker_hadolint_errors": ("hadolint.json", "[]"),
    "docker_grype_high": ("grype.json", '{"matches": []}'),
    "docs_broken_links": ("links.json", '{"error_map": {}, "success_map": {}}'),
}

MYPY_ERROR = '{"file": "a.py", "line": 1, "message": "bad", "severity": "error"}\n'
MYPY_NOTE = '{"file": "a.py", "line": 1, "message": "hint", "severity": "note"}\n'


def _write(workdir: Path, name: str, text: str) -> None:
    (workdir / ".pyqual").mkdir(exist_ok=True)
    (workdir / ".pyqual" / name).write_text(text)


def _metrics(workdir: Path) -> dict[str, float]:
    return GateSet([])._collect_metrics(workdir)


@pytest.mark.parametrize("metric", SCANNERS)
def test_only_a_readable_result_passes(tmp_path: Path, metric: str) -> None:
    name, clean = SCANNERS[metric]
    gates = GateSet([GateConfig(metric=metric, operator="le", threshold=0)])

    def check() -> tuple[float | None, bool]:
        result = gates.check_all(tmp_path)[0]
        return result.value, result.passed

    assert check() == (None, False), "missing file"
    for broken in ("", "Traceback (most recent call last):", '{"error": "crash"}', "1"):
        _write(tmp_path, name, broken)
        assert check() == (None, False), broken
    _write(tmp_path, name, clean)
    assert check() == (0.0, True)


def test_missing_value_is_shown_as_no_data(tmp_path: Path) -> None:
    gates = GateSet([GateConfig(metric="ruff_errors", operator="le", threshold=5)])
    assert "no data" in str(gates.check_all(tmp_path)[0])


@pytest.mark.parametrize(
    ("text", "errors"),
    [
        (MYPY_ERROR, 1),
        (MYPY_ERROR + MYPY_NOTE + MYPY_ERROR, 2),
        (MYPY_NOTE, 0),
        ("[" + MYPY_ERROR + "]", 1),
    ],
)
def test_mypy_json_lines(tmp_path: Path, text: str, errors: int) -> None:
    _write(tmp_path, "mypy.json", text)
    assert _metrics(tmp_path)["mypy_errors"] == errors


def test_flake8_json_plugin_groups_by_file(tmp_path: Path) -> None:
    _write(tmp_path, "flake8.json", '{"a.py": [{"code": "F401"}, {"code": "W291"}]}')
    metrics = _metrics(tmp_path)
    assert metrics["flake8_violations"] == 2
    assert metrics["flake8_errors"] == 1


def test_trufflehog_json_lines(tmp_path: Path) -> None:
    line = '{"DetectorName": "AWS", "Verified": false}\n'
    _write(tmp_path, "secrets.json", line)
    assert _metrics(tmp_path)["secrets_found"] == 1
    _write(tmp_path, "secrets.json", line * 3)
    assert _metrics(tmp_path)["secrets_found"] == 3


def test_pip_audit_vulnerabilities_have_no_severity(tmp_path: Path) -> None:
    vulns = [{"id": "PYSEC-1", "fix_versions": ["2"]}, {"id": "PYSEC-2"}]
    data = {
        "dependencies": [
            {"name": "a", "version": "1", "vulns": vulns},
            {"name": "b", "skip_reason": "not on PyPI"},
        ],
        "fixes": [],
    }
    _write(tmp_path, "vulns.json", json.dumps(data))
    metrics = _metrics(tmp_path)
    assert metrics["vuln_count"] == 2
    assert not {"vuln_critical", "vuln_high", "vuln_medium"} & metrics.keys()


def test_newest_audit_file_is_used(tmp_path: Path) -> None:
    _write(tmp_path, "audit.json", '[{"severity": "HIGH"}]')
    _write(tmp_path, "vulns.json", "[]")
    os.utime(tmp_path / ".pyqual" / "vulns.json", (1, 1))
    assert _metrics(tmp_path)["vuln_high"] == 1


def test_large_audit_file_is_read_completely(tmp_path: Path) -> None:
    vulns = [{"severity": "CRITICAL", "description": "x" * 1000}] * 1200
    _write(tmp_path, "vulns.json", json.dumps(vulns))
    assert _metrics(tmp_path)["vuln_critical"] == 1200


def test_summaries_are_not_clean_without_results(tmp_path: Path) -> None:
    assert lint_summary(tmp_path)["is_clean"] is False
    assert security_summary(tmp_path)["is_secure"] is False
    _write(tmp_path, "ruff.json", "[]")
    summary = lint_summary(tmp_path)
    assert summary["is_clean"] is True
    assert summary["tools_checked"] == ["ruff"]


def _run_tool(tmp_path: Path, monkeypatch, tool: str, script: str, **stage) -> None:
    """Run the preset *tool* in a pipeline with a stand-in executable."""
    binary = tmp_path / "bin" / tool
    binary.parent.mkdir(exist_ok=True)
    binary.write_text(f"#!/bin/sh\n{script}\n")
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{binary.parent}:{os.environ['PATH']}")
    config = {
        "pipeline": {
            "name": "t",
            "metrics": {},
            "stages": [{"name": tool, "tool": tool, "when": "always", **stage}],
            "loop": {"max_iterations": 1},
        }
    }
    Pipeline(PyqualConfig._parse(config), tmp_path).run()


def test_mypy_preset_tells_a_clean_run_from_a_crash(
    tmp_path: Path, monkeypatch
) -> None:
    _run_tool(tmp_path, monkeypatch, "mypy", "exit 0")
    assert _metrics(tmp_path)["mypy_errors"] == 0
    _run_tool(tmp_path, monkeypatch, "mypy", "echo boom >&2; exit 2")
    assert "mypy_errors" not in _metrics(tmp_path)
    _run_tool(tmp_path, monkeypatch, "mypy", f"echo '{MYPY_ERROR.strip()}'; exit 1")
    assert _metrics(tmp_path)["mypy_errors"] == 1


def test_mypy_preset_receives_the_stage_excludes(tmp_path: Path, monkeypatch) -> None:
    _run_tool(tmp_path, monkeypatch, "mypy", 'echo "$@" > args', exclude=["build"])
    assert (tmp_path / "args").read_text() == "--output=json . --exclude build\n"
    assert _metrics(tmp_path)["mypy_errors"] == 0


def test_failed_tool_is_not_judged_by_its_old_result(
    tmp_path: Path, monkeypatch
) -> None:
    _write(tmp_path, "vulns.json", "[]")
    assert _metrics(tmp_path)["vuln_count"] == 0
    _run_tool(tmp_path, monkeypatch, "pip-audit", "exit 1")
    assert "vuln_count" not in _metrics(tmp_path)


@pytest.mark.parametrize("tool", ["mypy", "bandit", "pip-audit", "detect-secrets"])
def test_result_file_is_written_once(tool: str) -> None:
    preset = get_preset(tool)
    assert preset is not None
    assert not preset.shell_command().endswith(f"{preset.output} > {preset.output}")
