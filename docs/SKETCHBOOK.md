# Spoolarchy — Domain Discovery Sketchbook

**Participants:** BJ (Designer), ChatGPT (design partner and facilitator)  
**Date:** 2027-01-01  
**Status:** Reconstructed conception and shaping record; awaiting Designer review. Event storming has not begun.

This document reconstructs agreed decisions from the design conversation preceding repository creation. It is not a record of a completed formal /muse or /ddd session. The ratified [Manifesto](../MANIFESTO.md) is the upstream statement of architectural values. Future discovery appends to this document; corrections supersede earlier decisions rather than erasing them.

## The problem

Filament inventory is maintained independently by tools in the 3D-printing ecosystem, even when those tools describe the same materials. Maintaining redundant ownership information manually creates stale or inconsistent inventories. Specialized tools may need additional properties, such as transmission distance (TD) for HueForge, that the existing inventory provider does not know.

The initial motivating case was making the Bambu Studio cloud Filament Manager inventory available to HueForge, while excluding products whose required optical properties could not be established reliably. BJ confirmed that the broader problem is not Bambu-specific: the operator has one source of truth and wants it available everywhere.

## The shape

Spoolarchy is a filament inventory proxy, not a replacement inventory manager. It reads an authoritative endpoint and drives other configured endpoints toward its inventory. It invokes a role-neutral strategy plugin to interact with each endpoint. User-initiated inventory changes go only to the source. The API is the single operational interface, with a thin web client; settings are declared in a startup file and exposed read-only.

The proxy has no persistent inventory, intermediate database, or synchronization ledger. Endpoint-specific supplemental information is preserved where the source has no authoritative knowledge of that property. The proxy must not redistribute that local knowledge. A destination's inventory membership is still governed by the source.

Initial delivery: a Python application, also packaged as an OCI container. The first strategies are Bambu Cloud and HueForge, with scope and interface details to be validated through domain discovery.

## Decisions

### D-01 — Initial problem: Bambu to HueForge
**Attribution:** BJ.  
**Decision:** Investigate exporting the cloud Filament Manager inventory into the personal HueForge library.  
**Rationale:** Bambu was the trusted record of ownership; manual HueForge inventory was not trusted for membership or TD. A read-only proof of concept established the feasibility of generating a proposed library using vendor reference data.  
**Status:** Historical starting point; generalized by D-03.

### D-02 — Only populated, defensible target records
**Attribution:** BJ, with design partner.  
**Decision:** Do not import a filament into HueForge without a defensible TD value; retain unmatched items in reporting.  
**Rationale:** Incomplete or speculative material properties could cause unsuitable materials to be selected for a HueForge project. Specialty and non-PLA gaps are acceptable if not reliably populated. [AX-V]

### D-03 — Generalize to a filament inventory proxy
**Attribution:** BJ.  
**Supersedes:** D-01 as the product scope (the use case remains).  
**Decision:** One arbitrary configured inventory SoT drives multiple configured endpoints; Bambu is the first strategy rather than a hardcoded authority.  
**Rationale:** The interoperability problem is independent of the vendor. The application should not become another inventory manager. [AX-I, AX-XII]

### D-04 — Authoritative, one-way distribution
**Attribution:** BJ.  
**Decision:** Exactly one SoT; destination drift is corrected without interactive conflict negotiation or merging destination knowledge back into the source.  
**Rationale:** Eliminates synchronization ambiguity and makes reconciliation predictable. [AX-I, AX-IV]

### D-05 — No persistent application inventory
**Attribution:** BJ and design partner.  
**Decision:** No application-owned inventory database or persistent reconciliation ledger.  
**Rationale:** The application is a replaceable intermediary. Durable inventory belongs to configured endpoints. [AX-II]

### D-06 — Python application plus container
**Attribution:** BJ.  
**Decision:** Package a platform-conscious Python application, with an OCI container as an additional distribution method.  
**Rationale:** Local execution can support casual users; containers support homelabs and deployment automation. Direct filesystem access can be supplied by the operator rather than requiring a remote agent.

### D-07 — Initial strategy split (superseded)
**Attribution:** Design partner proposal.  
**Decision:** Initially proposed role-specific source and destination capability interfaces.  
**Rationale:** Avoided requiring an operation an endpoint might not support.  
**Status:** Superseded by D-08.

### D-08 — One role-neutral strategy interface
**Attribution:** BJ; accepted by design partner.  
**Supersedes:** D-07.  
**Decision:** One strategy interface exposes inventory CRUD; configuration assigns the source/destination role. The reconciliation engine owns the authority policy.  
**Rationale:** An endpoint should be able to change roles by configuration rather than implementation. A strategy interacts with an endpoint without knowing or deciding how much authority it has. Data-model differences remain a discovery subject. [AX-III]

### D-09 — Declarative, immutable startup configuration
**Attribution:** BJ.  
**Decision:** Each endpoint selects a strategy and supplies its required configuration. One explicit source designation identifies the authoritative endpoint. No settings CRUD in the running portal.  
**Rationale:** Configuration should be deliberate and inspectable, rather than a second management plane. [AX-III, AX-IX]

### D-10 — REST-first, thin client
**Attribution:** BJ.  
**Decision:** Expose source inventory CRUD, endpoint inspection, and effective settings through REST; the web client uses the same contract as scripts and agents.  
**Rationale:** API usability is fundamental, not a secondary integration feature. [AX-X]

