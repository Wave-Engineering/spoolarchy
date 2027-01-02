#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
make lint test verify-install
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    # Exercise the runner's installed browser against disposable loopback fixtures.
    SPOOLARCHY_BROWSER="$(command -v google-chrome)" \
        uv run --no-project --with playwright==1.51.0 python scripts/verify-browser.py

    make check-config
    make -o verify-install verify-container
    docker version --format "{{.Server.Version}}"
    docker image inspect --format "{{.Id}}" spoolarchy:beta-test
    SPOOLARCHY_IMAGE="registry.example.invalid/wave/spoolarchy@sha256:$(printf 'a%.0s' {1..64})" \
        docker stack config --compose-file examples/swarm-stack.yml >/dev/null
    echo "Swarm syntax verified"
    sha256sum dist/*.whl dist/*.tar.gz | tee reports/SHA256SUMS
fi
