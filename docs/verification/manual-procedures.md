# Manual verification

These are acceptance procedures. A passing rehearsal covers only its stated
fixture. The live Bambu reader and CRUD, native HueForge write contract and
approved web export remain blocked. Record **blocked** wherever prerequisites
are missing. Never relax a production check to turn a blocked case into a pass.

For each case record the candidate commit, artifact digests, platform, tool
and provider versions, scope type, time, expected and observed results,
cleanup result and pass/fail/blocked decision. Use counts, synthetic examples,
HTTP statuses and redacted diagnostics. Keep the exact native ID comparison
private. Exclude account and device identifiers, tokens, addresses, private
paths, raw traces and personal inventory from shared evidence.

Run from a clean checkout after `make setup`. Use the [operator
guide](../operator-guide.md) for installation, CLI, curl helper, fresh
preconditions and shutdown. Re-enter the operator token after the example
clears it. Keep automatic triggers off. Before every live case confirm explicit
authorization, isolation, backups and exclusion. Stop on drift, uncertain
identity or outcome. Reobserve before any further intentional action. Never
attempt an automatic rollback or replay.

## MV-01 — Settings and access

1. Start the installed wheel using the disposable example without a provider
   session. Check `/healthz` for 200 and request `/api/v1/settings` without
   the operator token for 401. Check a wrong operator token the same way.
2. Sign in and compare Settings with `api settings` and `api realms` (RM-01).
   Match Sovereign, Vassals, scopes, operations, trigger values and limits.
   Check that raw paths, account IDs, reference contents and secrets are
   absent from responses, screenshots and service logs.
3. Use the Realm access control and `api realms/local/connect -X POST`.
   Inspect each inventory. Expect incomplete or unavailable reads without
   a revision on this build. Try a settings write and direct Vassal inventory
   POST on the fixture. Require refusal and unchanged data.
4. On a supported candidate, establish access for the approved account, then
   expire the test session and recheck. Require provider authorization required
   separately from operator 401. Verify no successful empty observation or
   dispatch. Reauthorize only for the expected owner. Until supported, check
   the expired fixture in MV-04 and leave live authorization blocked.

## MV-02 — Bambu Sovereign edits

1. Rehearse with `uv run --locked pytest tests/unit/test_bambu_mutation.py`.
   Before proceeding require all [Bambu evidence gates](../provider/bambu.md),
   including supported authorization and safe native preconditions. Use an
   isolated account or expressly approved disposable units. Keep Vassals
   detached for this case.
2. Establish the expected owner and a coherent baseline (RM-02). Verify
   every page, unique unit IDs, native count, termination and stable revision
   across the entire observation. Stop on a hits-only response, repeated
   page, missing owner proof or unknown completeness.
