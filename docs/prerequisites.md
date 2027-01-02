# Prerequisites

## Local operator trial

Use a trusted Linux host, Python 3.12, uv 0.13.15 and Bash. The package
declares Python 3.12 or newer. CI targets Ubuntu 24.04 and Python 3.12. The
[operator guide](operator-guide.md) uses curl 7.82+ for JSON requests and a
browser with JavaScript modules for the optional console. Allow an unused
loopback port, a private temporary directory and one foreground worker.
Restrict access to the process environment and any externally supplied secret
file. A bearer token grants full operator authority.

A diagnostic trial uses synthetic data only. It needs no cloud account,
printer, HueForge installation, private kit or shared filesystem. The service
accepts loopback traffic only. Keep it off public networks. Remote exposure
requires a separately verified TLS and trusted forwarding design.

## Building and testing

From a clean checkout with GNU Make, allow space for build products, the
virtual environment, reports and a second temporary installation. A cold
build needs PyPI access and a Python interpreter or permission to fetch one.
Move unrelated archives out of `dist/` before building. The installation
check requires exactly one wheel and one source distribution.

| Command | Checks |
| --- | --- |
| `make setup` | Sync the locked development environment |
| `make lint test` | Ruff format and lint, strict mypy, pytest, JUnit and coverage XML under `reports/` |
| `make check-config` | Validate the synthetic TOML and reference file offline |
| `make build` | Check the lock, build the wheel and source archive |
| `make verify-install` | Build and test an isolated installation outside the checkout |
| `make image` | Build the local `spoolarchy:beta-test` image |
| `make verify-container` | Build and exercise the container against disposable mounts |

Use `make ci` for the repository pipeline. For the separate browser trial,
install Chrome or Chromium and follow [MV-04](verification/manual-procedures.md#mv-04--console-and-run-reports).
Playwright runs in its own environment. For OCI verification, use a trusted
Docker daemon capable of Linux containers, a Docker CLI with
`docker stack config`, access to the base image and dependency sources, and disposable
bind mounts readable by UID/GID 10001. Docker access is privileged.
Follow [deployment verification](verification/deployment.md) before testing
any mount. No registry push or running Swarm is required to parse the stack.

## Native evidence required for beta

- **Bambu Cloud.** Obtain explicit authorization for a controlled test account
  or identified disposable records, verified account identity, supported
  session establishment and expiry, coherent complete reads and conditional
  single-record writes. Interactive Google sign-in alone does not establish
  these capabilities. See [Bambu evidence](provider/bambu.md).
- **HueForge.** Use 0.9.4.5 in an isolated profile, a disposable native library
  and a verified ownership and reload contract. File replacement requires
  enforceable exclusion across clients, stable resolved paths, appropriate
  permissions and ACLs, same-filesystem atomic replacement and demonstrated
  file and directory durability. Repeat exclusion, interference and recovery
  checks on the actual mount, including CephFS if used. A local advisory lock
  alone is insufficient. See [HueForge evidence](provider/hueforge.md).
- **Distribution.** The approved versioned web export, public redistribution
  permission, manifests, fonts and notices are pending. See [web identity
  verification](ui-brand.md). A successful system-style trial leaves that
  requirement open.

## Dependencies and licensing

Runtime dependencies include FastAPI and Pydantic (MIT), HTTPX and Uvicorn
(BSD-3-Clause). The pinned uv backend builds the package. Ruff, mypy, pytest,
pytest-asyncio and pytest-cov are development dependencies.

The initial Linux metadata review found Apache-2.0, BSD, MIT, PSF and
MPL-2.0 notices, including MPL-2.0 for certifi and the development dependency
pathspec. The wheel declares dependencies separately. Review locked changes,
platform-specific dependencies, base image licenses and required notices
before distribution. Check font, brand asset and external data permissions
separately from the application license.
