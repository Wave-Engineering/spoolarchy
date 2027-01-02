"""Production factories remain fail-closed until native evidence is established."""

from .config import BambuSettings, HueForgeSettings, RuntimeConfig
from .registry import Registration, Registry
from .strategies.bambu_strategy import BambuCloudStrategy
from .strategies.hueforge import HueForgeStrategy


def runtime_registry(config: RuntimeConfig) -> Registry:
    return Registry(
        bambu_cloud=Registration(
            BambuSettings, lambda realm: BambuCloudStrategy(realm.scope, config.limits)
        ),
        hueforge=Registration(
            HueForgeSettings, lambda realm: HueForgeStrategy(realm, config.limits)
        ),
    )