### D-11 — No application-persisted secrets
**Attribution:** BJ and design partner.  
**Decision:** Interactive credentials remain in memory; any durable secret management is external and operator-controlled.  
**Rationale:** Restart-time authentication is acceptable for the initial use case in exchange for avoiding credentials on disk. Specific provider authentication mechanisms remain unverified. [AX-XI]

### D-12 — Preserve endpoint-local unknown-to-source properties
**Attribution:** BJ raised the TD example; design partner proposed the axiom; BJ approved.  
**Decision:** Preserve a matched endpoint's supplemental property when the source has no authoritative value; never propagate the destination's value to another endpoint. An explicit authoritative value or clear is distinct from an unknown property.  
**Rationale:** Absence of knowledge must not erase specialized local knowledge. This is property-level authority without competing inventory authorities. Inventory removal still follows the SoT. [AX-VI]

### D-13 — Fail closed on uncertain inventory
**Attribution:** Design partner; ratified through the manifesto.  
**Decision:** No destination mutation from an incomplete, invalid or failed source snapshot; an authentic complete empty snapshot remains authoritative.  
**Rationale:** Retrieval failure cannot be confused with an instruction to delete inventory. [AX-VII]

### D-14 — Deterministic reconciliation
**Attribution:** Design partner; ratified through the manifesto.  
**Decision:** Equivalent snapshots produce deterministic results; converged endpoints receive no unnecessary writes; interrupted operations re-read actual state.  
**Rationale:** Idempotence and convergent behavior reduce recovery complexity without persistent proxy history. [AX-VIII]

### D-15 — Name and architectural charter
**Attribution:** BJ chose Spoolarchy from design partner proposals; both ratified the manifesto.  
**Decision:** The project is Spoolarchy, a filament inventory proxy. The twelve-axiom manifesto governs design and requires explicit amendment for exceptions.  
**Rationale:** Clear domain identity, recognizable purpose, and an enduring decision-making framework.

### D-16 — Adopt the existing SDLC methodology
**Attribution:** BJ and design partner.  
**Decision:** Use the Wave Engineering workflow's discovery, Domain Model, Dev Spec, verification and backlog structure, adapting its tooling where unavailable. Maintain an experiment journal.  
**Rationale:** The existing methodology covers the roadmap without inventing an alternate SDLC. Cross-agent portability is an additional learning opportunity; ceremony can be scaled without sacrificing review or traceability.

### D-17 — Bound the MVP to Bambu → HueForge
**Attribution:** BJ; design partner concurs.  
**Decision:** The initial MVP/beta validates Bambu Studio's cloud Filament Manager as the source of truth and HueForge's personal inventory as a destination. The reverse direction, additional endpoint strategies, and automated remote metadata enrichment (e.g., community TD sources) are post-beta work.  
**Rationale:** A working vertical slice establishes the reconciliation behavior and delivers immediate utility before broadening compatibility. This scopes implementation and end-to-end verification, not the architecture: the shared role-neutral strategy contract remains mandatory (D-08, AX-III). Local or supplied reference data and valid endpoint-local properties remain available for the initial projection (D-02, D-12, AX-V/VI); unknown required TD values must not be guessed. A later HF → BS end-to-end test will validate role reversal rather than introducing it as a second reconciliation engine.  
**Resolves:** Q-12.

## Open questions

Questions remain unresolved unless explicitly marked resolved; none should be treated as a silent design decision.

| ID | Question | Disposition |
|---|---|---|
| Q-01 | What constitutes the stable domain identity of a filament product versus a physical spool? How are ambiguous cross-endpoint matches handled? | Behavioral — DDD. |
| Q-02 | How is a complete source snapshot distinguished from a partial result, including pagination, authentication failures, and invalid records? | Behavioral — DDD. |
| Q-03 | What is the exact meaning of absent, unknown, explicitly cleared, unsupported, and known properties? How does source authority intersect with reference enrichment? | Behavioral — DDD. |
| Q-04 | What matching and scope rules allow deterministic preservation of destination-local knowledge across renames, product aggregation, and deletion? | Behavioral — DDD. |
| Q-05 | What happens with concurrent source or destination modifications, partial writes, interrupted runs, and external applications rewriting files? | Behavioral — DDD. |
| Q-06 | What triggers reconciliation (startup, periodic, source mutations, explicit command)? Which execution and error states are visible? | Behavioral — DDD. |
| Q-07 | What roles may a human, API client, local agent, scheduler, and endpoint exercise? | Behavioral — DDD. |
| Q-08 | What should role reversal do when an endpoint cannot represent all properties or individual spool multiplicity of its former SoT? | Behavioral — DDD. |
| Q-09 | Does the Bambu cloud provider support a usable, compliant third-party OAuth or other interactive authentication flow for SSO accounts? | Technical spike — Dev Spec; writable inventory API has been documented by community research, not verified against the account. |
| Q-10 | What are the precise HueForge file contracts, lifecycle and write-concurrency semantics for supported versions? | Technical spike — Dev Spec. |
| Q-11 | What packaging license, project dependencies, UI technology and deployment/authentication defaults will be selected? | Design — confirm during Dev Spec; prior suggestions are not decisions. |
| Q-12 | ~~Is the initial published project scope limited to Bambu and HueForge, including role reversal, or does MVP validate the initial direction only while preserving the role-neutral contract?~~ | RESOLVED → D-17. Initial beta: Bambu → HueForge; role reversal deferred. |

## Handoff readiness

The product identity, intent, architectural constraints and initial adapters are established. Remaining questions predominantly concern behavior and implementation feasibility. Q-12 warrants a scope confirmation before the formal domain model is accepted. The Designer should review the reconstruction and explicitly confirm moving into Stage 1 of /ddd begin.

