# Manual verification

Record candidate commit, artifact digests, environment, observed results and
limitations. Use synthetic fixtures or authorized disposable scopes. Remove
tokens, paths, account identifiers and personal records from evidence.

## REST read models

1. Start a clean wheel as in the operator guide. Check health and unauthorized
   settings before supplying the token. Compare RM-01 with role, readiness and
   trigger configuration. Verify account and filesystem details are absent.
2. Observe RM-02 and RM-03. Verify exact native ID strings, explicit knowledge
   and availability on a complete fixture. Disconnect and check for a refusal
   with no revision. An empty success cannot replace unavailable evidence.
3. Trigger a run and query RM-04 through completion. Inspect counts, target
   holds and reasons. Verify comparisons stay historical. Restart and verify
   there is no remembered report or provider session.
4. On a disposable writable fixture exercise each operator-guide edit. Compare
   RM-05 and fresh native state. Reuse a prior revision and verify conflict
   with no dispatch. Attempt settings and direct Vassal writes and confirm
   refusal. Inspect logs for secret or body leakage. Stop and discard fixtures.

## Browser trial (E2E-04 and part of MV-04)

From a checkout after `make setup`, use a Python environment with Playwright
and Chromium on PATH to run `python scripts/verify-browser.py`. Only synthetic
stores are attached to this ephemeral server. Inspect the captures under
`reports/browser/` locally. Repeat with keyboard alone at desktop and narrow
widths. Check accessible names, focus visibility and return from dialogs,
status announcements, reduced motion, long ID fidelity, stale conflict
handling and that sign-out clears inventory. Verify authorized requests stay
on origin. Repeat read-only checks on installed artifacts. Complete the
[brand review](../ui-brand.md) separately before accepting R-40.
