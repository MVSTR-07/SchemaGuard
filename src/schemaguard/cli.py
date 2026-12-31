"""Command-line presentation for SchemaGuard."""

import argparse
import json
import sys

from .inspector import DatabaseInspector, InspectionError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspect SQLite schema and integrity metadata read-only."
    )
    parser.add_argument("database", help="path to a SQLite database file")
    args = parser.parse_args(argv)
    try:
        result = DatabaseInspector(args.database).inspect()
    except InspectionError as exc:
        parser.error(str(exc))
    json.dump(result.to_dict(), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0

