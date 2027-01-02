"""Exercise the diagnostic Strategy on disposable copies of synthetic libraries."""

import asyncio
import hashlib
import json
import os
import shutil
from pathlib import Path

import pytest
from pydantic import SecretStr

from spoolarchy.config import HueForgeSettings, Limits, RealmDefinition
from spoolarchy.models import FieldPatch, InventorySnapshot, NativeIntent, ProductMembership, Scope
from spoolarchy.ports import InventoryStrategy
from spoolarchy.strategies.hueforge import HueForgeStrategy, LibraryUnavailable

pytestmark = [pytest.mark.asyncio, pytest.mark.skipif(os.name != "posix", reason="POSIX probe")]
SAMPLES = Path(__file__).parents[1] / "fixtures" / "hueforge"


@pytest.fixture
def personal(tmp_path: Path) -> Path:
    return shutil.copytree(SAMPLES, tmp_path / "Filaments") / "personal_library.json"


def strategy(path: Path, limit: int = 100) -> InventoryStrategy:
    return HueForgeStrategy(
        RealmDefinition(
            id="hf", strategy="hueforge", settings=HueForgeSettings(filaments_dir=path.parent)
        ),
        Limits(max_records=limit),
    )


async def test_hf_scope_and_schema(personal: Path) -> None:
    hf = strategy(personal)
    assert await hf.connect(SecretStr("secret")) == "unsupported"
    assert await hf.connect(None) == "ready"
    caps = await hf.capabilities()
    assert caps.operations == {"read"} and caps.write_mode == "disabled"
    assert caps.required == {"td"} and not caps.clearable and "mass_g" not in caps.supported
    assert caps.completeness == "unknown" and caps.granularity == "product"
    with pytest.raises(LibraryUnavailable):
        await hf.observe(Scope(realm_id="hf", token="other"))
    snapshot = await hf.observe(caps.scope)
    assert not snapshot.complete
    assert snapshot.revision == hashlib.sha256(personal.read_bytes()).hexdigest()
    (row,) = snapshot.records
    assert isinstance(row, ProductMembership)
    assert row.native.locator == "{00000000-0000-4000-8000-000000000001}"
    assert row.product.key is None and not row.managed
    assert {p.name: p.value for p in row.fields} == {
        "name": "Sample A",
        "material": "PLA",
        "manufacturer": "Example",
        "td": 2.5,
        "color": "#123456",
    }
    assert await hf.check_freshness(snapshot) == "unknown"
    await hf.close()
    with pytest.raises(LibraryUnavailable):
        await hf.observe(caps.scope)


async def test_hf_atomic_write_preconditions(personal: Path) -> None:
    hf = strategy(personal)
    assert await hf.connect(None) == "ready"
    scope = (await hf.capabilities()).scope
    snap = await hf.observe(scope)
    native = snap.records[0].native
    doc = json.loads(personal.read_bytes())
    doc["Filaments"][0]["extra"] = "private"
    personal.write_text(json.dumps(doc))
    changed = await hf.observe(scope)
    assert changed.records == snap.records and await hf.check_freshness(snap) == "stale"
    assert "private" not in repr(changed)
    personal.write_bytes(personal.read_bytes() + b"\n")
    assert await hf.check_freshness(changed) == "stale"

    def state() -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in personal.parent.rglob("*") if p.is_file()}

    before = state()
    for pre in (snap.precondition, (await hf.observe(scope)).precondition):
        for result in (
            await hf.create(NativeIntent(key="sku:test"), pre),
            await hf.update(native, FieldPatch(available=False), pre),
            await hf.delete(native, pre),
        ):
            assert result.status == "rejected" and result.reason == "unsupported_operation"
    assert state() == before


