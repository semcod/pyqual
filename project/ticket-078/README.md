# ticket-078: Release 0.2.0

- **Status**: IN_PROGRESS
- **Workflow state**: EDIT

SESSION_EXECUTION_AUTHORIZATION: on 2026-12-26 the user approved a release to PyPI, knowing
that gates in other projects can turn red after the update.

The minor version changes because gates without a result now fail (ticket-076) and Python 3.9
is no longer accepted (ticket-077).

AC-01: `pyproject.toml`, `uv.lock`, `VERSION` and `pyqual.__version__` say 0.2.0.
AC-02: The built wheel installs and starts in an empty environment on Python 3.10 and 3.13.
AC-03: The release is built from the merged commit on `main` and tagged `v0.2.0`.
