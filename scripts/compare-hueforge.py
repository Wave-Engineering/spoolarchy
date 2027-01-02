"""Compare two offline, disposable Filaments trees. Emit only aggregate evidence."""

import argparse
import hashlib
import json
import math
import os
import stat
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from uuid import UUID

PERSONAL = Path("personal_library.json")
UNOWNED = Path("unowned_library.json")
FIELDS = {"uuid", "Name", "Type", "Brand", "Owned", "Transmissivity", "Color", "Tags"}
MAX_FILE = 16 * 1024 * 1024
MAX_TOTAL = 256 * 1024 * 1024
MAX_ENTRIES = 10000


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def number(value: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError
    return result


def library(data: bytes) -> dict[str, dict[str, object]]:
    document = json.loads(
        data.decode("utf-8"), object_pairs_hook=unique, parse_float=number, parse_constant=number
    )
    if not isinstance(document, dict) or not isinstance(document.get("Filaments"), list):
        raise ValueError
    result = {}
    for row in document["Filaments"]:
        if not isinstance(row, dict) or not isinstance(row.get("uuid"), str):
            raise ValueError
        identity = str(UUID(row["uuid"]))
        if identity in result:
            raise ValueError
        result[identity] = row
    return result


def snapshot(root: Path) -> tuple[dict[Path, str], dict[Path, dict[str, dict[str, object]]]]:
    hashes = {}
    records = {}
    size = count = 0
    directory = os.O_NOFOLLOW | os.O_RDONLY | os.O_DIRECTORY

    def visit(fd: int, relative: Path) -> None:
        nonlocal size, count
        if len(relative.parts) > 32:
            raise ValueError
        before = os.fstat(fd)
        with os.scandir(fd) as entries:
            for entry in entries:
                count += 1
                if count > MAX_ENTRIES:
                    raise ValueError
                path = relative / entry.name
                info = entry.stat(follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    child = os.open(entry.name, directory, dir_fd=fd)
                    try:
                        visit(child, path)
                    finally:
                        os.close(child)
                else:
                    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                        raise ValueError
                    size += info.st_size
                    if info.st_size > MAX_FILE or size > MAX_TOTAL:
                        raise ValueError
                    flags = os.O_NOFOLLOW | os.O_RDONLY | os.O_NONBLOCK
                    with os.fdopen(os.open(entry.name, flags, dir_fd=fd), "rb") as stream:
                        if not os.path.samestat(info, os.fstat(stream.fileno())):
                            raise ValueError
                        data = stream.read(MAX_FILE + 1)
                    if len(data) != info.st_size:
                        raise ValueError
                    hashes[path] = hashlib.sha256(data).hexdigest()
                    if path in (PERSONAL, UNOWNED):
                        records[path] = library(data)
                after = os.stat(entry.name, dir_fd=fd, follow_symlinks=False)
                if not os.path.samestat(info, after) or info.st_ctime_ns != after.st_ctime_ns:
                    raise ValueError
        if before.st_ctime_ns != os.fstat(fd).st_ctime_ns:
            raise ValueError

    with ExitStack() as stack:
        parent = None
        for component in root.parts:
            parent = os.open(component, directory, dir_fd=parent)
            stack.callback(os.close, parent)
        if parent is None:
            raise ValueError
        visit(parent, Path())
    if not records:
        raise ValueError
    return hashes, records


def compare(before: Path, after: Path) -> dict[str, object]:
    before, after = before.absolute(), after.absolute()
    if (
        before.is_relative_to(after)
        or after.is_relative_to(before)
        or before.samefile(after)
        or ".." in before.parts
        or ".." in after.parts
    ):
        raise ValueError
    left, old = snapshot(before)
    right, new = snapshot(after)
    files: Counter[str] = Counter()
    for path in (left.keys() | right.keys()) - {PERSONAL, UNOWNED}:
        group = "vendor" if path.parts[0] == "Vendor Libraries" else "other"
        state = (
            "added"
            if path not in left
            else "removed"
            if path not in right
            else ("unchanged" if left[path] == right[path] else "modified")
        )
        files[f"{group}_{state}"] += 1
    report: dict[str, object] = {"other_files": dict(files)}
    for path, name in ((PERSONAL, "personal"), (UNOWNED, "unowned")):
        first, second = old.get(path), new.get(path)
        result: dict[str, object] = {
            "before": len(first) if first is not None else None,
            "after": len(second) if second is not None else None,
            "bytes_changed": left.get(path) != right.get(path),
        }
        report[name] = result
        if first is None or second is None:
            continue  # Missing evidence never means zero records.
        changes: Counter[str] = Counter()
        modified = 0
        for key in first.keys() & second.keys():
            a, b = first[key], second[key]
            fields = {
                field if field in FIELDS else "other"
                for field in a.keys() | b.keys()
                if field not in a
                or field not in b
                or json.dumps(a[field], sort_keys=True) != json.dumps(b[field], sort_keys=True)
            }
            changes.update(fields)
            modified += bool(fields)
        result.update(
            added=len(second.keys() - first.keys()),
            removed=len(first.keys() - second.keys()),
            modified=modified,
            changed_fields=dict(changes),
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.before, args.after)
    except (ValueError, OSError, OverflowError, RecursionError):
        print(
            "Cannot compare snapshots. Check paths, file safety, size and UUIDs.", file=sys.stderr
        )
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
