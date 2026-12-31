"""Command-line presentation for SchemaGuard."""

import argparse
import json
import sys

from . import __version__
from .inspector import DatabaseInspector, InspectionError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect SQLite schema and integrity metadata without modifying the database."
        ),
        epilog="Examples: schemaguard database.sqlite | schemaguard database.sqlite --integrity-only",
    )
    parser.add_argument("database", help="path to a SQLite database file")
    parser.add_argument("--version", action="version", version=f"SchemaGuard {__version__}")
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "--summary", action="store_true", help="show a concise human-readable summary"
    )
    output_group.add_argument(
        "--integrity-only", action="store_true", help="run only SQLite integrity checks"
    )
    args = parser.parse_args(argv)
    try:
        inspector = DatabaseInspector(args.database)
        if args.integrity_only:
            result = {
                "database": str(inspector.database),
                "integrity": inspector.inspect_integrity(),
            }
        else:
            result = inspector.inspect()
    except InspectionError as exc:
        parser.error(str(exc))
    if args.summary:
        sys.stdout.write(_summary(result))
        return 0
    payload = result.to_dict() if hasattr(result, "to_dict") else result
    json.dump(payload, sys.stdout, indent=2, default=_json_default)
    sys.stdout.write("\n")
    return 0


def _summary(result) -> str:
    integrity = "PASS" if result.integrity.passed else "FAILED"
    lines = [
        "SchemaGuard inspection",
        f"Database: {result.database}",
        f"Tables: {len(result.tables)}",
        f"Views: {len(result.views)}",
        f"Integrity: {integrity}",
        f"Foreign-key violations: {len(result.integrity.foreign_key_violations)}",
        f"Findings: {len(result.findings)}",
    ]
    for finding in result.findings:
        lines.append(
            f"- {finding.severity.upper()} {finding.code} ({finding.table}): {finding.message}"
        )
    return "\n".join(lines) + "\n"


def _json_default(value):
    if hasattr(value, "__dataclass_fields__"):
        from dataclasses import asdict

        return asdict(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")