No event catalog, commands, actors, policies, aggregates or read models have yet been accepted. Event storming stages will be appended below this handoff.

**Handoff update (2027-01-01):** Q-12 is resolved by D-17. The remaining scope review and explicit Designer confirmation to begin event storming are still pending.


# Event storming — delegated discovery draft

**Date:** 2027-01-01  
**Status:** Designer approved PR #2 and authorized the facilitator to advance autonomously until a blocking design decision is encountered; proposed decisions are collected for consolidated review. No proposal is ratified merely by this delegation. The prior discovery handoff is preserved above; D-17 remains accepted. The manifesto controls where a proposal conflicts with it.

## Stage 1: Domain Context

**Project:** Spoolarchy — Filament Inventory Proxy.  
**Description:** Stateless authority distribution, configured endpoint strategies and one generic reconciliation engine.  
**Problem:** One real inventory should be available everywhere without repeated ownership entry, contradictory inventories or speculative specialized data.  
**In scope:** Source CRUD routed only to the configured SoT, authorized API queries/commands, scoped destination projection and reconciliation, local/supplied metadata enrichment, reporting and deployment as a Python application/container. Beta validates Bambu Cloud → HueForge, not the reverse.  
**Excluded:** Persistent proxy inventory, conflict merge/bidirectional sync, runtime config CRUD, printer monitoring/control, purchasing/accounting, automatic remote metadata collection, actual additional endpoints and reverse direction in beta.  
**Actors (proposed):**

| ID | Actor | Responsibility |
| --- | --- | --- |
| A-01 | Operator (human) | Chooses startup config and trust scope; initiates authorization, source CRUD, reconciliation and queries. Human review of design is not a runtime conflict-approval gate. |
| A-02 | Authorized API client (script/agent/web UI) | Acts within granted operator permissions; same REST operations and validation, never accesses destination mutation or configuration changes directly. |
| A-03 | Scheduler / lifecycle trigger (system) | Requests reconciliation when configured lifecycle/periodic or confirmed source-change policy fires; never edits inventory. |
| A-04 | Proxy orchestrator (system) | Validates configuration, authorizes operations, serializes mutations, reads canonical observations, projects, computes changes, verifies outcomes and exposes diagnostics. |
| A-05 | Configured endpoint (external system via strategy) | Holds native durable inventory, reports observations/capabilities and returns mutation outcomes. SoT or destination is configuration-assigned; role does not define a separate implementation. |
| A-06 | Reference input (external data, not an authority or runtime command actor) | Provides supplied/vetted product facts and attribution for projection. May be a mounted vendor catalog; remote retrieval deferred. |

The scheduler and proxy orchestrator are system actors (not AI agents); a human or authorized programmatic client initiates intent. External endpoints execute native operations; reference inputs are data, not actors with authority. Designer confirms actor scope at final review.

## Stage 2: Events (Brainstorm)

Unordered elicitation including unhappy paths; identifiers are assigned in Stage 3. Conceptual domain events are facts about the operation, not a commitment to event sourcing, a broker, or stored messages.

- Configuration accepted
- Configuration rejected
- Configuration submitted
- Destination conformity established
- Destination not fully reconciled
- Destination record created
- Destination record removed
- Destination record updated
- Destination snapshot rejected
- Destination snapshot validated
- Destination write outcome indeterminate
- Destination write rejected
- Endpoint authorization required
- Endpoint connected
- Endpoint unavailable
- Plan invalidated
- Product correspondence established
- Product correspondence uncertain
- Projection evaluated
- Projection omission identified
- Reconciliation blocked
- Reconciliation completed
- Reconciliation incomplete
- Reconciliation plan calculated
- Reconciliation request coalesced
- Reconciliation requested
- Reconciliation started
- Source mutation outcome indeterminate
- Source mutation rejected
- Source mutation requested
- Source observation received
- Source record created
- Source record removed
- Source record updated
- Source snapshot rejected
- Source snapshot validated

Questions prompted by the brainstorm: Can a mutation be indeterminate? Can a source read be complete yet contain a projection gap? Can a destination be unavailable while another converges? Does an unknown field clear a local value? Does a newly empty, complete inventory differ from a failed read? The proposals below answer these explicitly.

## Stage 3: Events Timeline

