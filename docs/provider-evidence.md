# Provider evidence

| Investigation | Scope | Status |
| --- | --- | --- |
| [Story 1.2 · #7](provider/bambu.md) | Bambu Cloud account binding, complete reads, native mutations | Interactive GET verified. Different offsets returned identical bodies exceeding the requested limit. No verified completeness, Strategy sign-in or CRUD. |
| [Story 1.3 · #9](provider/hueforge.md) | HueForge personal library, host integration, safe writes and reopen | Disposable file probes passed. Native reopen and writer safety blocked. |

Record sanitized findings and explicit limitations here. Only synthetic fixtures belong in the test tree. Real writes require separate operator authorization, a designated disposable scope and verified preconditions. Until evidence exists, no live provider capability is claimed.

## Registry gate

Story 2.1 accepts the intended account or library directory for offline validation only. Both native factories remain disabled. A successful configuration check proves neither account binding nor writer exclusion. The in-memory Strategy exists only in the test suite.
