# Provider evidence

| Investigation | Scope | Status |
| --- | --- | --- |
| [Story 1.2 · #7](provider/bambu.md) | Bambu Cloud account binding, complete reads, native mutations | Interactive GET verified. Different offsets returned identical bodies exceeding the requested limit. No verified completeness, Strategy sign-in or CRUD. |
| [Story 1.3 · #9](provider/hueforge.md) | HueForge personal library, host integration, safe writes and reopen | Disposable file probes passed. Native reopen and writer safety blocked. |

Record sanitized findings and explicit limitations here. Only synthetic fixtures belong in the test tree. Real writes require separate operator authorization, a designated disposable scope and verified preconditions. Until evidence exists, no live provider capability is claimed.

## Registry gate

Story 2.1 accepts the intended account or library directory for offline validation only. Offline validation constructs no adapters. The serving registry exposes a disconnected cloud Strategy and diagnostic local reader. Both writers remain disabled. A successful configuration check proves neither account binding nor writer exclusion. The in-memory Strategy exists only in the test suite.

## Joint adapter trial · IT-15

Run `uv run --locked pytest -q tests/integration/test_provider_contract.py` on
Linux. The test injects a counted synthetic Bambu reader and opens a disposable
HueForge personal library. Both use the common Strategy interface in each role.
It checks scoped native IDs, explicit refusals for all three mutations, unchanged
fixture bytes and planner holds on incomplete observations. A second cloud
read exercises loss of completeness after an earlier successful observation.

In a separate offline trial, the diagnostic reader accounted for every row of
a historical personal library. The historical MakerWorld export lacked scope,
revision and termination evidence and exceeded the requested page size. The
planner held in both directions and the disposable file stayed byte-identical.
No live account, running HueForge instance or shared mount participated in that
trial. Native write and release criteria remain open in #14 and #16.