| ID | Phase | Event | Triggered by |
| --- | --- | --- | --- |
| E-01 | Activation | Configuration submitted | C-01 |
| E-02 | Activation | Configuration accepted | C-01 |
| E-03 | Activation | Configuration rejected | C-01 |
| E-04 | Connection | Endpoint connected | C-02 |
| E-05 | Connection | Endpoint authorization required | C-02, C-03, C-04, C-05, C-07, C-08 |
| E-06 | Connection | Endpoint unavailable | C-02, C-03, C-04, C-05, C-07, C-08 |
| E-07 | Source mutation | Source mutation requested | C-03, C-04, C-05 |
| E-08 | Source mutation | Source mutation rejected | C-03, C-04, C-05 |
| E-09 | Source mutation | Source record created | C-03 |
| E-10 | Source mutation | Source record updated | C-04 |
| E-11 | Source mutation | Source record removed | C-05 |
| E-12 | Source mutation | Source mutation outcome indeterminate | C-03, C-04, C-05 |
| E-13 | Reconciliation trigger | Reconciliation requested | C-06 |
| E-14 | Reconciliation trigger | Reconciliation request coalesced | C-06 |
| E-15 | Reconciliation trigger | Reconciliation started | C-07 |
| E-16 | Source observation | Source observation received | C-07 |
| E-17 | Source observation | Source snapshot validated | C-07 |
| E-18 | Source observation | Source snapshot rejected | C-07 |
| E-19 | Destination assessment | Destination snapshot validated | C-08 |
| E-20 | Destination assessment | Destination snapshot rejected | C-08 |
| E-21 | Destination assessment | Product correspondence established | C-08 |
| E-22 | Destination assessment | Product correspondence uncertain | C-08 |
| E-23 | Destination assessment | Projection evaluated | C-08 |
| E-24 | Destination assessment | Projection omission identified | C-08 |
| E-25 | Destination assessment | Reconciliation plan calculated | C-08 |
| E-26 | Destination assessment | Plan invalidated | C-08 |
| E-27 | Destination application | Destination record created | C-08 |
| E-28 | Destination application | Destination record updated | C-08 |
| E-29 | Destination application | Destination record removed | C-08 |
| E-30 | Destination application | Destination write rejected | C-08 |
| E-31 | Destination application | Destination write outcome indeterminate | C-08 |
| E-32 | Destination verification | Destination conformity established | C-08 |
| E-33 | Destination verification | Destination not fully reconciled | C-08 |
| E-34 | Run outcome | Reconciliation completed | C-07 |
| E-35 | Run outcome | Reconciliation blocked | C-07 |
| E-36 | Run outcome | Reconciliation incomplete | C-07 |
Branching, not a global event log. E-17 gates all destination writes; E-22/E-24 can coexist with proven independently eligible records; E-26/E-30/E-31 stop unsafe/failed work. E-35 is pre-write blocking; E-36 is incomplete after valid source admission. The formal model describes event meanings.

## Stage 4: Commands

| ID | Command | Actor(s) | Event progression | Decision / exit |
| --- | --- | --- | --- | --- |
| C-01 | Activate configuration | A-01 (startup), A-04 | E-01 → E-02 or E-03 | Operator supplies immutable config; invalid activation is not an empty inventory. |
| C-02 | Establish endpoint access | A-01 or A-02 (authorized initiation), A-04 | E-04 or E-05/E-06 | Establish/restore connection; operator may need interactive authorization. No authority assigned here. |
| C-03 | Create authoritative inventory record | A-01, A-02 | E-07 → E-09 or E-08/E-12; E-05/E-06 as applicable | Caller chooses creation and supplies required properties; scope/authority and outcome checked. |
| C-04 | Update authoritative inventory record | A-01, A-02 | E-07 → E-10 or E-08/E-12; E-05/E-06 as applicable | Caller chooses existing native identity and explicit changes; unknown/clear semantics maintained. |
| C-05 | Remove authoritative inventory record | A-01, A-02 | E-07 → E-11 or E-08/E-12; E-05/E-06 as applicable | Caller explicitly chooses deletion; no destination writes directly from API. |
| C-06 | Request reconciliation | A-01, A-02, A-03 or A-04 (configured policy) | E-13 → E-14 (busy) or trigger C-07 | Caller requests or configured policy triggers; no interactive merge approval. |
| C-07 | Execute admitted reconciliation | A-04 | E-15 → E-16 → E-17 or E-18; E-05/E-06 as applicable; E-17 → C-08 for each destination → E-34/E-36; E-18 → E-35 | Mechanical run. Ends at verified completion, blocked, or incomplete; no unbounded loop. |
| C-08 | Reconcile one destination | A-04 invoking A-05 | E-19 or E-20 → E-33; E-05/E-06 as applicable; E-19 → E-21 and/or E-22 → E-23 [E-24] → E-25 → E-26 or finite E-27/E-28/E-29 sequence; E-30/E-31 stop; end E-32 or E-33 | Automatic after validated source. No-op is a valid empty mutation plan; uncertain identities or unsafe writes are held; verify outcomes. |

CRUD is kept separate because each expresses a distinct human/client intent; internal validation, mapping, planning, individual mutations and verification are one serial/branching C-08 command rather than user approval gates. C-06 requests work; C-07 and C-08 are automatic execution commands. Read-only queries are not inventory mutation commands.

## Stage 5: Actors

| ID | Actor | Responsibility |
| --- | --- | --- |
| A-01 | Operator (human) | Chooses startup config and trust scope; initiates authorization, source CRUD, reconciliation and queries. Human review of design is not a runtime conflict-approval gate. |
| A-02 | Authorized API client (script/agent/web UI) | Acts within granted operator permissions; same REST operations and validation, never accesses destination mutation or configuration changes directly. |
| A-03 | Scheduler / lifecycle trigger (system) | Requests reconciliation when configured lifecycle/periodic or confirmed source-change policy fires; never edits inventory. |
| A-04 | Proxy orchestrator (system) | Validates configuration, authorizes operations, serializes mutations, reads canonical observations, projects, computes changes, verifies outcomes and exposes diagnostics. |
| A-05 | Configured endpoint (external system via strategy) | Holds native durable inventory, reports observations/capabilities and returns mutation outcomes. SoT or destination is configuration-assigned; role does not define a separate implementation. |
| A-06 | Reference input (external data, not an authority or runtime command actor) | Provides supplied/vetted product facts and attribution for projection. May be a mounted vendor catalog; remote retrieval deferred. |

