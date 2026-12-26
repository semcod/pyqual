"""Regression tests for pyqual.api.create_default_config with profiles."""

from __future__ import annotations

from pathlib import Path

import pytest

from pyqual.api import create_default_config
from pyqual.config import PyqualConfig


def test_create_default_config_with_valid_profile_writes_loadable_yaml(
    tmp_path: Path,
) -> None:
    target = create_default_config(profile="python", workdir=tmp_path)

    assert target == tmp_path / "pyqual.yaml"
    content = target.read_text(encoding="utf-8")
    assert "profile: python" in content
    cfg = PyqualConfig.load(target)
    assert cfg.stages


def test_create_default_config_with_unknown_profile_raises_value_error(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="Unknown profile 'does-not-exist'"):
        create_default_config(profile="does-not-exist", workdir=tmp_path)
    assert not (tmp_path / "pyqual.yaml").exists()
