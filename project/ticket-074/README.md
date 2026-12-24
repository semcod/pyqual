# ticket-074: Track the dependency lock

- **Status**: IN_PROGRESS
- **Workflow state**: EDIT

SESSION_EXECUTION_AUTHORIZATION: on 2026-12-24 the user approved a pull request
that adds `uv.lock` to semcod/pyqual, as the first step to a OneDev gate that runs
the test suite for code changes.

AC-01: `uv.lock` is tracked and `uv lock --check` accepts it.
AC-02: The suite in `tests/` passes on Python 3.10 and 3.13 with exactly the locked
packages of the `dev` and `mcp` extras.
AC-03: The `dev` extra declares `setuptools`, which `tests/test_packaging.py` imports.
AC-04: pytest no longer collects `test_github_integration.py`. That manual script
comments on a public GitHub issue on each run with a logged-in `gh`.

The lock covers CPython 3.10 and newer, because `llx` needs Python 3.10. The
supported versions in `requires-python` are unchanged.

A release must update `uv.lock` together with the version in `pyproject.toml`.
