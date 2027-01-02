# Web identity verification

**Blocked for branded delivery (R-40).** The public console identifies its
current system presentation as pending. It contains no private kit content,
copied palette, brand marks, custom fonts or remote dependencies. The working
console can exercise REST operations independently of the visual review.

## Export handoff

Obtain permission covering each artifact and the public repository. Have the
kit owner generate a minimal web export at a reviewed revision. Include
`web/brand/tokens.css`, a nonempty `web/brand/NOTICE` with all font licenses and
only approved `web/fonts/` files referenced relative to that stylesheet.
Never edit generated CSS to resolve a discrepancy.

Provide a UTF-8 `web/brand/manifest.json` with nonempty strings for
`version`, `generator_revision`, `recipe` and `redistribution`. Map each exported
file except the manifest itself to its SHA-256 hex digest in `sha256`, using
paths relative to `web/`. Review provenance and permission independently,
then pin the manifest digest in the integrity test. The development test
asserts absence of unauthorized material. Run the stricter candidate check
separately with `uv run --locked python -m tests.unit.test_brand_assets`.
It intentionally fails until a reviewed pin and matching files exist.

In the same change wire allowlisted same-origin routes for CSS and fonts,
apply the verified token roles, and verify wheel and image contents. Remove
the pending disclosure only after verifying loaded font faces, actual
computed styles, responsive keyboard focus, 4.5:1 body text contrast and
3:1 large text and relevant UI contrast in each state. Retain sanitized
screenshots and network traces for the reviewed artifact. A matching digest
alone does not establish permission or accessibility.
