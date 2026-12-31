# Architecture decisions

## Read-only inspection

SQLite files are opened through a URI with `mode=ro`. The inspector never creates a missing file and never commits or writes to the database. An in-memory database is not accepted because it cannot provide a meaningful read-only file contract.

## Deterministic core

Inspection logic lives in `schemaguard.inspector`; the CLI only handles arguments and presentation. Results are dataclasses that can be converted to JSON without exposing database row contents.

## SQLite metadata

Schema metadata is read from SQLite's catalog and PRAGMA metadata interfaces. Internal `sqlite_%` objects are excluded from discovery. Indexes created automatically for constraints are retained because they are useful audit facts, while their origin is reported by SQLite.

## Integrity checks

Milestone 2 runs SQLite's `integrity_check` and `foreign_key_check` pragmas through the same read-only connection. The result records every returned integrity message and every foreign-key violation, and exposes a derived `passed` flag. No repair, write, or arbitrary user SQL is performed.

## Deterministic findings

SchemaGuard may report deterministic audit findings alongside raw metadata. Findings have stable codes, severities, table names, and messages. Milestone 3 begins with a warning for tables that do not declare a primary key; future findings must remain explainable and must not override raw inspection results.

## Optional AI boundary

No AI client is part of the core package. A future adapter may consume serialized deterministic findings only after explicit user configuration. It must not receive row data, execute SQL, modify a database, or replace inspection findings.

