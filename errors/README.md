# Error Catalog — semcod/pyqual

Consumer error catalog required by `wellmanifest/logs` for `semcod/pyqual`.

## Operational Error Surface (`pyqual/`)

| Exception | Source | Summary |
| --- | --- | --- |
| `FileExistsError` | `pyqual/api.py` | Raised when initializing a config file that already exists at the target path. |
| `ValueError` | `pyqual/api.py`, `pyqual/bulk_init.py` | Validation failures for unknown tool presets, missing `command`/`tool`, missing `pipeline` key, or invalid YAML config. |
| `ImportError` | `pyqual/bulk/orchestrator.py` | Raised when optional UI dependency `rich` is unavailable for `build_dashboard_table`. |
| `typer.Exit` | `pyqual/cli/cmd_config.py`, `pyqual/cli/cmd_git.py` | CLI commands exit with code `1` or the underlying tool return code on failure. |

## Runbook Registration Rule

Whenever `semcod/pyqual` introduces a custom structured error code `{CODE}`, register it in this catalog with a matching `errors/{CODE}.md` runbook.
