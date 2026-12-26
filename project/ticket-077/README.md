# ticket-077: Require Python 3.10

- **Status**: IN_PROGRESS
- **Workflow state**: EDIT

SESSION_EXECUTION_AUTHORIZATION: on 2026-12-26 the user approved raising the minimum
version to Python 3.10 together with the new checksums in the live OneDev gate. A release
to PyPI is not approved.

AC-01: `requires-python` is `>=3.10` and `uv.lock` agrees with it.
AC-02: The lock still contains the same versions of all packages, so the environments of
the OneDev gate stay valid.
AC-03: The documentation and the CI examples no longer name Python 3.9.
