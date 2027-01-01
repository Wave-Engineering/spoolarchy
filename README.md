# Spoolarchy

**Define once. Propagate everywhere.**

Spoolarchy is a proposed stateless, strategy-driven filament inventory proxy. It reads one configured authoritative inventory and reconciles other configured endpoints to its truth, without maintaining its own persistent inventory.

The initial use case is Bambu Cloud → HueForge. Neither system has a privileged role in the proposed architecture: endpoint strategies expose a common inventory interface, and configuration assigns authority.

**Status:** design and domain discovery. No production application or installation instructions exist yet.

## Design documents

- [Manifesto](MANIFESTO.md) — ratified architectural axioms.
- [Discovery sketchbook](docs/SKETCHBOOK.md) — draft problem, decision ledger, and open questions.
- [Workflow experiment journal](docs/WORKFLOW-EXPERIMENT-JOURNAL.md) — observations from adapting the Wave Engineering SDLC workflow to another agent environment.

*Long live the Spoolarchy.*
