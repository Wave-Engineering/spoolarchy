import sys
from pathlib import Path

import pytest

from spoolarchy.cli import main
from spoolarchy.registry import BUILTINS
from tests.fixtures.fake_strategy import FIXTURES, FakeStrategy


def test_it01(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "check.toml"
    monkeypatch.setattr(sys, "argv", ["spoolarchy", "check-config", "--config", str(path)])
    for count in (1, 3):
        data = f'sovereign_id="r{count}"\n' + "".join(
            f'[[realms]]\nid="r{i}"\nstrategy="fixture"\n[realms.settings]\nstore="private{i}"\n'
            for i in range(1, count + 1)
        )
        path.write_text(data)
        with pytest.raises(ValueError):
            BUILTINS.check(path)
        main(registry=FIXTURES)
        assert "valid" in capsys.readouterr().out
        cfg = FIXTURES.check(path)
        assert cfg.sovereign_id == cfg.realms[-1].id
        assert all(isinstance(FIXTURES.create_strategy(r), FakeStrategy) for r in cfg.realms)
        assert "private" not in str(cfg.effective())
        path.write_text(data + 'password="never-display"')
        with pytest.raises(SystemExit) as exc:
            main(registry=FIXTURES)
        assert exc.value.code == 2 and "never-display" not in capsys.readouterr().err
        assert list(tmp_path.iterdir()) == [path]
