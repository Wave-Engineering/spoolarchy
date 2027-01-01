# Spoolarchy

**Define once. Propagate everywhere.**

Spoolarchy is a proposed stateless, strategy-driven filament inventory proxy. It reads one configured authoritative Realm (the Sovereign) and reconciles other configured Realms (its Vassals) to its truth, without maintaining its own persistent inventory.

The initial use case is Bambu Cloud → HueForge. Neither system has a privileged role in the proposed architecture: Strategies expose a common inventory interface, and configuration assigns authority.

**Status:** BJ approved the beta DevSpec v0.4 on 2027-01-01. No production application or installation instructions exist yet.

## Design documents

- [Manifesto](MANIFESTO.md) — ratified architectural axioms.
- [Discovery sketchbook](docs/SKETCHBOOK.md) — problem, decision ledger, and open questions.
- [Domain Model](docs/DOMAIN-MODEL.md) — ratified canonical domain model.
- [Beta Development Specification](docs/spoolarchy-devspec.md) — approved v0.4 under [Plan #5](https://github.com/Wave-Engineering/spoolarchy/issues/5).
- [Workflow experiment journal](docs/WORKFLOW-EXPERIMENT-JOURNAL.md) — observations from adapting the Wave Engineering SDLC workflow to another agent environment.

*Long live the Spoolarchy.*
