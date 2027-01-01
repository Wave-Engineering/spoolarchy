# Spoolarchy — Development Specification

**Version:** 0.1  
**Date:** 2027-01-01  
**Status:** Draft — consolidated Designer review pending; no implementation/backlog approval  
**Authors:** BJ (Designer); ChatGPT (AI Partner)  
**Plan:** [#5](https://github.com/Wave-Engineering/spoolarchy/issues/5) (type::plan)  
**Repository:** Wave-Engineering/spoolarchy

## Table of Contents

0. [Domain authority and review](#0-domain-authority-and-review)
1. [Problem Domain](#1-problem-domain)
2. [Constraints](#2-constraints)
3. [Requirements (EARS Format)](#3-requirements-ears-format)
4. [Concept of Operations](#4-concept-of-operations)
5. [Detailed Design](#5-detailed-design)
6. [Test Plan](#6-test-plan)
7. [Definition of Done](#7-definition-of-done)
8. [Phased Implementation Plan](#8-phased-implementation-plan)
9. [Appendices](#9-appendices)

## 0. Domain authority and review

The [Manifesto](../MANIFESTO.md) (AX-I–XII; blob 2f4da6a65d3531e1b564320b587a5014deab0209), [Domain Model](DOMAIN-MODEL.md) (accepted via PR #4, main commit 8137f1f11acebe053fcdc5b2c5c24bbab054ad9c, blob fb9227d89bdcf105bcce3e36ec77dc60f46fc61d), and append-only [Sketchbook](SKETCHBOOK.md) control this specification. D-18–D-30 ratified; D-31 supersedes local-trust/bootstrap clause of D-30. No domain policy may be silently relaxed for delivery. Domain model has 36 events, eight commands, 22 policies, four aggregate boundaries and five read models.

Designer delegated staged autonomous drafting (§1–3, §4–5, §6–7, §8, incremental §9). Proposals below are not accepted Plan decisions merely because they are drafted. At consolidated approval, append individual Plan ledger entries (distinct D-NNN namespace) for accepted §1.5 non-goals, §2 constraints, §3 requirements and §5 choices, using authoritative monotonic IDs; record approval separately. No Story issues or phases-waves.json before explicit approval. Scope freeze, technical evidence, and PR merge are separate gates.

## 1. Problem Domain

### 1.1 Background

3D-print filament inventory is held in multiple incompatible systems, including Bambu Studio's cloud Filament Manager and HueForge's product-level library. Native physical spool records and product availability differ in granularity. Specialized tools may carry additional values (such as HueForge transmission distance/TD) absent in the source. Current manual library duplication is tedious, error-prone, and prone to stale membership.

### 1.2 Problem Statement

A user needs the inventory they actually possess to be available in configured tools without managing competing lists. Direct copying loses meaning, may invent availability or TD, overwrite legitimate local properties, delete data on retrieval failure, or require a private mapping/history database. The user wants authoritative one-way projection, not multi-master synchronization.

### 1.3 Proposed Solution

Spoolarchy reads one chosen source of truth (SoT) through a role-neutral strategy contract, validates completeness, derives eligible per-destination projection from proven identity, calculates changes, executes safely and verifies conformity. All inventory truth lives in native endpoints. Configuration assigns authority. A thin REST UI enables source inventory CRUD, endpoint views, access/readiness and run status; scripts/agents use identical operations. The beta demonstrates real Bambu Cloud → HueForge, local supplied TD reference facts and generic role swapping in fixtures; real reverse integration and remote enrichment follow later.

### 1.4 Target Users and participants

| Persona/participant | Description | Primary use case / domain commands |
| --- | --- | --- |
| A-01 Operator | Individual maker or homelab operator; configures endpoints and owns native data quality. | C-01/C-02 access; C-03–C-05 edit SoT; C-06 reconcile; inspect RM-01–05. |
| A-02 Authorized API client | Script, local agent, or bundled browser client operating on user's behalf. | C-02–C-06 using identical REST validation, inspect RM-01–05. |
| A-03 Scheduler/lifecycle | Internal trigger, not a privileged user. | C-06 only. |
| A-04 Orchestrator | Internally coordinates operations, not an independent authority. | C-01–C-08 activation/admission/validation/application/reporting. |
| A-05 Native endpoint | External inventory system, with role assigned by config. | Reads, connection and mutations dispatched through C-02–C-05/C-07/C-08. |
| A-06 Reference input | Supplied attributable product facts; no commands or inventory authority. | Provides facts for C-08 projection. |

### 1.5 Non-Goals

- NG-01 — Not bidirectional synchronization, merge/conflict negotiation or multi-authority inventory (AX-I).
- NG-02 — Not an inventory database, mapping ledger, event store, job history or secrets vault (AX-II, XI).
- NG-03 — Not a replacement slicer/printer controller, profile manager, shop/accounting/purchasing or print historian (AX-IV, XII).
- NG-04 — Not a curator of factual correctness of valid endpoint-local values; no local trust settings, purge, migration mode or bootstrap (D-31, AX-VI, XII).
- NG-05 — Not automated remote reference collection or a comprehensive material catalog in beta; supplied attributable reference files only (D-17).
- NG-06 — Not real HF→BS E2E, additional native strategies or invented physical spools in beta. Role neutrality is mandatory now (D-17, AX-III, V).
- NG-07 — Not settings CRUD, direct destination editing or separate privileged client behavior (AX-IX, X).
- NG-08 — Not HA/multi-replica coordination, tenancy, or distributed transactions; single active instance; no universal atomicity guarantees for external providers (D-25–27).

## 2. Constraints

### 2.1 Technical Constraints

| ID | Constraint | Rationale |
| --- | --- | --- |
| CT-01 | Python application, installable without container; same code in OCI image. | D-06; portability, user's Swarm deployment. |
| CT-02 | One active process/worker/instance per endpoint group; external writer exclusion or conditional primitives as needed; no distributed coordination. | D-25/26; no persistent store, do not overclaim races. |
| CT-03 | Endpoints and supplied read-only reference files/config are durable external inputs; no owned database, ledger or persisted secrets. | AX-II, XI. |
| CT-04 | REST-first; UI is an API client. Immutable config; one source; common role-neutral strategy CRUD+capabilities. | AX-III, IX, X. |
| CT-05 | Only demonstrably complete scoped observations justify authoritative membership; hold ambiguous identity and unsafe writes. | AX-IV, V, VII. |
| CT-06 | No provider-specific branching in generic orchestration or projection; adapters normalize capabilities/native semantics. | AX-III, D-24. |
| CT-07 | Secrets remain process-local or supplied by external operator-controlled facilities; no logs/responses/config values exposing tokens. | AX-XI. |
| CT-08 | Native provider version/capabilities are verified by evidence, not asserted from reverse-engineering clues. | Q-09/10/14/16. |
| CT-09 | Deterministic projection and mutation order; fresh observation after interruption; no pretend atomic cross-endpoint transaction. | AX-VIII. |

### 2.2 Product Constraints

| ID | Constraint | Rationale |
| --- | --- | --- |
| CP-01 | SoT always wins available membership and known or explicit-clear properties; destination-local valid unknown-to-source fields remain local. | AX-I, VI, D-31. |
| CP-02 | Membership reconciliation limited to configured managed inventory; do not alter vendor catalogs/unrelated data. | AX-IV. |
| CP-03 | Required target data must be structurally usable; omissions and holds explicit; no fabricated TD, quantity or identity. | AX-V. |
| CP-04 | Only real initial Bambu Cloud→HueForge E2E is in beta; generic strategy reversal must pass; no direction-specific core. | D-17. |
| CP-05 | Local CLI/install and self-hosted container, single operator/authorized clients; headless is complete. | D-06, AX-X. |
| CP-06 | No live unauthorized mutations for tests; designated controlled test data and operator-approved credentials/windows; provider failure never disguised as success. | D-26, AX-VII/XI. |
| CP-07 | No credentials, user inventory, proprietary provider content or sensitive fixture payloads committed to public repo; use synthetic or redacted authorized fixtures. | AX-XI, privacy. |
| CP-08 | Manifesto outranks feature convenience; no exception without deliberate amendment. | D-15. |

## 3. Requirements (EARS Format)

EARS requirements are normative **draft proposals** derived from ratified policies. Ubiquitous: system shall; event-driven: when; state-driven: while; optional: where; unwanted: if/then. Policy and domain-decision IDs are upstream references, not Plan-ledger IDs. Each requirement must have verification in §6/§8 and Appendix V.

### 3.1 Activation, authority and access

| ID | Type | Requirement | Domain trace |
| --- | --- | --- | --- |
| R-01 | Ubiquitous | The system shall load immutable startup configuration with exactly one source endpoint, unique endpoint IDs and valid role-neutral strategy configuration and scope; reject invalid configuration before dispatching writes. | [P-01, P-22]; D-08, D-09 |
| R-02 | Unwanted | If connection, authorization or inventory retrieval fails, then the system shall expose unavailable or authorization-required status rather than an empty inventory; source failure blocks downstream mutation and target failure blocks that target. | [P-02, P-07, P-09]; D-13, D-20 |
| R-03 | Ubiquitous | The system shall expose the same read/create/update/delete inventory strategy contract for any configured endpoint; derive source and destination roles solely from configuration and expose native capabilities explicitly, including unsupported operations. | [P-03, P-08, P-11]; D-08, D-24 |
| R-04 | Event-driven | When an authenticated authorized client requests source create, update or delete, the system shall validate the requested identity, scope, representability and changes, serialize with reconciliation, and dispatch only to the configured source; reject other direct mutations before dispatch. | [P-03, P-22]; D-04, D-28 |
| R-05 | Unwanted | If a source or destination mutation has a definitive rejection or indeterminate outcome, then the system shall report the distinction, stop the affected mutation sequence, and never blindly replay or perform compensating rollback from prior state. | [P-04, P-17]; D-27 |
| R-06 | Ubiquitous | The system shall use one authorized REST surface for clients and UI, deny unauthorized actions, expose settings read-only, and redact secrets from responses, errors and diagnostics. | [P-22]; D-09, D-10, D-11, D-28 |
| R-07 | Ubiquitous | The system shall retain no application-owned persistent inventory, mapping, execution history or interactive credentials; after restart read fresh native observations and require new interactive authorization if needed. | [P-21, P-22]; D-05, D-11, D-14, D-29 |
| R-08 | Event-driven | When authorized endpoint connection or reauthorization is requested, the system shall establish access using supported provider-specific authentication or report actionable authorization-required or unavailable status without treating that status as inventory. | [P-02, P-22]; D-11, D-28 |

### 3.2 Reconciliation admission and observation

| ID | Type | Requirement | Domain trace |
| --- | --- | --- | --- |
| R-09 | Event-driven | When a configured startup/readiness, periodic or confirmed source mutation trigger fires, or an authorized client requests reconciliation, the system shall submit a reconciliation request; a scheduler shall not mutate source inventory. | [P-05]; D-25, D-28 |
| R-10 | State-driven | While a source mutation or reconciliation is active, the system shall admit no second mutating operation and coalesce further reconciliation requests into at most one pending request; conflicting source CRUD shall return busy without dispatch. | [P-03, P-06]; D-25 |
| R-11 | Event-driven | When an admitted operation releases admission with a pending request, the system shall consume the request and re-observe current state; stop when no work is pending or shutdown occurs without an unbounded automatic retry loop. | [P-20]; D-25, D-27 |
| R-12 | Event-driven | When a reconciliation is admitted, the system shall read the source afresh and establish scope, completeness, accountable records and pagination termination before any destination mutation; a validated empty inventory shall be treated as authoritative. | [P-07]; D-13, D-20 |
| R-13 | Unwanted | If the source is incomplete, invalid, unavailable, or contains an unaccountable malformed record, then the system shall block all destination mutations and report the reason; a valid identifiable product lacking a required projection field shall instead be evaluated for omission. | [P-07, P-14]; D-20, D-22 |
| R-14 | Event-driven | When a valid complete source snapshot is obtained, the system shall reconcile every configured destination using the same generic engine and current source snapshot, never mutating the source during reconciliation. | [P-08]; D-08, D-24 |
| R-15 | Unwanted | If a destination snapshot is incomplete, invalid, or its managed scope is not established, then the system shall make zero writes to that destination and report incomplete conformity; never modify unrelated native records, vendor catalogs or settings. | [P-09]; D-20, D-23 |

### 3.3 Correspondence and projection

| ID | Type | Requirement | Domain trace |
| --- | --- | --- | --- |
| R-16 | Event-driven | When source and destination records are assessed, the system shall establish product correspondence from deterministic evidence, respecting endpoint-scoped native IDs and explicit aliases; never equate products solely on similar colors or names. | [P-10]; D-19 |
| R-17 | Unwanted | If correspondence is uncertain, then the system shall hold the affected candidate set, or the entire target when the uncertainty cannot be bounded; report holds and allow only proven independent records to proceed. | [P-10, P-15]; D-19, D-23 |
| R-18 | Ubiquitous | The system shall project available physical units to product membership when required by destination granularity, excluding known unavailable units without interpreting unknown weight as depleted; never manufacture quantity, remaining mass or physical units from membership alone. | [P-11]; D-18, D-24 |
| R-19 | Event-driven | When projecting a known valid or explicitly cleared source property, the system shall apply the authoritative value or clear when representable; if the known value is invalid or contradictory, hold or omit affected projection rather than silently replace it. | [P-12]; D-21, D-22 |
| R-20 | Event-driven | When a source property is unknown or unsupported and a confidently matched destination contains a structurally valid local value, the system shall preserve that value regardless of factual accuracy, provenance or differing reference data, without propagating it to another endpoint or source. | [P-13]; D-12, D-22, D-31 |
| R-21 | Optional | Where attributable supplied reference facts establish an otherwise missing or structurally unusable property, the system shall use them only for that destination projection and never as a competing inventory authority, as a replacement for valid local data, or as a substitute for a known invalid or cleared source value. | [P-14]; D-02, D-22, D-31 |
| R-22 | Unwanted | If a required property remains absent or structurally unusable, or native projection is unsupported, then the system shall omit the ineligible product from active availability, report the reason, and remove only confidently identified ineligible managed entries when safe; never fabricate values or TD. | [P-14, P-15]; D-02, D-22, D-23 |
| R-23 | Ubiquitous | The system shall not audit endpoint-local factual accuracy, offer a trust override, store local provenance history, or implement first-run cleansing/reset behavior; operator cleanup occurs in native tools. | [P-13, P-14]; D-31 |

### 3.4 Plan, apply and verify

| ID | Type | Requirement | Domain trace |
| --- | --- | --- | --- |
| R-24 | Event-driven | When desired eligible and observed managed membership are established, the system shall generate a deterministic plan of create, patch, delete, no-op and hold actions; preserve stable native identity and unrelated data, creating/updating before deleting where independent. | [P-15]; D-23, D-24, D-27 |
| R-25 | State-driven | While applying a plan, the system shall verify applicable source and destination freshness and safe-write preconditions before writes using native conditional operations or proven exclusion where available; if safety cannot be established, hold affected writes and report why. | [P-16]; D-26 |
| R-26 | Unwanted | If source freshness becomes invalid during a run, then the system shall stop remaining mutations for all destinations; if only target freshness or safety becomes invalid, then stop affected target writes and report actual known or unknown effects. | [P-16, P-19]; D-26, D-27 |
| R-27 | State-driven | While a finite deterministic plan has remaining operations and its conditions hold, the system shall perform each at most once per plan, confirm or reobserve outcomes, and stop on invalidation, rejection or uncertainty. | [P-17]; D-26, D-27 |
| R-28 | Event-driven | When a target plan ends, the system shall verify actual scoped resulting state and report conformity only when the eligible projection matches and no unresolved hold, failure or unknown outcome remains; report benign documented omissions separately. | [P-18]; D-14, D-27 |
| R-29 | Ubiquitous | The system shall produce zero writes for equivalent already conforming source and destination observations, including after restart, and deterministically derive the same actions for equivalent inputs. | [P-15, P-18]; D-14 |
| R-30 | Event-driven | When a destination fails or completes, the system shall continue independent remaining destinations only while the source remains valid, then report overall complete, blocked or incomplete from observed target results. | [P-19]; D-26, D-27 |

### 3.5 Operational contract and beta delivery

| ID | Type | Requirement | Domain trace |
| --- | --- | --- | --- |
| R-31 | Ubiquitous | The system shall expose redacted effective configuration and endpoint readiness, including roles, scopes, native capabilities and trigger settings, through a read-only view (RM-01). | [P-01, P-02, P-22]; D-09, D-10 |
| R-32 | Event-driven | When an authorized client queries authoritative inventory, the system shall expose fresh scoped records, product membership, native identity and knowledge, availability and completeness/error status (RM-02). | [P-03, P-07, P-11, P-12]; D-10, D-18 |
| R-33 | Event-driven | When an authorized client queries a destination, the system shall expose scoped observation, membership and available comparison evidence, preservation, eligibility, omissions and holds; mark absent or stale comparison unknown (RM-03). | [P-09, P-10, P-13, P-14, P-15, P-18]; D-10, D-29 |
| R-34 | Event-driven | When run state or source mutation outcome changes, the system shall expose current/latest process-local status, scope, counts, reasons, confirmed/rejected/indeterminate outcomes, freshness and verification evidence (RM-04/RM-05) without secret leakage or persistent history. | [P-04, P-20, P-21, P-22]; D-10, D-29 |
| R-35 | Ubiquitous | The system shall provide a thin web client for source inventory CRUD, endpoint inspection, effective settings, authorization and run outcomes using the same REST contract as scripts; no settings or destination direct CRUD. | [P-03, P-21, P-22]; D-10, D-28 |
| R-36 | Ubiquitous | The system shall provide an installable Python application and OCI container with the same API and semantics, running one active service instance per managed deployment, without requiring a writable application-owned data directory. | [P-01, P-22]; D-05, D-06 |
| R-37 | Ubiquitous | The system shall provide beta Bambu Cloud and HueForge strategies implementing the common interface with demonstrated native source CRUD and destination CRUD in an authorized test scope; unsupported operations shall fail explicitly, not silently succeed. Actual reverse-provider end-to-end verification is deferred. | [P-03, P-08, P-09, P-11, P-16]; D-08, D-17, D-24 |
| R-38 | Ubiquitous | The system shall demonstrate a generic role reversal between compatible test strategies by changing only source designation and configuration, with identical engine and CRUD interface and without invented physical stock. | [P-03, P-08, P-11, P-15]; D-08, D-17, D-24 |
| R-39 | Unwanted | If provider access, completeness, native identity, managed scope or safe-write capability is not established for an applicable operation, then the system shall disable that operation or hold writes with a diagnostic and shall not claim verified live beta readiness until the mandatory real-direction capabilities have been demonstrated. | [P-02, P-07, P-09, P-10, P-16]; D-17, D-19, D-26 |

## 4. Concept of Operations

### 4.1 System context

```mermaid
flowchart LR
  U[Operator] --> UI[Thin browser UI]
  A[Script or agent] --> API[Versioned REST API]
  UI --> API
  CFG[Read-only config and references] --> CORE[Admission and reconciliation]
  API --> CORE
  SCH[Lifecycle and scheduler] --> CORE
  CORE --> S[Strategy registry]
  S --> B[Bambu Cloud inventory]
  S --> H[HueForge personal library]
```

Roles are configurable: arrows mean observation/mutation capability, not hierarchy. Core reads both roles, dispatches user CRUD only to source and reconciliation writes only to destination. No inventory database. A-04 owns process-local run status; A-05 owns persistent native records.

### 4.2 Activation and endpoint access (C-01/C-02; R-01–03, R-06–09, R-31)

1. Load config and reference paths once (E-01). Validate schema, exactly one source, IDs, scope, path overlap and capability compatibility; reject before writes (E-03/P-01) or accept E-02.
2. Resolve strategies from registered names; establish endpoint access (E-04/E-05/E-06). Unsupported or unauthenticated endpoints are not empty.
3. Return effective redacted config/readiness (RM-01). Configured startup trigger fires once when source becomes ready, not on every target observation (P-05); explicit authorized connection requests may restore access.
4. Missing credentials require supported interactive authorization/operator-supplied short-lived session credential; never imply Google SSO is itself a Bambu API token.

### 4.3 Authoritative source CRUD (C-03, C-04, C-05; R-04–06, R-09–11, R-32, R-34)

1. Operator/client makes authorized REST request (E-07). Verify identity/scope/capability/payload; acquire sole mutation admission or reject busy E-08.
2. Dispatch create, patch or remove to designated source (same contract as destination). Validate expected current version/freshness; call adapter once. Known valid, clear and unknown semantics remain distinct.
3. Return confirmed E-09/E-10/E-11 only with reliable outcome, E-08 definitive rejection, E-12 indeterminate. No blind repetition.
4. On confirmed outcome, if configured, enqueue C-06; on release consume pending reconciliation using fresh reads. No destination-local edit API.

### 4.4 Reconciliation admission and source observation (C-06/C-07; R-09–14, R-30)

1. Authorize explicit trigger or accept configured internal trigger E-13. Busy coalesces one pending E-14 (P-06). On admission E-15 capture current config, fresh source observation E-16.
2. Completeness gate P-07: require known scope, validated response/pages/identifiable records; E-18 → E-35 with zero destination writes. A genuinely complete empty E-17 proceeds.
3. For each configured target in deterministic ID order, invoke C-08 using current source observation (P-08); if invalidated, stop subsequent writes. Individual destination failure isolated (P-19).
4. Aggregate verified target outcomes E-34 or E-36, expose RM-04, release admission; consume only a pending request if present (P-20). Shutdown signals stop scheduling and safely terminate admission; ambiguous in-flight outcome remains unknown.

### 4.5 Reconcile a destination (C-08; R-15–30, R-33)

1. Fetch scoped destination observation. E-20 → E-33/no writes; E-19 → assess identity (P-09/P-10).
2. Match using deterministic evidence (E-21); hold uncertain bounded candidate groups or whole target (E-22). Preserve native locator. Project membership/granularity and property precedence (E-23); log omissions E-24 (P-11–14).
3. Calculate deterministic plan E-25 (P-15). No-op is valid. Order independent creates/patches before deletes. Hold is not a deletion.
4. Establish source freshness and target write preconditions (P-16); E-26 stops associated operations. While finite valid list remains, apply each once, reliably confirm or reobserve E-27/E-28/E-29; definitive failure E-30 or indeterminate E-31 stops target (P-17).
5. Reobserve actual state, compare to original eligible projection under current valid source, label E-32 only if conforming with no holds/outcomes unknown; otherwise E-33. If provider normalizes values, equivalence uses documented canonical semantics, not raw bytes (P-18).
6. Publish target outcome. Independent remaining targets may proceed only if source remains valid (P-19); later run reads fresh rather than replaying (P-04/P-20).

### 4.6 Query, restart and failure (R-02, R-05–08, R-29–35)

Read operations use authorized REST, return snapshot validation and comparison freshness, never write inventory. Latest run comparison is marked historical/unknown when no longer provably current. Restart discards secrets and transient run reports, not native state. If write outcomes are uncertain, explicit or configured subsequent reconciliation starts from fresh observed state. No reconstituted plan from prior history. API errors or partial results remain distinguishable from successful emptiness.

## 5. Detailed Design

All technology selections and concrete contracts are proposed for review; native provider mappings are gated by investigations. Decisions that affect ratified semantics require explicit change review.

### 5.1 Data model and consistency boundaries

Use typed immutable dataclasses or Pydantic frozen model objects at boundaries; normalized canonical records are not persisted. No database or proxy-generated durable identifier.

| Aggregate | Proposed state and ownership | Invariants |
| --- | --- | --- |
| AG-01 Runtime Configuration (root) | Submitted E-01 → active E-02 or rejected E-03; immutable endpoint definitions and policy, references connection readiness held separately. | Exactly one source, zero/more targets, IDs unique, no settings CRUD, role-independent strategy. |
| AG-02 Endpoint Inventory (external root) | Observed scoped snapshot; source lifecycle E-09/10/11, destination E-27/28/29; unavailable distinct from absent. Native records/locators owned by external system. | Observed identity is scoped to endpoint; no invented physical inventory, no private persistence. |
| AG-03 Reconciliation Run (transient root) | pending E-13/14 → running E-15 → validating E-16 → valid E-17 or blocked E-18/E-35 → complete E-34 or incomplete E-36. Owns observation, destination work and result. | Single admitted mutation; no durable plan; current source must be valid before dispatch; outcomes based on observations. |
| AG-04 Destination Work (child) | E-19/20 assessment → E-21/22 identity → E-23/24 projection → E-25 planning → E-26 invalidation or E-27–31 application → E-32/33 verification. | Scope, verified identity, freshness; finite list; no reverse mutation or local data escape. |

```
RuntimeConfig (AG-01)
 └─ EndpointDefinition [1..N] → externally owned EndpointInventory (AG-02)
ReconciliationRun (AG-03)
 ├─ source InventorySnapshot
 └─ DestinationWork (AG-04) [0..N]
      ├─ target InventorySnapshot / identity assessments
      ├─ eligible projection + omissions + holds
      ├─ finite MutationPlan
      └─ MutationOutcome list + ReconciliationResult
```

| Value object | Proposed fields/semantics |
| --- | --- |
| EndpointDefinition | id: string; strategy: registered name; scope: validated strategy-specific config; settings: typed, redacted when queried; capabilities runtime-derived. Config has source_id separate from endpoints. |
| ProductIdentity | evidence: namespace/scoped manufacturer SKU when available; canonical manufacturer/material family/variant/color code if documented; explicit alias evidence. Canonical compare key only when evidence establishes equivalence. No fuzzy matching. |
| NativeRecordIdentity | endpoint_id, opaque native locator, revision if supported; locator never used cross-provider without documented common namespace. |
| PhysicalInventoryUnit | native ID, product identity, availability enum available/unavailable/unknown, optional knowledge weight/mass; never invent unit or remaining mass. Unknown mass not proof of depletion. |
| ProductMembership | identity, availability/membership evidence, no unit count unless known; projection aggregates proven units. |
| KnowledgeValue[T] | kind known/unknown/cleared; known has typed value and observed origin (source/local/reference); structural invalidity retained as validation error, not unknown; unsupported belongs to capabilities. |
| ReferenceFact | exact product evidence, property, typed value, attributable source URI or supplied catalog identification, eligibility/validation. No reference membership authority. |
| InventorySnapshot | endpoint, scope token, records, complete flag established by strategy evidence (page metadata/record accounting), observed_at, revision/fingerprint, diagnostic list; immutable. Invalid observations cannot be used as authority. |
| IdentityAssessment | proven same, proven independent, uncertain candidates; hold scope bounded or whole target; reasons. |
| Projection | eligible canonical destination records, required fields, omissions and holds, origin only for current run. |
| MutationPlan | actions create/update/delete/no-op/hold with stable sort key, identity, patch, expected snapshot precondition; immutable list. |
| MutationOutcome | confirmed/rejected/indeterminate plus known effects, redacted error code and optional native locator; no unconditional retry. |
| ReconciliationResult | run_id ephemeral UUID, state, source status, per-target reports, counts, reason codes, verification status, timestamps; current/latest only. |

Known/unknown/clear rules: patch omitted property means unchanged, explicit clear requires native support, known zero distinct from missing; no conversion from invalid known to unknown. Existing structurally valid local property wins over reference when source unknown (including factually inaccurate local TD), with no provenance requirement. Reference fills absent/unusable gaps only for structurally valid representation; cannot silently replace an authoritative invalid/clear. If required field unresolved, omit; if scope or identity unproven, hold. Product-level availability never manufactures a physical spool. Domain model §6.5/6.6 are controlling truth tables (R-16–24).

### 5.2 Role-neutral strategy contract and core

Proposed Python ports (async for network I/O; filesystem operations off event loop). No SourceStrategy/DestinationStrategy subclasses. Strategy-specific errors normalize at the adapter boundary.

```python
class InventoryStrategy(Protocol):
    async def connect(self, credential: CredentialInput | None) -> AccessState: ...
    async def capabilities(self) -> Capabilities: ...
    async def observe(self, scope: Scope) -> InventorySnapshot: ...
    async def check_freshness(self, snapshot: InventorySnapshot) -> Freshness: ...
    async def create(self, record: NativeIntent, pre: WritePrecondition) -> MutationOutcome: ...
    async def update(self, locator: NativeRecordIdentity, patch: FieldPatch,
                     pre: WritePrecondition) -> MutationOutcome: ...
    async def delete(self, locator: NativeRecordIdentity,
                     pre: WritePrecondition) -> MutationOutcome: ...
    async def close(self) -> None: ...
```

Here the interface is a design contract, not executed code. Capabilities declare read/write operation support, granularity, supported/required property types and clear behavior, scope, completeness evidence, native write/precondition mode and current access. Every strategy implements the same methods; an unsupported operation returns explicit unsupported without native dispatch. Adapter maps canonical intent to native representation and explains incompatibility via capability/validation, not pair-specific engine logic. Strategies need not implement OAuth if native system uses file access or unsupported access. Registry initially built-in names `bambu_cloud`, `hueforge`, `fixture` test only; extension via registry factory, no dynamic untrusted installed plugin loading in beta. `create_strategy(definition)` creates instances with config and transport but no role flag.

Core functions: `validate_observation(snapshot, capabilities)`, `assess_identity(source, target, aliases)`, `project(source, target, capabilities, references, assessment)`, `plan(projection, target, assessment)`, `apply_plan(plan, source_snapshot, target_snapshot)`, `verify(projection, observed_target)`. Pure operations for assess/project/plan/compare; orchestration owns transport calls. Source and destination snapshots are not mutated in place. Plan sorts canonical identity then native locator within operation buckets; ties/duplicate unprovable identities held, not arbitrarily chosen. Use exact normalized equality rather than float estimates or color similarity; native normalization confirmed by spikes. Reference collisions with conflicting values leave missing/ambiguous unless exact independent precedence supplied; no silent preference. Scope completeness differs from data sufficiency: a valid identifiable source record missing TD is accountable, never treated as source omission. The generic engine may hold an entire target for unbounded candidate uncertainty, or allow proven independent actions. No-op never invokes adapter mutations.

### 5.3 Admission, freshness and outcome safety

- Single application process, one event-loop mutation coordinator, lock for state transitions; source CRUD rejects busy (HTTP 409), reconciliation trigger accepts/coalesces one pending flag. Run IDs process-local, one current plus latest final result. A bounded operation count follows finite plan; no endless retries even with delayed trigger. On shutdown stop intake/scheduler; await or cancel in-flight with indeterminate state if confirmation impossible.
- Defaults proposed: manual reconciliation always available; startup, periodic and on-confirmed-source-change *disabled* unless enabled in config (conservative initial setup); periodic interval when enabled 300 s minimum 30 s; timeout 10 s connect, 30 s individual read/write, 120 s snapshot bounded by configurable item/page limits (default 10,000 entries/100 pages). At most one retry of safe idempotent reads on transient network failure within deadline; never retry native mutation automatically; rate limits reported, honor bounded Retry-After for safe reads only. No arbitrary page cap interpreted as complete. Scheduler monotonic clock; timeout configuration validated positive finite; redacted errors.
- Native conditional writes where available; source snapshot freshness check before each target write/atomic batch and at verification by documented revision or complete re-observation with canonical digest. A source/target mismatch or unavailable freshness evidence holds remaining writes and reports reason. Cross-system check-and-write is not atomic; source changes in a race window cannot be universally prevented. Document observed freshness and isolation limitations. No claim of global transactional consistency. A controlled live test operates during operator-controlled quiescence; unsafe source change evidence stops writes.
- Destination writes require proven conditional/exclusive-write contract, not merely hashing before replacing. In file adapter, before mutation check current complete bytes/expected fingerprint under verified exclusive writer conditions. If HueForge does not cooperate with locking, require offline single-writer deployment (application closed, no other writers, exclusive ownership of configured path during operation), documented and demonstrated; advisory locks alone not proof. Reject live writes in deployment where exclusive precondition cannot be established or maintained (including uncertain mount semantics). Do not represent compare+atomic replace as compare-and-swap. No distributed lock or HA in beta.
- Native file mutation writes complete revised document to same-filesystem temporary file preserving unrelated data and expected permissions; flush/fsync where available, atomic replace where supported, directory sync where supported, cleanup own temporary artifacts; no durable private ledger or backup. Exact provider-specific behavior/version/mount must be verified; failure after replace is indeterminate until re-read. Avoid following unsafe symlink/path escape; validate managed path, don't touch vendor/unowned catalogs; no external mutating script.
- Target verification reobserves state with current valid source. Complete means conforming eligible projection, benign omissions recorded; holds/unknown outcomes incomplete. A definitively invalid source blocks all writes; if invalidated after some writes, incomplete and actual effects. Source CRUD also honors native safe preconditions, rejects unsupported or unsafe operations; no retries after possible side effect.

### 5.4 Native strategies and evidence gates

| Investigation | Mandatory evidence / implementation exit |
| --- | --- |
| Q-09 Bambu auth/API | Authorized discovery of actual Google SSO/session route and token expiry/refresh behavior; test controlled read pagination (including complete empty, failure), inspect actual native create/update/delete contracts and confirmation. Prior MakerWorld read and reverse-engineered Bambu API clues are leads, not supported contracts. No spoofed auth, credential storage or invented OAuth client registration. Prefer sanctioned provider flow if available; fallback to operator-supplied authorized session credential in memory only, explicitly documented; if neither feasible, report blocked, do not claim beta. |
| Q-10 HF format/scope | Inspect actual 0.9.4.5 personal library schema, available/unowned/vendor boundaries, identifiers, encoding, fields, ownership semantics and native representability of required TD. Controlled disposable copies first. Verify create/update/delete via native library reopen and byte-preservation of other files; test real version and safe file semantics. Factory-reset baseline is user action, not application feature. |
| Q-14 freshness/exclusion | Demonstrate safe target preconditions and source observation semantics including concurrent/native writer interference, crash/replace/timeout outcomes, local FS and intended CephFS mount if used. Record exact conditions and limitations, otherwise hold. |
| Q-16 capabilities | Validate full interface including read/CRUD outcomes and unsupported operations, native identity and granularity; demonstrate Bambu source CRUD and HF target CRUD. Native opposite-direction behavior not claimed live-verified; unsupported operation explicitly reported. |

Provider research may modify adapter mapping and capability facts, not architecture invariants. Capture sanitized request/response schemas, provider version, test setup, observed behavior, failure mode and safety decision under `docs/provider-evidence.md`; never publish tokens or personal inventory. Use operator-authorized controlled account/test records or disposable library; if user participation is needed wait at that implementation gate rather than design false compatibility. No external scraping/enrichment jobs.

### 5.5 REST and UI contract (RM-01–05)

Proposed FastAPI OpenAPI `/api/v1`. All inventory/control/config endpoints require operator API bearer credential distinct from provider tokens. No cookies, persistence or separate UI authority. Browser obtains API credential by user entry and retains only in JavaScript memory, sends Authorization header to same-origin API; never URL/storage/analytics. Server operator token supplied by externally managed env/secret file or generated high-entropy in memory and displayed on operator-controlled terminal once (never logs); choose external injection for Swarm, no secrets committed/config responses. Token comparisons constant-time; TLS required for non-loopback operator exposure via trusted reverse proxy, app binds loopback by default. No CORS by default, no wildcard hosts; validate Host and trusted proxy forwarding; protect against open redirects in any auth callback. If provider-supported OAuth flow is discovered, authorization state/PKCE/nonce where relevant ephemeral, allowlisted callbacks, expiry; no assertion that it exists. One operator trust domain in beta, no multi-tenancy/RBAC expansion. Auth flow must not expose provider credential back to clients.

| Method/path | Use | Contract |
| --- | --- | --- |
| GET /healthz | Liveness | Unauthenticated minimal static process viability, no config/credential/readiness details. |
| GET /api/v1/settings | RM-01 | Redacted effective immutable config, source_id, endpoint scopes/capabilities/readiness, trigger policy. |
| GET /api/v1/endpoints | RM-01 | IDs, strategy type, role, connection status, capabilities; no secret values. |
| POST /api/v1/endpoints/{id}/connect | C-02 | Authorized provider-specific connect/reauthorize, body credential only if supported, return status or sanitized actionable instructions; no reflected secret. |
| GET /api/v1/source/inventory | RM-02 | Fresh full validated scoped snapshot (bounded by config); unavailable/incomplete not successful empty. |
| POST /api/v1/source/inventory | C-03/RM-05 | typed product/unit intent, required valid fields, native supported granularity; return confirmed creation or outcome error. |
| PATCH /api/v1/source/inventory/{locator} | C-04/RM-05 | opaque URL-safe locator, expected revision/fingerprint and field patch, omitted unchanged, clear explicit; reject stale. |
| DELETE /api/v1/source/inventory/{locator} | C-05/RM-05 | expected revision/fingerprint header or explicit body per API contract; no ambiguity, source only. |
| GET /api/v1/endpoints/{id}/inventory | RM-03 | Fresh scoped observation; latest comparison explicitly timestamped and stale/unknown if freshness not verified; no write side effect. |
| POST /api/v1/reconciliations | C-06 | 202 admitted/coalesced, ID when known; no client-selected source or target subset bypass policy. |
| GET /api/v1/reconciliations/current | RM-04 | current/latest or idle; transient only; counts, source validation, target report, timestamps, diagnostics. |
| GET /api/v1/openapi.json | API reference | authenticated schema; interactive docs disabled by default or gated. |

Inventory response includes endpoint_id, scope identifier, observed_at, complete, status, records with identity/availability/knowledge states, capabilities and diagnostics. Full native lists bounded; UI can filter locally, no additional pagination contract in beta. Current/latest comparison reports are not persisted. Mutation result includes outcome, operation, native locator if confirmed, reason, observed_at, next observation required flag. HTTP 200 confirmed update/deletion and 201 create; 202 trigger accepted, 400/422 invalid input, 401 unauthorized, 403 unsupported authority, 404 unknown locator, 409 busy/stale/conflict, 422 unsupported representation, 503 unavailable/auth-required provider, 502 definitive provider rejection where appropriate, 504 indeterminate timeout. Standard JSON error `{code, message, outcome, endpoint_id?, retryable_read?, diagnostics?}`; never imply mutation retry safe. Request logging strips body/auth/query secrets; no credentials or private inventory in errors. Limits: JSON request body 256 KiB, bounded scope limits, validate content types; no auth tokens in URLs. Status distinct provider auth-required vs API unauthorized. Document OpenAPI and examples.

UI: single same-origin static HTML/CSS/JS, dark-friendly contrast (dark default, CSS system preference optional), source list with add/edit/delete controls conditioned on actual capabilities; endpoint tab read-only scope, records/eligibility/holds, settings tab read-only; connection/authorization status and controls, manual reconcile button, current run status with counts/omissions; display busy, stale, failure, indeterminate and unsupported explicitly. No trust or purge controls. Confirm intentional user source delete, not each automatic target action. Use plain accessible semantic controls/keyboard support, text labels in addition to color, render all values as text not raw HTML; no third-party CDN or telemetry. Poll current status while active (proposed 2s), stop/slow when idle, read fresh inventory on user request. Headless includes all operations via curl/CLI. No frontend build tooling required (draft choice).

### 5.6 Configuration and packaging choices (Q-11/Q-15)

| Component | Proposed choice / rationale |
| --- | --- |
| Runtime | Python >=3.12, supported Linux first, portable stdlib/pathlib; Windows/macOS not claimed tested in beta without evidence. |
| HTTP/server | FastAPI, Pydantic v2, Uvicorn single worker, HTTPX; async transport and typed boundaries, schema generation. Use dependency lock with reproducible install (uv lock + pyproject); pin resolved transitive deps at implementation. |
| Config | TOML via tomllib + validated Pydantic settings, immutable after launch. Strategy-specific settings validate independently. References JSON typed supplied fact set, no secrets in config. |
| Tests/build | pytest/pytest-asyncio, httpx test client/MockTransport, Ruff lint/format, mypy, pytest-cov, build wheel/sdist via Python packaging, Makefile shared local/CI commands. Browser E2E via Playwright if needed; manual UX proof required regardless. |
| License | Propose Apache-2.0 (explicit patent grant for reusable tooling); confirm before adding LICENSE or release. No license selected yet and no third-party data redistribution assumptions. Dependency license review in foundation. |
| UI | static assets served by API, no React/toolchain or separate deployment. |
| OCI | Dockerfile non-root, single worker, read-only root where practical, temp via tmpfs, read-only config/reference bind mounts, explicitly scoped HueForge directory read-write only when validated. No named data volume, no runtime secret mounted into writable app store. |

Proposed example (illustrative names/paths, not verified live provider settings):

```toml
source_id = "my-bambu"
[server]
host = "127.0.0.1"
port = 8080
[triggers]
startup = false
on_source_change = false
periodic = false
interval_seconds = 300
[limits]
connect_timeout_seconds = 10
operation_timeout_seconds = 30
snapshot_timeout_seconds = 120
max_records = 10000
max_pages = 100
[[endpoints]]
id = "my-bambu"
strategy = "bambu_cloud"
[endpoints.settings]
# Provider settings finalized by Q-09; no tokens here.
[[endpoints]]
id = "my-hf"
strategy = "hueforge"
[endpoints.settings]
filaments_dir = "/mnt/hueforge/Filaments"
# Scope and write-exclusion contract finalized by Q-10/Q-14.
[references]
files = ["/config/td-facts.json"]
```

Config source endpoint is separate key, not array order; exact one by reference, unique IDs. Aliases optional explicit manufacturer/product mappings in config, validate collision, no persistent generated map. Native adapter config schema versioned, unknown keys rejected; credentials referenced through explicit external mechanism or connection request. Same scope must not be configured twice under distinct IDs (detect overlapping paths/account IDs where evidence permits; otherwise refuse overlapping unsafe scope). CLI `spoolarchy serve --config PATH`, `spoolarchy check-config --config PATH` (validate only), `spoolarchy --version`; no privileged CLI mutations bypass REST. Startup environment variable `SPOOLARCHY_API_TOKEN` or externally supplied file path `SPOOLARCHY_API_TOKEN_FILE` exclusive, redact from config; generated token only if interactive terminal available; fail closed otherwise. File provider credentials optional only as externally controlled secret input, no token writes. Document token reauth after restart.

### 5.7 Source layout and operational diagnostics

```
pyproject.toml  uv.lock  Makefile  Dockerfile  .dockerignore
src/spoolarchy/
  cli.py  config.py  models.py  ports.py  registry.py
  core/identity.py  projection.py  plan.py  coordinator.py  service.py
  strategies/bambu_cloud.py  hueforge.py
  api/app.py  schemas.py  auth.py  routes.py
  web/index.html  app.js  style.css
tests/unit/  tests/integration/  tests/e2e/  tests/fixtures/
scripts/ci.sh  scripts/verify-install.sh  scripts/verify-container.sh
docs/architecture.md  operator-guide.md  prerequisites.md
docs/provider-evidence.md  provider/bambu.md  provider/hueforge.md
 docs/verification/manual-procedures.md
docs/verification/deployment.md  verification/beta-results.md
examples/spoolarchy.toml  td-facts.json  swarm-stack.yml
reports/ (CI artifacts only; ignored)
```

Use structured severity/code/endpoint_id/run_id/operation and counts; redact provider responses and credentials, no inventory data in logs by default; no app-owned logging file. Status endpoint is only current/latest run, not an audit archive; operator may capture stdout externally. Supply validated reason codes (source_incomplete, identity_ambiguous, missing_required_property, unsupported_operation, unsafe_write, stale_snapshot, authorization_required, rejected, indeterminate, verification_mismatch). No provider exception may fall through to an empty snapshot. Test fixtures synthetic/authorized redacted.

### 5.N Open Questions

| ID | Disposition / owner |
| --- | --- |
| Q-09 | Investigation in Phase 1 W2; actual authorized cloud access, pagination and CRUD, session expiry. Requires operator participation only for controlled live access; no credentials in repo. Mandatory live capability gate. |
| Q-10 | Phase 1 W2; real HF personal library format, scope/identity, version, read/write/reopen. Disposable copies, protect all unrelated files. |
| Q-14 | Phase 1 W2 and capability contract review; native conditional write / exclusion on local FS and intended deployment mount. No actual live writes until demonstrated. |
| Q-16 | Phase 1 W2 then strategy acceptance in Phase 2; supported operations, native granularity. Actual reverse E2E not beta. |
| Q-11 | Proposed technology/Apache-2.0 choices above; review before foundation, no actual license committed. If licensing concern, decide before implementation/release. |
| Q-15 | Proposed defaults/API contract above; revise during review if needed; provider-specific bounds validate in spikes. |
| Q-13 | Closed D-31. No local trust policy or migration product work. |

If any investigation falsifies a required native capability, record evidence, hold unsafe operations and bring decision to Designer. Do not silently change requirement or claim beta complete. Investigation story itself closes on documented evidence (including failure), while dependent live capability gates remain blocking.

### 5.A Deliverables Manifest

Tier 1 rows proposed required; no opt-outs. All Tier 2 triggers fire: manual tests, >2 components, deployment verification for self-hosted/container, host prerequisites. Additional first-class product artifacts are Tier 1 scope-required beyond the nine defaults, not elective Tier 3.

| ID | Deliverable | Category | Tier | File Path | Produced In | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DM-01 | README | Docs | 1 | README.md | P1/W1 | required | overview, quickstart, contribution; expanded P3/W8 |
| DM-02 | Unified build | Code | 1 | Makefile, scripts/ci.sh | P1/W1 | required | shared commands |
| DM-03 | CI pipeline | Code | 1 | .github/workflows/ci.yml | P1/W1 | required | PR lint/test/build, artifact upload; extend P3/W8 |
| DM-04 | Automated test suite | Test | 1 | tests/ | P1/W1 | required | scaffold then extend all work |
| DM-05 | JUnit test results | Test | 1 | reports/junit.xml | P1/W1 | required | CI upload, not commit |
| DM-06 | Coverage report | Test | 1 | reports/coverage.xml | P1/W1 | required | CI upload; critical branches explicitly covered |
| DM-07 | CHANGELOG | Docs | 1 | CHANGELOG.md | P1/W1 | required | initialize, update P4/W9 |
| DM-08 | VRTM | Trace | 1 | docs/spoolarchy-devspec.md Appendix V | P4/W9 | required | skeleton here, evidence during stories |
| DM-09 | Operator/API/CLI guide | Docs | 1 | docs/operator-guide.md | P3/W8 | required | setup, auth, scopes, failure, API examples |
| DM-10 | Manual test procedures | Test | 2 | docs/verification/manual-procedures.md | P3/W8 | required | MV-01–07; co-produce earlier procedures per artifact |
| DM-11 | Architecture | Docs | 2 | docs/architecture.md | P1/W1 | required | boundaries, state, safety; maintain with code |
| DM-12 | Deployment verification | Test | 2 | docs/verification/deployment.md | P3/W8 | required | local and OCI verification |
| DM-13 | Environment prerequisites | Docs | 2 | docs/prerequisites.md | P1/W1 | required | Python, FS, security, controlled provider access |
| DM-14 | Python package and build products | Code | 1 | pyproject.toml, uv.lock, src/spoolarchy/, dist/*.whl, dist/*.tar.gz | P1/W1 | required | install/verify scaffold; final build P3/W8 |
| DM-15 | Provider investigations | Docs/Test | 1 | docs/provider-evidence.md, docs/provider/bambu.md, docs/provider/hueforge.md, tests/fixtures/ | P1/W2 | required | sanitized evidence and explicit capability gates |
| DM-16 | OCI artifact | Code | 1 | Dockerfile, .dockerignore, image spoolarchy:beta-test, scripts/verify-container.sh | P3/W8 | required | build, run, verify locally/CI before release |
| DM-17 | API/schema/UI | Code | 1 | src/spoolarchy/api/, src/spoolarchy/web/ | P3/W7 | required | OpenAPI served at authenticated endpoint |
| DM-18 | Example config/reference and Swarm | Docs/Code | 1 | examples/spoolarchy.toml, examples/td-facts.json, examples/swarm-stack.yml | P3/W8 | required | synthetic facts, no secrets or deployment side effects |
| DM-19 | Beta verification evidence | Test | 1 | docs/verification/beta-results.md | P4/W9 | required | sanitized evidence for MV and live direction |
| DM-20 | License | Docs | 1 | LICENSE | P1/W1 | required | license selection to ratify; no license currently chosen |
| DM-21 | Build installation verification | Test | 1 | scripts/verify-install.sh | P1/W1 | required | wheel installs in isolated environment and smoke passes |

Wave numbers globally unique across phases; rows specifying initial delivery must be updated by later assigned work, not deferred completely. Test outputs are ephemeral CI artifacts, not runtime data.

### 5.B Installation & Deployment

**Local development:** Install Python >=3.12, uv and make, clone repo; `make setup` resolves locked dev dependencies (`uv sync --locked`); `make lint`, `make test`, `make build`, `make verify-install` install built wheel in a disposable venv and execute `spoolarchy --version`, `spoolarchy check-config --config examples/spoolarchy.toml` with appropriate disposable fixture paths. Build via `uv build`; verify clean install with locked runtime deps in test environment. Operator installs wheel into isolated venv/pipx using documented version, supplies config and externally controlled token, runs `spoolarchy serve --config ...`. Probe /healthz and authorized /settings, deliberately no startup reconciliation by default.

**OCI / Swarm:** Build with `make image` tagged spoolarchy:beta-test; `make verify-container` launches disposable fixture configuration, non-root read-only rootfs with tmpfs, checks health/settings and controlled fixture writes only if authorized; remove container. Stack example uses one replica, stop-first updates, explicit mounts (config/reference RO, scoped HF directory RW), externally managed secret + TLS ingress on trusted reverse proxy, placement/mount prerequisites, no persistent app volume. Verify running UID/path permissions and that HF is closed/exclusive before any native write. Intended CephFS mount must satisfy verified Q-14 conditions; if not, use supported deployment, hold writes in unsafe environment. Swarm actual live deployment not required to close packaging story; validation of stack syntax and representative runtime is pre-close; actual operator deployment environment is covered by controlled manual acceptance only if used for beta. No remote registry publishing or real homelab deployment without operator request.

| Stage | Trigger | Steps | Artifacts | Gate |
| --- | --- | --- | --- | --- |
| Validate | Every PR/push | make lint (Ruff format/check, mypy), make check-config with synthetic config | logs | pass before PR approval |
| Test | Every PR/push | make test (pytest unit+integration+fixture E2E where available, JUnit/coverage) | DM-04–06 | pass; no provider creds in CI |
| Build | Every PR/push | make build, make verify-install | wheel/sdist, verification logs | pass pre-close |
| Container | packaging and later PRs | make image/verify-container, stack syntax check | image local, logs | pass without push or infra deploy |
| Release readiness | beta verification PR | rerun complete tests, manual provider evidence, VRTM, changelog | candidate build artifacts, DM-19 | all beta gates pass pre-close; publishing/tagging separate authorized step, not a story AC requiring future release |

No CI needs personal account credentials. Live tests use explicit isolated operator-controlled environment and pre-close evidence. Documentation states install/verify commands and failure recovery.
## 6. Test Plan

### 6.1 Test strategy

Use three tiers: story unit tests, automated integration/E2E (synthetic and sanitized fixtures) and manual evidence for real authorized providers, packaging and UX. No network credentials in CI; mock native transport, disposable directories, controlled clock and fault injection. Test actual adapters where native data format is established, not fake-only claims of provider verification. Q-09/10/14/16 investigations run separately before live writes; record exact observed evidence including negative results. Manual real provider verification must finish before beta verification story closes. Test results include JUnit XML, coverage XML and explicit critical branch coverage, not arbitrary percentage alone. Any failures generate bug work before beta approval, not waived by test report. Each IT/E2E is runnable by pytest markers or named tests; MV procedures are documented with sanitized evidence and pass/fail. No post-close signoff, merge, publication or future live observation required by AC.

### 6.2 Integration Tests (Automated)

| ID | Boundary | Setup/action/expected result | Req IDs |
| --- | --- | --- | --- |
| IT-01 | Config → registry | Load valid one-source config and zero/many targets; reject no/multiple source, invalid scope/settings, duplicate and overlapping proven endpoint definitions; check immutable redaction and no writes on invalid activation. | [R-01, R-03, R-06, R-31, R-39] |
| IT-02 | REST auth → endpoint access | Inject unauthorized/malformed API calls, provider missing/expired credentials, unsupported auth, provider error; verify no dispatch for unauthorized and explicit readiness/redacted outcomes without treating as empty. | [R-02, R-06, R-07, R-08, R-31, R-34, R-39] |
| IT-03 | Coordinator → scheduler | Controlled clock and blocked mutation: startup/source-change/periodic/manual triggers; one pending flag, busy CRUD returns 409, release consumes fresh request; shutdown stops intake; no unbounded retries. | [R-04, R-09, R-10, R-11, R-34] |
| IT-04 | Bambu transport → observation | Synthetic pages including valid empty, multiple pages, failed/duplicate/inconsistent/over-limit pages and malformed unaccountable vs identifiable missing property; assert complete only with proven termination, expiry explicit. | [R-02, R-12, R-13, R-32, R-37, R-39] |
| IT-05 | HueForge file strategy → filesystem | Temp library, unrelated vendor/unowned files, create/update/delete, reopen bytes; expected identity preserved; malformed/unsupported native scope blocks, concurrent mismatch/exclusion absent holds; simulate replace failure before/after commit, verify original or confirmed/unknown outcome. | [R-03, R-05, R-15, R-24, R-25, R-27, R-37, R-39] |
| IT-06 | Identity + granularity → projection | S-01/02/04: same product many units, known exhausted, unknown weight, exact aliases/scoped IDs, similar hue, unbounded ambiguity; one membership, no fabricated quantity; bounded holds only allow independent changes. | [R-16, R-17, R-18, R-24] |
| IT-07 | Property knowledge → eligibility | S-05/06/13: source known/clear/invalid/unknown/unsupported, local valid inaccurate TD conflicting reference, malformed local, missing required TD, reference conflict; preserve valid local, fill admissible gap only, omit ineligible, no dissemination or trust subsystem. | [R-19, R-20, R-21, R-22, R-23, R-33] |
| IT-08 | Planner → native intents | Equivalent inputs, shuffled record order, surplus, valid empty, independent create/update/delete then no-op; stable plan, patch only allowed fields, no mutation of held scope, no-op calls zero. | [R-12, R-15, R-17, R-22, R-24, R-29] |
| IT-09 | Freshness → apply | Injected source change before later target and target edit before mutation; missing reliable exclusion; no further affected writes, report known/unknown partial effects, verify documented revision or complete reobservation. | [R-25, R-26, R-27, R-28, R-30, R-39] |
| IT-10 | Mutation outcome → run result | Inject rejection, timeout-after-commit, failed verification, independent target unavailable; no blind replay/rollback, reobserve next run, independent targets continue only with valid source, correct status. | [R-05, R-11, R-15, R-27, R-28, R-30, R-34] |
| IT-11 | API source CRUD → role-neutral fake | Authorized create/patch/clear/delete with expected version and capability; invalid/stale/unsupported/unauthorized busy errors no dispatch; success and indeterminate differ; only confirmed source triggers configured reconcile. | [R-03, R-04, R-05, R-06, R-09, R-10, R-19, R-32, R-34, R-37] |
| IT-12 | Engine + strategy registry | Swap two generic fixture endpoint roles using config only; same interface and core call paths, source never written by run, unsupported granularity reports omission; zero dest case valid. | [R-03, R-14, R-18, R-24, R-38] |
| IT-13 | API → read models | Query RM-01–05 via authenticated API; source and target fresh vs unavailable, stale comparison unknown, current/latest counts and reason codes, no raw secrets; settings/direct-target write methods absent. | [R-06, R-07, R-31, R-32, R-33, R-34, R-35] |
| IT-14 | Packaging → isolated runtime | Build/install wheel and smoke in disposable venv; OCI build and fixture run as nonroot, read-only root, mounted config/target path, no owned data dir, same REST auth/setup semantics. | [R-07, R-36] |
| IT-15 | Native adapter contract | Contract tests for both real adapter classes with sanitized/mock transport, capabilities and documented unsupported operations; explicit outcome mapping, native IDs, no direction-specific strategy type. | [R-03, R-04, R-05, R-08, R-15, R-25, R-37, R-39] |
| IT-16 | Runtime restart | Converge fake/fixture native state, destroy process state, recreate runtime from same native observations. New auth as required, no persisted run or mapping; equivalent plan zero writes (S-10). | [R-07, R-29, R-34] |

### 6.3 End-to-End Tests (Automated)

| ID | Flow | Description | Req IDs |
| --- | --- | --- | --- |
| E2E-01 | Authorized headless source CRUD to reconcile | Run service against fixture endpoints; use REST to add/update/delete source record, manually or configured trigger reconcile. Destination membership mirrors eligibility, status verified, read-only settings; invalid source and user auth rejected. | [R-01, R-03, R-04, R-06, R-09, R-12, R-14, R-24, R-28, R-31, R-32, R-33, R-34, R-35, R-38] |
| E2E-02 | Configuration-only reverse | Two compatible fixture endpoints, run A→B, stop, change only source_id/config role (no code), edit B, run B→A; same CRUD contract and engine, preserves local data and never invents stock. | [R-03, R-14, R-18, R-20, R-29, R-38] |
| E2E-03 | Mock cloud → real disposable HF files | Use sanitized cloud fixture transport + verified HF test-format library temp path; missing TD/ambiguous/valid local TD, known reference gap, create/update/delete/idempotence; inspect resulting native file and unrelated files byte-identical. | [R-12, R-13, R-15, R-16, R-17, R-18, R-19, R-20, R-21, R-22, R-23, R-24, R-25, R-28, R-29, R-37, R-39] |
| E2E-04 | Thin client | Serve UI, sign in with API bearer, view source/endpoint/settings, CRUD source, manual reconcile, observe run state and omission/hold, simulate provider authorization-required and indeterminate, no direct dest/settings edits; compare REST traces. | [R-02, R-04, R-06, R-08, R-31, R-32, R-33, R-34, R-35] |
| E2E-05 | Stop/recover under failure | Start with valid fixtures; inject incomplete source (no target write), timeout after target write, independent target and later read recovery; restart with no local state; valid empty removes safe managed surplus; stale-source stops subsequent writes. | [R-05, R-07, R-10, R-11, R-12, R-13, R-15, R-25, R-26, R-27, R-28, R-29, R-30, R-34, R-39] |
| E2E-06 | Distribution parity | Same fixture config and API flow for isolated installed wheel and OCI; assert matching results including token handling, no private state after restart. Validate examples against schema/stack parser before closure. | [R-06, R-07, R-35, R-36] |

### 6.4 Manual Verification Procedures

Execute in controlled environment before closing final verification story. Evidence: date, version/commit, fixture/account scope (redacted), procedure, expected/observed outcome, pass/fail, failure issue if any, sanitized screenshots/log/hashes. Never record actual credentials, private records or unapproved provider payloads. The procedures also co-produce verification instructions alongside relevant deployable artifacts.

| ID | Procedure | Steps | Pass criteria | Req IDs |
| --- | --- | --- | --- | --- |
| MV-01 | Settings/readiness & access (RM-01) | 1. Start approved disposable config with no provider session. 2. Open authenticated settings and endpoints; initiate supported access. 3. Query same API. 4. Revoke/expire test session. | Correct source/capabilities/config redacted; missing/expired provider explicitly authorization-required, no secret in page/API/logs; unsupported not empty. Record sanitized screenshots/response codes. | [R-01, R-02, R-06, R-08, R-31, R-34, R-39] |
| MV-02 | Source inventory and source mutation outcome (RM-02/RM-05) | 1. With operator authorization use Bambu controlled test account or explicit disposable records; read paginated inventory. 2. Create approved test entry, read back, update approved property, read back, delete same entry and read back; no unrelated record touched. 3. Exercise stale/unsupported or expiry on isolated case. | Observed live source CRUD outcomes and complete retrieval, exact test identity, state/response evidence; no credentials or private inventory in report. If live access cannot be established, fail beta gate; no unauthorized mutation. | [R-02, R-03, R-04, R-05, R-08, R-12, R-19, R-32, R-34, R-37, R-39] |
| MV-03 | Destination inventory/conformity (RM-03; HF native) | 1. Use controlled HF 0.9.4.5 library copy, snapshot unrelated files; close HF/exclude writers. 2. Trigger create/update/delete/no-op from controlled source fixture; open HF to inspect available entries only after release of writer; close before next run. 3. Confirm missing TD omitted, valid local wrong TD preserved, no unsupported data; verify unrelated files hashes. | Native reopen shows expected personal-library membership, TD, absence of unrelated changes. File safety conditions demonstrated in chosen deployment; no scope/identity uncertainty mislabeled conforming. | [R-15, R-16, R-17, R-19, R-20, R-21, R-22, R-23, R-24, R-25, R-28, R-29, R-33, R-37, R-39] |
| MV-04 | Run/read models and thin client (RM-04/05) | 1. Perform E2E-04 fixture UI flow on installed runtime. 2. Inspect keyboard access, dark theme, error/status/hold/omission labels and REST trace. 3. Interrupt controlled fixture run and restart; check previous status gone, native state retained. | Source controls and read-only destination/settings correct, accessible labels/keyboard, error states distinguish blocked/incomplete/indeterminate, no credential persistence, reports match API, retry is fresh. | [R-05, R-06, R-07, R-09, R-10, R-11, R-28, R-29, R-30, R-31, R-32, R-33, R-34, R-35] |
| MV-05 | Real beta Bambu Cloud → HueForge | 1. Use explicit operator-authorized controlled source inventory and disposable scoped HF library with documented native access/exclusion. 2. Generate or supply attributable synthetic/valid fact set for selected products. 3. Run source to target and inspect plan/outcome/reopen. 4. Create/update/delete approved source test records via API, rerun each, inspect HF delta; rerun unchanged then restart/rerun. 5. Revoke credentials/induce controlled non-live fault via test harness (do not alter real account beyond authorization). | Real source observations and real HF CRUD verified, membership and local/required property precedence correct, zero no-op writes, no unrelated mutation; record versions, evidence, counts, redacted results and limitations. No beta claim unless pass. | [R-03, R-04, R-07, R-12, R-14, R-15, R-16, R-18, R-19, R-20, R-21, R-22, R-24, R-25, R-28, R-29, R-33, R-34, R-37, R-39] |
| MV-06 | Safe deployment and distribution | 1. Build wheel/image via make, test isolated wheel and OCI. 2. Validate Swarm stack config and mount/exclusion checklist, verify UID, read-only root, no private volume, externally managed token, health and API. 3. If actual beta mounted CephFS, exercise safe-write conditions in disposable mount path, not valuable library. | Artifact installed and run from candidate builds, API same, path scopes and secrets protected; no dependency on future deploy. For unsafe mount, hold native writes; record evidence and only claim verified deployment target. | [R-06, R-07, R-25, R-36, R-39] |
| MV-07 | Role-neutral architecture inspection | 1. Inspect registry/core imports and public interface. 2. Run E2E-02 and inspect config-only switch; native provider limitations explicitly surfaced. 3. Inspect config, storage and UI for prohibited local trust or role-specific paths. | No source/destination strategy type or vendor-pair reconciliation branch, no hidden ledger or cleanse feature; role-switch trace passes; reverse live not claimed. | [R-03, R-07, R-14, R-18, R-23, R-38, R-39] |

## 7. Definition of Done

### 7.1 Global Definition of Done

- [ ] All Phase DoD and Story AC satisfied with evidence before closure; all §6 IT/E2E/MV passed and bug blockers resolved; Appendix V verification status/evidence recorded. [R-01, R-39]
- [ ] All required Deliverables Manifest §5.A rows produced and verified, including JUnit/coverage reports, docs, candidate wheel and OCI image; local/CI shared commands execute successfully. [R-36]
- [ ] Real Bambu source CRUD and complete observation, real HF personal scoped CRUD/reopen, safe write prerequisites and real source→target candidate E2E demonstrated in explicitly authorized controlled environment; missing proof is a blocker, not a waived capability. [R-02, R-03, R-04, R-12, R-15, R-25, R-37, R-39]
- [ ] Role reversal works by configuration of compatible fixture adapters with no pair-specific core or invented physical units; native reverse E2E not claimed. [R-03, R-14, R-18, R-38]
- [ ] Fail-closed incomplete source, identity uncertainty, destination independence, no-op/restart, stale/write-indeterminate and validity/precedence scenarios pass. [R-05, R-07, R-13, R-16, R-17, R-19, R-20, R-21, R-22, R-23, R-24, R-25, R-26, R-27, R-28, R-29, R-30]
- [ ] Authenticated REST and thin client provide source CRUD, inspection, immutable settings and outcomes; unauthorized actions and secret exposure tested. [R-04, R-06, R-08, R-31, R-32, R-33, R-34, R-35]
- [ ] Candidate release docs explicitly state provider versions, limits, unsafe-write hold, no unsupported reverse claim and verified setup; changelog and license approved; no publishing/merge required as an AC after closure. [R-36, R-37, R-39]

### 7.2 Dev Spec Finalization Checklist

Run the workflow finalizer where available; otherwise equivalent documented inspection (not claim MCP execution). Check at draft review, then again before backlog upshift.

- [ ] Every Tier 1 row in §5.A has a file path or N/A with rationale.
- [ ] Every firing Tier 2 trigger has a corresponding manifest row.
- [ ] Every active manifest row has a valid Produced In wave assignment.
- [ ] Every MV-XX in §6.4 has a procedure document in the manifest.
- [ ] No deliverable referenced only by a verb without a corresponding noun/file path.
- [ ] DM-09 has at least one audience-facing doc path.
- [ ] §7 references the single Deliverables Manifest, not competing manifests.

Approval, implementation, candidate release and publishing remain distinct. Finalization checks document completeness only, not working software. No post-close criterion.
## 8. Phased Implementation Plan

This is proposed work decomposition. Plan #5 only is a platform issue before approval. A Phase is a sequential internal grouping; Wave is an internal concurrency unit; Story is one issue and one repo PR after approved upshift. No Phase/Epic or Wave Master issues. Every Story uses Wave-ordered dependencies, a type::feature/type::chore label as indicated, and pre-close evidence. Wave numbers globally unique. Scope is this repository only. Parallel work in W2/W4 touches separate adapter/evidence/fixture paths; shared schema or evidence index changes assigned to single dependency Story 2.1. Review changes if discovery forces a shared interface modification; don't silently violate wave independence. No live capability work advances past a failed provider gate without Designer disposition.

### Wave map

| Phase | Wave | Stories | Parallel? |
| --- | --- | --- | --- |
| 1 | W1 | 1.1 Establish Python project, build and verification foundation | No — single story |
| 1 | W2 | 1.2 Investigate Bambu Cloud authorized access, completeness and CRUD contract; 1.3 Investigate HueForge native scope, schema and safe-write deployment | Yes — 2 independent stories |
| 2 | W3 | 2.1 Implement immutable domain models, configuration, registry and common strategy port | No — single story |
| 2 | W4 | 2.2 Implement deterministic matching, projection and reconciliation planner; 2.3 Implement Bambu Cloud strategy with verified native access and capability mapping; 2.4 Implement HueForge strategy with scoped safe native CRUD | Yes — 3 independent stories |
| 2 | W5 | 2.5 Implement admission, scheduling, generic execution and verification | No — single story |
| 3 | W6 | 3.1 Implement authenticated REST operational contract and read models | No — single story |
| 3 | W7 | 3.2 Implement accessible thin web client over REST | No — single story |
| 3 | W8 | 3.3 Package verified Python and OCI artifacts; complete operator docs and deployment checks | No — single story |
| 4 | W9 | 4.1 Execute beta verification and close the evidence matrix | No — single story |

Sequence W1 → W2 → W3 → W4 → W5 → W6 → W7 → W8 → W9. Co-production: every wave delivering a runnable package/API/UI/image also delivers and executes its candidate verification procedure before closure. Investigation story AC can close with documented negative findings, but Phase DoD blocks live-required progression when mandatory capability cannot be proven; escalate to Designer, do not relabel failure as acceptance.

### Phase 1: Foundation and provider investigations

**Goal:** Build reproducible scaffold; establish native capability and safe-write evidence before live implementation.

#### Phase 1 Definition of Done

- [ ] Foundation candidate builds, installs, tests and produces report artifacts before closure; manifest foundation rows verified. [R-07, R-36]
- [ ] Both independent investigations record sanitized evidence; mandatory Bambu read/CRUD and HF scope/native safe write contract established or phase blocked pending Designer decision. No live-support claim on negative findings. [R-02, R-03, R-08, R-12, R-15, R-25, R-37, R-39]

#### Story 1.1: Establish Python project, build and verification foundation

**Wave:** 1  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::chore  
**Dependencies:** None

**Implementation Steps:**

1. Create pyproject.toml with Python >=3.12, selected runtime/dev deps, package entry point, uv.lock, src/spoolarchy/__init__.py and cli.py version/smoke/check-config scaffold; no false implementation claims.
2. Add Makefile targets setup, lint, test, build, verify-install, ci; scripts/ci.sh and scripts/verify-install.sh run same targets; create reports output and exclude generated data in .gitignore. Implement Ruff, mypy, pytest, JUnit and coverage XML.
3. Create .github/workflows/ci.yml using shared commands for every PR/push, upload reports/build artifacts; ensure no credentials needed. Use least permission and pinned action revisions/versions as reviewed. Build and install wheel in disposable venv and run CLI smoke before closure.
4. Update README, CHANGELOG, architecture/prerequisites docs, add LICENSE only after ratified licensing choice, initial provider-evidence index and empty synthetic fixture dirs. Document license review/dependency selection. Scaffold test-only strategy namespace without claiming native support.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_cli_version` | entry point reports version | `tests/unit/test_cli.py` |
| `test_import` | package import and smoke | `tests/unit/test_smoke.py` |

*Integration/E2E coverage:* IT-14 partial (wheel); E2E-06 partial (wheel).

**Acceptance Criteria:**

- [ ] make lint/test/build/verify-install/ci succeed; clean install executes CLI version and produces wheel/sdist, JUnit XML and coverage XML; CI workflow invokes same tasks and evidence available in candidate run. [R-36]
- [ ] README, architecture, prerequisites, changelog and approved license files present; documented local verification commands run, no secret or inventory stores in scaffold (DM-01–07,11,13,14,20,21). [R-07, R-36]

#### Story 1.2: Investigate Bambu Cloud authorized access, completeness and CRUD contract

**Wave:** 2  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::chore  
**Dependencies:** Story 1.1

**Implementation Steps:**

1. Use authorized operator-controlled session/test data only; research actual source endpoint, Google SSO/native token lifecycle, read pagination and error behavior. If no supported interactive route, establish documented authorized memory-only credential input or mark blocked; never scrape passwords or invent client registration.
2. On disposable/explicitly designated test records and only with user authorization, observe native create/update/delete, read back, test expiry/invalid access, completeness/empty semantics, revision/conditional/freshness possibilities and operation outcome. Do not modify unrelated data or publish private payloads.
3. Write docs/provider/bambu.md with sanitized evidence, exact observed scope/versions, request/response schemas, operation capability table, known unknowns, source freshness limitations, safe contract and conclusion pass/blocked. Provide synthetic fixture pages/errors in tests/fixtures/bambu/ matching verified shape; unit validation for fixture schema and no real credentials. If capability unsupported record negative finding and stop live dependency, not fabricated success.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_bambu_fixture_shapes` | sanitized page and error shapes parse under documented fixture contract | `tests/unit/test_bambu_evidence.py` |
| `test_bambu_fixture_contains_no_secrets` | synthetic fixture has no auth header/tokens/personal records | `tests/unit/test_bambu_evidence.py` |

*Integration/E2E coverage:* IT-04 groundwork; IT-15 groundwork; MV-02 evidence prerequisite.

**Acceptance Criteria:**

- [ ] Controlled authorized access and read/CRUD findings recorded with concrete redacted evidence or explicit blocked outcome; complete vs incomplete and native preconditions documented, no unsafe action claimed supported. [R-02, R-03, R-08, R-12, R-13, R-25, R-37, R-39]
- [ ] Synthetic fixtures and validation tests pass; test records cleaned up or remaining effects recorded; no private tokens/payloads in commit. [R-06, R-07, R-37, R-39]

#### Story 1.3: Investigate HueForge native scope, schema and safe-write deployment

**Wave:** 2  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::chore  
**Dependencies:** Story 1.1

**Implementation Steps:**

1. Inspect actual HueForge 0.9.4.5 files on disposable copies, personal/vendor/unowned boundaries, records/IDs, TD structural constraints, required fields, native reopen behavior. Capture version and synthetic data shape; avoid user library contents in repo.
2. Determine exclusion contract and atomic replacement behavior on local FS and intended CephFS if used; test competing edits, lock cooperation, path permissions and failures before/after replace. No live mutation when unsafe; native app closed for controlled file edits, verify reopen, preserve unrelated file hashes.
3. Write docs/provider/hueforge.md evidence and capability matrix with exact schema, valid/invalid cases, native CRUD, safe conditions and pass/blocked conclusion. Add synthetic tests/fixtures/hueforge/ documents, test schema/no user content; detail deployment limits. Do not conflate hash check with native CAS.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_hf_fixture_shape` | verified schema synthetic fixtures parse | `tests/unit/test_hueforge_evidence.py` |
| `test_hf_fixture_scope` | personal fixture separate from vendor and unrelated data | `tests/unit/test_hueforge_evidence.py` |

*Integration/E2E coverage:* IT-05 groundwork; IT-15 groundwork; MV-03/MV-06 evidence prerequisite.

**Acceptance Criteria:**

- [ ] Document exact version/schema/scope, create/update/delete/reopen evidence or explicit blocked outcome; demonstrate/describe safe-writer conditions and inability to guarantee unsupported mount; vendor/unowned unrelated hashes unchanged in test. [R-15, R-22, R-25, R-37, R-39]
- [ ] Synthetic fixtures and validation tests pass; no user inventory copied or automatic cleanup implemented. [R-07, R-23, R-37]

### Phase 2: Role-neutral core and native strategies

**Goal:** Prove generic domain behavior, native adapters and safety, without coupling authority to provider.

#### Phase 2 Definition of Done

- [ ] All model/core/strategy tests applicable to this phase pass; synthetic role-switch and mock cloud→disposable HF fixture verification pass. [R-01, R-03, R-12, R-14, R-16, R-17, R-18, R-19, R-20, R-21, R-22, R-23, R-24, R-29, R-38]
- [ ] Concurrency, stale/failed/indeterminate, isolated failure, verified outcomes and explicit native capability checks pass. Approved native evidence supports safe applicable operations. [R-04, R-05, R-07, R-09, R-10, R-11, R-13, R-15, R-25, R-26, R-27, R-28, R-30, R-37, R-39]

#### Story 2.1: Implement immutable domain models, configuration, registry and common strategy port

**Wave:** 3  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::feature  
**Dependencies:** Story 1.1, Story 1.2, Story 1.3

**Implementation Steps:**

1. Implement models.py AG-01/02/03/04 and typed values §5.1: knowledge discriminants, identity, snapshot completeness, capabilities, plan, outcomes and run state; validate invalid known vs unknown and native locator scoping.
2. Implement ports.py Protocol and registry.py factory; config.py TOML/Pydantic, immutable single source_id, unique scope/endpoint IDs, alias/reference validation, enabled trigger bounds and read-only effective config redaction. Define config schema for adapters based on provider evidence; require explicit capabilities and safe writes.
3. Implement tests/fixtures/fake_strategy.py for compatible configurable in-memory native store used only in tests, support failure/freshness injection and CRUD; CLI check-config actually validates. Keep config/runtime roles out of strategy constructors.
4. Update docs/architecture.md and docs/provider-evidence.md index linking separate investigation files and capability gate results. Do not proceed with live-support claim if mandatory provider gate unresolved.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_config_exactly_one_source` | invalid roles, duplicate IDs, scope, unknown keys, immutability | `tests/unit/test_config.py` |
| `test_knowledge_invalid_clear_unknown` | explicit clear vs invalid vs unknown and scoped native ID | `tests/unit/test_models.py` |
| `test_strategy_contract` | same fake strategy instances support CRUD and capability states | `tests/unit/test_ports.py` |

*Integration/E2E coverage:* IT-01; IT-12 partial; IT-15 partial.

**Acceptance Criteria:**

- [ ] Validated config and fixture registry contract passes IT-01; source role set solely by source_id; unsupported capability is explicit; CLI check-config verifies fixture config. [R-01, R-03, R-06, R-31, R-38, R-39]
- [ ] Model tests prove invalid and clear semantics, native identity scoping and no persisted state; evidence index records provider gates. [R-07, R-18, R-19, R-37, R-39]

#### Story 2.2: Implement deterministic matching, projection and reconciliation planner

**Wave:** 4  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::feature  
**Dependencies:** Story 2.1

**Implementation Steps:**

1. Implement core/identity.py assess_identity(source,target,aliases) exact evidence, collision and candidate-hold bounds; distinguish independent unmatched records from uncertainty; no fuzzy matching or native ID crossing.
2. Implement core/projection.py project(source,target,capabilities,references,assessment) aggregate physical availability to product membership; knowledge precedence per §5.1, admissible local preserved, exact attributable references fill gaps, invalid/clear source never silently repaired, missing TD omission, no invented spools, no local trust.
3. Implement core/plan.py plan(projection,target,assessment) deterministic create/patch/delete/no-op/hold sorted by operation/key/locator; no deletion outside managed scope or ambiguous set, preserve unrelated fields/native locator. Pure functions, no provider import or transport.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_identity_uncertain_color` | ambiguous similar shade and bounded/unbounded holds | `tests/unit/test_identity.py` |
| `test_projection_precedence` | known/clear/unknown/invalid and local bad-but-valid TD | `tests/unit/test_projection.py` |
| `test_plan_order_and_noop` | permutation invariance, scoped surplus and no-op | `tests/unit/test_plan.py` |

*Integration/E2E coverage:* IT-06; IT-07; IT-08; E2E-03 partial.

**Acceptance Criteria:**

- [ ] IT-06/07 pass including S-01/02/04/05/06/13; exact identity, granularity, omitted data, local TD preservation/no dissemination and no trust policy. [R-16, R-17, R-18, R-19, R-20, R-21, R-22, R-23]
- [ ] IT-08 passes with deterministic ordered scoped changes, validated empty and no-op, no provider imports or role branches. [R-12, R-15, R-24, R-29]

#### Story 2.3: Implement Bambu Cloud strategy with verified native access and capability mapping

**Wave:** 4  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::feature  
**Dependencies:** Story 2.1, Story 1.2

**Implementation Steps:**

1. Implement strategies/bambu_cloud.py connect/capabilities/observe/check_freshness/create/update/delete/close per Q-09/Q-16 verified native schema; typed HTTPX transport with bounded complete pagination, error normalization, token memory only, explicit provider auth-required. No speculative endpoints.
2. Implement normalization, scoped IDs, physical unit/product membership and native quantity semantics as evidenced. Return complete only on proven page/record accounting; malformed unaccountable record invalidates snapshot. Apply supported mutation once with safe preconditions/confirmed or rejected/indeterminate outcomes; unsupported operation reports explicit no dispatch.
3. Add mocked/sanitized transport contract tests and controlled pre-close evidence for source CRUD capability using approved test records. Document supported native limits and connection steps under docs/provider/bambu.md; no native reverse E2E claim.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_cloud_pagination_and_expiry` | valid empty, complete pages, malformed/unavailable/expiry | `tests/unit/test_bambu_cloud.py` |
| `test_cloud_mutation_outcome` | create/update/delete, stale/unsupported and timeout no replay | `tests/unit/test_bambu_cloud.py` |

*Integration/E2E coverage:* IT-04; IT-15 Bambu slice; IT-11 partial; MV-02 groundwork.

**Acceptance Criteria:**

- [ ] Mock contract IT-04/15 passes, provider pagination/accountable records/expiry/capability validated. Exact native access and source CRUD evidenced in authorized controlled scope or story blocked; no secrets in logs/fixtures. [R-02, R-03, R-04, R-05, R-08, R-12, R-13, R-25, R-32, R-37, R-39]
- [ ] Adapter implements all common methods, unsupported operations explicit, no source-only implementation or hidden authorization state on disk. [R-03, R-07, R-37, R-38]

#### Story 2.4: Implement HueForge strategy with scoped safe native CRUD

**Wave:** 4  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::feature  
**Dependencies:** Story 2.1, Story 1.3

**Implementation Steps:**

1. Implement strategies/hueforge.py common contract, scoped personal-library read/validation using verified schema/identity; report capability including no auth if file-based, required TD, known/cleared/unsupported fields. Preserve vendor/unowned and unknown native fields.
2. Implement create/update/delete under verified exclusivity/conditional conditions, complete bytes revision/fingerprint, same-directory temp+flush/replace, permissions and cleanup. If not proven safe return hold/rejection before mutation; hash alone is not CAS. Implement expected revision and verify native reread/reopen outcomes.
3. Add filesystem tests with disposable validated fixture, missing required data, stale/unsafe writer, before/after replace failure, unrelated hashes; document exact native limitations under docs/provider/hueforge.md. Authorize native tests only on disposable scoped library.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_hf_scope_and_schema` | scope, invalid format, required valid TD | `tests/unit/test_hueforge.py` |
| `test_hf_atomic_write_preconditions` | missing exclusion, stale hash, replacement failures, no unrelated writes | `tests/unit/test_hueforge.py` |

*Integration/E2E coverage:* IT-05; IT-15 HF slice; E2E-03 partial; MV-03 groundwork.

**Acceptance Criteria:**

- [ ] IT-05/15 passes: disposable native library create/update/delete/reopen, stable identity/unrelated hashes, explicit incomplete/error states, verified exclusivity precondition; unsafe deployment holds and no actual unsupported native write. [R-03, R-05, R-15, R-24, R-25, R-27, R-37, R-39]
- [ ] All common methods available with capability limits; no trust/bootstrap logic or persistent proxy store. [R-03, R-07, R-20, R-23, R-38]

#### Story 2.5: Implement admission, scheduling, generic execution and verification

**Wave:** 5  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::feature  
**Dependencies:** Story 2.2, Story 2.3, Story 2.4

**Implementation Steps:**

1. Implement core/coordinator.py single mutation lock, current/latest and one pending request, injected monotonic clock, config trigger policy; busy source mutation rejection, source CRUD through same port, trigger only confirmed outcome. Bound read retry and timeout, stop scheduler on shutdown.
2. Implement core/service.py source complete gate, target observation loop, matching/projection/plan invocation, source and destination freshness checks, finite apply once, stop on failed/indeterminate/stale, verified outcome reobserve, aggregate status; no rollback or source mutation from C-08.
3. Wire strategy registry and fake test runtime; expose internal service methods connect/read settings/read inventory/mutate source/request run/current status to API layer. Record redacted diagnostics and transient outcomes; ensure no persistence, source failure blocks all writes.
4. Implement integration and fixture E2E for fake role switch and Bambu mock→real disposable HF plus error/restart. Document core state transitions/verification alongside code.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_coordinator_pending_and_busy` | one pending, busy CRUD, release and shutdown | `tests/unit/test_coordinator.py` |
| `test_service_freshness_stop_and_outcome` | source/target invalidation, definitive/unknown outcome | `tests/unit/test_service.py` |
| `test_service_noop_after_restart` | fresh observations, zero writes | `tests/unit/test_service.py` |

*Integration/E2E coverage:* IT-03/08/09/10/12/16; E2E-02/03/05 (service layer).

**Acceptance Criteria:**

- [ ] IT-03/08/09/10/12/16 and service E2E fixtures pass; complete empty vs incomplete, source validity, target isolation, one admitted operation, finite plan and fresh recovery verified. [R-05, R-09, R-10, R-11, R-12, R-13, R-14, R-15, R-24, R-25, R-26, R-27, R-28, R-29, R-30, R-38, R-39]
- [ ] No role-specific engine or persistence; source mutations use common contract; verified current/latest reports with reasons/known vs unknown effects. [R-03, R-04, R-07, R-34, R-38]

### Phase 3: Operational API, thin UI and distributions

**Goal:** Deliver installed local and containerized service through same public API with documented operation.

#### Phase 3 Definition of Done

- [ ] Authenticated RM-01–05, source CRUD, settings/dest readonly, UI REST parity and fixture E2E pass; redaction and failure diagnostics verified. [R-04, R-06, R-08, R-31, R-32, R-33, R-34, R-35]
- [ ] Local wheel and OCI candidate builds run, verified install/stack example/docs and manual procedures delivered before closure. [R-07, R-25, R-36, R-37, R-39]

#### Story 3.1: Implement authenticated REST operational contract and read models

**Wave:** 6  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::feature  
**Dependencies:** Story 2.5

**Implementation Steps:**

1. Implement api/auth.py process-local or externally supplied token, constant-time compare, redaction, host/origin constraints, request bounds. api/schemas.py typed REST models with native locator, knowledge/patch and expected precondition; no credentials reflected. api/routes.py all §5.5 routes and status/error mappings; no destination direct CRUD/settings writes.
2. Implement api/app.py FastAPI lifespan, one service/coordinator, dependency injection and liveness; connect/auth route uses supported adapter flow. Configure CLI serve with one worker. Protected OpenAPI and minimal unauth health.
3. Map RM-01 effective config, RM-02 source, RM-03 destination + stale/unknown comparison, RM-04 current/latest, RM-05 mutation outcome. Bound API responses and no invented empty. Document curl examples and artifact verification for API candidate in docs/operator-guide.md initial API section and docs/verification/manual-procedures.md initial RM procedures.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_api_auth_and_redaction` | unauthorized, malformed, secrets not exposed | `tests/unit/test_api_auth.py` |
| `test_api_schema_patch` | omitted/clear/known, stale locator, error mappings | `tests/unit/test_api_schema.py` |
| `test_api_read_models` | settings, source, destination, current and mutation outcome | `tests/unit/test_api_routes.py` |

*Integration/E2E coverage:* IT-02/11/13; E2E-01/02/03/05 via REST.

**Acceptance Criteria:**

- [ ] Authenticated REST routes and status contract pass IT-02/11/13 and E2E-01/02/03/05; no privileged UI/direct target/config mutation; API versioned schema served and read models correct. [R-02, R-03, R-04, R-05, R-06, R-08, R-09, R-10, R-12, R-14, R-19, R-24, R-28, R-31, R-32, R-33, R-34, R-35, R-38, R-39]
- [ ] Candidate installed API smoke and curl examples run before closure; redaction/expiry/no persistent auth verified, initial manual procedures documented. [R-06, R-07, R-08, R-36]

#### Story 3.2: Implement accessible thin web client over REST

**Wave:** 7  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::feature  
**Dependencies:** Story 3.1

**Implementation Steps:**

1. Create web/index.html/app.js/style.css same-origin static client: in-memory API credential entry, settings read-only, source CRUD with capability condition and expected revision, destination read-only view, authorize/connect, reconcile, current/latest status; provider credentials sent only via supported route and cleared from inputs.
2. Build accessible labels, keyboard use, dark default, error/status text, no raw HTML injection, no external CDN/storage/analytics. Use REST fetch exactly as scripts do; source deletion confirmation, no destination approval loop. Poll run while active; show stale/unknown/omissions/holds distinctly.
3. Wire app.py static routing with CSP/appropriate security headers and no privileged session. Document UI behavior and MV-04 procedures alongside artifact; test via browser fixture using Playwright or equivalent, verify keyboard manually.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_static_ui_contract` | asset routes and CSP, no token in source/storage or external links | `tests/unit/test_web_assets.py` |

*Integration/E2E coverage:* IT-13 extension; E2E-04; MV-01/MV-04 procedures.

**Acceptance Criteria:**

- [ ] E2E-04 passes against fixture service including source CRUD, endpoint/settings inspection, connection/run/error status and no direct destination/settings actions; network requests use same REST paths/auth. [R-04, R-06, R-08, R-31, R-32, R-33, R-34, R-35]
- [ ] UI candidate keyboard/dark/label and secret handling verified via fixture/manual procedure; documented procedure present before closure. [R-06, R-07, R-35]

#### Story 3.3: Package verified Python and OCI artifacts; complete operator docs and deployment checks

**Wave:** 8  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::chore  
**Dependencies:** Story 3.2

**Implementation Steps:**

1. Finalize pyproject/lock/Makefile and package data, wheel and isolated test install, Dockerfile non-root single worker, .dockerignore, Makefile image/verify-container/check-config; scripts/verify-container.sh launches read-only root + temporary fixture mounts, checks health/auth parity.
2. Add examples/spoolarchy.toml, td-facts.json synthetic and swarm-stack.yml single replica/stop-first/mounts/external secrets/TLS requirements; validate syntax, no real deploy or registry push. Update CI container build/smoke before PR close and upload evidence. Verify package includes UI/API in both environments.
3. Complete README/operator-guide/prerequisites/architecture, docs/verification/deployment.md and manual-procedures.md MV-01–07, describe exact provider authorization/limits, source/target scopes, write hold, clean native baseline as operator action (not feature), source role swap fixtures and no actual reverse live claim.
4. Run artifact verification before PR closure; document exact install, run, health/config and container cleanup commands.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_packaging_assets` | wheel contains UI/API entry points | `tests/unit/test_distribution.py` |
| `test_example_config` | synthetic settings/ref schema and no credential values | `tests/unit/test_examples.py` |

*Integration/E2E coverage:* IT-14; E2E-06; MV-06 procedure and candidate execution.

**Acceptance Criteria:**

- [ ] make lint/test/build/verify-install/image/verify-container succeed on candidate artifacts; installed wheel and read-only/nonroot OCI have identical fixture API semantics, no private volume, stack parser validation; evidence pre-close, no future deployment required. [R-06, R-07, R-35, R-36]
- [ ] DM-09/10/12/16/18 completed and verified; all MV documented, accurate limitations/auth/write safety; no release publish requirement. [R-25, R-31, R-35, R-36, R-37, R-39]

### Phase 4: Beta verification

**Goal:** Demonstrate actual initial direction, close proof matrix and prepare candidate with no unverified mandatory capability.

#### Phase 4 Definition of Done

- [ ] Full test suite and all MV procedures executed with recorded evidence; real direction and controlled native CRUD/safety passed, no-op and role neutrality proven; blockers fixed and retested. [R-03, R-04, R-12, R-15, R-25, R-28, R-29, R-36, R-37, R-38, R-39]
- [ ] All manifest rows and VRTM evidence verified, changelog/docs honest and candidate artifacts locally tested before closure (no future publish/merge gate). [R-06, R-07, R-23, R-34, R-35, R-36, R-39]

#### Story 4.1: Execute beta verification and close the evidence matrix

**Wave:** 9  
**Repository:** Wave-Engineering/spoolarchy  
**Type:** type::chore  
**Dependencies:** Story 3.3, Story 2.5

**Implementation Steps:**

1. Run full candidate make ci/image/verify-container and all IT/E2E; record JUnit/coverage artifacts and candidate SHA, inspect critical branches. Execute MV-01–07 in docs/verification/manual-procedures.md before closing, using explicit operator authorization and documented safe target preconditions. Use real Bambu source and disposable HF library for live beta; no private data or credentials in published evidence.
2. Document sanitized evidence and pass/fail in docs/verification/beta-results.md, including actual provider versions, controlled source CRUD, HF reopen, no-op and restart, loss/indeterminate outcomes via safe fixtures, native limitations and deployment conditions. Create bug issues for failures; resolve and rerun mandatory failures before closure (follow-up bugs are authorized only during implementation).
3. Complete Appendix V status/evidence links for every requirement; check every DM row and Phase/global DoD, update CHANGELOG for candidate version and README status honestly. Add regression evidence-validity test/check (matrix IDs and no pending/failed mandatory verification in final candidate; test validator against failing sample). No actual tag/publish/deploy after closure as AC.

**Test Procedures:**

*Unit tests:*

| Test Name | Purpose | File Location |
| --- | --- | --- |
| `test_vrtm_evidence_validator` | detect missing/unverified requirement and failed evidence | `tests/unit/test_verification_evidence.py` |

*Integration/E2E coverage:* IT-01–16; E2E-01–06; MV-01–07.

**Acceptance Criteria:**

- [ ] Candidate full automated suite and all manual procedures actually executed, pass/fail evidence recorded, all mandatory outcomes pass before closure; bugs resolved and rerun. Real authorized source CRUD and HF target CRUD/reopen, no-op/restart and safe deployment conditions evidenced; if unable, story remains blocked. [R-02, R-03, R-04, R-07, R-12, R-14, R-15, R-20, R-22, R-25, R-28, R-29, R-36, R-37, R-38, R-39]
- [ ] All §5.A deliverables and Appendix V evidence verified, no missing mandatory trace or unverified requirement, candidate changelog/docs current; no secret/private inventory or unverified reverse claim. [R-01, R-06, R-07, R-23, R-34, R-35, R-36, R-37, R-38, R-39]
## 9. Appendices

### Appendix A: Consolidated review register

All below are proposals; domain decisions D-01–31 recorded; D-01/D-07 superseded and D-30 partly superseded. On explicit approval, log each accepted non-goal, constraint, requirement and design choice with unique monotonic Plan ledger ID, source section and rationale. The review groups below are navigational summaries, not substitutes for per-decision ledger entries.

| Review key | Proposal | Why / alternatives |
| --- | --- | --- |
| DR-01 | Python 3.12+, FastAPI/Pydantic/HTTPX, Uvicorn 1 worker; TOML; uv lock, Ruff/mypy/pytest, Makefile | Small portable typed service, reusable API; no DB or large framework. |
| DR-02 | Apache-2.0 proposed, pending approval; no LICENSE committed yet | Permissive reuse with explicit patent terms; MIT is viable alternative. |
| DR-03 | Static same-origin HTML/CSS/JS, dark-first; REST bearer in client memory; external secret or ephemeral operator token | Thin client, no settings CRUD, no browser storage, no separate auth authority. |
| DR-04 | Manual-first triggers (startup/periodic/source-change off by default); configurable 300s interval, bounds, one safe read retry; never mutation retry | Conservative first connection, live provider rate behavior to validate. |
| DR-05 | Capability contract and external evidence gates; controlled native auth/CRUD and file-exclusive deployment as applicable | No speculative OAuth or unsupported CAS. If provider proof fails, hold and escalate; no weakened beta acceptance. |
| DR-06 | Local install + read-only-root nonroot OCI, single replica and stop-first Swarm example | Matches operator environment without state or HA. CephFS safety conditional on actual evidence. |
| DR-07 | All Tier 1 deliverables and four Tier 2 triggers active, no N/A; proposed assignments | Reproducible build + verified candidate + operator docs. |
| DR-08 | 4 phases, 9 waves, 12 Stories; independent provider research before live capabilities; explicit closing verification | Dependencies match real evidence gates, not artificial issue hierarchy. |
| DR-09 | Initial release gate includes real source CRUD and target native CRUD in operator-authorized scope; all 7 MV executed pre-close | Real beta not inferred from fixture success. |

Unresolved facts are listed §5.N, not missing requirements. Review any new decision that changes domain/axiom before implementing. If all approved, ledger should be written as individual entries; no accepted ledger entry exists merely due to draft.

### Appendix B: Domain scenario trace

| Domain scenario | Verification |
| --- | --- |
| S-01 Product/multiple units | IT-06, E2E-03 |
| S-02 Zero/unknown/invalid | IT-06, IT-07 |
| S-03 Source failure vs empty | IT-04, IT-08, E2E-05 |
| S-04 Ambiguous hue | IT-06, E2E-03 |
| S-05 Missing required TD | IT-07, E2E-03, MV-03 |
| S-06 Known/unknown/clear | IT-07, IT-11 |
| S-07 Role-neutral fixtures | IT-12, E2E-02, MV-07 |
| S-08 Timeout after create | IT-10, E2E-05 |
| S-09 External edit | IT-05, IT-09, MV-06 |
| S-10 Conforming restart | IT-16, E2E-05, MV-05 |
| S-11 Trigger/CRUD overlap | IT-03 |
| S-12 Isolated target failure | IT-10, E2E-05 |
| S-13 Inaccurate local TD | IT-07, E2E-03, MV-03 |
| S-14 Source CRUD/credential failure | IT-02, IT-11, MV-02 |

### Appendix D: Event catalog

Canonical domain source [Domain Model Appendix A](DOMAIN-MODEL.md#appendix-a-event-catalog); copied by ID here for implementer trace, not event persistence.

| ID | Event | Phase | Triggered by | Related reactions |
| --- | --- | --- | --- | --- |
| E-01 | Configuration submitted | Activation | C-01 | P-01, P-22 |
| E-02 | Configuration accepted | Activation | C-01 | P-05 |
| E-03 | Configuration rejected | Activation | C-01 | P-02, P-21 |
| E-04 | Endpoint connected | Connection | C-02 | P-05, P-22 |
| E-05 | Endpoint authorization required | Connection | C-02, C-03, C-04, C-05, C-07, C-08 | P-02, P-07, P-21, P-22 |
| E-06 | Endpoint unavailable | Connection | C-02, C-03, C-04, C-05, C-07, C-08 | P-02, P-07, P-21 |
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
| E-19 | Destination snapshot validated | Destination assessment | C-08 | P-09, P-10 |
| E-20 | Destination snapshot rejected | Destination assessment | C-08 | P-09, P-19 |
| E-21 | Product correspondence established | Destination assessment | C-08 | P-10, P-11, P-13 |
| E-22 | Product correspondence uncertain | Destination assessment | C-08 | P-10, P-15, P-21 |
| E-23 | Projection evaluated | Destination assessment | C-08 | P-11, P-12, P-13, P-14, P-15 |
| E-24 | Projection omission identified | Destination assessment | C-08 | P-14, P-15, P-18, P-21 |
| E-25 | Reconciliation plan calculated | Destination assessment | C-08 | P-16, P-17, P-18 |
| E-26 | Plan invalidated | Destination assessment | C-08 | P-16, P-17, P-18, P-21 |
| E-27 | Destination record created | Destination application | C-08 | P-17, P-18 |
| E-28 | Destination record updated | Destination application | C-08 | P-17, P-18 |
| E-29 | Destination record removed | Destination application | C-08 | P-17, P-18 |
| E-30 | Destination write rejected | Destination application | C-08 | P-04, P-17, P-18, P-21 |
| E-31 | Destination write outcome indeterminate | Destination application | C-08 | P-04, P-17, P-18, P-21 |
| E-32 | Destination conformity established | Destination verification | C-08 | P-19, P-21 |
| E-33 | Destination not fully reconciled | Destination verification | C-08 | P-19, P-21 |
| E-34 | Reconciliation completed | Run outcome | C-07 | P-20, P-21 |
| E-35 | Reconciliation blocked | Run outcome | C-07 | P-20, P-21 |
| E-36 | Reconciliation incomplete | Run outcome | C-07 | P-20, P-21 |

### Appendix V: Verification Requirements Traceability Matrix (VRTM)

Draft planned verification, not test results. Evidence/status remains Pending until each candidate test/AC is executed and recorded. Each item maps to §6 or §8; source policies and decisions trace §3. During implementation record evidence URL/path, tested commit and outcome per row. Final verification closes only when mandatory rows pass.

| Req ID | Requirement (short) | Source | Verification Item | Verification Method | Status |
| --- | --- | --- | --- | --- | --- |
| R-01 | Config validation | §3; P-01,P-22; D-08,D-09 | §6 IT-01 | Integration | Pending |
| R-01 | Config validation | §3; P-01,P-22; D-08,D-09 | §6 E2E-01 | E2E | Pending |
| R-01 | Config validation | §3; P-01,P-22; D-08,D-09 | §6 MV-01 | Manual | Pending |
| R-01 | Config validation | §3; P-01,P-22; D-08,D-09 | §8 Story 2.1 AC-1 | Test / inspection per AC | Pending |
| R-01 | Config validation | §3; P-01,P-22; D-08,D-09 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
| R-02 | Access failure not empty | §3; P-02,P-07,P-09; D-13,D-20 | §6 IT-02 | Integration | Pending |
| R-02 | Access failure not empty | §3; P-02,P-07,P-09; D-13,D-20 | §6 IT-04 | Integration | Pending |
| R-02 | Access failure not empty | §3; P-02,P-07,P-09; D-13,D-20 | §6 E2E-04 | E2E | Pending |
| R-02 | Access failure not empty | §3; P-02,P-07,P-09; D-13,D-20 | §6 MV-01 | Manual | Pending |
| R-02 | Access failure not empty | §3; P-02,P-07,P-09; D-13,D-20 | §6 MV-02 | Manual | Pending |
| R-02 | Access failure not empty | §3; P-02,P-07,P-09; D-13,D-20 | §8 Story 1.2 AC-1 | Test / inspection per AC | Pending |
| R-02 | Access failure not empty | §3; P-02,P-07,P-09; D-13,D-20 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-02 | Access failure not empty | §3; P-02,P-07,P-09; D-13,D-20 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-02 | Access failure not empty | §3; P-02,P-07,P-09; D-13,D-20 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 IT-01 | Integration | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 IT-05 | Integration | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 IT-11 | Integration | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 IT-12 | Integration | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 IT-15 | Integration | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 E2E-01 | E2E | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 E2E-02 | E2E | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 MV-02 | Manual | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 MV-05 | Manual | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §6 MV-07 | Manual | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §8 Story 1.2 AC-1 | Test / inspection per AC | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §8 Story 2.1 AC-1 | Test / inspection per AC | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §8 Story 2.3 AC-2 | Test / inspection per AC | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §8 Story 2.4 AC-1 | Test / inspection per AC | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §8 Story 2.4 AC-2 | Test / inspection per AC | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §8 Story 2.5 AC-2 | Test / inspection per AC | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-03 | Common strategy contract | §3; P-03,P-08,P-11; D-08,D-24 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §6 IT-03 | Integration | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §6 IT-11 | Integration | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §6 IT-15 | Integration | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §6 E2E-01 | E2E | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §6 E2E-04 | E2E | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §6 MV-02 | Manual | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §6 MV-05 | Manual | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §8 Story 2.5 AC-2 | Test / inspection per AC | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §8 Story 3.2 AC-1 | Test / inspection per AC | Pending |
| R-04 | Source-only authorized CRUD | §3; P-03,P-22; D-04,D-28 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §6 IT-05 | Integration | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §6 IT-10 | Integration | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §6 IT-11 | Integration | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §6 IT-15 | Integration | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §6 E2E-05 | E2E | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §6 MV-02 | Manual | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §6 MV-04 | Manual | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §8 Story 2.4 AC-1 | Test / inspection per AC | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-05 | No blind replay | §3; P-04,P-17; D-27 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 IT-01 | Integration | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 IT-02 | Integration | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 IT-11 | Integration | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 IT-13 | Integration | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 E2E-01 | E2E | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 E2E-04 | E2E | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 E2E-06 | E2E | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 MV-01 | Manual | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 MV-04 | Manual | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §6 MV-06 | Manual | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §8 Story 1.2 AC-2 | Test / inspection per AC | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §8 Story 2.1 AC-1 | Test / inspection per AC | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §8 Story 3.1 AC-2 | Test / inspection per AC | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §8 Story 3.2 AC-1 | Test / inspection per AC | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §8 Story 3.2 AC-2 | Test / inspection per AC | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §8 Story 3.3 AC-1 | Test / inspection per AC | Pending |
| R-06 | REST auth/redaction | §3; P-22; D-09,D-10,D-11,D-28 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 IT-02 | Integration | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 IT-13 | Integration | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 IT-14 | Integration | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 IT-16 | Integration | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 E2E-05 | E2E | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 E2E-06 | E2E | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 MV-04 | Manual | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 MV-05 | Manual | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 MV-06 | Manual | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §6 MV-07 | Manual | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 1.1 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 1.2 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 1.3 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 2.1 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 2.3 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 2.4 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 2.5 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 3.1 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 3.2 AC-2 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 3.3 AC-1 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-07 | No owned persistence | §3; P-21,P-22; D-05,D-11,D-14,D-29 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §6 IT-02 | Integration | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §6 IT-15 | Integration | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §6 E2E-04 | E2E | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §6 MV-01 | Manual | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §6 MV-02 | Manual | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §8 Story 1.2 AC-1 | Test / inspection per AC | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §8 Story 3.1 AC-2 | Test / inspection per AC | Pending |
| R-08 | Establish endpoint access | §3; P-02,P-22; D-11,D-28 | §8 Story 3.2 AC-1 | Test / inspection per AC | Pending |
| R-09 | Configured triggers | §3; P-05; D-25,D-28 | §6 IT-03 | Integration | Pending |
| R-09 | Configured triggers | §3; P-05; D-25,D-28 | §6 IT-11 | Integration | Pending |
| R-09 | Configured triggers | §3; P-05; D-25,D-28 | §6 E2E-01 | E2E | Pending |
| R-09 | Configured triggers | §3; P-05; D-25,D-28 | §6 MV-04 | Manual | Pending |
| R-09 | Configured triggers | §3; P-05; D-25,D-28 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-09 | Configured triggers | §3; P-05; D-25,D-28 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-10 | Single admission/coalescing | §3; P-03,P-06; D-25 | §6 IT-03 | Integration | Pending |
| R-10 | Single admission/coalescing | §3; P-03,P-06; D-25 | §6 IT-11 | Integration | Pending |
| R-10 | Single admission/coalescing | §3; P-03,P-06; D-25 | §6 E2E-05 | E2E | Pending |
| R-10 | Single admission/coalescing | §3; P-03,P-06; D-25 | §6 MV-04 | Manual | Pending |
| R-10 | Single admission/coalescing | §3; P-03,P-06; D-25 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-10 | Single admission/coalescing | §3; P-03,P-06; D-25 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-11 | Pending work fresh | §3; P-20; D-25,D-27 | §6 IT-03 | Integration | Pending |
| R-11 | Pending work fresh | §3; P-20; D-25,D-27 | §6 IT-10 | Integration | Pending |
| R-11 | Pending work fresh | §3; P-20; D-25,D-27 | §6 E2E-05 | E2E | Pending |
| R-11 | Pending work fresh | §3; P-20; D-25,D-27 | §6 MV-04 | Manual | Pending |
| R-11 | Pending work fresh | §3; P-20; D-25,D-27 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §6 IT-04 | Integration | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §6 IT-08 | Integration | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §6 E2E-01 | E2E | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §6 E2E-03 | E2E | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §6 E2E-05 | E2E | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §6 MV-02 | Manual | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §6 MV-05 | Manual | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §8 Story 1.2 AC-1 | Test / inspection per AC | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §8 Story 2.2 AC-2 | Test / inspection per AC | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-12 | Complete source snapshot | §3; P-07; D-13,D-20 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-13 | Block incomplete source | §3; P-07,P-14; D-20,D-22 | §6 IT-04 | Integration | Pending |
| R-13 | Block incomplete source | §3; P-07,P-14; D-20,D-22 | §6 E2E-03 | E2E | Pending |
| R-13 | Block incomplete source | §3; P-07,P-14; D-20,D-22 | §6 E2E-05 | E2E | Pending |
| R-13 | Block incomplete source | §3; P-07,P-14; D-20,D-22 | §8 Story 1.2 AC-1 | Test / inspection per AC | Pending |
| R-13 | Block incomplete source | §3; P-07,P-14; D-20,D-22 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-13 | Block incomplete source | §3; P-07,P-14; D-20,D-22 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-14 | Generic target execution | §3; P-08; D-08,D-24 | §6 IT-12 | Integration | Pending |
| R-14 | Generic target execution | §3; P-08; D-08,D-24 | §6 E2E-01 | E2E | Pending |
| R-14 | Generic target execution | §3; P-08; D-08,D-24 | §6 E2E-02 | E2E | Pending |
| R-14 | Generic target execution | §3; P-08; D-08,D-24 | §6 MV-05 | Manual | Pending |
| R-14 | Generic target execution | §3; P-08; D-08,D-24 | §6 MV-07 | Manual | Pending |
| R-14 | Generic target execution | §3; P-08; D-08,D-24 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-14 | Generic target execution | §3; P-08; D-08,D-24 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-14 | Generic target execution | §3; P-08; D-08,D-24 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §6 IT-05 | Integration | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §6 IT-08 | Integration | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §6 IT-10 | Integration | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §6 IT-15 | Integration | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §6 E2E-03 | E2E | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §6 E2E-05 | E2E | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §6 MV-03 | Manual | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §6 MV-05 | Manual | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §8 Story 1.3 AC-1 | Test / inspection per AC | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §8 Story 2.2 AC-2 | Test / inspection per AC | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §8 Story 2.4 AC-1 | Test / inspection per AC | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-15 | Scoped target observation | §3; P-09; D-20,D-23 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-16 | Deterministic identity | §3; P-10; D-19 | §6 IT-06 | Integration | Pending |
| R-16 | Deterministic identity | §3; P-10; D-19 | §6 E2E-03 | E2E | Pending |
| R-16 | Deterministic identity | §3; P-10; D-19 | §6 MV-03 | Manual | Pending |
| R-16 | Deterministic identity | §3; P-10; D-19 | §6 MV-05 | Manual | Pending |
| R-16 | Deterministic identity | §3; P-10; D-19 | §8 Story 2.2 AC-1 | Test / inspection per AC | Pending |
| R-17 | Ambiguity holds | §3; P-10,P-15; D-19,D-23 | §6 IT-06 | Integration | Pending |
| R-17 | Ambiguity holds | §3; P-10,P-15; D-19,D-23 | §6 IT-08 | Integration | Pending |
| R-17 | Ambiguity holds | §3; P-10,P-15; D-19,D-23 | §6 E2E-03 | E2E | Pending |
| R-17 | Ambiguity holds | §3; P-10,P-15; D-19,D-23 | §6 MV-03 | Manual | Pending |
| R-17 | Ambiguity holds | §3; P-10,P-15; D-19,D-23 | §8 Story 2.2 AC-1 | Test / inspection per AC | Pending |
| R-18 | Native granularity | §3; P-11; D-18,D-24 | §6 IT-06 | Integration | Pending |
| R-18 | Native granularity | §3; P-11; D-18,D-24 | §6 IT-12 | Integration | Pending |
| R-18 | Native granularity | §3; P-11; D-18,D-24 | §6 E2E-02 | E2E | Pending |
| R-18 | Native granularity | §3; P-11; D-18,D-24 | §6 E2E-03 | E2E | Pending |
| R-18 | Native granularity | §3; P-11; D-18,D-24 | §6 MV-05 | Manual | Pending |
| R-18 | Native granularity | §3; P-11; D-18,D-24 | §6 MV-07 | Manual | Pending |
| R-18 | Native granularity | §3; P-11; D-18,D-24 | §8 Story 2.1 AC-2 | Test / inspection per AC | Pending |
| R-18 | Native granularity | §3; P-11; D-18,D-24 | §8 Story 2.2 AC-1 | Test / inspection per AC | Pending |
| R-19 | Authoritative knowledge | §3; P-12; D-21,D-22 | §6 IT-07 | Integration | Pending |
| R-19 | Authoritative knowledge | §3; P-12; D-21,D-22 | §6 IT-11 | Integration | Pending |
| R-19 | Authoritative knowledge | §3; P-12; D-21,D-22 | §6 E2E-03 | E2E | Pending |
| R-19 | Authoritative knowledge | §3; P-12; D-21,D-22 | §6 MV-02 | Manual | Pending |
| R-19 | Authoritative knowledge | §3; P-12; D-21,D-22 | §6 MV-03 | Manual | Pending |
| R-19 | Authoritative knowledge | §3; P-12; D-21,D-22 | §6 MV-05 | Manual | Pending |
| R-19 | Authoritative knowledge | §3; P-12; D-21,D-22 | §8 Story 2.1 AC-2 | Test / inspection per AC | Pending |
| R-19 | Authoritative knowledge | §3; P-12; D-21,D-22 | §8 Story 2.2 AC-1 | Test / inspection per AC | Pending |
| R-19 | Authoritative knowledge | §3; P-12; D-21,D-22 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-20 | Preserve local fields | §3; P-13; D-12,D-22,D-31 | §6 IT-07 | Integration | Pending |
| R-20 | Preserve local fields | §3; P-13; D-12,D-22,D-31 | §6 E2E-02 | E2E | Pending |
| R-20 | Preserve local fields | §3; P-13; D-12,D-22,D-31 | §6 E2E-03 | E2E | Pending |
| R-20 | Preserve local fields | §3; P-13; D-12,D-22,D-31 | §6 MV-03 | Manual | Pending |
| R-20 | Preserve local fields | §3; P-13; D-12,D-22,D-31 | §6 MV-05 | Manual | Pending |
| R-20 | Preserve local fields | §3; P-13; D-12,D-22,D-31 | §8 Story 2.2 AC-1 | Test / inspection per AC | Pending |
| R-20 | Preserve local fields | §3; P-13; D-12,D-22,D-31 | §8 Story 2.4 AC-2 | Test / inspection per AC | Pending |
| R-20 | Preserve local fields | §3; P-13; D-12,D-22,D-31 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-21 | Attributable reference gaps | §3; P-14; D-02,D-22,D-31 | §6 IT-07 | Integration | Pending |
| R-21 | Attributable reference gaps | §3; P-14; D-02,D-22,D-31 | §6 E2E-03 | E2E | Pending |
| R-21 | Attributable reference gaps | §3; P-14; D-02,D-22,D-31 | §6 MV-03 | Manual | Pending |
| R-21 | Attributable reference gaps | §3; P-14; D-02,D-22,D-31 | §6 MV-05 | Manual | Pending |
| R-21 | Attributable reference gaps | §3; P-14; D-02,D-22,D-31 | §8 Story 2.2 AC-1 | Test / inspection per AC | Pending |
| R-22 | Omit unusable | §3; P-14,P-15; D-02,D-22,D-23 | §6 IT-07 | Integration | Pending |
| R-22 | Omit unusable | §3; P-14,P-15; D-02,D-22,D-23 | §6 IT-08 | Integration | Pending |
| R-22 | Omit unusable | §3; P-14,P-15; D-02,D-22,D-23 | §6 E2E-03 | E2E | Pending |
| R-22 | Omit unusable | §3; P-14,P-15; D-02,D-22,D-23 | §6 MV-03 | Manual | Pending |
| R-22 | Omit unusable | §3; P-14,P-15; D-02,D-22,D-23 | §6 MV-05 | Manual | Pending |
| R-22 | Omit unusable | §3; P-14,P-15; D-02,D-22,D-23 | §8 Story 1.3 AC-1 | Test / inspection per AC | Pending |
| R-22 | Omit unusable | §3; P-14,P-15; D-02,D-22,D-23 | §8 Story 2.2 AC-1 | Test / inspection per AC | Pending |
| R-22 | Omit unusable | §3; P-14,P-15; D-02,D-22,D-23 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-23 | No factual trust audit | §3; P-13,P-14; D-31 | §6 IT-07 | Integration | Pending |
| R-23 | No factual trust audit | §3; P-13,P-14; D-31 | §6 E2E-03 | E2E | Pending |
| R-23 | No factual trust audit | §3; P-13,P-14; D-31 | §6 MV-03 | Manual | Pending |
| R-23 | No factual trust audit | §3; P-13,P-14; D-31 | §6 MV-07 | Manual | Pending |
| R-23 | No factual trust audit | §3; P-13,P-14; D-31 | §8 Story 1.3 AC-2 | Test / inspection per AC | Pending |
| R-23 | No factual trust audit | §3; P-13,P-14; D-31 | §8 Story 2.2 AC-1 | Test / inspection per AC | Pending |
| R-23 | No factual trust audit | §3; P-13,P-14; D-31 | §8 Story 2.4 AC-2 | Test / inspection per AC | Pending |
| R-23 | No factual trust audit | §3; P-13,P-14; D-31 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §6 IT-05 | Integration | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §6 IT-06 | Integration | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §6 IT-08 | Integration | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §6 IT-12 | Integration | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §6 E2E-01 | E2E | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §6 E2E-03 | E2E | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §6 MV-03 | Manual | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §6 MV-05 | Manual | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §8 Story 2.2 AC-2 | Test / inspection per AC | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §8 Story 2.4 AC-1 | Test / inspection per AC | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-24 | Deterministic scoped plan | §3; P-15; D-23,D-24,D-27 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §6 IT-05 | Integration | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §6 IT-09 | Integration | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §6 IT-15 | Integration | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §6 E2E-03 | E2E | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §6 E2E-05 | E2E | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §6 MV-03 | Manual | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §6 MV-05 | Manual | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §6 MV-06 | Manual | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §8 Story 1.2 AC-1 | Test / inspection per AC | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §8 Story 1.3 AC-1 | Test / inspection per AC | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §8 Story 2.4 AC-1 | Test / inspection per AC | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §8 Story 3.3 AC-2 | Test / inspection per AC | Pending |
| R-25 | Freshness/safe preconditions | §3; P-16; D-26 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-26 | Stop invalidated run | §3; P-16,P-19; D-26,D-27 | §6 IT-09 | Integration | Pending |
| R-26 | Stop invalidated run | §3; P-16,P-19; D-26,D-27 | §6 E2E-05 | E2E | Pending |
| R-26 | Stop invalidated run | §3; P-16,P-19; D-26,D-27 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-27 | Finite apply | §3; P-17; D-26,D-27 | §6 IT-05 | Integration | Pending |
| R-27 | Finite apply | §3; P-17; D-26,D-27 | §6 IT-09 | Integration | Pending |
| R-27 | Finite apply | §3; P-17; D-26,D-27 | §6 IT-10 | Integration | Pending |
| R-27 | Finite apply | §3; P-17; D-26,D-27 | §6 E2E-05 | E2E | Pending |
| R-27 | Finite apply | §3; P-17; D-26,D-27 | §8 Story 2.4 AC-1 | Test / inspection per AC | Pending |
| R-27 | Finite apply | §3; P-17; D-26,D-27 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §6 IT-09 | Integration | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §6 IT-10 | Integration | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §6 E2E-01 | E2E | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §6 E2E-03 | E2E | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §6 E2E-05 | E2E | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §6 MV-03 | Manual | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §6 MV-04 | Manual | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §6 MV-05 | Manual | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-28 | Verify observed outcome | §3; P-18; D-14,D-27 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §6 IT-08 | Integration | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §6 IT-16 | Integration | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §6 E2E-02 | E2E | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §6 E2E-03 | E2E | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §6 E2E-05 | E2E | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §6 MV-03 | Manual | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §6 MV-04 | Manual | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §6 MV-05 | Manual | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §8 Story 2.2 AC-2 | Test / inspection per AC | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-29 | Idempotence | §3; P-15,P-18; D-14 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-30 | Isolate target failure | §3; P-19; D-26,D-27 | §6 IT-09 | Integration | Pending |
| R-30 | Isolate target failure | §3; P-19; D-26,D-27 | §6 IT-10 | Integration | Pending |
| R-30 | Isolate target failure | §3; P-19; D-26,D-27 | §6 E2E-05 | E2E | Pending |
| R-30 | Isolate target failure | §3; P-19; D-26,D-27 | §6 MV-04 | Manual | Pending |
| R-30 | Isolate target failure | §3; P-19; D-26,D-27 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §6 IT-01 | Integration | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §6 IT-02 | Integration | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §6 IT-13 | Integration | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §6 E2E-01 | E2E | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §6 E2E-04 | E2E | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §6 MV-01 | Manual | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §6 MV-04 | Manual | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §8 Story 2.1 AC-1 | Test / inspection per AC | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §8 Story 3.2 AC-1 | Test / inspection per AC | Pending |
| R-31 | RM-01 settings | §3; P-01,P-02,P-22; D-09,D-10 | §8 Story 3.3 AC-2 | Test / inspection per AC | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §6 IT-04 | Integration | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §6 IT-11 | Integration | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §6 IT-13 | Integration | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §6 E2E-01 | E2E | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §6 E2E-04 | E2E | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §6 MV-02 | Manual | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §6 MV-04 | Manual | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-32 | RM-02 source | §3; P-03,P-07,P-11,P-12; D-10,D-18 | §8 Story 3.2 AC-1 | Test / inspection per AC | Pending |
| R-33 | RM-03 destination | §3; P-09,P-10,P-13,P-14,P-15,P-18; D-10,D-29 | §6 IT-07 | Integration | Pending |
| R-33 | RM-03 destination | §3; P-09,P-10,P-13,P-14,P-15,P-18; D-10,D-29 | §6 IT-13 | Integration | Pending |
| R-33 | RM-03 destination | §3; P-09,P-10,P-13,P-14,P-15,P-18; D-10,D-29 | §6 E2E-01 | E2E | Pending |
| R-33 | RM-03 destination | §3; P-09,P-10,P-13,P-14,P-15,P-18; D-10,D-29 | §6 E2E-04 | E2E | Pending |
| R-33 | RM-03 destination | §3; P-09,P-10,P-13,P-14,P-15,P-18; D-10,D-29 | §6 MV-03 | Manual | Pending |
| R-33 | RM-03 destination | §3; P-09,P-10,P-13,P-14,P-15,P-18; D-10,D-29 | §6 MV-04 | Manual | Pending |
| R-33 | RM-03 destination | §3; P-09,P-10,P-13,P-14,P-15,P-18; D-10,D-29 | §6 MV-05 | Manual | Pending |
| R-33 | RM-03 destination | §3; P-09,P-10,P-13,P-14,P-15,P-18; D-10,D-29 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-33 | RM-03 destination | §3; P-09,P-10,P-13,P-14,P-15,P-18; D-10,D-29 | §8 Story 3.2 AC-1 | Test / inspection per AC | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 IT-02 | Integration | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 IT-03 | Integration | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 IT-10 | Integration | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 IT-11 | Integration | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 IT-13 | Integration | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 IT-16 | Integration | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 E2E-01 | E2E | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 E2E-04 | E2E | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 E2E-05 | E2E | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 MV-01 | Manual | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 MV-02 | Manual | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 MV-04 | Manual | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §6 MV-05 | Manual | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §8 Story 2.5 AC-2 | Test / inspection per AC | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §8 Story 3.2 AC-1 | Test / inspection per AC | Pending |
| R-34 | RM-04/05 outcomes | §3; P-04,P-20,P-21,P-22; D-10,D-29 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §6 IT-13 | Integration | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §6 E2E-01 | E2E | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §6 E2E-04 | E2E | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §6 E2E-06 | E2E | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §6 MV-04 | Manual | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §8 Story 3.2 AC-1 | Test / inspection per AC | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §8 Story 3.2 AC-2 | Test / inspection per AC | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §8 Story 3.3 AC-1 | Test / inspection per AC | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §8 Story 3.3 AC-2 | Test / inspection per AC | Pending |
| R-35 | Thin client | §3; P-03,P-21,P-22; D-10,D-28 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §6 IT-14 | Integration | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §6 E2E-06 | E2E | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §6 MV-06 | Manual | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §8 Story 1.1 AC-1 | Test / inspection per AC | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §8 Story 1.1 AC-2 | Test / inspection per AC | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §8 Story 3.1 AC-2 | Test / inspection per AC | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §8 Story 3.3 AC-1 | Test / inspection per AC | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §8 Story 3.3 AC-2 | Test / inspection per AC | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-36 | Local/OCI distribution | §3; P-01,P-22; D-05,D-06 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §6 IT-04 | Integration | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §6 IT-05 | Integration | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §6 IT-11 | Integration | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §6 IT-15 | Integration | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §6 E2E-03 | E2E | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §6 MV-02 | Manual | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §6 MV-03 | Manual | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §6 MV-05 | Manual | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 1.2 AC-1 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 1.2 AC-2 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 1.3 AC-1 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 1.3 AC-2 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 2.1 AC-2 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 2.3 AC-2 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 2.4 AC-1 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 3.3 AC-2 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-37 | Native beta strategies | §3; P-03,P-08,P-09,P-11,P-16; D-08,D-17,D-24 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §6 IT-12 | Integration | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §6 E2E-01 | E2E | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §6 E2E-02 | E2E | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §6 MV-07 | Manual | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §8 Story 2.1 AC-1 | Test / inspection per AC | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §8 Story 2.3 AC-2 | Test / inspection per AC | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §8 Story 2.4 AC-2 | Test / inspection per AC | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §8 Story 2.5 AC-2 | Test / inspection per AC | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-38 | Role swap | §3; P-03,P-08,P-11,P-15; D-08,D-17,D-24 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 IT-01 | Integration | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 IT-02 | Integration | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 IT-04 | Integration | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 IT-05 | Integration | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 IT-09 | Integration | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 IT-15 | Integration | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 E2E-03 | E2E | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 E2E-05 | E2E | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 MV-01 | Manual | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 MV-02 | Manual | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 MV-03 | Manual | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 MV-05 | Manual | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 MV-06 | Manual | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §6 MV-07 | Manual | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 1.2 AC-1 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 1.2 AC-2 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 1.3 AC-1 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 2.1 AC-1 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 2.1 AC-2 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 2.3 AC-1 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 2.4 AC-1 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 2.5 AC-1 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 3.1 AC-1 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 3.3 AC-2 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 4.1 AC-1 | Test / inspection per AC | Pending |
| R-39 | Capability gate | §3; P-02,P-07,P-09,P-10,P-16; D-17,D-19,D-26 | §8 Story 4.1 AC-2 | Test / inspection per AC | Pending |
