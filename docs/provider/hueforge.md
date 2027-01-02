# HueForge personal-library investigation · Story 1.3

**Blocked for live use (Q-10, Q-14, Q-16).** Target environment reported by the operator was HueForge 0.9.4.5 on Linux. On 2027-01-01 we inspected a supplied Filaments directory archive and tested temporary copies on Linux tmpfs. We had no HueForge executable, paired instance or CephFS mount. All tests ran against disposable files. The archive predates an operator reset and cannot represent current inventory.

## Integration evidence

| Route | Evidence and limits |
| --- | --- |
| Host plugin | [0.9.2 plugin installation](https://devlog.thehueforge.com/p/hueforge-v092-release-notes) and [AutoPicker](https://shop.thehueforge.com/products/filament-autopicker-plugin) demonstrate plugin loading and an owned-library selection. The [public API announcement](https://devlog.thehueforge.com/p/is-colordrop-about-to-be-the-new) describes future availability. No supported library CRUD, passive trigger, save or reload contract was established by this review. |
| Paired LAN Sync | [0.9.4.4](https://devlog.thehueforge.com/p/hueforge-v0944-release-notes) describes opt-in pairing, library transfers and receiver confirmation. [0.9.4.5](https://devlog.thehueforge.com/p/colordrop-20-is-here) documents a fix for a timeout despite successful transfer. Do not infer deletion, unattended access or failure from silence. Respect pairing and receiver decisions. |
| JSON import/export | [0.9.3](https://devlog.thehueforge.com/p/hueforge-093-release-notes) documents a preview of additions, changes and unchanged rows. There is no verified absence-as-removal or automation contract here. |
| Offline file replacement | A single personal file could be replaced and parsed on a disposable local filesystem. Native application behavior, external exclusion, metadata preservation and deployment safety still need evidence. |

Prefer a supported host mechanism if it satisfies the same scope, mutation and verification rules. A separately deployed plugin or bridge requires design review.

## Observed file boundaries

The three inspected UTF-8 JSON documents had a root object with a `Filaments` array. The personal file contained owned records. The unowned file and sampled vendor file contained unowned records. Treat only `Filaments/personal_library.json` as a candidate managed file. Preserve every other path, including `unowned_library.json`, vendor catalogs and unrelated settings. Do not infer that a native ownership change consists solely of a write to one file.

| Key | Observed shape | Limits |
| --- | --- | --- |
| Brand, Name, Type | strings | Identity needs independent, exact product evidence. |
| Color | # followed by six hex digits | Color alone cannot distinguish variants. |
| Owned | boolean | Verify active membership after native reopen. |
| Tags | array of strings, sometimes empty, absent from some vendor rows | Preserve user metadata and unknown keys on retained entries. |
| Transmissivity | positive JSON integer or decimal in inspected rows | Beta TD must be finite and positive. Native range, precision and rejection behavior remain unverified. |
| uuid | brace-wrapped UUID string | Unique within the sampled personal file. Distinct vendor records shared a UUID and some personal and vendor IDs overlapped. |

Never match by UUID alone across files or assume a global primary key. Require scoped identity and proven correspondence. Hold ambiguous duplicates. Do not guess how new UUIDs are assigned. Observations do not establish which fields HueForge requires or which schema versions are compatible.

## File probes and results

1. Copied the 23 JSON documents in the supplied archive to a disposable directory. Added one synthetic record to the personal document, changed its TD, then removed it. Each replacement used a temporary sibling. After each operation the reopened JSON matched the expected document and all 22 unrelated JSON hashes remained unchanged. The final personal document was semantically equal to its starting state. Temporary copies were discarded.
2. The committed fixtures reproduce the UUID ambiguity using fabricated records. Run `uv run --locked pytest tests/unit/test_hueforge_evidence.py` to exercise field types, invalid TD rejection, scope isolation, sibling replacement and mode preservation. The tests reopen JSON with Python. Native reload, UI visibility, saved ownership transitions and durability across power loss remain untested.
3. On Linux an uncooperative replacement changed the path while an exclusive advisory lock remained on the original file. A missing staging file left the old bytes intact. A simulated lost acknowledgment after replace left the new bytes visible. These probes illustrate why a hash check or advisory lock alone is insufficient and why an uncertain outcome requires reobservation.

## Evidence needed before enabling writes

- Use an isolated profile and operator-approved disposable library with HueForge 0.9.4.5. Establish the exact native paths with the operator. Record unrelated file hashes and native membership before each trial. Verify native add, update, remove, save, exit and reopen, including UUID allocation, TD, tags, duplicate behavior, and any changes to the unowned file. Compare actual disk state and active UI membership after every step.
- If testing a host route, confirm the supported API version, authorization, read consistency, mutation preconditions, cancellation and timeout handling. Establish how deletion differs from import or merge. Never bypass consent.
- For a file fallback, close HueForge and establish enforceable exclusive write access across every client for the entire operation. Demonstrate interference detection and revocation on the intended mount. Validate resolved paths, ownership, permissions, ACLs, fsync, same-filesystem replacement and recovery after failure. Recheck the expected revision under exclusion and verify the actual delta. Reopen in HueForge only after releasing the maintenance window.
- Repeat on the actual CephFS deployment if proposed. A local rename probe cannot establish multi-host exclusion. Keep the Strategy read-only when safety is unproven and block beta readiness if mandatory capabilities cannot be shown. No native or mounted-library changes were performed here.

## Read-only Strategy trial · Story 2.4

Run `uv run --locked pytest tests/unit/test_hueforge.py tests/unit/test_hueforge_evidence.py`
on Linux. The tests use temporary copies of synthetic libraries. Production activation
remains disabled.

- `HueForgeStrategy` accepts a HueForge Realm definition and optional runtime limits.
  `connect(None)` checks the personal file without credentials. Each observation
  reopens that file under the resolved directory, refuses redirected paths and
  non-regular or multiply linked files, and checks for changes during the read.
  The diagnostic reader limits input to 16 MiB and the configured record count.
  A timeout stops waiting for the read. A blocked filesystem call may still finish
  in its worker thread.
- Owned records expose a Realm-scoped UUID and their native fields. A missing TD
  is unknown. Explicit null, boolean, text and nonpositive TD values are invalid.
  Invalid JSON, duplicate object keys or UUIDs, out-of-scope rows and unreadable
  files fail the observation without publishing partial records. An empty array
  still yields an incomplete observation.
- Every result has `complete=false`. Product correspondence remains unresolved
  and records stay unmanaged pending native verification. SHA-256 covers every
  byte including tags, unknown fields and formatting. A changed digest means
  stale. Equal bytes or an unavailable reread leave host freshness unknown.
- Create, update and delete return `unsupported_operation` before filesystem
  access, even with a matching revision. No write path is registered. The
  disposable replacement probes above remain separate from this Strategy.

## Field trial · 2027-01-02

The [0.9.4 community library notes](https://devlog.thehueforge.com/p/hueforge-094-release-notes)
describe subscriptions and background updates. The [official example](https://github.com/thehueforge/hueforge-community-library-example)
uses a published manifest and an example record with `Owned` false. Neither
source establishes personal ownership, conditional edits or removal semantics.
The [public plugin API announcement](https://devlog.thehueforge.com/p/is-colordrop-about-to-be-the-new)
describes a planned release. This review did not find a supported personal
library write contract. No feed was published or plugin installed.

### Compare saved snapshots for MV-03

Use isolated, offline **copies** of the entire disposable `Filaments` directory
on Linux. Close HueForge after saving and before each capture. Keep snapshots
outside the checkout. Make one native change at a time and separately record
what the UI shows after reopening. Compare baseline to saved and saved to
reopened snapshots from the repository root.

```bash
python3 -I scripts/compare-hueforge.py "$baseline" "$saved"
python3 -I scripts/compare-hueforge.py "$saved" "$reopened"
```

Each variable names a distinct directory containing the library files.
The tool reads files and prints aggregate JSON to stdout. It never emits row
IDs, filenames, tags, personal field values or hashes. It compares file bytes
by SHA-256, counts UUID additions and removals separately for personal and
unowned libraries and summarizes fields changed on retained rows. Multiple
unknown keys on one changed row count once under `other`. A byte change
without a row change can indicate reordering, formatting or top-level edits.
A missing library is reported as null, with no inferred row delta. Independently
check identity, exact expected values, permissions and related settings.

Exit 0 means comparison succeeded, even if unexpected differences occurred.
Exit 2 indicates unusable inputs. Use ordinary, static, non-overlapping
copies with no links, at most 10,000 entries, 32 nested directory levels,
16 MiB per file and 256 MiB total per snapshot. At least one personal or
unowned library must exist per snapshot. Duplicate JSON keys, non-finite
numbers and ambiguous UUIDs in either of those libraries prevent comparison.
The tool does not attest completeness, product identity or writer exclusion.

Synthetic rehearsal in `tests/integration/test_hueforge_comparison.py`
detected an added personal UUID, a retained row with changed TD, tags and
extra metadata, removal from the unowned file and a whitespace-only vendor
edit. Both copies remained byte-identical to their pre-comparison state.
Native reopen and CephFS evidence remain outstanding.

## Visual file rehearsal · 2027-01-02

The [disposable trial](../../tests/e2e/test_file_trial.py) ran against a
temporary fixture. A separate rendering of the personal library before and
after each file replacement showed the following progression.

| Step | Observed entries |
| --- | --- |
| Initial | Sample A, TD 2.5, local tag |
| Create | Sample A plus Reference, TD 3.0 |
| Update | Pair retained Sample A’s UUID, ownership, local tag and TD 2.5 despite reference TD 9.0 |
| Retire Pair | Reference remained with its original UUID and TD 3.0 |
| Retire Reference | Empty list |

The duplicate spool retirement, interrupted read and unverified empty result
produced no replacements. Neighbor files stayed byte-identical. These observations
cover the fixture writer and its synthetic identity and exclusion guarantees.
HueForge 0.9.4.5 did not open or save these files. MV-03 remains open.
