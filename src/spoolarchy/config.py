"""Validate the entire file before any strategy can be constructed."""

import tomllib
from pathlib import Path
from typing import Annotated, Self

from pydantic import Field, StrictBool, TypeAdapter, field_validator, model_validator

from .models import Frozen, Identifier, ProductKey, ReferenceFact, Scope, Token

type Positive = Annotated[int, Field(strict=True, gt=0, le=2**31 - 1)]


class Server(Frozen):
    host: Token = "127.0.0.1"
    port: int = Field(default=8080, strict=True, ge=1, le=65535)


class Triggers(Frozen):
    startup: StrictBool = False
    on_source_change: StrictBool = False
    periodic: StrictBool = False
    interval_seconds: Positive = Field(default=300, ge=30)


class Limits(Frozen):
    connect_timeout_seconds: Positive = 10
    operation_timeout_seconds: Positive = 30
    snapshot_timeout_seconds: Positive = 120
    max_records: Positive = 10000
    max_pages: Positive = 100


class Alias(Frozen):
    alias: ProductKey
    canonical: ProductKey


class Settings(Frozen):
    schema_version: int = Field(default=1, strict=True, ge=1, le=1)

    def scope_token(self) -> str:
        raise NotImplementedError


class BambuSettings(Settings):
    expected_account_id: Identifier

    def scope_token(self) -> str:
        return self.expected_account_id


class HueForgeSettings(Settings):
    filaments_dir: Path

    @field_validator("filaments_dir")
    @classmethod
    def check_directory(cls, path: Path) -> Path:
        if not path.is_absolute():
            raise ValueError("absolute library directory required")
        root = path.resolve()
        if root == root.parent or (root.exists() and not root.is_dir()):
            raise ValueError("invalid library directory")
        return root

    def scope_token(self) -> str:
        return str(self.filaments_dir)


class RealmDefinition(Frozen):
    id: Identifier
    strategy: Identifier
    settings: Settings = Field(repr=False)

    @property
    def scope(self) -> Scope:
        return Scope(realm_id=self.id, token=self.settings.scope_token())


class RuntimeConfig(Frozen):
    sovereign_id: Identifier
    server: Server = Server()
    triggers: Triggers = Triggers()
    limits: Limits = Limits()
    realms: tuple[RealmDefinition, ...]
    aliases: tuple[Alias, ...] = ()
    facts: tuple[ReferenceFact, ...] = ()

    @model_validator(mode="after")
    def validate_realms(self) -> Self:
        ids = {r.id for r in self.realms}
        if len(ids) != len(self.realms) or self.sovereign_id not in ids:
            raise ValueError("require unique realms and exactly one sovereign")
        scopes: set[tuple[str, str]] = set()
        roots: list[Path] = []
        for realm in self.realms:
            token = realm.scope.token
            if (realm.strategy, token) in scopes:
                raise ValueError("duplicate scope")
            scopes.add((realm.strategy, token))
            if isinstance(realm.settings, HueForgeSettings):
                path = Path(token)
                if any(
                    p in path.parents
                    or path in p.parents
                    or (p.exists() and path.exists() and p.samefile(path))
                    for p in roots
                ):
                    raise ValueError("overlapping directories")
                roots.append(path)
        aliases = {a.alias for a in self.aliases}
        if len(aliases) != len(self.aliases) or aliases.intersection(
            a.canonical for a in self.aliases
        ):
            raise ValueError("duplicate, circular or chained aliases")
        return self

    def effective(self) -> dict[str, object]:
        # Allowlist. No strategy settings, paths, identifiers of accounts or fact contents.
        return {
            "sovereign_id": self.sovereign_id,
            "server": self.server.model_dump(),
            "triggers": self.triggers.model_dump(),
            "limits": self.limits.model_dump(),
            "realms": tuple(
                {
                    "id": r.id,
                    "strategy": r.strategy,
                    "role": "sovereign" if r.id == self.sovereign_id else "vassal",
                    "scope": "configured",
                }
                for r in self.realms
            ),
        }


class References(Frozen):
    files: tuple[Path, ...] = ()


class RealmInput(Frozen):
    id: Identifier
    strategy: Identifier
    settings: dict[str, object]


class ConfigInput(Frozen):
    sovereign_id: Identifier
    server: Server = Server()
    triggers: Triggers = Triggers()
    limits: Limits = Limits()
    aliases: tuple[Alias, ...] = ()
    references: References = References()
    realms: tuple[RealmInput, ...]


def load_config(path: Path, schemas: dict[str, type[Settings]]) -> RuntimeConfig:
    with path.open("rb") as stream:
        data = ConfigInput.model_validate(tomllib.load(stream))
    realms = []
    for r in data.realms:
        schema = schemas.get(r.strategy)
        if schema is None:
            raise ValueError("unknown strategy")
        settings = schema.model_validate(r.settings)
        realms.append(RealmDefinition(id=r.id, strategy=r.strategy, settings=settings))
    facts: list[ReferenceFact] = []
    adapter = TypeAdapter(tuple[ReferenceFact, ...])
    for file in data.references.files:
        facts.extend(adapter.validate_json((path.parent / file).read_bytes()))
    return RuntimeConfig(
        sovereign_id=data.sovereign_id,
        realms=tuple(realms),
        triggers=data.triggers,
        server=data.server,
        limits=data.limits,
        aliases=data.aliases,
        facts=tuple(facts),
    )
