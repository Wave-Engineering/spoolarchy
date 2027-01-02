# Spoolarchy

**Define once. Propagate everywhere.**

Spoolarchy is a stateless, strategy-driven filament inventory proxy. It reads one configured authoritative Realm (the Sovereign) and reconciles other configured Realms (its Vassals) to its truth, without maintaining its own persistent inventory.

The initial use case is Bambu Cloud → HueForge. Neither system has a privileged role in the proposed architecture: Strategies expose a common inventory interface, and configuration assigns authority.

**Development status** — The CLI validates offline configuration and serves the loopback [operator console and API](docs/operator-guide.md). Reconciliation and CRUD run against synthetic Strategies in tests. The Oak & Wave console ships with local fonts. Native synchronization remains blocked. See [architecture](docs/architecture.md) and [provider evidence](docs/provider-evidence.md).

## Build and verify

On Linux with Python 3.12, uv 0.13.15 and GNU Make, run these commands in the checkout.

```sh
make setup
uv run --locked spoolarchy --version
make ci
```

The last command runs the local portion of GitHub Actions. It writes test and coverage XML to `reports/`, builds the wheel and source distribution in `dist/`, and verifies the wheel in a disposable environment. No provider account is needed.

See [prerequisites](docs/prerequisites.md), [architecture](docs/architecture.md) and [provider evidence](docs/provider-evidence.md). Code is licensed under [Apache-2.0](LICENSE).

## Design documents

- [Manifesto](MANIFESTO.md) — ratified architectural axioms.
- [Discovery sketchbook](docs/SKETCHBOOK.md) — problem, decision ledger, and open questions.
- [Domain Model](docs/DOMAIN-MODEL.md) — ratified canonical domain model.
- [Beta Development Specification](docs/spoolarchy-devspec.md) — approved v0.4 under [Plan #5](https://github.com/Wave-Engineering/spoolarchy/issues/5).
- [Workflow experiment journal](docs/WORKFLOW-EXPERIMENT-JOURNAL.md) — observations from adapting the Wave Engineering SDLC workflow to another agent environment.

*Long live the Spoolarchy.*

See the [beta roadmap](docs/beta-roadmap.md) for the remaining native trials and acceptance criteria.

## Try the diagnostic build

Run `make check-config` to validate the synthetic example. See the
[operator guide](docs/operator-guide.md) for token setup, local startup and
curl examples. The [deployment checks](docs/verification/deployment.md)
cover the read-only container and single-replica example. Neither requires
a production account. See [web identity](docs/ui-brand.md) for the approved
export, font licenses and verification procedure.

GitHub CI also runs the browser trial, image smoke and Swarm syntax check.
The synthetic browser fixture is excluded from the installed package.
A passing build does not establish that a running native application has
saved, reloaded or accepted its inventory.

## Contributing

Start with [the contract](docs/spoolarchy-devspec.md) and attach a regression
test to each behavior change. Use disposable, synthetic records and keep
credentials and real inventory out of commits and CI. See the
[verification record](docs/verification/beta-results.md) for the current
release decision and the separate strict evidence check.
