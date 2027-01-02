# Beta evidence · 0.1.0.dev0

**Release decision — blocked.** The service and console work with disposable
fixtures. Neither production Strategy can authorize an inventory write. No
live account, printer, private library or CephFS mount participated in this
verification run. No image was pushed and no service was deployed.

## Reproduce the checks

Use the [prerequisites](../prerequisites.md) and [manual procedures](manual-procedures.md).
Run `make ci` and `make check-config`. GitHub Actions additionally exercises
the browser and [distribution](deployment.md) on Linux. The strict command
`uv run --locked python -m tests.unit.test_verification_evidence` must reject
this build. A green development suite includes tests for detecting that
rejection. See [Appendix V](../spoolarchy-devspec.md) for requirement links.

The [Wave 8 build](https://github.com/Wave-Engineering/spoolarchy/actions/runs/53243111443)
on Ubuntu 24.04, Python 3.12 and Docker 28.0.4 tested commit
`823f411f323e4f00bbe6f33830b2f60c84ed85f6`. It passed 115 tests with 95%
statement coverage. Starlette reported a deprecation warning about the
HTTPX test client. The job retained JUnit, coverage, synthetic browser
screenshots, checksums, wheel and source archive. The image was runner-local.

| Artifact | SHA-256 at that revision |
| --- | --- |
| Wheel | `5dd9cfe0a6b3f4af29da7db7b30c77f0317dc1cb8a291812636faf056797e9a2` |
| Source archive | `5fff23823e7f1f815377d447d8e647eaf0ddf64de37a7450e6034d7b518db2d3` |
| Image ID | `5795d54674415c6728ca949538d7af997d6fc3fb483bf683f6d61f2613cbbbe0` |

These hashes identify that run only. For each subsequent revision use its
own verification artifact and CI log. No beta release artifact exists.

[Wave 9 CI](https://github.com/Wave-Engineering/spoolarchy/actions/runs/53243491302)
tested `be9afab3dd328991d4046e349a828308e8e95db3` and passed 121 tests with
95% statement coverage. The browser also rejected a stale edit after a
second client changed the inventory, then refreshed without replay.
The lowest measured text contrast across five sampled system-preview
elements was 14.35:1. This measures neither focus contrast nor brand assets.

| Wave 9 artifact | SHA-256 |
| --- | --- |
| Wheel | `a347b4b47917ca174fb2d310360f38611971e298d3c04e8a100339a84c4e4fd5` |
| Source archive | `5cf42cdb8e01ff6d6a9f3884610fa76e3c4dd9f861111bc5e17e5f6c4c2dfea9` |
| Image ID | `40cc6da9ee1abefdb90d90346cc6006e8b2ec0b74e9259b7c25a4e4a9e29f7c3` |

The [browser trial](../../scripts/verify-browser.py) also checks the extra
native ID criterion in #11. It searches ungrouped physical rows and uses
keyboard activation to copy both a long decimal and a UUID. The
[HTTP test](../../tests/integration/test_rest_admission.py) checks the same
UUID in two Realms with different scoped handles for #13.

The validator accounted for 415 requirement-to-check links. It reported
28 unmet entries across the checks, deliverables and phase decisions. These
entries overlap. The test count includes the two tests that verify rejection
of incomplete evidence.

## Automated scope

- IT-01–03 and IT-11–13 exercise configuration, operator authorization,
  busy admission, coalescing, restart, role selection, scoped native IDs,
  stale content under a reused revision and conditional HTTP operations.
- IT-04, IT-05 and IT-15 exercise diagnostic reads and synthetic contracts.
  [Bambu](../provider/bambu.md) and [HueForge](../provider/hueforge.md)
  record why account binding, product identity, native completeness and
  writer safety cannot be inferred from these tests.
- IT-06–10 and IT-16 cover eligibility, omission, holds, local fields,
  deterministic plans, stale reads, timeout after commit and fresh recovery.
  Review residual coverage on execution readback mismatches, shutdown,
  exceptional source edits and malformed provider responses before release.
- [E2E-01, E2E-02 and E2E-05](../../tests/e2e/test_journeys.py) use
  disposable stores. [E2E-03](../../tests/e2e/test_file_trial.py) drives
  synthetic pages through REST into a temporary native-format file.
  The fixture supplies correspondence, complete observations and exclusion.
  One remaining spool retains local TD. A failed page prevents writes.
  Verified final retirement removes the entry and a repeat makes no change.
  Neighboring fixture files stay byte-identical.
- [E2E-04](../../scripts/verify-browser.py) covers operator entry, source edits,
  read-only views, historical status, expired access and an uncertain result
  with a single POST. IT-17 covers [web identity](../ui-brand.md).
  IT-14 and E2E-06 exercise the same installed API checks twice in each runtime.
  Both compare installed assets against the reviewed export.

## Manual and environmental gates

| ID | Status | Evidence |
| --- | --- | --- |
| MV-01 | Partial | Loopback curl and isolated wheel checks saw health 200, settings 401 without credentials, settings 200 with credentials, both inventory calls 503 without revision, local connect 200 and run admission 202. Provider session expiry remains synthetic. |
| MV-02 | Blocked | The curl create, explicit clear and delete sequence confirmed all three fixture outcomes. No approved native session, disposable account binding or Bambu Studio 2.9.2.65 CRUD proof. |
| MV-03 | Blocked | Disposable files exercised with synthetic guarantees. No HueForge 0.9.4.5 save/reopen, exclusion or shared filesystem verification. |
| MV-04 | Partial | Chromium exercised fixture operations and status over authenticated REST. Manual keyboard and full accessible contrast review remain open. |
| MV-05 | Blocked | Requires both native contracts and a separately authorized controlled trial. No live propagation attempted. |
| MV-06 | Pass | Installed wheel and non-root read-only container each blocked unverified reads across restart, kept fixture files unchanged and retained no report. Swarm parser passed. The packaged export and served bytes matched. Scope excludes CephFS. |
| MV-07 | Pass | Inspected port, registry, runtime and core. Reversed only sovereign_id in a disposable example. Both role assignments had disabled native writers and returned 503. Fixture reversal retained native state and produced a no-op after restart. This verifies architecture only. |

## Deliverable review

| ID | Status | Evidence |
| --- | --- | --- |
| DM-01 | Pass | [README](../../README.md) includes build, diagnostic scope and contribution guidance. |
| DM-02 | Pass | [Makefile](../../Makefile) and shared CI script exercised. |
| DM-03 | Pass | [CI](../../.github/workflows/ci.yml) built and retained evidence on the tested head. |
| DM-04 | Partial | Automated suite runs. Native cases remain open. |
| DM-05 | Pass | JUnit XML in the verification artifact. |
| DM-06 | Pass | Coverage XML and missed-line report in the CI artifact and log. |
| DM-07 | Pass | [Changelog](../../CHANGELOG.md) records unreleased behavior. |
| DM-08 | Partial | Appendix V records remaining acceptance gaps. |
| DM-09 | Pass | [Operator guide](../operator-guide.md) and curl trials. |
| DM-10 | Pass | Seven procedures documented. Execution status appears above. |
| DM-11 | Pass | [Architecture](../architecture.md) describes authority, admission and failure behavior. |
| DM-12 | Pass | Distribution and stack checks documented and executed in CI. |
| DM-13 | Pass | [Prerequisites](../prerequisites.md) reviewed against the Linux build. |
| DM-14 | Pass | Wheel installed outside the checkout and source archive built. |
| DM-15 | Partial | [Provider investigations](../provider-evidence.md) document native blockers. |
| DM-16 | Pass | Local image built, started twice, checked and removed in CI. |
| DM-17 | Partial | Protected API and branded console work. Live operations and manual review remain open. |
| DM-18 | Pass | [Example configuration](../../examples/spoolarchy.toml), synthetic facts and stack parsed. |
| DM-19 | Partial | This record identifies unexecuted live cases. |
| DM-20 | Pass | [Apache-2.0](../../LICENSE) covers application code. |
| DM-21 | Pass | [Isolated installation](../../scripts/verify-install.sh) and loopback API smoke passed. |
| DM-22 | Pass | [Authorized export](../ui-brand.md), verified hashes, packaged font licenses and rendered roles. |

## Definition of done

| ID | Status | Evidence |
| --- | --- | --- |
| P1 | Blocked | Foundation is tested. Provider investigations have unresolved mandatory findings. |
| P2 | Partial | Generic runtime and planning exercised. Native adapters lack proven writes. |
| P3 | Partial | REST, branded UI and diagnostic artifacts exercised. Manual UI review remains open. |
| P4 | Blocked | Native and manual acceptance incomplete. |
| Global | Blocked | Keep the beta plan open. No release, publication or deployment. |

## Field trial follow-up

[Keyboard CI](https://github.com/Wave-Engineering/spoolarchy/actions/runs/53266853901)
verified the preview on desktop and narrow layouts with row-specific
accessible names, keyboard cancellation and focus restoration. Minimum
sampled text contrast was 9.17:1 and sampled keyboard focus contrast was
17.22:1. The expanded set of samples differs from Wave 9. MV-04 remains
partial pending manual inspection. Those ratios describe the earlier system fonts.

The [cloud comparison](../provider/bambu.md) reproduced the expected
no-change and one-note delta on temporary copies of a historical export.
The [library comparison](../provider/hueforge.md) distinguished identical
trees from an alternate historical personal file and reported unchanged
neighbors. Neither exercise used the current native applications. The new
browser baseline and regression trial strengthen refusal evidence without
changing the release decision.

## Oak & Wave acceptance · 2027-01-02

[Run 53268853860](https://github.com/Wave-Engineering/spoolarchy/actions/runs/53268853860)
tested `1a4067b94380292cdb1e7c80969257101b3ce5e1` with export
`2027-01-02.1`. All 139 tests passed with 95% statement coverage. Chromium
loaded the three local faces and verified computed token roles. Minimum
sampled ratios were 10.59:1 for text, 5.39:1 for control borders and
10.35:1 for keyboard focus. The source, Vassal, read-only settings,
uncertain outcome, expired access and narrow dialog screenshots showed
a dark surface, restrained gradient rule and explicit text status.
Review of the narrow source screenshot identified horizontally displaced
actions. The follow-up stacks cells and checks inventory width and roles.

The wheel and Docker 28.0.4 image matched the pinned manifest, notices,
stylesheet and fonts. Both served the expected bytes over loopback on
initial start and restart. Swarm syntax passed. This verifies packaging
on disposable Linux inputs only. The image was removed after testing.

- Wheel SHA-256 `d5e147724d9a4c990949b2af6d49c7e5426f3f2e07b61a853886e61a613e966e`
- Local image ID `sha256:8a4f49c19bd06d82a62240ae1f71f0f66ca428342c0452a36d0230740a08e15b`

The [visual file rehearsal](../provider/hueforge.md) did not exercise the
native editor. Live API mutation and native persistence remain unverified.
