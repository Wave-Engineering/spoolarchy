# Bambu Cloud investigation · Story 1.2

**Interactive read verified. Production access and writes blocked (Q-09, Q-14, Q-16).** The original investigation compared an operator-supplied export with Bambu Studio 2.9.2.65 source. A subsequent read-only check used the operator's authenticated MakerWorld browser session. No credentials were extracted and no inventory changes were made.

## Read evidence

The operator previously obtained an authenticated inventory page using `GET /api/v1/design-user-service/my/filament/v2?offset=0&limit=100` on makerworld.com. We examined the saved JSON body only. It contains a single root key, `hits`, with an array of objects. There is no recorded response header, pagination termination marker, account identity, total or scope revision in this artifact. A saved export might omit information from the original response.

| Fields in the supplied records | Observed JSON types | Handling |
| --- | --- | --- |
| id, createdAt, updatedAt, status, colorType | integer | IDs were distinct in the sample. Retain exact integers scoped to an account. Record timestamps do not authenticate a snapshot. |
| filamentId, filamentVendor, filamentType, filamentName, trayIdName, category, color | string | Preset IDs recur. A product needs additional evidence of variant and color. Color strings included six and eight hex digits with varying prefixes. |
| colors | string array or null | Preserve multiple colors. No single-color approximation. |
| depleted, isSupport, inPrinter | boolean | Validate lifecycle and availability semantics before use. |
| netWeight, totalNetWeight | integer or null | Null occurs on records with depleted=false. Never infer exhaustion from missing weight. |
| createType, RFID, note, devId, amsSn, slotId | string | Exclude user text and device identifiers from diagnostics. |
| displayName, deviceName | string or null | Payload data only. |
| amsId, amsType | integer or null | No identity or ownership inference. |

This describes a sample, without assuming field presence across versions. The tests use a deliberately narrow, synthetic subset. No provider error body was captured.

## Follow-up for #16 · 2027-01-01

After interactive Google sign-in through Bambu Lab, the browser displayed the authenticated JSON response for the same MakerWorld path. Comparing the parsed bodies gave the following results. We inspected no private headers or cookies.

| Offset | Limit | Observation |
| --- | --- | --- |
| 0 | 100 | Distinct numeric row IDs. The only top-level field was `hits`. |
| 0 | 20 | More rows than requested. Same ordered content as the first response. |
| 20 | 20 | Same ordered content again, including the first row. |

This contradicts the assumption that these parameters bound and advance pages on this route. A single full list is plausible. There is no evidence here of a guaranteed upper bound, completeness, owner binding or snapshot revision. Do not loop over offsets, infer a final page, or remove Vassal entries based on these responses. A browser login does not demonstrate independent Strategy authorization.

