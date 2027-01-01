import subprocess
import sys
from pathlib import Path


def test_import(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-I", "-c", "import spoolarchy, spoolarchy.cli"],
        cwd=tmp_path,
        capture_output=True,
        check=True,
    )
    assert not result.stdout
    assert not result.stderr
    assert not list(tmp_path.iterdir())
