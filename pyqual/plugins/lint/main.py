"""Lint plugin for pyqual — code quality linting metrics.

Collects metrics from ruff, pylint, flake8 JSON outputs.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pyqual.artifacts import (
    count_where,
    flake8_violations,
    mypy_errors,
    read_artifact,
    records,
)
from pyqual.plugins import MetricCollector, PluginMetadata, PluginRegistry


@PluginRegistry.register
class LintCollector(MetricCollector):
    """Lint metrics collector — aggregates findings from linters."""

    name = "lint"
    metadata = PluginMetadata(
        name="lint",
        description="Code linting: ruff, pylint, flake8, mypy integration",
        version="1.0.0",
        tags=["lint", "ruff", "pylint", "flake8", "mypy", "code-quality"],
        config_example="""
metrics:
  ruff_errors_max: 50            # Max ruff errors allowed
  pylint_errors_max: 20          # Max pylint errors
  flake8_violations_max: 30       # Max flake8 violations
  mypy_errors_max: 100            # Max mypy type errors

stages:
  - name: ruff_lint
    run: ruff check pyqual tests --output-format=json > .pyqual/ruff.json || true
  
  - name: mypy_types
    run: mypy pyqual --ignore-missing-imports --output=json > .pyqual/mypy.json && echo '[]' > .pyqual/mypy.json
""",
    )

    def collect(self, workdir: Path) -> dict[str, float]:
        """Collect lint metrics from various linter outputs."""
        result: dict[str, float] = {}

        self._collect_ruff(workdir, result)
        self._collect_mypy(workdir, result)
        self._collect_pylint(workdir, result)
        self._collect_flake8(workdir, result)

        return result

    def _collect_ruff(self, workdir: Path, result: dict[str, float]) -> None:
        """Extract ruff linter metrics."""
        found = records(read_artifact(workdir, "ruff.json"), "violations", "messages")
        if found is None:
            return
        result["ruff_errors"] = float(len(found))
        result["ruff_fatal"] = _count_codes(found, "E", severity="fatal")
        result["ruff_warnings"] = _count_codes(found, "W", severity="warning")

    def _collect_mypy(self, workdir: Path, result: dict[str, float]) -> None:
        """Extract mypy type error count."""
        errors = mypy_errors(read_artifact(workdir, "mypy.json"))
        if errors is not None:
            result["mypy_errors"] = errors

    def _collect_pylint(self, workdir: Path, result: dict[str, float]) -> None:
        """Extract pylint score and error counts."""
        data = read_artifact(workdir, "pylint.json")
        if isinstance(data, dict):
            score = data.get("score", data.get("rating"))
            if isinstance(score, (int, float)):
                result["pylint_score"] = float(score)
        found = records(data, "messages")
        if found is None:
            return
        result["pylint_errors"] = float(len(found))
        result["pylint_fatal"] = count_where(found, "type", "fatal")
        result["pylint_warnings"] = count_where(found, "type", "warning")

    def _collect_flake8(self, workdir: Path, result: dict[str, float]) -> None:
        """Extract flake8 violation count."""
        found = flake8_violations(read_artifact(workdir, "flake8.json"))
        if found is None:
            return
        result["flake8_violations"] = float(len(found))
        result["flake8_errors"] = _count_codes(found, "E", "F")
        result["flake8_warnings"] = _count_codes(found, "W")


def _count_codes(
    found: list[dict[str, Any]], *prefixes: str, severity: str | None = None
) -> float:
    """Count findings by rule code prefix or by severity."""
    return float(
        sum(
            1
            for item in found
            if str(item.get("code", "")).startswith(prefixes)
            or (severity is not None and item.get("severity") == severity)
        )
    )


def lint_summary(workdir: Path | None = None) -> dict[str, Any]:
    """Generate comprehensive lint summary."""
    workdir = workdir or Path.cwd()
    collector = LintCollector()
    metrics = collector.collect(workdir)

    total_errors = (
        metrics.get("ruff_errors", 0)
        + metrics.get("pylint_errors", 0)
        + metrics.get("flake8_violations", 0)
        + metrics.get("mypy_errors", 0)
    )

    tools = {
        "ruff": "ruff_errors",
        "pylint": "pylint_errors",
        "flake8": "flake8_violations",
        "mypy": "mypy_errors",
    }
    checked = [tool for tool, metric in tools.items() if metric in metrics]

    return {
        "success": True,
        "metrics": metrics,
        "total_errors": int(total_errors),
        "is_clean": bool(checked) and total_errors == 0,
        "tools_checked": checked,
    }
