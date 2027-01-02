# Deployment verification · MV-06

## Offline checks

Run from the repository root in Bash on a Linux Docker host with uv installed. The image reference below is a parser fixture. These checks require no Swarm deployment, registry push or cloud credentials.

```bash
make lint test check-config
make build verify-install
make image verify-container
SPOOLARCHY_IMAGE="registry.example.invalid/wave/spoolarchy@sha256:$(printf 'a%.0s' {1..64})" \
  docker stack config --compose-file examples/swarm-stack.yml >/dev/null
```

Record the candidate commit, wheel digest, local image ID, Docker version and pass/fail for each command. Compare the installed wheel and container against the same disposable inputs. Check health, rejection of missing credentials, authenticated settings and local inventory diagnostics. Check that the UI loads from the same origin with no external requests. Record missing approved assets or notices as an open gate. Keep credentials, provider responses and personal files out of evidence.

The [example config](../../examples/spoolarchy.toml) resolves [synthetic TD facts](../../examples/td-facts.json) beside the TOML. Its account and product identifiers are placeholders, all automatic triggers are off, and the facts provide no measured TD data. A successful parse establishes neither provider authorization nor safe writes.

## Inspect the Swarm candidate

Before any separately authorized trial of the [stack](../../examples/swarm-stack.yml), verify the following conditions.

- Supply an approved image digest in `SPOOLARCHY_IMAGE`. Select exactly one trusted Linux node with the label `spoolarchy=true` and a free loopback port 8080. Host networking shares that node's network namespace. Check that the service has one replica, stop-first updates and rollbacks, and zero published ports.
- Provide the external Swarm secret `spoolarchy_api_token` from an operator-managed high-entropy bearer value. Keep provider credentials separate. Confirm the secret mounts at `/run/secrets/spoolarchy_api_token` with mode 0400 for UID 10001. Rotate with a new external secret name and the same target path. Version changed Swarm configs under new names while retaining both target paths. Retain prior resources until rollback is ruled out.
- Verify UID and GID 10001, read-only root, small temporary filesystem at `/tmp`, read-only TOML and facts under `/etc/spoolarchy`, and no application data volume. Prepare a fresh copy of `tests/fixtures/hueforge/` at `/srv/spoolarchy/Filaments` on the selected node. Only this disposable directory is bind-mounted read/write at `/data/Filaments`. Check ownership, traversal permissions and mount identity before use. Do not substitute a home directory or live library.
- Keep access on the node's loopback interface. Remote exposure requires a separately reviewed trusted TLS reverse proxy. The current API validates loopback Host and Origin and rejects forwarded headers. This example provides no remote browser ingress. Do not publish the HTTP port or disable these checks.

## Verify a disposable trial

On the selected node, confirm a single task runs and use the following local probes in Bash. Supply the operator token at the prompt. Expect health success, HTTP 401, then redacted settings with `cloud` as Sovereign and `local` as Vassal.

```bash
set +x
base=http://127.0.0.1:8080
curl --noproxy '*' -fsS "$base/healthz"
curl --noproxy '*' -sS -o /dev/null -w '%{http_code}\n' "$base/api/v1/settings"
read -rs -p 'Operator token > ' operator
printf 'Authorization: Bearer %s\n' "$operator" | curl --noproxy '*' -fsS -H @- "$base/api/v1/settings"
unset operator
```

Compare fixture contents before and after the trial. Native writes remain disabled. A singleton and stop-first scheduling cannot fence a second writer during a partition. For CephFS, require independent evidence on an isolated path on the intended mount that exclusive access, conflict detection, atomic replacement, durability and recovery work across clients and failures. Keep HueForge closed and exclude all other writers during such tests. Hold writes whenever any guarantee is uncertain.

After the trial, remove only the disposable stack, wait for its tasks to exit, then retire trial-only external resources and fixture copies. Record remaining gates separately, including native CRUD, deployment-specific storage safety and any asset mismatches. Stack parsing alone cannot establish any of those outcomes.
