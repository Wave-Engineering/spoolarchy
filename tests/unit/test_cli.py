import sys
from importlib.metadata import version
from pathlib import Path

import pytest

from spoolarchy.cli import main


def test_cli_version(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["spoolarchy", "--version"])
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    assert capsys.readouterr().out.strip() == f"spoolarchy {version('spoolarchy')}"


def test_check_config_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["spoolarchy", "check-config", "--config", "missing.toml"])
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 2
    assert "not implemented" in capsys.readouterr().err
    assert not list(tmp_path.iterdir())