| Actor | Commands | Responsibility |
| --- | --- | --- |
| A-01 | C-01–C-06 as applicable | Chooses startup policy, authorized source CRUD and reconcile; may handle interactive credential requirement. |
| A-02 | C-02–C-06 as authorized | Same public contract; cannot change runtime config or write targets directly. |
| A-03 | C-06 | Configured triggers only. |
| A-04 | C-01,C-02,C-06–C-08; dispatches C-03–C-05 | Deterministic validation and execution. |
| A-05 | Participates in C-02–C-05,C-07,C-08 | Returns native read and CRUD outcomes, does not select authority. |
| A-06 | No command | Returns/supplies reference facts, not ownership. |


## Stage 6: Policies

| ID | Type | When / condition | Proposed behavior / rationale |
| --- | --- | --- | --- |
| P-01 | Quality | E-01 | Invalid configuration cannot establish authority. |
| P-02 | Quality | E-03, E-05, E-06 | Readiness and credentials are not inventory membership. |
| P-03 | Quality | E-07 | Source edits have a single authority and no bypass. |
| P-04 | Quality | E-12, E-30, E-31 | Timeout does not imply nonexecution. |
| P-05 | Cascade | E-02, E-04, E-09, E-10, E-11 | Reconciliation is policy-driven, not confirmation-driven. |
| P-06 | Quality | E-13 | Process-local coordination prevents overlapping self-induced writes. |
| P-07 | Quality | E-16, E-05, E-06 | Distinguishes absence from failed retrieval. |
| P-08 | Cascade | E-17 | The engine assigns roles, not strategy implementations. |
| P-09 | Quality | E-19, E-20 | No claim of scope or absence without evidence. |
| P-10 | Quality | E-19, E-21, E-22 | Preserves local knowledge on real correspondence and prevents destructive misidentification. |
| P-11 | Quality | E-21, E-23 | Projection is not lossless identity or stock reconstruction. |
| P-12 | Quality | E-23 | Truth and knowledge absence are distinct. |
| P-13 | Quality | E-23, E-21 | Preserves specialized data without federation of authority. |
| P-14 | Quality | E-23, E-24 | Only defensible records appear as available for target usage. |
| P-15 | Quality | E-23, E-24, E-22 | One generic reconciliation engine, representation-aware, no vendor-pair branching. |
| P-16 | Quality | E-25, E-26 | External writers and unsafe destructive actions cannot be ignored. |
| P-17 | Loop | E-25, E-27, E-28, E-29, E-30, E-31, E-26 | Bounds execution and handles partial success without replay. |
| P-18 | Quality | E-25, E-27, E-28, E-29, E-30, E-31, E-26, E-24 | Conformity must be established by evidence, not assumed from status code. |
| P-19 | Cascade | E-20, E-32, E-33 | Isolates destination failure without continuing from invalid truth. |
| P-20 | Loop | E-34, E-35, E-36, E-09, E-10, E-11, E-08, E-12, E-14 | Retry is a new reconciliation, not replay. |
| P-21 | Notification | E-03, E-05, E-06, E-08, E-12, E-14, E-18, E-22, E-24, E-26, E-30, E-31, E-32, E-33, E-34, E-35, E-36 | Operator and clients can inspect truth without a second inventory or hidden ledger. |
| P-22 | Quality | E-01, E-04, E-05, E-07, E-13 | One public operational contract, not privileged UI and no secret capture. |
The formal policy table contains the complete When/Then rules for these IDs, linked to the proposals recorded below. Join gates P-01/P-07/P-09/P-16; bounded loops P-17/P-20.

## Stage 7: Aggregates and value objects

| ID | Boundary | Invariants |
| --- | --- | --- |
| AG-01 | Runtime Configuration (root) | Exactly one SoT; roles/scope/strategy configuration immutable during activation; credentials excluded from effective view; no mutation unless valid. |
| AG-02 | Endpoint Inventory (externally owned aggregate boundary) | Native record identity local to endpoint; no invented physical stock; known/unknown fields retained with provenance; destination is only mutated through scoped reconciliation. |
| AG-03 | Reconciliation Run (transient root) | One mutating cycle admitted at a time; source snapshot valid before any target write; no current-authority reversal inside run; no persistent report/plan or replay; terminal status reflects observed outcomes. |
| AG-04 | Destination Work (child of AG-03, not independent root) | No target writing without valid scope and source; hold uncertainty; no writes to unmatched ambiguous identity; finite operations, stop on unsafe/failure; inspect after mutation. |
Supporting concepts: EndpointDefinition; ProductIdentity; NativeRecordIdentity; PhysicalInventoryUnit; ProductMembership; KnowledgeValue; ReferenceFact; InventorySnapshot; IdentityAssessment; Projection; MutationPlan; MutationOutcome; ReconciliationResult. Only external inventory is durable. The formal model specifies lifecycle, transitions, relationship tree, and detailed concepts. Runtime config is external; run/plan/result are transient.

## Stage 8: Read Models

| ID | Read model | Actor | Informs |
| --- | --- | --- | --- |
| RM-01 | Effective configuration & readiness | A-01/A-02 | C-01, C-02, C-06 |
| RM-02 | Authoritative inventory | A-01/A-02 | C-03,C-04,C-05,C-06 |
| RM-03 | Destination inventory and conformity | A-01/A-02 | C-06 |
| RM-04 | Current/latest reconciliation outcome | A-01/A-02 | C-06 (observe/retry) |
| RM-05 | Authoritative mutation outcome | A-01/A-02 | C-03,C-04,C-05 |
Queries expose availability, uncertainty, coverage and redacted information without requiring a stored read model. See formal model §8 for required information.

## Proposed decisions from discovery (not ratified)