The [Studio status mapping](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudSync.cpp#L234-L244) distinguishes active (0) from info_needed (1). The web payload has a separate `depleted` flag. An active record may be depleted. An info_needed row may have preset information or lack it. Preserve unknown remaining mass independently. Neither status nor color establishes product correspondence.

The [client header](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudClient.h#L20-L30) and [implementation comment](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudClient.cpp#L140-L153) disagree about the update path. Neither proves the NetworkAgent wire request. No mutation route was tried.

The list reader in `strategies/bambu_cloud.py` stops on the first hits-only or oversized page. It returns diagnostic evidence, never an authoritative inventory. Only test doubles currently supply independent owner and revision evidence. The counted, stable multi-page case and HTTP error handling are synthetic IT-04 scenarios. The production factory, account verification, authentication lifecycle, native product correspondence and CRUD remain blocked.

## Note-edit preflight · #16

The signed-in MakerWorld list exposed a readable JSON document with no editor. The native Studio implementation provides two reasons to avoid testing a reversible note change on an incomplete record.

- [Studio's request builder](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudSync.cpp#L630-L655) includes `filamentName` on a note edit. If the series is blank it substitutes the material type. That changes the submitted name. Whether the server accepts the original empty value on restore remains unverified.
- [Studio's dispatcher](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudDispatcher.cpp#L463-L510) can fall back to creation on a 404. Spoolarchy must stop and reobserve instead. An update authorizes no creation.

No write was sent. A future controlled test needs an authorized disposable record with an existing name, verified field and restore semantics, account binding and the preconditions below. Compare native IDs, record count and all unrelated fields before and after each operation. Never infer a safe partial write from the availability of a GET.

### Read-only visibility check for Studio 2.9.2.65

The [list filter](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/DeviceWeb/device_page/src/features/filament-manager/FilamentManagerPage.tsx#L161-L183) explicitly hides archived rows. It has no corresponding exclusion for `info_needed`. Select **All**, clear filters and search, turn **Group** off and sort **Filament** descending. The [brand comparator and sort](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/DeviceWeb/device_page/src/features/filament-manager/SpoolTable.tsx#L118-L195) put blank brands ahead of alphabetic brands in that order. A distinctive existing [note is searchable](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/DeviceWeb/device_page/src/features/filament-manager/FilamentManagerPage.tsx#L26-L37). This checks visibility only. It cannot establish that Studio received the same set as MakerWorld.

## Client evidence and limits

Bambu Studio [v02.09.02.65 cloud sync](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudSync.cpp#L353-L376) describes a list with total and hits. Its [record mapping](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudSync.cpp#L168-L240) distinguishes spool ID from preset ID and treats weights as nullable grams. The [cloud client](https://github.com/bambulab/BambuStudio/blob/7aff212e8ab491fb29065973e65de5e5fe0918b8/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudClient.cpp#L53-L233) dispatches via NetworkAgent. Method names and request shapes below are client-side evidence only. NetworkAgent may use a different service contract from the web export.

| Operation | Source evidence | Gate to enable |
| --- | --- | --- |
| Connect | Client checks login. The operator uses Google SSO. | No verified third-party authorization flow, session renewal, expiry signal or stable owner lookup. Require a supported flow or authorized short-lived credential in memory, expected owner validation at access and reauth, and no account switch during a run. Never request Google credentials. |
| List | GET with offset and limit (client defaults 0 and 20) plus optional filters. | Prove scope, complete pagination, empty case, ordering and consistency under concurrent change. |
| Create | POST with serialized spool fields. | Confirm native locator, resulting record and absence of unexpected changes in an authorized disposable scope. |
| Update | PUT with numeric id in body. | Verify allowed fields, omission vs clear, concurrency preconditions, identity and unrelated data by readback. |
| Delete | DELETE accepts groups of IDs or RFIDs in the client. | Establish safe single-record targeting using native ID, removal semantics and verified post-state. Never infer a batch operation is safe. |
| Failure | Client distinguishes unavailable agent, missing login and non-success return codes. | Capture sanitized error categories and expiry behavior. A timeout after dispatch remains indeterminate. Never automatically retry mutations. |

## Decision procedure for a future controlled run

1. Require explicit operator authorization for a disposable account or identified test records. Verify expected owner and exact scope. Establish a trustworthy revision or documented quiescent window with verifiable exclusion before mutations. Keep all secrets local to the session.
2. Within configured bounds, verify offset progression, unique scoped IDs, accountable records, documented termination and agreement with any native count. Require stable snapshot semantics or evidenced quiescence and coherent repeat observation. A short page, repeated identical result or count alone cannot prove completeness. An invalid page, scope change, duplicate ID, drift or ambiguous termination blocks all Vassal writes. Exercise empty cases synthetically unless an isolated empty account is available.
3. Test one create, update and delete, including fresh preconditions and readback after each confirmed change. Verify unrelated records remain unchanged. Exercise timeout and drift with mocks. Stop on an uncertain outcome and reobserve before any further intentional action. Record redacted outcomes and remaining test effects.
4. Until these gates pass, report access or capability unavailable. Neither a list with zero hits nor an error is sufficient to authorize removal.

## Fixtures

`tests/fixtures/bambu/page.json` models the observed hits-only envelope. The empty page intentionally carries no completeness proof. `faults.json` describes test-harness events, with no claim about native status codes or wire error schema. These fixtures support future IT-04 and IT-15 work. MV-02 still needs controlled live evidence.

## Controlled mutation rehearsal · #16

Run `uv run --locked pytest tests/unit/test_bambu_mutation.py` for a synthetic
create, weight change and delete. The test keeps a second spool of the same
product throughout. Each step gets its own scope revision, dispatches once and
compares a fresh full inventory by native ID. The test provider enforces the
revision at dispatch. An absent conditional writer disables all three operations.
A rejected update never falls back to creation. A lost acknowledgment leaves
the result indeterminate, even when the provider applied the change.

The trial uses a narrow synthetic record shape. Unmapped fields are compared
using transient digests, including notes and mounting metadata. Any difference
outside the expected change, including a server-generated timestamp or a new
field on creation, prevents confirmation. Native defaults and normalization
still need independent evidence. Digests supply neither identity nor concurrency
control. The production registry has no writer or authenticated transport.

For MV-02, use a disposable manual spool in an authorized isolated scope.
Record baseline evidence before the trial. Require a fresh native ID after
creation, use only that ID to set a different positive weight, and remove only
the verified trial ID after the edit passes. Reobserve at each step and verify
the final inventory against the original baseline. Stop on any discrepancy.
Do not issue cleanup by name or automatically retry a timed-out request.
Studio edits visible in a browser demonstrate propagation only. They cannot
establish that the proxy can write.

## Inventory port with an injected reader · #16

`BambuCloudStrategy(scope, limits, read_page)` in `strategies/bambu_strategy.py`
accepts an already authorized reader owned by the caller. `connect(None)`
enables that reader locally. The adapter has no sign-in mechanism and rejects
supplied credentials. A 401 or 403 stops reads until a new connection attempt.
Reconnecting or closing discards in-flight results and prevents further page reads
from that request. Closing drops the reader reference. No production factory or native writer is
enabled.

Only a counted, fully accounted list with independent scope and revision
evidence on every page can produce a complete snapshot. Tests supply that
evidence synthetically. A hits-only browser response stays diagnostic and
exposes no unverified rows through the inventory port. Incomplete snapshots
use an internal `unverified` placeholder that must never be issued as an API
revision. Freshness requires a new verified observation. The snapshot revision
binds the attested scope and provider revision to rows sorted by native ID,
including the preset and transient digests of unmapped fields. Reordering
alone has no effect. If a provider reuses its revision after an edit, the
changed evidence still makes the snapshot stale. The digest cannot establish
authority or substitute for a conditional provider write.

Each physical unit carries its decimal inventory ID as an exact string within
its Realm. No preset, name, color or spool ID establishes cross-Realm product
identity. The planner holds these records pending correspondence evidence.
Within the synthetic trials a depleted zero-weight unit is unavailable. A
positive weight within any known capacity, active status and a negative
depletion flag indicate availability. Missing or contradictory evidence leaves
availability unknown. Opaque RGB and RGBA forms normalize to six-digit RGB.
Palettes, partial opacity and conflicting colors cannot supply a scalar color.

Run `uv run --locked pytest tests/unit/test_bambu_strategy.py` for the
read-only port, malformed or incomplete observations, freshness and rejection
of all three mutation methods. The separate synthetic mutation rehearsal above
remains isolated from this adapter.

## Milestones 1–2 · Public authorization and inventory contract review

[Bambu Lab's security white paper, §4.2.1](https://cdn1.bambulab.com/trust-center/file/bambulab-security-whitepaper-en.pdf#page=27)
describes Google as a login provider for overseas Bambu accounts. OAuth in this
direction lets a person sign in to Bambu. It establishes no delegated authority
for Spoolarchy. Studio's [MakerWorld web view](https://github.com/bambulab/BambuStudio/blob/37b8262fb69d520d4350a247476e72b22ea8a3bf/src/slic3r/GUI/WebViewDialog.cpp#L1383-L1410)
uses a first-party SSO handoff. Bambu's [third-party integration guide](https://blog.bambulab.com/updates-and-third-party-integration-with-bambu-connect/)
addresses printer workflows through Bambu Connect. None of those sources
establishes a public client registration process, consent scopes or token
lifecycle for Filament Manager.

Rechecking [Studio's client](https://github.com/bambulab/BambuStudio/blob/37b8262fb69d520d4350a247476e72b22ea8a3bf/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudClient.cpp#L107-L233)
at 37b8262 confirms the NetworkAgent boundary. The
[header](https://github.com/bambulab/BambuStudio/blob/37b8262fb69d520d4350a247476e72b22ea8a3bf/src/slic3r/GUI/fila_manager/wgtFilaManagerCloudClient.h#L20-L30)
and implementation still disagree about the update path. Ask Bambu for an
authorized inventory client contract covering owner lookup, complete reads,
revision checks, single-record writes and postconditions. Keep production
transport disabled pending evidence. No account, live request or credentials
were used for this review.

## Offline one-variable trials

Use two distinct private copies of the response body from the same authorized
account and view. Keep them outside the repository. Never collect cookies,
headers or a browser session export. Record the operator's intended change
and native ID independently. For a baseline, capture twice without edits.
For controlled trials, compare immediately before and after each separately
authorized Studio action, including restoration. Stop on unexpected drift.

From a prepared checkout, run these commands locally with your own paths and
synthetic example ID replaced. The script uses the already installed package.

```bash
uv run --offline --no-sync python scripts/compare-bambu.py before.json after.json
uv run --offline --no-sync python scripts/compare-bambu.py before.json after.json --id 123 --expect-field note
uv run --offline --no-sync python scripts/compare-bambu.py before.json after.json --expect-added 123
uv run --offline --no-sync python scripts/compare-bambu.py before.json after.json --expect-removed 123
```

- Exit 0 means the observed delta matches the requested shape. The default
  expects no change. A field trial requires that field on both sides, a changed
  value, the exact ID and no other change. A membership trial requires exactly
  the one specified addition or disappearance. Confirm field values and the
  intended native result privately in Studio. A matching delta cannot prove
  ownership, completeness, persistence, deletion or safe access.
- Exit 1 means unexpected drift, including changes to server timestamps. No
  fields are silently ignored. The comparison uses numeric inventory IDs and
  ignores row and JSON object ordering. Array order, missing vs null, nested
  changes and boolean vs numeric values matter.
- Exit 2 indicates invalid arguments or uncomparable files. Each must be a
  regular UTF-8 JSON file of at most 16 MiB with only a `hits` array, at most
  10,000 rows, unique positive int64 IDs and the current Strategy's required
  spool fields including `status`. Reject incompatible captures. Never fill
  missing fields by guessing.
- Reports contain counts, per-comparison row labels and changed field names
  from a fixed allowlist. Unknown field names are counted. Added and removed
  rows list fields present. Use `--show-ids` only for local investigation.
  It reveals exact IDs as decimal strings. Neither mode prints field values.
  Treat reports as private and retain only reviewed, sanitized findings.

Rehearse with `uv run --locked pytest tests/unit/test_bambu_exports.py`.
All fixtures are synthetic. No comparison feeds the reconciler.

## Secondary-account baseline

A direct Bambu Lab sign-in with email verification returned to a different
MakerWorld profile from the primary. Its inventory view returned
`{"hits":[]}` on the initial read and again on refresh. This confirms the
browser observation only. The page supplies no total, owner or revision.
No sign-in secret, account ID or raw personal record belongs in this report.

The [file trial](../../tests/e2e/test_file_trial.py) now replays that shape
against a populated disposable Vassal after a successful reconciliation.
A counted response scoped to a different owner and an expired session also
block without issuing an inventory revision or changing the file. Restoring
the transport alone leaves the session unauthorized. After reconnecting,
only a fresh, independently attested synthetic empty inventory retires the
last entry. Repeating the reconciliation writes nothing.

The next native observation requires a separate Studio profile signed in to
the disposable account. Verify the empty list with grouping and filtering
off. Capture the before and after response bodies for one manually added
PLA Basic Green spool, then repeat after a note-only edit. Keep all captures
outside version control. No production writer is enabled by this procedure.
