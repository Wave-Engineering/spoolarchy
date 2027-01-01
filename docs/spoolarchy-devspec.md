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
| R-21 | Optional | Where attributable supplied reference facts establish an otherwise missing usable property, the system shall use them only for that destination projection and never as a competing inventory authority, as a replacement for valid local data, or as a substitute for a known invalid or cleared source value. | [P-14]; D-02, D-22, D-31 |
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
| R-36 | Ubiquitous | The beta shall provide an installable Python application and OCI container with the same API and semantics, running one active service instance per managed deployment, without requiring a writable application-owned data directory. | [P-01, P-22]; D-05, D-06 |
| R-37 | Ubiquitous | The beta shall provide Bambu Cloud and HueForge strategies implementing the common interface with demonstrated native source CRUD and destination CRUD in an authorized test scope; unsupported operations shall fail explicitly, not silently succeed. Actual reverse-provider end-to-end verification is deferred. | [P-03, P-08, P-09, P-11, P-16]; D-08, D-17, D-24 |
| R-38 | Ubiquitous | The beta shall demonstrate a generic role reversal between compatible test strategies by changing only source designation and configuration, with identical engine and CRUD interface and without invented physical stock. | [P-03, P-08, P-11, P-15]; D-08, D-17, D-24 |
| R-39 | Unwanted | If provider access, completeness, native identity, managed scope or safe-write capability is not established for an applicable operation, then the beta shall disable that operation or hold writes with a diagnostic and shall not claim verified live beta readiness until the mandatory real-direction capabilities have been demonstrated. | [P-02, P-07, P-09, P-10, P-16]; D-17, D-19, D-26 |


## Draft checkpoint

Sections 1–3 drafted; sections 4–9 are in progress. Not approved or finalized.