### D-18 — Distinguish product from physical inventory unit
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-01.  
**Decision proposed:** A product describes material identity; a spool is a separately identifiable physical holder of that product. Product-only membership is a legitimate inventory representation, not a fictional spool. Known multiplicity and weights are preserved only where representable; a known-empty/retired unit contributes no available product, while unknown weight alone is not proof of depletion.  
**Rationale:** Bambu can have several spools and HueForge one product. Separating granularity avoids phantom stock and premature loss of identity.  
**Trace:** AX-III, V, VI.

### D-19 — Require defensible identity before mutation
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-01, Q-04.  
**Decision proposed:** Native record IDs identify records only within an endpoint. Cross-endpoint product matching requires a deterministic, defensible equivalence using normalized manufacturer, family/material, variant/color and any reliable product identifiers or explicit aliases. Never treat nearest color, name similarity or unverified free-form notes as sufficient identity evidence. Preserve source records with unresolved identity in the report.  
**Rationale:** No persistent cross-endpoint mapping is necessary; exact identities or explicit, externally provided alias data are repeatable. Ambiguity cannot justify destructive change.  
**Trace:** AX-II, IV, V, VIII.

### D-20 — Distinguish complete retrieval from representational gaps
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-02.  
**Decision proposed:** A snapshot must explicitly establish that its configured scope was retrieved in full, with a valid envelope and accountable records. A failed page, malformed/unaccountable records or unproven completion blocks all reconciliation from the source; a valid empty snapshot authorizes removal within configured destination scope. A valid, identifiable record lacking a target-required property is a projection gap, not a failed snapshot.  
**Rationale:** Protects against treating partial cloud responses as authoritative or blocking all useful work merely because specialized metadata is unknown.  
**Trace:** AX-I, V, VII.

### D-21 — Use explicit knowledge and authority semantics
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-03.  
**Decision proposed:** For each supported domain property distinguish known value, explicitly cleared, and unknown; unsupported is a capability declaration that reads as unknown for authority, not a clear instruction. A native null is unknown unless its contract proves an explicit clear. A known invalid or contradictory authoritative value is quarantined, not silently replaced from a lower authority.  
**Rationale:** Prevents erasing local values, manufacturing assertions and treating native null semantics as universal.  
**Trace:** AX-V, VI.

### D-22 — Preserve valid local values; constrain enrichment
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-03, Q-04.  
**Decision proposed:** For a confidently matched, eligible product, authoritative known values or explicit clears prevail. For unknown fields, retain qualifying existing endpoint-local values; fill remaining gaps only with defensible, attributable supplied reference data. Local data may never be used as evidence for another endpoint. If a required property cannot be populated, omit the entry from active availability and report why; do not invent a value. Authoritative invalid or explicit cleared required values cannot be repaired silently.  
**Rationale:** Honors endpoint-local knowledge while ensuring the target library is usable. Automated remote enrichment is out of beta scope; reference precedence conflicts must be visible.  
**Trace:** AX-I, IV, V, VI.

### D-23 — Define managed scope and handle uncertain deletions conservatively
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-04.  
**Decision proposed:** Reconcile only the configured managed inventory, never vendor catalogs or unrelated endpoint data. Remove provably surplus managed records or confidently identified but ineligible active records; retain uncertain candidates (hold, do not claim convergence) while resolving matching or validation. If uncertainty cannot be bounded to identifiable candidates, hold the affected destination; otherwise allow proven independent mutations.  
**Rationale:** Avoids deleting an owned filament merely because cross-endpoint matching failed, without turning destination ownership into a second SoT.  
**Trace:** AX-IV, V, VII.

### D-24 — Make materialized projections role-neutral
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-01, Q-08.  
**Decision proposed:** The engine operates on canonical observations plus declared endpoint representation capabilities (e.g., product membership or distinct physical units). Strategies translate representation and execute common CRUD; the engine selects authority, desired membership and actions. A strategy may report unsupported or unrepresentable data explicitly, never implement a vendor-pair policy. An endpoint with less granularity does not authorize the proxy to invent more granular stock.  
**Rationale:** Preserves one engine and reversible roles in architecture, with no promise of post-beta real provider role-reversal support.  
**Trace:** AX-I, III, V.

### D-25 — Use a single admitted reconciliation against fresh observations
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-05, Q-06.  
**Decision proposed:** A configured startup trigger, explicit operator/API request, optional configured periodic trigger, or confirmed source mutation may request a run. Admit one mutating cycle at a time; coalesce overlapping requests into a bounded pending request. Never replay a prior plan after a restart; read current source and destination again. A source mutation requested while a run is active is serialized or rejected as busy, not applied mid-cycle.  
**Rationale:** Maintains deterministic behavior without a persistent queue or ledger and limits self-inflicted concurrency.  
**Trace:** AX-II, VIII, IX.

### D-26 — Validate plan freshness and halt unsafe writes
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-05.  
**Decision proposed:** Before applying, establish source and destination observations are still sufficiently current; use native revision/conditional operations where available, otherwise verify immediately before the relevant writes and acknowledge the remaining race. Stop if detected drift, scope change or loss of safe application guarantees. A provider that cannot safely apply destructive reconciliation in a deployment must report a hold, not pretend a read/compare is atomic. Preserve unrelated fields in writes; check actual post-write state.  
**Rationale:** No distributed transaction is assumed. The Dev Spec must establish a safe HueForge file-write contract and documented external-writer constraints.  
**Trace:** AX-IV, VII, VIII.

