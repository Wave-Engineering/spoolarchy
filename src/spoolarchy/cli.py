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
    args = parser.parse_args()
    try:
        registry.check(args.config)
    except (ValueError, OSError, RuntimeError, OverflowError):
        parser.error("invalid or unreadable configuration or reference data")
    print("Configuration valid. Provider access and write safety unverified.")
