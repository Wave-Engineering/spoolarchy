# Development prerequisites

Use Linux with Python 3.12, uv 0.13.15, Bash and GNU Make. The package declares Python 3.12 or newer. CI exercises Python 3.12 on Ubuntu 24.04. A fresh build needs access to PyPI and space for a checkout, virtual environments, build products and a temporary installation. No account, library files or provider credentials are required.

Run `make setup` to sync the locked environment. Run `make lint` for Ruff formatting, lint and strict mypy, and `make test` for pytest, JUnit and coverage XML. `make build` checks the lock and builds the source distribution and wheel. `make verify-install` builds and verifies an isolated installation outside the checkout. Move any previous versions out of dist/ first. `make ci` runs the complete sequence through scripts/ci.sh.

## Dependencies and licensing

The CLI uses the standard library. The approved runtime includes FastAPI and Pydantic (MIT) for HTTP and validation, HTTPX and Uvicorn (BSD-3-Clause) for provider requests and serving. The pinned uv backend builds the distribution. Ruff, mypy, pytest, pytest-asyncio and pytest-cov are development tools only.

The initial Linux metadata review also found Apache-2.0, BSD, MIT, PSF and MPL-2.0 notices in the resolved dependency set, including MPL-2.0 for certifi and the development dependency pathspec. The application wheel declares dependencies separately. Review locked version changes, platform-specific dependencies and required notices again before distributing a container. The project license covers project code. Check permissions separately before adding fonts, brand assets or external data.
