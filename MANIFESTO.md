# The Manifesto of the Spoolarchy

> “Subjugate the spool-etariat!”
>
> “I am the (inventory) State.”
>
> “Off with their tool heads!”
>
> “Let slicing be done, tho the job faileth”
>
> “I have to be queried to be believed”
>
> “Let them keep their TD values. Let them not harbor fugitive spools.”

*Long live the Spoolarchy.*

Spoolarchy exists because an inventory should be defined once and made available everywhere. Its purpose is not to reinvent inventory management, but to distribute one authoritative inventory to the systems that depend on it.

The following axioms govern its design. When a feature, implementation, or convenience conflicts with an axiom, the axiom takes precedence. Architectural exceptions require an explicit amendment to this manifesto, not a quiet compromise in the code.

## The Axioms

- **I. The Source of Truth is the first and final authority. Knowledge flows in one direction.**

  Exactly one configured Realm, the Sovereign, holds authority over the inventory; the remaining Realms are its Vassals. User-initiated mutations are directed to it; all Vassals conform to its inventory. There shall be no competing authorities, bidirectional synchronization, conflict negotiation, or merger of independently asserted ownership. This eliminates an entire class of consistency problems rather than attempting to solve them.

- **II. It is the job of the Spoolarchy to dictate, not record.**

  Spoolarchy maintains no persistent inventory database, shadow inventory, or reconciliation ledger. It reads the Sovereign and Vassals, determines the required changes, and applies them. Configuration, externally supplied reference data, and the realms' own persistent storage are not exceptions to this rule: they are inputs and outputs, not a private state store. Losing or replacing the proxy must never mean losing the inventory.

- **III. All Realms are equal; one is Sovereign.**

  Authority is assigned by configuration, not by implementation. Every Strategy implements the same inventory operations, within the limits of its native data model. Strategies know how to interact with their realms, not how much authority those realms possess. Changing the source of truth is a configuration change, not a code change.

- **IV. Authority is absolute; its jurisdiction is not.**

  Within the configured inventory scope, the Sovereign determines membership. Spoolarchy creates missing eligible entries, corrects differing authoritative properties, and removes entries proven to be surplus. Independent local knowledge confers no right to continued membership. The proxy must leave unrelated settings, vendor reference catalogs, printer profiles, and data outside that scope untouched. Absolute authority over a narrowly defined domain is preferable to ambiguous authority over everything.

- **V. Truth may be translated, but never invented.**

  Realms express inventory differently. Spoolarchy may normalize, aggregate, or project authoritative inventory into a vassal's native representation, and enrich it with attributable reference data. It must never manufacture missing facts or treat an approximation as authoritative. If a strategy cannot construct a valid, adequately populated record, it must report the omission rather than publish misleading data. Useful interoperability depends on preserving meaning, not merely transferring bytes.

- **VI. The absence of a decree is not a prohibition.**

  For entries that remain in a Vassal’s managed inventory, the Sovereign’s known property values and explicit instructions to clear a property take precedence. Where the Sovereign has no corresponding knowledge, Spoolarchy preserves structurally valid local values within the Realm’s native constraints. Such knowledge stays in that Realm and never propagates to the Sovereign or other Vassals. An unknown property gives no instruction to erase it. Preserving a property does not require retaining an entry whose membership has ended.

- **VII. Silence is not a decree.**

  A failed request, expired credential, malformed response, or incomplete inventory is not proof that the source is empty. Destructive reconciliation requires a valid, complete authoritative snapshot. A genuinely empty inventory, however, is authoritative. When the truth cannot be established, the proxy must preserve the last known vassal state rather than act upon uncertainty.

- **VIII. A decree repeated shall change nothing.**

  Reconciliation is deterministic and idempotent for equivalent inputs. Repeating it against a conforming vassal produces no mutations. If a reconciliation is interrupted, the next run obtains current state and converges without depending on a private history of previous attempts. Reliability comes from the reconciliation model, not a growing collection of recovery mechanisms.

- **IX. The law is written, not negotiated.**

  Declarative startup configuration defines the Sovereign, Realms, Strategies, and operating policy. It is not mutable through the management API or web interface. Configuration changes are deliberate and reviewable. The running service applies its configured policy; it does not invent new policy in response to unexpected conditions.

- **X. The palace has one public door.**

  The REST API is the application's public operational contract. The web interface, scripts, and agents use the same operations, validation, and authorization rules. No client receives privileged behavior simply because it is bundled with the application. A headless deployment is a complete deployment.

- **XI. Secrets are entrusted, not possessed.**

  Spoolarchy uses credentials to act on the user's behalf, not as inventory or application data. Interactive credentials remain in memory; any lasting secret management is an explicit responsibility of the operator, outside the application. Credentials must not be written to logs, exports, or configuration responses. Convenience is not justification for accumulating secrets.

- **XII. The Spoolarchy rules inventory, not the world.**

  Spoolarchy is an inventory proxy, not a slicer, printer controller, print historian, purchasing system, or replacement inventory manager. New realms extend its reach without expanding its fundamental responsibilities. Features that belong to an existing realm should remain there.

- **XIII. The direction of a request is not the direction of authority.**

  Where an authorized mechanism exists, a Vassal may request the application of sovereign knowledge without acquiring the right to determine it. Who initiates reconciliation is independent of who possesses authority and where knowledge flows. Whether a reconciliation is initiated by an operator, a schedule, the Sovereign or a Vassal, the same jurisdiction, translation, preservation and safety rules apply. A request confers no privilege to assert inventory truth, circumvent authorization, or negotiate the decree. This permits different integration mechanisms without creating competing authorities. [Corollary to IV, V and VI; grounded in I.]

## The Promise

**Define once. Propagate everywhere.**

One authoritative inventory. Interchangeable strategies. No competing truth. No hidden state.

The Spoolarchy does not seek to know more than its subjects, only to ensure that they agree with the truth.
