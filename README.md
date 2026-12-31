# SchemaGuard

SchemaGuard is a lightweight, privacy-first command-line utility for deterministic, read-only SQLite schema inspection.

## Milestone 1

Milestone 1 provides:

- read-only SQLite connectivity;
- discovery of user tables and views;
- column definitions, primary keys, and foreign keys;
- index metadata; and
- deterministic SQLite integrity and foreign-key checks; and
- deterministic schema audit findings; and
- structured JSON inspection results through the CLI.

It does not execute arbitrary SQL, expose row contents, modify databases, or require AI services. Integrity checks report SQLite's deterministic findings; they do not repair databases.

## Development

```powershell
python -m pytest
python -m schemaguard path\to\database.sqlite
python -m schemaguard path\to\database.sqlite --integrity-only
```

The package uses only the Python standard library at runtime. Install it in editable mode when using the console script:

```powershell
python -m pip install -e .
```

