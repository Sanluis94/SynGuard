"""Offline release checklist validation. No third-party dependencies."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "0.1.0"


class ChecklistError(ValueError):
    """The checklist could not be read or did not follow the supported format."""


@dataclass(frozen=True)
class Check:
    id: str
    title: str
    status: str
    required: bool = True


@dataclass(frozen=True)
class Checklist:
    release: str
    checks: tuple[Check, ...]


def parse_checklist(data: object) -> Checklist:
    if not isinstance(data, dict):
        raise ChecklistError("expected a checklist object")
    if set(data) != {"release", "checks"}:
        raise ChecklistError("expected exactly 'release' and 'checks'")
    release = data["release"]
    if not isinstance(release, str) or not release.strip():
        raise ChecklistError("release must be a non-empty string")
    rows = data["checks"]
    if not isinstance(rows, list) or not rows:
        raise ChecklistError("checks must be a non-empty array")
    checks = []
    seen = set()
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ChecklistError(f"check {index}: expected an object")
        if not {"id", "title", "status"} <= row.keys() or set(row) - {"id", "title", "status", "required"}:
            raise ChecklistError(f"check {index}: invalid or missing fields")
        identifier, title, status = row["id"], row["title"], row["status"]
        required = row.get("required", True)
        if not isinstance(identifier, str) or not identifier.strip() or identifier != identifier.strip():
            raise ChecklistError(f"check {index}: invalid id")
        if identifier in seen:
            raise ChecklistError(f"check {index}: duplicate id {identifier!r}")
        if not isinstance(title, str) or not title.strip():
            raise ChecklistError(f"check {index}: invalid title")
        if status not in ("pass", "fail", "pending"):
            raise ChecklistError(f"check {index}: status must be pass, fail, or pending")
        if not isinstance(required, bool):
            raise ChecklistError(f"check {index}: required must be a boolean")
        seen.add(identifier)
        checks.append(Check(identifier, title.strip(), status, required))
    return Checklist(release.strip(), tuple(checks))


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ChecklistError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _reject_nonstandard_constant(value: str) -> object:
    raise ChecklistError(f"{value} is not valid JSON")


def load_checklist(path: Path) -> Checklist:
    try:
        return parse_checklist(json.loads(path.read_text(encoding="utf-8-sig"),
                                          object_pairs_hook=_unique_object,
                                          parse_constant=_reject_nonstandard_constant))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ChecklistError(f"could not read checklist: {exc}") from exc


def blockers(checklist: Checklist) -> tuple[Check, ...]:
    """Required checks are blocking until they explicitly pass."""
    return tuple(check for check in checklist.checks if check.required and check.status != "pass")


def as_report(checklist: Checklist) -> dict[str, object]:
    """Return a stable report for local tools and CI; input ordering is preserved."""
    waiting = blockers(checklist)
    advisory = tuple(check for check in checklist.checks
                     if not check.required and check.status != "pass")
    return {
        "report_version": 1,
        "release": checklist.release,
        "ready": not waiting,
        "counts": {
            "total": len(checklist.checks),
            "passed": sum(check.status == "pass" for check in checklist.checks),
            "blockers": len(waiting),
            "advisories": len(advisory),
        },
        "blockers": [asdict(check) for check in waiting],
        "advisories": [asdict(check) for check in advisory],
    }


def format_report(checklist: Checklist) -> str:
    waiting = blockers(checklist)
    state = "READY" if not waiting else "BLOCKED"
    passed = sum(check.status == "pass" for check in checklist.checks)
    lines = [f"{checklist.release}: {state} ({passed}/{len(checklist.checks)} passed)"]
    for check in waiting:
        lines.append(f"- {check.id}: {check.title} ({check.status})")
    advisory = [check for check in checklist.checks if not check.required and check.status != "pass"]
    for check in advisory:
        lines.append(f"- {check.id}: {check.title} ({check.status}; optional)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"SynGuard {__version__}")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="report format")
    parser.add_argument("checklist", type=Path, help="path to the local JSON checklist")
    args = parser.parse_args(argv)
    try:
        checklist = load_checklist(args.checklist)
    except ChecklistError as exc:
        print(f"synguard: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(as_report(checklist), indent=2))
    else:
        print(format_report(checklist))
    return 1 if blockers(checklist) else 0


if __name__ == "__main__":
    raise SystemExit(main())
