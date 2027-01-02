"""Loopback-only UI trial with an ephemeral operator token and synthetic stores."""

import os

import uvicorn
from pydantic import SecretStr

from spoolarchy.api.app import create_app
from spoolarchy.config import RealmDefinition, RuntimeConfig, Server
from spoolarchy.models import (
    KnowledgeValue,
    MutationOutcome,
    NativeRecordIdentity,
    ProductIdentity,
    ProductMembership,
)
from spoolarchy.registry import Registration, Registry
from tests.fixtures.fake_strategy import FakeStrategy, FixtureSettings


class BrowserFixture(FakeStrategy):
    def __init__(self, definition: RealmDefinition):
        super().__init__(definition)
        if definition.id == "expired":
            self.caps = self.caps.model_copy(update={"access": "authorization_required"})
        if definition.id == "local":
            self.caps = self.caps.model_copy(update={"required": frozenset({"td"})})
        if definition.id == "cloud":
            key = "90071992547409931234"
            self.rows[key] = ProductMembership(
                native=NativeRecordIdentity(realm_id=definition.id, locator=key),
                product=ProductIdentity(key="sku:green"),
                fields=(KnowledgeValue(name="name", kind="known", value="Green <PLA>"),),
                availability="available",
            )
            uuid = "04fdbf8a-25a2-46d0-8400-089d2feef54a"
            self.rows[uuid] = ProductMembership(
                native=NativeRecordIdentity(realm_id=definition.id, locator=uuid),
                product=ProductIdentity(key="sku:amber"),
                fields=(KnowledgeValue(name="name", kind="known", value="Amber"),),
                availability="available",
            )
            if os.environ.get("TRIAL_FAILURE"):
                self.failure = MutationOutcome(status="indeterminate", reason="indeterminate")


if __name__ == "__main__":
    port = int(os.environ["TRIAL_PORT"])
    config = RuntimeConfig(
        sovereign_id="cloud",
        server=Server(port=port),
        realms=tuple(
            RealmDefinition(id=k, strategy="fixture", settings=FixtureSettings(store=k))
            for k in ("cloud", "local", "expired")
        ),
    )
    app = create_app(
        config,
        SecretStr(os.environ.pop("TRIAL_TOKEN")),
        Registry(fixture=Registration(FixtureSettings, BrowserFixture)),
    )
    uvicorn.run(app, host="127.0.0.1", port=port, access_log=False, proxy_headers=False)
