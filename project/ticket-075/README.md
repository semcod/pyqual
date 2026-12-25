# ticket-075: Make the pyqual workflows checks without side effects

- **Status**: IN_PROGRESS
- **Workflow state**: EDIT

SESSION_EXECUTION_AUTHORIZATION: on 2026-12-24 the user approved a pull request that
moves the three pyqual workflows from `pyqual run` to `pyqual gates`, removes their
model keys and write permission, and is the first use of the new OneDev gate.

`pyqual run` executes every stage of `pyqual.yaml`: paid repair, push, release and merge.

AC-01: No workflow of the three starts `pyqual run`, receives a model key or can write.
AC-02: The tests and the gates run on Python 3.10, 3.11, 3.12 and 3.13.
AC-03: Only gates that are measured in the run are shown. pyqual reports 0 for a tool
that did not run, so ruff, secrets and vulnerability gates passed without a check.
AC-04: `pyqual.yaml` and the package are unchanged. The previous `pyqual-enhanced.yml`
stays available as a template in `examples/github-actions/`.
AC-05: `test_init_without_env` removes the GitHub variables that it expects to be
absent, so it also passes inside GitHub Actions.

Complexity and vallm values come from the analysis files committed in `project/`, so
they are as old as those files.

Not solved here:
- pyqual does not start on Python 3.9, although `requires-python` allows it.
- ruff reports 382 findings in `pyqual/` with its current default rules; the limit is 150.
- pyqual cannot read the current `mypy` and `pip-audit` output files on its own.
