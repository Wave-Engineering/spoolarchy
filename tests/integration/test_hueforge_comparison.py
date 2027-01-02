"""Run the trial tool only against isolated synthetic folders."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/hueforge"
PERSONAL = "personal_library.json"


def run(before: Path, after: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", ROOT / "scripts/compare-hueforge.py", before, after],
        text=True,
        capture_output=True,
        check=False,
    )


def contents(path: Path) -> dict[Path, bytes]:
    return {f.relative_to(path): f.read_bytes() for f in path.rglob("*") if f.is_file()}


def test_changed_fields_and_unrelated_files(tmp_path: Path) -> None:
    left = shutil.copytree(FIXTURE, tmp_path / "private-profile")
    right = shutil.copytree(left, tmp_path / "after")
    initial = json.loads(run(left, right).stdout)
    assert not initial["personal"]["bytes_changed"]
    path = right / PERSONAL
    doc = json.loads(path.read_text())
    row = doc["Filaments"][0]
    row.update(Transmissivity=3, Tags=["private-tag"], private_property="private-note")
    doc["Filaments"].append(dict(row, uuid="{00000000-0000-4000-8000-000000000003}"))
    path.write_text(json.dumps(doc))
    (right / "private-file").write_text("private-note")
    (right / "unowned_library.json").write_text('{"Filaments":[]}')
    vendor = next((right / "Vendor Libraries").glob("*.json"))
    vendor.write_bytes(vendor.read_bytes() + b" ")
    original = contents(tmp_path)
    result = run(left, right)
    assert result.returncode == 0 and not result.stderr
    assert "private" not in result.stdout and row["uuid"] not in result.stdout
    report = json.loads(result.stdout)
    assert report["personal"] == {
        "before": 1,
        "after": 2,
        "modified": 1,
        "added": 1,
        "removed": 0,
        "bytes_changed": True,
        "changed_fields": {"Tags": 1, "Transmissivity": 1, "other": 1},
    }
    assert report["unowned"]["removed"] == 1
    assert report["other_files"]["vendor_modified"] == 1
    assert report["other_files"]["other_added"] == 1
    assert original == contents(tmp_path)


def test_missing_is_not_empty(tmp_path: Path) -> None:
    after = shutil.copytree(FIXTURE, tmp_path / "after")
    (after / PERSONAL).unlink()
    report = json.loads(run(FIXTURE, after).stdout)
    assert report["personal"] == {"before": 1, "after": None, "bytes_changed": True}


@pytest.mark.parametrize("case", ["duplicate", "invalid", "symlink", "hardlink", "nested"])
def test_fail_closed(tmp_path: Path, case: str) -> None:
    after = shutil.copytree(FIXTURE, tmp_path / "private")
    file = after / PERSONAL
    if case == "duplicate":
        doc = json.loads(file.read_text())
        doc["Filaments"] *= 2
        file.write_text(json.dumps(doc))
    elif case == "invalid":
        file.write_text('{"private": NaN}')
    elif case == "symlink":
        (after / "redirect").symlink_to(FIXTURE)
    elif case == "hardlink":
        (after / "alias").hardlink_to(file)
    elif case == "nested":
        after = shutil.copytree(FIXTURE, after / "child")
    result = run(after.parent if case == "nested" else FIXTURE, after)
    assert result.returncode == 2 and not result.stdout
    assert "private" not in result.stderr
