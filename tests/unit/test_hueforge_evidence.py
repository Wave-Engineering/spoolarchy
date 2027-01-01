"""File-level probes only. No production adapter or HueForge process is involved."""

import hashlib
import json
import os
import shutil
import stat
from pathlib import Path
from uuid import UUID

import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError

SAMPLES = Path(__file__).parents[1] / "fixtures" / "hueforge"


class SampleRecord(BaseModel):
    """Synthetic examples drawn from the observed subset, not a native schema."""

    model_config = ConfigDict(extra="forbid", strict=True)
    Brand: str
    Color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    Name: str
    Owned: bool
    Tags: list[str] = Field(default_factory=list)
    Transmissivity: float = Field(gt=0, allow_inf_nan=False)
    Type: str
    uuid: str


def test_hf_fixture_shape() -> None:
    for path in SAMPLES.rglob("*.json"):
        data = json.loads(path.read_bytes())
        assert set(data) == {"Filaments"}
        assert data["Filaments"]
        for item in data["Filaments"]:
            record = SampleRecord.model_validate(item)
            assert record.Brand == "Example"
            assert record.Name in {"Sample A", "Sample B"}
            assert record.uuid == "{" + str(UUID(record.uuid)) + "}"
            assert record.Owned == (path.name == "personal_library.json")
            for bad in [None, 0, -1, "2", True, float("nan"), float("inf")]:
                with pytest.raises(ValidationError):
                    SampleRecord.model_validate(item | {"Transmissivity": bad})


def test_hf_fixture_scope(tmp_path: Path) -> None:
    library = shutil.copytree(SAMPLES, tmp_path / "Filaments")
    personal = library / "personal_library.json"
    vendor = library / "Vendor Libraries" / "Example.json"
    unowned = library / "unowned_library.json"
    original = json.loads(personal.read_bytes())
    first, second = json.loads(vendor.read_bytes())["Filaments"]
    assert first["uuid"] == second["uuid"] == original["Filaments"][0]["uuid"]
    assert first["Color"] != second["Color"]

    def protected_hashes() -> list[bytes]:
        return [hashlib.sha256(p.read_bytes()).digest() for p in (vendor, unowned)]

    protected = protected_hashes()
    personal.chmod(0o640)
    pending = library / "pending"
    data = json.loads(personal.read_bytes())
    records = data["Filaments"]
    records.append(
        second | {"Owned": True, "Tags": [], "uuid": "{00000000-0000-4000-8000-000000000003}"}
    )
    for operation in ("create", "update", "delete"):
        if operation == "update":
            records[-1]["Transmissivity"] = 4.5
        if operation == "delete":
            records.pop()
        pending.write_text(json.dumps(data), encoding="utf-8")
        pending.chmod(stat.S_IMODE(personal.stat().st_mode))
        os.replace(pending, personal)
        assert json.loads(personal.read_bytes()) == data
        assert stat.S_IMODE(personal.stat().st_mode) == 0o640
        assert protected_hashes() == protected
    assert data == original


def test_replace_boundary(tmp_path: Path) -> None:
    """Failure before rename leaves old bytes. Lost confirmation requires a fresh read."""
    personal = tmp_path / "personal_library.json"
    old = (SAMPLES / personal.name).read_bytes()
    personal.write_bytes(old)
    pending = tmp_path / "pending"
    with pytest.raises(FileNotFoundError):
        os.replace(pending, personal)
    assert personal.read_bytes() == old
    pending.write_bytes(b'{"Filaments":[]}')
    with pytest.raises(TimeoutError):
        os.replace(pending, personal)
        raise TimeoutError("simulated loss of confirmation")
    assert json.loads(personal.read_bytes()) == {"Filaments": []}


@pytest.mark.skipif(os.name != "posix", reason="POSIX advisory lock probe")
def test_uncooperative_writer(tmp_path: Path) -> None:
    """A file lock cannot fence a writer that replaces the pathname."""
    import fcntl

    personal = tmp_path / "personal_library.json"
    personal.write_bytes((SAMPLES / personal.name).read_bytes())
    with personal.open("rb") as reader:
        fcntl.flock(reader, fcntl.LOCK_EX | fcntl.LOCK_NB)
        previous = reader.read()
        other = tmp_path / "new"
        other.write_bytes(b'{"Filaments":[]}')
        os.replace(other, personal)
        assert personal.read_bytes() != previous
        assert os.fstat(reader.fileno()).st_ino != personal.stat().st_ino
