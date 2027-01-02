"""The operator examples must work offline with the production schemas."""

from pathlib import Path

from spoolarchy.config import BambuSettings, HueForgeSettings, Triggers
from spoolarchy.registry import BUILTINS

EXAMPLES = Path(__file__).parents[2] / "examples"


def test_example_config() -> None:
    config = BUILTINS.check(EXAMPLES / "spoolarchy.toml")
    assert config.sovereign_id == "cloud"
    assert config.triggers == Triggers(startup=False, periodic=False, on_source_change=False)
    assert (config.server.host, config.server.port) == ("127.0.0.1", 8080)
    cloud, local = config.realms
    assert cloud.id == config.sovereign_id
    assert cloud.settings == BambuSettings(expected_account_id="example-account")
    assert local.id == "local"
    assert local.settings == HueForgeSettings(filaments_dir=Path("/data/Filaments"))
    (entry,) = config.facts
    assert (entry.key, entry.catalog) == ("example:synthetic-pla", "synthetic-example-v1")
    assert (entry.fact.name, entry.fact.origin, entry.fact.value) == ("td", "reference", 2.5)


def test_external_operator_secret() -> None:
    # The Docker CLI independently validates the complete stack in CI.
    stack = (EXAMPLES / "swarm-stack.yml").read_text(encoding="utf-8")
    assert [line.strip() for line in stack.splitlines() if "SPOOLARCHY_API_TOKEN" in line] == [
        "SPOOLARCHY_API_TOKEN_FILE: /run/secrets/spoolarchy_api_token"
    ]
    assert "spoolarchy_api_token:\n    external: true" in stack
