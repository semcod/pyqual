"""Tests for git CLI subcommands."""

from __future__ import annotations

from io import StringIO
from pathlib import Path

import pytest
import typer
from rich.console import Console

from pyqual.cli import cmd_git


def test_git_scan_cmd_prints_severity_groups_without_name_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    buf = StringIO()
    test_console = Console(file=buf, force_terminal=False, no_color=True, width=120)
    monkeypatch.setattr(cmd_git, "console", test_console)

    secrets = [
        {
            "severity": "CRITICAL",
            "file": f"src/file_{i}.py",
            "line": i + 1,
            "type": "api_key",
            "provider": "Example",
            "raw": f"sk-secret-{i}",
            "scanner": "builtin",
        }
        for i in range(12)
    ] + [
        {
            "severity": "HIGH",
            "file": "config.py",
            "line": 7,
            "type": "token",
            "provider": "Custom",
            "raw": "tok-abc",
            "scanner": "gitleaks",
        },
        {
            "severity": "MEDIUM",
            "file": "notes.md",
            "line": 3,
            "type": "password",
            "provider": "Unknown",
            "raw": "",
            "scanner": "builtin",
        },
        {
            "severity": "LOW",
            "file": "test.env",
            "line": 1,
            "type": "generic",
            "provider": "Unknown",
            "raw": "val",
            "scanner": "builtin",
        },
    ]

    monkeypatch.setattr(
        "pyqual.plugins.git.main.scan_for_secrets",
        lambda **kwargs: {
            "scanners_used": ["builtin"],
            "total_files_scanned": 15,
            "secrets_found": secrets,
        },
    )

    with pytest.raises(typer.Exit) as exc_info:
        cmd_git.git_scan_cmd(
            paths=None,
            workdir=tmp_path,
            use_trufflehog=False,
            use_gitleaks=False,
            use_patterns=True,
            json_output=False,
            fail_on_findings=True,
        )

    assert exc_info.value.exit_code == 1
    output = buf.getvalue()
    assert "Found 15 potential secret(s):" in output
    assert "CRITICAL (12):" in output
    assert "... and 2 more" in output
    assert "HIGH (1):" in output
    assert "MEDIUM (1):" in output
    assert "LOW (1):" in output
    assert "src/file_0.py:1 - api_key (Example) via builtin" in output


def test_git_scan_cmd_no_fail_returns_cleanly(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    buf = StringIO()
    test_console = Console(file=buf, force_terminal=False, no_color=True, width=120)
    monkeypatch.setattr(cmd_git, "console", test_console)
    monkeypatch.setattr(
        "pyqual.plugins.git.main.scan_for_secrets",
        lambda **kwargs: {
            "scanners_used": ["builtin"],
            "total_files_scanned": 1,
            "secrets_found": [
                {
                    "severity": "LOW",
                    "file": "a.py",
                    "line": 1,
                    "type": "generic",
                    "provider": "Unknown",
                    "raw": "",
                    "scanner": "builtin",
                }
            ],
        },
    )

    cmd_git.git_scan_cmd(
        paths=None,
        workdir=tmp_path,
        use_trufflehog=False,
        use_gitleaks=False,
        use_patterns=True,
        json_output=False,
        fail_on_findings=False,
    )

    output = buf.getvalue()
    assert "LOW (1):" in output
    assert "continuing (--no-fail)" in output
