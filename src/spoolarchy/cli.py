"""Command-line entry point."""

import argparse
from importlib.metadata import version
from pathlib import Path

from .registry import BUILTINS, Registry


def main(*, registry: Registry = BUILTINS) -> None:
    parser = argparse.ArgumentParser(prog="spoolarchy")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('spoolarchy')}")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check-config", help="Validate configuration without connecting")
    check.add_argument("--config", type=Path, required=True)
    serve = commands.add_parser("serve", help="Start the operator API")
    serve.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    try:
        config = registry.check(args.config)
    except (ValueError, OSError, RuntimeError, OverflowError):
        parser.error("invalid or unreadable configuration or reference data")
    if args.command == "check-config":
        print("Configuration valid. Provider access and write safety unverified.")
        return

    import uvicorn

    from .api.app import create_app
    from .api.auth import load_token

    try:
        app = create_app(config, load_token(), None if registry is BUILTINS else registry)
    except (ValueError, OSError):
        parser.error("serve requires a loopback listener and one valid operator token source")
    uvicorn.run(
        app,
        host="127.0.0.1" if config.server.host == "localhost" else config.server.host,
        port=config.server.port,
        workers=1,
        proxy_headers=False,
        access_log=False,
        server_header=False,
    )
