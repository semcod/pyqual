# ticket-076: Fail gates of scanners that delivered no result

- **Status**: IN_PROGRESS
- **Workflow state**: EDIT

SESSION_EXECUTION_AUTHORIZATION: on 2026-12-25 the user approved a pull request in which
a tool without a result is shown as "no data" instead of 0, and the results of mypy and
pip-audit are read correctly. A release to PyPI is not approved.

AC-01: A missing, empty, unreadable or unknown result file gives no value; the gate fails.
AC-02: mypy JSON Lines, pip-audit `dependencies` in `vulns.json`, flake8-json and
trufflehog JSON Lines are counted.
AC-03: Unrated vulnerabilities are counted in `vuln_count`, not as 0 critical ones.
AC-04: The mypy preset tells a run without errors from a crash; both print nothing.
AC-05: A built-in tool that fails is not judged by its result of an earlier run.
AC-06: Documented commands no longer replace findings with an empty result.

Not solved here:
- The minimum Python 3.10 changes `pyproject.toml` and `uv.lock`. Their checksums are
  pinned in the OneDev gate, so that change needs new pins there first.
- `vulture` has no JSON output and `interrogate` has no `--format json`, so the
  documented commands give "no data" for them.
- ruff reports 382 findings in `pyqual/`; the limit is 150.
