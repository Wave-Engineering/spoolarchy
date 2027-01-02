"""Compare two private MakerWorld response bodies. Never authorize a mutation."""

import argparse
import json
import os
import stat
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, NoReturn

from spoolarchy.strategies.bambu_cloud import Spool

MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 10_000
OPTIONAL = {
    "createdAt": (int,),
    "updatedAt": (int,),
    "colorType": (int,),
    "trayIdName": (str,),
    "category": (str,),
    "createType": (str,),
    "RFID": (str,),
    "note": (str,),
    "devId": (str,),
    "amsSn": (str,),
    "slotId": (str,),
    "isSupport": (bool,),
    "inPrinter": (bool,),
    "displayName": (str, type(None)),
    "deviceName": (str, type(None)),
    "amsId": (int, type(None)),
    "amsType": (int, type(None)),
}
KNOWN = (set(Spool.model_fields) | set(OPTIONAL)) - {"id"}
type Row = dict[str, Any]


def reject(_: str) -> NoReturn:
    raise ValueError


def unique(items: list[tuple[str, Any]]) -> Row:
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError
    return obj


def read(path: Path) -> dict[int, Row]:
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_BYTES:
        raise ValueError
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
        after = os.fstat(stream.fileno())
    if (
        not os.path.samestat(before, after)
        or len(raw) != before.st_size
        or before.st_ctime_ns != after.st_ctime_ns
        or before.st_mtime_ns != after.st_mtime_ns
    ):
        raise ValueError
    data = json.loads(
        raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject, parse_float=Decimal
    )
    if not isinstance(data, dict) or set(data) != {"hits"}:
        raise ValueError
    hits = data["hits"]
    if not isinstance(hits, list) or len(hits) > MAX_ROWS:
        raise ValueError
    rows: dict[int, Row] = {}
    for row in hits:
        spool = Spool.model_validate(row)
        if spool.id in rows or any(
            type(row[k]) not in types for k, types in OPTIONAL.items() if k in row
        ):
            raise ValueError
        rows[spool.id] = row
    return rows


def same(left: Any, right: Any) -> bool:
    # Python compares True and 1 as equal, even inside lists and dictionaries.
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same(v, right[k]) for k, v in left.items())
    if isinstance(left, list):
        return len(left) == len(right) and all(
            same(a, b) for a, b in zip(left, right, strict=True)
        )
    return bool(left == right)


def compare(before: dict[int, Row], after: dict[int, Row], args: argparse.Namespace) -> Row:
    events: list[Row] = []
    delta: list[tuple[str, int, set[str]]] = []
    for index, key in enumerate(sorted(before.keys() | after.keys()), 1):
        old, new = before.get(key, {}), after.get(key, {})
        fields = {
            k
            for k in old.keys() | new.keys()
            if k not in old or k not in new or not same(old[k], new[k])
        } - {"id"}
        action = "added" if not old else "removed" if not new else "changed"
        if action == "changed" and not fields:
            continue
        delta.append((action, key, fields))
        events.append(
            {
                "row": str(key) if args.show_ids else f"row-{index}",
                "action": action,
                "fields": sorted(fields & KNOWN),
                "other_fields": len(fields - KNOWN),
            }
        )
    match = not delta
    if args.expect_field:
        match = delta == [("changed", args.id, {args.expect_field})] and all(
            args.expect_field in rows[args.id] for rows in (before, after)
        )
    elif args.expect_added or args.expect_removed:
        expected = (
            ("added", args.expect_added) if args.expect_added else ("removed", args.expect_removed)
        )
        match = len(delta) == 1 and delta[0][:2] == expected
    return {
        "authoritative": False,
        "before": len(before),
        "after": len(after),
        "expected_delta": match,
        "events": events,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--show-ids", action="store_true")
    parser.add_argument("--id", type=int)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--expect-field", choices=sorted(KNOWN))
    group.add_argument("--expect-added", type=int)
    group.add_argument("--expect-removed", type=int)
    args = parser.parse_args()
    if (args.id is None) != (args.expect_field is None) or any(
        n is not None and not 0 < n < 2**63
        for n in (args.id, args.expect_added, args.expect_removed)
    ):
        parser.error("use a positive int64 ID, with --id only for --expect-field")
    try:
        if args.before.samefile(args.after):
            raise ValueError
        result = compare(read(args.before), read(args.after), args)
    except (ValueError, OSError, ArithmeticError, RecursionError):
        print("Cannot compare. Supply two distinct, valid hits-only exports.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result["expected_delta"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
