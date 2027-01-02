"""Check the trace during development. Run as a module for the strict beta gate."""

import re
from collections import Counter
from pathlib import Path

import pytest

from tests.unit.test_brand_assets import APPROVED_MANIFEST_SHA256, WEB, verify_export

DOCS = Path(__file__).resolve().parents[2] / "docs"
SPEC = DOCS / "spoolarchy-devspec.md"
REPORT = DOCS / "verification/beta-results.md"
STATES = ("Pass", "Partial", "Blocked")


def numbered(prefix: str, count: int) -> set[str]:
    return {f"{prefix}-{i:02}" for i in range(1, count + 1)}


def planned(spec: str) -> set[tuple[str, str]]:
    """Read original links from §6 and numbered acceptance criteria from §8."""
    pairs: set[tuple[str, str]] = set()
    for item, line in re.findall(r"^\| ((?:IT|E2E|MV)-\d+) \| (.*)$", spec, re.M):
        pairs.update((req, item) for req in re.findall(r"R-\d+", line))
    for story, criteria in re.findall(
        r"^#### Story ([\d.]+):.*?^\*\*Acceptance Criteria:\*\*\s*([^#]+)", spec, re.M | re.S
    ):
        rows = re.findall(r"^- \[[ xX]\] (.*)$", criteria, re.M)
        for i, row in enumerate(rows, start=1):
            pairs.update((req, f"{story} AC-{i}") for req in re.findall(r"R-\d+", row))
    if len(pairs) < 415 or {req for req, _ in pairs} != numbered("R", 40):
        raise ValueError("incomplete plan")
    return pairs


def read_status(table: str, expected: set[str]) -> dict[str, str]:
    statuses = {}
    for line in table.splitlines():
        cells = line.strip("| ").split(" | ")
        key = cells[0].strip("[]")
        if key in expected:
            if (
                len(cells) != 3
                or cells[1] not in STATES
                or not cells[2].strip()
                or key in statuses
            ):
                raise ValueError(f"invalid or duplicate evidence for {key}")
            statuses[key] = cells[1]
    if missing := expected - statuses.keys():
        raise ValueError(f"missing evidence for {sorted(missing)}")
    return statuses


def trace(spec: str, results: str) -> dict[str, str]:
    plan, matrix = spec.split("### Appendix V:")
    pairs = planned(plan)
    items = {item for _, item in pairs}
    outcomes = read_status(matrix, items)
    linked = set()
    for item, path in re.findall(r"^\[([^\]]+)\]: (\S+)$", matrix, re.M):
        target = (DOCS / path).resolve()
        if item in linked or not target.is_relative_to(DOCS.parent) or not target.is_file():
            raise ValueError(f"invalid evidence link for {item}")
        linked.add(item)
    if linked != items:
        raise ValueError("missing or unknown evidence links")

    actual = []
    for line in matrix.splitlines():
        if line.startswith("| R-"):
            req, _, _, *columns = line.strip("| ").split(" | ")
            for state, column in zip(STATES, columns, strict=True):
                if column == "—":
                    continue
                for ref in column.split(", "):
                    item = ref.removeprefix("[").removesuffix("]")
                    if ref != f"[{item}]" or outcomes.get(item) != state:
                        raise ValueError(f"status mismatch for {req} {item}")
                    actual.append((req, item))
    if Counter(actual) != Counter(pairs):
        raise ValueError("requirement links differ from plan")

    manual = numbered("MV", 7)
    evidence = read_status(
        results, numbered("DM", 22) | manual | {"P1", "P2", "P3", "P4", "Global"}
    )
    if any(outcomes[item] != evidence[item] for item in manual):
        raise ValueError("manual results disagree")
    return outcomes | evidence


def require_release(statuses: dict[str, str]) -> None:
    unmet = sorted(item for item, state in statuses.items() if state != "Pass")
    if unmet:
        raise ValueError("unmet beta criteria: " + ", ".join(unmet))
    verify_export(WEB, APPROVED_MANIFEST_SHA256)


def test_trace_and_release_blockers() -> None:
    statuses = trace(SPEC.read_text(), REPORT.read_text())
    for item in ("2.3 AC-1", "2.4 AC-1", "MV-02", "MV-03", "MV-05"):
        assert statuses[item] == "Blocked"
    for item in ("IT-17", "DM-22", "E2E-04", "E2E-06", "MV-06"):
        assert statuses[item] == "Pass"
    with pytest.raises(ValueError, match="unmet beta criteria"):
        require_release(statuses)


def test_missing_requirement_link_is_rejected() -> None:
    spec = SPEC.read_text().replace("| [IT-01], ", "| ", 1)
    with pytest.raises(ValueError, match="links differ"):
        trace(spec, REPORT.read_text())


if __name__ == "__main__":
    try:
        require_release(trace(SPEC.read_text(), REPORT.read_text()))
    except ValueError as error:
        raise SystemExit(str(error)) from None