### D-27 — Use corrective convergence, not rollback or blind replay
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-05.  
**Decision proposed:** Order independent mutations deterministically; plan creates/updates before deletion when dependencies permit. On failure or indeterminate write outcome, stop mutations for that destination, report observed/unknown effects, and re-read on a later run; do not replay possibly successful creates or undo confirmed changes. Other independent destinations may continue while source remains valid. Verify convergence on observation, not on an HTTP success alone.  
**Rationale:** State lives at endpoints; retrying from fresh facts avoids duplication and unnecessary rollback. Network failure after acceptance is explicitly distinct from rejection.  
**Trace:** AX-II, VII, VIII.

### D-28 — Separate initiating authority from execution
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-07.  
**Decision proposed:** Authorized operator and authorized programmatic clients have the same API-level source CRUD and reconcile controls; destination inspection is read-only. Scheduler initiates reconciliation only, never source CRUD. Endpoint participants report observations and execute commands but never designate authority; the service rejects invalid or out-of-scope requests before dispatch.  
**Rationale:** Maintains a single public contract and prevents a scheduler, UI or agent becoming a competing source.  
**Trace:** AX-I, III, IX, X, XI.

### D-29 — Expose transient status and outcomes; retain no implicit history
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-05, Q-06.  
**Decision proposed:** Expose present connection state, current/latest in-memory run outcome, changed/unchanged/omitted/held/failed/unknown counts and attributable reasons; distinguish unavailable from empty, and partial from converged. Report via API and redacted diagnostics; no on-disk run history, hidden mapping ledger, or token emission. Restart loses transient status, not inventory.  
**Rationale:** Operators and agents need evidence without converting the proxy into a recorder.  
**Trace:** AX-II, V, VII, X, XI.

### D-30 — Keep the first beta realistic and trust explicit
**Attribution:** Facilitator proposal for consolidated Designer review.  
**Addresses:** Q-03, Q-08, Q-10.  
**Decision proposed:** A prior untrusted personal HueForge library is not automatically a trusted TD reference set. Existing local TD eligibility must be determined by an explicit trust policy or pre-vetted library/reference input; an operator-approved bootstrap may be needed, not an implicit one-time application behavior. Preserve qualifying manual endpoint-local values during normal operation. Defer actual reverse-direction stock semantics and live remote enrichment beyond the beta; use synthetic role-swapping tests to prove the common contract.  
**Rationale:** The same file may contain user-entered data without provenance. A persistent first-run ledger or unapproved trusted-by-default heuristic would contradict the charter.  
**Trace:** AX-II, III, V, VI.

## Open questions — discovery disposition update

This register extends the original, without erasing prior questions or marking facilitator proposals accepted.

| ID | Disposition (proposed unless accepted previously) |
| --- | --- |
| Q-01 | Proposed resolution D-18,D-19,D-24; exact vendor mapping and alias/color semantics remain provider research (Q-10). |
| Q-02 | Proposed D-20/P-07; validate actual cloud pagination and completeness contract in spike. |
| Q-03 | Proposed D-21,D-22,D-30; precedence and trust bootstrapping highlighted for review. |
| Q-04 | Proposed D-19,D-22,D-23; test same product, multiple units, collisions and uncertain matches. |
| Q-05 | Proposed D-25–D-29; native conditional/atomic writes and external-app concurrency remain Q-10/Q-14. |
| Q-06 | Proposed D-25,D-29; startup, periodic and source-change triggers are configurable, exact defaults belong in Dev Spec (Q-15). |
| Q-07 | Proposed D-28; concrete auth mechanisms and policy config belong in Dev Spec. |
| Q-08 | Proposed D-18,D-24,D-30; architecture is role-neutral, actual reverse-direction semantics and E2E post-beta (D-17). |
| Q-09 | OPEN technical feasibility: authorized Bambu auth including SSO, token expiry, supported create/update/delete and complete retrieval. No live mutations may be assumed verified. |
| Q-10 | OPEN technical feasibility: HueForge version-specific personal library format, ownership scope, stable identity, applicable native write semantics and concurrency with a running application. Protect vendor/unowned libraries. |
| Q-11 | OPEN detailed design: license, dependencies, UI technology, deployment and authentication defaults. No package or license selection assumed. |
| Q-12 | Resolved by accepted D-17: one-way beta; reverse and remote enrichment later. |
| Q-13 | OPEN implementation/trust evidence: how to recognize qualifying local TD in HueForge without provenance or history; propose documented vetted bootstrap or explicit allow/trust input. User's pre-existing untrusted library is not automatically cleared, overwritten, or adopted. Resolve prior to enabling real writeback. |
| Q-14 | OPEN technical safety: which revision, compare/conditional-write and file locking/cooperation guarantees are actually available. If a reliable destructive-write precondition cannot be established for a destination deployment, report hold; no promise of atomic compare-and-write. |
| Q-15 | OPEN detailed design: default trigger configuration, cadence, auth/readiness behavior, API outcome/error schema, bounds on timeouts and retries. No mandatory interval presumed. |
| Q-16 | OPEN implementation boundary: concrete endpoint granularity/CRUD capability validation including unsupported operation handling. Generic mock role swap required; live HF→Bambu mapping and safety verification deferred. |


## Worked domain scenarios for review

