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
