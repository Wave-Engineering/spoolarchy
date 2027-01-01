"""Command-line entry point."""

import argparse
from importlib.metadata import version
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(prog="spoolarchy")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('spoolarchy')}")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check-config", help="Reserved for configuration validation")
    check.add_argument("--config", type=Path, required=True)
    parser.parse_args()
    parser.error("configuration validation is not implemented yet")
