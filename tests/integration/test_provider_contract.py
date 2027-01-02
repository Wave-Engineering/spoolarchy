"""IT-15. Exercise both adapters through the public port in either role."""

import json
import os
import shutil
from pathlib import Path

import httpx
import pytest

from spoolarchy.config import BambuSettings, HueForgeSettings, RealmDefinition
from spoolarchy.core.plan import build_plan
from spoolarchy.models import (
    FieldPatch,
    KnowledgeValue,
    NativeIntent,
    PhysicalInventoryUnit,
    ProductMembership,
    WritePrecondition,
)
from spoolarchy.ports import InventoryStrategy
from spoolarchy.registry import BUILTINS, Registration, Registry
from spoolarchy.strategies.bambu_cloud import PageReceipt
from spoolarchy.strategies.bambu_strategy import BambuCloudStrategy
from spoolarchy.strategies.hueforge import HueForgeStrategy
from tests.fixtures.inventory import CAPS, row, snap, td

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX HueForge reader")
SAMPLES = Path(__file__).parents[1] / "fixtures"
LARGE_ID = 2**53 + 1


@pytest.mark.asyncio
@pytest.mark.parametrize("sovereign", ["cloud", "personal"])
async def test_it15_scoped_observations_in_either_role(tmp_path: Path, sovereign: str) -> None:
    library = shutil.copytree(SAMPLES / "hueforge", tmp_path / "Filaments")
    original = {p: p.read_bytes() for p in library.rglob("*.json")}
    path = tmp_path / "config.toml"
    path.write_text(f"""
    sovereign_id = "{sovereign}"
    [[realms]]
    id = "personal"
    strategy = "hueforge"
    [realms.settings]
    filaments_dir = {json.dumps(str(library))}
    [[realms]]
    id = "cloud"
    strategy = "bambu_cloud"
    [realms.settings]
    expected_account_id = "synthetic-owner"
    """)
    cfg = BUILTINS.check(path)
    for definition in cfg.realms:
        with pytest.raises(NotImplementedError):
            BUILTINS.create_strategy(definition)

    reads: list[int] = []
    verified = True

    def cloud(definition: RealmDefinition) -> InventoryStrategy:
        async def read(offset: int, limit: int) -> PageReceipt:
            reads.append(offset)
            if not verified:
                return PageReceipt(httpx.Response(200, json={"hits": []}))
            # Deliberately duplicate the personal row's descriptive fields.
            # Neither this coincidence nor the account's native IDs prove a product.
            item = {
                "id": LARGE_ID,
                "filamentVendor": "Example",
                "filamentName": "Sample A",
                "filamentType": "PLA",
                "filamentId": "TEST",
                "color": "#123456FF",
                "colors": None,
                "netWeight": 200,
                "totalNetWeight": 250,
                "depleted": False,
                "status": 0,
            }
            return PageReceipt(
                httpx.Response(200, json={"hits": [item], "total": 1}),
                WritePrecondition(scope=definition.scope, revision="test-v1"),
            )

        return BambuCloudStrategy(definition.scope, cfg.limits, read)

    registry = Registry(
        bambu_cloud=Registration(BambuSettings, cloud),
        hueforge=Registration(HueForgeSettings, HueForgeStrategy),
    )
    adapters = {d.id: registry.create_strategy(d) for d in cfg.realms}
    observations = {}
    capabilities = {}
    for d in cfg.realms:
        strategy = adapters[d.id]
        assert await strategy.connect(None) == "ready"
        observation = await strategy.observe(d.scope)
        caps = await strategy.capabilities()
        assert caps.scope == observation.scope == d.scope
        assert caps.operations == {"read"} and caps.write_mode == "disabled"
        assert len(observation.records) == 1
        record = observation.records[0]
        assert record.native.realm_id == d.id and record.product.key is None
        if d.id == "cloud":
            assert isinstance(record, PhysicalInventoryUnit)
            assert record.native.locator == str(LARGE_ID)
            assert observation.complete
        else:
            assert isinstance(record, ProductMembership)
            assert record.native.locator == "{00000000-0000-4000-8000-000000000001}"
            assert not observation.complete
        observations[d.id] = observation
        capabilities[d.id] = caps

        pre = observation.precondition
        fields = (KnowledgeValue(name="name", kind="known", value="test"),)
        outcomes = [
            await strategy.create(NativeIntent(key="test:a", fields=fields), pre),
            await strategy.update(record.native, FieldPatch(fields=fields), pre),
            await strategy.delete(record.native, pre),
        ]
        assert all(
            o.status == "rejected" and o.reason == "unsupported_operation" for o in outcomes
        )

    source = cfg.sovereign_id
    (target,) = set(adapters) - {source}
    plan = build_plan(
        observations[source],
        observations[target],
        source_capabilities=capabilities[source],
        target_capabilities=capabilities[target],
    )
    reason = "source_incomplete" if source == "personal" else "target_incomplete"
    assert [(a.action, a.reason) for a in plan.actions] == [("hold", reason)]
    assert reads == [0]

    # A writable, complete fixture isolates the identity check from the
    # incomplete HueForge observation. No proven product means no retirement.
    protected = snap("b", row("b", "test:owned", td(2), locator=str(LARGE_ID)))
    ambiguous = build_plan(
        observations["cloud"],
        protected,
        source_capabilities=capabilities["cloud"],
        target_capabilities=CAPS,
    )
    assert [(a.action, a.reason) for a in ambiguous.actions] == [("hold", "identity_ambiguous")]

    # Reuse the exact same instances. A newly empty, unverified result must
    # neither inherit the last good revision nor authorize a retirement.
    verified = False
    cloud_strategy = adapters["cloud"]
    unverified = await cloud_strategy.observe(observations["cloud"].scope)
    assert not unverified.complete and not unverified.records and unverified.diagnostics
    assert unverified.revision != observations["cloud"].revision
    current_caps = await cloud_strategy.capabilities()
    assert current_caps.completeness == "unknown"
    held = build_plan(
        unverified,
        protected,
        source_capabilities=current_caps,
        target_capabilities=CAPS,
    )
    assert [(a.action, a.reason) for a in held.actions] == [("hold", "source_incomplete")]
    assert reads == [0, 0]
    for strategy in adapters.values():
        await strategy.close()
    assert original == {p: p.read_bytes() for p in library.rglob("*.json")}
