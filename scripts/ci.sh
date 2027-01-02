#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
make lint test verify-install
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    # Exercise the runner's installed browser against disposable loopback fixtures.
    SPOOLARCHY_BROWSER="$(command -v google-chrome)" \
        uv run --no-project --with playwright==1.51.0 python scripts/verify-browser.py
fi
