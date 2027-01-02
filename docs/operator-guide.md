# Running the operator API

This build is for diagnostics. The Bambu factory has no authorized production
reader. HueForge can inspect a disposable library but cannot attest ownership
and completeness. Both refuse writes. Synthetic success cases run only in tests.

## Install and prepare a disposable trial

Start at the checkout root with the [prerequisites](prerequisites.md). The
following Bash commands install the wheel in a new temporary environment.
Use an empty `dist/` or a clean checkout. Keep this shell for shutdown.

```bash
make verify-install && make check-config
trial=$(mktemp -d /tmp/spoolarchy.XXXXXXXXXX) || exit 1
uv venv --python 3.12 "$trial/venv"
uv export --locked --no-dev --no-emit-project --output-file "$trial/runtime.txt" >/dev/null
uv pip install --python "$trial/venv/bin/python" --require-hashes -r "$trial/runtime.txt"
uv pip install --python "$trial/venv/bin/python" --no-deps dist/*.whl
uv pip check --python "$trial/venv/bin/python"
cp -R tests/fixtures/hueforge "$trial/Filaments"
cp examples/td-facts.json "$trial/"
sed "s|/data/Filaments|$trial/Filaments|g" examples/spoolarchy.toml > "$trial/spoolarchy.toml"
cd "$trial" || exit 1
unset PYTHONPATH
source venv/bin/activate
spoolarchy --version
spoolarchy check-config --config ./spoolarchy.toml
```

Stop on any error. Configuration validation checks schemas and references
offline. It cannot verify credentials, account ownership or filesystem safety.
See [deployment verification](verification/deployment.md) for the container
trial and cleanup. The example Swarm stack shares the host network and
listens only on host loopback. Stop any existing listener on that port first.

## Configuration and scope

The service reads one TOML file at startup. Stop and restart to change it.
Use [the sample](../examples/spoolarchy.toml) only with disposable data.

