# Oak & Wave web identity

Spoolarchy ships export **2027-01-02.1**. The project owner authorized public
redistribution of the generated stylesheet on January 2, 2027. The three
unmodified local fonts are separately licensed under SIL OFL 1.1. Their
copyright statements and license texts travel in the
[notice](../src/spoolarchy/web/brand/NOTICE). No source kit, logo, private
build dependency or remote font service is required.

The [manifest](../src/spoolarchy/web/brand/manifest.json) identifies the
generator revision, recipe and SHA-256 digests relative to the web root.
The service exposes the generated stylesheet and exactly the referenced
WOFF2 files alongside the shell. The notice and manifest are package
resources. Inspect them from an installed distribution or the repository.

## Review an update

1. Confirm public redistribution rights for the new export. Regenerate in
   the authorized source checkout. Keep generated CSS unchanged and compare
   every font's embedded metadata with its notice. Review the exact file list.
2. Recompute the manifest and independently review its digest before changing
   the [approved pin](../tests/unit/test_brand_assets.py). Run
   `uv run --locked python -m tests.unit.test_brand_assets`. Unlisted assets,
   missing licenses, changed bytes and mismatched font paths fail verification.
3. Run `make ci`. The isolated wheel and CI image compare their installed
   manifests to the checkout and hash each packaged asset. Their HTTP checks
   compare delivered bytes to the same source files across restart.
4. Review the [Chromium trial](../scripts/verify-browser.py) and retained
   screenshots in the verification artifact. It checks actual loaded Outfit
   headings, Plus Jakarta Sans body text and JetBrains Mono IDs, computed
   colors, spacing, signature accent, accessible names, keyboard focus and
   local requests. Text samples require 4.5:1 and controls and focus require
   3:1. The gradient is a decorative rule with no overlaid text.
5. Follow [MV-04](verification/manual-procedures.md) for manual review.
   Sampled contrast and keyboard automation cannot establish full accessibility.
