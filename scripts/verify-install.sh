#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
shopt -s nullglob
wheels=("$PWD"/dist/*.whl)
sdists=(dist/*.tar.gz)
if (( ${#wheels[@]} != 1 || ${#sdists[@]} != 1 )); then
    echo "Expected one wheel and one sdist. Check dist/ for stale builds." >&2
    exit 1
fi

smoke="$PWD/scripts/verify-api.py"
manifest="$PWD/src/spoolarchy/web/brand/manifest.json"
assets="$PWD/scripts/verify-assets.py"
digest=$(python3 -I -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$manifest")
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
uv export --locked --no-dev --no-emit-project --output-file "$temp/runtime.txt" >/dev/null
uv venv "$temp/venv"
python="$temp/venv/bin/python"
uv pip install --python "$python" --require-hashes -r "$temp/runtime.txt"
uv pip install --python "$python" --no-deps "${wheels[0]}"
uv pip check --python "$python"
(
    cd "$temp"
    unset PYTHONPATH
    "$python" -I -c 'import spoolarchy, fastapi, httpx, pydantic, uvicorn'
    expected=$("$python" -I -c 'from importlib.metadata import version; print(version("spoolarchy"))')
    actual=$(venv/bin/spoolarchy --version)
    "$python" -I -c 'from importlib.resources import files; assert all(files("spoolarchy").joinpath(p).read_bytes() for p in ("api/app.py", "api/routes.py", "web/index.html", "web/style.css", "web/app.js"))'
    "$python" -I "$assets" "$digest"
    # Test-only Strategies must never be installed in the runtime package.
    "$python" -I -c 'from importlib.metadata import files; assert all(p.name != "fake_strategy.py" for p in files("spoolarchy"))'
    [[ "$actual" == "spoolarchy $expected" ]]
    "$python" -I "$smoke"
    echo "Verified installed wheel: $actual"
)
