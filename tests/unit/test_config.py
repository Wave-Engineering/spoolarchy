from pathlib import Path

import pytest
from pydantic import ValidationError

from spoolarchy.registry import BUILTINS

SOURCE = """
[[realms]]
id = "a"
strategy = "bambu_cloud"
[realms.settings]
expected_account_id = "sensitive"
"""
VALID = 'sovereign_id = "a"\n' + SOURCE


def test_config_exactly_one_source(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(VALID)
    cfg = BUILTINS.check(path)
    assert len(cfg.realms) == 1 and "sensitive" not in repr(cfg.effective())
    with pytest.raises(ValidationError):
        cfg.realms[0].settings.schema_version = 2
    with pytest.raises(NotImplementedError, match="unsupported_operation"):
        BUILTINS.create_strategy(cfg.realms[0])
    for invalid in (
        SOURCE,
        VALID.replace('"a"', '"no"', 1),
        VALID + SOURCE,
        VALID + SOURCE.replace('"a"', '"b"'),
        VALID + 'token = "private"',
        VALID + "schema_version = true",
        VALID.replace("bambu_cloud", "random"),
        'sovereign_id = "a"\n' + VALID,
        VALID.replace("[[realms]]", '[[realms]]\nrole="source"'),
        'sovereign_id="a"\n[triggers]\nperiodic=true\ninterval_seconds=0\n' + SOURCE,
        VALID.replace("[[realms]]", "[limits]\nmax_pages=false\n[[realms]]"),
        VALID + '[[aliases]]\nalias="x:1"\ncanonical="x:1"',
        VALID + '[[aliases]]\nalias="x:1"\ncanonical="x:2"\n'
        '[[aliases]]\nalias="x:1"\ncanonical="x:3"',
    ):
        path.write_text(invalid)
        with pytest.raises(ValueError):
            BUILTINS.check(path)


def test_overlapping_scope(tmp_path: Path) -> None:
    root = tmp_path / "Test Filaments"
    root.mkdir()
    link = tmp_path / "alias"
    link.symlink_to(root)
    path = tmp_path / "config.toml"

    def hf(name: str, folder: Path) -> str:
        return (
            f'[[realms]]\nid="{name}"\nstrategy="hueforge"\n'
            f'[realms.settings]\nfilaments_dir="{folder}"\n'
        )

    for other in (link, root / "nested", root, Path("relative")):
        path.write_text(VALID + hf("b", root) + hf("c", other))
        with pytest.raises(ValueError):
            BUILTINS.check(path)
    path.write_text(VALID + hf("b", link))
    cfg = BUILTINS.check(path)
    link.unlink()
    assert cfg.realms[1].scope.token == str(root)
    assert str(root) not in repr(cfg.effective())


def test_typed_reference(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(VALID + '[references]\nfiles=["catalog.json"]')
    file = tmp_path / "catalog.json"
    fact = '{"key":"maker:1","catalog":"catalog:a","fact":{"name":"td","kind":"known","value":2}}'
    file.write_text(f"[{fact}]")
    assert BUILTINS.check(path).facts[0].fact.value == 2
    for bad in (fact.replace("catalog:a", ""), fact.replace('"td"', '"mass_g"')):
        file.write_text(f"[{bad}]")
        with pytest.raises(ValueError):
            BUILTINS.check(path)
