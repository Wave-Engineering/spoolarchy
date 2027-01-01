# Architecture

The installed entry point calls `spoolarchy.cli:main`. It reports the distribution version and exits with an error for unsupported configuration validation. Imports have no inventory or network side effects.

## Planned boundaries

Configuration selects one Sovereign and zero or more Vassals. Each Realm exposes its native inventory through the same Strategy interface. The coordinator needs a verified complete source observation before it can plan scoped changes. The planner determines membership at the target granularity, preserves valid unknown-to-source properties on retained entries, and holds ambiguous matches. Safe execution requires fresh observations and verifiable write preconditions.

The planned REST API serves the web client and other authorized callers. Native systems retain inventory. The proxy keeps operation state and interactive credentials in memory. The production package excludes test Strategies. See [the design contract](spoolarchy-devspec.md) for the full rules.
