"""Partial E2E-03. Synthetic attestations and a single-owner temp file only.

Real page decoding, HF diagnostic reads, planning, execution and REST reporting.
Fixture annotations supply product evidence, page revisions and exclusive access.
Neither provider guarantees these in production. Never point at a user library.
"""

import asyncio
import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import pytest
from pydantic import SecretStr

from spoolarchy.api.app import create_app
from spoolarchy.config import (
    BambuSettings,
    HueForgeSettings,
    Limits,
    RealmDefinition,
    RuntimeConfig,
)
from spoolarchy.models import (
    Capabilities,
    FieldPatch,
    Freshness,
    InventorySnapshot,
    KnowledgeValue,
    MutationOutcome,
    NativeIntent,
    NativeRecordIdentity,
    ProductIdentity,
    ReferenceFact,
    Scope,
    WritePrecondition,
)
from spoolarchy.registry import Registration, Registry
from spoolarchy.strategies.bambu_cloud import PageReceipt
from spoolarchy.strategies.bambu_strategy import BambuCloudStrategy
from spoolarchy.strategies.hueforge import HueForgeStrategy

FIXTURES = Path(__file__).parents[1] / "fixtures"
COLUMNS = {
    "name": "Name",
    "manufacturer": "Brand",
    "material": "Type",
    "color": "Color",
    "td": "Transmissivity",
}