3. Follow the [conditional edit procedure](../operator-guide.md#conditional-sovereign-edits)
   with the actual supported unit fields. Create one named disposable unit.
   Require 201, confirmed outcome (RM-05), one new native ID and native
   readback. Record that exact ID locally. Reuse the old scope revision on a
   controlled fixture and require 409 with no dispatch.
4. With fresh revisions, update only the approved weight to another valid
   positive value, then delete only the same verified trial ID. Require 200
   for each. After **each** operation compare fresh API and native reads,
   including unrelated records and fields. Verify the baseline is restored.
   Check unsupported edits and expiry in isolation. Never clean up by name.

## MV-03 — HueForge Vassal conformity

1. Follow the [native evidence gates](../provider/hueforge.md) on an isolated
   HueForge 0.9.4.5 profile. Confirm native ownership, save, exit and reopen
   behavior. Record baseline hashes and metadata of all library files and
   related settings. Close HueForge. Prove exclusive access across clients.
2. Use a controlled source fixture with exact product correspondence. Include
   an available product with known TD, a new product missing required TD and
   a retained product with a valid but deliberately inaccurate local TD and
   no Sovereign TD. Include a reference fact conflicting with that local TD.
3. Reconcile, inspect RM-03 and the run report, then release exclusion and
   reopen natively. Verify the known product appears once, missing TD is
   omitted with reason, and the retained local value and tags survive.
   Verify an explicit Sovereign value overrides the retained field on update.
4. Close the app and reacquire exclusion before **each** further run. Retire
   the last eligible unit of a test product. Confirm only its managed
   membership disappears. Repeat unchanged and require zero writes. Compare
   hashes of vendor, unowned and unrelated files and inspect native state
   after each step. Record any native side effects separately.
5. On a disposable mount test interference, revocation and failed replacement.
   Require a hold or explicit uncertainty and a new observation. Release
   exclusion and discard only the test profile. A Python JSON reopen alone
   cannot pass native verification.

## MV-04 — Console and run reports

Run the synthetic browser trial in the checkout with Chrome or Chromium on
PATH. Set `SPOOLARCHY_BROWSER` to its executable if needed.

```bash
make setup
uv run --no-project --with playwright==1.51.0 python scripts/verify-browser.py
```

Review `reports/browser/` locally. For keyboard checks start the same
disposable runtime manually. Choose an unused port and enter a fresh test
token at the hidden prompt. Use the same token at `http://127.0.0.1:8081/`.

```bash
set +x
read -rs -p 'Trial token: ' trial_token && echo
TRIAL_PORT=8081 TRIAL_TOKEN="$trial_token" TRIAL_FAILURE='' .venv/bin/python -m tests.browser.server
unset trial_token
```

1. At desktop and narrow widths use only Tab, Shift+Tab, Enter, Space and
   Escape. Check names, visible focus and return from dialogs, announcements,
   readable tables, reduced motion and exact searchable long native IDs.
   Inspect the expired Realm and read-only Vassal and Settings controls.
2. Exercise fixture add, edit, cancel delete and confirmed delete. Induce a
   stale revision from a second session. Require conflict and fresh reads
   without replay. Repeat the command with `TRIAL_FAILURE=1` for the
   indeterminate case. Check distinctions between blocked, failed, stale and
   indeterminate results.
3. Compare the same-origin REST methods, revision headers and RM-04/05
   results to the screen. Reconcile and inspect status, counts, omissions and
   holds through completion. Check for unexpected requests, browser storage
   and credentials in URLs or logs. Sign out and reload. Require a new login.
4. Stop with Ctrl+C. The browser fixture discards its in-memory stores.
   Separately interrupt a controlled run with a retained disposable native
   store, restart and verify no remembered status, preserved native effects
   and fresh planning. Repeat asset, read and trigger checks on the installed
   production profile, including refused incomplete inventory.
5. Apply the [brand review](../ui-brand.md). Record the approved version,
   digests, actual loaded faces, computed color pairs and ratios, restrained
   accent, keyboard evidence and sanitized source, Vassal, settings and
   failure screenshots. Require 4.5:1 normal text and 3:1 large text and
   relevant controls. The current system preview cannot satisfy R-40.

## MV-05 — Live Bambu Cloud to HueForge

1. Require MV-02 and MV-03 to pass on this candidate. Reconfirm authorized
   cloud scope and disposable target exclusion. Never empty a real account
   to simulate a verified empty source. Use attributable TD facts for
   designated products. Compare expected membership and field precedence
   against the full baseline before allowing automatic removals.
2. Trigger once. Compare the source observation, per-Vassal plan, confirmed
   outcomes, reasons, omissions and fresh native state. Reopen HueForge
   following MV-03. Verify unrelated records, files and tags remain intact.
3. Repeat the authorized create, update and delete sequence from MV-02.
   Reconcile after each step. Check exact target deltas including retention
   while another eligible unit exists. Run unchanged, then restart and run
   again. Require zero writes on both unchanged runs and no retained ledger.
4. Revoke the isolated test session with permission. Inject any additional
   timeout or drift only in the harness. Require blocked or indeterminate
   status, no unsafe continuation and fresh observation before recovery.
   Confirm test effects and cleanup on both sides. A fixture-only pass leaves
   the live beta gate open.

## MV-06 — Distribution and deployment

1. Follow [deployment verification](deployment.md) on the same candidate.
   Run `make ci`, `make check-config`, `make verify-install` and
   `make verify-container`. Record wheel and image identities. Parse the
   example stack without deploying. Check one replica, stop-first updates,
   secret references, disjoint mounts and network restrictions.
2. Compare installed and container health, authentication, settings, reads,
   trigger status and asset responses against disposable native-format
   directories with production factories. Confirm matching refusals for
   incomplete observations, unchanged inputs, non-root container identity,
   read-only root and absence of a private state volume.
3. Compare approved manifest, notices, CSS and font hashes across both
   artifacts. Verify local serving with no private clone or external font
   requests. Record blocked checks separately. On a proposed CephFS target
   repeat MV-03 on a disposable path on that mount before permitting writes.
4. Stop trial processes and follow the deployment cleanup steps. Record any
   residual resources. Limit claims to the deployment actually verified.

## MV-07 — Role switch

1. Inspect `src/spoolarchy/ports.py`, `registry.py`, `runtime.py` and
   `core/`. Require a shared inventory interface and configuration-selected
   Sovereign. Look for provider-pair logic, role-specific adapters, hidden
   ledgers, local overrides, cleanse controls or independent Vassal edits.
2. Run `uv run --locked pytest -v tests/integration/test_wave5.py::test_it12_it16_restart_then_reverse_roles`.
   Inspect the test setup and trace. The same stores survive restart, the
   unchanged run keeps both revisions, and selecting the opposite Sovereign
   propagates its edit with Realm-scoped identity. A direct Vassal edit must
   fail.
3. In a separate disposable copy change only `sovereign_id` to `local`,
   validate, restart and inspect Settings and capabilities. Require exchanged
   roles and explicit native limitations. Stop and discard the copy. This
   demonstrates configuration neutrality only. Live reverse CRUD remains
   unverified.
