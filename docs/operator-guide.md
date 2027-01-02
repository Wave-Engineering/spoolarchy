# Running the operator API

This build is for diagnostics. The Bambu factory has no authorized production
reader. HueForge can inspect a disposable library but cannot attest ownership
and completeness. Both refuse writes. Synthetic success cases run only in tests.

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
read -rs -p 'Operator token: ' SPOOLARCHY_API_TOKEN && echo
export SPOOLARCHY_API_TOKEN
spoolarchy check-config --config ./spoolarchy.toml
spoolarchy serve --config ./spoolarchy.toml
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
unset operator
```

Substitute your realm ID for `local`. Connect rechecks access. No supported
interactive provider credential flow exists in this build. A trigger returns
202 for admission or coalescing. Read current/latest to determine the result.
A historical comparison is stale or unknown. No durable run history exists.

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

An omitted property remains untouched. Explicit clear is allowed only when
advertised. Missing revision returns 428. On 409 refresh and review. A 401
means the operator token failed. A 503 can mean provider access or observation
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
