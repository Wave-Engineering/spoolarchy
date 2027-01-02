#!/usr/bin/env bash
# Exercise the image against disposable, independent copies of the native fixture.
set -euo pipefail
cd "$(dirname "$0")/.."
image=spoolarchy:beta-test
temp=$(mktemp -d)
container=
cleanup() {
    if [[ -n "$container" ]]; then
        docker rm --force "$container" >/dev/null || echo "Failed to remove $container" >&2
    fi
    rm -rf -- "$temp"
}
trap cleanup EXIT
trap 'exit 1' INT TERM

# The host parent stays private. Only the individual read-only mounts are
# traversable by the image UID. No operator or provider credentials are used.
chmod 0700 "$temp"
for realm in source target; do
    cp -R tests/fixtures/hueforge "$temp/$realm"
    chmod -R a+rX "$temp/$realm"
done
python3 -I -c 'import secrets; print(secrets.token_urlsafe(32))' >"$temp/token"
port=$(python3 -I -c '
import socket
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    print(sock.getsockname()[1])')
cat >"$temp/spoolarchy.toml" <<CONFIG
sovereign_id = "source"
[server]
port = $port
[[realms]]
id = "source"
strategy = "hueforge"
[realms.settings]
filaments_dir = "/data/source"
[[realms]]
id = "target"
strategy = "hueforge"
[realms.settings]
filaments_dir = "/data/target"
CONFIG
chmod 0444 "$temp/token" "$temp/spoolarchy.toml"

container=$(docker run --detach --read-only --network host \
    --cap-drop ALL --security-opt no-new-privileges \
    --tmpfs /tmp:rw,noexec,nosuid,nodev,size=16m \
    --mount "type=bind,src=$temp/source,dst=/data/source,readonly" \
    --mount "type=bind,src=$temp/target,dst=/data/target,readonly" \
    --mount "type=bind,src=$temp/spoolarchy.toml,dst=/etc/spoolarchy/spoolarchy.toml,readonly" \
    --mount "type=bind,src=$temp/token,dst=/run/secrets/spoolarchy_api_token,readonly" \
    --env SPOOLARCHY_API_TOKEN_FILE=/run/secrets/spoolarchy_api_token \
    "$image")
docker exec "$container" python -I -c '
import os
assert os.getuid() == os.getgid() == 10001
assert os.statvfs("/").f_flag & os.ST_RDONLY
assert os.access("/tmp", os.W_OK)'
[[ $(docker inspect --format '{{range .Mounts}}{{if eq .Type "volume"}}volume{{end}}{{end}}' "$container") == "" ]]

digest=$(sha256sum src/spoolarchy/web/brand/manifest.json | cut -d' ' -f1)
docker exec -i "$container" python -I - "$digest" < scripts/verify-assets.py

# Restart the same container with the same mounts. Each pass must begin idle
# with no retained reconciliation report, then block the unverified source.
for phase in initial restart; do
    if [[ "$phase" == restart ]]; then
        docker start "$container" >/dev/null
    fi
    SPOOLARCHY_API_TOKEN_FILE="$temp/token" python3 -I scripts/verify-hf.py "http://127.0.0.1:$port"
    docker stop "$container" >/dev/null
done
docker logs "$container" >"$temp/logs" 2>&1
if grep -F -f "$temp/token" "$temp/logs" >/dev/null; then
    echo "Operator token found in container logs" >&2
    exit 1
fi
for realm in source target; do
    diff -qr tests/fixtures/hueforge "$temp/$realm"
done
echo "Verified $image with read-only root, non-root UID and unchanged source and target."
