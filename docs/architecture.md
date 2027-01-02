# Architecture

## Offline activation

Run `spoolarchy check-config --config PATH` to validate TOML and any supplied JSON catalogs. The command never connects, signs in, creates a library or tests write access. A valid file establishes the intended scope only. Native Strategies must independently establish the observed scope and safety at runtime.

```toml
sovereign_id = "cloud"

[[realms]]
id = "personal"
strategy = "hueforge"
[realms.settings]
filaments_dir = "/mnt/hueforge/Filaments"

[[realms]]
id = "cloud"
strategy = "bambu_cloud"
[realms.settings]
expected_account_id = "example-account"
```

The schema defaults to version 1. It rejects unknown settings, repeated IDs, ambiguous scopes and invalid trigger intervals. The optional server, trigger and limit tables follow [§5.6](spoolarchy-devspec.md#56-configuration-and-packaging-choices). IDs are case sensitive. Account IDs and resolved absolute paths stay out of the effective settings view. Never supply credentials in TOML. The serving registry creates a disconnected Bambu Strategy and a diagnostic HueForge reader pending [provider evidence](provider-evidence.md). Tests inject a separate registry that is absent from the wheel.

## Authority and knowledge

Only `sovereign_id` chooses the Sovereign. A factory receives one immutable Realm definition without its role. Each Strategy implements the same asynchronous inventory port. Runtime capabilities declare properties, scope, granularity, completeness evidence and safe write mode. A disabled write mode, missing evidence or an unsupported operation prevents dispatch. All runs, preconditions and outcomes are transient.

Product evidence uses a documented namespace and exact code, for example `maker:123`. A Realm's native locator cannot establish product identity. Optional `[[aliases]]` entries map `alias` to `canonical` keys in one step. Omit chains and conflicting mappings. Optional `[references]` accepts a list of `files` relative to the TOML directory. Each file contains an array of attributable product facts such as the following.

```json
[{"key":"maker:123","catalog":"sample-v1","fact":{"name":"td","kind":"known","value":2.0}}]
```

Native data owners retain their inventory. A known zero mass, missing mass, invalid measurement and explicit clear have different meanings. Local properties can survive on retained entries without becoming authority elsewhere. The coordinator verifies complete observations and current write preconditions before applying any change. See [the design contract](spoolarchy-devspec.md).

## Offline planner

The coordinator entry point `build_plan` validates each observation against its own runtime capabilities. The pure planner accepts complete, accountable snapshots. It has no transport or write access. It derives a new assessment, projection and plan per target. A source failure blocks every target. An invalid target or unbounded uncertainty blocks that Realm. Bounded uncertainty holds just the candidate group. Equal native locators in different Realms supply no correspondence evidence.

A product key uses a common comparison namespace. Unmapped, differing namespaces are held conservatively. Physical units require exact shared unit evidence to project to other units. Available spools aggregate to one product when appropriate, without transferring mass. Conflicting facts, unresolved duplicate groups and unknown availability cause holds. A known product without a required property is omitted when neither the authoritative data, retained local value nor attributable reference can supply it. Explicit clears outrank local and reference values.

Actions sort by operation, product, locator and shared unit key. Creates and patches precede removals. A plan binds both observation revisions. It never authorizes a write by itself. IT-06 through IT-08 cover synthetic retirement, isolated local TD and replay to a no-op. Execution independently checks freshness before dispatch.

### Runtime admission

One InventoryService owns the process-local coordinator and Strategy instances.
Startup connects the configured realms. Each reauthorization revokes admission
to that realm before contacting its adapter. A failed handshake leaves even a
previously usable session blocked until a successful reconnect. Reads and
Sovereign edits share admission with reconciliation. Concurrent triggers fold
into one pending fresh run while direct operations report busy.

Execution takes one Sovereign observation and visits Vassals in ID order.
Each target is planned independently. Before dispatch the service checks
freshness, then verifies each effect against a fresh observation before
advancing its precondition. A failed target stops locally. Lost source
freshness prevents subsequent dispatch. Only the active and most recent
reports live in memory. Shutdown stops admission and drains active work.

## Delivery and trust boundary

The packaged web shell is public on the loopback listener. It uses the same
authenticated REST operations as a script. The operator token is supplied
outside the configuration and the server compares a digest. No provider
login is derived from operator authentication. URL-safe locators are public
handles bound to a scope. Revision tokens include normalized observed
records and native revision. The service checks the complete observation
again under admission before calling the Strategy. A lost response requires
reobservation even when the caller supplied a valid revision.

One process owns the coordinator. The [deployment profile](verification/deployment.md)
uses one replica and stop-first replacement. A second independent instance
or another native writer can still race it. An orchestration setting cannot
prove exclusion on local storage or CephFS. See the [evidence gates](provider-evidence.md).
