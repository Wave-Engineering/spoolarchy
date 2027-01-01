# Spoolarchy — Domain Model

**Method:** Event Storming (Domain-Driven Design)  
**Date:** 2027-01-01  
**Participants:** BJ (Designer, established design and delegated discovery), ChatGPT (facilitator)  
**Status:** Domain decisions ratified by Designer (2027-01-01); Q-13 resolved by D-31. Original model merged via PR #4; /ddd accept-equivalent handoff verified. D-32 and D-33 clarify terminology, initiation and authority during Dev Spec review. Beta behavior is unchanged.

**Sources:** [Ratified manifesto](../MANIFESTO.md), [Discovery sketchbook](SKETCHBOOK.md), upstream [Domain Model template](https://github.com/Wave-Engineering/claudecode-workflow/blob/main/docs/Domain-Model-template.md) and [DDD→Dev Spec protocol](https://github.com/Wave-Engineering/claudecode-workflow/blob/main/docs/DDD-to-devspec-protocol.md). AX-I through AX-XIII reference the corresponding Roman-numbered axioms. Decision IDs remain stable across review; the append-only sketchbook records ratification and supersession.

**Scope of validation:** Initial Bambu Cloud → HueForge beta. Role-neutral architecture is mandatory; actual reverse-direction E2E, additional strategies and automated remote enrichment are deferred. This is a domain model, not an implemented API/schema or assertion that native provider behavior has been verified.

## Table of contents

1. [Decisions Made](#1-decisions-made)
2. [Domain Context](#2-domain-context)
3. [Domain Events](#3-domain-events)
4. [Commands](#4-commands)
5. [Actors](#5-actors)
6. [Policies](#6-policies)
7. [Aggregates](#7-aggregates)
8. [Read Models](#8-read-models)
9. [Open Questions](#9-open-questions)
10. [DDD → Dev Spec Translation Map](#10-ddd--dev-spec-translation-map)
11. [Appendix A: Event Catalog](#appendix-a-event-catalog)
12. [Appendix B: Worked Scenarios](#appendix-b-worked-scenarios)

## 1. Decisions Made

### 1.1 Accepted decisions carried forward

The append-only [sketchbook](SKETCHBOOK.md#decisions) retains complete decision text, attribution and rationale. D-01 and D-07 are historical/superseded in scope or implementation; subsequent entries control.

| ID | Title | Decision | Status |
| --- | --- | --- | --- |
| D-01 | Initial problem: Bambu to HueForge | Investigate exporting the cloud Filament Manager inventory into the personal HueForge library. | Scope superseded by D-03 |
| D-02 | Only populated, defensible target records | Do not import a filament into HueForge without a defensible TD value; retain unmatched items in reporting. | Accepted |
| D-03 | Generalize to a filament inventory proxy | One arbitrary configured inventory SoT drives multiple configured realms; Bambu is the first strategy rather than a hardcoded authority. | Accepted |
| D-04 | Authoritative, one-way distribution | Exactly one SoT; vassal drift is corrected without interactive conflict negotiation or merging vassal knowledge back into the source. | Accepted |
| D-05 | No persistent application inventory | No application-owned inventory database or persistent reconciliation ledger. | Accepted |
| D-06 | Python application plus container | Package a platform-conscious Python application, with an OCI container as an additional distribution method. | Accepted |
| D-07 | Initial strategy split (superseded) | Initially proposed role-specific source and vassal capability interfaces. | Superseded by D-08 |
| D-08 | One role-neutral strategy interface | One strategy interface exposes inventory CRUD; configuration assigns the source/vassal role. The reconciliation engine owns the authority policy. | Accepted |
| D-09 | Declarative, immutable startup configuration | Each realm selects a strategy and supplies its required configuration. One explicit source designation identifies the authoritative realm. No settings CRUD in the running portal. | Accepted |
| D-10 | REST-first, thin client | Expose source inventory CRUD, realm inspection, and effective settings through REST; the web client uses the same contract as scripts and agents. | Accepted |
| D-11 | No application-persisted secrets | Interactive credentials remain in memory; any durable secret management is external and operator-controlled. | Accepted |
| D-12 | Preserve realm-local unknown-to-source properties | Preserve a matched realm's supplemental property when the source has no authoritative value; never propagate the vassal's value to another realm. An explicit authoritative value or clear is distinct from an unknown property. | Accepted |
| D-13 | Fail closed on uncertain inventory | No vassal mutation from an incomplete, invalid or failed source snapshot; an authentic complete empty snapshot remains authoritative. | Accepted |
| D-14 | Deterministic reconciliation | Equivalent snapshots produce deterministic results; converged realms receive no unnecessary writes; interrupted operations re-read actual state. | Accepted |
| D-15 | Name and architectural charter | The project is Spoolarchy, a filament inventory proxy. The twelve-axiom manifesto governs design and requires explicit amendment for exceptions. | Accepted |
| D-16 | Adopt the existing SDLC methodology | Use the Wave Engineering workflow's discovery, Domain Model, Dev Spec, verification and backlog structure, adapting its tooling where unavailable. Maintain an experiment journal. | Accepted |
| D-17 | Bound the MVP to Bambu → HueForge | The initial MVP/beta validates Bambu Studio's cloud Filament Manager as the source of truth and HueForge's personal inventory as a vassal. The reverse direction, additional realm strategies, and automated remote metadata enrichment (e.g., community TD sources) are post-beta work. | Accepted |


### 1.2 Ratified discovery decisions

The Designer ratified D-18–D-30 on 2027-01-01, with the local-data trust portion of D-30 superseded by D-31. See the [ratification ledger](SKETCHBOOK.md#consolidated-designer-ratification). The corresponding policies and scenarios establish operational detail.

| ID | Ratified decision | Addresses | Axiom trace |
| --- | --- | --- | --- |
| D-18 | Distinguish product from physical inventory unit | Q-01 | AX-III, V, VI |
| D-19 | Require defensible identity before mutation | Q-01, Q-04 | AX-II, IV, V, VIII |
| D-20 | Distinguish complete retrieval from representational gaps | Q-02 | AX-I, V, VII |
| D-21 | Use explicit knowledge and authority semantics | Q-03 | AX-V, VI |
| D-22 | Preserve valid local values; constrain enrichment | Q-03, Q-04 | AX-I, IV, V, VI |
| D-23 | Define managed scope and handle uncertain deletions conservatively | Q-04 | AX-IV, V, VII |
| D-24 | Make materialized projections role-neutral | Q-01, Q-08 | AX-I, III, V |
| D-25 | Use a single admitted reconciliation against fresh observations | Q-05, Q-06 | AX-II, VIII, IX |
| D-26 | Validate plan freshness and halt unsafe writes | Q-05 | AX-IV, VII, VIII |
| D-27 | Use corrective convergence, not rollback or blind replay | Q-05 | AX-II, VII, VIII |
| D-28 | Separate initiating authority from execution | Q-07 | AX-I, III, IX, X, XI, XIII |
| D-29 | Expose transient status and outcomes; retain no implicit history | Q-05, Q-06 | AX-II, V, VII, X, XI |
| D-30 | Keep the first beta realistic; local-trust/bootstrap portion superseded by D-31 | Q-03, Q-08, Q-10 | AX-II, III, V, VI |
| D-31 | Preserve structurally valid realm-local values without judging factual correctness; operator owns native data cleanup | Q-03, Q-13 | AX-I, II, IV, V, VI, XII |
| D-32 | Distinguish Realm, Sovereign and Vassal; initiation is independent of authority | AX-XIII; D-28 | AX-I, III, IV, V, VI, IX, X, XIII |
| D-33 | Separate inventory membership from property authority on retained entries | D-18, D-22, D-23, D-31 | AX-IV, V, VI, VII |

## 2. Domain Context

### 2.1 Project overview and bounded context

Spoolarchy distributes one authoritative filament inventory to configured realms. The bounded context is **inventory authority and representational reconciliation**, not fabrication, print jobs or accounting. The proxy reads native inventory through interchangeable strategies, validates the source, derives a vassal-specific projection of its authority, computes scoped changes and applies the same generic algorithm to each target. Vassal enrichment never feeds back to the source or to another target.

In scope: immutable realm configuration, one source designation, source inventory CRUD for authorized users/clients, inventory observation, eligibility/projection, deterministic reconciliation, outcome inspection, local reference enrichment. A thin UI uses the same REST operations as other clients. Beta proves Bambu Cloud→HueForge with local/reference TD and synthetic strategy role reversal. Zero or more vassals are valid in principle (source-only observation/CRUD service; no vassal changes); actual beta E2E includes one vassal. Role assignment is config, never a special Bambu→HueForge code path.

Non-goals: durable application-owned inventory/history/secret store; bidirectional merge and runtime settings CRUD; printer/slicer control, usage history, cost or purchasing; automated remote enrichment, additional real adapters, actual HF→BS E2E in beta. No implicit approval dialog for each reconciliation; safety derives from validated truth, scope, authority and evidence.

### 2.2 Actors

| ID | Actor | Responsibility |
| --- | --- | --- |
| A-01 | Operator (human) | Chooses startup config and managed scope; maintains native realm-local data outside Spoolarchy; initiates authorization, source CRUD, reconciliation and queries. Human review of design is not a runtime conflict-approval gate. |
| A-02 | Authorized API client (script/agent/web UI) | Acts within granted operator permissions; same REST operations and validation, never accesses vassal mutation or configuration changes directly. |
| A-03 | Scheduler / lifecycle trigger (system) | Requests reconciliation when configured lifecycle/periodic or confirmed source-change policy fires; never edits inventory. |
| A-04 | Proxy orchestrator (system) | Validates configuration, authorizes operations, serializes mutations, reads canonical observations, projects, computes changes, verifies outcomes and exposes diagnostics. |
| A-05 | Configured realm (external system via strategy) | Holds native durable inventory, reports observations/capabilities and returns mutation outcomes. SoT or vassal is configuration-assigned; role does not define a separate implementation. |
| A-06 | Reference input (external data, not an authority or runtime command actor) | Provides supplied/vetted product facts and attribution for projection. May be a mounted vendor catalog; remote retrieval deferred. |


### 2.3 Core problem

A physical spool record is not synonymous with a product-level inventory entry. Multiple tools represent the same ownership and material properties with different granularity and knowledge. Copying native bytes risks duplicate products, false stock, invalid optical properties, destruction of local knowledge or deletion upon retrieval failure. One reliable source and explicitly scoped target projections eliminate competing authority without pretending all representations are lossless.

### 2.4 Ubiquitous language

- **Realm:** an independently configured inventory-bearing system instance with its own native data and scoped identity. A Realm is role-neutral.
- **Sovereign (source of truth / SoT):** exactly one Realm designated by configuration as the authority for in-scope inventory membership and properties it knows. Its known value or explicit clear takes precedence; unknown is not a command.
- **Vassal:** any other configured Realm, subject to the Sovereign within managed inventory jurisdiction and independent outside it. Zero or more Vassals are valid.
- **Strategy:** a role-neutral adapter used to observe and mutate a Realm. Capability information expresses representation and safety limits, not hierarchy.
- **Endpoint:** an API endpoint in the conventional technical sense, not a configured Realm.
- **Initiation:** the mechanism or authorized actor requesting reconciliation; distinct from authority. AX-XIII permits future Vassal-initiated reconciliation without reversing knowledge flow. No additional actor, command, trigger, API route or behavior is required for beta.
- **Inventory membership:** availability asserted by authoritative records within scope. A product can have several physical units or product-level membership without unit data. A known exhausted/retired unit is unavailable; unknown mass is not evidence of exhaustion.
- **Property authority:** the Sovereign determines known values and explicit clears. On a retained entry, an unknown property leaves a structurally valid local value in place. A local value can satisfy a representation requirement but cannot establish membership (D-33).
- **Scoped projection:** eligible vassal representation derived from a valid source snapshot, structurally valid local knowledge and attributable supplied facts; never a new source. Local validity means present, structurally admissible and representable under native constraints, not verified factual accuracy or historical provenance. A plausible but inaccurate local value is preserved for unknown source fields.
- **Reconciliation:** compare projection to observed managed membership; determine create, patch, remove, no-op and hold; apply and verify using current observations.
- **Hold:** intentional non-mutation of uncertain/unusable scope or records, clearly reported as not fully reconciled. **Omission:** known inability to project an authoritative product validly; must not be advertised as available. A benign, documented omission can still conform to the eligible projection. A held unresolved entry cannot be claimed conforming.
- **Conformity:** observed vassal matches eligible scoped projection with no unresolved holds, unsafe outcomes or failed verification, not a promise the external realm never changes.
- **Indeterminate:** mutation may have occurred but outcome cannot be established; distinct from rejected or confirmed.

## 3. Domain Events

Past-tense facts; types, not a stored event log. The phases are domain operation phases, not SDLC Plan/Phase/Wave primitives. Concurrent or repeated target/item observations do not impose a global total order.

### Phase: Activation

| # | Event | Notes |
| --- | --- | --- |
| E-01 | Configuration submitted | Startup configuration supplied for runtime activation. |
| E-02 | Configuration accepted | Exactly one authoritative realm, valid strategy configs/scopes; immutable effective settings activated. |
| E-03 | Configuration rejected | Invalid or unsupported config; service cannot dispatch inventory writes. |

### Phase: Connection

| # | Event | Notes |
| --- | --- | --- |
| E-04 | Realm connected | Usable realm connection established; readiness does not imply complete inventory. |
| E-05 | Realm authorization required | Credentials absent, expired or rejected; needs supported interactive flow/operator supply. |
| E-06 | Realm unavailable | Connection, provider or native access failed independently of inventory emptiness. |

### Phase: Source mutation

| # | Event | Notes |
| --- | --- | --- |
| E-07 | Source mutation requested | Caller proposed create, update or delete for an inventory record; authorization, authority and scope are checked before dispatch. |
| E-08 | Source mutation rejected | Invalid/busy/unauthorized/out-of-scope request or definitive native rejection; no successful mutation claimed. |
| E-09 | Source record created | Native outcome established and observed or otherwise reliably confirmed. |
| E-10 | Source record updated | Native outcome established and observed or reliably confirmed. |
| E-11 | Source record removed | Native outcome established and observed or reliably confirmed. |
| E-12 | Source mutation outcome indeterminate | Native outcome cannot be established (e.g., timeout after possible commit); no blind resubmit. |

### Phase: Reconciliation trigger

| # | Event | Notes |
| --- | --- | --- |
| E-13 | Reconciliation requested | Explicit or configured automatic request accepted for consideration. |
| E-14 | Reconciliation request coalesced | Mutating operation in progress; at most one pending reconciliation request retained. |
| E-15 | Reconciliation started | Single process-local run admitted; current observations required. |

### Phase: Source observation

| # | Event | Notes |
| --- | --- | --- |
| E-16 | Source observation received | Native response normalized with scope, completeness and record evidence. |
| E-17 | Source snapshot validated | Complete reliable source observation, including complete empty inventory, established. |
| E-18 | Source snapshot rejected | Incomplete, malformed, invalid or unavailable source prevents authoritative reconciliation. |

### Phase: Vassal assessment

| # | Event | Notes |
| --- | --- | --- |
| E-19 | Vassal snapshot validated | Complete scoped target inventory and representation capabilities obtained. |
| E-20 | Vassal snapshot rejected | Target cannot be safely inspected or scope/completeness is not established. |
| E-21 | Product correspondence established | Canonical identities and representations mapped without inference; can include proven independent unmatched records. |
| E-22 | Product correspondence uncertain | Ambiguous or unsupported match; affected identities held, or whole vassal if ambiguity unbounded. |
| E-23 | Projection evaluated | Desired eligible scoped membership and property values established from source, target-local structurally valid fields and supplied references. |
| E-24 | Projection omission identified | Source membership known but representation/required fields insufficient; reason recorded, no fabricated value. |
| E-25 | Reconciliation plan calculated | Deterministic create/update/delete/no-op/hold decisions computed; no writes yet. |
| E-26 | Plan invalidated | Source/target freshness or safe-write preconditions ceased to hold. |

### Phase: Vassal application

| # | Event | Notes |
| --- | --- | --- |
| E-27 | Vassal record created | Create operation confirmed, within eligible managed scope. |
| E-28 | Vassal record updated | Update operation confirmed; structurally valid local and unrelated values preserved. |
| E-29 | Vassal record removed | Delete operation confirmed for provably surplus or confidently ineligible managed member. |
| E-30 | Vassal write rejected | Definitive target failure; remaining writes for that vassal stopped. |
| E-31 | Vassal write outcome indeterminate | Possible mutation cannot be confirmed; remaining target writes stopped. |

### Phase: Vassal verification

| # | Event | Notes |
| --- | --- | --- |
| E-32 | Vassal conformity established | Observation verifies eligible desired projection; no unsafe holds or unresolved failures. |
| E-33 | Vassal not fully reconciled | Hold, invalidation, rejection, partial application, verification mismatch or unknown outcome remains; observed effects reported. |

### Phase: Run outcome

| # | Event | Notes |
| --- | --- | --- |
| E-34 | Reconciliation completed | All configured vassals conform to their validated eligible projections, including benign documented omissions. |
| E-35 | Reconciliation blocked | No vassal mutation occurred because valid authoritative snapshot could not be established, or activation/readiness prevented run. |
| E-36 | Reconciliation incomplete | One or more vassals not fully reconciled or source freshness lost after start; actual known/unknown effects reported. |

**Total events:** 36.

## 4. Commands

| ID | Command | Actor(s) | Event progression | Decision / exit |
| --- | --- | --- | --- | --- |
| C-01 | Activate configuration | A-01 (startup), A-04 | E-01 → E-02 or E-03 | Operator supplies immutable config; invalid activation is not an empty inventory. |
| C-02 | Establish realm access | A-01 or A-02 (authorized initiation), A-04 | E-04 or E-05/E-06 | Establish/restore connection; operator may need interactive authorization. No authority assigned here. |
| C-03 | Create authoritative inventory record | A-01, A-02 | E-07 → E-09 or E-08/E-12; E-05/E-06 as applicable | Caller chooses creation and supplies required properties; scope/authority and outcome checked. |
| C-04 | Update authoritative inventory record | A-01, A-02 | E-07 → E-10 or E-08/E-12; E-05/E-06 as applicable | Caller chooses existing native identity and explicit changes; unknown/clear semantics maintained. |
| C-05 | Remove authoritative inventory record | A-01, A-02 | E-07 → E-11 or E-08/E-12; E-05/E-06 as applicable | Caller explicitly chooses deletion; no vassal writes directly from API. |
| C-06 | Request reconciliation | A-01, A-02, A-03 or A-04 (configured policy) | E-13 → E-14 (busy) or trigger C-07 | Caller requests or configured policy triggers; no interactive merge approval. |
| C-07 | Execute admitted reconciliation | A-04 | E-15 → E-16 → E-17 or E-18; E-05/E-06 as applicable; E-17 → C-08 for each vassal → E-34/E-36; E-18 → E-35 | Mechanical run. Ends at verified completion, blocked, or incomplete; no unbounded loop. |
| C-08 | Reconcile one vassal | A-04 invoking A-05 | E-19 or E-20 → E-33; E-05/E-06 as applicable; E-19 → E-21 and/or E-22 → E-23 [E-24] → E-25 → E-26 or finite E-27/E-28/E-29 sequence; E-30/E-31 stop; end E-32 or E-33 | Automatic after validated source. No-op is a valid empty mutation plan; uncertain identities or unsafe writes are held; verify outcomes. |

**Key insights:** C-01 is a deployment decision plus validation. C-02 may require interactive credential input; C-03, C-04, C-05 express user/client intent, never a vassal override. C-06 initiates reconciliation explicitly or by configured trigger. C-07/C-08 are deterministic chain commands with bounded branches and finite iteration; there is no conflicting-inventory human merge gate.

### 4.1 Core operational chains

1. **Activate:** C-01 → E-01 → E-02 or E-03; C-02 establishes E-04 or reports E-05/E-06. Config accepted does not itself prove inventory can be retrieved.
2. **Mutate source:** C-03/04/05 → E-07 → E-09/10/11, E-08 or E-12. Authorize, resolve native record and serialize before dispatch. Only a confirmed change can trigger configured post-change reconciliation automatically; uncertainty remains observable and can request a fresh inspection/reconciliation.
3. **Request/admit:** C-06 → E-13; E-14 if busy, else C-07 → E-15. Admission rule P-06.
4. **Source gate:** C-07 establishes E-16 → E-17 or E-18. P-07: incomplete or unavailable source → E-35 and zero vassal writes. Complete empty passes.
5. **Vassal work:** C-08 requires E-19. E-20 → E-33. E-21/E-22 and E-23/E-24 → E-25; bounded uncertain records held, benign omissions excluded, any unbounded ambiguity stops that vassal. P-09–P-15.
6. **Apply and verify:** execute finite scoped plan (E-27–29), stop on E-26/E-30/E-31, verify the observed target → E-32 or E-33. P-16–P-18. If plan empty, no mutations, re-observe if needed to establish conformity. If source evidence becomes invalid, stop all remaining writes.
7. **Aggregate:** C-07 handles independent vassals while source remains reliable → E-34 or E-36. P-19. A new request consumes fresh observations; P-20 never automatically repeats an indeterminate native write from an earlier plan.

```mermaid
flowchart TD
    request[Reconciliation requested] --> admit{Admit single cycle?}
    admit -->|Busy| pending[Coalesce pending request]
    admit -->|Ready| src[Read source]
    src --> valid{Complete and valid?}
    valid -->|No| blocked[Blocked: no vassal writes]
    valid -->|Yes| target[Read vassal within scope]
    target --> inspect{Complete, scope known?}
    inspect -->|No| incomplete[Vassal incomplete]
    inspect -->|Yes| project[Match and project eligible membership]
    project --> bound{Uncertainty bounded?}
    bound -->|No| incomplete
    bound -->|Yes| plan[Compute changes and holds]
    plan --> fresh{Safe and fresh?}
    fresh -->|No| incomplete
    fresh -->|Yes| apply[Apply finite scoped changes]
    apply --> outcome{Confirmed and verified?}
    outcome -->|No| incomplete
    outcome -->|Yes| conforms[Conformity established]
    conforms --> more{Remaining vassals and source still valid?}
    incomplete --> more
    more -->|Yes| target
    more -->|No| finish[Report completed or incomplete]
```

## 5. Actors

### Responsibility matrix

| Actor | Commands | Responsibility |
| --- | --- | --- |
| A-01 | C-01–C-06 as applicable | Human chooses config and source mutations; initiates authorization and reconciliation. |
| A-02 | C-02–C-06 as authorized | Web/agent/script clients, no authority to alter running config or directly mutate vassal. |
| A-03 | C-06 | Lifecycle/schedule requests only. |
| A-04 | C-01,C-02,C-06–C-08; dispatches C-03–C-05 | Policy execution, admission and verification. |
| A-05 | Participant C-02–C-05,C-07,C-08 | External observation/CRUD semantics, not authority assignment. |
| A-06 | No command | External facts, no ownership assertion. |

Human-only: making deployment/configuration decisions and any provider interactive credential step that requires the operator. Human or authorized agent: source CRUD and explicit reconciliation (same API). System-only: internal execution and configured scheduling. No actor can treat a target's local data as a source.

## 6. Policies

Behavior traces to ratified decisions and manifesto. P-01–P-22 are stable identifiers for future EARS derivation. Policy type describes the intent, not an event-bus implementation.

### 6.1 Cascade policies

| ID | When / condition | Then / rule | Authority trace | Rationale |
| --- | --- | --- | --- | --- |
| P-05 | E-02, E-04, E-09, E-10, E-11 | When the relevant startup or source-change trigger is configured and source is ready, C-06 is requested; a configured periodic scheduler may also issue C-06. Explicit authorized request remains available. Vassal connectivity does not designate authority. | AX-I, IX, XIII; D-25, D-32 | Reconciliation is policy-driven, not confirmation-driven. |
| P-08 | E-17 | C-07 invokes C-08 per configured vassal, using the same source snapshot while valid. No projection may write source inventory. | AX-I, III; D-08, D-24 | The engine assigns roles, not strategy implementations. |
| P-19 | E-20, E-32, E-33 | C-07 may continue with independent remaining vassals while source validation remains current; on completion aggregate per-target results to E-34 or E-36. If source becomes uncertain, terminate remaining writes. E-18 yields E-35 before target mutation. | AX-I, VII, VIII; D-26, D-27 | Isolates vassal failure without continuing from invalid truth. |

### 6.2 Quality policies

| ID | When / condition | Then / rule | Authority trace | Rationale |
| --- | --- | --- | --- | --- |
| P-01 | E-01 | C-01 validates exactly one configured SoT, declared realm scope and strategy configuration; activate E-02 or reject E-03 before writes. | AX-III, IX; D-09 | Invalid configuration cannot establish authority. |
| P-02 | E-03, E-05, E-06 | Fail or mark unavailable for the affected realm; source unavailability prevents C-07 from mutating vassals; vassal unavailability produces E-33, not an authoritative empty snapshot. C-02 may restore readiness. | AX-VII, XI; D-13, D-20 | Readiness and credentials are not inventory membership. |
| P-03 | E-07 | C-03/C-04/C-05 authorize and dispatch only to configured source and in-scope native record, require valid changes and serialize with C-07; otherwise E-08. C-08 never mutates source. | AX-I, III, IV, X; D-04, D-28 | Source edits have a single authority and no bypass. |
| P-04 | E-12, E-30, E-31 | Do not replay an ambiguous mutation or compensate from old state. Report outcome; later C-07/C-08 reads current state. E-30/E-31 terminate remaining mutations at that vassal. | AX-II, VII, VIII; D-27 | Timeout does not imply nonexecution. |
| P-06 | E-13 | C-06 admits C-07 only if no mutating cycle/source mutation is active; otherwise E-14 coalesces one pending request. Revalidate readiness on admission. | AX-II, VIII, XIII; D-25, D-32 | Process-local coordination prevents overlapping self-induced writes. |
| P-07 | E-16, E-05, E-06 | C-07 checks scope, pagination/completeness, envelope and accountable records; E-17 only with established truth. Else E-18 → E-35, zero vassal mutation. Valid complete empty is authoritative. | AX-I, VII; D-13, D-20 | Distinguishes absence from failed retrieval. |
| P-09 | E-19, E-20 | C-08 requires complete target observation and known managed scope; E-20 → E-33 with no writes. Only configured managed inventory is eligible for action; vendor catalogs and unrelated files/settings are outside jurisdiction. | AX-IV, VII; D-20, D-23, AX-XII | No claim of scope or absence without evidence. |
| P-10 | E-19, E-21, E-22 | C-08 establishes identity by deterministic evidence; never equate native IDs across providers or fuzzy matching with identity. Uncertain candidates are held; unbounded uncertainty holds target; proven independent records can proceed. | AX-II, IV, V, VIII; D-19, D-23 | Preserves local knowledge on real correspondence and prevents destructive misidentification. |
| P-11 | E-21, E-23 | C-08 applies representation capabilities: product-level membership aggregates available units; physical-unit representation retains native multiplicity where known. Known unavailable units excluded; unknown quantity/weight never manufactured. Product membership alone cannot invent physical spools. | AX-III, V; D-18, D-24 | Projection is not lossless identity or stock reconstruction. |
| P-12 | E-23 | C-08 honors known authoritative values and explicit clears. Unknown/unsupported values do not clear vassal; a known invalid authoritative value holds or excludes affected projection, never silently substituted. | AX-I, V, VI; D-21, D-22 | Truth and knowledge absence are distinct. |
| P-13 | E-23, E-21 | C-08 preserves present, structurally valid target-local values for unknown source fields on confidently matched records supported by sovereign membership, regardless of provenance or disagreement with supplied references. Do not audit factual accuracy, create trust flags, or cleanse such values; no vassal-local value becomes another target's input or a source mutation. | AX-I, VI, XII; D-12, D-22, D-31, D-33 | Preserves specialized data without federation of authority or cleansing responsibility. |
| P-14 | E-23, E-24 | C-08 uses supplied attributable reference facts only for remaining unknowns; local values need no trust assessment. If a required property remains missing or structurally unusable, or representation is unsupported, produce E-24; no synthetic defaults or fabricated spools/TD. Existing known-ineligible in-scope entries are removed from active availability only when identity and exclusion are proven; uncertain identity is held per P-10. | AX-IV, V, VI; D-02, D-22, D-30, D-31 | Only structurally usable records appear as available; no assertion of factual accuracy of local knowledge. |
| P-15 | E-23, E-24, E-22 | C-08 produces E-25 from canonical desired set vs observed scope: create absent eligible records, patch differing authoritative/projection fields, remove provably surplus or confidently ineligible entries, no-op equal records, hold uncertainty. Preserve the native ID and unrelated properties of retained records. Local properties cannot justify retaining a proven surplus entry. Sort operations deterministically, creates/updates before deletes when independent. | AX-I, IV, VI, VIII; D-23, D-24, D-27, D-33 | One generic reconciliation engine, representation-aware, no vendor-pair branching. |
| P-16 | E-25, E-26 | C-08 verifies freshness/safe-write conditions before application and relevant mutations; if changed/unsafe E-26 → E-33, stop remaining writes. Native conditional writes preferred; no claim of atomicity from comparison alone. If source freshness lost, stop downstream writes for all remaining vassals. | AX-IV, VII, VIII; D-26 | External writers and unsafe destructive actions cannot be ignored. |
| P-18 | E-25, E-27, E-28, E-29, E-30, E-31, E-26, E-24 | C-08 observes actual resulting state: E-32 only if projection conforms and no unresolved holds/failures. Otherwise E-33. Equal plan yields zero writes; benign documented omissions do not imply failure if target excludes them. Failed verification is incomplete, not a successful mutation claim. | AX-V, VII, VIII; D-14, D-27 | Conformity must be established by evidence, not assumed from status code. |
| P-22 | E-01, E-04, E-05, E-07, E-13 | C-01/C-02/C-03/C-04/C-05/C-06 and query operations share authorization/validation. No runtime config mutations; only approved credential flow; no vassal direct CRUD via UI/API, no persistent application credentials/history. Redact effective settings and status. | AX-I, II, IX, X, XI; D-09, D-10, D-11, D-28, D-32, AX-XII, AX-XIII | One public operational contract, not privileged UI and no secret capture. |

### 6.3 Notification policies

| ID | When / condition | Then / rule | Authority trace | Rationale |
| --- | --- | --- | --- | --- |
| P-21 | E-03, E-05, E-06, E-08, E-12, E-14, E-18, E-22, E-24, E-26, E-30, E-31, E-32, E-33, E-34, E-35, E-36 | A-04 exposes current and latest in-memory status, per-vassal outcomes and omission/hold/failure reasons via read models; known versus unknown effects distinguished. Redacted external diagnostics permitted, no application-owned persistent history or credential disclosure. | AX-II, V, VII, X, XI; D-29 | Operator and clients can inspect truth without a second inventory or hidden ledger. |

### 6.4 Loop policies

| ID | When / condition | Then / rule | Authority trace | Rationale |
| --- | --- | --- | --- | --- |
| P-17 | E-25, E-27, E-28, E-29, E-30, E-31, E-26 | C-08 applies finite deterministic independent operation list only while conditions hold. Confirm/reobserve outcomes; stop on invalidation, rejection or uncertainty. End at exhausted list or first unsafe/failing operation; no rollback from private state. | AX-II, VII, VIII; D-26, D-27 | Bounds execution and handles partial success without replay. |
| P-20 | E-34, E-35, E-36, E-09, E-10, E-11, E-08, E-12, E-14 | After mutating work releases admission, consume any one pending C-06 request using fresh observations. No automatic infinite retry; future configured interval or explicit request starts a new run. End when no pending work; stop on shutdown. | AX-II, VIII, IX; D-25, D-27 | Retry is a new reconciliation, not replay. |

**Total policies:** 22. Join gates: P-01, P-07, P-09, P-16. Critical cascades: P-05, P-08, P-19. Bounded loops: P-17 and P-20. Failure and information-preservation behavior: P-04, P-10, P-12–P-14, P-16–P-18, P-21.

### 6.5 Property authority and projection decision table

Apply this table to confidently identified, in-scope products with established sovereign membership. A local value can make an owned product representable. It cannot establish ownership. Use §6.6 to decide the resulting action. Hold uncertainty under P-10. Local structural validity says nothing about factual accuracy. The operator remains responsible for inaccurate local values.

| Source property | Vassal local property | Supplied reference | Result |
| --- | --- | --- | --- |
| Known valid | Any | Any | Apply authoritative value if representable; do not propagate a target-local override. |
| Explicitly cleared | Any | Any | Clear; if target requires it then mark ineligible. Never replace an explicit clear with a reference. |
| Known invalid/contradictory | Any | Any | Report invalid or hold affected projection. Do not silently fallback. |
| Unknown/unsupported by source | Structurally valid local value | Any | Preserve local value only in its realm, even if supplied reference differs. |
| Unknown/unsupported by source | Missing or structurally unusable | Defensible attributable value | Use reference for that vassal; no claim source knows it. |
| Unknown/unsupported by source | Missing or structurally unusable | Missing/ambiguous | Omit if required; if optional leave absent (preserve unrelated native data). Report why. |


### 6.6 Membership/action table

| Authoritative/projected membership | Vassal observation | Action |
| --- | --- | --- |
| Eligible, identity proven | Absent | Create if safe. |
| Eligible, identity proven | Present and differing | Patch authoritative/projection differences; preserve local/unrelated data. |
| Eligible, identity proven | Present and conforming | No-op. |
| Provably no longer available or otherwise surplus | Present within managed scope, including entries with valid local properties | Remove from managed availability if safe, even when a local value exists. Leave unrelated data untouched. |
| Known owned, confidently ineligible | Present in active managed target | Remove from availability if safe, report omission; do not delete vendor metadata. |
| Known owned, confidently ineligible | Absent | No mutation; report omission. |
| Uncertain identity/scope/validation | Any | Hold affected target records or whole vassal if cannot bound uncertainty. |
| Invalid/incomplete source observation | Any | Block all vassal writes. |

No rule creates physical spools merely to satisfy a product-only membership. A target unable to represent that membership reports unsupported projection, not invented multiplicity.

## 7. Aggregates

### 7.1 Core modeled boundaries

The template calls for aggregate lifecycle and invariants. Here **three roots plus a child work boundary** are modeled; only Realm Inventory owns durable native domain state. The activated configuration reflects external configuration, and reconciliation run state is ephemeral. A vassal work unit is not an independent aggregate root.

| ID | Boundary | Lifecycle / transitions | Invariants | Relationships / ownership |
| --- | --- | --- | --- | --- |
| AG-01 | Runtime Configuration (root) | Configuration supplied → valid/active (E-01/E-02) or rejected (E-03); replacement requires new activation, not runtime edit. | Exactly one SoT; roles/scope/strategy configuration immutable during activation; credentials excluded from effective view; no mutation unless valid. | Owns realm definitions, source designation, policy, strategy configuration as value objects; configuration external, active model transient. |
| AG-02 | Realm Inventory (externally owned aggregate boundary) | Native record lifecycle observed as present/available, unavailable/retired when explicit; source C-03/C-04/C-05 and vassal C-08 create/update/remove native records, E-09–E-11, E-27–E-29. External changes may occur independently; not controlled by proxy. | Native record identity local to realm; no invented physical stock; known/unknown fields retain observed origin for this run; no local historical provenance requirement; vassal is only mutated through scoped reconciliation. | Realm contains external Native Inventory Records; each describes physical unit or product membership and references product identity. Proxy reads immutable snapshots; realm owns persistence. |
| AG-03 | Reconciliation Run (transient root) | Requested E-13 → pending E-14 or admitted E-15 → source assessment E-16 → validated E-17 / blocked E-18/E-35 → per-target reconciliation → complete E-34 or incomplete E-36. Interruption terminates process-local state; subsequent run starts independently. | One mutating cycle admitted at a time; source snapshot valid before any target write; no current-authority reversal inside run; no persistent report/plan or replay; terminal status reflects observed outcomes. | Owns source snapshot, per-vassal Work/Plan, target results, run result; references activated config and external realms. |
| AG-04 | Vassal Work (child of AG-03, not independent root) | Unassessed → assessed E-19 or blocked E-20 → matched/held E-21/E-22 → projected E-23/E-24 → planned E-25 → applying E-27–E-29 or invalidated E-26 / failed E-30 / unknown E-31 → verified E-32 or incomplete E-33. | No target writing without valid scope and source; hold uncertainty; no writes to unmatched ambiguous identity; finite operations, stop on unsafe/failure; inspect after mutation. | Owns target observation, identity assessment, desired projection, immutable plan and individual results. No durable map or history. |


### 7.2 Supporting domain concepts and value objects

| Concept | Meaning |
| --- | --- |
| RealmDefinition | Identifier, strategy, scope, representation/operation capability declarations; role assigned only in Runtime Configuration. |
| ProductIdentity | Canonical identity evidence (manufacturer, material/family, variant/color, reliable SKU/explicit alias); equality must be defensible; no invented canonical IDs inferred from ambiguous match. |
| NativeRecordIdentity | Opaque ID or stable locator only within realm/scope; cannot imply cross-realm equality. |
| PhysicalInventoryUnit | An externally identified spool or equivalent instance with product association and optional authoritative availability/weights/multiplicity; not every product has an instance. |
| ProductMembership | Inventory representation that asserts product availability without physical-unit multiplicity; derived only from explicit source membership or available units. |
| KnowledgeValue | Known(value and attribution), ExplicitlyCleared, Unknown. Unsupported is representation capability, not a fourth destructive value. A malformed/invalid known value cannot become Unknown by convenience. |
| ReferenceFact | Product identity, property, value, provenance and eligibility/trust evidence; external supplied input, not a second inventory SoT. |
| InventorySnapshot | Immutable observation of one realm/scope including native records, completeness and freshness evidence, capability metadata, validation status and accountable omissions; no arbitrary empty on error. |
| IdentityAssessment | Proven correspondence, proven independent membership or held uncertain candidate range; not a persisted mapping. |
| Projection | Set of representable eligible inventory plus omission/hold reasons, preserving structurally valid matched local knowledge. Not a second authority. |
| MutationPlan | Deterministic scoped desired operations with expected identity and freshness evidence; transient, cannot outlive run without fresh calculation. |
| MutationOutcome | Confirmed applied, definitive rejection, or indeterminate; distinguish observed effects from intended actions. |
| ReconciliationResult | Verified conformity vs held/failed/unknown, counts, evidence and reasons per target and overall; memory-only as application state. |

PhysicalInventoryUnit is an entity representation when native identity exists, not a proxy-owned stored entity. ProductIdentity is equality evidence rather than a generated global surrogate; no database is implied. Authority and origin of information must be retained at least through projection so local values cannot leak into another vassal.

### 7.3 Aggregate relationships

```
Runtime Configuration (immutable during activation)
 ├─ RealmDefinition [1..N]
 └─ exactly one Sovereign realm reference

Realm Inventory (externally durable, per realm)
 └─ NativeRecordIdentity + unit or product membership
      └─ ProductIdentity + knowledge/provenance values

Reconciliation Run (ephemeral root)
 ├─ Runtime Configuration reference
 ├─ validated source InventorySnapshot
 └─ Vassal Work [0..N] (child)
      ├─ vassal InventorySnapshot
      ├─ IdentityAssessment
      ├─ Projection
      ├─ MutationPlan (finite, transient)
      └─ MutationOutcome(s) and vassal result
```

No aggregate homes in a monorepo are prescribed at this stage. File/module layout and API schema belong in Dev Spec. The run's state machine must be serializable in memory and testable; it does not mandate a persisted state machine.

## 8. Read Models

Read models describe observations and decisions, not physically materialized tables. C-03–C-06 can be initiated after inspection, but no read model may authorize competing vassal edits. Security/redaction P-22 applies across all reads.

| ID | Read model | Actor | Informs | Shows | Policy trace |
| --- | --- | --- | --- | --- | --- |
| RM-01 | Effective configuration & readiness | A-01/A-02 | C-01, C-02, C-06 | Redacted immutable realm definitions, single SoT, scopes/capabilities, configured triggers and authorization/connection status; unavailable is not empty. | P-01,P-02,P-22 |
| RM-02 | Authoritative inventory | A-01/A-02 | C-03,C-04,C-05,C-06 | Fresh scoped inventory, product membership and units as known, IDs, source property knowledge, availability, completeness/errors; no proxy-local database. | P-03,P-07,P-11,P-12 |
| RM-03 | Vassal inventory and conformity | A-01/A-02 | C-06 | Native/canonical scoped observations, projection eligibility, drift if compared against valid source, per-item local-field preservation, omissions and holds; unverified comparison is explicitly unknown. | P-09,P-10,P-13,P-14,P-15,P-18 |
| RM-04 | Current/latest reconciliation outcome | A-01/A-02 | C-06 (observe/retry) | Pending/running/blocked/complete/incomplete, source validation, target operation counts, unchanged/omitted/held/failed/indeterminate and reasons, freshness/verification; current-process only. | P-06,P-07,P-16,P-17,P-18,P-19,P-20,P-21 |
| RM-05 | Authoritative mutation outcome | A-01/A-02 | C-03,C-04,C-05 | Confirmed/rejected/indeterminate response, changed native record when known, reason/next observation needed; no unconditional retry advice. | P-03,P-04,P-05,P-21 |

**Key insights:** RM-02 establishes authoritative knowledge including unknown/availability; RM-03 explains a target's difference and projection omissions; RM-04 distinguishes blocked from partially converged execution. RM-05 is command outcome visibility rather than second inventory. Read models require verification in Dev Spec §6; specific REST routes and UI layouts are not decided here.

## 9. Open Questions

| ID | Current disposition |
| --- | --- |
| Q-01 | Resolved by D-18,D-19,D-24; exact vendor mapping and alias/color semantics remain provider research (Q-10). |
| Q-02 | Resolved by D-20/P-07; validate actual cloud pagination and completeness contract in spike. |
| Q-03 | Resolved by D-21,D-22,D-31; preserve structurally valid local values; no trust bootstrap. |
| Q-04 | Resolved by D-19,D-22,D-23; test same product, multiple units, collisions and uncertain matches. |
| Q-05 | Resolved by D-25–D-29; native conditional/atomic writes and external-app concurrency remain Q-10/Q-14. |
| Q-06 | Resolved by D-25,D-29; startup, periodic and source-change triggers are configurable, exact defaults belong in Dev Spec (Q-15). |
| Q-07 | Resolved by D-28; concrete auth mechanisms and policy config belong in Dev Spec. |
| Q-08 | Resolved by D-18,D-24,D-30; architecture is role-neutral, actual reverse-direction semantics and E2E post-beta (D-17). |
| Q-09 | OPEN technical feasibility: authorized Bambu auth including SSO, token expiry, supported create/update/delete and complete retrieval. No live mutations may be assumed verified. |
| Q-10 | OPEN technical feasibility: HueForge version-specific personal library format, ownership scope, stable identity, applicable native write semantics and concurrency with a running application. Protect vendor/unowned libraries. |
| Q-11 | OPEN detailed design: license, dependencies, UI technology, deployment and authentication defaults. No package or license selection assumed. |
| Q-12 | Resolved by accepted D-17: one-way beta; reverse and remote enrichment later. |
| Q-13 | RESOLVED by D-31: preserve structurally valid realm-local values when source knowledge is absent, even if factually inaccurate; never audit or track local trust. Operator may correct/reset native library outside Spoolarchy. No startup purge, migration mode, or local trust configuration. |
| Q-14 | OPEN technical safety: which revision, compare/conditional-write and file locking/cooperation guarantees are actually available. If a reliable destructive-write precondition cannot be established for a vassal deployment, report hold; no promise of atomic compare-and-write. |
| Q-15 | OPEN detailed design: default trigger configuration, cadence, auth/readiness behavior, API outcome/error schema, bounds on timeouts and retries. No mandatory interval presumed. |
| Q-16 | OPEN implementation boundary: concrete realm granularity/CRUD capability validation including unsupported operation handling. Generic mock role swap required; live HF→Bambu mapping and safety verification deferred. |

The Designer ratified the domain decisions, agreed to carry empirical questions into implementation investigation and detailed-design questions into Dev Spec, and resolved Q-13. Q-09, Q-10 and Q-14 remain technical gates before applicable live writeback; Q-16 is a strategy capability investigation and acceptance gate. Q-11 and Q-15 belong in Dev Spec. Q-08 actual reverse representation is deferred rather than simulated by fabricating physical records. Dev Spec must explicitly gate live functionality on applicable spikes.

## 10. DDD → Dev Spec Translation Map

Domain decisions are ratified and handoff verified. Translation to the draft Dev Spec is subject to consolidated review.

| DDD artifact | Dev Spec location | Translation | Status |
| --- | --- | --- | --- |
| Manifesto AX-I–XIII, ratified decisions | §0, §1–3, §5, Appendix V | Upstream architectural trace and constraints; ratified decisions trace into requirements. | Pending |
| Actors A-01–A-06 | §1.4 | Human/agent/system roles; external participants not necessarily user personas. | Pending |
| Events E-01–E-36 and Commands C-01–C-08 | §4 / Appendix D | Operational flows and error branches; no event sourcing implied. | Pending |
| Policies P-01–P-22 | §3 | Every policy → at least one testable EARS requirement; preserve policy and axiom IDs. | Pending |
| AG-01–AG-04 and supporting concepts | §5.1 | Data model, authority/granularity semantics and transient consistency boundaries; root vs child distinction. | Pending |
| Read Models RM-01–RM-05 | §5 and §6 | API/UI contract and corresponding verification items. | Pending |
| Scenarios S-01–S-14 | §6 and §8 | Fixture-driven integration/E2E/manual verification and story AC coverage; checkable before close. | Pending |
| Open Questions Q-01–Q-16 | §5.N and relevant spikes | Actual source auth/read/CRUD evidence, HueForge native scope and safe writes; reverse deferred. | Pending |
| Aggregates, policies, commands, delivery constraints | §5.A and §8 | One manifest, implementation phases/waves/stories and dependencies; no independent phase/wave issues. | Pending |
| All requirements | §7 and Appendix V | Testable DoD and VRTM skeleton; evidence filled during implementation. | Pending |


### Policy → EARS heuristics

Cascade: When event, system shall action. Quality: If unwanted condition, system shall protective outcome (state/ubiquitous form where appropriate). Notification: When event, system shall expose outcome. Loop: While finite condition holds, system shall repeat, with explicit exit condition. Every policy, including guardrails and role neutrality, must trace to requirement(s); not every conceptual event needs its own requirement or story.

## Appendix A: Event Catalog

| ID | Event | Phase | Triggered by | Related reactions |
| --- | --- | --- | --- | --- |
| E-01 | Configuration submitted | Activation | C-01 | P-01, P-22 |
| E-02 | Configuration accepted | Activation | C-01 | P-05 |
| E-03 | Configuration rejected | Activation | C-01 | P-02, P-21 |
| E-04 | Realm connected | Connection | C-02 | P-05, P-22 |
| E-05 | Realm authorization required | Connection | C-02, C-03, C-04, C-05, C-07, C-08 | P-02, P-07, P-21, P-22 |
| E-06 | Realm unavailable | Connection | C-02, C-03, C-04, C-05, C-07, C-08 | P-02, P-07, P-21 |
| E-07 | Source mutation requested | Source mutation | C-03, C-04, C-05 | P-03, P-22 |
| E-08 | Source mutation rejected | Source mutation | C-03, C-04, C-05 | P-20, P-21 |
| E-09 | Source record created | Source mutation | C-03 | P-05, P-20 |
| E-10 | Source record updated | Source mutation | C-04 | P-05, P-20 |
| E-11 | Source record removed | Source mutation | C-05 | P-05, P-20 |
| E-12 | Source mutation outcome indeterminate | Source mutation | C-03, C-04, C-05 | P-04, P-20, P-21 |
| E-13 | Reconciliation requested | Reconciliation trigger | C-06 | P-06, P-22 |
| E-14 | Reconciliation request coalesced | Reconciliation trigger | C-06 | P-20, P-21 |
| E-15 | Reconciliation started | Reconciliation trigger | C-07 | Within command chain (no separate policy) |
| E-16 | Source observation received | Source observation | C-07 | P-07 |
| E-17 | Source snapshot validated | Source observation | C-07 | P-08 |
| E-18 | Source snapshot rejected | Source observation | C-07 | P-21 |
| E-19 | Vassal snapshot validated | Vassal assessment | C-08 | P-09, P-10 |
| E-20 | Vassal snapshot rejected | Vassal assessment | C-08 | P-09, P-19 |
| E-21 | Product correspondence established | Vassal assessment | C-08 | P-10, P-11, P-13 |
| E-22 | Product correspondence uncertain | Vassal assessment | C-08 | P-10, P-15, P-21 |
| E-23 | Projection evaluated | Vassal assessment | C-08 | P-11, P-12, P-13, P-14, P-15 |
| E-24 | Projection omission identified | Vassal assessment | C-08 | P-14, P-15, P-18, P-21 |
| E-25 | Reconciliation plan calculated | Vassal assessment | C-08 | P-16, P-17, P-18 |
| E-26 | Plan invalidated | Vassal assessment | C-08 | P-16, P-17, P-18, P-21 |
| E-27 | Vassal record created | Vassal application | C-08 | P-17, P-18 |
| E-28 | Vassal record updated | Vassal application | C-08 | P-17, P-18 |
| E-29 | Vassal record removed | Vassal application | C-08 | P-17, P-18 |
| E-30 | Vassal write rejected | Vassal application | C-08 | P-04, P-17, P-18, P-21 |
| E-31 | Vassal write outcome indeterminate | Vassal application | C-08 | P-04, P-17, P-18, P-21 |
| E-32 | Vassal conformity established | Vassal verification | C-08 | P-19, P-21 |
| E-33 | Vassal not fully reconciled | Vassal verification | C-08 | P-19, P-21 |
| E-34 | Reconciliation completed | Run outcome | C-07 | P-20, P-21 |
| E-35 | Reconciliation blocked | Run outcome | C-07 | P-20, P-21 |
| E-36 | Reconciliation incomplete | Run outcome | C-07 | P-20, P-21 |


## Appendix B: Worked Scenarios

These are review examples, not test results. Later translate them into measurable acceptance criteria and fixture tests, including generic role-swapping tests without claiming real reverse-direction compatibility.

| ID | Scenario | Given | Expected behavior / policy trace |
| --- | --- | --- | --- |
| S-01 | One product, multiple spools and a local TD | Three available units of one known product support one matching product-level entry. The Sovereign lacks TD. The Vassal has a structurally valid local TD. Retire units one at a time, reconciling after each retirement. | While any unit remains available, keep the single entry and its TD with no writes if otherwise conforming. Once a complete, current observation proves no available unit remains, remove the managed membership if safe. No inferred mass or duplicate entries. P-11/P-13/P-15/P-16/P-18, D-33. |
| S-02 | Zero, unknown, and invalid | A native record explicitly exhausted; another available record with unknown remaining weight; third has invalid known value needed by target. | Exhausted unit does not establish available membership, unknown weight cannot prove depletion, invalid authoritative property cannot be substituted. P-11/P-12/P-14. |
| S-03 | Source incomplete vs empty | One page fails vs successfully validated zero in-scope records. | First: E-18/E-35, zero target writes. Second: complete empty may remove provably managed surplus subject to fresh/safe plan. P-07/P-15/P-16. |
| S-04 | Same hue, uncertain identity | Multiple vendor variants have similar colors, candidate match is not provable. | Hold bounded candidate group; if ambiguity cannot be bounded, hold target; never copy TD or delete based on assumed nonownership. P-10. |
| S-05 | Known product, missing required TD | Source owns product; target has no structurally valid TD; no vetted reference. | Omit/report; confidently identified ineligible active entry may be removed within configured scope if safe. If target has structurally valid local TD on a proven correspondence, retain it. P-13/P-14. |
| S-06 | Known vs unknown vs clear | Source carries known value, unknown property, or explicit native clear; matched vassal has local value. | Apply authoritative known value; preserve structurally valid local data for unknown; honor explicit clear, which may make projection ineligible; unsupported field is not clear. P-12/P-13/P-14. |
| S-07 | Role neutrality in synthetic realms | Swap SoT designation between two compatible fake strategies with equivalent granularity. | Same generic C-07/C-08 and CRUD operations; direction reverses without source/target subclass or vendor-pair policy. Native HF→Bambu remains post-beta. P-03/P-08/P-11/P-15. |
| S-08 | Timeout after create may have applied | Target request times out after possible commit. | E-31/E-33; no repeat create or automatic rollback. Fresh later read decides next plan; independent vassals proceed only while source remains valid. P-04/P-17/P-19. |
| S-09 | External edit during execution | Source or vassal observation no longer current, or write contract unsafe. | Stop remaining affected writes, source invalidation stops remaining targets, report partial/unknown changes. Do not promise absence of races where no native concurrency primitive exists. P-16/P-19. |
| S-10 | Reconcile already conforming, then restart | Equivalent source/target observations; empty plan; restart and rerun. | Zero writes, E-32/E-34; after restart no history needed; read fresh. P-06/P-18/P-21. |
| S-11 | Trigger during run and direct source mutation | Schedule/manual trigger overlaps active run; authorized CRUD arrives concurrently. | One pending reconciliation request at most; source CRUD serialized or rejected busy without direct vassal action; subsequent cycle fresh. P-03/P-06/P-20. |
| S-12 | Vassal A unavailable, B valid | Source valid, target A cannot be read, target B has independent proven drift. | A held/incomplete with no writes; B may reconcile while source remains valid; overall incomplete. P-09/P-19. |
| S-13 | Inaccurate local TD and operator-owned cleanup | Existing confidently matched local TD is structurally valid but factually inaccurate or of unknown provenance; source lacks TD; supplied reference differs. Separately, operator may reset native library before reconciliation. | Preserve valid local TD unchanged regardless of factual accuracy or provenance; do not disseminate it. After operator reset, normal reconciliation fills missing required TD only from defensible supplied reference facts, otherwise omits. No special trust/bootstrap mode; structurally unusable properties cannot satisfy required fields. P-13/P-14, D-31. |
| S-14 | Source CRUD and credential failure | Unauthenticated/unauthorized caller or provider session expires during a source mutation. | Reject before dispatch where possible; distinguish definitive failure from indeterminate remote effect; never emit token, never mutate vassal on failed source observation. P-02/P-03/P-04/P-22. |


### Example lineage (illustrative, not a requirement allocation)

AX-VII → D-13/D-20 → P-07 → E-18 → E-35 → C-07 blocked → future EARS requirement: *If a source inventory observation is incomplete or invalid, then the proxy shall dispatch zero vassal mutation operations for that run.* Verification: supply a fixture whose second inventory page fails; assert zero target create/update/delete calls and a blocked result. This can be checked before any merge, with no live account.

## Draft review checkpoint

36 events, 8 commands, 6 actors/participants, 22 policies, 4 modeled boundaries, 13 supporting concepts, 5 read models, 14 worked scenarios. D-18–D-30 are ratified, with D-31 superseding the local-trust/bootstrap portion of D-30. D-32 and D-33 record subsequent clarifications during design review. Domain ratification does not constitute Dev Spec or implementation authorization. The /ddd accept-equivalent handoff was verified after merge.