async def test_td_missing_and_invalid(personal: Path) -> None:
    hf = strategy(personal)
    assert await hf.connect(None) == "ready"
    scope = (await hf.capabilities()).scope
    doc = json.loads(personal.read_bytes())
    row = doc["Filaments"][0]
    del row["Transmissivity"]
    personal.write_text(json.dumps(doc))
    missing = await hf.observe(scope)
    assert missing.diagnostics == ("missing_required_property",)
    assert missing.records[0].fields[-1].kind == "unknown"
    for invalid in (None, 0, -1, "1.0", True):
        row["Transmissivity"] = invalid
        personal.write_text(json.dumps(doc))
        bad = await hf.observe(scope)
        assert not bad.complete and bad.diagnostics == ("invalid_property",)
        assert bad.records[0].fields[-1].kind == "invalid"


async def test_incomplete_empty_and_invalid_files(personal: Path) -> None:
    hf = strategy(personal)
    assert await hf.connect(None) == "ready"
    scope = (await hf.capabilities()).scope
    item = json.loads(personal.read_bytes())["Filaments"][0]
    other = item | {"uuid": "{00000000-0000-4000-8000-000000000002}"}
    personal.write_text('{"Filaments":[]}')
    empty = await hf.observe(scope)
    assert not empty.complete and not empty.records
    for raw in [
        b"\xff",
        b"{}",
        b'{"Filaments":[],"Filaments":[]}',
        b'{"Filaments":[NaN]}',
        json.dumps({"Filaments": [item, item]}).encode(),
        *(
            json.dumps({"Filaments": [item, other | bad]}).encode()
            for bad in (
                {"Owned": False},
                {"Owned": 1},
                {"uuid": "private"},
                {"Color": "x"},
                {"Tags": [0]},
            )
        ),
    ]:
        personal.write_bytes(raw)
        with pytest.raises(LibraryUnavailable) as err:
            await hf.observe(scope)
        assert err.value.__context__ is None and str(personal) not in str(err.value)
    personal.write_text(json.dumps({"Filaments": [item, other]}))
    assert await strategy(personal, 1).connect(None) == "unavailable"
    assert len((await hf.observe(scope)).records) == 2
    personal.unlink()
    assert await hf.check_freshness(empty) == "unknown"
    assert await hf.connect(None) == "unavailable" and not personal.exists()


async def test_refuse_redirect_and_special_files(personal: Path) -> None:
    hf = strategy(personal)
    assert await hf.connect(None) == "ready"
    saved = personal.rename(personal.with_name("saved"))
    personal.symlink_to(saved)
    assert await hf.connect(None) == "unavailable"
    personal.unlink()
    personal.hardlink_to(saved)
    assert await hf.connect(None) == "unavailable"
    personal.unlink()
    os.mkfifo(personal)
    assert await hf.connect(None) == "unavailable"
    saved.replace(personal)
    directory = personal.parent
    directory.symlink_to(directory.rename(directory.with_name("moved")))
    assert await hf.connect(None) == "unavailable"


@pytest.mark.parametrize("operation", ["connect", "observe"])
@pytest.mark.parametrize("reconnect", [False, True])
async def test_inflight_result_is_discarded(
    personal: Path, monkeypatch: pytest.MonkeyPatch, operation: str, reconnect: bool
) -> None:
    hf = strategy(personal)
    assert await hf.connect(None) == "ready"
    scope = (await hf.capabilities()).scope
    entered, release = asyncio.Event(), asyncio.Event()
    inspect = HueForgeStrategy._inspect

    async def paused(self: HueForgeStrategy, timeout: int) -> InventorySnapshot:
        if not entered.is_set():
            entered.set()
            await release.wait()
        return await inspect(self, timeout)

    async def earlier() -> None:
        if operation == "connect":
            assert await hf.connect(None) == "unavailable"
        else:
            with pytest.raises(LibraryUnavailable):
                await hf.observe(scope)

    monkeypatch.setattr(HueForgeStrategy, "_inspect", paused)
    pending = asyncio.create_task(earlier())
    await asyncio.wait_for(entered.wait(), timeout=5)
    try:
        if reconnect:
            assert await hf.connect(None) == "ready"
        else:
            await hf.close()
    finally:
        release.set()
        await pending
    assert (await hf.capabilities()).access == ("ready" if reconnect else "unavailable")
