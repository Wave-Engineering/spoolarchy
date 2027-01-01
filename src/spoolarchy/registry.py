"""Explicit dependency injection. Configuration never imports executable code."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .config import (
    BambuSettings,
    HueForgeSettings,
    RealmDefinition,
    RuntimeConfig,
    Settings,
    load_config,
)
from .ports import InventoryStrategy


@dataclass(frozen=True)
class Registration:
    schema: type[Settings]
    factory: Callable[[RealmDefinition], InventoryStrategy] | None = None


class Registry:
    def __init__(self, **entries: Registration):
        self._entries = entries

    def check(self, path: Path) -> RuntimeConfig:
        return load_config(path, {k: v.schema for k, v in self._entries.items()})

    def create_strategy(self, definition: RealmDefinition) -> InventoryStrategy:
        registration = self._entries.get(definition.strategy)
        if not registration or not isinstance(definition.settings, registration.schema):
            raise ValueError("invalid strategy definition")
        if registration.factory is None:
            raise NotImplementedError("unsupported_operation")
        return registration.factory(definition)


BUILTINS = Registry(
    bambu_cloud=Registration(BambuSettings), hueforge=Registration(HueForgeSettings)
)
