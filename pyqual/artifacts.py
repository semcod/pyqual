"""Read the result files that scanners leave in ``.pyqual/``.

A file that is missing, empty or unreadable gives ``None``: the tool did not deliver a
result. Collectors must then leave their metrics out, so that the gate fails with
"no data" instead of passing on an invented 0.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def read_artifact(workdir: Path, *names: str) -> Any | None:
    """Return the parsed newest of the ``.pyqual/`` files *names*, or None.

    JSON and JSON Lines (one object per line, as mypy and trufflehog write) are read.
    """
    paths = [workdir / ".pyqual" / name for name in names]
    try:
        existing = [path for path in paths if path.is_file()]
        if not existing:
            return None
        text = max(existing, key=lambda path: path.stat().st_mtime).read_text(
            encoding="utf-8"
        )
    except (OSError, UnicodeDecodeError):
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    try:
        return [json.loads(line) for line in text.splitlines() if line.strip()] or None
    except json.JSONDecodeError:
        return None


def records(data: Any, *keys: str) -> list[dict[str, Any]] | None:
    """Return the findings in *data*: a list, or the list under the first key of *keys*.

    None means that the format is not known, which is not the same as no findings.
    """
    if isinstance(data, dict):
        data = next((data[key] for key in keys if key in data), None)
    if isinstance(data, list) and all(isinstance(item, dict) for item in data):
        return data
    return None


def _flatten(by_file: Any) -> list[dict[str, Any]] | None:
    """Return the findings of a mapping from file name to list of findings."""
    if not isinstance(by_file, dict):
        return None
    if not all(isinstance(found, list) for found in by_file.values()):
        return None
    return records([item for found in by_file.values() for item in found])


def flake8_violations(data: Any) -> list[dict[str, Any]] | None:
    """Return flake8 violations; flake8-json groups them by file name."""
    if isinstance(data, dict) and not {"violations", "messages"} & data.keys():
        return _flatten(data)
    return records(data, "violations", "messages")


def count_where(items: list[dict[str, Any]], key: str, *values: str) -> float:
    """Count the items whose *key* is one of *values*, ignoring case."""
    wanted = {value.lower() for value in values}
    return float(sum(1 for item in items if str(item.get(key, "")).lower() in wanted))


def mypy_errors(data: Any) -> float | None:
    """Count mypy errors; notes only explain an error and are not counted."""
    if isinstance(data, dict) and "severity" in data:
        data = [data]  # a single JSON line
    found = records(data, "errors", "messages")
    if found is None:
        return None
    return float(sum(1 for item in found if item.get("severity") != "note"))


def secret_findings(data: Any) -> list[dict[str, Any]] | None:
    """Return findings of detect-secrets, gitleaks or trufflehog."""
    if isinstance(data, dict):
        if "DetectorName" in data:
            return [data]  # a single trufflehog line
        by_file = data.get("results")
        return _flatten(by_file)
    return records(data)


def vulnerabilities(data: Any) -> list[dict[str, Any]] | None:
    """Return the vulnerabilities in a pip-audit result, one entry per vulnerability."""
    if isinstance(data, dict) and "dependencies" in data:
        dependencies = records(data, "dependencies")
        if dependencies is None:
            return None
        return [
            {"name": dependency.get("name"), **vulnerability}
            for dependency in dependencies
            for vulnerability in dependency.get("vulns") or []
        ]
    return records(data, "vulnerabilities")


def vulnerability_counts(found: list[dict[str, Any]]) -> dict[str, float]:
    """Count vulnerabilities in total and by severity.

    pip-audit does not report a severity. With at least one unrated vulnerability only
    the total is known, so the counts by severity are left out.
    """
    counts = {"count": float(len(found))}
    if all(item.get("severity") for item in found):
        counts["critical"] = count_where(found, "severity", "critical")
        counts["high"] = count_where(found, "severity", "high")
        counts["moderate"] = count_where(found, "severity", "moderate", "medium")
    return counts
