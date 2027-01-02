# From the nine waves to a working beta

[Plan #5](https://github.com/Wave-Engineering/spoolarchy/issues/5) remains the
acceptance contract. The nine waves produced a working fixture implementation.
This roadmap orders the remaining field trials. Use the existing stories and
[verification record](verification/beta-results.md) to track completion.
Keep private account details, credentials, real inventories and raw traces
out of public evidence.

## 1. Establish a trustworthy Bambu read · #16

**First experiment.** The secondary account signed in directly through
Bambu Lab with email verification. MakerWorld returned `{"hits":[]}`.
Independently check the same account in an isolated Bambu Studio profile.
Keep the primary account read-only. Leave the test inventory small until
the lifecycle experiments are complete.

1. Compare the initial Studio view and cloud response with grouping off and
   filters cleared. Add one named, single-color PLA spool in Studio. Confirm
   the new native ID, product evidence, quantity and status after refresh.
2. Edit only its note. Compare every field, then add a second physical spool
   of the same product. Record which identifiers survive edits and which
   distinguish the two units. Retire them separately and inspect both views.
3. Establish a supported service authorization path independent of the
   browser vault. Verify the expected account, failed reauthorization,
   expiry, restart and wrong-account refusal. Keep sessions transient.
4. Establish the actual list and freshness contract. Earlier offset and limit
   changes returned the same rows. Test known counts, changing inventory,
   incomplete reads and true empty. Identify independent evidence of scope,
   termination and a coherent revision or equivalent reobservation.

**Exit.** The Strategy can distinguish complete, current, correctly scoped
inventory from every uncertain read. An empty array alone never authorizes
removal. If provider evidence cannot establish this, retain diagnostics and
bring the limitation back for a scope decision. See [Bambu findings](provider/bambu.md).

## 2. Prove Bambu mutations · #16

Use only disposable test-account records. Verify the actual native operations
before implementing a writer. Studio source references disagree on update
routing. Record sanitized observations of create, single-field update, clear,
depletion and removal, including whether removal archives or deletes.
Compare Studio, fresh cloud reads and Spoolarchy for each change.

Exercise duplicate names, incomplete records, missing versus zero weight,
concurrent changes and lost acknowledgments. Induce faults in the fixture
harness where live fault injection would be unsafe. Confirm an uncertain
outcome causes fresh observation without automatic replay.

**Exit.** MV-01 and MV-02 demonstrate authenticated source CRUD, exact IDs,
correct refusal and unchanged unrelated records. Recheck Story #16 acceptance.

## 3. Prove HueForge independently · #14

Start in parallel with milestone 1. Use HueForge 0.9.4.5 and an isolated
local profile. Compare all files before and after native add, edit, unown,
remove, save, exit and reopen. Determine how UUIDs, local TD, tags, ownership
and vendor references behave. Establish exactly which entries are managed.

Prefer a supported host interface if it can enforce the contract. A file
writer requires enforceable exclusive access throughout the operation,
freshness checks, safe replacement and recovery. Test interference and
interruption. Repeat on the intended CephFS mount before claiming shared
storage support. Keep unproven environments read-only.

**Exit.** MV-03 verifies the intended membership after reopening the app,
preservation of local fields on retained entries, removal of proven surplus
and byte stability of unrelated files. See [HueForge findings](provider/hueforge.md).

## 4. Reconcile real inventories · #10

After both native Strategies qualify, run MV-05 with the secondary Bambu
account as Sovereign and a disposable HueForge library as Vassal.

| Trial | Required observation |
| --- | --- |
| Two matching spools, then one | One eligible library entry remains. Its local TD survives. |
| Missing TD or ambiguous identity | Omit or hold as specified. Never invent a value. |
| Failed or stale source read | No affected writes, especially no surplus removal. |
| Last verified spool retired | Remove the managed entry even if it carries local TD. |
| Repeat, then restart and repeat | Zero additional writes. No persistent mapping or run history. |

Use a representative sample of real product variants only after the small
cases pass. A full account copy is optional. Never copy device associations,
RFID, private notes or native record IDs to simulate equivalent stock.
An optional Bambu-to-Bambu trial can use the primary as read-only source
and the secondary as disposable destination after proving account isolation. Fixture reversal already covers MV-07.

**Exit.** The installed service reproduces the expected native results,
including reopen and no-op runs. Record evidence against the tested commit.

## 5. Finish the console and distributions · #11 and #18

**2027-01-02.** [PR #39](https://github.com/Wave-Engineering/spoolarchy/pull/39)
verified authorized export 2027-01-02.1, local font delivery and wheel/image
parity on disposable Linux inputs. The remaining console work is the manual
MV-04 review. Repeat these checks for each release candidate.

Confirm the
[approved web export](ui-brand.md), redistribution permission, digests and
font notices. Verify loaded faces, keyboard navigation, focus, actual
contrast, narrow layouts and same-origin requests. Capture sanitized states.
Run MV-04 and MV-06 against the same candidate wheel and non-root image.
Repeat the restart and Swarm checks. Verify the approved files match in both.

**Exit.** Browser and artifact checks pass with the approved export. Close
#11 and #18 only when their acceptance criteria are satisfied.

## 6. Decide beta readiness · #10 and #5

Run the [manual procedures](verification/manual-procedures.md) and full CI
against one candidate. Attach sanitized outcomes, commit and artifact digests.
Reconcile Appendix V, all deliverables and phase criteria. Run
`uv run --locked python -m tests.unit.test_verification_evidence`.
Require a passing strict check and review the evidence before closing the
beta story and plan. Publication and deployment are separate decisions.

## After beta

Prioritize attributable TD enrichment for actual coverage gaps, followed by
additional Strategies, native reverse-direction trials and pull delivery.
Keep the [manifesto](../MANIFESTO.md) invariant through each extension.
