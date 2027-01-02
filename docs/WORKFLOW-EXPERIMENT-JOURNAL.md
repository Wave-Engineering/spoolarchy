# Workflow Experiment Journal

**Experiment:** Apply the Wave Engineering agentic SDLC methodology to Spoolarchy in a different agentic environment.  
**Started:** 2027-01-01  
**Status:** Active; observations are provisional until verified across an entire project lifecycle.

## Intent

Spoolarchy will serve as a real project and a portability experiment for [Wave-Engineering/claudecode-workflow](https://github.com/Wave-Engineering/claudecode-workflow). The goal is to preserve architectural judgment, traceability, interactive design approval, and mechanical verification while using the tools available to this agent environment rather than assuming the original custom MCP infrastructure is installed.

This journal is not Spoolarchy application state and does not amend the manifesto or override approved design decisions. It is an append-only engineering experience record. Record date, observation, evidence, adaptation, effect, and follow-up. Keep conclusions distinguishable from hypotheses. Never include secrets, account-specific filament inventory, or unrelated private information.

At the conclusion of the experiment, review and consolidate findings for handoff to the workflow project's curator. Retire or remove the active journal only by deliberate decision; preserve the useful historical record in the agreed destination.

## Entry 001 — Conception preceded explicit workflow use

**Date:** 2027-01-01  
**Observed:** An exploratory conversation about Bambu-to-HueForge inventory conversion evolved into an independent, stateless inventory proxy and a ratified twelve-axiom manifesto. The natural discussion closely resembled the conception and shaping movements of /muse.  
**Evidence:** Project manifesto and reconstructed discovery sketchbook; upstream [Muse skill](https://github.com/Wave-Engineering/claudecode-workflow/blob/main/skills/muse/SKILL.md).  
**Adaptation:** Reconstruct the pre-existing decisions with attribution, rationale and supersession, then ask the Designer to review the handoff instead of repeating discovery.  
**Effect:** Methodology can be applied retrospectively without claiming the formal workflow was executed.  
**Follow-up:** Validate the reconstruction and test whether another agent can resume from the sketchbook alone.

## Entry 002 — Tooling availability differs from method availability

**Date:** 2027-01-01  
**Observed:** The supplied DDD and Dev Spec skills refer to custom MCP tools that are not exposed in the current environment. The GitHub connector supports repository reads and writes, but no repository-creation operation was exposed; the local GitHub CLI was unauthenticated.  
**Evidence:** Available tool inventory; successful GitHub connector read of the upstream workflow repository; repository creation via the authenticated GitHub web interface, then successful connector access to the resulting public repository.  
**Adaptation:** Use connector operations for supported actions and browser interaction for the missing repository creation capability. Keep the repository as the durable project record.  
**Effect:** The method is portable independently of its original automation; tool-specific actions require translation. No custom MCP was installed.  
**Follow-up:** As formal design proceeds, map each required tool contract and check to an available equivalent or explicitly identify a gap. Do not claim tool-driven finalization passes when checks have not actually run.

## Entry 003 — Upstream documentation drift

**Date:** 2027-01-01  
**Observed:** Two apparent remnants of superseded workflow conventions were found during a targeted reference review.  
**Evidence:** [Dev Spec template §8](https://github.com/Wave-Engineering/claudecode-workflow/blob/main/docs/devspec-template.md) (blob 9f53888af1a32b6464e24417e40ba2830daed796) describes Phase-to-Epic mapping and Wave master issues, whereas the supplied Dev Spec skill explicitly defines only Plan/Phase/Wave/Story as pipeline primitives. [DDD-to-Dev-Spec protocol maintenance section](https://github.com/Wave-Engineering/claudecode-workflow/blob/main/docs/DDD-to-devspec-protocol.md) (blob 4f142104824cebc23188ee0c58c924ffbee823d0) describes /ddd accept regenerating a Dev Spec, whereas the supplied DDD skill explicitly makes it a handoff only.  
**Adaptation:** Follow the newer explicit skill contracts; use the templates for structure, not superseded taxonomy.  
**Effect:** Reading the full repository is not necessary, but following references and resolving contradictory instructions is important.  
**Follow-up:** Curator to verify upstream current branches and correct stale references when appropriate. No upstream changes made.

## Entry 004 — Preserve the human approval gates

**Date:** 2027-01-01  
**Observed:** Project concepts and manifesto have been ratified conversationally, but the formal sketchbook and Domain Model have not been approved.  
**Adaptation:** Create an issue and review branch for the design foundation. Do not imply Domain Model acceptance, Dev Spec approval, or implementation readiness. Retain the pre-close verification principle and avoid autonomous merging.  
**Effect:** Project artifacts provide a reproducible starting point for the next facilitator without overclaiming process completion.  
**Follow-up:** Record the outcome of the Designer's sketchbook review and how approval checkpoints translate between agent environments.


## Entry 005 — Delegated discovery with a retained approval gate

**Date:** 2027-01-01  
**Observed:** Designer reviewed the foundation PR, approved one-way beta scope, authorized its merge, and then explicitly delegated DDD progression without per-stage waits unless a mandatory decision arose. This differs from the default interactive checkpoint rhythm of the upstream DDD skill.  
**Adaptation:** Preserve all eight discovery stages and append-only sketchbook history. Record the facilitator's D-18–D-30 judgments as proposals, not ratified decisions; retain an explicit consolidated Designer review before /ddd accept and Dev Spec creation. Stage checkpoints were batched in one documentation review branch rather than interrupting the Designer eight times.  
**Evidence:** Foundation PR #2; discovery sketchbook appendices; formal Domain Model, draft status. Structural validation checked eight stage headings, unique IDs, event-command references, actor-command links, policy triggers, read-model references and unchanged pre-discovery sketchbook prefix. No custom DDD MCP was available or claimed to have run.  
**Effect:** Progress continued without monopolizing the Designer's attention while preserving a clear distinction between delegated discovery and approval. This is a process adaptation, not a license for future agents to silently auto-approve.  
**Follow-up:** Compare the Designer's eventual review load and corrections to the cost of eight synchronous checkpoints; consider an explicitly opt-in consolidated-review mode upstream.

## Entry 006 — Axioms made practical through a domain boundary

**Date:** 2027-01-01  
**Observed:** The ratified principle of endpoint equality exposes a difference between inventory membership, native physical units, and property knowledge. The initial direction can be scoped without committing to a pair-specific reconciler. Existing target-local TD trust and uncertain cross-endpoint identity cannot be reliably inferred from positive numbers or similar colors.  
**Adaptation:** Trace domain policies to axioms/accepted decisions; model native identity, product membership, known/unknown/cleared properties, valid complete versus incomplete snapshots, omission versus hold, and indeterminate write outcomes. Use illustrative scenario fixtures and reserve empirical provider behavior for Dev Spec spikes.  
**Effect:** The model is more testable without adding an application database or weakening authority. No live filament data or secrets enter the journal.  
**Follow-up:** Review proposed trust/identity policies and measure whether the trace from axiom to policy to requirement and test actually survives Dev Spec and implementation rather than remaining documentation only.


## Entry 007 — Consolidated review and eliminating an unnecessary responsibility

**Date:** 2027-01-01  
**Observed:** The Designer ratified the autonomous discovery decisions and agreed to the proposed division of technical-investigation versus detailed-design questions. Q-13 prompted one substantive correction: a proxy enforcing authority has no responsibility to verify the factual accuracy of otherwise valid endpoint-local data. The Designer proposed correcting/resetting his own unreliable inventory in its native application.  
**Adaptation:** Append D-31, supersede the local-trust/bootstrap portion of D-30, resolve Q-13, and update the canonical policies, property table, and worked scenario without altering the charter. Distinguish structural usability from local factual accuracy and external reference attribution.  
**Effect:** Simplifies the design: no local trust policy, persistent provenance, special migration path or startup purge. The eight-stage autonomous drafting experiment preserved the Designer's control at consolidated review. The prior concern about a valid-looking TD without known provenance is no longer a responsibility of this application.  
**Follow-up:** Preserve this decision through EARS requirements and S-13-derived verification; retain separate empirical provider safety gates. No live inventory modified. Repository merge and formal handoff remain distinct from decision ratification.


## Entry 008 — Dev Spec delegated drafting, with ratification retained

**Date:** 2027-01-01  
**Observed:** PR #4 merged; issue #3 closed; domain model and manifesto verified on main. Designer authorized autonomous Dev Spec drafting in four groups: §1–3 requirements, §4–5 design, §6–7 verification, §8 work, with cross-cutting §9. Designer independently reset their native HueForge configuration; not an application behavior.  
**Adaptation:** Plan #5 anchors the walk with type::plan. Use GitHub connector in place of unavailable workflow MCPs; do not post accepted `[ledger D-NNN]` entries for merely drafted decisions. Preserve explicit approval and no Story generation before approval. Reconcile stale template Phase/Epic/Wave Master terminology with the authoritative skill taxonomy.  
**Follow-up:** Validate all policy and requirement traces, manifest wave assignments, pre-close criteria and finalization checks; use consolidated review and ledger only after ratification.


## Entry 009 — Draft Dev Spec completed in staged commits

**Date:** 2027-01-01  
**Observed:** Requirements, design, proof plan and work decomposition drafted autonomously in four checkpoint commits. Draft contains 39 EARS requirements covering all 22 policies; 16 IT, 6 E2E, 7 MV, 21 assigned deliverables, 4 phases/9 waves/12 stories and a planned VRTM with every requirement covered by test and Story AC. Provider evidence remains a mandatory live capability gate, not asserted as tested.  
**Adaptation:** Mechanically checked policy/requirement IDs, test and Story AC coverage, wave dependencies and manifest assignments using connector-backed text checks. Seven finalization criteria inspected manually/structurally, not the unavailable devspec_finalize MCP. Documented all proposals in Appendix A; no accepted ledger entries or Story creation before Designer approval. No Plan/Wave Master issue hierarchy; Plan #5 only.  
**Effect:** All nine substantive sections available together for consolidated review while preserving draft checkpoints and approval gate. A native technical spike may close with a documented negative finding, while mandatory Phase/beta capability gates remain blocked.  
**Follow-up:** On actual consolidated approval, record individual ratified decisions in Plan ledger, revalidate and explicitly approve before backlog issue generation. No local native inventory modified.


## Entry 010 — Brand direction and second-pass review

**Date:** 2027-01-01  
**Observed:** Designer directed use of the Oak and Wave brand kit for the web UI, agreed to a versioned web-only snapshot approach, and requested a second review of the whole Dev Spec.  
**Adaptation:** Introduced product constraint CP-09, R-40, DM-22 and IT-17, and updated browser/manual/distribution verification, W7/W8 AC and VRTM. Owner-controlled visual source remains authoritative; public repository consumes only a minimal approved versioned export, no private source or unapproved assets. Appendix C records ten review findings with severity and correction. Most consequential: coherent source scope/account binding, own-write baseline advancement, real destination exclusion, duplicate/aggregation contradictions, explicit API scope revision and production artifact parity without production test strategy.  
**Evidence:** 40 requirements (all 22 domain policies), 30 verification items, 22 manifest entries, 12 Stories/9 Waves/4 Phases, 415 planned VRTM rows. Every VRTM row checked against its actual test or story AC; no invalid wave dependencies, unknown R IDs, missing requirement traces or unassigned deliverables. Exact committed snapshot verified. No domain-policy change, private brand asset transfer, live provider mutation, custom MCP finalization or implementation claim.  
**Follow-up:** Designer review remaining proposed choices; Q-09/10/14/16 require empirical native evidence; Q-17 requires specific export redistribution approval before publication. Preserve the ratified visual direction and separate finalization/approval/ledger from drafting.


## Entry 011 — Ubiquitous language and architectural change fitness

**Date:** 2027-01-01  
**Observed:** During review, the Designer considered a hypothetical HueForge plug-in that might lack passive listening, and an eventual integration that requests updates rather than receiving unsolicited writes. The existing domain separates initiation, authority, and direction of knowledge. No actual plug-in capability was established. The term endpoint was also overloaded between configured systems and REST routes. The Designer affirmed the terms Realm, Sovereign and Vassal, and proposed AX-XIII as a corollary of IV–VI.  
**Adaptation:** Record D-32 and the explicit constitutional principle “The direction of a request is not the direction of authority.” Update the live ubiquitous language and proposed contracts while preserving historical discovery text and trace IDs. Treat the scenario as a thought experiment, not a beta requirement or an assertion of HueForge SDK support.  
**Effect:** The existing model can accommodate a future authorized request mechanism without changing the authority boundary or property/projection rules. This is conceptual evidence of abstraction fitness, not empirical proof of feasibility; transport, authentication/consent and trigger semantics would still require design and verification.  
**Follow-up:** Retain existing beta scope and native evidence gates. If a future Strategy needs pull-style interaction, distinguish adapter transport from application-level reconciliation admission and preserve the same authorization, freshness and verification guarantees.

## Entry 012 — Consolidated approval and reproducible checks

**Date** 2027-01-01

**Observed** BJ approved [v0.4](https://github.com/Wave-Engineering/spoolarchy/blob/4a76aa117c1d38b15c935781ea7d726a7df71997/docs/spoolarchy-devspec.md) after the D-33 review. One concrete example clarified the difference between retaining a local TD and retaining membership after retirement of the last available spool. The example now reaches S-01, IT-06–08, E2E-03 and Story 2.2.

**Adaptation** The MCP service was unavailable. For this run the design partner used the Wave Engineering SDLC handler source at revision `39f68269827f92b6103ad14a1d3c141e190c007e` locally. Node supplied file I/O and fixed argument checks in place of Bun and Zod. The finalizer ran in validation-only mode. The approval and verification handlers wrote and read the metadata. GitHub handled commits. No handler or private workflow source was added to Spoolarchy.

**Evidence** All seven §7.2 checks passed. The handler also reported an eighth passing result with the dependency check deferred until the graph exists. Its automatic Tier 2 check detected only the manual verification trigger. Separate inspection covered all four active triggers in DM-10 through DM-13. The 415 planned trace rows matched the requirement sources and verification assignments. The committed approved blob matched the locally generated file. Plan #5 records D-001 through D-089 and [approval D-090](https://github.com/Wave-Engineering/spoolarchy/issues/5#issuecomment-8280899790). With no repository agent identity file, the ledger identifies ChatGPT as recorder and BJ as approver.

**Follow-up** Consolidated approval generated 90 individual comments. Consider a notification-friendly workflow that preserves machine-readable decision IDs and append-only history. Distinguish deferred checks from executed checks in the finalizer summary. Validate the graph after backlog creation. Provider behavior, safe writes and asset redistribution still require separate evidence.

## Entry 013 — Running the DevSpec handlers without an MCP connection

**Date** 2027-01-01

**Observation.** Entry 012 records an approval. The portability finding came from searching the organization for the tool name `devspec_approve` after the workflow repository yielded only the skill and its references. That search located the implementation in a separate repository. An agent with authorized source access could reuse the decision logic even though its environment offered no connection to the MCP service.

**What worked in this experiment**

1. Pin the handler source and shared Markdown parser to the same revision (Entry 012). The relevant files were `handlers/devspec_finalize.ts`, `handlers/devspec_approve.ts`, `handlers/devspec_verify_approved.ts` and `lib/devspec-parser.ts`.
2. Stage a disposable copy of the reviewed specification. Verify its Git blob against the reviewed commit before running any handler.
3. Run the TypeScript under Node 24 using local file adapters and fixed argument checks for this specific invocation. Omit the finalizer’s optional Plan ID so validation cannot trigger its Git commit path. Inspect the evidence for each check, including deferred checks.
4. With BJ’s explicit approval, let the approval handler write the metadata. Read it back with the verification handler. Commit through the GitHub connector and compare the resulting blob with the locally approved file. Both produced `834a8f0314030bc25079d46a1e20313eab6fba81`.

**Limits.** This run demonstrated one approval round trip. It did not test the MCP transport, full Zod validation, Bun runtime parity, automatic Git staging or protected-branch handling. The temporary adapter was specific to this run. No upstream change or reusable adapter shipped with Spoolarchy.

**Recommendation for the workflow maintainers.** Expose the parser, checks and approval writer through a shared library with a small CLI alongside the MCP service. Keep input validation common to both entry points and make repository writes explicit. Test both paths against the same fixtures, including a missing dependency graph and a missing Tier 2 deliverable. With the approval time fixed, compare the resulting Markdown bytes and per-check dispositions. That would tell us whether another agent can reproduce the decision without maintaining a separate implementation.

## Entry 014 — Backlog creation from the approved specification

**Date** 2027-01-01

**Observed** The Section 8 parser recovered four phases, nine waves and twelve Stories without warnings. Its result used numeric wave strings and dependencies such as `Story 1.1`. The upshift skill describes a separate Story ID, summary and type. Those fields were absent from the parser result. The parser's test structure also cannot preserve every qualification in a coverage line.

**Adaptation** Read stable IDs and issue types directly from approved headings and metadata. Cross-check dependencies, implementation steps, acceptance criteria and phase definitions against the parser. Use the original Markdown for the steps, tables, test coverage and criteria, and write short summaries from the approved text. Normalize wave IDs to `P1W1` form and dependency references to Story IDs. Run the workflow's acceptance gate over all issue bodies, phase checklists and Plan #5 before creation. Submit the parallel batch directly through the GitHub connector and match each response to its Story ID. GitHub assigned #8 to Story 1.1 and #7 to Story 1.2.

**Evidence** Re-read all twelve open issues and matched bodies, titles and type labels. The actual graph initialized schema v3 in a disposable directory with nine pending waves and twelve qualified issues. All 18 dependencies resolve to earlier waves. The finalizer's deferred dependency check now passes. The five upstream round-trip cases passed under a local Python harness using temporary directories and unittest in place of unavailable pytest. As in Entry 012, the TypeScript handlers ran locally with Node adaptations.

**Follow-up** Preserve stable IDs, type labels and raw test Markdown in the Section 8 parser contract. Add a round-trip fixture with out-of-order issue numbers and multiple Stories per wave. Verify that the generated graph retains the intended dependencies as well as loading successfully.

## Entry 015 — Separating an investigation from a capability

**Date** 2027-01-01

**Observed** An investigation can satisfy its acceptance criteria by documenting why a capability remains blocked. Closing the investigation issue makes its downstream Stories look ready to a dependency-only scheduler. Here the first live read confirmed the response shape while contradicting our pagination assumption.

**Adaptation** Kept the phase gate open, proceeded with the authorized offline work, and added a synthetic regression for the observed response. Left the native Strategy issue open. No private rows were needed to reproduce the discrepancy.

**Follow-up** Track required evidence separately from issue closure. Test that a negative investigation unlocks an explicitly approved independent workstream while the dependent live release remains blocked.

## Entry 016 — Parallel implementation in Wave 4

**Date** 2027-01-01

**Observed** The Bambu and HueForge Stories each had independent work behind the same inventory interface. Both could exercise reads while native write evidence remained open. An independent reviewer reproduced two prior defects while the readers were being built. A create could exceed the configured page budget for its own readback, and a preflight authorization failure appeared as a stale snapshot.

**Adaptation** Each implementer used a separate Git worktree from the same baseline. They agreed on constructor signatures early enough for the integrator to write a joint test during implementation. The reviewer reproduced the defects before fixing them in a third worktree. The integrator reviewed the patches, ran the combined suite and serialized merges against the current main tree. Only synthetic records went into version control.

**Result** The joint test changes the configured Sovereign without changing either Strategy. Both directions hold when HueForge cannot establish completeness. A subsequent unverified empty cloud response also holds, even after a successful counted read. Separate trials with historical exports exercised the same safety boundary. These tests leave native authorization, correspondence, exclusion and write verification open.

**Follow-up** Assign file ownership and a named integrator at dispatch. Track the base tree and each Story’s open evidence alongside CI results. Keep an independent test for the boundary between parallel Stories. A green branch cannot establish that a second adapter will interpret a capability the same way.

## Waves 5–9 · Parallel implementation and independent proof

**Observation.** A successful connection followed by failed reauthorization
left the old adapter usable in an early integration build. A second test
showed the engine visited Vassals in configuration order. Both components
had passed their individual tests. The tests that caught these defects used
different assumptions from the implementers about session lifetime and order.

**What changed.** Revoke admission before each connection attempt. Exercise
direct reads, edits and scheduled work after failure, then prove recovery.
Deliberately shuffle the Realm definitions. Check record content under
admission even when a provider reuses a revision. Keep those regressions at
the service and HTTP boundaries.

**Tooling.** Separate worktrees permitted independent changes to the API,
client and packaging. Interface agreements made before editing saved time.
The integration checkout needed the definitive commits after early copies.
Comparing the local Git tree with the uploaded tree and checking the tested
head and base before merge made that handoff auditable. A browser launcher
was present without its executable and the workspace lacked Docker. Running
the actual browser and image checks in CI produced repeatable evidence.

**Recommendation for workflow maintainers.** Track implementation, fixture
proof and native acceptance separately. Let a dependent Story exercise a
contract through a fixture when provider evidence is blocked. Keep live
acceptance open. A development check can prove that a release validator
rejects missing evidence even when the strict release command still fails.
Record both outcomes and the actual artifact revision.

## 2027-01-02 · Separate visual review from automated assertions

The narrow browser trial passed its document-width check while inventory
actions still required horizontal scrolling inside the table. Inspection of
the retained screenshot found the gap. The next trial checks the inventory
container itself and the accessible row and header roles after reflow.

A second distinction mattered in the native trials. An authenticated cloud
read, a change made in Studio and a simulated REST mutation exercise three
different actors. Record the actor, interface and persistence boundary for
each observation. A visual rendering of a disposable library similarly
cannot establish how the native editor will save it.
