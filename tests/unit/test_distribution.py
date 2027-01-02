"""The installed local-only web shell must be the one exercised in CI."""

from importlib.metadata import distribution
from importlib.resources import files


def test_packaging_assets() -> None:
    package = files("spoolarchy")
    for path in ("api/app.py", "api/routes.py", "web/index.html", "web/style.css", "web/app.js"):
        assert package.joinpath(path).read_bytes()
    assert not package.joinpath("fake_strategy.py").is_file()
    assert any(
        entry.name == "spoolarchy" and entry.value == "spoolarchy.cli:main"
        for entry in distribution("spoolarchy").entry_points
    )