@pytest.mark.asyncio
@pytest.mark.skipif(os.name != "posix", reason="HF diagnostic reader requires POSIX")
async def test_disposable_file_trial(tmp_path: Path) -> None:
    root = shutil.copytree(FIXTURES / "hueforge", tmp_path / "Filaments")
    personal = root / "personal_library.json"

    def unrelated() -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and p != personal}

    before = unrelated()
    original = json.loads(personal.read_bytes())["Filaments"][0]
    identities = {original["uuid"]: "trial:pair"}
    writes: list[str] = []

    class DisposableLibrary(HueForgeStrategy):
        async def capabilities(self) -> Capabilities:
            return (await super().capabilities()).model_copy(
                update={
                    "operations": frozenset({"read", "create", "update", "delete"}),
                    "completeness": "atomic",
                    "write_mode": "exclusive",
                }
            )

        async def observe(self, scope: Scope) -> InventorySnapshot:
            observed = await super().observe(scope)
            assert not observed.diagnostics
            records = tuple(
                r.model_copy(
                    update={
                        "product": ProductIdentity(key=identities[r.native.locator]),
                        "managed": True,
                    }
                )
                for r in observed.records
            )
            return observed.model_copy(update={"records": records, "complete": True})

        async def check_freshness(self, snapshot: InventorySnapshot) -> Freshness:
            current = await self.observe(snapshot.scope)
            return "current" if current.revision == snapshot.revision else "stale"

        def change(
            self, locator: NativeRecordIdentity, patch: FieldPatch | None, pre: WritePrecondition
        ) -> MutationOutcome:
            raw = personal.read_bytes()
            if pre.scope != target.scope or pre.revision != hashlib.sha256(raw).hexdigest():
                return MutationOutcome(status="rejected", reason="stale_snapshot")
            doc = json.loads(raw)
            rows = doc["Filaments"]
            if isinstance(patch, NativeIntent):
                row = {"uuid": locator.locator, "Owned": True, "Tags": []}
                rows.append(row)
                identities[locator.locator] = patch.key
                writes.append("create")
            else:
                (row,) = (r for r in rows if r["uuid"] == locator.locator)
                if patch is None:
                    rows.remove(row)
                    writes.append("delete")
                else:
                    writes.append("update")
            if patch:
                row.update({COLUMNS[f.name]: f.value for f in patch.fields})
            staged = root / "staged.json"
            staged.write_text(json.dumps(doc), encoding="utf-8")
            staged.replace(personal)
            return MutationOutcome(status="confirmed", locator=locator)

        async def create(self, record: NativeIntent, pre: WritePrecondition) -> MutationOutcome:
            native = NativeRecordIdentity(realm_id="hf", locator="{" + str(uuid4()) + "}")
            return self.change(native, record, pre)

        async def update(
            self, locator: NativeRecordIdentity, patch: FieldPatch, pre: WritePrecondition
        ) -> MutationOutcome:
            return self.change(locator, patch, pre)

        async def delete(
            self, locator: NativeRecordIdentity, pre: WritePrecondition
        ) -> MutationOutcome:
            return self.change(locator, None, pre)

    cloud = RealmDefinition(
        id="cloud", strategy="bambu_cloud", settings=BambuSettings(expected_account_id="fixture")
    )
    target = RealmDefinition(
        id="hf", strategy="hueforge", settings=HueForgeSettings(filaments_dir=root)
    )
    template = json.loads((FIXTURES / "bambu/page.json").read_bytes())["hits"][0]
    hits = [
        dict(template, id=i, filamentName=name, status=0, netWeight=300, totalNetWeight=500)
        for i, name in enumerate(("Pair", "Pair", "Reference", "Missing", "Uncertain"), 1)
    ]
    # Explicit fixture annotations. No identity inference from names, colors or row IDs.
    evidence = {
        "1": ProductIdentity(key="trial:pair"),
        "2": ProductIdentity(key="trial:pair"),
        "3": ProductIdentity(key="trial:reference"),
        "4": ProductIdentity(key="trial:missing"),
        "5": ProductIdentity(candidates=frozenset({"trial:red", "trial:rose"})),
    }
    trial_receipt: PageReceipt | None = None
    fail_second = False
    failed_offsets: list[int] = []

    async def page(offset: int, limit: int) -> PageReceipt:
        if trial_receipt is not None:
            return trial_receipt
        if offset and fail_second:
            failed_offsets.append(offset)
            return PageReceipt(httpx.Response(503))
        data = {"hits": hits[offset : offset + min(1, limit)], "total": len(hits)}
        revision = hashlib.sha256(json.dumps(hits).encode()).hexdigest()
        return PageReceipt(
            httpx.Response(200, json=data), WritePrecondition(scope=cloud.scope, revision=revision)
        )

    class AnnotatedCloud(BambuCloudStrategy):
        async def observe(self, scope: Scope) -> InventorySnapshot:
            result = await super().observe(scope)

            return result.model_copy(
                update={
                    "records": tuple(
                        r.model_copy(update={"product": evidence[r.native.locator]})
                        for r in result.records
                    )
                }
            )

    config = RuntimeConfig(
        sovereign_id="cloud",
        realms=(cloud, target),
        facts=tuple(
            ReferenceFact(
                key="trial:" + name,
                catalog="synthetic",
                fact=KnowledgeValue(name="td", kind="known", value=value, origin="reference"),
            )
            for name, value in (("reference", 3.0), ("pair", 9.0))
        ),
    )
    registry = Registry(
        bambu_cloud=Registration(BambuSettings, lambda r: AnnotatedCloud(r.scope, Limits(), page)),
        hueforge=Registration(HueForgeSettings, DisposableLibrary),
    )
    app = create_app(config, SecretStr("trial"), registry)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://127.0.0.1:8080/api/v1/",
            headers={"Authorization": "Bearer trial"},
        ) as client,
    ):

        async def reconcile() -> dict[str, Any]:
            start = await client.post("reconciliations")
            assert start.status_code == 202
            await asyncio.wait_for(app.state.service.coordinator.wait_idle(), 3)
            latest: dict[str, Any] = (await client.get("reconciliations/current")).json()["latest"]
            assert latest["run_id"] == start.json()["active_run_id"]
            assert unrelated() == before
            return latest

        (first,) = (await reconcile())["work"]
        assert writes == ["create", "update"], first
        assert first["outcomes"] == {"confirmed": 2}
        assert {a["key"] for a in first["actions"] if a["reason"] == "identity_ambiguous"} == {
            "trial:red",
            "trial:rose",
        }
        assert any(
            o["key"] == "trial:missing" and o["reason"] == "missing_required_property"
            for o in first["omissions"]
        )
        pair, reference = json.loads(personal.read_bytes())["Filaments"]
        assert pair == {**original, "Name": "Pair"}
        assert reference["Name"] == "Reference" and reference["Transmissivity"] == 3.0
        stable = personal.read_bytes()
        writes.clear()
        hits.pop(0)
        (one_left,) = (await reconcile())["work"]
        assert one_left["planned"]["noop"] == 2
        assert not writes and personal.read_bytes() == stable
        hits.pop(0)
        fail_second = True
        failed = await reconcile()
        assert failed_offsets == [1]
        assert failed["state"] == "blocked" and not failed["source_validated"]
        assert not writes and personal.read_bytes() == stable
        fail_second = False
        hits[:] = hits[:1]
        assert (await reconcile())["state"] == "complete"
        assert writes == ["delete"]
        assert json.loads(personal.read_bytes())["Filaments"] == [reference]
        final = personal.read_bytes()
        writes.clear()
        (again,) = (await reconcile())["work"]
        assert again["verification"] == "verified" and again["planned"] == {"noop": 1}
        assert not writes and personal.read_bytes() == final

        # Rehearse the observed empty envelope after a successful run. Even a
        # writable Vassal must stay untouched until scope and completeness hold.
        empty = httpx.Response(200, json={"hits": [], "total": 0})
        other = Scope(realm_id=cloud.id, token="different-owner")
        for receipt in (
            PageReceipt(httpx.Response(200, json={"hits": []})),
            PageReceipt(empty, WritePrecondition(scope=other, revision="elsewhere")),
            PageReceipt(httpx.Response(401)),
        ):
            trial_receipt = receipt
            response = await client.get("sovereign/inventory")
            assert response.status_code == 503 and "inventory-revision" not in response.headers
            report = await reconcile()
            assert report["state"] == "blocked" and not report["source_validated"]
            assert not writes and personal.read_bytes() == final

        # A new session with fresh synthetic evidence can safely retire the
        # last entry. Repeating the run must not write the empty file again.
        trial_receipt = None
        hits.clear()
        assert (await client.get("sovereign/inventory")).status_code == 503
        assert (await client.post("realms/cloud/connect")).status_code == 200
        assert (await reconcile())["state"] == "complete"
        assert writes == ["delete"]
        retired = personal.read_bytes()
        assert json.loads(retired)["Filaments"] == []
        writes.clear()
        assert (await reconcile())["state"] == "complete"
        assert not writes and personal.read_bytes() == retired
