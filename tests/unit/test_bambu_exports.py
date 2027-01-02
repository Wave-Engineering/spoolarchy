"""Run the offline comparator on distinct synthetic MakerWorld exports only."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "scripts/compare-bambu.py"
BIG = 9007199254740993


def row(**values: Any) -> dict[str, Any]:
    template = json.loads((ROOT / "tests/fixtures/bambu/page.json").read_bytes())["hits"][0]
    return {**template, "status": 0, "id": BIG, "note": "private data", **values}


def trial(
    root: Path, before: list[Any], after: list[Any] | str, *args: str
) -> subprocess.CompletedProcess[str]:
    a, b = root / "private-before", root / "private-after"
    a.write_text(json.dumps({"hits": before}))
    b.write_text(after if isinstance(after, str) else json.dumps({"hits": after}))
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(a), str(b), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    assert "private" not in result.stdout + result.stderr
    if "--show-ids" not in args:
        assert str(BIG) not in result.stdout + result.stderr
    return result


def test_note_change_and_unrelated_fields(tmp_path: Path) -> None:
    args = ("--id", str(BIG), "--expect-field", "note")
    before = [row(), row(id=1)]
    after = [row(id=1), row(note="private edit")]
    result = trial(tmp_path, before, after, *args)
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert not report["authoritative"]
    assert report["events"] == [
        {"row": "row-2", "action": "changed", "fields": ["note"], "other_fields": 0}
    ]
    after[0].update(updatedAt=99, **{"private-key": None})
    result = trial(tmp_path, before, after, *args)
    assert result.returncode == 1
    event = json.loads(result.stdout)["events"][0]
    assert event["fields"] == ["updatedAt"] and event["other_fields"] == 1
    assert trial(tmp_path, [row(extra=[True])], [row(extra=[1])]).returncode == 1


def test_add_remove_exact_ids_and_noop(tmp_path: Path) -> None:
    a, b = [row(id=1)], [row(), row(id=1)]
    assert trial(tmp_path, b, list(reversed(b))).returncode == 0
    result = trial(tmp_path, a, b, "--expect-added", str(BIG), "--show-ids")
    assert result.returncode == 0 and json.loads(result.stdout)["events"][0]["row"] == str(BIG)
    assert trial(tmp_path, b, a, "--expect-removed", str(BIG)).returncode == 0
    assert trial(tmp_path, b, a, "--expect-removed", str(BIG - 1)).returncode == 1
    assert trial(tmp_path, b, [row(id=2)], "--expect-removed", str(BIG)).returncode == 1


@pytest.mark.parametrize(
    "bad",
    [
        [row(id=True)],
        [row(), row()],
        [row(note=False)],
        [{"id": 1}],
        [row(extra=float("nan"))],
        '{"hits":[],"hits":[]}',
        '{"hits":[],"error":"private"}',
        "<html>private</html>",
    ],
)
def test_reject_without_partial_output(tmp_path: Path, bad: list[Any] | str) -> None:
    result = trial(tmp_path, [row()], bad, "--expect-removed", str(BIG))
    assert result.returncode == 2 and not result.stdout