The 14 worked scenarios S-01 through S-14 are cataloged once in [Domain Model Appendix B](DOMAIN-MODEL.md#appendix-b-worked-scenarios). They cover physical granularity, failed versus empty snapshots, identity, missing TD, property authority, generic role swapping, partial outcomes, races, idempotence, trigger admission, isolated target failure, historical TD trust and access errors.

## Discovery checkpoint

Eight stages drafted: 36 event types, 8 commands, 6 actors/participants, 22 policies, 4 modeled boundaries (3 roots and one child), 13 supporting value objects, 5 read models. D-18–D-30 are proposed, not approved. Technical feasibility questions are explicitly deferred to Dev Spec spikes; no provider credentials or live inventory mutations were used. A draft formal model is available in DOMAIN-MODEL.md. The next gate is consolidated review followed by explicit /ddd accept; no Dev Spec has been generated.


## Consolidated Designer ratification

**Date:** 2027-01-01.

BJ ratified D-18–D-30, agreed to resolve Q-09/Q-10/Q-14/Q-16 through empirical implementation investigations, and agreed to resolve Q-11/Q-15 during Dev Spec. Q-01–Q-08 are closed as domain decisions; Q-12 was previously closed. The historical proposals above remain unchanged as a record of discovery. Q-13 is now closed by the following decision, which supersedes the trust/bootstrap portion of D-30 and clarifies D-22. Other portions of D-30 remain ratified.

### D-31 — Local data correctness belongs to the endpoint operator

**Attribution:** BJ, consolidated Designer review; direct application of AX-I, AX-II, AX-IV, AX-V, AX-VI and AX-XII.  
**Addresses:** Q-03, Q-13.  
**Decision:** For a confidently matched product where the SoT has no authoritative property value, retain the endpoint's existing structurally valid value regardless of its factual correctness, origin, or disagreement with a supplied reference. Native structural admissibility and projection eligibility still apply; a malformed or missing required property cannot make an entry eligible by itself. Supplied attributable reference data remains a gap-filling input, never a competing authority. No endpoint-local factual trust assessment, provenance registry, trust configuration, special bootstrap, or automatic first-run cleanup. Endpoint-local values never propagate elsewhere. If the operator distrusts their existing native inventory, correction or reset is their responsibility, outside the proxy. Ordinary reconciliation follows, using the same rules as every subsequent run. No live data deletion is authorized or performed by this decision.  
**Rationale:** Absolute authority inside the defined jurisdiction and deliberate noninterference outside it. The proxy does not judge or repair independent local knowledge. BJ intends to start over with his own HueForge personal library rather than preserve inaccurate learning-era entries, but this is an operator action, not a product feature.  
**Trace:** AX-I, II, IV, V, VI, XII; P-13/P-14; S-13.

**Current handoff:** Decisions ratified in conversation, documented in the Domain Model. PR #4 remains subject to repository merge approval and the formal /ddd accept handoff; no Dev Spec or implementation started. Remaining empirical gates: Q-09/Q-10/Q-14/Q-16. Detailed design: Q-11/Q-15. Q-13 no longer requires a separate technical spike.


## Terminology and architectural amendment during Dev Spec review

### D-32 — Realms, Sovereign, Vassals; initiation is not authority

**Date:** 2027-01-01.  
**Attribution:** BJ and ChatGPT; Designer affirmed terminology and proposed AX-XIII as a corollary of AX-IV, V and VI.  
**Decision:** Adopt Realm for the configured inventory system instance, Sovereign for the single authoritative Realm, Vassal for each non-sovereign Realm, and Strategy for the role-neutral native adapter. Reserve endpoint for its conventional API meaning. Add AX-XIII: “The direction of a request is not the direction of authority.” An authorized Vassal may in principle initiate reconciliation without becoming an SoT, broadening jurisdiction, changing projection precedence, or disseminating its local knowledge. D-28's separation of initiation and execution remains controlling.  
**Rationale:** A Realm is independent beyond the Sovereign's jurisdiction. Some integrations may require polling or be unable to receive unsolicited mutations; an integration mechanism must not determine inventory authority. Actual HueForge plugin capabilities remain unverified.  
**Scope:** Terminology and architectural values only. No Vassal polling feature, API route, new requirements, runtime roles, events, commands, policies, implementation stories, or tests added to beta. Future integration design may choose Strategy-specific transport and/or an authorized application-level request affordance, subject to normal design review. Earlier discovery entries retain their original vocabulary for historical accuracy.  
**Trace:** AX-I, III, IV, V, VI, IX, X, XIII; D-28; C-06/P-05/P-06/P-22 (existing admission and authorization boundaries).

## Membership and local properties during Dev Spec review

### D-33 — Separate membership authority from property authority

**Date** 2027-01-01  
**Attribution** BJ identified the ambiguity between AX-IV and AX-VI and approved the clarification.  
**Decision** The Sovereign determines membership within managed scope. For each product it makes available, evaluate property authority and eligibility in the Vassal’s representation. A valid local property can supply a required value when the Sovereign lacks it. It cannot establish ownership or keep a proven surplus entry active. Known authoritative values and explicit clears take precedence. D-31 still governs local data quality and isolation.  
**Example** Two available spools of one product support one HueForge entry. With TD unknown to the Sovereign, retiring the first spool leaves that entry and its local TD intact. Once a complete, current observation proves the last available spool retired, remove the product from managed availability if safe. Incomplete retrieval blocks writes. Uncertain identity requires a hold. Unrelated catalog data stays untouched.  
**Rationale** AX-IV governs which entries belong. AX-VI protects independent knowledge on retained entries. Neither requires the proxy to archive or restore local values after membership ends.  
**Trace** AX-IV, V, VI, VII · D-18, D-22, D-23, D-31 · P-11–P-16 · S-01, S-03, S-05, S-13. This clarifies existing behavior without expanding beta scope.