- `sovereign_id` selects one of the unique Realm IDs. Every other Realm is a
  Vassal. A role change uses the same Strategy and settings. The
  [role-switch test](verification/manual-procedures.md#mv-07--role-switch)
  uses fixtures. Live HueForge → Bambu remains unverified.
- `cloud` scopes physical units to the expected Bambu account. A preset ID,
  name, color or AMS slot cannot identify a unit. The production Strategy has
  no authorized reader or writer. Browser Google SSO and saved MakerWorld
  responses cannot establish a complete, stable account inventory. Do not
  copy cookies or enter Google credentials.
- `local` points to an absolute, disjoint HueForge Filaments directory.
  Only `personal_library.json` is a candidate managed scope. Leave vendor
  catalogs, unowned records and other settings alone. A successful file check
  can still yield an incomplete inventory. Every write remains disabled,
  including on a shared mount.
- Reference files resolve relative to the TOML. The example TD facts are
  synthetic. Only use attributable product-specific facts. Keep aliases
  explicit and unambiguous. A reference supplies knowledge, never membership.
  Without a usable required TD, adding that product to HueForge is blocked.
- Leave automatic triggers off during diagnosis. When enabled, `startup`
  requests one run on first Sovereign readiness, `on_source_change` follows a
  confirmed operator mutation, and `periodic` runs at the configured interval
  (minimum 30 seconds). External edits need a fresh read. One process owns
  admission. Avoid overlapping instances and competing writers.

### Before enabling any future writes

A complete authoritative inventory can cause automatic removal of surplus
managed Vassal entries. A retained record keeps valid local knowledge where
the Sovereign has no value, even a plausible but inaccurate local TD. An
authoritative value overrides a local one. Inspect the native baseline first.
If you need a clean baseline, back up and reset an isolated profile using the
native application yourself. Spoolarchy has no purge, trust or repair switch.
Treat incomplete reads, ambiguous matches, concurrent changes and unproven
write safety as reasons to stop. See the [Bambu](provider/bambu.md) and
[HueForge](provider/hueforge.md) evidence before any native trial.

## Local session

Use Python 3.12 and the installed wheel. Set exactly one of
`SPOOLARCHY_API_TOKEN_FILE` (an externally managed ASCII secret, one optional
trailing newline) or `SPOOLARCHY_API_TOKEN`. Generate a different random secret
for each session, e.g. 32 bytes encoded as hex. This token grants full operator
access. Keep it separate from all provider credentials. Restart to rotate.
Never put credentials in TOML, URLs, command arguments, shell history or logs.

Run in Bash with tracing disabled. For a temporary session, supply the same
operator token through a hidden prompt in each terminal.

```bash
set +x
read -rs -p 'Operator token: ' operator && echo
SPOOLARCHY_API_TOKEN="$operator" spoolarchy serve --config ./spoolarchy.toml
unset operator
```

Use the configured loopback hostname and port exactly. A non-loopback bind,
forwarded headers, query strings and cross-origin requests are refused.
Liveness indicates a running process only. A blocked run is expected on the
production profile.

```bash
set +x
read -rs -p 'Operator token: ' operator && echo
origin=http://127.0.0.1:8080
curl --noproxy '*' -fsS "$origin/healthz"
api() {
    printf 'Authorization: Bearer %s\n' "$operator" |
        curl --noproxy '*' -sS --fail-with-body -H @- "$origin/api/v1/$1" "${@:2}"
}
api openapi.json
api settings
api realms
api sovereign/inventory -i
api realms/local/inventory -i
api realms/local/connect -X POST
api reconciliations -X POST
api reconciliations/current
# Repeat the last call through completion, then run unset operator.
```

In this trial expect a healthy listener and HTTP 200 for settings and Realms.
Both inventory calls should return 503 without an `Inventory-Revision`. curl
reports these expected failures with exit code 22. Use an interactive shell
without `errexit` for these probes. Substitute your Realm ID for `local`.
Connect rechecks access. This build has no interactive provider
credential flow. A trigger returns
202 for admission or coalescing. Read current/latest to determine the result.
Poll `api reconciliations/current` until `current` is null and `pending` is
false. Inspect `latest` for source validation, reasons, per-Vassal planned
actions, outcomes, verification and omissions. Multiple requests while busy
share one pending follow-up. A historical comparison is stale or unknown.
No durable run history exists. Reobserve native state after interruption.

## Conditional Sovereign edits

Use only a writable, authorized disposable test realm for these examples.
Define the shell function above and retain the prompted token until finished.
Fetch the Sovereign again before **each** mutation and copy the exact returned
Inventory-Revision value into `revision`. Copy `locator` from the selected row.
Native IDs are display strings, even when they look numeric. The locator is a
separate URL-safe handle. Request bodies are limited to 256 KiB.

```bash
api sovereign/inventory -i
api sovereign/inventory -H "If-Inventory-Revision: $revision" \
    --json '{"key":"sku:trial","fields":{"td":{"kind":"known","value":2}}}'
# Re-read, select the new row and set fresh revision and locator.
api "sovereign/inventory/$locator" -X PATCH -H "If-Inventory-Revision: $revision" \
    --json '{"fields":{"td":{"kind":"cleared"}}}'
# Re-read, verify the disposable row and set fresh revision and locator.
api "sovereign/inventory/$locator" -X DELETE -H "If-Inventory-Revision: $revision"
```

These payloads illustrate product-level fixture operations. Use the
advertised granularity, supported fields and required properties for each
Strategy. A whole-scope revision can change after an unrelated edit.
An omitted property remains untouched. Explicit clear is allowed only when
advertised. Missing revision returns 428. On 409 refresh and review. A 401
means the operator token failed. A 403 can indicate unsupported authority,
404 an unknown scoped locator, and 422 an invalid intent. Inspect `outcome`
even on 502. A 503 can mean provider access or observation
is incomplete. A 504 or lost response leaves the effect uncertain. Inspect
native state before deciding what to do. Never retry a mutation automatically.

## Local web client

Open the configured loopback address in your browser (default
`http://127.0.0.1:8080/`). The page, `/app.js` and `/style.css` are public
package resources. The browser loads them from the same origin. They contain
no configuration or session credentials. Enter the operator token in the
page. Reloading requires entering it again.

The client uses the same authenticated REST operations as the examples above.
Use the native inventory ID to find a record within its Realm. Only the
Sovereign offers editing controls when its Strategy supports the operation.
Settings and Vassals are read-only. A missing or incomplete observation cannot
establish that a Realm is empty. The current UI uses provisional styling while
the versioned Oak and Wave export awaits approval.

## Shutdown

Sign out, stop the foreground server with Ctrl+C and wait for exit. Clear
the operator variable in every shell. In the original trial shell, verify
the temporary path and discard only the generated copy and its environment.

```bash
unset operator SPOOLARCHY_API_TOKEN
deactivate
cd - >/dev/null || exit 1
if [[ $trial == /tmp/spoolarchy.?????????? && -d $trial/venv ]]; then
    rm -r -- "$trial"
fi
unset trial
```
